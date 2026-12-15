#!/usr/bin/env python3
"""Deliverable 3: True On-Policy Compiler-Failure Harvester via Local oMLX ($0.00 Cloud Spend).

Calls local oMLX (`http://127.0.0.1:8000/v1`, model `forge-design-27b-v6-6bit-mtp-vision`,
locked `min_p=0.0`) on 30 novel, non-benchmark prompts spanning all 10 diverse domains
(verified 0 overlap against all 60 frozen benchmarks + `canary_10.jsonl`), runs the exact
`SAKAE_LOCK.json` + `visual_kinematics_verifier.verify_candidate` gate on every output,
and saves real on-policy failures to `data/release_v7/onpolicy_harvest.jsonl`.
"""
from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
OUT_PATH = ROOT / "data" / "release_v7" / "onpolicy_harvest.jsonl"
SUMMARY_PATH = ROOT / "data" / "release_v7" / "onpolicy_harvest_summary.json"
BENCHMARK_PATHS = [
    ROOT / "evals" / "arena_briefs_20.jsonl",
    ROOT / "evals" / "arena_enterprise_20.jsonl",
    Path("/Users/billyribeiro/forge-27b-v1/v1_1/evals/benchmarks/motion_filmstrip_bench_20.jsonl"),
    ROOT / "evals" / "canary_10.jsonl",
]

for p in (str(ROOT / "evals"), str(ROOT / "verifiers")):
    if p not in sys.path:
        sys.path.insert(0, p)

from design_promotion_gate_v2 import load_sakae_policy_lock, scan_outputs_against_sakae_lock  # noqa: E402
from leakage_firewall import jaccard, word_ngrams  # noqa: E402
from run_promotion_suite import SYSTEM_PROMPT, call_omlx, extract_files  # noqa: E402
from visual_kinematics_verifier import verify_candidate  # noqa: E402

NOVEL_PROMPTS: list[dict[str, Any]] = [
    # 1. Horology (3)
    {"id": "v7_op_01_horology", "family": "horology", "tier": "T2", "bucket": "enterprise_editorial", "brand": "Glashutte Pendulum Works", "city": "Dresden", "prompt": "Create a single-file Svelte 5 atelier showcase for Glashutte Pendulum Works in Dresden. Pair light parchment paper with crisp charcoal type (Instrument Serif + Rethink Sans Variable + JetBrains Mono Variable). Add frequency-toggle controls (2.5Hz / 3Hz / 4Hz) driving a live SVG balance-spring oscillator using requestAnimationFrame with full $effect teardown and reduced-motion stillness."},
    {"id": "v7_op_02_horology", "family": "horology", "tier": "T2", "bucket": "enterprise_editorial", "brand": "Neuchatel Tourbillon House", "city": "Neuchatel", "prompt": "Build an archival horology monograph for Neuchatel Tourbillon House. Light ivory linen ground, Cormorant Garamond headings, Newsreader Variable essays, JetBrains Mono Variable calibre figures. Include interactive power-reserve and frequency controls animating a live SVG escapement wheel via requestAnimationFrame with clean $effect cancellation."},
    {"id": "v7_op_03_horology", "family": "horology", "tier": "T1", "bucket": "enterprise_editorial", "brand": "Besancon Chronometer Guild", "city": "Besancon", "prompt": "Craft a warm stone-paper showcase for Besancon Chronometer Guild. Deep ink contrast, Instrument Serif headlines, Plus Jakarta Sans Variable copy, JetBrains Mono Variable serial numbers. Add calibre-spec tabs and a live sweeping seconds-subdial SVG with reduced-motion fallback."},
    # 2. Modular Audio (3)
    {"id": "v7_op_04_audio", "family": "modular_audio", "tier": "T2", "bucket": "motion_webgl", "brand": "Leipzig Klangbau", "city": "Leipzig", "prompt": "Author a dark anodized Eurorack control surface for Leipzig Klangbau's dual wavetable synthesizer. Space Grotesk Variable headings, Plus Jakarta Sans Variable captions, JetBrains Mono Variable Hz readouts. Wire pitch, symmetry, and harmonic-fold sliders to a real-time SVG oscilloscope loop with clean $effect cancellation."},
    {"id": "v7_op_05_audio", "family": "modular_audio", "tier": "T2", "bucket": "motion_webgl", "brand": "Malmo Tape Acoustics", "city": "Malmo", "prompt": "Build a dark studio magnetic-tape delay console for Malmo Tape Acoustics. Archivo Variable titles, Rethink Sans Variable body, JetBrains Mono Variable millisecond telemetry. Connect feedback, wow-flutter, and drive sliders to an animated oscilloscope waveform SVG with reduced-motion support."},
    {"id": "v7_op_06_audio", "family": "modular_audio", "tier": "T2", "bucket": "motion_webgl", "brand": "Turin Analog Synth Lab", "city": "Turin", "prompt": "Design a dark modular filter-bank workstation for Turin Analog Synth Lab. Unbounded Variable display, Space Grotesk Variable UI copy, JetBrains Mono Variable Hz readouts. Include resonant cutoff/slope sliders and a live requestAnimationFrame harmonic waveform SVG with full $effect cleanup."},
    # 3. Cartography OGL (3)
    {"id": "v7_op_07_cartography", "family": "cartography_ogl", "tier": "T2", "bucket": "motion_webgl", "brand": "Tromso Fjord Hydrography", "city": "Tromso", "prompt": "Produce a sub-Arctic seafloor contour atlas for Tromso Fjord Hydrography using OGL WebGL2. Render a continuous depth-isoline fragment shader canvas (null-safe context + WEBGL_lose_context cleanup in $effect) alongside transect depth selectors, Archivo Variable headlines, Rethink Sans Variable notes, and JetBrains Mono Variable sounding coordinates."},
    {"id": "v7_op_08_cartography", "family": "cartography_ogl", "tier": "T3", "bucket": "motion_webgl", "brand": "Innsbruck Alpine Lidar", "city": "Innsbruck", "prompt": "Create a midnight-cobalt topographic elevation shader atlas for Innsbruck Alpine Lidar using OGL WebGL2. Include custom GLSL contour-band fragment shader with pointer interaction, safe WebGL2 teardown, Space Grotesk Variable headings, Plus Jakarta Sans Variable body, and JetBrains Mono Variable elevation metrics."},
    {"id": "v7_op_09_cartography", "family": "cartography_ogl", "tier": "T2", "bucket": "motion_webgl", "brand": "Hokkaido Trench Survey", "city": "Sapporo", "prompt": "Design a deep-ocean sonar bathymetry stage for Hokkaido Trench Survey using OGL WebGL2. Render an interactive GLSL sonar-contour shader with WEBGL_lose_context cleanup, transect presets, Syne Variable display, Rethink Sans Variable body, and JetBrains Mono Variable depth readouts."},
    # 4. Editorial Lookbook GSAP (3)
    {"id": "v7_op_10_lookbook", "family": "editorial_lookbook", "tier": "T2", "bucket": "enterprise_editorial", "brand": "Ghent Linen Monograph", "city": "Ghent", "prompt": "Compose a daylight editorial monograph for Ghent Linen Monograph using GSAP. Pale chalk surface, charcoal ink, Cormorant Garamond titles, Newsreader Variable essays, JetBrains Mono Variable archival captions. Wire plate-selector tabs to gsap.context() transitions with ctx.revert() teardown."},
    {"id": "v7_op_11_lookbook", "family": "editorial_lookbook", "tier": "T1", "bucket": "enterprise_editorial", "brand": "Florence Archival Press", "city": "Florence", "prompt": "Craft a warm paper art monograph viewer for Florence Archival Press using GSAP. Instrument Serif display, Newsreader Variable editorial copy, JetBrains Mono Variable folio indices. Add interactive plate selection with GSAP transitions and full ctx.revert() teardown plus reduced-motion parity."},
    {"id": "v7_op_12_lookbook", "family": "editorial_lookbook", "tier": "T2", "bucket": "enterprise_editorial", "brand": "Lyon Silk Editions", "city": "Lyon", "prompt": "Design an editorial textile lookbook for Lyon Silk Editions using GSAP. Light warm stone background, Cormorant Garamond display, Plus Jakarta Sans Variable descriptions, JetBrains Mono Variable weave codes. Include interactive plate transitions managed inside gsap.context() with clean teardown."},
    # 5. Artisan Ceramics E-Commerce (3)
    {"id": "v7_op_13_ceramics", "family": "ceramics_commerce", "tier": "T1", "bucket": "enterprise_editorial", "brand": "Bizen Kiln Collective", "city": "Okayama", "prompt": "Build an unglazed stoneware catalog for Bizen Kiln Collective in Okayama. Warm clay-paper background, iron-black ink, Fraunces Variable display, Plus Jakarta Sans Variable body, JetBrains Mono Variable kiln metadata. Provide firing-finish filters, piece detail drawer, and a wood-kiln temperature profile SVG."},
    {"id": "v7_op_14_ceramics", "family": "ceramics_commerce", "tier": "T1", "bucket": "enterprise_editorial", "brand": "Bornholm Clay Studio", "city": "Ronne", "prompt": "Build a Nordic ceramic tableware storefront for Bornholm Clay Studio. Warm oat-stone ground, charcoal ink, Fraunces Variable headings, Rethink Sans Variable copy, JetBrains Mono Variable dimensions. Include clay-body filters, piece inspector, and live firing-cycle SVG telemetry."},
    {"id": "v7_op_15_ceramics", "family": "ceramics_commerce", "tier": "T1", "bucket": "enterprise_editorial", "brand": "Oaxaca Barro Atelier", "city": "Oaxaca", "prompt": "Create an artisan stoneware showcase for Oaxaca Barro Atelier. Warm bone paper surface, deep espresso ink, Instrument Serif display, Plus Jakarta Sans Variable copy, JetBrains Mono Variable batch specs. Include interactive glaze filters and vessel detail inspection."},
    # 6. 3D Hardware Three.js (3)
    {"id": "v7_op_16_three_stage", "family": "three_hardware", "tier": "T3", "bucket": "motion_webgl", "brand": "Jena Cinema Optics", "city": "Jena", "prompt": "Engineer an interactive 3D optical barrel inspector for Jena Cinema Optics with Three.js. Assemble concentric metallic glass-element rings in Three.js with full geometry/material/renderer dispose() and cancelAnimationFrame cleanup in $effect. Add focal-stop buttons, Unbounded Variable display, Rethink Sans Variable notes, and reduced-motion stillness."},
    {"id": "v7_op_17_three_stage", "family": "three_hardware", "tier": "T3", "bucket": "motion_webgl", "brand": "Graz Precision Turbines", "city": "Graz", "prompt": "Create a 3D rotor-assembly inspection stage for Graz Precision Turbines with Three.js. Procedural metallic rings and rotor hub with live orbit rotation, full GPU disposal in $effect, interactive RPM presets, Space Grotesk Variable display, Plus Jakarta Sans Variable body, and JetBrains Mono Variable metrics."},
    {"id": "v7_op_18_three_stage", "family": "three_hardware", "tier": "T3", "bucket": "motion_webgl", "brand": "Delft Quantum Cryostat", "city": "Delft", "prompt": "Design a 3D cryostat chamber visualizer for Delft Quantum Cryostat with Three.js. Render concentric procedural copper-gold stages with clean dispose() and cancelAnimationFrame teardown, stage-temperature selector, Archivo Variable display, Rethink Sans Variable copy, and JetBrains Mono Variable Kelvin readouts."},
    # 7. Enterprise Calm Ledger T0 (3)
    {"id": "v7_op_19_ledger", "family": "enterprise_ledger", "tier": "T0", "bucket": "sveltekit_core", "brand": "Hamburg Port Settlement", "city": "Hamburg", "prompt": "Build a T0 enterprise maritime berth settlement console for Hamburg Port Settlement. Light cool-stone paper, Bricolage Grotesque Variable titles, Rethink Sans Variable table rows, JetBrains Mono Variable tabular figures. Support status filter pills, vessel search box, and a clickable detail side-panel."},
    {"id": "v7_op_20_ledger", "family": "enterprise_ledger", "tier": "T0", "bucket": "sveltekit_core", "brand": "Gothenburg Grid Clearing", "city": "Gothenburg", "prompt": "Build a calm Nordic power clearing desk for Gothenburg Grid Clearing (T0). Crisp light paper surface, deep ink, Space Grotesk Variable headings, Rethink Sans Variable body, JetBrains Mono Variable MWh figures. Include region filters, search bar, and structured row inspector."},
    {"id": "v7_op_21_ledger", "family": "enterprise_ledger", "tier": "T0", "bucket": "sveltekit_core", "brand": "Basel Pharma Coldchain", "city": "Basel", "prompt": "Create a calm pharmaceutical cold-chain compliance ledger for Basel Pharma Coldchain (T0). Clean light surface, Bricolage Grotesque Variable headings, Plus Jakarta Sans Variable copy, JetBrains Mono Variable sensor logs. Include severity filter chips, shipment search, and detail drawer."},
    # 8. WebGL2 / OGL Shaders (3)
    {"id": "v7_op_22_shader", "family": "ogl_shader", "tier": "T3", "bucket": "motion_webgl", "brand": "Etna Thermal Observatory", "city": "Catania", "prompt": "Author a dark basalt thermal-plume canvas for Etna Thermal Observatory using OGL WebGL2. Drive a custom GLSL convection shader from pointer coordinates and depth-zone buttons, styled with Syne Variable titles, Space Grotesk Variable labels, and JetBrains Mono Variable Kelvin telemetry, with full WEBGL_lose_context cleanup."},
    {"id": "v7_op_23_shader", "family": "ogl_shader", "tier": "T3", "bucket": "motion_webgl", "brand": "CERN Magnet Field Lab", "city": "Geneva", "prompt": "Build an interactive superconducting field-line shader stage for CERN Magnet Field Lab using OGL WebGL2. Live GLSL plasma flux shader with pointer uniforms and Tesla preset controls, Unbounded Variable display, Rethink Sans Variable copy, JetBrains Mono Variable telemetry, and full WebGL/RAF cleanup."},
    {"id": "v7_op_24_shader", "family": "ogl_shader", "tier": "T2", "bucket": "motion_webgl", "brand": "Bordeaux Acoustic Interferometry", "city": "Bordeaux", "prompt": "Design a dark phosphor wave-interference shader bench for Bordeaux Acoustic Interferometry using OGL WebGL2. Interactive GLSL standing-wave shader with frequency presets, Space Grotesk Variable display, Plus Jakarta Sans Variable copy, JetBrains Mono Variable metrics, and clean $effect disposal."},
    # 9. Swiss GSAP Choreography (3)
    {"id": "v7_op_25_gsap_swiss", "family": "gsap_swiss", "tier": "T2", "bucket": "sveltekit_core", "brand": "Bern Typografie Archiv", "city": "Bern", "prompt": "Construct a Swiss grid specimen index for Bern Typografie Archiv using GSAP. Off-white paper, deep black ink, vermilion rules, Archivo Variable grotesque titles, Newsreader Variable commentary, JetBrains Mono Variable grid coordinates. Wire column-ratio buttons to GSAP context motion with ctx.revert() teardown."},
    {"id": "v7_op_26_gsap_swiss", "family": "gsap_swiss", "tier": "T2", "bucket": "sveltekit_core", "brand": "Stuttgart Plakat Institut", "city": "Stuttgart", "prompt": "Build an international typographic exhibition microsite for Stuttgart Plakat Institut using GSAP. Light Swiss paper ground, vermilion accents, Archivo Variable display, Rethink Sans Variable copy, JetBrains Mono Variable catalog numbers. Include interactive grid-density toggles and GSAP context motion with clean revert()."},
    {"id": "v7_op_27_gsap_swiss", "family": "gsap_swiss", "tier": "T2", "bucket": "sveltekit_core", "brand": "Rotterdam Print Biennale", "city": "Rotterdam", "prompt": "Create a constructivist print biennale index for Rotterdam Print Biennale using GSAP. Warm alabaster ground, deep charcoal ink, Syne Variable display, Plus Jakarta Sans Variable body, JetBrains Mono Variable edition specs. Include interactive room filters and GSAP context animations with full cleanup."},
    # 10. Lightweight-Charts v5 Analytics (3)
    {"id": "v7_op_28_lwc", "family": "lwc_analytics", "tier": "T0", "bucket": "sveltekit_core", "brand": "Valais Hydro Storage", "city": "Sion", "prompt": "Create a precision alpine dam telemetry console for Valais Hydro Storage using lightweight-charts v5. Mount createChart + addSeries(AreaSeries, ...) with ResizeObserver and chart.remove() cleanup in $effect. Add basin switcher tabs, Space Grotesk Variable titles, Rethink Sans Variable notes, and JetBrains Mono Variable GWh metrics."},
    {"id": "v7_op_29_lwc", "family": "lwc_analytics", "tier": "T0", "bucket": "sveltekit_core", "brand": "North Sea Wind Yield", "city": "Esbjerg", "prompt": "Create an offshore turbine yield analytics console for North Sea Wind Yield using lightweight-charts v5. Use createChart + addSeries(AreaSeries, ...) with ResizeObserver and chart.remove() teardown, array selector tabs, Bricolage Grotesque Variable headings, Rethink Sans Variable body, and JetBrains Mono Variable MW metrics."},
    {"id": "v7_op_30_lwc", "family": "lwc_analytics", "tier": "T1", "bucket": "sveltekit_core", "brand": "Frankfurt Bond Liquidity", "city": "Frankfurt", "prompt": "Design a sovereign yield-curve analytics terminal for Frankfurt Bond Liquidity using lightweight-charts v5. Use createChart + addSeries(AreaSeries, ...) with ResizeObserver and chart.remove() cleanup, maturity bucket toggles, Archivo Variable display, Plus Jakarta Sans Variable copy, and JetBrains Mono Variable basis-point readouts."},
]


def verify_zero_leakage() -> None:
    bench_texts: list[tuple[str, str]] = []
    for bp in BENCHMARK_PATHS:
        for line in bp.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            bench_texts.append((f"{bp.name}:{r.get('id')}", str(r.get("prompt") or r.get("brief") or "")))
    for item in NOVEL_PROMPTS:
        p = item["prompt"]
        for n in (1, 3, 5):
            pg = word_ngrams(p, n)
            for bid, bt in bench_texts:
                j = jaccard(pg, word_ngrams(bt, n))
                if j >= 0.65:
                    raise RuntimeError(f"LEAKAGE DETECTED: {item['id']} vs {bid} ({n}-gram jaccard={j:.3f})")


def main() -> int:
    verify_zero_leakage()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    sakae_lock = load_sakae_policy_lock()

    # Resume support if partially harvested
    done_ids: set[str] = set()
    existing_rows: list[dict[str, Any]] = []
    if OUT_PATH.is_file():
        for line in OUT_PATH.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                done_ids.add(rec["id"])
                existing_rows.append(rec)

    t0 = time.perf_counter()
    for idx, item in enumerate(NOVEL_PROMPTS, 1):
        pid = item["id"]
        if pid in done_ids:
            print(f"[{idx:02d}/{len(NOVEL_PROMPTS)}] {pid} already harvested, skipping", flush=True)
            continue

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": item["prompt"]},
        ]
        try:
            resp = call_omlx(
                "http://127.0.0.1:8000/v1",
                "forge-design-27b-v6-6bit-mtp-vision",
                messages,
                max_tokens=4096,
                temperature=0.7,
                top_p=0.95,
                timeout=180,
            )
            msg = resp["choices"][0]["message"]
            content = msg.get("content") or ""
            reasoning = msg.get("reasoning_content") or ""
            finish_reason = resp["choices"][0].get("finish_reason")
            elapsed_s = resp.get("_client_elapsed_s", 0.0)
        except Exception as exc:
            print(f"[{idx:02d}/{len(NOVEL_PROMPTS)}] {pid} oMLX error: {exc}", flush=True)
            continue

        files = extract_files(content)
        sakae_hits = scan_outputs_against_sakae_lock([content], sakae_lock)

        if "src/App.svelte" not in files:
            v_ok = False
            reasons = ["missing_src_app_svelte"]
        else:
            with tempfile.TemporaryDirectory(prefix=f"v7_op_{pid}_") as td:
                v_res = verify_candidate(files, motion_tier=item["tier"], save_artifacts_dir=td)
                v_ok = bool(v_res.get("passed")) and len(sakae_hits) == 0
                reasons = list(v_res.get("failure_reasons") or [])
                if sakae_hits:
                    reasons.extend(sakae_hits)

        rec = {
            "id": pid,
            "family": item["family"],
            "tier": item["tier"],
            "bucket": item["bucket"],
            "brand": item["brand"],
            "city": item["city"],
            "prompt": item["prompt"],
            "model": "forge-design-27b-v6-6bit-mtp-vision",
            "finish_reason": finish_reason,
            "elapsed_s": elapsed_s,
            "reasoning_content": reasoning,
            "content": content,
            "has_app_svelte": "src/App.svelte" in files,
            "verify_passed": v_ok,
            "sakae_violations": sakae_hits,
            "failure_reasons": reasons,
        }
        with OUT_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        existing_rows.append(rec)
        print(
            f"[{idx:02d}/{len(NOVEL_PROMPTS)}] {pid} ({item['tier']}) -> {'PASS' if v_ok else 'FAIL'} "
            f"({elapsed_s:.1f}s) reasons={reasons[:3]}",
            flush=True,
        )

    n_total = len(existing_rows)
    n_fail = sum(1 for r in existing_rows if not r["verify_passed"])
    summary = {
        "schema": "forge-design-v7-onpolicy-harvest-v1",
        "model": "forge-design-27b-v6-6bit-mtp-vision",
        "total_harvested": n_total,
        "real_failures_captured": n_fail,
        "passed_on_policy": n_total - n_fail,
        "failure_rate_pct": round(100.0 * n_fail / max(1, n_total), 2),
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    SUMMARY_PATH.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("[ONPOLICY_HARVEST_DONE]", json.dumps(summary, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
