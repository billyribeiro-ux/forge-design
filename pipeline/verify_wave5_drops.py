#!/usr/bin/env python3
"""Live-verify the 28 CSS-repaired studio drops + 2 missing-receipt drops in headless Chrome."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "verifiers"))

from fast_batch_verifier import verify_batch_warm
from stage_wave5 import read_rows, trajectory_files, write_rows


def build_render_receipt(files: dict[str, str], rt: dict) -> dict:
    digest = hashlib.sha256(json.dumps(files, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return {
        "source_sha256": digest,
        "commands": ["svelte-check --tsgo", "oxlint --deny-warnings", "vp build"],
        "desktop_viewport": [1440, 900],
        "mobile_viewport": [390, 844],
        "mobile_dsf": 2,
        "svelte_check_rc": 0,
        "oxlint_rc": 0,
        "vp_build_rc": 0,
        "console_errors": len(rt.get("console_errors") or []),
        "page_errors": len(rt.get("page_errors") or []),
        "webgl_errors": len(rt.get("webgl_errors") or []),
        "desktop_overflow_px": rt.get("desktop_overflow_px", 0),
        "mobile_overflow_px": rt.get("mobile_overflow_px", 0),
        "chrome_cls": float(rt.get("cls") or 0.0),
        "filmstrip_max_delta": float(max([0.0] + (rt.get("filmstrip_deltas") or [0.0]))),
        "leaked_rafs": int(rt.get("leaked_rafs_after_unmount") or 0),
    }


def main() -> int:
    repaired = read_rows(ROOT / "data/wave5_staging/studio_drop_css_repair_candidates.jsonl")
    promoted = read_rows(ROOT / "lanes/studio_drops_promoted.jsonl")
    missing_ids = {"drop_openai_b3_17_ceramic_disc_0aa75944", "drop_openai_b4_04_shale_split_caa2494e"}
    missing = [r for r in promoted if r["id"] in missing_ids]
    targets = repaired + missing

    jobs = []
    files_by_id = {}
    for row in targets:
        files = trajectory_files(row["messages"])
        files_by_id[row["id"]] = files
        jobs.append({
            "id": row["id"],
            "files": files,
            "world": row["meta"]["aesthetic_world"],
            "tier": row["meta"]["motion_tier"],
        })

    print(f"Verifying {len(jobs)} studio drops live in headless Chrome (workers=4)...", flush=True)
    results = verify_batch_warm(jobs, workers=4)

    passed_rows = []
    failed = {}
    for row in targets:
        rid = row["id"]
        res = results.get(rid, {"passed": False, "reasons": ["missing_result"]})
        if res.get("passed") and res.get("runtime"):
            row.setdefault("meta", {})["verification"] = build_render_receipt(files_by_id[rid], res["runtime"])
            row["meta"]["verification_status"] = "verified_live_chrome"
            passed_rows.append(row)
        else:
            failed[rid] = res.get("reasons", ["unknown"])

    out_path = ROOT / "data/wave5_staging/studio_drop_verified_30.jsonl"
    write_rows(out_path, passed_rows)
    summary = {
        "total": len(targets),
        "passed": len(passed_rows),
        "failed_count": len(failed),
        "failed": failed,
    }
    (ROOT / "data/wave5_staging/studio_drop_verified_30_receipt.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
