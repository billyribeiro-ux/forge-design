#!/usr/bin/env python3
"""Parallel Mac Verifier for On-Policy STaR Rollouts (Move 1 PASS + Move 2 On-Policy Pairs).

Runs exact unweakened SAKAE_LOCK + visual_kinematics_verifier.py (svelte-check --tsgo
+ vp lint --deny-warnings + vp build + dual-viewport Playwright kinematics) across
parallel CPU workers, emitting:
  1. --out-pass  : 100%-live-verified on-policy PASS SFT rows (1 best PASS per prompt)
  2. --out-pairs : 100%-true-on-policy (PASS, FAIL) pairs on identical prompts for Move 2 RLVR
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path("/Users/billyribeiro/forge-design-27b")
sys.path.insert(0, str(ROOT / "evals"))
sys.path.insert(0, str(ROOT / "verifiers"))

import run_canary_10 as rc  # noqa: E402
from visual_kinematics_verifier import verify_candidate  # noqa: E402


def verify_rollout(item: dict[str, Any], lock: dict[str, Any]) -> dict[str, Any]:
    rc_txt = (item.get("reasoning_content") or "").strip()
    content = (item.get("content") or "").strip()
    if len(rc_txt) < 50:
        return {"item": item, "passed": False, "reasons": [f"short_or_empty_think:{len(rc_txt)}"]}
    sakae_hits = rc.scan_outputs_against_sakae_lock([content], lock)
    if sakae_hits:
        return {"item": item, "passed": False, "reasons": sakae_hits}
    files = rc.extract_files(content)
    if "src/App.svelte" not in files or len(files) != 1:
        return {"item": item, "passed": False, "reasons": ["missing_or_multi_file"]}
    with tempfile.TemporaryDirectory(prefix="star_mac_v_") as td:
        v = verify_candidate(files, motion_tier=item["tier"], save_artifacts_dir=td)
    return {
        "item": item,
        "passed": bool(v.get("passed")),
        "reasons": list(v.get("failure_reasons") or []),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--in-file", type=Path, required=True)
    ap.add_argument("--out-pass", type=Path, required=True)
    ap.add_argument("--out-pairs", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    lock = rc.load_sakae_policy_lock()
    rollouts = [json.loads(l) for l in args.in_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    print(f"[VERIFY_STAR] Verifying {len(rollouts)} on-policy rollouts with {args.workers} parallel workers...", flush=True)

    t0 = time.perf_counter()
    by_pid: dict[str, list[dict[str, Any]]] = defaultdict(list)
    done = 0
    raw_pass = 0
    fail_reasons: Counter[str] = Counter()

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(verify_rollout, r, lock) for r in rollouts]
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            done += 1
            it = res["item"]
            by_pid[it["id"]].append(res)
            if res["passed"]:
                raw_pass += 1
            else:
                for rr in res["reasons"][:2]:
                    fail_reasons[str(rr)] += 1
            if done % 10 == 0 or done == len(rollouts):
                print(
                    f"[VERIFY_STAR {done:03d}/{len(rollouts)}] raw_pass={raw_pass}/{done} "
                    f"({100.0*raw_pass/done:.1f}%) elapsed={time.perf_counter()-t0:.0f}s",
                    flush=True,
                )

    pass_rows: list[dict[str, Any]] = []
    pair_rows: list[dict[str, Any]] = []
    pass_tiers: Counter[str] = Counter()
    pair_tiers: Counter[str] = Counter()

    for pid, results in sorted(by_pid.items()):
        passes = [r for r in results if r["passed"]]
        fails = [r for r in results if not r["passed"] and len((r["item"].get("reasoning_content") or "").strip()) >= 50]
        if passes:
            best = passes[0]["item"]
            tier = best["tier"]
            bucket = "enterprise_editorial" if tier in ("T0", "T1") else "motion_webgl"
            pass_rows.append(
                {
                    "id": f"v9_star_ep075_{pid}",
                    "source": "v9_star_r1_ep075_onpolicy",
                    "tier": tier,
                    "eval_bucket": bucket,
                    "images": [],
                    "messages": [
                        {"role": "system", "content": best["system"]},
                        {"role": "user", "content": best["prompt"]},
                        {
                            "role": "assistant",
                            "reasoning_content": best["reasoning_content"],
                            "content": best["content"],
                        },
                    ],
                }
            )
            pass_tiers[tier] += 1
            if fails:
                rej = fails[0]
                rej_item = rej["item"]
                c_len = max(len(best["content"]), 1)
                r_len = max(len(rej_item["content"]), 1)
                pair_rows.append(
                    {
                        "id": f"v9_onpolicy_pair_{pid}",
                        "source": "v9_ep075_true_onpolicy_pair",
                        "tier": tier,
                        "world": pid,
                        "mode": "onpolicy_same_prompt",
                        "length_ratio": round(r_len / c_len, 3),
                        "rejected_reasons": rej["reasons"],
                        "prompt_messages": [
                            {"role": "system", "content": best["system"]},
                            {"role": "user", "content": best["prompt"]},
                        ],
                        "chosen_messages": [
                            {
                                "role": "assistant",
                                "reasoning_content": best["reasoning_content"],
                                "content": best["content"],
                            }
                        ],
                        "rejected_messages": [
                            {
                                "role": "assistant",
                                "reasoning_content": rej_item["reasoning_content"],
                                "content": rej_item["content"],
                            }
                        ],
                    }
                )
                pair_tiers[tier] += 1

    args.out_pass.parent.mkdir(parents=True, exist_ok=True)
    with args.out_pass.open("w", encoding="utf-8") as fh:
        for r in pass_rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    args.out_pairs.parent.mkdir(parents=True, exist_ok=True)
    with args.out_pairs.open("w", encoding="utf-8") as fh:
        for r in pair_rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(f"\n[VERIFY_STAR_DONE] elapsed={time.perf_counter()-t0:.1f}s")
    print(f"  raw_rollouts_passed : {raw_pass}/{len(rollouts)} ({100.0*raw_pass/max(len(rollouts),1):.1f}%)")
    print(f"  unique_pass_prompts : {len(pass_rows)}/{len(by_pid)} tiers={dict(pass_tiers)} -> {args.out_pass}")
    print(f"  onpolicy_pairs      : {len(pair_rows)} tiers={dict(pair_tiers)} -> {args.out_pairs}")
    print(f"  top_fail_reasons    : {fail_reasons.most_common(8)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
