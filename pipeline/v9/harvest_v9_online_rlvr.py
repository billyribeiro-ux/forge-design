#!/usr/bin/env python3
"""Online Verifier-Grounded RLVR Pair Harvester for Forge-Design-27B v9.

Samples live on-policy rollouts at locked sampling (`temp=0.6, top_p=0.95, min_p=0.0`,
`max_tokens=4096`) from the current MLX6 policy across stratified, zero-leakage,
Prettier-formatted Pillar 1 prompts (`T0`, `T1`, `T2`, `T3`) from `train_sft_clean_v9.jsonl`.

Every rollout is verified live through `SAKAE_LOCK.json` + `visual_kinematics_verifier.verify_candidate`.
Whenever the live on-policy rollout FAILS (e.g., OGL `.destroy()`, strict TS7 typing, `leaked_rafs`,
`frozen_motion`, `low_apca_body`, `hygiene_violations`, `static_oxlint_failed`), we pair the exact
on-policy FAIL rollout (`rejected`, requiring non-empty natural `<think>` and extracted
`src/App.svelte`) against the 100%-live-verified Prettier-formatted gold PASS (`chosen`).

Also builds a stratified 32-row clean replay anchor set (`8` per bucket across all 4 required
buckets) directly from `train_sft_clean_v9.jsonl`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
for _p in (str(ROOT / "evals"), str(ROOT / "verifiers"), str(ROOT / "pipeline" / "v9"), str(ROOT / "trainer")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from design_promotion_gate_v2 import load_sakae_policy_lock, scan_outputs_against_sakae_lock  # noqa: E402
from leakage_firewall import LeakageFirewall  # noqa: E402
from run_promotion_suite import call_omlx, extract_files  # noqa: E402
from visual_kinematics_verifier import verify_candidate  # noqa: E402

BENCHMARKS = [
    ROOT / "evals" / "canary_10.jsonl",
    ROOT / "evals" / "arena_briefs_20.jsonl",
    ROOT / "evals" / "arena_enterprise_20.jsonl",
]


def infer_tier_and_world(row: dict[str, Any]) -> tuple[str, str | None]:
    tier = str(row.get("motion_tier") or row.get("tier") or "")
    world = row.get("aesthetic_world") or row.get("world")
    if tier in {"T0", "T1", "T2", "T3"}:
        return tier, world
    rid = str(row.get("id", "")).lower()
    user_txt = next((str(m.get("content", "")) for m in row.get("messages", []) if m.get("role") == "user"), "").lower()
    asst_txt = next((str(m.get("content", "")) for m in row.get("messages", []) if m.get("role") == "assistant"), "").lower()
    if "from 'ogl'" in asst_txt or "from 'three'" in asst_txt or "webgl" in rid or "three" in rid or "ogl" in rid or "t3" in user_txt:
        return "T3", world
    if "lightweight-charts" in asst_txt or "lwc" in rid or "t0" in user_txt or "calm" in user_txt or "ledger" in user_txt:
        return "T0", world
    if "implicit_t1" in rid or "t1" in user_txt or "editorial_v2" in rid or "lookbook" in user_txt:
        return "T1", world
    return "T2", world


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", default="http://127.0.0.1:18098/v1")
    ap.add_argument("--model", required=True)
    ap.add_argument("--train-file", type=Path, default=ROOT / "data" / "release_v9" / "train_sft_clean_v9.jsonl")
    ap.add_argument("--out-pairs", type=Path, required=True)
    ap.add_argument("--out-anchors", type=Path, required=True)
    ap.add_argument("--out-summary", type=Path, required=True)
    ap.add_argument("--max-prompts", type=int, default=80)
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--seed", type=int, default=20261212)
    args = ap.parse_args()

    t0 = time.perf_counter()
    all_train = [json.loads(l) for l in args.train_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    p1 = [
        r for r in all_train
        if r.get("source") in {"v9_compact_ts7_mastery", "v9_rest_em_onpolicy"}
        and r.get("interaction_mode") == "single_shot"
    ]
    # Stratify deterministically across T0, T1, T2, T3
    by_tier: dict[str, list[dict[str, Any]]] = {"T0": [], "T1": [], "T2": [], "T3": []}
    for r in p1:
        t, _ = infer_tier_and_world(r)
        by_tier.setdefault(t, []).append(r)
    rng = random.Random(args.seed)
    for t in by_tier:
        rng.shuffle(by_tier[t])
    interleaved: list[dict[str, Any]] = []
    max_len = max(len(v) for v in by_tier.values())
    for i in range(max_len):
        for t in ("T3", "T2", "T1", "T0"):
            if i < len(by_tier[t]):
                interleaved.append(by_tier[t][i])

    selected = interleaved[args.offset : args.offset + args.max_prompts]
    assert selected, f"No prompts selected at offset={args.offset}"

    fw = LeakageFirewall(BENCHMARKS, n=6, benchmark_fail_threshold=0.55)
    lrep = fw.check_corpus(selected, check_intra_clones=False)
    assert len(lrep["leaks"]) == 0 and len(lrep["entity_leaks"]) == 0, f"Leakage: {lrep}"

    sakae_lock = load_sakae_policy_lock()
    pairs: list[dict[str, Any]] = []
    reason_hist: Counter[str] = Counter()
    passed_first_try = 0
    skipped_unparseable = 0
    tier_stats: Counter[str] = Counter()

    args.out_pairs.parent.mkdir(parents=True, exist_ok=True)
    args.out_summary.parent.mkdir(parents=True, exist_ok=True)

    for idx, row in enumerate(selected, 1):
        rid = str(row["id"])
        tier, world = infer_tier_and_world(row)
        prompt_msgs = [m for m in row["messages"] if m["role"] in ("system", "user")]
        gold_asst = next(m for m in row["messages"] if m["role"] == "assistant")
        gold_content = str(gold_asst["content"]).strip()
        gold_think = str(gold_asst.get("reasoning_content") or "").strip()
        if not gold_think or not gold_content:
            continue

        resp = call_omlx(
            args.base_url,
            args.model,
            prompt_msgs,
            max_tokens=4096,
            temperature=0.6,
            top_p=0.95,
        )
        msg = resp["choices"][0]["message"]
        content = (msg.get("content") or "").strip()
        reasoning = (msg.get("reasoning") or msg.get("reasoning_content") or "").strip()
        files = extract_files(content)
        sakae_hits = scan_outputs_against_sakae_lock([content], sakae_lock)

        if "src/App.svelte" not in files:
            v_ok = False
            reasons = ["missing_src_app_svelte"]
        else:
            with tempfile.TemporaryDirectory(prefix=f"rlvr_{rid}_") as td:
                v = verify_candidate(files, aesthetic_world=world, motion_tier=tier, save_artifacts_dir=td)
            v_ok = bool(v.get("passed")) and len(sakae_hits) == 0
            reasons = list(v.get("failure_reasons") or []) + sakae_hits

        if v_ok:
            passed_first_try += 1
            tier_stats[f"{tier}_PASS"] += 1
            print(f"[{idx:02d}/{len(selected)}] {rid} ({tier}) -> ON-POLICY PASS", flush=True)
            continue

        tier_stats[f"{tier}_FAIL"] += 1
        for rname in reasons:
            reason_hist[rname.split(":")[0]] += 1

        # Bank clean contrast pair: require non-empty natural <think> and extracted src/App.svelte
        # (never penalize truncated unclosed fences!)
        ratio = len(content) / max(len(gold_content), 1)
        if not reasoning or "src/App.svelte" not in files or not (0.45 <= ratio <= 1.85):
            skipped_unparseable += 1
            print(f"[{idx:02d}/{len(selected)}] {rid} ({tier}) -> FAIL {reasons[:2]} (skipped: think={bool(reasoning)} app={'src/App.svelte' in files} ratio={ratio:.2f})", flush=True)
            continue

        pairs.append({
            "id": f"v9_online_rlvr_{rid}",
            "source": "v9_online_rlvr_pair",
            "tier": tier,
            "world": world,
            "mode": "think",
            "rejected_reasons": reasons,
            "length_ratio": round(ratio, 3),
            "prompt_messages": prompt_msgs,
            "chosen_messages": [{"role": "assistant", "reasoning_content": gold_think, "content": gold_content}],
            "rejected_messages": [{"role": "assistant", "reasoning_content": reasoning, "content": content}],
        })
        print(f"[{idx:02d}/{len(selected)}] {rid} ({tier}) -> FAIL {reasons[:3]} | BANKED pair #{len(pairs)} (ratio={ratio:.2f})", flush=True)

        # Persist incrementally
        args.out_pairs.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in pairs) + "\n", encoding="utf-8")

    # Build 32-row stratified clean replay anchor set (8 per bucket)
    by_b: dict[str, list[dict[str, Any]]] = {}
    for r in all_train:
        by_b.setdefault(str(r.get("eval_bucket")), []).append(r)
    anchors: list[dict[str, Any]] = []
    for b, brows in sorted(by_b.items()):
        bc = list(brows)
        rng.shuffle(bc)
        anchors.extend(bc[:8])
    rng.shuffle(anchors)
    args.out_anchors.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in anchors) + "\n", encoding="utf-8")

    pairs_sha = hashlib.sha256(args.out_pairs.read_bytes()).hexdigest() if args.out_pairs.is_file() else ""
    summary = {
        "schema": "forge-design-v9-online-rlvr-harvest-v1",
        "model": args.model,
        "prompts_evaluated": len(selected),
        "onpolicy_pass_first_try": passed_first_try,
        "onpolicy_pass_rate": round(passed_first_try / max(len(selected), 1), 4),
        "pairs_banked": len(pairs),
        "skipped_unparseable_or_ratio": skipped_unparseable,
        "pairs_sha256": pairs_sha,
        "anchors_count": len(anchors),
        "tier_stats": dict(tier_stats),
        "rejected_reason_histogram": dict(reason_hist.most_common()),
        "leakage_clean": True,
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }
    args.out_summary.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("[ONLINE_RLVR_HARVEST_DONE]", json.dumps(summary, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
