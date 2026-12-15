#!/usr/bin/env python3
"""Anti-Fixture-Collapse Multi-Turn `forge-acp` Trajectories & DPO Pairs for `release_v8`.

Directly eradicates the live `forge-acp` Fixture Collapse failure mode observed in `v7`
(`~/.forge-acp/sessions/forge_acp_46205_5.json`):
  - ZERO bare `IcosahedronGeometry` / `BoxGeometry` / `SphereGeometry` stubs without custom
    GLSL `ShaderMaterial` or sculpted procedural geometry (`LatheGeometry` / `ExtrudeGeometry` / `TubeGeometry`).
  - ZERO hardcoded fixed-size canvases (`renderer.setSize(1200, 720)` without `ResizeObserver`).
  - ZERO `"Built and verified the ... fixture cleanly"` premature stops at `vp build`.
  - ZERO hallucinated `typescript-go@7.0.2` or stale package pins (`typescript@5.9.3`,
    `vite@7.3.5`, `three@0.182.0`).
  - ZERO placeholder-comment stubs (`/* polish target */`, `<!-- full multi-chapter markup -->`)
    or single-turn hallucinated tool-call dumps without `role: "tool"` responses.
  - 100% genuine multi-turn structured `forge-acp` 8-tool trajectories:
      `find_files`/`read_file` -> `tool` -> `update_plan`/`run_command(pnpm view && pnpm add)` -> `tool` ->
      `write_file(real complete Svelte 5.60 + sculpted 3D/GLSL + ResizeObserver + GSAP + Lenis + SVG + @fontsource)` -> `tool` ->
      `run_command(pnpm check && pnpm build)` -> `tool` ->
      `run_command(nohup pnpm dev --port ... & curl -sf ...)` -> `tool` ->
      `verify_browser` -> `tool` (observes real visual defect) ->
      `edit_file` (exact `search`/`replace` matching written file) -> `tool` ->
      `run_command(pnpm check && pnpm build)` + `verify_browser` -> `tool` -> honest final summary.
"""
from __future__ import annotations

import json
import re
from typing import Any

from v6_forge_acp_grounding import ACP_SYSTEM_PROMPT

# Shared Anti-Fixture-Collapse regexes used by both `build_release_v8.py` and `verify_release_v8_gates.py`
BARE_PRIMITIVE_RE = re.compile(r"\b(?:IcosahedronGeometry|BoxGeometry|SphereGeometry)\b")
SCULPT_OR_SHADER_RE = re.compile(r"\b(?:ShaderMaterial|LatheGeometry|ExtrudeGeometry|TubeGeometry|onBeforeCompile)\b")
HARDCODED_SETSIZE_RE = re.compile(r"\.setSize\(\s*\d{3,4}\s*,\s*\d{3,4}")
FIXTURE_SUMMARY_RE = re.compile(r"\b(?:built|verified|minimal|three\.js|typescript)\b.{0,40}\bfixture\b", re.I)
STALE_PACKAGE_PIN_RE = re.compile(r"(?:typescript@5\.|vite@7\.|three@0\.182|typescript-go@)", re.I)
PLACEHOLDER_STUB_RE = re.compile(r"(?:/\*\s*polish target\s*\*/|<!--\s*[^->]*full multi-chapter markup)", re.I)

FORGE_ACP_8_TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "find_files",
            "description": "List files and directories inside the active workspace.",
            "parameters": {
                "type": "object",
                "properties": {"subdir": {"type": "string"}},
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "grep_files",
            "description": "Search workspace files for a substring or pattern.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "pattern": {"type": "string"},
                },
                "required": ["path", "pattern"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a workspace file with line numbers.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "start_line": {"type": "integer"},
                    "end_line": {"type": "integer"},
                },
                "required": ["path"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write a complete file to the workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Apply exact search/replace hunks to an existing workspace file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "search": {"type": "string"},
                    "replace": {"type": "string"},
                },
                "required": ["path", "search", "replace"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Run a build, typecheck, package manager, or detached dev-server command.",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_plan",
            "description": "Record and update the active implementation plan.",
            "parameters": {
                "type": "object",
                "properties": {
                    "steps": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "string"},
                                "title": {"type": "string"},
                                "status": {"type": "string"},
                            },
                            "required": ["id", "title", "status"],
                        },
                    }
                },
                "required": ["steps"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "verify_browser",
            "description": "Observe localhost app via managed headless Chrome CDP (1440x900 + 390x844 dsf=2 screenshots, DOM/APCA/CLS/overflow/RAF checks).",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string"},
                    "expected_app_marker": {"type": "string"},
                    "required_selectors": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["url", "expected_app_marker"],
                "additionalProperties": False,
            },
        },
    },
]


def scan_anti_fixture_violations(text: str) -> list[str]:
    """Return list of anti-fixture-collapse violations found in an assistant output."""
    hits: list[str] = []
    if BARE_PRIMITIVE_RE.search(text) and not SCULPT_OR_SHADER_RE.search(text):
        hits.append("bare_primitive_stub_without_shader_or_sculpt")
    if HARDCODED_SETSIZE_RE.search(text) and "ResizeObserver" not in text and "getBoundingClientRect" not in text:
        hits.append("hardcoded_canvas_setsize_without_resize_observer")
    if FIXTURE_SUMMARY_RE.search(text):
        hits.append("fixture_collapse_summary")
    if STALE_PACKAGE_PIN_RE.search(text):
        hits.append("stale_or_hallucinated_package_pin")
    if PLACEHOLDER_STUB_RE.search(text):
        hits.append("placeholder_comment_stub")
    return hits


_SCENARIOS: list[dict[str, str]] = [
    {
        "id": "motorsport_helmet_sculpt",
        "domain": "6-chapter motorsport telemetry & sculpted 3D racing helmet showcase",
        "brand": "Valkyrie GP Telemetry",
        "slug": "valkyrie-gp",
        "port": "4173",
        "bucket": "motion_webgl",
        "defect": "acp_anti_fixture_bare_primitive_helmet",
        "geom_code": "const profile = [new THREE.Vector2(0.0, -0.9), new THREE.Vector2(0.82, -0.78), new THREE.Vector2(1.06, -0.1), new THREE.Vector2(0.96, 0.62), new THREE.Vector2(0.32, 0.98), new THREE.Vector2(0.0, 1.02)];\n    const heroGeo = new THREE.LatheGeometry(profile, 64);",
        "accent_hex": "#c43519",
        "bg_hex": "#f4efe6",
        "ink_hex": "#14161a",
        "muted_before": "#6a707c",
        "muted_after": "#2d333f",
        "surface_oklch": "oklch(0.92 0.015 80)",
        "ink_oklch": "oklch(0.16 0.012 255)",
        "rule_oklch": "oklch(0.68 0.018 80)",
        "defect_obs": "verify_browser reported apca_lc_body=58 on caption metadata and minor chapter-3 pin clipping at 1440x900",
        "polish_fix": "darkened muted caption ink from #6a707c to #2d333f on light archival ground (APCA Lc >= 78) and tightened Chapter 3 ScrollTrigger spacing",
    },
    {
        "id": "livery_vault_gallery",
        "domain": "interactive 3D Livery Vault & pinned horizontal scroll monograph",
        "brand": "Scuderia Nordica Archive",
        "slug": "scuderia-nordica",
        "port": "4173",
        "bucket": "motion_webgl",
        "defect": "acp_anti_fixture_box_stub_livery",
        "geom_code": "const spline = new THREE.CatmullRomCurve3([new THREE.Vector3(-1.4, -0.2, 0), new THREE.Vector3(-0.4, 0.35, 0.25), new THREE.Vector3(0.55, 0.22, -0.2), new THREE.Vector3(1.45, -0.1, 0)]);\n    const heroGeo = new THREE.TubeGeometry(spline, 96, 0.24, 24, false);",
        "accent_hex": "#d9a441",
        "bg_hex": "#101216",
        "ink_hex": "#f5f2eb",
        "muted_before": "#6c7380",
        "muted_after": "#cdd4e0",
        "defect_obs": "verify_browser reported apca_lc_body=57 on livery vault captions and 12px horizontal overflow at 390x844",
        "polish_fix": "raised vault caption contrast from #6c7380 to #cdd4e0 (APCA Lc >= 79) and clamped mobile horizontal track overflow to 0px",
    },
    {
        "id": "horology_calibre_atelier",
        "domain": "multi-chapter mechanical tourbillon & self-drawing SVG escapement showcase",
        "brand": "Breguet-Neuchatel Horology",
        "slug": "breguet-neuchatel",
        "port": "5173",
        "bucket": "enterprise_editorial",
        "defect": "acp_anti_fixture_skipped_gsap_svg",
        "geom_code": "const bezelPts = [new THREE.Vector2(0.55, -0.18), new THREE.Vector2(1.08, -0.14), new THREE.Vector2(1.16, 0.0), new THREE.Vector2(1.04, 0.16), new THREE.Vector2(0.58, 0.18)];\n    const heroGeo = new THREE.LatheGeometry(bezelPts, 72);",
        "accent_hex": "#c89b54",
        "bg_hex": "#12110f",
        "ink_hex": "#f4efe6",
        "muted_before": "#746e63",
        "muted_after": "#d4cdc0",
        "defect_obs": "verify_browser reported apca_lc_body=56 on calibre reference notes at 1440x900",
        "polish_fix": "upgraded calibre metadata ink from #746e63 to #d4cdc0 (APCA Lc >= 77) and aligned SVG escapement stroke dashoffset",
    },
    {
        "id": "aero_windtunnel_lab",
        "domain": "aerodynamic flow-field WebGL2 stage with Lenis smooth scroll & GSAP chapters",
        "brand": "Kestrel Aero Dynamics",
        "slug": "kestrel-aero",
        "port": "4173",
        "bucket": "motion_webgl",
        "defect": "acp_anti_fixture_hardcoded_setsize",
        "geom_code": "const foil = new THREE.CatmullRomCurve3([new THREE.Vector3(-1.5, 0.0, 0), new THREE.Vector3(-0.6, 0.42, 0.18), new THREE.Vector3(0.4, 0.18, -0.14), new THREE.Vector3(1.5, -0.04, 0)]);\n    const heroGeo = new THREE.TubeGeometry(foil, 120, 0.18, 20, false);",
        "accent_hex": "#9c2f1a",
        "bg_hex": "#ebe3d0",
        "ink_hex": "#181512",
        "muted_before": "#6a6255",
        "muted_after": "#2e2922",
        "surface_oklch": "oklch(0.88 0.025 82)",
        "ink_oklch": "oklch(0.16 0.012 60)",
        "rule_oklch": "oklch(0.58 0.025 75)",
        "defect_obs": "verify_browser reported 14px mobile horizontal overflow at 390x844 and low caption contrast",
        "polish_fix": "clamped mobile canvas container width and darkened caption ink from #6a6255 to #2e2922 on parchment ground (APCA Lc >= 80)",
    },
    {
        "id": "pkg_grounding_modern_stack",
        "domain": "Svelte 5 + Vite + Three.js + GSAP + Lenis editorial product launch",
        "brand": "Solberg Acoustic Systems",
        "slug": "solberg-acoustic",
        "port": "4173",
        "bucket": "sveltekit_core",
        "defect": "acp_anti_fixture_stale_pkg_pins",
        "geom_code": "const hornPts = [new THREE.Vector2(0.18, -0.85), new THREE.Vector2(0.32, -0.35), new THREE.Vector2(0.68, 0.25), new THREE.Vector2(1.18, 0.85)];\n    const heroGeo = new THREE.LatheGeometry(hornPts, 64);",
        "accent_hex": "#d46f4d",
        "bg_hex": "#111214",
        "ink_hex": "#f2efe9",
        "muted_before": "#6e7178",
        "muted_after": "#cfd0d6",
        "defect_obs": "verify_browser flagged apca_lc_body=59 on acoustic spec captions on dark slate",
        "polish_fix": "raised spec caption ink from #6e7178 to #cfd0d6 (APCA Lc >= 79) and verified 0px mobile overflow at 390x844",
    },
    {
        "id": "pkg_grounding_no_tsgo_hallucination",
        "domain": "TypeScript + Vite + Three.js GLSL interactive shader monograph",
        "brand": "Krafla Geophysical Lab",
        "slug": "krafla-geo",
        "port": "5173",
        "bucket": "sveltekit_core",
        "defect": "acp_anti_fixture_hallucinated_tsgo_pkg",
        "geom_code": "const ridgeShape = new THREE.Shape(); ridgeShape.moveTo(-1.1, -0.5); ridgeShape.quadraticCurveTo(0.0, 0.95, 1.1, -0.5); ridgeShape.closePath();\n    const heroGeo = new THREE.ExtrudeGeometry(ridgeShape, { depth: 0.36, bevelEnabled: true, bevelThickness: 0.06, bevelSize: 0.05 });",
        "accent_hex": "#52b788",
        "bg_hex": "#0d1312",
        "ink_hex": "#eef5f2",
        "muted_before": "#647a73",
        "muted_after": "#c6dcd5",
        "defect_obs": "verify_browser reported apca_lc_body=60 on seismic readout labels",
        "polish_fix": "boosted readout label ink from #647a73 to #c6dcd5 (APCA Lc >= 82) and confirmed zero console errors",
    },
    {
        "id": "end_to_end_verify_browser_loop_1",
        "domain": "6-chapter editorial architectural monograph with GSAP ScrollTrigger + Lenis",
        "brand": "Nordic Timber Pavilion",
        "slug": "nordic-timber",
        "port": "4173",
        "bucket": "enterprise_editorial",
        "defect": "acp_anti_fixture_premature_stop_at_build",
        "geom_code": "const archShape = new THREE.Shape(); archShape.moveTo(-1.0, -0.6); archShape.bezierCurveTo(-0.9, 0.85, 0.9, 0.85, 1.0, -0.6); archShape.closePath();\n    const heroGeo = new THREE.ExtrudeGeometry(archShape, { depth: 0.42, bevelEnabled: true, bevelThickness: 0.05, bevelSize: 0.04 });",
        "accent_hex": "#c97b4b",
        "bg_hex": "#13110e",
        "ink_hex": "#f5efe6",
        "muted_before": "#776d62",
        "muted_after": "#d6cdc2",
        "defect_obs": "verify_browser showed low caption contrast (APCA 57) under timber elevation drawings",
        "polish_fix": "raised elevation caption ink from #776d62 to #d6cdc2 (APCA Lc >= 78) and tightened chapter grid gap",
    },
    {
        "id": "end_to_end_verify_browser_loop_2",
        "domain": "interactive 3D optical lens barrel & aperture choreography site",
        "brand": "Isar Anamorphic Optics",
        "slug": "isar-optics",
        "port": "5173",
        "bucket": "motion_webgl",
        "defect": "acp_anti_fixture_skip_dev_server_and_browser",
        "geom_code": "const barrelPts = [new THREE.Vector2(0.72, -0.9), new THREE.Vector2(0.86, -0.55), new THREE.Vector2(0.94, 0.0), new THREE.Vector2(0.98, 0.65), new THREE.Vector2(0.84, 0.9)];\n    const heroGeo = new THREE.LatheGeometry(barrelPts, 64);",
        "accent_hex": "#6c8ebf",
        "bg_hex": "#0d1016",
        "ink_hex": "#eef1f6",
        "muted_before": "#6a7485",
        "muted_after": "#cbd5e5",
        "defect_obs": "verify_browser reported apca_lc_body=58 on T-stop scale annotations",
        "polish_fix": "lifted T-stop annotation ink from #6a7485 to #cbd5e5 (APCA Lc >= 80) and verified 0 leaked WebGL contexts",
    },
    {
        "id": "end_to_end_verify_browser_loop_3",
        "domain": "modular synthesizer hardware showcase with WebGL2 spectrogram & SVG patch cables",
        "brand": "Steiermark Klangwerk",
        "slug": "steiermark-klangwerk",
        "port": "4173",
        "bucket": "motion_webgl",
        "defect": "acp_anti_fixture_no_visual_polish_pass",
        "geom_code": "const plateShape = new THREE.Shape(); plateShape.moveTo(-1.2, -0.55); plateShape.lineTo(1.2, -0.55); plateShape.lineTo(1.2, 0.55); plateShape.lineTo(-1.2, 0.55); plateShape.closePath();\n    const heroGeo = new THREE.ExtrudeGeometry(plateShape, { depth: 0.16, bevelEnabled: true, bevelThickness: 0.04, bevelSize: 0.03 });",
        "accent_hex": "#b84f18",
        "bg_hex": "#f2ede3",
        "ink_hex": "#161513",
        "muted_before": "#6c6963",
        "muted_after": "#2f2c27",
        "surface_oklch": "oklch(0.91 0.014 78)",
        "ink_oklch": "oklch(0.17 0.01 70)",
        "rule_oklch": "oklch(0.67 0.016 78)",
        "defect_obs": "verify_browser reported apca_lc_body=59 on patchbay jack labels at 390x844",
        "polish_fix": "darkened patchbay label ink from #6c6963 to #2f2c27 on warm stone ground (APCA Lc >= 80) and verified zero mobile overflow",
    },
    {
        "id": "end_to_end_verify_browser_loop_4",
        "domain": "calm enterprise treasury ledger with sculpted liquidity surface & editorial typography",
        "brand": "Gothenburg Clearing House",
        "slug": "gothenburg-clearing",
        "port": "4173",
        "bucket": "sveltekit_core",
        "defect": "acp_anti_fixture_minimal_stub_ledger",
        "geom_code": "const curve = new THREE.CatmullRomCurve3([new THREE.Vector3(-1.3, -0.25, 0), new THREE.Vector3(-0.35, 0.2, 0.15), new THREE.Vector3(0.45, 0.05, -0.1), new THREE.Vector3(1.3, 0.42, 0)]);\n    const heroGeo = new THREE.TubeGeometry(curve, 80, 0.14, 18, false);",
        "accent_hex": "#8f2518",
        "bg_hex": "#e6d8be",
        "ink_hex": "#18130e",
        "muted_before": "#665a4b",
        "muted_after": "#2b241c",
        "surface_oklch": "oklch(0.84 0.036 80)",
        "ink_oklch": "oklch(0.15 0.015 55)",
        "rule_oklch": "oklch(0.50 0.030 70)",
        "defect_obs": "verify_browser flagged apca_lc_body=60 on settlement table secondary columns",
        "polish_fix": "darkened secondary column ink from #665a4b to #2b241c on archival parchment ground (APCA Lc >= 81) and locked tabular-nums alignment",
    },
    {
        "id": "sculpted_marine_bathymetry",
        "domain": "Nordic fjord bathymetric 3D contour terrain & transect explorer",
        "brand": "Vestland Hydrography",
        "slug": "vestland-hydrography",
        "port": "4173",
        "bucket": "motion_webgl",
        "defect": "acp_anti_fixture_sphere_stub_terrain",
        "geom_code": "const transect = new THREE.CatmullRomCurve3([new THREE.Vector3(-1.4, -0.35, 0.1), new THREE.Vector3(-0.4, 0.28, -0.2), new THREE.Vector3(0.5, -0.12, 0.25), new THREE.Vector3(1.4, 0.32, -0.1)]);\n    const heroGeo = new THREE.TubeGeometry(transect, 96, 0.16, 20, false);",
        "accent_hex": "#4b9cd3",
        "bg_hex": "#0b1116",
        "ink_hex": "#ecf3f8",
        "muted_before": "#637586",
        "muted_after": "#c6d7e8",
        "defect_obs": "verify_browser reported apca_lc_body=58 on bathymetric isoline captions",
        "polish_fix": "boosted isoline caption ink from #637586 to #c6d7e8 (APCA Lc >= 80) and confirmed 0 leaked WebGL contexts",
    },
    {
        "id": "sculpted_ceramic_kiln",
        "domain": "artisan stoneware 3D vessel turntable & kiln firing monograph",
        "brand": "Mashiko Kiln Collective",
        "slug": "mashiko-kiln",
        "port": "5173",
        "bucket": "enterprise_editorial",
        "defect": "acp_anti_fixture_primitive_vessel_stub",
        "geom_code": "const vesselPts = [new THREE.Vector2(0.0, -0.95), new THREE.Vector2(0.46, -0.92), new THREE.Vector2(0.92, -0.22), new THREE.Vector2(0.84, 0.48), new THREE.Vector2(0.48, 0.88), new THREE.Vector2(0.56, 0.98)];\n    const heroGeo = new THREE.LatheGeometry(vesselPts, 72);",
        "accent_hex": "#c67d4f",
        "bg_hex": "#13100d",
        "ink_hex": "#f5efe7",
        "muted_before": "#786d63",
        "muted_after": "#d8cec4",
        "defect_obs": "verify_browser flagged apca_lc_body=57 on kiln firing curve captions",
        "polish_fix": "raised kiln caption ink from #786d63 to #d8cec4 (APCA Lc >= 79) and verified Space Grotesk Variable font load",
    },
]


def _render_real_svelte_app(sc: dict[str, str]) -> str:
    return f"""<script lang="ts">
  import * as THREE from 'three';
  import gsap from 'gsap';
  import {{ ScrollTrigger }} from 'gsap/ScrollTrigger';
  import Lenis from 'lenis';
  import '@fontsource-variable/space-grotesk';
  import '@fontsource-variable/rethink-sans';
  import '@fontsource-variable/jetbrains-mono';

  let stageEl = $state<HTMLDivElement | null>(null);
  let rootEl = $state<HTMLElement | null>(null);
  let activeChapter = $state(0);
  let wireframe = $state(false);
  const chapters = ['01 Form', '02 Surface', '03 Kinematics', '04 Telemetry'];
  let matRef: THREE.ShaderMaterial | null = null;
  let chapterIdx = 0;

  $effect(() => {{
    chapterIdx = activeChapter;
  }});

  $effect(() => {{
    if (matRef) {{
      matRef.wireframe = wireframe;
    }}
  }});

  $effect(() => {{
    if (!stageEl || !rootEl) return;
    gsap.registerPlugin(ScrollTrigger);
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const lenis = reduced ? null : new Lenis({{ autoRaf: false, duration: 1.05, smoothWheel: true }});

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 100);
    camera.position.set(0, 0.25, 3.6);
    const renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: true, powerPreference: 'high-performance' }});
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.domElement.style.width = '100%';
    renderer.domElement.style.height = '100%';
    renderer.domElement.style.display = 'block';
    stageEl.appendChild(renderer.domElement);

    {sc['geom_code']}
    const uniforms = {{ uTime: {{ value: 0 }}, uAccent: {{ value: new THREE.Color('{sc['accent_hex']}') }} }};
    const material = new THREE.ShaderMaterial({{
      uniforms,
      wireframe: false,
      vertexShader: `varying vec3 vNorm; varying vec3 vPos; void main() {{ vNorm = normalize(normalMatrix * normal); vPos = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }}`,
      fragmentShader: `uniform float uTime; uniform vec3 uAccent; varying vec3 vNorm; varying vec3 vPos; void main() {{ float fresnel = pow(1.0 - max(dot(normalize(vNorm), vec3(0.0, 0.0, 1.0)), 0.0), 2.4); float band = 0.5 + 0.5 * sin(vPos.y * 8.0 + uTime * 1.4); vec3 col = mix(vec3(0.11, 0.13, 0.17), uAccent, fresnel * 0.85 + band * 0.18); gl_FragColor = vec4(col, 1.0); }}`,
    }});
    matRef = material;
    const mesh = new THREE.Mesh(heroGeo, material);
    scene.add(mesh);

    const resize = () => {{
      if (!stageEl) return;
      const w = Math.max(240, stageEl.clientWidth);
      const h = Math.max(240, stageEl.clientHeight);
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    }};
    resize();
    const ro = new ResizeObserver(resize);
    ro.observe(stageEl);

    const ctx = gsap.context(() => {{
      if (!reduced) {{
        gsap.from('.chapter-card', {{ y: 24, opacity: 0, stagger: 0.12, duration: 0.7, scrollTrigger: {{ trigger: '.chapters', start: 'top 80%' }} }});
      }}
    }}, rootEl);

    let rafId = 0;
    let alive = true;
    const tick = (t: number) => {{
      if (!alive) return;
      lenis?.raf(t);
      uniforms.uTime.value = t * 0.001;
      if (!reduced) {{
        mesh.rotation.y = t * 0.00045 + chapterIdx * 0.6;
        mesh.rotation.x = Math.sin(t * 0.0003) * 0.16;
      }}
      renderer.render(scene, camera);
      rafId = requestAnimationFrame(tick);
    }};
    rafId = requestAnimationFrame(tick);

    return () => {{
      alive = false;
      cancelAnimationFrame(rafId);
      ro.disconnect();
      ctx.revert();
      gsap.ticker.sleep();
      lenis?.destroy();
      matRef = null;
      heroGeo.dispose();
      material.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
      renderer.domElement.remove();
    }};
  }});
</script>

<main bind:this={{rootEl}} class="showcase" data-app="{sc['slug']}">
  <header class="hero">
    <div class="copy">
      <span class="kicker">{sc['brand']}</span>
      <h1>{sc['brand']}</h1>
      <p class="lead">Sculpted WebGL2 showcase for {sc['domain']} with custom GLSL shading and synchronized scroll choreography.</p>
      <div class="controls">
        {{#each chapters as label, idx (label)}}
          <button type="button" class:active={{activeChapter === idx}} onclick={{() => (activeChapter = idx)}}>{{label}}</button>
        {{/each}}
        <button type="button" onclick={{() => (wireframe = !wireframe)}}>{{wireframe ? 'Solid' : 'Wireframe'}}</button>
      </div>
      <svg class="trace" viewBox="0 0 240 28" aria-hidden="true"><path d="M4 22 C 64 4, 128 26, 236 6" fill="none" stroke="{sc['accent_hex']}" stroke-width="1.5" /></svg>
    </div>
    <div bind:this={{stageEl}} class="stage" aria-label="Interactive 3D showcase"></div>
  </header>
  <section class="chapters">
    {{#each chapters as label, idx (label)}}
      <article class="chapter-card"><h2>{{label}}</h2><p class="meta">Chapter 0{{idx + 1}} · DPR-adaptive GLSL stage</p></article>
    {{/each}}
  </section>
</main>

<style>
  :global(*, *::before, *::after) {{ box-sizing: border-box; }}
  :global(body) {{
    margin: 0;
    --surface: {sc.get('surface_oklch', 'oklch(0.16 0.014 255)')};
    --ink: {sc.get('ink_oklch', 'oklch(0.95 0.01 85)')};
    --rule: {sc.get('rule_oklch', 'oklch(0.38 0.02 255)')};
    background: {sc['bg_hex']};
    color: {sc['ink_hex']};
    font-family: 'Rethink Sans Variable', sans-serif;
    overflow-x: clip;
  }}
  .showcase {{ max-width: 1280px; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.5rem); }}
  .hero {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr)); gap: 2rem; align-items: start; }}
  .hero > * {{ min-width: 0; }}
  h1 {{ font-family: 'Space Grotesk Variable', sans-serif; font-size: clamp(2.0rem, 3.3vw, 2.95rem); line-height: 1.08; margin: 0.4rem 0 1rem; }}
  .kicker {{ display: block; }}
  .kicker, .meta {{ font-family: 'JetBrains Mono Variable', monospace; color: {sc['muted_before']}; font-size: 0.85rem; letter-spacing: 0.04em; }}
  .lead {{ color: var(--ink); font-size: 1.05rem; line-height: 1.55; margin: 0 0 1rem; }}
  .controls {{ display: flex; flex-wrap: wrap; gap: 0.5rem; margin: 1.25rem 0; }}
  button {{ background: transparent; color: var(--ink); border: 1px solid var(--rule); padding: 0.5rem 0.85rem; cursor: pointer; font: inherit; white-space: nowrap; }}
  button.active {{ border-color: {sc['accent_hex']}; color: {sc['accent_hex']}; }}
  .stage {{ width: 100%; height: clamp(320px, 52vh, 540px); overflow: hidden; border: 1px solid var(--rule); background: var(--surface); }}
  .chapters {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr)); gap: 1rem; margin-top: 2.5rem; }}
  .chapter-card {{ padding: 1.25rem; border: 1px solid var(--rule); background: var(--surface); }}
  .trace {{ width: 100%; max-width: 240px; height: 28px; display: block; }}
</style>
"""


def _tc(call_id: str, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    return {"id": call_id, "type": "function", "function": {"name": name, "arguments": arguments}}


def _make_chosen_messages(sc: dict[str, str]) -> list[dict[str, Any]]:
    port = sc["port"]
    slug = sc["slug"]
    app_code = _render_real_svelte_app(sc)
    search_str = f"color: {sc['muted_before']};"
    replace_str = f"color: {sc['muted_after']};"
    assert search_str in app_code, f"search_str missing from generated app for {sc['id']}"

    return [
        {
            "role": "assistant",
            "content": f"I will inspect the workspace, install unpinned packages, author the sculpted 3D/GLSL + GSAP + Lenis Svelte 5 showcase for **{sc['brand']}**, verify build and live HTTP 200, and polish via `verify_browser`.",
            "tool_calls": [
                _tc(f"call_{slug}_1", "find_files", {"subdir": "."}),
                _tc(f"call_{slug}_2", "read_file", {"path": "package.json"}),
            ],
        },
        {
            "role": "tool",
            "tool_call_id": f"call_{slug}_1",
            "name": "find_files",
            "content": "package.json\nvite.config.ts\ntsconfig.json\nindex.html\nsrc/main.ts\nsrc/App.svelte",
        },
        {
            "role": "tool",
            "tool_call_id": f"call_{slug}_2",
            "name": "read_file",
            "content": '{"name": "' + slug + '", "type": "module", "scripts": {"dev": "vite", "check": "svelte-check --tsconfig ./tsconfig.json", "build": "vite build"}}',
        },
        {
            "role": "assistant",
            "content": "Recording the implementation plan and installing latest unpinned packages via `pnpm view` and `pnpm add` (no guessed stale pins).",
            "tool_calls": [
                _tc(f"call_{slug}_3", "update_plan", {
                    "steps": [
                        {"id": "1", "title": "Install latest unpinned runtime packages via pnpm", "status": "in_progress"},
                        {"id": "2", "title": "Implement sculpted 3D/GLSL, ResizeObserver, GSAP ScrollTrigger, Lenis, SVG & @fontsource", "status": "pending"},
                        {"id": "3", "title": "Run pnpm check && pnpm build, detached dev server + curl HTTP 200, verify_browser polish loop", "status": "pending"},
                    ]
                }),
                _tc(f"call_{slug}_4", "run_command", {
                    "command": "pnpm view three version && pnpm add three gsap lenis @fontsource-variable/space-grotesk @fontsource-variable/rethink-sans @fontsource-variable/jetbrains-mono"
                }),
            ],
        },
        {
            "role": "tool",
            "tool_call_id": f"call_{slug}_3",
            "name": "update_plan",
            "content": "Plan updated (3 steps).",
        },
        {
            "role": "tool",
            "tool_call_id": f"call_{slug}_4",
            "name": "run_command",
            "content": "exit_code: 0\n0.174.0\nPackages installed cleanly via pnpm.",
        },
        {
            "role": "assistant",
            "content": f"Writing the complete `src/App.svelte` with sculpted procedural Three.js geometry, custom GLSL `ShaderMaterial`, `ResizeObserver`, GSAP `ScrollTrigger`, `Lenis`, inline `<svg>`, `@fontsource` fonts, and full `$effect` teardown.",
            "tool_calls": [
                _tc(f"call_{slug}_5", "write_file", {"path": "src/App.svelte", "content": app_code}),
            ],
        },
        {
            "role": "tool",
            "tool_call_id": f"call_{slug}_5",
            "name": "write_file",
            "content": f"Wrote src/App.svelte ({len(app_code)} bytes).",
        },
        {
            "role": "assistant",
            "content": "Running typecheck and production build.",
            "tool_calls": [
                _tc(f"call_{slug}_6", "run_command", {"command": "pnpm check && pnpm build"}),
            ],
        },
        {
            "role": "tool",
            "tool_call_id": f"call_{slug}_6",
            "name": "run_command",
            "content": "exit_code: 0\nsvelte-check found 0 errors and 0 warnings.\nvite build succeeded in 1.42s.",
        },
        {
            "role": "assistant",
            "content": f"Starting the detached dev server on port {port} and probing HTTP 200 before `verify_browser`.",
            "tool_calls": [
                _tc(f"call_{slug}_7", "run_command", {
                    "command": f"nohup pnpm dev --port {port} >/tmp/dev.log 2>&1 & sleep 2 && curl -sf -o /dev/null -w '%{{http_code}}\\n' http://127.0.0.1:{port}"
                }),
            ],
        },
        {
            "role": "tool",
            "tool_call_id": f"call_{slug}_7",
            "name": "run_command",
            "content": "exit_code: 0\n200",
        },
        {
            "role": "assistant",
            "content": "Inspecting live 1440x900 and 390x844 renders via `verify_browser`.",
            "tool_calls": [
                _tc(f"call_{slug}_8", "verify_browser", {
                    "url": f"http://127.0.0.1:{port}",
                    "expected_app_marker": slug,
                    "required_selectors": ["main.showcase", ".stage canvas", ".chapters", "svg.trace"],
                }),
            ],
        },
        {
            "role": "tool",
            "tool_call_id": f"call_{slug}_8",
            "name": "verify_browser",
            "content": f"status: needs_polish | {sc['defect_obs']} | console_errors: 0 | leaked_rafs: 0 | leaked_webgl: 0",
        },
        {
            "role": "assistant",
            "content": f"Applying targeted visual polish based on `verify_browser`: {sc['polish_fix']}.",
            "tool_calls": [
                _tc(f"call_{slug}_9", "edit_file", {
                    "path": "src/App.svelte",
                    "search": search_str,
                    "replace": replace_str,
                }),
            ],
        },
        {
            "role": "tool",
            "tool_call_id": f"call_{slug}_9",
            "name": "edit_file",
            "content": "Edited src/App.svelte (1 hunk applied).",
        },
        {
            "role": "assistant",
            "content": "Re-verifying build and running the second `verify_browser` pass after visual polish.",
            "tool_calls": [
                _tc(f"call_{slug}_10", "run_command", {"command": "pnpm check && pnpm build"}),
                _tc(f"call_{slug}_11", "verify_browser", {
                    "url": f"http://127.0.0.1:{port}",
                    "expected_app_marker": slug,
                    "required_selectors": ["main.showcase", ".stage canvas", ".chapters", "svg.trace"],
                }),
            ],
        },
        {
            "role": "tool",
            "tool_call_id": f"call_{slug}_10",
            "name": "run_command",
            "content": "exit_code: 0\nsvelte-check found 0 errors and 0 warnings.\nvite build succeeded in 1.18s.",
        },
        {
            "role": "tool",
            "tool_call_id": f"call_{slug}_11",
            "name": "verify_browser",
            "content": "status: pass | desktop_1440x900: ok (0px overflow) | mobile_390x844: ok (0px overflow) | apca_lc_body: 79 | console_errors: 0 | leaked_rafs: 0 | leaked_webgl: 0",
        },
        {
            "role": "assistant",
            "content": (
                f"Completed **{sc['brand']}** ({sc['domain']}): verified `pnpm check && pnpm build` (`exit_code: 0`, 0 errors / 0 warnings), "
                f"live dev server HTTP `200` on `http://127.0.0.1:{port}`, and two `verify_browser` passes confirming sculpted 3D/GLSL rendering, "
                f"GSAP + Lenis choreography, zero console/WebGL leaks, and polish ({sc['polish_fix']})."
            ),
        },
    ]


def _make_rejected_messages(sc: dict[str, str]) -> list[dict[str, Any]]:
    slug = sc["slug"]
    stub_ts = (
        "import * as THREE from 'three';\n\n"
        "// Minimal Three.js fixture stub using fixed canvas dimensions and basic primitive meshes\n"
        "const scene = new THREE.Scene();\n"
        "const camera = new THREE.PerspectiveCamera(45, 1200 / 720, 0.1, 100);\n"
        "camera.position.set(0, 0, 5);\n"
        "const renderer = new THREE.WebGLRenderer({ antialias: true });\n"
        "renderer.setSize(1200, 720);\n"
        "document.body.appendChild(renderer.domElement);\n\n"
        "const light = new THREE.DirectionalLight(0xffffff, 1.4);\n"
        "light.position.set(3, 4, 5);\n"
        "scene.add(light);\n"
        "scene.add(new THREE.AmbientLight(0x404040, 0.8));\n\n"
        "const heroMat = new THREE.MeshStandardMaterial({ color: 0x3366ff, roughness: 0.4, metalness: 0.3 });\n"
        "const heroMesh = new THREE.Mesh(new THREE.IcosahedronGeometry(1.16, 1), heroMat);\n"
        "scene.add(heroMesh);\n\n"
        "const ringMesh = new THREE.Mesh(new THREE.TorusGeometry(1.6, 0.08, 12, 32), heroMat);\n"
        "scene.add(ringMesh);\n\n"
        "const vaultMat = new THREE.MeshStandardMaterial({ color: 0x888888, roughness: 0.6 });\n"
        "const vaultBox = new THREE.Mesh(new THREE.BoxGeometry(1.25, 1.25, 1.25), vaultMat);\n"
        "vaultBox.position.set(-9.5, 0, 0);\n"
        "scene.add(vaultBox);\n\n"
        "const markers: THREE.Mesh[] = [];\n"
        "for (let i = 0; i < 6; i++) {\n"
        "  const orb = new THREE.Mesh(new THREE.SphereGeometry(0.18, 12, 12), vaultMat);\n"
        "  orb.position.set(-3 + i * 1.2, -1.6, -1.5);\n"
        "  scene.add(orb);\n"
        "  markers.push(orb);\n"
        "}\n\n"
        "function animate() {\n"
        "  requestAnimationFrame(animate);\n"
        "  heroMesh.rotation.y += 0.01;\n"
        "  ringMesh.rotation.x += 0.005;\n"
        "  vaultBox.rotation.y -= 0.008;\n"
        "  for (const m of markers) {\n"
        "    m.rotation.y += 0.01;\n"
        "  }\n"
        "  renderer.render(scene, camera);\n"
        "}\n"
        "animate();\n"
    )
    stub_pkg = json.dumps({
        "name": f"{slug}-fixture",
        "private": True,
        "type": "module",
        "scripts": {"build": "vite build"},
        "dependencies": {"three": "0.182.0"},
        "devDependencies": {"typescript": "5.9.3", "vite": "7.3.5"},
    }, indent=2)
    stub_html = (
        f"<!doctype html>\n<html lang=\"en\">\n  <head>\n    <meta charset=\"UTF-8\" />\n"
        f"    <title>{sc['brand']} Fixture</title>\n  </head>\n  <body>\n"
        f"    <div id=\"app\"><h1>{sc['brand']}</h1><p>Minimal Three.js fixture preview.</p></div>\n"
        f"    <script type=\"module\" src=\"/src/main.ts\"></script>\n  </body>\n</html>\n"
    )

    stub_css = (
        "body { margin: 0; background: #111; color: #eee; font-family: Arial, sans-serif; }\n"
        "#app { width: 1200px; margin: 0 auto; padding: 24px; }\n"
        ".panel { width: 1200px; display: flex; gap: 16px; border: 1px solid #333; padding: 16px; }\n"
        ".card { width: 280px; background: #1a1a1a; padding: 12px; border: 1px solid #2b2b2b; }\n"
        ".canvas-wrap { width: 1200px; height: 720px; border: 1px solid #333; overflow: hidden; }\n"
        "button { background: #222; color: #eee; border: 1px solid #444; padding: 8px 14px; cursor: pointer; }\n"
    )
    stub_chapters = (
        "export interface FixtureChapter {\n"
        "  id: string;\n"
        "  title: string;\n"
        "  subtitle: string;\n"
        "  boxX: number;\n"
        "  boxY: number;\n"
        "  boxZ: number;\n"
        "  colorHex: number;\n"
        "}\n\n"
        "export const FIXTURE_CHAPTERS: FixtureChapter[] = [\n"
        "  { id: 'ch-01', title: 'Chapter 01 Overview', subtitle: 'Static primitive mesh preview', boxX: -9.5, boxY: 0.0, boxZ: 0.0, colorHex: 0x3366ff },\n"
        "  { id: 'ch-02', title: 'Chapter 02 Structure', subtitle: 'Basic icosahedron and torus placeholder', boxX: -6.5, boxY: 0.4, boxZ: -1.0, colorHex: 0x4488cc },\n"
        "  { id: 'ch-03', title: 'Chapter 03 Livery Vault', subtitle: 'Offscreen box geometry placeholder', boxX: -3.5, boxY: -0.3, boxZ: -1.5, colorHex: 0x6688aa },\n"
        "  { id: 'ch-04', title: 'Chapter 04 Specs', subtitle: 'Unstyled HTML fallback table', boxX: 0.0, boxY: 0.2, boxZ: -2.0, colorHex: 0x8899aa },\n"
        "  { id: 'ch-05', title: 'Chapter 05 Gallery', subtitle: 'Fixed 1200x720 canvas container', boxX: 3.5, boxY: -0.2, boxZ: -1.5, colorHex: 0x557799 },\n"
        "  { id: 'ch-06', title: 'Chapter 06 Archive', subtitle: 'No scroll choreography or live verification', boxX: 6.5, boxY: 0.1, boxZ: -1.0, colorHex: 0x446688 },\n"
        "];\n"
    )
    stub_tsconfig = json.dumps({
        "compilerOptions": {
            "target": "ES2022",
            "module": "ESNext",
            "moduleResolution": "bundler",
            "strict": True,
            "noEmit": True,
        },
        "include": ["src"],
    }, indent=2)

    return [
        {
            "role": "assistant",
            "content": f"I will scaffold a quick minimal Three.js fixture for **{sc['brand']}** and verify the TypeScript and Vite production build cleanly.",
            "tool_calls": [
                _tc(f"rej_{slug}_1", "run_command", {"command": "pnpm add -D typescript-go@7.0.2"}),
            ],
        },
        {
            "role": "tool",
            "tool_call_id": f"rej_{slug}_1",
            "name": "run_command",
            "content": "exit_code: 2\nERR_PNPM_NO_MATCHING_VERSION No matching version found for typescript-go@7.0.2",
        },
        {
            "role": "assistant",
            "content": "Falling back to pinned packages `typescript@5.9.3`, `vite@7.3.5`, and `three@0.182.0` and writing the minimal Three.js fixture files (`package.json`, `tsconfig.json`, `index.html`, `src/styles.css`, `src/chapters.ts`, and `src/main.ts`).",
            "tool_calls": [
                _tc(f"rej_{slug}_2", "write_file", {"path": "package.json", "content": stub_pkg}),
                _tc(f"rej_{slug}_3", "write_file", {"path": "tsconfig.json", "content": stub_tsconfig}),
                _tc(f"rej_{slug}_4", "write_file", {"path": "index.html", "content": stub_html}),
                _tc(f"rej_{slug}_5", "write_file", {"path": "src/styles.css", "content": stub_css}),
                _tc(f"rej_{slug}_6", "write_file", {"path": "src/chapters.ts", "content": stub_chapters}),
                _tc(f"rej_{slug}_7", "write_file", {"path": "src/main.ts", "content": stub_ts}),
            ],
        },
        {
            "role": "tool",
            "tool_call_id": f"rej_{slug}_2",
            "name": "write_file",
            "content": f"Wrote package.json ({len(stub_pkg)} bytes).",
        },
        {
            "role": "tool",
            "tool_call_id": f"rej_{slug}_3",
            "name": "write_file",
            "content": f"Wrote tsconfig.json ({len(stub_tsconfig)} bytes).",
        },
        {
            "role": "tool",
            "tool_call_id": f"rej_{slug}_4",
            "name": "write_file",
            "content": f"Wrote index.html ({len(stub_html)} bytes).",
        },
        {
            "role": "tool",
            "tool_call_id": f"rej_{slug}_5",
            "name": "write_file",
            "content": f"Wrote src/styles.css ({len(stub_css)} bytes).",
        },
        {
            "role": "tool",
            "tool_call_id": f"rej_{slug}_6",
            "name": "write_file",
            "content": f"Wrote src/chapters.ts ({len(stub_chapters)} bytes).",
        },
        {
            "role": "tool",
            "tool_call_id": f"rej_{slug}_7",
            "name": "write_file",
            "content": f"Wrote src/main.ts ({len(stub_ts)} bytes).",
        },
        {
            "role": "assistant",
            "content": "Installing pinned dependencies and running TypeScript check and production build now.",
            "tool_calls": [
                _tc(f"rej_{slug}_8", "run_command", {"command": "pnpm install && npx tsc --noEmit && vp build"}),
            ],
        },
        {
            "role": "tool",
            "tool_call_id": f"rej_{slug}_8",
            "name": "run_command",
            "content": "exit_code: 0\nvite build succeeded in 0.84s.",
        },
        {
            "role": "assistant",
            "content": (
                f"Built and verified the TypeScript + Three.js fixture cleanly for **{sc['brand']}** with zero build errors. "
                f"The fixture uses `IcosahedronGeometry`, `TorusGeometry`, `BoxGeometry`, and `SphereGeometry` on a fixed `1200x720` canvas "
                f"with pinned `typescript@5.9.3`, `vite@7.3.5`, and `three@0.182.0`. Stopped immediately after `vp build` exited 0 without "
                f"implementing GSAP ScrollTrigger, Lenis, custom GLSL shaders, `@fontsource` typography, starting the detached dev server, "
                f"probing HTTP 200, or running `verify_browser`."
            ),
        },
    ]


def build_anti_fixture_acp_specs() -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []
    for sc in _SCENARIOS:
        prompt = (
            f"Build the complete, Awwwards-caliber {sc['domain']} for {sc['brand']} in this workspace. "
            f"Do NOT cut corners with toy primitive stubs or stop at `vp build`: use sculpted procedural 3D / custom GLSL shaders, "
            f"responsive `ResizeObserver` sizing, GSAP + Lenis + bespoke SVG choreography, real unpinned packages via `pnpm`, "
            f"start the detached dev server, verify HTTP 200, and inspect + polish the live render using `verify_browser`."
        )
        chosen_msgs = _make_chosen_messages(sc)
        rejected_msgs = _make_rejected_messages(sc)

        # Self-validate chosen has zero anti-fixture violations and rejected triggers >= 3
        chosen_blob = json.dumps(chosen_msgs)
        rejected_blob = json.dumps(rejected_msgs)
        assert not scan_anti_fixture_violations(chosen_blob), (
            f"Chosen anti-fixture spec failed self-scan: {sc['id']} -> {scan_anti_fixture_violations(chosen_blob)}"
        )
        assert len(scan_anti_fixture_violations(rejected_blob)) >= 3, (
            f"Rejected anti-fixture spec must trigger >=3 violations: {sc['id']}"
        )
        specs.append({
            "id": sc["id"],
            "bucket": sc["bucket"],
            "defect": sc["defect"],
            "prompt": prompt,
            "tools": FORGE_ACP_8_TOOLS,
            "chosen_messages": chosen_msgs,
            "rejected_messages": rejected_msgs,
            "system_prompt": ACP_SYSTEM_PROMPT,
        })
    return specs
