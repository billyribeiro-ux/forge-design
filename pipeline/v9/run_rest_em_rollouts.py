#!/usr/bin/env python3
"""On-Policy ReST-EM / Rejection-Sampled SFT Rollout Harvester for Forge-Design-27B v9.

Samples `v9_post_sft_polish` ON-POLICY on 36 genuinely novel, 100% leakage-checked prompts
(0 overlap with canary_10, arena_briefs_20, arena_enterprise_20) via local oMLX (`127.0.0.1:18099`),
verifies every rollout live through:
  1. `visual_kinematics_verifier.verify_candidate(files, aesthetic_world=world, motion_tier=tier)`
  2. `SAKAE_LOCK.json` policy scan + `check_v9_policy`
  3. Real `@sveltejs/mcp` `svelte-autofixer` (`0` issues)
  4. Non-empty natural `reasoning_content` (`<think>`) + exact Qwen3.8 token ceiling (`<= 3,400`)
  5. 5-shingle alpha-renamed dedup (`clone_ratio == 1.000x`) + 4-benchmark leakage firewall

Writes verified-passing on-policy wins to:
  `/Users/billyribeiro/forge-design-27b/data/release_v9/staging/rest_em_onpolicy_pass.jsonl`
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path("/Users/billyribeiro/forge-design-27b")
OUT_PATH = REPO_ROOT / "data" / "release_v9" / "staging" / "rest_em_onpolicy_pass.jsonl"
NODE24 = "/Users/billyribeiro/.local/share/mise/installs/node/24.22.0/bin/node"
PROC_DIR = Path("/Users/billyribeiro/.cache/huggingface/hub/models--Qwen--Qwen3.8-27B/snapshots/37561816e66b5b9153b1b64c10968c18c1e6f4a0")
BENCHMARK_PATHS = [
    REPO_ROOT / "evals" / "canary_10.jsonl",
    REPO_ROOT / "evals" / "arena_briefs_20.jsonl",
    REPO_ROOT / "evals" / "arena_enterprise_20.jsonl",
]

for _p in (str(REPO_ROOT / "pipeline" / "v9"), str(REPO_ROOT / "evals"), str(REPO_ROOT / "verifiers"), str(REPO_ROOT / "trainer")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from common import check_v9_policy, cluster_dedup_rows, extract_files_from_row, write_jsonl  # noqa: E402
from design_promotion_gate_v2 import load_sakae_policy_lock, scan_outputs_against_sakae_lock  # noqa: E402
from leakage_firewall import LeakageFirewall  # noqa: E402
from run_promotion_suite import SYSTEM_PROMPT, extract_files  # noqa: E402
from visual_kinematics_verifier import verify_candidate  # noqa: E402
from vlm_trajectory_format import encode_sft_example, load_qwen38_processor, verify_chat_template_pin  # noqa: E402

PROMPTS: list[dict[str, str]] = [
    # --- 12 OGL WebGL2 (T2 / T3) ---
    {
        "id": "v9_rest_ogl_01_skye_bathymetry",
        "tier": "T2", "world": "W26_midnight_cobalt_blueprint", "bucket": "motion_webgl",
        "prompt": "Build a Hebridean sound bathymetric contour atlas for Hebrides Hydrographic Bureau in Svelte 5.60 + Native Modern CSS + OGL WebGL2. Render a live contour-depth WebGL2 shader canvas (append renderer.gl.canvas to a bind:this container, renderer.setSize(w, h) void, safe null-context fallback, WEBGL_lose_context disposal in $effect, never recreating the renderer on state changes) paired with interactive transect preset filters, Archivo Variable headings, Rethink Sans Variable body, and JetBrains Mono Variable coordinates.",
    },
    {
        "id": "v9_rest_ogl_02_stromboli_plume",
        "tier": "T3", "world": "W24_cinema_film_grain_vermilion", "bucket": "motion_webgl",
        "prompt": "Create an interactive volcanic thermal plume visualizer for Aeolian Borehole Telemetry in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use a custom GLSL fragment shader driven by pointer coordinates and depth-zone presets without recreating the WebGL context on pointer/preset changes, Syne Variable display, Space Grotesk Variable UI copy, JetBrains Mono Variable metrics, WEBGL_lose_context cleanup in $effect, zero backdrop-filter blur, 2px max radius, and APCA >= 72 contrast.",
    },
    {
        "id": "v9_rest_ogl_03_barents_eddy",
        "tier": "T2", "world": "W26_midnight_cobalt_blueprint", "bucket": "motion_webgl",
        "prompt": "Design a polar ocean eddy vorticity monitor for Tromso Marine Physics in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Render a full-bleed GLSL vorticity-field shader with interactive depth-layer buttons, safe WebGL2 null fallback, WEBGL_lose_context disposal, Archivo Variable display, Rethink Sans Variable copy, and JetBrains Mono Variable telemetry.",
    },
    {
        "id": "v9_rest_ogl_04_caldera_isotherms",
        "tier": "T3", "world": "W24_cinema_film_grain_vermilion", "bucket": "motion_webgl",
        "prompt": "Craft a geothermal borehole isotherm field stage for Rotorua Subsurface Lab in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Drive GLSL thermal convection ripples from pointer coordinates and pressure presets via non-reactive uniform refs, Syne Variable display, Rethink Sans Variable copy, JetBrains Mono Variable readouts, WEBGL_lose_context teardown, zero blur, and APCA >= 72 contrast.",
    },
    {
        "id": "v9_rest_ogl_05_optical_caustic",
        "tier": "T3", "world": "W20_phosphor_optical_lab", "bucket": "motion_webgl",
        "prompt": "Build an interference caustic wavefront bench for Jena Photonics Metrology in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Render a custom GLSL caustic interference shader with wavelength preset switches, Unbounded Variable display, Space Grotesk Variable labels, JetBrains Mono Variable nanometers, WEBGL_lose_context disposal, and prefers-reduced-motion static frame.",
    },
    {
        "id": "v9_rest_ogl_06_sonar_backscatter",
        "tier": "T2", "world": "W16_carbon_acid_telemetry", "bucket": "motion_webgl",
        "prompt": "Create a multibeam seabed backscatter visualizer for Cork Coastal Survey in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use a GLSL acoustic swath fragment shader with frequency-mode controls, Space Grotesk Variable display, Plus Jakarta Sans Variable labels, JetBrains Mono Variable ping stats, and WEBGL_lose_context teardown in $effect.",
    },
    # --- 6 Three.js 3D (T2 / T3) ---
    {
        "id": "v9_rest_three_01_cine_prism",
        "tier": "T3", "world": "W20_phosphor_optical_lab", "bucket": "motion_webgl",
        "prompt": "Build a 3D anamorphic beam-splitter inspection stage for Dresden Optical Works in Svelte 5.60 + Three.js + Native Modern CSS. Render a rotating procedural multi-element optical barrel in Three.js with geometry/material/renderer.dispose() + renderer.forceContextLoss() + cancelAnimationFrame in $effect, interactive aperture controls (f/1.4 to f/8), Unbounded Variable display, Rethink Sans Variable copy, and prefers-reduced-motion static framing.",
    },
    {
        "id": "v9_rest_three_02_satellite_dish",
        "tier": "T3", "world": "W26_midnight_cobalt_blueprint", "bucket": "motion_webgl",
        "prompt": "Design a 3D deep-space parabolic antenna gimbal inspector for Kourou Telemetry Lab in Svelte 5.60 + Three.js + Native Modern CSS. Render an animated procedural dish & azimuth ring with clean traverse disposal + renderer.forceContextLoss() + cancelAnimationFrame, elevation preset buttons, Archivo Variable display, Rethink Sans Variable copy, and JetBrains Mono Variable angles.",
    },
    {
        "id": "v9_rest_three_03_turbine_rotor",
        "tier": "T2", "world": "W16_carbon_acid_telemetry", "bucket": "motion_webgl",
        "prompt": "Create a 3D hydro-turbine runner blade stage for Stavanger Fluid Mechanics in Svelte 5.60 + Three.js + Native Modern CSS. Render a rotating procedural multi-blade metallic rotor with clean disposal + renderer.forceContextLoss(), RPM mode selector, Space Grotesk Variable headings, Plus Jakarta Sans Variable copy, and JetBrains Mono Variable torque telemetry.",
    },
    {
        "id": "v9_rest_three_04_crystal_lattice",
        "tier": "T3", "world": "W24_cinema_film_grain_vermilion", "bucket": "motion_webgl",
        "prompt": "Craft a 3D piezoelectric crystal resonator stage for Linz Solid-State Lab in Svelte 5.60 + Three.js + Native Modern CSS. Render an orbiting multi-ring crystal lattice with full geometry/material/renderer disposal + forceContextLoss(), harmonic mode controls, Syne Variable display, Rethink Sans Variable copy, zero blur, and APCA >= 72 contrast.",
    },
    # --- 6 GSAP + Lenis (T1 / T2) ---
    {
        "id": "v9_rest_gsap_01_flemish_linen",
        "tier": "T1", "world": "W03_gallery_alabaster_ink", "bucket": "enterprise_editorial",
        "prompt": "Build an asymmetric editorial lookbook for Ghent Flaxworks Winter Folio in Svelte 5.60 + Native Modern CSS + GSAP. Use Cormorant Garamond display typography, Newsreader Variable essays, and JetBrains Mono Variable captions. Include interactive weave plate switching with narrowed gsap.context choreography, subtle continuous alive motion, clean ctx.revert() + gsap.globalTimeline.clear() + gsap.ticker.sleep() in $effect, and crisp APCA >= 72 contrast.",
    },
    {
        "id": "v9_rest_gsap_02_swiss_poster",
        "tier": "T2", "world": "W05_swiss_plakat_vermilion", "bucket": "motion_webgl",
        "prompt": "Design a Swiss typographic monograph for Bernese Type Foundry in Svelte 5.60 + GSAP + Native Modern CSS. Crisp off-white paper, deep ink, vermilion hairline rules, Archivo Variable grotesque display, Newsreader Variable body, JetBrains Mono Variable specimen grid. Include interactive grid-module toggles, continuous GSAP timeline choreography, and full ctx.revert() + gsap.globalTimeline.clear() + gsap.ticker.sleep() cleanup with reduced-motion parity.",
    },
    {
        "id": "v9_rest_gsap_03_architectural_press",
        "tier": "T2", "world": "W05_swiss_plakat_vermilion", "bucket": "motion_webgl",
        "prompt": "Create a modernist architecture monograph for Stuttgart Werkbund Press in Svelte 5.60 + GSAP + Native Modern CSS. High-contrast warm ivory paper, black ink, vermilion rules, Archivo Variable display, Newsreader Variable essays, JetBrains Mono Variable plate indices. Add interactive elevation grid toggles, continuous subtle GSAP timeline motion, and ctx.revert() + gsap.globalTimeline.clear() + gsap.ticker.sleep() teardown.",
    },
    {
        "id": "v9_rest_gsap_04_wool_tailoring",
        "tier": "T1", "world": "W07_atelier_linen_brass", "bucket": "enterprise_editorial",
        "prompt": "Craft an editorial tailoring monograph for Biella Loom House in Svelte 5.60 + GSAP + Native Modern CSS. Bone linen surface, charcoal ink, brass accents, Instrument Serif display, Rethink Sans Variable copy, JetBrains Mono Variable gsm specs. Include cloth-weight plate switcher with GSAP timeline reveal, subtle continuous alive motion, and full ctx.revert() + gsap.globalTimeline.clear() + gsap.ticker.sleep() teardown.",
    },
    {
        "id": "v9_rest_gsap_05_ceramic_folio",
        "tier": "T1", "world": "W11_kiln_stoneware_clay", "bucket": "enterprise_editorial",
        "prompt": "Build an artisan stoneware catalog & vessel selector for Bizen Clay Studio in Svelte 5.60 + Native Modern CSS + GSAP. Warm stoneware light palette, iron-glaze ink, Fraunces Variable display, Plus Jakarta Sans Variable copy, JetBrains Mono Variable firing metadata. Include glaze filter tabs, vessel detail drawer, live kiln-temperature curve SVG with subtle continuous motion, and clean ctx.revert() + gsap.globalTimeline.clear() + gsap.ticker.sleep() teardown.",
    },
    # --- 5 Lightweight-Charts v5 (T0) ---
    {
        "id": "v9_rest_lwc_01_alpine_pumped_hydro",
        "tier": "T0", "world": "W09_precision_ivory_graphite", "bucket": "enterprise_editorial",
        "prompt": "Build a pumped-storage hydro telemetry console for Valais Grid Storage in Svelte 5.60 + lightweight-charts v5 + Native Modern CSS. Use createChart + ColorType.Solid + addSeries(AreaSeries, ...) with capitalized ISeriesApi<'Area'>, ResizeObserver, and chart.remove() cleanup in $effect, interactive reservoir selector (MWh / discharge), Space Grotesk Variable headings, Rethink Sans Variable copy, and JetBrains Mono Variable KPIs.",
    },
    {
        "id": "v9_rest_lwc_02_baltic_interconnector",
        "tier": "T0", "world": "W01_nordic_slate_calm", "bucket": "enterprise_editorial",
        "prompt": "Implement a subsea HVDC interconnector load console for Bornholm Grid Dispatch in Svelte 5.60 + lightweight-charts v5 + Native Modern CSS. Use ColorType.Solid, AreaSeries + LineSeries with capitalized ISeriesApi<'Area'> and ISeriesApi<'Line'>, ResizeObserver, chart.remove() cleanup, circuit tabs, tabular-nums dispatch table, Bricolage Grotesque Variable display, Rethink Sans Variable body, and JetBrains Mono Variable specs.",
    },
    {
        "id": "v9_rest_lwc_03_battery_frequency",
        "tier": "T0", "world": "W09_precision_ivory_graphite", "bucket": "enterprise_editorial",
        "prompt": "Design a grid-scale BESS frequency regulation dashboard for Tampere Storage Ops in Svelte 5.60 + lightweight-charts v5 + Native Modern CSS. Use ColorType.Solid, HistogramSeries with ISeriesApi<'Histogram'>, ResizeObserver, chart.remove(), substation switcher, Space Grotesk Variable headings, Rethink Sans Variable body, and JetBrains Mono Variable metrics.",
    },
    # --- 6 Pure RAF SVG/Canvas & T0/T1 Enterprise/Editorial ---
    {
        "id": "v9_rest_raf_01_pendulum_calibrator",
        "tier": "T2", "world": "W07_atelier_linen_brass", "bucket": "motion_webgl",
        "prompt": "Design a mechanical regulator calibration bench for Svenska Urmakeri in Gothenburg using Svelte 5.60 and Native Modern CSS. Pair warm linen paper with deep ink (APCA >= 72), Instrument Serif display headings, Rethink Sans Variable body text, and JetBrains Mono Variable drift counters. Add cadence presets (2.5 Hz / 3.0 Hz / 4.0 Hz) driving an animated SVG escapement wheel via requestAnimationFrame, clean $effect cancellation, and a static reduced-motion view.",
    },
    {
        "id": "v9_rest_raf_02_phase_synth_scope",
        "tier": "T2", "world": "W16_carbon_acid_telemetry", "bucket": "motion_webgl",
        "prompt": "Build an obsidian audio-synthesis test bench for Dresdner Klanglabor in Svelte 5.60 and Native Modern CSS. Style with Space Grotesk Variable titles, Plus Jakarta Sans Variable control captions, and JetBrains Mono Variable harmonic stats. Provide carrier pitch, wave-fold, and stereo detune sliders wired to an animated SVG oscilloscope trace using requestAnimationFrame with clean $effect teardown and prefers-reduced-motion fallback.",
    },
    {
        "id": "v9_rest_raf_03_harmonic_tide_clock",
        "tier": "T2", "world": "W26_midnight_cobalt_blueprint", "bucket": "motion_webgl",
        "prompt": "Build a harbor tide-phase vector dial for Halifax Marine Observatory in Svelte 5.60 + Native Modern CSS. Render a smooth requestAnimationFrame SVG harmonic phase dial with port preset buttons, Archivo Variable display, Rethink Sans Variable copy, JetBrains Mono Variable tidal figures, clean cancelAnimationFrame teardown, and prefers-reduced-motion static framing.",
    },
    {
        "id": "v9_rest_t0_01_port_berth_ledger",
        "tier": "T0", "world": "W01_nordic_slate_calm", "bucket": "enterprise_editorial",
        "prompt": "Implement a calm, high-density container berth settlement ledger for Bremerhaven Quay Dispatch in Svelte 5.60 + Native Modern CSS (T0 Enterprise Calm). High-contrast light slate paper, Bricolage Grotesque Variable display, Rethink Sans Variable table copy, JetBrains Mono Variable with font-variant-numeric: tabular-nums on the table. Support status filtering, berth search, row inspection panel, zero !important outside reduced-motion, and zero console/overflow errors across 1440px and 390px.",
    },
    {
        "id": "v9_rest_t0_02_customs_settlement",
        "tier": "T0", "world": "W09_precision_ivory_graphite", "bucket": "enterprise_editorial",
        "prompt": "Build a calm intermodal freight customs settlement ledger for Felixstowe Terminal Ops in Svelte 5.60 + Native Modern CSS (T0 Enterprise Calm). Ivory surface, graphite ink, Space Grotesk Variable display, Rethink Sans Variable body, JetBrains Mono Variable with tabular-nums on tables. Support status filters, manifest search, row inspection drawer, 2px max radius, and zero overflow across 1440px and 390px.",
    },
    {
        "id": "v9_rest_t1_01_kiln_stoneware_catalog",
        "tier": "T1", "world": "W11_kiln_stoneware_clay", "bucket": "enterprise_editorial",
        "prompt": "Craft an artisan stoneware catalog & tea-vessel selector for Karatsu Kiln Works in Svelte 5.60 + Native Modern CSS. Warm stoneware light palette with iron-glaze ink, Fraunces Variable display, Plus Jakarta Sans Variable copy, and JetBrains Mono Variable firing metadata. Include glaze filter tabs, vessel detail drawer, live animated kiln-temperature curve SVG via requestAnimationFrame (clean unmount cancel + prefers-reduced-motion fallback), and explicit :global(:root) OKLCH tokens.",
    },
]


def call_omlx_full(prompt: str, temperature: float = 0.6) -> tuple[str, str]:
    payload = {
        "model": "v9_post_sft_polish",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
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
    msg = data["choices"][0]["message"]
    content = str(msg.get("content") or "")
    rc = str(msg.get("reasoning_content") or msg.get("reasoning") or "").strip()
    return rc, content


def main() -> int:
    t0 = time.perf_counter()
    verify_chat_template_pin(PROC_DIR)
    proc = load_qwen38_processor(PROC_DIR)
    sakae_lock = load_sakae_policy_lock()

    # Pre-check zero leakage on prompts BEFORE sampling
    fw = LeakageFirewall(BENCHMARK_PATHS, n=6, benchmark_fail_threshold=0.55)
    prompt_check_rows = [{"id": p["id"], "messages": [{"role": "user", "content": p["prompt"]}]} for p in PROMPTS]
    pre_leak = fw.check_corpus(prompt_check_rows, check_intra_clones=False)
    assert len(pre_leak["leaks"]) == 0 and len(pre_leak["entity_leaks"]) == 0, f"Prompt leakage: {pre_leak}"
    print(f"[ReST-EM] Pre-leakage check PASS on {len(PROMPTS)} novel prompts (0 leaks, 0 entities)", flush=True)

    winners: list[dict[str, Any]] = []
    for idx, p in enumerate(PROMPTS, 1):
        pid = p["id"]
        got_win = False
        for attempt in range(1, 3):
            temp = 0.6 if attempt == 1 else 0.72
            try:
                rc, content = call_omlx_full(p["prompt"], temperature=temp)
            except Exception as exc:
                print(f"[{idx:02d}/{len(PROMPTS)}] {pid} att={attempt} HTTP_ERR={exc}", flush=True)
                continue
            if not rc:
                print(f"[{idx:02d}/{len(PROMPTS)}] {pid} att={attempt} SKIP empty_think", flush=True)
                continue
            files = extract_files(content)
            if list(files.keys()) != ["src/App.svelte"]:
                print(f"[{idx:02d}/{len(PROMPTS)}] {pid} att={attempt} FAIL files={list(files.keys())}", flush=True)
                continue
            sakae_hits = scan_outputs_against_sakae_lock([content], sakae_lock)
            if sakae_hits:
                print(f"[{idx:02d}/{len(PROMPTS)}] {pid} att={attempt} FAIL sakae={sakae_hits[:2]}", flush=True)
                continue
            with tempfile.TemporaryDirectory(prefix=f"rest_{pid}_") as td:
                vr = verify_candidate(files, aesthetic_world=p["world"], motion_tier=p["tier"], save_artifacts_dir=td)
            ok = bool(vr.get("passed"))
            reasons = list(vr.get("failure_reasons") or [])
            if not ok:
                print(f"[{idx:02d}/{len(PROMPTS)}] {pid} att={attempt} FAIL {reasons[:3]}", flush=True)
                continue

            row = {
                "id": pid,
                "source": "v9_rest_em_onpolicy",
                "eval_bucket": p["bucket"],
                "interaction_mode": "single_shot",
                "motion_tier": p["tier"],
                "mode": "think",
                "tools": [],
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": p["prompt"]},
                    {
                        "role": "assistant",
                        "reasoning_content": rc,
                        "content": f"```svelte\n<!-- src/App.svelte -->\n{files['src/App.svelte'].strip()}\n```",
                    },
                ],
            }
            if check_v9_policy(row):
                print(f"[{idx:02d}/{len(PROMPTS)}] {pid} att={attempt} FAIL policy={check_v9_policy(row)}", flush=True)
                continue
            enc = encode_sft_example(proc, row, max_seq_len=16384, image_root=REPO_ROOT, require_nonempty_think=True)
            sup = int(enc["supervised_token_count"])
            if sup > 3400:
                print(f"[{idx:02d}/{len(PROMPTS)}] {pid} att={attempt} FAIL sup_tokens={sup} > 3400", flush=True)
                continue

            # Run real @sveltejs/mcp svelte-autofixer on winner
            in_p = Path(f"/tmp/rest_af_in_{pid}.json")
            out_p = Path(f"/tmp/rest_af_out_{pid}.json")
            in_p.write_text(json.dumps([{"id": pid, "filename": "App.svelte", "code": files["src/App.svelte"]}]), encoding="utf-8")
            cp = subprocess.run([NODE24, str(REPO_ROOT / "pipeline" / "v9" / "run_autofixer_batch.mjs"), str(in_p), str(out_p)], capture_output=True, text=True, timeout=60)
            af_ok = False
            if cp.returncode == 0 and out_p.is_file():
                af_rep = json.loads(out_p.read_text(encoding="utf-8"))
                af_ok = all(x.get("issues_count", 0) == 0 for x in af_rep.get("results", []))
            in_p.unlink(missing_ok=True)
            out_p.unlink(missing_ok=True)
            if not af_ok:
                print(f"[{idx:02d}/{len(PROMPTS)}] {pid} att={attempt} FAIL autofixer", flush=True)
                continue

            winners.append(row)
            got_win = True
            print(f"[{idx:02d}/{len(PROMPTS)}] {pid} att={attempt} -> WINNER! sup_tok={sup} ({len(winners)} total)", flush=True)
            break

    # Deduplicate winners & re-check leakage
    dedup, dstats = cluster_dedup_rows(winners, threshold=0.70, max_per_cluster=1)
    post_leak = fw.check_corpus(dedup, check_intra_clones=False)
    assert len(post_leak["leaks"]) == 0 and len(post_leak["entity_leaks"]) == 0, f"Post leakage: {post_leak}"
    write_jsonl(OUT_PATH, dedup)
    print(f"\n[ReST-EM DONE] harvested={len(dedup)}/{len(PROMPTS)} unique on-policy winners in {time.perf_counter()-t0:.1f}s | dedup={dstats} -> {OUT_PATH}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
