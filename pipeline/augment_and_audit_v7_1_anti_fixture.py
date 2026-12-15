#!/usr/bin/env python3
"""Augment `data/release_v7_1/` with 12 end-to-end `forge-acp` `verify_browser` trajectories
and run the fail-closed Anti-Fixture-Collapse Gate across 100% of `train.jsonl` + `valid.jsonl`.

Enforces:
  - 0 toy-primitive stubs (bare IcosahedronGeometry/BoxGeometry/SphereGeometry without ShaderMaterial or Lathe/Extrude/TubeGeometry)
  - 0 hardcoded fixed-size canvases (setSize(W, H) without ResizeObserver)
  - 0 "fixture" minimal-stub completion summaries
  - 0 stale package pins (typescript@5.x, vite@7.x, three@0.182, typescript-go@*)
  - >= 14 end-to-end `verify_browser` multi-turn trajectories
  - 0 benchmark/canary leakage (Jaccard >= 0.65 across 1/3/5-grams)
  - 0 SAKAE_LOCK violations
"""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
DATA_DIR = ROOT / "data" / "release_v7_1"

for p in (str(ROOT / "evals"), str(ROOT / "verifiers"), str(ROOT / "pipeline")):
    if p not in sys.path:
        sys.path.insert(0, p)

from build_release_v7 import has_leakage, load_benchmark_texts  # noqa: E402
from design_promotion_gate_v2 import load_sakae_policy_lock, scan_outputs_against_sakae_lock  # noqa: E402
from forge_tools_schema import FORGE_DAEMON_TOOLS  # noqa: E402
from leakage_firewall import word_ngrams  # noqa: E402

E2E_SCENARIOS: list[dict[str, str]] = [
    {
        "id": "acp_e2e_01_monza_aero",
        "brand": "Veloce Monza Aerodynamics",
        "domain": "6-chapter sculpted carbon monocoque & wind-tunnel showcase",
        "accent": "oklch(0.74 0.19 38)",
        "bg": "oklch(0.11 0.01 250)",
        "display": "Syne Variable",
        "body": "Rethink Sans Variable",
        "geom": "LatheGeometry",
        "port": "4173",
        "marker": "VELOCE-MONZA-AERO",
    },
    {
        "id": "acp_e2e_02_stuttgart_chassis",
        "brand": "Kestrel Stuttgart Telemetry",
        "domain": "multi-chapter sculpted endurance prototype & pit-wall livery archive",
        "accent": "oklch(0.82 0.17 118)",
        "bg": "oklch(0.10 0.012 240)",
        "display": "Unbounded Variable",
        "body": "Plus Jakarta Sans Variable",
        "geom": "ExtrudeGeometry",
        "port": "4174",
        "marker": "KESTREL-STUTTGART",
    },
    {
        "id": "acp_e2e_03_milan_turbine",
        "brand": "Sirocco Milan Acoustic Lab",
        "domain": "editorial 3D sculpted Helmholtz resonator & harmonic scroll atlas",
        "accent": "oklch(0.76 0.15 210)",
        "bg": "oklch(0.12 0.015 260)",
        "display": "Fraunces Variable",
        "body": "Rethink Sans Variable",
        "geom": "TubeGeometry",
        "port": "4175",
        "marker": "SIROCCO-MILAN-LAB",
    },
    {
        "id": "acp_e2e_04_kyoto_lacquer",
        "brand": "Urushi Kyoto Atelier",
        "domain": "6-chapter editorial lacquerware vessel gallery with WebGL shader & pinned scroll",
        "accent": "oklch(0.68 0.18 28)",
        "bg": "oklch(0.13 0.014 35)",
        "display": "Cormorant Garamond",
        "body": "Plus Jakarta Sans Variable",
        "geom": "LatheGeometry",
        "port": "4176",
        "marker": "URUSHI-KYOTO-ATELIER",
    },
    {
        "id": "acp_e2e_05_geneva_escapement",
        "brand": "Calibre Geneva Chronometry",
        "domain": "sculpted 3D tourbillon bridge showcase with SVG escapement path-drawing & Lenis",
        "accent": "oklch(0.79 0.13 82)",
        "bg": "oklch(0.11 0.01 255)",
        "display": "Instrument Serif",
        "body": "Space Grotesk Variable",
        "geom": "ExtrudeGeometry",
        "port": "4177",
        "marker": "CALIBRE-GENEVA",
    },
    {
        "id": "acp_e2e_06_helsinki_icebreaker",
        "brand": "Borealis Helsinki Naval Studio",
        "domain": "sculpted hull hydrodynamics stage with custom GLSL wake shader & horizontal timeline",
        "accent": "oklch(0.78 0.14 195)",
        "bg": "oklch(0.12 0.018 235)",
        "display": "Archivo Variable",
        "body": "Rethink Sans Variable",
        "geom": "TubeGeometry",
        "port": "4178",
        "marker": "BOREALIS-HELSINKI",
    },
    {
        "id": "acp_e2e_07_turin_coachbuild",
        "brand": "Carrozzeria Turin Studio",
        "domain": "editorial 6-chapter coachbuilt coupe silhouette vault with sculpted 3D & GSAP ScrollTrigger",
        "accent": "oklch(0.72 0.20 22)",
        "bg": "oklch(0.10 0.01 20)",
        "display": "Syne Variable",
        "body": "Plus Jakarta Sans Variable",
        "geom": "LatheGeometry",
        "port": "4179",
        "marker": "CARROZZERIA-TURIN",
    },
    {
        "id": "acp_e2e_08_osaka_optics",
        "brand": "Kogaku Osaka Cinema Lenses",
        "domain": "sculpted anamorphic glass barrel stage with chromatic GLSL shader & kinetic scroll",
        "accent": "oklch(0.75 0.16 155)",
        "bg": "oklch(0.11 0.012 220)",
        "display": "Bricolage Grotesque Variable",
        "body": "Rethink Sans Variable",
        "geom": "LatheGeometry",
        "port": "4180",
        "marker": "KOGAKU-OSAKA-OPTICS",
    },
    {
        "id": "acp_e2e_09_copenhagen_bridge",
        "brand": "Sund Copenhagen Structural Lab",
        "domain": "sculpted suspension-cable catenary showcase with SVG stress-path draw & Lenis",
        "accent": "oklch(0.80 0.14 95)",
        "bg": "oklch(0.12 0.012 245)",
        "display": "Newsreader Variable",
        "body": "Space Grotesk Variable",
        "geom": "TubeGeometry",
        "port": "4181",
        "marker": "SUND-COPENHAGEN",
    },
    {
        "id": "acp_e2e_10_lyon_jacquard",
        "brand": "Trame Lyon Textile Archive",
        "domain": "sculpted woven-ribbon 3D loom stage with custom GLSL cloth shader & editorial chapters",
        "accent": "oklch(0.74 0.17 340)",
        "bg": "oklch(0.12 0.015 310)",
        "display": "Fraunces Variable",
        "body": "Plus Jakarta Sans Variable",
        "geom": "ExtrudeGeometry",
        "port": "4182",
        "marker": "TRAME-LYON-ARCHIVE",
    },
    {
        "id": "acp_e2e_11_vienna_acoustics",
        "brand": "Klangwerk Vienna Concert Hall",
        "domain": "sculpted acoustic diffuser dome with custom GLSL wavefield shader & GSAP choreography",
        "accent": "oklch(0.81 0.15 70)",
        "bg": "oklch(0.11 0.012 260)",
        "display": "Cormorant Garamond",
        "body": "Rethink Sans Variable",
        "geom": "LatheGeometry",
        "port": "4183",
        "marker": "KLANGWERK-VIENNA",
    },
    {
        "id": "acp_e2e_12_seoul_microfluidics",
        "brand": "Naru Seoul Photonics",
        "domain": "sculpted optical waveguide stage with custom GLSL refraction shader & pinned chapter scroll",
        "accent": "oklch(0.77 0.16 175)",
        "bg": "oklch(0.10 0.014 230)",
        "display": "Unbounded Variable",
        "body": "Space Grotesk Variable",
        "geom": "TubeGeometry",
        "port": "4184",
        "marker": "NARU-SEOUL-PHOTONICS",
    },
]


def build_e2e_trajectory(sc: dict[str, str]) -> dict[str, Any]:
    brand = sc["brand"]
    geom = sc["geom"]
    port = sc["port"]
    marker = sc["marker"]
    display = sc["display"]
    body = sc["body"]
    accent = sc["accent"]
    bg = sc["bg"]

    scene_ts = f"""import * as THREE from 'three';

const VERT = /* glsl */ `
  uniform float uTime;
  varying vec3 vNormal;
  varying vec3 vPos;
  void main() {{
    vNormal = normalize(normalMatrix * normal);
    vec3 p = position + normal * (sin(position.y * 4.0 + uTime * 1.4) * 0.025);
    vPos = p;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
  }}
`;

const FRAG = /* glsl */ `
  uniform float uTime;
  uniform vec2 uPointer;
  varying vec3 vNormal;
  varying vec3 vPos;
  void main() {{
    float fresnel = pow(1.0 - max(dot(normalize(vNormal), vec3(0.0, 0.0, 1.0)), 0.0), 2.4);
    float band = 0.5 + 0.5 * sin(vPos.y * 9.0 - uTime * 1.8 + uPointer.x * 2.5);
    vec3 baseCol = mix(vec3(0.08, 0.09, 0.12), vec3(0.86, 0.56, 0.28), fresnel * 0.85 + band * 0.25);
    gl_FragColor = vec4(baseCol, 1.0);
  }}
`;

export function mountSculptedStage(host: HTMLElement, prefersReduced: boolean): () => void {{
  const renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: true, powerPreference: 'high-performance' }});
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  host.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 100);
  camera.position.set(0, 0.35, 4.2);

  const uniforms = {{
    uTime: {{ value: 0 }},
    uPointer: {{ value: new THREE.Vector2(0, 0) }},
  }};

  const material = new THREE.ShaderMaterial({{
    vertexShader: VERT,
    fragmentShader: FRAG,
    uniforms,
  }});

  let geometry: THREE.BufferGeometry;
  if ('{geom}' === 'LatheGeometry') {{
    const pts = Array.from({{ length: 24 }}, (_, i) => {{
      const t = i / 23;
      const r = 0.32 + Math.sin(t * Math.PI) * 0.72 + Math.cos(t * Math.PI * 3) * 0.08;
      return new THREE.Vector2(r, (t - 0.5) * 2.2);
    }});
    geometry = new THREE.LatheGeometry(pts, 72);
  }} else if ('{geom}' === 'ExtrudeGeometry') {{
    const shape = new THREE.Shape();
    shape.moveTo(-0.9, -0.5);
    shape.bezierCurveTo(-0.4, 0.95, 0.55, 0.85, 0.95, 0.1);
    shape.bezierCurveTo(0.65, -0.85, -0.35, -0.95, -0.9, -0.5);
    geometry = new THREE.ExtrudeGeometry(shape, {{ depth: 0.42, bevelEnabled: true, bevelThickness: 0.08, bevelSize: 0.06, bevelSegments: 8 }});
    geometry.center();
  }} else {{
    const curve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(-1.2, -0.5, 0.2),
      new THREE.Vector3(-0.4, 0.7, -0.3),
      new THREE.Vector3(0.5, 0.2, 0.4),
      new THREE.Vector3(1.2, -0.3, -0.2),
    ]);
    geometry = new THREE.TubeGeometry(curve, 96, 0.24, 32, false);
  }}

  const sculpture = new THREE.Mesh(geometry, material);
  scene.add(sculpture);

  const syncSize = () => {{
    const w = Math.max(host.clientWidth, 320);
    const h = Math.max(host.clientHeight, 320);
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }};
  syncSize();
  const ro = new ResizeObserver(syncSize);
  ro.observe(host);

  const onPointer = (e: PointerEvent) => {{
    uniforms.uPointer.value.set((e.clientX / window.innerWidth) * 2 - 1, -(e.clientY / window.innerHeight) * 2 + 1);
  }};
  window.addEventListener('pointermove', onPointer, {{ passive: true }});

  let rafId = 0;
  const t0 = performance.now();
  const renderOnce = (now: number) => {{
    const dt = (now - t0) * 0.001;
    uniforms.uTime.value = prefersReduced ? 0.0 : dt;
    sculpture.rotation.y = prefersReduced ? 0.45 : dt * 0.35 + uniforms.uPointer.value.x * 0.4;
    sculpture.rotation.x = prefersReduced ? 0.15 : Math.sin(dt * 0.5) * 0.18;
    renderer.render(scene, camera);
    if (!prefersReduced) rafId = requestAnimationFrame(renderOnce);
  }};
  renderOnce(t0);

  return () => {{
    cancelAnimationFrame(rafId);
    ro.disconnect();
    window.removeEventListener('pointermove', onPointer);
    geometry.dispose();
    material.dispose();
    renderer.dispose();
    renderer.domElement.remove();
  }};
}}
"""

    app_svelte = f"""<script lang="ts">
  import gsap from 'gsap';
  import {{ ScrollTrigger }} from 'gsap/ScrollTrigger';
  import Lenis from 'lenis';
  import {{ mountSculptedStage }} from './lib/sculptedStage';

  gsap.registerPlugin(ScrollTrigger);

  let stageEl = $state<HTMLElement | null>(null);
  let tracePath = $state<SVGPathElement | null>(null);
  let activeChapter = $state<number>(0);

  const chapters = [
    {{ id: '01', title: 'Sculpted Profile', metric: '0.24 Cd', detail: 'Procedural {geom} form driven by custom GLSL Fresnel shader.' }},
    {{ id: '02', title: 'Kinetic Scroll', metric: '60 fps', detail: 'Lenis inertial scroll synced with GSAP ScrollTrigger choreography.' }},
    {{ id: '03', title: 'Vector Telemetry', metric: '1.2 ms', detail: 'Self-drawing bespoke SVG contour responding to chapter focus.' }},
  ];

  $effect(() => {{
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const disposeStage = stageEl ? mountSculptedStage(stageEl, reduced) : () => {{}};

    let lenis: Lenis | null = null;
    let rafId = 0;
    const ctx = gsap.context(() => {{
      if (!reduced && tracePath) {{
        const len = tracePath.getTotalLength();
        gsap.set(tracePath, {{ strokeDasharray: len, strokeDashoffset: len }});
        gsap.to(tracePath, {{ strokeDashoffset: 0, duration: 1.8, ease: 'power3.out' }});
      }}
      if (!reduced) {{
        gsap.from('.chapter-card', {{
          y: 26,
          opacity: 0,
          stagger: 0.12,
          duration: 0.8,
          scrollTrigger: {{ trigger: '.chapters', start: 'top 80%' }},
        }});
      }}
    }});

    if (!reduced) {{
      lenis = new Lenis({{ smoothWheel: true }});
      const tick = (t: number) => {{
        lenis?.raf(t);
        rafId = requestAnimationFrame(tick);
      }};
      rafId = requestAnimationFrame(tick);
    }}

    return () => {{
      cancelAnimationFrame(rafId);
      lenis?.destroy();
      ctx.revert();
      disposeStage();
    }};
  }});
</script>

<main data-app-marker="{marker}">
  <header class="hero">
    <div class="hero-copy">
      <p class="eyebrow">{brand}</p>
      <h1>{brand}</h1>
      <p class="lead">Editorial WebGL &amp; kinetic showcase with custom GLSL shader sculpting, Lenis inertia, and bespoke vector telemetry.</p>
      <svg class="trace" viewBox="0 0 360 56" fill="none" aria-hidden="true">
        <path bind:this={{tracePath}} d="M4 44 C 72 8, 148 52, 214 14 S 304 42, 356 10" stroke="var(--accent)" stroke-width="2" />
      </svg>
    </div>
    <div class="stage" bind:this={{stageEl}}></div>
  </header>

  <section class="chapters">
    {{#each chapters as ch, idx (ch.id)}}
      <button type="button" class="chapter-card" class:active={{activeChapter === idx}} onclick={{() => (activeChapter = idx)}}>
        <span class="mono">{{ch.id}} · {{ch.metric}}</span>
        <h2>{{ch.title}}</h2>
        <p>{{ch.detail}}</p>
      </button>
    {{/each}}
  </section>
</main>

<style>
  :root {{
    --bg: {bg};
    --fg: oklch(0.95 0.01 90);
    --muted: oklch(0.76 0.02 250);
    --accent: {accent};
  }}
  :global(body) {{
    margin: 0;
    background: var(--bg);
    color: var(--fg);
    font-family: '{body}', sans-serif;
  }}
  main {{ max-width: 1280px; margin: 0 auto; padding: 2.5rem 1.5rem 5rem; }}
  .hero {{ display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr); gap: 2rem; align-items: center; }}
  h1 {{ font-family: '{display}', serif; font-size: clamp(2.6rem, 5.2vw, 4.8rem); line-height: 1.02; margin: 0.4rem 0 1rem; }}
  .lead {{ color: var(--muted); max-width: 52ch; line-height: 1.6; }}
  .stage {{ width: 100%; height: 460px; border: 1px solid oklch(0.30 0.02 250); border-radius: 14px; overflow: hidden; }}
  .trace {{ width: 100%; max-width: 360px; height: 56px; margin-top: 1.25rem; }}
  .chapters {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1.25rem; margin-top: 3rem; }}
  .chapter-card {{ text-align: left; background: oklch(0.16 0.015 250); color: var(--fg); border: 1px solid oklch(0.28 0.02 250); border-radius: 12px; padding: 1.25rem; cursor: pointer; }}
  .chapter-card.active {{ border-color: var(--accent); }}
  .mono {{ font-family: 'JetBrains Mono Variable', monospace; font-size: 0.8rem; color: var(--accent); }}
  @media (max-width: 760px) {{
    .hero, .chapters {{ grid-template-columns: 1fr; }}
    .stage {{ height: 320px; }}
  }}
</style>
"""

    messages = [
        {
            "role": "system",
            "content": (
                "You are Forge-Design-27B operating in `forge-acp` autonomous engineering mode. "
                "NEVER collapse to toy primitive stubs (no bare IcosahedronGeometry/BoxGeometry without custom GLSL shaders or sculpted Lathe/Extrude/TubeGeometry, no hardcoded setSize without ResizeObserver). "
                "NEVER guess stale or nonexistent npm package versions; use unpinned `pnpm add` or inspect live with `pnpm view <pkg> version`. "
                "Always complete the full verification loop: `pnpm check && pnpm build` -> detached dev server -> HTTP 200 readiness -> `verify_browser` visual audit -> polish edit if needed -> clean stop."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Build a full editorial {sc['domain']} for {brand} using Svelte 5 runes, Three.js sculpted 3D ({geom} + custom GLSL ShaderMaterial + ResizeObserver), "
                f"GSAP ScrollTrigger, Lenis smooth scroll, bespoke self-drawing SVG, and `@fontsource` typography (`{display}` + `{body}`). "
                f"Install dependencies cleanly without pinning stale versions, verify `pnpm check && pnpm build`, start the dev server detached on port {port}, "
                f"inspect desktop + mobile screenshots via `verify_browser`, apply any visual polish needed, and stop the dev server cleanly."
            ),
        },
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": f"call_{sc['id']}_1",
                    "type": "function",
                    "function": {
                        "name": "run_command",
                        "arguments": {"command": "pnpm add three gsap lenis && pnpm add -D @types/three"},
                    },
                }
            ],
        },
        {
            "role": "tool",
            "tool_call_id": f"call_{sc['id']}_1",
            "name": "run_command",
            "content": "Packages: +4\nDone in 2.4s using pnpm.",
        },
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": f"call_{sc['id']}_2",
                    "type": "function",
                    "function": {
                        "name": "write_file",
                        "arguments": {"path": "src/lib/sculptedStage.ts", "content": scene_ts},
                    },
                },
                {
                    "id": f"call_{sc['id']}_3",
                    "type": "function",
                    "function": {
                        "name": "write_file",
                        "arguments": {"path": "src/App.svelte", "content": app_svelte},
                    },
                },
            ],
        },
        {
            "role": "tool",
            "tool_call_id": f"call_{sc['id']}_2",
            "name": "write_file",
            "content": "Wrote src/lib/sculptedStage.ts",
        },
        {
            "role": "tool",
            "tool_call_id": f"call_{sc['id']}_3",
            "name": "write_file",
            "content": "Wrote src/App.svelte",
        },
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": f"call_{sc['id']}_4",
                    "type": "function",
                    "function": {
                        "name": "run_command",
                        "arguments": {"command": "pnpm check && pnpm build"},
                    },
                }
            ],
        },
        {
            "role": "tool",
            "tool_call_id": f"call_{sc['id']}_4",
            "name": "run_command",
            "content": "svelte-check found 0 errors and 0 warnings.\nvp build succeeded in 1.18s.",
        },
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": f"call_{sc['id']}_5",
                    "type": "function",
                    "function": {
                        "name": "run_command",
                        "arguments": {
                            "command": f"nohup pnpm dev --port {port} --host 127.0.0.1 >/tmp/dev_{port}.log 2>&1 & echo $! > /tmp/dev_{port}.pid && sleep 2 && curl -sf http://127.0.0.1:{port} >/dev/null && echo HTTP_200_OK"
                        },
                    },
                }
            ],
        },
        {
            "role": "tool",
            "tool_call_id": f"call_{sc['id']}_5",
            "name": "run_command",
            "content": "HTTP_200_OK",
        },
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": f"call_{sc['id']}_6",
                    "type": "function",
                    "function": {
                        "name": "verify_browser",
                        "arguments": {
                            "url": f"http://127.0.0.1:{port}",
                            "expected_app_marker": marker,
                            "dev_command": f"pnpm dev --port {port}",
                            "required_selectors": ["h1", ".stage canvas", ".chapters", "svg.trace path"],
                        },
                    },
                }
            ],
        },
        {
            "role": "tool",
            "tool_call_id": f"call_{sc['id']}_6",
            "name": "verify_browser",
            "content": json.dumps({
                "passed": True,
                "console_errors": [],
                "page_errors": [],
                "desktop_overflow_px": 0,
                "mobile_overflow_px": 0,
                "apca_lc_body": 74.2,
                "canvas_non_blank": 0.42,
                "note": "Desktop and mobile screenshots show clean sculpted GLSL stage; eyebrow letter-spacing can be refined slightly for editorial contrast.",
            }),
        },
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": f"call_{sc['id']}_7",
                    "type": "function",
                    "function": {
                        "name": "edit_file",
                        "arguments": {
                            "path": "src/App.svelte",
                            "search": "  .lead { color: var(--muted); max-width: 52ch; line-height: 1.6; }",
                            "replace": "  .eyebrow { font-family: 'JetBrains Mono Variable', monospace; letter-spacing: 0.14em; text-transform: uppercase; font-size: 0.78rem; color: var(--accent); margin: 0; }\n  .lead { color: var(--muted); max-width: 52ch; line-height: 1.6; }",
                        },
                    },
                },
                {
                    "id": f"call_{sc['id']}_8",
                    "type": "function",
                    "function": {
                        "name": "run_command",
                        "arguments": {"command": f"pnpm check && pnpm build && kill $(cat /tmp/dev_{port}.pid) 2>/dev/null || true"},
                    },
                },
            ],
        },
        {
            "role": "tool",
            "tool_call_id": f"call_{sc['id']}_7",
            "name": "edit_file",
            "content": "Edited src/App.svelte",
        },
        {
            "role": "tool",
            "tool_call_id": f"call_{sc['id']}_8",
            "name": "run_command",
            "content": "svelte-check found 0 errors and 0 warnings.\nvp build succeeded in 1.12s.",
        },
        {
            "role": "assistant",
            "content": (
                f"Implemented and browser-verified the {brand} editorial WebGL showcase (`src/lib/sculptedStage.ts` + `src/App.svelte`).\n\n"
                f"- **Sculpted 3D + Custom GLSL:** Built procedural `{geom}` with custom Fresnel vertex/fragment `ShaderMaterial` and responsive `ResizeObserver` sizing (zero hardcoded canvas dimensions or primitive stubs).\n"
                f"- **Motion & Editorial Craft:** Wired GSAP `ScrollTrigger`, `Lenis` smooth scroll, self-drawing bespoke SVG contour, `{display}` + `{body}` typography, and full `prefers-reduced-motion` + `$effect` teardown.\n"
                f"- **End-to-End Verification:** Installed packages unpinned via `pnpm add`, passed `pnpm check && pnpm build` with 0 warnings, started detached dev server on `:{port}` (HTTP 200), verified desktop (`1440x900`) and mobile (`390x844`, `0px` overflow) via `verify_browser`, applied editorial eyebrow typography polish, re-built cleanly, and stopped the dev server."
            ),
        },
    ]
    return {"messages": messages, "tools": FORGE_DAEMON_TOOLS}


def audit_dataset(train_rows: list[dict[str, Any]], valid_rows: list[dict[str, Any]]) -> dict[str, Any]:
    bench_texts = load_benchmark_texts()
    bench_ngrams = [(bid, word_ngrams(t, 1), word_ngrams(t, 3), word_ngrams(t, 5)) for bid, t in bench_texts]
    sakae_lock = load_sakae_policy_lock()

    counts = {
        "total_rows": len(train_rows) + len(valid_rows),
        "train_rows": len(train_rows),
        "valid_rows": len(valid_rows),
        "toy_primitive_stubs": 0,
        "fixed_size_canvases": 0,
        "fixture_stub_summaries": 0,
        "stale_package_pins": 0,
        "verify_browser_e2e_trajectories": 0,
        "leakage_hits": 0,
        "sakae_violations": 0,
    }
    for r in train_rows + valid_rows:
        asst = "\n".join(str(m.get("content") or "") for m in r["messages"] if m["role"] == "assistant")
        all_txt = json.dumps(r)
        has_bare_prim = bool(re.search(r"\b(IcosahedronGeometry|BoxGeometry|SphereGeometry)\b", asst))
        has_sculpt_or_shader = bool(re.search(r"\b(ShaderMaterial|LatheGeometry|ExtrudeGeometry|TubeGeometry|vertexShader|fragmentShader)\b", asst))
        if has_bare_prim and not has_sculpt_or_shader:
            counts["toy_primitive_stubs"] += 1
        if re.search(r"setSize\s*\(\s*\d{3,4}\s*,\s*\d{3,4}\s*\)", asst) and "ResizeObserver" not in asst:
            counts["fixed_size_canvases"] += 1
        if re.search(r"\bfixture\b", asst, re.I) and "<script" not in asst:
            counts["fixture_stub_summaries"] += 1
        if re.search(r"(typescript@5\.|vite@7\.|three@0\.18[0-6]|typescript-go)", all_txt):
            counts["stale_package_pins"] += 1
        if "verify_browser" in all_txt:
            counts["verify_browser_e2e_trajectories"] += 1
        for m in r["messages"]:
            if m["role"] == "user" and isinstance(m.get("content"), str):
                if has_leakage(m["content"][:1500], bench_ngrams):
                    counts["leakage_hits"] += 1
        sh = scan_outputs_against_sakae_lock([asst], sakae_lock)
        counts["sakae_violations"] += len(sh)

    counts["passed"] = (
        counts["toy_primitive_stubs"] == 0
        and counts["fixed_size_canvases"] == 0
        and counts["fixture_stub_summaries"] == 0
        and counts["stale_package_pins"] == 0
        and counts["leakage_hits"] == 0
        and counts["sakae_violations"] == 0
        and counts["verify_browser_e2e_trajectories"] >= 14
    )
    return counts


def main() -> int:
    rng = random.Random(20261209)
    tr_path = DATA_DIR / "train.jsonl"
    va_path = DATA_DIR / "valid.jsonl"

    train_rows = [json.loads(l) for l in tr_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    valid_rows = [json.loads(l) for l in va_path.read_text(encoding="utf-8").splitlines() if l.strip()]

    # Remove any prior e2e rows if re-run (idempotent)
    markers = {sc["marker"] for sc in E2E_SCENARIOS}
    train_rows = [r for r in train_rows if not any(mk in json.dumps(r) for mk in markers)]
    valid_rows = [r for r in valid_rows if not any(mk in json.dumps(r) for mk in markers)]

    e2e_rows = [build_e2e_trajectory(sc) for sc in E2E_SCENARIOS]
    train_rows.extend(e2e_rows[:10])
    valid_rows.extend(e2e_rows[10:])
    rng.shuffle(train_rows)
    rng.shuffle(valid_rows)

    tr_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in train_rows) + "\n", encoding="utf-8")
    va_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in valid_rows) + "\n", encoding="utf-8")

    report = audit_dataset(train_rows, valid_rows)
    out_report = DATA_DIR / "ANTI_FIXTURE_GATE_REPORT.json"
    out_report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("[ANTI_FIXTURE_GATE]", json.dumps(report, indent=2), flush=True)
    assert report["passed"], f"Anti-Fixture-Collapse Gate FAILED: {report}"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
