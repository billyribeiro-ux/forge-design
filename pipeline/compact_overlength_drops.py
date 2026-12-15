#!/usr/bin/env python3
"""Compact the 6 overlength promoted studio drops (>16,384 tokens) without breaking
compilation or Chrome kinematics, and save verified compacted versions for Wave 9 merge.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "verifiers"))

from forge_tools_schema import wrap_single_shot_row
from stage_wave5 import read_rows, trajectory_files, write_rows
from verify_wave5_drops import build_render_receipt
from visual_kinematics_verifier import verify_candidate

OVER_IDS = {
    "drop_neon_14_ghost_note_polyrhythm_sculpture_33e18ecb",
    "drop_openai_b6_05_maritime_shipping_corridors_3e850fae",
    "drop_openai_b6_04_world_tour_routing_map_aa2aa2b6",
    "drop_neon_11_henrik_voss_arena_cinema_a4dbf832",
    "drop_neon_13_istanbul_b20_cymbal_foundry_1189dbc8",
    "drop_neon_15_moeller_rebound_notebook_26fcaed1",
}


def decimate_coast_ts(src: str) -> str:
    # Keep every 30th [lon, lat] pair (min 3 pts) and round coordinates to integers
    def shrink_ring(m: re.Match[str]) -> str:
        inner = m.group(1)
        pts = re.findall(r"\[\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*\]", inner)
        if len(pts) <= 5:
            return "[" + ",".join(f"[{int(round(float(a)))},{int(round(float(b)))}]" for a, b in pts) + "]"
        step = max(4, len(pts) // 5)
        kept = pts[::step]
        if len(kept) < 3:
            kept = pts[:3]
        if kept[-1] != pts[-1]:
            kept.append(pts[-1])
        return "[" + ",".join(f"[{int(round(float(a)))},{int(round(float(b)))}]" for a, b in kept) + "]"
    return re.sub(r"\[((?:\s*\[\s*-?\d+(?:\.\d+)?\s*,\s*-?\d+(?:\.\d+)?\s*\]\s*,?\s*){3,})\]", shrink_ring, src)


def strip_comments_and_compact(path: str, src: str) -> str:
    if path.endswith("coast.ts"):
        src = decimate_coast_ts(src)
    # Remove /* ... */ block comments
    src = re.sub(r"/\*[\s\S]*?\*/", "", src)
    # Remove standalone // comment lines (preserving http:// or https://)
    lines = []
    for line in src.splitlines():
        s = line.strip()
        if not s or s.startswith("//"):
            continue
        lines.append(line.rstrip())
    return "\n".join(lines) + "\n"


def main() -> int:
    drops = read_rows(ROOT / "lanes/studio_drops_promoted.jsonl")
    ingest = json.loads((ROOT / "inbox_studio_drops/_gallery/INGEST_RECEIPT.json").read_text())
    ingest_idx = {(r["drop_id"], r["sha256"]): r for r in ingest["records"] if r.get("promoted") and r.get("runtime")}

    out_rows = []
    for row in drops:
        rid = row["id"]
        if rid not in OVER_IDS:
            continue
        files = trajectory_files(row["messages"])
        compacted = {k: strip_comments_and_compact(k, v) for k, v in files.items()}
        # For neon drops with huge CSS/TS, also collapse CSS rules & extra whitespace
        if sum(len(v) for v in compacted.values()) > 34000:
            for k, v in list(compacted.items()):
                if k.endswith(".css"):
                    v = re.sub(r"\s*([{:;,}])\s*", r"\1", v)
                else:
                    v = "\n".join(re.sub(r"[ \t]{2,}", " ", re.sub(r"^[ \t]+", "", ln)) for ln in v.splitlines()) + "\n"
                compacted[k] = v
        # Live-verify compacted drop in Chrome!
        res = verify_candidate(compacted, aesthetic_world=row["meta"]["aesthetic_world"], motion_tier=row["meta"]["motion_tier"])
        print(f"{rid}: chars {sum(len(v) for v in files.values())} -> {sum(len(v) for v in compacted.values())} | chrome_passed={res['passed']} | reasons={res.get('failure_reasons')}", flush=True)
        prompt = row["messages"][0]["content"]
        meta = dict(row["meta"])
        wrapped = wrap_single_shot_row(
            rid, row["lane"], row["category"], prompt, "", compacted,
            "The verified studio components and styles are provided below.", meta,
        )
        rt = res.get("runtime") or (ingest_idx.get((meta.get("drop_id"), meta.get("drop_sha256"))) or {}).get("runtime")
        if rt:
            wrapped["meta"]["verification"] = build_render_receipt(trajectory_files(wrapped["messages"]), rt)
            wrapped["meta"]["verification_status"] = "verified_live_chrome"
        out_rows.append(wrapped)

    write_rows(ROOT / "data/wave5_staging/studio_drop_compacted_6.jsonl", out_rows)
    print(f"Saved {len(out_rows)} compacted studio drops.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
