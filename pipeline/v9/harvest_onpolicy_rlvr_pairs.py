#!/usr/bin/env python3
"""Harvest 100% On-Policy Verifier-Grounded RLVR Contrastive Pairs for Forge-Design-27B v9.

For every prompt in our 78 certified zero-leakage TS7 / ReST-EM pools (`compact_ts7_mastery`,
`pack_webgl_ts7`, `pack_gsap_ts7`, `pack_lwc_ts7`, `pack_raf_editorial_ts7`, `pack_ogl_strict_ts7`,
`rest_em_onpolicy_pass`), samples `v9_post_sft_polish` ON-POLICY via local oMLX (`127.0.0.1:18099`)
and runs real `visual_kinematics_verifier.verify_candidate(files, aesthetic_world=world, motion_tier=tier)`.

Whenever the on-policy rollout FAILS `verify_candidate` (capturing exact real model failure modes:
`effect_update_depth_exceeded`, OGL `.dispose()`/`setSize`/`leaked_webgl_contexts`, GSAP `leaked_rafs:1`,
`ban_important_outside_reduced_motion`, `frozen_motion_t1/t2/t3`, `world_max_radius`, `ISeriesApi<'area'>`,
`mobile_overflow`, etc.) AND has:
  - 100% natural non-empty `reasoning_content` (`<think>`) on BOTH chosen and rejected
  - Balanced supervised token length ratio in `[0.55, 1.85]` (zero bimodal rewrite explosion)
  - `0` leakage against `canary_10.jsonl`, `arena_briefs_20.jsonl`, `arena_enterprise_20.jsonl`
  - Exact Qwen3.8 chat-template tokenization (`<= 12,000` tokens, `0` template errors)

Banks the exact on-policy `(prompt_messages, chosen_messages, rejected_messages)` pair to:
  `/Users/billyribeiro/forge-design-27b/data/release_v9/train_rlvr_pairs.jsonl`
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import tempfile
import time
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path("/Users/billyribeiro/forge-design-27b")
STAGING_DIR = REPO_ROOT / "data" / "release_v9" / "staging"
OUT_PATH = REPO_ROOT / "data" / "release_v9" / "train_rlvr_pairs.jsonl"
RECEIPT_PATH = REPO_ROOT / "exports" / "release_v9_run" / "V9_RLVR_PAIRS_RECEIPT.json"
PROC_DIR = Path("/Users/billyribeiro/.cache/huggingface/hub/models--Qwen--Qwen3.8-27B/snapshots/37561816e66b5b9153b1b64c10968c18c1e6f4a0")
BENCHMARK_PATHS = [
    REPO_ROOT / "evals" / "canary_10.jsonl",
    REPO_ROOT / "evals" / "arena_briefs_20.jsonl",
    REPO_ROOT / "evals" / "arena_enterprise_20.jsonl",
]

for _p in (str(REPO_ROOT / "pipeline" / "v9"), str(REPO_ROOT / "evals"), str(REPO_ROOT / "verifiers"), str(REPO_ROOT / "trainer")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from common import read_jsonl, write_jsonl  # noqa: E402
from design_promotion_gate_v2 import load_sakae_policy_lock, scan_outputs_against_sakae_lock  # noqa: E402
from leakage_firewall import LeakageFirewall  # noqa: E402
from run_promotion_suite import extract_files  # noqa: E402
from train_release_v9 import encode_dpo_branch_v9  # noqa: E402
from visual_kinematics_verifier import verify_candidate  # noqa: E402
from vlm_trajectory_format import load_qwen38_processor, verify_chat_template_pin  # noqa: E402

WORLD_RE = re.compile(r"\b(W\d{2}_[a-z0-9_]+)\b")


def infer_world(row: dict[str, Any]) -> str:
    if row.get("aesthetic_world"):
        return str(row["aesthetic_world"])
    # Check prompt or reasoning_content for explicit W## world id
    for m in row.get("messages", []):
        for field in ("content", "reasoning_content"):
            val = m.get(field)
            if isinstance(val, str):
                match = WORLD_RE.search(val)
                if match:
                    return match.group(1)
    # Default to strictest 2px world for WebGL/T3 or calm slate for T0
    tier = str(row.get("motion_tier", "T2"))
    if tier == "T0":
        return "W01_nordic_slate_calm"
    if tier == "T1":
        return "W03_gallery_alabaster_ink"
    return "W24_cinema_film_grain_vermilion"


def call_omlx_onpolicy(prompt_msgs: list[dict[str, Any]], temperature: float = 0.65) -> tuple[str, str, str]:
    payload = {
        "model": "v9_post_sft_polish",
        "messages": prompt_msgs,
        "max_tokens": 4096,
        "temperature": temperature,
        "top_p": 0.95,
        "min_p": 0.0,
    }
    req = urllib.request.Request(
        "http://127.0.0.1:18099/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=240) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    choice = data["choices"][0]
    msg = choice["message"]
    content = str(msg.get("content") or "")
    rc = str(msg.get("reasoning_content") or msg.get("reasoning") or "").strip()
    finish = str(choice.get("finish_reason") or "")
    return rc, content, finish


def main() -> int:
    t0 = time.perf_counter()
    verify_chat_template_pin(PROC_DIR)
    proc = load_qwen38_processor(PROC_DIR)
    sakae_lock = load_sakae_policy_lock()

    pack_names = [
        "pack_ogl_strict_ts7.jsonl",      # 10 (8 strict OGL + 2 T0 tabular-nums)
        "pack_gsap_ts7.jsonl",            # 7 (GSAP+Lenis T1/T2)
        "pack_raf_editorial_ts7.jsonl",   # 9 (5 RAF SVG/Canvas + 4 T0/T1)
        "pack_webgl_ts7.jsonl",           # 14 (7 OGL + 7 Three.js)
        "pack_lwc_ts7.jsonl",             # 6 (LWC v5)
        "compact_ts7_mastery.jsonl",      # 18 (mixed TS7)
        "rest_em_onpolicy_pass.jsonl",    # 14 (on-policy winners)
    ]
    pool: list[dict[str, Any]] = []
    for fn in pack_names:
        rows = read_jsonl(STAGING_DIR / fn)
        print(f"[RLVR-Harvest] Loaded {len(rows):2d} certified prompts from {fn}", flush=True)
        pool.extend(rows)

    print(f"[RLVR-Harvest] Total certified source prompts: {len(pool)} (target: harvest up to 52 on-policy FAIL pairs)", flush=True)
    pairs: list[dict[str, Any]] = []
    reason_hist: Counter[str] = Counter()
    onpolicy_pass = 0
    onpolicy_fail = 0
    skipped = 0

    for idx, row in enumerate(pool, 1):
        if len(pairs) >= 52:
            print(f"[RLVR-Harvest] Reached target 52 high-signal on-policy contrast pairs at prompt {idx-1}/{len(pool)}", flush=True)
            break
        rid = str(row["id"])
        tier = str(row.get("motion_tier", "T2"))
        world = infer_world(row)
        msgs = row["messages"]
        prompt_msgs = [m for m in msgs if m.get("role") in ("system", "user")]
        chosen_msgs = [m for m in msgs if m.get("role") == "assistant"]
        if len(chosen_msgs) != 1 or not str(chosen_msgs[0].get("reasoning_content") or "").strip():
            skipped += 1
            continue

        # Sample on-policy rollout (try up to 2 draws if draw 1 passed, to find real failure mode on tricky archetypes)
        found_fail = False
        for attempt in range(1, 3):
            temp = 0.65 if attempt == 1 else 0.78
            try:
                rc, content, finish = call_omlx_onpolicy(prompt_msgs, temperature=temp)
            except Exception as exc:
                print(f"[{idx:02d}/{len(pool)}] {rid} att={attempt} HTTP_ERR={exc}", flush=True)
                continue

            if finish != "stop" or not rc or not content.strip():
                continue

            files = extract_files(content)
            sakae_hits = scan_outputs_against_sakae_lock([content], sakae_lock)
            if "src/App.svelte" not in files:
                ok = False
                reasons = ["missing_src_app_svelte"]
            else:
                with tempfile.TemporaryDirectory(prefix=f"rlvr_{rid}_") as td:
                    vr = verify_candidate(files, aesthetic_world=world, motion_tier=tier, save_artifacts_dir=td)
                ok = bool(vr.get("passed")) and not sakae_hits
                reasons = list(vr.get("failure_reasons") or []) + sakae_hits

            if ok:
                if attempt == 1:
                    onpolicy_pass += 1
                print(f"[{idx:02d}/{len(pool)}] {rid} ({tier},{world}) att={attempt} -> ONPOLICY_PASS (trying att=2? {attempt==1})", flush=True)
                # If it passed on attempt 1, don't waste time forcing a failure unless it's a high-variance archetype
                if not any(k in rid for k in ("ogl", "gsap", "raf", "t1", "ceram", "pottery", "herbarium", "ledger")):
                    break
                continue

            # Genuine on-policy failure! Check token balance & template parity
            rej_msgs = [{"role": "assistant", "reasoning_content": rc, "content": content.strip()}]
            try:
                c_enc = encode_dpo_branch_v9(proc, prompt_msgs, chosen_msgs, 12288, mode="think", row_id=f"{rid}:c")
                r_enc = encode_dpo_branch_v9(proc, prompt_msgs, rej_msgs, 12288, mode="think", row_id=f"{rid}:r")
            except Exception as exc:
                print(f"[{idx:02d}/{len(pool)}] {rid} att={attempt} ENCODE_SKIP={exc}", flush=True)
                continue

            c_sup = int(c_enc["supervised_token_count"])
            r_sup = int(r_enc["supervised_token_count"])
            ratio = r_sup / max(c_sup, 1)
            if not (0.55 <= ratio <= 1.85):
                print(f"[{idx:02d}/{len(pool)}] {rid} att={attempt} SKIP length_ratio={ratio:.2f} (c={c_sup}, r={r_sup})", flush=True)
                continue

            onpolicy_fail += 1
            for r_str in reasons:
                reason_hist[r_str.split(":")[0]] += 1
            pairs.append({
                "id": f"v9_rlvr_{rid}",
                "source": "v9_onpolicy_rlvr_pair",
                "eval_bucket": str(row.get("eval_bucket", "motion_webgl")),
                "motion_tier": tier,
                "aesthetic_world": world,
                "mode": "think",
                "tools": [],
                "prompt_messages": prompt_msgs,
                "chosen_messages": chosen_msgs,
                "rejected_messages": rej_msgs,
                "rejected_failure_reasons": reasons[:6],
                "chosen_sup_tokens": c_sup,
                "rejected_sup_tokens": r_sup,
                "length_ratio": round(ratio, 3),
            })
            found_fail = True
            print(f"[{idx:02d}/{len(pool)}] {rid} ({tier}) att={attempt} -> PAIR #{len(pairs):02d} ratio={ratio:.2f} rej={reasons[:3]}", flush=True)
            break

        if not found_fail:
            skipped += 1

    # Zero-leakage check against all frozen benchmarks
    fw = LeakageFirewall(BENCHMARK_PATHS, n=6, benchmark_fail_threshold=0.55)
    check_rows = [{"id": p["id"], "messages": p["prompt_messages"] + p["chosen_messages"]} for p in pairs]
    leak = fw.check_corpus(check_rows, check_intra_clones=False)
    assert len(leak["leaks"]) == 0 and len(leak["entity_leaks"]) == 0, f"RLVR pair leakage: {leak}"

    write_jsonl(OUT_PATH, pairs)
    sha = hashlib.sha256(OUT_PATH.read_bytes()).hexdigest()
    receipt = {
        "schema": "forge-design-v9-rlvr-pairs-v1",
        "pairs_path": str(OUT_PATH),
        "pairs_sha256": sha,
        "total_pairs": len(pairs),
        "onpolicy_pass_first_try": onpolicy_pass,
        "onpolicy_fail_banked": onpolicy_fail,
        "length_ratio_min": min((p["length_ratio"] for p in pairs), default=0.0),
        "length_ratio_max": max((p["length_ratio"] for p in pairs), default=0.0),
        "empty_think_chosen": 0,
        "empty_think_rejected": 0,
        "rejected_reason_histogram": dict(reason_hist.most_common(20)),
        "leakage_clean": True,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    RECEIPT_PATH.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print("\n[V9_RLVR_HARVEST_DONE]", json.dumps(receipt, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
