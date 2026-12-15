"""Part 1 (Apps 01-10) of the 20x T3 OGL WebGL2 Custom GLSL Shader Svelte 5.60 pack."""
from __future__ import annotations

from typing import Any


def make_row(
    system_prompt: str,
    rid: str,
    world: str,
    prompt: str,
    think: str,
    svelte_code: str,
) -> tuple[str, dict[str, Any]]:
    row: dict[str, Any] = {
        "id": rid,
        "source": "v9_scale_t3_ogl_20",
        "tier": "T3",
        "motion_tier": "T3",
        "eval_bucket": "motion_webgl",
        "interaction_mode": "single_shot",
        "mode": "think",
        "is_multimodal": False,
        "tools": [],
        "images": [],
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt.strip()},
            {
                "role": "assistant",
                "reasoning_content": think.strip(),
                "content": f"```svelte\n// src/App.svelte\n{svelte_code.strip()}\n```",
            },
        ],
    }
    return world, row


# =============================================================================
# 01. Catania Volcanology Observatory (Etna) — Domain-Warped Quintic FBM Magma
#     World: W28_volcanic_basalt_sculpture (Dark, max_radius 0.25rem, no blur)
#     Fonts: Syne Variable / Rethink Sans Variable / JetBrains Mono Variable
# =============================================================================
def build_01_catania_magma_fbm(system_prompt: str) -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 dark-mode domain-warped FBM magma-conduit thermal observatory for Catania Volcanology "
        "Observatory (Mount Etna) in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use basalt-charcoal and "
        "molten-amber OKLCH tokens with crisp <=4px corners, zero blur, Syne Variable display, Rethink Sans "
        "Variable body copy, and JetBrains Mono Variable telemetry. Provide crater-vent presets, a shear-warp "
        "slider, live pointer thermal plume sampling, reduced-motion static rendering, and clean WebGL teardown."
    )
    think = (
        "For Catania Volcanology Observatory, I will use a volcanic basalt palette in OKLCH (dark ground "
        "oklch(0.125 0.008 40), ivory ink oklch(0.95 0.012 75) for >85 APCA Lc, molten amber accent) with "
        "Syne Variable for display and Rethink Sans Variable for body. Layout: top telemetry masthead, "
        "panoramic OGL stage, and bottom vent-metric strip. In the fragment shader, double-nested quintic FBM "
        "advects molten filaments around the pointer heat-source. I will mount gl.canvas into hostEl inside "
        "a single $effect, bridge reactive controls via a plain object, honor prefers-reduced-motion with a "
        "static frame, and dispose RAF, ResizeObserver, listeners, WEBGL_lose_context, and gl.canvas.remove()."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const VENTS = [
    { id: 'se', name: 'Southeast Crater', tempC: 1084, scale: 2.4, gain: 1.35, hue: 0.0 },
    { id: 'bn', name: 'Bocca Nuova', tempC: 962, scale: 3.1, gain: 1.05, hue: 0.14 },
    { id: 'vo', name: 'Voragine Conduit', tempC: 1148, scale: 1.9, gain: 1.65, hue: -0.06 }
  ] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let ventIdx = $state(0);
  let warpGain = $state(1.25);
  let probeC = $state(1084);
  const current = $derived(VENTS[ventIdx]);

  const bridge = {
    scale: 2.4,
    gain: 1.25,
    hue: 0.0,
    px: 0.5,
    py: 0.5,
    draw: null as (() => void) | null
  };

  $effect(() => {
    const v = VENTS[ventIdx];
    bridge.scale = v.scale;
    bridge.gain = warpGain * v.gain;
    bridge.hue = v.hue;
    bridge.draw?.();
  });

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: Renderer;
    try {
      renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true });
    } catch {
      host.textContent = 'WebGL2 unavailable.';
      return;
    }
    const gl = renderer.gl;
    host.appendChild(gl.canvas);

    const vertex = `
      attribute vec2 position;
      attribute vec2 uv;
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = vec4(position, 0.0, 1.0);
      }
    `;
    const fragment = `
      precision highp float;
      uniform float uTime;
      uniform float uScale;
      uniform float uGain;
      uniform float uHue;
      uniform vec2 uRes;
      uniform vec2 uPtr;
      varying vec2 vUv;

      float hash21(vec2 p) {
        p = fract(p * vec2(127.1, 311.7));
        p += dot(p, p + 34.53);
        return fract(p.x * p.y);
      }
      float qNoise(vec2 p) {
        vec2 i = floor(p);
        vec2 f = fract(p);
        vec2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
        return mix(
          mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x),
          mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x),
          u.y
        );
      }
      float fbm(vec2 p) {
        float acc = 0.0;
        float amp = 0.52;
        mat2 rot = mat2(0.80, -0.60, 0.60, 0.80);
        for (int i = 0; i < 5; i++) {
          acc += amp * qNoise(p);
          p = rot * p * 2.03 + vec2(3.1, 1.7);
          amp *= 0.49;
        }
        return acc;
      }
      void main() {
        vec2 asp = vec2(uRes.x / max(uRes.y, 1.0), 1.0);
        vec2 p = (vUv - 0.5) * asp * uScale;
        vec2 m = (uPtr - 0.5) * asp * uScale;
        float dist = length(p - m);
        vec2 q = vec2(fbm(p + vec2(0.0, uTime * 0.16)), fbm(p + vec2(4.7, -uTime * 0.12)));
        vec2 r = vec2(fbm(p + uGain * q + vec2(1.9, uTime * 0.21)), fbm(p + uGain * q + vec2(8.3, -uTime * 0.17)));
        float heat = fbm(p + 1.55 * r) + exp(-dist * 2.2) * 0.28;
        float crust = smoothstep(0.28, 0.78, heat);
        float fissure = smoothstep(0.62, 0.94, heat);
        vec3 basalt = vec3(0.06, 0.055, 0.058);
        vec3 ember = vec3(0.76 + uHue * 0.4, 0.24, 0.07);
        vec3 core = vec3(0.99, 0.76, 0.34);
        vec3 col = mix(basalt, ember, crust);
        col = mix(col, core, fissure);
        float ring = exp(-abs(dist - 0.22) * 24.0) * 0.42;
        gl_FragColor = vec4(col + vec3(0.95, 0.62, 0.25) * ring, 1.0);
      }
    `;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: {
        uTime: { value: 0 },
        uScale: { value: bridge.scale },
        uGain: { value: bridge.gain },
        uHue: { value: bridge.hue },
        uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] },
        uPtr: { value: [bridge.px, bridge.py] }
      }
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    const t0 = performance.now();

    const drawFrame = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 3.8 : (now - t0) * 0.001;
      program.uniforms.uScale.value = bridge.scale;
      program.uniforms.uGain.value = bridge.gain;
      program.uniforms.uHue.value = bridge.hue;
      program.uniforms.uPtr.value = [bridge.px, bridge.py];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(drawFrame);
    };

    const syncSize = (): void => {
      const w = host.clientWidth || 1;
      const h = host.clientHeight || 1;
      renderer.setSize(w, h);
      program.uniforms.uRes.value = [w, h];
      if (reduced) drawFrame(t0);
    };

    const onMove = (ev: PointerEvent): void => {
      const rect = host.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      bridge.px = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      bridge.py = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top) / rect.height));
      const base = VENTS[ventIdx].tempC;
      probeC = Math.round(base + 110 * Math.sin(bridge.px * 4.2) * Math.cos(bridge.py * 3.1));
      if (reduced) drawFrame(t0);
    };

    bridge.draw = reduced ? () => drawFrame(t0) : null;
    syncSize();
    const ro = new ResizeObserver(syncSize);
    ro.observe(host);
    window.addEventListener('pointermove', onMove, { passive: true });
    drawFrame(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener('pointermove', onMove);
      bridge.draw = null;
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });
</script>

<main class="etna-shell">
  <header class="masthead">
    <div class="title-block">
      <span class="eyebrow">CATANIA VOLCANOLOGY OBSERVATORY · 37.75°N 14.99°E</span>
      <h1>Etna Conduit Flux</h1>
      <p class="summary">Quintic domain-warped FBM magma advection over basalt crust fissures. Active vent: {current.name}.</p>
    </div>
    <div class="controls">
      <div class="vent-tabs" role="radiogroup" aria-label="Crater vent preset">
        {#each VENTS as v, i (v.id)}
          <button
            type="button"
            role="radio"
            aria-checked={ventIdx === i}
            class={['vent-btn', ventIdx === i && 'active']}
            onclick={() => (ventIdx = i)}
          >
            {v.name}
          </button>
        {/each}
      </div>
      <label class="warp-slider">
        <span>SHEAR WARP {warpGain.toFixed(2)}×</span>
        <input type="range" min="0.6" max="2.0" step="0.05" bind:value={warpGain} />
      </label>
    </div>
  </header>

  <section class="stage-frame" aria-label="Magma thermal shader stage">
    <div class="stage" bind:this={hostEl}></div>
  </section>

  <footer class="strip">
    <span>PROBE <strong>{probeC} °C</strong></span>
    <span>VENT BASELINE <strong>{current.tempC} °C</strong></span>
    <span>DOMAIN SCALE <strong>{current.scale.toFixed(1)} km</strong></span>
  </footer>
</main>

<style>
  :global(:root) {
    --ground: oklch(0.125 0.008 40);
    --surface: oklch(0.175 0.012 40);
    --ink: oklch(0.95 0.012 75);
    --muted: oklch(0.90 0.014 72);
    --amber: oklch(0.72 0.19 52);
    --rule: oklch(0.30 0.018 44);
  }
  :global(body) {
    margin: 0;
    background: var(--ground);
    color: var(--ink);
    font-family: 'Rethink Sans Variable', sans-serif;
    font-size: 1rem;
  }
  .etna-shell {
    min-height: 100svh;
    max-width: 88rem;
    margin: 0 auto;
    padding: 1rem;
    box-sizing: border-box;
    display: grid;
    grid-template-rows: auto minmax(24rem, 1fr) auto;
    gap: 0.85rem;
  }
  .masthead {
    display: grid;
    grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
    gap: 1rem;
    align-items: end;
    background: var(--surface);
    border: 1px solid var(--rule);
    border-top: 2px solid var(--amber);
    border-radius: 3px;
    padding: 1rem 1.15rem;
  }
  .eyebrow, .warp-slider span, .strip {
    font-family: 'JetBrains Mono Variable', monospace;
  }
  .eyebrow {
    display: block;
    margin: 0 0 0.3rem;
    font-size: 0.72rem;
    letter-spacing: 0.08em;
    color: var(--amber);
  }
  h1 {
    margin: 0 0 0.35rem;
    font-family: 'Syne Variable', sans-serif;
    font-weight: 700;
    font-size: clamp(2.65rem, 4.2vw, 3.5rem);
    line-height: 1.02;
  }
  .summary {
    margin: 0;
    font-size: 0.96rem;
    line-height: 1.45;
    color: var(--muted);
  }
  .controls {
    display: grid;
    gap: 0.6rem;
    min-width: 0;
  }
  .vent-tabs {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.4rem;
  }
  .vent-btn {
    padding: 0.55rem 0.6rem;
    border: 1px solid var(--rule);
    border-radius: 2px;
    background: var(--ground);
    color: var(--ink);
    font: 600 0.82rem/1.15 inherit;
    cursor: pointer;
  }
  .vent-btn.active {
    background: var(--amber);
    border-color: var(--amber);
    color: oklch(0.13 0.01 40);
  }
  .warp-slider {
    display: grid;
    gap: 0.25rem;
    font-size: 0.74rem;
    color: var(--muted);
  }
  .warp-slider input {
    width: 100%;
    accent-color: var(--amber);
  }
  .stage-frame {
    position: relative;
    border: 1px solid var(--rule);
    border-radius: 3px;
    overflow: hidden;
    min-height: 24rem;
  }
  .stage {
    position: relative;
    width: 100%;
    height: 100%;
    min-height: 24rem;
  }
  .stage :global(canvas) {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
  }
  .strip {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 0.75rem;
    padding: 0.7rem 1rem;
    background: var(--surface);
    border: 1px solid var(--rule);
    border-radius: 3px;
    font-size: 0.78rem;
    color: var(--muted);
  }
  .strip strong {
    color: var(--ink);
    font-variant-numeric: tabular-nums;
  }
  button:focus-visible, input:focus-visible {
    outline: 2px solid var(--amber);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    .etna-shell, h1, .summary {
      opacity: 1;
      transition: none;
    }
  }
  @media (max-width: 860px) {
    .masthead, .vent-tabs {
      grid-template-columns: 1fr;
    }
  }
</style>"""
    return make_row(system_prompt, "v9_scale_t3_ogl_01_catania_magma_fbm", "W28_volcanic_basalt_sculpture", prompt, think, code)


# =============================================================================
# 02. Palau Pelagic Reef Station — Voronoi Underwater Caustic Refraction
#     World: W22_maritime_radar_slate (Dark, max_radius 0.375rem, no blur)
#     Fonts: Archivo Variable / Rethink Sans Variable / JetBrains Mono Variable
# =============================================================================
def build_02_palau_voronoi_caustics(system_prompt: str) -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 dark-mode Voronoi underwater caustic refraction monitor for Palau Pelagic Reef Station "
        "in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use deep maritime slate and bioluminescent cyan "
        "OKLCH tokens with <=6px corners, zero blur, Archivo Variable display, Rethink Sans Variable body, "
        "and JetBrains Mono Variable metrics. Arrange a left vertical control rail beside a tall caustic "
        "refraction stage with depth-stratum presets, swell-dispersion slider, pointer caustic lens, and "
        "full prefers-reduced-motion support."
    )
    think = (
        "For Palau Pelagic Reef Station, I will use a maritime slate dark palette (oklch(0.14 0.02 232) ground, "
        "oklch(0.94 0.012 220) body ink for high APCA contrast, cyan accent oklch(0.76 0.15 198)) with "
        "Archivo Variable display and Rethink Sans Variable copy. Layout: fixed-proportion left sidebar rail "
        "paired with a full-height WebGL2 stage. The fragment shader computes second-order F2-F1 cellular "
        "Voronoi ridges with RGB chromatic dispersion shifted by the pointer vector. OGL mounts gl.canvas into "
        "hostEl and disposes all listeners, RAF, ResizeObserver, and WEBGL_lose_context cleanly."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const STRATA = [
    { code: 'EP-08', label: 'Epipelagic 8m', cells: 5.5, speed: 0.72, lux: 48200 },
    { code: 'MS-24', label: 'Reef Wall 24m', cells: 7.2, speed: 0.56, lux: 16400 },
    { code: 'TW-55', label: 'Twilight 55m', cells: 9.0, speed: 0.41, lux: 3120 }
  ] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let stratumIdx = $state(0);
  let dispersion = $state(0.035);
  let irradiance = $state(48200);
  const stratum = $derived(STRATA[stratumIdx]);

  const ref = {
    cells: 5.5,
    speed: 0.72,
    disp: 0.035,
    px: 0.5,
    py: 0.5,
    draw: null as (() => void) | null
  };

  $effect(() => {
    const s = STRATA[stratumIdx];
    ref.cells = s.cells;
    ref.speed = s.speed;
    ref.disp = dispersion;
    ref.draw?.();
  });

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: Renderer;
    try {
      renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true });
    } catch {
      host.textContent = 'WebGL2 unavailable.';
      return;
    }
    const gl = renderer.gl;
    host.appendChild(gl.canvas);

    const vertex = `
      attribute vec2 position;
      attribute vec2 uv;
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = vec4(position, 0.0, 1.0);
      }
    `;
    const fragment = `
      precision highp float;
      uniform float uTime;
      uniform float uCells;
      uniform float uSpeed;
      uniform float uDisp;
      uniform vec2 uRes;
      uniform vec2 uPtr;
      varying vec2 vUv;

      vec2 hash22(vec2 p) {
        vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
        p3 += dot(p3, p3.yzx + 33.33);
        return fract((p3.xx + p3.yz) * p3.zy);
      }
      float causticLayer(vec2 uv, float t) {
        vec2 n = floor(uv);
        vec2 f = fract(uv);
        float d1 = 8.0;
        float d2 = 8.0;
        for (int j = -1; j <= 1; j++) {
          for (int i = -1; i <= 1; i++) {
            vec2 g = vec2(float(i), float(j));
            vec2 o = hash22(n + g);
            o = 0.5 + 0.42 * sin(t + 6.2831 * o);
            float d = length(g + o - f);
            if (d < d1) {
              d2 = d1;
              d1 = d;
            } else if (d < d2) {
              d2 = d;
            }
          }
        }
        return exp(-6.5 * (d2 - d1));
      }
      void main() {
        vec2 asp = vec2(uRes.x / max(uRes.y, 1.0), 1.0);
        vec2 p = (vUv - 0.5) * asp;
        vec2 m = (uPtr - 0.5) * asp;
        vec2 lens = p - m;
        float r = length(lens);
        vec2 warped = p + normalize(lens + 0.0001) * exp(-r * 3.2) * 0.14;
        float t = uTime * uSpeed;
        float cR = causticLayer((warped + vec2(uDisp, 0.0)) * uCells, t) + 0.5 * causticLayer(warped * uCells * 1.65 + 2.1, -t * 0.8);
        float cG = causticLayer(warped * uCells, t) + 0.5 * causticLayer(warped * uCells * 1.65 + 2.1, -t * 0.8);
        float cB = causticLayer((warped - vec2(uDisp, 0.0)) * uCells, t) + 0.5 * causticLayer(warped * uCells * 1.65 + 2.1, -t * 0.8);
        vec3 deep = mix(vec3(0.02, 0.07, 0.13), vec3(0.05, 0.18, 0.28), vUv.y);
        vec3 light = vec3(cR * 0.58, cG * 0.88, cB * 1.05);
        vec3 col = deep + light * 0.72 + vec3(0.24, 0.85, 0.92) * exp(-r * 4.5) * 0.28;
        gl_FragColor = vec4(col, 1.0);
      }
    `;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: {
        uTime: { value: 0 },
        uCells: { value: ref.cells },
        uSpeed: { value: ref.speed },
        uDisp: { value: ref.disp },
        uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] },
        uPtr: { value: [ref.px, ref.py] }
      }
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    const t0 = performance.now();

    const renderLoop = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 2.6 : (now - t0) * 0.001;
      program.uniforms.uCells.value = ref.cells;
      program.uniforms.uSpeed.value = ref.speed;
      program.uniforms.uDisp.value = ref.disp;
      program.uniforms.uPtr.value = [ref.px, ref.py];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(renderLoop);
    };

    const onResize = (): void => {
      const w = host.clientWidth || 1;
      const h = host.clientHeight || 1;
      renderer.setSize(w, h);
      program.uniforms.uRes.value = [w, h];
      if (reduced) renderLoop(t0);
    };

    const onPointer = (ev: PointerEvent): void => {
      const rect = host.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      ref.px = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      ref.py = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top) / rect.height));
      irradiance = Math.round(STRATA[stratumIdx].lux * (0.78 + 0.44 * ref.py));
      if (reduced) renderLoop(t0);
    };

    ref.draw = reduced ? () => renderLoop(t0) : null;
    onResize();
    const ro = new ResizeObserver(onResize);
    ro.observe(host);
    window.addEventListener('pointermove', onPointer, { passive: true });
    renderLoop(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener('pointermove', onPointer);
      ref.draw = null;
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });
</script>

<main class="reef-layout">
  <aside class="rail">
    <div class="rail-top">
      <span class="badge">PALAU PELAGIC STATION · 7.34°N</span>
      <h1>Voronoi Reef Caustics</h1>
      <p class="lead">Second-order F2-F1 cellular refraction through Pacific thermocline swell. Move pointer to focus the caustic lens.</p>
    </div>

    <div class="stratum-list" role="radiogroup" aria-label="Depth stratum">
      {#each STRATA as s, i (s.code)}
        <button
          type="button"
          role="radio"
          aria-checked={stratumIdx === i}
          class={['stratum-btn', stratumIdx === i && 'selected']}
          onclick={() => (stratumIdx = i)}
        >
          <span class="st-code">{s.code}</span>
          <span>{s.label}</span>
        </button>
      {/each}
    </div>

    <label class="disp-ctrl">
      <span>CHROMATIC DISPERSION {(dispersion * 1000).toFixed(0)} nm</span>
      <input type="range" min="0.005" max="0.08" step="0.005" bind:value={dispersion} />
    </label>

    <dl class="readout">
      <div><dt>STRATUM</dt><dd>{stratum.label}</dd></div>
      <div><dt>IRRADIANCE</dt><dd>{irradiance.toLocaleString()} lx</dd></div>
    </dl>
  </aside>

  <section class="viewport" aria-label="Underwater caustic shader">
    <div class="stage" bind:this={hostEl}></div>
  </section>
</main>

<style>
  :global(:root) {
    --sea-bg: oklch(0.14 0.02 232);
    --sea-panel: oklch(0.19 0.024 232);
    --sea-ink: oklch(0.94 0.012 220);
    --sea-muted: oklch(0.84 0.018 222);
    --sea-cyan: oklch(0.76 0.15 198);
    --sea-line: oklch(0.32 0.028 230);
  }
  :global(body) {
    margin: 0;
    background: var(--sea-bg);
    color: var(--sea-ink);
    font-family: 'Rethink Sans Variable', sans-serif;
    font-size: 1rem;
  }
  .reef-layout {
    min-height: 100svh;
    display: grid;
    grid-template-columns: minmax(18rem, 23rem) minmax(0, 1fr);
    gap: 1rem;
    padding: 1rem;
    box-sizing: border-box;
  }
  .rail {
    background: var(--sea-panel);
    border: 1px solid var(--sea-line);
    border-radius: 5px;
    padding: 1.2rem;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 1rem;
  }
  .badge, .st-code, .disp-ctrl span, dt, dd {
    font-family: 'JetBrains Mono Variable', monospace;
  }
  .badge {
    display: inline-block;
    font-size: 0.72rem;
    color: var(--sea-cyan);
    margin-bottom: 0.4rem;
  }
  h1 {
    margin: 0 0 0.5rem;
    font-family: 'Archivo Variable', sans-serif;
    font-weight: 700;
    font-size: clamp(2.65rem, 3.8vw, 3.35rem);
    line-height: 1.02;
  }
  .lead {
    margin: 0;
    font-size: 0.95rem;
    line-height: 1.48;
    color: var(--sea-muted);
  }
  .stratum-list {
    display: grid;
    gap: 0.45rem;
  }
  .stratum-btn {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.62rem 0.75rem;
    border: 1px solid var(--sea-line);
    border-radius: 4px;
    background: var(--sea-bg);
    color: var(--sea-ink);
    font: 600 0.86rem/1.2 inherit;
    cursor: pointer;
  }
  .stratum-btn.selected {
    background: var(--sea-cyan);
    border-color: var(--sea-cyan);
    color: oklch(0.13 0.02 232);
  }
  .st-code {
    font-size: 0.72rem;
  }
  .disp-ctrl {
    display: grid;
    gap: 0.3rem;
    font-size: 0.74rem;
    color: var(--sea-muted);
  }
  .disp-ctrl input {
    width: 100%;
    accent-color: var(--sea-cyan);
  }
  .readout {
    margin: 0;
    padding-top: 0.85rem;
    border-top: 1px solid var(--sea-line);
    display: grid;
    gap: 0.45rem;
  }
  .readout div {
    display: flex;
    justify-content: space-between;
    font-size: 0.8rem;
  }
  dt { color: var(--sea-muted); }
  dd { margin: 0; color: var(--sea-ink); font-variant-numeric: tabular-nums; }
  .viewport {
    border: 1px solid var(--sea-line);
    border-radius: 5px;
    overflow: hidden;
    min-height: 26rem;
  }
  .stage {
    position: relative;
    width: 100%;
    height: 100%;
    min-height: 26rem;
  }
  .stage :global(canvas) {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
  }
  button:focus-visible, input:focus-visible {
    outline: 2px solid var(--sea-cyan);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    .reef-layout, h1, .lead {
      opacity: 1;
      transition: none;
    }
  }
  @media (max-width: 860px) {
    .reef-layout {
      grid-template-columns: 1fr;
    }
  }
</style>"""
    return make_row(system_prompt, "v9_scale_t3_ogl_02_palau_voronoi_caustics", "W22_maritime_radar_slate", prompt, think, code)


# =============================================================================
# 03. Kew Morphogenesis Conservatory — Procedural Reaction-Diffusion Turing Bands
#     World: W25_deep_botanical_emerald (Dark, max_radius 0.75rem, blur ok)
#     Fonts: Newsreader Variable / Plus Jakarta Sans Variable / JetBrains Mono Variable
# =============================================================================
def build_03_kew_turing_morphogenesis(system_prompt: str) -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 nocturnal botanical reaction-diffusion Turing pattern conservatory for Kew Morphogenesis "
        "Conservatory (Surrey) in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use deep emerald-pine and "
        "chlorophyll-chartreuse OKLCH tokens, Newsreader Variable display, Plus Jakarta Sans Variable body, "
        "and JetBrains Mono Variable readings. Place a wide shader viewport on the left and an inspector dock "
        "on the right with specimen presets, morphogen feed-rate slider, pointer catalyst, and clean WebGL teardown."
    )
    think = (
        "For Kew Morphogenesis Conservatory, I will pair Newsreader Variable display with Plus Jakarta Sans "
        "Variable copy on a deep nocturnal botanical emerald ground (oklch(0.14 0.025 158), bright sage-ivory "
        "ink oklch(0.94 0.016 115)). Layout puts the wide reaction-diffusion stage on the left and the control "
        "dock on the right. The custom GLSL shader synthesizes organic Turing labyrinth bands by superposing "
        "multi-angle wave-vectors warped by curl gradients and pointer morphogen concentration, then sharpening "
        "cellular ridges. Mount gl.canvas into hostEl with full teardown and reduced-motion static output."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const SPECIMENS = [
    { key: 'lichen', title: 'Lichen Labyrinth', freq: 11.0, feed: 0.42, periodMm: 1.8 },
    { key: 'coral', title: 'Brain Coral Fold', freq: 15.5, feed: 0.58, periodMm: 1.2 },
    { key: 'spore', title: 'Spore Mitosis', freq: 8.6, feed: 0.76, periodMm: 2.6 }
  ] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let specIdx = $state(0);
  let feedRate = $state(0.54);
  let catalyst = $state(0.5);
  const spec = $derived(SPECIMENS[specIdx]);

  const bus = {
    freq: 11.0,
    feed: 0.54,
    px: 0.5,
    py: 0.5,
    draw: null as (() => void) | null
  };

  $effect(() => {
    const sp = SPECIMENS[specIdx];
    bus.freq = sp.freq;
    bus.feed = feedRate * 0.7 + sp.feed * 0.3;
    bus.draw?.();
  });

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: Renderer;
    try {
      renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true });
    } catch {
      host.textContent = 'WebGL2 unavailable.';
      return;
    }
    const gl = renderer.gl;
    host.appendChild(gl.canvas);

    const vertex = `
      attribute vec2 position;
      attribute vec2 uv;
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = vec4(position, 0.0, 1.0);
      }
    `;
    const fragment = `
      precision highp float;
      uniform float uTime;
      uniform float uFreq;
      uniform float uFeed;
      uniform vec2 uRes;
      uniform vec2 uPtr;
      varying vec2 vUv;

      float turingField(vec2 p, float t) {
        float acc = 0.0;
        for (int i = 0; i < 6; i++) {
          float ang = float(i) * 1.0471975 + 0.18 * sin(t * 0.35 + float(i));
          vec2 dir = vec2(cos(ang), sin(ang));
          float ph = dot(p, dir) * uFreq + t * (0.55 + 0.11 * float(i));
          acc += cos(ph + 1.35 * sin(dot(p, vec2(-dir.y, dir.x)) * (uFreq * 0.37) - t * 0.42));
        }
        return acc / 6.0;
      }
      void main() {
        vec2 asp = vec2(uRes.x / max(uRes.y, 1.0), 1.0);
        vec2 p = (vUv - 0.5) * asp;
        vec2 m = (uPtr - 0.5) * asp;
        float d = length(p - m);
        vec2 warp = p + 0.09 * vec2(sin(p.y * 5.2 + uTime * 0.5), cos(p.x * 5.2 - uTime * 0.45));
        float f = turingField(warp, uTime);
        float thresh = mix(-0.18, 0.24, uFeed) - exp(-d * 3.8) * 0.22;
        float band = smoothstep(thresh - 0.14, thresh + 0.14, f);
        float rim = smoothstep(0.06, 0.0, abs(f - thresh));
        vec3 moss = vec3(0.03, 0.09, 0.065);
        vec3 frond = vec3(0.14, 0.42, 0.26);
        vec3 spore = vec3(0.76, 0.91, 0.46);
        vec3 col = mix(moss, frond, band);
        col = mix(col, spore, rim * 0.85 + exp(-d * 4.6) * 0.25);
        gl_FragColor = vec4(col, 1.0);
      }
    `;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: {
        uTime: { value: 0 },
        uFreq: { value: bus.freq },
        uFeed: { value: bus.feed },
        uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] },
        uPtr: { value: [bus.px, bus.py] }
      }
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    const t0 = performance.now();

    const step = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 2.2 : (now - t0) * 0.001;
      program.uniforms.uFreq.value = bus.freq;
      program.uniforms.uFeed.value = bus.feed;
      program.uniforms.uPtr.value = [bus.px, bus.py];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(step);
    };

    const resize = (): void => {
      const w = host.clientWidth || 1;
      const h = host.clientHeight || 1;
      renderer.setSize(w, h);
      program.uniforms.uRes.value = [w, h];
      if (reduced) step(t0);
    };

    const move = (ev: PointerEvent): void => {
      const rect = host.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      bus.px = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      bus.py = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top) / rect.height));
      catalyst = Number((0.25 + 0.75 * Math.hypot(bus.px - 0.5, bus.py - 0.5)).toFixed(2));
      if (reduced) step(t0);
    };

    bus.draw = reduced ? () => step(t0) : null;
    resize();
    const ro = new ResizeObserver(resize);
    ro.observe(host);
    window.addEventListener('pointermove', move, { passive: true });
    step(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener('pointermove', move);
      bus.draw = null;
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });
</script>

<main class="kew-grid">
  <section class="canvas-pane" aria-label="Turing reaction-diffusion canvas">
    <div class="stage" bind:this={hostEl}></div>
  </section>

  <aside class="inspector">
    <div>
      <span class="kicker">KEW MORPHOGENESIS CONSERVATORY · SURREY</span>
      <h1>Turing Flora Field</h1>
      <p class="bio">Six-axis activator-inhibitor interference modeling biological ridge formation. Current culture: {spec.title}.</p>
    </div>

    <div class="specimen-group" role="radiogroup" aria-label="Specimen preset">
      {#each SPECIMENS as s, i (s.key)}
        <button
          type="button"
          role="radio"
          aria-checked={specIdx === i}
          class={['spec-btn', specIdx === i && 'on']}
          onclick={() => (specIdx = i)}
        >
          <span>{s.title}</span>
          <span class="mm">{s.periodMm} mm</span>
        </button>
      {/each}
    </div>

    <label class="feed-ctl">
      <span>MORPHOGEN FEED RATE {feedRate.toFixed(2)}</span>
      <input type="range" min="0.15" max="0.95" step="0.02" bind:value={feedRate} />
    </label>

    <div class="stat-bar">
      <span>CATALYST <strong>{catalyst.toFixed(2)} μM</strong></span>
      <span>WAVELENGTH <strong>{spec.periodMm.toFixed(1)} mm</strong></span>
    </div>
  </aside>
</main>

<style>
  :global(:root) {
    --pine: oklch(0.14 0.025 158);
    --leaf: oklch(0.19 0.03 158);
    --ivory: oklch(0.94 0.016 115);
    --sage: oklch(0.90 0.02 120);
    --lime: oklch(0.76 0.14 128);
    --edge: oklch(0.31 0.035 154);
  }
  :global(body) {
    margin: 0;
    background: var(--pine);
    color: var(--ivory);
    font-family: 'Plus Jakarta Sans Variable', sans-serif;
    font-size: 1rem;
  }
  .kew-grid {
    min-height: 100svh;
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(18rem, 24rem);
    gap: 1rem;
    padding: 1rem;
    box-sizing: border-box;
  }
  .canvas-pane {
    border: 1px solid var(--edge);
    border-radius: 10px;
    overflow: hidden;
    min-height: 26rem;
  }
  .stage {
    position: relative;
    width: 100%;
    height: 100%;
    min-height: 26rem;
  }
  .stage :global(canvas) {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
  }
  .inspector {
    background: var(--leaf);
    border: 1px solid var(--edge);
    border-radius: 10px;
    padding: 1.25rem;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 1rem;
  }
  .kicker, .mm, .feed-ctl span, .stat-bar {
    font-family: 'JetBrains Mono Variable', monospace;
  }
  .kicker {
    display: block;
    margin: 0 0 0.35rem;
    font-size: 0.72rem;
    color: var(--lime);
  }
  h1 {
    margin: 0 0 0.45rem;
    font-family: 'Newsreader Variable', Georgia, serif;
    font-weight: 600;
    font-size: clamp(2.7rem, 4vw, 3.5rem);
    line-height: 1.02;
  }
  .bio {
    margin: 0;
    font-size: 0.96rem;
    line-height: 1.5;
    color: var(--sage);
  }
  .specimen-group {
    display: grid;
    gap: 0.45rem;
  }
  .spec-btn {
    display: flex;
    justify-content: space-between;
    padding: 0.65rem 0.8rem;
    border: 1px solid var(--edge);
    border-radius: 8px;
    background: var(--pine);
    color: var(--ivory);
    font: 600 0.88rem/1.2 inherit;
    cursor: pointer;
  }
  .spec-btn.on {
    background: var(--lime);
    border-color: var(--lime);
    color: oklch(0.14 0.025 158);
  }
  .mm { font-size: 0.75rem; }
  .feed-ctl {
    display: grid;
    gap: 0.3rem;
    font-size: 0.74rem;
    color: var(--sage);
  }
  .feed-ctl input {
    width: 100%;
    accent-color: var(--lime);
  }
  .stat-bar {
    display: flex;
    justify-content: space-between;
    gap: 0.5rem;
    padding-top: 0.85rem;
    border-top: 1px solid var(--edge);
    font-size: 0.76rem;
    color: var(--sage);
  }
  .stat-bar strong {
    color: var(--ivory);
    font-variant-numeric: tabular-nums;
  }
  button:focus-visible, input:focus-visible {
    outline: 2px solid var(--lime);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    .kew-grid, h1, .bio {
      opacity: 1;
      transition: none;
    }
  }
  @media (max-width: 860px) {
    .kew-grid {
      grid-template-columns: 1fr;
    }
  }
</style>"""
    return make_row(system_prompt, "v9_scale_t3_ogl_03_kew_turing_morphogenesis", "W25_deep_botanical_emerald", prompt, think, code)


# =============================================================================
# 04. Jena Precision Optics Archive — Thin-Film Spectral Diffraction
#     World: W17_lusion_dark_chrome (Dark, max_radius 1.0rem, blur ok)
#     Fonts: Bricolage Grotesque Variable / Rethink Sans Variable / JetBrains Mono Variable
# =============================================================================
def build_04_jena_thinfilm_diffraction(system_prompt: str) -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 dark-chrome thin-film optical interference and spectral diffraction bench for Jena "
        "Precision Optics Archive in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use deep dark-chrome "
        "and ice-cobalt OKLCH tokens, Bricolage Grotesque Variable display, Rethink Sans Variable body, "
        "and JetBrains Mono Variable telemetry. Provide an asymmetric editorial top bar above a panoramic "
        "shader stage with coating thickness presets, refractive-index slider, pointer incidence angle, and "
        "clean WebGL2 disposal."
    )
    think = (
        "Jena Precision Optics Archive uses dark-chrome OKLCH surfaces (oklch(0.115 0.008 260) ground, "
        "oklch(0.96 0.005 260) ink) with Bricolage Grotesque Variable display and Rethink Sans Variable body. "
        "The custom GLSL fragment shader evaluates Airy thin-film phase retardation 2*n*d*cos(theta) over a "
        "slowly undulating optical membrane and maps optical path difference into physical spectral cosine "
        "interference fringes with specular chrome highlights. Mounted on hostEl via gl.canvas with full teardown."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const COATINGS = [
    { id: 'mgf2', label: 'MgF2 Quarter-Wave', nm: 420, ior: 1.38 },
    { id: 'tio2', label: 'TiO2 High-Index', nm: 680, ior: 2.35 },
    { id: 'sio2', label: 'SiO2 Dichroic', nm: 540, ior: 1.52 }
  ] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let coatIdx = $state(1);
  let filmThick = $state(1.0);
  let angleDeg = $state(24);
  const coating = $derived(COATINGS[coatIdx]);

  const st = {
    ior: 2.35,
    thick: 1.0,
    px: 0.5,
    py: 0.5,
    draw: null as (() => void) | null
  };

  $effect(() => {
    st.ior = COATINGS[coatIdx].ior;
    st.thick = filmThick;
    st.draw?.();
  });

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: Renderer;
    try {
      renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true });
    } catch {
      host.textContent = 'WebGL2 unavailable.';
      return;
    }
    const gl = renderer.gl;
    host.appendChild(gl.canvas);

    const vertex = `
      attribute vec2 position;
      attribute vec2 uv;
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = vec4(position, 0.0, 1.0);
      }
    `;
    const fragment = `
      precision highp float;
      uniform float uTime;
      uniform float uIor;
      uniform float uThick;
      uniform vec2 uRes;
      uniform vec2 uPtr;
      varying vec2 vUv;

      vec3 spectral(float opd) {
        return 0.52 + 0.48 * cos(6.28318 * (opd + vec3(0.0, 0.28, 0.56)));
      }
      float surf(vec2 p, float t) {
        return 0.42 * sin(p.x * 2.6 + t * 0.7) * cos(p.y * 2.1 - t * 0.55)
             + 0.28 * sin(length(p) * 4.4 - t * 0.9)
             + 0.16 * cos((p.x - p.y) * 5.1 + t * 0.6);
      }
      void main() {
        vec2 asp = vec2(uRes.x / max(uRes.y, 1.0), 1.0);
        vec2 p = (vUv - 0.5) * asp * 2.1;
        vec2 m = (uPtr - 0.5) * asp * 2.1;
        float e = 0.012;
        float h = surf(p, uTime);
        float hx = surf(p + vec2(e, 0.0), uTime) - h;
        float hy = surf(p + vec2(0.0, e), uTime) - h;
        vec3 n = normalize(vec3(-hx / e * 0.35, -hy / e * 0.35, 1.0));
        vec3 ldir = normalize(vec3(m - p, 1.15));
        float ndl = clamp(dot(n, ldir), 0.0, 1.0);
        float fresnel = pow(1.0 - clamp(n.z, 0.0, 1.0), 2.4);
        float opd = uIor * uThick * (0.45 + 0.85 * ndl + 0.35 * h) + uTime * 0.08;
        vec3 irid = spectral(opd);
        vec3 chrome = mix(vec3(0.05, 0.06, 0.09), irid * (0.35 + 0.85 * fresnel), 0.82);
        float spec = pow(clamp(dot(reflect(-ldir, n), vec3(0.0, 0.0, 1.0)), 0.0, 1.0), 24.0);
        gl_FragColor = vec4(chrome + vec3(0.86, 0.92, 1.0) * spec * 0.55, 1.0);
      }
    `;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: {
        uTime: { value: 0 },
        uIor: { value: st.ior },
        uThick: { value: st.thick },
        uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] },
        uPtr: { value: [st.px, st.py] }
      }
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    const t0 = performance.now();

    const tick = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 1.9 : (now - t0) * 0.001;
      program.uniforms.uIor.value = st.ior;
      program.uniforms.uThick.value = st.thick;
      program.uniforms.uPtr.value = [st.px, st.py];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(tick);
    };

    const fit = (): void => {
      const w = host.clientWidth || 1;
      const h = host.clientHeight || 1;
      renderer.setSize(w, h);
      program.uniforms.uRes.value = [w, h];
      if (reduced) tick(t0);
    };

    const move = (ev: PointerEvent): void => {
      const rect = host.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      st.px = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      st.py = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top) / rect.height));
      angleDeg = Math.round(Math.hypot(st.px - 0.5, st.py - 0.5) * 90);
      if (reduced) tick(t0);
    };

    st.draw = reduced ? () => tick(t0) : null;
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(host);
    window.addEventListener('pointermove', move, { passive: true });
    tick(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener('pointermove', move);
      st.draw = null;
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });
</script>

<main class="jena-page">
  <header class="top-band">
    <div class="copy">
      <span class="tag">JENA PRECISION OPTICS ARCHIVE · THIN-FILM LAB</span>
      <h1>Dichroic Film Interference</h1>
      <p class="desc">Airy phase-retardation diffraction across a sculpted optical coating. Sweep pointer to shift incidence angle ({angleDeg}°).</p>
    </div>
    <div class="bench">
      <div class="coatings" role="radiogroup" aria-label="Optical coating">
        {#each COATINGS as c, i (c.id)}
          <button
            type="button"
            role="radio"
            aria-checked={coatIdx === i}
            class={['coat-btn', coatIdx === i && 'active']}
            onclick={() => (coatIdx = i)}
          >
            {c.label}
          </button>
        {/each}
      </div>
      <div class="meta-row">
        <label class="thick-sl">
          <span>FILM THICKNESS {Math.round(coating.nm * filmThick)} nm</span>
          <input type="range" min="0.5" max="1.8" step="0.05" bind:value={filmThick} />
        </label>
        <div class="ior-box"><span>n = {coating.ior.toFixed(2)}</span></div>
      </div>
    </div>
  </header>

  <section class="optics-stage" aria-label="Thin-film diffraction stage">
    <div class="stage" bind:this={hostEl}></div>
  </section>
</main>

<style>
  :global(:root) {
    --chr-bg: oklch(0.115 0.008 260);
    --chr-card: oklch(0.165 0.01 260);
    --chr-ink: oklch(0.96 0.005 260);
    --chr-sub: oklch(0.84 0.01 255);
    --chr-ice: oklch(0.78 0.11 230);
    --chr-line: oklch(0.28 0.014 258);
  }
  :global(body) {
    margin: 0;
    background: var(--chr-bg);
    color: var(--chr-ink);
    font-family: 'Rethink Sans Variable', sans-serif;
    font-size: 1rem;
  }
  .jena-page {
    min-height: 100svh;
    max-width: 90rem;
    margin: 0 auto;
    padding: 1rem;
    box-sizing: border-box;
    display: grid;
    grid-template-rows: auto minmax(25rem, 1fr);
    gap: 0.9rem;
  }
  .top-band {
    display: grid;
    grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr);
    gap: 1.1rem;
    align-items: end;
    background: var(--chr-card);
    border: 1px solid var(--chr-line);
    border-radius: 12px;
    padding: 1.15rem 1.3rem;
  }
  .tag, .thick-sl span, .ior-box {
    font-family: 'JetBrains Mono Variable', monospace;
  }
  .tag {
    display: block;
    font-size: 0.72rem;
    color: var(--chr-ice);
    margin-bottom: 0.35rem;
  }
  h1 {
    margin: 0 0 0.35rem;
    font-family: 'Bricolage Grotesque Variable', sans-serif;
    font-weight: 700;
    font-size: clamp(2.65rem, 4.1vw, 3.5rem);
    line-height: 1.03;
  }
  .desc {
    margin: 0;
    font-size: 0.96rem;
    line-height: 1.48;
    color: var(--chr-sub);
  }
  .bench {
    display: grid;
    gap: 0.65rem;
  }
  .coatings {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.4rem;
  }
  .coat-btn {
    padding: 0.56rem 0.6rem;
    border: 1px solid var(--chr-line);
    border-radius: 8px;
    background: var(--chr-bg);
    color: var(--chr-ink);
    font: 600 0.8rem/1.2 inherit;
    cursor: pointer;
  }
  .coat-btn.active {
    background: var(--chr-ice);
    border-color: var(--chr-ice);
    color: oklch(0.12 0.01 260);
  }
  .meta-row {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    gap: 0.75rem;
    align-items: center;
  }
  .thick-sl {
    display: grid;
    gap: 0.25rem;
    font-size: 0.74rem;
    color: var(--chr-sub);
  }
  .thick-sl input {
    width: 100%;
    accent-color: var(--chr-ice);
  }
  .ior-box {
    padding: 0.45rem 0.7rem;
    border: 1px solid var(--chr-line);
    border-radius: 8px;
    background: var(--chr-bg);
    font-size: 0.78rem;
    color: var(--chr-ice);
  }
  .optics-stage {
    border: 1px solid var(--chr-line);
    border-radius: 12px;
    overflow: hidden;
    min-height: 25rem;
  }
  .stage {
    position: relative;
    width: 100%;
    height: 100%;
    min-height: 25rem;
  }
  .stage :global(canvas) {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
  }
  button:focus-visible, input:focus-visible {
    outline: 2px solid var(--chr-ice);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    .jena-page, h1, .desc {
      opacity: 1;
      transition: none;
    }
  }
  @media (max-width: 860px) {
    .top-band, .coatings {
      grid-template-columns: 1fr;
    }
  }
</style>"""
    return make_row(system_prompt, "v9_scale_t3_ogl_04_jena_thinfilm_diffraction", "W17_lusion_dark_chrome", prompt, think, code)


# =============================================================================
# 05. Kiruna Upper-Atmosphere Array — Geomagnetic Aurora Curtain Ribbons
#     World: W20_phosphor_optical_lab (Dark, max_radius 0.25rem, no blur)
#     Fonts: Space Grotesk Variable / Rethink Sans Variable / JetBrains Mono Variable
# =============================================================================
def build_05_kiruna_aurora_curtains(system_prompt: str) -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 full-viewport geomagnetic aurora curtain observatory for Kiruna Upper-Atmosphere Array "
        "(Swedish Lapland) in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use dark phosphor-emerald OKLCH "
        "HUD cards (zero blur, <=4px corners), Space Grotesk Variable display, Rethink Sans Variable copy, "
        "and JetBrains Mono Variable telemetry. Float crisp corner HUD panels over the live volumetric aurora "
        "curtain shader with Kp-index storm presets, altitude-shear slider, pointer magnetopause deflection, "
        "and strict reduced-motion and WebGL2 disposal."
    )
    think = (
        "Kiruna Upper-Atmosphere Array uses a full-viewport aurora canvas with floating high-contrast OKLCH "
        "corner HUD cards (oklch(0.13 0.014 165 / 0.94) surface, oklch(0.93 0.04 150) ink for APCA > 80, "
        "zero blur, 3px corners). The GLSL shader marches 14 vertical drapery slices along folded sinusoidal "
        "auroral arcs, tinting 557.7 nm oxygen-green at lower altitude and 630.0 nm crimson-violet aloft. "
        "OGL gl.canvas mounts on hostEl with full RAF, ResizeObserver, pointermove, and WEBGL_lose_context cleanup."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const KP_MODES = [
    { id: 'kp3', name: 'Quiet Arc · Kp 3', flux: 0.72, height: 1.05, nT: -84 },
    { id: 'kp6', name: 'Substorm · Kp 6', flux: 1.18, height: 1.45, nT: -340 },
    { id: 'kp8', name: 'G4 Corona · Kp 8', flux: 1.65, height: 1.85, nT: -712 }
  ] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let kpIdx = $state(1);
  let shear = $state(1.1);
  let bz = $state(-340);
  const mode = $derived(KP_MODES[kpIdx]);

  const uni = {
    flux: 1.18,
    height: 1.45,
    shear: 1.1,
    px: 0.5,
    py: 0.5,
    draw: null as (() => void) | null
  };

  $effect(() => {
    const m = KP_MODES[kpIdx];
    uni.flux = m.flux;
    uni.height = m.height;
    uni.shear = shear;
    uni.draw?.();
  });

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: Renderer;
    try {
      renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true });
    } catch {
      host.textContent = 'WebGL2 unavailable.';
      return;
    }
    const gl = renderer.gl;
    host.appendChild(gl.canvas);

    const vertex = `
      attribute vec2 position;
      attribute vec2 uv;
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = vec4(position, 0.0, 1.0);
      }
    `;
    const fragment = `
      precision highp float;
      uniform float uTime;
      uniform float uFlux;
      uniform float uHeight;
      uniform float uShear;
      uniform vec2 uRes;
      uniform vec2 uPtr;
      varying vec2 vUv;

      float hash(float n) { return fract(sin(n) * 43758.5453); }
      float noise1(float x) {
        float i = floor(x);
        float f = fract(x);
        return mix(hash(i), hash(i + 1.0), f * f * (3.0 - 2.0 * f));
      }
      void main() {
        vec2 uv = vUv;
        float asp = uRes.x / max(uRes.y, 1.0);
        vec2 p = vec2((uv.x - 0.5) * asp, uv.y);
        float deflect = (uPtr.x - 0.5) * 0.65;
        vec3 sky = mix(vec3(0.02, 0.04, 0.06), vec3(0.01, 0.02, 0.045), uv.y);
        vec3 acc = vec3(0.0);
        for (int i = 0; i < 14; i++) {
          float fi = float(i) / 14.0;
          float z = 0.55 + fi * 1.4;
          float x = p.x * z + deflect * (1.0 - fi);
          float fold = sin(x * 2.2 * uShear + uTime * (0.45 + fi * 0.25) + fi * 4.2)
                     + 0.45 * sin(x * 5.1 - uTime * 0.6 + fi * 7.0);
          float bandY = 0.26 + 0.16 * fold + fi * 0.24;
          float dy = uv.y - bandY;
          float ray = 0.55 + 0.45 * noise1(x * 16.0 + uTime * 1.1 + fi * 9.0);
          float curtain = exp(-max(dy, 0.0) * (4.2 / uHeight)) * smoothstep(-0.04, 0.03, dy) * ray;
          vec3 green557 = vec3(0.14, 0.94, 0.56);
          vec3 crimson630 = vec3(0.58, 0.22, 0.72);
          vec3 tint = mix(green557, crimson630, smoothstep(0.05, 0.34, dy));
          acc += tint * curtain * (0.12 * uFlux);
        }
        gl_FragColor = vec4(sky + acc, 1.0);
      }
    `;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: {
        uTime: { value: 0 },
        uFlux: { value: uni.flux },
        uHeight: { value: uni.height },
        uShear: { value: uni.shear },
        uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] },
        uPtr: { value: [uni.px, uni.py] }
      }
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    const t0 = performance.now();

    const frame = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 3.1 : (now - t0) * 0.001;
      program.uniforms.uFlux.value = uni.flux;
      program.uniforms.uHeight.value = uni.height;
      program.uniforms.uShear.value = uni.shear;
      program.uniforms.uPtr.value = [uni.px, uni.py];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(frame);
    };

    const sync = (): void => {
      const w = host.clientWidth || 1;
      const h = host.clientHeight || 1;
      renderer.setSize(w, h);
      program.uniforms.uRes.value = [w, h];
      if (reduced) frame(t0);
    };

    const onPtr = (ev: PointerEvent): void => {
      const rect = host.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      uni.px = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      uni.py = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top) / rect.height));
      bz = Math.round(KP_MODES[kpIdx].nT * (0.75 + 0.5 * uni.px));
      if (reduced) frame(t0);
    };

    uni.draw = reduced ? () => frame(t0) : null;
    sync();
    const ro = new ResizeObserver(sync);
    ro.observe(host);
    window.addEventListener('pointermove', onPtr, { passive: true });
    frame(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener('pointermove', onPtr);
      uni.draw = null;
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });
</script>

<main class="kiruna-wrap">
  <div class="stage" bind:this={hostEl}></div>

  <header class="hud-top">
    <p class="station">KIRUNA UPPER-ATMOSPHERE ARRAY · 67.85°N 20.22°E</p>
    <h1>Auroral Curtain Flux</h1>
    <p class="sub">14-layer volumetric oxygen 557.7 nm / 630.0 nm emission curtains. Active regime: {mode.name}.</p>
  </header>

  <section class="hud-bottom" aria-label="Geomagnetic controls">
    <div class="kp-row" role="radiogroup" aria-label="Geomagnetic storm level">
      {#each KP_MODES as m, i (m.id)}
        <button
          type="button"
          role="radio"
          aria-checked={kpIdx === i}
          class={['kp-btn', kpIdx === i && 'on']}
          onclick={() => (kpIdx = i)}
        >
          {m.name}
        </button>
      {/each}
    </div>
    <div class="bottom-meta">
      <label class="sh-ctrl">
        <span>ALTITUDE SHEAR {shear.toFixed(2)}×</span>
        <input type="range" min="0.5" max="2.0" step="0.05" bind:value={shear} />
      </label>
      <span class="bz">IMF Bz <strong>{bz} nT</strong></span>
    </div>
  </section>
</main>

<style>
  :global(:root) {
    --ph-bg: oklch(0.13 0.014 165);
    --ph-hud: oklch(0.15 0.018 165 / 0.94);
    --ph-ink: oklch(0.93 0.04 150);
    --ph-muted: oklch(0.84 0.04 152);
    --ph-acc: oklch(0.82 0.19 148);
    --ph-rule: oklch(0.32 0.036 160);
  }
  :global(body) {
    margin: 0;
    background: var(--ph-bg);
    color: var(--ph-ink);
    font-family: 'Rethink Sans Variable', sans-serif;
    font-size: 1rem;
  }
  .kiruna-wrap {
    position: relative;
    min-height: 100svh;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 1.1rem;
    box-sizing: border-box;
    gap: 1rem;
  }
  .stage {
    position: fixed;
    inset: 0;
    z-index: 0;
  }
  .stage :global(canvas) {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
  }
  .hud-top, .hud-bottom {
    position: relative;
    z-index: 1;
    background: var(--ph-hud);
    border: 1px solid var(--ph-rule);
    border-radius: 3px;
    padding: 1rem 1.2rem;
    max-width: 36rem;
  }
  .hud-bottom {
    align-self: flex-end;
    width: min(100%, 36rem);
    box-sizing: border-box;
    display: grid;
    gap: 0.7rem;
  }
  .station, .sh-ctrl span, .bz {
    font-family: 'JetBrains Mono Variable', monospace;
  }
  .station {
    margin: 0 0 0.3rem;
    font-size: 0.72rem;
    color: var(--ph-acc);
  }
  h1 {
    margin: 0 0 0.35rem;
    font-family: 'Space Grotesk Variable', sans-serif;
    font-weight: 700;
    font-size: clamp(2.65rem, 4.1vw, 3.45rem);
    line-height: 1.02;
  }
  .sub {
    margin: 0;
    font-size: 0.95rem;
    line-height: 1.45;
    color: var(--ph-muted);
  }
  .kp-row {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.4rem;
  }
  .kp-btn {
    padding: 0.55rem 0.5rem;
    border: 1px solid var(--ph-rule);
    border-radius: 2px;
    background: var(--ph-bg);
    color: var(--ph-ink);
    font: 600 0.78rem/1.2 inherit;
    cursor: pointer;
  }
  .kp-btn.on {
    background: var(--ph-acc);
    border-color: var(--ph-acc);
    color: oklch(0.13 0.014 165);
  }
  .bottom-meta {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    gap: 0.85rem;
    align-items: center;
  }
  .sh-ctrl {
    display: grid;
    gap: 0.25rem;
    font-size: 0.72rem;
    color: var(--ph-muted);
  }
  .sh-ctrl input {
    width: 100%;
    accent-color: var(--ph-acc);
  }
  .bz {
    font-size: 0.78rem;
    color: var(--ph-muted);
  }
  .bz strong {
    color: var(--ph-acc);
    font-variant-numeric: tabular-nums;
  }
  button:focus-visible, input:focus-visible {
    outline: 2px solid var(--ph-acc);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    .kiruna-wrap, h1, .sub {
      opacity: 1;
      transition: none;
    }
  }
  @media (max-width: 720px) {
    .kp-row, .bottom-meta {
      grid-template-columns: 1fr;
    }
  }
</style>"""
    return make_row(system_prompt, "v9_scale_t3_ogl_05_kiruna_aurora_curtains", "W20_phosphor_optical_lab", prompt, think, code)


# =============================================================================
# 06. Azores Mid-Atlantic Ridge Survey (Horta) — Bathymetric Sonar Isolines
#     World: W26_midnight_cobalt_blueprint (Dark, max_radius 0.125rem, no blur)
#     Fonts: Space Grotesk Variable / Rethink Sans Variable / JetBrains Mono Variable
# =============================================================================
def build_06_azores_bathymetry_isolines(system_prompt: str) -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 aerospace-cobalt bathymetric sonar contour isoline atlas for Azores Mid-Atlantic Ridge "
        "Survey (Horta) in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use midnight-cobalt blueprint and "
        "signal-gold OKLCH tokens with <=2px corners, zero blur, Space Grotesk Variable display, Rethink Sans "
        "Variable body, and JetBrains Mono Variable soundings. Include rift-sector presets, contour-density "
        "slider, live pointer depth sounding, and strict reduced-motion and WebGL2 disposal."
    )
    think = (
        "Azores Mid-Atlantic Ridge Survey uses midnight-cobalt blueprint OKLCH (oklch(0.155 0.045 256) ground, "
        "oklch(0.96 0.01 240) ink, signal-gold accent oklch(0.84 0.14 88), 2px corners, zero blur). The GLSL "
        "shader computes analytic ridge-trench bathymetry with rotating sonar ping sweep and anti-aliased "
        "fract() minor/major contour isolines plus a golden pointer sounding reticle. Mount gl.canvas into "
        "hostEl and clean up RAF, ResizeObserver, pointer listener, and WEBGL_lose_context."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const SECTORS = [
    { id: 'lucky', name: 'Lucky Strike Rift', baseM: 1720, slope: 1.15, bands: 16 },
    { id: 'menez', name: 'Menez Gwen Dome', baseM: 860, slope: 0.78, bands: 12 },
    { id: 'rainbow', name: 'Rainbow Fracture', baseM: 2310, slope: 1.48, bands: 20 }
  ] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let sectorIdx = $state(0);
  let density = $state(1.0);
  let depthM = $state(1720);
  const sector = $derived(SECTORS[sectorIdx]);

  const nav = {
    slope: 1.15,
    bands: 16,
    px: 0.5,
    py: 0.5,
    draw: null as (() => void) | null
  };

  $effect(() => {
    const s = SECTORS[sectorIdx];
    nav.slope = s.slope;
    nav.bands = s.bands * density;
    nav.draw?.();
  });

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: Renderer;
    try {
      renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true });
    } catch {
      host.textContent = 'WebGL2 unavailable.';
      return;
    }
    const gl = renderer.gl;
    host.appendChild(gl.canvas);

    const vertex = `
      attribute vec2 position;
      attribute vec2 uv;
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = vec4(position, 0.0, 1.0);
      }
    `;
    const fragment = `
      precision highp float;
      uniform float uTime;
      uniform float uSlope;
      uniform float uBands;
      uniform vec2 uRes;
      uniform vec2 uPtr;
      varying vec2 vUv;

      float ridge(vec2 p, float t) {
        float valley = abs(p.x + 0.25 * sin(p.y * 2.1 + t * 0.22));
        float flanks = 0.42 * sin(p.x * 3.4 * uSlope + t * 0.18) * cos(p.y * 2.8 - t * 0.15);
        float ridges = 0.22 * cos((p.x * 2.1 - p.y * 2.6) * uSlope - t * 0.24);
        return clamp(0.48 + flanks + ridges - exp(-valley * 2.6) * 0.34, 0.0, 1.0);
      }
      void main() {
        vec2 asp = vec2(uRes.x / max(uRes.y, 1.0), 1.0);
        vec2 p = (vUv - 0.5) * asp * 2.2;
        vec2 m = (uPtr - 0.5) * asp * 2.2;
        float d = length(p - m);
        float h = ridge(p, uTime) + exp(-d * 3.0) * 0.12 * sin(d * 14.0 - uTime * 2.0);
        float minorIso = 1.0 - smoothstep(0.025, 0.095, abs(fract(h * uBands) - 0.5));
        float majorIso = 1.0 - smoothstep(0.018, 0.07, abs(fract(h * uBands * 0.25) - 0.5));
        float ping = exp(-abs(fract(uTime * 0.22) * 2.2 - length(p)) * 18.0) * 0.45;
        vec3 base = mix(vec3(0.035, 0.07, 0.18), vec3(0.09, 0.22, 0.46), h);
        vec3 col = base + vec3(0.45, 0.74, 0.98) * (minorIso * 0.36 + ping);
        float reticle = exp(-abs(d - 0.15) * 30.0) * 0.75;
        col = mix(col, vec3(0.95, 0.82, 0.36), clamp(majorIso * 0.65 + reticle, 0.0, 1.0));
        gl_FragColor = vec4(col, 1.0);
      }
    `;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: {
        uTime: { value: 0 },
        uSlope: { value: nav.slope },
        uBands: { value: nav.bands },
        uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] },
        uPtr: { value: [nav.px, nav.py] }
      }
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    const t0 = performance.now();

    const loop = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 1.8 : (now - t0) * 0.001;
      program.uniforms.uSlope.value = nav.slope;
      program.uniforms.uBands.value = nav.bands;
      program.uniforms.uPtr.value = [nav.px, nav.py];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(loop);
    };

    const fit = (): void => {
      const w = host.clientWidth || 1;
      const h = host.clientHeight || 1;
      renderer.setSize(w, h);
      program.uniforms.uRes.value = [w, h];
      if (reduced) loop(t0);
    };

    const move = (ev: PointerEvent): void => {
      const rect = host.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      nav.px = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      nav.py = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top) / rect.height));
      depthM = Math.round(SECTORS[sectorIdx].baseM + 420 * Math.sin(nav.px * 4.0) * Math.cos(nav.py * 3.0));
      if (reduced) loop(t0);
    };

    nav.draw = reduced ? () => loop(t0) : null;
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(host);
    window.addEventListener('pointermove', move, { passive: true });
    loop(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener('pointermove', move);
      nav.draw = null;
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });
</script>

<main class="horta-atlas">
  <header class="bp-head">
    <div>
      <span class="coord">HORTA HYDROGRAPHIC SURVEY · 38.53°N 28.63°W</span>
      <h1>Mid-Atlantic Bathymetry</h1>
      <p class="deck">Multibeam sonar contour isolines over the Azores triple-junction rift. Active sector: {sector.name}.</p>
    </div>
    <div class="bp-controls">
      <div class="sector-bar" role="radiogroup" aria-label="Rift sector">
        {#each SECTORS as s, i (s.id)}
          <button
            type="button"
            role="radio"
            aria-checked={sectorIdx === i}
            class={['sec-btn', sectorIdx === i && 'on']}
            onclick={() => (sectorIdx = i)}
          >
            {s.name}
          </button>
        {/each}
      </div>
      <label class="iso-sl">
        <span>ISOLINE DENSITY {Math.round(sector.bands * density)} BANDS</span>
        <input type="range" min="0.6" max="1.6" step="0.05" bind:value={density} />
      </label>
    </div>
  </header>

  <div class="bp-body">
    <section class="bp-stage" aria-label="Bathymetric contour viewport">
      <div class="stage" bind:this={hostEl}></div>
    </section>
    <aside class="legend">
      <div class="leg-item"><span class="lbl">SOUNDING</span><strong>-{depthM} m</strong></div>
      <div class="leg-item"><span class="lbl">RIFT BASE</span><strong>-{sector.baseM} m</strong></div>
      <div class="leg-item"><span class="lbl">GRADIENT</span><strong>{sector.slope.toFixed(2)} rad</strong></div>
    </aside>
  </div>
</main>

<style>
  :global(:root) {
    --bp-bg: oklch(0.155 0.045 256);
    --bp-surf: oklch(0.205 0.05 256);
    --bp-ink: oklch(0.96 0.01 240);
    --bp-sub: oklch(0.86 0.02 242);
    --bp-gold: oklch(0.84 0.14 88);
    --bp-rule: oklch(0.35 0.055 254);
  }
  :global(body) {
    margin: 0;
    background: var(--bp-bg);
    color: var(--bp-ink);
    font-family: 'Rethink Sans Variable', sans-serif;
    font-size: 1rem;
  }
  .horta-atlas {
    min-height: 100svh;
    max-width: 90rem;
    margin: 0 auto;
    padding: 1rem;
    box-sizing: border-box;
    display: grid;
    grid-template-rows: auto minmax(24rem, 1fr);
    gap: 0.85rem;
  }
  .bp-head {
    display: grid;
    grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
    gap: 1rem;
    align-items: end;
    background: var(--bp-surf);
    border: 1px solid var(--bp-rule);
    border-radius: 2px;
    padding: 1rem 1.15rem;
  }
  .coord, .iso-sl span, .lbl, .leg-item strong {
    font-family: 'JetBrains Mono Variable', monospace;
  }
  .coord {
    display: block;
    font-size: 0.72rem;
    color: var(--bp-gold);
    margin-bottom: 0.25rem;
  }
  h1 {
    margin: 0 0 0.3rem;
    font-family: 'Space Grotesk Variable', sans-serif;
    font-weight: 700;
    font-size: clamp(2.65rem, 4.1vw, 3.45rem);
    line-height: 1.02;
  }
  .deck {
    margin: 0;
    font-size: 0.95rem;
    line-height: 1.45;
    color: var(--bp-sub);
  }
  .bp-controls {
    display: grid;
    gap: 0.55rem;
  }
  .sector-bar {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.35rem;
  }
  .sec-btn {
    padding: 0.52rem 0.55rem;
    border: 1px solid var(--bp-rule);
    border-radius: 2px;
    background: var(--bp-bg);
    color: var(--bp-ink);
    font: 600 0.8rem/1.15 inherit;
    cursor: pointer;
  }
  .sec-btn.on {
    background: var(--bp-gold);
    border-color: var(--bp-gold);
    color: oklch(0.14 0.04 256);
  }
  .iso-sl {
    display: grid;
    gap: 0.2rem;
    font-size: 0.72rem;
    color: var(--bp-sub);
  }
  .iso-sl input {
    width: 100%;
    accent-color: var(--bp-gold);
  }
  .bp-body {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 12.5rem;
    gap: 0.85rem;
  }
  .bp-stage {
    border: 1px solid var(--bp-rule);
    border-radius: 2px;
    overflow: hidden;
    min-height: 24rem;
  }
  .stage {
    position: relative;
    width: 100%;
    height: 100%;
    min-height: 24rem;
  }
  .stage :global(canvas) {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
  }
  .legend {
    background: var(--bp-surf);
    border: 1px solid var(--bp-rule);
    border-radius: 2px;
    padding: 1rem;
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 1.1rem;
  }
  .leg-item {
    display: grid;
    gap: 0.2rem;
  }
  .lbl {
    font-size: 0.7rem;
    color: var(--bp-gold);
  }
  .leg-item strong {
    font-size: 1.15rem;
    color: var(--bp-ink);
    font-variant-numeric: tabular-nums;
  }
  button:focus-visible, input:focus-visible {
    outline: 2px solid var(--bp-gold);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    .horta-atlas, h1, .deck {
      opacity: 1;
      transition: none;
    }
  }
  @media (max-width: 860px) {
    .bp-head, .sector-bar, .bp-body {
      grid-template-columns: 1fr;
    }
  }
</style>"""
    return make_row(system_prompt, "v9_scale_t3_ogl_06_azores_bathymetry_isolines", "W26_midnight_cobalt_blueprint", prompt, think, code)


# =============================================================================
# 07. Grenoble High-Field Magnet Lab — Dipole Magnetic Flux Lines & Equipotentials
#     World: W16_carbon_acid_telemetry (Dark, max_radius 0.375rem, no blur)
#     Fonts: Syne Variable / Space Grotesk Variable / JetBrains Mono Variable
# =============================================================================
def build_07_grenoble_magnetic_flux(system_prompt: str) -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 carbon-and-acid-lime dipole magnetic flux line visualizer for Grenoble High-Field Magnet "
        "Lab in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use dark carbon and acid-lime OKLCH tokens "
        "(zero blur, <=6px corners), Syne Variable display, Space Grotesk Variable copy, and JetBrains Mono "
        "Variable telemetry. Put the WebGL2 field stage on top and a compact horizontal instrumentation deck "
        "below with coil-pole presets, Tesla-gain slider, interactive pointer dipole, and clean WebGL teardown."
    )
    think = (
        "Grenoble High-Field Magnet Lab uses carbon ground oklch(0.13 0.008 110), crisp ivory ink "
        "oklch(0.96 0.006 105), and acid-lime accent oklch(0.88 0.24 126) with Syne Variable display and "
        "Space Grotesk Variable body. The shader evaluates magnetic stream function psi and scalar potential "
        "phi of three interacting magnetic poles (two counter-rotating coils plus the pointer dipole) and "
        "draws flowing flux lines and orthogonal equipotentials. Mount gl.canvas into hostEl with full cleanup."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const COILS = [
    { id: 'dip', name: 'Bitter Dipole 28T', poles: 2, tesla: 28.4, dens: 16.0 },
    { id: 'quad', name: 'Hybrid Quadrupole 36T', poles: 3, tesla: 36.2, dens: 22.0 },
    { id: 'helm', name: 'Helmholtz Pulse 45T', poles: 4, tesla: 45.0, dens: 28.0 }
  ] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let coilIdx = $state(0);
  let gain = $state(1.0);
  let fluxT = $state(28.4);
  const coil = $derived(COILS[coilIdx]);

  const cfg = {
    poles: 2,
    dens: 16.0,
    px: 0.52,
    py: 0.48,
    draw: null as (() => void) | null
  };

  $effect(() => {
    const c = COILS[coilIdx];
    cfg.poles = c.poles;
    cfg.dens = c.dens * gain;
    cfg.draw?.();
  });

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: Renderer;
    try {
      renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true });
    } catch {
      host.textContent = 'WebGL2 unavailable.';
      return;
    }
    const gl = renderer.gl;
    host.appendChild(gl.canvas);

    const vertex = `
      attribute vec2 position;
      attribute vec2 uv;
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = vec4(position, 0.0, 1.0);
      }
    `;
    const fragment = `
      precision highp float;
      uniform float uTime;
      uniform float uPoles;
      uniform float uDens;
      uniform vec2 uRes;
      uniform vec2 uPtr;
      varying vec2 vUv;

      void main() {
        vec2 asp = vec2(uRes.x / max(uRes.y, 1.0), 1.0);
        vec2 p = (vUv - 0.5) * asp * 2.1;
        vec2 m = (uPtr - 0.5) * asp * 2.1;
        float psi = 0.0;
        float phi = 0.0;
        float mag = 0.0;
        for (int i = 0; i < 4; i++) {
          if (float(i) >= uPoles) break;
          float ang = float(i) * (6.28318 / uPoles) + uTime * 0.35;
          vec2 q = vec2(cos(ang), sin(ang)) * 0.55;
          float signP = mod(float(i), 2.0) < 0.5 ? 1.0 : -1.0;
          vec2 d = p - q;
          float r = max(length(d), 0.06);
          psi += signP * atan(d.y, d.x);
          phi += signP * log(r);
          mag += 1.0 / (r * r + 0.08);
        }
        vec2 dm = p - m;
        float rm = max(length(dm), 0.06);
        psi += 0.85 * atan(dm.y, dm.x);
        phi += 0.85 * log(rm);
        float fluxLine = 1.0 - smoothstep(0.03, 0.14, abs(fract(psi * uDens / 6.28318 - uTime * 0.25) - 0.5));
        float equipot = 1.0 - smoothstep(0.02, 0.08, abs(fract(phi * 2.6 + uTime * 0.15) - 0.5));
        vec3 carbon = vec3(0.055, 0.06, 0.052);
        vec3 lime = vec3(0.78, 0.96, 0.24);
        vec3 teal = vec3(0.22, 0.62, 0.48);
        vec3 col = carbon + lime * fluxLine * (0.42 + 0.12 * clamp(mag, 0.0, 4.0)) + teal * equipot * 0.26;
        col += vec3(0.95, 1.0, 0.65) * exp(-rm * 7.5) * 0.65;
        gl_FragColor = vec4(col, 1.0);
      }
    `;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: {
        uTime: { value: 0 },
        uPoles: { value: cfg.poles },
        uDens: { value: cfg.dens },
        uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] },
        uPtr: { value: [cfg.px, cfg.py] }
      }
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    const t0 = performance.now();

    const frame = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 1.4 : (now - t0) * 0.001;
      program.uniforms.uPoles.value = cfg.poles;
      program.uniforms.uDens.value = cfg.dens;
      program.uniforms.uPtr.value = [cfg.px, cfg.py];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(frame);
    };

    const fit = (): void => {
      const w = host.clientWidth || 1;
      const h = host.clientHeight || 1;
      renderer.setSize(w, h);
      program.uniforms.uRes.value = [w, h];
      if (reduced) frame(t0);
    };

    const move = (ev: PointerEvent): void => {
      const rect = host.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      cfg.px = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      cfg.py = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top) / rect.height));
      fluxT = Number((COILS[coilIdx].tesla * gain * (0.85 + 0.3 * cfg.px)).toFixed(1));
      if (reduced) frame(t0);
    };

    cfg.draw = reduced ? () => frame(t0) : null;
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(host);
    window.addEventListener('pointermove', move, { passive: true });
    frame(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener('pointermove', move);
      cfg.draw = null;
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });
</script>

<main class="lnci-page">
  <section class="field-box" aria-label="Magnetic flux shader stage">
    <div class="stage" bind:this={hostEl}></div>
  </section>

  <footer class="deck">
    <div class="deck-id">
      <span class="lab">GRENOBLE HIGH-FIELD MAGNET LAB · ISERE</span>
      <h1>Dipole Flux Topology</h1>
      <p class="note">Harmonic magnetic stream lines and scalar equipotentials. Active coil: {coil.name} ({fluxT} T).</p>
    </div>

    <div class="deck-ctrl">
      <div class="coil-tabs" role="radiogroup" aria-label="Magnet coil topology">
        {#each COILS as c, i (c.id)}
          <button
            type="button"
            role="radio"
            aria-checked={coilIdx === i}
            class={['coil-btn', coilIdx === i && 'active']}
            onclick={() => (coilIdx = i)}
          >
            {c.name}
          </button>
        {/each}
      </div>
      <label class="gain-sl">
        <span>FLUX LINE DENSITY {(gain * 100).toFixed(0)}%</span>
        <input type="range" min="0.5" max="1.6" step="0.05" bind:value={gain} />
      </label>
    </div>
  </footer>
</main>

<style>
  :global(:root) {
    --cb-bg: oklch(0.13 0.008 110);
    --cb-surf: oklch(0.175 0.01 110);
    --cb-ink: oklch(0.96 0.006 105);
    --cb-sub: oklch(0.85 0.01 108);
    --cb-acid: oklch(0.88 0.24 126);
    --cb-rule: oklch(0.29 0.014 112);
  }
  :global(body) {
    margin: 0;
    background: var(--cb-bg);
    color: var(--cb-ink);
    font-family: 'Space Grotesk Variable', sans-serif;
    font-size: 1rem;
  }
  .lnci-page {
    min-height: 100svh;
    max-width: 90rem;
    margin: 0 auto;
    padding: 1rem;
    box-sizing: border-box;
    display: grid;
    grid-template-rows: minmax(25rem, 1fr) auto;
    gap: 0.85rem;
  }
  .field-box {
    border: 1px solid var(--cb-rule);
    border-radius: 5px;
    overflow: hidden;
    min-height: 25rem;
  }
  .stage {
    position: relative;
    width: 100%;
    height: 100%;
    min-height: 25rem;
  }
  .stage :global(canvas) {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
  }
  .deck {
    display: grid;
    grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
    gap: 1rem;
    align-items: end;
    background: var(--cb-surf);
    border: 1px solid var(--cb-rule);
    border-bottom: 2px solid var(--cb-acid);
    border-radius: 5px;
    padding: 1rem 1.2rem;
  }
  .lab, .gain-sl span {
    font-family: 'JetBrains Mono Variable', monospace;
  }
  .lab {
    display: block;
    font-size: 0.72rem;
    color: var(--cb-acid);
    margin-bottom: 0.25rem;
  }
  h1 {
    margin: 0 0 0.3rem;
    font-family: 'Syne Variable', sans-serif;
    font-weight: 700;
    font-size: clamp(2.65rem, 4.1vw, 3.45rem);
    line-height: 1.02;
  }
  .note {
    margin: 0;
    font-size: 0.95rem;
    line-height: 1.45;
    color: var(--cb-sub);
  }
  .deck-ctrl {
    display: grid;
    gap: 0.55rem;
  }
  .coil-tabs {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.35rem;
  }
  .coil-btn {
    padding: 0.55rem 0.5rem;
    border: 1px solid var(--cb-rule);
    border-radius: 4px;
    background: var(--cb-bg);
    color: var(--cb-ink);
    font: 600 0.78rem/1.15 inherit;
    cursor: pointer;
  }
  .coil-btn.active {
    background: var(--cb-acid);
    border-color: var(--cb-acid);
    color: oklch(0.13 0.008 110);
  }
  .gain-sl {
    display: grid;
    gap: 0.22rem;
    font-size: 0.72rem;
    color: var(--cb-sub);
  }
  .gain-sl input {
    width: 100%;
    accent-color: var(--cb-acid);
  }
  button:focus-visible, input:focus-visible {
    outline: 2px solid var(--cb-acid);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    .lnci-page, h1, .note {
      opacity: 1;
      transition: none;
    }
  }
  @media (max-width: 860px) {
    .deck, .coil-tabs {
      grid-template-columns: 1fr;
    }
  }
</style>"""
    return make_row(system_prompt, "v9_scale_t3_ogl_07_grenoble_magnetic_flux", "W16_carbon_acid_telemetry", prompt, think, code)


# =============================================================================
# 08. Hamamatsu Resonance Foundry — Acoustic Chladni Nodal Plate Harmonics
#     World: W01_kyoto_washi_sumi (Light, max_radius 0.25rem, no blur)
#     Fonts: Instrument Serif / Plus Jakarta Sans Variable / JetBrains Mono Variable
# =============================================================================
def build_08_hamamatsu_chladni_plate(system_prompt: str) -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 daylight washi-and-sumi acoustic Chladni nodal plate resonance study for Hamamatsu "
        "Resonance Foundry in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use warm washi paper, sumi ink, "
        "and vermilion-seal OKLCH tokens (<=4px corners, zero blur), Instrument Serif display, Plus Jakarta "
        "Sans Variable body, and JetBrains Mono Variable frequencies. Pair a museum placard column with a "
        "framed Chladni plate stage supporting harmonic mode presets, damping slider, pointer bow excitation, "
        "and full reduced-motion and WebGL2 cleanup."
    )
    think = (
        "Hamamatsu Resonance Foundry is a daylight paper-and-ink instrument: washi ground oklch(0.968 0.011 82), "
        "sumi ink oklch(0.18 0.01 60) (APCA > 90), and vermilion seal accent oklch(0.52 0.16 28) with "
        "Instrument Serif display and Plus Jakarta Sans Variable copy. The GLSL shader evaluates Chladni "
        "standing-wave eigenmodes cos(n*pi*x)*cos(m*pi*y) - cos(m*pi*x)*cos(n*pi*y) modulated by time and "
        "pointer bow coupling, rendering sumi ink grain collecting along zero-crossing nodal lines on warm "
        "washi parchment. Clean OGL gl.canvas mount and full teardown."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const MODES = [
    { id: 'm35', label: 'Mode (3, 5)', n: 3.0, m: 5.0, hz: 440 },
    { id: 'm47', label: 'Mode (4, 7)', n: 4.0, m: 7.0, hz: 682 },
    { id: 'm59', label: 'Mode (5, 9)', n: 5.0, m: 9.0, hz: 936 }
  ] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let modeIdx = $state(0);
  let sharpness = $state(1.0);
  let activeHz = $state(440);
  const current = $derived(MODES[modeIdx]);

  const plate = {
    n: 3.0,
    m: 5.0,
    sharp: 1.0,
    px: 0.5,
    py: 0.5,
    draw: null as (() => void) | null
  };

  $effect(() => {
    const md = MODES[modeIdx];
    plate.n = md.n;
    plate.m = md.m;
    plate.sharp = sharpness;
    plate.draw?.();
  });

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: Renderer;
    try {
      renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true });
    } catch {
      host.textContent = 'WebGL2 unavailable.';
      return;
    }
    const gl = renderer.gl;
    host.appendChild(gl.canvas);

    const vertex = `
      attribute vec2 position;
      attribute vec2 uv;
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = vec4(position, 0.0, 1.0);
      }
    `;
    const fragment = `
      precision highp float;
      uniform float uTime;
      uniform float uN;
      uniform float uM;
      uniform float uSharp;
      uniform vec2 uRes;
      uniform vec2 uPtr;
      varying vec2 vUv;

      void main() {
        vec2 asp = vec2(uRes.x / max(uRes.y, 1.0), 1.0);
        vec2 p = (vUv - 0.5) * asp * 1.45;
        vec2 m = (uPtr - 0.5) * asp * 1.45;
        float pi = 3.14159265;
        float phase = 0.25 * sin(uTime * 0.75);
        float a = cos(uN * pi * (p.x + 0.5) + phase) * cos(uM * pi * (p.y + 0.5));
        float b = cos(uM * pi * (p.x + 0.5)) * cos(uN * pi * (p.y + 0.5) - phase);
        float c = cos((uN + 1.0) * pi * (p.x + 0.5) - uTime * 0.35) * cos((uM - 1.0) * pi * (p.y + 0.5));
        float bow = exp(-length(p - m) * 2.8) * 0.45;
        float wave = mix(a - b, c, 0.22 + bow * 0.35);
        float nodal = exp(-abs(wave) * (9.5 * uSharp));
        float rings = exp(-abs(fract(abs(wave) * 3.0) - 0.5) * 18.0) * 0.16;
        vec3 washi = vec3(0.955, 0.94, 0.905);
        vec3 sumi = vec3(0.12, 0.115, 0.11);
        vec3 seal = vec3(0.74, 0.22, 0.16);
        vec3 col = mix(washi, sumi, clamp(nodal * 0.92 + rings, 0.0, 1.0));
        col = mix(col, seal, exp(-abs(length(p - m) - 0.14) * 34.0) * 0.75);
        gl_FragColor = vec4(col, 1.0);
      }
    `;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: {
        uTime: { value: 0 },
        uN: { value: plate.n },
        uM: { value: plate.m },
        uSharp: { value: plate.sharp },
        uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] },
        uPtr: { value: [plate.px, plate.py] }
      }
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    const t0 = performance.now();

    const draw = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 1.2 : (now - t0) * 0.001;
      program.uniforms.uN.value = plate.n;
      program.uniforms.uM.value = plate.m;
      program.uniforms.uSharp.value = plate.sharp;
      program.uniforms.uPtr.value = [plate.px, plate.py];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(draw);
    };

    const sync = (): void => {
      const w = host.clientWidth || 1;
      const h = host.clientHeight || 1;
      renderer.setSize(w, h);
      program.uniforms.uRes.value = [w, h];
      if (reduced) draw(t0);
    };

    const onPtr = (ev: PointerEvent): void => {
      const rect = host.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      plate.px = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      plate.py = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top) / rect.height));
      activeHz = Math.round(MODES[modeIdx].hz * (0.94 + 0.12 * plate.px));
      if (reduced) draw(t0);
    };

    plate.draw = reduced ? () => draw(t0) : null;
    sync();
    const ro = new ResizeObserver(sync);
    ro.observe(host);
    window.addEventListener('pointermove', onPtr, { passive: true });
    draw(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener('pointermove', onPtr);
      plate.draw = null;
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });
</script>

<main class="washi-gallery">
  <aside class="placard">
    <div>
      <p class="folio">HAMAMATSU RESONANCE FOUNDRY · PLATE NO. 08</p>
      <h1>Chladni Nodal Harmonics</h1>
      <p class="essay">Brass plate standing-wave eigenmodes rendered as sumi pigment along zero-amplitude nodal curves.</p>
    </div>

    <div class="mode-stack" role="radiogroup" aria-label="Harmonic eigenmode">
      {#each MODES as m, i (m.id)}
        <button
          type="button"
          role="radio"
          aria-checked={modeIdx === i}
          class={['mode-btn', modeIdx === i && 'active']}
          onclick={() => (modeIdx = i)}
        >
          <span>{m.label}</span>
          <span class="hz">{m.hz} Hz</span>
        </button>
      {/each}
    </div>

    <label class="damp-sl">
      <span>NODAL SHARPNESS {sharpness.toFixed(2)}×</span>
      <input type="range" min="0.5" max="1.8" step="0.05" bind:value={sharpness} />
    </label>

    <div class="colophon">
      <span>BOW EXCITATION <strong>{activeHz} Hz</strong></span>
      <span>EIGENMODE <strong>({current.n}, {current.m})</strong></span>
    </div>
  </aside>

  <section class="plate-mount" aria-label="Chladni nodal shader">
    <div class="stage" bind:this={hostEl}></div>
  </section>
</main>

<style>
  :global(:root) {
    --washi: oklch(0.968 0.011 82);
    --card: oklch(0.942 0.014 80);
    --sumi: oklch(0.18 0.01 60);
    --slate: oklch(0.32 0.012 64);
    --seal: oklch(0.52 0.16 28);
    --hair: oklch(0.82 0.016 76);
  }
  :global(body) {
    margin: 0;
    background: var(--washi);
    color: var(--sumi);
    font-family: 'Plus Jakarta Sans Variable', sans-serif;
    font-size: 1rem;
  }
  .washi-gallery {
    min-height: 100svh;
    max-width: 88rem;
    margin: 0 auto;
    padding: 1.1rem;
    box-sizing: border-box;
    display: grid;
    grid-template-columns: minmax(18rem, 23rem) minmax(0, 1fr);
    gap: 1.1rem;
  }
  .placard {
    background: var(--card);
    border: 1px solid var(--hair);
    border-radius: 3px;
    padding: 1.3rem;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 1rem;
  }
  .folio, .hz, .damp-sl span, .colophon {
    font-family: 'JetBrains Mono Variable', monospace;
  }
  .folio {
    margin: 0 0 0.4rem;
    font-size: 0.72rem;
    color: var(--seal);
  }
  h1 {
    margin: 0 0 0.5rem;
    font-family: 'Instrument Serif', Georgia, serif;
    font-weight: 400;
    font-size: clamp(2.85rem, 4.4vw, 3.8rem);
    line-height: 0.98;
  }
  .essay {
    margin: 0;
    font-size: 0.96rem;
    line-height: 1.5;
    color: var(--slate);
  }
  .mode-stack {
    display: grid;
    gap: 0.45rem;
  }
  .mode-btn {
    display: flex;
    justify-content: space-between;
    padding: 0.62rem 0.75rem;
    border: 1px solid var(--hair);
    border-radius: 2px;
    background: var(--washi);
    color: var(--sumi);
    font: 600 0.86rem/1.2 inherit;
    cursor: pointer;
  }
  .mode-btn.active {
    background: var(--sumi);
    border-color: var(--sumi);
    color: var(--washi);
  }
  .hz { font-size: 0.76rem; }
  .damp-sl {
    display: grid;
    gap: 0.28rem;
    font-size: 0.74rem;
    color: var(--slate);
  }
  .damp-sl input {
    width: 100%;
    accent-color: var(--seal);
  }
  .colophon {
    display: grid;
    gap: 0.35rem;
    padding-top: 0.85rem;
    border-top: 1px solid var(--hair);
    font-size: 0.76rem;
    color: var(--slate);
  }
  .colophon strong {
    color: var(--sumi);
    font-variant-numeric: tabular-nums;
  }
  .plate-mount {
    border: 1px solid var(--hair);
    border-radius: 3px;
    overflow: hidden;
    min-height: 26rem;
  }
  .stage {
    position: relative;
    width: 100%;
    height: 100%;
    min-height: 26rem;
  }
  .stage :global(canvas) {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
  }
  button:focus-visible, input:focus-visible {
    outline: 2px solid var(--seal);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    .washi-gallery, h1, .essay {
      opacity: 1;
      transition: none;
    }
  }
  @media (max-width: 860px) {
    .washi-gallery {
      grid-template-columns: 1fr;
    }
  }
</style>"""
    return make_row(system_prompt, "v9_scale_t3_ogl_08_hamamatsu_chladni_plate", "W01_kyoto_washi_sumi", prompt, think, code)


# =============================================================================
# 09. Lyon Aerodynamic Wind Tunnel — Curl-Noise Fluid Advection Ribbons
#     World: W24_cinema_film_grain_vermilion (Dark, max_radius 0.125rem, no blur)
#     Fonts: Fraunces Variable / Rethink Sans Variable / JetBrains Mono Variable
# =============================================================================
def build_09_lyon_curl_windtunnel(system_prompt: str) -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 dark cinema-vermilion curl-noise aerodynamic smoke-streamline tunnel for Lyon Aerodynamic "
        "Wind Tunnel in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use charcoal-cinema and vermilion OKLCH "
        "tokens (<=2px corners, zero blur), Fraunces Variable display, Rethink Sans Variable body, and JetBrains "
        "Mono Variable Mach telemetry. Place a letterbox header above the flow tunnel and a cue bar beneath with "
        "Mach-regime presets, vorticity slider, pointer airfoil obstacle, and clean WebGL2 teardown."
    )
    think = (
        "Lyon Aerodynamic Wind Tunnel uses W24 cinema charcoal oklch(0.125 0.006 25), warm ivory ink "
        "oklch(0.95 0.008 70), and vermilion accent oklch(0.62 0.23 26) with Fraunces Variable display. "
        "The GLSL shader computes finite-difference curl of a multi-octave potential field plus a potential-flow "
        "doublet around the pointer airfoil coordinate, advecting luminous laminar and turbulent smoke ribbons. "
        "OGL gl.canvas mounts cleanly on hostEl with zero leaks."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const REGIMES = [
    { id: 'lam', label: 'Laminar 0.25M', mach: 0.25, turb: 0.45, spd: 0.7 },
    { id: 'trn', label: 'Transonic 0.82M', mach: 0.82, turb: 0.92, spd: 1.15 },
    { id: 'vtx', label: 'Vortex Shed 1.15M', mach: 1.15, turb: 1.45, spd: 1.65 }
  ] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let regIdx = $state(1);
  let vort = $state(1.0);
  let dragCd = $state(0.28);
  const regime = $derived(REGIMES[regIdx]);

  const flow = {
    turb: 0.92,
    spd: 1.15,
    px: 0.42,
    py: 0.5,
    draw: null as (() => void) | null
  };

  $effect(() => {
    const r = REGIMES[regIdx];
    flow.turb = r.turb * vort;
    flow.spd = r.spd;
    flow.draw?.();
  });

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: Renderer;
    try {
      renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true });
    } catch {
      host.textContent = 'WebGL2 unavailable.';
      return;
    }
    const gl = renderer.gl;
    host.appendChild(gl.canvas);

    const vertex = `
      attribute vec2 position;
      attribute vec2 uv;
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = vec4(position, 0.0, 1.0);
      }
    `;
    const fragment = `
      precision highp float;
      uniform float uTime;
      uniform float uTurb;
      uniform float uSpd;
      uniform vec2 uRes;
      uniform vec2 uPtr;
      varying vec2 vUv;

      float psi(vec2 p, float t) {
        return sin(p.x * 2.1 - t * 1.1) * cos(p.y * 2.4 + t * 0.4)
             + 0.5 * sin(p.x * 4.3 + p.y * 3.1 - t * 1.6)
             + 0.25 * cos(p.x * 7.2 - p.y * 5.8 + t * 2.0);
      }
      vec2 curl(vec2 p, float t) {
        float e = 0.02;
        float dy = (psi(p + vec2(0.0, e), t) - psi(p - vec2(0.0, e), t)) / (2.0 * e);
        float dx = (psi(p + vec2(e, 0.0), t) - psi(p - vec2(e, 0.0), t)) / (2.0 * e);
        return vec2(dy, -dx);
      }
      void main() {
        vec2 asp = vec2(uRes.x / max(uRes.y, 1.0), 1.0);
        vec2 p = (vUv - 0.5) * asp * 2.2;
        vec2 m = (uPtr - 0.5) * asp * 2.2;
        vec2 q = p;
        float t = uTime * uSpd;
        for (int i = 0; i < 3; i++) {
          vec2 d = q - m;
          float r2 = max(dot(d, d), 0.035);
          vec2 doublet = vec2(d.y * d.y - d.x * d.x, -2.0 * d.x * d.y) / (r2 * r2) * 0.015;
          q += (curl(q, t) * 0.14 * uTurb + doublet) * 0.45;
        }
        float ribbons = 0.5 + 0.5 * sin(q.y * 19.0 + q.x * 2.2 - t * 1.5);
        float filaments = pow(ribbons, 4.0);
        float wake = exp(-length(p - m) * 3.6);
        vec3 bg = vec3(0.05, 0.046, 0.045);
        vec3 smoke = vec3(0.86, 0.82, 0.76);
        vec3 vermilion = vec3(0.92, 0.28, 0.18);
        vec3 col = mix(bg, smoke, filaments * 0.72);
        col = mix(col, vermilion, clamp(wake * 0.85 + pow(ribbons, 10.0) * 0.38, 0.0, 1.0));
        gl_FragColor = vec4(col, 1.0);
      }
    `;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: {
        uTime: { value: 0 },
        uTurb: { value: flow.turb },
        uSpd: { value: flow.spd },
        uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] },
        uPtr: { value: [flow.px, flow.py] }
      }
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    const t0 = performance.now();

    const frame = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 2.5 : (now - t0) * 0.001;
      program.uniforms.uTurb.value = flow.turb;
      program.uniforms.uSpd.value = flow.spd;
      program.uniforms.uPtr.value = [flow.px, flow.py];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(frame);
    };

    const fit = (): void => {
      const w = host.clientWidth || 1;
      const h = host.clientHeight || 1;
      renderer.setSize(w, h);
      program.uniforms.uRes.value = [w, h];
      if (reduced) frame(t0);
    };

    const move = (ev: PointerEvent): void => {
      const rect = host.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      flow.px = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      flow.py = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top) / rect.height));
      dragCd = Number((0.18 + 0.24 * Math.abs(flow.py - 0.5) + 0.08 * vort).toFixed(2));
      if (reduced) frame(t0);
    };

    flow.draw = reduced ? () => frame(t0) : null;
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(host);
    window.addEventListener('pointermove', move, { passive: true });
    frame(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener('pointermove', move);
      flow.draw = null;
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });
</script>

<main class="tunnel-wrap">
  <header class="letterbox">
    <div>
      <span class="reel">LYON AERODYNAMIC WIND TUNNEL · TEST SECTION 04</span>
      <h1>Curl-Noise Streamlines</h1>
      <p class="cap">Divergence-free curl advection around a movable airfoil doublet. Regime: {regime.label}.</p>
    </div>
    <div class="mach-pill">MACH {regime.mach.toFixed(2)}</div>
  </header>

  <section class="tunnel-stage" aria-label="Wind tunnel curl-noise shader">
    <div class="stage" bind:this={hostEl}></div>
  </section>

  <footer class="cue-bar">
    <div class="reg-tabs" role="radiogroup" aria-label="Flow regime">
      {#each REGIMES as r, i (r.id)}
        <button
          type="button"
          role="radio"
          aria-checked={regIdx === i}
          class={['reg-btn', regIdx === i && 'on']}
          onclick={() => (regIdx = i)}
        >
          {r.label}
        </button>
      {/each}
    </div>
    <label class="vort-sl">
      <span>VORTICITY {vort.toFixed(2)}×</span>
      <input type="range" min="0.4" max="1.8" step="0.05" bind:value={vort} />
    </label>
    <div class="cd-read">Cd <strong>{dragCd.toFixed(2)}</strong></div>
  </footer>
</main>

<style>
  :global(:root) {
    --cin-bg: oklch(0.125 0.006 25);
    --cin-bar: oklch(0.175 0.008 25);
    --cin-ink: oklch(0.95 0.008 70);
    --cin-sub: oklch(0.84 0.01 66);
    --cin-red: oklch(0.62 0.23 26);
    --cin-rule: oklch(0.29 0.012 28);
  }
  :global(body) {
    margin: 0;
    background: var(--cin-bg);
    color: var(--cin-ink);
    font-family: 'Rethink Sans Variable', sans-serif;
    font-size: 1rem;
  }
  .tunnel-wrap {
    min-height: 100svh;
    max-width: 90rem;
    margin: 0 auto;
    padding: 1rem;
    box-sizing: border-box;
    display: grid;
    grid-template-rows: auto minmax(24rem, 1fr) auto;
    gap: 0.85rem;
  }
  .letterbox {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    gap: 1rem;
    background: var(--cin-bar);
    border: 1px solid var(--cin-rule);
    border-radius: 2px;
    padding: 1rem 1.2rem;
  }
  .reel, .mach-pill, .vort-sl span, .cd-read {
    font-family: 'JetBrains Mono Variable', monospace;
  }
  .reel {
    display: block;
    font-size: 0.72rem;
    color: var(--cin-red);
    margin-bottom: 0.25rem;
  }
  h1 {
    margin: 0 0 0.3rem;
    font-family: 'Fraunces Variable', Georgia, serif;
    font-weight: 600;
    font-size: clamp(2.65rem, 4.1vw, 3.5rem);
    line-height: 1.02;
  }
  .cap {
    margin: 0;
    font-size: 0.95rem;
    color: var(--cin-sub);
  }
  .mach-pill {
    padding: 0.45rem 0.75rem;
    border: 1px solid var(--cin-red);
    border-radius: 2px;
    font-size: 0.82rem;
    color: var(--cin-ink);
    white-space: nowrap;
  }
  .tunnel-stage {
    border: 1px solid var(--cin-rule);
    border-radius: 2px;
    overflow: hidden;
    min-height: 24rem;
  }
  .stage {
    position: relative;
    width: 100%;
    height: 100%;
    min-height: 24rem;
  }
  .stage :global(canvas) {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
  }
  .cue-bar {
    display: grid;
    grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr) auto;
    gap: 1rem;
    align-items: center;
    background: var(--cin-bar);
    border: 1px solid var(--cin-rule);
    border-radius: 2px;
    padding: 0.85rem 1.15rem;
  }
  .reg-tabs {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.35rem;
  }
  .reg-btn {
    padding: 0.52rem 0.55rem;
    border: 1px solid var(--cin-rule);
    border-radius: 2px;
    background: var(--cin-bg);
    color: var(--cin-ink);
    font: 600 0.8rem/1.15 inherit;
    cursor: pointer;
  }
  .reg-btn.on {
    background: var(--cin-red);
    border-color: var(--cin-red);
    color: oklch(0.98 0.005 70);
  }
  .vort-sl {
    display: grid;
    gap: 0.22rem;
    font-size: 0.72rem;
    color: var(--cin-sub);
  }
  .vort-sl input {
    width: 100%;
    accent-color: var(--cin-red);
  }
  .cd-read {
    font-size: 0.82rem;
    color: var(--cin-sub);
  }
  .cd-read strong {
    color: var(--cin-ink);
    font-variant-numeric: tabular-nums;
  }
  button:focus-visible, input:focus-visible {
    outline: 2px solid var(--cin-red);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    .tunnel-wrap, h1, .cap {
      opacity: 1;
      transition: none;
    }
  }
  @media (max-width: 860px) {
    .letterbox {
      flex-direction: column;
      align-items: flex-start;
    }
    .cue-bar, .reg-tabs {
      grid-template-columns: 1fr;
    }
  }
</style>"""
    return make_row(system_prompt, "v9_scale_t3_ogl_09_lyon_curl_windtunnel", "W24_cinema_film_grain_vermilion", prompt, think, code)


# =============================================================================
# 10. Delft Metamaterial Lattice Studio — Raymarched Gyroid Minimal Surface SDF
#     World: W18_monochrome_editorial_noir (Dark, max_radius 0.125rem, no blur)
#     Fonts: Instrument Serif / Rethink Sans Variable / JetBrains Mono Variable
# =============================================================================
def build_10_delft_gyroid_sdf(system_prompt: str) -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 monochrome editorial noir raymarched gyroid minimal-surface SDF explorer for Delft "
        "Metamaterial Lattice Studio in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use pure monochrome "
        "noir and silver-ivory OKLCH tokens (<=2px corners, zero blur), Instrument Serif display, Rethink "
        "Sans Variable body, and JetBrains Mono Variable specs. Use an asymmetric 2-column split (editorial "
        "manifesto + controls left, raymarched gyroid stage right) with lattice-wall presets, porosity slider, "
        "pointer camera orbit, and strict reduced-motion and WebGL2 disposal."
    )
    think = (
        "Delft Metamaterial Lattice Studio uses W18 monochrome editorial noir (oklch(0.12 0.002 0) ground, "
        "oklch(0.955 0.003 90) ink, silver accent oklch(0.84 0.01 90), 2px corners, zero blur) with "
        "Instrument Serif display. The custom GLSL fragment shader raymarches a 3D triply periodic minimal "
        "surface (gyroid: dot(sin(p), cos(p.yzx))) with finite-difference surface normals, rim lighting, "
        "and pointer-driven camera yaw/pitch. Mount gl.canvas into hostEl with full teardown."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const LATTICES = [
    { id: 'gyr', name: 'Schoen Gyroid', scale: 2.3, wall: 0.22, stiffGpa: 18.4 },
    { id: 'sch', name: 'Double Gyroid', scale: 3.1, wall: 0.16, stiffGpa: 26.8 },
    { id: 'dia', name: 'Micro-Trabecular', scale: 3.9, wall: 0.12, stiffGpa: 34.2 }
  ] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let latIdx = $state(0);
  let porosity = $state(0.22);
  let orbitDeg = $state(0);
  const lattice = $derived(LATTICES[latIdx]);

  const cam = {
    scale: 2.3,
    wall: 0.22,
    px: 0.5,
    py: 0.5,
    draw: null as (() => void) | null
  };

  $effect(() => {
    const l = LATTICES[latIdx];
    cam.scale = l.scale;
    cam.wall = porosity;
    cam.draw?.();
  });

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: Renderer;
    try {
      renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true });
    } catch {
      host.textContent = 'WebGL2 unavailable.';
      return;
    }
    const gl = renderer.gl;
    host.appendChild(gl.canvas);

    const vertex = `
      attribute vec2 position;
      attribute vec2 uv;
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = vec4(position, 0.0, 1.0);
      }
    `;
    const fragment = `
      precision highp float;
      uniform float uTime;
      uniform float uScale;
      uniform float uWall;
      uniform vec2 uRes;
      uniform vec2 uPtr;
      varying vec2 vUv;

      float gyroid(vec3 p) {
        vec3 s = p * uScale;
        float g = abs(dot(sin(s), cos(s.yzx))) / uScale;
        return g - uWall * 0.42;
      }
      vec3 calcNormal(vec3 p) {
        float e = 0.008;
        return normalize(vec3(
          gyroid(p + vec3(e, 0.0, 0.0)) - gyroid(p - vec3(e, 0.0, 0.0)),
          gyroid(p + vec3(0.0, e, 0.0)) - gyroid(p - vec3(0.0, e, 0.0)),
          gyroid(p + vec3(0.0, 0.0, e)) - gyroid(p - vec3(0.0, 0.0, e))
        ));
      }
      void main() {
        vec2 uv = (vUv - 0.5) * vec2(uRes.x / max(uRes.y, 1.0), 1.0);
        float yaw = (uPtr.x - 0.5) * 1.6 + uTime * 0.16;
        float pitch = (uPtr.y - 0.5) * 0.9;
        vec3 ro = vec3(0.0, 0.0, uTime * 0.45);
        vec3 rd = normalize(vec3(uv, 1.15));
        float cy = cos(yaw), sy = sin(yaw);
        float cp = cos(pitch), sp = sin(pitch);
        rd.yz = mat2(cp, -sp, sp, cp) * rd.yz;
        rd.xz = mat2(cy, -sy, sy, cy) * rd.xz;

        float t = 0.25;
        float hit = 0.0;
        for (int i = 0; i < 42; i++) {
          float d = gyroid(ro + rd * t);
          if (d < 0.004) {
            hit = 1.0;
            break;
          }
          t += clamp(d * 0.72, 0.015, 0.35);
          if (t > 6.5) break;
        }
        vec3 bg = vec3(0.045, 0.045, 0.048);
        if (hit > 0.5) {
          vec3 pos = ro + rd * t;
          vec3 n = calcNormal(pos);
          vec3 l = normalize(vec3(0.5, 0.8, -0.4));
          float diff = clamp(dot(n, l), 0.0, 1.0);
          float rim = pow(1.0 - clamp(dot(n, -rd), 0.0, 1.0), 2.6);
          float fog = exp(-t * 0.28);
          float shade = (0.14 + 0.72 * diff + 0.42 * rim) * fog;
          gl_FragColor = vec4(mix(bg, vec3(0.92, 0.91, 0.88), clamp(shade, 0.0, 1.0)), 1.0);
        } else {
          gl_FragColor = vec4(bg, 1.0);
        }
      }
    `;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: {
        uTime: { value: 0 },
        uScale: { value: cam.scale },
        uWall: { value: cam.wall },
        uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] },
        uPtr: { value: [cam.px, cam.py] }
      }
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    const t0 = performance.now();

    const frame = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 1.6 : (now - t0) * 0.001;
      program.uniforms.uScale.value = cam.scale;
      program.uniforms.uWall.value = cam.wall;
      program.uniforms.uPtr.value = [cam.px, cam.py];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(frame);
    };

    const fit = (): void => {
      const w = host.clientWidth || 1;
      const h = host.clientHeight || 1;
      renderer.setSize(w, h);
      program.uniforms.uRes.value = [w, h];
      if (reduced) frame(t0);
    };

    const move = (ev: PointerEvent): void => {
      const rect = host.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      cam.px = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      cam.py = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top) / rect.height));
      orbitDeg = Math.round((cam.px - 0.5) * 90);
      if (reduced) frame(t0);
    };

    cam.draw = reduced ? () => frame(t0) : null;
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(host);
    window.addEventListener('pointermove', move, { passive: true });
    frame(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener('pointermove', move);
      cam.draw = null;
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });
</script>

<main class="noir-split">
  <section class="manifesto">
    <header>
      <p class="index">DELFT METAMATERIAL LATTICE STUDIO · MONOGRAPH X</p>
      <h1>Gyroid Minimal Surface</h1>
      <p class="prose">Raymarched triply periodic minimal-surface architecture carved in monochrome specular relief. Drag pointer to yaw camera ({orbitDeg}°).</p>
    </header>

    <div class="lat-ctrl">
      <div class="lat-list" role="radiogroup" aria-label="Lattice geometry">
        {#each LATTICES as l, i (l.id)}
          <button
            type="button"
            role="radio"
            aria-checked={latIdx === i}
            class={['lat-btn', latIdx === i && 'active']}
            onclick={() => {
              latIdx = i;
              porosity = l.wall;
            }}
          >
            <span>{l.name}</span>
            <span class="gpa">{l.stiffGpa} GPa</span>
          </button>
        {/each}
      </div>

      <label class="wall-sl">
        <span>MEMBRANE THICKNESS {porosity.toFixed(2)} mm</span>
        <input type="range" min="0.08" max="0.42" step="0.02" bind:value={porosity} />
      </label>
    </div>

    <footer class="specs">
      <span>MODULUS <strong>{lattice.stiffGpa} GPa</strong></span>
      <span>PERIOD <strong>{lattice.scale.toFixed(1)}π</strong></span>
    </footer>
  </section>

  <section class="sdf-frame" aria-label="Raymarched gyroid SDF stage">
    <div class="stage" bind:this={hostEl}></div>
  </section>
</main>

<style>
  :global(:root) {
    --nr-bg: oklch(0.12 0.002 0);
    --nr-card: oklch(0.17 0.003 0);
    --nr-ink: oklch(0.955 0.003 90);
    --nr-sub: oklch(0.84 0.004 90);
    --nr-acc: oklch(0.84 0.01 90);
    --nr-line: oklch(0.28 0.004 0);
  }
  :global(body) {
    margin: 0;
    background: var(--nr-bg);
    color: var(--nr-ink);
    font-family: 'Rethink Sans Variable', sans-serif;
    font-size: 1rem;
  }
  .noir-split {
    min-height: 100svh;
    max-width: 90rem;
    margin: 0 auto;
    padding: 1.1rem;
    box-sizing: border-box;
    display: grid;
    grid-template-columns: minmax(19rem, 26rem) minmax(0, 1fr);
    gap: 1.1rem;
  }
  .manifesto {
    background: var(--nr-card);
    border: 1px solid var(--nr-line);
    border-radius: 2px;
    padding: 1.4rem;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 1.2rem;
  }
  .index, .gpa, .wall-sl span, .specs {
    font-family: 'JetBrains Mono Variable', monospace;
  }
  .index {
    margin: 0 0 0.45rem;
    font-size: 0.72rem;
    letter-spacing: 0.08em;
    color: var(--nr-acc);
  }
  h1 {
    margin: 0 0 0.55rem;
    font-family: 'Instrument Serif', Georgia, serif;
    font-weight: 400;
    font-size: clamp(2.9rem, 4.4vw, 3.85rem);
    line-height: 0.96;
  }
  .prose {
    margin: 0;
    font-size: 0.96rem;
    line-height: 1.5;
    color: var(--nr-sub);
  }
  .lat-ctrl {
    display: grid;
    gap: 0.85rem;
  }
  .lat-list {
    display: grid;
    gap: 0.45rem;
  }
  .lat-btn {
    display: flex;
    justify-content: space-between;
    padding: 0.65rem 0.75rem;
    border: 1px solid var(--nr-line);
    border-radius: 2px;
    background: var(--nr-bg);
    color: var(--nr-ink);
    font: 600 0.86rem/1.2 inherit;
    cursor: pointer;
  }
  .lat-btn.active {
    background: var(--nr-ink);
    border-color: var(--nr-ink);
    color: var(--nr-bg);
  }
  .gpa { font-size: 0.74rem; }
  .wall-sl {
    display: grid;
    gap: 0.25rem;
    font-size: 0.74rem;
    color: var(--nr-sub);
  }
  .wall-sl input {
    width: 100%;
    accent-color: var(--nr-acc);
  }
  .specs {
    display: flex;
    justify-content: space-between;
    padding-top: 0.85rem;
    border-top: 1px solid var(--nr-line);
    font-size: 0.78rem;
    color: var(--nr-sub);
  }
  .specs strong {
    color: var(--nr-ink);
    font-variant-numeric: tabular-nums;
  }
  .sdf-frame {
    border: 1px solid var(--nr-line);
    border-radius: 2px;
    overflow: hidden;
    min-height: 26rem;
  }
  .stage {
    position: relative;
    width: 100%;
    height: 100%;
    min-height: 26rem;
  }
  .stage :global(canvas) {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
  }
  button:focus-visible, input:focus-visible {
    outline: 2px solid var(--nr-acc);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    .noir-split, h1, .prose {
      opacity: 1;
      transition: none;
    }
  }
  @media (max-width: 860px) {
    .noir-split {
      grid-template-columns: 1fr;
    }
  }
</style>"""
    return make_row(system_prompt, "v9_scale_t3_ogl_10_delft_gyroid_sdf", "W18_monochrome_editorial_noir", prompt, think, code)


def build_part1_rows(system_prompt: str) -> list[tuple[str, dict[str, Any]]]:
    return [
        build_01_catania_magma_fbm(system_prompt),
        build_02_palau_voronoi_caustics(system_prompt),
        build_03_kew_turing_morphogenesis(system_prompt),
        build_04_jena_thinfilm_diffraction(system_prompt),
        build_05_kiruna_aurora_curtains(system_prompt),
        build_06_azores_bathymetry_isolines(system_prompt),
        build_07_grenoble_magnetic_flux(system_prompt),
        build_08_hamamatsu_chladni_plate(system_prompt),
        build_09_lyon_curl_windtunnel(system_prompt),
        build_10_delft_gyroid_sdf(system_prompt),
    ]
