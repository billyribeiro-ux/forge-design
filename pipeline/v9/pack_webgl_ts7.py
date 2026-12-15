#!/usr/bin/env python3
"""Author & 100% live-verify the Forge-Design-27B v9 WebGL (OGL + Three.js) TS7 Pack.

Outputs `/Users/billyribeiro/forge-design-27b/data/release_v9/staging/pack_webgl_ts7.jsonl`
containing 14 genuinely distinct, hand-crafted, zero-clone Svelte 5.60 single-file `src/App.svelte`
apps (`eval_bucket="motion_webgl"`, tiers T2/T3):
  - 7 OGL (`ogl@1.0.11`) WebGL2 shader instruments
  - 7 Three.js (`three@0.187.0`) 3D procedural rigs

Every row is live-verified against:
  1. `check_v9_policy` + `LeakageFirewall` (`canary_10`, `arena_briefs_20`, `arena_enterprise_20`)
  2. Alpha-renamed 5-shingle dedup (`14/14` unique clusters, `clone_ratio == 1.000x`)
  3. Exact Qwen3.8 tokenization (`<= 2,650` target, hard cap `<= 2,750`)
  4. Real `@sveltejs/mcp` `svelte-autofixer` (`14/14` 0-issue)
  5. Live `visual_kinematics_verifier.verify_candidate(files, aesthetic_world=world, motion_tier=tier)`
     with `14/14 PASS`, APCA body >= 68, zero leaked RAF/WebGL contexts, zero overflow.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

REPO_ROOT = Path("/Users/billyribeiro/forge-design-27b")
OUT_PATH = REPO_ROOT / "data" / "release_v9" / "staging" / "pack_webgl_ts7.jsonl"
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

for _p in (
    str(REPO_ROOT / "pipeline" / "v9"),
    str(REPO_ROOT / "evals"),
    str(REPO_ROOT / "verifiers"),
    str(REPO_ROOT / "trainer"),
):
    if _p not in sys.path:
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
    world: str,
    prompt: str,
    think: str,
    svelte_code: str,
) -> tuple[str, dict[str, Any]]:
    row: dict[str, Any] = {
        "id": rid,
        "source": "v9_compact_ts7_mastery",
        "eval_bucket": "motion_webgl",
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
# PART 1: 7 Distinct OGL (`ogl@1.0.11`) WebGL2 Shader Instruments
# =============================================================================
def build_ogl_entries() -> list[tuple[str, dict[str, Any]]]:
    entries: list[tuple[str, dict[str, Any]]] = []

    # 1. Patagonian Glacier Crevasse Interferometry (T3, W24)
    entries.append(_make_entry(
        "v9_webgl_ogl_01_patagonia_crevasse",
        "T3",
        "W24_cinema_film_grain_vermilion",
        "Create a T3 synthetic-aperture radar crevasse interferometry studio for El Chalten Ice Station (Patagonia) in Svelte 5.60 with OGL WebGL2, 35mm darkroom vermilion OKLCH tokens, glacier sector presets, phase-wrap control, and pointer shear tracking.",
        "OGL WebGL2 (`Mesh`, `Program`, `Renderer`, `Triangle`) shear-fringe shader in W24 vermilion OKLCH (`:global(:root)` Fraunces/Rethink Sans/JetBrains Mono, `<=2px` radius). Resize via `ResizeObserver` (`renderer.setSize`), guard null GL, settle under `prefers-reduced-motion`, clean up via `cancelAnimationFrame`, `ro.disconnect()`, `WEBGL_lose_context`, `gl.canvas.remove()`.",
        """<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  type Sector = 'upsala' | 'viedma' | 'perito';
  const SECTORS = { upsala: ['Upsala N', '49.89°S 73.29°W', 0.48, 12, 41.2], viedma: ['Viedma Rift', '49.47°S 73.28°W', 0.82, 18, 67.8], perito: ['Perito Shear', '50.47°S 73.03°W', 0.64, 15, 53.5] } as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let sector = $state<Sector>('viedma'), wrap = $state(18);
  const ptr = { x: 0.5, y: 0.5 };

  const cur = $derived(SECTORS[sector]);
  const stepCm = $derived(Number((28 / wrap).toFixed(2)));

  function onMove(ev: PointerEvent): void {
    const r = hostEl?.getBoundingClientRect();
    if (!r) return;
    ptr.x = Math.max(0, Math.min(1, (ev.clientX - r.left) / (r.width || 1)));
    ptr.y = Math.max(0, Math.min(1, 1 - (ev.clientY - r.top) / (r.height || 1)));
  }

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio, 2), alpha: false, antialias: true }); }
    catch { host.textContent = 'WebGL2 unavailable.'; return; }
    const gl = renderer.gl;
    if (!gl) { host.textContent = 'WebGL2 unavailable.'; return; }
    gl.canvas.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(gl.canvas);

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uTime,uWrap,uStrain;uniform vec2 uRes,uMouse;varying vec2 vUv;
void main(){
  vec2 asp=vec2(uRes.x/max(uRes.y,1.),1.),p=(vUv-.5)*asp,m=(uMouse-.5)*asp;
  float a=.42+uStrain*.35;vec2 q=mat2(cos(a),-sin(a),sin(a),cos(a))*(p-m*.25);
  float w=sin(q.y*5.2+uTime*.55)*.14+cos(q.x*4.1-uTime*.4)*.11;
  float ph=fract((q.x*q.x*1.45-q.y*q.y*.95+w*uStrain+.12*sin(length(p-m)*7.-uTime*.9))*uWrap*.32-uTime*.22);
  float rd=smoothstep(.06,.14,ph)*(1.-smoothstep(.84,.94,ph));
  vec3 c=mix(mix(vec3(.08,.07,.07),vec3(.16,.18,.21),ph),vec3(.88,.27,.17),(1.-rd)*.72+exp(-abs(q.x+w*.5)*14.)*.45);
  gl_FragColor=vec4(c+vec3(.92,.87,.8)*smoothstep(.92,.99,ph)*.48,1.);
}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uTime: { value: 0 }, uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] }, uWrap: { value: wrap }, uStrain: { value: cur[2] }, uMouse: { value: [ptr.x, ptr.y] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const draw = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 1.45 : (now - t0) * 0.001;
      program.uniforms.uWrap.value = wrap; program.uniforms.uStrain.value = cur[2]; program.uniforms.uMouse.value = [ptr.x, ptr.y];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(draw);
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uRes.value = [w, h]; if (reduced) draw(t0); };
    sync();
    const ro = new ResizeObserver(sync); ro.observe(host);
    draw(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); gl.getExtension('WEBGL_lose_context')?.loseContext(); gl.canvas.remove(); };
  });
</script>

<main class="sar" onpointermove={onMove}>
  <div class="gl" bind:this={hostEl}></div>
  <aside class="chip"><span>EL CHALTEN</span><strong>{cur[1]}</strong></aside>
  <section class="plate">
    <p class="kicker">PATAGONIAN ICE FIELD · SAR</p>
    <h1>Glacial Shear Fringe Atlas</h1>
    <p class="desc">Drift <span class="m">{cur[4]} mm/d</span> · Step <span class="m">{stepCm} cm</span>.</p>
    <div class="row" role="group" aria-label="Glacier sectors">
      {#each (['upsala', 'viedma', 'perito'] as const) as k (k)}
        <button type="button" class={['btn', sector === k && 'on']} onclick={() => { sector = k; wrap = SECTORS[k][3]; }}>{SECTORS[k][0]}</button>
      {/each}
    </div>
    <label class="ctl"><span>Phase Wrap ({wrap})</span><input type="range" min="8" max="28" step="1" bind:value={wrap} /></label>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.125 0.006 25); --srf: oklch(0.165 0.008 25); --ink: oklch(0.955 0.008 70); --mut: oklch(0.885 0.012 68); --acc: oklch(0.68 0.21 26); --hi: oklch(0.88 0.11 36); --ln: oklch(0.34 0.015 26); --font-display: 'Fraunces Variable', Georgia, serif; --font-body: 'Rethink Sans Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  .sar { position: relative; min-height: 100svh; overflow: hidden; display: flex; flex-direction: column; justify-content: flex-end; padding: 1.2rem; box-sizing: border-box; }
  .gl { position: absolute; inset: 0; }
  .chip, .plate { position: relative; z-index: 2; border: 1px solid var(--ln); background: oklch(0.135 0.007 25 / 0.92); display: grid; }
  .chip { position: absolute; top: 1rem; right: 1rem; padding: 0.4rem 0.65rem; border-radius: 0px; font: 500 0.74rem/1.2 var(--font-mono); color: var(--mut); }
  .plate { width: min(28rem, 100%); padding: 1.05rem; border-left: 3px solid var(--acc); border-radius: 2px; gap: 0.6rem; box-sizing: border-box; }
  .kicker, .ctl, .btn, .m { font-family: var(--font-mono); }
  .kicker { margin: 0; font-size: 0.74rem; font-weight: 600; color: var(--hi); }
  h1 { margin: 0; font: 600 clamp(2.1rem, 4vw, 3rem)/1.03 var(--font-display); }
  .desc { margin: 0; font-size: 0.9rem; color: var(--mut); }
  .m { color: var(--ink); font-variant-numeric: tabular-nums; }
  .row { display: flex; flex-wrap: wrap; gap: 0.4rem; }
  .btn { padding: 0.42rem 0.68rem; border: 1px solid var(--ln); border-radius: 2px; background: var(--srf); color: var(--ink); font-size: 0.75rem; font-weight: 600; cursor: pointer; }
  .btn.on { background: var(--acc); border-color: var(--acc); color: oklch(0.11 0.006 25); }
  .btn:focus-visible, input:focus-visible { outline: 2px solid var(--hi); outline-offset: 2px; }
  .ctl { display: grid; gap: 0.25rem; font-size: 0.75rem; color: var(--mut); }
  input { width: 100%; accent-color: var(--acc); }
  @media (max-width: 640px) { .chip { position: relative; top: auto; right: auto; align-self: flex-start; margin-bottom: 0.5rem; } }
  @media (prefers-reduced-motion: reduce) { * { transition: none; animation: none; } }
</style>""",
    ))

    # 2. Atacama Radio Dish Fringe Phase Map (T2, W26)
    entries.append(_make_entry(
        "v9_webgl_ogl_02_atacama_radio_fringe",
        "T2",
        "W26_midnight_cobalt_blueprint",
        "Build a T2 submillimeter radio-interferometry visibility fringe map for Chajnantor Array (Atacama) in Svelte 5.60 using OGL WebGL2, midnight cobalt CAD blueprint OKLCH styling, split instrument sidebar, receiver band tabs, and baseline separation slider.",
        "Cobalt blueprint split layout (`360px` rail + OGL WebGL2 UV visibility plane) with W26 OKLCH tokens and Space Grotesk/Rethink Sans/JetBrains Mono vars in `:global(:root)` (`<=2px` radius). Synthesize 5 baselines via `Mesh`/`Program`/`Renderer`/`Triangle`, resize via `ResizeObserver` (`renderer.setSize`), guard null GL context, settle under `prefers-reduced-motion`, and release via `cancelAnimationFrame`, `ro.disconnect()`, `WEBGL_lose_context`, and `gl.canvas.remove()`.",
        """<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  type BandId = 'b3' | 'b6' | 'b9';
  const BANDS = {
    b3: ['Band 3 · 100 GHz', 100, 3.0, 9.5],
    b6: ['Band 6 · 230 GHz', 230, 1.3, 15.0],
    b9: ['Band 9 · 650 GHz', 650, 0.46, 22.0]
  } as const;

  let wrapEl = $state<HTMLDivElement | null>(null);
  let band = $state<BandId>('b6');
  let baseKm = $state(4.8);

  const cur = $derived(BANDS[band]);
  const beamMas = $derived(Number(((cur[2] / (baseKm * 1000)) * 206.265).toFixed(2)));

  $effect(() => {
    const box = wrapEl;
    if (!box) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio, 2), alpha: false, antialias: true }); }
    catch { box.textContent = 'WebGL2 visibility map unavailable.'; return; }
    const gl = renderer.gl;
    if (!gl) { box.textContent = 'WebGL2 context unavailable.'; return; }
    gl.canvas.style.cssText = 'width:100%;height:100%;display:block';
    box.appendChild(gl.canvas);

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uTime,uK,uBase;uniform vec2 uRes;varying vec2 vUv;
void main(){
  vec2 p=(vUv-.5)*vec2(uRes.x/max(uRes.y,1.),1.)*2.2;float s=0.;
  for(int i=0;i<5;i++){float fi=float(i),a=fi*1.257+uTime*.14;s+=cos(dot(p,vec2(cos(a),sin(a)))*uK*(.45+.12*uBase)*(.82+.14*fi)-uTime*(.65+.12*fi));}
  float fr=.5+.5*s*.2*exp(-dot(p,p)*.52);vec2 g=abs(fract(p*3.)-.5);
  float gr=smoothstep(.485,.498,max(g.x,g.y)),rg=smoothstep(.018,.004,abs(fract(length(p)*2.)-.5));
  vec3 c=mix(vec3(.04,.08,.2),vec3(.11,.24,.5),smoothstep(.25,.85,fr));
  gl_FragColor=vec4(mix(c,vec3(.95,.78,.34),smoothstep(.68,.92,fr)*.85)+vec3(.32,.52,.85)*(gr*.24+rg*.28),1.);
}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uTime: { value: 0 }, uRes: { value: [box.clientWidth || 1, box.clientHeight || 1] }, uK: { value: cur[3] }, uBase: { value: baseKm } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const step = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 1.15 : (now - t0) * 0.001;
      program.uniforms.uK.value = cur[3]; program.uniforms.uBase.value = baseKm;
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(step);
    };
    const resize = (): void => { const w = box.clientWidth || 1, h = box.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uRes.value = [w, h]; if (reduced) step(t0); };
    resize();
    const ro = new ResizeObserver(resize); ro.observe(box);
    step(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); gl.getExtension('WEBGL_lose_context')?.loseContext(); gl.canvas.remove(); };
  });
</script>

<main class="bench">
  <section class="rail">
    <header>
      <p class="eyebrow">CHAJNANTOR PLATEAU · 5058M ELEV</p>
      <h1>Atacama Dish Fringe Map</h1>
      <p class="lead">Five-baseline UV-plane visibility phase map across millimeter bands.</p>
    </header>
    <div class="tabs" role="tablist" aria-label="Receiver bands">
      {#each (['b3', 'b6', 'b9'] as const) as k (k)}
        <button type="button" role="tab" aria-selected={band === k} class={['tab', band === k && 'on']} onclick={() => (band = k)}>{BANDS[k][0]}</button>
      {/each}
    </div>
    <label class="ctl"><span>Array Baseline ({baseKm.toFixed(1)} km)</span><input type="range" min="1.2" max="12" step="0.2" bind:value={baseKm} /></label>
    <dl class="specs">
      <div><dt>Freq</dt><dd>{cur[1]} GHz</dd></div>
      <div><dt>Wave</dt><dd>{cur[2]} mm</dd></div>
      <div><dt>Beam</dt><dd>{beamMas} mas</dd></div>
      <div><dt>Array</dt><dd>5 Phased</dd></div>
    </dl>
  </section>
  <section class="stage" aria-label="Visibility shader"><div class="gl" bind:this={wrapEl}></div></section>
</main>

<style>
  :global(:root) { --bg: oklch(0.155 0.045 256); --srf: oklch(0.195 0.05 256); --ink: oklch(0.96 0.01 240); --mut: oklch(0.88 0.018 242); --acc: oklch(0.85 0.14 88); --ln: oklch(0.36 0.055 256); --font-display: 'Space Grotesk Variable', sans-serif; --font-body: 'Rethink Sans Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  .bench { min-height: 100svh; display: grid; grid-template-columns: minmax(18rem, 22rem) minmax(0, 1fr); }
  .rail { background: var(--srf); border-right: 1px solid var(--ln); padding: clamp(1.1rem, 2.4vw, 1.7rem); display: grid; align-content: start; gap: 1rem; box-sizing: border-box; }
  .eyebrow, .tab, .ctl, dd { font-family: var(--font-mono); }
  .eyebrow { margin: 0 0 0.28rem; font-size: 0.74rem; font-weight: 600; letter-spacing: 0.11em; color: var(--acc); }
  h1 { margin: 0 0 0.45rem; font: 700 clamp(2.05rem, 3.2vw, 2.8rem)/1.04 var(--font-display); }
  .lead { margin: 0; font-size: 0.9rem; color: var(--mut); }
  .tabs, .ctl { display: grid; gap: 0.35rem; }
  .tab { text-align: left; padding: 0.5rem 0.72rem; border: 1px solid var(--ln); border-radius: 2px; background: var(--bg); color: var(--ink); font-size: 0.78rem; font-weight: 600; cursor: pointer; }
  .tab.on { background: var(--acc); color: oklch(0.14 0.03 256); border-color: var(--acc); }
  .tab:focus-visible, input:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .ctl { font-size: 0.78rem; color: var(--mut); }
  input { width: 100%; accent-color: var(--acc); }
  .specs { margin: 0; padding-top: 0.75rem; border-top: 1px solid var(--ln); display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.7rem; }
  dt { font-size: 0.72rem; color: var(--mut); margin-bottom: 0.12rem; }
  dd { margin: 0; font-size: 0.94rem; font-weight: 700; font-variant-numeric: tabular-nums; }
  .stage { position: relative; min-height: 24rem; min-width: 0; }
  .gl { position: absolute; inset: 0; width: 100%; height: 100%; }
  @media (max-width: 820px) { .bench { grid-template-columns: 1fr; } .rail { border-right: 0; border-bottom: 1px solid var(--ln); } }
  @media (prefers-reduced-motion: reduce) { * { transition: none; animation: none; } }
</style>""",
    ))

    # 3. Hokkaido Tsunami Wavefront Refraction (T3, W16)
    entries.append(_make_entry(
        "v9_webgl_ogl_03_hokkaido_tsunami_refraction",
        "T3",
        "W16_carbon_acid_telemetry",
        "Design a T3 tsunami wavefront shoaling and refraction visualizer for Kushiro Trench Sensor Array (Hokkaido) in Svelte 5.60 with OGL WebGL2, carbon and acid-lime OKLCH telemetry styling, top control bar, fault depth presets, and wave period slider.",
        "Top-ribbon telemetry layout over an OGL WebGL2 refraction shader (`Mesh`, `Program`, `Renderer`, `Triangle`) in W16 carbon + acid-lime OKLCH (`:global(:root)` Syne/Space Grotesk/JetBrains Mono, `<=2px` radius). Resize via `ResizeObserver` (`renderer.setSize`), guard null GL, settle under `prefers-reduced-motion`, clean up via `cancelAnimationFrame`, `ro.disconnect()`, `WEBGL_lose_context`, `gl.canvas.remove()`.",
        """<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  type Zone = 'shelf' | 'slope' | 'trench';
  const ZONES = { shelf: ['600m Shelf', 600, 0.92], slope: ['2400m Slope', 2400, 0.64], trench: ['6200m Trench', 6200, 0.38] } as const;

  let stageEl = $state<HTMLDivElement | null>(null);
  let zone = $state<Zone>('slope'), periodMin = $state(14);

  const info = $derived(ZONES[zone]);
  const celerity = $derived(Math.round(Math.sqrt(9.81 * info[1])));
  const waveKm = $derived(Number(((celerity * periodMin * 60) / 1000).toFixed(1)));

  $effect(() => {
    const host = stageEl;
    if (!host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio, 2), alpha: false, antialias: true }); }
    catch { host.textContent = 'WebGL2 unavailable.'; return; }
    const gl = renderer.gl;
    if (!gl) { host.textContent = 'WebGL2 unavailable.'; return; }
    gl.canvas.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(gl.canvas);

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uTime,uShoal,uPeriod;uniform vec2 uRes;varying vec2 vUv;
float bed(vec2 p){return clamp(.18+exp(-dot(p-vec2(-.28,.08),p-vec2(-.28,.08))*5.2)*.62+exp(-dot(p-vec2(.36,-.18),p-vec2(.36,-.18))*6.8)*.54,0.,1.);}
void main(){
  vec2 p=(vUv-.5)*vec2(uRes.x/max(uRes.y,1.),1.);float h=bed(p),k=11.+(26.-uPeriod)*.72;
  float tr=(p.x+.9)*(1.+h*(1.2+uShoal*1.9))+.16*sin(p.y*4.5+h*3.);
  float cr=smoothstep(.32,.96,.5+.35*sin(tr*k-uTime*1.95)+.25*sin((tr*.72+length(p-vec2(-.28,.08))*.55)*k-uTime*1.55));
  float iso=smoothstep(.055,.012,abs(fract(tr*3.4-uTime*.18)-.5));
  gl_FragColor=vec4(mix(vec3(.055,.062,.058),vec3(.11,.17,.14),h*.85+cr*.4)+vec3(.76,.96,.24)*(iso*.65+cr*h*.58),1.);
}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uTime: { value: 0 }, uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] }, uShoal: { value: info[2] }, uPeriod: { value: periodMin } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const draw = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 1.8 : (now - t0) * 0.001;
      program.uniforms.uShoal.value = info[2]; program.uniforms.uPeriod.value = periodMin;
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(draw);
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uRes.value = [w, h]; if (reduced) draw(t0); };
    sync();
    const ro = new ResizeObserver(sync); ro.observe(host);
    draw(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); gl.getExtension('WEBGL_lose_context')?.loseContext(); gl.canvas.remove(); };
  });
</script>

<main class="shell">
  <header class="ribbon">
    <div>
      <p class="tag">KUSHIRO TRENCH · HOKKAIDO</p>
      <h1>Tsunami Wavefront Refraction</h1>
    </div>
    <div class="ctrls">
      <div class="grp" role="group" aria-label="Bathymetric zones">
        {#each (['shelf', 'slope', 'trench'] as const) as k (k)}
          <button type="button" class={['zbtn', zone === k && 'on']} onclick={() => (zone = k)}>{ZONES[k][0]}</button>
        {/each}
      </div>
      <label class="sld"><span>{periodMin}m</span><input type="range" min="6" max="24" step="1" bind:value={periodMin} /></label>
    </div>
  </header>
  <section class="ocean">
    <div class="gl" bind:this={stageEl}></div>
    <aside class="dock" aria-label="Propagation metrics">
      <div><span>Speed</span><strong>{celerity} m/s</strong></div>
      <div><span>Length</span><strong>{waveKm} km</strong></div>
      <div><span>Shoal</span><strong>{info[2].toFixed(2)}</strong></div>
    </aside>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.13 0.008 110); --srf: oklch(0.175 0.01 110); --ink: oklch(0.96 0.006 105); --mut: oklch(0.885 0.012 108); --acc: oklch(0.88 0.23 126); --ln: oklch(0.32 0.018 112); --font-display: 'Syne Variable', sans-serif; --font-body: 'Space Grotesk Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  .shell { min-height: 100svh; display: grid; grid-template-rows: auto 1fr; }
  .ribbon { background: var(--srf); border-bottom: 1px solid var(--ln); padding: clamp(0.8rem, 2vw, 1.25rem) clamp(1rem, 2.6vw, 1.8rem); display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 0.75rem; }
  .tag, .zbtn, .sld, .dock strong { font-family: var(--font-mono); }
  .tag { margin: 0 0 0.22rem; font-size: 0.74rem; font-weight: 600; color: var(--acc); }
  h1 { margin: 0; font: 700 clamp(1.95rem, 3.6vw, 2.85rem)/1.04 var(--font-display); }
  .ctrls, .grp { display: flex; flex-wrap: wrap; align-items: center; gap: 0.4rem; }
  .zbtn { padding: 0.42rem 0.7rem; border: 1px solid var(--ln); border-radius: 0px; background: var(--bg); color: var(--ink); font-size: 0.75rem; font-weight: 600; cursor: pointer; }
  .zbtn.on { background: var(--acc); border-color: var(--acc); color: oklch(0.12 0.008 110); }
  .zbtn:focus-visible, input:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .sld { display: flex; align-items: center; gap: 0.4rem; font-size: 0.75rem; color: var(--mut); }
  input { width: 7rem; accent-color: var(--acc); }
  .ocean { position: relative; min-height: 24rem; overflow: hidden; }
  .gl { position: absolute; inset: 0; width: 100%; height: 100%; }
  .dock { position: absolute; right: 1rem; bottom: 1rem; z-index: 2; display: grid; grid-template-columns: repeat(3, auto); gap: 0.85rem; padding: 0.7rem 0.9rem; border: 1px solid var(--ln); border-radius: 2px; background: oklch(0.13 0.008 110 / 0.92); }
  .dock span { display: block; font-size: 0.72rem; color: var(--mut); }
  .dock strong { font-size: 0.95rem; font-variant-numeric: tabular-nums; color: var(--acc); }
  @media (max-width: 600px) { .dock { left: 0.85rem; right: 0.85rem; grid-template-columns: repeat(3, 1fr); gap: 0.45rem; } }
  @media (prefers-reduced-motion: reduce) { * { transition: none; animation: none; } }
</style>""",
    ))

    # 4. Shetland Tidal Current Vorticity Atlas (T2, W20)
    entries.append(_make_entry(
        "v9_webgl_ogl_04_shetland_tidal_vorticity",
        "T2",
        "W20_phosphor_optical_lab",
        "Create a T2 tidal current vorticity atlas for Lerwick Sound Stream Lab (Shetland) in Svelte 5.60 with OGL WebGL2, phosphor optical lab OKLCH styling, right-docked telemetry table with tabular figures, tide phase selector, and eddy viscosity slider.",
        "Right-docked phosphor optical sidebar with tabular tidal ledger paired with an OGL WebGL2 double-gyre curl-vorticity shader (`Mesh`, `Program`, `Renderer`, `Triangle`). Define W20 OKLCH tokens and Space Grotesk/Rethink Sans/JetBrains Mono vars in `:global(:root)` (`<=2px` radius), resize via `ResizeObserver` (`renderer.setSize`), guard null GL context, settle under `prefers-reduced-motion`, and release via `cancelAnimationFrame`, `ro.disconnect()`, `WEBGL_lose_context`, and `gl.canvas.remove()`.",
        """<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  type Tide = 'spring' | 'slack' | 'neap';
  const STRAITS = [['yell', 'Yell Sound N', 4.6, 0.92], ['blue', 'Bluemull Gap', 5.4, 1.08], ['bres', 'Bressay Firth', 3.1, 0.74]] as const;
  const TIDES = { spring: ['Spring Flood', 1.35, 0.92], slack: ['Slack Turn', 0.42, 0.34], neap: ['Neap Ebb', 0.85, 0.62] } as const;

  let flowEl = $state<HTMLDivElement | null>(null);
  let tide = $state<Tide>('spring');
  let visc = $state(0.45);

  const meta = $derived(TIDES[tide]);
  const rows = $derived(STRAITS.map(([id, name, kt, curl]) => ({ id, name, drift: (kt * meta[1]).toFixed(1), shear: (curl * meta[1] * (1.25 - visc * 0.5)).toFixed(2) })));

  $effect(() => {
    const host = flowEl;
    if (!host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio, 2), alpha: false, antialias: true }); }
    catch { host.textContent = 'WebGL2 vorticity unavailable.'; return; }
    const gl = renderer.gl;
    if (!gl) { host.textContent = 'WebGL2 context unavailable.'; return; }
    gl.canvas.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(gl.canvas);

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uTime,uAmp,uVisc;uniform vec2 uRes;varying vec2 vUv;
float psi(vec2 p,float t){float a=.24*uAmp*sin(t*.85);return sin(3.14159*(a*p.x*p.x+(1.-2.*a)*p.x))*sin(3.14159*p.y);}
void main(){
  vec2 p=vUv*vec2(2.*(uRes.x/max(uRes.y,1.)),1.);float e=.015,v=psi(p,uTime);
  float spd=clamp(length(vec2(psi(p+vec2(0.,e),uTime)-v,v-psi(p+vec2(e,0.),uTime)))/(e*3.5),0.,1.);
  float ln=smoothstep(.06,.012,abs(fract(v*(10.-uVisc*4.)-uTime*.16)-.5));
  gl_FragColor=vec4(mix(vec3(.035,.075,.065),vec3(.08,.24,.18),spd*.85)+vec3(.32,.94,.62)*(ln*.68+spd*.22),1.);
}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uTime: { value: 0 }, uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] }, uAmp: { value: meta[2] }, uVisc: { value: visc } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const loop = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 1.3 : (now - t0) * 0.001;
      program.uniforms.uAmp.value = meta[2]; program.uniforms.uVisc.value = visc;
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(loop);
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uRes.value = [w, h]; if (reduced) loop(t0); };
    sync();
    const ro = new ResizeObserver(sync); ro.observe(host);
    loop(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); gl.getExtension('WEBGL_lose_context')?.loseContext(); gl.canvas.remove(); };
  });
</script>

<main class="atlas">
  <section class="pane" aria-label="Tidal vorticity flow"><div class="gl" bind:this={flowEl}></div></section>
  <aside class="side">
    <header>
      <p class="eyebrow">LERWICK SOUND LAB · SHETLAND STREAMS</p>
      <h1>Tidal Vorticity Atlas</h1>
    </header>
    <div class="grp" role="group" aria-label="Tidal phase">
      {#each (['spring', 'slack', 'neap'] as const) as k (k)}
        <button type="button" class={['pbtn', tide === k && 'on']} aria-pressed={tide === k} onclick={() => (tide = k)}>{TIDES[k][0]}</button>
      {/each}
    </div>
    <label class="ctl"><span>Eddy Viscosity ({visc.toFixed(2)} m²/s)</span><input type="range" min="0.1" max="0.95" step="0.05" bind:value={visc} /></label>
    <div class="twrap">
      <table>
        <thead><tr><th scope="col">Strait</th><th scope="col">Drift</th><th scope="col">Curl</th></tr></thead>
        <tbody>
          {#each rows as r (r.id)}
            <tr><td>{r.name}</td><td class="num">{r.drift} kt</td><td class="num">{r.shear} s⁻¹</td></tr>
          {/each}
        </tbody>
      </table>
    </div>
  </aside>
</main>

<style>
  :global(:root) { --bg: oklch(0.13 0.014 165); --srf: oklch(0.175 0.018 165); --ink: oklch(0.94 0.032 150); --mut: oklch(0.875 0.03 152); --acc: oklch(0.84 0.19 148); --ln: oklch(0.32 0.032 162); --font-display: 'Space Grotesk Variable', sans-serif; --font-body: 'Rethink Sans Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  .atlas { min-height: 100svh; display: grid; grid-template-columns: minmax(0, 1fr) minmax(18rem, 22rem); }
  .pane { position: relative; min-height: 24rem; min-width: 0; }
  .gl { position: absolute; inset: 0; width: 100%; height: 100%; }
  .side { background: var(--srf); border-left: 1px solid var(--ln); padding: clamp(1.1rem, 2.3vw, 1.7rem); display: grid; align-content: start; gap: 1rem; box-sizing: border-box; }
  .eyebrow, .pbtn, .ctl, th, .num { font-family: var(--font-mono); }
  .eyebrow { margin: 0 0 0.28rem; font-size: 0.74rem; font-weight: 600; letter-spacing: 0.11em; color: var(--acc); }
  h1 { margin: 0; font: 700 clamp(2.05rem, 3.2vw, 2.8rem)/1.04 var(--font-display); }
  .grp { display: flex; flex-wrap: wrap; gap: 0.4rem; }
  .pbtn { padding: 0.44rem 0.68rem; border: 1px solid var(--ln); border-radius: 2px; background: var(--bg); color: var(--ink); font-size: 0.75rem; font-weight: 600; cursor: pointer; }
  .pbtn.on { background: var(--acc); border-color: var(--acc); color: oklch(0.12 0.016 165); }
  .pbtn:focus-visible, input:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .ctl { display: grid; gap: 0.28rem; font-size: 0.76rem; color: var(--mut); }
  input { width: 100%; accent-color: var(--acc); }
  .twrap { overflow-x: auto; border-top: 1px solid var(--ln); padding-top: 0.7rem; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { text-align: left; padding: 0.46rem 0.32rem; border-bottom: 1px solid var(--ln); font-size: 0.84rem; }
  th { font-size: 0.72rem; text-transform: uppercase; color: var(--mut); }
  .num { color: var(--acc); }
  @media (max-width: 820px) { .atlas { grid-template-columns: 1fr; } .side { border-left: 0; border-top: 1px solid var(--ln); } }
  @media (prefers-reduced-motion: reduce) { * { transition: none; animation: none; } }
</style>""",
    ))

    # 5. Alpine Cryosphere Albedo Isolines (T2, W24)
    entries.append(_make_entry(
        "v9_webgl_ogl_05_alpine_cryosphere_albedo",
        "T2",
        "W24_cinema_film_grain_vermilion",
        "Build a T2 alpine snowpack albedo isoline monitor for Monte Rosa Glaciology Post in Svelte 5.60 using OGL WebGL2, 35mm darkroom vermilion OKLCH tokens, panoramic framed shader deck, seasonal firn presets, and solar gain slider.",
        "Three-tier framed panorama (masthead, central OGL WebGL2 ridged-terrain albedo deck, footer telemetry strip) in W24 darkroom vermilion OKLCH tokens and Fraunces/Rethink Sans/JetBrains Mono vars in `:global(:root)` (`<=2px` radius). Compute ridged isolines via `Mesh`/`Program`/`Renderer`/`Triangle`, resize via `ResizeObserver` (`renderer.setSize`), guard null GL context, settle under `prefers-reduced-motion`, and release via `cancelAnimationFrame`, `ro.disconnect()`, `WEBGL_lose_context`, and `gl.canvas.remove()`.",
        """<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  type Season = 'winter' | 'firn' | 'ablation';
  const SEASONS = { winter: ['Late Winter', 2180, 0.34, 0.84], firn: ['Spring Firn', 2890, 0.52, 0.66], ablation: ['August Ablation', 3540, 0.69, 0.43] } as const;

  let deckEl = $state<HTMLDivElement | null>(null);
  let season = $state<Season>('firn');
  let gain = $state(0.62);

  const cur = $derived(SEASONS[season]);
  const flux = $derived(Math.round((1 - cur[3]) * (420 + gain * 480)));

  $effect(() => {
    const el = deckEl;
    if (!el) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio, 2), alpha: false, antialias: true }); }
    catch { el.textContent = 'WebGL2 albedo deck unavailable.'; return; }
    const gl = renderer.gl;
    if (!gl) { el.textContent = 'WebGL2 context unavailable.'; return; }
    gl.canvas.style.cssText = 'width:100%;height:100%;display:block';
    el.appendChild(gl.canvas);

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uTime,uThr,uGain;uniform vec2 uRes;varying vec2 vUv;
float h21(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p),w=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1.,0.)),w.x),mix(h21(i+vec2(0.,1.)),h21(i+vec2(1.,1.)),w.x),w.y);}
float ridge(vec2 p){float s=0.,a=.52;for(int i=0;i<4;i++){float n=1.-abs(vn(p)*2.-1.);s+=n*n*a;p=p*2.06+vec2(1.7,2.3);a*=.5;}return s;}
void main(){
  vec2 p=(vUv-.5)*vec2(uRes.x/max(uRes.y,1.),1.)*3.1;float e=ridge(p+vec2(uTime*.12,-uTime*.08));
  vec3 c=mix(vec3(.11,.1,.105),vec3(.86,.85,.82)*(.72+uGain*.28),smoothstep(uThr-.08,uThr+.14,e));
  c=mix(c,vec3(.24,.22,.22),smoothstep(.045,.01,abs(fract(e*12.)-.5))*.35);
  gl_FragColor=vec4(mix(c,vec3(.92,.28,.18),exp(-abs(e-uThr)*28.)*.92),1.);
}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uTime: { value: 0 }, uRes: { value: [el.clientWidth || 1, el.clientHeight || 1] }, uThr: { value: cur[2] }, uGain: { value: gain } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const frame = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 1.5 : (now - t0) * 0.001;
      program.uniforms.uThr.value = cur[2]; program.uniforms.uGain.value = gain;
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(frame);
    };
    const fit = (): void => { const w = el.clientWidth || 1, h = el.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uRes.value = [w, h]; if (reduced) frame(t0); };
    fit();
    const ro = new ResizeObserver(fit); ro.observe(el);
    frame(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); gl.getExtension('WEBGL_lose_context')?.loseContext(); gl.canvas.remove(); };
  });
</script>

<main class="cryo">
  <header class="head">
    <div>
      <p class="eyebrow">MONTE ROSA GLACIOLOGY POST · 4554M</p>
      <h1>Alpine Cryosphere Albedo Isolines</h1>
    </div>
    <div class="grp" role="group" aria-label="Snowpack season">
      {#each (['winter', 'firn', 'ablation'] as const) as k (k)}
        <button type="button" class={['sbtn', season === k && 'on']} aria-pressed={season === k} onclick={() => (season = k)}>{SEASONS[k][0]}</button>
      {/each}
    </div>
  </header>
  <section class="deck" aria-label="Albedo isoline shader"><div class="gl" bind:this={deckEl}></div></section>
  <footer class="strip">
    <div class="cell"><span>Equilibrium Line</span><strong>{cur[1]} m</strong></div>
    <div class="cell"><span>Reflectance</span><strong>{(cur[3] * 100).toFixed(0)}% α</strong></div>
    <div class="cell"><span>Absorbed Flux</span><strong>{flux} W/m²</strong></div>
    <label class="cell"><span>Solar Gain ({Math.round(gain * 100)}%)</span><input type="range" min="0.2" max="1" step="0.02" bind:value={gain} /></label>
  </footer>
</main>

<style>
  :global(:root) { --bg: oklch(0.125 0.006 25); --srf: oklch(0.17 0.008 25); --ink: oklch(0.955 0.008 70); --mut: oklch(0.88 0.012 68); --acc: oklch(0.68 0.21 26); --hi: oklch(0.88 0.11 36); --ln: oklch(0.32 0.015 26); --font-display: 'Fraunces Variable', Georgia, serif; --font-body: 'Rethink Sans Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  .cryo { min-height: 100svh; padding: clamp(0.9rem, 2.3vw, 1.7rem); display: grid; grid-template-rows: auto 1fr auto; gap: 0.8rem; box-sizing: border-box; }
  .head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 0.8rem; padding-bottom: 0.7rem; border-bottom: 1px solid var(--ln); }
  .eyebrow, .sbtn, .cell { font-family: var(--font-mono); }
  .eyebrow { margin: 0 0 0.24rem; font-size: 0.74rem; font-weight: 600; letter-spacing: 0.12em; color: var(--hi); }
  h1 { margin: 0; font: 600 clamp(2rem, 3.8vw, 3rem)/1.03 var(--font-display); }
  .grp { display: flex; flex-wrap: wrap; gap: 0.4rem; }
  .sbtn { padding: 0.45rem 0.74rem; border: 1px solid var(--ln); border-radius: 0px; background: var(--srf); color: var(--ink); font-size: 0.76rem; font-weight: 600; cursor: pointer; }
  .sbtn.on { background: var(--acc); border-color: var(--acc); color: oklch(0.11 0.006 25); }
  .sbtn:focus-visible, input:focus-visible { outline: 2px solid var(--hi); outline-offset: 2px; }
  .deck { position: relative; min-height: 22rem; border: 1px solid var(--ln); border-radius: 2px; overflow: hidden; }
  .gl { position: absolute; inset: 0; width: 100%; height: 100%; }
  .strip { display: grid; grid-template-columns: repeat(auto-fit, minmax(10rem, 1fr)); gap: 0.65rem; }
  .cell { background: var(--srf); border: 1px solid var(--ln); border-radius: 2px; padding: 0.7rem 0.85rem; display: grid; gap: 0.2rem; }
  .cell span { font-size: 0.74rem; color: var(--mut); }
  .cell strong { font-size: 1.1rem; font-variant-numeric: tabular-nums; }
  input { width: 100%; accent-color: var(--acc); }
  @media (prefers-reduced-motion: reduce) { * { transition: none; animation: none; } }
</style>""",
    ))

    # 6. Canary Islands Lidar Stratigraphy Shader (T3, W26)
    entries.append(_make_entry(
        "v9_webgl_ogl_06_canary_lidar_stratigraphy",
        "T3",
        "W26_midnight_cobalt_blueprint",
        "Create a T3 airborne lidar volcanic stratigraphy shader for Teide Caldera Core Survey (Canary Islands) in Svelte 5.60 with OGL WebGL2, midnight cobalt CAD blueprint OKLCH tokens, top-left title plaque, lithology stratum toggles, and bottom scan-beam dock.",
        "Full-viewport OGL WebGL2 volcanic stratigraphy shader (`Mesh`, `Program`, `Renderer`, `Triangle`) in W26 midnight cobalt + ochre OKLCH tokens and Space Grotesk/Rethink Sans/JetBrains Mono vars in `:global(:root)` (`<=2px` radius). Sweep a lidar beam across folded lithology bands, resize via `ResizeObserver` (`renderer.setSize`), guard null GL context, settle under `prefers-reduced-motion`, and release via `cancelAnimationFrame`, `ro.disconnect()`, `WEBGL_lose_context`, and `gl.canvas.remove()`.",
        """<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  let stageEl = $state<HTMLDivElement | null>(null);
  let phon = $state(true), pum = $state(true), ign = $state(true);
  let pitch = $state(0.58);

  const litCount = $derived(Number(phon) + Number(pum) + Number(ign));

  $effect(() => {
    const host = stageEl;
    if (!host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio, 2), alpha: false, antialias: true }); }
    catch { host.textContent = 'WebGL2 lidar canvas unavailable.'; return; }
    const gl = renderer.gl;
    if (!gl) { host.textContent = 'WebGL2 context unavailable.'; return; }
    gl.canvas.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(gl.canvas);

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uTime,uPitch;uniform vec2 uRes;uniform vec3 uMask;varying vec2 vUv;
void main(){
  float x=vUv.x*(uRes.x/max(uRes.y,1.));
  float d=vUv.y+(sin(x*3.1+.6)*.08+cos(x*6.4-.3)*.03)*(.6+uPitch*.8)+(sin(x*2.2-1.1)*.11+sin(x*8.2)*.018)*.45;
  float id=floor(mod(d*9.,3.)),seam=smoothstep(.045,.01,abs(fract(d*9.)-.5));
  float beam=exp(-abs(vUv.x-fract(uTime*.16))*26.),pulse=exp(-abs(vUv.y-(.5+.34*sin(uTime*.7+x*2.)))*18.);
  vec3 st=id<.5?vec3(.11,.22,.48)*uMask.x:(id<1.5?vec3(.24,.38,.62)*uMask.y:vec3(.76,.61,.28)*uMask.z);
  gl_FragColor=vec4(mix(vec3(.045,.075,.175),st,.78)+vec3(.86,.92,1.)*seam*.32+vec3(.96,.82,.42)*(beam*.55+pulse*beam*.65),1.);
}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uTime: { value: 0 }, uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] }, uPitch: { value: pitch }, uMask: { value: [1, 1, 1] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const draw = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 2.4 : (now - t0) * 0.001;
      program.uniforms.uPitch.value = pitch;
      program.uniforms.uMask.value = [phon ? 1 : 0.18, pum ? 1 : 0.18, ign ? 1 : 0.18];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(draw);
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uRes.value = [w, h]; if (reduced) draw(t0); };
    sync();
    const ro = new ResizeObserver(sync); ro.observe(host);
    draw(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); gl.getExtension('WEBGL_lose_context')?.loseContext(); gl.canvas.remove(); };
  });
</script>

<main class="lidar">
  <div class="gl" bind:this={stageEl}></div>
  <header class="plaque">
    <p class="eyebrow">TEIDE CALDERA SURVEY · LIDAR CORE</p>
    <h1>Canary Stratigraphy Profile</h1>
  </header>
  <footer class="dock">
    <div class="row" role="group" aria-label="Lithology strata">
      <button type="button" class={['chip', phon && 'on']} aria-pressed={phon} onclick={() => (phon = !phon)}>Phonolite</button>
      <button type="button" class={['chip', pum && 'on']} aria-pressed={pum} onclick={() => (pum = !pum)}>Pumice</button>
      <button type="button" class={['chip', ign && 'on']} aria-pressed={ign} onclick={() => (ign = !ign)}>Ignimbrite</button>
    </div>
    <div class="row">
      <label class="ctl"><span>Fold Pitch ({pitch.toFixed(2)})</span><input type="range" min="0.1" max="1" step="0.02" bind:value={pitch} /></label>
      <span class="cnt">{litCount}/3 Strata</span>
    </div>
  </footer>
</main>

<style>
  :global(:root) { --bg: oklch(0.155 0.045 256); --srf: oklch(0.2 0.05 256); --ink: oklch(0.96 0.01 240); --mut: oklch(0.88 0.018 242); --acc: oklch(0.85 0.14 88); --ln: oklch(0.38 0.055 256); --font-display: 'Space Grotesk Variable', sans-serif; --font-body: 'Rethink Sans Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  .lidar { position: relative; min-height: 100svh; overflow: hidden; display: flex; flex-direction: column; justify-content: space-between; padding: clamp(1rem, 2.6vw, 2rem); box-sizing: border-box; gap: 1rem; }
  .gl { position: absolute; inset: 0; width: 100%; height: 100%; }
  .plaque, .dock { position: relative; z-index: 2; background: oklch(0.155 0.045 256 / 0.92); border: 1px solid var(--ln); border-radius: 2px; padding: 0.9rem 1.15rem; }
  .plaque { align-self: flex-start; max-width: min(30rem, 100%); }
  .eyebrow, .chip, .ctl, .cnt { font-family: var(--font-mono); }
  .eyebrow { margin: 0 0 0.28rem; font-size: 0.74rem; font-weight: 600; letter-spacing: 0.12em; color: var(--acc); }
  h1 { margin: 0; font: 700 clamp(2rem, 4vw, 3.05rem)/1.04 var(--font-display); }
  .dock { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.8rem; }
  .row { display: flex; flex-wrap: wrap; align-items: center; gap: 0.45rem; }
  .chip { padding: 0.44rem 0.74rem; border: 1px solid var(--ln); border-radius: 0px; background: var(--srf); color: var(--mut); font-size: 0.76rem; font-weight: 600; cursor: pointer; }
  .chip.on { background: var(--acc); border-color: var(--acc); color: oklch(0.14 0.03 256); }
  .chip:focus-visible, input:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .ctl { display: flex; align-items: center; gap: 0.45rem; font-size: 0.76rem; color: var(--mut); }
  input { width: 7.5rem; accent-color: var(--acc); }
  .cnt { font-size: 0.76rem; font-weight: 600; padding: 0.34rem 0.6rem; border: 1px solid var(--ln); border-radius: 2px; }
  @media (prefers-reduced-motion: reduce) { * { transition: none; animation: none; } }
</style>""",
    ))

    # 7. Baltic Sea Magnetosphere Flux Field (T3, W16)
    entries.append(_make_entry(
        "v9_webgl_ogl_07_baltic_magnetosphere_flux",
        "T3",
        "W16_carbon_acid_telemetry",
        "Build a T3 geomagnetic dipole flux field monitor for Gotland Array (Baltic Sea) in Svelte 5.60 with OGL WebGL2, carbon and acid-lime OKLCH telemetry styling, top-right storm console, bottom-left Kp readout plate, and pointer magnetic perturbation.",
        "Full-bleed OGL WebGL2 dipole-multipole magnetic flux shader (`Mesh`, `Program`, `Renderer`, `Triangle`) in W16 carbon + acid-lime OKLCH tokens and Syne/Space Grotesk/JetBrains Mono vars in `:global(:root)` (`<=2px` radius). Compute bow-shock compressed dipole contours with pointer perturbation, resize via `ResizeObserver` (`renderer.setSize`), guard null GL context, settle under `prefers-reduced-motion`, and release via `cancelAnimationFrame`, `ro.disconnect()`, `WEBGL_lose_context`, and `gl.canvas.remove()`.",
        """<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  type Storm = 'kp2' | 'kp5' | 'kp8';
  const STORMS = { kp2: ['Kp 2', 'Quiet', 18, 0.35], kp5: ['Kp 5', 'G1 Storm', 84, 0.68], kp8: ['Kp 8', 'G4 Severe', 240, 1.0] } as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let storm = $state<Storm>('kp5');
  let tilt = $state(14);
  let ptr = { x: 0.5, y: 0.5 };

  const cur = $derived(STORMS[storm]);
  const tiltRad = $derived((tilt * Math.PI) / 180);

  function onMove(ev: PointerEvent): void {
    const r = hostEl?.getBoundingClientRect();
    if (!r) return;
    ptr.x = Math.max(0, Math.min(1, (ev.clientX - r.left) / (r.width || 1)));
    ptr.y = Math.max(0, Math.min(1, 1 - (ev.clientY - r.top) / (r.height || 1)));
  }

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio, 2), alpha: false, antialias: true }); }
    catch { host.textContent = 'WebGL2 flux view unavailable.'; return; }
    const gl = renderer.gl;
    if (!gl) { host.textContent = 'WebGL2 context unavailable.'; return; }
    gl.canvas.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(gl.canvas);

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uTime,uComp,uTilt;uniform vec2 uRes,uPtr;varying vec2 vUv;
void main(){
  vec2 asp=vec2(uRes.x/max(uRes.y,1.),1.),p=(vUv-.5)*asp*2.5,m=(uPtr-.5)*asp*1.4;
  vec2 q=mat2(cos(uTilt),-sin(uTilt),sin(uTilt),cos(uTilt))*p;float r2=max(dot(q,q),.045);
  float psi=q.x/r2-.35*uComp*q.x+.16*sin(q.y*4.2+uTime*.9)+.22/(length(p-m)+.35);
  float ln=smoothstep(.065,.012,abs(fract(psi*2.4-uTime*.28)-.5)),bow=exp(-abs(p.x+.65-.22*p.y*p.y)*(8.+uComp*4.));
  vec3 c=mix(vec3(.05,.055,.052),vec3(.11,.145,.115),smoothstep(.1,1.4,abs(psi)));
  gl_FragColor=vec4(c+vec3(.76,.97,.24)*(ln*.72+exp(-r2*11.)*.55)+vec3(.42,.88,.68)*bow*(.45+uComp*.45),1.);
}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uTime: { value: 0 }, uRes: { value: [host.clientWidth || 1, host.clientHeight || 1] }, uComp: { value: cur[3] }, uTilt: { value: tiltRad }, uPtr: { value: [ptr.x, ptr.y] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const tick = (now: number): void => {
      program.uniforms.uTime.value = reduced ? 1.6 : (now - t0) * 0.001;
      program.uniforms.uComp.value = cur[3]; program.uniforms.uTilt.value = tiltRad; program.uniforms.uPtr.value = [ptr.x, ptr.y];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(tick);
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uRes.value = [w, h]; if (reduced) tick(t0); };
    sync();
    const ro = new ResizeObserver(sync); ro.observe(host);
    tick(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); gl.getExtension('WEBGL_lose_context')?.loseContext(); gl.canvas.remove(); };
  });
</script>

<main class="mag" onpointermove={onMove}>
  <div class="gl" bind:this={hostEl}></div>
  <section class="console">
    <p class="eyebrow">GOTLAND GEOMAGNETIC ARRAY · BALTIC SEA</p>
    <h1>Magnetosphere Flux Field</h1>
    <div class="row" role="group" aria-label="Geomagnetic storm">
      {#each (['kp2', 'kp5', 'kp8'] as const) as k (k)}
        <button type="button" class={['kbtn', storm === k && 'on']} aria-pressed={storm === k} onclick={() => (storm = k)}>{STORMS[k][0]} · {STORMS[k][1]}</button>
      {/each}
    </div>
    <label class="ctl"><span>Dipole Tilt ({tilt}°)</span><input type="range" min="-35" max="35" step="1" bind:value={tilt} /></label>
  </section>
  <aside class="readout" aria-label="Geomagnetic index">
    <span>DELTA-B</span><strong>+{cur[2]} nT</strong><small>{cur[0]} · {cur[1]}</small>
  </aside>
</main>

<style>
  :global(:root) { --bg: oklch(0.13 0.008 110); --srf: oklch(0.175 0.01 110); --ink: oklch(0.96 0.006 105); --mut: oklch(0.885 0.012 108); --acc: oklch(0.88 0.23 126); --ln: oklch(0.32 0.018 112); --font-display: 'Syne Variable', sans-serif; --font-body: 'Space Grotesk Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  .mag { position: relative; min-height: 100svh; overflow: hidden; display: flex; flex-direction: column; justify-content: space-between; padding: clamp(1rem, 2.5vw, 1.9rem); box-sizing: border-box; gap: 1rem; }
  .gl { position: absolute; inset: 0; width: 100%; height: 100%; }
  .console, .readout { position: relative; z-index: 2; background: oklch(0.13 0.008 110 / 0.92); border: 1px solid var(--ln); border-radius: 2px; display: grid; box-sizing: border-box; }
  .console { align-self: flex-end; width: min(28rem, 100%); padding: 1.05rem 1.2rem; gap: 0.75rem; }
  .eyebrow, .kbtn, .ctl, .readout { font-family: var(--font-mono); }
  .eyebrow { margin: 0; font-size: 0.74rem; font-weight: 600; letter-spacing: 0.11em; color: var(--acc); }
  h1 { margin: 0; font: 700 clamp(1.95rem, 3.8vw, 2.85rem)/1.05 var(--font-display); }
  .row { display: flex; flex-wrap: wrap; gap: 0.4rem; }
  .kbtn { padding: 0.42rem 0.68rem; border: 1px solid var(--ln); border-radius: 0px; background: var(--srf); color: var(--ink); font-size: 0.75rem; font-weight: 600; cursor: pointer; }
  .kbtn.on { background: var(--acc); border-color: var(--acc); color: oklch(0.12 0.008 110); }
  .kbtn:focus-visible, input:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .ctl { display: grid; gap: 0.28rem; font-size: 0.76rem; color: var(--mut); }
  input { width: 100%; accent-color: var(--acc); }
  .readout { align-self: flex-start; padding: 0.7rem 0.95rem; gap: 0.12rem; }
  .readout span, .readout small { font-size: 0.72rem; color: var(--mut); }
  .readout strong { font-size: 1.4rem; color: var(--acc); font-variant-numeric: tabular-nums; }
  @media (prefers-reduced-motion: reduce) { * { transition: none; animation: none; } }
</style>""",
    ))

    return entries


# =============================================================================
# PART 2: 7 Distinct Three.js (`three@0.187.0`) 3D Procedural Rigs
# =============================================================================
def build_three_entries() -> list[tuple[str, dict[str, Any]]]:
    entries: list[tuple[str, dict[str, Any]]] = []

    # 8. Precision Gyroscope Gimbal Rig (T3, W20)
    entries.append(_make_entry(
        "v9_webgl_three_01_gyroscope_gimbal",
        "T3",
        "W20_phosphor_optical_lab",
        "Build a T3 procedural 3D gyroscope gimbal calibration rig for Kiel Inertial Metrology in Svelte 5.60 with Three.js, phosphor optical lab OKLCH styling, nested outer/middle/rotor rings, spin RPM and precession tilt controls, and full WebGL resource teardown.",
        "Three.js (`import * as THREE from 'three'`) 3-axis gyroscope gimbal in W20 phosphor OKLCH (`:global(:root)` Space Grotesk/Rethink Sans/JetBrains Mono, `<=2px` radius). Wrap `$derived(...)`, resize via `ResizeObserver`, settle under `prefers-reduced-motion`, dispose via `scene.traverse`, `renderer.dispose()`, `renderer.forceContextLoss()`, `cancelAnimationFrame`.",
        """<script lang="ts">
  import * as THREE from 'three';

  let stageEl = $state<HTMLDivElement | null>(null);
  let rpm = $state(420), tiltDeg = $state(24), lockOuter = $state(false);

  const omega = $derived((rpm * Math.PI) / 30);
  const tiltRad = $derived((tiltDeg * Math.PI) / 180);
  const precess = $derived(Number((9.81 / Math.max(2.5, omega * 0.42)).toFixed(2)));

  $effect(() => {
    const host = stageEl;
    if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true }); } catch { host.textContent = 'WebGL off.'; return; }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene(); scene.background = new THREE.Color('#091310');
    const camera = new THREE.PerspectiveCamera(42, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 80);
    camera.position.set(0.3, 1.8, 5.3); camera.lookAt(0, 0, 0);

    const kL = new THREE.DirectionalLight('#d9fff0', 2.2); kL.position.set(4, 6, 5);
    const grid = new THREE.GridHelper(12, 20, 0x26a36c, 0x123828); grid.position.y = -2;
    scene.add(new THREE.AmbientLight('#6ee7b7', 0.65), kL, grid);

    const std = (color: string, metalness = 0.7) => new THREE.MeshStandardMaterial({ color, metalness, roughness: 0.26 });
    const put = (p: THREE.Object3D, g: THREE.BufferGeometry, m: THREE.Material, y = 0, rx = 0, ry = 0) => { const o = new THREE.Mesh(g, m); o.position.y = y; o.rotation.set(rx, ry, 0); p.add(o); };
    const mOut = std('#295747'), mIn = std('#45c98f', 0.65), mBr = std('#d7c572', 0.8), mAx = std('#9cf2cb', 0.6);

    put(scene, new THREE.CylinderGeometry(0.42, 0.8, 0.5, 20), mOut, -1.75);
    const outer = new THREE.Group(), inner = new THREE.Group(), rotor = new THREE.Group();
    put(outer, new THREE.TorusGeometry(1.7, 0.08, 14, 52), mOut);
    put(inner, new THREE.TorusGeometry(1.34, 0.07, 14, 52), mIn, 0, 0, Math.PI / 2);
    put(inner, new THREE.CylinderGeometry(0.05, 0.05, 2.5, 12), mAx);
    put(rotor, new THREE.CylinderGeometry(0.9, 0.9, 0.16, 32), mBr);
    put(rotor, new THREE.TorusGeometry(0.93, 0.11, 12, 36), mBr, 0, Math.PI / 2);
    inner.add(rotor); outer.add(inner); scene.add(outer);

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();
    const frame = (now: number): void => {
      const t = reduced ? 1.35 : (now - t0) * 0.001;
      outer.rotation.y = lockOuter ? 0.32 : t * 0.48;
      inner.rotation.x = tiltRad + Math.sin(t * 0.9) * 0.14;
      rotor.rotation.y = t * Math.min(8, omega * 0.09);
      renderer.render(scene, camera);
      if (!reduced) rafId = requestAnimationFrame(frame);
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; camera.aspect = w / h; camera.updateProjectionMatrix(); renderer.setSize(w, h, false); if (reduced) frame(t0); };
    sync();
    const ro = new ResizeObserver(sync); ro.observe(host);
    frame(t0);

    return () => {
      cancelAnimationFrame(rafId); ro.disconnect();
      scene.traverse((o) => { if (o instanceof THREE.Mesh || o instanceof THREE.Line) { o.geometry.dispose(); (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose()); } });
      renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove();
    };
  });
</script>

<main class="gyro">
  <div class="gl" bind:this={stageEl}></div>
  <aside class="badge"><span>PRECESSION Ω</span><strong>{precess} rad/s</strong></aside>
  <section class="panel">
    <p class="eyebrow">KIEL METROLOGY · GIMBAL</p>
    <h1>Precision Gyroscope Rig</h1>
    <div class="slds">
      <label><span>Spin ({rpm} RPM)</span><input type="range" min="120" max="960" step="20" bind:value={rpm} /></label>
      <label><span>Pitch ({tiltDeg}°)</span><input type="range" min="-45" max="45" step="1" bind:value={tiltDeg} /></label>
    </div>
    <div class="act">
      <button type="button" class={['lbtn', lockOuter && 'on']} onclick={() => (lockOuter = !lockOuter)}>{lockOuter ? 'Yoke Locked' : 'Lock Yoke'}</button>
      <span class="rd">ω = {omega.toFixed(1)} rad/s</span>
    </div>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.13 0.014 165); --srf: oklch(0.175 0.018 165); --ink: oklch(0.94 0.032 150); --mut: oklch(0.875 0.03 152); --acc: oklch(0.84 0.19 148); --ln: oklch(0.32 0.032 162); --font-display: 'Space Grotesk Variable', sans-serif; --font-body: 'Rethink Sans Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  .gyro { position: relative; min-height: 100svh; overflow: hidden; display: flex; flex-direction: column; justify-content: flex-end; padding: 1.2rem; box-sizing: border-box; gap: 0.7rem; }
  .gl { position: absolute; inset: 0; }
  .badge, .panel { position: relative; z-index: 2; background: oklch(0.132 0.015 165 / 0.92); border: 1px solid var(--ln); border-radius: 2px; display: grid; }
  .badge { position: absolute; top: 1rem; right: 1rem; padding: 0.48rem 0.72rem; font-family: var(--font-mono); }
  .badge span { font-size: 0.7rem; color: var(--mut); }
  .badge strong { font-size: 0.96rem; color: var(--acc); font-variant-numeric: tabular-nums; }
  .panel { width: min(26rem, 100%); padding: 1rem 1.15rem; gap: 0.65rem; box-sizing: border-box; }
  .eyebrow, label, .lbtn, .rd { font-family: var(--font-mono); }
  .eyebrow { margin: 0; font-size: 0.74rem; font-weight: 600; color: var(--acc); }
  h1 { margin: 0; font: 700 clamp(2rem, 3.8vw, 2.8rem)/1.04 var(--font-display); }
  .slds { display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.6rem; }
  label { display: grid; gap: 0.2rem; font-size: 0.75rem; color: var(--mut); }
  input { width: 100%; accent-color: var(--acc); }
  .act { display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; }
  .lbtn { padding: 0.4rem 0.68rem; border: 1px solid var(--ln); border-radius: 0px; background: var(--srf); color: var(--ink); font-size: 0.75rem; font-weight: 600; cursor: pointer; }
  .lbtn.on { background: var(--acc); border-color: var(--acc); color: oklch(0.12 0.015 165); }
  .lbtn:focus-visible, input:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .rd { font-size: 0.75rem; color: var(--mut); font-variant-numeric: tabular-nums; }
  @media (max-width: 600px) { .badge { position: relative; top: auto; right: auto; align-self: flex-start; } .slds { grid-template-columns: 1fr; } }
  @media (prefers-reduced-motion: reduce) { * { transition: none; animation: none; } }
</style>""",
    ))

    # 9. Quartz Crystal Diffraction Spectrometer (T3, W24)
    entries.append(_make_entry(
        "v9_webgl_three_02_quartz_diffraction",
        "T3",
        "W24_cinema_film_grain_vermilion",
        "Create a T3 3D quartz crystal X-ray diffraction spectrometer for Freiberg Crystallography Bench in Svelte 5.60 with Three.js, 35mm darkroom vermilion OKLCH palette, split inspector column, crystal cut presets (AT-Cut, BT-Cut, Z-Cut), wavelength slider, and complete GPU cleanup.",
        "Split Three.js XRD spectrometer (`import * as THREE from 'three'`) in W24 vermilion OKLCH (`:global(:root)` Fraunces/Rethink Sans/JetBrains Mono, `<=2px` radius). Hexagonal quartz prism + Bragg detector arm via `$derived(...)`, `ResizeObserver`, `prefers-reduced-motion`, full `scene.traverse` + `renderer.dispose()` + `forceContextLoss()` + `cancelAnimationFrame`.",
        """<script lang="ts">
  import * as THREE from 'three';

  type CutId = 'at' | 'bt' | 'zcut';
  const CUTS = { at: ['AT (101)', 3.34, 35.2], bt: ['BT (110)', 2.46, -49], zcut: ['Z (100)', 4.25, 0] } as const;

  let boxEl = $state<HTMLDivElement | null>(null);
  let cut = $state<CutId>('at'), lam = $state(1.54);

  const cur = $derived(CUTS[cut]);
  const bragg = $derived(Math.asin(Math.min(0.95, lam / (2 * cur[1]))));
  const twoTheta = $derived(Number(((bragg * 360) / Math.PI).toFixed(1)));
  const tiltRad = $derived((cur[2] * Math.PI) / 180);

  $effect(() => {
    const host = boxEl;
    if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true }); } catch { host.textContent = 'WebGL off.'; return; }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene(); scene.background = new THREE.Color('#130f0f');
    const camera = new THREE.PerspectiveCamera(40, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 60);
    camera.position.set(0.4, 2.3, 5.5); camera.lookAt(0, 0.1, 0);

    const kL = new THREE.DirectionalLight('#fff2e8', 2.1); kL.position.set(4, 5, 4);
    scene.add(new THREE.AmbientLight('#f2c8b8', 0.65), kL);

    const add = (p: THREE.Object3D, g: THREE.BufferGeometry, m: THREE.Material, x = 0, y = 0, rx = 0, rz = 0) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, 0); o.rotation.set(rx, 0, rz); p.add(o); };
    const mRg = new THREE.MeshStandardMaterial({ color: '#6b5b56', metalness: 0.7, roughness: 0.3 });
    const mCr = new THREE.MeshStandardMaterial({ color: '#f2e8df', roughness: 0.2, metalness: 0.25, transparent: true, opacity: 0.85 });
    const mBm = new THREE.MeshBasicMaterial({ color: '#f25338' });

    add(scene, new THREE.CylinderGeometry(1.5, 1.7, 0.24, 32), mRg, 0, -1.2);
    add(scene, new THREE.TorusGeometry(2.3, 0.04, 10, 56), mRg, 0, -0.15, Math.PI / 2);

    const crystal = new THREE.Group(), cGeo = new THREE.ConeGeometry(0.58, 0.56, 6);
    add(crystal, new THREE.CylinderGeometry(0.58, 0.58, 1.4, 6), mCr);
    add(crystal, cGeo, mCr, 0, 0.98); add(crystal, cGeo, mCr, 0, -0.98, Math.PI);

    const bGeo = new THREE.CylinderGeometry(0.032, 0.032, 2.4, 8), arm = new THREE.Group();
    add(scene, bGeo, mBm, -1.2, 0, 0, Math.PI / 2);
    add(arm, bGeo, mBm, 1.2, 0, 0, Math.PI / 2);
    add(arm, new THREE.BoxGeometry(0.32, 0.4, 0.32), mRg, 2.3);
    scene.add(crystal, arm);

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();
    const tick = (now: number): void => {
      const t = reduced ? 1.2 : (now - t0) * 0.001;
      crystal.rotation.set(0, t * 0.55, tiltRad * 0.35 + Math.sin(t * 0.7) * 0.06);
      arm.rotation.y = -(bragg * 2 + Math.sin(t * 0.9) * 0.04);
      renderer.render(scene, camera);
      if (!reduced) rafId = requestAnimationFrame(tick);
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; camera.aspect = w / h; camera.updateProjectionMatrix(); renderer.setSize(w, h, false); if (reduced) tick(t0); };
    sync();
    const ro = new ResizeObserver(sync); ro.observe(host);
    tick(t0);

    return () => {
      cancelAnimationFrame(rafId); ro.disconnect();
      scene.traverse((o) => { if (o instanceof THREE.Mesh || o instanceof THREE.Line) { o.geometry.dispose(); (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose()); } });
      renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove();
    };
  });
</script>

<main class="xrd">
  <aside class="insp">
    <p class="eyebrow">FREIBERG XRD LAB</p>
    <h1>Quartz Diffraction Bench</h1>
    <div class="tabs" role="tablist" aria-label="Quartz cut">
      {#each (['at', 'bt', 'zcut'] as const) as k (k)}
        <button type="button" role="tab" aria-selected={cut === k} class={['cbtn', cut === k && 'on']} onclick={() => (cut = k)}>{CUTS[k][0]}</button>
      {/each}
    </div>
    <label class="ctl"><span>λ {lam.toFixed(2)} Å</span><input type="range" min="0.71" max="2.29" step="0.02" bind:value={lam} /></label>
    <div class="specs"><span>d = {cur[1]} Å</span><strong>2θ = {twoTheta}°</strong></div>
  </aside>
  <section class="stage"><div class="gl" bind:this={boxEl}></div></section>
</main>

<style>
  :global(:root) { --bg: oklch(0.125 0.006 25); --srf: oklch(0.168 0.008 25); --ink: oklch(0.955 0.008 70); --mut: oklch(0.88 0.012 68); --acc: oklch(0.68 0.21 26); --hi: oklch(0.88 0.11 36); --ln: oklch(0.32 0.015 26); --font-display: 'Fraunces Variable', Georgia, serif; --font-body: 'Rethink Sans Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  .xrd { min-height: 100svh; display: grid; grid-template-columns: minmax(16rem, 20rem) minmax(0, 1fr); }
  .insp { background: var(--srf); border-right: 1px solid var(--ln); padding: 1.25rem; display: grid; align-content: start; gap: 0.85rem; }
  .eyebrow, .cbtn, .ctl, .specs { font-family: var(--font-mono); }
  .eyebrow { margin: 0; font-size: 0.74rem; font-weight: 600; color: var(--hi); }
  h1 { margin: 0; font: 600 clamp(2.1rem, 3.2vw, 2.8rem)/1.03 var(--font-display); }
  .tabs, .ctl { display: grid; gap: 0.32rem; }
  .cbtn { text-align: left; padding: 0.45rem 0.68rem; border: 1px solid var(--ln); border-radius: 0px; background: var(--bg); color: var(--ink); font-size: 0.76rem; font-weight: 600; cursor: pointer; }
  .cbtn.on { background: var(--acc); border-color: var(--acc); color: oklch(0.11 0.006 25); }
  .cbtn:focus-visible, input:focus-visible { outline: 2px solid var(--hi); outline-offset: 2px; }
  .ctl { font-size: 0.76rem; color: var(--mut); }
  input { width: 100%; accent-color: var(--acc); }
  .specs { display: flex; justify-content: space-between; padding-top: 0.65rem; border-top: 1px solid var(--ln); font-size: 0.88rem; color: var(--mut); font-variant-numeric: tabular-nums; }
  .specs strong { color: var(--hi); }
  .stage { position: relative; min-height: 24rem; }
  .gl { position: absolute; inset: 0; width: 100%; height: 100%; }
  @media (max-width: 820px) { .xrd { grid-template-columns: 1fr; } .insp { border-right: 0; border-bottom: 1px solid var(--ln); } }
  @media (prefers-reduced-motion: reduce) { * { transition: none; animation: none; } }
</style>""",
    ))

    # 10. Offshore Helical Wind Turbine Stage (T2, W26)
    entries.append(_make_entry(
        "v9_webgl_three_03_helical_wind_turbine",
        "T2",
        "W26_midnight_cobalt_blueprint",
        "Design a T2 offshore vertical-axis helical wind turbine visualizer for Esbjerg Aero-Marine Lab in Svelte 5.60 using Three.js, midnight cobalt CAD blueprint OKLCH styling, top header and bottom telemetry deck, wind speed and sea-state controls, and clean GPU disposal.",
        "Three-band CAD viewport (header, Three.js helical turbine, footer strip) in W26 cobalt + amber OKLCH (`:global(:root)` Space Grotesk/Rethink Sans/JetBrains Mono, `<=2px` radius). 3 `CatmullRomCurve3` + `TubeGeometry` blades, `$derived(...)` yield, `ResizeObserver`, `prefers-reduced-motion`, full `scene.traverse` + `renderer.dispose()` + `forceContextLoss()` + `cancelAnimationFrame`.",
        """<script lang="ts">
  import * as THREE from 'three';

  type Sea = 'calm' | 'mod' | 'gale';
  const SEAS = { calm: ['Bft 3', 0.14, 7.5], mod: ['Bft 6', 0.32, 13], gale: ['Bft 8', 0.56, 19.5] } as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let sea = $state<Sea>('mod'), wind = $state(13);

  const cur = $derived(SEAS[sea]);
  const kw = $derived(Math.round(Math.min(3400, 0.1003 * Math.pow(wind, 3))));
  const tsr = $derived(Number((2.4 + wind * 0.09).toFixed(2)));

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true }); } catch { host.textContent = 'WebGL off.'; return; }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene(); scene.background = new THREE.Color('#0c1733');
    const camera = new THREE.PerspectiveCamera(42, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 100);
    camera.position.set(0, 1.4, 6.2); camera.lookAt(0, 0.35, 0);

    const sun = new THREE.DirectionalLight('#ffffff', 2.1); sun.position.set(5, 7, 5);
    scene.add(new THREE.AmbientLight('#b8d4ff', 0.65), sun);

    const mMast = new THREE.MeshStandardMaterial({ color: '#84a9e6', metalness: 0.65, roughness: 0.3 });
    const mBlade = new THREE.MeshStandardMaterial({ color: '#f2c86b', metalness: 0.45, roughness: 0.28 });
    const seaMesh = new THREE.Mesh(new THREE.PlaneGeometry(14, 10, 20, 14), new THREE.MeshBasicMaterial({ color: '#3b6fc2', wireframe: true }));
    seaMesh.rotation.x = -Math.PI / 2; seaMesh.position.y = -1.75;

    const rig = new THREE.Group(), rotor = new THREE.Group();
    const spar = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.52, 0.9, 18), mMast); spar.position.y = -1.35;
    const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.13, 3.6, 16), mMast); mast.position.y = 0.55;
    rotor.add(mast);

    for (let b = 0; b < 3; b++) {
      const a0 = (b / 3) * Math.PI * 2;
      const pts = Array.from({ length: 17 }, (_, i) => {
        const u0 = i / 16, r = 1.12 * Math.sin(u0 * Math.PI * 0.88 + 0.18), th = a0 + u0 * 1.45;
        return new THREE.Vector3(Math.cos(th) * r, -0.85 + u0 * 2.95, Math.sin(th) * r);
      });
      rotor.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 26, 0.068, 8, false), mBlade));
    }
    rig.add(spar, rotor); scene.add(seaMesh, rig);

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();
    const draw = (now: number): void => {
      const t = reduced ? 1.1 : (now - t0) * 0.001;
      rotor.rotation.y = t * (0.55 + wind * 0.14);
      rig.rotation.z = Math.sin(t * 1.1) * cur[1] * 0.18;
      seaMesh.position.y = -1.75 + Math.sin(t * 1.4) * cur[1] * 0.12;
      renderer.render(scene, camera);
      if (!reduced) rafId = requestAnimationFrame(draw);
    };
    const fit = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; camera.aspect = w / h; camera.updateProjectionMatrix(); renderer.setSize(w, h, false); if (reduced) draw(t0); };
    fit();
    const ro = new ResizeObserver(fit); ro.observe(host);
    draw(t0);

    return () => {
      cancelAnimationFrame(rafId); ro.disconnect();
      scene.traverse((o) => { if (o instanceof THREE.Mesh || o instanceof THREE.Line) { o.geometry.dispose(); (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose()); } });
      renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove();
    };
  });
</script>

<main class="aero">
  <header class="bar">
    <div>
      <p class="eyebrow">ESBJERG LAB · HELICAL VAWT</p>
      <h1>Offshore Helical Wind Turbine</h1>
    </div>
    <div class="grp" role="group" aria-label="Sea states">
      {#each (['calm', 'mod', 'gale'] as const) as k (k)}
        <button type="button" class={['sbtn', sea === k && 'on']} onclick={() => { sea = k; wind = SEAS[k][2]; }}>{SEAS[k][0]}</button>
      {/each}
    </div>
  </header>
  <section class="view"><div class="gl" bind:this={hostEl}></div></section>
  <footer class="strip">
    <label class="sld"><span>Wind ({wind.toFixed(1)} m/s)</span><input type="range" min="4" max="24" step="0.5" bind:value={wind} /></label>
    <div class="st"><span>Yield</span><strong>{kw.toLocaleString()} kW</strong></div>
    <div class="st"><span>TSR</span><strong>{tsr} λ</strong></div>
  </footer>
</main>

<style>
  :global(:root) { --bg: oklch(0.155 0.045 256); --srf: oklch(0.198 0.05 256); --ink: oklch(0.96 0.01 240); --mut: oklch(0.88 0.018 242); --acc: oklch(0.85 0.14 88); --ln: oklch(0.36 0.055 256); --font-display: 'Space Grotesk Variable', sans-serif; --font-body: 'Rethink Sans Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  .aero { min-height: 100svh; display: grid; grid-template-rows: auto 1fr auto; }
  .bar, .strip { background: var(--srf); padding: 0.85rem 1.3rem; }
  .bar { border-bottom: 1px solid var(--ln); display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 0.7rem; }
  .eyebrow, .sbtn, .sld, .st { font-family: var(--font-mono); }
  .eyebrow { margin: 0 0 0.2rem; font-size: 0.74rem; font-weight: 600; color: var(--acc); }
  h1 { margin: 0; font: 700 clamp(2rem, 3.6vw, 2.8rem)/1.04 var(--font-display); }
  .grp { display: flex; gap: 0.4rem; }
  .sbtn { padding: 0.42rem 0.7rem; border: 1px solid var(--ln); border-radius: 0px; background: var(--bg); color: var(--ink); font-size: 0.75rem; font-weight: 600; cursor: pointer; }
  .sbtn.on { background: var(--acc); border-color: var(--acc); color: oklch(0.14 0.03 256); }
  .sbtn:focus-visible, input:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .view { position: relative; min-height: 22rem; }
  .gl { position: absolute; inset: 0; width: 100%; height: 100%; }
  .strip { border-top: 1px solid var(--ln); display: grid; grid-template-columns: minmax(11rem, 1.5fr) repeat(2, 1fr); gap: 0.8rem; align-items: center; }
  .sld, .st { display: grid; gap: 0.18rem; }
  .sld span, .st span { font-size: 0.73rem; color: var(--mut); }
  .st strong { font-size: 1.05rem; color: var(--acc); font-variant-numeric: tabular-nums; }
  input { width: 100%; accent-color: var(--acc); }
  @media (max-width: 720px) { .strip { grid-template-columns: repeat(2, 1fr); } .sld { grid-column: 1 / -1; } }
  @media (prefers-reduced-motion: reduce) { * { transition: none; animation: none; } }
</style>""",
    ))

    # 11. Modular Space-Frame Truss Inspector (T2, W16)
    entries.append(_make_entry(
        "v9_webgl_three_04_spaceframe_truss",
        "T2",
        "W16_carbon_acid_telemetry",
        "Build a T2 modular 3D space-frame octet truss inspector for Delft Structural Pavilion in Svelte 5.60 with Three.js, carbon and acid-lime OKLCH telemetry styling, right-hand structural load sidebar, load-case selector, deflection gain slider, and full GPU resource disposal.",
        "Right-sidebar Three.js octet truss (`import * as THREE from 'three'`) in W16 carbon + acid-lime OKLCH (`:global(:root)` Syne/Space Grotesk/JetBrains Mono, `<=2px` radius). Quaternion-aligned struts, `$derived(...)` stress/flex, `ResizeObserver`, `prefers-reduced-motion`, full `scene.traverse` + `renderer.dispose()` + `forceContextLoss()` + `cancelAnimationFrame`.",
        """<script lang="ts">
  import * as THREE from 'three';

  type CaseId = 'dead' | 'snow' | 'wind';
  const CASES = { dead: ['Dead 1.8', 0.35, 64], snow: ['Snow 3.4', 0.72, 128], wind: ['Wind 2.9', 0.96, 152] } as const;

  let boxEl = $state<HTMLDivElement | null>(null);
  let load = $state<CaseId>('snow'), gain = $state(1);

  const cur = $derived(CASES[load]);
  const stress = $derived(Math.round(cur[2] * gain));
  const defl = $derived(Number((cur[1] * gain * 18.4).toFixed(1)));

  $effect(() => {
    const host = boxEl;
    if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true }); } catch { host.textContent = 'WebGL off.'; return; }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene(); scene.background = new THREE.Color('#0c0e0c');
    const camera = new THREE.PerspectiveCamera(42, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 80);
    camera.position.set(4.6, 3.1, 5.2); camera.lookAt(0, 0, 0);

    const kL = new THREE.DirectionalLight('#ffffff', 2); kL.position.set(5, 8, 5);
    scene.add(new THREE.AmbientLight('#b7f53c', 0.65), kL);

    const std = (color: string, metalness = 0.65) => new THREE.MeshStandardMaterial({ color, metalness, roughness: 0.28 });
    const mNode = std('#c4f93e', 0.55), mChord = std('#5c6659', 0.75), mDiag = std('#8ab838');

    const grp = new THREE.Group(), nGeo = new THREE.SphereGeometry(0.1, 10, 10), up = new THREE.Vector3(0, 1, 0);
    const link = (a: THREE.Vector3, b: THREE.Vector3, mat: THREE.Material): void => {
      const d = new THREE.Vector3().subVectors(b, a);
      const m = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.032, d.length(), 8), mat);
      m.position.copy(a).addScaledVector(d, 0.5); m.quaternion.setFromUnitVectors(up, d.normalize()); grp.add(m);
    };
    const layer = (nx: number, nz: number, y: number): THREE.Vector3[][] =>
      Array.from({ length: nx }, (_, x) => Array.from({ length: nz }, (_, z) => {
        const v = new THREE.Vector3((x - (nx - 1) / 2) * 1.25, y, (z - (nz - 1) / 2) * 1.25);
        const s = new THREE.Mesh(nGeo, mNode); s.position.copy(v); grp.add(s); return v;
      }));
    const top = layer(4, 3, 0.5), bot = layer(3, 2, -0.5);
    for (let x = 0; x < 4; x++) for (let z = 0; z < 3; z++) { if (x < 3) link(top[x][z], top[x + 1][z], mChord); if (z < 2) link(top[x][z], top[x][z + 1], mChord); }
    for (let x = 0; x < 3; x++) for (let z = 0; z < 2; z++) {
      const b = bot[x][z];
      if (x < 2) link(b, bot[x + 1][z], mChord); if (z < 1) link(b, bot[x][z + 1], mChord);
      for (const [dx, dz] of [[0, 0], [1, 0], [0, 1], [1, 1]]) link(b, top[x + dx][z + dz], mDiag);
    }
    scene.add(grp);

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();
    const loop = (now: number): void => {
      const t = reduced ? 0.9 : (now - t0) * 0.001;
      grp.rotation.set(Math.sin(t * 0.8) * 0.07 * cur[1] * gain, t * 0.34, 0);
      grp.position.y = Math.sin(t * 1.4) * 0.08 * cur[1];
      renderer.render(scene, camera);
      if (!reduced) rafId = requestAnimationFrame(loop);
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; camera.aspect = w / h; camera.updateProjectionMatrix(); renderer.setSize(w, h, false); if (reduced) loop(t0); };
    sync();
    const ro = new ResizeObserver(sync); ro.observe(host);
    loop(t0);

    return () => {
      cancelAnimationFrame(rafId); ro.disconnect();
      scene.traverse((o) => { if (o instanceof THREE.Mesh || o instanceof THREE.Line) { o.geometry.dispose(); (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose()); } });
      renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove();
    };
  });
</script>

<main class="truss">
  <section class="pane"><div class="gl" bind:this={boxEl}></div></section>
  <aside class="side">
    <p class="eyebrow">DELFT PAVILION · OCTET</p>
    <h1>Space-Frame Truss</h1>
    <div class="list" role="group" aria-label="Load cases">
      {#each (['dead', 'snow', 'wind'] as const) as k (k)}
        <button type="button" class={['cbtn', load === k && 'on']} onclick={() => (load = k)}>{CASES[k][0]} kN/m²</button>
      {/each}
    </div>
    <label class="ctl"><span>Gain ({gain.toFixed(2)}×)</span><input type="range" min="0.4" max="1.8" step="0.05" bind:value={gain} /></label>
    <div class="specs"><span>{stress} MPa</span><strong>{defl} mm</strong></div>
  </aside>
</main>

<style>
  :global(:root) { --bg: oklch(0.13 0.008 110); --srf: oklch(0.175 0.01 110); --ink: oklch(0.96 0.006 105); --mut: oklch(0.885 0.012 108); --acc: oklch(0.88 0.23 126); --ln: oklch(0.32 0.018 112); --font-display: 'Syne Variable', sans-serif; --font-body: 'Space Grotesk Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  .truss { min-height: 100svh; display: grid; grid-template-columns: 1fr minmax(16rem, 20rem); }
  .pane { position: relative; min-height: 24rem; }
  .gl { position: absolute; inset: 0; }
  .side { background: var(--srf); border-left: 1px solid var(--ln); padding: 1.25rem; display: grid; align-content: start; gap: 0.85rem; }
  .eyebrow, .cbtn, .ctl, .specs { font-family: var(--font-mono); }
  .eyebrow { margin: 0; font-size: 0.74rem; font-weight: 600; color: var(--acc); }
  h1 { margin: 0; font: 700 clamp(2rem, 3.2vw, 2.75rem)/1.04 var(--font-display); }
  .list, .ctl { display: grid; gap: 0.32rem; }
  .cbtn { text-align: left; padding: 0.45rem 0.68rem; border: 1px solid var(--ln); border-radius: 0px; background: var(--bg); color: var(--ink); font-size: 0.75rem; font-weight: 600; cursor: pointer; }
  .cbtn.on { background: var(--acc); border-color: var(--acc); color: oklch(0.12 0.008 110); }
  .cbtn:focus-visible, input:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .ctl { font-size: 0.75rem; color: var(--mut); }
  input { width: 100%; accent-color: var(--acc); }
  .specs { display: flex; justify-content: space-between; padding-top: 0.65rem; border-top: 1px solid var(--ln); font-size: 0.9rem; color: var(--mut); font-variant-numeric: tabular-nums; }
  .specs strong { color: var(--acc); }
  @media (max-width: 820px) { .truss { grid-template-columns: 1fr; } .side { border-left: 0; border-top: 1px solid var(--ln); } }
  @media (prefers-reduced-motion: reduce) { * { transition: none; animation: none; } }
</style>""",
    ))

    # 12. Acoustic Helmholtz Resonator Chamber (T3, W20)
    entries.append(_make_entry(
        "v9_webgl_three_05_helmholtz_resonator",
        "T3",
        "W20_phosphor_optical_lab",
        "Create a T3 3D cutaway acoustic Helmholtz resonator chamber for Tampere Vibro-Acoustics in Svelte 5.60 using Three.js, phosphor optical lab OKLCH styling, top-left masthead and bottom-right acoustic console, neck-length slider, harmonic mode buttons, and clean GPU disposal.",
        "Three.js cutaway Helmholtz chamber (`import * as THREE from 'three'`) with `LatheGeometry` shell + standing-wave rings in W20 phosphor OKLCH (`:global(:root)` Space Grotesk/Rethink Sans/JetBrains Mono, `<=2px` radius). Derive Hz via `$derived(...)`, `ResizeObserver`, `prefers-reduced-motion`, full `scene.traverse` + `renderer.dispose()` + `forceContextLoss()` + `cancelAnimationFrame`.",
        """<script lang="ts">
  import * as THREE from 'three';

  type ModeId = 'm1' | 'm2' | 'm3';
  const MODES = { m1: ['f₀', 1, 0.35], m2: ['2f₀', 2, 0.62], m3: ['3f₀', 3, 0.88] } as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let mode = $state<ModeId>('m2'), neckMm = $state(95);

  const cur = $derived(MODES[mode]);
  const hz = $derived(Math.round((343 / (2 * Math.PI)) * Math.sqrt(0.0028 / (0.0065 * (neckMm / 1000))) * cur[1]));

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true }); } catch { host.textContent = 'WebGL off.'; return; }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene(); scene.background = new THREE.Color('#08120f');
    const camera = new THREE.PerspectiveCamera(42, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 80);
    camera.position.set(0.2, 1.35, 5.4); camera.lookAt(0, 0.1, 0);

    const kL = new THREE.DirectionalLight('#dcfff0', 2.1); kL.position.set(4, 5, 5);
    scene.add(new THREE.AmbientLight('#5bf7ad', 0.6), kL);

    const std = (color: string, side: THREE.Side = THREE.FrontSide) => new THREE.MeshStandardMaterial({ color, metalness: 0.55, roughness: 0.3, side });
    const mSh = std('#204539', THREE.DoubleSide), mFl = std('#45d495');
    const mWv = new THREE.MeshStandardMaterial({ color: '#5bf7ad', emissive: '#176b45', roughness: 0.25 });

    const prof = [[0.01, -1.3], [1.05, -1.2], [1.5, -0.4], [1.48, 0.3], [0.9, 0.95], [0.44, 1.15], [0.44, 1.85]].map(([x, y]) => new THREE.Vector2(x, y));
    const grp = new THREE.Group();
    const neckRing = new THREE.Mesh(new THREE.TorusGeometry(0.52, 0.06, 10, 28), mFl);
    neckRing.rotation.x = Math.PI / 2; neckRing.position.y = 1.85;
    grp.add(new THREE.Mesh(new THREE.LatheGeometry(prof, 32, 0.65, Math.PI * 1.48), mSh), neckRing);

    const rings = [0, 1, 2, 3, 4].map((i) => {
      const rg = new THREE.Mesh(new THREE.TorusGeometry(0.45 + Math.sin(((i + 0.5) / 5) * Math.PI) * 0.6, 0.042, 10, 28), mWv);
      rg.rotation.x = Math.PI / 2; rg.position.y = -0.9 + i * 0.5; grp.add(rg); return rg;
    });
    const core = new THREE.Mesh(new THREE.IcosahedronGeometry(0.32, 1), mFl);
    grp.add(core); scene.add(grp);

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();
    const frame = (now: number): void => {
      const t = reduced ? 1.25 : (now - t0) * 0.001;
      grp.rotation.y = -0.35 + Math.sin(t * 0.48) * 0.42;
      neckRing.position.y = 1.65 + ((neckMm - 40) / 140) * 0.35;
      rings.forEach((rg, i) => { const s = 1 + Math.sin(t * (2.2 + cur[1] * 1.1) + i * 0.85) * 0.16 * cur[2]; rg.scale.set(s, s, 1); });
      core.scale.setScalar(1 + Math.sin(t * 3.2) * 0.14 * cur[2]);
      renderer.render(scene, camera);
      if (!reduced) rafId = requestAnimationFrame(frame);
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; camera.aspect = w / h; camera.updateProjectionMatrix(); renderer.setSize(w, h, false); if (reduced) frame(t0); };
    sync();
    const ro = new ResizeObserver(sync); ro.observe(host);
    frame(t0);

    return () => {
      cancelAnimationFrame(rafId); ro.disconnect();
      scene.traverse((o) => { if (o instanceof THREE.Mesh || o instanceof THREE.Line) { o.geometry.dispose(); (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose()); } });
      renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove();
    };
  });
</script>

<main class="cav">
  <div class="gl" bind:this={hostEl}></div>
  <header class="head">
    <p class="eyebrow">TAMPERE ACOUSTICS · CAVITY</p>
    <h1>Helmholtz Resonator</h1>
  </header>
  <section class="console">
    <div class="row" role="group" aria-label="Harmonic modes">
      {#each (['m1', 'm2', 'm3'] as const) as k (k)}
        <button type="button" class={['mbtn', mode === k && 'on']} onclick={() => (mode = k)}>Mode {MODES[k][0]}</button>
      {/each}
    </div>
    <label class="ctl"><span>Neck ({neckMm} mm)</span><input type="range" min="40" max="180" step="5" bind:value={neckMm} /></label>
    <div class="hz"><span>Resonance</span><strong>{hz} Hz</strong></div>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.13 0.014 165); --srf: oklch(0.175 0.018 165); --ink: oklch(0.94 0.032 150); --mut: oklch(0.875 0.03 152); --acc: oklch(0.84 0.19 148); --ln: oklch(0.32 0.032 162); --font-display: 'Space Grotesk Variable', sans-serif; --font-body: 'Rethink Sans Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  .cav { position: relative; min-height: 100svh; overflow: hidden; display: flex; flex-direction: column; justify-content: space-between; padding: 1.2rem; box-sizing: border-box; gap: 1rem; }
  .gl { position: absolute; inset: 0; }
  .head, .console { position: relative; z-index: 2; background: oklch(0.13 0.015 165 / 0.92); border: 1px solid var(--ln); border-radius: 2px; padding: 0.9rem 1.05rem; box-sizing: border-box; }
  .head { align-self: flex-start; }
  .eyebrow { margin: 0 0 0.2rem; font: 600 0.74rem/1.2 var(--font-mono); color: var(--acc); }
  h1 { margin: 0; font: 700 clamp(2rem, 3.8vw, 2.85rem)/1.04 var(--font-display); }
  .console { align-self: flex-end; width: min(22rem, 100%); display: grid; gap: 0.6rem; }
  .row { display: flex; gap: 0.4rem; }
  .mbtn { padding: 0.4rem 0.65rem; border: 1px solid var(--ln); border-radius: 0px; background: var(--srf); color: var(--ink); font: 600 0.75rem/1.1 var(--font-mono); cursor: pointer; }
  .mbtn.on { background: var(--acc); border-color: var(--acc); color: oklch(0.12 0.015 165); }
  .mbtn:focus-visible, input:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .ctl { display: grid; gap: 0.2rem; font: 500 0.75rem/1.2 var(--font-mono); color: var(--mut); }
  input { width: 100%; accent-color: var(--acc); }
  .hz { display: flex; justify-content: space-between; align-items: baseline; padding-top: 0.5rem; border-top: 1px solid var(--ln); font: 500 0.75rem/1.2 var(--font-mono); color: var(--mut); }
  .hz strong { font-size: 1.15rem; color: var(--acc); font-variant-numeric: tabular-nums; }
  @media (prefers-reduced-motion: reduce) { * { transition: none; animation: none; } }
</style>""",
    ))

    # 13. Cryogenic Mirror Hexapod Array (T3, W24)
    entries.append(_make_entry(
        "v9_webgl_three_06_cryo_mirror_hexapod",
        "T3",
        "W24_cinema_film_grain_vermilion",
        "Build a T3 3D cryogenic segmented primary mirror on a 6-strut Stewart hexapod for La Palma Optical Mechanics in Svelte 5.60 with Three.js, darkroom vermilion OKLCH tokens, top-right actuator HUD with alignment presets and tip/tilt/piston sliders, and full GPU disposal.",
        "Three.js 7-segment cryogenic mirror on a 6-strut Stewart hexapod (`import * as THREE from 'three'`) in W24 vermilion OKLCH (`:global(:root)` Fraunces/Rethink Sans/JetBrains Mono, `<=2px` radius). Dynamic struts, `$derived(...)` RMS, `ResizeObserver`, `prefers-reduced-motion`, full `scene.traverse` + `renderer.dispose()` + `forceContextLoss()` + `cancelAnimationFrame`.",
        """<script lang="ts">
  import * as THREE from 'three';

  type Preset = 'park' | 'track' | 'cal';
  const PRESETS = { park: ['Park', 0, 0, 0], track: ['Track', 12, -8, 0.18], cal: ['Cal', -10, 14, 0.34] } as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let preset = $state<Preset>('track'), tip = $state(12), tilt = $state(-8), pist = $state(0.18);

  const tipRad = $derived((tip * Math.PI) / 180);
  const tiltRad = $derived((tilt * Math.PI) / 180);
  const rmsNm = $derived(Math.round(14 + Math.abs(tip) * 1.4 + Math.abs(tilt) * 1.2 + pist * 28));

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true }); } catch { host.textContent = 'WebGL off.'; return; }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene(); scene.background = new THREE.Color('#120e0e');
    const camera = new THREE.PerspectiveCamera(42, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 80);
    camera.position.set(0.2, 2.4, 5.2); camera.lookAt(0, 0.15, 0);

    const kL = new THREE.DirectionalLight('#fff2e6', 2.2); kL.position.set(4, 6, 4);
    scene.add(new THREE.AmbientLight('#f2b8a8', 0.65), kL);

    const std = (color: string, metalness = 0.7, roughness = 0.3) => new THREE.MeshStandardMaterial({ color, metalness, roughness });
    const mBs = std('#292222'), mSt = std('#e6583d', 0.55), mMr = std('#e8ddd2', 0.9, 0.14);

    const asm = new THREE.Group(), head = new THREE.Group();
    const base = new THREE.Mesh(new THREE.CylinderGeometry(1.7, 1.85, 0.22, 6), mBs); base.position.y = -1.2;
    const hGeo = new THREE.CylinderGeometry(0.54, 0.54, 0.14, 6), sGeo = new THREE.CylinderGeometry(0.045, 0.045, 1.5, 8);
    head.add(new THREE.Mesh(hGeo, mMr));
    const legs: THREE.Mesh[] = [];
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2, sg = i % 2 ? -1 : 1, s = new THREE.Mesh(hGeo, mMr), m = new THREE.Mesh(sGeo, mSt);
      s.position.set(Math.cos(a + 0.52), 0.04, Math.sin(a + 0.52)); s.rotation.set(Math.sin(a + 0.52) * 0.08, 0, -Math.cos(a + 0.52) * 0.08);
      m.position.set(Math.cos(a) * 1.25, -0.35, Math.sin(a) * 1.25); m.rotation.set(Math.sin(a) * 0.28 * sg, 0, -Math.cos(a) * 0.28 * sg);
      head.add(s); asm.add(m); legs.push(m);
    }
    asm.add(base, head); scene.add(asm);

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();
    const frame = (now: number): void => {
      const t = reduced ? 1.1 : (now - t0) * 0.001;
      asm.rotation.y = t * 0.34;
      const lift = 0.45 + pist * 0.8 + Math.sin(t * 1.3) * 0.08;
      head.position.y = lift;
      head.rotation.set(tipRad * 0.65 + Math.sin(t * 0.9) * 0.06, 0, tiltRad * 0.65 + Math.cos(t * 0.8) * 0.06);
      legs.forEach((m, i) => { m.scale.y = 0.85 + (lift + 0.6) * 0.36 + (i % 2 ? tipRad : tiltRad) * 0.22; });
      renderer.render(scene, camera);
      if (!reduced) rafId = requestAnimationFrame(frame);
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; camera.aspect = w / h; camera.updateProjectionMatrix(); renderer.setSize(w, h, false); if (reduced) frame(t0); };
    sync();
    const ro = new ResizeObserver(sync); ro.observe(host);
    frame(t0);

    return () => {
      cancelAnimationFrame(rafId); ro.disconnect();
      scene.traverse((o) => { if (o instanceof THREE.Mesh || o instanceof THREE.Line) { o.geometry.dispose(); (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose()); } });
      renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove();
    };
  });
</script>

<main class="hex">
  <div class="gl" bind:this={hostEl}></div>
  <section class="hud">
    <p class="eyebrow">LA PALMA OPTICS · CRYO</p>
    <h1>Mirror Hexapod Array</h1>
    <div class="row" role="group" aria-label="Alignment presets">
      {#each (['park', 'track', 'cal'] as const) as k (k)}
        <button type="button" class={['pbtn', preset === k && 'on']} onclick={() => { preset = k; tip = PRESETS[k][1]; tilt = PRESETS[k][2]; pist = PRESETS[k][3]; }}>{PRESETS[k][0]}</button>
      {/each}
    </div>
    <label><span>Tip {tip}°</span><input type="range" min="-20" max="20" step="1" bind:value={tip} /></label>
    <label><span>Piston {pist.toFixed(2)} mm</span><input type="range" min="0" max="0.5" step="0.02" bind:value={pist} /></label>
  </section>
  <footer class="chip"><span>RMS</span><strong>{rmsNm} nm · 42K</strong></footer>
</main>

<style>
  :global(:root) { --bg: oklch(0.125 0.006 25); --srf: oklch(0.17 0.008 25); --ink: oklch(0.955 0.008 70); --mut: oklch(0.88 0.012 68); --acc: oklch(0.68 0.21 26); --hi: oklch(0.88 0.11 36); --ln: oklch(0.32 0.015 26); --font-display: 'Fraunces Variable', Georgia, serif; --font-body: 'Rethink Sans Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  .hex { position: relative; min-height: 100svh; overflow: hidden; display: flex; flex-direction: column; justify-content: space-between; padding: 1.2rem; box-sizing: border-box; gap: 1rem; }
  .gl { position: absolute; inset: 0; }
  .hud, .chip { position: relative; z-index: 2; background: oklch(0.135 0.007 25 / 0.92); border: 1px solid var(--ln); border-radius: 2px; display: grid; }
  .hud { align-self: flex-end; width: min(21rem, 100%); padding: 0.95rem 1.05rem; gap: 0.55rem; box-sizing: border-box; }
  .eyebrow, .pbtn, label, .chip { font-family: var(--font-mono); }
  .eyebrow { margin: 0; font-size: 0.74rem; font-weight: 600; color: var(--hi); }
  h1 { margin: 0; font: 600 clamp(2rem, 3.8vw, 2.8rem)/1.04 var(--font-display); }
  .row { display: flex; gap: 0.4rem; }
  .pbtn { padding: 0.4rem 0.68rem; border: 1px solid var(--ln); border-radius: 0px; background: var(--srf); color: var(--ink); font-size: 0.75rem; font-weight: 600; cursor: pointer; }
  .pbtn.on { background: var(--acc); border-color: var(--acc); color: oklch(0.11 0.006 25); }
  .pbtn:focus-visible, input:focus-visible { outline: 2px solid var(--hi); outline-offset: 2px; }
  label { display: grid; gap: 0.2rem; font-size: 0.75rem; color: var(--mut); }
  input { width: 100%; accent-color: var(--acc); }
  .chip { align-self: flex-start; padding: 0.55rem 0.8rem; font-size: 0.72rem; color: var(--mut); }
  .chip strong { font-size: 1.05rem; color: var(--hi); font-variant-numeric: tabular-nums; }
  @media (prefers-reduced-motion: reduce) { * { transition: none; animation: none; } }
</style>""",
    ))

    # 14. Seismic Pendulum Calibration Bench (T2, W26)
    entries.append(_make_entry(
        "v9_webgl_three_07_seismic_pendulum",
        "T2",
        "W26_midnight_cobalt_blueprint",
        "Create a T2 3D seismic pendulum calibration bench for Wellington Geomechanics in Svelte 5.60 with Three.js, midnight cobalt CAD blueprint OKLCH tokens, bottom-docked 3-column instrument deck, ground excitation presets, eddy-current damping slider, and complete GPU teardown.",
        "Two-tier Three.js seismic pendulum bench (`import * as THREE from 'three'`) in W26 cobalt + amber OKLCH (`:global(:root)` Space Grotesk/Rethink Sans/JetBrains Mono, `<=2px` radius). A-frame gantry + damped bob, `$derived(...)` period/gal, `ResizeObserver`, `prefers-reduced-motion`, full `scene.traverse` + `renderer.dispose()` + `forceContextLoss()` + `cancelAnimationFrame`.",
        """<script lang="ts">
  import * as THREE from 'three';

  type Quake = 'micro' | 'mod' | 'basin';
  const QUAKES = { micro: ['Micro', 1.8, 0.24, 12], mod: ['S-Wave', 1.15, 0.46, 84], basin: ['Basin', 0.65, 0.62, 145] } as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let quake = $state<Quake>('mod'), damp = $state(0.28);

  const cur = $derived(QUAKES[quake]);
  const periodS = $derived(Number((1 / cur[1]).toFixed(2)));
  const peakGal = $derived(Math.round(cur[3] * (1 - damp * 0.45)));

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true }); } catch { host.textContent = 'WebGL off.'; return; }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene(); scene.background = new THREE.Color('#0c1733');
    const camera = new THREE.PerspectiveCamera(40, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 80);
    camera.position.set(0.3, 1.1, 5.6); camera.lookAt(0, -0.1, 0);

    const kL = new THREE.DirectionalLight('#ffffff', 2.1); kL.position.set(4, 6, 5);
    scene.add(new THREE.AmbientLight('#bed8ff', 0.65), kL);

    const std = (color: string, metalness = 0.78) => new THREE.MeshStandardMaterial({ color, metalness, roughness: 0.26 });
    const put = (p: THREE.Object3D, g: THREE.BufferGeometry, m: THREE.Material, x = 0, y = 0, rx = 0, rz = 0) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, 0); o.rotation.set(rx, 0, rz); p.add(o); };
    const mFr = std('#476fb5', 0.72), mBb = std('#e8c468', 0.82), mRd = std('#c4d9ff'), pGeo = new THREE.BoxGeometry(0.16, 3.2, 0.16), rGeo = new THREE.CylinderGeometry(0.03, 0.03, 2.2, 8);
    put(scene, new THREE.BoxGeometry(3.4, 0.2, 1.4), mFr, 0, -1.65);
    put(scene, pGeo, mFr, -1.3, -0.05, 0, -0.11); put(scene, pGeo, mFr, 1.3, -0.05, 0, 0.11);
    put(scene, new THREE.BoxGeometry(2.5, 0.18, 0.22), mFr, 0, 1.5);
    put(scene, new THREE.TorusGeometry(2.15, 0.032, 8, 40, Math.PI * 0.46), mBb, 0, 1.48, 0, -Math.PI * 0.73);
    const pivot = new THREE.Group(); pivot.position.y = 1.48;
    put(pivot, rGeo, mRd, -0.18, -1.1); put(pivot, rGeo, mRd, 0.18, -1.1);
    put(pivot, new THREE.CylinderGeometry(0.52, 0.52, 0.7, 28), mBb, 0, -2.2, Math.PI / 2);
    scene.add(pivot);

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();
    const step = (now: number): void => {
      const t = reduced ? 0.55 : (now - t0) * 0.001;
      pivot.rotation.z = Math.sin(t * cur[1] * Math.PI * 1.35) * cur[2] * (1 - damp * 0.52);
      renderer.render(scene, camera);
      if (!reduced) rafId = requestAnimationFrame(step);
    };
    const fit = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; camera.aspect = w / h; camera.updateProjectionMatrix(); renderer.setSize(w, h, false); if (reduced) step(t0); };
    fit();
    const ro = new ResizeObserver(fit); ro.observe(host);
    step(t0);

    return () => {
      cancelAnimationFrame(rafId); ro.disconnect();
      scene.traverse((o) => { if (o instanceof THREE.Mesh || o instanceof THREE.Line) { o.geometry.dispose(); (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose()); } });
      renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove();
    };
  });
</script>

<main class="seis">
  <section class="view">
    <div class="gl" bind:this={hostEl}></div>
    <header class="title">
      <p class="eyebrow">WELLINGTON · PENDULUM</p>
      <h1>Seismic Calibration Bench</h1>
    </header>
  </section>
  <footer class="deck">
    <div class="row" role="group" aria-label="Ground excitation">
      {#each (['micro', 'mod', 'basin'] as const) as k (k)}
        <button type="button" class={['qbtn', quake === k && 'on']} onclick={() => (quake = k)}>{QUAKES[k][0]}</button>
      {/each}
    </div>
    <label class="col"><span>Damp {damp.toFixed(2)} ζ</span><input type="range" min="0.05" max="0.85" step="0.02" bind:value={damp} /></label>
    <div class="mets"><span>{periodS} s</span><strong>{peakGal} gal</strong></div>
  </footer>
</main>

<style>
  :global(:root) { --bg: oklch(0.155 0.045 256); --srf: oklch(0.198 0.05 256); --ink: oklch(0.96 0.01 240); --mut: oklch(0.88 0.018 242); --acc: oklch(0.85 0.14 88); --ln: oklch(0.36 0.055 256); --font-display: 'Space Grotesk Variable', sans-serif; --font-body: 'Rethink Sans Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  .seis { min-height: 100svh; display: grid; grid-template-rows: 1fr auto; }
  .view { position: relative; min-height: 24rem; overflow: hidden; }
  .gl { position: absolute; inset: 0; }
  .title { position: relative; z-index: 2; display: inline-block; margin: 1.1rem; padding: 0.75rem 1rem; background: oklch(0.155 0.045 256 / 0.92); border: 1px solid var(--ln); border-radius: 2px; }
  .eyebrow, .col, .qbtn, .mets { font-family: var(--font-mono); }
  .eyebrow { margin: 0 0 0.2rem; font-size: 0.74rem; font-weight: 600; color: var(--acc); }
  h1 { margin: 0; font: 700 clamp(2rem, 3.8vw, 2.85rem)/1.04 var(--font-display); }
  .deck { background: var(--srf); border-top: 1px solid var(--ln); padding: 0.85rem 1.3rem; display: grid; grid-template-columns: auto 1fr auto; gap: 1rem; align-items: center; }
  .col { display: grid; gap: 0.2rem; font-size: 0.74rem; color: var(--mut); }
  .row { display: flex; gap: 0.4rem; }
  .qbtn { padding: 0.42rem 0.68rem; border: 1px solid var(--ln); border-radius: 0px; background: var(--bg); color: var(--ink); font-size: 0.75rem; font-weight: 600; cursor: pointer; }
  .qbtn.on { background: var(--acc); border-color: var(--acc); color: oklch(0.14 0.03 256); }
  .qbtn:focus-visible, input:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  input { width: 100%; accent-color: var(--acc); }
  .mets { display: flex; gap: 0.85rem; align-items: baseline; font-size: 0.88rem; color: var(--mut); font-variant-numeric: tabular-nums; }
  .mets strong { font-size: 1.05rem; color: var(--acc); }
  @media (max-width: 820px) { .deck { grid-template-columns: 1fr; } }
  @media (prefers-reduced-motion: reduce) { * { transition: none; animation: none; } }
</style>""",
    ))

    return entries


def _verify_worker(item: tuple[str, dict[str, str], str, str]) -> dict[str, Any]:
    rid, files, world, tier = item
    from visual_kinematics_verifier import verify_candidate

    res = verify_candidate(files, aesthetic_world=world, motion_tier=tier)
    rt = res.get("runtime") or {}
    return {
        "id": rid,
        "world": world,
        "tier": tier,
        "passed": bool(res.get("passed")),
        "failure_reasons": res.get("failure_reasons") or [],
        "hygiene_violations": (res.get("hygiene") or {}).get("violations") or [],
        "static_checks": {
            k: v.get("stderr", "")[-240:]
            for k, v in (res.get("static_checks") or {}).items()
            if not v.get("ok")
        },
        "leaked_rafs": rt.get("leaked_rafs_after_unmount", 0),
        "leaked_webgl": rt.get("leaked_webgl_contexts", 0),
        "min_canvas_host_coverage": rt.get("min_canvas_host_coverage", 1.0),
        "apca_body": rt.get("apca_lc_body"),
        "apca_h1": rt.get("apca_lc_h1"),
        "h1_body_ratio": rt.get("h1_body_ratio"),
        "delta_time": rt.get("delta_time"),
        "reduced_motion_delta": rt.get("reduced_motion_delta"),
        "desktop_overflow": rt.get("desktop_overflow_px", 0),
        "mobile_overflow": rt.get("mobile_overflow_px", 0),
    }


def main() -> int:
    t0 = time.perf_counter()
    entries = build_ogl_entries() + build_three_entries()
    rows = [row for _, row in entries]
    print(f"[pack_webgl_ts7] Built {len(rows)} WebGL TS7 apps (7 OGL + 7 Three.js)", flush=True)

    # 1. Policy check
    for r in rows:
        p = check_v9_policy(r)
        if p:
            print("POLICY FAIL:", r["id"], p, flush=True)
            return 1
    print("[pack_webgl_ts7] Policy check: 14/14 PASS", flush=True)

    # 2. Benchmark leakage firewall (canary_10, arena_briefs_20, arena_enterprise_20)
    fw = LeakageFirewall(BENCHMARK_PATHS, n=6, benchmark_fail_threshold=0.55)
    leak_rep = fw.check_corpus(rows, check_intra_clones=True)
    print(
        f"[pack_webgl_ts7] Leakage firewall: passed={leak_rep['passed']} "
        f"leaks={len(leak_rep['leaks'])} entity_leaks={len(leak_rep['entity_leaks'])} "
        f"intra_clones={len(leak_rep['clones'])}",
        flush=True,
    )
    if not leak_rep["passed"]:
        print("LEAKAGE DETAIL:", json.dumps(leak_rep, indent=2), flush=True)
        return 1

    # 3. 5-shingle alpha-renamed dedup (must be 14/14 unique, clone_ratio == 1.000x)
    dedup, dstats = cluster_dedup_rows(rows, threshold=0.70, max_per_cluster=1)
    sigs = [(r["id"], row_code_signature(r)) for r in rows]
    max_pair = (0.0, "", "")
    for i in range(len(sigs)):
        for j in range(i + 1, len(sigs)):
            sim = shingle_jaccard(sigs[i][1], sigs[j][1])
            if sim > max_pair[0]:
                max_pair = (sim, sigs[i][0], sigs[j][0])
    print(
        f"[pack_webgl_ts7] 5-shingle dedup: {dstats} | max_pairwise_jaccard={max_pair[0]:.4f} "
        f"({max_pair[1]} vs {max_pair[2]})",
        flush=True,
    )
    if len(dedup) != len(rows):
        print(f"CLONE DETECTED: {len(dedup)}/{len(rows)}", flush=True)
        return 1

    # 4. Exact Qwen3.8 assistant token count check (target <= 2650, hard cap <= 2750)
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
        sup = int(enc["supervised_token_count"])
        tok_counts.append((r["id"], sup))
    max_sup = max(c for _, c in tok_counts)
    min_sup = min(c for _, c in tok_counts)
    print(
        f"[pack_webgl_ts7] Qwen3.8 tokens: min={min_sup} max={max_sup} (target<=2650, cap=2750)",
        flush=True,
    )
    over = [(rid, c) for rid, c in tok_counts if c > 2750]
    warn = [(rid, c) for rid, c in tok_counts if 2650 < c <= 2750]
    for rid, c in warn:
        print(f"  [WARN >2650] {rid}: {c} tokens", flush=True)
    if over:
        for rid, c in over:
            print(f"  [OVER >2750] {rid}: {c} tokens", flush=True)
        return 1

    # 5. Real @sveltejs/mcp svelte-autofixer (14/14 0-issue clean)
    items = [
        {"id": r["id"], "filename": "App.svelte", "code": extract_files_from_row(r)["src/App.svelte"]}
        for r in rows
    ]
    in_p = Path("/tmp/v9_pack_webgl_af_in.json")
    out_p = Path("/tmp/v9_pack_webgl_af_out.json")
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
        f"[pack_webgl_ts7] @sveltejs/mcp svelte-autofixer: "
        f"{len(items) - len(bad_af)}/{len(items)} 0-issue clean, "
        f"{len(items) - len(sugg_af)}/{len(items)} 0-suggestion clean",
        flush=True,
    )
    if bad_af:
        for b in bad_af:
            print("  AF ISSUE:", b["id"], b["issues"], flush=True)
        return 1

    # 6. 100% LIVE `visual_kinematics_verifier.verify_candidate(files, aesthetic_world=world, motion_tier=tier)`
    jobs = [
        (row["id"], extract_files_from_row(row), world, str(row["motion_tier"]))
        for world, row in entries
    ]
    print(
        f"[pack_webgl_ts7] Running 100% LIVE verify_candidate on {len(jobs)} apps (2 Chromium workers)...",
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
                f"  [{'PASS' if rec['passed'] else 'FAIL'}] {rec['id']} "
                f"({rec['tier']} · {rec['world']}) "
                f"apca_body={apca_str} dt={dt_str} raf={rec['leaked_rafs']} "
                f"gl_leak={rec['leaked_webgl']} cov={rec['min_canvas_host_coverage']:.2f} "
                f"{rec['failure_reasons']}",
                flush=True,
            )
            if not rec["passed"]:
                if rec["hygiene_violations"]:
                    print("    HYGIENE:", rec["hygiene_violations"], flush=True)
                if rec["static_checks"]:
                    print("    STATIC:", rec["static_checks"], flush=True)

    failed = [x for x in v_res if not x["passed"]]
    low_apca = [
        x for x in v_res if isinstance(x["apca_body"], (int, float)) and x["apca_body"] < 68.0
    ]
    print(
        f"[pack_webgl_ts7] Live verify_candidate: {len(v_res) - len(failed)}/{len(v_res)} PASS "
        f"| apca_body>=68: {len(v_res) - len(low_apca)}/{len(v_res)} in {time.perf_counter() - t0:.1f}s",
        flush=True,
    )
    if failed or low_apca:
        if low_apca:
            print("LOW APCA (<68):", [(x["id"], x["apca_body"]) for x in low_apca], flush=True)
        return 1

    write_jsonl(OUT_PATH, rows)
    print(f"[pack_webgl_ts7] CERTIFIED & WROTE {len(rows)} rows -> {OUT_PATH}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
