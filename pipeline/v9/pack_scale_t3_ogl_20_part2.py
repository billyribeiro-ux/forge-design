"""Part 2 (Apps 11-20) of the 20x T3 OGL WebGL2 Custom GLSL Shader Svelte 5.60 pack."""
from __future__ import annotations

from typing import Any

from pack_scale_t3_ogl_20_part1 import make_row


# =============================================================================
# 11. Tenerife Teide Heliophysics Station — Solar Corona Plasmoid & Prominence Arcs
#     World: W21_te_anodized_black (Dark, max_radius 1.25rem, no blur)
#     Fonts: Space Grotesk Variable / Plus Jakarta Sans Variable / JetBrains Mono Variable
# =============================================================================
def build_11_tenerife_solar_corona(system_prompt: str) -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 anodized-black solar corona coronagraph and prominence arc visualizer for Tenerife Teide "
        "Heliophysics Station in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use anodized-black and "
        "signal-orange OKLCH tokens (zero blur), Space Grotesk Variable display, Plus Jakarta Sans Variable "
        "copy, and JetBrains Mono Variable flux readouts. Arrange a compact hardware header strip over the "
        "coronagraph shader stage and a bottom control rack with solar-band presets, flare-energy slider, "
        "pointer coronal-loop anchor, and clean WebGL2 teardown."
    )
    think = (
        "Tenerife Teide Heliophysics Station uses W21 anodized-black OKLCH (oklch(0.15 0.004 60) ground, "
        "oklch(0.95 0.005 80) ink, orange hardware accent oklch(0.68 0.21 38), zero blur). The GLSL shader "
        "occults a central solar disk and radiates polar-coordinate coronal streamers, prominence loops, and "
        "pointer-steered coronal mass ejection arcs using angular harmonic noise. OGL gl.canvas mounts on "
        "hostEl with full RAF, ResizeObserver, pointer, and WEBGL_lose_context cleanup."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const BANDS = [
    { id: 'ha', label: 'H-Alpha 656nm', rays: 9.0, gain: 1.0, kK: 12 },
    { id: 'he', label: 'He-II 304Å', rays: 13.0, gain: 1.35, kK: 68 },
    { id: 'fe', label: 'Fe-XII 193Å', rays: 17.0, gain: 1.65, kK: 1450 }
  ] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let bandIdx = $state(1);
  let flare = $state(1.1);
  let windKms = $state(485);
  const band = $derived(BANDS[bandIdx]);

  const sun = {
    rays: 13.0,
    gain: 1.35,
    px: 0.5,
    py: 0.5,
    draw: null as (() => void) | null
  };

  $effect(() => {
    const b = BANDS[bandIdx];
    sun.rays = b.rays;
    sun.gain = b.gain * flare;
    sun.draw?.();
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
      uniform float uRays;
      uniform float uGain;
      uniform vec2 uRes;
      uniform vec2 uPtr;
      varying vec2 vUv;

      void main() {
        vec2 asp = vec2(uRes.x / max(uRes.y, 1.0), 1.0);
        vec2 p = (vUv - 0.5) * asp * 2.1;
        vec2 m = (uPtr - 0.5) * asp * 2.1;
        float r = length(p);
        float a = atan(p.y, p.x);
        float ma = atan(m.y, m.x);
        float streamer = 0.5 + 0.5 * sin(a * uRays + uTime * 0.45 + 1.8 * sin(r * 3.4 - uTime * 1.1));
        float filaments = 0.5 + 0.5 * cos(a * (uRays * 1.7) - uTime * 0.6 + r * 6.0);
        float cme = exp(-abs(sin((a - ma) * 0.5)) * 6.0) * exp(-abs(r - 0.62) * 5.2) * 0.85;
        float halo = exp(-max(r - 0.34, 0.0) * 2.55) * (0.48 + 0.52 * streamer * filaments) * uGain;
        float occult = smoothstep(0.32, 0.355, r);
        float limb = exp(-abs(r - 0.35) * 34.0) * 1.15;
        vec3 space = vec3(0.035, 0.032, 0.03);
        vec3 plasma = mix(vec3(0.88, 0.28, 0.06), vec3(1.0, 0.78, 0.32), clamp(halo * 0.75 + limb, 0.0, 1.0));
        vec3 col = space + plasma * (halo + cme + limb) * occult;
        gl_FragColor = vec4(col, 1.0);
      }
    `;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: {
        uTime: { value: 0 },
        uRays: { value: sun.rays },
        uGain: { value: sun.gain },
        uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] },
        uPtr: { value: [sun.px, sun.py] }
      }
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    const t0 = performance.now();

    const frame = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 2.1 : (now - t0) * 0.001;
      program.uniforms.uRays.value = sun.rays;
      program.uniforms.uGain.value = sun.gain;
      program.uniforms.uPtr.value = [sun.px, sun.py];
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
      sun.px = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      sun.py = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top) / rect.height));
      windKms = Math.round(360 + 290 * Math.hypot(sun.px - 0.5, sun.py - 0.5));
      if (reduced) frame(t0);
    };

    sun.draw = reduced ? () => frame(t0) : null;
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(host);
    window.addEventListener('pointermove', move, { passive: true });
    frame(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener('pointermove', move);
      sun.draw = null;
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });
</script>

<main class="teide-rack">
  <header class="rack-top">
    <div>
      <span class="callsign">TENERIFE TEIDE HELIOPHYSICS STATION · 2390M</span>
      <h1>Coronagraph Plasma Arc</h1>
      <p class="intro">Occulted solar limb streamers and pointer-directed coronal loops. Filter: {band.label}.</p>
    </div>
    <div class="readouts">
      <span>WIND <strong>{windKms} km/s</strong></span>
      <span>TEMP <strong>{band.kK} kK</strong></span>
    </div>
  </header>

  <section class="corona-view" aria-label="Solar corona WebGL2 stage">
    <div class="stage" bind:this={hostEl}></div>
  </section>

  <footer class="rack-bot">
    <div class="band-btns" role="radiogroup" aria-label="Spectral filter band">
      {#each BANDS as b, i (b.id)}
        <button
          type="button"
          role="radio"
          aria-checked={bandIdx === i}
          class={['band-btn', bandIdx === i && 'on']}
          onclick={() => (bandIdx = i)}
        >
          {b.label}
        </button>
      {/each}
    </div>
    <label class="flare-sl">
      <span>FLARE GAIN {flare.toFixed(2)}×</span>
      <input type="range" min="0.6" max="1.8" step="0.05" bind:value={flare} />
    </label>
  </footer>
</main>

<style>
  :global(:root) {
    --an-bg: oklch(0.15 0.004 60);
    --an-mod: oklch(0.20 0.006 60);
    --an-ink: oklch(0.95 0.005 80);
    --an-sub: oklch(0.90 0.008 75);
    --an-org: oklch(0.68 0.21 38);
    --an-line: oklch(0.32 0.008 60);
  }
  :global(body) {
    margin: 0;
    background: var(--an-bg);
    color: var(--an-ink);
    font-family: 'Plus Jakarta Sans Variable', sans-serif;
    font-size: 1rem;
  }
  .teide-rack {
    min-height: 100svh;
    max-width: 88rem;
    margin: 0 auto;
    padding: 1rem;
    box-sizing: border-box;
    display: grid;
    grid-template-rows: auto minmax(24rem, 1fr) auto;
    gap: 0.85rem;
  }
  .rack-top, .rack-bot {
    background: var(--an-mod);
    border: 1px solid var(--an-line);
    border-radius: 12px;
    padding: 1rem 1.2rem;
  }
  .rack-top {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    gap: 1rem;
  }
  .callsign, .readouts, .flare-sl span {
    font-family: 'JetBrains Mono Variable', monospace;
  }
  .callsign {
    display: block;
    margin: 0 0 0.28rem;
    font-size: 0.72rem;
    color: var(--an-org);
  }
  h1 {
    margin: 0 0 0.3rem;
    font-family: 'Space Grotesk Variable', sans-serif;
    font-weight: 700;
    font-size: clamp(2.65rem, 4.1vw, 3.45rem);
    line-height: 1.02;
  }
  .intro {
    margin: 0;
    font-size: 0.95rem;
    color: var(--an-sub);
  }
  .readouts {
    display: flex;
    gap: 1rem;
    font-size: 0.8rem;
    color: var(--an-sub);
    white-space: nowrap;
  }
  .readouts strong {
    color: var(--an-ink);
    font-variant-numeric: tabular-nums;
  }
  .corona-view {
    border: 1px solid var(--an-line);
    border-radius: 12px;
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
  .rack-bot {
    display: grid;
    grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr);
    gap: 1rem;
    align-items: center;
  }
  .band-btns {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.4rem;
  }
  .band-btn {
    padding: 0.56rem 0.6rem;
    border: 1px solid var(--an-line);
    border-radius: 10px;
    background: var(--an-bg);
    color: var(--an-ink);
    font: 600 0.82rem/1.15 inherit;
    cursor: pointer;
  }
  .band-btn.on {
    background: var(--an-org);
    border-color: var(--an-org);
    color: oklch(0.14 0.004 60);
  }
  .flare-sl {
    display: grid;
    gap: 0.25rem;
    font-size: 0.74rem;
    color: var(--an-sub);
  }
  .flare-sl input {
    width: 100%;
    accent-color: var(--an-org);
  }
  button:focus-visible, input:focus-visible {
    outline: 2px solid var(--an-org);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    .teide-rack, h1, .intro {
      opacity: 1;
      transition: none;
    }
  }
  @media (max-width: 860px) {
    .rack-top { flex-direction: column; align-items: flex-start; }
    .rack-bot, .band-btns { grid-template-columns: 1fr; }
  }
</style>"""
    return make_row(system_prompt, "v9_scale_t3_ogl_11_tenerife_solar_corona", "W21_te_anodized_black", prompt, think, code)


# =============================================================================
# 12. L'Aquila Apennine Seismology Desk — Seismic P/S Wavefront Interference Rings
#     World: W03_milanese_travertine (Light, max_radius 0.375rem, no blur)
#     Fonts: Fraunces Variable / Rethink Sans Variable / JetBrains Mono Variable
# =============================================================================
def build_12_laquila_seismic_wavefronts(system_prompt: str) -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 daylight Milanese-travertine seismic P-wave and S-wave wavefront interference desk for "
        "L'Aquila Apennine Seismology Desk in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use warm "
        "travertine limestone, deep espresso ink, and bronze-umber OKLCH tokens (<=6px corners, zero blur), "
        "Fraunces Variable display, Rethink Sans Variable body, and JetBrains Mono Variable metrics. Include "
        "fault-epicenter presets, shear-attenuation slider, pointer epicenter coupling, and clean WebGL teardown."
    )
    think = (
        "L'Aquila Apennine Seismology Desk uses W03 daylight travertine OKLCH (oklch(0.935 0.018 78) ground, "
        "oklch(0.21 0.015 58) ink for APCA > 80, bronze accent oklch(0.46 0.11 45), <=6px corners, zero blur). "
        "The GLSL shader superposes fast longitudinal P-waves and slower transverse S-waves from two Apennine "
        "fault stations plus the pointer epicenter, sculpting limestone relief shading and terracotta wave crests. "
        "Mounted via gl.canvas on hostEl with complete cleanup."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const FAULTS = [
    { id: 'pag', name: 'Paganica Fault', vp: 5.8, vs: 3.3, mw: 4.6 },
    { id: 'cam', name: 'Campotosto Arc', vp: 6.4, vs: 3.6, mw: 5.1 },
    { id: 'nor', name: 'Norcia Graben', vp: 5.2, vs: 2.9, mw: 5.4 }
  ] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let faultIdx = $state(0);
  let damping = $state(1.0);
  let pgaG = $state(0.14);
  const fault = $derived(FAULTS[faultIdx]);

  const seis = {
    vp: 5.8,
    vs: 3.3,
    damp: 1.0,
    px: 0.5,
    py: 0.5,
    draw: null as (() => void) | null
  };

  $effect(() => {
    const f = FAULTS[faultIdx];
    seis.vp = f.vp;
    seis.vs = f.vs;
    seis.damp = damping;
    seis.draw?.();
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
      uniform float uVp;
      uniform float uVs;
      uniform float uDamp;
      uniform vec2 uRes;
      uniform vec2 uPtr;
      varying vec2 vUv;

      float waveAt(vec2 p, vec2 c, float k, float spd, float t) {
        float d = length(p - c);
        return sin(d * k - t * spd) * exp(-d * 1.15 * uDamp);
      }
      void main() {
        vec2 asp = vec2(uRes.x / max(uRes.y, 1.0), 1.0);
        vec2 p = (vUv - 0.5) * asp * 2.2;
        vec2 m = (uPtr - 0.5) * asp * 2.2;
        vec2 s1 = vec2(-0.62, 0.24);
        vec2 s2 = vec2(0.58, -0.28);
        float pWave = waveAt(p, s1, 13.0, uVp * 0.55, uTime) + waveAt(p, s2, 11.5, uVp * 0.5, uTime);
        float sWave = waveAt(p, m, 18.0, uVs * 0.72, uTime) * 1.25;
        float sum = (pWave + sWave) * 0.42;
        float crest = smoothstep(0.18, 0.78, sum);
        float trough = smoothstep(-0.18, -0.78, sum);
        float iso = 1.0 - smoothstep(0.02, 0.08, abs(fract(sum * 4.0) - 0.5));
        vec3 travertine = vec3(0.92, 0.895, 0.845);
        vec3 umber = vec3(0.42, 0.25, 0.16);
        vec3 charcoal = vec3(0.19, 0.17, 0.155);
        vec3 col = mix(travertine, umber, crest * 0.78);
        col = mix(col, charcoal, trough * 0.72 + iso * 0.28);
        float epi = exp(-abs(length(p - m) - 0.12) * 36.0);
        col = mix(col, vec3(0.68, 0.28, 0.14), epi * 0.85);
        gl_FragColor = vec4(col, 1.0);
      }
    `;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: {
        uTime: { value: 0 },
        uVp: { value: seis.vp },
        uVs: { value: seis.vs },
        uDamp: { value: seis.damp },
        uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] },
        uPtr: { value: [seis.px, seis.py] }
      }
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    const t0 = performance.now();

    const step = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 1.5 : (now - t0) * 0.001;
      program.uniforms.uVp.value = seis.vp;
      program.uniforms.uVs.value = seis.vs;
      program.uniforms.uDamp.value = seis.damp;
      program.uniforms.uPtr.value = [seis.px, seis.py];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(step);
    };

    const fit = (): void => {
      const w = host.clientWidth || 1;
      const h = host.clientHeight || 1;
      renderer.setSize(w, h);
      program.uniforms.uRes.value = [w, h];
      if (reduced) step(t0);
    };

    const move = (ev: PointerEvent): void => {
      const rect = host.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      seis.px = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      seis.py = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top) / rect.height));
      pgaG = Number((0.08 + 0.19 * (1 - Math.hypot(seis.px - 0.5, seis.py - 0.5))).toFixed(2));
      if (reduced) step(t0);
    };

    seis.draw = reduced ? () => step(t0) : null;
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(host);
    window.addEventListener('pointermove', move, { passive: true });
    step(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener('pointermove', move);
      seis.draw = null;
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });
</script>

<main class="apennine-desk">
  <header class="stone-header">
    <div>
      <p class="loc">L'AQUILA APENNINE SEISMOLOGY DESK · 42.35°N 13.40°E</p>
      <h1>Seismic Shear Wavefronts</h1>
      <p class="lead">Coupled longitudinal P-wave and transverse S-wave propagation across central Apennine limestone. Active fault: {fault.name}.</p>
    </div>
    <div class="fault-ctl">
      <div class="fault-tabs" role="radiogroup" aria-label="Fault zone">
        {#each FAULTS as f, i (f.id)}
          <button
            type="button"
            role="radio"
            aria-checked={faultIdx === i}
            class={['fault-btn', faultIdx === i && 'on']}
            onclick={() => (faultIdx = i)}
          >
            {f.name}
          </button>
        {/each}
      </div>
      <label class="atten-sl">
        <span>CRUSTAL ATTENUATION {damping.toFixed(2)}×</span>
        <input type="range" min="0.5" max="1.8" step="0.05" bind:value={damping} />
      </label>
    </div>
  </header>

  <section class="wave-stage" aria-label="Seismic wavefront shader">
    <div class="stage" bind:this={hostEl}></div>
  </section>

  <section class="metrics" aria-label="Seismic readings">
    <div class="m-card"><span>P-WAVE Vp</span><strong>{fault.vp.toFixed(1)} km/s</strong></div>
    <div class="m-card"><span>S-WAVE Vs</span><strong>{fault.vs.toFixed(1)} km/s</strong></div>
    <div class="m-card"><span>PEAK ACCEL</span><strong>{pgaG.toFixed(2)} g</strong></div>
  </section>
</main>

<style>
  :global(:root) {
    --tr-bg: oklch(0.935 0.018 78);
    --tr-surf: oklch(0.895 0.021 76);
    --tr-ink: oklch(0.21 0.015 58);
    --tr-sub: oklch(0.34 0.018 58);
    --tr-brz: oklch(0.46 0.11 45);
    --tr-line: oklch(0.76 0.024 72);
  }
  :global(body) {
    margin: 0;
    background: var(--tr-bg);
    color: var(--tr-ink);
    font-family: 'Rethink Sans Variable', sans-serif;
    font-size: 1rem;
  }
  .apennine-desk {
    min-height: 100svh;
    max-width: 88rem;
    margin: 0 auto;
    padding: 1rem;
    box-sizing: border-box;
    display: grid;
    grid-template-rows: auto minmax(24rem, 1fr) auto;
    gap: 0.9rem;
  }
  .stone-header {
    display: grid;
    grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
    gap: 1rem;
    align-items: end;
    background: var(--tr-surf);
    border: 1px solid var(--tr-line);
    border-radius: 5px;
    padding: 1.05rem 1.2rem;
  }
  .loc, .atten-sl span, .m-card span, .m-card strong {
    font-family: 'JetBrains Mono Variable', monospace;
  }
  .loc {
    margin: 0 0 0.3rem;
    font-size: 0.72rem;
    color: var(--tr-brz);
  }
  h1 {
    margin: 0 0 0.35rem;
    font-family: 'Fraunces Variable', Georgia, serif;
    font-weight: 600;
    font-size: clamp(2.65rem, 4.1vw, 3.5rem);
    line-height: 1.02;
  }
  .lead {
    margin: 0;
    font-size: 0.95rem;
    line-height: 1.46;
    color: var(--tr-sub);
  }
  .fault-ctl {
    display: grid;
    gap: 0.55rem;
  }
  .fault-tabs {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.35rem;
  }
  .fault-btn {
    padding: 0.54rem 0.55rem;
    border: 1px solid var(--tr-line);
    border-radius: 4px;
    background: var(--tr-bg);
    color: var(--tr-ink);
    font: 600 0.8rem/1.15 inherit;
    cursor: pointer;
  }
  .fault-btn.on {
    background: var(--tr-brz);
    border-color: var(--tr-brz);
    color: oklch(0.97 0.01 78);
  }
  .atten-sl {
    display: grid;
    gap: 0.22rem;
    font-size: 0.72rem;
    color: var(--tr-sub);
  }
  .atten-sl input {
    width: 100%;
    accent-color: var(--tr-brz);
  }
  .wave-stage {
    border: 1px solid var(--tr-line);
    border-radius: 5px;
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
  .metrics {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.75rem;
  }
  .m-card {
    background: var(--tr-surf);
    border: 1px solid var(--tr-line);
    border-radius: 5px;
    padding: 0.75rem 1rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .m-card span { font-size: 0.72rem; color: var(--tr-sub); }
  .m-card strong { font-size: 0.96rem; color: var(--tr-ink); font-variant-numeric: tabular-nums; }
  button:focus-visible, input:focus-visible {
    outline: 2px solid var(--tr-brz);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    .apennine-desk, h1, .lead {
      opacity: 1;
      transition: none;
    }
  }
  @media (max-width: 860px) {
    .stone-header, .fault-tabs, .metrics {
      grid-template-columns: 1fr;
    }
  }
</style>"""
    return make_row(system_prompt, "v9_scale_t3_ogl_12_laquila_seismic_wavefronts", "W03_milanese_travertine", prompt, think, code)


# =============================================================================
# 13. Atacama Millimeter Interferometry Center (Paranal) — Gravitational Lensing Einstein Ring
#     World: W29_spatial_dark_glass (Dark, max_radius 1.25rem, blur ok)
#     Fonts: Bricolage Grotesque Variable / Plus Jakarta Sans Variable / JetBrains Mono Variable
# =============================================================================
def build_13_atacama_einstein_lensing(system_prompt: str) -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 spatial dark-glass gravitational lensing and Einstein-ring accretion shader for Atacama "
        "Millimeter Interferometry Center (Paranal) in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use "
        "spatial dark-glass and cerulean OKLCH tokens, Bricolage Grotesque Variable display, Plus Jakarta "
        "Sans Variable body, and JetBrains Mono Variable arcsecond telemetry. Float dark-glass HUD panels "
        "over the full-viewport lensing canvas with mass-lens presets, Schwarzschild-radius slider, pointer "
        "lens displacement, and clean WebGL2 teardown."
    )
    think = (
        "Atacama Millimeter Interferometry Center uses W29 spatial dark glass (oklch(0.12 0.012 245) ground, "
        "oklch(0.18 0.015 245 / 0.86) HUD with subtle backdrop-filter allowed by W29, oklch(0.96 0.006 240) "
        "ink, cerulean accent oklch(0.78 0.13 205)). The GLSL fragment shader applies gravitational light "
        "deflection theta = R_E^2 / r around the pointer singularity, bending a rotating relativistic accretion "
        "grid and background quasar field into a luminous Einstein ring. Full OGL gl.canvas teardown."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const LENSES = [
    { id: 'sgr', name: 'Sgr A* Core', re: 0.34, spin: 0.9, arcsec: 1.42 },
    { id: 'm87', name: 'M87* Jet Ring', re: 0.44, spin: 1.35, arcsec: 2.18 },
    { id: 'cl0', name: 'Abell Cluster Arc', re: 0.52, spin: 0.65, arcsec: 4.85 }
  ] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let lensIdx = $state(1);
  let massGain = $state(1.0);
  let shearArc = $state(2.18);
  const lens = $derived(LENSES[lensIdx]);

  const grav = {
    re: 0.44,
    spin: 1.35,
    px: 0.5,
    py: 0.5,
    draw: null as (() => void) | null
  };

  $effect(() => {
    const l = LENSES[lensIdx];
    grav.re = l.re * massGain;
    grav.spin = l.spin;
    grav.draw?.();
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
      uniform float uRe;
      uniform float uSpin;
      uniform vec2 uRes;
      uniform vec2 uPtr;
      varying vec2 vUv;

      void main() {
        vec2 asp = vec2(uRes.x / max(uRes.y, 1.0), 1.0);
        vec2 p = (vUv - 0.5) * asp * 2.0;
        vec2 c = (uPtr - 0.5) * asp * 1.4;
        vec2 d = p - c;
        float r = max(length(d), 0.001);
        float deflect = (uRe * uRe) / (r + 0.08);
        vec2 beta = d - normalize(d) * deflect;
        float ang = atan(beta.y, beta.x) + uTime * 0.42 * uSpin + 1.4 / (r + 0.35);
        float spiral = 0.5 + 0.5 * sin(ang * 5.0 - length(beta) * 9.0 + uTime * 1.1);
        float grid = exp(-abs(fract(beta.x * 4.5) - 0.5) * 18.0) + exp(-abs(fract(beta.y * 4.5) - 0.5) * 18.0);
        float einstein = exp(-abs(r - uRe) * 24.0);
        float shadow = smoothstep(uRe * 0.52, uRe * 0.66, r);
        vec3 deep = vec3(0.025, 0.038, 0.068);
        vec3 disk = mix(vec3(0.14, 0.48, 0.78), vec3(0.86, 0.96, 1.0), spiral);
        vec3 col = deep + disk * (0.28 * grid + 0.48 * spiral * exp(-r * 1.15)) + vec3(0.62, 0.88, 1.0) * einstein * 1.15;
        gl_FragColor = vec4(col * shadow, 1.0);
      }
    `;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: {
        uTime: { value: 0 },
        uRe: { value: grav.re },
        uSpin: { value: grav.spin },
        uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] },
        uPtr: { value: [grav.px, grav.py] }
      }
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    const t0 = performance.now();

    const frame = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 2.0 : (now - t0) * 0.001;
      program.uniforms.uRe.value = grav.re;
      program.uniforms.uSpin.value = grav.spin;
      program.uniforms.uPtr.value = [grav.px, grav.py];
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
      grav.px = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      grav.py = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top) / rect.height));
      shearArc = Number((LENSES[lensIdx].arcsec * massGain * (0.85 + 0.3 * grav.px)).toFixed(2));
      if (reduced) frame(t0);
    };

    grav.draw = reduced ? () => frame(t0) : null;
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(host);
    window.addEventListener('pointermove', move, { passive: true });
    frame(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener('pointermove', move);
      grav.draw = null;
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });
</script>

<main class="paranal-space">
  <div class="stage" bind:this={hostEl}></div>

  <header class="glass-card top-card">
    <p class="obs">ATACAMA INTERFEROMETRY CENTER · PARANAL</p>
    <h1>Einstein Ring Lensing</h1>
    <p class="copy">Relativistic spacetime deflection of background millimeter grids around {lens.name}. Einstein radius: {shearArc}".</p>
  </header>

  <section class="glass-card bot-card" aria-label="Gravitational lens controls">
    <div class="lens-tabs" role="radiogroup" aria-label="Mass lens preset">
      {#each LENSES as l, i (l.id)}
        <button
          type="button"
          role="radio"
          aria-checked={lensIdx === i}
          class={['lens-btn', lensIdx === i && 'on']}
          onclick={() => (lensIdx = i)}
        >
          {l.name}
        </button>
      {/each}
    </div>
    <label class="mass-sl">
      <span>EINSTEIN RADIUS SCALE {massGain.toFixed(2)}×</span>
      <input type="range" min="0.65" max="1.45" step="0.05" bind:value={massGain} />
    </label>
  </section>
</main>

<style>
  :global(:root) {
    --sp-bg: oklch(0.12 0.012 245);
    --sp-glass: oklch(0.17 0.015 245 / 0.86);
    --sp-ink: oklch(0.96 0.006 240);
    --sp-sub: oklch(0.86 0.012 238);
    --sp-cer: oklch(0.78 0.13 205);
    --sp-line: oklch(0.35 0.024 240);
  }
  :global(body) {
    margin: 0;
    background: var(--sp-bg);
    color: var(--sp-ink);
    font-family: 'Plus Jakarta Sans Variable', sans-serif;
    font-size: 1rem;
  }
  .paranal-space {
    position: relative;
    min-height: 100svh;
    padding: 1.1rem;
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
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
  .glass-card {
    position: relative;
    z-index: 1;
    background: var(--sp-glass);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid var(--sp-line);
    border-radius: 14px;
    padding: 1.1rem 1.25rem;
    max-width: 35rem;
  }
  .bot-card {
    align-self: flex-end;
    width: min(100%, 35rem);
    box-sizing: border-box;
    display: grid;
    gap: 0.7rem;
  }
  .obs, .mass-sl span {
    font-family: 'JetBrains Mono Variable', monospace;
  }
  .obs {
    margin: 0 0 0.3rem;
    font-size: 0.72rem;
    color: var(--sp-cer);
  }
  h1 {
    margin: 0 0 0.35rem;
    font-family: 'Bricolage Grotesque Variable', sans-serif;
    font-weight: 700;
    font-size: clamp(2.65rem, 4.1vw, 3.45rem);
    line-height: 1.02;
  }
  .copy {
    margin: 0;
    font-size: 0.95rem;
    line-height: 1.46;
    color: var(--sp-sub);
  }
  .lens-tabs {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.4rem;
  }
  .lens-btn {
    padding: 0.56rem 0.5rem;
    border: 1px solid var(--sp-line);
    border-radius: 10px;
    background: var(--sp-bg);
    color: var(--sp-ink);
    font: 600 0.8rem/1.2 inherit;
    cursor: pointer;
  }
  .lens-btn.on {
    background: var(--sp-cer);
    border-color: var(--sp-cer);
    color: oklch(0.12 0.015 245);
  }
  .mass-sl {
    display: grid;
    gap: 0.25rem;
    font-size: 0.74rem;
    color: var(--sp-sub);
  }
  .mass-sl input {
    width: 100%;
    accent-color: var(--sp-cer);
  }
  button:focus-visible, input:focus-visible {
    outline: 2px solid var(--sp-cer);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    .paranal-space, h1, .copy {
      opacity: 1;
      transition: none;
    }
  }
  @media (max-width: 720px) {
    .lens-tabs {
      grid-template-columns: 1fr;
    }
  }
</style>"""
    return make_row(system_prompt, "v9_scale_t3_ogl_13_atacama_einstein_lensing", "W29_spatial_dark_glass", prompt, think, code)


# =============================================================================
# 14. Stuttgart Typographic Optics Archive — Moire Interference Lattice & Rotated Gratings
#     World: W02_zurich_1968_grid (Light, max_radius 0.0rem, no blur)
#     Fonts: Space Grotesk Variable / Plus Jakarta Sans Variable / JetBrains Mono Variable
# =============================================================================
def build_14_stuttgart_moire_gratings(system_prompt: str) -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 daylight Swiss-grid Moire optical grating interference bench for Stuttgart Typographic "
        "Optics Archive in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use crisp stark-paper, carbon-black, "
        "and Swiss-vermilion OKLCH tokens with strict 0px sharp corners and zero blur, Space Grotesk Variable "
        "display, Plus Jakarta Sans Variable copy, and JetBrains Mono Variable angles. Provide grating-pitch "
        "presets, phase-angle slider, pointer grating rotation, and clean WebGL2 teardown."
    )
    think = (
        "Stuttgart Typographic Optics Archive uses W02 daylight Swiss exhibition styling: bright paper ground "
        "oklch(0.985 0.002 95), ink oklch(0.14 0.005 0) (APCA > 100), vermilion accent oklch(0.56 0.23 27), "
        "strict 0px corners, zero blur. The GLSL shader multiplies three rotated optical line-and-ring gratings "
        "whose relative rotation and shear follow time and the pointer vector, producing kinetic Moire beat "
        "envelopes with crisp Swiss vermilion beat highlights. Mounted cleanly on hostEl via gl.canvas."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const GRATINGS = [
    { id: 'lin', label: 'Linear 42 lpi', pitch: 26.0, mode: 0.0, lpi: 42 },
    { id: 'rad', label: 'Radial 64 lpi', pitch: 34.0, mode: 1.0, lpi: 64 },
    { id: 'hex', label: 'Tri-Axis 80 lpi', pitch: 40.0, mode: 2.0, lpi: 80 }
  ] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let gratIdx = $state(0);
  let twist = $state(0.18);
  let angleDeg = $state(10.3);
  const grating = $derived(GRATINGS[gratIdx]);

  const opt = {
    pitch: 26.0,
    mode: 0.0,
    twist: 0.18,
    px: 0.5,
    py: 0.5,
    draw: null as (() => void) | null
  };

  $effect(() => {
    const g = GRATINGS[gratIdx];
    opt.pitch = g.pitch;
    opt.mode = g.mode;
    opt.twist = twist;
    opt.draw?.();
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
      uniform float uPitch;
      uniform float uMode;
      uniform float uTwist;
      uniform vec2 uRes;
      uniform vec2 uPtr;
      varying vec2 vUv;

      mat2 rot2(float a) {
        float c = cos(a), s = sin(a);
        return mat2(c, -s, s, c);
      }
      void main() {
        vec2 asp = vec2(uRes.x / max(uRes.y, 1.0), 1.0);
        vec2 p = (vUv - 0.5) * asp * 2.0;
        vec2 m = (uPtr - 0.5) * asp * 1.4;
        float a = uTwist + 0.14 * sin(uTime * 0.45) + (uPtr.x - 0.5) * 0.42;
        vec2 q = rot2(a) * (p - m * 0.25);
        float g1 = 0.5 + 0.5 * cos(p.x * uPitch + uTime * 0.6);
        float g2 = 0.5 + 0.5 * cos(q.x * uPitch * 1.04 - uTime * 0.45);
        if (uMode > 0.5 && uMode < 1.5) {
          g1 = 0.5 + 0.5 * cos(length(p + vec2(0.28, 0.0)) * uPitch - uTime * 1.2);
          g2 = 0.5 + 0.5 * cos(length(p - m * 0.6) * uPitch * 1.06 + uTime * 0.8);
        } else if (uMode >= 1.5) {
          vec2 r3 = rot2(-a * 1.3 + 1.047) * p;
          g1 = 0.5 + 0.5 * cos(p.y * uPitch + uTime * 0.7);
          g2 = (0.5 + 0.5 * cos(q.x * uPitch)) * (0.5 + 0.5 * cos(r3.x * uPitch - uTime * 0.6));
        }
        float beat = smoothstep(0.15, 0.82, g1 * g2);
        float accent = smoothstep(0.72, 0.96, g1 * g2);
        vec3 paper = vec3(0.975, 0.974, 0.968);
        vec3 ink = vec3(0.09, 0.09, 0.095);
        vec3 red = vec3(0.86, 0.19, 0.12);
        vec3 col = mix(ink, paper, beat);
        col = mix(col, red, accent * 0.55);
        gl_FragColor = vec4(col, 1.0);
      }
    `;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: {
        uTime: { value: 0 },
        uPitch: { value: opt.pitch },
        uMode: { value: opt.mode },
        uTwist: { value: opt.twist },
        uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] },
        uPtr: { value: [opt.px, opt.py] }
      }
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    const t0 = performance.now();

    const frame = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 1.1 : (now - t0) * 0.001;
      program.uniforms.uPitch.value = opt.pitch;
      program.uniforms.uMode.value = opt.mode;
      program.uniforms.uTwist.value = opt.twist;
      program.uniforms.uPtr.value = [opt.px, opt.py];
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
      opt.px = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      opt.py = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top) / rect.height));
      angleDeg = Number(((twist + (opt.px - 0.5) * 0.42) * 57.2958).toFixed(1));
      if (reduced) frame(t0);
    };

    opt.draw = reduced ? () => frame(t0) : null;
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(host);
    window.addEventListener('pointermove', move, { passive: true });
    frame(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener('pointermove', move);
      opt.draw = null;
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });
</script>

<main class="swiss-sheet">
  <header class="grid-head">
    <div class="col-a">
      <span class="cat">STUTTGART TYPOGRAPHIC OPTICS ARCHIVE · 1968</span>
      <h1>Moire Lattice Study</h1>
    </div>
    <div class="col-b">
      <p class="summary">Rotated optical interference gratings producing kinetic beat envelopes. Active screen: {grating.label} · {angleDeg}°.</p>
      <div class="g-row" role="radiogroup" aria-label="Optical grating type">
        {#each GRATINGS as g, i (g.id)}
          <button
            type="button"
            role="radio"
            aria-checked={gratIdx === i}
            class={['g-btn', gratIdx === i && 'on']}
            onclick={() => (gratIdx = i)}
          >
            {g.label}
          </button>
        {/each}
      </div>
      <label class="tw-sl">
        <span>ROTATION OFFSET {(twist * 57.2958).toFixed(1)}°</span>
        <input type="range" min="0.04" max="0.55" step="0.02" bind:value={twist} />
      </label>
    </div>
  </header>

  <section class="plate" aria-label="Moire interference grating stage">
    <div class="stage" bind:this={hostEl}></div>
  </section>
</main>

<style>
  :global(:root) {
    --sw-bg: oklch(0.985 0.002 95);
    --sw-surf: oklch(0.955 0.003 95);
    --sw-ink: oklch(0.14 0.005 0);
    --sw-sub: oklch(0.22 0.005 0);
    --sw-red: oklch(0.56 0.23 27);
    --sw-rule: oklch(0.76 0.006 95);
  }
  :global(body) {
    margin: 0;
    background: var(--sw-bg);
    color: var(--sw-ink);
    font-family: 'Plus Jakarta Sans Variable', sans-serif;
    font-size: 1rem;
  }
  .swiss-sheet {
    min-height: 100svh;
    max-width: 90rem;
    margin: 0 auto;
    padding: 1rem;
    box-sizing: border-box;
    display: grid;
    grid-template-rows: auto minmax(25rem, 1fr);
    gap: 0.9rem;
  }
  .grid-head {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1.1fr);
    gap: 1.2rem;
    background: var(--sw-surf);
    border: 1px solid var(--sw-ink);
    border-radius: 0;
    padding: 1.1rem 1.25rem;
  }
  .cat, .tw-sl span {
    font-family: 'JetBrains Mono Variable', monospace;
  }
  .cat {
    display: block;
    margin: 0 0 0.35rem;
    font-size: 0.72rem;
    color: var(--sw-red);
  }
  h1 {
    margin: 0;
    font-family: 'Space Grotesk Variable', sans-serif;
    font-weight: 700;
    font-size: clamp(2.7rem, 4.2vw, 3.6rem);
    line-height: 0.98;
    letter-spacing: -0.02em;
  }
  .col-b {
    display: grid;
    gap: 0.65rem;
    align-content: end;
  }
  .summary {
    margin: 0;
    font-size: 0.95rem;
    line-height: 1.45;
    color: var(--sw-sub);
  }
  .g-row {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.35rem;
  }
  .g-btn {
    padding: 0.55rem 0.55rem;
    border: 1px solid var(--sw-ink);
    border-radius: 0;
    background: var(--sw-bg);
    color: var(--sw-ink);
    font: 600 0.8rem/1.15 inherit;
    cursor: pointer;
  }
  .g-btn.on {
    background: var(--sw-red);
    border-color: var(--sw-red);
    color: var(--sw-bg);
  }
  .tw-sl {
    display: grid;
    gap: 0.22rem;
    font-size: 0.72rem;
    color: var(--sw-sub);
  }
  .tw-sl input {
    width: 100%;
    accent-color: var(--sw-red);
  }
  .plate {
    border: 1px solid var(--sw-ink);
    border-radius: 0;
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
    outline: 2px solid var(--sw-red);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    .swiss-sheet, h1, .summary {
      opacity: 1;
      transition: none;
    }
  }
  @media (max-width: 860px) {
    .grid-head, .g-row {
      grid-template-columns: 1fr;
    }
  }
</style>"""
    return make_row(system_prompt, "v9_scale_t3_ogl_14_stuttgart_moire_gratings", "W02_zurich_1968_grid", prompt, think, code)


# =============================================================================
# 15. Besancon Thermal Chronometry Atelier — Hexagonal Cellular Honeycomb Convection
#     World: W23_espresso_velvet_horology (Dark, max_radius 0.25rem, no blur)
#     Fonts: Cormorant Garamond / Plus Jakarta Sans Variable / JetBrains Mono Variable
# =============================================================================
def build_15_besancon_hex_convection(system_prompt: str) -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 espresso-and-brass hexagonal Benard-Marangoni cellular convection chamber for Besancon "
        "Thermal Chronometry Atelier in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use deep espresso "
        "velvet and brushed-brass OKLCH tokens (<=4px corners, zero blur), Cormorant Garamond display, "
        "Plus Jakarta Sans Variable copy, and JetBrains Mono Variable thermal metrics. Provide fluid-bath "
        "presets, Marangoni-number slider, pointer thermal needle, and clean WebGL2 teardown."
    )
    think = (
        "Besancon Thermal Chronometry Atelier uses W23 espresso-and-brass OKLCH (oklch(0.145 0.018 52) ground, "
        "oklch(0.945 0.016 78) cream ink, brass accent oklch(0.76 0.12 78), <=4px corners, zero blur) with "
        "Cormorant Garamond display. The GLSL shader computes exact hexagonal tiling coordinates, cell-edge "
        "distance fields, and internal convective upwelling eddies driven by time and pointer heat-needle "
        "proximity, rendered in lacquered espresso and warm gold-brass. Clean OGL gl.canvas mount and teardown."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const BATHS = [
    { id: 'sil', name: 'Silicone 50 cSt', scale: 5.2, pulse: 0.72, ma: 1420 },
    { id: 'par', name: 'Paraffin Wax', scale: 7.4, pulse: 0.98, ma: 2860 },
    { id: 'gal', name: 'Gallium Alloy', scale: 9.6, pulse: 1.35, ma: 4920 }
  ] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let bathIdx = $state(0);
  let heat = $state(1.0);
  let deltaK = $state(4.8);
  const bath = $derived(BATHS[bathIdx]);

  const cell = {
    scale: 5.2,
    pulse: 0.72,
    px: 0.5,
    py: 0.5,
    draw: null as (() => void) | null
  };

  $effect(() => {
    const b = BATHS[bathIdx];
    cell.scale = b.scale;
    cell.pulse = b.pulse * heat;
    cell.draw?.();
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
      uniform float uPulse;
      uniform vec2 uRes;
      uniform vec2 uPtr;
      varying vec2 vUv;

      float hexDist(vec2 p) {
        p = abs(p);
        return max(dot(p, normalize(vec2(1.0, 1.73205))), p.x);
      }
      vec4 hexCoords(vec2 uv) {
        vec2 r = vec2(1.0, 1.73205);
        vec2 h = r * 0.5;
        vec2 a = mod(uv, r) - h;
        vec2 b = mod(uv - h, r) - h;
        vec2 gv = dot(a, a) < dot(b, b) ? a : b;
        vec2 id = uv - gv;
        return vec4(gv.x, gv.y, id.x, id.y);
      }
      void main() {
        vec2 asp = vec2(uRes.x / max(uRes.y, 1.0), 1.0);
        vec2 p = (vUv - 0.5) * asp;
        vec2 m = (uPtr - 0.5) * asp;
        vec2 uv = p * uScale + vec2(0.08 * sin(uTime * 0.4), 0.08 * cos(uTime * 0.35));
        vec4 hc = hexCoords(uv);
        float hd = hexDist(hc.xy);
        float cellPhase = sin(hc.z * 1.9 + hc.w * 2.3 + uTime * uPulse);
        float eddy = 0.5 + 0.5 * sin(length(hc.xy) * 14.0 - uTime * (1.4 * uPulse) + cellPhase * 3.0);
        float wall = smoothstep(0.42, 0.495, hd);
        float needle = exp(-length(p - m) * 4.5);
        vec3 espresso = vec3(0.08, 0.055, 0.042);
        vec3 bronze = vec3(0.56, 0.38, 0.18);
        vec3 brass = vec3(0.92, 0.78, 0.46);
        vec3 col = mix(espresso, bronze, (0.35 + 0.65 * eddy) * (1.0 - wall));
        col = mix(col, brass, clamp(wall * 0.78 + needle * 0.55, 0.0, 1.0));
        gl_FragColor = vec4(col, 1.0);
      }
    `;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: {
        uTime: { value: 0 },
        uScale: { value: cell.scale },
        uPulse: { value: cell.pulse },
        uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] },
        uPtr: { value: [cell.px, cell.py] }
      }
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    const t0 = performance.now();

    const frame = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 1.7 : (now - t0) * 0.001;
      program.uniforms.uScale.value = cell.scale;
      program.uniforms.uPulse.value = cell.pulse;
      program.uniforms.uPtr.value = [cell.px, cell.py];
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
      cell.px = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      cell.py = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top) / rect.height));
      deltaK = Number((3.2 + 4.4 * heat * (0.6 + 0.4 * cell.py)).toFixed(1));
      if (reduced) frame(t0);
    };

    cell.draw = reduced ? () => frame(t0) : null;
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(host);
    window.addEventListener('pointermove', move, { passive: true });
    frame(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener('pointermove', move);
      cell.draw = null;
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });
</script>

<main class="atelier-frame">
  <header class="horology-head">
    <div>
      <span class="stamp">BESANCON THERMAL CHRONOMETRY ATELIER · CALIBRE 15</span>
      <h1>Marangoni Honeycomb Cells</h1>
      <p class="sub">Hexagonal Benard-Marangoni convective upwelling cells in temperature-stabilized baths. Bath: {bath.name} (ΔT {deltaK} K).</p>
    </div>
    <div class="bath-ctl">
      <div class="bath-row" role="radiogroup" aria-label="Fluid bath medium">
        {#each BATHS as b, i (b.id)}
          <button
            type="button"
            role="radio"
            aria-checked={bathIdx === i}
            class={['bath-btn', bathIdx === i && 'on']}
            onclick={() => (bathIdx = i)}
          >
            {b.name}
          </button>
        {/each}
      </div>
      <label class="heat-sl">
        <span>MARANGONI NUMBER {Math.round(bath.ma * heat)}</span>
        <input type="range" min="0.5" max="1.8" step="0.05" bind:value={heat} />
      </label>
    </div>
  </header>

  <section class="chamber" aria-label="Hexagonal cellular convection shader">
    <div class="stage" bind:this={hostEl}></div>
  </section>
</main>

<style>
  :global(:root) {
    --es-bg: oklch(0.145 0.018 52);
    --es-card: oklch(0.195 0.022 52);
    --es-ink: oklch(0.945 0.016 78);
    --es-sub: oklch(0.90 0.016 76);
    --es-br: oklch(0.76 0.12 78);
    --es-line: oklch(0.32 0.026 56);
  }
  :global(body) {
    margin: 0;
    background: var(--es-bg);
    color: var(--es-ink);
    font-family: 'Plus Jakarta Sans Variable', sans-serif;
    font-size: 1rem;
  }
  .atelier-frame {
    min-height: 100svh;
    max-width: 88rem;
    margin: 0 auto;
    padding: 1rem;
    box-sizing: border-box;
    display: grid;
    grid-template-rows: auto minmax(25rem, 1fr);
    gap: 0.9rem;
  }
  .horology-head {
    display: grid;
    grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
    gap: 1rem;
    align-items: end;
    background: var(--es-card);
    border: 1px solid var(--es-line);
    border-bottom: 2px solid var(--es-br);
    border-radius: 3px;
    padding: 1.05rem 1.25rem;
  }
  .stamp, .heat-sl span {
    font-family: 'JetBrains Mono Variable', monospace;
  }
  .stamp {
    display: block;
    margin: 0 0 0.28rem;
    font-size: 0.72rem;
    color: var(--es-br);
  }
  h1 {
    margin: 0 0 0.3rem;
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-weight: 600;
    font-size: clamp(2.85rem, 4.4vw, 3.8rem);
    line-height: 0.98;
  }
  .sub {
    margin: 0;
    font-size: 0.95rem;
    line-height: 1.46;
    color: var(--es-sub);
  }
  .bath-ctl {
    display: grid;
    gap: 0.55rem;
  }
  .bath-row {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.35rem;
  }
  .bath-btn {
    padding: 0.55rem 0.55rem;
    border: 1px solid var(--es-line);
    border-radius: 3px;
    background: var(--es-bg);
    color: var(--es-ink);
    font: 600 0.8rem/1.15 inherit;
    cursor: pointer;
  }
  .bath-btn.on {
    background: var(--es-br);
    border-color: var(--es-br);
    color: oklch(0.14 0.018 52);
  }
  .heat-sl {
    display: grid;
    gap: 0.22rem;
    font-size: 0.72rem;
    color: var(--es-sub);
  }
  .heat-sl input {
    width: 100%;
    accent-color: var(--es-br);
  }
  .chamber {
    border: 1px solid var(--es-line);
    border-radius: 3px;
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
    outline: 2px solid var(--es-br);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    .atelier-frame, h1, .sub {
      opacity: 1;
      transition: none;
    }
  }
  @media (max-width: 860px) {
    .horology-head, .bath-row {
      grid-template-columns: 1fr;
    }
  }
</style>"""
    return make_row(system_prompt, "v9_scale_t3_ogl_15_besancon_hex_convection", "W23_espresso_velvet_horology", prompt, think, code)


# =============================================================================
# 16. Seville Solar-Thermal Tower Lab — Rayleigh-Benard Thermal Plume Stratification
#     World: W10_warm_terracotta_press (Light, max_radius 0.5rem, no blur)
#     Fonts: Fraunces Variable / Plus Jakarta Sans Variable / JetBrains Mono Variable
# =============================================================================
def build_16_seville_thermal_plumes(system_prompt: str) -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 daylight Mediterranean-terracotta Rayleigh-Benard thermal plume stratification monitor "
        "for Seville Solar-Thermal Tower Lab in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use warm "
        "parchment, deep umber ink, and terracotta OKLCH tokens (<=8px corners, zero blur), Fraunces Variable "
        "display, Plus Jakarta Sans Variable copy, and JetBrains Mono Variable flux readouts. Place a warm "
        "editorial sidebar on the left and a rising buoyant plume shader on the right with heliostat presets, "
        "buoyancy-flux slider, pointer thermal updraft, and clean WebGL2 teardown."
    )
    think = (
        "Seville Solar-Thermal Tower Lab uses W10 daylight terracotta OKLCH (oklch(0.95 0.022 68) ground, "
        "oklch(0.22 0.03 35) ink for APCA > 80, terracotta accent oklch(0.54 0.17 36), <=8px corners, zero blur). "
        "The GLSL shader models rising buoyant Rayleigh-Benard mushroom plumes with vertical advection, lateral "
        "roll vortices, and pointer updraft heating in ochre, terracotta, and warm sand bands. Clean gl.canvas mount."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const ARRAYS = [
    { id: 'ps10', name: 'Heliostat Ring A', mw: 11.4, buoy: 0.9, plumes: 4.0 },
    { id: 'ps20', name: 'Central Receiver B', mw: 22.8, buoy: 1.35, plumes: 6.0 },
    { id: 'gem', name: 'Molten Salt Core', mw: 34.2, buoy: 1.75, plumes: 8.0 }
  ] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let arrIdx = $state(1);
  let flux = $state(1.0);
  let peakC = $state(565);
  const arr = $derived(ARRAYS[arrIdx]);

  const th = {
    buoy: 1.35,
    plumes: 6.0,
    px: 0.5,
    py: 0.4,
    draw: null as (() => void) | null
  };

  $effect(() => {
    const a = ARRAYS[arrIdx];
    th.buoy = a.buoy * flux;
    th.plumes = a.plumes;
    th.draw?.();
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
      uniform float uBuoy;
      uniform float uPlumes;
      uniform vec2 uRes;
      uniform vec2 uPtr;
      varying vec2 vUv;

      void main() {
        vec2 uv = vUv;
        float asp = uRes.x / max(uRes.y, 1.0);
        vec2 p = vec2((uv.x - 0.5) * asp, uv.y);
        vec2 m = vec2((uPtr.x - 0.5) * asp, uPtr.y);
        float t = uTime * 0.55 * uBuoy;
        float xWarp = p.x + 0.14 * sin(p.y * 6.5 - t * 1.4) + 0.06 * cos(p.y * 13.0 - t * 2.1);
        float rolls = sin(xWarp * uPlumes * 3.14159) * sin(p.y * 4.5 - t);
        float mushroom = cos((xWarp + 0.18 * rolls) * uPlumes * 2.2) * (1.0 - uv.y * 0.55);
        float updraft = exp(-length(p - m) * 3.4) * 0.52;
        float temp = clamp(0.52 - uv.y * 0.42 + 0.28 * mushroom + 0.22 * rolls + updraft, 0.0, 1.0);
        float strata = 1.0 - smoothstep(0.025, 0.085, abs(fract(temp * 9.0) - 0.5));
        vec3 sand = vec3(0.95, 0.91, 0.83);
        vec3 ochre = vec3(0.84, 0.52, 0.25);
        vec3 terra = vec3(0.68, 0.24, 0.14);
        vec3 umber = vec3(0.24, 0.13, 0.09);
        vec3 col = mix(sand, ochre, smoothstep(0.18, 0.56, temp));
        col = mix(col, terra, smoothstep(0.52, 0.86, temp));
        col = mix(col, umber, strata * 0.34);
        gl_FragColor = vec4(col, 1.0);
      }
    `;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: {
        uTime: { value: 0 },
        uBuoy: { value: th.buoy },
        uPlumes: { value: th.plumes },
        uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] },
        uPtr: { value: [th.px, th.py] }
      }
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    const t0 = performance.now();

    const frame = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 1.9 : (now - t0) * 0.001;
      program.uniforms.uBuoy.value = th.buoy;
      program.uniforms.uPlumes.value = th.plumes;
      program.uniforms.uPtr.value = [th.px, th.py];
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
      th.px = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      th.py = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top) / rect.height));
      peakC = Math.round(420 + 210 * flux * (1 - th.py * 0.45));
      if (reduced) frame(t0);
    };

    th.draw = reduced ? () => frame(t0) : null;
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(host);
    window.addEventListener('pointermove', move, { passive: true });
    frame(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener('pointermove', move);
      th.draw = null;
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });
</script>

<main class="seville-grid">
  <aside class="solar-side">
    <div>
      <span class="eyebrow">SEVILLE SOLAR-THERMAL TOWER LAB · ANDALUSIA</span>
      <h1>Thermal Plume Strata</h1>
      <p class="desc">Rayleigh-Benard buoyant convection plumes above the molten-salt solar receiver. Active array: {arr.name}.</p>
    </div>

    <div class="arr-list" role="radiogroup" aria-label="Heliostat receiver array">
      {#each ARRAYS as a, i (a.id)}
        <button
          type="button"
          role="radio"
          aria-checked={arrIdx === i}
          class={['arr-btn', arrIdx === i && 'on']}
          onclick={() => (arrIdx = i)}
        >
          <span>{a.name}</span>
          <span class="mw">{a.mw} MW</span>
        </button>
      {/each}
    </div>

    <label class="flux-sl">
      <span>BUOYANCY FLUX {flux.toFixed(2)}×</span>
      <input type="range" min="0.5" max="1.7" step="0.05" bind:value={flux} />
    </label>

    <div class="gauges">
      <div><span>RECEIVER</span><strong>{peakC} °C</strong></div>
      <div><span>OUTPUT</span><strong>{(arr.mw * flux).toFixed(1)} MW</strong></div>
    </div>
  </aside>

  <section class="plume-stage" aria-label="Thermal plume shader stage">
    <div class="stage" bind:this={hostEl}></div>
  </section>
</main>

<style>
  :global(:root) {
    --sv-bg: oklch(0.95 0.022 68);
    --sv-surf: oklch(0.905 0.028 65);
    --sv-ink: oklch(0.22 0.03 35);
    --sv-sub: oklch(0.24 0.03 36);
    --sv-ter: oklch(0.54 0.17 36);
    --sv-line: oklch(0.77 0.032 60);
  }
  :global(body) {
    margin: 0;
    background: var(--sv-bg);
    color: var(--sv-ink);
    font-family: 'Plus Jakarta Sans Variable', sans-serif;
    font-size: 1rem;
  }
  .seville-grid {
    min-height: 100svh;
    max-width: 88rem;
    margin: 0 auto;
    padding: 1rem;
    box-sizing: border-box;
    display: grid;
    grid-template-columns: minmax(18rem, 23rem) minmax(0, 1fr);
    gap: 1rem;
  }
  .solar-side {
    background: var(--sv-surf);
    border: 1px solid var(--sv-line);
    border-radius: 7px;
    padding: 1.25rem;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 1rem;
  }
  .eyebrow, .mw, .flux-sl span, .gauges {
    font-family: 'JetBrains Mono Variable', monospace;
  }
  .eyebrow {
    display: block;
    margin: 0 0 0.35rem;
    font-size: 0.72rem;
    color: var(--sv-ter);
  }
  h1 {
    margin: 0 0 0.45rem;
    font-family: 'Fraunces Variable', Georgia, serif;
    font-weight: 600;
    font-size: clamp(2.65rem, 4vw, 3.45rem);
    line-height: 1.02;
  }
  .desc {
    margin: 0;
    font-size: 0.95rem;
    line-height: 1.48;
    color: var(--sv-sub);
  }
  .arr-list {
    display: grid;
    gap: 0.45rem;
  }
  .arr-btn {
    display: flex;
    justify-content: space-between;
    padding: 0.62rem 0.75rem;
    border: 1px solid var(--sv-line);
    border-radius: 6px;
    background: var(--sv-bg);
    color: var(--sv-ink);
    font: 600 0.84rem/1.2 inherit;
    cursor: pointer;
  }
  .arr-btn.on {
    background: var(--sv-ter);
    border-color: var(--sv-ter);
    color: oklch(0.98 0.01 68);
  }
  .mw { font-size: 0.74rem; }
  .flux-sl {
    display: grid;
    gap: 0.25rem;
    font-size: 0.74rem;
    color: var(--sv-sub);
  }
  .flux-sl input {
    width: 100%;
    accent-color: var(--sv-ter);
  }
  .gauges {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.6rem;
    padding-top: 0.85rem;
    border-top: 1px solid var(--sv-line);
    font-size: 0.74rem;
    color: var(--sv-sub);
  }
  .gauges div { display: grid; gap: 0.2rem; }
  .gauges strong { font-size: 0.95rem; color: var(--sv-ink); font-variant-numeric: tabular-nums; }
  .plume-stage {
    border: 1px solid var(--sv-line);
    border-radius: 7px;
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
    outline: 2px solid var(--sv-ter);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    .seville-grid, h1, .desc {
      opacity: 1;
      transition: none;
    }
  }
  @media (max-width: 860px) {
    .seville-grid {
      grid-template-columns: 1fr;
    }
  }
</style>"""
    return make_row(system_prompt, "v9_scale_t3_ogl_16_seville_thermal_plumes", "W10_warm_terracotta_press", prompt, think, code)


# =============================================================================
# 17. Utrecht Electroacoustic Patch Lab — Fourier Epicycle Harmonic Phase Field
#     World: W27_acoustic_modular_synth (Dark, max_radius 0.5rem, no blur)
#     Fonts: Archivo Variable / Space Grotesk Variable / JetBrains Mono Variable
# =============================================================================
def build_17_utrecht_fourier_phase(system_prompt: str) -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 modular-synth Fourier epicycle harmonic phase-field oscilloscope for Utrecht "
        "Electroacoustic Patch Lab in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use matte black and "
        "oscilloscope-amber OKLCH tokens (<=8px corners, zero blur), Archivo Variable display, Space Grotesk "
        "Variable copy, and JetBrains Mono Variable patch specs. Place the wide oscilloscope shader stage above "
        "a modular patch console with waveform-series presets, overtone-fold slider, pointer FM detune, and "
        "clean WebGL2 teardown."
    )
    think = (
        "Utrecht Electroacoustic Patch Lab uses W27 Eurorack matte black oklch(0.135 0.005 0), warm ivory ink "
        "oklch(0.94 0.005 90), and amber phosphor accent oklch(0.75 0.19 64) with Archivo Variable display. "
        "The GLSL shader sums 7 complex Fourier epicycle harmonics z = sum(a_k * exp(i*(k*theta + phi_k))) "
        "across screen coordinates, rendering glowing phase-conjugate zero-crossings and CRT graticule ticks. "
        "OGL gl.canvas mounts on hostEl with complete teardown."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const PATCHES = [
    { id: 'odd', name: 'Odd Square Series', step: 2.0, decay: 1.0, hz: 110 },
    { id: 'saw', name: 'Harmonic Saw Fold', step: 1.0, decay: 0.82, hz: 165 },
    { id: 'bel', name: 'Inharmonic Bell', step: 1.41, decay: 0.74, hz: 248 }
  ] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let patchIdx = $state(0);
  let fold = $state(1.0);
  let detuneCents = $state(0);
  const patch = $derived(PATCHES[patchIdx]);

  const osc = {
    step: 2.0,
    decay: 1.0,
    fold: 1.0,
    px: 0.5,
    py: 0.5,
    draw: null as (() => void) | null
  };

  $effect(() => {
    const p = PATCHES[patchIdx];
    osc.step = p.step;
    osc.decay = p.decay;
    osc.fold = fold;
    osc.draw?.();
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
      uniform float uStep;
      uniform float uDecay;
      uniform float uFold;
      uniform vec2 uRes;
      uniform vec2 uPtr;
      varying vec2 vUv;

      void main() {
        vec2 asp = vec2(uRes.x / max(uRes.y, 1.0), 1.0);
        vec2 p = (vUv - 0.5) * asp * 2.4;
        vec2 z = vec2(0.0);
        float detune = (uPtr.x - 0.5) * 0.85;
        float modY = 0.6 + uPtr.y * 0.9;
        for (int i = 0; i < 7; i++) {
          float n = 1.0 + float(i) * uStep;
          float amp = pow(uDecay, float(i)) * uFold;
          float ang = n * (p.x * 1.45 + detune) + uTime * (0.55 + 0.16 * n);
          float angY = n * (p.y * 1.45 * modY) - uTime * (0.42 + 0.12 * n);
          z += amp * vec2(cos(ang) * cos(angY), sin(ang) * sin(angY));
        }
        float mag = length(z);
        float ph = atan(z.y, z.x);
        float trace = exp(-abs(fract(mag * 1.8) - 0.5) * 18.0);
        float phaseLine = exp(-abs(sin(ph * 4.0 - uTime * 1.2)) * 12.0);
        float graticule = (exp(-abs(fract(p.x * 2.0) - 0.5) * 45.0) + exp(-abs(fract(p.y * 2.0) - 0.5) * 45.0)) * 0.14;
        vec3 crt = vec3(0.04, 0.04, 0.042);
        vec3 amber = vec3(0.96, 0.68, 0.22);
        vec3 cream = vec3(1.0, 0.92, 0.72);
        vec3 col = crt + vec3(0.28, 0.26, 0.22) * graticule + amber * (trace * 0.78 + phaseLine * 0.36);
        col += cream * pow(trace * phaseLine, 1.4) * 0.65;
        gl_FragColor = vec4(col, 1.0);
      }
    `;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: {
        uTime: { value: 0 },
        uStep: { value: osc.step },
        uDecay: { value: osc.decay },
        uFold: { value: osc.fold },
        uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] },
        uPtr: { value: [osc.px, osc.py] }
      }
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    const t0 = performance.now();

    const frame = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 1.8 : (now - t0) * 0.001;
      program.uniforms.uStep.value = osc.step;
      program.uniforms.uDecay.value = osc.decay;
      program.uniforms.uFold.value = osc.fold;
      program.uniforms.uPtr.value = [osc.px, osc.py];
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
      osc.px = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      osc.py = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top) / rect.height));
      detuneCents = Math.round((osc.px - 0.5) * 120);
      if (reduced) frame(t0);
    };

    osc.draw = reduced ? () => frame(t0) : null;
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(host);
    window.addEventListener('pointermove', move, { passive: true });
    frame(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener('pointermove', move);
      osc.draw = null;
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });
</script>

<main class="synth-bay">
  <section class="scope" aria-label="Fourier harmonic oscilloscope">
    <div class="stage" bind:this={hostEl}></div>
  </section>

  <section class="console" aria-label="Modular patch console">
    <div class="id-block">
      <span class="unit">UTRECHT ELECTROACOUSTIC PATCH LAB · VCO-07</span>
      <h1>Fourier Phase Field</h1>
      <p class="spec">Seven-partial complex harmonic superposition with pointer FM detune ({detuneCents >= 0 ? '+' : ''}{detuneCents} ct). Patch: {patch.name}.</p>
    </div>

    <div class="patch-ctl">
      <div class="p-tabs" role="radiogroup" aria-label="Harmonic series patch">
        {#each PATCHES as p, i (p.id)}
          <button
            type="button"
            role="radio"
            aria-checked={patchIdx === i}
            class={['p-btn', patchIdx === i && 'on']}
            onclick={() => (patchIdx = i)}
          >
            {p.name}
          </button>
        {/each}
      </div>
      <div class="bottom-line">
        <label class="fold-sl">
          <span>WAVEFOLD DRIVE {fold.toFixed(2)}×</span>
          <input type="range" min="0.5" max="1.9" step="0.05" bind:value={fold} />
        </label>
        <span class="fund">F0 <strong>{patch.hz} Hz</strong></span>
      </div>
    </div>
  </section>
</main>

<style>
  :global(:root) {
    --sy-bg: oklch(0.135 0.005 0);
    --sy-mod: oklch(0.185 0.006 0);
    --sy-ink: oklch(0.94 0.005 90);
    --sy-sub: oklch(0.90 0.006 88);
    --sy-amb: oklch(0.75 0.19 64);
    --sy-line: oklch(0.30 0.008 0);
  }
  :global(body) {
    margin: 0;
    background: var(--sy-bg);
    color: var(--sy-ink);
    font-family: 'Space Grotesk Variable', sans-serif;
    font-size: 1rem;
  }
  .synth-bay {
    min-height: 100svh;
    max-width: 90rem;
    margin: 0 auto;
    padding: 1rem;
    box-sizing: border-box;
    display: grid;
    grid-template-rows: minmax(25rem, 1fr) auto;
    gap: 0.85rem;
  }
  .scope {
    border: 1px solid var(--sy-line);
    border-radius: 7px;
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
  .console {
    display: grid;
    grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr);
    gap: 1rem;
    align-items: end;
    background: var(--sy-mod);
    border: 1px solid var(--sy-line);
    border-radius: 7px;
    padding: 1.05rem 1.2rem;
  }
  .unit, .fold-sl span, .fund {
    font-family: 'JetBrains Mono Variable', monospace;
  }
  .unit {
    display: block;
    margin: 0 0 0.25rem;
    font-size: 0.72rem;
    color: var(--sy-amb);
  }
  h1 {
    margin: 0 0 0.3rem;
    font-family: 'Archivo Variable', sans-serif;
    font-weight: 700;
    font-size: clamp(2.65rem, 4.1vw, 3.45rem);
    line-height: 1.02;
  }
  .spec {
    margin: 0;
    font-size: 0.95rem;
    line-height: 1.45;
    color: var(--sy-sub);
  }
  .patch-ctl {
    display: grid;
    gap: 0.6rem;
  }
  .p-tabs {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.35rem;
  }
  .p-btn {
    padding: 0.55rem 0.5rem;
    border: 1px solid var(--sy-line);
    border-radius: 6px;
    background: var(--sy-bg);
    color: var(--sy-ink);
    font: 600 0.8rem/1.15 inherit;
    cursor: pointer;
  }
  .p-btn.on {
    background: var(--sy-amb);
    border-color: var(--sy-amb);
    color: oklch(0.13 0.005 0);
  }
  .bottom-line {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    gap: 0.8rem;
    align-items: center;
  }
  .fold-sl {
    display: grid;
    gap: 0.22rem;
    font-size: 0.72rem;
    color: var(--sy-sub);
  }
  .fold-sl input {
    width: 100%;
    accent-color: var(--sy-amb);
  }
  .fund {
    font-size: 0.8rem;
    color: var(--sy-sub);
  }
  .fund strong {
    color: var(--sy-ink);
    font-variant-numeric: tabular-nums;
  }
  button:focus-visible, input:focus-visible {
    outline: 2px solid var(--sy-amb);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    .synth-bay, h1, .spec {
      opacity: 1;
      transition: none;
    }
  }
  @media (max-width: 860px) {
    .console, .p-tabs {
      grid-template-columns: 1fr;
    }
  }
</style>"""
    return make_row(system_prompt, "v9_scale_t3_ogl_17_utrecht_fourier_phase", "W27_acoustic_modular_synth", prompt, think, code)


# =============================================================================
# 18. Aarhus Coastal Hydrodynamics Flume — Polar Lissajous & Spiral Vortex Shear
#     World: W11_organic_liquid_glass (Light, max_radius 1.5rem, blur ok)
#     Fonts: Bricolage Grotesque Variable / Plus Jakarta Sans Variable / JetBrains Mono Variable
# =============================================================================
def build_18_aarhus_vortex_flume(system_prompt: str) -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 daylight optical liquid-glass polar Lissajous and spiral tidal-vortex flume for Aarhus "
        "Coastal Hydrodynamics Flume in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use pale Nordic-sky "
        "and cobalt-cyan OKLCH liquid-glass tokens, Bricolage Grotesque Variable display, Plus Jakarta Sans "
        "Variable copy, and JetBrains Mono Variable velocity readings. Float a translucent daylight glass "
        "header and control dock over the full-viewport spiral shear shader with tidal-mode presets, swirl "
        "slider, pointer vortex core, and clean WebGL2 teardown."
    )
    think = (
        "Aarhus Coastal Hydrodynamics Flume uses W11 daylight liquid-glass OKLCH (oklch(0.965 0.012 220) "
        "ground, translucent white-mist surface oklch(0.985 0.006 220 / 0.86) with backdrop-filter allowed by "
        "W11, deep navy ink oklch(0.17 0.02 240) for APCA > 90, azure accent oklch(0.55 0.17 215)). The GLSL "
        "shader computes logarithmic spiral Rankine-vortex shear around the pointer core superposed with polar "
        "Lissajous standing streamlines in sunlit Nordic water tones. Clean OGL gl.canvas mount and teardown."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const TIDES = [
    { id: 'ebb', name: 'Kattegat Ebb', arms: 3.0, swirl: 2.2, ms: 1.4 },
    { id: 'gyr', name: 'Aarhus Gyre', arms: 5.0, swirl: 3.4, ms: 2.1 },
    { id: 'spr', name: 'Spring Bore', arms: 7.0, swirl: 4.5, ms: 3.2 }
  ] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let tideIdx = $state(1);
  let shear = $state(1.0);
  let velMs = $state(2.1);
  const tide = $derived(TIDES[tideIdx]);

  const hyd = {
    arms: 5.0,
    swirl: 3.4,
    px: 0.5,
    py: 0.5,
    draw: null as (() => void) | null
  };

  $effect(() => {
    const t = TIDES[tideIdx];
    hyd.arms = t.arms;
    hyd.swirl = t.swirl * shear;
    hyd.draw?.();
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
      uniform float uArms;
      uniform float uSwirl;
      uniform vec2 uRes;
      uniform vec2 uPtr;
      varying vec2 vUv;

      void main() {
        vec2 asp = vec2(uRes.x / max(uRes.y, 1.0), 1.0);
        vec2 p = (vUv - 0.5) * asp * 2.1;
        vec2 m = (uPtr - 0.5) * asp * 1.4;
        vec2 d = p - m;
        float r = length(d);
        float a = atan(d.y, d.x);
        float logR = log(r + 0.14);
        float spiral = sin(uArms * a + uSwirl * logR - uTime * 1.35);
        float liss = cos(p.x * 4.2 + uTime * 0.6) * sin(p.y * 5.4 - uTime * 0.5);
        float field = 0.5 + 0.34 * spiral + 0.16 * liss;
        float stream = 1.0 - smoothstep(0.03, 0.12, abs(fract(field * 5.0) - 0.5));
        vec3 mist = vec3(0.92, 0.96, 0.99);
        vec3 shallow = vec3(0.56, 0.80, 0.92);
        vec3 deep = vec3(0.11, 0.36, 0.56);
        vec3 col = mix(mist, shallow, smoothstep(0.18, 0.68, field));
        col = mix(col, deep, smoothstep(0.62, 0.96, field) * 0.8 + stream * 0.35);
        col = mix(col, vec3(0.98, 0.99, 1.0), exp(-r * 6.5) * 0.55);
        gl_FragColor = vec4(col, 1.0);
      }
    `;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: {
        uTime: { value: 0 },
        uArms: { value: hyd.arms },
        uSwirl: { value: hyd.swirl },
        uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] },
        uPtr: { value: [hyd.px, hyd.py] }
      }
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    const t0 = performance.now();

    const frame = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 1.6 : (now - t0) * 0.001;
      program.uniforms.uArms.value = hyd.arms;
      program.uniforms.uSwirl.value = hyd.swirl;
      program.uniforms.uPtr.value = [hyd.px, hyd.py];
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
      hyd.px = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      hyd.py = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top) / rect.height));
      velMs = Number((TIDES[tideIdx].ms * shear * (0.82 + 0.36 * hyd.px)).toFixed(2));
      if (reduced) frame(t0);
    };

    hyd.draw = reduced ? () => frame(t0) : null;
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(host);
    window.addEventListener('pointermove', move, { passive: true });
    frame(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener('pointermove', move);
      hyd.draw = null;
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });
</script>

<main class="flume-wrap">
  <div class="stage" bind:this={hostEl}></div>

  <header class="day-glass">
    <p class="station">AARHUS COASTAL HYDRODYNAMICS FLUME · JUTLAND</p>
    <h1>Spiral Vortex Shear</h1>
    <p class="copy">Logarithmic Rankine-vortex circulation coupled with polar Lissajous streamlines. Flow: {tide.name} ({velMs} m/s).</p>
  </header>

  <section class="day-glass dock" aria-label="Flume circulation controls">
    <div class="t-row" role="radiogroup" aria-label="Tidal regime">
      {#each TIDES as t, i (t.id)}
        <button
          type="button"
          role="radio"
          aria-checked={tideIdx === i}
          class={['t-btn', tideIdx === i && 'on']}
          onclick={() => (tideIdx = i)}
        >
          {t.name}
        </button>
      {/each}
    </div>
    <label class="sw-sl">
      <span>VORTEX SHEAR {shear.toFixed(2)}×</span>
      <input type="range" min="0.5" max="1.7" step="0.05" bind:value={shear} />
    </label>
  </section>
</main>

<style>
  :global(:root) {
    --fl-bg: oklch(0.965 0.012 220);
    --fl-glass: oklch(0.985 0.006 220 / 0.88);
    --fl-ink: oklch(0.17 0.02 240);
    --fl-sub: oklch(0.30 0.024 238);
    --fl-acc: oklch(0.48 0.16 220);
    --fl-line: oklch(0.80 0.024 222);
  }
  :global(body) {
    margin: 0;
    background: var(--fl-bg);
    color: var(--fl-ink);
    font-family: 'Plus Jakarta Sans Variable', sans-serif;
    font-size: 1rem;
  }
  .flume-wrap {
    position: relative;
    min-height: 100svh;
    padding: 1.1rem;
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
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
  .day-glass {
    position: relative;
    z-index: 1;
    background: var(--fl-glass);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border: 1px solid var(--fl-line);
    border-radius: 16px;
    padding: 1.1rem 1.3rem;
    max-width: 35rem;
  }
  .dock {
    align-self: flex-end;
    width: min(100%, 35rem);
    box-sizing: border-box;
    display: grid;
    gap: 0.7rem;
  }
  .station, .sw-sl span {
    font-family: 'JetBrains Mono Variable', monospace;
  }
  .station {
    margin: 0 0 0.3rem;
    font-size: 0.72rem;
    color: var(--fl-acc);
  }
  h1 {
    margin: 0 0 0.35rem;
    font-family: 'Bricolage Grotesque Variable', sans-serif;
    font-weight: 700;
    font-size: clamp(2.65rem, 4.1vw, 3.45rem);
    line-height: 1.02;
  }
  .copy {
    margin: 0;
    font-size: 0.95rem;
    line-height: 1.46;
    color: var(--fl-sub);
  }
  .t-row {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.4rem;
  }
  .t-btn {
    padding: 0.56rem 0.5rem;
    border: 1px solid var(--fl-line);
    border-radius: 12px;
    background: var(--fl-bg);
    color: var(--fl-ink);
    font: 600 0.8rem/1.2 inherit;
    cursor: pointer;
  }
  .t-btn.on {
    background: var(--fl-acc);
    border-color: var(--fl-acc);
    color: oklch(0.98 0.005 220);
  }
  .sw-sl {
    display: grid;
    gap: 0.25rem;
    font-size: 0.74rem;
    color: var(--fl-sub);
  }
  .sw-sl input {
    width: 100%;
    accent-color: var(--fl-acc);
  }
  button:focus-visible, input:focus-visible {
    outline: 2px solid var(--fl-acc);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    .flume-wrap, h1, .copy {
      opacity: 1;
      transition: none;
    }
  }
  @media (max-width: 720px) {
    .t-row {
      grid-template-columns: 1fr;
    }
  }
</style>"""
    return make_row(system_prompt, "v9_scale_t3_ogl_18_aarhus_vortex_flume", "W11_organic_liquid_glass", prompt, think, code)


# =============================================================================
# 19. Chamonix Glaciology Telemetry Desk — Ridged Multifractal Glacial Crevasse Relief
#     World: W19_institutional_night_desk (Dark, max_radius 0.375rem, no blur)
#     Fonts: Space Grotesk Variable / Rethink Sans Variable / JetBrains Mono Variable
# =============================================================================
def build_19_chamonix_ridged_glacier(system_prompt: str) -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 institutional night-desk ridged-multifractal glacial crevasse radar monitor for Chamonix "
        "Glaciology Telemetry Desk in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use deep night-slate and "
        "glacier-mint OKLCH tokens (<=6px corners, zero blur), Space Grotesk Variable display, Rethink Sans "
        "Variable copy, and JetBrains Mono Variable strain-rate telemetry. Include an institutional top bar, "
        "left telemetry column, and wide ridged-multifractal ice-radar shader stage with glacier-basin presets, "
        "ridge-gain slider, pointer radar-beam focus, and clean WebGL2 teardown."
    )
    think = (
        "Chamonix Glaciology Telemetry Desk uses W19 institutional night-desk OKLCH (oklch(0.14 0.008 250) "
        "ground, oklch(0.94 0.006 250) ink, emerald-mint accent oklch(0.74 0.15 162), <=6px corners, zero blur). "
        "The GLSL shader evaluates 5-octave ridged multifractal noise (1 - abs(signedNoise)) squared, carving "
        "sharp crevasse ridges illuminated by a sweeping directional synthetic-aperture radar beam steered by "
        "the pointer. Clean OGL gl.canvas mount and full teardown."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const GLACIERS = [
    { id: 'mer', name: 'Mer de Glace', scale: 2.6, strain: 1.15, flowM: 94 },
    { id: 'arg', name: 'Argentiere Icefall', scale: 3.5, strain: 1.55, flowM: 142 },
    { id: 'bos', name: 'Bossons Serac', scale: 4.2, strain: 1.92, flowM: 215 }
  ] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let glcIdx = $state(0);
  let ridgeGain = $state(1.1);
  let radarDb = $state(-14.2);
  const glacier = $derived(GLACIERS[glcIdx]);

  const ice = {
    scale: 2.6,
    gain: 1.1,
    px: 0.5,
    py: 0.5,
    draw: null as (() => void) | null
  };

  $effect(() => {
    const g = GLACIERS[glcIdx];
    ice.scale = g.scale;
    ice.gain = ridgeGain * (0.7 + g.strain * 0.25);
    ice.draw?.();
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
      uniform vec2 uRes;
      uniform vec2 uPtr;
      varying vec2 vUv;

      float hash(vec2 p) {
        p = fract(p * vec2(233.34, 851.73));
        p += dot(p, p + 23.45);
        return fract(p.x * p.y);
      }
      float vnoise(vec2 p) {
        vec2 i = floor(p);
        vec2 f = fract(p);
        vec2 u = f * f * (3.0 - 2.0 * f);
        return mix(
          mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x),
          mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x),
          u.y
        );
      }
      float ridgedMF(vec2 p, float t) {
        float sum = 0.0;
        float amp = 0.52;
        float weight = 1.0;
        mat2 m = mat2(0.82, 0.57, -0.57, 0.82);
        for (int i = 0; i < 5; i++) {
          float n = 1.0 - abs(vnoise(p + vec2(0.0, t * 0.14)) * 2.0 - 1.0);
          n = n * n * weight;
          weight = clamp(n * 1.8, 0.25, 1.0);
          sum += n * amp;
          p = m * p * 2.08 + vec2(1.9, 3.4);
          amp *= 0.5;
        }
        return sum;
      }
      void main() {
        vec2 asp = vec2(uRes.x / max(uRes.y, 1.0), 1.0);
        vec2 p = (vUv - 0.5) * asp * uScale;
        vec2 m = (uPtr - 0.5) * asp * uScale;
        float r1 = ridgedMF(p, uTime);
        float r2 = ridgedMF(p + vec2(0.04, -0.03), uTime);
        float slope = clamp((r1 - r2) * 14.0, -1.0, 1.0);
        float beam = exp(-length(p - m) * 1.45);
        float ridge = clamp(r1 * uGain, 0.0, 1.0);
        vec3 abyss = vec3(0.045, 0.065, 0.10);
        vec3 slate = vec3(0.14, 0.24, 0.34);
        vec3 mint = vec3(0.38, 0.86, 0.70);
        vec3 iceHi = vec3(0.86, 0.96, 0.95);
        vec3 col = mix(abyss, slate, ridge);
        col = mix(col, mint, smoothstep(0.55, 0.95, ridge) * (0.45 + 0.55 * beam));
        col += iceHi * max(slope, 0.0) * 0.42 + mint * exp(-abs(length(p - m) - 0.28) * 16.0) * 0.35;
        gl_FragColor = vec4(col, 1.0);
      }
    `;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: {
        uTime: { value: 0 },
        uScale: { value: ice.scale },
        uGain: { value: ice.gain },
        uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] },
        uPtr: { value: [ice.px, ice.py] }
      }
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    const t0 = performance.now();

    const frame = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 2.4 : (now - t0) * 0.001;
      program.uniforms.uScale.value = ice.scale;
      program.uniforms.uGain.value = ice.gain;
      program.uniforms.uPtr.value = [ice.px, ice.py];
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
      ice.px = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      ice.py = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top) / rect.height));
      radarDb = Number((-18.5 + 9.2 * ice.px).toFixed(1));
      if (reduced) frame(t0);
    };

    ice.draw = reduced ? () => frame(t0) : null;
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(host);
    window.addEventListener('pointermove', move, { passive: true });
    frame(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener('pointermove', move);
      ice.draw = null;
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });
</script>

<main class="chamonix-desk">
  <header class="desk-bar">
    <div>
      <span class="code">CHAMONIX GLACIOLOGY TELEMETRY DESK · MONT-BLANC MASSIF</span>
      <h1>Glacial Crevasse Radar</h1>
    </div>
    <p class="brief">Five-octave ridged multifractal ice-fracture SAR backscatter. Basin: {glacier.name}.</p>
  </header>

  <div class="desk-main">
    <aside class="tele-col">
      <div class="g-list" role="radiogroup" aria-label="Glacier basin">
        {#each GLACIERS as g, i (g.id)}
          <button
            type="button"
            role="radio"
            aria-checked={glcIdx === i}
            class={['glc-btn', glcIdx === i && 'on']}
            onclick={() => (glcIdx = i)}
          >
            <span>{g.name}</span>
            <span class="yr">{g.flowM} m/yr</span>
          </button>
        {/each}
      </div>

      <label class="rg-sl">
        <span>RIDGE CONTRAST {ridgeGain.toFixed(2)}×</span>
        <input type="range" min="0.6" max="1.6" step="0.05" bind:value={ridgeGain} />
      </label>

      <div class="kv-box">
        <div><span>BACKSCATTER</span><strong>{radarDb} dB</strong></div>
        <div><span>STRAIN INDEX</span><strong>{glacier.strain.toFixed(2)}</strong></div>
        <div><span>ICE VELOCITY</span><strong>{glacier.flowM} m/yr</strong></div>
      </div>
    </aside>

    <section class="sar-view" aria-label="Ridged multifractal glacier radar">
      <div class="stage" bind:this={hostEl}></div>
    </section>
  </div>
</main>

<style>
  :global(:root) {
    --ng-bg: oklch(0.14 0.008 250);
    --ng-card: oklch(0.18 0.01 250);
    --ng-ink: oklch(0.94 0.006 250);
    --ng-sub: oklch(0.90 0.008 245);
    --ng-mint: oklch(0.74 0.15 162);
    --ng-line: oklch(0.30 0.014 248);
  }
  :global(body) {
    margin: 0;
    background: var(--ng-bg);
    color: var(--ng-ink);
    font-family: 'Rethink Sans Variable', sans-serif;
    font-size: 1rem;
  }
  .chamonix-desk {
    min-height: 100svh;
    max-width: 90rem;
    margin: 0 auto;
    padding: 1rem;
    box-sizing: border-box;
    display: grid;
    grid-template-rows: auto minmax(24rem, 1fr);
    gap: 0.85rem;
  }
  .desk-bar {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    gap: 1rem;
    background: var(--ng-card);
    border: 1px solid var(--ng-line);
    border-radius: 5px;
    padding: 1rem 1.2rem;
  }
  .code, .yr, .rg-sl span, .kv-box {
    font-family: 'JetBrains Mono Variable', monospace;
  }
  .code {
    display: block;
    margin: 0 0 0.25rem;
    font-size: 0.72rem;
    color: var(--ng-mint);
  }
  h1 {
    margin: 0;
    font-family: 'Space Grotesk Variable', sans-serif;
    font-weight: 700;
    font-size: clamp(2.65rem, 4.1vw, 3.45rem);
    line-height: 1.02;
  }
  .brief {
    margin: 0;
    max-width: 28rem;
    font-size: 0.95rem;
    line-height: 1.45;
    color: var(--ng-sub);
  }
  .desk-main {
    display: grid;
    grid-template-columns: minmax(17rem, 21rem) minmax(0, 1fr);
    gap: 0.85rem;
  }
  .tele-col {
    background: var(--ng-card);
    border: 1px solid var(--ng-line);
    border-radius: 5px;
    padding: 1.1rem;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 1rem;
  }
  .g-list {
    display: grid;
    gap: 0.45rem;
  }
  .glc-btn {
    display: flex;
    justify-content: space-between;
    padding: 0.62rem 0.75rem;
    border: 1px solid var(--ng-line);
    border-radius: 4px;
    background: var(--ng-bg);
    color: var(--ng-ink);
    font: 600 0.84rem/1.2 inherit;
    cursor: pointer;
  }
  .glc-btn.on {
    background: var(--ng-mint);
    border-color: var(--ng-mint);
    color: oklch(0.14 0.01 250);
  }
  .yr { font-size: 0.74rem; }
  .rg-sl {
    display: grid;
    gap: 0.25rem;
    font-size: 0.72rem;
    color: var(--ng-sub);
  }
  .rg-sl input {
    width: 100%;
    accent-color: var(--ng-mint);
  }
  .kv-box {
    display: grid;
    gap: 0.5rem;
    padding-top: 0.85rem;
    border-top: 1px solid var(--ng-line);
    font-size: 0.78rem;
    color: var(--ng-sub);
  }
  .kv-box div {
    display: flex;
    justify-content: space-between;
  }
  .kv-box strong {
    color: var(--ng-ink);
    font-variant-numeric: tabular-nums;
  }
  .sar-view {
    border: 1px solid var(--ng-line);
    border-radius: 5px;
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
  button:focus-visible, input:focus-visible {
    outline: 2px solid var(--ng-mint);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    .chamonix-desk, h1, .brief {
      opacity: 1;
      transition: none;
    }
  }
  @media (max-width: 860px) {
    .desk-bar { flex-direction: column; align-items: flex-start; }
    .desk-main { grid-template-columns: 1fr; }
  }
</style>"""
    return make_row(system_prompt, "v9_scale_t3_ogl_19_chamonix_ridged_glacier", "W19_institutional_night_desk", prompt, think, code)


# =============================================================================
# 20. Sheffield Structural Metallurgy Press — Birefringent Photoelastic Stress Isochromatics
#     World: W30_brutalist_newsprint_invert (Dark, max_radius 0.0rem, no blur)
#     Fonts: Unbounded Variable / Rethink Sans Variable / JetBrains Mono Variable
# =============================================================================
def build_20_sheffield_photoelastic_stress(system_prompt: str) -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 brutalist inverted-newsprint birefringent photoelastic stress-tensor visualizer for "
        "Sheffield Structural Metallurgy Press in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use deep "
        "ink-black, newsprint-ivory, and signal-yellow OKLCH tokens with strict 0px sharp corners and zero "
        "blur, Unbounded Variable display, Rethink Sans Variable body, and JetBrains Mono Variable MPa specs. "
        "Place a bold brutalist manifesto banner above a full-width polariscope shader stage and a bottom spec "
        "grid with load-case presets, load-kn slider, pointer indenter force, and clean WebGL2 teardown."
    )
    think = (
        "Sheffield Structural Metallurgy Press uses W30 inverted brutalist newsprint OKLCH (oklch(0.11 0.003 90) "
        "ground, oklch(0.965 0.01 92) ivory ink, signal yellow accent oklch(0.86 0.18 96), strict 0px corners, "
        "zero blur) with Unbounded Variable display. The GLSL shader computes a 2D Flamant/Boussinesq elastic "
        "stress tensor around two structural notches plus the pointer indenter load, evaluating principal stress "
        "difference (sigma_1 - sigma_2) and mapping birefringent fringe order N into polariscope isochromatic "
        "and isoclinic bands. Clean OGL gl.canvas mount and full teardown."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const LOADS = [
    { id: 'bend', name: '3-Point Flexure', kN: 42, fringes: 4.5, mode: 0.0 },
    { id: 'diam', name: 'Brazilian Disk', kN: 78, fringes: 6.8, mode: 1.0 },
    { id: 'notc', name: 'Double V-Notch', kN: 115, fringes: 9.2, mode: 2.0 }
  ] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let loadIdx = $state(0);
  let loadScale = $state(1.0);
  let vonMises = $state(246);
  const activeLoad = $derived(LOADS[loadIdx]);

  const stress = {
    fringes: 4.5,
    mode: 0.0,
    px: 0.5,
    py: 0.62,
    draw: null as (() => void) | null
  };

  $effect(() => {
    const l = LOADS[loadIdx];
    stress.fringes = l.fringes * loadScale;
    stress.mode = l.mode;
    stress.draw?.();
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
      uniform float uFringes;
      uniform float uMode;
      uniform vec2 uRes;
      uniform vec2 uPtr;
      varying vec2 vUv;

      vec3 tensorPoint(vec2 p, vec2 f, float w) {
        vec2 d = p - f;
        float r2 = max(dot(d, d), 0.015);
        float sxx = w * d.x * d.x / (r2 * r2);
        float syy = w * d.y * d.y / (r2 * r2);
        float sxy = w * d.x * d.y / (r2 * r2);
        return vec3(sxx, syy, sxy);
      }
      void main() {
        vec2 asp = vec2(uRes.x / max(uRes.y, 1.0), 1.0);
        vec2 p = (vUv - 0.5) * asp * 2.0;
        vec2 m = (uPtr - 0.5) * asp * 1.6;
        float pulse = 1.0 + 0.14 * sin(uTime * 1.15);
        vec3 t = tensorPoint(p, m, 0.24 * pulse);
        t += tensorPoint(p, vec2(-0.68, -0.35 + 0.08 * sin(uTime * 0.7)), 0.16);
        t += tensorPoint(p, vec2(0.68, -0.35 - 0.08 * sin(uTime * 0.7)), 0.16);
        if (uMode > 0.5) {
          t += tensorPoint(p, vec2(0.0, 0.62), 0.18 * (1.0 + 0.1 * cos(uTime)));
        }
        if (uMode > 1.5) {
          t -= tensorPoint(p, vec2(-0.22, 0.0), 0.14);
          t -= tensorPoint(p, vec2(0.22, 0.0), 0.14);
        }
        float diff = sqrt(0.25 * (t.x - t.y) * (t.x - t.y) + t.z * t.z);
        float order = log(1.0 + diff * 1.8) * uFringes;
        vec3 iso = 0.5 + 0.5 * cos(6.28318 * (order * 0.45 + vec3(0.0, 0.31, 0.62)));
        float isoclinic = 0.35 + 0.65 * abs(sin(atan(2.0 * t.z, t.x - t.y) * 2.0 + uTime * 0.35));
        float darkBand = 1.0 - smoothstep(0.05, 0.22, abs(fract(order) - 0.5));
        vec3 col = iso * isoclinic * (0.38 + 0.62 * (1.0 - darkBand * 0.65));
        col += vec3(0.98, 0.92, 0.32) * exp(-length(p - m) * 7.5) * 0.75;
        gl_FragColor = vec4(col, 1.0);
      }
    `;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: {
        uTime: { value: 0 },
        uFringes: { value: stress.fringes },
        uMode: { value: stress.mode },
        uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] },
        uPtr: { value: [stress.px, stress.py] }
      }
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0;
    const t0 = performance.now();

    const frame = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 1.5 : (now - t0) * 0.001;
      program.uniforms.uFringes.value = stress.fringes;
      program.uniforms.uMode.value = stress.mode;
      program.uniforms.uPtr.value = [stress.px, stress.py];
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
      stress.px = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
      stress.py = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top) / rect.height));
      vonMises = Math.round(LOADS[loadIdx].kN * loadScale * (4.2 + 2.6 * (1 - Math.abs(stress.px - 0.5))));
      if (reduced) frame(t0);
    };

    stress.draw = reduced ? () => frame(t0) : null;
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(host);
    window.addEventListener('pointermove', move, { passive: true });
    frame(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      window.removeEventListener('pointermove', move);
      stress.draw = null;
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });
</script>

<main class="press-sheet">
  <header class="banner">
    <div>
      <p class="edition">SHEFFIELD STRUCTURAL METALLURGY PRESS · ISSUE XX</p>
      <h1>Photoelastic Stress</h1>
    </div>
    <p class="dek">Circular-polariscope birefringent isochromatic fringes from a live 2D Flamant stress tensor. Specimen: {activeLoad.name}.</p>
  </header>

  <section class="polariscope" aria-label="Photoelastic stress shader">
    <div class="stage" bind:this={hostEl}></div>
  </section>

  <footer class="spec-grid">
    <div class="load-btns" role="radiogroup" aria-label="Load geometry">
      {#each LOADS as l, i (l.id)}
        <button
          type="button"
          role="radio"
          aria-checked={loadIdx === i}
          class={['ld-btn', loadIdx === i && 'on']}
          onclick={() => (loadIdx = i)}
        >
          {l.name}
        </button>
      {/each}
    </div>
    <label class="kn-sl">
      <span>APPLIED LOAD {Math.round(activeLoad.kN * loadScale)} kN</span>
      <input type="range" min="0.5" max="1.8" step="0.05" bind:value={loadScale} />
    </label>
    <div class="mpa">VON MISES <strong>{vonMises} MPa</strong></div>
  </footer>
</main>

<style>
  :global(:root) {
    --br-bg: oklch(0.11 0.003 90);
    --br-surf: oklch(0.16 0.004 90);
    --br-ink: oklch(0.965 0.01 92);
    --br-sub: oklch(0.85 0.012 92);
    --br-yel: oklch(0.86 0.18 96);
    --br-line: oklch(0.32 0.006 90);
  }
  :global(body) {
    margin: 0;
    background: var(--br-bg);
    color: var(--br-ink);
    font-family: 'Rethink Sans Variable', sans-serif;
    font-size: 1rem;
  }
  .press-sheet {
    min-height: 100svh;
    max-width: 90rem;
    margin: 0 auto;
    padding: 1rem;
    box-sizing: border-box;
    display: grid;
    grid-template-rows: auto minmax(24rem, 1fr) auto;
    gap: 0.85rem;
  }
  .banner {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    gap: 1rem;
    background: var(--br-surf);
    border: 1px solid var(--br-ink);
    border-radius: 0;
    padding: 1rem 1.2rem;
  }
  .edition, .kn-sl span, .mpa {
    font-family: 'JetBrains Mono Variable', monospace;
  }
  .edition {
    margin: 0 0 0.3rem;
    font-size: 0.72rem;
    color: var(--br-yel);
  }
  h1 {
    margin: 0;
    font-family: 'Unbounded Variable', sans-serif;
    font-weight: 700;
    font-size: clamp(2.55rem, 3.8vw, 3.3rem);
    line-height: 1.04;
  }
  .dek {
    margin: 0;
    max-width: 28rem;
    font-size: 0.95rem;
    line-height: 1.45;
    color: var(--br-sub);
  }
  .polariscope {
    border: 1px solid var(--br-ink);
    border-radius: 0;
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
  .spec-grid {
    display: grid;
    grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr) auto;
    gap: 1rem;
    align-items: center;
    background: var(--br-surf);
    border: 1px solid var(--br-ink);
    border-radius: 0;
    padding: 0.9rem 1.15rem;
  }
  .load-btns {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.35rem;
  }
  .ld-btn {
    padding: 0.55rem 0.5rem;
    border: 1px solid var(--br-line);
    border-radius: 0;
    background: var(--br-bg);
    color: var(--br-ink);
    font: 600 0.8rem/1.15 inherit;
    cursor: pointer;
  }
  .ld-btn.on {
    background: var(--br-yel);
    border-color: var(--br-yel);
    color: oklch(0.11 0.003 90);
  }
  .kn-sl {
    display: grid;
    gap: 0.22rem;
    font-size: 0.72rem;
    color: var(--br-sub);
  }
  .kn-sl input {
    width: 100%;
    accent-color: var(--br-yel);
  }
  .mpa {
    font-size: 0.82rem;
    color: var(--br-sub);
    white-space: nowrap;
  }
  .mpa strong {
    color: var(--br-yel);
    font-variant-numeric: tabular-nums;
  }
  button:focus-visible, input:focus-visible {
    outline: 2px solid var(--br-yel);
    outline-offset: 2px;
  }
  @media (prefers-reduced-motion: reduce) {
    .press-sheet, h1, .dek {
      opacity: 1;
      transition: none;
    }
  }
  @media (max-width: 860px) {
    .banner { flex-direction: column; align-items: flex-start; }
    .spec-grid, .load-btns { grid-template-columns: 1fr; }
  }
</style>"""
    return make_row(system_prompt, "v9_scale_t3_ogl_20_sheffield_photoelastic_stress", "W30_brutalist_newsprint_invert", prompt, think, code)


def build_part2_rows(system_prompt: str) -> list[tuple[str, dict[str, Any]]]:
    return [
        build_11_tenerife_solar_corona(system_prompt),
        build_12_laquila_seismic_wavefronts(system_prompt),
        build_13_atacama_einstein_lensing(system_prompt),
        build_14_stuttgart_moire_gratings(system_prompt),
        build_15_besancon_hex_convection(system_prompt),
        build_16_seville_thermal_plumes(system_prompt),
        build_17_utrecht_fourier_phase(system_prompt),
        build_18_aarhus_vortex_flume(system_prompt),
        build_19_chamonix_ridged_glacier(system_prompt),
        build_20_sheffield_photoelastic_stress(system_prompt),
    ]
