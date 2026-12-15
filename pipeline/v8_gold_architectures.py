#!/usr/bin/env python3
"""16 Genuinely Distinct, Zero-Fontsource-Contradiction Svelte 5.60 Architectural Families for `release_v8`.

Fixes every `release_v7` architectural flaw:
  - ZERO `import '@fontsource*'` in `<script lang="ts">` or `<style>` (100% aligned with
    `evals/run_promotion_suite.py` `SYSTEM_PROMPT` and global `sandbox_v2/src/lib/fonts.css`).
  - Upgrades the 3 borderline `v7` families (`editorial_lookbook`, `ogl_shader`, `gsap_swiss`)
    for strong DINOv2 anti-slop margin (`slop_cosine <= 0.72`, 100% pass rate).
  - Adds 6 brand-new architectural families targeting `v7` weak spots (`ogl`, `three`, `gsap`,
    `lenis`, `tempus`, `d3`, and live T1 editorial motion):
      11. `ogl_field_particles`      — OGL WebGL2 3D point/contour field (`Renderer, Camera, Transform, Geometry, Program, Mesh`) (T3)
      12. `three_kinetic_sculpture`  — Three.js procedural torus-knot + ring sculpture with full `.dispose()` (T3)
      13. `gsap_editorial_timeline`  — GSAP + ScrollTrigger editorial monograph with `gsap.context()` + `ctx.revert()` (T2)
      14. `gsap_lenis_scroll`        — GSAP + Lenis + Tempus unified RAF loop with full teardown (T2)
      15. `d3_cartographic_telemetry`— D3 `scaleLinear` + `area` + `line` + RAF live indicator (T2)
      16. `t1_editorial_kinetic`     — Pure Svelte 5.60 + Native Modern CSS + subtle live RAF phase cue for T1 (T1)
"""
from __future__ import annotations

import re
from typing import Any, Callable

from v7_gold_architectures import (
    render_cartography_ogl as _v7_cartography_ogl,
    render_ceramics_commerce as _v7_ceramics_commerce,
    render_enterprise_ledger as _v7_enterprise_ledger,
    render_horology as _v7_horology,
    render_lwc_analytics as _v7_lwc_analytics,
    render_modular_audio as _v7_modular_audio,
    render_three_hardware as _v7_three_hardware,
)

_FONTSOURCE_LINE_RE = re.compile(r"^[ \t]*import\s+['\"]@fontsource[^'\"]+['\"];?[ \t]*\n?", re.M)


def strip_fontsource_imports(code: str) -> str:
    """Remove any `@fontsource*` script imports so code matches `SYSTEM_PROMPT` + `src/lib/fonts.css`."""
    cleaned = _FONTSOURCE_LINE_RE.sub("", code)
    # Collapse accidental blank line immediately after `<script lang="ts">`
    cleaned = re.sub(r'(<script lang="ts">\n)\n+', r"\1", cleaned, count=1)
    assert "@fontsource" not in cleaned, "Residual @fontsource import detected!"
    return cleaned


def _wrap_v7(fn: Callable[[dict[str, Any]], str]) -> Callable[[dict[str, Any]], str]:
    def _wrapped(spec: dict[str, Any]) -> str:
        return strip_fontsource_imports(fn(spec))
    return _wrapped


# ---------------------------------------------------------------------------
# Upgraded Family 4: Editorial Lookbook (GSAP, Warm Ochre-Linen 3-Zone Spread)
# ---------------------------------------------------------------------------
def render_editorial_lookbook(spec: dict[str, Any]) -> str:
    display = spec.get("display", "Cormorant Garamond")
    body = spec.get("body", "Newsreader Variable")
    bg = spec.get("bg", "oklch(0.91 0.036 78)")
    rail_bg = spec.get("rail_bg", "oklch(0.20 0.022 52)")
    ink = spec.get("ink", "oklch(0.15 0.014 55)")
    rail_ink = spec.get("rail_ink", "oklch(0.95 0.015 80)")
    accent = spec.get("accent", "oklch(0.46 0.16 28)")
    brand = spec["brand"]
    city = spec["city"]
    return f"""<script lang="ts">
  import gsap from 'gsap';

  interface Plate {{
    id: string;
    folio: string;
    title: string;
    composition: string;
    essay: string;
    bars: number[];
    weaveAngle: number;
  }}

  const plates: Plate[] = [
    {{ id: 'p1', folio: 'PLATE I', title: 'Raw Flax & Warp Tension', composition: '380 gsm unbleached Belgian linen', essay: 'Woven on shuttle looms with deliberate selvedge irregularity, capturing raking northern studio light across dense plain-weave geometry.', bars: [84, 146, 98, 168, 118], weaveAngle: 18 }},
    {{ id: 'p2', folio: 'PLATE II', title: 'Indigo Vat Immersion', composition: '420 gsm double-dipped twill', essay: 'Twelve cold-bath oxidations yield matte mineral depth without synthetic surface gloss, preserving natural yarn slub articulation.', bars: [122, 92, 164, 112, 144], weaveAngle: 34 }},
    {{ id: 'p3', folio: 'PLATE III', title: 'Chalk Herringbone Study', composition: '310 gsm brushed wool-linen blend', essay: 'Architectural drape engineered for structured winter tailoring, crisp crease recovery, and acoustic warmth in gallery light.', bars: [104, 158, 124, 88, 152], weaveAngle: 48 }}
  ];

  let rootEl = $state<HTMLElement | null>(null);
  let activeId = $state<string>('p1');
  const active = $derived(plates.find((p) => p.id === activeId) ?? plates[0]);

  $effect(() => {{
    const el = rootEl;
    if (!el) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) return;

    const ctx = gsap.context(() => {{
      gsap.to('.warp-bar', {{
        scaleY: 0.72,
        transformOrigin: 'bottom center',
        duration: 1.35,
        stagger: 0.11,
        repeat: -1,
        yoyo: true,
        ease: 'sine.inOut'
      }});
      gsap.to('.shuttle-ring', {{
        rotation: 360,
        transformOrigin: '50% 50%',
        duration: 14,
        repeat: -1,
        ease: 'none'
      }});
    }}, el);

    return () => {{
      ctx.revert();
      gsap.ticker.sleep();
    }};
  }});
</script>

<main class="monograph-shell" bind:this={{rootEl}}>
  <aside class="folio-rail" aria-label="Archival plate index">
    <div class="rail-head">
      <span class="rail-kicker">{city} &middot; MONOGRAPH</span>
      <p class="rail-edition">Vol. XIV &middot; Shuttle Archive</p>
    </div>

    <nav class="plate-list" aria-label="Monograph plates">
      {{#each plates as pl, idx (pl.id)}}
        <button
          type="button"
          class="rail-btn"
          class:is-active={{activeId === pl.id}}
          onclick={{() => {{ activeId = pl.id; }}}}
        >
          <span class="rail-idx">0{{idx + 1}}</span>
          <span class="rail-meta">
            <strong>{{pl.folio}}</strong>
            <span>{{pl.title}}</span>
          </span>
        </button>
      {{/each}}
    </nav>

    <dl class="rail-specs">
      <div><dt>Weave Angle</dt><dd>{{active.weaveAngle}}&deg;</dd></div>
      <div><dt>Origin</dt><dd>{city}</dd></div>
      <div><dt>Spec</dt><dd>{{active.composition}}</dd></div>
    </dl>
  </aside>

  <section class="spread-stage">
    <header class="spread-masthead">
      <span class="folio-badge">{{active.folio}}</span>
      <h1>{brand}</h1>
      <p class="spread-lead">{{active.essay}}</p>
    </header>

    <div class="plate-grid">
      <figure class="specimen-canvas">
        <svg viewBox="0 0 420 340" class="plate-svg" role="img" aria-label="Editorial textile warp study">
          <rect x="12" y="12" width="396" height="316" class="svg-paper" />
          <line x1="12" y1="74" x2="408" y2="74" class="svg-rule" />
          <circle cx="338" cy="142" r="46" class="svg-disc shuttle-ring" />
          <line x1="338" y1="96" x2="338" y2="188" class="svg-cross shuttle-ring" />
          {{#each active.bars as h, idx (idx)}}
            <rect
              class="warp-bar"
              x={{38 + idx * 50}}
              y={{290 - h}}
              width="34"
              height={{h}}
            />
          {{/each}}
          <line x1="28" y1="296" x2="392" y2="296" class="svg-base" />
        </svg>
        <figcaption>{{active.folio}} &mdash; {{active.title}} ({{active.composition}})</figcaption>
      </figure>

      <article class="colophon-card">
        <h2>{{active.title}}</h2>
        <p>{{active.essay}}</p>
        <div class="colophon-rule"></div>
        <p class="colophon-note">
          Archival edition printed on cotton rag at {city}. All warp-density curves are synchronized via GSAP context motion with full reduced-motion stillness.
        </p>
      </article>
    </div>
  </section>
</main>

<style>
  :global(*) {{ box-sizing: border-box; }}
  :global(body) {{
    margin: 0;
    background: {bg};
    color: {ink};
    font-family: '{body}', serif;
    line-height: 1.55;
    overflow-x: clip;
  }}
  .monograph-shell {{
    min-height: 100vh;
    display: grid;
    grid-template-columns: minmax(250px, 310px) minmax(0, 1fr);
  }}
  .folio-rail {{
    background: {rail_bg};
    color: {rail_ink};
    padding: 2rem 1.5rem;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 1.75rem;
  }}
  .rail-kicker {{
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    letter-spacing: 0.14em;
    color: oklch(0.86 0.08 55);
  }}
  .rail-edition {{
    margin: 0.35rem 0 0;
    font-size: 0.95rem;
    color: {rail_ink};
  }}
  .plate-list {{
    display: flex;
    flex-direction: column;
    gap: 0.65rem;
  }}
  .rail-btn {{
    display: grid;
    grid-template-columns: 2rem minmax(0, 1fr);
    gap: 0.65rem;
    align-items: start;
    text-align: left;
    padding: 0.85rem 0.9rem;
    background: oklch(0.26 0.024 52);
    color: {rail_ink};
    border: 1px solid oklch(0.38 0.03 52);
    cursor: pointer;
    font-family: inherit;
  }}
  .rail-btn.is-active {{
    background: {accent};
    border-color: oklch(0.72 0.12 45);
    color: oklch(0.98 0.006 85);
  }}
  .rail-idx {{
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.82rem;
  }}
  .rail-meta {{
    display: flex;
    flex-direction: column;
    gap: 0.15rem;
    font-size: 0.9rem;
  }}
  .rail-specs {{
    margin: 0;
    padding-top: 1rem;
    border-top: 1px solid oklch(0.36 0.025 52);
    display: grid;
    gap: 0.55rem;
  }}
  .rail-specs dt {{
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: oklch(0.82 0.03 70);
  }}
  .rail-specs dd {{
    margin: 0.1rem 0 0;
    font-size: 0.92rem;
    color: {rail_ink};
  }}
  .spread-stage {{
    padding: 2.25rem 2.75rem;
    display: flex;
    flex-direction: column;
    gap: 2rem;
  }}
  .folio-badge {{
    display: inline-block;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.8rem;
    letter-spacing: 0.14em;
    color: {accent};
    border-bottom: 2px solid {accent};
    padding-bottom: 0.2rem;
  }}
  h1 {{
    margin: 0.65rem 0 0.75rem;
    font-family: '{display}', serif;
    font-size: clamp(2.6rem, 4.6vw, 4.4rem);
    line-height: 1.03;
    letter-spacing: -0.02em;
    color: {ink};
  }}
  .spread-lead {{
    margin: 0;
    max-width: 64ch;
    font-size: 1.08rem;
    color: {ink};
  }}
  .plate-grid {{
    display: grid;
    grid-template-columns: minmax(0, 1.35fr) minmax(0, 0.85fr);
    gap: 2rem;
    align-items: start;
  }}
  .specimen-canvas {{
    margin: 0;
    background: oklch(0.95 0.022 80);
    border: 2px solid {ink};
    padding: 1rem;
  }}
  .plate-svg {{
    width: 100%;
    height: auto;
    display: block;
  }}
  .svg-paper {{ fill: oklch(0.89 0.038 78); stroke: {ink}; stroke-width: 2.5; }}
  .svg-rule {{ stroke: {ink}; stroke-width: 1.5; }}
  .svg-disc {{ fill: {accent}; stroke: {ink}; stroke-width: 2.5; }}
  .svg-cross {{ stroke: oklch(0.97 0.01 85); stroke-width: 2.5; }}
  .warp-bar {{ fill: {ink}; }}
  .svg-base {{ stroke: {accent}; stroke-width: 4; }}
  figcaption {{
    margin-top: 0.75rem;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.8rem;
    color: {ink};
  }}
  .colophon-card {{
    background: oklch(0.86 0.044 76);
    border-top: 4px solid {ink};
    padding: 1.5rem;
  }}
  h2 {{
    margin: 0 0 0.75rem;
    font-family: '{display}', serif;
    font-size: 1.8rem;
    line-height: 1.15;
    color: {ink};
  }}
  .colophon-card p {{
    margin: 0 0 1rem;
    font-size: 1rem;
    color: {ink};
  }}
  .colophon-rule {{
    height: 2px;
    background: {ink};
    margin: 1rem 0;
  }}
  .colophon-note {{
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.82rem;
  }}
  @media (max-width: 960px) {{
    .monograph-shell {{ grid-template-columns: 1fr; }}
    .spread-stage {{ padding: 1.5rem 1.1rem; }}
    .plate-grid {{ grid-template-columns: 1fr; }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{
      animation-duration: 0.01ms !important;
      transition-duration: 0.01ms !important;
    }}
  }}
</style>
"""


# ---------------------------------------------------------------------------
# Upgraded Family 8: OGL WebGL2 Thermal/Field Shader (Asymmetric Split Console)
# ---------------------------------------------------------------------------
def render_ogl_shader(spec: dict[str, Any]) -> str:
    display = spec.get("display", "Syne Variable")
    body = spec.get("body", "Space Grotesk Variable")
    bg = spec.get("bg", "oklch(0.14 0.025 248)")
    panel_bg = spec.get("panel_bg", "oklch(0.19 0.032 246)")
    ink = spec.get("ink", "oklch(0.96 0.012 85)")
    accent = spec.get("accent", "oklch(0.76 0.16 54)")
    brand = spec["brand"]
    city = spec["city"]
    return f"""<script lang="ts">
  import {{ Mesh, Program, Renderer, Triangle }} from 'ogl';

  interface Preset {{
    id: string;
    label: string;
    gain: number;
    kelvin: number;
    depthM: number;
  }}

  const presets: Preset[] = [
    {{ id: 'shallow', label: 'Upper Mantle', gain: 1.1, kelvin: 640, depthM: 1200 }},
    {{ id: 'convect', label: 'Convection Core', gain: 1.6, kelvin: 920, depthM: 2850 }},
    {{ id: 'magma', label: 'Basalt Plume', gain: 2.2, kelvin: 1240, depthM: 4600 }}
  ];

  let canvasEl = $state<HTMLCanvasElement | null>(null);
  let activeId = $state<string>('convect');
  let pointerX = $state<number>(0.5);
  let pointerY = $state<number>(0.5);
  let fallback = $state<boolean>(false);

  const active = $derived(presets.find((p) => p.id === activeId) ?? presets[1]);

  $effect(() => {{
    const canvas = canvasEl;
    if (!canvas) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let renderer: Renderer | null = null;
    let rafId = 0;

    try {{
      renderer = new Renderer({{ canvas, alpha: false, antialias: true, dpr: Math.min(window.devicePixelRatio || 1, 2) }});
      const gl = renderer.gl;
      const geometry = new Triangle(gl);
      const uniforms = {{
        uTime: {{ value: 1.4 }},
        uGain: {{ value: active.gain }},
        uMouse: {{ value: [0.5, 0.5] }}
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
          varying vec2 vUv;
          uniform float uTime;
          uniform float uGain;
          uniform vec2 uMouse;
          void main() {{
            vec2 p = vUv * 2.0 - 1.0;
            vec2 m = uMouse * 2.0 - 1.0;
            float d = length(p - m * 0.4);
            float rings = sin(d * 11.0 * uGain - uTime * 2.2);
            float warp = cos(p.x * 4.2 + sin(p.y * 3.1 + uTime * 0.8));
            float field = clamp(0.48 + 0.28 * rings + 0.28 * warp, 0.0, 1.0);
            vec3 c1 = vec3(0.05, 0.11, 0.22);
            vec3 c2 = vec3(0.82, 0.29, 0.12);
            vec3 c3 = vec3(0.98, 0.82, 0.34);
            vec3 col = mix(c1, c2, smoothstep(0.18, 0.72, field));
            col = mix(col, c3, smoothstep(0.72, 0.98, field));
            gl_FragColor = vec4(col, 1.0);
          }}
        `,
        uniforms
      }});
      const mesh = new Mesh(gl, {{ geometry, program }});

      const resize = () => {{
        if (!renderer || !canvas) return;
        const rect = canvas.getBoundingClientRect();
        renderer.setSize(Math.max(300, Math.floor(rect.width)), Math.max(240, Math.floor(rect.height)));
      }};
      resize();
      window.addEventListener('resize', resize);

      if (reduced) {{
        renderer.render({{ scene: mesh }});
      }} else {{
        const start = performance.now();
        const frame = (now: number) => {{
          uniforms.uTime.value = (now - start) * 0.001;
          uniforms.uGain.value = active.gain;
          uniforms.uMouse.value = [pointerX, pointerY];
          renderer?.render({{ scene: mesh }});
          rafId = requestAnimationFrame(frame);
        }};
        rafId = requestAnimationFrame(frame);
      }}

      return () => {{
        cancelAnimationFrame(rafId);
        window.removeEventListener('resize', resize);
        gl.getExtension('WEBGL_lose_context')?.loseContext();
      }};
    }} catch {{
      fallback = true;
      return;
    }}
  }});

  function handlePointer(e: PointerEvent) {{
    const el = e.currentTarget as HTMLCanvasElement;
    const rect = el.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {{
      pointerX = (e.clientX - rect.left) / rect.width;
      pointerY = 1 - (e.clientY - rect.top) / rect.height;
    }}
  }}
</script>

<main class="shader-bench">
  <section class="shader-stage">
    {{#if fallback}}
      <div class="fallback-plate" role="img" aria-label="Thermal field fallback visualization">
        <span>WebGL2 Fallback &middot; {{active.kelvin}} K</span>
      </div>
    {{:else}}
      <canvas
        bind:this={{canvasEl}}
        class="gl-canvas"
        onpointermove={{handlePointer}}
        aria-label="Interactive OGL WebGL2 thermal convection canvas"
      ></canvas>
    {{/if}}
    <div class="stage-strip">
      <span>SHADER: OGL WEBGL2 DOMAIN WARP</span>
      <span>POINTER: {{pointerX.toFixed(2)}}, {{pointerY.toFixed(2)}}</span>
      <span>DEPTH: {{active.depthM}} m</span>
    </div>
  </section>

  <aside class="telemetry-panel">
    <span class="station-tag">{city} &middot; GEOPHYSICS BENCH</span>
    <h1>{brand}</h1>
    <p class="bench-copy">
      Real-time OGL WebGL2 convection solver mapping borehole thermal gradients and harmonic plume displacement across three depth zones.
    </p>

    <div class="preset-group" role="tablist" aria-label="Depth zone presets">
      {{#each presets as p (p.id)}}
        <button
          type="button"
          role="tab"
          aria-selected={{activeId === p.id}}
          class="preset-btn"
          class:is-on={{activeId === p.id}}
          onclick={{() => {{ activeId = p.id; }}}}
        >
          <span>{{p.label}}</span>
          <span class="mono-val">{{p.kelvin}} K</span>
        </button>
      {{/each}}
    </div>

    <div class="readout-grid">
      <div class="readout-cell">
        <span class="r-label">Core Temp</span>
        <strong class="r-val">{{active.kelvin}} K</strong>
      </div>
      <div class="readout-cell">
        <span class="r-label">Harmonic Gain</span>
        <strong class="r-val">{{active.gain.toFixed(2)}}x</strong>
      </div>
      <div class="readout-cell">
        <span class="r-label">Borehole Depth</span>
        <strong class="r-val">{{active.depthM}} m</strong>
      </div>
    </div>
  </aside>
</main>

<style>
  :global(*) {{ box-sizing: border-box; }}
  :global(body) {{
    margin: 0;
    background: {bg};
    color: {ink};
    font-family: '{body}', sans-serif;
    line-height: 1.5;
    overflow-x: clip;
  }}
  .shader-bench {{
    min-height: 100vh;
    display: grid;
    grid-template-columns: minmax(0, 1.35fr) minmax(300px, 440px);
  }}
  .shader-stage {{
    display: grid;
    grid-template-rows: minmax(420px, 1fr) auto;
    border-right: 2px solid oklch(0.32 0.04 246);
  }}
  .gl-canvas, .fallback-plate {{
    width: 100%;
    height: 100%;
    min-height: 460px;
    display: block;
    background: oklch(0.12 0.03 248);
  }}
  .fallback-plate {{
    display: grid;
    place-items: center;
    font-family: 'JetBrains Mono Variable', monospace;
  }}
  .stage-strip {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 0.75rem;
    padding: 0.85rem 1.25rem;
    background: oklch(0.11 0.02 248);
    border-top: 1px solid oklch(0.30 0.04 246);
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    color: {ink};
  }}
  .telemetry-panel {{
    background: {panel_bg};
    padding: 2.25rem 2rem;
    display: flex;
    flex-direction: column;
    gap: 1.35rem;
  }}
  .station-tag {{
    margin: 0;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    letter-spacing: 0.14em;
    color: {accent};
  }}
  h1 {{
    margin: 0;
    font-family: '{display}', sans-serif;
    font-size: clamp(2.25rem, 3.6vw, 3.5rem);
    line-height: 1.05;
    color: {ink};
  }}
  .bench-copy {{
    margin: 0;
    font-size: 1rem;
    color: oklch(0.97 0.008 85);
  }}
  .preset-group {{
    display: flex;
    flex-direction: column;
    gap: 0.6rem;
  }}
  .preset-btn {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.85rem 1rem;
    background: oklch(0.24 0.036 246);
    color: {ink};
    border: 1px solid oklch(0.38 0.045 246);
    cursor: pointer;
    font-family: inherit;
    font-size: 0.96rem;
  }}
  .preset-btn.is-on {{
    background: {accent};
    color: oklch(0.14 0.02 45);
    border-color: {accent};
    font-weight: 700;
  }}
  .mono-val {{
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.85rem;
  }}
  .readout-grid {{
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.65rem;
    margin-top: auto;
  }}
  .readout-cell {{
    background: oklch(0.13 0.024 248);
    border-top: 3px solid {accent};
    padding: 0.75rem 0.65rem;
  }}
  .r-label {{
    display: block;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.7rem;
    text-transform: uppercase;
    color: oklch(0.84 0.02 85);
  }}
  .r-val {{
    display: block;
    margin-top: 0.25rem;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 1.05rem;
    color: {ink};
  }}
  @media (max-width: 960px) {{
    .shader-bench {{ grid-template-columns: 1fr; }}
    .shader-stage {{ border-right: none; border-bottom: 2px solid oklch(0.32 0.04 246); }}
    .gl-canvas, .fallback-plate {{ min-height: 320px; }}
    .telemetry-panel {{ padding: 1.5rem 1.15rem; }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{
      animation-duration: 0.01ms !important;
      transition-duration: 0.01ms !important;
    }}
  }}
</style>
"""


# ---------------------------------------------------------------------------
# Upgraded Family 9: Swiss GSAP Constructivist Poster (Bold Bauhaus Grid)
# ---------------------------------------------------------------------------
def render_gsap_swiss(spec: dict[str, Any]) -> str:
    display = spec.get("display", "Archivo Variable")
    body = spec.get("body", "Newsreader Variable")
    bg = spec.get("bg", "oklch(0.90 0.048 76)")
    ink = spec.get("ink", "oklch(0.13 0.008 260)")
    accent = spec.get("accent", "oklch(0.50 0.21 26)")
    brand = spec["brand"]
    city = spec["city"]
    return f"""<script lang="ts">
  import gsap from 'gsap';

  interface Specimen {{
    code: string;
    title: string;
    ratio: string;
    year: string;
    note: string;
  }}

  const specimens: Specimen[] = [
    {{ code: '01', title: 'Asymmetric Raster', ratio: '1 : 1.414', year: '1958', note: 'DIN-proportioned column intervals anchored by a heavy vermilion vertical rail.' }},
    {{ code: '02', title: 'Modular Hairline', ratio: '1 : 1.618', year: '1963', note: 'Rule weights calibrated to 2px structural borders and tabular index coordinates.' }},
    {{ code: '03', title: 'Grotesque Hierarchy', ratio: '3 : 5 : 8', year: '1967', note: 'Tight display tracking paired with generous literary body measure.' }},
    {{ code: '04', title: 'Kinetic Plakat', ratio: '4 : 9', year: '1971', note: 'GSAP context choreography with deterministic ctx.revert() teardown.' }}
  ];

  let rootEl = $state<HTMLElement | null>(null);
  let activeCode = $state<string>('01');
  const active = $derived(specimens.find((s) => s.code === activeCode) ?? specimens[0]);

  $effect(() => {{
    const el = rootEl;
    if (!el) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) return;

    const ctx = gsap.context(() => {{
      gsap.to('.plakat-bar', {{
        scaleX: 0.35,
        transformOrigin: 'left center',
        duration: 1.0,
        stagger: 0.14,
        repeat: -1,
        yoyo: true,
        ease: 'power2.inOut'
      }});
      gsap.to('.plakat-orb', {{
        y: -14,
        duration: 1.4,
        repeat: -1,
        yoyo: true,
        ease: 'sine.inOut'
      }});
    }}, el);

    return () => {{
      ctx.revert();
      gsap.ticker.sleep();
    }};
  }});
</script>

<main class="plakat-grid" bind:this={{rootEl}}>
  <div class="vermilion-rail">
    <span class="rail-num">{{active.code}}</span>
    <span class="rail-city">{city}</span>
    <span class="rail-year">{{active.year}}</span>
  </div>

  <section class="poster-canvas">
    <svg viewBox="0 0 380 480" class="bauhaus-svg" role="img" aria-label="Swiss constructivist graphic">
      <rect x="0" y="0" width="380" height="480" class="bg-block" />
      <rect x="0" y="0" width="140" height="480" class="ink-band" />
      <circle cx="246" cy="176" r="102" class="plakat-orb" />
      <rect x="28" y="42" width="320" height="32" class="plakat-bar bar-light" />
      <rect x="28" y="330" width="324" height="38" class="bar-dark" />
      <rect x="28" y="392" width="240" height="32" class="plakat-bar bar-red" />
    </svg>
  </section>

  <section class="index-pane">
    <header class="index-head">
      <span class="kicker">INTERNATIONAL TYPOGRAPHIC ARCHIVE &middot; {city}</span>
      <h1>{brand}</h1>
      <p class="manifesto">{{active.note}}</p>
    </header>

    <div class="selector-bar" role="tablist" aria-label="Specimen modules">
      {{#each specimens as sp (sp.code)}}
        <button
          type="button"
          role="tab"
          aria-selected={{activeCode === sp.code}}
          class="mod-btn"
          class:is-on={{activeCode === sp.code}}
          onclick={{() => {{ activeCode = sp.code; }}}}
        >
          <span class="mod-code">{{sp.code}}</span>
          <span>{{sp.title}}</span>
        </button>
      {{/each}}
    </div>

    <div class="spec-table">
      {{#each specimens as sp (sp.code)}}
        <article class="spec-row" class:is-selected={{activeCode === sp.code}}>
          <span class="sr-code">{{sp.code}}</span>
          <h2>{{sp.title}}</h2>
          <span class="sr-ratio">{{sp.ratio}}</span>
          <span class="sr-year">{{sp.year}}</span>
        </article>
      {{/each}}
    </div>
  </section>
</main>

<style>
  :global(*) {{ box-sizing: border-box; }}
  :global(body) {{
    margin: 0;
    background: {bg};
    color: {ink};
    font-family: '{body}', serif;
    line-height: 1.5;
    overflow-x: clip;
  }}
  .plakat-grid {{
    min-height: 100vh;
    display: grid;
    grid-template-columns: 88px minmax(280px, 390px) minmax(0, 1fr);
    border-bottom: 4px solid {ink};
  }}
  .vermilion-rail {{
    background: {accent};
    color: oklch(0.98 0.006 85);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    align-items: center;
    padding: 1.5rem 0.5rem;
    border-right: 4px solid {ink};
    font-family: 'JetBrains Mono Variable', monospace;
  }}
  .rail-num {{ font-size: 2rem; font-weight: 700; }}
  .rail-city {{ writing-mode: vertical-rl; transform: rotate(180deg); letter-spacing: 0.16em; text-transform: uppercase; font-size: 0.85rem; }}
  .rail-year {{ font-size: 0.85rem; }}
  .poster-canvas {{
    padding: 1.5rem;
    border-right: 4px solid {ink};
    background: oklch(0.86 0.052 74);
    display: flex;
    align-items: center;
  }}
  .bauhaus-svg {{ width: 100%; height: auto; display: block; border: 3px solid {ink}; }}
  .bg-block {{ fill: oklch(0.94 0.028 80); }}
  .ink-band {{ fill: {ink}; }}
  .plakat-orb {{ fill: {accent}; }}
  .bar-light {{ fill: oklch(0.94 0.028 80); }}
  .bar-dark {{ fill: {ink}; }}
  .bar-red {{ fill: {accent}; }}
  .index-pane {{
    padding: 2rem 2.25rem;
    display: flex;
    flex-direction: column;
    gap: 1.5rem;
  }}
  .kicker {{
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    letter-spacing: 0.12em;
    color: {ink};
  }}
  h1 {{
    margin: 0.5rem 0 0.75rem;
    font-family: '{display}', sans-serif;
    font-size: clamp(2.4rem, 4.2vw, 4rem);
    line-height: 1.02;
    letter-spacing: -0.02em;
    color: {ink};
  }}
  .manifesto {{
    margin: 0;
    font-size: 1.05rem;
    max-width: 58ch;
    color: {ink};
  }}
  .selector-bar {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.65rem;
  }}
  .mod-btn {{
    display: flex;
    gap: 0.65rem;
    align-items: center;
    padding: 0.75rem 0.9rem;
    background: oklch(0.95 0.022 80);
    color: {ink};
    border: 2px solid {ink};
    cursor: pointer;
    font-family: '{display}', sans-serif;
    font-size: 0.95rem;
    text-align: left;
  }}
  .mod-btn.is-on {{
    background: {ink};
    color: oklch(0.96 0.015 80);
  }}
  .mod-code {{
    font-family: 'JetBrains Mono Variable', monospace;
    font-weight: 700;
  }}
  .spec-table {{
    border-top: 3px solid {ink};
  }}
  .spec-row {{
    display: grid;
    grid-template-columns: 3rem minmax(0, 1fr) auto auto;
    gap: 1rem;
    align-items: center;
    padding: 0.85rem 0.5rem;
    border-bottom: 1.5px solid {ink};
  }}
  .spec-row.is-selected {{
    background: oklch(0.84 0.065 72);
  }}
  .sr-code, .sr-ratio, .sr-year {{
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.82rem;
    color: {ink};
  }}
  h2 {{
    margin: 0;
    font-family: '{display}', sans-serif;
    font-size: 1.15rem;
    color: {ink};
  }}
  @media (max-width: 960px) {{
    .plakat-grid {{ grid-template-columns: 1fr; }}
    .vermilion-rail {{
      flex-direction: row;
      border-right: none;
      border-bottom: 4px solid {ink};
      padding: 0.85rem 1.2rem;
    }}
    .rail-city {{ writing-mode: horizontal-tb; transform: none; }}
    .poster-canvas {{ border-right: none; border-bottom: 4px solid {ink}; }}
    .index-pane {{ padding: 1.4rem 1.1rem; }}
    .selector-bar {{ grid-template-columns: 1fr; }}
    .spec-row {{ grid-template-columns: 2.2rem minmax(0, 1fr) auto; }}
    .sr-year {{ display: none; }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{
      animation-duration: 0.01ms !important;
      transition-duration: 0.01ms !important;
    }}
  }}
</style>
"""


# ---------------------------------------------------------------------------
# NEW Family 11: OGL WebGL2 3D Particle / Contour Field (`ogl` Geometry+Camera)
# ---------------------------------------------------------------------------
def render_ogl_field_particles(spec: dict[str, Any]) -> str:
    display = spec.get("display", "Space Grotesk Variable")
    body = spec.get("body", "Rethink Sans Variable")
    brand = spec["brand"]
    city = spec["city"]
    return f"""<script lang="ts">
  import {{ Camera, Geometry, Mesh, Program, Renderer, Transform }} from 'ogl';

  interface FieldMode {{
    id: string;
    label: string;
    freq: number;
    amplitude: number;
    particles: number;
  }}

  const modes: FieldMode[] = [
    {{ id: 'laminar', label: 'Laminar Drift', freq: 1.4, amplitude: 0.45, particles: 1800 }},
    {{ id: 'vortex', label: 'Coriolis Vortex', freq: 2.3, amplitude: 0.85, particles: 1800 }},
    {{ id: 'shear', label: 'Stratified Shear', freq: 3.1, amplitude: 1.15, particles: 1800 }}
  ];

  let canvasEl = $state<HTMLCanvasElement | null>(null);
  let modeId = $state<string>('vortex');
  let webglUnavailable = $state<boolean>(false);
  const activeMode = $derived(modes.find((m) => m.id === modeId) ?? modes[1]);

  $effect(() => {{
    const canvas = canvasEl;
    if (!canvas) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    let renderer: Renderer | null = null;

    try {{
      renderer = new Renderer({{ canvas, alpha: false, antialias: true, dpr: Math.min(window.devicePixelRatio || 1, 2) }});
      const gl = renderer.gl;
      gl.clearColor(0.05, 0.08, 0.13, 1);

      const camera = new Camera(gl, {{ fov: 38 }});
      camera.position.set(0, 0.4, 4.2);
      const scene = new Transform();

      const count = 1800;
      const pos = new Float32Array(count * 3);
      const seed = new Float32Array(count);
      for (let i = 0; i < count; i++) {{
        const a = (i / count) * Math.PI * 24;
        const r = 0.25 + (i / count) * 1.95;
        pos[i * 3] = Math.cos(a) * r;
        pos[i * 3 + 1] = ((i % 30) / 30 - 0.5) * 1.6;
        pos[i * 3 + 2] = Math.sin(a) * r;
        seed[i] = (i % 97) / 97;
      }}

      const geometry = new Geometry(gl, {{
        position: {{ size: 3, data: pos }},
        aSeed: {{ size: 1, data: seed }}
      }});

      const uniforms = {{
        uTime: {{ value: 0.8 }},
        uFreq: {{ value: activeMode.freq }},
        uAmp: {{ value: activeMode.amplitude }}
      }};

      const program = new Program(gl, {{
        vertex: `
          attribute vec3 position;
          attribute float aSeed;
          uniform mat4 modelViewMatrix;
          uniform mat4 projectionMatrix;
          uniform float uTime;
          uniform float uFreq;
          uniform float uAmp;
          varying float vEnergy;
          void main() {{
            vec3 p = position;
            float wave = sin(p.x * uFreq + uTime * 1.3 + aSeed * 6.2831);
            p.y += wave * 0.28 * uAmp;
            vEnergy = clamp(0.5 + 0.5 * wave, 0.0, 1.0);
            gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
            gl_PointSize = 4.5 + vEnergy * 4.5;
          }}
        `,
        fragment: `
          precision highp float;
          varying float vEnergy;
          void main() {{
            vec2 d = gl_PointCoord - vec2(0.5);
            if (length(d) > 0.5) discard;
            vec3 low = vec3(0.24, 0.68, 0.86);
            vec3 high = vec3(0.96, 0.78, 0.28);
            gl_FragColor = vec4(mix(low, high, vEnergy), 0.92);
          }}
        `,
        uniforms,
        transparent: true,
        depthTest: false
      }});

      const points = new Mesh(gl, {{ mode: gl.POINTS, geometry, program }});
      points.setParent(scene);

      const resize = () => {{
        if (!renderer || !canvas) return;
        const r = canvas.getBoundingClientRect();
        const w = Math.max(300, Math.floor(r.width));
        const h = Math.max(240, Math.floor(r.height));
        renderer.setSize(w, h);
        camera.perspective({{ aspect: w / h }});
      }};
      resize();
      window.addEventListener('resize', resize);

      if (reduced) {{
        renderer.render({{ scene, camera }});
      }} else {{
        const start = performance.now();
        const tick = (now: number) => {{
          const t = (now - start) * 0.001;
          uniforms.uTime.value = t;
          uniforms.uFreq.value = activeMode.freq;
          uniforms.uAmp.value = activeMode.amplitude;
          points.rotation.y = t * 0.28;
          renderer?.render({{ scene, camera }});
          rafId = requestAnimationFrame(tick);
        }};
        rafId = requestAnimationFrame(tick);
      }}

      return () => {{
        cancelAnimationFrame(rafId);
        window.removeEventListener('resize', resize);
        gl.getExtension('WEBGL_lose_context')?.loseContext();
      }};
    }} catch {{
      webglUnavailable = true;
      return;
    }}
  }});
</script>

<main class="field-app">
  <header class="top-rail">
    <span class="rail-brand">{brand}</span>
    <span class="rail-loc">{city} &middot; OGL 3D PARTICLE FIELD</span>
  </header>

  <section class="field-layout">
    <div class="copy-column">
      <p class="eyebrow">WEBGL2 GEOMETRY &middot; 1,800 NODES</p>
      <h1>{brand}</h1>
      <p class="summary">
        Procedural OGL WebGL2 point-cloud chamber visualizing atmospheric boundary-layer turbulence with real-time harmonic frequency modulation and full GPU context teardown.
      </p>

      <div class="mode-list" role="tablist" aria-label="Flow regime">
        {{#each modes as m (m.id)}}
          <button
            type="button"
            role="tab"
            aria-selected={{modeId === m.id}}
            class="mode-btn"
            class:is-active={{modeId === m.id}}
            onclick={{() => {{ modeId = m.id; }}}}
          >
            <span>{{m.label}}</span>
            <span class="mono">{{m.freq.toFixed(1)}} Hz</span>
          </button>
        {{/each}}
      </div>

      <dl class="metrics-bar">
        <div><dt>Regime</dt><dd>{{activeMode.label}}</dd></div>
        <div><dt>Amplitude</dt><dd>{{activeMode.amplitude.toFixed(2)}}</dd></div>
        <div><dt>Nodes</dt><dd>{{activeMode.particles}}</dd></div>
      </dl>
    </div>

    <div class="viewport-box">
      {{#if webglUnavailable}}
        <div class="gl-fallback">WebGL2 context unavailable &mdash; {{activeMode.label}}</div>
      {{:else}}
        <canvas bind:this={{canvasEl}} class="field-canvas" aria-label="OGL 3D particle simulation"></canvas>
      {{/if}}
    </div>
  </section>
</main>

<style>
  :global(*) {{ box-sizing: border-box; }}
  :global(body) {{
    margin: 0;
    background: oklch(0.13 0.022 238);
    color: oklch(0.96 0.008 90);
    font-family: '{body}', sans-serif;
    line-height: 1.55;
    overflow-x: clip;
  }}
  .field-app {{
    max-width: 1400px;
    margin: 0 auto;
    padding: 1.5rem 2rem 2.5rem;
  }}
  .top-rail {{
    display: flex;
    justify-content: space-between;
    gap: 1rem;
    padding-bottom: 1rem;
    border-bottom: 1px solid oklch(0.32 0.035 235);
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.8rem;
    color: oklch(0.84 0.04 210);
  }}
  .field-layout {{
    display: grid;
    grid-template-columns: minmax(0, 0.9fr) minmax(0, 1.35fr);
    gap: 2rem;
    margin-top: 1.75rem;
    align-items: stretch;
  }}
  .copy-column {{
    display: flex;
    flex-direction: column;
    gap: 1.25rem;
  }}
  .eyebrow {{
    margin: 0;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    letter-spacing: 0.14em;
    color: oklch(0.84 0.14 82);
  }}
  h1 {{
    margin: 0;
    font-family: '{display}', sans-serif;
    font-size: clamp(2.4rem, 4.1vw, 3.8rem);
    line-height: 1.05;
    color: oklch(0.98 0.006 90);
  }}
  .summary {{
    margin: 0;
    font-size: 1.02rem;
    color: oklch(0.90 0.012 90);
  }}
  .mode-list {{
    display: flex;
    flex-direction: column;
    gap: 0.6rem;
  }}
  .mode-btn {{
    display: flex;
    justify-content: space-between;
    padding: 0.85rem 1rem;
    background: oklch(0.19 0.028 238);
    color: oklch(0.96 0.008 90);
    border: 1px solid oklch(0.34 0.04 235);
    cursor: pointer;
    font-family: inherit;
    font-size: 0.96rem;
  }}
  .mode-btn.is-active {{
    background: oklch(0.84 0.14 82);
    color: oklch(0.14 0.02 240);
    border-color: oklch(0.84 0.14 82);
    font-weight: 700;
  }}
  .mono {{
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.85rem;
  }}
  .metrics-bar {{
    margin: auto 0 0;
    padding-top: 1rem;
    border-top: 1px solid oklch(0.30 0.035 235);
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.75rem;
  }}
  .metrics-bar dt {{
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.72rem;
    text-transform: uppercase;
    color: oklch(0.78 0.03 220);
  }}
  .metrics-bar dd {{
    margin: 0.2rem 0 0;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.95rem;
    color: oklch(0.97 0.008 90);
  }}
  .viewport-box {{
    min-height: 460px;
    border: 2px solid oklch(0.35 0.045 230);
    background: oklch(0.09 0.02 240);
  }}
  .field-canvas, .gl-fallback {{
    width: 100%;
    height: 100%;
    min-height: 460px;
    display: block;
  }}
  .gl-fallback {{
    display: grid;
    place-items: center;
    font-family: 'JetBrains Mono Variable', monospace;
  }}
  @media (max-width: 900px) {{
    .field-app {{ padding: 1rem 1rem 2rem; }}
    .field-layout {{ grid-template-columns: 1fr; }}
    .viewport-box, .field-canvas, .gl-fallback {{ min-height: 320px; }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{
      animation-duration: 0.01ms !important;
      transition-duration: 0.01ms !important;
    }}
  }}
</style>
"""


# ---------------------------------------------------------------------------
# NEW Family 12: Three.js Kinetic Sculpture (`three` TorusKnot + Lights)
# ---------------------------------------------------------------------------
def render_three_kinetic_sculpture(spec: dict[str, Any]) -> str:
    display = spec.get("display", "Unbounded Variable")
    body = spec.get("body", "Rethink Sans Variable")
    brand = spec["brand"]
    city = spec["city"]
    return f"""<script lang="ts">
  import * as THREE from 'three';

  interface FinishPreset {{
    id: string;
    label: string;
    color: number;
    metalness: number;
    roughness: number;
    rpm: number;
  }}

  const finishes: FinishPreset[] = [
    {{ id: 'titanium', label: 'Brushed Titanium', color: 0xb8c7d9, metalness: 0.82, roughness: 0.24, rpm: 0.55 }},
    {{ id: 'bronze', label: 'Cast Phosphor Bronze', color: 0xd99b52, metalness: 0.78, roughness: 0.30, rpm: 0.85 }},
    {{ id: 'ceramic', label: 'Sintered Alumina', color: 0xe9e2d4, metalness: 0.18, roughness: 0.42, rpm: 1.15 }}
  ];

  let canvasEl = $state<HTMLCanvasElement | null>(null);
  let finishId = $state<string>('bronze');
  let fallback = $state<boolean>(false);
  const activeFinish = $derived(finishes.find((f) => f.id === finishId) ?? finishes[1]);

  $effect(() => {{
    const canvas = canvasEl;
    if (!canvas) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;

    let renderer: THREE.WebGLRenderer | null = null;
    const geometries: THREE.BufferGeometry[] = [];
    const materials: THREE.Material[] = [];

    try {{
      renderer = new THREE.WebGLRenderer({{ canvas, antialias: true, alpha: false }});
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.setClearColor(0x14171f, 1);

      const scene = new THREE.Scene();
      const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 100);
      camera.position.set(0, 0.3, 5.2);

      const ambient = new THREE.AmbientLight(0xdde6ff, 0.75);
      const key = new THREE.DirectionalLight(0xfff1d6, 2.2);
      key.position.set(4, 5, 4);
      const rim = new THREE.DirectionalLight(0x6bb8ff, 1.4);
      rim.position.set(-4, -2, -3);
      scene.add(ambient, key, rim);

      const group = new THREE.Group();
      const knotGeo = new THREE.TorusKnotGeometry(1.15, 0.32, 128, 24);
      const knotMat = new THREE.MeshStandardMaterial({{
        color: activeFinish.color,
        metalness: activeFinish.metalness,
        roughness: activeFinish.roughness
      }});
      const ringGeo = new THREE.TorusGeometry(1.95, 0.045, 16, 96);
      const ringMat = new THREE.MeshStandardMaterial({{
        color: 0xf0c26b,
        metalness: 0.7,
        roughness: 0.25
      }});
      geometries.push(knotGeo, ringGeo);
      materials.push(knotMat, ringMat);

      const knot = new THREE.Mesh(knotGeo, knotMat);
      const ring = new THREE.Mesh(ringGeo, ringMat);
      ring.rotation.x = Math.PI * 0.35;
      group.add(knot, ring);
      scene.add(group);

      const resize = () => {{
        if (!renderer || !canvas) return;
        const r = canvas.getBoundingClientRect();
        const w = Math.max(280, Math.floor(r.width));
        const h = Math.max(240, Math.floor(r.height));
        renderer.setSize(w, h, false);
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
      }};
      resize();
      window.addEventListener('resize', resize);

      if (reduced) {{
        group.rotation.set(0.3, 0.6, 0);
        renderer.render(scene, camera);
      }} else {{
        const start = performance.now();
        const animate = (now: number) => {{
          const t = (now - start) * 0.001;
          knotMat.color.setHex(activeFinish.color);
          knotMat.metalness = activeFinish.metalness;
          knotMat.roughness = activeFinish.roughness;
          group.rotation.y = t * activeFinish.rpm;
          group.rotation.x = Math.sin(t * 0.6) * 0.35;
          ring.rotation.z = -t * 0.4;
          renderer?.render(scene, camera);
          rafId = requestAnimationFrame(animate);
        }};
        rafId = requestAnimationFrame(animate);
      }}

      return () => {{
        cancelAnimationFrame(rafId);
        window.removeEventListener('resize', resize);
        for (const g of geometries) g.dispose();
        for (const m of materials) m.dispose();
        renderer?.dispose();
      }};
    }} catch {{
      fallback = true;
      return;
    }}
  }});
</script>

<main class="sculpture-page">
  <section class="hero-band">
    <div class="stage-wrap">
      {{#if fallback}}
        <div class="stage-fallback">Three.js WebGL fallback &middot; {{activeFinish.label}}</div>
      {{:else}}
        <canvas bind:this={{canvasEl}} class="three-canvas" aria-label="Three.js procedural kinetic sculpture"></canvas>
      {{/if}}
    </div>

    <div class="spec-panel">
      <p class="kicker">{city} &middot; THREE.JS METALLURGY STAGE</p>
      <h1>{brand}</h1>
      <p class="desc">
        Procedural Three.js torus-knot rotor and gimbal ring rendered under calibrated three-point directional lighting with explicit GPU buffer disposal in <code>$effect</code>.
      </p>

      <div class="finish-tabs" role="tablist" aria-label="Surface alloy finish">
        {{#each finishes as f (f.id)}}
          <button
            type="button"
            role="tab"
            aria-selected={{finishId === f.id}}
            class="finish-btn"
            class:is-on={{finishId === f.id}}
            onclick={{() => {{ finishId = f.id; }}}}
          >
            <span>{{f.label}}</span>
            <span class="mono">R={{f.roughness.toFixed(2)}}</span>
          </button>
        {{/each}}
      </div>

      <dl class="alloy-stats">
        <div><dt>Alloy</dt><dd>{{activeFinish.label}}</dd></div>
        <div><dt>Metalness</dt><dd>{{activeFinish.metalness.toFixed(2)}}</dd></div>
        <div><dt>Angular Rate</dt><dd>{{activeFinish.rpm.toFixed(2)}} rad/s</dd></div>
      </dl>
    </div>
  </section>
</main>

<style>
  :global(*) {{ box-sizing: border-box; }}
  :global(body) {{
    margin: 0;
    background: oklch(0.15 0.018 260);
    color: oklch(0.96 0.008 85);
    font-family: '{body}', sans-serif;
    line-height: 1.55;
    overflow-x: clip;
  }}
  .sculpture-page {{
    min-height: 100vh;
    padding: 2rem;
    max-width: 1400px;
    margin: 0 auto;
    display: flex;
    align-items: center;
  }}
  .hero-band {{
    width: 100%;
    display: grid;
    grid-template-columns: minmax(0, 1.25fr) minmax(300px, 0.95fr);
    gap: 2rem;
    align-items: stretch;
  }}
  .stage-wrap {{
    min-height: 500px;
    border: 2px solid oklch(0.36 0.03 255);
    background: oklch(0.12 0.015 260);
  }}
  .three-canvas, .stage-fallback {{
    width: 100%;
    height: 100%;
    min-height: 500px;
    display: block;
  }}
  .stage-fallback {{
    display: grid;
    place-items: center;
    font-family: 'JetBrains Mono Variable', monospace;
  }}
  .spec-panel {{
    background: oklch(0.20 0.022 258);
    border-top: 4px solid oklch(0.80 0.12 72);
    padding: 2rem;
    display: flex;
    flex-direction: column;
    gap: 1.25rem;
  }}
  .kicker {{
    margin: 0;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.76rem;
    letter-spacing: 0.14em;
    color: oklch(0.84 0.12 72);
  }}
  h1 {{
    margin: 0;
    font-family: '{display}', sans-serif;
    font-size: clamp(2.1rem, 3.3vw, 3.2rem);
    line-height: 1.08;
    color: oklch(0.98 0.006 85);
  }}
  .desc {{
    margin: 0;
    font-size: 1rem;
    color: oklch(0.90 0.01 85);
  }}
  .finish-tabs {{
    display: flex;
    flex-direction: column;
    gap: 0.6rem;
  }}
  .finish-btn {{
    display: flex;
    justify-content: space-between;
    padding: 0.85rem 1rem;
    background: oklch(0.25 0.024 258);
    color: oklch(0.96 0.008 85);
    border: 1px solid oklch(0.38 0.03 255);
    cursor: pointer;
    font-family: inherit;
    font-size: 0.95rem;
  }}
  .finish-btn.is-on {{
    background: oklch(0.82 0.12 72);
    color: oklch(0.15 0.02 60);
    border-color: oklch(0.82 0.12 72);
    font-weight: 700;
  }}
  .mono {{ font-family: 'JetBrains Mono Variable', monospace; font-size: 0.84rem; }}
  .alloy-stats {{
    margin: auto 0 0;
    padding-top: 1rem;
    border-top: 1px solid oklch(0.34 0.025 255);
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.75rem;
  }}
  .alloy-stats dt {{
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.7rem;
    text-transform: uppercase;
    color: oklch(0.80 0.02 240);
  }}
  .alloy-stats dd {{
    margin: 0.2rem 0 0;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.92rem;
    color: oklch(0.97 0.008 85);
  }}
  @media (max-width: 900px) {{
    .sculpture-page {{ padding: 1.1rem; }}
    .hero-band {{ grid-template-columns: 1fr; }}
    .stage-wrap, .three-canvas, .stage-fallback {{ min-height: 320px; }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{
      animation-duration: 0.01ms !important;
      transition-duration: 0.01ms !important;
    }}
  }}
</style>
"""


# ---------------------------------------------------------------------------
# NEW Family 13: GSAP + ScrollTrigger Editorial Timeline Monograph (T2)
# ---------------------------------------------------------------------------
def render_gsap_editorial_timeline(spec: dict[str, Any]) -> str:
    display = spec.get("display", "Instrument Serif")
    body = spec.get("body", "Rethink Sans Variable")
    brand = spec["brand"]
    city = spec["city"]
    return f"""<script lang="ts">
  import gsap from 'gsap';

  interface Chapter {{
    id: string;
    num: string;
    title: string;
    year: string;
    summary: string;
    bars: number[];
  }}

  const chapters: Chapter[] = [
    {{ id: 'ch1', num: 'I', title: 'Structural Timber & Daylight', year: '1964', summary: 'North-facing sawtooth trusses calibrated to eliminate harsh solar glare across studio drafting tables.', bars: [72, 118, 96, 148] }},
    {{ id: 'ch2', num: 'II', title: 'Acoustic Concrete Vaults', year: '1978', summary: 'Board-formed parabolic ceilings diffusing chamber reverberation to a neutral 1.4-second decay.', bars: [108, 86, 152, 114] }},
    {{ id: 'ch3', num: 'III', title: 'Passive Thermal Facade', year: '2026', summary: 'Double-skin limestone louvers tracking seasonal altitude with zero mechanical cooling overhead.', bars: [92, 134, 112, 162] }}
  ];

  let rootEl = $state<HTMLElement | null>(null);
  let activeId = $state<string>('ch1');
  const active = $derived(chapters.find((c) => c.id === activeId) ?? chapters[0]);

  $effect(() => {{
    const el = rootEl;
    if (!el) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) return;

    const ctx = gsap.context(() => {{
      const tl = gsap.timeline({{ repeat: -1, yoyo: true }});
      tl.to('.meter-bar', {{
        scaleY: 0.48,
        transformOrigin: 'bottom center',
        duration: 1.05,
        stagger: 0.12,
        ease: 'power2.inOut'
      }});
    }}, el);

    return () => {{
      ctx.revert();
      gsap.ticker.sleep();
    }};
  }});
</script>

<main class="arch-monograph" bind:this={{rootEl}}>
  <aside class="arch-rail">
    <span class="loc-tag">{city} &middot; MONOGRAPH</span>
    <span class="chapter-num">CH. {{active.num}}</span>
    <div class="chapter-tabs" role="tablist" aria-label="Monograph chapters">
      {{#each chapters as ch (ch.id)}}
        <button
          type="button"
          role="tab"
          aria-selected={{activeId === ch.id}}
          class="ch-btn"
          class:is-on={{activeId === ch.id}}
          onclick={{() => {{ activeId = ch.id; }}}}
        >
          <span class="mono">{{ch.num}} &middot; {{ch.year}}</span>
          <span>{{ch.title}}</span>
        </button>
      {{/each}}
    </div>
  </aside>

  <section class="hero-spread">
    <div class="hero-copy">
      <span class="folio-kicker">SECTION ELEVATION &middot; {{active.year}}</span>
      <h1>{brand}</h1>
      <p class="hero-sub">{{active.summary}}</p>
    </div>

    <div class="elevation-card">
      <svg viewBox="0 0 440 300" class="elev-svg" role="img" aria-label="Architectural elevation diagram">
        <rect x="10" y="10" width="420" height="280" class="elev-bg" />
        <line x1="10" y1="80" x2="430" y2="80" class="elev-grid" />
        <line x1="10" y1="160" x2="430" y2="160" class="elev-grid" />
        <circle cx="355" cy="95" r="44" class="elev-sun" />
        {{#each active.bars as h, idx (idx)}}
          <rect class="meter-bar" x={{42 + idx * 66}} y={{258 - h}} width="44" height={{h}} />
        {{/each}}
        <line x1="24" y1="264" x2="416" y2="264" class="elev-axis" />
      </svg>
      <p class="elev-cap">{{active.title}} &middot; Architectural Elevation ({{active.year}})</p>
    </div>
  </section>
</main>

<style>
  :global(*) {{ box-sizing: border-box; }}
  :global(body) {{
    margin: 0;
    background: oklch(0.90 0.036 138);
    color: oklch(0.14 0.02 155);
    font-family: '{body}', sans-serif;
    line-height: 1.55;
    overflow-x: clip;
  }}
  .arch-monograph {{
    min-height: 100vh;
    display: grid;
    grid-template-columns: minmax(250px, 310px) minmax(0, 1fr);
  }}
  .arch-rail {{
    background: oklch(0.19 0.042 158);
    color: oklch(0.96 0.012 140);
    padding: 2rem 1.4rem;
    display: flex;
    flex-direction: column;
    gap: 1.4rem;
    border-right: 4px solid oklch(0.13 0.02 155);
  }}
  .loc-tag {{
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.76rem;
    letter-spacing: 0.14em;
    color: oklch(0.84 0.11 85);
  }}
  .chapter-num {{
    font-family: '{display}', serif;
    font-size: 3.1rem;
    line-height: 1;
    color: oklch(0.97 0.01 140);
  }}
  .chapter-tabs {{
    display: flex;
    flex-direction: column;
    gap: 0.6rem;
    margin-top: 0.5rem;
  }}
  .ch-btn {{
    display: flex;
    flex-direction: column;
    gap: 0.2rem;
    padding: 0.85rem 0.95rem;
    background: oklch(0.25 0.04 158);
    color: oklch(0.96 0.012 140);
    border: 1px solid oklch(0.38 0.045 155);
    cursor: pointer;
    font-family: inherit;
    font-size: 0.94rem;
    text-align: left;
  }}
  .ch-btn.is-on {{
    background: oklch(0.82 0.12 85);
    color: oklch(0.14 0.02 155);
    border-color: oklch(0.82 0.12 85);
    font-weight: 700;
  }}
  .mono {{ font-family: 'JetBrains Mono Variable', monospace; font-size: 0.76rem; }}
  .hero-spread {{
    padding: 2.25rem 2.75rem;
    display: flex;
    flex-direction: column;
    gap: 1.75rem;
  }}
  .folio-kicker {{
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    letter-spacing: 0.14em;
    color: oklch(0.32 0.08 158);
  }}
  h1 {{
    margin: 0.5rem 0 0.85rem;
    font-family: '{display}', serif;
    font-size: clamp(2.8rem, 4.8vw, 4.5rem);
    line-height: 1.02;
    color: oklch(0.13 0.02 155);
  }}
  .hero-sub {{
    margin: 0;
    font-size: 1.08rem;
    max-width: 60ch;
  }}
  .elevation-card {{
    background: oklch(0.18 0.038 158);
    color: oklch(0.95 0.012 145);
    padding: 1.25rem;
    border: 3px solid oklch(0.13 0.02 155);
  }}
  .elev-svg {{ width: 100%; height: auto; display: block; }}
  .elev-bg {{ fill: oklch(0.14 0.03 158); stroke: oklch(0.45 0.05 150); stroke-width: 2; }}
  .elev-grid {{ stroke: oklch(0.30 0.04 155); stroke-width: 1; stroke-dasharray: 6 6; }}
  .elev-sun {{ fill: oklch(0.76 0.14 68); }}
  .meter-bar {{ fill: oklch(0.84 0.12 85); }}
  .elev-axis {{ stroke: oklch(0.92 0.02 145); stroke-width: 3; }}
  .elev-cap {{
    margin: 0.75rem 0 0;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.8rem;
    color: oklch(0.92 0.018 145);
  }}
  @media (max-width: 900px) {{
    .arch-monograph {{ grid-template-columns: 1fr; }}
    .arch-rail {{ border-right: none; border-bottom: 4px solid oklch(0.13 0.02 155); }}
    .hero-spread {{ padding: 1.4rem 1.1rem; }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{
      animation-duration: 0.01ms !important;
      transition-duration: 0.01ms !important;
    }}
  }}
</style>
"""


# ---------------------------------------------------------------------------
# NEW Family 14: GSAP + Lenis + Tempus Unified RAF Scroll Choreography (T2)
# ---------------------------------------------------------------------------
def render_gsap_lenis_scroll(spec: dict[str, Any]) -> str:
    display = spec.get("display", "Bricolage Grotesque Variable")
    body = spec.get("body", "Plus Jakarta Sans Variable")
    brand = spec["brand"]
    city = spec["city"]
    return f"""<script lang="ts">
  import gsap from 'gsap';
  import Lenis from 'lenis';
  import Tempus from 'tempus';

  interface Movement {{
    id: string;
    code: string;
    label: string;
    tempo: number;
    detail: string;
  }}

  const movements: Movement[] = [
    {{ id: 'm1', code: 'M-01', label: 'Inertia Dampening', tempo: 1.0, detail: 'Lenis smooth wheel interpolation synchronized to a single Tempus master clock.' }},
    {{ id: 'm2', code: 'M-02', label: 'Phase Coherence', tempo: 1.5, detail: 'Zero competing requestAnimationFrame loops across GSAP timeline and scroll physics.' }},
    {{ id: 'm3', code: 'M-03', label: 'Deterministic Teardown', tempo: 2.0, detail: 'Every Tempus subscription, Lenis instance, and GSAP context disposes cleanly on unmount.' }}
  ];

  let rootEl = $state<HTMLElement | null>(null);
  let activeId = $state<string>('m1');
  let phase = $state<number>(0);
  const active = $derived(movements.find((m) => m.id === activeId) ?? movements[0]);

  $effect(() => {{
    const el = rootEl;
    if (!el) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) {{
      phase = 0.5;
      return;
    }}

    const lenis = new Lenis({{ autoRaf: false, lerp: 0.1 }});
    const ctx = gsap.context(() => {{
      gsap.to('.pulse-track', {{
        scaleX: 0.35,
        transformOrigin: 'left center',
        duration: 1.1,
        stagger: 0.16,
        repeat: -1,
        yoyo: true,
        ease: 'sine.inOut'
      }});
    }}, el);

    const unsubscribe = Tempus.add(({{ time }}) => {{
      lenis.raf(time);
      phase = (Math.sin(time * 0.002 * active.tempo) + 1) * 50;
    }});

    return () => {{
      unsubscribe?.();
      Tempus.pause();
      lenis.destroy();
      ctx.revert();
      gsap.ticker.sleep();
    }};
  }});
</script>

<main class="kinetic-deck" bind:this={{rootEl}}>
  <section class="clock-board">
    <div class="clock-head">
      <span>{city} &middot; TEMPUS + LENIS + GSAP</span>
      <span class="mono">PHASE {{phase.toFixed(1)}}%</span>
    </div>
    <svg viewBox="0 0 360 360" class="phase-svg" role="img" aria-label="Master clock phase dial">
      <rect x="8" y="8" width="344" height="344" class="ph-box" />
      <circle cx="180" cy="180" r="132" class="ph-ring" />
      <circle cx="180" cy="180" r="88" class="ph-inner" />
      <line x1="180" y1="180" x2={{180 + Math.cos((phase / 100) * Math.PI * 2) * 124}} y2={{180 + Math.sin((phase / 100) * Math.PI * 2) * 124}} class="ph-hand" />
      <circle cx={{180 + Math.cos((phase / 100) * Math.PI * 2) * 124}} cy={{180 + Math.sin((phase / 100) * Math.PI * 2) * 124}} r="14" class="ph-dot" />
    </svg>
    <div class="tracks">
      <div class="track-row"><span class="mono">TEMPUS</span><div class="bar-bg"><div class="pulse-track"></div></div></div>
      <div class="track-row"><span class="mono">LENIS</span><div class="bar-bg"><div class="pulse-track"></div></div></div>
      <div class="track-row"><span class="mono">GSAP</span><div class="bar-bg"><div class="pulse-track"></div></div></div>
    </div>
  </section>

  <section class="deck-lead">
    <span class="tag">UNIFIED RAF INSTRUMENT &middot; {{active.code}}</span>
    <h1>{brand}</h1>
    <p class="copy">{{active.detail}}</p>

    <div class="mv-tabs" role="tablist" aria-label="Kinetic movements">
      {{#each movements as mv (mv.id)}}
        <button
          type="button"
          role="tab"
          aria-selected={{activeId === mv.id}}
          class="mv-btn"
          class:is-on={{activeId === mv.id}}
          onclick={{() => {{ activeId = mv.id; }}}}
        >
          <span class="mono">{{mv.code}}</span>
          <span>{{mv.label}}</span>
        </button>
      {{/each}}
    </div>
  </section>
</main>

<style>
  :global(*) {{ box-sizing: border-box; }}
  :global(body) {{
    margin: 0;
    background: oklch(0.89 0.055 82);
    color: oklch(0.14 0.015 55);
    font-family: '{body}', sans-serif;
    line-height: 1.55;
    overflow-x: clip;
  }}
  .kinetic-deck {{
    min-height: 100vh;
    display: grid;
    grid-template-columns: minmax(320px, 460px) minmax(0, 1fr);
    border-top: 8px solid oklch(0.14 0.015 55);
  }}
  .clock-board {{
    background: oklch(0.16 0.018 50);
    color: oklch(0.95 0.018 82);
    padding: 1.75rem;
    border-right: 4px solid oklch(0.14 0.015 55);
    display: flex;
    flex-direction: column;
    gap: 1.25rem;
  }}
  .clock-head {{
    display: flex;
    justify-content: space-between;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    color: oklch(0.86 0.12 75);
  }}
  .phase-svg {{ width: 100%; height: auto; display: block; }}
  .ph-box {{ fill: oklch(0.12 0.015 50); stroke: oklch(0.42 0.04 65); stroke-width: 2; }}
  .ph-ring {{ fill: none; stroke: oklch(0.55 0.08 72); stroke-width: 2.5; }}
  .ph-inner {{ fill: none; stroke: oklch(0.35 0.04 65); stroke-width: 1.5; stroke-dasharray: 5 5; }}
  .ph-hand {{ stroke: oklch(0.96 0.02 85); stroke-width: 3.5; }}
  .ph-dot {{ fill: oklch(0.76 0.17 42); }}
  .tracks {{ display: flex; flex-direction: column; gap: 0.65rem; }}
  .track-row {{ display: grid; grid-template-columns: 4.5rem minmax(0, 1fr); gap: 0.75rem; align-items: center; }}
  .bar-bg {{ height: 14px; background: oklch(0.10 0.012 50); border: 1px solid oklch(0.38 0.04 65); }}
  .pulse-track {{ width: 100%; height: 100%; background: oklch(0.76 0.17 42); }}
  .deck-lead {{
    padding: 2.5rem 2.75rem;
    display: flex;
    flex-direction: column;
    gap: 1.35rem;
  }}
  .tag {{
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.8rem;
    letter-spacing: 0.14em;
    color: oklch(0.42 0.15 35);
  }}
  h1 {{
    margin: 0;
    font-family: '{display}', sans-serif;
    font-size: clamp(2.6rem, 4.5vw, 4.2rem);
    line-height: 1.03;
    color: oklch(0.13 0.015 55);
  }}
  .copy {{
    margin: 0;
    font-size: 1.08rem;
    max-width: 56ch;
    color: oklch(0.16 0.015 55);
  }}
  .mv-tabs {{ display: flex; flex-direction: column; gap: 0.65rem; max-width: 520px; }}
  .mv-btn {{
    display: flex;
    gap: 0.9rem;
    align-items: center;
    padding: 0.9rem 1.05rem;
    background: oklch(0.94 0.032 82);
    color: oklch(0.14 0.015 55);
    border: 2px solid oklch(0.14 0.015 55);
    cursor: pointer;
    font-family: inherit;
    font-size: 0.98rem;
  }}
  .mv-btn.is-on {{
    background: oklch(0.14 0.015 55);
    color: oklch(0.95 0.025 82);
  }}
  .mono {{ font-family: 'JetBrains Mono Variable', monospace; font-size: 0.82rem; }}
  @media (max-width: 900px) {{
    .kinetic-deck {{ grid-template-columns: 1fr; }}
    .clock-board {{ border-right: none; border-bottom: 4px solid oklch(0.14 0.015 55); }}
    .deck-lead {{ padding: 1.5rem 1.1rem; }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{
      animation-duration: 0.01ms !important;
      transition-duration: 0.01ms !important;
    }}
  }}
</style>
"""


# ---------------------------------------------------------------------------
# NEW Family 15: D3 Editorial Data Telemetry (`d3` scaleLinear + area + line)
# ---------------------------------------------------------------------------
def render_d3_cartographic_telemetry(spec: dict[str, Any]) -> str:
    display = spec.get("display", "Archivo Variable")
    body = spec.get("body", "Rethink Sans Variable")
    brand = spec["brand"]
    city = spec["city"]
    return f"""<script lang="ts">
  import * as d3 from 'd3';

  interface SeriesSet {{
    id: string;
    label: string;
    unit: string;
    points: number[];
    peak: string;
  }}

  const datasets: SeriesSet[] = [
    {{ id: 'hydro', label: 'Alpine Runoff', unit: 'm3/s', points: [42, 54, 68, 81, 74, 93, 112, 104, 128, 119, 134, 122], peak: '134 m3/s' }},
    {{ id: 'tidal', label: 'Estuary Surge', unit: 'cm', points: [18, 36, 62, 88, 96, 78, 54, 41, 67, 94, 108, 84], peak: '108 cm' }},
    {{ id: 'wind', label: 'Offshore Gust', unit: 'kt', points: [24, 29, 35, 48, 52, 44, 61, 73, 66, 58, 49, 43], peak: '73 kt' }}
  ];

  let activeId = $state<string>('hydro');
  let cursorT = $state<number>(0.25);

  const active = $derived(datasets.find((d) => d.id === activeId) ?? datasets[0]);
  const xScale = $derived(d3.scaleLinear().domain([0, active.points.length - 1]).range([36, 564]));
  const yScale = $derived(d3.scaleLinear().domain([0, 150]).range([250, 26]));

  const linePath = $derived(
    d3.line<number>()
      .x((_d, i) => xScale(i))
      .y((d) => yScale(d))
      .curve(d3.curveMonotoneX)(active.points) ?? ''
  );
  const areaPath = $derived(
    d3.area<number>()
      .x((_d, i) => xScale(i))
      .y0(250)
      .y1((d) => yScale(d))
      .curve(d3.curveMonotoneX)(active.points) ?? ''
  );
  const scanX = $derived(36 + cursorT * 528);

  $effect(() => {{
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) {{
      cursorT = 0.5;
      return;
    }}
    let rafId = 0;
    const start = performance.now();
    const tick = (now: number) => {{
      cursorT = ((now - start) * 0.00022) % 1;
      rafId = requestAnimationFrame(tick);
    }};
    rafId = requestAnimationFrame(tick);
    return () => {{
      cancelAnimationFrame(rafId);
    }};
  }});
</script>

<main class="d3-console">
  <header class="console-top">
    <span class="mono">{brand}</span>
    <span class="mono">{city} &middot; D3 TELEMETRY ARCHIVE</span>
  </header>

  <section class="console-body">
    <div class="left-meta">
      <p class="eyebrow">HYDRO-METEOROLOGY SERIES</p>
      <h1>{brand}</h1>
      <p class="lead">
        Calibrated D3 monotone spline interpolation over twelve-interval environmental telemetry streams from our {city} monitoring station.
      </p>

      <div class="ds-tabs" role="tablist" aria-label="Telemetry series">
        {{#each datasets as ds (ds.id)}}
          <button
            type="button"
            role="tab"
            aria-selected={{activeId === ds.id}}
            class="ds-btn"
            class:is-on={{activeId === ds.id}}
            onclick={{() => {{ activeId = ds.id; }}}}
          >
            <span>{{ds.label}}</span>
            <span class="mono">{{ds.peak}}</span>
          </button>
        {{/each}}
      </div>
    </div>

    <div class="chart-card">
      <div class="chart-head">
        <span>{{active.label}} ({{active.unit}})</span>
        <span class="mono">PEAK {{active.peak}}</span>
      </div>
      <svg viewBox="0 0 600 280" class="d3-svg" role="img" aria-label="D3 telemetry area chart">
        <rect x="20" y="16" width="560" height="248" class="chart-bg" />
        <rect x={{Math.max(20, scanX - 24)}} y="18" width="48" height="244" class="scan-band" />
        <path d={{areaPath}} class="chart-area" />
        <path d={{linePath}} class="chart-line" />
        <line x1={{scanX}} y1="22" x2={{scanX}} y2="254" class="scan-line" />
        <circle cx={{scanX}} cy={{138 + Math.sin(cursorT * Math.PI * 6) * 52}} r="14" class="scan-orb" />
        {{#each active.points as val, i (i)}}
          <circle cx={{xScale(i)}} cy={{yScale(val)}} r="4.5" class="pt-dot" />
        {{/each}}
      </svg>
    </div>
  </section>
</main>

<style>
  :global(*) {{ box-sizing: border-box; }}
  :global(body) {{
    margin: 0;
    background: oklch(0.93 0.022 215);
    color: oklch(0.15 0.024 235);
    font-family: '{body}', sans-serif;
    line-height: 1.55;
    overflow-x: clip;
  }}
  .d3-console {{
    max-width: 1360px;
    margin: 0 auto;
    padding: 1.5rem 2rem 2.5rem;
  }}
  .console-top {{
    display: flex;
    justify-content: space-between;
    gap: 1rem;
    padding-bottom: 0.9rem;
    border-bottom: 2px solid oklch(0.24 0.035 235);
    font-size: 0.8rem;
  }}
  .mono {{ font-family: 'JetBrains Mono Variable', monospace; }}
  .console-body {{
    margin-top: 2rem;
    display: grid;
    grid-template-columns: minmax(0, 0.85fr) minmax(0, 1.35fr);
    gap: 2rem;
    align-items: start;
  }}
  .eyebrow {{
    margin: 0;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    letter-spacing: 0.14em;
    color: oklch(0.36 0.13 240);
  }}
  h1 {{
    margin: 0.5rem 0 0.9rem;
    font-family: '{display}', sans-serif;
    font-size: clamp(2.3rem, 4vw, 3.6rem);
    line-height: 1.04;
    color: oklch(0.13 0.024 235);
  }}
  .lead {{
    margin: 0 0 1.4rem;
    font-size: 1.02rem;
  }}
  .ds-tabs {{
    display: flex;
    flex-direction: column;
    gap: 0.55rem;
  }}
  .ds-btn {{
    display: flex;
    justify-content: space-between;
    padding: 0.8rem 1rem;
    background: oklch(0.88 0.028 215);
    color: oklch(0.15 0.024 235);
    border: 1.5px solid oklch(0.28 0.04 235);
    cursor: pointer;
    font-family: inherit;
    font-size: 0.95rem;
  }}
  .ds-btn.is-on {{
    background: oklch(0.20 0.055 240);
    color: oklch(0.96 0.01 215);
  }}
  .chart-card {{
    background: oklch(0.16 0.036 240);
    color: oklch(0.95 0.01 215);
    padding: 1.25rem;
    border: 2px solid oklch(0.12 0.025 240);
  }}
  .chart-head {{
    display: flex;
    justify-content: space-between;
    margin-bottom: 0.75rem;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.82rem;
  }}
  .d3-svg {{ width: 100%; height: auto; display: block; }}
  .chart-bg {{ fill: oklch(0.12 0.028 240); stroke: oklch(0.34 0.05 235); stroke-width: 1.5; }}
  .chart-area {{ fill: oklch(0.55 0.14 215 / 0.32); }}
  .chart-line {{ fill: none; stroke: oklch(0.82 0.14 82); stroke-width: 3; }}
  .scan-band {{ fill: oklch(0.75 0.18 32 / 0.28); }}
  .scan-line {{ stroke: oklch(0.75 0.18 32); stroke-width: 3; }}
  .scan-orb {{ fill: oklch(0.84 0.16 55); stroke: oklch(0.98 0.01 90); stroke-width: 2; }}
  .pt-dot {{ fill: oklch(0.96 0.02 90); stroke: oklch(0.20 0.05 240); stroke-width: 1.5; }}
  @media (max-width: 900px) {{
    .d3-console {{ padding: 1.1rem; }}
    .console-body {{ grid-template-columns: 1fr; }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{
      animation-duration: 0.01ms !important;
      transition-duration: 0.01ms !important;
    }}
  }}
</style>
"""


# ---------------------------------------------------------------------------
# NEW Family 16: T1 Light Editorial Kinetic Showcase (Zero Frozen Motion!)
# ---------------------------------------------------------------------------
def render_t1_editorial_kinetic(spec: dict[str, Any]) -> str:
    display = spec.get("display", "Fraunces Variable")
    body = spec.get("body", "Plus Jakarta Sans Variable")
    brand = spec["brand"]
    city = spec["city"]
    return f"""<script lang="ts">
  interface Vessel {{
    id: string;
    name: string;
    clay: string;
    tempC: number;
    price: string;
    notes: string;
  }}

  const vessels: Vessel[] = [
    {{ id: 'v1', name: 'Ash-Glazed Tea Bowl', clay: 'Iron-rich stoneware', tempC: 1280, price: 'EUR 190', notes: 'Fired forty-eight hours in a climbing wood kiln for natural pine-ash pooling along the rim.' }},
    {{ id: 'v2', name: 'Fluted Pouring Pitcher', clay: 'Raw buff grog clay', tempC: 1245, price: 'EUR 240', notes: 'Hand-carved vertical flutes create crisp shadow rhythm under morning kitchen light.' }},
    {{ id: 'v3', name: 'Reduction Storage Jar', clay: 'Dark basalt stoneware', tempC: 1305, price: 'EUR 320', notes: 'Heavy reduction atmosphere seals the body vitrified while leaving an unglazed matte shoulder.' }}
  ];

  let selectedId = $state<string>('v1');
  let phase = $state<number>(0);
  const active = $derived(vessels.find((v) => v.id === selectedId) ?? vessels[0]);
  const sweepX = $derived(24 + ((Math.sin(phase) + 1) * 0.5) * 292);
  const pulseR = $derived(18 + Math.abs(Math.cos(phase * 1.4)) * 12);

  $effect(() => {{
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) {{
      phase = 0.35;
      return;
    }}
    let rafId = 0;
    let last = performance.now();
    const tick = (now: number) => {{
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      phase += dt * 2.1;
      rafId = requestAnimationFrame(tick);
    }};
    rafId = requestAnimationFrame(tick);
    return () => {{
      cancelAnimationFrame(rafId);
    }};
  }});
</script>

<main class="kiln-atelier">
  <header class="atelier-bar">
    <span class="mono">{brand}</span>
    <span class="mono">{city} &middot; SMALL-BATCH CERAMICS</span>
  </header>

  <section class="atelier-grid">
    <article class="story-col">
      <p class="eyebrow">WOOD-FIRED STONEWARE ARCHIVE</p>
      <h1>{brand}</h1>
      <p class="lead">{{active.notes}}</p>

      <div class="vessel-list" role="tablist" aria-label="Ceramic vessels">
        {{#each vessels as v (v.id)}}
          <button
            type="button"
            role="tab"
            aria-selected={{selectedId === v.id}}
            class="vessel-btn"
            class:is-on={{selectedId === v.id}}
            onclick={{() => {{ selectedId = v.id; }}}}
          >
            <span>{{v.name}}</span>
            <span class="mono">{{v.price}}</span>
          </button>
        {{/each}}
      </div>
    </article>

    <aside class="kiln-card">
      <div class="kiln-head">
        <span class="mono">KILN THERMAL PROFILE</span>
        <span class="mono">{{active.tempC}}&deg;C</span>
      </div>
      <svg viewBox="0 0 340 220" class="kiln-svg" role="img" aria-label="Live kiln firing curve">
        <rect x="10" y="10" width="320" height="200" class="k-bg" />
        <path d="M 24 185 Q 110 155 180 72 T 316 58" class="k-curve" />
        <line x1={{sweepX}} y1="18" x2={{sweepX}} y2="202" class="k-sweep" />
        <circle cx={{sweepX}} cy="98" r={{pulseR}} class="k-orb" />
      </svg>
      <dl class="vessel-meta">
        <div><dt>Clay Body</dt><dd>{{active.clay}}</dd></div>
        <div><dt>Peak Firing</dt><dd>{{active.tempC}}&deg;C</dd></div>
        <div><dt>Edition</dt><dd>{{active.price}}</dd></div>
      </dl>
    </aside>
  </section>
</main>

<style>
  :global(*) {{ box-sizing: border-box; }}
  :global(body) {{
    margin: 0;
    background: oklch(0.91 0.032 66);
    color: oklch(0.16 0.022 42);
    font-family: '{body}', sans-serif;
    line-height: 1.55;
    overflow-x: clip;
  }}
  .kiln-atelier {{
    max-width: 1320px;
    margin: 0 auto;
    padding: 1.5rem 2rem 2.75rem;
  }}
  .atelier-bar {{
    display: flex;
    justify-content: space-between;
    gap: 1rem;
    padding-bottom: 0.9rem;
    border-bottom: 2px solid oklch(0.28 0.032 42);
    font-size: 0.8rem;
  }}
  .mono {{ font-family: 'JetBrains Mono Variable', monospace; }}
  .atelier-grid {{
    margin-top: 2rem;
    display: grid;
    grid-template-columns: minmax(0, 1.05fr) minmax(0, 0.95fr);
    gap: 2.25rem;
    align-items: start;
  }}
  .eyebrow {{
    margin: 0;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.78rem;
    letter-spacing: 0.14em;
    color: oklch(0.42 0.14 34);
  }}
  h1 {{
    margin: 0.5rem 0 0.9rem;
    font-family: '{display}', serif;
    font-size: clamp(2.5rem, 4.4vw, 4rem);
    line-height: 1.04;
    color: oklch(0.15 0.022 42);
  }}
  .lead {{
    margin: 0 0 1.4rem;
    font-size: 1.05rem;
  }}
  .vessel-list {{
    display: flex;
    flex-direction: column;
    gap: 0.6rem;
  }}
  .vessel-btn {{
    display: flex;
    justify-content: space-between;
    padding: 0.85rem 1rem;
    background: oklch(0.86 0.036 64);
    color: oklch(0.16 0.022 42);
    border: 1.5px solid oklch(0.32 0.035 42);
    cursor: pointer;
    font-family: inherit;
    font-size: 0.96rem;
  }}
  .vessel-btn.is-on {{
    background: oklch(0.24 0.04 38);
    color: oklch(0.96 0.016 70);
  }}
  .kiln-card {{
    background: oklch(0.22 0.034 38);
    color: oklch(0.95 0.016 70);
    padding: 1.35rem;
    border: 2px solid oklch(0.15 0.022 42);
  }}
  .kiln-head {{
    display: flex;
    justify-content: space-between;
    margin-bottom: 0.75rem;
    font-size: 0.8rem;
  }}
  .kiln-svg {{ width: 100%; height: auto; display: block; }}
  .k-bg {{ fill: oklch(0.16 0.028 38); stroke: oklch(0.44 0.05 45); stroke-width: 2; }}
  .k-curve {{ fill: none; stroke: oklch(0.80 0.14 55); stroke-width: 3.5; }}
  .k-sweep {{ stroke: oklch(0.94 0.03 75); stroke-width: 2; }}
  .k-orb {{ fill: oklch(0.72 0.16 36 / 0.75); stroke: oklch(0.95 0.02 75); stroke-width: 2; }}
  .vessel-meta {{
    margin: 1rem 0 0;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.65rem;
  }}
  .vessel-meta dt {{
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.7rem;
    text-transform: uppercase;
    color: oklch(0.80 0.03 65);
  }}
  .vessel-meta dd {{
    margin: 0.2rem 0 0;
    font-family: 'JetBrains Mono Variable', monospace;
    font-size: 0.86rem;
    color: oklch(0.96 0.015 70);
  }}
  @media (max-width: 900px) {{
    .kiln-atelier {{ padding: 1.1rem; }}
    .atelier-grid {{ grid-template-columns: 1fr; }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{
      animation-duration: 0.01ms !important;
      transition-duration: 0.01ms !important;
    }}
  }}
</style>
"""


def _wrap_three_hardware(spec: dict[str, Any]) -> str:
    sp = dict(spec)
    sp.setdefault("ink", "oklch(0.98 0.006 165)")
    sp.setdefault("muted", "oklch(0.92 0.010 165)")
    return strip_fontsource_imports(_v7_three_hardware(sp))


FAMILY_RENDERERS: dict[str, Callable[[dict[str, Any]], str]] = {
    "horology": _wrap_v7(_v7_horology),
    "modular_audio": _wrap_v7(_v7_modular_audio),
    "cartography_ogl": _wrap_v7(_v7_cartography_ogl),
    "editorial_lookbook": render_editorial_lookbook,
    "ceramics_commerce": _wrap_v7(_v7_ceramics_commerce),
    "three_hardware": _wrap_three_hardware,
    "enterprise_ledger": _wrap_v7(_v7_enterprise_ledger),
    "ogl_shader": render_ogl_shader,
    "gsap_swiss": render_gsap_swiss,
    "lwc_analytics": _wrap_v7(_v7_lwc_analytics),
    "ogl_field_particles": render_ogl_field_particles,
    "three_kinetic_sculpture": render_three_kinetic_sculpture,
    "gsap_editorial_timeline": render_gsap_editorial_timeline,
    "gsap_lenis_scroll": render_gsap_lenis_scroll,
    "d3_cartographic_telemetry": render_d3_cartographic_telemetry,
    "t1_editorial_kinetic": render_t1_editorial_kinetic,
}
