#!/usr/bin/env python3
"""Harvest 100% On-Policy, Zero-Leakage Verifier-Grounded RLVR Pairs from `v9_fresh_clean`.

Samples 3 rollouts per prompt at locked sampling (`temp=0.6, top_p=0.95, min_p=0.0`) across 24
completely unseen, zero-leakage prompts specifically targeting the 4 residual failure modes seen in
`v9_fresh_clean`:
  - 8x T1 Editorial / Atelier / Craft / Lookbook (continuous ambient T1 motion + `gsap.ticker.sleep()`)
  - 6x T2 SVG/Canvas Pure-RAF Kinetic Instruments (strict SVGElement TS7 typing + continuous motion)
  - 6x T3 Three.js / OGL Dark-Mode WebGL Stages (calibrated APCA >= 72 body text + clean teardown)
  - 4x T0 Lightweight-Charts v5.4 & Enterprise Analytics (`ColorType.Solid`, `import type`, `tabular-nums`)

Every rollout is verified live through `verifiers.visual_kinematics_verifier.verify_candidate`.
Only prompts yielding BOTH a live-PASS `chosen` (with safe APCA >= 64 and non-frozen T1–T3 motion)
AND a live-FAIL `rejected` (with valid `src/App.svelte` and non-empty `reasoning_content`) become
pure on-policy RLVR preference pairs. Also builds a 48-row stratified clean replay anchor set
(`12` per bucket) directly from `train_sft_clean_v9.jsonl`.
"""
from __future__ import annotations

import json
import random
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
for _p in (str(ROOT / "evals"), str(ROOT / "verifiers"), str(ROOT / "pipeline" / "v9"), str(ROOT / "trainer")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from leakage_firewall import LeakageFirewall  # noqa: E402
from run_promotion_suite import SYSTEM_PROMPT, call_omlx, extract_files  # noqa: E402
from visual_kinematics_verifier import verify_candidate  # noqa: E402

BENCHMARKS = [
    ROOT / "evals" / "canary_10.jsonl",
    ROOT / "evals" / "arena_briefs_20.jsonl",
    ROOT / "evals" / "arena_enterprise_20.jsonl",
]

PROMPTS: list[dict[str, str]] = [
    # 8x T1 Editorial / Atelier / Craft / Lookbook (continuous subtle ambient motion + gsap.ticker.sleep)
    {
        "id": "rlvr_t1_01_faro_cork_atelier",
        "tier": "T1",
        "world": "W03_gallery_alabaster_ink",
        "prompt": "Build an editorial T1 lookbook monograph for Suber Atelier in Faro showcasing 3 hand-pressed raw cork architectural panels with thickness/density specs, interactive panel switcher, subtle continuous GSAP ambient folio drift, and daylight alabaster OKLCH styling.",
    },
    {
        "id": "rlvr_t1_02_kyoto_washi_studio",
        "tier": "T1",
        "world": "W11_kiln_stoneware_clay",
        "prompt": "Build a serene T1 craft monograph for Kurotani Washi Press featuring 4 handmade mulberry paper sheets with fiber-grade filters, tactile deckle specimen plate, gentle continuous ambient motion, and warm stoneware OKLCH palette.",
    },
    {
        "id": "rlvr_t1_03_florence_bookbindery",
        "tier": "T1",
        "world": "W07_atelier_linen_brass",
        "prompt": "Build an editorial T1 archive page for Legatoria Oltrarno showcasing 3 hand-sewn linen edition bindings with folio switcher, subtle continuous GSAP ambient thread-tension marker, and linen-and-brass OKLCH tokens.",
    },
    {
        "id": "rlvr_t1_04_parma_parchment_catalog",
        "tier": "T1",
        "world": "W03_gallery_alabaster_ink",
        "prompt": "Build a quiet T1 exhibition catalog for Archivio Bodoniano presenting 4 historic copperplate engravings with interactive plate selector, crisp editorial serif hierarchy, gentle continuous motion, and full prefers-reduced-motion compliance.",
    },
    {
        "id": "rlvr_t1_05_hokkaido_cedar_joinery",
        "tier": "T1",
        "world": "W11_kiln_stoneware_clay",
        "prompt": "Build a tactile T1 craft showcase for Asahikawa Joinery Hall documenting 3 mortise-and-tenon cedar joints with interactive tolerance inspector, continuous ambient alignment indicator, and calibrated stoneware OKLCH tokens.",
    },
    {
        "id": "rlvr_t1_06_cordoba_leather_folio",
        "tier": "T1",
        "world": "W07_atelier_linen_brass",
        "prompt": "Build an editorial T1 material lookbook for Guadamecil Workshop presenting 3 embossed saddle-leather swatches with grain-density tabs, live GSAP ambient shimmer sweep, and clean unmount teardown.",
    },
    {
        "id": "rlvr_t1_07_avignon_linen_mill",
        "tier": "T1",
        "world": "W03_gallery_alabaster_ink",
        "prompt": "Build a refined T1 textile monograph for Filature du Rhone featuring 3 unbleached flax weaves with GSM specifications, interactive swatch switching, continuous ambient loom-bobbin drift, and zero layout shift.",
    },
    {
        "id": "rlvr_t1_08_oaxaca_indigo_dyehouse",
        "tier": "T1",
        "world": "W11_kiln_stoneware_clay",
        "prompt": "Build an editorial T1 dye-lot archive for Teotitlan Vat House cataloging 4 natural indigo immersion baths with dip-count filter, continuous subtle pigment-bath wave indicator, and high-contrast OKLCH typography.",
    },
    # 6x T2 SVG/Canvas Pure-RAF Kinetic Instruments (strict SVGElement TS7 types + continuous motion)
    {
        "id": "rlvr_t2_01_biel_chronometer_bench",
        "tier": "T2",
        "world": "W07_atelier_linen_brass",
        "prompt": "Build an interactive T2 mechanical chronometer escapement bench for Atelier Jurassien with a live animated inline SVG balance wheel and pallet fork driven by requestAnimationFrame, beat-rate selector (18000/21600/28800 vph), and strict TypeScript 7 SVG element typing.",
    },
    {
        "id": "rlvr_t2_02_dresden_oscillator_console",
        "tier": "T2",
        "world": "W16_carbon_acid_telemetry",
        "prompt": "Build a dark T2 analog modular wavefolder instrument for Elbe Klangwerk with a live animated inline SVG polyline oscilloscope driven by requestAnimationFrame, harmonic fold/drive presets, strict SVGPolylineElement typing, and APCA >= 75 body contrast.",
    },
    {
        "id": "rlvr_t2_03_palermo_seismograph_drum",
        "tier": "T2",
        "world": "W05_swiss_plakat_vermilion",
        "prompt": "Build a Swiss editorial T2 seismograph telemetry poster for Osservatorio Etneo featuring a live animated SVG trace needle driven by requestAnimationFrame, station filter buttons, GSAP scroll cadence, and zero leaked RAFs on unmount.",
    },
    {
        "id": "rlvr_t2_04_trieste_tide_predictor",
        "tier": "T2",
        "world": "W26_midnight_cobalt_blueprint",
        "prompt": "Build a dark blueprint T2 harmonic tide predictor for Porto Adriatico with a live 2D canvas harmonic wheel driven by requestAnimationFrame, lunar phase presets, ResizeObserver sizing, and high-contrast OKLCH telemetry readout.",
    },
    {
        "id": "rlvr_t2_05_stuttgart_metronome_array",
        "tier": "T2",
        "world": "W05_swiss_plakat_vermilion",
        "prompt": "Build a T2 Swiss typographic polyrhythm studio for Taktwerk Studio featuring 3 live animated SVG pendulum arms driven by requestAnimationFrame, meter ratio switcher (3:2, 4:3, 5:4), strict SVGGElement typing, and prefers-reduced-motion pause.",
    },
    {
        "id": "rlvr_t2_06_malmo_acoustic_analyzer",
        "tier": "T2",
        "world": "W16_carbon_acid_telemetry",
        "prompt": "Build a dark T2 real-time spectral phase analyzer for Oresund Acoustics with a live animated SVG Lissajous figure and 24-band level meter driven by requestAnimationFrame, preset tone modes, and APCA >= 75 OKLCH typography.",
    },
    # 6x T3 Three.js / OGL Dark-Mode WebGL Stages (high-contrast APCA >= 72 body text + clean WebGL disposal)
    {
        "id": "rlvr_t3_01_zeiss_interferometer_stage",
        "tier": "T3",
        "world": "W20_phosphor_optical_lab",
        "prompt": "Build a dark T3 Three.js WebGL optical interferometer bench for Oberkochen Metrology with a live custom GLSL diffraction ring mesh, wavelength selector presets, full Three.js geometry/material/forceContextLoss teardown, and high-contrast APCA >= 75 dark HUD typography.",
    },
    {
        "id": "rlvr_t3_02_catania_magma_shader",
        "tier": "T3",
        "world": "W24_cinema_film_grain_vermilion",
        "prompt": "Build a dark T3 OGL WebGL2 full-bleed fragment shader showcase for Istituto Vulcanico rendering domain-warped basalt convection currents, thermal preset buttons, strict OGL setSize + WEBGL_lose_context teardown, and crisp APCA >= 75 OKLCH HUD.",
    },
    {
        "id": "rlvr_t3_03_leiden_cryo_lattice",
        "tier": "T3",
        "world": "W20_phosphor_optical_lab",
        "prompt": "Build a dark T3 Three.js WebGL crystal lattice visualizer for Kamerlingh Cryo Lab featuring an animated ShaderMaterial superconducting grid, magnetic flux mode toggles, ResizeObserver, forceContextLoss disposal, and bright legible dark-mode body text.",
    },
    {
        "id": "rlvr_t3_04_tromso_ionosphere_ogl",
        "tier": "T3",
        "world": "W26_midnight_cobalt_blueprint",
        "prompt": "Build a dark T3 OGL WebGL2 atmospheric aurora shader stage for Nordlys Observatory with pointer-reactive spectral ribbons, Kp-index presets, strict OGL API without .dispose/.destroy, and high-contrast OKLCH readout cards.",
    },
    {
        "id": "rlvr_t3_05_cern_beamline_optics",
        "tier": "T3",
        "world": "W20_phosphor_optical_lab",
        "prompt": "Build a dark T3 Three.js WebGL quadrupole magnet beamline stage for Meyrin Beam Optics with animated glowing particle trajectories, focus-strength presets, clean disposal with forceContextLoss, and APCA >= 75 body copy.",
    },
    {
        "id": "rlvr_t3_06_santander_swell_ogl",
        "tier": "T3",
        "world": "W24_cinema_film_grain_vermilion",
        "prompt": "Build a dark T3 OGL WebGL2 ocean wave-tank shader monument for Cantabrian Hydro Lab with directional swell uniforms, sea-state selector, strict OGL ResizeObserver + WEBGL_lose_context cleanup, and APCA >= 75 body typography.",
    },
    # 4x T0 Lightweight-Charts v5.4 & Enterprise Analytics
    {
        "id": "rlvr_t0_01_vienna_power_dispatch",
        "tier": "T0",
        "world": "W09_precision_ivory_graphite",
        "prompt": "Build a calm T0 enterprise electricity dispatch dashboard for Donau Netz using lightweight-charts v5 AreaSeries with ColorType.Solid, import type for IChartApi/ISeriesApi/UTCTimestamp, regional zone switcher, and a tabular-nums dispatch ledger table.",
    },
    {
        "id": "rlvr_t0_02_brussels_clearing_curve",
        "tier": "T0",
        "world": "W01_nordic_slate_calm",
        "prompt": "Build a crisp T0 enterprise bond liquidity desk for Brabant Clearing using lightweight-charts v5 LineSeries and HistogramSeries with ColorType.Solid, maturity tenor tabs, ResizeObserver, chart.remove() cleanup, and tabular-nums settlement table.",
    },
    {
        "id": "rlvr_t0_03_bilbao_port_throughput",
        "tier": "T0",
        "world": "W09_precision_ivory_graphite",
        "prompt": "Build a calm T0 maritime container throughput dashboard for Abra Terminal using lightweight-charts v5 BaselineSeries with ColorType.Solid, berth selector, and high-contrast tabular-nums berth schedule table.",
    },
    {
        "id": "rlvr_t0_04_lyon_rail_telemetry",
        "tier": "T0",
        "world": "W01_nordic_slate_calm",
        "prompt": "Build a quiet T0 high-speed rail traction energy console for Rhone Rail Ops using lightweight-charts v5 AreaSeries with ColorType.Solid, corridor switcher, clean ResizeObserver + chart.remove() teardown, and tabular-nums timetable metrics.",
    },
]


def main() -> int:
    t0 = time.perf_counter()
    # 1. Fail-closed zero-leakage check on all 24 prompts BEFORE sampling a single token!
    fw = LeakageFirewall(BENCHMARKS, n=5, benchmark_fail_threshold=0.50)
    pseudo_rows = [{"id": p["id"], "messages": [{"role": "user", "content": p["prompt"]}]} for p in PROMPTS]
    lrep = fw.check_corpus(pseudo_rows, check_intra_clones=False)
    assert len(lrep["leaks"]) == 0 and len(lrep["entity_leaks"]) == 0, f"Leakage detected: {lrep}"
    print(f"[HARVEST] Verified 0 benchmark leakage across {len(PROMPTS)} unseen prompts.", flush=True)

    pairs: list[dict[str, Any]] = []
    summary_rows: list[dict[str, Any]] = []
    out_pairs = ROOT / "data" / "release_v9" / "train_rlvr_fresh_pairs.jsonl"
    out_summary = ROOT / "exports" / "release_v9_run" / "fresh_clean" / "rlvr_harvest_summary.json"
    out_summary.parent.mkdir(parents=True, exist_ok=True)

    for idx, p in enumerate(PROMPTS, 1):
        pid, tier, world = p["id"], p["tier"], p["world"]
        prompt_msgs = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": p["prompt"]},
        ]
        winners: list[dict[str, Any]] = []
        losers: list[dict[str, Any]] = []

        for k in range(3):
            resp = call_omlx(
                "http://127.0.0.1:18098/v1",
                "v9_fresh_clean",
                prompt_msgs,
                max_tokens=4096,
                temperature=0.6,
                top_p=0.95,
            )
            msg = resp["choices"][0]["message"]
            content = (msg.get("content") or "").strip()
            reasoning = (msg.get("reasoning") or msg.get("reasoning_content") or "").strip()
            if not reasoning or not content:
                continue
            files = extract_files(content)
            if "src/App.svelte" not in files:
                continue
            with tempfile.TemporaryDirectory(prefix=f"harv_{pid}_{k}_") as td:
                v = verify_candidate(files, aesthetic_world=world, motion_tier=tier, save_artifacts_dir=td)
            passed = bool(v.get("passed"))
            reasons = list(v.get("failure_reasons") or [])
            rt = v.get("runtime") or {}
            apca_b = float(rt.get("apca_lc_body") or 0.0)
            dt = float(rt.get("delta_time") or 0.0)
            dp = float(rt.get("delta_pointer") or 0.0)
            cand = {
                "k": k,
                "passed": passed,
                "reasons": reasons,
                "apca_body": round(apca_b, 1),
                "max_d": round(max(dt, dp), 4),
                "content": content,
                "reasoning": reasoning,
                "tokens": (resp.get("usage") or {}).get("completion_tokens"),
            }
            if passed and apca_b >= 64.0 and (tier == "T0" or max(dt, dp) >= 0.006):
                winners.append(cand)
            else:
                losers.append(cand)
            print(
                f"  [{idx:02d}/{len(PROMPTS)} k={k}] {pid} ({tier}) -> "
                f"{'PASS' if passed else 'FAIL'} {reasons} apca={apca_b:.1f} md={max(dt,dp):.4f} tok={cand['tokens']}",
                flush=True,
            )
            # Early stop at k=1 if we already have BOTH a strong winner and a clean loser!
            if winners and losers and k >= 1:
                break

        pair_made = False
        if winners and losers:
            # Prefer highest APCA/motion winner and most surgical loser (fewest reasons, preferring static/motion/apca/raf)
            winners.sort(key=lambda c: (c["apca_body"] >= 70.0, c["max_d"], c["apca_body"]), reverse=True)
            losers.sort(key=lambda c: len(c["reasons"]))
            w, lo = winners[0], losers[0]
            pairs.append({
                "id": f"v9_fresh_rlvr_{pid}",
                "source": "v9_fresh_onpolicy_rlvr",
                "tier": tier,
                "world": world,
                "mode": "think",
                "rejected_reasons": lo["reasons"],
                "chosen_metrics": {"apca_body": w["apca_body"], "max_d": w["max_d"], "tokens": w["tokens"]},
                "prompt_messages": prompt_msgs,
                "chosen_messages": [{"role": "assistant", "reasoning_content": w["reasoning"], "content": w["content"]}],
                "rejected_messages": [{"role": "assistant", "reasoning_content": lo["reasoning"], "content": lo["content"]}],
            })
            pair_made = True
        summary_rows.append({
            "id": pid,
            "tier": tier,
            "winners": len(winners),
            "losers": len(losers),
            "pair_made": pair_made,
            "loser_reasons": [l["reasons"] for l in losers],
        })
        # Write incrementally so progress is always persisted
        out_pairs.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in pairs) + ("\n" if pairs else ""), encoding="utf-8")
        out_summary.write_text(json.dumps({"pairs_count": len(pairs), "rows": summary_rows, "elapsed_s": round(time.perf_counter() - t0, 1)}, indent=2) + "\n", encoding="utf-8")

    # 2. Build 48-row stratified clean replay anchors (12 per bucket) from train_sft_clean_v9.jsonl
    rng = random.Random(20261212)
    clean_train = [json.loads(l) for l in (ROOT / "data/release_v9/train_sft_clean_v9.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    by_b: dict[str, list[dict[str, Any]]] = {}
    for r in clean_train:
        by_b.setdefault(str(r.get("eval_bucket")), []).append(r)
    anchors: list[dict[str, Any]] = []
    for b, brows in sorted(by_b.items()):
        bc = list(brows)
        rng.shuffle(bc)
        anchors.extend(bc[:12])
    rng.shuffle(anchors)
    out_anchors = ROOT / "data" / "release_v9" / "train_rlvr_fresh_anchors.jsonl"
    out_anchors.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in anchors) + "\n", encoding="utf-8")

    print(f"[HARVEST_DONE] pairs={len(pairs)} / {len(PROMPTS)} prompts | anchors={len(anchors)} | elapsed={time.perf_counter()-t0:.1f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
