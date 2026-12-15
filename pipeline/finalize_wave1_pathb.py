#!/usr/bin/env python3
"""Finalize Path B Wave 1 Corpus: Merge all verified offline studio buckets + Plan Mode +
Studio Drops into canonical `lanes/d{1,2,3,4,5,7}_*/rows.jsonl`, run final global
leakage/hygiene/sandbox audit, and emit `WAVE1_RECEIPT.json`.
"""
from __future__ import annotations

import datetime
import glob
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
sys.path.insert(0, str(ROOT / "verifiers"))
sys.path.insert(0, str(ROOT / "pipeline"))

from run_wave1 import LANE_DIR_MAP, _build_leakage_firewall  # noqa: E402


def finalize() -> dict[str, Any]:
    by_lane: dict[str, list[dict[str, Any]]] = {k: [] for k in LANE_DIR_MAP}
    seen_ids: set[str] = set()

    bucket_files = [
        ROOT / "lanes" / "d7_plan_mode_multi_route" / "plan_mode.jsonl",
        ROOT / "data" / "wave1_buckets" / "bucket_patterns_legacy.jsonl",
        ROOT / "data" / "wave1_buckets" / "bucket_studio_atlas.jsonl",
        ROOT / "data" / "wave1_buckets" / "bucket_atlas_ts_glsl.jsonl",
        ROOT / "data" / "wave1_buckets" / "bucket_skills_multiroute.jsonl",
        ROOT / "lanes" / "studio_drops_promoted.jsonl",
    ]
    for bf in bucket_files:
        if not bf.is_file():
            continue
        for line in bf.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            rid = str(row.get("id"))
            lane = str(row.get("lane", "D1")).upper()
            if lane not in by_lane or rid in seen_ids:
                continue
            seen_ids.add(rid)
            by_lane[lane].append(row)

    leak_fw = _build_leakage_firewall()
    all_rows = [r for rs in by_lane.values() for r in rs]
    leak_res = leak_fw.check_corpus(all_rows, check_intra_clones=False)
    assert leak_res["passed"], f"Global leakage audit FAILED: leaks={len(leak_res['leaks'])}, entity_leaks={len(leak_res['entity_leaks'])}"

    lane_reports: dict[str, Any] = {}
    for lane, rows in by_lane.items():
        ldir = ROOT / "lanes" / LANE_DIR_MAP[lane]
        ldir.mkdir(parents=True, exist_ok=True)
        out_p = ldir / "rows.jsonl"
        with out_p.open("w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        light_n = sum(1 for r in rows if r.get("meta", {}).get("mode") == "light")
        dark_n = sum(1 for r in rows if r.get("meta", {}).get("mode") == "dark")
        ag_n = sum(1 for r in rows if r.get("interaction_mode") == "agentic_tool_loop")
        si_n = sum(1 for r in rows if r.get("interaction_mode") == "single_shot")
        pl_n = sum(1 for r in rows if r.get("interaction_mode") == "plan_mode_readonly")
        slops = [r["meta"]["dinov2_slop_sim"] for r in rows if isinstance(r.get("meta", {}).get("dinov2_slop_sim"), (int, float))]
        intras = [r["meta"]["dinov2_intra_sim"] for r in rows if isinstance(r.get("meta", {}).get("dinov2_intra_sim"), (int, float))]
        sources: dict[str, int] = {}
        for r in rows:
            s = str(r.get("meta", {}).get("source", "unknown"))
            sources[s] = sources.get(s, 0) + 1
        rep = {
            "lane": lane,
            "count": len(rows),
            "light": light_n,
            "dark": dark_n,
            "agentic": ag_n,
            "single_shot": si_n,
            "plan_mode": pl_n,
            "sources": sources,
            "max_slop_sim": round(max(slops), 4) if slops else None,
            "max_intra_sim": round(max(intras), 4) if intras else None,
            "rows_sha256": hashlib.sha256(out_p.read_bytes()).hexdigest(),
        }
        (ldir / "LANE_REPORT.json").write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        lane_reports[lane] = rep

    nm = ROOT / "sandbox_v2" / "node_modules"
    dangling = [e.name for e in nm.iterdir() if e.is_symlink() and ("/tmp/" in os.readlink(e) or not e.exists())]
    pycs = list(ROOT.rglob("*.pyc")) + list(ROOT.rglob("__pycache__"))
    tmp_left = glob.glob("/tmp/forge_design_w1_worker_*") + glob.glob("/tmp/w1_*")

    receipt = {
        "wave": "wave1_path_b_offline_real_studio",
        "status": "PASSED" if (not dangling and not pycs and not tmp_left) else "CHECK_HYGIENE",
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "cu_spent": 0.0,
        "external_api_cost_usd": 0.0,
        "total_rows": len(all_rows),
        "global_leakage_audit": {
            "passed": leak_res["passed"],
            "benchmark_entries_indexed": leak_res["benchmark_entries_loaded"],
            "leaks": len(leak_res["leaks"]),
            "entity_leaks": len(leak_res["entity_leaks"]),
        },
        "hygiene_audit": {
            "sandbox_dangling_symlinks": len(dangling),
            "pycache_count": len(pycs),
            "tmp_leftovers": len(tmp_left),
        },
        "lanes": lane_reports,
    }
    out_r = ROOT / "WAVE1_RECEIPT.json"
    out_r.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(f"=== WAVE 1 PATH B SEALED: {len(all_rows)} verified real-studio rows | $0 API | 0 CU ===")
    for l, rep in lane_reports.items():
        print(f"  {l}: {rep['count']:4d} rows | L/D={rep['light']}/{rep['dark']} | Ag/Si/Pl={rep['agentic']}/{rep['single_shot']}/{rep['plan_mode']} | max_slop={rep['max_slop_sim']} | sources={rep['sources']}")
    return receipt


if __name__ == "__main__":
    finalize()
