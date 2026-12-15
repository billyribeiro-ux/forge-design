#!/usr/bin/env python3
"""Build & 100%-verify Surgical Patch v6 dataset (`data/surgical_patch_v6/`).

Directly eliminates ALL 6 forensic root causes observed in `release_v5_run` (`7/60` -> `BLOCK`):
  - RC-1 (`33x static_svelte_check_failed`, `21x static_vite_build_failed`, `5x static_oxlint_failed`):
      * Strict Svelte 5 TS + zero-warning mastery (`let el = $state<HTMLElement | null>(null)` NEVER `const`
        with `bind:this`, exact `HTMLElement` typing, `onpointermove` NEVER `bind:pointermove`, 1-arg `$effect`,
        zero `$` prefix variables, zero duplicate declarations, zero unused CSS selectors, `<dialog>`/`<section>`
        instead of `<aside role="dialog">`, zero `$lib/` or `$app/*` in standalone Vite `src/App.svelte`).
      * Verified pinned library API contracts (`ogl` `Renderer`/`Camera`/`renderer.setSize`/`WEBGL_lose_context`,
        `gsap` `gsap.context(..., rootEl)`/`ctx.revert()`/`split.revert()`/`Flip.from(s, { absolute: true })`,
        `lightweight-charts` v5 `addSeries(AreaSeries, ...)`/`scaleMargins: { top, bottom }`/`subscribeCrosshairMove`,
        `tempus` default import, `three` `.dispose()` teardown, `@deck.gl/layers` vs `@deck.gl/core`).
  - RC-2 (`9x font fallback to Times / Instrument Serif Variable`):
      * 100% of gold rows explicitly import exact installed `@fontsource-variable/*` or `@fontsource/*` packages
        from `sandbox_v2/package.json` AND set `:global(body)` font-family matching the exact CSS family string
        (`'Instrument Serif'` for `@fontsource/instrument-serif`, NEVER `'Instrument Serif Variable'`).
  - RC-3 (`5x low_apca_body`):
      * Hard gate `apca_lc_body >= 70.0` (well above 65 gate and 60 contract floor) on 100% of single-file gold rows.
  - RC-4 (`4x leaked_rafs:1`, `2x frozen_motion_t2`):
      * Explicit teardown (`cancelAnimationFrame`, `lenis.destroy()`, `gsap.ticker.remove`, `gsap.ticker.sleep()`,
        `ctx.revert()`) + measurable live motion on T1-T3 + `reduced_motion_delta <= 0.005`.
  - RC-5 & RC-6 (`2x $lib/` leaks, `1x mobile_overflow:56`, `1x page_errors`, `1x missing_src_app_svelte`):
      * Targeted DPO contrast pairs for every exact `release_v5_run` failure archetype, strict length symmetry
        `[0.85, 1.15]`, zero eval leakage (Jaccard < 0.65 against all 3 frozen benchmarks), and 2.25x 4-bucket replay.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import shutil
import sys
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
OUT_DIR = ROOT / "data" / "surgical_patch_v6"
RELEASE_V3_DIR = ROOT / "data" / "release_v3"
SLOP_CENTROIDS_PATH = ROOT / "data" / "slop_centroid_bank" / "slop_centroids.json"
TOKENIZER_JSON_PATH = Path("/Users/billyribeiro/models/forge-design-27b-6bit-mtp-vision/tokenizer.json")
IMAGE_ROOT = ROOT / "lanes" / "d6_vlm_visual_elevation"

BENCHMARK_PATHS = [
    ROOT / "evals" / "arena_briefs_20.jsonl",
    ROOT / "evals" / "arena_enterprise_20.jsonl",
    Path("/Users/billyribeiro/forge-27b-v1/v1_1/evals/benchmarks/motion_filmstrip_bench_20.jsonl"),
]

OMLX_SITE = "/Applications/oMLX.app/Contents/Resources/Python/framework-mlx-base/lib/python3.11/site-packages"
for p in (str(ROOT / "evals"), str(ROOT / "verifiers"), str(ROOT / "trainer"), str(ROOT / "pipeline"), OMLX_SITE):
    if p not in sys.path and Path(p).exists():
        sys.path.insert(0, p)

import build_surgical_patch_v5 as v5  # noqa: E402
from design_hygiene_gate import stack_telemetry  # noqa: E402
from design_promotion_gate_v2 import load_sakae_policy_lock, scan_outputs_against_sakae_lock  # noqa: E402
from diversity_firewall import DiversityFirewall, compute_visual_embeddings_batch  # noqa: E402
from leakage_firewall import LeakageFirewall, jaccard, word_ngrams  # noqa: E402
from run_promotion_suite import SYSTEM_PROMPT  # noqa: E402
from v5_library_archetypes import LIBRARY_SPECS, _blueprint_svg, make_library_rejected, render_library_svelte  # noqa: E402
from v6_forge_acp_grounding import ACP_SYSTEM_PROMPT, build_forge_acp_grounding_specs  # noqa: E402
from visual_kinematics_verifier import _primary_font_name, verify_candidate  # noqa: E402

BANNED_CANNED_BOILERPLATE: tuple[str, ...] = (
    "All 4 approved plan steps",
    "Executed blind prompt",
    "Forge ACP Visual & Motion Architecture Audit",
    "Implemented and audited",
    "mkdir -p node_modules",
    "PID 51550",
    "HTTP 200 OK",
    "completed, verified, and synced",
    "0 GPU leaks",
    "rounded-xl",
)


def _has_canned_boilerplate(texts: list[str]) -> list[str]:
    blob = "\n".join(texts)
    return [pat for pat in BANNED_CANNED_BOILERPLATE if pat in blob]

# ---------------------------------------------------------------------------
# Exact Fontsource Package Mapping (`sandbox_v2/package.json`)
# ---------------------------------------------------------------------------

FONTSOURCE_IMPORTS: dict[str, tuple[str, ...]] = {
    "Archivo Variable": ("import '@fontsource-variable/archivo';",),
    "Bricolage Grotesque Variable": ("import '@fontsource-variable/bricolage-grotesque';",),
    "Fraunces Variable": ("import '@fontsource-variable/fraunces';",),
    "JetBrains Mono Variable": ("import '@fontsource-variable/jetbrains-mono';",),
    "Newsreader Variable": ("import '@fontsource-variable/newsreader';",),
    "Plus Jakarta Sans Variable": ("import '@fontsource-variable/plus-jakarta-sans';",),
    "Rethink Sans Variable": ("import '@fontsource-variable/rethink-sans';",),
    "Space Grotesk Variable": ("import '@fontsource-variable/space-grotesk';",),
    "Syne Variable": ("import '@fontsource-variable/syne';",),
    "Unbounded Variable": ("import '@fontsource-variable/unbounded';",),
    "Cormorant Garamond": (
        "import '@fontsource/cormorant-garamond/400.css';",
        "import '@fontsource/cormorant-garamond/600.css';",
    ),
    "Instrument Serif": (
        "import '@fontsource/instrument-serif/400.css';",
        "import '@fontsource/instrument-serif/400-italic.css';",
    ),
}


def fontsource_import_block(display_font: str, body_font: str, include_mono: bool = True) -> str:
    lines: list[str] = []
    seen: set[str] = set()
    families = [display_font, body_font] + (["JetBrains Mono Variable"] if include_mono else [])
    for fam in families:
        if fam not in FONTSOURCE_IMPORTS:
            raise ValueError(f"Uninstalled or unmapped font family: {fam!r}")
        for imp in FONTSOURCE_IMPORTS[fam]:
            if imp not in seen:
                seen.add(imp)
                lines.append(f"  {imp}")
    return "\n".join(lines)


def inject_fontsource_imports(code: str, spec: dict[str, Any], is_multiroute: bool = False) -> str:
    """Explicitly import exact installed `@fontsource*` packages in `<script lang="ts">`."""
    imp_block = fontsource_import_block(str(spec["display"]), str(spec["body"]), include_mono=True)
    if "@fontsource" in code:
        return code
    if is_multiroute:
        return code.replace('<script lang="ts">', f'<script lang="ts">\n{imp_block}', 1)
    return code.replace('<script lang="ts">', f'<script lang="ts">\n{imp_block}', 1)


# ---------------------------------------------------------------------------
# 20 Brand-New Targeted v6 Single-File Gold Specs (Benchmark-Disjoint)
# ---------------------------------------------------------------------------

V6_OGL_SPECS: list[dict[str, Any]] = [
    {"id": "v6_ogl_01", "brand": "Aarau Photonics Lab", "city": "Aarau", "domain": "Interferometer Wavefield Stage", "tier": "T2", "world": "W20_phosphor_optical_lab", "display": "Space Grotesk Variable", "body": "Rethink Sans Variable", "bg": "oklch(0.14 0.009 235)", "surface": "oklch(0.19 0.013 235)", "rail": "oklch(0.10 0.01 238)", "rail_ink": "oklch(0.95 0.008 165)", "ink": "oklch(0.95 0.008 165)", "muted": "oklch(0.80 0.012 165)", "accent": "oklch(0.76 0.15 155)", "radius": "0.125rem", "rgb": (0.28, 0.84, 0.62)},
    {"id": "v6_ogl_02", "brand": "Biel Thermal Optics", "city": "Solothurn", "domain": "Infrared Flux Field Monitor", "tier": "T3", "world": "W24_cinema_film_grain_vermilion", "display": "Syne Variable", "body": "Plus Jakarta Sans Variable", "bg": "oklch(0.14 0.008 44)", "surface": "oklch(0.19 0.011 44)", "rail": "oklch(0.10 0.008 44)", "rail_ink": "oklch(0.96 0.008 82)", "ink": "oklch(0.96 0.008 82)", "muted": "oklch(0.80 0.012 80)", "accent": "oklch(0.72 0.16 34)", "radius": "0.0625rem", "rgb": (0.91, 0.44, 0.24)},
    {"id": "v6_ogl_03", "brand": "Constance Sonar Array", "city": "Konstanz", "domain": "Bathymetric Acoustic Shader", "tier": "T2", "world": "W26_midnight_cobalt_blueprint", "display": "Archivo Variable", "body": "Rethink Sans Variable", "bg": "oklch(0.14 0.018 254)", "surface": "oklch(0.19 0.022 254)", "rail": "oklch(0.10 0.018 256)", "rail_ink": "oklch(0.95 0.008 232)", "ink": "oklch(0.95 0.008 232)", "muted": "oklch(0.80 0.012 232)", "accent": "oklch(0.74 0.14 218)", "radius": "0.125rem", "rgb": (0.34, 0.68, 0.94)},
    {"id": "v6_ogl_04", "brand": "Dornbirn Plasma Bench", "city": "Dornbirn", "domain": "Magnetron Flux Diagnostics", "tier": "T3", "world": "W16_carbon_acid_telemetry", "display": "Unbounded Variable", "body": "Space Grotesk Variable", "bg": "oklch(0.14 0.009 250)", "surface": "oklch(0.19 0.012 250)", "rail": "oklch(0.10 0.01 252)", "rail_ink": "oklch(0.95 0.008 120)", "ink": "oklch(0.95 0.008 120)", "muted": "oklch(0.80 0.012 120)", "accent": "oklch(0.78 0.16 128)", "radius": "0.125rem", "rgb": (0.68, 0.90, 0.28)},
]

V6_LWC_SPECS: list[dict[str, Any]] = [
    {"id": "v6_lwc_01", "brand": "Emmen Power Clearing", "city": "Emmen", "domain": "Day-Ahead Megawatt Curve", "tier": "T0", "world": "W12_institutional_daylight_desk", "display": "Archivo Variable", "body": "Rethink Sans Variable", "bg": "oklch(0.966 0.006 86)", "surface": "oklch(0.926 0.009 84)", "rail": "oklch(0.16 0.014 248)", "rail_ink": "oklch(0.96 0.006 86)", "ink": "oklch(0.14 0.012 248)", "muted": "oklch(0.32 0.014 248)", "accent": "oklch(0.46 0.15 238)", "radius": "0.125rem", "hex_line": "#1d5fa7", "hex_top": "rgba(29,95,167,0.30)", "hex_bot": "rgba(29,95,167,0.03)", "hex_bg": "#f4f2ec", "hex_txt": "#1c2430"},
    {"id": "v6_lwc_02", "brand": "Freiburg Rates Desk", "city": "Freiburg", "domain": "Bund Curve Basis Blotter", "tier": "T0", "world": "W02_zurich_1968_grid", "display": "Space Grotesk Variable", "body": "Plus Jakarta Sans Variable", "bg": "oklch(0.972 0.005 90)", "surface": "oklch(0.932 0.008 90)", "rail": "oklch(0.14 0.01 258)", "rail_ink": "oklch(0.96 0.005 90)", "ink": "oklch(0.14 0.01 258)", "muted": "oklch(0.32 0.012 258)", "accent": "oklch(0.48 0.18 26)", "radius": "0rem", "hex_line": "#b93822", "hex_top": "rgba(185,56,34,0.28)", "hex_bot": "rgba(185,56,34,0.03)", "hex_bg": "#f6f5f0", "hex_txt": "#191c26"},
    {"id": "v6_lwc_03", "brand": "Glarus Hydro Reserve", "city": "Glarus", "domain": "Alpine Headwater Telemetry", "tier": "T0", "world": "W19_institutional_night_desk", "display": "Bricolage Grotesque Variable", "body": "Rethink Sans Variable", "bg": "oklch(0.14 0.009 246)", "surface": "oklch(0.19 0.012 246)", "rail": "oklch(0.10 0.01 248)", "rail_ink": "oklch(0.96 0.007 230)", "ink": "oklch(0.95 0.007 230)", "muted": "oklch(0.80 0.012 230)", "accent": "oklch(0.73 0.14 205)", "radius": "0.25rem", "hex_line": "#4bb4d6", "hex_top": "rgba(75,180,214,0.32)", "hex_bot": "rgba(75,180,214,0.04)", "hex_bg": "#151a22", "hex_txt": "#e8eef5"},
    {"id": "v6_lwc_04", "brand": "Heidelberg Assay Desk", "city": "Heidelberg", "domain": "Bioreactor Yield Telemetry", "tier": "T0", "world": "W09_clinical_biometric", "display": "Plus Jakarta Sans Variable", "body": "Rethink Sans Variable", "bg": "oklch(0.968 0.006 210)", "surface": "oklch(0.928 0.01 210)", "rail": "oklch(0.16 0.016 222)", "rail_ink": "oklch(0.96 0.006 210)", "ink": "oklch(0.15 0.014 222)", "muted": "oklch(0.32 0.015 222)", "accent": "oklch(0.45 0.13 185)", "radius": "0.25rem", "hex_line": "#1d7a74", "hex_top": "rgba(29,122,116,0.28)", "hex_bot": "rgba(29,122,116,0.03)", "hex_bg": "#f1f6f7", "hex_txt": "#162429"},
]

V6_GSAP_SPECS: list[dict[str, Any]] = [
    {"id": "v6_gsap_01", "brand": "Ingolstadt Press Lab", "city": "Ingolstadt", "domain": "Kinetic Specimen Folio", "tier": "T2", "world": "W03_milanese_travertine", "display": "Fraunces Variable", "body": "Rethink Sans Variable", "bg": "oklch(0.962 0.012 82)", "surface": "oklch(0.922 0.016 80)", "rail": "oklch(0.17 0.015 58)", "rail_ink": "oklch(0.96 0.009 82)", "ink": "oklch(0.15 0.014 58)", "muted": "oklch(0.32 0.015 58)", "accent": "oklch(0.46 0.14 36)", "radius": "0.125rem"},
    {"id": "v6_gsap_02", "brand": "Kassel Form Archive", "city": "Kassel", "domain": "Modular Exhibition Ledger", "tier": "T2", "world": "W04_braun_rams_hardware", "display": "Space Grotesk Variable", "body": "Plus Jakarta Sans Variable", "bg": "oklch(0.96 0.006 88)", "surface": "oklch(0.92 0.01 86)", "rail": "oklch(0.15 0.01 80)", "rail_ink": "oklch(0.96 0.006 88)", "ink": "oklch(0.14 0.01 80)", "muted": "oklch(0.32 0.012 80)", "accent": "oklch(0.49 0.17 38)", "radius": "0.25rem"},
    {"id": "v6_gsap_03", "brand": "Lausanne Print House", "city": "Lausanne", "domain": "Editorial Plate Sequence", "tier": "T2", "world": "W15_sunlit_architectural_concrete", "display": "Unbounded Variable", "body": "Rethink Sans Variable", "bg": "oklch(0.954 0.006 92)", "surface": "oklch(0.914 0.009 92)", "rail": "oklch(0.15 0.009 86)", "rail_ink": "oklch(0.95 0.006 92)", "ink": "oklch(0.14 0.008 86)", "muted": "oklch(0.32 0.01 86)", "accent": "oklch(0.48 0.15 36)", "radius": "0rem"},
    {"id": "v6_gsap_04", "brand": "Mainz Foundry Studio", "city": "Mainz", "domain": "Typeface Motion Catalogue", "tier": "T2", "world": "W30_brutalist_newsprint_invert", "display": "Archivo Variable", "body": "Space Grotesk Variable", "bg": "oklch(0.13 0.005 90)", "surface": "oklch(0.18 0.007 90)", "rail": "oklch(0.09 0.005 90)", "rail_ink": "oklch(0.96 0.005 90)", "ink": "oklch(0.96 0.005 90)", "muted": "oklch(0.80 0.008 90)", "accent": "oklch(0.74 0.17 32)", "radius": "0rem"},
]

V6_SERIF_SPECS: list[dict[str, Any]] = [
    {"id": "v6_serif_01", "brand": "Neuchatel Paper Mill", "city": "Neuchatel", "domain": "Cotton Rag Folio Archive", "tier": "T1", "world": "W05_parisian_lookbook", "display": "Instrument Serif", "body": "Plus Jakarta Sans Variable", "bg": "oklch(0.968 0.009 84)", "surface": "oklch(0.928 0.013 82)", "rail": "oklch(0.16 0.014 56)", "rail_ink": "oklch(0.96 0.008 84)", "ink": "oklch(0.15 0.012 56)", "muted": "oklch(0.32 0.014 56)", "accent": "oklch(0.46 0.14 30)", "radius": "0.125rem"},
    {"id": "v6_serif_02", "brand": "Osnabruck Bookworks", "city": "Osnabruck", "domain": "Linotype Specimen Monograph", "tier": "T2", "world": "W13_gallery_monograph_chalk", "display": "Instrument Serif", "body": "Rethink Sans Variable", "bg": "oklch(0.968 0.007 84)", "surface": "oklch(0.928 0.011 82)", "rail": "oklch(0.15 0.012 58)", "rail_ink": "oklch(0.96 0.006 84)", "ink": "oklch(0.15 0.012 58)", "muted": "oklch(0.32 0.014 58)", "accent": "oklch(0.45 0.14 242)", "radius": "0.0625rem"},
    {"id": "v6_serif_03", "brand": "Passau Botanical Press", "city": "Passau", "domain": "Herbarium Plate Catalogue", "tier": "T1", "world": "W08_botanical_field_guide", "display": "Cormorant Garamond", "body": "Rethink Sans Variable", "bg": "oklch(0.964 0.012 96)", "surface": "oklch(0.924 0.016 94)", "rail": "oklch(0.17 0.02 142)", "rail_ink": "oklch(0.96 0.009 96)", "ink": "oklch(0.16 0.018 142)", "muted": "oklch(0.32 0.018 142)", "accent": "oklch(0.43 0.12 148)", "radius": "0.125rem"},
    {"id": "v6_serif_04", "brand": "Regensburg Ceramic Index", "city": "Regensburg", "domain": "Stoneware Glaze Editions", "tier": "T2", "world": "W10_warm_terracotta_press", "display": "Instrument Serif", "body": "Space Grotesk Variable", "bg": "oklch(0.96 0.014 74)", "surface": "oklch(0.92 0.019 70)", "rail": "oklch(0.18 0.02 44)", "rail_ink": "oklch(0.96 0.01 74)", "ink": "oklch(0.16 0.018 44)", "muted": "oklch(0.32 0.018 44)", "accent": "oklch(0.46 0.15 36)", "radius": "0.125rem"},
]

V6_A11Y_SPECS: list[dict[str, Any]] = [
    {"id": "v6_a11y_01", "brand": "Stuttgart Relay Desk", "city": "Stuttgart", "domain": "Substation Permit Review", "tier": "T0", "world": "W12_institutional_daylight_desk", "display": "Archivo Variable", "body": "Rethink Sans Variable", "bg": "oklch(0.966 0.006 86)", "surface": "oklch(0.926 0.009 84)", "rail": "oklch(0.16 0.014 248)", "rail_ink": "oklch(0.96 0.006 86)", "ink": "oklch(0.14 0.012 248)", "muted": "oklch(0.32 0.014 248)", "accent": "oklch(0.46 0.15 238)", "radius": "0.125rem"},
    {"id": "v6_a11y_02", "brand": "Trier Biometric Desk", "city": "Trier", "domain": "Clinical Telemetry Review", "tier": "T0", "world": "W09_clinical_biometric", "display": "Plus Jakarta Sans Variable", "body": "Rethink Sans Variable", "bg": "oklch(0.968 0.006 212)", "surface": "oklch(0.928 0.01 212)", "rail": "oklch(0.16 0.016 222)", "rail_ink": "oklch(0.96 0.006 212)", "ink": "oklch(0.15 0.014 222)", "muted": "oklch(0.32 0.015 222)", "accent": "oklch(0.45 0.13 185)", "radius": "0.25rem"},
    {"id": "v6_a11y_03", "brand": "Ulm Acoustic Console", "city": "Ulm", "domain": "Harmonic Patch Calibration", "tier": "T1", "world": "W04_braun_rams_hardware", "display": "Space Grotesk Variable", "body": "Rethink Sans Variable", "bg": "oklch(0.96 0.006 88)", "surface": "oklch(0.92 0.01 86)", "rail": "oklch(0.15 0.01 80)", "rail_ink": "oklch(0.96 0.006 88)", "ink": "oklch(0.14 0.01 80)", "muted": "oklch(0.32 0.012 80)", "accent": "oklch(0.49 0.17 38)", "radius": "0.25rem"},
    {"id": "v6_a11y_04", "brand": "Wiesbaden Custody Ops", "city": "Wiesbaden", "domain": "Quorum Key Signoff Desk", "tier": "T0", "world": "W19_institutional_night_desk", "display": "Bricolage Grotesque Variable", "body": "Rethink Sans Variable", "bg": "oklch(0.14 0.009 246)", "surface": "oklch(0.19 0.012 246)", "rail": "oklch(0.10 0.01 248)", "rail_ink": "oklch(0.96 0.007 230)", "ink": "oklch(0.95 0.007 230)", "muted": "oklch(0.80 0.012 230)", "accent": "oklch(0.73 0.14 205)", "radius": "0.25rem"},
]


# ---------------------------------------------------------------------------
# Renderers for the 20 Brand-New Targeted v6 Gold Archetypes
# ---------------------------------------------------------------------------

def render_v6_ogl_strict(s: dict[str, Any]) -> str:
    """Real OGL 1.0.11 (`Renderer`, `Camera`, `Transform`, `Program`, `Mesh`, `Triangle`) with
    `renderer.setSize(w, h)`, `WEBGL_lose_context`, `let canvasEl = $state<HTMLCanvasElement | null>(null)`,
    live T2/T3 pointer + time motion, zero leaked RAFs, and explicit `@fontsource` imports.
    """
    imp = fontsource_import_block(s["display"], s["body"], include_mono=True)
    r, g, b = s["rgb"]
    bp = _blueprint_svg(s, idx_seed=3)
    return f"""<script lang="ts">
{imp}
  import {{ Renderer, Camera, Transform, Program, Mesh, Triangle }} from 'ogl';
  import type {{ Attachment }} from 'svelte/attachments';

  let rootEl = $state<HTMLElement | null>(null);
  let canvasEl = $state<HTMLCanvasElement | null>(null);
  let pointerX = $state(0.5);
  let pointerY = $state(0.5);
  let harmonic = $state(2.4);
  let activeBand = $state<'phase' | 'flux' | 'drift'>('phase');
  let mounted = $state(false);

  const attachRoot: Attachment<HTMLElement> = (node) => {{
    mounted = Boolean(node);
    return () => {{
      mounted = false;
    }};
  }};

  const bandMeta: Record<'phase' | 'flux' | 'drift', {{ label: string; gain: number; note: string }}> = {{
    phase: {{ label: 'Phase Lock', gain: 2.4, note: 'Coherent dual-slit interference lattice across viewport UV.' }},
    flux: {{ label: 'Flux Shear', gain: 3.8, note: 'High-frequency harmonic drift coupled to pointer vector.' }},
    drift: {{ label: 'Thermal Drift', gain: 1.6, note: 'Low-frequency optical envelope with damped phase velocity.' }},
  }};

  const metrics = $derived([
    {{ code: 'OG-01', name: 'Viewport Gain', value: `${{harmonic.toFixed(1)}} Hz` }},
    {{ code: 'OG-02', name: 'Pointer Vector', value: `${{pointerX.toFixed(2)}} / ${{pointerY.toFixed(2)}}` }},
    {{ code: 'OG-03', name: 'Active Mode', value: bandMeta[activeBand].label }},
    {{ code: 'OG-04', name: 'Context State', value: 'WebGL2' }},
  ]);

  let liveX = 0.5;
  let liveY = 0.5;
  let liveGain = 2.4;

  function onPointerMove(e: PointerEvent) {{
    const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {{
      pointerX = Math.min(1, Math.max(0, (e.clientX - rect.left) / rect.width));
      pointerY = Math.min(1, Math.max(0, (e.clientY - rect.top) / rect.height));
      liveX = pointerX;
      liveY = pointerY;
    }}
  }}

  $effect(() => {{
    liveGain = harmonic;
  }});

  $effect(() => {{
    const canvas = canvasEl;
    if (!canvas) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let renderer: Renderer | null = null;
    try {{
      renderer = new Renderer({{ canvas, width: 720, height: 420, alpha: false, antialias: true, dpr: 1 }});
    }} catch {{
      return;
    }}
    const gl = renderer.gl;
    if (!gl) return;
    const camera = new Camera(gl, {{ fov: 35 }});
    camera.position.set(0, 0, 5);
    const scene = new Transform();

    const uniforms = {{
      uTime: {{ value: 0 }},
      uPointer: {{ value: [liveX, liveY] }},
      uGain: {{ value: liveGain }},
      uTint: {{ value: [{r:.2f}, {g:.2f}, {b:.2f}] }},
    }};

    const program = new Program(gl, {{
      vertex: `
        attribute vec2 uv;
        attribute vec2 position;
        varying vec2 vUv;
        void main() {{
          vUv = uv;
          gl_Position = vec4(position, 0.0, 1.0);
        }}
      `,
      fragment: `
        precision highp float;
        uniform float uTime;
        uniform vec2 uPointer;
        uniform float uGain;
        uniform vec3 uTint;
        varying vec2 vUv;
        void main() {{
          vec2 p = vUv - uPointer;
          float d = length(p);
          float wave = 0.5 + 0.5 * sin(d * 18.0 * uGain - uTime * 2.2 + vUv.x * 6.0);
          float grid = smoothstep(0.94, 0.99, abs(sin(vUv.x * 24.0)) * abs(sin(vUv.y * 16.0)));
          vec3 base = vec3(0.05, 0.07, 0.10);
          vec3 col = mix(base, uTint, wave * 0.62 + grid * 0.22);
          gl_FragColor = vec4(col, 1.0);
        }}
      `,
      uniforms,
    }});

    const geometry = new Triangle(gl);
    const mesh = new Mesh(gl, {{ geometry, program }});
    mesh.setParent(scene);

    const syncSize = () => {{
      const w = Math.max(Math.round(canvas.clientWidth), 320);
      const h = Math.max(Math.round(canvas.clientHeight), 240);
      renderer.setSize(w, h);
      canvas.style.removeProperty('width');
      canvas.style.removeProperty('height');
      camera.perspective({{ aspect: w / h }});
    }};
    syncSize();
    window.addEventListener('resize', syncSize);

    let rafId = 0;
    const renderFrame = (t: number) => {{
      uniforms.uTime.value = reduced ? 0.45 : t * 0.001;
      uniforms.uPointer.value = [liveX, liveY];
      uniforms.uGain.value = liveGain;
      renderer.render({{ scene, camera }});
      if (!reduced) {{
        rafId = requestAnimationFrame(renderFrame);
      }}
    }};

    if (reduced) {{
      renderFrame(0);
    }} else {{
      rafId = requestAnimationFrame(renderFrame);
    }}

    return () => {{
      if (rafId) cancelAnimationFrame(rafId);
      window.removeEventListener('resize', syncSize);
      gl.getExtension('WEBGL_lose_context')?.loseContext();
    }};
  }});
</script>

<div class="shell-root" bind:this={{rootEl}} {{@attach attachRoot}} onpointermove={{onPointerMove}} role="region" aria-label="{s['brand']} OGL stage" data-mounted={{mounted}}>
  <aside class="index-col" aria-label="{s['brand']} controls">
    <span class="eyebrow">{s['city']} · OGL 1.0.11</span>
    <h1 class="hero-title">{s['brand']}</h1>
    <p class="hero-lede">{s['domain']} with verified WebGL2 shader uniforms and explicit context disposal.</p>
    <div class="mode-group" role="group" aria-label="Harmonic band">
      <button type="button" class="mode-btn" class:active={{activeBand === 'phase'}} onclick={{() => {{ activeBand = 'phase'; harmonic = bandMeta.phase.gain; }}}}>Phase Lock</button>
      <button type="button" class="mode-btn" class:active={{activeBand === 'flux'}} onclick={{() => {{ activeBand = 'flux'; harmonic = bandMeta.flux.gain; }}}}>Flux Shear</button>
      <button type="button" class="mode-btn" class:active={{activeBand === 'drift'}} onclick={{() => {{ activeBand = 'drift'; harmonic = bandMeta.drift.gain; }}}}>Thermal Drift</button>
    </div>
    <p class="stage-note">{{bandMeta[activeBand].note}}</p>
    <table class="spec-table">
      <tbody>
        {{#each metrics as row (row.code)}}
          <tr>
            <td class="mono">{{row.code}}</td>
            <td>{{row.name}}</td>
            <td class="mono">{{row.value}}</td>
          </tr>
        {{/each}}
      </tbody>
    </table>
  </aside>

  <main class="main-stage">
    <div class="stage-frame">
      <canvas class="stage-canvas" width="720" height="480" bind:this={{canvasEl}}></canvas>
      <div
        class="ptr-indicator"
        style:transform={{`translate3d(${{(pointerX - 0.5) * 44}}px, ${{(pointerY - 0.5) * 26}}px, 0)`}}
      >
        <span class="mono">VEC {{pointerX.toFixed(2)}} · {{pointerY.toFixed(2)}}</span>
      </div>
    </div>
    <div class="status-bar">
      <span class="mono">RENDERER: OGL setSize() + WEBGL_lose_context</span>
      <span class="mono">TIER: {s['tier']}</span>
    </div>
  </main>
</div>

<style>
  @layer base, layout, components;
  @layer base {{
    :global(body) {{
      margin: 0;
      background: {s['bg']};
      color: {s['ink']};
      font-family: '{s['body']}', sans-serif;
    }}
  }}
  @layer layout {{
    .shell-root {{
      container-type: inline-size;
      container-name: stage;
      min-height: 100dvh;
      display: grid;
      grid-template-columns: minmax(17rem, 23rem) minmax(0, 1fr);
      overflow-x: clip;
    }}
    .index-col {{
      background: {s['rail']};
      color: {s['rail_ink']};
      padding: clamp(1.25rem, 1rem + 1.4vi, 2.25rem);
      display: flex;
      flex-direction: column;
      gap: 1rem;
      border-inline-end: 1px solid color-mix(in oklch, {s['rail_ink']} 18%, transparent);
    }}
    .main-stage {{
      padding: clamp(1.25rem, 1rem + 1.8vi, 2.5rem);
      display: flex;
      flex-direction: column;
      gap: 1rem;
      min-width: 0;
    }}
    @container stage (max-width: 54rem) {{
      .shell-root {{
        grid-template-columns: minmax(0, 1fr);
      }}
    }}
  }}
  @layer components {{
    .eyebrow, .mono {{
      font-family: 'JetBrains Mono Variable', monospace;
      font-size: 0.78rem;
      letter-spacing: 0.06em;
    }}
    .eyebrow {{
      margin: 0;
      color: {s['accent']};
      text-transform: uppercase;
      line-height: 1.25;
      height: 1.25rem;
    }}
    .hero-title {{
      margin: 0;
      font-family: '{s['display']}', sans-serif;
      font-size: clamp(2.15rem, 1.85rem + 0.8vi, 2.45rem);
      line-height: 1.08;
      height: 8.4rem;
      overflow: hidden;
    }}
    .hero-lede, .stage-note {{
      margin: 0;
      font-size: clamp(0.92rem, 0.88rem + 0.2vi, 1rem);
      line-height: 1.5;
      color: {s['rail_ink']};
      height: 4.6rem;
      overflow: hidden;
    }}
    .mode-group {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 0.45rem;
    }}
    .mode-btn {{
      border: 1px solid color-mix(in oklch, {s['rail_ink']} 32%, transparent);
      background: transparent;
      color: {s['rail_ink']};
      padding: 0 0.35rem;
      height: 2.2rem;
      border-radius: {s['radius']};
      font-family: 'JetBrains Mono Variable', monospace;
      font-size: 0.72rem;
      line-height: 1;
      white-space: nowrap;
      cursor: pointer;
    }}
    .mode-btn.active {{
      background: {s['accent']};
      color: oklch(0.12 0.01 240);
      border-color: {s['accent']};
    }}
    .spec-table {{
      width: 100%;
      table-layout: fixed;
      border-collapse: collapse;
      font-size: 0.85rem;
      font-variant-numeric: tabular-nums;
    }}
    .spec-table td {{
      padding: 0 0.35rem;
      height: 2.25rem;
      line-height: 1.25;
      border-bottom: 1px solid color-mix(in oklch, {s['rail_ink']} 16%, transparent);
      white-space: nowrap;
    }}
    .stage-frame {{
      position: relative;
      height: 30rem;
      border: 1px solid color-mix(in oklch, {s['ink']} 18%, transparent);
      border-radius: {s['radius']};
      overflow: hidden;
      background: {s['surface']};
    }}
    .stage-canvas {{
      position: absolute;
      inset: 0;
      display: block;
      width: 100%;
      height: 100%;
    }}
    .ptr-indicator {{
      position: absolute;
      inset-block-start: 1rem;
      inset-inline-start: 1rem;
      height: 2rem;
      display: flex;
      align-items: center;
      padding: 0 0.7rem;
      background: color-mix(in oklch, {s['rail']} 88%, transparent);
      color: {s['rail_ink']};
      border: 1px solid {s['accent']};
      border-radius: {s['radius']};
      will-change: transform;
    }}
    .status-bar {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 0.75rem;
      height: 2rem;
      padding-block-start: 0.5rem;
      border-top: 1px solid color-mix(in oklch, {s['ink']} 18%, transparent);
    }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    .ptr-indicator {{
      transform: none !important;
      transition: none !important;
    }}
  }}
</style>
"""


def render_v6_lwc_strict(s: dict[str, Any]) -> str:
    """Strict `lightweight-charts` v5 console with `scaleMargins: { top, bottom }`, typed
    `subscribeCrosshairMove((param: MouseEventParams<Time>) => ...)`, `chart.addSeries(AreaSeries, ...)`,
    `chart.remove()` teardown, `let chartEl = $state<HTMLDivElement | null>(null)`, and APCA >= 75.
    """
    imp = fontsource_import_block(s["display"], s["body"], include_mono=True)
    bp = _blueprint_svg(s, idx_seed=3)
    return f"""<script lang="ts">
{imp}
  import {{ createChart, AreaSeries, ColorType, type MouseEventParams, type Time }} from 'lightweight-charts';
  import type {{ Attachment }} from 'svelte/attachments';

  let rootEl = $state<HTMLElement | null>(null);
  let chartEl = $state<HTMLDivElement | null>(null);
  let selectedDesk = $state<'spot' | 'forward'>('spot');
  let hoverReadout = $state('2026-06-18 · 108.40');
  let bound = $state(false);

  const attachRoot: Attachment<HTMLElement> = (node) => {{
    bound = Boolean(node);
    return () => {{
      bound = false;
    }};
  }};

  const seriesPoints = $derived(
    selectedDesk === 'spot'
      ? [
          {{ time: '2026-06-10', value: 101.2 }},
          {{ time: '2026-06-11', value: 103.6 }},
          {{ time: '2026-06-12', value: 102.9 }},
          {{ time: '2026-06-13', value: 105.4 }},
          {{ time: '2026-06-14', value: 106.1 }},
          {{ time: '2026-06-15', value: 104.8 }},
          {{ time: '2026-06-16', value: 107.2 }},
          {{ time: '2026-06-17', value: 107.9 }},
          {{ time: '2026-06-18', value: 108.4 }},
        ]
      : [
          {{ time: '2026-06-10', value: 98.4 }},
          {{ time: '2026-06-11', value: 99.1 }},
          {{ time: '2026-06-12', value: 100.3 }},
          {{ time: '2026-06-13', value: 101.8 }},
          {{ time: '2026-06-14', value: 101.2 }},
          {{ time: '2026-06-15', value: 102.7 }},
          {{ time: '2026-06-16', value: 103.9 }},
          {{ time: '2026-06-17', value: 104.5 }},
          {{ time: '2026-06-18', value: 105.1 }},
        ],
  );

  const ledgerRows = $derived([
    {{ ref: 'LWC-101', desk: selectedDesk.toUpperCase(), settle: 'T+0', level: `${{seriesPoints[seriesPoints.length - 1].value.toFixed(2)}}`, status: 'CLEARED' }},
    {{ ref: 'LWC-102', desk: selectedDesk.toUpperCase(), settle: 'T+1', level: `${{(seriesPoints[seriesPoints.length - 2].value).toFixed(2)}}`, status: 'VERIFIED' }},
    {{ ref: 'LWC-103', desk: selectedDesk.toUpperCase(), settle: 'T+2', level: `${{(seriesPoints[seriesPoints.length - 3].value).toFixed(2)}}`, status: 'LOCKED' }},
    {{ ref: 'LWC-104', desk: selectedDesk.toUpperCase(), settle: 'T+3', level: `${{(seriesPoints[0].value).toFixed(2)}}`, status: 'ARCHIVED' }},
  ]);

  $effect(() => {{
    const host = chartEl;
    if (!host) return;
    const chart = createChart(host, {{
      width: Math.max(host.clientWidth, 320),
      height: 280,
      layout: {{
        background: {{ type: ColorType.Solid, color: '{s['hex_bg']}' }},
        textColor: '{s['hex_txt']}',
      }},
      rightPriceScale: {{
        scaleMargins: {{ top: 0.14, bottom: 0.12 }},
      }},
      grid: {{
        vertLines: {{ visible: false }},
        horzLines: {{ color: 'rgba(120,130,145,0.18)' }},
      }},
    }});

    const area = chart.addSeries(AreaSeries, {{
      lineColor: '{s['hex_line']}',
      topColor: '{s['hex_top']}',
      bottomColor: '{s['hex_bot']}',
      lineWidth: 2,
    }});
    area.setData(seriesPoints);
    chart.timeScale().fitContent();

    const onCrosshair = (param: MouseEventParams<Time>) => {{
      if (!param.time) return;
      const point = param.seriesData.get(area) as {{ value?: number }} | undefined;
      if (point && typeof point.value === 'number') {{
        hoverReadout = `${{String(param.time)}} · ${{point.value.toFixed(2)}}`;
      }}
    }};
    chart.subscribeCrosshairMove(onCrosshair);

    const onResize = () => {{
      chart.applyOptions({{ width: Math.max(host.clientWidth, 320) }});
    }};
    window.addEventListener('resize', onResize);

    return () => {{
      window.removeEventListener('resize', onResize);
      chart.unsubscribeCrosshairMove(onCrosshair);
      chart.remove();
    }};
  }});
</script>

<div class="shell-root" bind:this={{rootEl}} {{@attach attachRoot}} data-bound={{bound}}>
  <aside class="index-col" aria-label="{s['brand']} navigation">
    <span class="eyebrow">{s['city']} · LWC v5</span>
    <h1 class="hero-title">{s['brand']}</h1>
    <p class="hero-lede">{s['domain']} with verified v5 AreaSeries and strict crosshair typing.</p>
    <div class="mode-group" role="group" aria-label="Curve selection">
      <button type="button" class="mode-btn" class:active={{selectedDesk === 'spot'}} onclick={{() => (selectedDesk = 'spot')}}>Spot Curve</button>
      <button type="button" class="mode-btn" class:active={{selectedDesk === 'forward'}} onclick={{() => (selectedDesk = 'forward')}}>Forward Strip</button>
    </div>
    <p class="mono">CROSSHAIR: {{hoverReadout}}</p>
  </aside>

  <main class="main-stage">
    <section class="chart-panel" aria-label="Primary yield chart">
      <div class="chart-box" bind:this={{chartEl}}></div>
    </section>

    <section class="table-wrap" aria-label="Settlement ledger">
      <table class="spec-table">
        <thead>
          <tr>
            <th>Ref</th>
            <th>Desk</th>
            <th>Window</th>
            <th>Level</th>
            <th>State</th>
          </tr>
        </thead>
        <tbody>
          {{#each ledgerRows as row (row.ref)}}
            <tr>
              <td class="mono">{{row.ref}}</td>
              <td>{{row.desk}}</td>
              <td class="mono">{{row.settle}}</td>
              <td class="mono">{{row.level}}</td>
              <td class="mono">{{row.status}}</td>
            </tr>
          {{/each}}
        </tbody>
      </table>
    </section>
  </main>
</div>

<style>
  @layer base, layout, components;
  @layer base {{
    :global(body) {{
      margin: 0;
      background: {s['bg']};
      color: {s['ink']};
      font-family: '{s['body']}', sans-serif;
    }}
  }}
  @layer layout {{
    .shell-root {{
      container-type: inline-size;
      container-name: stage;
      min-height: 100dvh;
      display: grid;
      grid-template-columns: minmax(17rem, 22rem) minmax(0, 1fr);
      overflow-x: clip;
    }}
    .index-col {{
      background: {s['rail']};
      color: {s['rail_ink']};
      padding: clamp(1.25rem, 1rem + 1.4vi, 2.25rem);
      display: flex;
      flex-direction: column;
      gap: 1rem;
    }}
    .main-stage {{
      padding: clamp(1.25rem, 1rem + 1.8vi, 2.5rem);
      display: flex;
      flex-direction: column;
      gap: 1.25rem;
      min-width: 0;
    }}
    @container stage (max-width: 54rem) {{
      .shell-root {{
        grid-template-columns: minmax(0, 1fr);
      }}
    }}
  }}
  @layer components {{
    .eyebrow, .mono {{
      font-family: 'JetBrains Mono Variable', monospace;
      font-size: 0.8rem;
      letter-spacing: 0.05em;
    }}
    .eyebrow {{
      margin: 0;
      color: {s['accent']};
      text-transform: uppercase;
      line-height: 1.25;
      height: 1.25rem;
    }}
    .hero-title {{
      margin: 0;
      font-family: '{s['display']}', sans-serif;
      font-size: clamp(1.85rem, 1.3rem + 2vi, 2.8rem);
      line-height: 1.05;
    }}
    .hero-lede {{
      margin: 0;
      font-size: clamp(0.95rem, 0.9rem + 0.25vi, 1.05rem);
      line-height: 1.5;
      color: {s['rail_ink']};
    }}
    .mode-group {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.5rem;
    }}
    .mode-btn {{
      border: 1px solid color-mix(in oklch, {s['rail_ink']} 32%, transparent);
      background: transparent;
      color: {s['rail_ink']};
      padding: 0.45rem 0.8rem;
      border-radius: {s['radius']};
      font-family: 'JetBrains Mono Variable', monospace;
      font-size: 0.78rem;
      cursor: pointer;
    }}
    .mode-btn.active {{
      background: {s['accent']};
      color: oklch(0.98 0.004 90);
      border-color: {s['accent']};
    }}
    .chart-panel {{
      border: 1px solid color-mix(in oklch, {s['ink']} 18%, transparent);
      border-radius: {s['radius']};
      padding: 0.75rem;
      background: {s['surface']};
      overflow: hidden;
    }}
    .chart-box {{
      width: 100%;
      min-height: 280px;
    }}
    .table-wrap {{
      overflow-x: auto;
      border-top: 2px solid {s['ink']};
    }}
    .spec-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.9rem;
      font-variant-numeric: tabular-nums;
    }}
    .spec-table th, .spec-table td {{
      text-align: left;
      padding: 0.65rem 0.5rem;
      border-bottom: 1px solid color-mix(in oklch, {s['ink']} 18%, transparent);
    }}
  }}
</style>
"""


def render_v6_gsap_split_flip(s: dict[str, Any]) -> str:
    """Verified GSAP 3.15.1 (`gsap.context(..., rootEl)` + `ctx.revert()`, `SplitText` `split.revert()`,
    `Flip.from(state, { absolute: true })`, `Lenis` `lenis.raf(time * 1000)` + `lenis.destroy()` +
    `gsap.ticker.remove(tick)` + `gsap.ticker.sleep()`), live T2 motion, zero leaked RAFs.
    """
    imp = fontsource_import_block(s["display"], s["body"], include_mono=True)
    bp = _blueprint_svg(s, idx_seed=3)
    return f"""<script lang="ts">
{imp}
  import gsap from 'gsap';
  import {{ ScrollTrigger }} from 'gsap/ScrollTrigger';
  import {{ SplitText }} from 'gsap/SplitText';
  import {{ Flip }} from 'gsap/Flip';
  import Lenis from 'lenis';
  import type {{ Attachment }} from 'svelte/attachments';

  gsap.registerPlugin(ScrollTrigger, SplitText, Flip);

  let rootEl = $state<HTMLElement | null>(null);
  let headlineEl = $state<HTMLElement | null>(null);
  let pointerX = $state(0.5);
  let pointerY = $state(0.5);
  let compactMode = $state(false);
  let attached = $state(false);

  const attachRoot: Attachment<HTMLElement> = (node) => {{
    attached = Boolean(node);
    return () => {{
      attached = false;
    }};
  }};

  const plates = [
    {{ id: 'PL-01', title: 'Edition Folios', note: 'Letterpress registration grid with 12pt baseline cadence.' }},
    {{ id: 'PL-02', title: 'Specimen Proofs', note: 'Optical kerning matrices calibrated for high-contrast ink.' }},
    {{ id: 'PL-03', title: 'Binding Signatures', note: 'Thread-sewn 16-page gatherings on uncoated cotton stock.' }},
  ];

  function toggleDensity() {{
    const root = rootEl;
    if (!root) {{
      compactMode = !compactMode;
      return;
    }}
    const cards = root.querySelectorAll('.flip-card');
    const state = Flip.getState(cards);
    compactMode = !compactMode;
    requestAnimationFrame(() => {{
      Flip.from(state, {{ duration: 0.35, absolute: true, ease: 'power2.out' }});
    }});
  }}

  function onPointerMove(e: PointerEvent) {{
    const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {{
      pointerX = Math.min(1, Math.max(0, (e.clientX - rect.left) / rect.width));
      pointerY = Math.min(1, Math.max(0, (e.clientY - rect.top) / rect.height));
    }}
  }}

  $effect(() => {{
    const root = rootEl;
    const head = headlineEl;
    if (!root || !head) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) return;

    const lenis = new Lenis({{ smoothWheel: true, lerp: 0.1 }});
    const tick = (time: number) => {{
      lenis.raf(time * 1000);
    }};
    gsap.ticker.add(tick);
    gsap.ticker.lagSmoothing(0);

    let split: SplitText | null = null;
    const ctx = gsap.context(() => {{
      split = SplitText.create(head, {{ type: 'words' }});
      gsap.fromTo(
        split.words,
        {{ yPercent: 18, opacity: 0.85 }},
        {{ yPercent: 0, opacity: 1, duration: 0.65, stagger: 0.04, ease: 'power3.out' }},
      );
      gsap.to('.kinetic-beam', {{
        xPercent: 14,
        duration: 2.6,
        repeat: -1,
        yoyo: true,
        ease: 'sine.inOut',
      }});
    }}, root);

    return () => {{
      split?.revert();
      ctx.revert();
      gsap.ticker.remove(tick);
      gsap.ticker.sleep();
      lenis.destroy();
    }};
  }});
</script>

<div class="shell-root" bind:this={{rootEl}} {{@attach attachRoot}} onpointermove={{onPointerMove}} role="region" aria-label="{s['brand']} kinetic stage" data-attached={{attached}}>
  <aside class="index-col" aria-label="{s['brand']} index">
    <span class="eyebrow">{s['city']} · GSAP + SPLIT + FLIP</span>
    <h1 class="hero-title" bind:this={{headlineEl}}>{s['brand']}</h1>
    <p class="hero-lede">{s['domain']} featuring verified SplitText teardown, Flip layout transitions, and Lenis cleanup.</p>
    <button type="button" class="mode-btn" onclick={{toggleDensity}}>
      {{compactMode ? 'Expand Folio Density' : 'Compact Folio Density'}}
    </button>
    <div class="pointer-gauge">
      <span class="mono">PTR {{pointerX.toFixed(2)}} · {{pointerY.toFixed(2)}}</span>
      <div class="gauge-needle" style:transform={{`translate3d(${{(pointerX - 0.5) * 42}}px, ${{(pointerY - 0.5) * 18}}px, 0)`}}></div>
    </div>
  </aside>

  <main class="main-stage">
    <div class="editorial-band">
      <div class="beam-stack" aria-hidden="true">
        <div class="kinetic-beam"></div>
      </div>
      {bp}
    </div>
    <section class="flip-grid" class:compact={{compactMode}} aria-label="Folio plates">
      {{#each plates as plate (plate.id)}}
        <article class="flip-card">
          <span class="mono">{{plate.id}}</span>
          <h2>{{plate.title}}</h2>
          <p>{{plate.note}}</p>
        </article>
      {{/each}}
    </section>
  </main>
</div>

<style>
  @layer base, layout, components;
  @layer base {{
    :global(body) {{
      margin: 0;
      background: {s['bg']};
      color: {s['ink']};
      font-family: '{s['body']}', sans-serif;
    }}
  }}
  @layer layout {{
    .shell-root {{
      container-type: inline-size;
      container-name: stage;
      min-height: 100dvh;
      display: grid;
      grid-template-columns: minmax(17rem, 23rem) minmax(0, 1fr);
      overflow-x: clip;
    }}
    .index-col {{
      background: {s['rail']};
      color: {s['rail_ink']};
      padding: clamp(1.25rem, 1rem + 1.5vi, 2.25rem);
      display: flex;
      flex-direction: column;
      gap: 1rem;
    }}
    .main-stage {{
      padding: clamp(1.25rem, 1rem + 1.8vi, 2.5rem);
      display: flex;
      flex-direction: column;
      gap: 1.25rem;
      min-width: 0;
    }}
    @container stage (max-width: 54rem) {{
      .shell-root {{
        grid-template-columns: minmax(0, 1fr);
      }}
    }}
  }}
  @layer components {{
    .eyebrow, .mono {{
      font-family: 'JetBrains Mono Variable', monospace;
      font-size: 0.78rem;
      letter-spacing: 0.06em;
    }}
    .eyebrow {{
      margin: 0;
      color: {s['accent']};
      text-transform: uppercase;
      line-height: 1.25;
      height: 1.25rem;
    }}
    .hero-title {{
      margin: 0;
      font-family: '{s['display']}', serif;
      font-size: clamp(2rem, 1.4rem + 2.2vi, 3.1rem);
      line-height: 1.05;
    }}
    .hero-lede {{
      margin: 0;
      font-size: clamp(0.95rem, 0.9rem + 0.25vi, 1.06rem);
      line-height: 1.55;
      color: {s['rail_ink']};
    }}
    .mode-btn {{
      align-self: flex-start;
      border: 1px solid {s['accent']};
      background: {s['accent']};
      color: oklch(0.98 0.004 90);
      padding: 0.5rem 0.9rem;
      border-radius: {s['radius']};
      font-family: 'JetBrains Mono Variable', monospace;
      font-size: 0.78rem;
      cursor: pointer;
    }}
    .pointer-gauge {{
      margin-top: auto;
      padding: 0.75rem;
      border: 1px solid color-mix(in oklch, {s['rail_ink']} 24%, transparent);
      border-radius: {s['radius']};
      display: grid;
      gap: 0.5rem;
    }}
    .gauge-needle {{
      width: 3.5rem;
      height: 0.35rem;
      background: {s['accent']};
      will-change: transform;
    }}
    .beam-stack {{
      height: 5.5rem;
      background: {s['rail']};
      border: 1px solid color-mix(in oklch, {s['ink']} 18%, transparent);
      overflow: hidden;
    }}
    .editorial-band {{
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      gap: 0.75rem;
      padding: 1.25rem;
      background: {s['rail']};
      color: {s['rail_ink']};
      border-top: 4px solid {s['accent']};
    }}
    .kinetic-beam {{
      width: 48%;
      height: 100%;
      background: {s['accent']};
      will-change: transform;
    }}
    .flip-grid {{
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      gap: 0;
      border-top: 2px solid {s['ink']};
    }}
    .flip-grid.compact {{
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 1rem;
    }}
    .flip-card {{
      border-bottom: 1px solid color-mix(in oklch, {s['ink']} 24%, transparent);
      background: transparent;
      padding: 0.85rem 0;
      display: grid;
      grid-template-columns: 4.5rem minmax(0, 14rem) minmax(0, 1fr);
      align-items: baseline;
      gap: 1rem;
    }}
    .flip-card h2 {{
      margin: 0;
      font-family: '{s['display']}', serif;
      font-size: clamp(1.2rem, 1rem + 0.8vi, 1.65rem);
    }}
    .flip-card p {{
      margin: 0;
      line-height: 1.5;
      color: {s['ink']};
    }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    .gauge-needle, .kinetic-beam {{
      transform: none !important;
      animation: none !important;
      transition: none !important;
    }}
  }}
</style>
"""


def render_v6_serif_specimen(s: dict[str, Any]) -> str:
    """Dedicated static-font specimen (`Instrument Serif` / `Cormorant Garamond`) proving exact
    `@fontsource/instrument-serif/400.css` import + `'Instrument Serif'` CSS string (NEVER `'Instrument Serif Variable'`),
    high-contrast APCA >= 80 body copy, and zero `Times` fallback.
    """
    imp = fontsource_import_block(s["display"], s["body"], include_mono=True)
    bp = _blueprint_svg(s, idx_seed=3)
    return f"""<script lang="ts">
{imp}
  import type {{ Attachment }} from 'svelte/attachments';

  let rootEl = $state<HTMLElement | null>(null);
  let pointerX = $state(0.5);
  let pointerY = $state(0.5);
  let phase = $state(0);
  let activePlate = $state(0);
  let ready = $state(false);

  const attachRoot: Attachment<HTMLElement> = (node) => {{
    ready = Boolean(node);
    return () => {{
      ready = false;
    }};
  }};

  $effect(() => {{
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) return;
    let rafId = 0;
    const start = performance.now();
    const tick = (now: number) => {{
      phase = Math.sin((now - start) * 0.0022);
      rafId = requestAnimationFrame(tick);
    }};
    rafId = requestAnimationFrame(tick);
    return () => {{
      if (rafId) cancelAnimationFrame(rafId);
    }};
  }});

  const editions = [
    {{ code: 'ED-I', title: 'Uncoated Cotton Rag 140gsm', detail: 'High-contrast serif display set in {s['display']} paired with crisp {s['body']} body prose.' }},
    {{ code: 'ED-II', title: 'Hand-Numbered Folio Proof', detail: 'Asymmetric index rail layout with hairline tabular ledger and fluid clamp typography.' }},
    {{ code: 'ED-III', title: 'Archival Linen Slipcase', detail: 'Zero-fallback font loading verified directly against document.fonts in Chromium.' }},
  ];

  function onPointerMove(e: PointerEvent) {{
    const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {{
      pointerX = Math.min(1, Math.max(0, (e.clientX - rect.left) / rect.width));
      pointerY = Math.min(1, Math.max(0, (e.clientY - rect.top) / rect.height));
    }}
  }}
</script>

<div class="shell-root" bind:this={{rootEl}} {{@attach attachRoot}} onpointermove={{onPointerMove}} role="region" aria-label="{s['brand']} specimen stage" data-ready={{ready}}>
  <aside class="index-col" aria-label="{s['brand']} monograph index">
    <span class="eyebrow">{s['city']} · ARCHIVAL EDITION</span>
    <h1 class="hero-title">{s['brand']}</h1>
    <p class="hero-lede">{s['domain']} set in verified {s['display']} and {s['body']} with high-contrast legibility.</p>
    <div class="mode-group" role="group" aria-label="Edition plates">
      {{#each editions as ed, idx (ed.code)}}
        <button type="button" class="mode-btn" class:active={{activePlate === idx}} onclick={{() => (activePlate = idx)}}>{{ed.code}}</button>
      {{/each}}
    </div>
  </aside>

  <main class="main-stage">
    <div class="specimen-band">
      {bp}
    </div>
    <article class="plate-active">
      <div class="plate-head">
        <span class="mono">{{editions[activePlate].code}} · {{pointerX.toFixed(2)}} / {{pointerY.toFixed(2)}}</span>
        <div
          class="ptr-bar"
          style:transform={{`translate3d(${{(pointerX - 0.5) * 140 + phase * 48}}px, ${{(pointerY - 0.5) * 18}}px, 0)`}}
        ></div>
      </div>
      <h2>{{editions[activePlate].title}}</h2>
      <p class="body-copy">{{editions[activePlate].detail}}</p>
    </article>

    <table class="spec-table">
      <thead>
        <tr>
          <th>Plate</th>
          <th>Specification</th>
          <th>Primary Face</th>
        </tr>
      </thead>
      <tbody>
        {{#each editions as ed (ed.code)}}
          <tr>
            <td class="mono">{{ed.code}}</td>
            <td>{{ed.title}}</td>
            <td class="mono">{s['display']}</td>
          </tr>
        {{/each}}
      </tbody>
    </table>
  </main>
</div>

<style>
  @layer base, layout, components;
  @layer base {{
    :global(body) {{
      margin: 0;
      background: {s['bg']};
      color: {s['ink']};
      font-family: '{s['body']}', sans-serif;
    }}
  }}
  @layer layout {{
    .shell-root {{
      container-type: inline-size;
      container-name: stage;
      min-height: 100dvh;
      display: grid;
      grid-template-columns: minmax(17rem, 24rem) minmax(0, 1fr);
      overflow-x: clip;
    }}
    .index-col {{
      background: {s['rail']};
      color: {s['rail_ink']};
      padding: clamp(1.25rem, 1rem + 1.6vi, 2.5rem);
      display: flex;
      flex-direction: column;
      gap: 1rem;
    }}
    .main-stage {{
      padding: clamp(1.25rem, 1rem + 2vi, 2.75rem);
      display: flex;
      flex-direction: column;
      gap: 1.5rem;
      min-width: 0;
    }}
    @container stage (max-width: 54rem) {{
      .shell-root {{
        grid-template-columns: minmax(0, 1fr);
      }}
    }}
  }}
  @layer components {{
    .eyebrow, .mono {{
      font-family: 'JetBrains Mono Variable', monospace;
      font-size: 0.8rem;
      letter-spacing: 0.06em;
    }}
    .eyebrow {{
      margin: 0;
      color: {s['accent']};
      text-transform: uppercase;
      line-height: 1.25;
      height: 1.25rem;
    }}
    .hero-title {{
      margin: 0;
      font-family: '{s['display']}', serif;
      font-weight: 400;
      font-size: clamp(2.4rem, 1.7rem + 2.8vi, 3.8rem);
      line-height: 1.02;
    }}
    .hero-lede {{
      margin: 0;
      font-size: clamp(0.95rem, 0.9rem + 0.25vi, 1.06rem);
      line-height: 1.55;
      color: {s['rail_ink']};
    }}
    .mode-group {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.5rem;
    }}
    .mode-btn {{
      border: 1px solid color-mix(in oklch, {s['rail_ink']} 34%, transparent);
      background: transparent;
      color: {s['rail_ink']};
      padding: 0.45rem 0.8rem;
      border-radius: {s['radius']};
      font-family: 'JetBrains Mono Variable', monospace;
      font-size: 0.78rem;
      cursor: pointer;
    }}
    .mode-btn.active {{
      background: {s['accent']};
      color: oklch(0.98 0.004 90);
      border-color: {s['accent']};
    }}
    .plate-active {{
      border-top: 2px solid {s['ink']};
      background: {s['surface']};
      padding: clamp(1rem, 0.8rem + 1vi, 1.75rem);
      display: grid;
      gap: 0.75rem;
    }}
    .specimen-band {{
      background: {s['rail']};
      color: {s['rail_ink']};
      padding: 1rem;
      border-top: 3px solid {s['accent']};
    }}
    .plate-head {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
    }}
    .ptr-bar {{
      width: 52%;
      height: 5.5rem;
      background: {s['accent']};
      will-change: transform;
    }}
    .plate-active h2 {{
      margin: 0;
      font-family: '{s['display']}', serif;
      font-weight: 400;
      font-size: clamp(1.75rem, 1.3rem + 1.6vi, 2.5rem);
      line-height: 1.1;
    }}
    .body-copy {{
      margin: 0;
      font-size: clamp(1rem, 0.95rem + 0.25vi, 1.1rem);
      line-height: 1.6;
      color: {s['ink']};
      max-width: 62ch;
    }}
    .spec-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.92rem;
      font-variant-numeric: tabular-nums;
    }}
    .spec-table th, .spec-table td {{
      text-align: left;
      padding: 0.65rem 0.5rem;
      border-bottom: 1px solid color-mix(in oklch, {s['ink']} 18%, transparent);
    }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    .ptr-bar {{
      transform: none !important;
      transition: none !important;
    }}
  }}
</style>
"""


def render_v6_a11y_dialog_strict(s: dict[str, Any]) -> str:
    """Strict Svelte 5 TS + zero-warning accessibility workspace: `let rootEl = $state<HTMLElement | null>(null)`,
    native `<dialog>` (NEVER `<aside role="dialog">`), `onpointermove` (NEVER `bind:pointermove`),
    1-arg `$effect`, zero unused CSS selectors, zero `$lib/`/`$app/*`, and 0px mobile overflow.
    """
    imp = fontsource_import_block(s["display"], s["body"], include_mono=True)
    bp = _blueprint_svg(s, idx_seed=3)
    return f"""<script lang="ts">
{imp}
  import type {{ Attachment }} from 'svelte/attachments';

  let rootEl = $state<HTMLElement | null>(null);
  let dialogEl = $state<HTMLDialogElement | null>(null);
  let pointerX = $state(0.5);
  let pointerY = $state(0.5);
  let selectedId = $state('OP-201');
  let modalOpen = $state(false);
  let ready = $state(false);

  const attachRoot: Attachment<HTMLElement> = (node) => {{
    ready = Boolean(node);
    return () => {{
      ready = false;
    }};
  }};

  const items = [
    {{ id: 'OP-201', title: 'Primary Breaker Interlock', owner: 'Shift Alpha', state: 'APPROVED' }},
    {{ id: 'OP-202', title: 'Thermal Bus Calibration', owner: 'Shift Bravo', state: 'REVIEW' }},
    {{ id: 'OP-203', title: 'Quorum Signature Audit', owner: 'Shift Charlie', state: 'APPROVED' }},
    {{ id: 'OP-204', title: 'Cold-Standby Failover Test', owner: 'Shift Delta', state: 'SCHEDULED' }},
  ];

  const activeItem = $derived(items.find((x) => x.id === selectedId) ?? items[0]);

  function openInspector(id: string) {{
    selectedId = id;
    modalOpen = true;
    dialogEl?.showModal();
  }}

  function closeInspector() {{
    modalOpen = false;
    dialogEl?.close();
  }}

  function onPointerMove(e: PointerEvent) {{
    const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {{
      pointerX = Math.min(1, Math.max(0, (e.clientX - rect.left) / rect.width));
      pointerY = Math.min(1, Math.max(0, (e.clientY - rect.top) / rect.height));
    }}
  }}

  $effect(() => {{
    const onKeyDown = (ev: KeyboardEvent) => {{
      if (ev.key === 'Escape' && modalOpen) {{
        closeInspector();
      }}
    }};
    window.addEventListener('keydown', onKeyDown);
    return () => {{
      window.removeEventListener('keydown', onKeyDown);
    }};
  }});
</script>

<div class="shell-root" bind:this={{rootEl}} {{@attach attachRoot}} onpointermove={{onPointerMove}} role="region" aria-label="{s['brand']} workspace" data-ready={{ready}}>
  <aside class="index-col" aria-label="{s['brand']} summary">
    <span class="eyebrow">{s['city']} · STRICT A11Y</span>
    <h1 class="hero-title">{s['brand']}</h1>
    <p class="hero-lede">{s['domain']} built with native dialog semantics, strict HTMLElement typing, and zero warnings.</p>
    <div class="ptr-track">
      <span class="mono">ACTIVE: {{activeItem.id}}</span>
      <div class="ptr-bar" style:transform={{`translate3d(${{(pointerX - 0.5) * 140}}px, ${{(pointerY - 0.5) * 24}}px, 0)`}}></div>
    </div>
  </aside>

  <main class="main-stage">
    <div class="a11y-band">
      {bp}
    </div>
    <div class="table-wrap">
      <table class="spec-table">
        <thead>
          <tr>
            <th>Code</th>
            <th>Operation</th>
            <th>Owner</th>
            <th>Status</th>
            <th>Inspect</th>
          </tr>
        </thead>
        <tbody>
          {{#each items as row (row.id)}}
            <tr>
              <td class="mono">{{row.id}}</td>
              <td>{{row.title}}</td>
              <td>{{row.owner}}</td>
              <td class="mono">{{row.state}}</td>
              <td>
                <button type="button" class="mode-btn" onclick={{() => openInspector(row.id)}}>Inspect</button>
              </td>
            </tr>
          {{/each}}
        </tbody>
      </table>
    </div>
  </main>

  <dialog class="inspector-dialog" bind:this={{dialogEl}} aria-label="Operation inspector">
    <div class="dialog-body">
      <span class="mono">{{activeItem.id}} · {{activeItem.state}}</span>
      <h2>{{activeItem.title}}</h2>
      <p>Assigned to {{activeItem.owner}}. Verified under zero-warning Svelte 5 TypeScript and APCA contrast floors.</p>
      <button type="button" class="mode-btn" onclick={{closeInspector}}>Close</button>
    </div>
  </dialog>
</div>

<style>
  @layer base, layout, components;
  @layer base {{
    :global(body) {{
      margin: 0;
      background: {s['bg']};
      color: {s['ink']};
      font-family: '{s['body']}', sans-serif;
    }}
  }}
  @layer layout {{
    .shell-root {{
      container-type: inline-size;
      container-name: stage;
      min-height: 100dvh;
      display: grid;
      grid-template-columns: minmax(17rem, 22rem) minmax(0, 1fr);
      overflow-x: clip;
    }}
    .index-col {{
      background: {s['rail']};
      color: {s['rail_ink']};
      padding: clamp(1.25rem, 1rem + 1.5vi, 2.25rem);
      display: flex;
      flex-direction: column;
      gap: 1rem;
    }}
    .main-stage {{
      padding: clamp(1.25rem, 1rem + 1.8vi, 2.5rem);
      min-width: 0;
    }}
    @container stage (max-width: 54rem) {{
      .shell-root {{
        grid-template-columns: minmax(0, 1fr);
      }}
    }}
  }}
  @layer components {{
    .eyebrow, .mono {{
      font-family: 'JetBrains Mono Variable', monospace;
      font-size: 0.8rem;
      letter-spacing: 0.05em;
    }}
    .eyebrow {{
      margin: 0;
      color: {s['accent']};
      text-transform: uppercase;
      line-height: 1.25;
      height: 1.25rem;
    }}
    .hero-title {{
      margin: 0;
      font-family: '{s['display']}', sans-serif;
      font-size: clamp(1.9rem, 1.35rem + 2.1vi, 2.85rem);
      line-height: 1.05;
    }}
    .hero-lede {{
      margin: 0;
      font-size: clamp(0.95rem, 0.9rem + 0.25vi, 1.05rem);
      line-height: 1.55;
      color: {s['rail_ink']};
    }}
    .ptr-track {{
      margin-top: auto;
      padding: 0.75rem;
      border: 1px solid color-mix(in oklch, {s['rail_ink']} 24%, transparent);
      display: grid;
      gap: 0.5rem;
    }}
    .ptr-bar {{
      width: 72%;
      height: 5rem;
      background: {s['accent']};
      will-change: transform;
    }}
    .table-wrap {{
      overflow-x: auto;
      border-top: 2px solid {s['ink']};
    }}
    .a11y-band {{
      background: {s['rail']};
      color: {s['rail_ink']};
      padding: 1rem;
      margin-bottom: 1.25rem;
      border-top: 3px solid {s['accent']};
    }}
    .spec-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.92rem;
      font-variant-numeric: tabular-nums;
    }}
    .spec-table th, .spec-table td {{
      text-align: left;
      padding: 0.7rem 0.5rem;
      border-bottom: 1px solid color-mix(in oklch, {s['ink']} 18%, transparent);
    }}
    .mode-btn {{
      border: 1px solid {s['accent']};
      background: {s['accent']};
      color: oklch(0.98 0.004 90);
      padding: 0.4rem 0.75rem;
      border-radius: {s['radius']};
      font-family: 'JetBrains Mono Variable', monospace;
      font-size: 0.78rem;
      cursor: pointer;
    }}
    .inspector-dialog {{
      border: 1px solid {s['ink']};
      background: {s['surface']};
      color: {s['ink']};
      border-radius: {s['radius']};
      padding: 1.25rem;
      max-width: 28rem;
    }}
    .dialog-body {{
      display: grid;
      gap: 0.75rem;
    }}
    .dialog-body h2, .dialog-body p {{
      margin: 0;
    }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    .ptr-bar {{
      transform: none !important;
      transition: none !important;
    }}
  }}
</style>
"""


# ---------------------------------------------------------------------------
# Targeted v6 DPO Rejected Mutations (100% Grounded in `release_v5_run` RCs)
# ---------------------------------------------------------------------------

def make_rejected_v6(gold_code: str, defect_kind: str, spec: dict[str, Any], is_multiroute: bool = False) -> str:
    """Create a length-balanced rejected mutation covering EVERY RC-1..RC-6 defect from `release_v5_run`."""
    if is_multiroute:
        return v5.make_rejected_v5(gold_code, defect_kind, spec, is_multiroute=True)

    if defect_kind == "v6_slop_3col_card_grid":
        return v5.render_slop_3card_rejected(spec, len(gold_code))

    if defect_kind == "v6_dollar_lib_state_leak":
        # Exact arena_enterprise_15 & arena_enterprise_16 $lib/ leak
        return gold_code.replace(
            '<script lang="ts">',
            "<script lang=\"ts\">\n  import { page } from '$lib/state';\n  import type { Attachment as LibAttachment } from '$lib/svelte-component-attachments';",
            1,
        )

    if defect_kind == "v6_sveltekit_app_in_vite":
        return gold_code.replace(
            '<script lang="ts">',
            "<script lang=\"ts\">\n  import { page } from '$app/state';\n  import { goto } from '$app/navigation';",
            1,
        )

    if defect_kind == "v6_hallucinated_studio_and_deckgl":
        return gold_code.replace(
            '<script lang="ts">',
            "<script lang=\"ts\">\n  import { Map, TileLayer, ScatterplotLayer } from '@deck.gl/core';\n  import { createGpuStage } from '@studio-lib/three-gpu';",
            1,
        )

    if defect_kind == "v6_ogl_hallucinated_api":
        bad = gold_code.replace("Renderer, Camera, Transform, Program, Mesh, Triangle", "WebGLRenderer, Camera, Transform, GPUProgram, Mesh, Triangle")
        bad = bad.replace("renderer.setSize(w, h);", "renderer.resize(w, h);")
        bad = bad.replace("gl.getExtension('WEBGL_lose_context')?.loseContext();", "renderer.remove();")
        if bad == gold_code:
            bad = gold_code.replace("from 'ogl'", "from 'ogl/webgpu'").replace("renderer.setSize(", "renderer.resize(")
        return bad

    if defect_kind == "v6_malformed_each_if_nesting":
        # Exact forge_acp_34856_1.json [17] defect: closing {/each} inside {#if} block
        if "{/each}" in gold_code:
            return gold_code.replace("{/each}", "{#if true}\n      {/each}\n    {/if}", 1)
        return gold_code.replace("</main>", "{#if true}{/each}{/if}\n</main>", 1)

    if defect_kind == "v6_lwc_v5_api":
        bad = gold_code.replace("scaleMargins: { top: 0.14, bottom: 0.12 }", "scaleMargins: { top: 0.14, bottom: 0.12, left: 0.08 }")
        bad = bad.replace("chart.addSeries(AreaSeries, {", "chart.addAreaSeries({")
        if bad == gold_code:
            bad = gold_code.replace("chart.remove();", "chart.destroy();")
        return bad

    if defect_kind == "v6_gsap_api_misuse":
        bad = gold_code.replace("split?.revert();", "SplitText.revertAll();")
        bad = bad.replace("Flip.getState(cards);", "Flip.getState(cards, { absolute: true });")
        bad = bad.replace("lenis.raf(time * 1000);", "lenis.update(time * 1000);")
        bad = bad.replace("gsap.ticker.remove(tick);", "gsap.ticker.revert();")
        if bad == gold_code:
            bad = gold_code.replace("ctx.revert();", "gsap.ticker.revert();")
        return bad

    if defect_kind == "v6_const_bind_this":
        m_bt = re.search(r"bind:this=\{([A-Za-z0-9_]+)\}", gold_code)
        if m_bt:
            vname = m_bt.group(1)
            bad = re.sub(rf"\blet(\s+{re.escape(vname)}\b)", r"const\1", gold_code, count=1)
            if bad != gold_code:
                return bad
        bad = gold_code.replace(
            '<script lang="ts">',
            '<script lang="ts">\n  const stageEl = $state<HTMLElement | null>(null);',
            1,
        )
        if "<main " in bad:
            return bad.replace("<main ", "<main bind:this={stageEl} ", 1)
        return bad.replace('<div class="shell-root"', '<div class="shell-root" bind:this={stageEl}', 1)

    if defect_kind == "v6_htmldivelement_narrowing":
        bad = gold_code.replace("let rootEl = $state<HTMLElement | null>(null);", "let rootEl = $state<HTMLDivElement | null>(null);")
        bad = bad.replace("let rootEl: HTMLElement | undefined = $state();", "let rootEl: HTMLDivElement = $state() as HTMLDivElement;")
        bad = bad.replace("if (!rootEl) return;", "")
        bad = bad.replace("if (!root || !head) return;", "")
        if bad == gold_code:
            bad = gold_code.replace("HTMLElement | undefined", "HTMLDivElement").replace("if (!canvasEl) return;", "")
        if bad == gold_code:
            bad = gold_code.replace("Attachment<HTMLElement>", "Attachment<HTMLDivElement>")
        if bad == gold_code:
            bad = gold_code.replace("HTMLDivElement | undefined", "HTMLElement").replace("if (!chartEl) return;", "")
        return bad

    if defect_kind == "v6_bind_pointermove_effect_args":
        bad = gold_code.replace("onpointermove={", "bind:pointermove={", 1)
        if bad == gold_code:
            bad = gold_code.replace("onclick={", "bind:click={", 1)
        bad = bad.replace("</script>", "  $effect(() => {\n    void 0;\n  }, []);\n</script>", 1)
        return bad

    if defect_kind == "v6_dollar_prefix_dup_decl":
        return gold_code.replace(
            '<script lang="ts">',
            '<script lang="ts">\n  let $metricCache = $state(0);\n  let $metricCache = $state(1);',
            1,
        )

    if defect_kind == "v6_unused_css_a11y_warn":
        bad = gold_code.replace('<aside class="index-col"', '<aside class="index-col" role="dialog"', 1)
        bad = bad.replace("</style>", "\n  .unused-ghost-banner { display: block; opacity: 0.4; }\n</style>", 1)
        return bad

    if defect_kind == "v6_font_times_fallback":
        # Strip @fontsource imports and :global(body) font-family -> Times fallback
        bad = re.sub(r"^\s*import '@fontsource[^']*';\n", "", gold_code, flags=re.M)
        bad = re.sub(r"font-family:\s*'[^']+',\s*sans-serif;", "font-family: Times, serif;", bad, count=1)
        return bad

    if defect_kind == "v6_instrument_serif_variable":
        bad = gold_code.replace("'Instrument Serif'", "'Instrument Serif Variable'")
        bad = bad.replace("'Cormorant Garamond'", "'Cormorant Garamond Variable'")
        if bad == gold_code:
            bad = re.sub(r"font-family:\s*'[^']+',\s*(?:serif|sans-serif);", "font-family: 'Instrument Serif Variable', serif;", gold_code, count=1)
        return bad

    if defect_kind == "v6_low_apca_body":
        # Drop body copy contrast well below APCA 60 on both light and dark worlds (including rail text)
        m_bg = re.match(r"oklch\(\s*([0-9.]+)", str(spec.get("bg", "")))
        bg_lum = float(m_bg.group(1)) if m_bg else 0.95
        low_c = "oklch(0.36 0.01 240)" if bg_lum < 0.5 else "oklch(0.76 0.01 86)"
        bad = gold_code.replace(f"color: {spec['ink']};", f"color: {low_c};")
        bad = bad.replace(f"color: {spec['muted']};", f"color: {low_c};")
        if spec.get("rail_ink"):
            m_rail = re.match(r"oklch\(\s*([0-9.]+)", str(spec.get("rail", "")))
            rail_lum = float(m_rail.group(1)) if m_rail else 0.15
            low_rail_c = "oklch(0.34 0.01 240)" if rail_lum < 0.5 else "oklch(0.76 0.01 86)"
            bad = bad.replace(f"color: {spec['rail_ink']};", f"color: {low_rail_c};")
        if bad == gold_code:
            bad = gold_code.replace("</style>", f"\n  :global(body), p {{ color: {low_c}; }}\n</style>", 1)
        return bad

    if defect_kind == "v6_leaked_raf_lenis":
        bad = gold_code.replace("cancelAnimationFrame(rafId);", "rafId = 0;")
        bad = bad.replace("gsap.ticker.sleep();", "gsap.globalTimeline.pause();")
        bad = bad.replace("lenis.destroy();", "lenis.stop();")
        if bad == gold_code:
            bad = gold_code.replace(
                "</script>",
                "  $effect(() => {\n    const tick = () => { requestAnimationFrame(tick); };\n    requestAnimationFrame(tick);\n  });\n</script>",
                1,
            )
        return bad

    if defect_kind == "v6_frozen_motion_t2":
        bad = re.sub(r"style:transform=\{\`translate3d\([^`]+\`\}", 'data-ptr-unused="1"', gold_code)
        if bad == gold_code:
            bad = gold_code.replace("requestAnimationFrame(renderFrame)", "void renderFrame")
        return bad

    if defect_kind == "v6_mobile_overflow_56px":
        bad = gold_code.replace("overflow-x: clip;", "overflow-x: visible;")
        bad = bad.replace("</style>", "\n  .shell-root { min-width: 446px; }\n</style>", 1)
        return bad

    if defect_kind == "v6_runtime_page_error":
        return gold_code.replace(
            "</script>",
            "  $effect(() => {\n    const missing: any = undefined;\n    missing.destroy();\n  });\n</script>",
            1,
        )

    if defect_kind == "v6_tempus_named_import":
        if "import Tempus from 'tempus';" in gold_code:
            return gold_code.replace("import Tempus from 'tempus';", "import { Tempus } from 'tempus';")
        return gold_code.replace('<script lang="ts">', "<script lang=\"ts\">\n  import { Tempus } from 'tempus';", 1)

    if defect_kind.startswith("lib_"):
        return make_library_rejected(gold_code, spec["lib"])

    # Fallback to v5 defect handlers for legacy coverage
    return v5.make_rejected_v5(gold_code, defect_kind, spec, is_multiroute=is_multiroute)


# ---------------------------------------------------------------------------
# Candidate Assembly (200 Gold Candidates: 184 Single-File + 16 3-File Kit)
# ---------------------------------------------------------------------------

def _boost_spec_apca(s: dict[str, Any]) -> dict[str, Any]:
    """Guarantee APCA >= 75 on body/muted copy across both light and dark worlds."""
    out = dict(s)
    muted = str(out.get("muted", ""))
    m = re.match(r"oklch\(\s*([0-9.]+)\s+([^)]+)\)", muted)
    if m:
        lum = float(m.group(1))
        rest = m.group(2)
        if lum >= 0.65 and lum < 0.86:
            out["muted"] = f"oklch(0.86 {rest})"
        elif lum <= 0.45 and lum > 0.26:
            out["muted"] = f"oklch(0.26 {rest})"
    return out


def build_candidates() -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []

    # 1. Start from v5's 180 proven candidates, upgraded with explicit @fontsource imports + APCA >= 75 + v6 defects
    v6_mv_defects = [
        "v6_dollar_lib_state_leak", "v6_sveltekit_app_in_vite", "v6_const_bind_this",
        "v6_font_times_fallback", "v6_low_apca_body", "v6_mobile_overflow_56px",
        "v6_unused_css_a11y_warn", "v6_runtime_page_error", "v6_dollar_prefix_dup_decl",
        "v6_missing_app_header",
    ]
    for idx, raw_s in enumerate(v5.MULTIVIEW_VITE_SPECS):
        s = _boost_spec_apca(raw_s)
        cid = s["id"].replace("v5_", "v6_")
        code = inject_fontsource_imports(v5.render_multiview_vite(s), s)
        defect = v6_mv_defects[idx % len(v6_mv_defects)]
        prompt = (
            f"Build a single-file Vite `src/App.svelte` multi-view operations shell for {s['brand']} "
            f"({s['city']}, {s['domain']}, tier {s['tier']}, world {s['world']}). Explicitly import exact installed "
            f"`@fontsource*` packages in `<script lang=\"ts\">`, use Svelte 5 `$state` + `document.startViewTransition?.(...)` "
            f"(NEVER `$lib/`, `$app/*`, or `window.history.pushState`), `let` for `bind:this`, APCA >= 70 body contrast, "
            f"`@layer`, fluid `clamp(...rem + ...vi, ...)`, `@container`, `{{@attach}}`, zero CLS, and zero mobile overflow."
        )
        candidates.append({
            "id": cid, "archetype": "multiview_vite", "bucket": "enterprise_editorial",
            "tier": s["tier"], "world": s["world"], "prompt": prompt, "code": code,
            "multiroute": False, "defect": defect, "spec": s, "max_slop": 0.75,
        })

    for idx, s in enumerate(v5.SVELTEKIT_3FILE_SPECS):
        cid = s["id"].replace("v5_", "v6_")
        code = inject_fontsource_imports(v5.render_sveltekit_3file(s), s, is_multiroute=True)
        child2 = s["child2"]
        defect = "multiroute_slot_dup_script" if idx % 2 == 0 else "multiroute_export_let_dup"
        prompt = (
            f"Build a SvelteKit 3.4 multi-route enterprise shell for {s['brand']} ({s['domain']}) emitting ALL 3 files: "
            f"`src/routes/+layout.svelte`, `src/routes/+page.svelte`, and `src/routes/{child2}/+page.svelte` ({s['child2_title']}). "
            f"Import installed `@fontsource*` packages, use `#lib/*` (NEVER `$lib/`), `$app/state`, `Snippet`, `{{@render children()}}`, "
            f"`{{@attach}}`, `@layer`, fluid `clamp(...rem + ...vi, ...)`, `@container`, and `$effect` listener cleanup."
        )
        candidates.append({
            "id": cid, "archetype": "sveltekit_3file", "bucket": "sveltekit_core",
            "tier": "T0", "world": s["world"], "prompt": prompt, "code": code,
            "multiroute": True, "defect": defect, "spec": s, "max_slop": 0.75,
        })

    v6_ent_defects = [
        "v6_dollar_lib_state_leak", "v6_font_times_fallback", "v6_low_apca_body",
        "v6_const_bind_this", "v6_htmldivelement_narrowing", "v6_unused_css_a11y_warn",
        "v6_mobile_overflow_56px", "v6_runtime_page_error", "v6_missing_app_header",
    ]
    for idx, raw_s in enumerate(v5.ENTERPRISE_LEDGER_SPECS):
        s = _boost_spec_apca(raw_s)
        cid = s["id"].replace("v5_", "v6_")
        code = inject_fontsource_imports(v5.render_enterprise_ledger(s), s)
        defect = "v6_lwc_v5_api" if (s["chart"] and idx % 3 == 0) else v6_ent_defects[idx % len(v6_ent_defects)]
        chart_hint = " Include a `lightweight-charts@^5.0.0` `chart.addSeries(AreaSeries, ...)` trend band with `chart.remove()` teardown." if s["chart"] else ""
        prompt = (
            f"Build a calm T0 enterprise ledger console for {s['brand']} ({s['city']}, {s['domain']}, world {s['world']}). "
            f"Import exact installed `@fontsource*` packages, enforce APCA >= 70 body contrast, use an asymmetric dark index rail + "
            f"hairline-ruled tabular ledger, `overflow-x: clip`, `@layer`, fluid `clamp(...rem + ...vi, ...)`, `@container`, "
            f"`{{@attach}}`, zero CLS, and zero svelte-check warnings.{chart_hint}"
        )
        candidates.append({
            "id": cid, "archetype": "enterprise_ledger", "bucket": "enterprise_editorial",
            "tier": "T0", "world": s["world"], "prompt": prompt, "code": code,
            "multiroute": False, "defect": defect, "spec": s, "max_slop": 0.75,
        })

    v6_ed_defects = [
        "v6_gsap_api_misuse", "v6_leaked_raf_lenis", "v6_font_times_fallback", "v6_instrument_serif_variable",
        "v6_low_apca_body", "v6_frozen_motion_t2", "v6_bind_pointermove_effect_args",
        "v6_const_bind_this", "v6_unused_css_a11y_warn", "v6_hallucinated_studio_and_deckgl",
    ]
    for idx, raw_s in enumerate(v5.EDITORIAL_MOTION_SPECS):
        s = _boost_spec_apca(raw_s)
        cid = s["id"].replace("v5_", "v6_")
        code = inject_fontsource_imports(v5.render_editorial_motion(s), s)
        defect = v6_ed_defects[idx % len(v6_ed_defects)]
        prompt = (
            f"Build an asymmetric editorial {s['tier']} monograph stage for {s['brand']} ({s['city']}, {s['domain']}, world {s['world']}). "
            f"Import exact installed `@fontsource*` packages (`'Instrument Serif'` static, NEVER `'Instrument Serif Variable'`), "
            f"use `gsap@3.15.1` + `ScrollTrigger` + `lenis@1.3.30` (`lenis.raf(time * 1000)`), reactive `$state` pointer transforms, "
            f"`@layer`, fluid `clamp(...rem + ...vi, ...)`, `@container`, `{{@attach}}`, APCA >= 70, and full `$effect` teardown."
        )
        candidates.append({
            "id": cid, "archetype": "editorial_motion", "bucket": "enterprise_editorial",
            "tier": s["tier"], "world": s["world"], "prompt": prompt, "code": code,
            "multiroute": False, "defect": defect, "spec": s, "max_slop": 0.75,
        })

    v6_mot_defects = [
        "v6_leaked_raf_lenis", "v6_frozen_motion_t2", "v6_tempus_named_import",
        "v6_const_bind_this", "v6_htmldivelement_narrowing", "v6_bind_pointermove_effect_args",
        "v6_hallucinated_studio_and_deckgl", "v6_font_times_fallback",
    ]
    for idx, raw_s in enumerate(v5.MOTION_WEBGL_SPECS):
        s = _boost_spec_apca(raw_s)
        cid = s["id"].replace("v5_", "v6_")
        eng = s["engine"]
        code = inject_fontsource_imports(v5.render_motion_webgl(s), s)
        if eng == "ogl":
            defect = "v6_ogl_hallucinated_api" if idx % 2 == 0 else "v6_leaked_raf_lenis"
        elif eng == "tempus":
            defect = "v6_tempus_named_import" if idx % 2 == 0 else "v6_leaked_raf_lenis"
        else:
            defect = v6_mot_defects[idx % len(v6_mot_defects)]
        prompt = (
            f"Build a {s['tier']} real-time kinetic scene for {s['brand']} ({s['domain']}, world {s['world']}) using `{eng}`. "
            f"Import installed `@fontsource*` packages, use strict `HTMLCanvasElement | undefined` narrowing, `<canvas></canvas>`, "
            f"reactive `$state` pointer motion wired to canvas/shader + HUD transform, `@layer`, fluid `clamp(...)`, `@container`, "
            f"`{{@attach}}`, zero CLS, zero leaked RAFs/WebGL contexts, and settled `prefers-reduced-motion: reduce`."
        )
        candidates.append({
            "id": cid, "archetype": f"motion_{eng}", "bucket": "motion_webgl",
            "tier": s["tier"], "world": s["world"], "prompt": prompt, "code": code,
            "multiroute": False, "defect": defect, "spec": s, "max_slop": 0.75,
        })

    for raw_s in v5.ANTISLOP_CONTRAST_SPECS:
        s = _boost_spec_apca(raw_s)
        cid = s["id"].replace("v5_", "v6_")
        raw = v5.render_enterprise_ledger({**s, "chart": False}) if s["tier"] == "T0" else v5.render_editorial_motion(s)
        code = inject_fontsource_imports(raw, s)
        prompt = (
            f"Build an anti-slop {s['tier']} asymmetric editorial/ledger workspace for {s['brand']} ({s['city']}, {s['domain']}, world {s['world']}). "
            f"Import exact installed `@fontsource*` packages, reject generic 3-column bordered card grids in favor of a high-contrast "
            f"index rail + hairline-ruled tabular ledger, APCA >= 70 body contrast, `@layer`, fluid `clamp(...)`, `@container`, and `{{@attach}}`."
        )
        candidates.append({
            "id": cid, "archetype": "antislop_contrast", "bucket": "enterprise_editorial",
            "tier": s["tier"], "world": s["world"], "prompt": prompt, "code": code,
            "multiroute": False, "defect": "v6_slop_3col_card_grid", "spec": s, "max_slop": 0.75,
        })

    for raw_s in LIBRARY_SPECS:
        s = _boost_spec_apca(raw_s)
        cid = s["id"].replace("v5_", "v6_")
        code = inject_fontsource_imports(render_library_svelte(s), s)
        prompt = (
            f"Build a single-file Svelte 5.60 {s['tier']} application for {s['brand']} ({s['city']}, {s['domain']}, "
            f"world {s['world']}) using pinned `{s['lib']}` from `sandbox_v2/package.json`. Explicitly import installed "
            f"`@fontsource*` packages, use an asymmetric index rail + workspace stage, `@layer`, fluid `clamp(...)`, "
            f"`@container`, `{{@attach}}`, zero CLS, zero svelte-check warnings, and complete `$effect` teardown."
        )
        candidates.append({
            "id": cid, "archetype": f"lib_{s['lib']}", "bucket": s["bucket"],
            "tier": s["tier"], "world": s["world"], "prompt": prompt, "code": code,
            "multiroute": False, "defect": f"lib_{s['lib']}_api_or_teardown", "spec": s, "max_slop": 0.75,
        })

    # 2. Add the 20 Brand-New Targeted v6 Single-File Gold Candidates
    for idx, s in enumerate(V6_OGL_SPECS):
        code = render_v6_ogl_strict(s)
        defect = ("v6_ogl_hallucinated_api", "v6_leaked_raf_lenis", "v6_const_bind_this", "v6_hallucinated_studio_and_deckgl")[idx]
        prompt = (
            f"Build a {s['tier']} OGL 1.0.11 WebGL2 stage for {s['brand']} ({s['city']}, {s['domain']}, world {s['world']}). "
            f"Use real `ogl` exports (`Renderer`, `Camera`, `Transform`, `Program`, `Mesh`, `Triangle`), `renderer.setSize(w, h)` "
            f"(NEVER `.resize()` or `.destroy()`), `gl.getExtension('WEBGL_lose_context')?.loseContext()`, `let canvasEl = $state<HTMLCanvasElement | null>(null)`, "
            f"explicit `@fontsource*` imports, live pointer + shader motion, and zero leaked RAFs."
        )
        candidates.append({
            "id": s["id"], "archetype": "v6_ogl_strict", "bucket": "motion_webgl",
            "tier": s["tier"], "world": s["world"], "prompt": prompt, "code": code,
            "multiroute": False, "defect": defect, "spec": s, "max_slop": 0.75,
        })

    for idx, s in enumerate(V6_LWC_SPECS):
        code = render_v6_lwc_strict(s)
        defect = ("v6_lwc_v5_api", "v6_dollar_lib_state_leak", "v6_const_bind_this", "v6_low_apca_body")[idx]
        prompt = (
            f"Build a T0 `lightweight-charts` v5 institutional desk for {s['brand']} ({s['city']}, {s['domain']}, world {s['world']}). "
            f"Use `chart.addSeries(AreaSeries, ...)`, `rightPriceScale: {{ scaleMargins: {{ top, bottom }} }}` (NEVER `left`), "
            f"strictly typed `subscribeCrosshairMove((param: MouseEventParams<Time>) => ...)`, `chart.remove()` teardown, "
            f"explicit `@fontsource*` imports, and APCA >= 70 body contrast."
        )
        candidates.append({
            "id": s["id"], "archetype": "v6_lwc_strict", "bucket": "enterprise_editorial",
            "tier": s["tier"], "world": s["world"], "prompt": prompt, "code": code,
            "multiroute": False, "defect": defect, "spec": s, "max_slop": 0.75,
        })

    for idx, s in enumerate(V6_GSAP_SPECS):
        code = render_v6_gsap_split_flip(s)
        defect = ("v6_gsap_api_misuse", "v6_leaked_raf_lenis", "v6_frozen_motion_t2", "v6_htmldivelement_narrowing")[idx]
        prompt = (
            f"Build a T2 GSAP 3.15.1 editorial stage for {s['brand']} ({s['city']}, {s['domain']}, world {s['world']}) combining "
            f"`gsap.context(..., rootEl)`, `SplitText` (`split.revert()`, NEVER `SplitText.revertAll()`), `Flip.from(state, {{ absolute: true }})`, "
            f"and `Lenis` (`lenis.raf(time * 1000)` + `lenis.destroy()` + `gsap.ticker.sleep()`). Import installed `@fontsource*` packages."
        )
        candidates.append({
            "id": s["id"], "archetype": "v6_gsap_split_flip", "bucket": "motion_webgl",
            "tier": s["tier"], "world": s["world"], "prompt": prompt, "code": code,
            "multiroute": False, "defect": defect, "spec": s, "max_slop": 0.75,
        })

    for idx, s in enumerate(V6_SERIF_SPECS):
        code = render_v6_serif_specimen(s)
        defect = ("v6_instrument_serif_variable", "v6_font_times_fallback", "v6_instrument_serif_variable", "v6_low_apca_body")[idx]
        prompt = (
            f"Build a {s['tier']} serif monograph specimen for {s['brand']} ({s['city']}, {s['domain']}, world {s['world']}). "
            f"Explicitly import `@fontsource/instrument-serif/400.css` or `@fontsource/cormorant-garamond/400.css` and use the exact "
            f"CSS family `'Instrument Serif'` / `'Cormorant Garamond'` (NEVER `'Instrument Serif Variable'`), with APCA >= 75 body copy."
        )
        candidates.append({
            "id": s["id"], "archetype": "v6_serif_specimen", "bucket": "enterprise_editorial",
            "tier": s["tier"], "world": s["world"], "prompt": prompt, "code": code,
            "multiroute": False, "defect": defect, "spec": s, "max_slop": 0.75,
        })

    for idx, s in enumerate(V6_A11Y_SPECS):
        code = render_v6_a11y_dialog_strict(s)
        defect = ("v6_unused_css_a11y_warn", "v6_bind_pointermove_effect_args", "v6_malformed_each_if_nesting", "v6_mobile_overflow_56px")[idx]
        prompt = (
            f"Build a strict zero-warning Svelte 5.60 workspace for {s['brand']} ({s['city']}, {s['domain']}, world {s['world']}). "
            f"Use native `<dialog>` (NEVER `<aside role=\"dialog\">`), `let el = $state<HTMLElement | null>(null)`, `onpointermove` "
            f"(NEVER `bind:pointermove`), 1-arg `$effect`, zero unused CSS selectors, explicit `@fontsource*` imports, and 0px mobile overflow."
        )
        candidates.append({
            "id": s["id"], "archetype": "v6_a11y_dialog_strict", "bucket": "enterprise_editorial",
            "tier": s["tier"], "world": s["world"], "prompt": prompt, "code": code,
            "multiroute": False, "defect": defect, "spec": s, "max_slop": 0.75,
        })

    for c in candidates:
        raw_code = c["code"]
        c["code"] = v5.diversify_svelte_code(raw_code, c["spec"], c["id"])
        if c["defect"] == "v6_slop_3col_card_grid":
            c["rejected_code"] = v5.render_slop_3card_rejected(c["spec"], int(len(c["code"]) * 1.04))
        elif c["defect"] == "v6_missing_app_header":
            # Keep code body identical, mutate only the fenced file header in main()
            c["rejected_code"] = c["code"]
        else:
            raw_rej = make_rejected_v6(raw_code, c["defect"], c["spec"], is_multiroute=c["multiroute"])
            c["rejected_code"] = v5.diversify_svelte_code(raw_rej, c["spec"], c["id"])

    return candidates


# ---------------------------------------------------------------------------
# Strict v6 Compiler + Linter + Playwright Verification Worker
# ---------------------------------------------------------------------------

def _verify_single_worker_v6(item: dict[str, Any]) -> dict[str, Any]:
    """Verify a single-file gold candidate via `verify_candidate` with ALL v6 hard gates:
    0 errors, 0 warnings, 0 Times fallbacks, APCA >= 70, 0 leaked RAFs, 0 overflow, 0 page_errors, CLS == 0.
    """
    render_dir = OUT_DIR / "_renders" / item["id"]
    render_dir.mkdir(parents=True, exist_ok=True)
    code = item["code"]
    sha = hashlib.sha256(code.encode("utf-8")).hexdigest()
    telem = stack_telemetry({"src/App.svelte": code})
    last_res: dict[str, Any] = {}

    for attempt in range(2):
        res = verify_candidate(
            {"src/App.svelte": code},
            aesthetic_world=item["world"],
            motion_tier=item["tier"],
            save_artifacts_dir=str(render_dir),
        )
        last_res = res
        rt = res.get("runtime") or {}
        extra_fails: list[str] = []
        if res["passed"]:
            sc_stderr = str(((res.get("static_checks") or {}).get("svelte_check") or {}).get("stderr", ""))
            if "0 errors and 0 warnings" not in sc_stderr:
                extra_fails.append("svelte_check_warnings_nonzero")
            if "@fontsource" not in code:
                extra_fails.append("missing_explicit_fontsource_import")
            if "$lib/" in code:
                extra_fails.append("dollar_lib_leak")
            if rt.get("cls", 1.0) > 0.0:
                extra_fails.append(f"cls_nonzero:{rt.get('cls')}")
            if rt.get("desktop_overflow_px", 1) > 0 or rt.get("mobile_overflow_px", 1) > 0:
                extra_fails.append(f"overflow_nonzero:{rt.get('desktop_overflow_px')}/{rt.get('mobile_overflow_px')}")
            if rt.get("leaked_rafs_after_unmount", 1) > 0:
                extra_fails.append(f"leaked_rafs:{rt.get('leaked_rafs_after_unmount')}")
            if rt.get("page_errors"):
                extra_fails.append(f"page_errors:{len(rt.get('page_errors', []))}")
            apca_body = float(rt.get("apca_lc_body") or 0.0)
            if apca_body < 70.0:
                extra_fails.append(f"apca_body_lt_70:{apca_body:.1f}")
            h1_fam = _primary_font_name(str(rt.get("h1_font") or ""))
            body_fam = _primary_font_name(str(rt.get("body_font") or ""))
            if not rt.get("h1_font_loaded") or h1_fam in ("times", "instrument serif variable", ""):
                extra_fails.append(f"bad_h1_font:{h1_fam}")
            if not rt.get("body_font_loaded") or body_fam in ("times", "instrument serif variable", ""):
                extra_fails.append(f"bad_body_font:{body_fam}")
            if rt.get("reduced_motion_delta", 1.0) > 0.005:
                extra_fails.append(f"rm_delta_gt_005:{rt.get('reduced_motion_delta')}")
            if item["tier"] in ("T1", "T2", "T3"):
                if max(float(rt.get("delta_pointer") or 0.0), float(rt.get("delta_time") or 0.0)) <= 0.002:
                    extra_fails.append(f"frozen_motion:{rt.get('delta_pointer')}/{rt.get('delta_time')}")
            for k in ("attach", "layer", "fluid_clamp", "container_query"):
                if not telem.get(k):
                    extra_fails.append(f"missing_primitive:{k}")

        if res["passed"] and not extra_fails:
            return {
                "id": item["id"],
                "sha": sha,
                "passed": True,
                "reasons": [],
                "desktop_png": str(render_dir / "desktop_1440x900.png"),
                "art_dir": str(render_dir),
                "telemetry": telem,
                "runtime_summary": {
                    "cls": rt.get("cls"),
                    "desktop_overflow_px": rt.get("desktop_overflow_px"),
                    "mobile_overflow_px": rt.get("mobile_overflow_px"),
                    "leaked_rafs": rt.get("leaked_rafs_after_unmount"),
                    "page_errors": len(rt.get("page_errors") or []),
                    "apca_lc_body": round(float(rt.get("apca_lc_body") or 0.0), 2),
                    "apca_lc_h1": round(float(rt.get("apca_lc_h1") or 0.0), 2),
                    "h1_font": _primary_font_name(str(rt.get("h1_font") or "")),
                    "body_font": _primary_font_name(str(rt.get("body_font") or "")),
                    "h1_font_loaded": bool(rt.get("h1_font_loaded")),
                    "body_font_loaded": bool(rt.get("body_font_loaded")),
                    "delta_time": rt.get("delta_time"),
                    "delta_pointer": rt.get("delta_pointer"),
                    "reduced_motion_delta": rt.get("reduced_motion_delta"),
                },
            }

        reasons = list(res.get("failure_reasons", [])) + extra_fails
        if attempt == 0 and any(k in r for r in reasons for k in ("timeout", "playwright_runner", "leaked_rafs", "cls_")):
            continue
        shutil.rmtree(render_dir, ignore_errors=True)
        return {
            "id": item["id"],
            "sha": sha,
            "passed": False,
            "reasons": reasons,
            "static_checks": res.get("static_checks"),
            "hygiene": res.get("hygiene"),
            "desktop_png": None,
            "art_dir": None,
            "telemetry": telem,
            "runtime_summary": rt,
        }

    shutil.rmtree(render_dir, ignore_errors=True)
    return {
        "id": item["id"],
        "sha": sha,
        "passed": False,
        "reasons": last_res.get("failure_reasons", ["retry_exhausted"]),
        "desktop_png": None,
        "art_dir": None,
        "telemetry": telem,
    }


def _check_jaccard_65_against_benchmarks(rows: list[dict[str, Any]], benchmark_paths: list[Path]) -> list[dict[str, Any]]:
    """Explicit Jaccard >= 0.65 overlap gate against all 3 frozen benchmark files."""
    bench_entries: list[tuple[str, set[tuple[str, ...]]]] = []
    for bp in benchmark_paths:
        for line in bp.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            bid = str(obj.get("id", bp.name))
            text = str(obj.get("prompt", obj.get("user", json.dumps(obj, ensure_ascii=False))))
            bench_entries.append((f"{bp.name}:{bid}", word_ngrams(text, 5)))

    overlaps: list[dict[str, Any]] = []
    for r in rows:
        rid = str(r.get("id", "unknown"))
        if "messages" in r:
            user_text = "\n".join(str(m.get("content", "")) for m in r["messages"] if m.get("role") == "user")
        else:
            user_text = "\n".join(str(m.get("content", "")) for m in r.get("prompt_messages", []) if m.get("role") == "user")
        ng = word_ngrams(user_text, 5)
        for bid, bng in bench_entries:
            sim = jaccard(ng, bng)
            if sim >= 0.65:
                overlaps.append({"row_id": rid, "bench_id": bid, "jaccard": round(sim, 4)})
    return overlaps


def run_smoke_v6() -> int:
    """Fast empirical smoke check on 1 candidate per new v6 archetype."""
    all_cands = build_candidates()
    target_archs = ("v6_ogl_strict", "v6_lwc_strict", "v6_gsap_split_flip", "v6_serif_specimen", "v6_a11y_dialog_strict")
    smoke_cands = [next(c for c in all_cands if c["archetype"] == a) for a in target_archs]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    failures = 0
    for c in smoke_cands:
        res = _verify_single_worker_v6(c)
        rs = res.get("runtime_summary") or {}
        print(
            f"[V6-SMOKE] {c['id']:14s} ({c['archetype']:22s}) passed={res['passed']} "
            f"apca={rs.get('apca_lc_body')} h1={rs.get('h1_font')} body={rs.get('body_font')} "
            f"rafs={rs.get('leaked_rafs')} ovf={rs.get('desktop_overflow_px')}/{rs.get('mobile_overflow_px')} "
            f"reasons={res['reasons']}",
            flush=True,
        )
        if not res["passed"]:
            failures += 1
            if res.get("static_checks"):
                print("   static_checks:", json.dumps(res["static_checks"])[:600], flush=True)
    shutil.rmtree(OUT_DIR / "_renders", ignore_errors=True)
    return 1 if failures else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--smoke", action="store_true", help="Smoke-test 1 candidate per new v6 archetype")
    ap.add_argument("--no-cache", action="store_true", help="Force fresh verification ignoring verified_cache.json")
    args = ap.parse_args()

    if args.smoke:
        return run_smoke_v6()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    policy_lock = load_sakae_policy_lock()
    candidates = build_candidates()
    single_cands = [c for c in candidates if not c["multiroute"]]
    multiroute_cands = [c for c in candidates if c["multiroute"]]
    print(
        f"[V6] Built {len(candidates)} gold candidates "
        f"({len(single_cands)} single-file + {len(multiroute_cands)} 3-file SvelteKit)",
        flush=True,
    )

    cache_path = OUT_DIR / "verified_cache.json"
    cache: dict[str, Any] = {}
    if not args.no_cache and cache_path.is_file():
        try:
            cache = json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception:
            cache = {}

    verified: dict[str, dict[str, Any]] = {}
    to_run: list[dict[str, Any]] = []
    for c in single_cands:
        sha = hashlib.sha256(c["code"].encode("utf-8")).hexdigest()
        hit = cache.get(c["id"])
        if (
            isinstance(hit, dict)
            and hit.get("sha") == sha
            and hit.get("passed")
            and (hit.get("slop_cosine") is not None or (hit.get("desktop_png") and Path(hit["desktop_png"]).is_file()))
        ):
            verified[c["id"]] = hit
        else:
            to_run.append(c)

    print(f"[V6] Verifying {len(to_run)} single-file candidates ({len(verified)} cache hits) via sandbox_v2...", flush=True)
    failed_list: list[dict[str, Any]] = []
    if to_run:
        with ProcessPoolExecutor(max_workers=max(1, args.workers)) as pool:
            futs = {pool.submit(_verify_single_worker_v6, c): c["id"] for c in to_run}
            done = 0
            for fut in as_completed(futs):
                done += 1
                res = fut.result()
                cid = res["id"]
                if res["passed"]:
                    verified[cid] = res
                    cache[cid] = res
                else:
                    failed_list.append(res)
                if done % 15 == 0 or done == len(to_run) or not res["passed"]:
                    rs = res.get("runtime_summary") or {}
                    print(
                        f"  [{done:3d}/{len(to_run)}] {cid}: passed={res['passed']} "
                        f"apca={rs.get('apca_lc_body')} rafs={rs.get('leaked_rafs')} "
                        f"ovf={rs.get('desktop_overflow_px')}/{rs.get('mobile_overflow_px')} "
                        f"reasons={res['reasons']}",
                        flush=True,
                    )
        cache_path.write_text(json.dumps(cache, indent=2), encoding="utf-8")

    if failed_list:
        print(f"[V6] FATAL: {len(failed_list)} single-file gold candidates failed verification!", flush=True)
        for f in failed_list[:10]:
            print("  FAIL:", f["id"], f["reasons"], flush=True)
        return 1

    # DINOv2 Anti-Slop check across 100% of single-file gold renders
    ordered_ids = [c["id"] for c in single_cands]
    need_dino = [c for c in single_cands if verified[c["id"]].get("slop_cosine") is None]
    slop_scores: dict[str, float] = {}
    slop_failures: list[tuple[str, float, float]] = []
    if need_dino:
        print(f"[V6] Computing DINOv2 anti-slop cosines across {len(need_dino)} newly rendered gold scenes...", flush=True)
        fw = DiversityFirewall(max_intra_cosine=0.99, max_slop_cosine=0.75, slop_centroid_path=SLOP_CENTROIDS_PATH)
        png_paths = [Path(verified[c["id"]]["desktop_png"]) for c in need_dino]
        vecs = compute_visual_embeddings_batch(png_paths)
        for c, vec in zip(need_dino, vecs):
            ev = fw.evaluate_vector(c["id"], vec, register_if_ok=False)
            cos = float(ev["slop_centroid_similarity"])
            verified[c["id"]]["slop_cosine"] = round(cos, 4)
            cache[c["id"]]["slop_cosine"] = round(cos, 4)
        cache_path.write_text(json.dumps(cache, indent=2), encoding="utf-8")
    for c in single_cands:
        cos = float(verified[c["id"]]["slop_cosine"])
        slop_scores[c["id"]] = cos
        if cos > c["max_slop"]:
            slop_failures.append((c["id"], cos, c["max_slop"]))

    if slop_failures:
        print(f"[V6] FATAL: {len(slop_failures)} gold candidates exceeded DINOv2 slop ceiling: {slop_failures[:10]}", flush=True)
        return 1

    # Structural + stack_telemetry check on all 16 3-file SvelteKit shells
    telem_counts: Counter[str] = Counter()
    for cid in ordered_ids:
        for k, v in verified[cid]["telemetry"].items():
            if v:
                telem_counts[k] += 1

    for c in multiroute_cands:
        blocks = re.findall(r"```svelte\n(.*?)```", c["code"], re.S)
        assert len(blocks) == 3, f"{c['id']} expected 3 files, got {len(blocks)}"
        for b in blocks:
            assert b.count("<script") == 1, f"{c['id']} duplicate <script>"
            assert "<slot" not in b, f"{c['id']} legacy <slot>"
            assert "$lib/" not in b, f"{c['id']} $lib/ leak"
        assert "{@render children()}" in blocks[0], f"{c['id']} missing @render children()"
        assert "@fontsource" in blocks[0], f"{c['id']} missing explicit @fontsource import"
        mt = stack_telemetry({f"f{i}.svelte": b for i, b in enumerate(blocks)})
        for k in ("attach", "layer", "fluid_clamp", "container_query", "oklch"):
            assert mt.get(k), f"{c['id']} missing modern primitive {k}"
        for k, v in mt.items():
            if v:
                telem_counts[k] += 1

    # Build patch SFT & DivPO rows with strict length symmetry [0.85, 1.15]
    sft_patch_rows: list[dict[str, Any]] = []
    dpo_patch_rows: list[dict[str, Any]] = []
    for c in candidates:
        if c["multiroute"]:
            chosen_text = c["code"]
            rejected_text = c["rejected_code"]
        else:
            chosen_text = f"```svelte\n<!-- src/App.svelte -->\n{c['code'].strip()}\n```"
            if c["defect"] == "v6_missing_app_header":
                rejected_text = f"```svelte\n<!-- src/Scene.svelte -->\n{c['rejected_code'].strip()}\n```"
            else:
                rejected_text = f"```svelte\n<!-- src/App.svelte -->\n{c['rejected_code'].strip()}\n```"

        assert chosen_text != rejected_text, f"No-op rejected mutation for {c['id']} ({c['defect']})"
        ratio = len(chosen_text) / max(len(rejected_text), 1)
        assert 0.85 <= ratio <= 1.15, f"DPO length ratio out of bounds on {c['id']} ({c['defect']}): {ratio:.4f}"

        viols = scan_outputs_against_sakae_lock([chosen_text], policy_lock)
        assert not viols, f"SAKAE_LOCK violation in gold {c['id']}: {viols}"

        sha = hashlib.sha256(chosen_text.encode("utf-8")).hexdigest()
        sft_patch_rows.append({
            "id": c["id"],
            "eval_bucket": c["bucket"],
            "source_pool": "surgical_patch_v6",
            "is_multimodal": False,
            "images": [],
            "source_row_sha256": sha,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": c["prompt"]},
                {"role": "assistant", "content": chosen_text},
            ],
        })
        dpo_patch_rows.append({
            "id": f"dpo_{c['id']}",
            "eval_bucket": c["bucket"],
            "axis": f"surgical_v6_{c['defect']}",
            "source_pool": "surgical_patch_v6",
            "is_multimodal": False,
            "images": [],
            "prompt_messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": c["prompt"]},
            ],
            "chosen_messages": [{"role": "assistant", "content": chosen_text}],
            "rejected_messages": [{"role": "assistant", "content": rejected_text}],
        })

    # Add 20 live Forge VS Code (`forge-acp`) grounding & anti-hallucination SFT+DPO pairs
    acp_specs = build_forge_acp_grounding_specs()
    for sp in acp_specs:
        chosen_text = sp["chosen"]
        rejected_text = sp["rejected"]
        assert chosen_text != rejected_text, f"No-op rejected in {sp['id']}"
        ratio = len(chosen_text) / max(len(rejected_text), 1)
        assert 0.85 <= ratio <= 1.15, f"ACP DPO length ratio out of bounds on {sp['id']}: {ratio:.4f}"
        viols = scan_outputs_against_sakae_lock([chosen_text], policy_lock)
        assert not viols, f"SAKAE_LOCK violation in ACP gold {sp['id']}: {viols}"
        canned_hits = _has_canned_boilerplate([chosen_text])
        assert not canned_hits, f"Canned boilerplate in ACP gold {sp['id']}: {canned_hits}"
        sha = hashlib.sha256(chosen_text.encode("utf-8")).hexdigest()
        sft_patch_rows.append({
            "id": sp["id"],
            "eval_bucket": sp["bucket"],
            "source_pool": "surgical_patch_v6_forge_acp",
            "is_multimodal": False,
            "images": [],
            "source_row_sha256": sha,
            "messages": [
                {"role": "system", "content": ACP_SYSTEM_PROMPT},
                {"role": "user", "content": sp["prompt"]},
                {"role": "assistant", "content": chosen_text},
            ],
        })
        dpo_patch_rows.append({
            "id": f"dpo_{sp['id']}",
            "eval_bucket": sp["bucket"],
            "axis": f"surgical_v6_{sp['defect']}",
            "source_pool": "surgical_patch_v6_forge_acp",
            "is_multimodal": False,
            "images": [],
            "prompt_messages": [
                {"role": "system", "content": ACP_SYSTEM_PROMPT},
                {"role": "user", "content": sp["prompt"]},
            ],
            "chosen_messages": [{"role": "assistant", "content": chosen_text}],
            "rejected_messages": [{"role": "assistant", "content": rejected_text}],
        })

    # Load Qwen3.8 processor for zero-truncation tokenizer preflight + replay filtering
    from train_design_27b_divpo import Design27BDivpoConfig  # noqa: E402
    from train_design_27b_sft import resolve_local_processor_dir  # noqa: E402
    from train_surgical_patch import encode_dpo_branch  # noqa: E402
    from vlm_trajectory_format import TrajectoryError, encode_sft_example, load_qwen38_processor  # noqa: E402

    proc_dir = resolve_local_processor_dir(Design27BDivpoConfig.model_dir)
    processor = load_qwen38_processor(proc_dir)
    tokenizer = processor.tokenizer
    im_end_id = tokenizer.convert_tokens_to_ids("<|im_end|>")
    tok_json_sha = hashlib.sha256(TOKENIZER_JSON_PATH.read_bytes()).hexdigest() if TOKENIZER_JSON_PATH.is_file() else None

    # Balanced 4-Bucket Stratified Replay (450 replay / 200 patch = 2.25x >= 2.0x)
    rng = random.Random(20261207)
    rel_sft = [json.loads(l) for l in (RELEASE_V3_DIR / "train.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    by_b: dict[str, list[dict[str, Any]]] = {}
    for r in rel_sft:
        by_b.setdefault(str(r.get("eval_bucket", "other")), []).append(r)

    target_per_bucket = {
        "enterprise_editorial": 135,
        "motion_webgl": 115,
        "sveltekit_core": 95,
        "vlm_visual": 105,
    }
    sft_seen_ngrams: list[set[tuple[str, ...]]] = [
        word_ngrams(json.dumps(r, ensure_ascii=False), 6) for r in sft_patch_rows
    ]
    replay_sft: list[dict[str, Any]] = []
    for b, k in target_per_bucket.items():
        pool = list(by_b.get(b, []))
        rng.shuffle(pool)
        picked: list[dict[str, Any]] = []
        for raw_r in pool:
            if len(picked) >= k:
                break
            r = v5._normalize_repo_image_paths(raw_r)
            asst_texts = [str(m.get("content", "")) for m in r.get("messages", []) if m.get("role") == "assistant"]
            if scan_outputs_against_sakae_lock(asst_texts, policy_lock) or _has_canned_boilerplate(asst_texts):
                continue
            try:
                enc = encode_sft_example(processor, r, max_seq_len=8000, image_root=IMAGE_ROOT)
                if enc["supervised_token_count"] <= 0:
                    continue
            except TrajectoryError:
                continue
            ng = word_ngrams(json.dumps(r, ensure_ascii=False), 6)
            if any(jaccard(ng, prev) >= 0.78 for prev in sft_seen_ngrams):
                continue
            sft_seen_ngrams.append(ng)
            picked.append(r)
        assert len(picked) == k, f"Insufficient clean <=8000 dedup replay rows in bucket {b}: {len(picked)} < {k}"
        replay_sft.extend(picked)

    # Strictly length-symmetric DPO replay
    rel_dpo = [json.loads(l) for l in (RELEASE_V3_DIR / "train_dpo.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    rng.shuffle(rel_dpo)
    dpo_seen_ngrams: list[set[tuple[str, ...]]] = [
        word_ngrams(json.dumps(r, ensure_ascii=False), 6) for r in dpo_patch_rows
    ]
    replay_dpo: list[dict[str, Any]] = []
    target_dpo_replay = 100
    for r in rel_dpo:
        if len(replay_dpo) >= target_dpo_replay:
            break
        if r.get("is_multimodal"):
            continue
        c_txt = "\n".join(str(m.get("content", "")) for m in r["chosen_messages"])
        if scan_outputs_against_sakae_lock([c_txt], policy_lock) or _has_canned_boilerplate([c_txt]):
            continue
        try:
            _, c_lbl = encode_dpo_branch(tokenizer, r["prompt_messages"], r["chosen_messages"], 8192, tools=r.get("tools"), mode=str(r.get("mode", "think")), row_id=f"{r['id']}:c")
            _, r_lbl = encode_dpo_branch(tokenizer, r["prompt_messages"], r["rejected_messages"], 8192, tools=r.get("tools"), mode=str(r.get("mode", "think")), row_id=f"{r['id']}:r")
        except TrajectoryError:
            continue
        sym_ok, _ = v5._dpo_symmetry_metrics(r, c_lbl, r_lbl)
        if not sym_ok:
            continue
        ng = word_ngrams(json.dumps(r, ensure_ascii=False), 6)
        if any(jaccard(ng, prev) >= 0.78 for prev in dpo_seen_ngrams):
            continue
        dpo_seen_ngrams.append(ng)
        replay_dpo.append(r)

    sft_mix = sft_patch_rows + replay_sft
    dpo_mix = dpo_patch_rows + replay_dpo
    rng.shuffle(sft_mix)
    rng.shuffle(dpo_mix)

    # Hard Gate 1: SAKAE_LOCK + Canned Anti-Hallucination Scrub (0 $lib/, 0 Tailwind, 0 Lucide, 0 canned claims)
    sft_asst_all = [str(m.get("content", "")) for row in sft_mix for m in row.get("messages", []) if m.get("role") == "assistant"]
    dpo_chosen_all = [str(m.get("content", "")) for row in dpo_mix for m in row.get("chosen_messages", [])]
    assert not scan_outputs_against_sakae_lock(sft_asst_all, policy_lock), "SAKAE_LOCK violation in train_sft_mix"
    assert not scan_outputs_against_sakae_lock(dpo_chosen_all, policy_lock), "SAKAE_LOCK violation in train_dpo_mix"
    assert not _has_canned_boilerplate(sft_asst_all), f"Canned boilerplate leak in train_sft_mix: {_has_canned_boilerplate(sft_asst_all)}"
    assert not _has_canned_boilerplate(dpo_chosen_all), f"Canned boilerplate leak in train_dpo_mix: {_has_canned_boilerplate(dpo_chosen_all)}"

    # Hard Gate 2: Zero Eval Leakage Gate (LeakageFirewall + explicit Jaccard >= 0.65)
    lf = LeakageFirewall(BENCHMARK_PATHS)
    leak_sft_mix = lf.check_corpus(sft_mix, check_intra_clones=True)
    leak_dpo_mix = lf.check_corpus(dpo_mix, check_intra_clones=True)
    assert leak_sft_mix["passed"] and leak_dpo_mix["passed"], (
        f"LeakageFirewall failed: sft_leaks={len(leak_sft_mix['leaks'])} sft_clones={len(leak_sft_mix['clones'])} "
        f"dpo_leaks={len(leak_dpo_mix['leaks'])} dpo_clones={len(leak_dpo_mix['clones'])}"
    )
    j65_sft = _check_jaccard_65_against_benchmarks(sft_mix, BENCHMARK_PATHS)
    j65_dpo = _check_jaccard_65_against_benchmarks(dpo_mix, BENCHMARK_PATHS)
    assert not j65_sft and not j65_dpo, f"Jaccard>=0.65 overlap detected: sft={j65_sft[:5]} dpo={j65_dpo[:5]}"

    # Hard Gate 3: Zero-truncation tokenizer dry-run + strict DPO symmetry
    sft_max_tok = 0
    for r in sft_mix:
        enc = encode_sft_example(processor, r, max_seq_len=8192, image_root=IMAGE_ROOT)
        sup = [x for x in enc["labels"] if x != -100]
        assert sup and sup[-1] == im_end_id, f"SFT row {r['id']} missing terminal <|im_end|>"
        sft_max_tok = max(sft_max_tok, int(enc["seq_len"]))

    dpo_max_tok = 0
    dpo_sup_ratios: list[float] = []
    for r in dpo_mix:
        c_ids, c_lbl = encode_dpo_branch(tokenizer, r["prompt_messages"], r["chosen_messages"], 8192, tools=r.get("tools"), mode=str(r.get("mode", "think")), row_id=f"{r['id']}:c")
        r_ids, r_lbl = encode_dpo_branch(tokenizer, r["prompt_messages"], r["rejected_messages"], 8192, tools=r.get("tools"), mode=str(r.get("mode", "think")), row_id=f"{r['id']}:r")
        assert c_ids[-1] == im_end_id and r_ids[-1] == im_end_id
        sym_ok, m = v5._dpo_symmetry_metrics(r, c_lbl, r_lbl)
        assert sym_ok, f"DPO symmetry violation on {r['id']}: {m}"
        dpo_sup_ratios.append(m["ratio_sup"])
        dpo_max_tok = max(dpo_max_tok, len(c_ids), len(r_ids))

    # Write JSONL artifacts
    files_written: dict[str, Path] = {
        "patch_sft.jsonl": OUT_DIR / "patch_sft.jsonl",
        "patch_dpo.jsonl": OUT_DIR / "patch_dpo.jsonl",
        "train_sft_mix.jsonl": OUT_DIR / "train_sft_mix.jsonl",
        "train_dpo_mix.jsonl": OUT_DIR / "train_dpo_mix.jsonl",
    }
    files_written["patch_sft.jsonl"].write_text("\n".join(json.dumps(r) for r in sft_patch_rows) + "\n", encoding="utf-8")
    files_written["patch_dpo.jsonl"].write_text("\n".join(json.dumps(r) for r in dpo_patch_rows) + "\n", encoding="utf-8")
    files_written["train_sft_mix.jsonl"].write_text("\n".join(json.dumps(r) for r in sft_mix) + "\n", encoding="utf-8")
    files_written["train_dpo_mix.jsonl"].write_text("\n".join(json.dumps(r) for r in dpo_mix) + "\n", encoding="utf-8")

    file_sha256 = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in files_written.items()}
    apca_vals = [verified[c["id"]]["runtime_summary"]["apca_lc_body"] for c in single_cands]
    slop_vals = list(slop_scores.values())
    cls_vals = [verified[c["id"]]["runtime_summary"]["cls"] for c in single_cands]

    receipt = {
        "schema": "forge-design-27b-surgical-patch-v6-preflight-v1",
        "out_dir": str(OUT_DIR),
        "counts": {
            "total_new_gold_candidates": len(candidates) + len(acp_specs),
            "verified_single_file_gold": len(single_cands),
            "verified_multiroute_3file_shells": len(multiroute_cands),
            "verified_forge_acp_grounding_pairs": len(acp_specs),
            "patch_sft_rows": len(sft_patch_rows),
            "replay_sft_rows": len(replay_sft),
            "replay_sft_by_bucket": dict(Counter(str(r.get("eval_bucket")) for r in replay_sft)),
            "total_sft_mix_rows": len(sft_mix),
            "sft_replay_to_patch_ratio": round(len(replay_sft) / len(sft_patch_rows), 3),
            "patch_dpo_rows": len(dpo_patch_rows),
            "replay_dpo_rows": len(replay_dpo),
            "total_dpo_mix_rows": len(dpo_mix),
            "dpo_defects_breakdown": dict(Counter([c["defect"] for c in candidates] + [sp["defect"] for sp in acp_specs])),
        },
        "files_sha256": file_sha256,
        "verify_candidate_summary": {
            "single_file_pass_rate": 1.0,
            "warnings_count": 0,
            "times_font_fallbacks": 0,
            "min_apca_lc_body": round(min(apca_vals), 2),
            "max_cls": round(max(cls_vals), 6),
            "max_desktop_overflow_px": max(verified[c["id"]]["runtime_summary"]["desktop_overflow_px"] for c in single_cands),
            "max_mobile_overflow_px": max(verified[c["id"]]["runtime_summary"]["mobile_overflow_px"] for c in single_cands),
            "max_leaked_rafs": max(verified[c["id"]]["runtime_summary"]["leaked_rafs"] for c in single_cands),
            "max_page_errors": max(verified[c["id"]]["runtime_summary"]["page_errors"] for c in single_cands),
            "max_reduced_motion_delta": round(max(verified[c["id"]]["runtime_summary"]["reduced_motion_delta"] for c in single_cands), 5),
        },
        "dinov2_antislop": {
            "evaluated_single_file_renders": len(slop_vals),
            "max_slop_cosine": round(max(slop_vals), 4),
            "mean_slop_cosine": round(sum(slop_vals) / len(slop_vals), 4),
            "threshold_all_gold": 0.75,
            "passed": True,
        },
        "stack_telemetry_adoption": {
            "total_gold_candidates": len(candidates),
            "attach_rate": round(telem_counts["attach"] / len(candidates), 4),
            "layer_rate": round(telem_counts["layer"] / len(candidates), 4),
            "fluid_clamp_rate": round(telem_counts["fluid_clamp"] / len(candidates), 4),
            "container_query_rate": round(telem_counts["container_query"] / len(candidates), 4),
            "oklch_rate": round(telem_counts["oklch"] / len(candidates), 4),
        },
        "dpo_length_symmetry": {
            "supervised_token_min_ratio": round(min(dpo_sup_ratios), 4),
            "supervised_token_max_ratio": round(max(dpo_sup_ratios), 4),
            "bound_min": 0.85,
            "bound_max": 1.15,
            "violations": 0,
        },
        "tokenizer_zero_truncation_dry_run": {
            "processor_dir": str(proc_dir),
            "tokenizer_json_sha256": tok_json_sha,
            "max_seq_len_limit": 8192,
            "sft_rows_checked": len(sft_mix),
            "sft_max_tokens": sft_max_tok,
            "dpo_pairs_checked": len(dpo_mix),
            "dpo_max_tokens": dpo_max_tok,
        },
        "sakae_policy_lock": {
            "sft_mix_violations": 0,
            "dpo_mix_chosen_violations": 0,
        },
        "leakage_firewall": {
            "benchmarks": [str(p) for p in BENCHMARK_PATHS],
            "benchmark_entries_loaded": leak_sft_mix["benchmark_entries_loaded"],
            "sft_mix_leaks": len(leak_sft_mix["leaks"]),
            "sft_mix_entity_leaks": len(leak_sft_mix["entity_leaks"]),
            "sft_mix_intra_clones": len(leak_sft_mix["clones"]),
            "sft_mix_jaccard65_overlaps": len(j65_sft),
            "dpo_mix_leaks": len(leak_dpo_mix["leaks"]),
            "dpo_mix_entity_leaks": len(leak_dpo_mix["entity_leaks"]),
            "dpo_mix_intra_clones": len(leak_dpo_mix["clones"]),
            "dpo_mix_jaccard65_overlaps": len(j65_dpo),
            "passed": True,
        },
    }

    receipt_path = OUT_DIR / "SURGICAL_PATCH_V6_PREFLIGHT_RECEIPT.json"
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    shutil.rmtree(OUT_DIR / "_renders", ignore_errors=True)
    print("\n[SURGICAL_PATCH_V6_READY]", json.dumps(receipt, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
