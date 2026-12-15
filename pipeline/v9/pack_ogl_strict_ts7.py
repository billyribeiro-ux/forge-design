#!/usr/bin/env python3
"""Author & 100% live-verify the Forge-Design-27B v9 Ultra-Strict OGL + T0 Ledger TS7 Pack.

Outputs `/Users/billyribeiro/forge-design-27b/data/release_v9/staging/pack_ogl_strict_ts7.jsonl`
containing 10 genuinely distinct, hand-crafted, zero-clone Svelte 5.60 single-file `src/App.svelte` apps:
  - 8 ultra-strict OGL (`ogl@1.0.11`) WebGL2 shader instruments (`eval_bucket="motion_webgl"`, 4x T2 + 4x T3)
  - 2 ultra-strict T0 Enterprise Data-Table Settlement Ledgers (`eval_bucket="enterprise_editorial"`, T0)
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

REPO_ROOT = Path("/Users/billyribeiro/forge-design-27b")
STAGING_DIR = REPO_ROOT / "data" / "release_v9" / "staging"
OUT_PATH = STAGING_DIR / "pack_ogl_strict_ts7.jsonl"
OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
NODE24 = "/Users/billyribeiro/.local/share/mise/installs/node/24.22.0/bin/node"
PROC_DIR = Path(
    "/Users/billyribeiro/.cache/huggingface/hub/models--Qwen--Qwen3.8-27B/"
    "snapshots/37561816e66b5b9153b1b64c10968c18c1e6f4a0"
)
BENCHMARK_PATHS = [
    REPO_ROOT / "evals" / "canary_10.jsonl",
    REPO_ROOT / "evals" / "arena_briefs_20.jsonl",
    REPO_ROOT / "evals" / "arena_enterprise_20.jsonl",
]
FORBIDDEN_CITIES = (
    "oslo",
    "graz",
    "bergen",
    "antwerp",
    "mashiko",
    "munich",
    "rotterdam",
    "reykjavik",
    "basel",
    "zurich",
)

_OMLX_SP = Path(
    "/Applications/oMLX.app/Contents/Resources/Python/framework-mlx-base/lib/python3.11/site-packages"
)
for _p in (
    str(_OMLX_SP) if _OMLX_SP.is_dir() else "",
    str(REPO_ROOT / "pipeline" / "v9"),
    str(REPO_ROOT / "evals"),
    str(REPO_ROOT / "verifiers"),
    str(REPO_ROOT / "trainer"),
):
    if _p and _p not in sys.path:
        sys.path.insert(0, _p)

from common import (  # noqa: E402
    check_v9_policy,
    cluster_dedup_rows,
    extract_files_from_row,
    row_code_signature,
    shingle_jaccard,
    write_jsonl,
)
from leakage_firewall import LeakageFirewall  # noqa: E402
from run_promotion_suite import SYSTEM_PROMPT  # noqa: E402


def _make_entry(
    rid: str,
    tier: str,
    eval_bucket: str,
    world: str,
    prompt: str,
    think: str,
    svelte_code: str,
) -> tuple[str, dict[str, Any]]:
    row: dict[str, Any] = {
        "id": rid,
        "source": "v9_compact_ts7_mastery",
        "eval_bucket": eval_bucket,
        "interaction_mode": "single_shot",
        "motion_tier": tier,
        "mode": "think",
        "tools": [],
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt.strip()},
            {
                "role": "assistant",
                "reasoning_content": think.strip(),
                "content": f"```svelte\n<!-- src/App.svelte -->\n{svelte_code.strip()}\n```",
            },
        ],
    }
    return world, row


# =============================================================================
# 1. Faroe Trench Acoustic Bathymetry Isolines (T2, W26_midnight_cobalt_blueprint)
# =============================================================================
def build_01_faroe_bathymetry() -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T2 acoustic bathymetry isoline atlas for Torshavn Subsea Survey across the Faroe-Shetland Trench "
        "in Svelte 5.60 + OGL WebGL2 + Native Modern CSS (W26_midnight_cobalt_blueprint). Use aerospace cobalt blueprint "
        "OKLCH tokens, Space Grotesk Variable display, Rethink Sans Variable body, and JetBrains Mono Variable coordinates. "
        "Provide interactive transect preset buttons, a live pointer seabed probe, custom GLSL contour shader with "
        "prefers-reduced-motion static framing, and zero WebGL context leaks."
    )
    think = (
        "W26 cobalt T2 bathymetry: OKLCH APCA>=75, 0/2px, no blur, Space Grotesk/Rethink Sans/JetBrains Mono. "
        "Mount `gl.canvas` into `<div class=\"stage\" bind:this={stageEl}>` (never JSX `ref`). Zero `$state` reads in WebGL `$effect`: sync `presetIdx` to non-reactive `activePresetIdx` in tiny `$effect`, track `ptrX`/`ptrY` via `pointermove`. "
        "`renderer.setSize(w,h)` is `void` (`uRes.value=[w,h]`). Reduced-motion static frame; teardown `cancelAnimationFrame`, `ro.disconnect()`, `removeEventListener`, `WEBGL_lose_context`, `gl.canvas.remove()` (no `.dispose()`)."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const TRANSECTS = [
    ['FT-01', 'Wyville Ridge', '60.18°N 07.42°W', 480, 1290, 0.72, 14, 0.35],
    ['FT-02', 'Bank Channel', '61.24°N 08.15°W', 640, 1620, 1.08, 18, 1.45],
    ['FT-03', 'Nordic Sill', '62.04°N 05.91°W', 390, 1140, 0.54, 11, 2.35]
  ] as const;

  let stageEl = $state<HTMLDivElement | null>(null);
  let presetIdx = $state(0), probeM = $state(912);
  let activePresetIdx = 0, ptrX = 0.5, ptrY = 0.5;
  const active = $derived(TRANSECTS[presetIdx]);

  $effect(() => { activePresetIdx = presetIdx; });

  $effect(() => {
    const host = stageEl;
    if (!host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio, 2), alpha: false, antialias: true }); }
    catch { host.textContent = 'WebGL2 unavailable.'; return; }
    const gl = renderer.gl;
    if (!gl) return;
    gl.canvas.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(gl.canvas);

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uTime,uSlope,uBands,uPhase;uniform vec2 uRes,uPtr;varying vec2 vUv;
void main(){
  vec2 asp=vec2(uRes.x/max(uRes.y,1.),1.),p=(vUv-.5)*asp*1.9,m=(uPtr-.5)*asp*1.9;
  float d=length(p-m),h=.5+.32*sin(p.x*3.1+uPhase+uTime*.42)*cos(p.y*2.4-uTime*.28)+.22*sin((p.x*1.9-p.y*2.7)*uSlope+uTime*.55)+exp(-d*3.4)*.16*sin(d*18.-uTime*2.4);
  float iso=1.-smoothstep(.03,.1,abs(fract(h*uBands)-.5)),maj=1.-smoothstep(.02,.075,abs(fract(h*uBands*.25)-.5));
  vec3 c=mix(vec3(.045,.085,.19),vec3(.1,.22,.44),clamp(h,0.,1.))+vec3(.46,.74,.98)*iso*.38;
  gl_FragColor=vec4(mix(c,vec3(.95,.8,.36),clamp(maj*.68+exp(-abs(d-.14)*32.)*.72,0.,1.)),1.);
}`;

    const c0 = TRANSECTS[activePresetIdx];
    const program = new Program(gl, { vertex, fragment, uniforms: { uTime: { value: 0 }, uSlope: { value: c0[5] }, uBands: { value: c0[6] }, uPhase: { value: c0[7] }, uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] }, uPtr: { value: [ptrX, ptrY] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const draw = (now: number): void => {
      const cfg = TRANSECTS[activePresetIdx];
      program.uniforms.uTime.value = reduced ? 1.85 : (now - t0) * 0.001;
      program.uniforms.uSlope.value = cfg[5]; program.uniforms.uBands.value = cfg[6]; program.uniforms.uPhase.value = cfg[7]; program.uniforms.uPtr.value = [ptrX, ptrY];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(draw);
    };
    const onMove = (ev: PointerEvent): void => {
      const r = host.getBoundingClientRect();
      ptrX = Math.max(0, Math.min(1, (ev.clientX - r.left) / (r.width || 1)));
      ptrY = Math.max(0, Math.min(1, 1 - (ev.clientY - r.top) / (r.height || 1)));
      const cfg = TRANSECTS[activePresetIdx];
      probeM = Math.round(cfg[3] + (cfg[4] - cfg[3]) * (0.5 + 0.45 * Math.sin(ptrX * 4.2 + cfg[7]) * Math.cos(ptrY * 3.1)));
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uRes.value = [w, h]; if (reduced) draw(t0); };

    host.addEventListener('pointermove', onMove); sync();
    const ro = new ResizeObserver(sync); ro.observe(host); draw(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); host.removeEventListener('pointermove', onMove); gl.getExtension('WEBGL_lose_context')?.loseContext(); gl.canvas.remove(); };
  });
</script>

<main class="atlas">
  <div class="stage" bind:this={stageEl}></div>
  <header class="card head">
    <p class="ey">TORSHAVN SUBSEA · FAROE TRENCH</p>
    <h1>Acoustic Bathymetry Isolines</h1>
    <p class="sum">{active[2]} · Probe <strong>{probeM} m</strong> · {active[6]} contours.</p>
  </header>
  <nav class="card dock" aria-label="Survey transects">
    {#each TRANSECTS as t, i (t[0])}<button type="button" class={['pb', presetIdx === i && 'on']} onclick={() => (presetIdx = i)}><span>{t[0]}</span><strong>{t[1]}</strong></button>{/each}
  </nav>
</main>

<style>
  :global(:root) { --bg: oklch(0.145 0.045 256); --pnl: oklch(0.175 0.046 256 / 0.94); --ink: oklch(0.96 0.01 240); --mut: oklch(0.895 0.018 240); --acc: oklch(0.84 0.14 88); --ln: oklch(0.36 0.055 252); }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', sans-serif; }
  .atlas { position: relative; min-height: 100svh; padding: 1.2rem; box-sizing: border-box; display: flex; flex-direction: column; justify-content: space-between; gap: 1rem; overflow: hidden; }
  .stage { position: absolute; inset: 0; }
  .card { position: relative; z-index: 2; background: var(--pnl); border: 1px solid var(--ln); border-radius: 2px; padding: 0.95rem; box-sizing: border-box; }
  .head { width: min(30rem, 100%); border-top: 2px solid var(--acc); }
  .ey, .sum strong, .pb span { font-family: 'JetBrains Mono Variable', monospace; }
  .ey { margin: 0 0 0.25rem; font-size: 0.72rem; font-weight: 600; color: var(--acc); }
  h1 { margin: 0 0 0.28rem; font: 700 clamp(2.25rem, 3.8vw, 3rem)/1.02 'Space Grotesk Variable', sans-serif; }
  .sum { margin: 0; font-size: 0.94rem; color: var(--mut); }
  .sum strong { color: var(--ink); font-variant-numeric: tabular-nums; }
  .dock { align-self: flex-end; width: min(36rem, 100%); display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.45rem; }
  .pb { padding: 0.5rem 0.62rem; border: 1px solid var(--ln); border-radius: 0px; background: oklch(0.205 0.05 256); color: var(--ink); text-align: left; cursor: pointer; display: grid; font-family: inherit; }
  .pb span { font-size: 0.7rem; color: var(--mut); }
  .pb.on { background: var(--acc); border-color: var(--acc); color: oklch(0.14 0.02 256); }
  .pb.on span { color: oklch(0.2 0.03 256); }
  .pb:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  @media (max-width: 700px) { .dock { grid-template-columns: 1fr; } }
</style>"""
    return _make_entry("v9_ogl_strict_01_faroe_bathymetry", "T2", "motion_webgl", "W26_midnight_cobalt_blueprint", prompt, think, code)


# =============================================================================
# 2. Azores Hydrothermal Vent Thermal Plume (T3, W24_cinema_film_grain_vermilion)
# =============================================================================
def build_02_azores_vent_plume() -> tuple[str, dict[str, Any]]:
    prompt = (
        "Create a T3 deep-sea hydrothermal vent thermal plume visualizer for Ponta Delgada Abyssal Observatory "
        "(Mid-Atlantic Azores Ridge) in Svelte 5.60 + OGL WebGL2 + Native Modern CSS (W24_cinema_film_grain_vermilion). "
        "Use 35mm darkroom vermilion OKLCH tokens with zero blur and 0px/2px edges, Fraunces Variable display, "
        "Rethink Sans Variable copy, and JetBrains Mono Variable readouts. Include depth-sensor preset cards, "
        "a pointer-driven GLSL plume shader, reduced-motion static fallback, and zero WebGL context leaks."
    )
    think = (
        "W24 vermilion T3 plume: OKLCH APCA>=75, no blur, 0/2px, Fraunces/Rethink Sans/JetBrains Mono. "
        "Mount `gl.canvas` into `<div class=\"stage\" bind:this={stageEl}>` (never JSX `ref`). Zero `$state` reads in WebGL `$effect`: sync `sensorIdx` to non-reactive `activePresetIdx` via tiny `$effect`, track `ptrX`/`ptrY` on `pointermove`. "
        "`renderer.setSize(w,h)` is `void` (`uRes.value=[w,h]`). Reduced-motion static frame; teardown `cancelAnimationFrame`, `ro.disconnect()`, `removeEventListener`, `WEBGL_lose_context`, `gl.canvas.remove()`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const SENSORS = [
    ['lucky', 'Lucky Strike', 1710, 324, 14.8, 1.15, 0.72],
    ['menez', 'Menez Gwen', 865, 281, 9.4, 0.84, 0.54],
    ['rainbow', 'Rainbow Vent', 2320, 365, 22.6, 1.52, 0.96]
  ] as const;

  let stageEl = $state<HTMLDivElement | null>(null);
  let sensorIdx = $state(2), probeC = $state(318);
  let activePresetIdx = 2, ptrX = 0.52, ptrY = 0.48;
  const cur = $derived(SENSORS[sensorIdx]);

  $effect(() => { activePresetIdx = sensorIdx; });

  $effect(() => {
    const host = stageEl;
    if (!host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio, 2), alpha: false, antialias: true }); }
    catch { host.textContent = 'WebGL2 unavailable.'; return; }
    const gl = renderer.gl;
    if (!gl) return;
    gl.canvas.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(gl.canvas);

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uTime,uTurb,uBuoy;uniform vec2 uRes,uPtr;varying vec2 vUv;
float vn(vec2 p){return .5+.25*sin(p.x*2.1+cos(p.y*2.4))+.25*cos(p.y*2.3-sin(p.x*2.7));}
void main(){
  vec2 asp=vec2(uRes.x/max(uRes.y,1.),1.),p=(vUv-.5)*asp,m=(uPtr-.5)*asp;
  vec2 fl=vec2(p.x*2.4+(m.x-p.x)*.35*(.4+vUv.y),vUv.y*3.-uTime*(.65+uBuoy*.45));
  float n1=vn(fl*uTurb)*.65+vn(fl*uTurb*2.1)*.35,sx=(p.x-(n1-.5)*(.25+vUv.y*.45)-m.x*.25)*(3.5-vUv.y*1.5),st=exp(-sx*sx);
  float ht=clamp(st*(1.15-vUv.y*.6)*(.65+vn(fl*2.4+n1)*.95)+exp(-length(p-m)*5.)*.22,0.,1.);
  vec3 c=mix(mix(vec3(.055,.045,.048),vec3(.72,.17,.09),smoothstep(.08,.42,ht)),vec3(.96,.34,.16),smoothstep(.38,.72,ht));
  gl_FragColor=vec4(mix(c,vec3(.98,.86,.64),smoothstep(.74,.98,ht)),1.);
}`;

    const s0 = SENSORS[activePresetIdx];
    const program = new Program(gl, { vertex, fragment, uniforms: { uTime: { value: 0 }, uTurb: { value: s0[5] }, uBuoy: { value: s0[6] }, uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] }, uPtr: { value: [ptrX, ptrY] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const draw = (now: number): void => {
      const cfg = SENSORS[activePresetIdx];
      program.uniforms.uTime.value = reduced ? 2.1 : (now - t0) * 0.001;
      program.uniforms.uTurb.value = cfg[5]; program.uniforms.uBuoy.value = cfg[6]; program.uniforms.uPtr.value = [ptrX, ptrY];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(draw);
    };
    const onMove = (ev: PointerEvent): void => {
      const b = host.getBoundingClientRect();
      ptrX = Math.max(0, Math.min(1, (ev.clientX - b.left) / (b.width || 1)));
      ptrY = Math.max(0, Math.min(1, 1 - (ev.clientY - b.top) / (b.height || 1)));
      probeC = Math.max(4, Math.round(SENSORS[activePresetIdx][3] * Math.exp(-Math.abs(ptrX - 0.5) * 1.4) * (1.05 - ptrY * 0.55)));
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uRes.value = [w, h]; if (reduced) draw(t0); };

    host.addEventListener('pointermove', onMove); sync();
    const ro = new ResizeObserver(sync); ro.observe(host); draw(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); host.removeEventListener('pointermove', onMove); gl.getExtension('WEBGL_lose_context')?.loseContext(); gl.canvas.remove(); };
  });
</script>

<main class="shell">
  <aside class="rail">
    <div><p class="ey">PONTA DELGADA · AZORES RIDGE</p><h1>Hydrothermal Vent Plume</h1><p class="cp">Orifice <strong>{cur[3]}°C</strong> · Probe <strong>{probeC}°C</strong> · {cur[4]} MW.</p></div>
    <div class="cards" role="radiogroup" aria-label="Depth sensor stations">
      {#each SENSORS as s, i (s[0])}<button type="button" role="radio" aria-checked={sensorIdx === i} class={['sc', sensorIdx === i && 'sel']} onclick={() => (sensorIdx = i)}><span>{s[2]} m · {s[4]} MW</span><strong>{s[1]}</strong></button>{/each}
    </div>
  </aside>
  <div class="view"><div class="stage" bind:this={stageEl}></div></div>
</main>

<style>
  :global(:root) { --bg: oklch(0.125 0.006 25); --srf: oklch(0.165 0.008 25); --ink: oklch(0.955 0.008 70); --mut: oklch(0.875 0.014 66); --acc: oklch(0.66 0.22 26); --hi: oklch(0.87 0.11 52); --ln: oklch(0.32 0.015 26); }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', sans-serif; }
  .shell { min-height: 100svh; padding: 1.1rem; box-sizing: border-box; display: grid; grid-template-columns: minmax(17rem, 22rem) minmax(0, 1fr); gap: 1rem; }
  .rail, .view { border: 1px solid var(--ln); border-radius: 2px; }
  .rail { background: var(--srf); padding: 1rem; box-sizing: border-box; display: flex; flex-direction: column; justify-content: space-between; gap: 1rem; }
  .ey, .sc span, .cp strong { font-family: 'JetBrains Mono Variable', monospace; }
  .ey { margin: 0 0 0.25rem; font-size: 0.72rem; font-weight: 600; color: var(--hi); }
  h1 { margin: 0 0 0.35rem; font: 600 clamp(2.25rem, 3.4vw, 2.85rem)/1.02 'Fraunces Variable', Georgia, serif; }
  .cp { margin: 0; font-size: 0.94rem; color: var(--mut); }
  .cp strong { color: var(--ink); font-variant-numeric: tabular-nums; }
  .cards { display: grid; gap: 0.4rem; }
  .sc { padding: 0.58rem 0.72rem; border: 1px solid var(--ln); border-left: 3px solid transparent; background: oklch(0.135 0.007 25); color: var(--ink); text-align: left; cursor: pointer; display: grid; font-family: inherit; }
  .sc.sel { border-color: var(--acc); border-left-color: var(--acc); background: oklch(0.2 0.025 26); }
  .sc:focus-visible { outline: 2px solid var(--hi); outline-offset: 2px; }
  .sc span { font-size: 0.72rem; color: var(--mut); font-variant-numeric: tabular-nums; }
  .view { position: relative; min-height: 24rem; overflow: hidden; }
  .stage { position: absolute; inset: 0; }
  @media (max-width: 860px) { .shell { grid-template-columns: 1fr; } .view { min-height: 20rem; } }
</style>"""
    return _make_entry("v9_ogl_strict_02_azores_vent_plume", "T3", "motion_webgl", "W24_cinema_film_grain_vermilion", prompt, think, code)


# =============================================================================
# 3. Lofoten Internal Wave Density Field (T2, W26_midnight_cobalt_blueprint)
# =============================================================================
def build_03_lofoten_internal_wave() -> tuple[str, dict[str, Any]]:
    prompt = (
        "Design a T2 stratified internal-wave density field instrument for Svolvaer Ocean Dynamics (Lofoten Basin) "
        "in Svelte 5.60 + OGL WebGL2 + Native Modern CSS (W26_midnight_cobalt_blueprint). Use deep cobalt blueprint "
        "OKLCH tokens, Space Grotesk Variable display, Rethink Sans Variable body, and JetBrains Mono Variable specs. "
        "Include tidal current regime presets, live GLSL pycnocline wave shader with pointer phase perturbation, "
        "reduced-motion static render, and strict zero-leak WebGL teardown."
    )
    think = (
        "W26 cobalt T2 internal wave: OKLCH APCA>=75, 0/2px, no blur, Space Grotesk/Rethink Sans/JetBrains Mono. "
        "Mount `gl.canvas` into `<div class=\"stage\" bind:this={stageEl}>` (never JSX `ref`). Zero `$state` reads in WebGL `$effect`: sync `regimeIdx` to non-reactive `activePresetIdx` in tiny `$effect`, track `ptrX`/`ptrY` on `pointermove`. "
        "`renderer.setSize(w,h)` is `void` (`uRes.value=[w,h]`). Reduced-motion static frame; teardown `cancelAnimationFrame`, `ro.disconnect()`, `removeEventListener`, `WEBGL_lose_context`, `gl.canvas.remove()`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const REGIMES = [
    ['flood', 'Spring Flood', 84, 145, 3.4, 0.92],
    ['neap', 'Neap Slack', 32, 182, 2.1, 0.45],
    ['eddy', 'Lofoten Eddy', 112, 118, 4.6, 1.35],
    ['jet', 'Slope Jet', 96, 160, 3.9, 1.12]
  ] as const;

  let stageEl = $state<HTMLDivElement | null>(null);
  let regimeIdx = $state(0);
  let activePresetIdx = 0, ptrX = 0.5, ptrY = 0.5;
  const sel = $derived(REGIMES[regimeIdx]);

  $effect(() => { activePresetIdx = regimeIdx; });

  $effect(() => {
    const host = stageEl;
    if (!host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio, 2), alpha: false, antialias: true }); }
    catch { host.textContent = 'WebGL2 unavailable.'; return; }
    const gl = renderer.gl;
    if (!gl) return;
    gl.canvas.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(gl.canvas);

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uTime,uFreq,uShear;uniform vec2 uRes,uPtr;varying vec2 vUv;
void main(){
  float asp=uRes.x/max(uRes.y,1.),x=vUv.x*asp;
  float d=vUv.y+sin(x*uFreq-uTime*1.15)*.085*uShear+sin(x*uFreq*1.85+uTime*.78+vUv.y*4.2)*.042+exp(-length((vUv-uPtr)*vec2(asp,1.))*5.2)*.09*sin(uTime*2.2-vUv.x*16.);
  float iso=1.-smoothstep(.025,.085,abs(fract(d*16.)-.5)),dp=(d-.52)*7.5,pyc=exp(-dp*dp);
  vec3 c=mix(mix(vec3(.04,.075,.18),vec3(.09,.21,.44),smoothstep(.1,.6,d)),vec3(.16,.36,.64),smoothstep(.6,.98,d))+vec3(.45,.76,.99)*iso*.42;
  gl_FragColor=vec4(mix(c,vec3(.95,.81,.36),clamp(pyc*.78,0.,1.)),1.);
}`;

    const r0 = REGIMES[activePresetIdx];
    const program = new Program(gl, { vertex, fragment, uniforms: { uTime: { value: 0 }, uFreq: { value: r0[4] }, uShear: { value: r0[5] }, uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] }, uPtr: { value: [ptrX, ptrY] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const step = (now: number): void => {
      const r = REGIMES[activePresetIdx];
      program.uniforms.uTime.value = reduced ? 1.4 : (now - t0) * 0.001;
      program.uniforms.uFreq.value = r[4]; program.uniforms.uShear.value = r[5]; program.uniforms.uPtr.value = [ptrX, ptrY];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(step);
    };
    const onMove = (ev: PointerEvent): void => {
      const b = host.getBoundingClientRect();
      ptrX = Math.max(0, Math.min(1, (ev.clientX - b.left) / (b.width || 1)));
      ptrY = Math.max(0, Math.min(1, 1 - (ev.clientY - b.top) / (b.height || 1)));
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uRes.value = [w, h]; if (reduced) step(t0); };

    host.addEventListener('pointermove', onMove); sync();
    const ro = new ResizeObserver(sync); ro.observe(host); step(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); host.removeEventListener('pointermove', onMove); gl.getExtension('WEBGL_lose_context')?.loseContext(); gl.canvas.remove(); };
  });
</script>

<main class="basin">
  <header class="bar">
    <div><p class="tag">SVOLVAER OCEAN DYNAMICS · LOFOTEN</p><h1>Internal Wave Density Field</h1></div>
    <p class="lead">Pycnocline <span class="num">{sel[3]} m</span> · drift <span class="num">{sel[2]} cm/s</span>.</p>
  </header>
  <section class="frame"><div class="stage" bind:this={stageEl}></div></section>
  <nav class="ribbon" aria-label="Tidal current presets">
    {#each REGIMES as reg, idx (reg[0])}<button type="button" class={['tile', regimeIdx === idx && 'on']} onclick={() => (regimeIdx = idx)}><span class="tn">{reg[1]}</span><span class="ts">{reg[2]} cm/s · {reg[3]} m</span></button>{/each}
  </nav>
</main>

<style>
  :global(:root) { --bg: oklch(0.15 0.045 256); --card: oklch(0.195 0.048 256); --ink: oklch(0.96 0.01 240); --mut: oklch(0.895 0.018 240); --acc: oklch(0.84 0.14 88); --ln: oklch(0.36 0.055 252); --fd: 'Space Grotesk Variable', sans-serif; --fb: 'Rethink Sans Variable', sans-serif; --fm: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  .basin { min-height: 100svh; max-width: 82rem; margin: 0 auto; padding: 1.2rem; box-sizing: border-box; display: grid; grid-template-rows: auto minmax(21rem, 1fr) auto; gap: 0.85rem; }
  .bar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 0.7rem; border-bottom: 1px solid var(--ln); padding-bottom: 0.7rem; }
  .tag, .num, .ts { font-family: var(--fm); }
  .tag { margin: 0 0 0.2rem; font-size: 0.72rem; font-weight: 600; color: var(--acc); }
  h1 { margin: 0; font: 700 clamp(2.25rem, 3.8vw, 3rem)/1.02 var(--fd); }
  .lead { margin: 0; font-size: 0.95rem; color: var(--mut); }
  .num { font-variant-numeric: tabular-nums; color: var(--ink); font-weight: 600; }
  .frame { position: relative; border: 1px solid var(--ln); border-radius: 2px; overflow: hidden; min-height: 21rem; }
  .stage { position: absolute; inset: 0; }
  .ribbon { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.5rem; }
  .tile { padding: 0.62rem 0.75rem; border: 1px solid var(--ln); border-radius: 0px; background: var(--card); color: var(--ink); text-align: left; cursor: pointer; display: grid; font-family: var(--fb); }
  .tile.on { background: var(--acc); border-color: var(--acc); color: oklch(0.14 0.025 256); }
  .tile:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .tn { font-size: 0.9rem; font-weight: 700; }
  .ts { font-size: 0.74rem; font-variant-numeric: tabular-nums; color: var(--mut); }
  .tile.on .ts { color: oklch(0.2 0.03 256); }
  @media (max-width: 760px) { .ribbon { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
</style>"""
    return _make_entry("v9_ogl_strict_03_lofoten_internal_wave", "T2", "motion_webgl", "W26_midnight_cobalt_blueprint", prompt, think, code)


# =============================================================================
# 4. Etna Magma Chamber Thermal Tomography (T3, W24_cinema_film_grain_vermilion)
# =============================================================================
def build_04_etna_magma_tomography() -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 volcanic magma chamber thermal tomography studio for Catania Volcanological Observatory "
        "(Mount Etna) in Svelte 5.60 + OGL WebGL2 + Native Modern CSS (W24_cinema_film_grain_vermilion). "
        "Use darkroom vermilion OKLCH tokens (zero blur, 0px/2px corners), Syne Variable display, "
        "Rethink Sans Variable copy, and JetBrains Mono Variable sensor readouts. Render a GLSL volcanic isotherm "
        "shader paired with borehole presets, live pointer crosshairs, reduced-motion static frame, and clean WebGL disposal."
    )
    think = (
        "W24 vermilion T3 tomography: OKLCH APCA>=75, no blur, 0/2px, Syne/Rethink Sans/JetBrains Mono. "
        "Mount `gl.canvas` into `<div class=\"stage\" bind:this={stageEl}>` (never JSX `ref`). Zero `$state` reads in WebGL `$effect`: sync `holeIdx` to non-reactive `activePresetIdx` in tiny `$effect`, track `ptrX`/`ptrY` on `pointermove`. "
        "`renderer.setSize(w,h)` is `void` (`uRes.value=[w,h]`). Reduced-motion static frame; teardown `cancelAnimationFrame`, `ro.disconnect()`, `removeEventListener`, `WEBGL_lose_context`, `gl.canvas.remove()`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const BOREHOLES = [
    ['ETN-S1', 'Torre Filosofo', 3.4, 1085, 94, 0.24, 0.85],
    ['ETN-E4', 'Valle del Bove', 4.9, 1140, 132, 0.42, 1.18],
    ['ETN-N2', 'Pizzi Deneri', 2.8, 970, 76, 0.16, 0.64]
  ] as const;

  let stageEl = $state<HTMLDivElement | null>(null);
  let holeIdx = $state(1), crossX = $state(54), crossY = $state(48);
  let activePresetIdx = 1, ptrX = 0.54, ptrY = 0.52;
  const hole = $derived(BOREHOLES[holeIdx]);

  $effect(() => { activePresetIdx = holeIdx; });

  $effect(() => {
    const host = stageEl;
    if (!host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio, 2), alpha: false, antialias: true }); }
    catch { host.textContent = 'WebGL2 unavailable.'; return; }
    const gl = renderer.gl;
    if (!gl) return;
    gl.canvas.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(gl.canvas);

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uTime,uBias,uPulse;uniform vec2 uRes,uPtr;varying vec2 vUv;
void main(){
  vec2 asp=vec2(uRes.x/max(uRes.y,1.),1.),p=(vUv-.5)*asp,m=(uPtr-.5)*asp;
  vec2 c1=vec2(-.18+uBias*.28,-.05)+vec2(sin(uTime*uPulse*.6),cos(uTime*uPulse*.45))*.08,c2=vec2(.24-uBias*.22,.08)+vec2(cos(uTime*uPulse*.52),sin(uTime*uPulse*.7))*.09;
  float n=clamp((.24/(length(p-c1)+.19)+.19/(length(p-c2)+.21)+.11*sin(p.x*8.5+uTime*uPulse)*cos(p.y*7.2-uTime*.6)+.16*exp(-length(p-m)*4.5)-.55)*.78,0.,1.);
  float iso=1.-smoothstep(.025,.08,abs(fract(n*11.)-.5)),ret=min(exp(-abs(p.x-m.x)*90.)+exp(-abs(p.y-m.y)*90.),1.);
  vec3 c=mix(mix(vec3(.06,.052,.055),vec3(.32,.09,.07),smoothstep(.05,.35,n)),vec3(.92,.26,.12),smoothstep(.35,.72,n));
  gl_FragColor=vec4(mix(c,vec3(.99,.85,.54),smoothstep(.75,.99,n))+vec3(.96,.72,.48)*iso*.26+vec3(.95,.86,.78)*ret*.28,1.);
}`;

    const s0 = BOREHOLES[activePresetIdx];
    const program = new Program(gl, { vertex, fragment, uniforms: { uTime: { value: 0 }, uBias: { value: s0[5] }, uPulse: { value: s0[6] }, uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] }, uPtr: { value: [ptrX, ptrY] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const loop = (now: number): void => {
      const cfg = BOREHOLES[activePresetIdx];
      program.uniforms.uTime.value = reduced ? 1.65 : (now - t0) * 0.001;
      program.uniforms.uBias.value = cfg[5]; program.uniforms.uPulse.value = cfg[6]; program.uniforms.uPtr.value = [ptrX, ptrY];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(loop);
    };
    const onMove = (ev: PointerEvent): void => {
      const r = host.getBoundingClientRect();
      ptrX = Math.max(0, Math.min(1, (ev.clientX - r.left) / (r.width || 1)));
      ptrY = Math.max(0, Math.min(1, 1 - (ev.clientY - r.top) / (r.height || 1)));
      crossX = Math.round(ptrX * 100); crossY = Math.round((1 - ptrY) * 100);
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uRes.value = [w, h]; if (reduced) loop(t0); };

    host.addEventListener('pointermove', onMove); sync();
    const ro = new ResizeObserver(sync); ro.observe(host); loop(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); host.removeEventListener('pointermove', onMove); gl.getExtension('WEBGL_lose_context')?.loseContext(); gl.canvas.remove(); };
  });
</script>

<main class="tomo">
  <div class="stage" bind:this={stageEl}></div>
  <div class="cross" aria-hidden="true" style={`left:${crossX}%;top:${crossY}%`}></div>
  <aside class="sb">
    <p class="ey">CATANIA VOLCANOLOGY · MOUNT ETNA</p>
    <h1>Magma Chamber Tomography</h1>
    <p class="desc">{hole[2].toFixed(1)} km · {hole[3]}°C · {hole[4]} MPa · Reticle {crossX}/{crossY}%.</p>
    <div class="holes" role="group" aria-label="Borehole presets">
      {#each BOREHOLES as b, i (b[0])}<button type="button" class={['hb', holeIdx === i && 'on']} onclick={() => (holeIdx = i)}><span>{b[0]}</span><strong>{b[1]}</strong></button>{/each}
    </div>
  </aside>
</main>

<style>
  :global(:root) { --bg: oklch(0.125 0.006 25); --pnl: oklch(0.155 0.009 25 / 0.93); --ink: oklch(0.955 0.008 70); --mut: oklch(0.875 0.012 68); --acc: oklch(0.66 0.22 26); --hi: oklch(0.88 0.12 45); --ln: oklch(0.34 0.018 26); }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', sans-serif; }
  .tomo { position: relative; min-height: 100svh; padding: 1.15rem; box-sizing: border-box; display: flex; align-items: flex-end; overflow: hidden; }
  .stage { position: absolute; inset: 0; }
  .cross { position: absolute; z-index: 1; width: 1.4rem; height: 1.4rem; margin: -0.7rem 0 0 -0.7rem; border: 1px solid var(--hi); pointer-events: none; }
  .sb { position: relative; z-index: 2; width: min(25rem, 100%); background: var(--pnl); border: 1px solid var(--ln); border-left: 3px solid var(--acc); border-radius: 2px; padding: 1rem; box-sizing: border-box; display: grid; gap: 0.6rem; }
  .ey, .hb span { font-family: 'JetBrains Mono Variable', monospace; }
  .ey { margin: 0; font-size: 0.72rem; font-weight: 600; color: var(--hi); }
  h1 { margin: 0; font: 700 clamp(2.2rem, 3.6vw, 2.85rem)/1.02 'Syne Variable', sans-serif; }
  .desc { margin: 0; font-size: 0.92rem; font-variant-numeric: tabular-nums; color: var(--mut); }
  .holes { display: grid; gap: 0.36rem; }
  .hb { padding: 0.5rem 0.65rem; border: 1px solid var(--ln); background: oklch(0.185 0.01 25); color: var(--ink); cursor: pointer; display: flex; justify-content: space-between; font-family: inherit; }
  .hb span { font-size: 0.72rem; color: var(--mut); }
  .hb.on { background: var(--acc); border-color: var(--acc); color: oklch(0.11 0.008 25); }
  .hb.on span { color: oklch(0.16 0.012 25); }
  .hb:focus-visible { outline: 2px solid var(--hi); outline-offset: 2px; }
</style>"""
    return _make_entry("v9_ogl_strict_04_etna_magma_tomography", "T3", "motion_webgl", "W24_cinema_film_grain_vermilion", prompt, think, code)


# =============================================================================
# 5. Svalbard Permafrost Ground-Penetrating Radar (T2, W20_phosphor_optical_lab)
# =============================================================================
def build_05_svalbard_permafrost_gpr() -> tuple[str, dict[str, Any]]:
    prompt = (
        "Create a T2 ground-penetrating radar permafrost profiler for Longyearbyen Cryosphere Lab (Svalbard) "
        "in Svelte 5.60 + OGL WebGL2 + Native Modern CSS (W20_phosphor_optical_lab). Use phosphor optical lab "
        "OKLCH tokens (no blur, 0px/2px corners), Space Grotesk Variable display, Rethink Sans Variable copy, "
        "and JetBrains Mono Variable radar specs. Include antenna frequency band buttons (25 / 50 / 100 / 200 MHz), "
        "a live GLSL radar reflection shader, dielectric strata breakdown, and zero WebGL context leaks."
    )
    think = (
        "W20 phosphor T2 GPR: OKLCH APCA>=75, no blur, 0/2px, Space Grotesk/Rethink Sans/JetBrains Mono. "
        "Mount `gl.canvas` into `<div class=\"stage\" bind:this={stageEl}>` (never JSX `ref`). Zero `$state` reads in WebGL `$effect`: sync `bandIdx` to non-reactive `activePresetIdx` in tiny `$effect`, track `ptrX`/`ptrY` on `pointermove`. "
        "`renderer.setSize(w,h)` is `void` (`uRes.value=[w,h]`). Reduced-motion static frame; teardown `cancelAnimationFrame`, `ro.disconnect()`, `removeEventListener`, `WEBGL_lose_context`, `gl.canvas.remove()`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const BANDS = [
    [25, 42, 38, 5.5, 0.45, 'Bedrock'],
    [50, 28, 20, 8.5, 0.65, 'Ice Wedge'],
    [100, 15, 10, 13.0, 0.85, 'Thaw Table'],
    [200, 6.5, 5, 19.5, 1.05, 'Active Silt']
  ] as const;

  let stageEl = $state<HTMLDivElement | null>(null);
  let bandIdx = $state(1);
  let activePresetIdx = 1, ptrX = 0.5, ptrY = 0.5;
  const band = $derived(BANDS[bandIdx]);

  $effect(() => { activePresetIdx = bandIdx; });

  $effect(() => {
    const host = stageEl;
    if (!host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio, 2), alpha: false, antialias: true }); }
    catch { host.textContent = 'WebGL2 unavailable.'; return; }
    const gl = renderer.gl;
    if (!gl) return;
    gl.canvas.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(gl.canvas);

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uTime,uFreq,uClut;uniform vec2 uRes,uPtr;varying vec2 vUv;
void main(){
  float x=vUv.x+uTime*.14,y=1.-vUv.y,h1=.24+.03*sin(x*7.),h2=.56+.05*sin(x*4.5+1.2),h3=.82+.04*cos(x*3.1);
  float d1=(y-h1)*26.,d2=(y-h2)*22.,d3=(y-h3)*18.,e=exp(-d1*d1)*sin((y-h1)*uFreq*11.)+exp(-d2*d2)*sin((y-h2)*uFreq*9.)*.95+exp(-d3*d3)*sin((y-h3)*uFreq*7.)*.8;
  float dx=(vUv.x-uPtr.x)*(uRes.x/max(uRes.y,1.)),ap=1.-uPtr.y,hy=sqrt(ap*ap+dx*dx*.65),dh=(y-hy)*24.;
  float sig=abs(e+exp(-dh*dh)*cos((y-hy)*uFreq*8.)*.9+sin(x*34.+y*uFreq*6.)*.16*uClut)*1.25;
  vec3 c=mix(vec3(.03,.068,.055),vec3(.11,.44,.31),clamp(sig*.75,0.,1.));
  gl_FragColor=vec4(mix(mix(c,vec3(.42,.95,.64),smoothstep(.3,.85,sig+exp(-abs(fract(vUv.x-uTime*.18)-.5)*40.)*.35)),vec3(.86,.99,.88),smoothstep(.85,1.35,sig)),1.);
}`;

    const b0 = BANDS[activePresetIdx];
    const program = new Program(gl, { vertex, fragment, uniforms: { uTime: { value: 0 }, uFreq: { value: b0[3] }, uClut: { value: b0[4] }, uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] }, uPtr: { value: [ptrX, ptrY] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const frame = (now: number): void => {
      const cfg = BANDS[activePresetIdx];
      program.uniforms.uTime.value = reduced ? 1.5 : (now - t0) * 0.001;
      program.uniforms.uFreq.value = cfg[3]; program.uniforms.uClut.value = cfg[4]; program.uniforms.uPtr.value = [ptrX, ptrY];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(frame);
    };
    const onMove = (ev: PointerEvent): void => {
      const r = host.getBoundingClientRect();
      ptrX = Math.max(0, Math.min(1, (ev.clientX - r.left) / (r.width || 1)));
      ptrY = Math.max(0, Math.min(1, 1 - (ev.clientY - r.top) / (r.height || 1)));
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uRes.value = [w, h]; if (reduced) frame(t0); };

    host.addEventListener('pointermove', onMove); sync();
    const ro = new ResizeObserver(sync); ro.observe(host); frame(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); host.removeEventListener('pointermove', onMove); gl.getExtension('WEBGL_lose_context')?.loseContext(); gl.canvas.remove(); };
  });
</script>

<main class="gpr">
  <header class="mast">
    <div><p class="ey">LONGYEARBYEN LAB · SVALBARD 78.2°N</p><h1>Permafrost GPR Profiler</h1><p class="note">{band[5]} · Reach <strong>{band[1]} m</strong> · Res <strong>{band[2]} cm</strong>.</p></div>
    <div class="bands" role="tablist" aria-label="Antenna frequency bands">
      {#each BANDS as b, i (b[0])}<button type="button" role="tab" aria-selected={bandIdx === i} class={['bb', bandIdx === i && 'on']} onclick={() => (bandIdx = i)}>{b[0]} MHz</button>{/each}
    </div>
  </header>
  <section class="rbox"><div class="stage" bind:this={stageEl}></div></section>
</main>

<style>
  :global(:root) { --bg: oklch(0.13 0.014 165); --srf: oklch(0.175 0.018 165); --ink: oklch(0.945 0.03 150); --mut: oklch(0.895 0.025 152); --acc: oklch(0.82 0.19 148); --ln: oklch(0.32 0.035 160); }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', sans-serif; }
  .gpr { min-height: 100svh; max-width: 82rem; margin: 0 auto; padding: 1.15rem; box-sizing: border-box; display: grid; grid-template-rows: auto 1fr; gap: 0.9rem; }
  .mast { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 0.7rem; border-bottom: 1px solid var(--ln); padding-bottom: 0.7rem; }
  .ey, .bb, .note strong { font-family: 'JetBrains Mono Variable', monospace; }
  .ey { margin: 0 0 0.2rem; font-size: 0.72rem; font-weight: 600; color: var(--acc); }
  h1 { margin: 0 0 0.2rem; font: 700 clamp(2.2rem, 3.8vw, 3rem)/1.02 'Space Grotesk Variable', sans-serif; }
  .note { margin: 0; font-size: 0.94rem; color: var(--mut); }
  .note strong { color: var(--ink); font-variant-numeric: tabular-nums; }
  .bands { display: flex; flex-wrap: wrap; gap: 0.38rem; }
  .bb { padding: 0.44rem 0.7rem; border: 1px solid var(--ln); border-radius: 2px; background: var(--srf); color: var(--ink); font-size: 0.78rem; font-weight: 600; cursor: pointer; }
  .bb.on { background: var(--acc); border-color: var(--acc); color: oklch(0.13 0.015 165); }
  .bb:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .rbox { position: relative; min-height: 23rem; border: 1px solid var(--ln); border-radius: 2px; overflow: hidden; }
  .stage { position: absolute; inset: 0; }
</style>"""
    return _make_entry("v9_ogl_strict_05_svalbard_permafrost_gpr", "T2", "motion_webgl", "W20_phosphor_optical_lab", prompt, think, code)


# =============================================================================
# 6. Mariana Trench Piezo-Acoustic Sonar Field (T3, W16_carbon_acid_telemetry)
# =============================================================================
def build_06_mariana_sonar_field() -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T3 piezo-acoustic radial sonar interference console for Guam Hadal Telemetry Station "
        "(Mariana Trench) in Svelte 5.60 + OGL WebGL2 + Native Modern CSS (W16_carbon_acid_telemetry). "
        "Use carbon and acid-lime OKLCH tokens (no blur, 0px/2px corners), Syne Variable display, "
        "Space Grotesk Variable body, and JetBrains Mono Variable readouts. Add depth-range buttons, "
        "a GLSL radial sonar interference shader reacting to pointer bearing, reduced-motion static frame, "
        "and strict zero-leak WebGL teardown."
    )
    think = (
        "W16 carbon-acid T3 sonar: OKLCH APCA>=75, no blur, 0/2px, Syne/Space Grotesk/JetBrains Mono. "
        "Mount `gl.canvas` into `<div class=\"stage\" bind:this={stageEl}>` (never JSX `ref`). Zero `$state` reads in WebGL `$effect`: sync `rangeIdx` to non-reactive `activePresetIdx` in tiny `$effect`, track `ptrX`/`ptrY` on `pointermove`. "
        "`renderer.setSize(w,h)` is `void` (`uRes.value=[w,h]`). Reduced-motion static frame; teardown `cancelAnimationFrame`, `ro.disconnect()`, `removeEventListener`, `WEBGL_lose_context`, `gl.canvas.remove()`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const GATES = [
    ['g6', '6,000 m Abyssal', 6000, 608, 12.0, 1.2],
    ['g8', '8,450 m Sirena', 8450, 856, 17.0, 1.65],
    ['g10', '10,920 m Hadal', 10920, 1106, 23.0, 2.15]
  ] as const;

  let stageEl = $state<HTMLDivElement | null>(null);
  let rangeIdx = $state(2);
  let activePresetIdx = 2, ptrX = 0.5, ptrY = 0.5;
  const gate = $derived(GATES[rangeIdx]);

  $effect(() => { activePresetIdx = rangeIdx; });

  $effect(() => {
    const host = stageEl;
    if (!host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio, 2), alpha: false, antialias: true }); }
    catch { host.textContent = 'WebGL2 unavailable.'; return; }
    const gl = renderer.gl;
    if (!gl) return;
    gl.canvas.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(gl.canvas);

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uTime,uRings,uPing;uniform vec2 uRes,uPtr;varying vec2 vUv;
void main(){
  vec2 asp=vec2(uRes.x/max(uRes.y,1.),1.),p=(vUv-.5)*asp,m=(uPtr-.5)*asp;
  float r0=length(p),r1=length(p-m*.55),r2=length(p+m*.42);
  float itf=.5+.5*clamp(sin(r1*uRings-uTime*uPing*2.2)*exp(-r1*1.45)+sin(r2*uRings*.82-uTime*uPing*1.85)*exp(-r2*1.65),-1.,1.);
  float sw=exp(-mod(atan(p.y,p.x)-uTime*1.05+6.28318,6.28318)*2.8)*smoothstep(.68,.04,r0);
  float rt=(1.-smoothstep(.004,.012,abs(fract(r0*6.)-.5)))*.22;
  vec3 c=mix(vec3(.052,.058,.048),vec3(.16,.25,.11),smoothstep(.35,.82,itf));
  gl_FragColor=vec4(c+vec3(.79,.96,.22)*(pow(itf,3.)*.62+sw*.65+rt),1.);
}`;

    const g0 = GATES[activePresetIdx];
    const program = new Program(gl, { vertex, fragment, uniforms: { uTime: { value: 0 }, uRings: { value: g0[4] }, uPing: { value: g0[5] }, uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] }, uPtr: { value: [ptrX, ptrY] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const tick = (now: number): void => {
      const cfg = GATES[activePresetIdx];
      program.uniforms.uTime.value = reduced ? 1.25 : (now - t0) * 0.001;
      program.uniforms.uRings.value = cfg[4]; program.uniforms.uPing.value = cfg[5]; program.uniforms.uPtr.value = [ptrX, ptrY];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(tick);
    };
    const onMove = (ev: PointerEvent): void => {
      const r = host.getBoundingClientRect();
      ptrX = Math.max(0, Math.min(1, (ev.clientX - r.left) / (r.width || 1)));
      ptrY = Math.max(0, Math.min(1, 1 - (ev.clientY - r.top) / (r.height || 1)));
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uRes.value = [w, h]; if (reduced) tick(t0); };

    host.addEventListener('pointermove', onMove); sync();
    const ro = new ResizeObserver(sync); ro.observe(host); tick(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); host.removeEventListener('pointermove', onMove); gl.getExtension('WEBGL_lose_context')?.loseContext(); gl.canvas.remove(); };
  });
</script>

<main class="sonar">
  <section class="grid">
    <div class="scope"><div class="stage" bind:this={stageEl}></div></div>
    <aside class="con">
      <p class="b">GUAM HADAL STATION · PIEZO ARRAY</p>
      <h1>Mariana Piezo Sonar</h1>
      <p class="lead">{gate[2].toLocaleString()} m · {gate[3]} bar · {gate[5].toFixed(2)} Hz sweep.</p>
      <div class="rng" role="group" aria-label="Depth range presets">
        {#each GATES as g, i (g[0])}<button type="button" class={['rb', rangeIdx === i && 'on']} onclick={() => (rangeIdx = i)}><strong>{g[1]}</strong><span>{g[5].toFixed(2)} Hz</span></button>{/each}
      </div>
    </aside>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.13 0.008 110); --srf: oklch(0.175 0.01 110); --ink: oklch(0.96 0.006 105); --mut: oklch(0.875 0.012 108); --acc: oklch(0.88 0.24 126); --ln: oklch(0.31 0.018 112); }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Space Grotesk Variable', sans-serif; }
  .sonar { min-height: 100svh; max-width: 84rem; margin: 0 auto; padding: 1.1rem; box-sizing: border-box; display: grid; }
  .b, .rb span { font-family: 'JetBrains Mono Variable', monospace; }
  .grid { display: grid; grid-template-columns: minmax(0, 1.45fr) minmax(17rem, 0.75fr); gap: 0.9rem; }
  .scope, .con { border: 1px solid var(--ln); border-radius: 2px; }
  .scope { position: relative; min-height: 24rem; overflow: hidden; }
  .stage { position: absolute; inset: 0; }
  .con { background: var(--srf); padding: 1rem; box-sizing: border-box; display: flex; flex-direction: column; justify-content: space-between; gap: 0.8rem; }
  .b { margin: 0; font-size: 0.72rem; font-weight: 600; color: var(--acc); }
  h1 { margin: 0; font: 700 clamp(2.25rem, 3.6vw, 2.9rem)/1.02 'Syne Variable', sans-serif; }
  .lead { margin: 0; font-size: 0.94rem; font-variant-numeric: tabular-nums; color: var(--mut); }
  .rng { display: grid; gap: 0.4rem; }
  .rb { padding: 0.54rem 0.7rem; border: 1px solid var(--ln); background: oklch(0.145 0.008 110); color: var(--ink); cursor: pointer; display: flex; justify-content: space-between; font-family: inherit; }
  .rb span { font-size: 0.74rem; color: var(--mut); font-variant-numeric: tabular-nums; }
  .rb.on { background: var(--acc); border-color: var(--acc); color: oklch(0.12 0.01 110); }
  .rb.on span { color: oklch(0.16 0.015 110); }
  .rb:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  @media (max-width: 860px) { .grid { grid-template-columns: 1fr; } .scope { min-height: 19rem; } }
</style>"""
    return _make_entry("v9_ogl_strict_06_mariana_sonar_field", "T3", "motion_webgl", "W16_carbon_acid_telemetry", prompt, think, code)


# =============================================================================
# 7. Skagerrak Salinity Front Ocean Model (T2, W26_midnight_cobalt_blueprint)
# =============================================================================
def build_07_skagerrak_salinity_front() -> tuple[str, dict[str, Any]]:
    prompt = (
        "Design a T2 estuarine salinity-front ocean advection model for Gothenburg Hydrographic Desk (Skagerrak Strait) "
        "in Svelte 5.60 + OGL WebGL2 + Native Modern CSS (W26_midnight_cobalt_blueprint). Use aerospace cobalt blueprint "
        "OKLCH tokens (no blur, 0px/2px corners), Archivo Variable display, Rethink Sans Variable body, and "
        "JetBrains Mono Variable readouts. Include seasonal inflow presets, a GLSL advection-contour shader with "
        "salinity PSU scale bar, reduced-motion static fallback, and zero WebGL context leaks."
    )
    think = (
        "W26 cobalt T2 salinity front: OKLCH APCA>=75, no blur, 0/2px, Archivo/Rethink Sans/JetBrains Mono. "
        "Mount `gl.canvas` into `<div class=\"stage\" bind:this={stageEl}>` (never JSX `ref`). Zero `$state` reads in WebGL `$effect`: sync `seasonIdx` to non-reactive `activePresetIdx` in tiny `$effect`, track `ptrX`/`ptrY` on `pointermove`. "
        "`renderer.setSize(w,h)` is `void` (`uRes.value=[w,h]`). Reduced-motion static frame; teardown `cancelAnimationFrame`, `ro.disconnect()`, `removeEventListener`, `WEBGL_lose_context`, `gl.canvas.remove()`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const SEASONS = [
    ['winter', 'Winter Mixing', 21.4, 34.8, 0.65, 2.2],
    ['spring', 'Spring Melt', 16.8, 34.2, 1.18, 3.4],
    ['summer', 'Summer Strat.', 19.2, 33.9, 0.48, 1.7],
    ['autumn', 'Autumn Gale', 24.1, 35.1, 1.42, 4.1]
  ] as const;
  const TICKS = ['16 PSU', '21 PSU', '26 PSU', '31 PSU', '35 PSU'] as const;

  let stageEl = $state<HTMLDivElement | null>(null);
  let seasonIdx = $state(1);
  let activePresetIdx = 1, ptrX = 0.5, ptrY = 0.5;
  const season = $derived(SEASONS[seasonIdx]);

  $effect(() => { activePresetIdx = seasonIdx; });

  $effect(() => {
    const host = stageEl;
    if (!host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio, 2), alpha: false, antialias: true }); }
    catch { host.textContent = 'WebGL2 unavailable.'; return; }
    const gl = renderer.gl;
    if (!gl) return;
    gl.canvas.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(gl.canvas);

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uTime,uAdv,uCurl;uniform vec2 uRes,uPtr;varying vec2 vUv;
void main(){
  vec2 asp=vec2(uRes.x/max(uRes.y,1.),1.),p=(vUv-.5)*asp,m=(uPtr-.5)*asp;
  float t=uTime*(.45+uAdv*.35);
  vec2 q=p+vec2(.16*sin(p.y*uCurl+t)+.08*cos((p.x+p.y)*5.-t*1.3),.14*cos(p.x*uCurl-t*.85));
  float fr=smoothstep(-.55,.55,q.x*.85+q.y*.42+exp(-length(p-m)*4.2)*.22*sin(length(p-m)*14.-uTime*2.1));
  float iso=1.-smoothstep(.02,.075,abs(fract(fr*12.)-.5)),df=(fr-.5)*9.,bd=exp(-df*df);
  vec3 c=mix(vec3(.06,.18,.32),vec3(.05,.09,.24),fr)+vec3(.32,.68,.94)*iso*.44;
  gl_FragColor=vec4(mix(c,vec3(.94,.82,.38),clamp(bd*.62,0.,1.)),1.);
}`;

    const s0 = SEASONS[activePresetIdx];
    const program = new Program(gl, { vertex, fragment, uniforms: { uTime: { value: 0 }, uAdv: { value: s0[4] }, uCurl: { value: s0[5] }, uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] }, uPtr: { value: [ptrX, ptrY] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const draw = (now: number): void => {
      const cfg = SEASONS[activePresetIdx];
      program.uniforms.uTime.value = reduced ? 1.9 : (now - t0) * 0.001;
      program.uniforms.uAdv.value = cfg[4]; program.uniforms.uCurl.value = cfg[5]; program.uniforms.uPtr.value = [ptrX, ptrY];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(draw);
    };
    const onMove = (ev: PointerEvent): void => {
      const r = host.getBoundingClientRect();
      ptrX = Math.max(0, Math.min(1, (ev.clientX - r.left) / (r.width || 1)));
      ptrY = Math.max(0, Math.min(1, 1 - (ev.clientY - r.top) / (r.height || 1)));
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uRes.value = [w, h]; if (reduced) draw(t0); };

    host.addEventListener('pointermove', onMove); sync();
    const ro = new ResizeObserver(sync); ro.observe(host); draw(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); host.removeEventListener('pointermove', onMove); gl.getExtension('WEBGL_lose_context')?.loseContext(); gl.canvas.remove(); };
  });
</script>

<main class="strait">
  <div class="stage" bind:this={stageEl}></div>
  <aside class="lg"><span>57.82°N 10.64°E</span><strong>Δ {(season[3] - season[2]).toFixed(1)} PSU</strong></aside>
  <section class="sheet">
    <p class="ey">GOTHENBURG HYDROGRAPHY · SKAGERRAK</p>
    <h1>Salinity Front Advection</h1>
    <p class="desc">Baltic <span class="m">{season[2]} PSU</span> shearing against Atlantic <span class="m">{season[3]} PSU</span>.</p>
    <div class="seasons" role="group" aria-label="Seasonal presets">
      {#each SEASONS as s, i (s[0])}<button type="button" class={['sb', seasonIdx === i && 'on']} onclick={() => (seasonIdx = i)}>{s[1]}</button>{/each}
    </div>
    <ol class="scale">{#each TICKS as t (t)}<li>{t}</li>{/each}</ol>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.15 0.045 256); --pnl: oklch(0.18 0.048 256 / 0.94); --ink: oklch(0.96 0.01 240); --mut: oklch(0.895 0.018 240); --acc: oklch(0.84 0.14 88); --ln: oklch(0.36 0.055 252); --fd: 'Archivo Variable', sans-serif; --fb: 'Rethink Sans Variable', sans-serif; --fm: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  .strait { position: relative; min-height: 100svh; padding: 1.2rem; box-sizing: border-box; display: flex; flex-direction: column; justify-content: flex-end; overflow: hidden; }
  .stage { position: absolute; inset: 0; }
  .lg, .sheet { position: relative; z-index: 2; background: var(--pnl); border: 1px solid var(--ln); box-sizing: border-box; }
  .lg { position: absolute; top: 1.1rem; right: 1.1rem; padding: 0.45rem 0.65rem; display: grid; text-align: right; font: 600 0.74rem/1.2 var(--fm); font-variant-numeric: tabular-nums; color: var(--mut); }
  .lg strong, .ey { color: var(--acc); }
  .sheet { width: min(33rem, 100%); border-top: 3px solid var(--acc); border-radius: 2px; padding: 1rem; display: grid; gap: 0.65rem; }
  .ey, .m, .sb, .scale { font-family: var(--fm); }
  .ey { margin: 0; font-size: 0.72rem; font-weight: 600; }
  h1 { margin: 0; font: 700 clamp(2.25rem, 3.8vw, 3rem)/1.02 var(--fd); }
  .desc { margin: 0; font-size: 0.94rem; color: var(--mut); }
  .m { font-variant-numeric: tabular-nums; color: var(--ink); font-weight: 600; }
  .seasons { display: flex; flex-wrap: wrap; gap: 0.38rem; }
  .sb { padding: 0.42rem 0.68rem; border: 1px solid var(--ln); border-radius: 0px; background: oklch(0.21 0.05 256); color: var(--ink); font-size: 0.78rem; font-weight: 600; cursor: pointer; }
  .sb.on { background: var(--acc); border-color: var(--acc); color: oklch(0.14 0.025 256); }
  .sb:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .scale { list-style: none; margin: 0; padding: 0.45rem 0 0; border-top: 1px solid var(--ln); display: flex; justify-content: space-between; font-size: 0.7rem; color: var(--mut); }
</style>"""
    return _make_entry("v9_ogl_strict_07_skagerrak_salinity_front", "T2", "motion_webgl", "W26_midnight_cobalt_blueprint", prompt, think, code)


# =============================================================================
# 8. Kamchatka Caldera Fumarole Convection (T3, W24_cinema_film_grain_vermilion)
# =============================================================================
def build_08_kamchatka_fumarole_convection() -> tuple[str, dict[str, Any]]:
    prompt = (
        "Create a T3 volcanic caldera fumarole convection studio for Petropavlovsk Geothermal Survey (Mutnovsky, Kamchatka) "
        "in Svelte 5.60 + OGL WebGL2 + Native Modern CSS (W24_cinema_film_grain_vermilion). Use 35mm darkroom vermilion "
        "OKLCH tokens (no blur, 0px/2px corners), Fraunces Variable display, Rethink Sans Variable copy, and "
        "JetBrains Mono Variable telemetry. Provide a GLSL buoyant convection plume shader, vent-zone selector pills, "
        "pointer heat probe, buoyancy slider, reduced-motion static render, and strict zero-leak WebGL teardown."
    )
    think = (
        "W24 vermilion T3 fumarole convection: OKLCH APCA>=75, no blur, 0/2px, Fraunces/Rethink Sans/JetBrains Mono. "
        "Mount `gl.canvas` into `<div class=\"stage\" bind:this={stageEl}>` (never JSX `ref`). Zero `$state` reads in WebGL `$effect`: sync `zoneIdx`/`updraft` to non-reactive `activePresetIdx`/`activeUpdraft` in tiny `$effect`, track `ptrX`/`ptrY` on `pointermove`. "
        "`renderer.setSize(w,h)` is `void` (`uRes.value=[w,h]`). Reduced-motion static frame; teardown `cancelAnimationFrame`, `ro.disconnect()`, `removeEventListener`, `WEBGL_lose_context`, `gl.canvas.remove()`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const ZONES = [
    ['donnoe', 'Donnoe Field', 412, 190, 2.3, 0.85],
    ['funnel', 'Active Funnel', 548, 340, 3.1, 1.15],
    ['rim', 'Upper Rim', 296, 115, 1.8, 0.68]
  ] as const;

  let stageEl = $state<HTMLDivElement | null>(null);
  let zoneIdx = $state(1), updraft = $state(1.15), probeC = $state(462);
  let activePresetIdx = 1, activeUpdraft = 1.15, ptrX = 0.5, ptrY = 0.45;
  const zone = $derived(ZONES[zoneIdx]);

  $effect(() => { activePresetIdx = zoneIdx; activeUpdraft = updraft; });

  $effect(() => {
    const host = stageEl;
    if (!host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio, 2), alpha: false, antialias: true }); }
    catch { host.textContent = 'WebGL2 unavailable.'; return; }
    const gl = renderer.gl;
    if (!gl) return;
    gl.canvas.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(gl.canvas);

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uTime,uSwirl,uDens,uUp;uniform vec2 uRes,uPtr;varying vec2 vUv;
float gyr(vec3 p){return dot(sin(p),cos(p.yzx));}
void main(){
  vec2 asp=vec2(uRes.x/max(uRes.y,1.),1.),p=(vUv-.5)*asp,m=(uPtr-.5)*asp;
  float t=uTime*.55*uUp;
  vec3 pos=vec3(p*(2.6+uSwirl*.45),t*.65)-vec3(0.,t*1.1,0.);
  float g1=gyr(pos),g2=gyr(pos*2.1+vec3(g1*.9,-t*.8,.4)),fx=(p.x-m.x*.35)*(2.2-vUv.y*.9),fn=exp(-fx*fx);
  float th=clamp(clamp((.5+.35*g1+.25*g2)*uDens,0.,1.4)*(.45+fn*.85)*(1.15-vUv.y*.45)+exp(-length(p-m)*5.2)*.32,0.,1.);
  vec3 c=mix(mix(vec3(.055,.048,.05),vec3(.24,.12,.11),smoothstep(.1,.42,th)),vec3(.88,.28,.14),smoothstep(.4,.76,th));
  gl_FragColor=vec4(mix(c,vec3(.98,.82,.52),smoothstep(.76,.98,th)),1.);
}`;

    const z0 = ZONES[activePresetIdx];
    const program = new Program(gl, { vertex, fragment, uniforms: { uTime: { value: 0 }, uSwirl: { value: z0[4] }, uDens: { value: z0[5] }, uUp: { value: activeUpdraft }, uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] }, uPtr: { value: [ptrX, ptrY] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const step = (now: number): void => {
      const cfg = ZONES[activePresetIdx];
      program.uniforms.uTime.value = reduced ? 2.3 : (now - t0) * 0.001;
      program.uniforms.uSwirl.value = cfg[4]; program.uniforms.uDens.value = cfg[5]; program.uniforms.uUp.value = activeUpdraft; program.uniforms.uPtr.value = [ptrX, ptrY];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(step);
    };
    const onMove = (ev: PointerEvent): void => {
      const b = host.getBoundingClientRect();
      ptrX = Math.max(0, Math.min(1, (ev.clientX - b.left) / (b.width || 1)));
      ptrY = Math.max(0, Math.min(1, 1 - (ev.clientY - b.top) / (b.height || 1)));
      probeC = Math.round(ZONES[activePresetIdx][2] * Math.exp(-Math.abs(ptrX - 0.5) * 1.25) * (1.0 - ptrY * 0.42));
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uRes.value = [w, h]; if (reduced) step(t0); };

    host.addEventListener('pointermove', onMove); sync();
    const ro = new ResizeObserver(sync); ro.observe(host); step(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); host.removeEventListener('pointermove', onMove); gl.getExtension('WEBGL_lose_context')?.loseContext(); gl.canvas.remove(); };
  });
</script>

<main class="caldera">
  <div class="stage" bind:this={stageEl}></div>
  <section class="strip">
    <div>
      <p class="ey">MUTNOVSKY · KAMCHATKA · PROBE {probeC}°C · SO₂ {zone[3]} t/d</p>
      <h1>Caldera Fumarole Convection</h1>
    </div>
    <div class="ctrl">
      <div class="pills" role="group" aria-label="Vent zones">
        {#each ZONES as z, i (z[0])}<button type="button" class={['pl', zoneIdx === i && 'on']} onclick={() => (zoneIdx = i)}>{z[1]}</button>{/each}
      </div>
      <label class="sl"><span>Updraft ({updraft.toFixed(2)}×)</span><input type="range" min="0.5" max="2.0" step="0.05" bind:value={updraft} /></label>
    </div>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.125 0.006 25); --pnl: oklch(0.155 0.008 25 / 0.94); --ink: oklch(0.955 0.008 70); --mut: oklch(0.875 0.012 68); --acc: oklch(0.66 0.22 26); --hi: oklch(0.88 0.11 52); --ln: oklch(0.34 0.016 26); }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', sans-serif; }
  .caldera { position: relative; min-height: 100svh; padding: 1.1rem; box-sizing: border-box; display: flex; align-items: flex-end; overflow: hidden; }
  .stage { position: absolute; inset: 0; }
  .strip { position: relative; z-index: 2; width: 100%; background: var(--pnl); border: 1px solid var(--ln); border-bottom: 3px solid var(--acc); border-radius: 2px; padding: 0.95rem 1.1rem; box-sizing: border-box; display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); gap: 0.9rem; align-items: end; }
  .ey, .pl, .sl { font-family: 'JetBrains Mono Variable', monospace; }
  .ey { margin: 0 0 0.24rem; font-size: 0.72rem; font-weight: 600; font-variant-numeric: tabular-nums; color: var(--hi); }
  h1 { margin: 0; font: 600 clamp(2.2rem, 3.8vw, 3rem)/1.02 'Fraunces Variable', Georgia, serif; }
  .ctrl { display: grid; gap: 0.5rem; }
  .pills { display: flex; flex-wrap: wrap; gap: 0.38rem; }
  .pl { padding: 0.42rem 0.68rem; border: 1px solid var(--ln); background: oklch(0.19 0.01 25); color: var(--ink); font-size: 0.78rem; font-weight: 600; cursor: pointer; }
  .pl.on { background: var(--acc); border-color: var(--acc); color: oklch(0.11 0.008 25); }
  .pl:focus-visible, input:focus-visible { outline: 2px solid var(--hi); outline-offset: 2px; }
  .sl { display: grid; gap: 0.16rem; font-size: 0.76rem; color: var(--mut); }
  input[type='range'] { accent-color: var(--acc); }
  @media (max-width: 820px) { .strip { grid-template-columns: 1fr; } }
</style>"""
    return _make_entry("v9_ogl_strict_08_kamchatka_fumarole_convection", "T3", "motion_webgl", "W24_cinema_film_grain_vermilion", prompt, think, code)


# =============================================================================
# 9. Gdansk Container Quay Crane Dispatch Ledger (T0, W01_nordic_slate_calm)
# =============================================================================
def build_09_gdansk_crane_ledger() -> tuple[str, dict[str, Any]]:
    prompt = (
        "Build a T0 enterprise container quay crane dispatch ledger for Port of Gdansk Deepwater Terminal "
        "in Svelte 5.60 + Native Modern CSS (W01_nordic_slate_calm). Use calm light Nordic slate OKLCH tokens, "
        "Bricolage Grotesque Variable display, Rethink Sans Variable body, and JetBrains Mono Variable tabular figures. "
        "Include status filter pills, vessel/crane search input, a sortable data table with `tabular-nums`, "
        "and an interactive row inspection drawer with zero horizontal overflow across 1440px and 390px."
    )
    think = (
        "T0 calm ledger (`W01_nordic_slate_calm`): slate OKLCH, APCA>=80, 0/2px radii, zero `!important`, Bricolage Grotesque/Rethink Sans/JetBrains Mono. "
        "Explicit `table { font-variant-numeric: tabular-nums; }`. Status pills, search, sortable `<table>`, inspection drawer, `overflow-x: auto` for 0px overflow at 1440px/390px."
    )
    code = r"""<script lang="ts">
  type Status = 'Active' | 'Standby' | 'Hold' | 'Done';
  type SortKey = 'crane' | 'moves' | 'eta';
  interface Row { id: string; crane: string; berth: string; vessel: string; moves: number; eta: string; op: string; status: Status; }

  let rows = $state<Row[]>([
    { id: 'G-41', crane: 'STS-04', berth: 'North-1', vessel: 'MV Pomerania', moves: 642, eta: '14:20', op: 'M. Kowalski', status: 'Active' },
    { id: 'G-42', crane: 'STS-07', berth: 'North-2', vessel: 'MV Vistula', moves: 488, eta: '15:05', op: 'A. Zielinska', status: 'Active' },
    { id: 'G-43', crane: 'STS-09', berth: 'Deep-3', vessel: 'MV Hel Star', moves: 310, eta: '16:40', op: 'P. Nowak', status: 'Standby' },
    { id: 'G-44', crane: 'STS-11', berth: 'Deep-4', vessel: 'MV Sopot', moves: 790, eta: '13:10', op: 'K. Wisniewski', status: 'Hold' }
  ]);

  let filter = $state<'All' | Status>('All'), query = $state(''), sortBy = $state<SortKey>('moves'), asc = $state(false), selId = $state('G-41');

  const filtered = $derived.by(() => {
    const q = query.trim().toLowerCase();
    return rows.filter((r) => (filter === 'All' || r.status === filter) && (!q || `${r.crane} ${r.berth} ${r.vessel}`.toLowerCase().includes(q)))
      .toSorted((a, b) => { const av = a[sortBy], bv = b[sortBy]; const c = typeof av === 'number' && typeof bv === 'number' ? av - bv : String(av).localeCompare(String(bv)); return asc ? c : -c; });
  });
  const cur = $derived(filtered.find((r) => r.id === selId) ?? filtered[0] ?? rows[0]);
  const sort = (k: SortKey): void => { if (sortBy === k) asc = !asc; else { sortBy = k; asc = k !== 'moves'; } };
  const setSt = (id: string, status: Status): void => { rows = rows.map((r) => (r.id === id ? { ...r, status } : r)); };
</script>

<main class="ledger">
  <header class="top">
    <div><p class="ey">PORT OF GDANSK · QUAY CONTROL</p><h1>Quay Crane Dispatch Ledger</h1></div>
    <input class="inp" type="search" aria-label="Search crane or vessel" placeholder="Search crane, vessel..." bind:value={query} />
  </header>

  <nav class="pills" aria-label="Crane status">
    {#each (['All', 'Active', 'Standby', 'Hold', 'Done'] as const) as st (st)}<button type="button" class={['pl', filter === st && 'on']} onclick={() => (filter = st)}>{st}</button>{/each}
  </nav>

  <section class="work">
    <div class="box ts">
      <table>
        <thead>
          <tr>
            {#each ([['crane', 'Crane'], ['moves', 'Moves'], ['eta', 'ETA']] as const) as [k, lb] (k)}
              <th scope="col" aria-sort={sortBy === k ? (asc ? 'ascending' : 'descending') : 'none'}><button type="button" class="sb" onclick={() => sort(k)}>{lb}{sortBy === k ? (asc ? ' ↑' : ' ↓') : ''}</button></th>
            {/each}
            <th scope="col">Vessel</th><th scope="col">Status</th>
          </tr>
        </thead>
        <tbody>
          {#each filtered as r (r.id)}
            <tr class={[cur.id === r.id && 'sel']}>
              <td class="m"><button type="button" class="rb" onclick={() => (selId = r.id)}>{r.crane}</button></td>
              <td class="m num">{r.moves}</td><td class="m">{r.eta}</td>
              <td>{r.vessel} <span class="sub">{r.berth}</span></td><td class="m">{r.status}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>

    <aside class="box dr" aria-label="Inspection drawer">
      <p class="ey">{cur.id} · {cur.berth}</p>
      <h2>{cur.crane} — {cur.vessel}</h2>
      <p class="meta">Op {cur.op} · {cur.moves} TEU · ETA {cur.eta} · {cur.status}</p>
      <div class="pills">
        <button type="button" class="pl on" onclick={() => setSt(cur.id, 'Active')}>Dispatch</button>
        <button type="button" class="pl" onclick={() => setSt(cur.id, 'Hold')}>Hold</button>
        <button type="button" class="pl" onclick={() => setSt(cur.id, 'Done')}>Done</button>
      </div>
    </aside>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.972 0.007 235); --srf: oklch(1 0 0); --alt: oklch(0.942 0.011 236); --ink: oklch(0.16 0.018 245); --mut: oklch(0.36 0.02 245); --acc: oklch(0.42 0.14 250); --ln: oklch(0.83 0.014 238); }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', sans-serif; }
  .ledger { max-width: 78rem; margin: 0 auto; padding: 1.2rem; box-sizing: border-box; display: grid; gap: 0.9rem; }
  .top { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 0.75rem; border-bottom: 1px solid var(--ln); padding-bottom: 0.75rem; }
  .ey, th, .m, .rb, .sub { font-family: 'JetBrains Mono Variable', monospace; }
  .ey { margin: 0 0 0.2rem; font-size: 0.72rem; font-weight: 600; color: var(--mut); }
  h1 { margin: 0; font: 700 clamp(1.95rem, 3vw, 2.45rem)/1.06 'Bricolage Grotesque Variable', sans-serif; }
  h2 { margin: 0; font: 700 1.15rem/1.2 'Bricolage Grotesque Variable', sans-serif; }
  .pills { display: flex; flex-wrap: wrap; gap: 0.38rem; }
  .box { border: 1px solid var(--ln); border-radius: 2px; background: var(--srf); min-width: 0; }
  .pl, .inp { padding: 0.42rem 0.68rem; border: 1px solid var(--ln); border-radius: 2px; background: var(--srf); color: var(--ink); font: 600 0.8rem/1.1 inherit; }
  .pl { cursor: pointer; }
  .pl.on { background: var(--ink); border-color: var(--ink); color: var(--srf); }
  .inp { width: min(16rem, 100%); box-sizing: border-box; font-weight: 400; }
  button:focus-visible, input:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .work { display: grid; grid-template-columns: minmax(0, 1.55fr) minmax(15.5rem, 0.75fr); gap: 0.9rem; align-items: start; }
  .ts { overflow-x: auto; max-width: 100%; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { padding: 0.58rem 0.65rem; border-bottom: 1px solid var(--ln); text-align: left; font-size: 0.86rem; white-space: nowrap; }
  th { background: var(--alt); font-size: 0.7rem; text-transform: uppercase; color: var(--mut); }
  .sb { border: 0; padding: 0; background: transparent; color: inherit; font: inherit; text-transform: inherit; cursor: pointer; }
  .rb { border: 0; padding: 0.14rem 0.3rem; background: var(--alt); border-radius: 2px; color: var(--ink); font-size: 0.78rem; font-weight: 600; cursor: pointer; }
  tbody tr.sel td { background: oklch(0.955 0.015 242); }
  .sub { margin-left: 0.3rem; font-size: 0.74rem; color: var(--mut); }
  .num { text-align: right; }
  .dr { padding: 0.95rem; display: grid; gap: 0.65rem; }
  .meta { margin: 0; font-size: 0.88rem; color: var(--mut); font-variant-numeric: tabular-nums; }
  @media (max-width: 900px) { .work { grid-template-columns: 1fr; } }
</style>"""
    return _make_entry("v9_t0_strict_09_gdansk_crane_ledger", "T0", "enterprise_editorial", "W01_nordic_slate_calm", prompt, think, code)


# =============================================================================
# 10. Trieste Intermodal Customs Clearance Manifest (T0, W09_precision_ivory_graphite)
# =============================================================================
def build_10_trieste_customs_manifest() -> tuple[str, dict[str, Any]]:
    prompt = (
        "Create a T0 enterprise intermodal customs clearance manifest for Punto Franco Interport in Trieste "
        "in Svelte 5.60 + Native Modern CSS (W09_precision_ivory_graphite). Use precision ivory ground and deep "
        "graphite OKLCH tokens, Space Grotesk Variable display, Rethink Sans Variable body, and JetBrains Mono Variable "
        "tabular figures. Provide a corridor filter rail, manifest search input, structured `<table>` with "
        "`tabular-nums`, and an inspection panel for seal verification and customs release with zero horizontal overflow "
        "at 1440px and 390px."
    )
    think = (
        "T0 customs manifest (`W09_precision_ivory_graphite`): ivory OKLCH, graphite APCA>=80, 0px radii, zero `!important`, Space Grotesk/Rethink Sans/JetBrains Mono. "
        "Explicit `table { font-variant-numeric: tabular-nums; }`. Corridor rail, search, scrollable table, inspection panel, 0px overflow at 1440px/390px."
    )
    code = r"""<script lang="ts">
  type Corridor = 'Tarvisio' | 'Brenner' | 'Ljubljana' | 'Adriatic';
  type Clearance = 'Pending' | 'Inspected' | 'Released';
  interface Entry { mrn: string; corr: Corridor; firm: string; hs: string; kg: number; duty: number; seal: string; state: Clearance; }

  let manifests = $state<Entry[]>([
    { mrn: '26IT-8841', corr: 'Tarvisio', firm: 'Alpe Adria Steel', hs: '7208.39', kg: 42800, duty: 3140, seal: 'SL-9921A', state: 'Released' },
    { mrn: '26IT-8847', corr: 'Brenner', firm: 'Tirol CNC GmbH', hs: '8457.10', kg: 18450, duty: 5820, seal: 'SL-9934C', state: 'Inspected' },
    { mrn: '26IT-8852', corr: 'Ljubljana', firm: 'Kras Pharma Cold', hs: '3004.90', kg: 9620, duty: 1290, seal: 'SL-9940F', state: 'Pending' },
    { mrn: '26IT-8859', corr: 'Adriatic', firm: 'Ionian Olive Co.', hs: '1509.20', kg: 26300, duty: 2480, seal: 'SL-9951D', state: 'Pending' }
  ]);

  const CORRS: readonly ('All' | Corridor)[] = ['All', 'Tarvisio', 'Brenner', 'Ljubljana', 'Adriatic'];
  let corridor = $state<'All' | Corridor>('All'), search = $state(''), activeMrn = $state('26IT-8847');

  const visible = $derived.by(() => {
    const q = search.trim().toLowerCase();
    return manifests.filter((m) => (corridor === 'All' || m.corr === corridor) && (!q || `${m.mrn} ${m.firm} ${m.hs}`.toLowerCase().includes(q)));
  });
  const sel = $derived(visible.find((m) => m.mrn === activeMrn) ?? visible[0] ?? manifests[0]);
  const setSt = (mrn: string, state: Clearance): void => { manifests = manifests.map((m) => (m.mrn === mrn ? { ...m, state } : m)); };
</script>

<main class="shell">
  <aside class="rail">
    <div><p class="ey">PUNTO FRANCO · TRIESTE</p><h1>Customs Manifest</h1></div>
    <nav class="corrs" aria-label="Corridor filter">
      {#each CORRS as c (c)}<button type="button" class={['cb', corridor === c && 'on']} onclick={() => (corridor = c)}>{c}</button>{/each}
    </nav>
    <p class="duty">Duty <strong>€ {visible.reduce((n, m) => n + m.duty, 0).toLocaleString()}</strong></p>
  </aside>

  <section class="content">
    <input class="sinp" type="search" aria-label="Filter MRN or consignee" placeholder="Filter MRN, consignee, HS..." bind:value={search} />
    <div class="box tw">
      <table>
        <thead><tr><th scope="col">MRN</th><th scope="col">Consignee</th><th scope="col">Corridor</th><th scope="col">HS</th><th scope="col">Duty €</th><th scope="col">State</th></tr></thead>
        <tbody>
          {#each visible as m (m.mrn)}
            <tr class={[sel.mrn === m.mrn && 'sel']}>
              <td class="m"><button type="button" class="mb" onclick={() => (activeMrn = m.mrn)}>{m.mrn}</button></td>
              <td>{m.firm}</td><td>{m.corr}</td><td class="m">{m.hs}</td>
              <td class="m rt">{m.duty.toLocaleString()}</td><td class="m">{m.state}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>

    <section class="box insp" aria-label="Manifest inspection">
      <div><p class="ey">{sel.mrn} · SEAL {sel.seal} · {sel.kg.toLocaleString()} kg</p><h2>{sel.firm}</h2></div>
      <div class="ia">
        <button type="button" class="ac" onclick={() => setSt(sel.mrn, 'Inspected')}>Verify Seal</button>
        <button type="button" class="ac pri" onclick={() => setSt(sel.mrn, 'Released')}>Release Bond</button>
      </div>
    </section>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.98 0.005 88); --srf: oklch(1 0 0); --alt: oklch(0.946 0.007 88); --ink: oklch(0.155 0.01 255); --mut: oklch(0.36 0.012 255); --acc: oklch(0.44 0.13 252); --ln: oklch(0.8 0.008 255); }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', sans-serif; }
  .shell { max-width: 80rem; margin: 0 auto; padding: 1.2rem; box-sizing: border-box; display: grid; grid-template-columns: minmax(14rem, 16.5rem) minmax(0, 1fr); gap: 1rem; align-items: start; }
  .rail, .box { border: 1px solid var(--ln); border-radius: 0px; background: var(--srf); min-width: 0; }
  .rail { padding: 0.95rem; box-sizing: border-box; display: grid; gap: 0.8rem; }
  .ey, .duty strong, th, .m, .mb, .ac { font-family: 'JetBrains Mono Variable', monospace; }
  .ey { margin: 0 0 0.18rem; font-size: 0.7rem; font-weight: 600; color: var(--mut); }
  h1 { margin: 0; font: 700 clamp(1.9rem, 2.8vw, 2.3rem)/1.06 'Space Grotesk Variable', sans-serif; }
  h2 { margin: 0; font: 700 1.15rem/1.2 'Space Grotesk Variable', sans-serif; }
  .corrs { display: grid; gap: 0.3rem; }
  .cb, .ac { padding: 0.44rem 0.64rem; border: 1px solid var(--ln); background: var(--bg); color: var(--ink); cursor: pointer; font-size: 0.8rem; font-weight: 600; text-align: left; }
  .cb.on, .ac.pri { background: var(--ink); border-color: var(--ink); color: var(--srf); }
  .duty { margin: 0; padding-top: 0.65rem; border-top: 1px solid var(--ln); font-size: 0.86rem; color: var(--mut); }
  .duty strong { display: block; margin-top: 0.15rem; font-size: 1.15rem; color: var(--ink); font-variant-numeric: tabular-nums; }
  .content { min-width: 0; display: grid; gap: 0.85rem; }
  .sinp { width: min(19rem, 100%); padding: 0.46rem 0.65rem; border: 1px solid var(--ln); background: var(--srf); color: var(--ink); font: 400 0.88rem/1.2 inherit; box-sizing: border-box; }
  .tw { overflow-x: auto; max-width: 100%; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { padding: 0.56rem 0.62rem; border-bottom: 1px solid var(--ln); text-align: left; font-size: 0.86rem; white-space: nowrap; }
  th { background: var(--alt); font-size: 0.7rem; text-transform: uppercase; color: var(--mut); }
  tbody tr.sel td { background: var(--alt); font-weight: 600; }
  .mb { padding: 0.14rem 0.3rem; background: var(--bg); border: 1px solid var(--ln); color: var(--ink); font-size: 0.76rem; font-weight: 600; cursor: pointer; }
  .rt { text-align: right; }
  .insp { padding: 0.9rem; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.7rem; }
  .ia { display: flex; flex-wrap: wrap; gap: 0.38rem; }
  button:focus-visible, input:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  @media (max-width: 860px) { .shell { grid-template-columns: 1fr; } }
</style>"""
    return _make_entry("v9_t0_strict_10_trieste_customs_manifest", "T0", "enterprise_editorial", "W09_precision_ivory_graphite", prompt, think, code)


def build_all_entries() -> list[tuple[str, dict[str, Any]]]:
    return [
        build_01_faroe_bathymetry(),
        build_02_azores_vent_plume(),
        build_03_lofoten_internal_wave(),
        build_04_etna_magma_tomography(),
        build_05_svalbard_permafrost_gpr(),
        build_06_mariana_sonar_field(),
        build_07_skagerrak_salinity_front(),
        build_08_kamchatka_fumarole_convection(),
        build_09_gdansk_crane_ledger(),
        build_10_trieste_customs_manifest(),
    ]


def _verify_worker(item: tuple[str, dict[str, str], str, str]) -> dict[str, Any]:
    rid, files, world, tier = item
    from visual_kinematics_verifier import verify_candidate

    res = verify_candidate(files, aesthetic_world=world, motion_tier=tier)
    rt = res.get("runtime") or {}
    hygiene = res.get("hygiene") or {}
    return {
        "id": rid,
        "world": world,
        "tier": tier,
        "passed": bool(res.get("passed")),
        "failure_reasons": res.get("failure_reasons") or [],
        "hygiene_violations": hygiene.get("violations") or [],
        "static_checks": {
            k: v.get("stderr", "")[:400]
            for k, v in (res.get("static_checks") or {}).items()
            if not v.get("ok")
        },
        "leaked_rafs": rt.get("leaked_rafs_after_unmount", 0),
        "leaked_webgl": rt.get("leaked_webgl_contexts", 0),
        "webgl_errors": rt.get("webgl_errors") or [],
        "min_canvas_host_coverage": rt.get("min_canvas_host_coverage", 1.0),
        "apca_body": rt.get("apca_lc_body"),
        "apca_h1": rt.get("apca_lc_h1"),
        "delta_time": rt.get("delta_time"),
        "delta_pointer": rt.get("delta_pointer"),
        "h1_body_ratio": rt.get("h1_body_ratio"),
    }


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    t0 = time.perf_counter()
    entries = build_all_entries()
    rows = [row for _, row in entries]
    print(f"[pack_ogl_strict_ts7] Built {len(rows)} strict Svelte 5.60 apps (8 OGL + 2 T0 ledgers)", flush=True)

    # 1. Policy check + forbidden-city guard
    for r in rows:
        p = check_v9_policy(r)
        if p:
            print("POLICY FAIL:", r["id"], p, flush=True)
            return 1
        blob = json.dumps(r).lower()
        for city in FORBIDDEN_CITIES:
            if re.search(rf"\b{re.escape(city)}\b", blob):
                print(f"FORBIDDEN CITY LEAK: {r['id']} contains {city!r}", flush=True)
                return 1

    # 2. Benchmark leakage firewall (canary_10, arena_briefs_20, arena_enterprise_20)
    fw = LeakageFirewall(BENCHMARK_PATHS)
    leak_rep = fw.check_corpus(rows, check_intra_clones=True)
    print(
        f"[pack_ogl_strict_ts7] Leakage firewall: passed={leak_rep['passed']} "
        f"leaks={len(leak_rep['leaks'])} entity_leaks={len(leak_rep['entity_leaks'])} "
        f"intra_clones={len(leak_rep['clones'])}",
        flush=True,
    )
    if not leak_rep["passed"]:
        print("LEAKAGE DETAIL:", json.dumps(leak_rep, indent=2), flush=True)
        return 1

    # 3. 5-shingle alpha-renamed dedup (standalone 10/10 AND combined with compact_ts7_mastery + pack_webgl_ts7)
    dedup, dstats = cluster_dedup_rows(rows, threshold=0.70, max_per_cluster=1)
    sigs = [(r["id"], row_code_signature(r)) for r in rows]
    max_pair = (0.0, "", "")
    for i in range(len(sigs)):
        for j in range(i + 1, len(sigs)):
            sim = shingle_jaccard(sigs[i][1], sigs[j][1])
            if sim > max_pair[0]:
                max_pair = (sim, sigs[i][0], sigs[j][0])
    print(
        f"[pack_ogl_strict_ts7] Standalone dedup: {dstats} | max_pair={max_pair[0]:.4f} "
        f"({max_pair[1]} vs {max_pair[2]})",
        flush=True,
    )
    if len(dedup) != len(rows) or dstats["clone_ratio"] != 1.0:
        print(f"STANDALONE CLONE DETECTED: {len(dedup)}/{len(rows)}", flush=True)
        return 1

    existing_rows = (
        _load_jsonl(STAGING_DIR / "compact_ts7_mastery.jsonl")
        + _load_jsonl(STAGING_DIR / "pack_webgl_ts7.jsonl")
    )
    combined = existing_rows + rows
    comb_dedup, comb_stats = cluster_dedup_rows(combined, threshold=0.70, max_per_cluster=1)
    print(
        f"[pack_ogl_strict_ts7] Combined dedup (with compact_ts7_mastery + pack_webgl_ts7): {comb_stats}",
        flush=True,
    )
    if len(comb_dedup) != len(combined) or comb_stats["clone_ratio"] != 1.0:
        print(f"COMBINED CLONE DETECTED: {len(comb_dedup)}/{len(combined)}", flush=True)
        return 1

    # 4. Exact Qwen3.8 assistant token count check (MUST be <= 2650)
    from vlm_trajectory_format import (
        encode_sft_example,
        load_qwen38_processor,
        verify_chat_template_pin,
    )

    verify_chat_template_pin(PROC_DIR)
    proc = load_qwen38_processor(PROC_DIR)
    tok_counts: list[tuple[str, int]] = []
    for r in rows:
        enc = encode_sft_example(
            proc, r, max_seq_len=16384, image_root=REPO_ROOT, require_nonempty_think=True
        )
        tok_counts.append((r["id"], int(enc["supervised_token_count"])))
    max_sup = max(c for _, c in tok_counts)
    min_sup = min(c for _, c in tok_counts)
    print(f"[pack_ogl_strict_ts7] Qwen3.8 supervised tokens: min={min_sup} max={max_sup} (cap<=2650)", flush=True)
    for rid, c in tok_counts:
        print(f"  [TOK] {rid}: {c}", flush=True)
    if max_sup > 2650:
        return 1

    # 5. Real @sveltejs/mcp svelte-autofixer (10/10 0-issue clean)
    items = [
        {"id": r["id"], "filename": "App.svelte", "code": extract_files_from_row(r)["src/App.svelte"]}
        for r in rows
    ]
    in_p = Path("/tmp/v9_pack_ogl_strict_af_in.json")
    out_p = Path("/tmp/v9_pack_ogl_strict_af_out.json")
    in_p.write_text(json.dumps(items), encoding="utf-8")
    cp = subprocess.run(
        [NODE24, str(REPO_ROOT / "pipeline" / "v9" / "run_autofixer_batch.mjs"), str(in_p), str(out_p)],
        capture_output=True,
        text=True,
        timeout=180,
    )
    if cp.returncode != 0:
        print("AUTOFIXER ERR:", cp.stderr[-600:], flush=True)
        return 1
    af_rep = json.loads(out_p.read_text(encoding="utf-8"))
    in_p.unlink(missing_ok=True)
    out_p.unlink(missing_ok=True)
    bad_af = [x for x in af_rep.get("results", []) if x.get("issues_count", 0) > 0]
    sugg_af = [x for x in af_rep.get("results", []) if x.get("suggestions_count", 0) > 0]
    print(
        f"[pack_ogl_strict_ts7] @sveltejs/mcp svelte-autofixer: "
        f"{len(items) - len(bad_af)}/{len(items)} 0-issue clean, "
        f"{len(items) - len(sugg_af)}/{len(items)} 0-suggestion clean",
        flush=True,
    )
    if bad_af:
        for b in bad_af:
            print("  AF ISSUE:", b["id"], b["issues"], flush=True)
        return 1

    # 6. 100% LIVE verify_candidate on all 10 apps (2 Chromium workers)
    jobs = [
        (row["id"], extract_files_from_row(row), world, str(row["motion_tier"]))
        for world, row in entries
    ]
    print(
        f"[pack_ogl_strict_ts7] Running 100% LIVE verify_candidate on {len(jobs)} apps (2 Chromium workers)...",
        flush=True,
    )
    v_res: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        futs = [pool.submit(_verify_worker, j) for j in jobs]
        for fut in as_completed(futs):
            rec = fut.result()
            v_res.append(rec)
            apca_b = rec["apca_body"]
            apca_str = f"{apca_b:.1f}" if isinstance(apca_b, (int, float)) else "None"
            dt = rec["delta_time"]
            dt_str = f"{dt:.4f}" if isinstance(dt, (int, float)) else "None"
            print(
                f"  [{'PASS' if rec['passed'] else 'FAIL'}] {rec['id']} ({rec['tier']} · {rec['world']}) "
                f"apca_body={apca_str} dt={dt_str} raf={rec['leaked_rafs']} gl_leak={rec['leaked_webgl']} "
                f"cov={rec['min_canvas_host_coverage']:.2f} {rec['failure_reasons']}",
                flush=True,
            )
            if not rec["passed"]:
                if rec["hygiene_violations"]:
                    print("    HYGIENE:", rec["hygiene_violations"], flush=True)
                if rec["static_checks"]:
                    print("    STATIC:", rec["static_checks"], flush=True)

    failed = [x for x in v_res if not x["passed"]]
    low_apca = [x for x in v_res if not isinstance(x["apca_body"], (int, float)) or x["apca_body"] < 72.0]
    bad_cov = [x for x in v_res if float(x["min_canvas_host_coverage"]) < 0.999]
    bad_leak = [x for x in v_res if x["leaked_rafs"] != 0 or x["leaked_webgl"] != 0 or x["hygiene_violations"]]

    print(
        f"[pack_ogl_strict_ts7] Summary: pass={len(v_res) - len(failed)}/{len(v_res)} "
        f"| apca_body>=72: {len(v_res) - len(low_apca)}/{len(v_res)} "
        f"| cov==1.00: {len(v_res) - len(bad_cov)}/{len(v_res)} "
        f"| zero_leaks_hygiene: {len(v_res) - len(bad_leak)}/{len(v_res)} "
        f"in {time.perf_counter() - t0:.1f}s",
        flush=True,
    )
    if failed or low_apca or bad_cov or bad_leak:
        if low_apca:
            print("LOW APCA (<72):", [(x["id"], x["apca_body"]) for x in low_apca], flush=True)
        if bad_cov:
            print("LOW COV (<1.00):", [(x["id"], x["min_canvas_host_coverage"]) for x in bad_cov], flush=True)
        return 1

    write_jsonl(OUT_PATH, rows)
    print(f"[pack_ogl_strict_ts7] CERTIFIED & WROTE {len(rows)} rows -> {OUT_PATH}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
