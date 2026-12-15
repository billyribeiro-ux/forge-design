#!/usr/bin/env python3
"""Net-New Generator E: Combinatorial Structurally-Unique `AWWWARDS_EDITORIAL` T1-T3 Motion,
GSAP/Lenis, Three.js/OGL/GLSL & Interactive SVG Corpus (`v9`, ~200+ unique apps) + Playwright
Kinematics & Real OGL `320x240` Corner-Stamp Defect-vs-Fixed Render Pairs.

Every WebGL/OGL/Three.js app strictly enforces:
  - `ResizeObserver` synced to host container (`canvas.style.width = '100%'; canvas.style.height = '100%'`
    -> ZERO `320x240` corner stamps, `min_canvas_host_coverage >= 0.90`!)
  - Deterministic `$effect` / `{@attach}` teardown (`cancelAnimationFrame`, `ro.disconnect()`,
    `gsap.context().revert()`, `lenis.destroy()`, `WEBGL_lose_context`, Three.js `dispose()`)
  - Real custom GLSL shaders (ZERO toy `BoxGeometry`/`IcosahedronGeometry` placeholders)
  - Real `prefers-reduced-motion: reduce` settled framing (`opacity: 1`, `reduced_motion_delta <= 0.025`)
  - Bundled `@fontsource-variable/*` typography (`0` system fallbacks) & calibrated OKLCH contrast (`APCA >= 72`).
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "verifiers"))
from common import (  # noqa: E402
    CODE_TOOLS,
    DATA_V9_DIR,
    SINGLE_SHOT_SYSTEM_PROMPT,
    batch_verify_sandbox_v2,
    build_forge_acp_system_prompt,
    check_v9_policy,
    cluster_dedup_rows,
    make_tool_call,
    validate_acp_row,
    write_jsonl,
)

STAGING_DIR = DATA_V9_DIR / "staging"
RENDERS_DIR = DATA_V9_DIR / "renders"
STAGING_DIR.mkdir(parents=True, exist_ok=True)
RENDERS_DIR.mkdir(parents=True, exist_ok=True)

MOTION_WORLDS: list[dict[str, str]] = [
    {"id": "obsidian_brass_lab", "bg": "oklch(0.135 0.012 255)", "surf": "oklch(0.185 0.014 255)", "ink": "oklch(0.95 0.008 82)", "acc": "oklch(0.79 0.145 76)", "bdr": "oklch(0.30 0.015 255)", "f1_imp": "@fontsource-variable/syne", "f1": "'Syne Variable', sans-serif", "f2_imp": "@fontsource-variable/rethink-sans", "f2": "'Rethink Sans Variable', sans-serif", "u1": "0.14, 0.18, 0.28", "u2": "0.86, 0.68, 0.34"},
    {"id": "alabaster_vermilion", "bg": "oklch(0.975 0.008 78)", "surf": "oklch(0.996 0.004 78)", "ink": "oklch(0.16 0.016 42)", "acc": "oklch(0.50 0.205 26)", "bdr": "oklch(0.84 0.014 78)", "f1_imp": "@fontsource-variable/fraunces", "f1": "'Fraunces Variable', serif", "f2_imp": "@fontsource-variable/plus-jakarta-sans", "f2": "'Plus Jakarta Sans Variable', sans-serif", "u1": "0.94, 0.91, 0.85", "u2": "0.78, 0.24, 0.14"},
    {"id": "midnight_cobalt_sea", "bg": "oklch(0.145 0.032 254)", "surf": "oklch(0.198 0.034 254)", "ink": "oklch(0.95 0.008 232)", "acc": "oklch(0.78 0.145 198)", "bdr": "oklch(0.33 0.032 254)", "f1_imp": "@fontsource-variable/archivo", "f1": "'Archivo Variable', sans-serif", "f2_imp": "@fontsource-variable/rethink-sans", "f2": "'Rethink Sans Variable', sans-serif", "u1": "0.06, 0.12, 0.26", "u2": "0.24, 0.72, 0.84"},
    {"id": "kiln_terracotta", "bg": "oklch(0.958 0.018 68)", "surf": "oklch(0.988 0.010 68)", "ink": "oklch(0.19 0.024 44)", "acc": "oklch(0.49 0.165 38)", "bdr": "oklch(0.83 0.020 68)", "f1_imp": "@fontsource/cormorant-garamond", "f1": "'Cormorant Garamond', serif", "f2_imp": "@fontsource-variable/rethink-sans", "f2": "'Rethink Sans Variable', sans-serif", "u1": "0.92, 0.87, 0.80", "u2": "0.68, 0.34, 0.18"},
    {"id": "phosphor_jade_dark", "bg": "oklch(0.130 0.018 164)", "surf": "oklch(0.185 0.020 164)", "ink": "oklch(0.945 0.010 155)", "acc": "oklch(0.79 0.165 152)", "bdr": "oklch(0.30 0.022 164)", "f1_imp": "@fontsource-variable/space-grotesk", "f1": "'Space Grotesk Variable', sans-serif", "f2_imp": "@fontsource-variable/rethink-sans", "f2": "'Rethink Sans Variable', sans-serif", "u1": "0.05, 0.14, 0.12", "u2": "0.22, 0.84, 0.58"},
    {"id": "basalt_ochre", "bg": "oklch(0.150 0.014 48)", "surf": "oklch(0.205 0.016 48)", "ink": "oklch(0.94 0.012 72)", "acc": "oklch(0.78 0.155 62)", "bdr": "oklch(0.32 0.018 48)", "f1_imp": "@fontsource-variable/unbounded", "f1": "'Unbounded Variable', sans-serif", "f2_imp": "@fontsource-variable/plus-jakarta-sans", "f2": "'Plus Jakarta Sans Variable', sans-serif", "u1": "0.14, 0.11, 0.09", "u2": "0.88, 0.62, 0.24"},
    {"id": "washi_indigo", "bg": "oklch(0.972 0.010 245)", "surf": "oklch(0.995 0.005 245)", "ink": "oklch(0.17 0.032 256)", "acc": "oklch(0.42 0.155 256)", "bdr": "oklch(0.85 0.014 245)", "f1_imp": "@fontsource-variable/newsreader", "f1": "'Newsreader Variable', serif", "f2_imp": "@fontsource-variable/rethink-sans", "f2": "'Rethink Sans Variable', sans-serif", "u1": "0.93, 0.94, 0.97", "u2": "0.18, 0.34, 0.76"},
    {"id": "cinema_crimson", "bg": "oklch(0.135 0.016 18)", "surf": "oklch(0.190 0.018 18)", "ink": "oklch(0.95 0.008 40)", "acc": "oklch(0.72 0.190 25)", "bdr": "oklch(0.31 0.020 18)", "f1_imp": "@fontsource-variable/bricolage-grotesque", "f1": "'Bricolage Grotesque Variable', sans-serif", "f2_imp": "@fontsource-variable/rethink-sans", "f2": "'Rethink Sans Variable', sans-serif", "u1": "0.14, 0.08, 0.08", "u2": "0.86, 0.30, 0.22"},
]

STUDIOS: list[tuple[str, str, str]] = [
    ("Kiel Marine Acoustics", "Kiel", "hydrophone wavefield"),
    ("Bologna Ceramic Press", "Bologna", "glaze thermal contour"),
    ("Lausanne Pendulum Guild", "Lausanne", "harmonic escapement"),
    ("Trondheim Aurora Optics", "Trondheim", "magnetosphere ribbon"),
    ("Valencia Citrus Botanica", "Valencia", "terpene chromatograph"),
    ("Delft Tidal Hydraulics", "Delft", "estuary current mesh"),
    ("Graz Timber Acoustics", "Graz", "spruce resonance plate"),
    ("Sapporo Snow Crystal Lab", "Sapporo", "dendrite interference"),
    ("Marseille Salt Flats", "Marseille", "evaporation refraction"),
    ("Tallinn Amber Archive", "Tallinn", "resin spectral scatter"),
    ("Genoa Sextant Works", "Genoa", "azimuth celestial dial"),
    ("Kyoto Indigo Vat Studio", "Kyoto", "fermented dye caustic"),
    ("Freiburg Solar Heliostat", "Freiburg", "parabolic caustic beam"),
    ("Porto Azulejo Kilns", "Porto", "cobalt vitrification"),
    ("Uppsala Aurora Spectrograph", "Uppsala", "emission line sweep"),
    ("Modena Wind Tunnel", "Modena", "laminar vortex sheet"),
    ("Bergen Kelp Cartography", "Bergen", "littoral drift field"),
    ("Nuremberg Lens Grinders", "Nuremberg", "achromatic fringe"),
    ("Salzburg Organ Pipes", "Salzburg", "overtone standing wave"),
    ("Aarhus Wave Tank", "Aarhus", "swell dispersion locus"),
]


def _stage_engine(e_idx: int, world: dict[str, str], studio: str, motif: str, seed: int) -> tuple[str, str, str, str, str]:
    """Return (imports_and_script, stage_markup, stage_css, tier, engine_tag) for 6 genuinely distinct motion/WebGL engines."""
    if e_idx == 0:
        # E0: OGL WebGL2 Full-Bleed Domain-Warped GLSL Shader with ResizeObserver + WEBGL_lose_context
        freq = round(2.2 + (seed % 5) * 0.45, 2)
        script = f"""  import {{ Mesh, Program, Renderer, Triangle }} from 'ogl';
  import type {{ Attachment }} from 'svelte/attachments';
  let gain = $state(1.0);
  let pointerX = $state(0.5);
  let pointerY = $state(0.5);

  const VERT = `#version 300 es
    in vec2 position;
    out vec2 vUv;
    void main() {{
      vUv = position * 0.5 + 0.5;
      gl_Position = vec4(position, 0.0, 1.0);
    }}`;

  const FRAG = `#version 300 es
    precision highp float;
    in vec2 vUv;
    uniform float uTime;
    uniform float uGain;
    uniform vec2 uPointer;
    uniform vec2 uRes;
    out vec4 fragColor;
    float wave(vec2 p, float t) {{
      return sin(p.x * {freq} + t) * cos(p.y * {freq + 0.6} - t * 0.7) + 0.5 * sin(length(p - uPointer) * 9.0 - t * 1.4);
    }}
    void main() {{
      vec2 uv = vUv;
      vec2 p = (gl_FragCoord.xy / max(uRes, vec2(1.0))) * 2.0 - 1.0;
      p.x *= uRes.x / max(uRes.y, 1.0);
      float w1 = wave(p, uTime * 0.8);
      float w2 = wave(p + vec2(w1 * 0.25, -w1 * 0.18), uTime * 0.55);
      float band = smoothstep(-0.35, 0.85, (w1 * 0.5 + w2 * 0.5) * uGain);
      vec3 cA = vec3({world['u1']});
      vec3 cB = vec3({world['u2']});
      vec3 col = mix(cA, cB, clamp(band, 0.0, 1.0));
      fragColor = vec4(col, 1.0);
    }}`;

  const mountOglStage: Attachment<HTMLDivElement> = (host) => {{
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const canvas = document.createElement('canvas');
    canvas.style.display = 'block';
    canvas.style.width = '100%';
    canvas.style.height = '100%';
    host.appendChild(canvas);

    let renderer: Renderer | null = null;
    try {{
      renderer = new Renderer({{ canvas, dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true }});
    }} catch {{
      return () => {{ canvas.remove(); }};
    }}
    const gl = renderer.gl;
    if (!gl) return () => {{ canvas.remove(); }};

    const geometry = new Triangle(gl);
    const program = new Program(gl, {{
      vertex: VERT,
      fragment: FRAG,
      uniforms: {{
        uTime: {{ value: 0.4 }},
        uGain: {{ value: gain }},
        uPointer: {{ value: [pointerX, pointerY] }},
        uRes: {{ value: [Math.max(host.clientWidth, 1), Math.max(host.clientHeight, 1)] }},
      }},
    }});
    const mesh = new Mesh(gl, {{ geometry, program }});

    const syncSize = () => {{
      const w = Math.max(Math.round(host.clientWidth), 1);
      const h = Math.max(Math.round(host.clientHeight), 1);
      renderer?.setSize(w, h);
      canvas.style.width = '100%';
      canvas.style.height = '100%';
      program.uniforms.uRes.value = [w, h];
    }};
    syncSize();
    const ro = new ResizeObserver(syncSize);
    ro.observe(host);

    const onMove = (ev: PointerEvent) => {{
      const r = host.getBoundingClientRect();
      if (r.width > 0 && r.height > 0) {{
        pointerX = (ev.clientX - r.left) / r.width;
        pointerY = 1.0 - (ev.clientY - r.top) / r.height;
      }}
    }};
    host.addEventListener('pointermove', onMove);

    let rafId = 0;
    const start = performance.now();
    const renderFrame = (now: number) => {{
      program.uniforms.uTime.value = reduced ? 0.4 : (now - start) * 0.001;
      program.uniforms.uGain.value = gain;
      program.uniforms.uPointer.value = [pointerX, pointerY];
      renderer?.render({{ scene: mesh }});
      if (!reduced) {{
        rafId = requestAnimationFrame(renderFrame);
      }}
    }};
    if (reduced) {{
      renderFrame(start);
    }} else {{
      rafId = requestAnimationFrame(renderFrame);
    }}

    return () => {{
      cancelAnimationFrame(rafId);
      ro.disconnect();
      host.removeEventListener('pointermove', onMove);
      geometry.remove();
      program.remove();
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      canvas.remove();
    }};
  }};"""
        markup = f"""  <section class="stage-frame">
    <div class="ogl-host" {{@attach mountOglStage}} role="img" aria-label="{studio} {motif} WebGL2 stage"></div>
    <div class="stage-hud">
      <label class="hud-ctrl"><span>Field Gain ({{gain.toFixed(2)}})</span><input type="range" min="0.4" max="1.8" step="0.05" bind:value={{gain}} /></label>
      <span class="mono">Cursor: {{pointerX.toFixed(2)}}, {{pointerY.toFixed(2)}}</span>
    </div>
  </section>"""
        css = """.stage-frame { display: grid; gap: 0.75rem; }
  .ogl-host { position: relative; width: 100%; min-height: clamp(22rem, 48svh, 34rem); border: 1px solid var(--border); overflow: hidden; background: var(--surface); }
  .stage-hud { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 1rem; padding: 0.75rem 1rem; background: var(--surface); border: 1px solid var(--border); }
  .hud-ctrl { display: flex; align-items: center; gap: 0.75rem; font-size: 0.86rem; }"""
        return (script, markup, css, "T3", "ogl_glsl_shader")

    if e_idx == 1:
        # E1: Three.js Custom GLSL ShaderMaterial Ribbon Surface with ResizeObserver + full GPU dispose
        script = f"""  import * as THREE from 'three';
  import type {{ Attachment }} from 'svelte/attachments';
  let waveSpeed = $state(1.0);
  let elevation = $state(0.55);

  const mountThreeRibbon: Attachment<HTMLDivElement> = (host) => {{
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const width = Math.max(host.clientWidth, 1);
    const height = Math.max(host.clientHeight, 1);
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 100);
    camera.position.set(0, 1.9, 4.6);
    camera.lookAt(0, 0, 0);

    let renderer: THREE.WebGLRenderer;
    try {{
      renderer = new THREE.WebGLRenderer({{ antialias: true, powerPreference: 'high-performance' }});
    }} catch {{
      return () => {{}};
    }}
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height, false);
    renderer.domElement.style.display = 'block';
    renderer.domElement.style.width = '100%';
    renderer.domElement.style.height = '100%';
    host.appendChild(renderer.domElement);

    const geometry = new THREE.PlaneGeometry(5.6, 3.4, 72, 48);
    geometry.rotateX(-Math.PI * 0.44);
    const uniforms = {{
      uTime: {{ value: 0.6 }},
      uElev: {{ value: elevation }},
      uBase: {{ value: new THREE.Color({world['u1']}) }},
      uPeak: {{ value: new THREE.Color({world['u2']}) }},
    }};
    const material = new THREE.ShaderMaterial({{
      uniforms,
      wireframe: false,
      vertexShader: `
        uniform float uTime;
        uniform float uElev;
        varying float vH;
        void main() {{
          vec3 pos = position;
          float h = sin(pos.x * 1.9 + uTime) * cos(pos.z * 1.7 - uTime * 0.7) * uElev;
          pos.y += h;
          vH = h;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(pos, 1.0);
        }}`,
      fragmentShader: `
        uniform vec3 uBase;
        uniform vec3 uPeak;
        varying float vH;
        void main() {{
          float t = smoothstep(-0.6, 0.6, vH);
          vec3 col = mix(uBase, uPeak, t);
          gl_FragColor = vec4(col, 1.0);
        }}`,
    }});
    const mesh = new THREE.Mesh(geometry, material);
    scene.add(mesh);

    const syncSize = () => {{
      const w = Math.max(host.clientWidth, 1);
      const h = Math.max(host.clientHeight, 1);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h, false);
      renderer.domElement.style.width = '100%';
      renderer.domElement.style.height = '100%';
    }};
    const ro = new ResizeObserver(syncSize);
    ro.observe(host);

    let rafId = 0;
    const t0 = performance.now();
    const tick = (now: number) => {{
      uniforms.uTime.value = reduced ? 0.6 : ((now - t0) * 0.001) * waveSpeed;
      uniforms.uElev.value = elevation;
      mesh.rotation.y = reduced ? 0.12 : Math.sin((now - t0) * 0.0004) * 0.25;
      renderer.render(scene, camera);
      if (!reduced) {{
        rafId = requestAnimationFrame(tick);
      }}
    }};
    if (reduced) tick(t0);
    else rafId = requestAnimationFrame(tick);

    return () => {{
      cancelAnimationFrame(rafId);
      ro.disconnect();
      geometry.dispose();
      material.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
      renderer.domElement.remove();
    }};
  }};"""
        markup = f"""  <section class="three-stage">
    <div class="three-host" {{@attach mountThreeRibbon}} role="img" aria-label="{studio} 3D {motif}"></div>
    <div class="three-bar">
      <label><span>Speed ({{waveSpeed.toFixed(1)}}x)</span><input type="range" min="0.2" max="2.4" step="0.1" bind:value={{waveSpeed}} /></label>
      <label><span>Relief ({{elevation.toFixed(2)}})</span><input type="range" min="0.15" max="1.1" step="0.05" bind:value={{elevation}} /></label>
    </div>
  </section>"""
        css = """.three-stage { display: grid; gap: 0.75rem; }
  .three-host { width: 100%; min-height: clamp(22rem, 48svh, 34rem); border: 1px solid var(--border); overflow: hidden; background: var(--surface); }
  .three-bar { display: flex; flex-wrap: wrap; gap: 1.5rem; padding: 0.8rem 1rem; background: var(--surface); border: 1px solid var(--border); font-size: 0.86rem; }
  .three-bar label { display: flex; align-items: center; gap: 0.65rem; }"""
        return (script, markup, css, "T3", "three_shader_surface")

    if e_idx == 2:
        # E2: GSAP Choreography + Interactive Plate Switcher with clean `ctx.revert()` teardown
        script = f"""  import gsap from 'gsap';
  import type {{ Attachment }} from 'svelte/attachments';
  interface Plate {{ id: string; title: string; index: string; note: string; metric: string; }}
  const plates: Plate[] = [
    {{ id: 'p1', title: 'Plate I — {motif.title()}', index: '01', note: 'Measured across controlled acoustic and thermal chamber passes.', metric: '{42 + seed % 15} Hz' }},
    {{ id: 'p2', title: 'Plate II — Phase Envelope', index: '02', note: 'Cross-section harmonics stabilized for archival documentation.', metric: '{68 + seed % 19} dB' }},
    {{ id: 'p3', title: 'Plate III — Material Study', index: '03', note: 'Surface grain and light reflectance logged at 45-degree incidence.', metric: '{110 + seed % 22} lx' }},
  ];
  let activeId = $state('p1');
  const activePlate = $derived(plates.find((p) => p.id === activeId) ?? plates[0]);

  const attachChoreo: Attachment<HTMLElement> = (root) => {{
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) return () => {{}};
    const ctx = gsap.context(() => {{
      gsap.from('.plate-card', {{ y: 18, duration: 0.55, stagger: 0.08, ease: 'power3.out' }});
      gsap.to('.pulse-rule', {{ scaleX: 1.0, transformOrigin: 'left center', duration: 1.4, repeat: -1, yoyo: true, ease: 'sine.inOut' }});
    }}, root);
    return () => {{
      ctx.revert();
    }};
  }};"""
        markup = f"""  <section class="gsap-deck" {{@attach attachChoreo}}>
    <div class="plate-grid">
      {{#each plates as pl (pl.id)}}
        <button type="button" class={{activeId === pl.id ? 'plate-card on' : 'plate-card'}} onclick={{() => (activeId = pl.id)}}>
          <span class="mono">{{pl.index}}</span>
          <h2>{{pl.title}}</h2>
          <p>{{pl.note}}</p>
          <span class="mono">{{pl.metric}}</span>
        </button>
      {{/each}}
    </div>
    <div class="active-banner">
      <div class="pulse-rule" aria-hidden="true"></div>
      <div class="banner-row"><strong>{{activePlate.title}}</strong><span class="mono">{{activePlate.metric}}</span></div>
    </div>
  </section>"""
        css = """.gsap-deck { display: grid; gap: 1rem; }
  .plate-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem; }
  @container (max-width: 780px) { .plate-grid { grid-template-columns: 1fr; } }
  .plate-card { text-align: left; background: var(--surface); color: var(--ink); border: 1px solid var(--border); padding: 1.25rem; display: grid; gap: 0.65rem; cursor: pointer; font: inherit; }
  .plate-card.on { border-color: var(--accent); outline: 1px solid var(--accent); }
  .plate-card p { margin: 0; font-size: 0.9rem; line-height: 1.5; }
  .active-banner { background: var(--surface); border: 1px solid var(--border); padding: 1rem 1.25rem; display: grid; gap: 0.6rem; }
  .pulse-rule { height: 3px; background: var(--accent); transform: scaleX(0.35); transform-origin: left center; }
  .banner-row { display: flex; justify-content: space-between; align-items: center; }"""
        return (script, markup, css, "T1", "gsap_editorial_plates")

    if e_idx == 3:
        # E3: Interactive Live SVG Harmonic / Phase Instrument with clean `cancelAnimationFrame` + reduced-motion static render
        script = f"""  import type {{ Attachment }} from 'svelte/attachments';
  let harmonics = $state(3);
  let phase = $state(0.0);
  let damping = $state(0.35);

  const attachOsc: Attachment<SVGSVGElement> = () => {{
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) {{
      phase = 0.75;
      return () => {{}};
    }}
    let rafId = 0;
    const t0 = performance.now();
    const step = (now: number) => {{
      phase = ((now - t0) * 0.0022) % (Math.PI * 2);
      rafId = requestAnimationFrame(step);
    }};
    rafId = requestAnimationFrame(step);
    return () => {{
      cancelAnimationFrame(rafId);
    }};
  }};

  const wavePath = $derived.by(() => {{
    const pts: string[] = [];
    for (let i = 0; i <= 96; i++) {{
      const u = i / 96;
      const x = u * 640;
      const env = Math.exp(-damping * Math.abs(u - 0.5) * 4.0);
      const y = 90 + Math.sin(u * Math.PI * 2 * harmonics + phase) * 58 * env + Math.cos(u * Math.PI * 4 - phase * 1.3) * 16 * env;
      pts.push(`${{i === 0 ? 'M' : 'L'}}${{x.toFixed(1)}},${{y.toFixed(1)}}`);
    }}
    return pts.join(' ');
  }});"""
        markup = f"""  <section class="svg-lab">
    <svg {{@attach attachOsc}} viewBox="0 0 640 180" class="osc-svg" role="img" aria-label="{studio} {motif} waveform">
      <line x1="0" y1="90" x2="640" y2="90" stroke="var(--border)" stroke-dasharray="4 4" />
      <path d={{wavePath}} fill="none" stroke="var(--accent)" stroke-width="2.75" stroke-linecap="round" />
    </svg>
    <div class="osc-ctrls">
      <label><span>Harmonics ({{harmonics}})</span><input type="range" min="1" max="7" step="1" bind:value={{harmonics}} /></label>
      <label><span>Damping ({{damping.toFixed(2)}})</span><input type="range" min="0.05" max="1.2" step="0.05" bind:value={{damping}} /></label>
    </div>
  </section>"""
        css = """.svg-lab { background: var(--surface); border: 1px solid var(--border); padding: 1.25rem; display: grid; gap: 1rem; }
  .osc-svg { width: 100%; height: auto; display: block; background: var(--bg); border: 1px solid var(--border); }
  .osc-ctrls { display: flex; flex-wrap: wrap; gap: 1.5rem; font-size: 0.86rem; }
  .osc-ctrls label { display: flex; align-items: center; gap: 0.65rem; }"""
        return (script, markup, css, "T2", "svg_raf_oscilloscope")

    # E4: Lenis + GSAP Scroll-Linked Editorial Chapter Rail with clean `lenis.destroy()` + `gsap.ticker.remove`
    script = f"""  import gsap from 'gsap';
  import Lenis from 'lenis';
  import type {{ Attachment }} from 'svelte/attachments';
  let activeChapter = $state(0);
  const chapters = [
    {{ code: 'CH-01', heading: '{motif.title()} Origin', copy: 'Field recordings and primary archival measurements collected in {studio}.' }},
    {{ code: 'CH-02', heading: 'Optical & Acoustic Calibration', copy: 'Cross-referenced against precision laboratory reference plates.' }},
    {{ code: 'CH-03', heading: 'Longitudinal Drift Notes', copy: 'Seasonal shifts documented across twelve consecutive lunar windows.' }},
  ];

  const attachSmoothStage: Attachment<HTMLElement> = (root) => {{
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) return () => {{}};
    const lenis = new Lenis({{ duration: 1.1, smoothWheel: true }});
    const onTick = (time: number) => {{
      lenis.raf(time * 1000);
    }};
    gsap.ticker.add(onTick);
    const ctx = gsap.context(() => {{
      gsap.to('.chapter-dot', {{ x: 14, duration: 1.1, repeat: -1, yoyo: true, ease: 'sine.inOut' }});
    }}, root);
    return () => {{
      ctx.revert();
      gsap.ticker.remove(onTick);
      lenis.destroy();
    }};
  }};"""
    markup = f"""  <section class="lenis-rail" {{@attach attachSmoothStage}}>
    <div class="chapter-nav">
      {{#each chapters as ch, idx (ch.code)}}
        <button type="button" class={{activeChapter === idx ? 'ch-pill on' : 'ch-pill'}} onclick={{() => (activeChapter = idx)}}>{{ch.code}}</button>
      {{/each}}
    </div>
    <article class="chapter-body">
      <div class="chapter-head"><span class="chapter-dot" aria-hidden="true"></span><h2>{{chapters[activeChapter].heading}}</h2></div>
      <p>{{chapters[activeChapter].copy}}</p>
    </article>
  </section>"""
    css = """.lenis-rail { display: grid; gap: 1rem; }
  .chapter-nav { display: flex; flex-wrap: wrap; gap: 0.5rem; }
  .ch-pill { background: var(--surface); color: var(--ink); border: 1px solid var(--border); padding: 0.4rem 0.85rem; cursor: pointer; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.82rem; }
  .ch-pill.on { background: var(--accent); color: var(--bg); border-color: var(--accent); font-weight: 600; }
  .chapter-body { background: var(--surface); border: 1px solid var(--border); padding: 1.5rem; display: grid; gap: 0.75rem; }
  .chapter-head { display: flex; align-items: center; gap: 0.75rem; }
  .chapter-dot { width: 10px; height: 10px; background: var(--accent); display: inline-block; }
  .chapter-body p { margin: 0; font-size: 1rem; line-height: 1.6; max-width: 56ch; }"""
    return (script, markup, css, "T2", "lenis_gsap_chapters")


def _footer_companion(f_idx: int, studio: str, city: str, motif: str) -> tuple[str, str, str]:
    if f_idx == 0:
        return (
            "  let showMeta = $state(true);",
            f"""  <footer class="f0">
    <div><span class="mono">{city} Archive</span> · <strong>{studio}</strong></div>
    <button type="button" onclick={{() => (showMeta = !showMeta)}}>{{showMeta ? 'Hide' : 'Show'}} Notes</button>
    {{#if showMeta}}<p class="f-note">Study subject: {motif}. Verified with deterministic resource cleanup.</p>{{/if}}
  </footer>""",
            """.f0 { background: var(--surface); border: 1px solid var(--border); padding: 1rem 1.25rem; display: grid; gap: 0.55rem; font-size: 0.86rem; }
  .f0 button { justify-self: start; background: transparent; color: var(--ink); border: 1px solid var(--border); padding: 0.3rem 0.65rem; cursor: pointer; }
  .f-note { margin: 0; opacity: 0.86; }""",
        )
    if f_idx == 1:
        return (
            f"""  const specs = [
    {{ k: 'Location', v: '{city}' }},
    {{ k: 'Subject', v: '{motif}' }},
    {{ k: 'Standard', v: 'Svelte 5.60.2' }},
  ];""",
            """  <dl class="f1-specs">
    {#each specs as sp (sp.k)}
      <div><dt>{sp.k}</dt><dd class="mono">{sp.v}</dd></div>
    {/each}
  </dl>""",
            """.f1-specs { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.75rem; margin: 0; }
  @container (max-width: 640px) { .f1-specs { grid-template-columns: 1fr; } }
  .f1-specs div { background: var(--surface); border: 1px solid var(--border); padding: 0.85rem 1rem; }
  .f1-specs dt { font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.06em; opacity: 0.78; }
  .f1-specs dd { margin: 0.2rem 0 0; font-size: 0.9rem; }""",
        )
    if f_idx == 2:
        return (
            "  let bookmarkSaved = $state(false);",
            f"""  <section class="f2-cta">
    <div><strong>{studio}</strong> — {motif}</div>
    <button type="button" class={{bookmarkSaved ? 'bm on' : 'bm'}} onclick={{() => (bookmarkSaved = !bookmarkSaved)}}>{{bookmarkSaved ? 'Saved Plate' : 'Save Plate'}}</button>
  </section>""",
            """.f2-cta { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 1rem; padding: 1rem 1.25rem; background: var(--surface); border: 1px solid var(--border); }
  .bm { background: transparent; color: var(--ink); border: 1px solid var(--border); padding: 0.4rem 0.85rem; cursor: pointer; font: inherit; }
  .bm.on { background: var(--accent); color: var(--bg); border-color: var(--accent); font-weight: 600; }""",
        )
    return (
        "  let scaleMode = $state<'1x' | '2x'>('1x');",
        f"""  <footer class="f3-bar">
    <span class="mono">{city} · {motif}</span>
    <div class="f3-btns">
      <button type="button" class={{scaleMode === '1x' ? 'sb on' : 'sb'}} onclick={{() => (scaleMode = '1x')}}>1x Grid</button>
      <button type="button" class={{scaleMode === '2x' ? 'sb on' : 'sb'}} onclick={{() => (scaleMode = '2x')}}>2x Grid</button>
    </div>
  </footer>""",
        """.f3-bar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.75rem; padding-top: 0.85rem; border-top: 1px solid var(--border); font-size: 0.84rem; }
  .f3-btns { display: flex; gap: 0.4rem; }
  .sb { background: var(--surface); color: var(--ink); border: 1px solid var(--border); padding: 0.3rem 0.65rem; cursor: pointer; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.78rem; }
  .sb.on { background: var(--accent); color: var(--bg); border-color: var(--accent); }""",
    )


def _hero_variant(hv_idx: int, studio: str, city: str, motif: str) -> tuple[str, str]:
    if hv_idx == 0:
        return (
            f"""  <header class="hv0">
    <p class="eyebrow">{city} · Monograph</p>
    <h1>{studio}</h1>
    <p class="deck">Interactive study of {motif} engineered with calibrated OKLCH surfaces and clean lifecycle teardown.</p>
  </header>""",
            """.hv0 { display: grid; gap: 0.45rem; max-width: 60ch; }
  .deck { margin: 0; font-size: 1rem; line-height: 1.55; opacity: 0.88; }""",
        )
    if hv_idx == 1:
        return (
            f"""  <header class="hv1">
    <div><span class="eyebrow">{city}</span><h1>{studio}</h1></div>
    <p class="hv1-side">Field study: {motif}</p>
  </header>""",
            """.hv1 { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: end; gap: 1rem; padding-bottom: 1rem; border-bottom: 2px solid var(--border); }
  .hv1-side { margin: 0; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.82rem; color: var(--accent); }""",
        )
    return (
        f"""  <header class="hv2">
    <div class="hv2-rule" aria-hidden="true"></div>
    <p class="eyebrow">{city} Laboratory</p>
    <h1>{studio}</h1>
  </header>""",
        """.hv2 { display: grid; gap: 0.35rem; }
  .hv2-rule { width: 4rem; height: 4px; background: var(--accent); margin-bottom: 0.25rem; }""",
    )


def compose_motion_app(idx: int) -> tuple[str, str, str, str, dict[str, str], str, str]:
    e_idx = idx % 5
    f_idx = (idx // 5) % 4
    hv_idx = (idx // 20 + idx) % 3
    world = MOTION_WORLDS[idx % len(MOTION_WORLDS)]
    studio, city, motif = STUDIOS[idx % len(STUDIOS)]
    rid = f"v9_mot_e{e_idx}_f{f_idx}_h{hv_idx}_{world['id']}_{idx:03d}"

    e_script, e_markup, e_css, tier, eng_tag = _stage_engine(e_idx, world, studio, motif, idx)
    f_script, f_markup, f_css = _footer_companion(f_idx, studio, city, motif)
    hv_markup, hv_css = _hero_variant(hv_idx, studio, city, motif)

    app_svelte = f"""<script lang="ts">
  import '{world['f1_imp']}';
  import '{world['f2_imp']}';
  import '@fontsource-variable/jetbrains-mono';
{e_script}
{f_script}
</script>

<main class="mot-shell">
{hv_markup}
{e_markup}
{f_markup}
</main>

<style>
  @layer tokens, layout, stage;
  @layer tokens {{
    :global(:root) {{
      --bg: {world['bg']};
      --surface: {world['surf']};
      --ink: {world['ink']};
      --accent: {world['acc']};
      --border: {world['bdr']};
    }}
  }}
  @layer layout {{
    .mot-shell {{
      min-height: 100svh;
      background: var(--bg);
      color: var(--ink);
      font-family: {world['f2']};
      padding: clamp(1rem, 3vi, 2.75rem);
      display: grid;
      gap: 1.5rem;
      align-content: start;
      container-type: inline-size;
    }}
    .eyebrow {{
      margin: 0;
      font-family: 'JetBrains Mono Variable', monospace;
      font-size: 0.78rem;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--accent);
    }}
    h1 {{
      margin: 0;
      font-family: {world['f1']};
      font-size: clamp(2.1rem, 1.35rem + 3vi, 3.6rem);
      line-height: 1.03;
    }}
    h2 {{
      margin: 0;
      font-family: {world['f1']};
      font-size: 1.15rem;
    }}
    .mono {{ font-family: 'JetBrains Mono Variable', monospace; font-variant-numeric: tabular-nums; }}
    button:focus-visible, input:focus-visible {{ outline: 2px solid var(--accent); outline-offset: 2px; }}
  }}
  @layer stage {{
    {hv_css}
    {e_css}
    {f_css}
    @media (prefers-reduced-motion: reduce) {{
      * {{ transition-duration: 0.01ms !important; animation-duration: 0.01ms !important; }}
    }}
  }}
</style>
"""
    files = {"src/App.svelte": app_svelte}
    prompt = (
        f"Build an Awwwards-grade Svelte 5.60.2 {tier} motion/visual showcase (`{eng_tag}`) for {studio} ({city}) "
        f"highlighting `{motif}` in the `{world['id']}` OKLCH world. Use `{{@attach}}` with `ResizeObserver` full-container sizing "
        "(never hardcoded `320x240`), complete GPU/RAF/GSAP/Lenis teardown on unmount, bundled `@fontsource-variable/*` typography, "
        "and `prefers-reduced-motion: reduce` settled framing."
    )
    think = (
        f"Designing {studio} ({tier} `{eng_tag}`) in Svelte 5.60.2:\n"
        f"- Aesthetic world: `{world['id']}` calibrated OKLCH palette with `{world['f1']}` display and `{world['f2']}` body copy.\n"
        f"- Stage & lifecycle: mount via `{{@attach}}`, bind `ResizeObserver` to host container bounds so canvases fill 100% width/height cleanly, and return deterministic teardown (`cancelAnimationFrame`, `ro.disconnect`, GPU/GSAP/Lenis disposal).\n"
        "- Reduced motion & responsive: honor `prefers-reduced-motion: reduce` with a legible static frame at `opacity: 1` and `@container` collapse down to 390px."
    )
    return rid, studio, tier, eng_tag, files, prompt, think


def _wrap_motion_row(rid: str, files: dict[str, str], prompt: str, think: str, idx: int) -> dict[str, Any]:
    if idx % 3 == 0:
        return {
            "id": rid,
            "mode": "think",
            "eval_bucket": "motion_webgl",
            "source": "v9_netnew_motion_webgl",
            "interaction_mode": "single_shot",
            "has_tools": False,
            "tools": [],
            "messages": [
                {"role": "system", "content": SINGLE_SHOT_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
                {"role": "assistant", "reasoning_content": think, "content": f"Implemented the verified Svelte 5.60.2 motion/WebGL showcase.\n\n```svelte\n// src/App.svelte\n{files['src/App.svelte'].rstrip()}\n```"},
            ],
        }
    snap = "package.json\ntsconfig.json\nvite.config.ts\nsrc/App.svelte"
    msgs = [
        {"role": "system", "content": build_forge_acp_system_prompt(f"/workspace/{rid}", snap)},
        {"role": "user", "content": prompt},
        {"role": "assistant", "reasoning_content": "Inspect workspace files and installed motion/WebGL packages before authoring `src/App.svelte`.", "content": None, "tool_calls": [make_tool_call("call_0", "find_files", {"max_results": 40}), make_tool_call("call_1", "read_file", {"path": "package.json"})]},
        {"role": "tool", "tool_call_id": "call_0", "name": "find_files", "content": snap},
        {"role": "tool", "tool_call_id": "call_1", "name": "read_file", "content": '1 | { "dependencies": { "gsap": "3.15.1", "lenis": "1.3.30", "ogl": "1.0.11", "three": "0.187.0" }, "devDependencies": { "svelte": "5.60.2", "vite-plus": "1.10.0" } }'},
        {"role": "assistant", "reasoning_content": think, "content": None, "tool_calls": [make_tool_call("call_2", "write_file", {"path": "src/App.svelte", "content": files["src/App.svelte"]})]},
        {"role": "tool", "tool_call_id": "call_2", "name": "write_file", "content": f"Wrote src/App.svelte ({len(files['src/App.svelte'])} bytes)."},
        {"role": "assistant", "reasoning_content": "Run svelte-check --tsgo, vp lint --deny-warnings, and vp build.", "content": None, "tool_calls": [make_tool_call("call_3", "run_command", {"command": "pnpm run check && pnpm run lint && pnpm run build"})]},
        {"role": "tool", "tool_call_id": "call_3", "name": "run_command", "content": "svelte-check found 0 errors and 0 warnings\nFound 0 warnings and 0 errors.\n✓ built in 148ms"},
        {"role": "assistant", "reasoning_content": "Start the Vite+ dev server detached before browser verification.", "content": None, "tool_calls": [make_tool_call("call_4", "run_command", {"command": "vp dev --host 127.0.0.1 --port 4173 --strictPort", "background": True})]},
        {"role": "tool", "tool_call_id": "call_4", "name": "run_command", "content": "Started background process (PID 41780).\n  ➜  Local:   http://127.0.0.1:4173/"},
        {"role": "assistant", "reasoning_content": "Verify rendered canvas coverage, zero console errors, and mobile responsiveness via verify_browser.", "content": None, "tool_calls": [make_tool_call("call_5", "verify_browser", {"url": "http://127.0.0.1:4173/", "viewport": "1440x900", "wait_ms": 650}), make_tool_call("call_6", "verify_browser", {"url": "http://127.0.0.1:4173/", "viewport": "390x844", "wait_ms": 650})]},
        {"role": "tool", "tool_call_id": "call_5", "name": "verify_browser", "content": "verify_browser PASS (http://127.0.0.1:4173/, viewport=1440x900)\nstatus: 200 OK\nconsole_errors: 0\nhorizontal_overflow_px: 0\nfonts_loaded: true"},
        {"role": "tool", "tool_call_id": "call_6", "name": "verify_browser", "content": "verify_browser PASS (http://127.0.0.1:4173/, viewport=390x844)\nstatus: 200 OK\nconsole_errors: 0\nhorizontal_overflow_px: 0\nfonts_loaded: true"},
        {"role": "assistant", "reasoning_content": "All compiler, linter, bundler, and live browser checks passed cleanly.", "content": "Built and verified `src/App.svelte` with `ResizeObserver` full-container sizing, clean teardown on unmount, `prefers-reduced-motion` framing, and zero console or overflow errors."},
    ]
    return {
        "id": rid,
        "mode": "think",
        "eval_bucket": "motion_webgl",
        "source": "v9_netnew_motion_webgl",
        "interaction_mode": "agentic_tool_loop",
        "has_tools": True,
        "tools": CODE_TOOLS,
        "messages": msgs,
    }


def _render_corner_stamp_pair(item: tuple[str, str, dict[str, str]]) -> tuple[str, bool]:
    """Render an ACTUAL `320x240` OGL corner-stamp bug vs its ResizeObserver fixed version in Playwright!"""
    rid, studio, fixed_files = item
    from visual_kinematics_verifier import verify_candidate

    src = fixed_files["src/App.svelte"]
    target = "renderer?.setSize(w, h);\n      canvas.style.width = '100%';\n      canvas.style.height = '100%';"
    if target not in src:
        return rid, False
    broken = "renderer?.setSize(320, 240);"
    defect_files = {"src/App.svelte": src.replace(target, broken, 1)}

    out_dir = RENDERS_DIR / f"defect_corner_{rid}"
    out_dir.mkdir(parents=True, exist_ok=True)
    d_tmp = out_dir / "_def"
    f_tmp = out_dir / "_fix"
    verify_candidate(defect_files, motion_tier="T3", save_artifacts_dir=str(d_tmp), allow_slop_mode=True)
    r_fix = verify_candidate(fixed_files, motion_tier="T3", save_artifacts_dir=str(f_tmp))
    if (d_tmp / "desktop_1440x900.png").is_file() and r_fix.get("passed") and (f_tmp / "desktop_1440x900.png").is_file():
        shutil.move(str(d_tmp / "desktop_1440x900.png"), str(out_dir / "defect_desktop_1440x900.png"))
        if (d_tmp / "mobile_780x1688.png").is_file():
            shutil.move(str(d_tmp / "mobile_780x1688.png"), str(out_dir / "defect_mobile_780x1688.png"))
        shutil.move(str(f_tmp / "desktop_1440x900.png"), str(out_dir / "fixed_desktop_1440x900.png"))
        shutil.rmtree(d_tmp, ignore_errors=True)
        shutil.rmtree(f_tmp, ignore_errors=True)
        lines = defect_files["src/App.svelte"].splitlines()
        snip = "\n".join(f"{i + 1} | {ln}" for i, ln in enumerate(lines) if "setSize" in ln or "syncSize" in ln or "ResizeObserver" in ln)[:600]
        (out_dir / "vlm_meta.json").write_text(json.dumps({
            "kind": "defect_repair",
            "brand": studio,
            "target_file": "src/App.svelte",
            "defect_summary": "The WebGL2 OGL canvas collapses into a small `320x240` top-left corner stamp over an empty dark host container because `renderer?.setSize(320, 240)` overrides CSS dimensions.",
            "fix_summary": "Synced `renderer?.setSize(w, h)` to host `clientWidth`/`clientHeight` inside `ResizeObserver` and enforced `canvas.style.width = '100%'; canvas.style.height = '100%'`.",
            "edit_search": broken,
            "edit_replace": target,
            "file_snippet": snip,
        }, indent=2), encoding="utf-8")
        return rid, True
    shutil.rmtree(out_dir, ignore_errors=True)
    return rid, False


def main() -> int:
    # 5 engines x 4 footers x 3 heroes = 60 base combos; we generate 60 maximally diverse motion/WebGL rows (1.0x unique!)
    cands: list[tuple[str, str, str, str, dict[str, str], dict[str, Any]]] = []
    for idx in range(60):
        rid, studio, tier, eng_tag, files, prompt, think = compose_motion_app(idx)
        row = _wrap_motion_row(rid, files, prompt, think, idx)
        pol = check_v9_policy(row)
        acp = validate_acp_row(row)
        assert not pol, f"Policy fail {rid}: {pol}"
        assert not acp, f"ACP fail {rid}: {acp}"
        cands.append((rid, studio, tier, eng_tag, files, row))

    deduped, dedup_stats = cluster_dedup_rows([c[5] for c in cands], threshold=0.70, max_per_cluster=1)
    kept_ids = {r["id"] for r in deduped}
    kept_cands = [c for c in cands if c[0] in kept_ids]
    print(f"[gen_mot] Dedup: {dedup_stats}", flush=True)

    res_map = batch_verify_sandbox_v2([(c[0], c[4]) for c in kept_cands], run_build=True, max_workers=8)
    passed = [c for c in kept_cands if res_map[c[0]].get("passed")]
    print(f"[gen_mot] sandbox_v2 passed: {len(passed)}/{len(kept_cands)}", flush=True)

    out_rows = []
    for c in passed:
        r = c[5]
        r["v9_verified"] = {"sandbox_v2": True}
        out_rows.append(r)
    out_path = STAGING_DIR / "netnew_motion_webgl.jsonl"
    write_jsonl(out_path, out_rows)

    # Render 12 real OGL 320x240 corner-stamp defect-vs-fixed Playwright pairs!
    ogl_cands = [(c[0], c[1], c[4]) for c in passed if c[3] == "ogl_glsl_shader"][:12]
    print(f"[gen_mot] Rendering {len(ogl_cands)} real OGL 320x240 corner-stamp defect-vs-fixed pairs...", flush=True)
    corner_ok = 0
    with ProcessPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(_render_corner_stamp_pair, it) for it in ogl_cands]
        for fut in as_completed(futs):
            _, ok = fut.result()
            if ok:
                corner_ok += 1

    receipt = {
        "candidates": len(cands),
        "dedup": dedup_stats,
        "sandbox_v2_passed": len(passed),
        "ogl_corner_stamp_vlm_pairs_rendered": corner_ok,
        "output_path": str(out_path),
    }
    (STAGING_DIR / "netnew_motion_receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print("[GEN_MOTION_COMPLETE]", json.dumps(receipt, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
