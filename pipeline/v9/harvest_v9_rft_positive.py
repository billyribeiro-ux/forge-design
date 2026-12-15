#!/usr/bin/env python3
"""Positive-Only On-Policy Rejection-Sampling Fine-Tuning (RFT / STaR) Harvester for Forge-Design-27B v9.

Samples live on-policy rollouts at locked sampling (`temp=0.6, top_p=0.95, min_p=0.0`,
`max_tokens=4096`) from the current MLX6 pure-SFT champion across stratified, zero-leakage
single-shot prompts (`T0`, `T1`, `T2`, `T3`) from `train_v9_nuclear_clean.jsonl`.

Every rollout is verified live through `SAKAE_LOCK.json` + `visual_kinematics_verifier.verify_candidate`
(`svelte-check --tsgo --threshold warning` + `vp lint --deny-warnings` + `vp build` + Playwright
kinematics + APCA + fonts + zero leaked RAFs + DINOv2 slop check).

ONLY 100%-live-verified PASS rollouts with non-empty natural `reasoning_content` are kept
(zero negative gradients — mathematically immune to DPO token-level syntax corruption).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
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
    ROOT / "evals" / "motion_filmstrip_bench_20.jsonl",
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
    ap.add_argument("--base-url", default="http://127.0.0.1:18099/v1")
    ap.add_argument("--model", required=True)
    ap.add_argument("--train-file", type=Path, default=ROOT / "data" / "release_v9" / "train_v9_nuclear_clean.jsonl")
    ap.add_argument("--out-file", type=Path, required=True)
    ap.add_argument("--out-summary", type=Path, required=True)
    ap.add_argument("--max-prompts", type=int, default=120)
    ap.add_argument("--max-attempts", type=int, default=2)
    ap.add_argument("--seed", type=int, default=20261214)
    args = ap.parse_args()

    t0 = time.perf_counter()
    all_train = [json.loads(l) for l in args.train_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    eligible = []
    for r in all_train:
        msgs = r.get("messages") or []
        if r.get("images") or any(m.get("tool_calls") for m in msgs):
            continue
        asst = next((m for m in reversed(msgs) if m.get("role") == "assistant"), None)
        if not asst or "src/App.svelte" not in str(asst.get("content", "")):
            continue
        eligible.append(r)

    by_tier: dict[str, list[dict[str, Any]]] = {"T0": [], "T1": [], "T2": [], "T3": []}
    for r in eligible:
        t, _ = infer_tier_and_world(r)
        by_tier.setdefault(t, []).append(r)

    rng = random.Random(args.seed)
    for t in by_tier:
        rng.shuffle(by_tier[t])

    # Prioritize T1 & T2 slightly (where single-shot variance was highest) while keeping all 4 tiers balanced
    interleaved: list[dict[str, Any]] = []
    max_len = max(len(v) for v in by_tier.values())
    for i in range(max_len):
        for t in ("T1", "T2", "T3", "T0"):
            if i < len(by_tier[t]):
                interleaved.append(by_tier[t][i])

    selected = interleaved[: args.max_prompts]
    assert selected, "No eligible prompts selected"

    fw = LeakageFirewall(BENCHMARKS, n=6, benchmark_fail_threshold=0.55)
    lrep = fw.check_corpus(selected, check_intra_clones=False)
    assert len(lrep["leaks"]) == 0 and len(lrep["entity_leaks"]) == 0, f"Leakage: {lrep}"

    sakae_lock = load_sakae_policy_lock()
    args.out_file.parent.mkdir(parents=True, exist_ok=True)
    args.out_summary.parent.mkdir(parents=True, exist_ok=True)

    banked: list[dict[str, Any]] = []
    tier_pass: Counter[str] = Counter()
    tier_total: Counter[str] = Counter()
    fail_reasons: Counter[str] = Counter()
    pass_attempt1 = 0
    pass_attempt2 = 0

    with args.out_file.open("w", encoding="utf-8") as fout:
        for idx, row in enumerate(selected, 1):
            rid = str(row["id"])
            tier, world = infer_tier_and_world(row)
            tier_total[tier] += 1
            prompt_msgs = [m for m in row["messages"] if m["role"] in ("system", "user")]
            won = False
            last_reasons: list[str] = []

            for attempt in range(1, args.max_attempts + 1):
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
                if not content or not reasoning:
                    last_reasons = ["empty_content_or_reasoning"]
                    continue
                files = extract_files(content)
                if "src/App.svelte" not in files:
                    last_reasons = ["missing_app_svelte"]
                    continue
                sakae_hits = scan_outputs_against_sakae_lock([content], sakae_lock)
                if sakae_hits:
                    last_reasons = [f"sakae:{sakae_hits[0]}"]
                    continue
                v = verify_candidate(files, aesthetic_world=world, motion_tier=tier)
                if v.get("passed"):
                    out_row = {
                        "id": f"v9_rft_pos_{rid}_a{attempt}",
                        "source": "v9_onpolicy_rft_pass",
                        "tier": tier,
                        "motion_tier": tier,
                        "aesthetic_world": world,
                        "interaction_mode": "single_shot",
                        "mode": "think",
                        "messages": prompt_msgs
                        + [
                            {
                                "role": "assistant",
                                "reasoning_content": reasoning,
                                "content": content,
                            }
                        ],
                    }
                    fout.write(json.dumps(out_row, ensure_ascii=False) + "\n")
                    fout.flush()
                    banked.append(out_row)
                    tier_pass[tier] += 1
                    if attempt == 1:
                        pass_attempt1 += 1
                    else:
                        pass_attempt2 += 1
                    won = True
                    print(f"[{idx:03d}/{len(selected)}] {rid} ({tier}) -> PASS attempt={attempt} | BANKED #{len(banked)}", flush=True)
                    break
                else:
                    last_reasons = list(v.get("failure_reasons") or ["unknown_fail"])

            if not won:
                for fr in last_reasons:
                    fail_reasons[fr.split(":")[0]] += 1
                print(f"[{idx:03d}/{len(selected)}] {rid} ({tier}) -> FAIL after {args.max_attempts} attempts {last_reasons}", flush=True)

    sha = hashlib.sha256(args.out_file.read_bytes()).hexdigest()
    summary = {
        "schema": "forge-design-v9-rft-positive-harvest-v1",
        "model": args.model,
        "prompts_evaluated": len(selected),
        "max_attempts": args.max_attempts,
        "banked_pass_rows": len(banked),
        "pass_at_1": pass_attempt1,
        "pass_at_1_rate": round(pass_attempt1 / len(selected), 4),
        "pass_at_k": len(banked),
        "pass_at_k_rate": round(len(banked) / len(selected), 4),
        "pass_attempt2_rescues": pass_attempt2,
        "tier_pass": dict(tier_pass),
        "tier_total": dict(tier_total),
        "remaining_fail_reasons": dict(fail_reasons.most_common(15)),
        "out_file_sha256": sha,
        "leakage_clean": True,
        "elapsed_s": round(time.perf_counter() - t0, 1),
    }
    args.out_summary.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("[RFT_POSITIVE_HARVEST_DONE]", json.dumps(summary, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
