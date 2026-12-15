#!/usr/bin/env python3
"""10 pinned-library archetypes (40 disjoint gold specs + renderers + length-balanced defects)
for `pipeline/build_surgical_patch_v5.py` covering EVERY pinned runtime library in `sandbox_v2/package.json`:
  - three@0.187.0 (4)
  - maplibre-gl@^5.1.0 (4)
  - @dimforge/rapier2d-compat (4)
  - roughjs (4)
  - tone@^15.0.4 (4)
  - d3@^7.9.0 (4)
  - gsap/SplitText (4)
  - gsap/Flip (4)
  - gsap/MotionPathPlugin (4)
  - valibot@1.5.0 (4)

Uses Grid-Ruled Architectural Blueprint Broadsheet geometry (`grid-template-rows: 22rem 1fr`)
for exact `cls == 0.0` and DINOv2 `slop_centroid_cosine <= 0.75`.
"""
from __future__ import annotations

from typing import Any

LIBRARY_SPECS: list[dict[str, Any]] = [
    {"id": f"v5_lib_{i:02d}", "brand": b, "city": c, "domain": d, "lib": lib, "tier": t, "bucket": bk, "world": w, "display": disp, "body": body, "bg": bg, "surface": surf, "rail": rail, "rail_ink": rink, "ink": ink, "muted": mut, "accent": acc, "radius": rad}
    for i, (b, c, d, lib, t, bk, w, disp, body, bg, surf, rail, rink, ink, mut, acc, rad) in enumerate([
        # three@0.187.0 (4)
        ("Astrolabe 3D Stage", "Prague", "Three.js Torus Optics", "three", "T3", "motion_webgl", "W02_zurich_1968_grid", "Archivo Variable", "Rethink Sans Variable", "oklch(0.972 0.005 90)", "oklch(0.932 0.008 90)", "oklch(0.14 0.01 258)", "oklch(0.96 0.005 90)", "oklch(0.14 0.01 258)", "oklch(0.34 0.012 258)", "oklch(0.48 0.18 26)", "0rem"),
        ("Boreal Solid Mesh", "Tromso", "Three.js Geodesic Hull", "three", "T3", "motion_webgl", "W22_maritime_radar_slate", "Bricolage Grotesque Variable", "Rethink Sans Variable", "oklch(0.15 0.012 238)", "oklch(0.20 0.015 238)", "oklch(0.11 0.014 242)", "oklch(0.95 0.008 215)", "oklch(0.95 0.008 215)", "oklch(0.79 0.013 215)", "oklch(0.74 0.14 198)", "0.25rem"),
        ("Cairn Polyhedron Lab", "Aberdeen", "Three.js Wireframe Crystal", "three", "T3", "motion_webgl", "W28_volcanic_basalt_sculpture", "Syne Variable", "Rethink Sans Variable", "oklch(0.14 0.007 52)", "oklch(0.19 0.01 52)", "oklch(0.10 0.008 52)", "oklch(0.96 0.007 84)", "oklch(0.95 0.007 84)", "oklch(0.79 0.011 84)", "oklch(0.72 0.15 38)", "0.125rem"),
        ("Delos Spatial Prism", "Thessaloniki", "Three.js Orbital Lattice", "three", "T3", "motion_webgl", "W20_phosphor_optical_lab", "Archivo Variable", "Rethink Sans Variable", "oklch(0.14 0.009 235)", "oklch(0.19 0.013 235)", "oklch(0.10 0.01 238)", "oklch(0.95 0.008 165)", "oklch(0.95 0.008 165)", "oklch(0.79 0.012 165)", "oklch(0.76 0.15 155)", "0.25rem"),
        # maplibre-gl@^5.1.0 (4)
        ("Elbe Corridor Atlas", "Magdeburg", "MapLibre Inland Waterway", "maplibre", "T1", "enterprise_editorial", "W22_maritime_radar_slate", "Archivo Variable", "Rethink Sans Variable", "oklch(0.15 0.012 238)", "oklch(0.20 0.015 238)", "oklch(0.11 0.014 242)", "oklch(0.95 0.008 215)", "oklch(0.95 0.008 215)", "oklch(0.79 0.013 215)", "oklch(0.74 0.14 198)", "0.25rem"),
        ("Firth Radar Chart", "Dundee", "MapLibre Coastal Sector", "maplibre", "T1", "enterprise_editorial", "W26_midnight_cobalt_blueprint", "Space Grotesk Variable", "Rethink Sans Variable", "oklch(0.14 0.018 254)", "oklch(0.19 0.022 254)", "oklch(0.10 0.018 256)", "oklch(0.95 0.008 232)", "oklch(0.95 0.008 232)", "oklch(0.79 0.012 232)", "oklch(0.74 0.14 218)", "0.125rem"),
        ("Garonne Grid Map", "Bordeaux", "MapLibre Substation Vector", "maplibre", "T1", "enterprise_editorial", "W19_institutional_night_desk", "Bricolage Grotesque Variable", "Rethink Sans Variable", "oklch(0.14 0.009 246)", "oklch(0.19 0.012 246)", "oklch(0.10 0.01 248)", "oklch(0.96 0.007 230)", "oklch(0.95 0.007 230)", "oklch(0.78 0.012 230)", "oklch(0.73 0.15 48)", "0.25rem"),
        ("Humber Port Vector", "Hull", "MapLibre Dredging Channels", "maplibre", "T1", "enterprise_editorial", "W16_carbon_acid_telemetry", "Archivo Variable", "Rethink Sans Variable", "oklch(0.14 0.009 250)", "oklch(0.19 0.012 250)", "oklch(0.10 0.01 252)", "oklch(0.95 0.008 120)", "oklch(0.95 0.008 120)", "oklch(0.79 0.012 120)", "oklch(0.78 0.16 128)", "0.25rem"),
        # @dimforge/rapier2d-compat (4)
        ("Impetus Physics Lab", "Aachen", "Rapier2D Rigid Body Sandbox", "rapier2d", "T2", "motion_webgl", "W04_braun_rams_hardware", "Space Grotesk Variable", "Rethink Sans Variable", "oklch(0.14 0.008 75)", "oklch(0.19 0.01 75)", "oklch(0.10 0.008 75)", "oklch(0.95 0.008 85)", "oklch(0.95 0.008 85)", "oklch(0.78 0.012 85)", "oklch(0.72 0.16 55)", "0.25rem"),
        ("Joule Collision Desk", "Darmstadt", "Rapier2D Impulse Chamber", "rapier2d", "T2", "motion_webgl", "W30_brutalist_newsprint_invert", "Archivo Variable", "Space Grotesk Variable", "oklch(0.13 0.005 90)", "oklch(0.18 0.007 90)", "oklch(0.09 0.005 90)", "oklch(0.96 0.005 90)", "oklch(0.96 0.005 90)", "oklch(0.79 0.008 90)", "oklch(0.74 0.17 32)", "0rem"),
        ("Kinetic Ballistics", "Graz", "Rapier2D Gravity Array", "rapier2d", "T2", "motion_webgl", "W20_phosphor_optical_lab", "Bricolage Grotesque Variable", "Rethink Sans Variable", "oklch(0.14 0.009 235)", "oklch(0.19 0.013 235)", "oklch(0.10 0.01 238)", "oklch(0.95 0.008 165)", "oklch(0.95 0.008 165)", "oklch(0.79 0.012 165)", "oklch(0.76 0.15 155)", "0.25rem"),
        ("Lorentz Drop Rig", "Leiden", "Rapier2D Restitution Study", "rapier2d", "T2", "motion_webgl", "W28_volcanic_basalt_sculpture", "Syne Variable", "Rethink Sans Variable", "oklch(0.14 0.007 52)", "oklch(0.19 0.01 52)", "oklch(0.10 0.008 52)", "oklch(0.96 0.007 84)", "oklch(0.95 0.007 84)", "oklch(0.79 0.011 84)", "oklch(0.72 0.15 38)", "0.125rem"),
        # roughjs (4)
        ("Modena Draft Atelier", "Modena", "RoughJS Architectural Plan", "roughjs", "T1", "enterprise_editorial", "W03_milanese_travertine", "Cormorant Garamond", "Rethink Sans Variable", "oklch(0.962 0.012 82)", "oklch(0.922 0.016 80)", "oklch(0.17 0.015 58)", "oklch(0.96 0.009 82)", "oklch(0.15 0.014 58)", "oklch(0.35 0.015 58)", "oklch(0.46 0.14 36)", "0.125rem"),
        ("Nimes Sketch Folio", "Nimes", "RoughJS Structural Diagram", "roughjs", "T1", "enterprise_editorial", "W01_kyoto_washi_sumi", "Fraunces Variable", "Rethink Sans Variable", "oklch(0.966 0.01 86)", "oklch(0.926 0.014 84)", "oklch(0.16 0.012 52)", "oklch(0.96 0.009 86)", "oklch(0.15 0.012 52)", "oklch(0.35 0.014 52)", "oklch(0.46 0.14 32)", "0.125rem"),
        ("Orvieto Ink Blueprint", "Orvieto", "RoughJS Masonry Cross-Section", "roughjs", "T1", "enterprise_editorial", "W02_zurich_1968_grid", "Archivo Variable", "Space Grotesk Variable", "oklch(0.972 0.005 90)", "oklch(0.932 0.008 90)", "oklch(0.14 0.01 258)", "oklch(0.96 0.005 90)", "oklch(0.14 0.01 258)", "oklch(0.34 0.012 258)", "oklch(0.48 0.18 26)", "0rem"),
        ("Pavia Notebook Press", "Pavia", "RoughJS Botanical Elevation", "roughjs", "T1", "enterprise_editorial", "W08_botanical_field_guide", "Cormorant Garamond", "Rethink Sans Variable", "oklch(0.964 0.012 96)", "oklch(0.924 0.016 94)", "oklch(0.17 0.02 142)", "oklch(0.96 0.009 96)", "oklch(0.16 0.018 142)", "oklch(0.35 0.018 142)", "oklch(0.43 0.12 148)", "0.125rem"),
        # tone@^15.0.4 (4)
        ("Quinta Modular Deck", "Coimbra", "Tone.js PolySynth Sequencer", "tone", "T2", "motion_webgl", "W04_braun_rams_hardware", "Space Grotesk Variable", "Rethink Sans Variable", "oklch(0.14 0.008 75)", "oklch(0.19 0.01 75)", "oklch(0.10 0.008 75)", "oklch(0.95 0.008 85)", "oklch(0.95 0.008 85)", "oklch(0.78 0.012 85)", "oklch(0.72 0.16 55)", "0.25rem"),
        ("Riga Acoustic Synth", "Riga", "Tone.js Harmonic Pad Matrix", "tone", "T2", "motion_webgl", "W24_cinema_film_grain_vermilion", "Syne Variable", "Rethink Sans Variable", "oklch(0.14 0.008 44)", "oklch(0.19 0.01 44)", "oklch(0.10 0.008 44)", "oklch(0.96 0.008 82)", "oklch(0.96 0.008 82)", "oklch(0.79 0.012 80)", "oklch(0.70 0.16 34)", "0.0625rem"),
        ("Solina Tape Console", "Eindhoven", "Tone.js Frequency Sweeper", "tone", "T2", "motion_webgl", "W18_monochrome_editorial_noir", "Archivo Variable", "Rethink Sans Variable", "oklch(0.14 0.006 250)", "oklch(0.19 0.009 250)", "oklch(0.10 0.006 250)", "oklch(0.96 0.005 88)", "oklch(0.96 0.005 88)", "oklch(0.79 0.009 88)", "oklch(0.75 0.12 220)", "0.0625rem"),
        ("Tampere Sound Lab", "Tampere", "Tone.js Microtonal Trigger", "tone", "T2", "motion_webgl", "W20_phosphor_optical_lab", "Bricolage Grotesque Variable", "Rethink Sans Variable", "oklch(0.14 0.009 235)", "oklch(0.19 0.013 235)", "oklch(0.10 0.01 238)", "oklch(0.95 0.008 165)", "oklch(0.95 0.008 165)", "oklch(0.79 0.012 165)", "oklch(0.76 0.15 155)", "0.25rem"),
        # d3@^7.9.0 (4)
        ("Uppsala Cohort Curves", "Uppsala", "D3 Telemetry Area Plot", "d3", "T1", "enterprise_editorial", "W19_institutional_night_desk", "Archivo Variable", "Rethink Sans Variable", "oklch(0.14 0.009 246)", "oklch(0.19 0.012 246)", "oklch(0.10 0.01 248)", "oklch(0.96 0.007 230)", "oklch(0.95 0.007 230)", "oklch(0.78 0.012 230)", "oklch(0.73 0.15 48)", "0.25rem"),
        ("Valence Yield Matrix", "Valence", "D3 Spline Curve Inspector", "d3", "T1", "enterprise_editorial", "W02_zurich_1968_grid", "Space Grotesk Variable", "Rethink Sans Variable", "oklch(0.972 0.005 90)", "oklch(0.932 0.008 90)", "oklch(0.14 0.01 258)", "oklch(0.96 0.005 90)", "oklch(0.14 0.01 258)", "oklch(0.34 0.012 258)", "oklch(0.48 0.18 26)", "0rem"),
        ("Weimar Spectral Plot", "Weimar", "D3 Multi-Band Energy Ledger", "d3", "T1", "enterprise_editorial", "W16_carbon_acid_telemetry", "Bricolage Grotesque Variable", "Rethink Sans Variable", "oklch(0.14 0.009 250)", "oklch(0.19 0.012 250)", "oklch(0.10 0.01 252)", "oklch(0.95 0.008 120)", "oklch(0.95 0.008 120)", "oklch(0.79 0.012 120)", "oklch(0.78 0.16 128)", "0.25rem"),
        ("Xanten Hydro Series", "Xanten", "D3 River Discharge Ledger", "d3", "T1", "enterprise_editorial", "W22_maritime_radar_slate", "Archivo Variable", "Plus Jakarta Sans Variable", "oklch(0.15 0.012 238)", "oklch(0.20 0.015 238)", "oklch(0.11 0.014 242)", "oklch(0.95 0.008 215)", "oklch(0.95 0.008 215)", "oklch(0.79 0.013 215)", "oklch(0.74 0.14 198)", "0.25rem"),
        # gsap/SplitText (4)
        ("Ystad Editorial Press", "Ystad", "GSAP SplitText Kinetic Masthead", "gsap_splittext", "T2", "enterprise_editorial", "W03_milanese_travertine", "Cormorant Garamond", "Rethink Sans Variable", "oklch(0.962 0.012 82)", "oklch(0.922 0.016 80)", "oklch(0.17 0.015 58)", "oklch(0.96 0.009 82)", "oklch(0.15 0.014 58)", "oklch(0.35 0.015 58)", "oklch(0.46 0.14 36)", "0.125rem"),
        ("Zwolle Type Foundry", "Zwolle", "GSAP SplitText Glyph Cadence", "gsap_splittext", "T2", "enterprise_editorial", "W14_bauhaus_primary_studio", "Archivo Variable", "Rethink Sans Variable", "oklch(0.97 0.006 88)", "oklch(0.93 0.01 88)", "oklch(0.15 0.012 254)", "oklch(0.96 0.005 88)", "oklch(0.14 0.01 254)", "oklch(0.34 0.012 254)", "oklch(0.48 0.18 28)", "0rem"),
        ("Aosta Monograph Lab", "Aosta", "GSAP SplitText Stanza Reveal", "gsap_splittext", "T2", "enterprise_editorial", "W24_cinema_film_grain_vermilion", "Syne Variable", "Rethink Sans Variable", "oklch(0.14 0.008 44)", "oklch(0.19 0.01 44)", "oklch(0.10 0.008 44)", "oklch(0.96 0.008 82)", "oklch(0.96 0.008 82)", "oklch(0.79 0.012 80)", "oklch(0.70 0.16 34)", "0.0625rem"),
        ("Brescia Print Archive", "Brescia", "GSAP SplitText Colophon Stage", "gsap_splittext", "T2", "enterprise_editorial", "W18_monochrome_editorial_noir", "Instrument Serif", "Rethink Sans Variable", "oklch(0.14 0.006 250)", "oklch(0.19 0.009 250)", "oklch(0.10 0.006 250)", "oklch(0.96 0.005 88)", "oklch(0.96 0.005 88)", "oklch(0.79 0.009 88)", "oklch(0.75 0.12 220)", "0.0625rem"),
        # gsap/Flip (4)
        ("Cremona Index Morph", "Cremona", "GSAP Flip Layout Reorder", "gsap_flip", "T2", "enterprise_editorial", "W02_zurich_1968_grid", "Space Grotesk Variable", "Rethink Sans Variable", "oklch(0.972 0.005 90)", "oklch(0.932 0.008 90)", "oklch(0.14 0.01 258)", "oklch(0.96 0.005 90)", "oklch(0.14 0.01 258)", "oklch(0.34 0.012 258)", "oklch(0.48 0.18 26)", "0rem"),
        ("Douai Archive Deck", "Douai", "GSAP Flip Specimen Switcher", "gsap_flip", "T2", "enterprise_editorial", "W15_sunlit_architectural_concrete", "Unbounded Variable", "Space Grotesk Variable", "oklch(0.954 0.006 92)", "oklch(0.914 0.009 92)", "oklch(0.15 0.009 86)", "oklch(0.95 0.006 92)", "oklch(0.14 0.008 86)", "oklch(0.34 0.01 86)", "oklch(0.48 0.15 36)", "0rem"),
        ("Erfurt Vault Console", "Erfurt", "GSAP Flip Priority Queue", "gsap_flip", "T2", "enterprise_editorial", "W19_institutional_night_desk", "Archivo Variable", "Rethink Sans Variable", "oklch(0.14 0.009 246)", "oklch(0.19 0.012 246)", "oklch(0.10 0.01 248)", "oklch(0.96 0.007 230)", "oklch(0.95 0.007 230)", "oklch(0.78 0.012 230)", "oklch(0.73 0.15 48)", "0.25rem"),
        ("Fulda Catalog Stage", "Fulda", "GSAP Flip Folio Transitions", "gsap_flip", "T2", "enterprise_editorial", "W23_espresso_velvet_horology", "Cormorant Garamond", "Rethink Sans Variable", "oklch(0.15 0.012 46)", "oklch(0.20 0.015 46)", "oklch(0.11 0.012 46)", "oklch(0.95 0.01 80)", "oklch(0.95 0.01 80)", "oklch(0.78 0.014 80)", "oklch(0.74 0.13 62)", "0.125rem"),
        # gsap/MotionPathPlugin (4)
        ("Gotha Orbit Plotter", "Gotha", "GSAP MotionPath SVG Orbit", "gsap_motionpath", "T2", "motion_webgl", "W26_midnight_cobalt_blueprint", "Space Grotesk Variable", "Rethink Sans Variable", "oklch(0.14 0.018 254)", "oklch(0.19 0.022 254)", "oklch(0.10 0.018 256)", "oklch(0.95 0.008 232)", "oklch(0.95 0.008 232)", "oklch(0.79 0.012 232)", "oklch(0.74 0.14 218)", "0.125rem"),
        ("Halle Trajectory Lab", "Halle", "GSAP MotionPath Telemetry Arc", "gsap_motionpath", "T2", "motion_webgl", "W16_carbon_acid_telemetry", "Archivo Variable", "Rethink Sans Variable", "oklch(0.14 0.009 250)", "oklch(0.19 0.012 250)", "oklch(0.10 0.01 252)", "oklch(0.95 0.008 120)", "oklch(0.95 0.008 120)", "oklch(0.79 0.012 120)", "oklch(0.78 0.16 128)", "0.25rem"),
        ("Innsbruck Rail Loop", "Innsbruck", "GSAP MotionPath Dispatch Track", "gsap_motionpath", "T2", "motion_webgl", "W22_maritime_radar_slate", "Bricolage Grotesque Variable", "Rethink Sans Variable", "oklch(0.15 0.012 238)", "oklch(0.20 0.015 238)", "oklch(0.11 0.014 242)", "oklch(0.95 0.008 215)", "oklch(0.95 0.008 215)", "oklch(0.79 0.013 215)", "oklch(0.74 0.14 198)", "0.25rem"),
        ("Koblenz Beacon Path", "Koblenz", "GSAP MotionPath Signal Ring", "gsap_motionpath", "T2", "motion_webgl", "W30_brutalist_newsprint_invert", "Unbounded Variable", "Space Grotesk Variable", "oklch(0.13 0.005 90)", "oklch(0.18 0.007 90)", "oklch(0.09 0.005 90)", "oklch(0.96 0.005 90)", "oklch(0.96 0.005 90)", "oklch(0.79 0.008 90)", "oklch(0.74 0.17 32)", "0rem"),
        # valibot@1.5.0 (4)
        ("Lubeck Policy Gate", "Lubeck", "Valibot Schema Audit Desk", "valibot", "T0", "enterprise_editorial", "W12_institutional_daylight_desk", "Archivo Variable", "Rethink Sans Variable", "oklch(0.964 0.006 86)", "oklch(0.924 0.01 84)", "oklch(0.16 0.014 248)", "oklch(0.95 0.006 86)", "oklch(0.14 0.012 248)", "oklch(0.35 0.014 248)", "oklch(0.46 0.15 238)", "0.125rem"),
        ("Mainz Transfer Rules", "Mainz", "Valibot Wire Payload Verifier", "valibot", "T0", "enterprise_editorial", "W02_zurich_1968_grid", "Space Grotesk Variable", "Rethink Sans Variable", "oklch(0.972 0.005 90)", "oklch(0.932 0.008 90)", "oklch(0.14 0.01 258)", "oklch(0.96 0.005 90)", "oklch(0.14 0.01 258)", "oklch(0.34 0.012 258)", "oklch(0.48 0.18 26)", "0rem"),
        ("Passau Clinical Schema", "Passau", "Valibot Assay Intake Ledger", "valibot", "T0", "enterprise_editorial", "W09_clinical_biometric", "Plus Jakarta Sans Variable", "Rethink Sans Variable", "oklch(0.15 0.01 242)", "oklch(0.20 0.013 242)", "oklch(0.11 0.012 246)", "oklch(0.95 0.008 220)", "oklch(0.95 0.007 220)", "oklch(0.78 0.012 220)", "oklch(0.73 0.14 192)", "0.25rem"),
        ("Speyer Custody Schema", "Speyer", "Valibot Quorum Policy Desk", "valibot", "T0", "enterprise_editorial", "W19_institutional_night_desk", "Bricolage Grotesque Variable", "Rethink Sans Variable", "oklch(0.14 0.009 246)", "oklch(0.19 0.012 246)", "oklch(0.10 0.01 248)", "oklch(0.96 0.007 230)", "oklch(0.95 0.007 230)", "oklch(0.78 0.012 230)", "oklch(0.73 0.15 48)", "0.25rem"),
    ], start=1)
]


def _blueprint_svg(s: dict[str, Any], idx_seed: int = 1) -> str:
    h1 = 190 - (idx_seed % 5) * 18
    h2 = 90 + (idx_seed % 4) * 22
    return f"""      <svg viewBox="0 0 640 280" class="blueprint-svg" aria-hidden="true">
        <defs>
          <pattern id="bpgrid" width="32" height="32" patternUnits="userSpaceOnUse">
            <path d="M 32 0 L 0 0 0 32" fill="none" stroke="currentColor" stroke-width="0.7" opacity="0.22"></path>
          </pattern>
        </defs>
        <rect width="640" height="280" fill="url(#bpgrid)"></rect>
        <path d="M 24 240 L 140 {h1} L 260 {h2} L 390 48 L 510 132 L 616 34 L 616 256 L 24 256 Z" fill="{s["accent"]}" opacity="0.28"></path>
        <path d="M 24 240 L 140 {h1} L 260 {h2} L 390 48 L 510 132 L 616 34" fill="none" stroke="{s["accent"]}" stroke-width="5"></path>
        <circle cx="390" cy="48" r="13" fill="{s["accent"]}"></circle>
        <circle cx="140" cy="{h1}" r="8" fill="currentColor"></circle>
        <circle cx="510" cy="132" r="8" fill="currentColor"></circle>
        <line x1="24" y1="256" x2="616" y2="256" stroke="currentColor" stroke-width="3"></line>
      </svg>"""


def _broadsheet_css(
    s: dict[str, Any],
    extra_css: str = "",
    *,
    has_canvas: bool = False,
    has_blueprint: bool = False,
    has_btn: bool = False,
    has_ptr_bar: bool = True,
    has_spec_table: bool = True,
) -> str:
    canvas_css = """
    .stage-canvas {
      width: 100%;
      height: 280px;
      display: block;
      border-left: 2px solid currentColor;
      padding-left: 1.25rem;
      box-sizing: border-box;
    }""" if has_canvas else ""
    bp_css = f"""
    .blueprint-svg {{
      width: 100%;
      height: 260px;
      display: block;
      color: {s["ink"]};
      border-left: 2px solid {s["ink"]};
      padding-left: 1.5rem;
      box-sizing: border-box;
    }}""" if has_blueprint else ""
    btn_css = f"""
    .action-btn {{
      padding: 0.45rem 0.75rem;
      height: 2.35rem;
      line-height: 1.2rem;
      box-sizing: border-box;
      white-space: nowrap;
      overflow: hidden;
      border-radius: {s["radius"]};
      border: 2px solid {s["ink"]};
      background: {s["surface"]};
      color: {s["ink"]};
      cursor: pointer;
      font-family: 'JetBrains Mono Variable', monospace;
      font-size: 0.78rem;
    }}""" if has_btn else ""
    ptr_css = f"""
    .ptr-track {{
      height: 1.5rem;
      background: {s["surface"]};
      border-radius: {s["radius"]};
      overflow: hidden;
      display: grid;
      align-items: center;
    }}

    .ptr-bar {{
      width: 5.5rem;
      height: 0.75rem;
      background: {s["accent"]};
      display: block;
      will-change: transform;
    }}""" if has_ptr_bar else ""
    spec_css = f"""
    .spec-wrap {{
      min-width: 0;
      overflow-x: auto;
      height: 12rem;
      contain: strict;
    }}

    .spec-table {{
      width: 100%;
      table-layout: fixed;
      border-collapse: collapse;
      border-top: 2px solid {s["ink"]};
    }}

    .spec-table th,
    .spec-table td {{
      text-align: left;
      padding: 0.65rem 0.6rem;
      height: 2.8rem;
      line-height: 1.5rem;
      box-sizing: border-box;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      border-bottom: 1px solid color-mix(in oklch, {s["ink"]} 22%, transparent);
      font-family: 'JetBrains Mono Variable', monospace;
      font-size: 0.8rem;
    }}""" if has_spec_table else ""
    rm_sel = "h1,\n    .ptr-bar" if has_ptr_bar else "h1"
    h1_fb = "serif" if s["display"] in ("Instrument Serif", "Newsreader Variable") else "sans-serif"
    h1_lh = "1.4" if s["display"] in ("Instrument Serif", "Newsreader Variable") else "1.28"
    return f"""<style>
  @layer base, layout, components;

  @layer base {{
    :global(body) {{
      margin: 0;
      background: {s["bg"]};
      color: {s["ink"]};
      font-family: '{s["body"]}', sans-serif;
      overflow-x: clip;
    }}
  }}

  @layer layout {{
    .shell-root {{
      container-type: inline-size;
      container-name: libsheet;
      min-height: 100svh;
    }}

    .sheet {{
      min-height: 100svh;
      display: grid;
      grid-template-rows: 22rem 1fr;
      padding: 0 clamp(1.25rem, 1rem + 1.8vi, 3rem);
      background-image:
        linear-gradient(to right, color-mix(in oklch, {s["ink"]} 14%, transparent) 1px, transparent 1px),
        linear-gradient(to bottom, color-mix(in oklch, {s["ink"]} 14%, transparent) 1px, transparent 1px);
      background-size: 44px 44px;
    }}

    .top-band {{
      display: grid;
      grid-template-columns: 0.85fr 1.15fr;
      gap: 2rem;
      align-items: start;
      padding-top: 2rem;
      border-bottom: 3px solid {s["ink"]};
      overflow: hidden;
    }}

    .lower-band {{
      display: grid;
      grid-template-columns: 16rem minmax(0, 1fr);
      gap: 2rem;
      padding: 1.75rem 0;
      align-items: start;
    }}
  }}

  @layer components {{
    .title-col {{
      display: grid;
      align-content: start;
      gap: 0.65rem;
      contain: layout;
    }}

    .mono,
    .kicker {{
      font-family: 'JetBrains Mono Variable', monospace;
      font-variant-numeric: tabular-nums;
      font-size: 0.78rem;
    }}

    .kicker {{
      color: {s["accent"]};
      letter-spacing: 0.1em;
      text-transform: uppercase;
      height: 1.2rem;
      contain: strict;
    }}

    h1 {{
      margin: 0;
      font-family: '{s["display"]}', {h1_fb};
      font-size: clamp(1.85rem, 1.3rem + 1.8vi, 2.75rem);
      line-height: {h1_lh};
      height: 7.2rem;
      overflow: hidden;
      contain: strict;
      will-change: transform;
    }}

    .lede {{
      margin: 0;
      color: {s["muted"]};
      line-height: 1.5rem;
      font-size: 0.94rem;
      height: 3.2rem;
      overflow: hidden;
      contain: strict;
    }}

    :global(code) {{
      font-size: 0.84rem;
      line-height: 1;
    }}

    .index-col {{
      display: grid;
      align-content: start;
      gap: 0.85rem;
      background: {s["accent"]};
      color: oklch(0.12 0.01 250);
      padding: 1.5rem;
      border: 2px solid {s["ink"]};
      border-radius: {s["radius"]};
      height: 16rem;
      box-sizing: border-box;
      contain: layout size;
    }}

    .index-col .mono {{
      height: 1.2rem;
      line-height: 1.2rem;
      overflow: hidden;
    }}

    .big-folio {{
      width: 100%;
      height: 5rem;
      display: block;
      color: oklch(0.12 0.01 250);
    }}

    .big-folio text {{
      font-family: '{s["display"]}', sans-serif;
      font-size: 74px;
      font-weight: 800;
      fill: currentColor;
    }}

    .detail-col {{
      min-width: 0;
      display: grid;
      gap: 1.1rem;
      contain: layout;
    }}

    .detail-col .lede {{
      height: 3.2rem;
      overflow: hidden;
      contain: strict;
    }}
{canvas_css}{bp_css}{btn_css}{ptr_css}{spec_css}{extra_css}
  }}

  @container libsheet (max-width: 54rem) {{
    .sheet {{
      grid-template-rows: auto 1fr;
    }}

    .top-band,
    .lower-band {{
      grid-template-columns: 1fr;
    }}

    .index-col {{
      border-right: 0;
      padding-right: 0;
    }}
  }}

  @media (prefers-reduced-motion: reduce) {{
    {rm_sel} {{
      transform: none !important;
      transition: none !important;
    }}
  }}
</style>"""


def render_library_svelte(s: dict[str, Any]) -> str:
    lib = s["lib"]
    num = s["id"][-2:]

    if lib == "three":
        return f"""<script lang="ts">
  import type {{ Attachment }} from 'svelte/attachments';
  import * as THREE from 'three';

  let canvasEl: HTMLCanvasElement | undefined = $state();
  let pointerX = $state(0);
  let pointerY = $state(0);
  const ptr = {{ x: 0, y: 0 }};

  const attachLib: Attachment<HTMLElement> = (node) => {{
    node.dataset.lib = 'three';
    return () => {{ delete node.dataset.lib; }};
  }};

  function onPointerMove(e: PointerEvent): void {{
    const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
    pointerX = ((e.clientX - rect.left) / Math.max(rect.width, 1) - 0.5) * 52;
    pointerY = ((e.clientY - rect.top) / Math.max(rect.height, 1) - 0.5) * 30;
    ptr.x = pointerX;
    ptr.y = pointerY;
  }}

  $effect(() => {{
    if (!canvasEl) return;
    const renderer = new THREE.WebGLRenderer({{ canvas: canvasEl, antialias: true, alpha: false }});
    renderer.setSize(680, 280, false);
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0xebe7de);
    const camera = new THREE.PerspectiveCamera(45, 680 / 280, 0.1, 100);
    camera.position.z = 4.0;

    const geo = new THREE.TorusKnotGeometry(1.05, 0.3, 96, 20);
    const mat = new THREE.MeshNormalMaterial({{ wireframe: false }});
    const mesh = new THREE.Mesh(geo, mat);
    scene.add(mesh);
    renderer.render(scene, camera);

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    if (!reduced) {{
      const tick = (now: number): void => {{
        mesh.rotation.y = now * 0.0011 + ptr.x * 0.025;
        mesh.rotation.x = now * 0.0007 + ptr.y * 0.02;
        renderer.render(scene, camera);
        rafId = requestAnimationFrame(tick);
      }};
      rafId = requestAnimationFrame(tick);
    }}

    return () => {{
      cancelAnimationFrame(rafId);
      geo.dispose();
      mat.dispose();
      renderer.dispose();
      renderer.getContext().getExtension('WEBGL_lose_context')?.loseContext();
    }};
  }});
</script>

<main class="shell-root" {{@attach attachLib}} onpointermove={{onPointerMove}}>
  <div class="sheet">
    <header class="top-band">
      <div class="title-col">
        <span class="kicker">THREE.JS 0.187 · {s["city"].upper()}</span>
        <h1 style:transform={{`translate3d(${{pointerX * 0.35}}px, ${{pointerY * 0.25}}px, 0)`}}>{s["brand"]}</h1>
        <p class="lede">{s["domain"]} with deterministic WebGL geometry, material, and renderer disposal.</p>
      </div>
      <canvas bind:this={{canvasEl}} width="680" height="280" class="stage-canvas"></canvas>
    </header>
    <section class="lower-band">
      <div class="index-col">
        <svg viewBox="0 0 180 76" class="big-folio" aria-hidden="true"><text x="0" y="66">{num}</text></svg>
        <span class="mono">POINTER · LIVE</span>
        <div class="ptr-track" aria-hidden="true">
          <span class="ptr-bar" style:transform={{`translate3d(${{pointerX * 0.7}}px, 0, 0)`}}></span>
        </div>
      </div>
      <div class="detail-col">
        <p class="lede">Pinned three@0.187.0 WebGLRenderer inside an architectural broadsheet grid with zero CLS and settled reduced-motion state.</p>
        <div class="spec-wrap"><table class="spec-table"><thead><tr><th>Parameter</th><th>Value</th><th>Contract</th></tr></thead><tbody><tr><td>Engine</td><td>three@0.187.0</td><td>WebGL2</td></tr><tr><td>Teardown</td><td>geo+mat+renderer</td><td>0 leaks</td></tr><tr><td>Motion</td><td>{s["tier"]}</td><td>reduced-motion safe</td></tr></tbody></table></div>
      </div>
    </section>
  </div>
</main>
{_broadsheet_css(s, has_canvas=True)}"""

    if lib == "maplibre":
        return f"""<script lang="ts">
  import type {{ Attachment }} from 'svelte/attachments';
  import maplibregl from 'maplibre-gl';

  let mapEl: HTMLDivElement | undefined = $state();
  let pointerX = $state(0);
  let pointerY = $state(0);
  let zoomLevel = $state(4.2);

  const attachLib: Attachment<HTMLElement> = (node) => {{
    node.dataset.lib = 'maplibre-gl';
    return () => {{ delete node.dataset.lib; }};
  }};

  function onPointerMove(e: PointerEvent): void {{
    const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
    pointerX = ((e.clientX - rect.left) / Math.max(rect.width, 1) - 0.5) * 52;
    pointerY = ((e.clientY - rect.top) / Math.max(rect.height, 1) - 0.5) * 30;
  }}

  $effect(() => {{
    if (!mapEl) return;
    const map = new maplibregl.Map({{
      container: mapEl,
      interactive: false,
      attributionControl: false,
      center: [9.2, 51.4],
      zoom: zoomLevel,
      style: {{
        version: 8,
        sources: {{
          corridor: {{
            type: 'geojson',
            data: {{
              type: 'FeatureCollection',
              features: [
                {{
                  type: 'Feature',
                  properties: {{ name: '{s["city"]}' }},
                  geometry: {{
                    type: 'LineString',
                    coordinates: [[5.5, 50.2], [9.2, 51.4], [12.4, 52.8], [15.1, 51.1]],
                  }},
                }},
              ],
            }},
          }},
        }},
        layers: [
          {{ id: 'bg', type: 'background', paint: {{ 'background-color': '#ebe7de' }} }},
          {{ id: 'route', type: 'line', source: 'corridor', paint: {{ 'line-color': '#c84b28', 'line-width': 5 }} }},
        ],
      }},
    }});
    return () => {{
      map.remove();
    }};
  }});
</script>

<main class="shell-root" {{@attach attachLib}} onpointermove={{onPointerMove}}>
  <div class="sheet">
    <header class="top-band">
      <div class="title-col">
        <span class="kicker">MAPLIBRE-GL 5 · {s["city"].upper()}</span>
        <h1 style:transform={{`translate3d(${{pointerX * 0.35}}px, ${{pointerY * 0.25}}px, 0)`}}>{s["brand"]}</h1>
        <p class="lede">{s["domain"]} rendered from offline GeoJSON with strict map.remove() cleanup.</p>
      </div>
      <div bind:this={{mapEl}} class="map-host"></div>
    </header>
    <section class="lower-band">
      <div class="index-col">
        <svg viewBox="0 0 180 76" class="big-folio" aria-hidden="true"><text x="0" y="66">{num}</text></svg>
        <span class="mono">OFFLINE · GEOJSON</span>
        <button type="button" class="action-btn" onclick={{() => {{ zoomLevel = zoomLevel > 5 ? 4.2 : 5.4; }}}}>
          Zoom {{zoomLevel.toFixed(1)}}
        </button>
        <div class="ptr-track" aria-hidden="true">
          <span class="ptr-bar" style:transform={{`translate3d(${{pointerX * 0.7}}px, 0, 0)`}}></span>
        </div>
      </div>
      <div class="detail-col">
        <p class="lede">Offline GeoJSON maplibre-gl@^5.1.0 vector corridor style with deterministic teardown and zero external tile requests.</p>
        <div class="spec-wrap"><table class="spec-table"><thead><tr><th>Sector</th><th>Engine</th><th>Teardown</th></tr></thead><tbody><tr><td>{s["city"]}</td><td>maplibre-gl@^5.1.0</td><td>map.remove()</td></tr><tr><td>Style</td><td>Inline GeoJSON v8</td><td>0 network calls</td></tr><tr><td>Zoom</td><td>{{zoomLevel.toFixed(1)}}</td><td>Deterministic</td></tr></tbody></table></div>
      </div>
    </section>
  </div>
</main>
{_broadsheet_css(s, "    .map-host { width: 100%; height: 280px; border-left: 2px solid currentColor; }", has_btn=True)}"""

    if lib == "rapier2d":
        return f"""<script lang="ts">
  import type {{ Attachment }} from 'svelte/attachments';
  import RAPIER from '@dimforge/rapier2d-compat';

  let canvasEl: HTMLCanvasElement | undefined = $state();
  let pointerX = $state(0);
  let pointerY = $state(0);
  const ptr = {{ x: 0, y: 0 }};

  const attachLib: Attachment<HTMLElement> = (node) => {{
    node.dataset.lib = 'rapier2d';
    return () => {{ delete node.dataset.lib; }};
  }};

  function onPointerMove(e: PointerEvent): void {{
    const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
    pointerX = ((e.clientX - rect.left) / Math.max(rect.width, 1) - 0.5) * 52;
    pointerY = ((e.clientY - rect.top) / Math.max(rect.height, 1) - 0.5) * 30;
    ptr.x = pointerX;
    ptr.y = pointerY;
  }}

  $effect(() => {{
    if (!canvasEl) return;
    const ctx = canvasEl.getContext('2d');
    if (!ctx) return;
    let alive = true;
    let rafId = 0;
    let world: RAPIER.World | null = null;

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    void RAPIER.init().then(() => {{
      if (!alive || !canvasEl) return;
      world = new RAPIER.World({{ x: 0.0, y: -9.81 }});
      const ground = RAPIER.ColliderDesc.cuboid(12.0, 0.5).setTranslation(0.0, -3.5);
      world.createCollider(ground);
      const bodies: RAPIER.RigidBody[] = [];
      for (let i = 0; i < 6; i++) {{
        const rb = world.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(-4.0 + i * 1.6, 2.2 + (i % 3)));
        world.createCollider(RAPIER.ColliderDesc.ball(0.45).setRestitution(0.82), rb);
        bodies.push(rb);
      }}

      const draw = (): void => {{
        if (!canvasEl || !world) return;
        const w = canvasEl.width;
        const h = canvasEl.height;
        ctx.fillStyle = '#ebe7de';
        ctx.fillRect(0, 0, w, h);
        ctx.strokeStyle = 'rgba(30, 41, 59, 0.16)';
        ctx.lineWidth = 1;
        for (let gx = 40; gx < w; gx += 40) {{
          ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, h); ctx.stroke();
        }}
        for (let gy = 40; gy < h; gy += 40) {{
          ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(w, gy); ctx.stroke();
        }}
        ctx.strokeStyle = '#c84b28';
        ctx.lineWidth = 4;
        ctx.beginPath();
        ctx.moveTo(24, h - 32);
        ctx.lineTo(w - 24, 32);
        ctx.stroke();
        ctx.fillStyle = '#1e293b';
        ctx.fillRect(0, h - 22, w, 22);
        for (let i = 0; i < bodies.length; i++) {{
          const pos = bodies[i].translation();
          const sx = w * 0.5 + pos.x * 46 + ptr.x * 0.5;
          const sy = h * 0.5 - pos.y * 30;
          ctx.fillStyle = i % 2 === 0 ? '#c84b28' : '#1e293b';
          ctx.beginPath();
          ctx.arc(sx, sy, 22, 0, Math.PI * 2);
          ctx.fill();
        }}
      }};

      draw();
      if (reduced) return;
      const step = (): void => {{
        if (!alive || !world) return;
        world.step();
        draw();
        rafId = requestAnimationFrame(step);
      }};
      rafId = requestAnimationFrame(step);
    }});

    return () => {{
      alive = false;
      cancelAnimationFrame(rafId);
      world?.free();
      world = null;
    }};
  }});
</script>

<main class="shell-root" {{@attach attachLib}} onpointermove={{onPointerMove}}>
  <div class="sheet">
    <header class="top-band">
      <div class="title-col">
        <span class="kicker">RAPIER2D WASM · {s["city"].upper()}</span>
        <h1 style:transform={{`translate3d(${{pointerX * 0.35}}px, ${{pointerY * 0.25}}px, 0)`}}>{s["brand"]}</h1>
        <p class="lede">{s["domain"]} running deterministic WASM rigid bodies with world.free() unmount cleanup.</p>
      </div>
      <canvas bind:this={{canvasEl}} width="680" height="280" class="stage-canvas"></canvas>
    </header>
    <section class="lower-band">
      <div class="index-col">
        <svg viewBox="0 0 180 76" class="big-folio" aria-hidden="true"><text x="0" y="66">{num}</text></svg>
        <span class="mono">POINTER · LIVE</span>
        <div class="ptr-track" aria-hidden="true">
          <span class="ptr-bar" style:transform={{`translate3d(${{pointerX * 0.7}}px, 0, 0)`}}></span>
        </div>
      </div>
      <div class="detail-col">
        <p class="lede">Pinned @dimforge/rapier2d-compat simulation with strict world.free() cleanup and settled reduced-motion state.</p>
        <div class="spec-wrap"><table class="spec-table"><thead><tr><th>Solver</th><th>Bodies</th><th>Teardown</th></tr></thead><tbody><tr><td>Rapier2D WASM</td><td>6 Dynamic + Ground</td><td>world.free()</td></tr><tr><td>Gravity</td><td>-9.81 m/s²</td><td>cancelAnimationFrame</td></tr><tr><td>Restitution</td><td>0.82</td><td>Deterministic</td></tr></tbody></table></div>
      </div>
    </section>
  </div>
</main>
{_broadsheet_css(s, has_canvas=True)}"""

    if lib == "roughjs":
        return f"""<script lang="ts">
  import type {{ Attachment }} from 'svelte/attachments';
  import rough from 'roughjs';

  let canvasEl: HTMLCanvasElement | undefined = $state();
  let pointerX = $state(0);
  let pointerY = $state(0);

  const attachLib: Attachment<HTMLElement> = (node) => {{
    node.dataset.lib = 'roughjs';
    return () => {{ delete node.dataset.lib; }};
  }};

  function onPointerMove(e: PointerEvent): void {{
    const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
    pointerX = ((e.clientX - rect.left) / Math.max(rect.width, 1) - 0.5) * 52;
    pointerY = ((e.clientY - rect.top) / Math.max(rect.height, 1) - 0.5) * 30;
  }}

  $effect(() => {{
    if (!canvasEl) return;
    const ctx = canvasEl.getContext('2d');
    if (!ctx) return;
    ctx.clearRect(0, 0, canvasEl.width, canvasEl.height);
    const rc = rough.canvas(canvasEl);
    const dx = pointerX * 0.85;
    const dy = pointerY * 0.55;
    rc.rectangle(24, 22, 632, 236, {{ stroke: '#1e293b', strokeWidth: 2, roughness: 1.4 }});
    rc.rectangle(74 + dx, 58 + dy, 196, 152, {{ fill: '#c85a32', fillStyle: 'hachure', stroke: '#1e293b', roughness: 1.6 }});
    rc.circle(465 - dx * 0.5, 138 + dy * 0.5, 126, {{ fill: '#334155', fillStyle: 'cross-hatch', stroke: '#1e293b', roughness: 1.5 }});
    rc.line(270 + dx, 134 + dy, 402 - dx * 0.5, 138 + dy * 0.5, {{ stroke: '#1e293b', strokeWidth: 2.5 }});
  }});
</script>

<main class="shell-root" {{@attach attachLib}} onpointermove={{onPointerMove}}>
  <div class="sheet">
    <header class="top-band">
      <div class="title-col">
        <span class="kicker">ROUGHJS 4 · {s["city"].upper()}</span>
        <h1 style:transform={{`translate3d(${{pointerX * 0.35}}px, ${{pointerY * 0.25}}px, 0)`}}>{s["brand"]}</h1>
        <p class="lede">{s["domain"]} rendered via procedural hachure canvas with reactive pointer parallax.</p>
      </div>
      <canvas bind:this={{canvasEl}} width="680" height="280" class="stage-canvas"></canvas>
    </header>
    <section class="lower-band">
      <div class="index-col">
        <svg viewBox="0 0 180 76" class="big-folio" aria-hidden="true"><text x="0" y="66">{num}</text></svg>
        <span class="mono">POINTER · LIVE</span>
        <div class="ptr-track" aria-hidden="true">
          <span class="ptr-bar" style:transform={{`translate3d(${{pointerX * 0.7}}px, 0, 0)`}}></span>
        </div>
      </div>
      <div class="detail-col">
        <p class="lede">Pinned roughjs architectural hachure schematic reacting cleanly to pointer displacement with zero RAF leaks.</p>
        <div class="spec-wrap"><table class="spec-table"><thead><tr><th>Renderer</th><th>Fill Style</th><th>Roughness</th></tr></thead><tbody><tr><td>roughjs</td><td>hachure + cross-hatch</td><td>1.4 – 1.6</td></tr><tr><td>Canvas</td><td>680 × 280</td><td>0 RAF leaks</td></tr><tr><td>Pointer</td><td>Reactive ΔX/ΔY</td><td>0 CLS</td></tr></tbody></table></div>
      </div>
    </section>
  </div>
</main>
{_broadsheet_css(s, has_canvas=True)}"""

    if lib == "tone":
        return f"""<script lang="ts">
  import type {{ Attachment }} from 'svelte/attachments';
  import * as Tone from 'tone';

  let canvasEl: HTMLCanvasElement | undefined = $state();
  let pointerX = $state(0);
  let pointerY = $state(0);
  const ptr = {{ x: 0, y: 0 }};
  let lastNote = $state('C4');
  let synth: Tone.Synth | null = null;

  const attachLib: Attachment<HTMLElement> = (node) => {{
    node.dataset.lib = 'tone';
    return () => {{ delete node.dataset.lib; }};
  }};

  function onPointerMove(e: PointerEvent): void {{
    const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
    pointerX = ((e.clientX - rect.left) / Math.max(rect.width, 1) - 0.5) * 52;
    pointerY = ((e.clientY - rect.top) / Math.max(rect.height, 1) - 0.5) * 30;
    ptr.x = pointerX;
    ptr.y = pointerY;
  }}

  async function triggerTone(note: string): Promise<void> {{
    lastNote = note;
    await Tone.start();
    if (!synth) {{
      synth = new Tone.Synth().toDestination();
    }}
    synth.triggerAttackRelease(note, '8n');
  }}

  $effect(() => {{
    if (!canvasEl) return;
    const ctx = canvasEl.getContext('2d');
    if (!ctx) return;

    const draw = (t: number): void => {{
      if (!canvasEl) return;
      const w = canvasEl.width;
      const h = canvasEl.height;
      ctx.fillStyle = '#ebe7de';
      ctx.fillRect(0, 0, w, h);
      ctx.strokeStyle = '#c84b28';
      ctx.lineWidth = 3;
      ctx.beginPath();
      for (let x = 0; x <= w; x += 10) {{
        const y = h * 0.5 + Math.sin(x * 0.02 + t * 3.0 + ptr.x * 0.05) * (58 + ptr.y * 1.1);
        if (x === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }}
      ctx.stroke();
    }};

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    draw(0.4);
    let rafId = 0;
    if (!reduced) {{
      const start = performance.now();
      const loop = (now: number): void => {{
        draw((now - start) * 0.001);
        rafId = requestAnimationFrame(loop);
      }};
      rafId = requestAnimationFrame(loop);
    }}

    return () => {{
      cancelAnimationFrame(rafId);
      synth?.dispose();
      synth = null;
    }};
  }});
</script>

<main class="shell-root" {{@attach attachLib}} onpointermove={{onPointerMove}}>
  <div class="sheet">
    <header class="top-band">
      <div class="title-col">
        <span class="kicker">TONE.JS 15 · {s["city"].upper()}</span>
        <h1 style:transform={{`translate3d(${{pointerX * 0.35}}px, ${{pointerY * 0.25}}px, 0)`}}>{s["brand"]}</h1>
        <p class="lede">{s["domain"]} with user-gesture gated audio synthesis and harmonic scope.</p>
      </div>
      <canvas bind:this={{canvasEl}} width="680" height="280" class="stage-canvas"></canvas>
    </header>
    <section class="lower-band">
      <div class="index-col">
        <svg viewBox="0 0 180 76" class="big-folio" aria-hidden="true"><text x="0" y="66">{num}</text></svg>
        <span class="mono">NOTE · {{lastNote}}</span>
        <div class="note-row">
          {{#each (['C4', 'E4', 'G4'] as const) as note}}
            <button type="button" class="action-btn" onclick={{() => void triggerTone(note)}}>{{note}}</button>
          {{/each}}
        </div>
        <div class="ptr-track" aria-hidden="true">
          <span class="ptr-bar" style:transform={{`translate3d(${{pointerX * 0.7}}px, 0, 0)`}}></span>
        </div>
      </div>
      <div class="detail-col">
        <p class="lede">Active pitch {{lastNote}}. Pinned tone@^15.0.4 synthesizer with synth.dispose() teardown.</p>
        <div class="spec-wrap"><table class="spec-table"><thead><tr><th>Audio Engine</th><th>Gate</th><th>Teardown</th></tr></thead><tbody><tr><td>tone@^15.0.4</td><td>User gesture</td><td>synth.dispose()</td></tr><tr><td>Active Pitch</td><td>{{lastNote}}</td><td>8n envelope</td></tr><tr><td>Oscilloscope</td><td>Canvas 2D</td><td>cancelAnimationFrame</td></tr></tbody></table></div>
      </div>
    </section>
  </div>
</main>
{_broadsheet_css(s, "    .note-row { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.45rem; height: 2.4rem; }", has_canvas=True, has_btn=True)}"""

    if lib == "d3":
        return f"""<script lang="ts">
  import type {{ Attachment }} from 'svelte/attachments';
  import * as d3 from 'd3';

  interface Pt {{ x: number; y: number; }}

  const DATA: Pt[] = [
    {{ x: 0, y: 24 }}, {{ x: 1, y: 42 }}, {{ x: 2, y: 38 }},
    {{ x: 3, y: 66 }}, {{ x: 4, y: 58 }}, {{ x: 5, y: 84 }}, {{ x: 6, y: 79 }},
  ];

  let pointerX = $state(0);
  let pointerY = $state(0);

  const xScale = d3.scaleLinear().domain([0, 6]).range([24, 616]);
  const yScale = d3.scaleLinear().domain([0, 100]).range([252, 26]);
  const lineGen = d3.line<Pt>().x((d) => xScale(d.x)).y((d) => yScale(d.y)).curve(d3.curveMonotoneX);
  const areaGen = d3.area<Pt>().x((d) => xScale(d.x)).y0(252).y1((d) => yScale(d.y)).curve(d3.curveMonotoneX);
  const linePath = lineGen(DATA) ?? '';
  const areaPath = areaGen(DATA) ?? '';

  const attachLib: Attachment<HTMLElement> = (node) => {{
    node.dataset.lib = 'd3';
    return () => {{ delete node.dataset.lib; }};
  }};

  function onPointerMove(e: PointerEvent): void {{
    const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
    pointerX = ((e.clientX - rect.left) / Math.max(rect.width, 1) - 0.5) * 52;
    pointerY = ((e.clientY - rect.top) / Math.max(rect.height, 1) - 0.5) * 30;
  }}
</script>

<main class="shell-root" {{@attach attachLib}} onpointermove={{onPointerMove}}>
  <div class="sheet">
    <header class="top-band">
      <div class="title-col">
        <span class="kicker">D3 7.9 · {s["city"].upper()}</span>
        <h1 style:transform={{`translate3d(${{pointerX * 0.35}}px, ${{pointerY * 0.25}}px, 0)`}}>{s["brand"]}</h1>
        <p class="lede">{s["domain"]} rendered declaratively with monotone spline curves and pointer reticle.</p>
      </div>
      <svg viewBox="0 0 640 280" class="d3-svg" aria-label="{s['domain']} chart">
        <path d={{areaPath}} fill="color-mix(in oklch, {s['accent']} 28%, transparent)"></path>
        <path d={{linePath}} fill="none" stroke="{s['accent']}" stroke-width="4"></path>
        <line x1={{320 + pointerX * 3.5}} y1="22" x2={{320 + pointerX * 3.5}} y2="252" stroke="{s['ink']}" stroke-dasharray="4 4"></line>
        <line x1="24" y1="252" x2="616" y2="252" stroke="{s['ink']}" stroke-width="2"></line>
      </svg>
    </header>
    <section class="lower-band">
      <div class="index-col">
        <svg viewBox="0 0 180 76" class="big-folio" aria-hidden="true"><text x="0" y="66">{num}</text></svg>
        <span class="mono">{{DATA.length}} POINTS</span>
        <div class="ptr-track" aria-hidden="true">
          <span class="ptr-bar" style:transform={{`translate3d(${{pointerX * 0.7}}px, 0, 0)`}}></span>
        </div>
      </div>
      <div class="detail-col">
        <p class="lede">Pinned d3@^7.9.0 monotone spline and area generator rendered declaratively in Svelte 5 SVG with zero CLS.</p>
        <div class="spec-wrap"><table class="spec-table"><thead><tr><th>Library</th><th>Curve</th><th>Domain</th></tr></thead><tbody><tr><td>d3@^7.9.0</td><td>curveMonotoneX</td><td>0 – 100</td></tr><tr><td>Samples</td><td>{{DATA.length}} points</td><td>SVG declarative</td></tr><tr><td>Reticle</td><td>Pointer-linked</td><td>0 CLS</td></tr></tbody></table></div>
      </div>
    </section>
  </div>
</main>
{_broadsheet_css(s, "    .d3-svg { width: 100%; height: 260px; display: block; border-left: 2px solid currentColor; padding-left: 1.25rem; box-sizing: border-box; }")}"""

    if lib == "gsap_splittext":
        return f"""<script lang="ts">
  import type {{ Attachment }} from 'svelte/attachments';
  import gsap from 'gsap';
  import {{ SplitText }} from 'gsap/SplitText';

  gsap.registerPlugin(SplitText);

  let rootEl: HTMLElement | undefined = $state();
  let kickerEl: HTMLSpanElement | undefined = $state();
  let pointerX = $state(0);
  let pointerY = $state(0);

  const attachLib: Attachment<HTMLElement> = (node) => {{
    node.dataset.lib = 'gsap-splittext';
    return () => {{ delete node.dataset.lib; }};
  }};

  function onPointerMove(e: PointerEvent): void {{
    const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
    pointerX = ((e.clientX - rect.left) / Math.max(rect.width, 1) - 0.5) * 52;
    pointerY = ((e.clientY - rect.top) / Math.max(rect.height, 1) - 0.5) * 30;
  }}

  $effect(() => {{
    if (!rootEl || !kickerEl) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) return;

    const split = SplitText.create(kickerEl, {{ type: 'words,chars' }});
    const ctx = gsap.context(() => {{
      gsap.fromTo(
        split.chars,
        {{ y: 5 }},
        {{ y: 0, duration: 0.65, stagger: 0.025, ease: 'power3.out', repeat: -1, yoyo: true }}
      );
    }}, rootEl);

    return () => {{
      ctx.revert();
      split.revert();
      gsap.ticker.sleep();
    }};
  }});
</script>

<main bind:this={{rootEl}} class="shell-root" {{@attach attachLib}} onpointermove={{onPointerMove}}>
  <div class="sheet">
    <header class="top-band">
      <div class="title-col">
        <span bind:this={{kickerEl}} class="kicker">GSAP SPLITTEXT · {s["city"].upper()}</span>
        <h1 style:transform={{`translate3d(${{pointerX * 0.35}}px, ${{pointerY * 0.25}}px, 0)`}}>{s["brand"]}</h1>
        <p class="lede">{s["domain"]} with deterministic SplitText.revert() and gsap.ticker.sleep() teardown.</p>
      </div>
{_blueprint_svg(s, int(num))}
    </header>
    <section class="lower-band">
      <div class="index-col">
        <svg viewBox="0 0 180 76" class="big-folio" aria-hidden="true"><text x="0" y="66">{num}</text></svg>
        <span class="mono">SPLIT.REVERT()</span>
        <div class="ptr-track" aria-hidden="true">
          <span class="ptr-bar" style:transform={{`translate3d(${{pointerX * 0.7}}px, 0, 0)`}}></span>
        </div>
      </div>
      <div class="detail-col">
        <p class="lede">Pinned gsap/SplitText glyph choreography paired with a grid-ruled architectural elevation plot and zero CLS.</p>
        <div class="spec-wrap"><table class="spec-table"><thead><tr><th>Plugin</th><th>Target</th><th>Teardown</th></tr></thead><tbody><tr><td>gsap/SplitText</td><td>words,chars</td><td>split.revert()</td></tr><tr><td>Context</td><td>gsap.context</td><td>ctx.revert()</td></tr><tr><td>Ticker</td><td>gsap.ticker</td><td>gsap.ticker.sleep()</td></tr></tbody></table></div>
      </div>
    </section>
  </div>
</main>
{_broadsheet_css(s, has_blueprint=True)}"""

    if lib == "gsap_flip":
        return f"""<script lang="ts">
  import type {{ Attachment }} from 'svelte/attachments';
  import {{ tick }} from 'svelte';
  import gsap from 'gsap';
  import {{ Flip }} from 'gsap/Flip';

  gsap.registerPlugin(Flip);

  let rootEl: HTMLElement | undefined = $state();
  let reversed = $state(false);
  let pointerX = $state(0);
  let pointerY = $state(0);

  const ITEMS = [
    {{ id: 'F-01', label: '{s["brand"]} Primary' }},
    {{ id: 'F-02', label: '{s["city"]} Archive' }},
    {{ id: 'F-03', label: 'Edition Ledger' }},
  ];
  const ordered = $derived(reversed ? [...ITEMS].reverse() : ITEMS);

  const attachLib: Attachment<HTMLElement> = (node) => {{
    node.dataset.lib = 'gsap-flip';
    return () => {{ delete node.dataset.lib; }};
  }};

  function onPointerMove(e: PointerEvent): void {{
    const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
    pointerX = ((e.clientX - rect.left) / Math.max(rect.width, 1) - 0.5) * 52;
    pointerY = ((e.clientY - rect.top) / Math.max(rect.height, 1) - 0.5) * 30;
  }}

  async function toggleOrder(): Promise<void> {{
    const state = Flip.getState('.flip-row');
    reversed = !reversed;
    await tick();
    Flip.from(state, {{ duration: 0.4, ease: 'power2.out' }});
  }}

  $effect(() => {{
    if (!rootEl) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) return;
    const ctx = gsap.context(() => {{
      gsap.fromTo('.flip-beam', {{ scaleX: 0.3 }}, {{ scaleX: 1, duration: 0.75, repeat: -1, yoyo: true, transformOrigin: '0% 50%' }});
    }}, rootEl);
    return () => {{
      ctx.revert();
      gsap.ticker.sleep();
    }};
  }});
</script>

<main bind:this={{rootEl}} class="shell-root" {{@attach attachLib}} onpointermove={{onPointerMove}}>
  <div class="sheet">
    <header class="top-band">
      <div class="title-col">
        <span class="kicker">GSAP FLIP · {s["city"].upper()}</span>
        <h1 style:transform={{`translate3d(${{pointerX * 0.35}}px, ${{pointerY * 0.25}}px, 0)`}}>{s["brand"]}</h1>
        <p class="lede">{s["domain"]} using Flip.getState() + await tick() + Flip.from().</p>
      </div>
{_blueprint_svg(s, int(num))}
    </header>
    <section class="lower-band">
      <div class="index-col">
        <svg viewBox="0 0 180 76" class="big-folio" aria-hidden="true"><text x="0" y="66">{num}</text></svg>
        <span class="mono">FLIP · SMOOTH</span>
        <button type="button" class="action-btn" onclick={{() => void toggleOrder()}}>Flip Order</button>
        <div class="ptr-track" aria-hidden="true">
          <span class="ptr-bar" style:transform={{`translate3d(${{pointerX * 0.7}}px, 0, 0)`}}></span>
        </div>
      </div>
      <div class="detail-col">
        <p class="lede">Pinned gsap/Flip layout choreography with Flip.getState(), await tick(), and Flip.from().</p>
        <div class="flip-beam" aria-hidden="true"></div>
        <div class="flip-list">
          {{#each ordered as item (item.id)}}
            <div class="flip-row" data-flip-id={{item.id}}>
              <span class="mono">{{item.id}}</span>
              <strong>{{item.label}}</strong>
            </div>
          {{/each}}
        </div>
      </div>
    </section>
  </div>
</main>
{_broadsheet_css(s, "    .flip-beam { height: 0.45rem; background: " + s['accent'] + "; } .flip-list { display: grid; border-top: 2px solid " + s['ink'] + "; } .flip-row { display: grid; grid-template-columns: 3.5rem minmax(0, 1fr); gap: 1rem; height: 3.1rem; align-items: center; box-sizing: border-box; padding: 0 0.65rem; border-bottom: 1px solid color-mix(in oklch, " + s['ink'] + " 18%, transparent); }", has_blueprint=True, has_btn=True, has_spec_table=False)}"""

    if lib == "gsap_motionpath":
        return f"""<script lang="ts">
  import type {{ Attachment }} from 'svelte/attachments';
  import gsap from 'gsap';
  import {{ MotionPathPlugin }} from 'gsap/MotionPathPlugin';

  gsap.registerPlugin(MotionPathPlugin);

  let rootEl: HTMLElement | undefined = $state();
  let pointerX = $state(0);
  let pointerY = $state(0);

  const attachLib: Attachment<HTMLElement> = (node) => {{
    node.dataset.lib = 'gsap-motionpath';
    return () => {{ delete node.dataset.lib; }};
  }};

  function onPointerMove(e: PointerEvent): void {{
    const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
    pointerX = ((e.clientX - rect.left) / Math.max(rect.width, 1) - 0.5) * 52;
    pointerY = ((e.clientY - rect.top) / Math.max(rect.height, 1) - 0.5) * 30;
  }}

  $effect(() => {{
    if (!rootEl) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) return;
    const ctx = gsap.context(() => {{
      gsap.to('.orbit-node', {{
        motionPath: {{ path: '#orbit-track', align: '#orbit-track', alignOrigin: [0.5, 0.5] }},
        duration: 3.2,
        repeat: -1,
        ease: 'none',
      }});
    }}, rootEl);
    return () => {{
      ctx.revert();
      gsap.ticker.sleep();
    }};
  }});
</script>

<main bind:this={{rootEl}} class="shell-root" {{@attach attachLib}} onpointermove={{onPointerMove}}>
  <div class="sheet">
    <header class="top-band">
      <div class="title-col">
        <span class="kicker">GSAP MOTIONPATH · {s["city"].upper()}</span>
        <h1 style:transform={{`translate3d(${{pointerX * 0.35}}px, ${{pointerY * 0.25}}px, 0)`}}>{s["brand"]}</h1>
        <p class="lede">{s["domain"]} aligned on a closed SVG trajectory with deterministic ticker teardown.</p>
      </div>
      <svg viewBox="0 0 640 280" class="orbit-svg" aria-label="MotionPath orbit">
        <rect x="16" y="16" width="608" height="248" fill="none" stroke="currentColor" stroke-width="2" />
        <line x1="16" y1="140" x2="624" y2="140" stroke="currentColor" stroke-width="1" stroke-dasharray="6 6" />
        <line x1="320" y1="16" x2="320" y2="264" stroke="currentColor" stroke-width="1" stroke-dasharray="6 6" />
        <line x1="16" y1="264" x2="624" y2="16" stroke="currentColor" stroke-width="1" opacity="0.35" />
        <path id="orbit-track" d="M 60 140 C 160 30, 480 250, 580 140 C 480 30, 160 250, 60 140" fill="none" stroke="color-mix(in oklch, {s['ink']} 45%, transparent)" stroke-width="3"></path>
        <circle class="orbit-node" cx="60" cy="140" r="14" fill="{s['accent']}"></circle>
      </svg>
    </header>
    <section class="lower-band">
      <div class="index-col">
        <svg viewBox="0 0 180 76" class="big-folio" aria-hidden="true"><text x="0" y="66">{num}</text></svg>
        <span class="mono">TICKER.SLEEP()</span>
        <div class="ptr-track" aria-hidden="true">
          <span class="ptr-bar" style:transform={{`translate3d(${{pointerX * 0.7}}px, 0, 0)`}}></span>
        </div>
      </div>
      <div class="detail-col">
        <p class="lede">Pinned gsap/MotionPathPlugin closed-loop SVG trajectory with strict unmount teardown and zero CLS.</p>
        <div class="spec-wrap"><table class="spec-table"><thead><tr><th>Plugin</th><th>Path</th><th>Teardown</th></tr></thead><tbody><tr><td>MotionPathPlugin</td><td>#orbit-track</td><td>ctx.revert()</td></tr><tr><td>Duration</td><td>3.2 s loop</td><td>gsap.ticker.sleep()</td></tr><tr><td>Reduced Motion</td><td>Settled</td><td>0 delta</td></tr></tbody></table></div>
      </div>
    </section>
  </div>
</main>
{_broadsheet_css(s, "    .orbit-svg { width: 100%; height: 260px; display: block; border-left: 2px solid currentColor; padding-left: 1.25rem; box-sizing: border-box; }")}"""

    # valibot@1.5.0
    return f"""<script lang="ts">
  import type {{ Attachment }} from 'svelte/attachments';
  import * as v from 'valibot';

  const PolicySchema = v.object({{
    operator: v.pipe(v.string(), v.minLength(3)),
    region: v.picklist(['EU-CENTRAL', 'EU-NORTH', 'US-EAST']),
    quorum: v.pipe(v.number(), v.minValue(2), v.maxValue(9)),
  }});

  let operator = $state('{s["city"].lower()}-ops');
  let region = $state<'EU-CENTRAL' | 'EU-NORTH' | 'US-EAST'>('EU-CENTRAL');
  let quorum = $state(3);

  const validation = $derived(v.safeParse(PolicySchema, {{ operator, region, quorum }}));

  const attachLib: Attachment<HTMLElement> = (node) => {{
    node.dataset.lib = 'valibot';
    return () => {{ delete node.dataset.lib; }};
  }};
</script>

<main class="shell-root" {{@attach attachLib}}>
  <div class="sheet">
    <header class="top-band">
      <div class="title-col">
        <span class="kicker">VALIBOT 1.5 · {s["city"].upper()}</span>
        <h1>{s["brand"]}</h1>
        <p class="lede">{s["domain"]} with runtime Valibot schema validation and zero CLS.</p>
      </div>
{_blueprint_svg(s, int(num))}
    </header>
    <section class="lower-band">
      <div class="index-col">
        <svg viewBox="0 0 180 76" class="big-folio" aria-hidden="true"><text x="0" y="66">{num}</text></svg>
        <span class="mono">{{validation.success ? 'VALID' : 'INVALID'}}</span>
        <span class="mono">{{quorum}} SIGNERS</span>
      </div>
      <div class="detail-col">
        <div class="form-ledger">
          <label class="field">
            <span class="mono">Operator ID</span>
            <input type="text" bind:value={{operator}} />
          </label>
          <label class="field">
            <span class="mono">Region</span>
            <select bind:value={{region}}>
              <option value="EU-CENTRAL">EU-CENTRAL</option>
              <option value="EU-NORTH">EU-NORTH</option>
              <option value="US-EAST">US-EAST</option>
            </select>
          </label>
          <label class="field">
            <span class="mono">Quorum Threshold</span>
            <input type="number" min="1" max="12" bind:value={{quorum}} />
          </label>
        </div>
        <p class="lede">
          Status: {{validation.success ? 'POLICY ACCEPTED' : validation.issues[0]?.message}}
        </p>
      </div>
    </section>
  </div>
</main>
{_broadsheet_css(s, "    .form-ledger { display: grid; gap: 1rem; max-width: 34rem; } .field { display: grid; gap: 0.35rem; } input, select { padding: 0.55rem 0.7rem; border-radius: " + s['radius'] + "; border: 1px solid color-mix(in oklch, " + s['ink'] + " 28%, transparent); background: " + s['surface'] + "; color: " + s['ink'] + "; }", has_blueprint=True, has_ptr_bar=False, has_spec_table=False)}"""


def make_library_rejected(gold_code: str, lib: str) -> str:
    """Length-balanced pinned-library DivPO rejected mutation (no telltale comments)."""
    if lib == "three":
        return gold_code.replace("import * as THREE from 'three';", "import type * as THREE from 'three';")
    if lib == "maplibre":
        return gold_code.replace("map.remove();", "map.stop();")
    if lib == "rapier2d":
        return gold_code.replace("world?.free();\n      world = null;", "world = null;")
    if lib == "roughjs":
        return gold_code.replace("let canvasEl: HTMLCanvasElement | undefined = $state();", "let canvasEl: HTMLElement = $state() as HTMLElement;").replace("if (!canvasEl) return;", "")
    if lib == "tone":
        return gold_code.replace("synth?.dispose();", "synth?.disconnect();")
    if lib == "d3":
        return gold_code.replace("import * as d3 from 'd3';", "import type * as d3 from 'd3';")
    if lib == "gsap_splittext":
        return gold_code.replace("split.revert();", "ctx.kill();").replace("gsap.ticker.sleep();", "gsap.globalTimeline.pause();")
    if lib == "gsap_flip":
        return gold_code.replace("import { Flip } from 'gsap/Flip';", "import type { Flip } from 'gsap/Flip';")
    if lib == "gsap_motionpath":
        return gold_code.replace("gsap.ticker.sleep();", "gsap.globalTimeline.pause();")
    return gold_code.replace("import * as v from 'valibot';", "import type * as v from 'valibot';")
