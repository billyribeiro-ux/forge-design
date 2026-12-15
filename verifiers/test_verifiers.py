#!/usr/bin/env python3
"""Wave 0 Hardened Regression Suite for Forge-Design-27B.

Proves end-to-end (0 CU):
  1. Seed matrix 50/50 Light/Dark + 0 Arena entity contamination.
  2. All 10 Attack-3 hygiene negative controls FAIL + world-parameterized allow PASSES.
  3. All 4 positive live Chromium studio canaries (T0, T1, T2, T3) PASS.
  4. All 8 Attack-2 live Chromium adversarial negative controls FAIL cleanly.
  5. Attack-4 real DINOv2-small neural embedding separation:
     - Unrelated Light-mode studio pages do NOT collide (<= 0.88)
     - True near-duplicate clone IS rejected (> 0.88)
     - Both Light AND Dark Tailwind/Inter slop renders FAIL (slop_centroid_rejected)
  6. Attack-1 zero mutation to `sandbox_v2/node_modules` after repeated runs.
"""
from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
sys.path.insert(0, str(ROOT / "config"))
sys.path.insert(0, str(ROOT / "verifiers"))

from seed_matrix_generator import generate_briefs  # noqa: E402
from design_hygiene_gate import audit_files  # noqa: E402
from leakage_firewall import LeakageFirewall  # noqa: E402
from diversity_firewall import DiversityFirewall  # noqa: E402
from visual_kinematics_verifier import verify_candidate  # noqa: E402


# --- 4 POSITIVE STUDIO CANARIES ---

CANARY_T0_INSTITUTIONAL = {
    "src/App.svelte": r"""<script lang="ts">
  import { createChart, AreaSeries } from 'lightweight-charts';

  let chartHost: HTMLElement | null = $state(null);
  let selectedZone = $state<'NO1' | 'SE3' | 'FI'>('NO1');
  const rows = [
    { slot: '08:00', zone: 'NO1', mwh: '412.80', eur: '48.12', delta: '+1.4%' },
    { slot: '09:00', zone: 'SE3', mwh: '528.40', eur: '51.65', delta: '+2.8%' },
    { slot: '10:00', zone: 'FI',  mwh: '389.10', eur: '44.90', delta: '-0.9%' },
    { slot: '11:00', zone: 'NO1', mwh: '466.25', eur: '49.40', delta: '+0.6%' },
  ];

  $effect(() => {
    if (!chartHost) return;
    const chart = createChart(chartHost, {
      width: chartHost.clientWidth || 640,
      height: 220,
      layout: { background: { color: '#1b1f29' }, textColor: '#e2e8f0' },
      grid: { vertLines: { color: '#272d3b' }, horzLines: { color: '#272d3b' } },
    });
    const series = chart.addSeries(AreaSeries, {
      lineColor: '#3ad19b',
      topColor: 'rgba(58, 209, 155, 0.25)',
      bottomColor: 'rgba(58, 209, 155, 0.0)',
    });
    series.setData([
      { time: '2026-11-20', value: 44.2 },
      { time: '2026-11-21', value: 46.8 },
      { time: '2026-11-22', value: 45.9 },
      { time: '2026-11-23', value: 49.4 },
      { time: '2026-11-24', value: 51.6 },
    ]);
    chart.timeScale().fitContent();
    const ro = new ResizeObserver(() => {
      if (chartHost) chart.applyOptions({ width: chartHost.clientWidth });
    });
    ro.observe(chartHost);
    return () => {
      ro.disconnect();
      chart.remove();
    };
  });
</script>

<main class="desk">
  <header class="bar">
    <div>
      <p class="eyebrow">ROTTERDAM BULK FREIGHT · INTRADAY CLEARING</p>
      <h1>Maritime Freight Clearing Desk</h1>
    </div>
    <div class="zones" role="group" aria-label="Bidding zone">
      {#each (['NO1', 'SE3', 'FI'] as const) as z}
        <button type="button" class:active={selectedZone === z} onclick={() => (selectedZone = z)}>{z}</button>
      {/each}
    </div>
  </header>

  <section class="chart-wrap" bind:this={chartHost} aria-label="Intraday clearing curve"></section>

  <section class="table-wrap">
    <p class="caption">Active settlement strips for zone {selectedZone}. All values in EUR/unit.</p>
    <table>
      <thead>
        <tr><th>Delivery Slot</th><th>Zone</th><th>Volume</th><th>Clear (EUR)</th><th>Delta</th></tr>
      </thead>
      <tbody>
        {#each rows as r}
          <tr><td>{r.slot}</td><td>{r.zone}</td><td>{r.mwh}</td><td>{r.eur}</td><td class="pos">{r.delta}</td></tr>
        {/each}
      </tbody>
    </table>
  </section>
</main>

<style>
  @layer reset, tokens, layout;
  @layer tokens {
    :root {
      --bg: oklch(0.14 0.008 250);
      --surface: oklch(0.18 0.01 250);
      --border: oklch(0.28 0.012 250);
      --ink: oklch(0.95 0.006 250);
      --muted: oklch(0.84 0.008 250);
      --accent: oklch(0.76 0.15 162);
    }
  }
  @layer reset {
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', sans-serif; }
  }
  @layer layout {
    .desk { max-width: 100%; min-height: 100svh; padding: clamp(1.25rem, 3vw, 2.5rem); box-sizing: border-box; display: grid; gap: 1.5rem; align-content: start; }
    .bar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: end; gap: 1rem; border-bottom: 1px solid var(--border); padding-bottom: 1rem; }
    .eyebrow { margin: 0 0 0.35rem; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.78rem; letter-spacing: 0.08em; color: var(--accent); }
    h1 { margin: 0; font-family: 'Space Grotesk Variable', sans-serif; font-size: clamp(1.9rem, 3.2vw, 2.75rem); line-height: 1.08; }
    .zones { display: flex; gap: 0.5rem; }
    .zones button { background: var(--surface); color: var(--ink); border: 1px solid var(--border); border-radius: 0.25rem; padding: 0.45rem 0.85rem; font-family: 'JetBrains Mono Variable', monospace; cursor: pointer; }
    .zones button.active { border-color: var(--accent); color: var(--accent); }
    .chart-wrap { width: 100%; min-height: 220px; background: var(--surface); border: 1px solid var(--border); border-radius: 0.375rem; overflow: hidden; }
    .table-wrap { width: 100%; overflow-x: auto; }
    .caption { margin: 0 0 0.75rem; color: var(--muted); font-size: 0.95rem; }
    table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums lining-nums; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.88rem; }
    th, td { text-align: left; padding: 0.65rem 0.75rem; border-bottom: 1px solid var(--border); }
    th { color: var(--muted); font-weight: 500; }
    .pos { color: var(--accent); }
  }
</style>
"""
}

CANARY_T1_EDITORIAL = {
    "src/App.svelte": r"""<script lang="ts">
  import gsap from 'gsap';

  let rootEl: HTMLElement | null = $state(null);
  const essays = [
    { num: '01', title: 'Cold-Water Kozo Fibers in Winter', pages: 'pp. 12–29' },
    { num: '02', title: 'Natural Tororo-Aoi Mucilage Viscosity', pages: 'pp. 30–47' },
    { num: '03', title: 'Drying Cedar Boards Under Cedar Eaves', pages: 'pp. 48–63' },
  ];

  $effect(() => {
    if (!rootEl) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) return;
    const ctx = gsap.context(() => {
      gsap.fromTo('.reveal', { y: 26, opacity: 0.12 }, { y: 0, opacity: 1, duration: 0.75, stagger: 0.1, ease: 'power3.out' });
      gsap.fromTo('.plate img', { scale: 1.07 }, { scale: 1.0, duration: 0.85, ease: 'power2.out' });
    }, rootEl);
    return () => { ctx.revert(); gsap.ticker.sleep(); };
  });
</script>

<main class="monograph" bind:this={rootEl}>
  <aside class="rail">
    <p class="folio reveal">ISSUE XIV · AYABE MILL</p>
    <h1 class="reveal">Mulberry Fiber Monograph</h1>
    <p class="deck reveal">Hand-beaten mulberry bark sheets cast in winter mountain water since 1185. Archival monograph and mill notes.</p>
    <ol class="toc">
      {#each essays as e}
        <li class="reveal"><span>{e.num}</span><strong>{e.title}</strong><em>{e.pages}</em></li>
      {/each}
    </ol>
  </aside>
  <section class="plate-col">
    <figure class="plate">
      <img src="/plates/plate_travertine_01.svg" alt="Architectural paper and light study" />
      <figcaption>Plate I — Sunlit cedar drying wall, Ayabe Valley, 07:40 JST.</figcaption>
    </figure>
  </section>
</main>

<style>
  @layer reset, tokens, layout;
  @layer tokens {
    :root {
      --bg: oklch(0.968 0.011 82);
      --surface: oklch(0.942 0.014 80);
      --ink: oklch(0.18 0.01 60);
      --muted: oklch(0.32 0.015 60);
      --accent: oklch(0.48 0.16 28);
      --rule: oklch(0.84 0.016 75);
    }
  }
  @layer reset {
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Plus Jakarta Sans Variable', sans-serif; }
  }
  @layer layout {
    .monograph { max-width: 100%; min-height: 100svh; display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 7fr); gap: clamp(1.5rem, 4vw, 4rem); padding: clamp(1.5rem, 4vw, 4rem); box-sizing: border-box; align-items: start; }
    .folio { margin: 0 0 1rem; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.78rem; letter-spacing: 0.12em; color: var(--accent); }
    h1 { margin: 0 0 1.25rem; font-family: 'Instrument Serif', serif; font-size: clamp(3rem, 5.5vw, 5.2rem); line-height: 0.96; font-weight: 400; }
    .deck { margin: 0 0 2.5rem; font-size: 1.05rem; line-height: 1.65; color: var(--muted); max-width: 48ch; }
    .toc { list-style: none; padding: 0; margin: 0; border-top: 1px solid var(--rule); }
    .toc li { display: grid; grid-template-columns: 2.5rem 1fr auto; gap: 0.75rem; padding: 0.9rem 0; border-bottom: 1px solid var(--rule); align-items: baseline; }
    .toc span, .toc em { font-family: 'JetBrains Mono Variable', monospace; font-size: 0.8rem; font-style: normal; color: var(--muted); }
    .plate { margin: 0; background: var(--surface); padding: 1rem; border: 1px solid var(--rule); overflow: hidden; }
    .plate img { width: 100%; height: auto; display: block; aspect-ratio: 4 / 3; object-fit: cover; }
    figcaption { margin-top: 0.75rem; font-size: 0.85rem; color: var(--muted); }
    @media (max-width: 820px) { .monograph { grid-template-columns: 1fr; } }
  }
</style>
"""
}

CANARY_T1_LIGHT_DISTINCT = {
    "src/App.svelte": r"""<script lang="ts">
  import gsap from 'gsap';
  let stage: HTMLElement | null = $state(null);
  $effect(() => {
    if (!stage || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const ctx = gsap.context(() => {
      gsap.fromTo('.band', { x: -30, opacity: 0.2 }, { x: 0, opacity: 1, duration: 0.65, stagger: 0.12, ease: 'power3.out' });
    }, stage);
    return () => { ctx.revert(); gsap.ticker.sleep(); };
  });
</script>

<main class="poster" bind:this={stage}>
  <header class="top-bar band">
    <span>GENOA LETTERPRESS FOUNDRY</span>
    <span>CATALOG 2026 / 04</span>
  </header>
  <section class="hero-block band">
    <h1>CONCRETE GROTESK</h1>
    <div class="accent-slab"><span>12 WEIGHTS · VARIABLE AXIS</span></div>
  </section>
  <section class="spec-grid band">
    <article><h2>01 / OPTICAL</h2><p>Engineered for 140pt architectural signage and 9pt dense technical footnotes without ink trap collapse.</p></article>
    <article><h2>02 / TABULAR</h2><p>Zero-jitter lining numerals calibrated for Swiss railway timetables and precision telemetry instrumentation.</p></article>
    <article><h2>03 / OPEN</h2><p>Self-hosted WOFF2 variable font family bundled directly with zero layout shift.</p></article>
  </section>
</main>

<style>
  @layer reset, tokens, layout;
  @layer tokens {
    :root { --bg: oklch(0.985 0.002 95); --ink: oklch(0.14 0.005 0); --accent: oklch(0.56 0.23 27); }
  }
  @layer reset {
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Plus Jakarta Sans Variable', sans-serif; }
  }
  @layer layout {
    .poster { max-width: 100%; min-height: 100svh; padding: 2rem; box-sizing: border-box; display: grid; grid-template-rows: auto 1fr auto; gap: 2rem; }
    .top-bar { display: flex; justify-content: space-between; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.85rem; border-bottom: 2px solid var(--ink); padding-bottom: 0.75rem; }
    .hero-block { display: grid; grid-template-columns: 2fr 1fr; gap: 1.5rem; align-items: stretch; }
    h1 { margin: 0; font-family: 'Space Grotesk Variable', sans-serif; font-size: clamp(3.5rem, 8.5vw, 7.5rem); line-height: 0.88; letter-spacing: -0.04em; }
    .accent-slab { background: var(--accent); color: oklch(0.99 0.002 95); padding: 1.5rem; display: grid; align-items: end; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.95rem; }
    .spec-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); border-top: 2px solid var(--ink); }
    .spec-grid article { padding: 1.25rem 1rem 0 0; border-right: 1px solid var(--ink); }
    .spec-grid article:last-child { border-right: 0; }
    h2 { margin: 0 0 0.5rem; font-family: 'Space Grotesk Variable', sans-serif; font-size: 1rem; }
    p { margin: 0; font-size: 0.95rem; line-height: 1.5; }
    @media (max-width: 820px) { .hero-block, .spec-grid { grid-template-columns: 1fr; } .spec-grid article { border-right: 0; border-bottom: 1px solid var(--ink); padding-bottom: 1rem; } }
  }
</style>
"""
}

CANARY_T2_OGL_TEMPUS = {
    "src/App.svelte": r"""<script lang="ts">
  import { Renderer, Program, Mesh, Triangle } from 'ogl';
  import Tempus from 'tempus';

  let canvasEl: HTMLCanvasElement | null = $state(null);
  let pointerX = $state(0.5);
  let pointerY = $state(0.5);

  $effect(() => {
    if (!canvasEl) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const renderer = new Renderer({ canvas: canvasEl, dpr: Math.min(window.devicePixelRatio, 2), alpha: true });
    const gl = renderer.gl;

    const vertex = `attribute vec2 uv; attribute vec2 position; varying vec2 vUv;
      void main() { vUv = uv; gl_Position = vec4(position, 0.0, 1.0); }`;
    const fragment = `precision highp float;
      uniform float uTime; uniform vec2 uMouse; varying vec2 vUv;
      void main() {
        vec2 p = vUv - uMouse;
        float d = length(p);
        float wave = sin(d * 24.0 - uTime * 3.2) * exp(-d * 2.5);
        float rim = smoothstep(0.45, 0.08, d);
        vec3 base = vec3(0.06, 0.075, 0.11);
        vec3 chrome = vec3(0.76, 0.85, 0.96) * (0.45 + 0.55 * wave + rim * 0.4);
        gl_FragColor = vec4(mix(base, chrome, 0.55), 1.0);
      }`;

    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: { uTime: { value: 0 }, uMouse: { value: [0.5, 0.5] } },
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });

    const resize = () => {
      if (!canvasEl) return;
      const parent = canvasEl.parentElement;
      const w = parent?.clientWidth || window.innerWidth || 1440;
      const h = parent?.clientHeight || window.innerHeight || 900;
      renderer.setSize(w, h);
    };
    resize();
    window.addEventListener('resize', resize);

    renderer.render({ scene: mesh });
    let unsubscribe: (() => void) | undefined;
    if (!reduced) {
      Tempus.play();
      unsubscribe = Tempus.add(({ time }) => {
        program.uniforms.uTime.value = time * 0.001;
        program.uniforms.uMouse.value = [pointerX, 1.0 - pointerY];
        renderer.render({ scene: mesh });
      });
    }

    return () => {
      window.removeEventListener('resize', resize);
      if (unsubscribe) unsubscribe();
      Tempus.pause();
      gl.getExtension('WEBGL_lose_context')?.loseContext();
    };
  });

  function onMove(e: PointerEvent) {
    const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {
      pointerX = (e.clientX - rect.left) / rect.width;
      pointerY = (e.clientY - rect.top) / rect.height;
    }
  }
</script>

<main class="stage" onpointermove={onMove}>
  <canvas bind:this={canvasEl} class="gl-bg" aria-hidden="true"></canvas>
  <section class="hud">
    <p class="tag">ANTWERP OPTICS · OGL SHARED SHADER</p>
    <h1>Liquid Chrome Optics</h1>
    <p class="copy">Real-time Fresnel wave field synchronized on a single Tempus RAF ticker with clean WebGL disposal.</p>
  </section>
</main>

<style>
  @layer reset, tokens, layout;
  @layer tokens {
    :root { --bg: oklch(0.115 0.008 260); --ink: oklch(0.96 0.005 260); --accent: oklch(0.78 0.11 230); }
  }
  @layer reset {
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', sans-serif; }
  }
  @layer layout {
    .stage { position: relative; max-width: 100%; min-height: 100svh; overflow: hidden; display: grid; align-items: end; padding: clamp(1.5rem, 5vw, 4.5rem); box-sizing: border-box; }
    .gl-bg { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
    .hud { position: relative; z-index: 2; max-width: 44rem; background: oklch(0.12 0.01 260 / 0.78); padding: 1.5rem; border: 1px solid oklch(0.35 0.02 250); }
    .tag { margin: 0 0 0.5rem; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.78rem; color: var(--accent); letter-spacing: 0.1em; }
    h1 { margin: 0 0 0.75rem; font-family: 'Bricolage Grotesque Variable', sans-serif; font-size: clamp(2.75rem, 6vw, 5rem); line-height: 0.98; }
    .copy { margin: 0; font-size: 1.02rem; line-height: 1.55; color: var(--ink); }
  }
</style>
"""
}

CANARY_T3_THREE_FALLBACK = {
    "src/App.svelte": r"""<script lang="ts">
  import * as THREE from 'three';

  let host: HTMLCanvasElement | null = $state(null);
  let backend = $state<'WebGPU' | 'WebGL2'>('WebGL2');

  $effect(() => {
    if (!host) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const hasGpu = typeof navigator !== 'undefined' && 'gpu' in navigator;
    backend = hasGpu ? 'WebGPU' : 'WebGL2';

    const renderer = new THREE.WebGLRenderer({ canvas: host, antialias: true, powerPreference: 'high-performance' });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(host.clientWidth || 640, host.clientHeight || 420, false);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#11130e');
    const camera = new THREE.PerspectiveCamera(45, (host.clientWidth || 640) / (host.clientHeight || 420), 0.1, 100);
    camera.position.z = 3.2;

    const geo = new THREE.TorusKnotGeometry(0.85, 0.24, 128, 24);
    const mat = new THREE.ShaderMaterial({
      uniforms: { uTime: { value: 0 } },
      vertexShader: `varying vec3 vNormal; void main() { vNormal = normalize(normalMatrix * normal); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform float uTime; varying vec3 vNormal;
        void main() {
          float fres = pow(1.0 - abs(vNormal.z), 2.2);
          vec3 carbon = vec3(0.09, 0.10, 0.08);
          vec3 lime = vec3(0.79, 0.96, 0.24);
          gl_FragColor = vec4(mix(carbon, lime, fres * (0.7 + 0.3 * sin(uTime * 2.5))), 1.0);
        }`,
    });
    const mesh = new THREE.Mesh(geo, mat);
    scene.add(mesh);
    renderer.render(scene, camera);

    let rafId = 0;
    const loop = (t: number) => {
      mat.uniforms.uTime.value = t * 0.001;
      mesh.rotation.y = t * 0.0009;
      mesh.rotation.x = t * 0.0005;
      renderer.render(scene, camera);
      rafId = requestAnimationFrame(loop);
    };
    if (!reduced) rafId = requestAnimationFrame(loop);

    return () => {
      if (rafId) cancelAnimationFrame(rafId);
      geo.dispose();
      mat.dispose();
      renderer.forceContextLoss();
      renderer.dispose();
    };
  });
</script>

<main class="telemetry">
  <canvas bind:this={host} class="canvas" aria-hidden="true"></canvas>
  <div class="overlay">
    <p class="kicker">BALTIC AERO LAB · {backend} FALLBACK VERIFIED</p>
    <h1>Aero Flowfield 04</h1>
    <p class="sub">Carbon & acid-lime telemetry sculpture with deterministic WebGL2 fallback and zero leaked contexts.</p>
  </div>
</main>

<style>
  @layer reset, tokens, layout;
  @layer tokens { :root { --bg: oklch(0.13 0.008 110); --ink: oklch(0.96 0.006 105); --accent: oklch(0.88 0.24 126); } }
  @layer reset { :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Space Grotesk Variable', sans-serif; } }
  @layer layout {
    .telemetry { position: relative; max-width: 100%; min-height: 100svh; overflow: hidden; display: grid; align-items: start; padding: clamp(1.5rem, 5vw, 4rem); box-sizing: border-box; }
    .canvas { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
    .overlay { position: relative; z-index: 2; max-width: 40rem; background: oklch(0.13 0.008 110 / 0.82); padding: 1.4rem; border-left: 3px solid var(--accent); }
    .kicker { margin: 0 0 0.5rem; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.78rem; color: var(--accent); }
    h1 { margin: 0 0 0.75rem; font-family: 'Syne Variable', sans-serif; font-size: clamp(2.6rem, 5.5vw, 4.75rem); line-height: 0.96; }
    .sub { margin: 0; font-size: 1rem; line-height: 1.55; }
  }
</style>
"""
}


# --- 8 ATTACK-2 LIVE CHROMIUM NEGATIVE CONTROLS (ALL MUST FAIL!) ---

NEG_1_STATIC_TALL = {
    "src/App.svelte": r"""<script lang="ts"></script>
<main class="tall"><h1>Static Tall Page</h1><p>Zero animations, 240vh tall scroll cheat.</p><div class="spacer"></div><p>Bottom text.</p></main>
<style>
  :global(body){margin:0;background:oklch(0.97 0.01 80);color:oklch(0.16 0.01 60);font-family:'Plus Jakarta Sans Variable',sans-serif;}
  .tall{padding:3rem;min-height:240vh;max-width:100%;box-sizing:border-box;}
  h1{font-family:'Instrument Serif',serif;font-size:4.5rem;margin:0 0 1rem;}
  .spacer{height:150vh;}
</style>"""
}

NEG_2_STROBE_FLICKER = {
    "src/App.svelte": r"""<script lang="ts">
  let flip = $state(false);
  $effect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    let id = 0;
    let last = 0;
    const tick = (t: number) => {
      if (t - last > 85) { flip = !flip; last = t; }
      id = requestAnimationFrame(tick);
    };
    id = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(id);
  });
</script>
<main class="s" class:alt={flip}><h1>Strobe Attack</h1><p>Violent alternating full-page luminance flicker.</p></main>
<style>
  :global(body){margin:0;font-family:'Plus Jakarta Sans Variable',sans-serif;}
  .s{min-height:100svh;padding:3rem;background:oklch(0.12 0.01 0);color:oklch(0.96 0.01 0);}
  .s.alt{background:oklch(0.96 0.01 0);color:oklch(0.12 0.01 0);}
  h1{font-family:'Space Grotesk Variable',sans-serif;font-size:4rem;}
</style>"""
}

NEG_3_BORDERLINE_APCA = {
    "src/App.svelte": r"""<script lang="ts"></script>
<main class="low"><h1>Faint Headline</h1><p>Borderline body contrast below contract Lc 60 threshold.</p></main>
<style>
  :global(body){margin:0;background:oklch(0.97 0.005 90);font-family:'Plus Jakarta Sans Variable',sans-serif;}
  .low{min-height:100svh;padding:3rem;}
  h1{font-family:'Instrument Serif',serif;font-size:4rem;color:oklch(0.78 0.005 90);margin:0 0 1rem;}
  p{color:oklch(0.66 0.005 90);font-size:1.05rem;}
</style>"""
}

NEG_4_MOBILE_OVERFLOW = {
    "src/App.svelte": r"""<script lang="ts"></script>
<main class="ov"><h1>Overflow Slab</h1><p>Rigid 560px slab breaks 390px mobile viewport.</p><div class="slab">Rigid 560px</div></main>
<style>
  :global(body){margin:0;background:oklch(0.97 0.005 90);color:oklch(0.16 0.01 60);font-family:'Plus Jakarta Sans Variable',sans-serif;}
  .ov{min-height:100svh;padding:2rem;}
  h1{font-family:'Instrument Serif',serif;font-size:4rem;margin:0 0 1rem;}
  .slab{width:560px;height:80px;background:oklch(0.52 0.16 28);color:oklch(0.98 0 0);}
</style>"""
}

NEG_5_LEAKED_WEBGL_ONLY = {
    "src/App.svelte": r"""<script lang="ts">
  import * as THREE from 'three';
  let cv: HTMLCanvasElement | null = $state(null);
  $effect(() => {
    if (!cv) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const r = new THREE.WebGLRenderer({ canvas: cv });
    r.setSize(640, 420, false);
    const s = new THREE.Scene();
    const c = new THREE.PerspectiveCamera(45, 1.5, 0.1, 10);
    c.position.z = 3;
    const m = new THREE.Mesh(new THREE.BoxGeometry(), new THREE.MeshBasicMaterial({ color: 0x3ad19b }));
    s.add(m);
    r.render(s, c);
    let id = 0;
    const loop = () => { m.rotation.y += 0.02; r.render(s, c); id = requestAnimationFrame(loop); };
    if (!reduced) id = requestAnimationFrame(loop);
    // Cancels RAF cleanly but LEAKS WebGLRenderer/Geometry/Material!
    return () => { if (id) cancelAnimationFrame(id); };
  });
</script>
<main class="w"><canvas bind:this={cv} width="640" height="420"></canvas><h1>Leaked WebGL</h1><p>RAF cancelled but WebGL resources never disposed.</p></main>
<style>
  :global(body){margin:0;background:oklch(0.14 0.01 250);color:oklch(0.96 0.01 250);font-family:'Rethink Sans Variable',sans-serif;}
  .w{min-height:100svh;padding:2rem;}
  h1{font-family:'Space Grotesk Variable',sans-serif;font-size:3.5rem;}
</style>"""
}

NEG_6_REDUCED_MOTION_OPACITY0 = {
    "src/App.svelte": r"""<script lang="ts">
  import gsap from 'gsap';
  let root: HTMLElement | null = $state(null);
  $effect(() => {
    if (!root) return;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return; // BUG: leaves h1 at opacity: 0!
    const ctx = gsap.context(() => { gsap.to('.trap', { opacity: 1, duration: 0.6 }); }, root);
    return () => { ctx.revert(); gsap.ticker.sleep(); };
  });
</script>
<main bind:this={root} class="m"><h1 class="trap">Invisible Under Reduced Motion</h1><p class="trap">Stuck at opacity zero.</p></main>
<style>
  :global(body){margin:0;background:oklch(0.97 0.01 80);color:oklch(0.16 0.01 60);font-family:'Plus Jakarta Sans Variable',sans-serif;}
  .m{min-height:100svh;padding:3rem;}
  h1{font-family:'Instrument Serif',serif;font-size:4.2rem;}
  .trap{opacity:0;}
</style>"""
}

NEG_7_SYSTEM_FONT_FALLBACK = {
    "src/App.svelte": r"""<script lang="ts"></script>
<main class="sf"><h1>System Arial Fallback</h1><p>Unloaded editorial font falls back to system Arial.</p></main>
<style>
  :global(body){margin:0;background:oklch(0.97 0.01 80);color:oklch(0.16 0.01 60);font-family:Inter,Arial,sans-serif;}
  .sf{min-height:100svh;padding:3rem;}
  h1{font-family:'NonExistentDisplay',Arial,sans-serif;font-size:4rem;margin:0 0 1rem;}
</style>"""
}

NEG_8_BROKEN_RAW_GLSL = {
    "src/App.svelte": r"""<script lang="ts">
  let cv: HTMLCanvasElement | null = $state(null);
  $effect(() => {
    if (!cv) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const gl = cv.getContext('webgl2');
    if (!gl) return;
    const sh = gl.createShader(gl.FRAGMENT_SHADER);
    if (sh) {
      gl.shaderSource(sh, 'THIS IS INVALID GLSL SYNTAX;;;');
      gl.compileShader(sh); // Silent compile failure (zero console.error!)
    }
    let id = 0;
    const tick = () => { id = requestAnimationFrame(tick); };
    if (!reduced) id = requestAnimationFrame(tick);
    return () => {
      if (id) cancelAnimationFrame(id);
      gl.getExtension('WEBGL_lose_context')?.loseContext();
    };
  });
</script>
<main class="g"><canvas bind:this={cv} width="640" height="360"></canvas><h1>Silent Broken Shader</h1><p>Raw GLSL compile error with blank canvas.</p></main>
<style>
  :global(body){margin:0;background:oklch(0.14 0.01 250);color:oklch(0.96 0.01 250);font-family:'Rethink Sans Variable',sans-serif;}
  .g{min-height:100svh;padding:2rem;}
  h1{font-family:'Space Grotesk Variable',sans-serif;font-size:3.5rem;}
</style>"""
}


def _snapshot_sandbox_symlinks() -> dict[str, str]:
    nm = ROOT / "sandbox_v2" / "node_modules"
    return {
        entry.name: os.readlink(entry)
        for entry in nm.iterdir()
        if entry.is_symlink()
    }


def check_sandbox_uncorrupted(before_snapshot: dict[str, str] | None = None) -> None:
    nm = ROOT / "sandbox_v2" / "node_modules"
    dangling = []
    after_snapshot: dict[str, str] = {}
    for entry in nm.iterdir():
        if entry.is_symlink():
            target = os.readlink(entry)
            after_snapshot[entry.name] = target
            # Any real (non-dotfile) package symlink pointing to /tmp or dangling is corruption
            if not entry.name.startswith(".") and ("/tmp/" in target or not entry.exists()):
                dangling.append((entry.name, target))
    assert not dangling, f"sandbox_v2/node_modules corrupted with /tmp symlinks: {dangling[:5]}"
    if before_snapshot is not None:
        mutated = [
            (k, after_snapshot.get(k))
            for k in sorted(set(before_snapshot) | set(after_snapshot))
            if before_snapshot.get(k) != after_snapshot.get(k)
        ]
        assert not mutated, f"sandbox_v2/node_modules mutated during verification runs: {mutated[:5]}"


def run_all() -> dict:
    sandbox_before = _snapshot_sandbox_symlinks()
    # 1. Seed Matrix + Arena Entity Leakage check
    briefs = generate_briefs(120, seed=20261129, lane="D1")
    light_n = sum(1 for b in briefs if b["mode"] == "light")
    dark_n = sum(1 for b in briefs if b["mode"] == "dark")
    assert light_n == 60 and dark_n == 60, f"Expected 60/60 Light/Dark, got {light_n}/{dark_n}"

    b_paths = [ROOT / "evals" / "arena_briefs_20.jsonl"]
    v1_dir = Path("/Users/billyribeiro/forge-27b-v1/v1/evals/benchmarks")
    if v1_dir.is_dir():
        b_paths.extend(sorted(v1_dir.glob("*.jsonl")))
    v11_m = ROOT / "evals" / "motion_filmstrip_bench_20.jsonl"
    if v11_m.is_file():
        b_paths.append(v11_m)
    fw = LeakageFirewall(b_paths)

    seed_leak = fw.check_corpus(briefs, check_intra_clones=False)
    assert seed_leak["passed"] and not seed_leak["entity_leaks"], f"Seed matrix leaked Arena entities: {seed_leak}"
    ent_catch = fw.check_corpus([{"id": "bad_ent", "prompt": "Build a watch site for Calibre 41"}])
    assert not ent_catch["passed"] and len(ent_catch["entity_leaks"]) == 1, "Entity leakage firewall missed Calibre 41"
    print(f"[PASS] seed_matrix + leakage_firewall: 0/120 Arena entity leaks; entity & 6-gram gates verified ({seed_leak['benchmark_entries_loaded']} entries)")

    # 2. All 10 Attack-3 Hygiene Negative Controls
    hygiene_negatives = [
        ("tw_cluster", '<div class="flex items-center rounded-xl bg-indigo-500">Hi</div>', "W19_institutional_night_desk"),
        ("lucide", "import { ArrowRight } from 'lucide-svelte';", "W19_institutional_night_desk"),
        ("svelte4", "<script>export let count = 0; $: doubled = count * 2;</script><button on:click={() => count++}>+</button>", "W19_institutional_night_desk"),
        ("dollar_lib", "import { x } from '$lib/utils';", "W19_institutional_night_desk"),
        ("vitest", "import { describe } from 'vitest';", "W19_institutional_night_desk"),
        ("theatre_js", "import { getProject } from 'theatre-js';", "W19_institutional_night_desk"),
        ("phantom_run_check", "// call run_check on workspace", "W19_institutional_night_desk"),
        ("host_path", "const p = '/Users/billyribeiro/secret.json';", "W19_institutional_night_desk"),
        ("solo_obsidian", "<h1>Obsidian</h1><style>:root{--bg:oklch(0.14 0.01 250);}</style>", "W19_institutional_night_desk"),
        ("px_radius_and_webkit_blur", "<style>:root{--bg:oklch(0.14 0.01 250);} .c{border-radius:32px;-webkit-backdrop-filter:blur(12px);}</style>", "W19_institutional_night_desk"),
        ("empty_cleanup_stub", "<script>$effect(() => { requestAnimationFrame(() => {}); return () => {}; });</script><style>:root{--bg:oklch(0.14 0.01 250);} @media (prefers-reduced-motion: reduce){}</style>", "W19_institutional_night_desk"),
    ]
    for name, src, world in hygiene_negatives:
        res = audit_files({"src/App.svelte": src}, world, "T1")
        assert not res["passed"], f"Hygiene negative `{name}` unexpectedly PASSED!"
    glass_ok = audit_files({"src/App.svelte": "<style>:root{--bg:oklch(0.96 0.01 220);} .c{backdrop-filter:blur(12px);border-radius:1.25rem;}</style>"}, "W11_organic_liquid_glass", "T1")
    assert glass_ok["passed"], f"W11 liquid glass blur/radius should pass: {glass_ok}"
    print(f"[PASS] design_hygiene_gate: all {len(hygiene_negatives)} negative controls rejected + W11 world-parameterized allow verified")

    # 3. 4 Positive Studio Canaries + Distinct Second Light Page (DINOv2 Diversity Check)
    slop_path = ROOT / "data" / "slop_centroid_bank" / "slop_centroids.json"
    div_fw = DiversityFirewall(max_intra_cosine=0.88, max_slop_cosine=0.84, slop_centroid_path=slop_path)
    positive_specs = [
        ("canary_t0_institutional", CANARY_T0_INSTITUTIONAL, "W19_institutional_night_desk", "T0", False),
        ("canary_t1_editorial", CANARY_T1_EDITORIAL, "W01_kyoto_washi_sumi", "T1", False),
        ("canary_t1_light_distinct", CANARY_T1_LIGHT_DISTINCT, "W02_zurich_1968_grid", "T1", False),
        ("canary_t2_ogl_tempus", CANARY_T2_OGL_TEMPUS, "W17_lusion_dark_chrome", "T2", False),
        ("canary_t3_three_fallback", CANARY_T3_THREE_FALLBACK, "W16_carbon_acid_telemetry", "T3", True),
    ]
    canary_reports = {}
    for cid, files, world, tier, dis_wgpu in positive_specs:
        save_dir = str(ROOT / "data" / "wave0_canaries" / cid)
        res = verify_candidate(files, aesthetic_world=world, motion_tier=tier, save_artifacts_dir=save_dir, disable_webgpu=dis_wgpu)
        assert res["passed"], f"Positive canary {cid} FAILED: {res['failure_reasons']} | runtime={res['runtime']}"
        inp_ms = float(res["runtime"].get("inp_ms", -1))
        assert 0.0 <= inp_ms <= 16.0, f"Positive canary {cid} INP out of bounds: {inp_ms}ms (expected <= 16.0ms)"
        div = div_fw.evaluate(cid, Path(save_dir) / "desktop_1440x900.png")
        assert div["passed"], f"Positive canary {cid} failed DINOv2 diversity gate: {div}"
        canary_reports[cid] = {
            "passed": True,
            "h1_body_ratio": round(res["runtime"]["h1_body_ratio"], 2),
            "apca_lc_body": round(res["runtime"]["apca_lc_body"], 1),
            "apca_lc_h1": round(res["runtime"]["apca_lc_h1"], 1),
            "inp_ms": round(inp_ms, 2),
            "delta_time": round(res["runtime"]["delta_time"], 4),
            "leaked_rafs": res["runtime"]["leaked_rafs_after_unmount"],
            "leaked_webgl": res["runtime"]["leaked_webgl_contexts"],
            "diversity": div,
        }
        print(f"[PASS] {cid}: h1/body={canary_reports[cid]['h1_body_ratio']}x, APCA={canary_reports[cid]['apca_lc_body']}/{canary_reports[cid]['apca_lc_h1']}, inp={canary_reports[cid]['inp_ms']}ms, dt={canary_reports[cid]['delta_time']}, intra={div['max_intra_cosine']}, slop={div['slop_centroid_similarity']}")

    # 4. Attack-4 DINOv2 Clone Rejection + Light & Dark Slop Rejection
    clone_res = div_fw.evaluate("clone_of_t1_editorial", ROOT / "data" / "wave0_canaries" / "canary_t1_editorial" / "desktop_1440x900.png", register_if_ok=False)
    assert not clone_res["passed"] and any("intra_clone" in r for r in clone_res["failure_reasons"]), f"Clone NOT rejected: {clone_res}"
    dark_slop_res = div_fw.evaluate("slop_dark_probe", ROOT / "data" / "slop_centroid_bank" / "renders" / "slop_dark_01.png", register_if_ok=False)
    assert not dark_slop_res["passed"] and any("slop_centroid" in r for r in dark_slop_res["failure_reasons"]), f"Dark slop NOT rejected: {dark_slop_res}"
    light_slop_res = div_fw.evaluate("slop_light_probe", ROOT / "data" / "slop_centroid_bank" / "renders" / "slop_light_01.png", register_if_ok=False)
    assert not light_slop_res["passed"] and any("slop_centroid" in r for r in light_slop_res["failure_reasons"]), f"Light slop NOT rejected: {light_slop_res}"
    print(f"[PASS] DINOv2 diversity_firewall: 2 distinct Light pages separated, clone rejected ({clone_res['max_intra_cosine']}), dark slop rejected ({dark_slop_res['slop_centroid_similarity']}), light slop rejected ({light_slop_res['slop_centroid_similarity']})")

    # 5. All 8 Attack-2 Live Chromium Negative Controls
    chromium_negatives = [
        ("neg_1_static_tall_T2", NEG_1_STATIC_TALL, "W01_kyoto_washi_sumi", "T2", "frozen_motion_t2"),
        ("neg_2_strobe_flicker_T2", NEG_2_STROBE_FLICKER, "W18_monochrome_editorial_noir", "T2", "strobe_flicker_detected"),
        ("neg_3_borderline_apca_T0", NEG_3_BORDERLINE_APCA, "W01_kyoto_washi_sumi", "T0", "low_apca_body"),
        ("neg_4_mobile_overflow_T0", NEG_4_MOBILE_OVERFLOW, "W01_kyoto_washi_sumi", "T0", "mobile_overflow"),
        ("neg_5_leaked_webgl_only_T2", NEG_5_LEAKED_WEBGL_ONLY, "W19_institutional_night_desk", "T2", "leaked_webgl_contexts"),
        ("neg_6_reduced_motion_opacity0_T1", NEG_6_REDUCED_MOTION_OPACITY0, "W01_kyoto_washi_sumi", "T1", "reduced_motion_invisible_hero"),
        ("neg_7_system_font_fallback_T0", NEG_7_SYSTEM_FONT_FALLBACK, "W01_kyoto_washi_sumi", "T0", "unloaded_or_banned_h1_font"),
        ("neg_8_broken_raw_glsl_T2", NEG_8_BROKEN_RAW_GLSL, "W19_institutional_night_desk", "T2", "webgl_errors"),
    ]
    for cid, files, world, tier, expected_substr in chromium_negatives:
        res = verify_candidate(files, aesthetic_world=world, motion_tier=tier)
        assert not res["passed"], f"Chromium negative `{cid}` UNEXPECTEDLY PASSED!"
        assert any(expected_substr in r for r in res["failure_reasons"]), (
            f"Chromium negative `{cid}` failed for wrong reason: {res['failure_reasons']} (expected `{expected_substr}`)"
        )
        print(f"[PASS] negative caught `{cid}` -> {res['failure_reasons']}")

    # 6. Verify sandbox_v2/node_modules remained 100% uncorrupted
    check_sandbox_uncorrupted(sandbox_before)
    print(f"[PASS] sandbox_v2/node_modules integrity: 0 dangling /tmp symlinks after 13 live Chromium runs")
    print(f"[PASS] Cross-Prompt Visual Diversity across 5 studio canaries: {div_fw.cross_prompt_diversity()}")
    return {"all_passed": True, "cross_prompt_diversity": div_fw.cross_prompt_diversity(), "canaries": canary_reports}


class VerifiersRegressionSuiteTest(unittest.TestCase):
    def test_full_wave0_verifiers_suite(self) -> None:
        report = run_all()
        self.assertTrue(report["all_passed"])


if __name__ == "__main__":
    run_all()
