#!/usr/bin/env python3
"""Fast 10-Prompt Canary Evaluation Gate for Forge-Design-27B (`release_v7`).

Runs 10 unseen, high-diversity prompts (`evals/canary_10.jsonl`, 0 overlap with all 60 frozen
benchmarks) against a live oMLX endpoint with locked sampling (`min_p=0.0`), verifies every output
via `SAKAE_LOCK.json` + `visual_kinematics_verifier.verify_candidate`, and checks `>= 8/10` pass
in ~10 minutes BEFORE launching the full 60-prompt promotion suite.

Supports `--dry-run` for CPU-only schema & zero-leakage verification.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
CANARY_PATH = ROOT / "evals" / "canary_10.jsonl"
BENCHMARK_PATHS = [
    ROOT / "evals" / "arena_briefs_20.jsonl",
    ROOT / "evals" / "arena_enterprise_20.jsonl",
    ROOT / "evals" / "motion_filmstrip_bench_20.jsonl",
]

for p in (str(ROOT / "evals"), str(ROOT / "verifiers")):
    if p not in sys.path:
        sys.path.insert(0, p)

from design_promotion_gate_v2 import load_sakae_policy_lock, scan_outputs_against_sakae_lock  # noqa: E402
from leakage_firewall import jaccard, word_ngrams  # noqa: E402
from run_promotion_suite import SYSTEM_PROMPT, call_omlx, extract_files  # noqa: E402
from visual_kinematics_verifier import verify_candidate  # noqa: E402


def check_canary_leakage(canary_rows: list[dict[str, Any]]) -> dict[str, Any]:
    bench_texts: list[tuple[str, str]] = []
    for bp in BENCHMARK_PATHS:
        for line in bp.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            txt = str(r.get("prompt") or r.get("brief") or "")
            bench_texts.append((f"{bp.name}:{r.get('id')}", txt))

    max_j = 0.0
    hits: list[dict[str, Any]] = []
    for cr in canary_rows:
        cp = str(cr["prompt"])
        for n in (1, 3, 5):
            cg = word_ngrams(cp, n)
            for bid, bt in bench_texts:
                bg = word_ngrams(bt, n)
                j = jaccard(cg, bg)
                if n == 5 and j > max_j:
                    max_j = j
                if j >= 0.65:
                    hits.append({"canary_id": cr["id"], "bench_id": bid, "ngram": n, "jaccard": round(j, 4)})
    return {
        "canary_count": len(canary_rows),
        "benchmarks_checked": len(bench_texts),
        "max_5gram_jaccard": round(max_j, 4),
        "leakage_hits": hits,
        "passed": len(hits) == 0,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--canary-file", type=Path, default=CANARY_PATH)
    ap.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    ap.add_argument("--model", default="forge-design-27b-v7-6bit-mtp-vision")
    ap.add_argument("--min-pass", type=int, default=8)
    ap.add_argument("--out-file", type=Path, default=ROOT / "data" / "release_v7" / "canary_10_receipt.json")
    ap.add_argument("--dry-run", action="store_true", help="CPU-only schema and zero-leakage check")
    args = ap.parse_args()

    rows = [json.loads(l) for l in args.canary_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(rows) == 10, f"Expected 10 canary prompts, got {len(rows)}"

    leak = check_canary_leakage(rows)
    if not leak["passed"]:
        print("[CANARY_LEAKAGE_FAIL]", json.dumps(leak, indent=2), flush=True)
        return 1

    if args.dry_run:
        print("[CANARY_10_DRY_RUN_OK]", json.dumps({"schema": "forge-design-v7-canary10-dry-run-v1", **leak}, indent=2), flush=True)
        return 0

    sakae_lock = load_sakae_policy_lock()
    t0 = time.perf_counter()
    results: list[dict[str, Any]] = []
    passed_count = 0

    for idx, row in enumerate(rows, 1):
        cid = row["id"]
        tier = str(row.get("tier", "T2"))
        prompt = str(row["prompt"])
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ]
        resp = call_omlx(args.base_url, args.model, messages, max_tokens=4096, temperature=0.6, top_p=0.95)
        content = resp["choices"][0]["message"].get("content") or ""
        files = extract_files(content)
        sakae_hits = scan_outputs_against_sakae_lock([content], sakae_lock)

        v_res: dict[str, Any] | None = None
        if "src/App.svelte" not in files:
            v_ok = False
            reasons = ["missing_src_app_svelte"]
        else:
            with tempfile.TemporaryDirectory(prefix=f"canary_{cid}_") as td:
                v_res = verify_candidate(files, aesthetic_world=row.get("world"), motion_tier=tier, save_artifacts_dir=td)
                v_ok = bool(v_res.get("passed")) and len(sakae_hits) == 0
                reasons = list(v_res.get("failure_reasons") or [])
                if sakae_hits:
                    reasons.extend(sakae_hits)

        if v_ok:
            passed_count += 1
        item_rec: dict[str, Any] = {
            "id": cid,
            "tier": tier,
            "passed": v_ok,
            "sakae_violations": sakae_hits,
            "failure_reasons": reasons,
            "elapsed_s": resp.get("_client_elapsed_s"),
        }
        if not v_ok and v_res is not None:
            sc = v_res.get("static_checks") or {}
            if "svelte_check" in sc and not sc["svelte_check"].get("ok", True):
                item_rec["svelte_check_stderr"] = str(sc["svelte_check"].get("stderr") or "")[-500:]
            if "oxlint" in sc and not sc["oxlint"].get("ok", True):
                item_rec["oxlint_stderr"] = str(sc["oxlint"].get("stderr") or "")[-500:]
            if "vite_build" in sc and not sc["vite_build"].get("ok", True):
                item_rec["vite_build_stderr"] = str(sc["vite_build"].get("stderr") or "")[-500:]
            rt = v_res.get("runtime")
            if isinstance(rt, dict):
                item_rec["runtime_diag"] = {
                    "delta_time": rt.get("delta_time"),
                    "delta_pointer": rt.get("delta_pointer"),
                    "min_canvas_host_coverage": rt.get("min_canvas_host_coverage"),
                    "leaked_rafs_after_unmount": rt.get("leaked_rafs_after_unmount"),
                    "console_errors": rt.get("console_errors"),
                    "page_errors": rt.get("page_errors"),
                    "webgl_errors": rt.get("webgl_errors"),
                    "apca_lc_body": rt.get("apca_lc_body"),
                }
        results.append(item_rec)
        print(f"[{idx:02d}/10] {cid} ({tier}) -> {'PASS' if v_ok else 'FAIL'} {reasons[:3]}", flush=True)

    receipt = {
        "schema": "forge-design-v7-canary10-v1",
        "model": args.model,
        "passed": passed_count,
        "total": len(rows),
        "min_pass_required": args.min_pass,
        "canary_gate_passed": passed_count >= args.min_pass,
        "leakage_check": leak,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "results": results,
    }
    args.out_file.parent.mkdir(parents=True, exist_ok=True)
    args.out_file.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(f"\n[CANARY_10_DONE] {passed_count}/{len(rows)} passed (required >= {args.min_pass})", flush=True)
    return 0 if passed_count >= args.min_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
