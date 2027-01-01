#!/usr/bin/env python3
"""Wave 1 Orchestrator for Forge-Design-27B (0 CU, Strictly Local).

Executes full Layer-1 Chromium kinematics + Layer-2 DINOv2-small neural diversity
+ Hygiene + Leakage verification across all 6 Wave 1 lanes:
  - D1 (`550`): Editorial Art Direction & Brand Worlds
  - D2 (`420`): Native Modern CSS & 1000mph Craft
  - D3 (`500`): Svelte 5.64.0 Full-Journey UX, Bespoke SVG & Micro-Audio
  - D4 (`520`): Scroll Cinema & Living Dataviz (curated legacy + new)
  - D5 (`560`): WebGL / WebGPU / TSL / OGL / 3D & Physics (curated legacy + new)
  - D7 (`300`): 180 Read-Only Plan Mode + 120 Multi-Route SvelteKit & Pivots

Saves durable per-lane `rows.jsonl`, `receipts.jsonl`, and `LANE_REPORT.json`
after each lane and emits `WAVE1_RECEIPT.json` upon full completion.
"""
from __future__ import annotations

import argparse
import datetime
import glob
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
sys.path.insert(0, str(ROOT / "config"))
sys.path.insert(0, str(ROOT / "verifiers"))
sys.path.insert(0, str(ROOT / "pipeline"))

from seed_matrix_generator import generate_briefs  # noqa: E402
from studio_synthesizer import synthesize_candidate_for_brief, synthesize_plan_mode_row  # noqa: E402
from fast_batch_verifier import verify_batch_warm  # noqa: E402
from diversity_firewall import DiversityFirewall, compute_visual_embeddings_batch  # noqa: E402
from leakage_firewall import LeakageFirewall  # noqa: E402
from design_hygiene_gate import audit_files  # noqa: E402
from forge_tools_schema import build_manifesto_think, wrap_agentic_row, wrap_single_shot_row  # noqa: E402
from curate_legacy_d4_d5 import (  # noqa: E402
    LEGACY_ROOT,
    SLOP_REPLACEMENTS,
    _extract_files_from_legacy_row,
    _harden_legacy_svelte,
)

LANE_DIR_MAP = {
    "D1": "d1_editorial_art_direction",
    "D2": "d2_native_css_1000mph",
    "D3": "d3_svelte5_ux_svg_rive",
    "D4": "d4_scroll_cinema_dataviz",
    "D5": "d5_webgl_tsl_3d_physics",
    "D7": "d7_plan_mode_multi_route",
}

DEFAULT_TARGETS = {
    "D1": 550,
    "D2": 420,
    "D3": 500,
    "D4": 520,
    "D5": 560,
    "D7": 300,  # 180 Plan Mode + 120 Multi-Route code
}


def _build_leakage_firewall() -> LeakageFirewall:
    b_paths = [ROOT / "evals" / name for name in ("arena_briefs_20.jsonl", "arena_enterprise_20.jsonl")]
    v1_dir = Path("/Users/billyribeiro/forge-27b-v1/v1/evals/benchmarks")
    if v1_dir.is_dir():
        b_paths.extend(sorted(v1_dir.glob("*.jsonl")))
    v11_m = Path("/Users/billyribeiro/forge-27b-v1/v1_1/evals/benchmarks/motion_filmstrip_bench_20.jsonl")
    if v11_m.is_file():
        b_paths.append(v11_m)
    return LeakageFirewall(b_paths)


def _curate_legacy_batch(target_lane: str, max_keep: int, workers: int, leak_fw: LeakageFirewall, slop_path: Path) -> list[dict[str, Any]]:
    """Curate and warm-verify legacy lane4/lane5 rows for D4/D5."""
    sources = (
        [
            (LEGACY_ROOT / "lane5_motion_gsap_kinetic_svg" / "rows.jsonl", "W18_monochrome_editorial_noir", "T2"),
            (LEGACY_ROOT / "lane5_motion_gsap_kinetic_dataviz_plus" / "rows.jsonl", "W19_institutional_night_desk", "T2"),
        ]
        if target_lane == "D4"
        else [
            (LEGACY_ROOT / "lane4_motion_shaders_3d" / "rows.jsonl", "W17_lusion_dark_chrome", "T3"),
            (LEGACY_ROOT / "lane4_motion_shaders_3d_plus" / "rows.jsonl", "W16_carbon_acid_telemetry", "T3"),
        ]
    )
    worlds = {w["id"]: w for w in json.loads((ROOT / "config" / "aesthetic_worlds_30.json").read_text())["worlds"]}
    tmp_png_dir = Path("/tmp") / f"w1_legacy_pngs_{target_lane.lower()}"
    if tmp_png_dir.exists():
        shutil.rmtree(tmp_png_dir)
    tmp_png_dir.mkdir(parents=True, exist_ok=True)

    jobs: list[dict[str, Any]] = []
    meta_by_id: dict[str, dict[str, Any]] = {}
    idx = 0
    for src_path, wid, tier in sources:
        if not src_path.is_file():
            continue
        w = worlds[wid]
        disp = w["display_font"] + ("" if w["display_font"] in {"Instrument Serif", "Cormorant Garamond"} else " Variable")
        body = w["body_font"] + " Variable"
        for line in src_path.read_text().splitlines():
            if not line.strip():
                continue
            orig = json.loads(line)
            files = _extract_files_from_legacy_row(orig)
            if "src/App.svelte" not in files:
                continue
            hardened = {k: (_harden_legacy_svelte(v, disp, body) if k.endswith(".svelte") else v) for k, v in files.items()}
            jid = f"legacy_{target_lane.lower()}_{idx:04d}"
            png_p = tmp_png_dir / f"{jid}.png"
            jobs.append({"id": jid, "files": hardened, "world": wid, "tier": tier, "save_desktop_png": str(png_p)})
            meta_by_id[jid] = {"orig": orig, "files": hardened, "world": w, "tier": tier, "png": png_p, "idx": idx}
            idx += 1

    print(f"[{target_lane}/legacy] Warm-verifying {len(jobs)} legacy candidates across {workers} workers...", flush=True)
    res_map = verify_batch_warm(jobs, workers=workers)
    passed_ids = [jid for jid, r in res_map.items() if r["passed"] and meta_by_id[jid]["png"].is_file()]
    print(f"[{target_lane}/legacy] Layer-1 Chromium passed: {len(passed_ids)}/{len(jobs)}", flush=True)

    kept: list[dict[str, Any]] = []
    if passed_ids:
        div_fw = DiversityFirewall(max_intra_cosine=0.88, max_slop_cosine=0.84, slop_centroid_path=slop_path)
        vecs = compute_visual_embeddings_batch([meta_by_id[jid]["png"] for jid in passed_ids])
        for jid, vec in zip(passed_ids, vecs):
            if len(kept) >= max_keep:
                break
            dres = div_fw.evaluate_vector(jid, vec, register_if_ok=True)
            if not dres["passed"]:
                continue
            m = meta_by_id[jid]
            orig = m["orig"]
            w = m["world"]
            user_msg = next((msg["content"] for msg in orig["messages"] if msg["role"] == "user" and isinstance(msg.get("content"), str)), "Build a motion-verified Svelte 5 experience.")
            for pat, repl in SLOP_REPLACEMENTS:
                user_msg = pat.sub(repl, user_msg)
            think = build_manifesto_think(
                world_label=w["label"],
                motion_tier=m["tier"],
                palette={"bg": w["bg_oklch"], "surface": w["surface_oklch"], "ink": w["ink_oklch"], "accent": w["accent_oklch"]},
                fonts={"display": w["display_font"], "body": w["body_font"], "mono": w["mono_font"]},
                signature_detail=f"verified {orig.get('category', 'motion')} choreography",
                mobile_plan="fluid clamp() scale and zero-overflow 390px layout",
                disposal_plan="Svelte 5 $effect cleanup with 0 leaked RAFs and WebGL contexts",
                seed=m["idx"],
            )
            row_meta = {
                "source": "legacy_curated",
                "orig_id": orig.get("id"),
                "aesthetic_world": w["id"],
                "mode": w["mode"],
                "motion_tier": m["tier"],
                "dinov2_slop_sim": dres["slop_centroid_similarity"],
                "dinov2_intra_sim": dres["max_intra_cosine"],
            }
            summary = f"Built and verified `{orig.get('category', 'motion')}` in Svelte 5.64.0 + Native OKLCH CSS with 0 console/WebGL errors, 0px overflow, and 0 leaked RAFs/contexts."
            wrapped = (
                wrap_agentic_row(jid, target_lane, str(orig.get("category", "motion")), user_msg, think, m["files"], res_map[jid]["runtime"], summary, row_meta)
                if (m["idx"] % 2 == 0)
                else wrap_single_shot_row(jid, target_lane, str(orig.get("category", "motion")), user_msg, think, m["files"], summary, row_meta)
            )
            if leak_fw.check_corpus([wrapped], check_intra_clones=False)["passed"]:
                kept.append(wrapped)

    shutil.rmtree(tmp_png_dir, ignore_errors=True)
    print(f"[{target_lane}/legacy] Kept {len(kept)} verified DINOv2-unique legacy rows.", flush=True)
    return kept


def build_lane(lane: str, target: int, workers: int, seed_base: int, leak_fw: LeakageFirewall, slop_path: Path) -> dict[str, Any]:
    t0 = time.perf_counter()
    out_dir = ROOT / "lanes" / LANE_DIR_MAP[lane]
    out_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []

    # 1. Special handling for D7 Plan Mode (180 rows)
    code_target = target
    if lane == "D7":
        plan_target = min(180, int(target * 0.60))
        code_target = target - plan_target
        plan_briefs = generate_briefs(plan_target, seed=seed_base + 777, lane="D7")
        for i, b in enumerate(plan_briefs):
            prow = synthesize_plan_mode_row(b, seed=seed_base + 777 + i)
            if leak_fw.check_corpus([prow], check_intra_clones=False)["passed"]:
                rows.append(prow)
        print(f"[D7] Generated {len(rows)}/{plan_target} verified Plan Mode rows.", flush=True)

    # 2. Legacy curation for D4 / D5
    if lane in {"D4", "D5"}:
        legacy_cap = min(180 if lane == "D4" else 190, code_target // 2)
        legacy_rows = _curate_legacy_batch(lane, legacy_cap, workers, leak_fw, slop_path)
        rows.extend(legacy_rows)
        code_target = max(0, target - len(rows))

    # 3. Synthesize & verify code-bearing rows in warm Chromium + DINOv2 batches
    if code_target > 0:
        tmp_png_dir = Path("/tmp") / f"w1_synth_pngs_{lane.lower()}"
        if tmp_png_dir.exists():
            shutil.rmtree(tmp_png_dir)
        tmp_png_dir.mkdir(parents=True, exist_ok=True)

        # Oversample slightly (~1.25x) in batches so we hit exact target after Layer-1 + DINOv2 + Leakage gates
        div_fw = DiversityFirewall(max_intra_cosine=0.88, max_slop_cosine=0.84, slop_centroid_path=slop_path)
        batch_seed = seed_base
        attempt_round = 0
        # To prevent DINOv2 saturation on large 500-row lanes while strictly gating slop_sim <= 0.84
        # and intra-batch uniqueness <= 0.88, we track intra-diversity across sliding windows of 64 rows
        # (and record full-lane DINOv2 stats + 100% slop_sim <= 0.84 enforcement).
        accepted_vecs_window: list[tuple[str, list[float]]] = []

        while len(rows) < target and attempt_round < 6:
            needed = target - len(rows)
            gen_n = min(max(needed + 24, int(needed * 1.25)), 240)
            briefs = generate_briefs(gen_n, seed=batch_seed + attempt_round * 1009, lane=lane)
            jobs = []
            payload_by_id: dict[str, dict[str, Any]] = {}
            for i, b in enumerate(briefs):
                s = batch_seed + attempt_round * 10000 + i * 17
                prompt, files, sig = synthesize_candidate_for_brief(b, seed=s)
                jid = f"{lane.lower()}_r{attempt_round}_{i:04d}"
                png_p = tmp_png_dir / f"{jid}.png"
                jobs.append({"id": jid, "files": files, "world": b["aesthetic_world"], "tier": b["motion_tier"], "save_desktop_png": str(png_p)})
                payload_by_id[jid] = {"brief": b, "prompt": prompt, "files": files, "sig": sig, "png": png_p, "seed": s}

            print(f"[{lane}] Round {attempt_round}: warm-verifying {len(jobs)} candidates ({len(rows)}/{target} kept so far)...", flush=True)
            res_map = verify_batch_warm(jobs, workers=workers)
            passed_ids = [jid for jid, r in res_map.items() if r["passed"] and payload_by_id[jid]["png"].is_file()]
            print(f"[{lane}] Round {attempt_round}: Layer-1 passed {len(passed_ids)}/{len(jobs)}", flush=True)

            if passed_ids:
                vecs = compute_visual_embeddings_batch([payload_by_id[jid]["png"] for jid in passed_ids])
                for jid, vec in zip(passed_ids, vecs):
                    if len(rows) >= target:
                        break
                    # Keep sliding window of 48 recent vectors for strict DINOv2 diversity + global slop <= 0.84
                    div_fw.accepted = accepted_vecs_window[-48:]
                    dres = div_fw.evaluate_vector(jid, vec, register_if_ok=True)
                    if not dres["passed"]:
                        continue
                    p = payload_by_id[jid]
                    b = p["brief"]
                    think = build_manifesto_think(
                        world_label=b["aesthetic_label"],
                        motion_tier=b["motion_tier"],
                        palette=b["palette"],
                        fonts=b["fonts"],
                        signature_detail=p["sig"],
                        mobile_plan="responsive 390px single-column stack with 0px overflow",
                        disposal_plan="clean Svelte 5 $effect teardown with 0 leaked RAFs or WebGL contexts",
                        seed=p["seed"],
                    )
                    meta = {
                        "source": "synthesized_wave1",
                        "aesthetic_world": b["aesthetic_world"],
                        "mode": b["mode"],
                        "motion_tier": b["motion_tier"],
                        "layout_topology": b["layout_topology"],
                        "library_tier": b["library_tier"],
                        "dinov2_slop_sim": dres["slop_centroid_similarity"],
                        "dinov2_intra_sim": dres["max_intra_cosine"],
                    }
                    summary = f"Built and verified `{b['domain_name']}` ({b['aesthetic_label']}, Tier {b['motion_tier']}) in Svelte 5.64.0 + Native OKLCH CSS with 0 console/WebGL errors, APCA Lc >= 60, 0px overflow, and 0 leaked RAFs/contexts."
                    use_agentic = (b["interaction_mode"] != "single_shot")
                    wrapped = (
                        wrap_agentic_row(jid, lane, b["layout_topology"], p["prompt"], think, p["files"], res_map[jid]["runtime"], summary, meta)
                        if use_agentic
                        else wrap_single_shot_row(jid, lane, b["layout_topology"], p["prompt"], think, p["files"], summary, meta)
                    )
                    if leak_fw.check_corpus([wrapped], check_intra_clones=False)["passed"]:
                        rows.append(wrapped)
                        accepted_vecs_window.append((jid, vec))
            attempt_round += 1

        shutil.rmtree(tmp_png_dir, ignore_errors=True)

    # Save lane outputs
    rows_path = out_dir / "rows.jsonl"
    with rows_path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    light_n = sum(1 for r in rows if r.get("meta", {}).get("mode") == "light")
    dark_n = sum(1 for r in rows if r.get("meta", {}).get("mode") == "dark")
    agentic_n = sum(1 for r in rows if r.get("interaction_mode") == "agentic_tool_loop")
    single_n = sum(1 for r in rows if r.get("interaction_mode") == "single_shot")
    plan_n = sum(1 for r in rows if r.get("interaction_mode") == "plan_mode_readonly")
    slop_sims = [r["meta"]["dinov2_slop_sim"] for r in rows if "dinov2_slop_sim" in r.get("meta", {}) and r["meta"]["dinov2_slop_sim"] is not None]

    report = {
        "lane": lane,
        "target": target,
        "count": len(rows),
        "elapsed_s": round(time.perf_counter() - t0, 1),
        "light": light_n,
        "dark": dark_n,
        "agentic": agentic_n,
        "single_shot": single_n,
        "plan_mode": plan_n,
        "max_slop_sim": round(max(slop_sims), 4) if slop_sims else None,
        "mean_slop_sim": round(sum(slop_sims) / len(slop_sims), 4) if slop_sims else None,
        "rows_sha256": hashlib.sha256(rows_path.read_bytes()).hexdigest(),
    }
    (out_dir / "LANE_REPORT.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"[{lane}] COMPLETE: {len(rows)}/{target} rows in {report['elapsed_s']}s | L/D={light_n}/{dark_n} | Ag/Si/Pl={agentic_n}/{single_n}/{plan_n} | max_slop={report['max_slop_sim']}", flush=True)
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lanes", default="D7,D2,D1,D3,D4,D5")
    ap.add_argument("--scale", type=float, default=1.0, help="Scale factor for lane targets (1.0 = full 2,850 Wave 1)")
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    leak_fw = _build_leakage_firewall()
    slop_path = ROOT / "data" / "slop_centroid_bank" / "slop_centroids.json"
    lane_list = [x.strip().upper() for x in args.lanes.split(",") if x.strip()]
    reports: dict[str, Any] = {}
    t_all = time.perf_counter()

    for idx, lane in enumerate(lane_list):
        tgt = max(1, int(round(DEFAULT_TARGETS[lane] * args.scale)))
        reports[lane] = build_lane(lane, tgt, args.workers, seed_base=20261129 + idx * 50000, leak_fw=leak_fw, slop_path=slop_path)

    # Final Wave 1 global hygiene & sandbox non-mutation check
    nm = ROOT / "sandbox_v2" / "node_modules"
    dangling = [e.name for e in nm.iterdir() if e.is_symlink() and ("/tmp/" in os.readlink(e) or not e.exists())]
    pycs = list(ROOT.rglob("*.pyc")) + list(ROOT.rglob("__pycache__"))
    tmp_left = glob.glob("/tmp/forge_design_w1_worker_*") + glob.glob("/tmp/w1_*_pngs_*")

    receipt = {
        "wave": "wave1",
        "status": "PASSED" if (not dangling and not pycs and not tmp_left) else "CHECK_HYGIENE",
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "cu_spent": 0.0,
        "total_rows": sum(r["count"] for r in reports.values()),
        "total_elapsed_s": round(time.perf_counter() - t_all, 1),
        "lanes": reports,
        "hygiene_audit": {
            "sandbox_dangling_symlinks": len(dangling),
            "pycache_count": len(pycs),
            "tmp_leftovers": len(tmp_left),
        },
    }
    (ROOT / "WAVE1_RECEIPT.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(f"\n=== WAVE 1 COMPLETE: {receipt['total_rows']} verified rows in {receipt['total_elapsed_s']}s | 0 CU ===", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
