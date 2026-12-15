#!/usr/bin/env python3
"""Author & 100% live-verify the Forge-Design-27B v9 OGL WebGL2 Shader Pack v2.

Outputs `/Users/billyribeiro/forge-design-27b/data/release_v9/staging/pack_ogl_webgl2_v2.jsonl`
containing 10 genuinely diverse, compact (~1,800-2,700 tokens) single-file Svelte 5.60.2 +
TypeScript 7 (`svelte-check --tsgo`) T2/T3 OGL (`ogl@1.0.11`) WebGL2 shader applications:
  01. Arequipa Altiplano Geodesy      — Domain-Warped FBM Topography       (T2, Dark)
  02. Hakata Optical Glassworks       — Interference Caustic Rings         (T3, Dark)
  03. Auvergne Lithosphere Lab        — Voronoi Basalt Convection          (T3, Dark)
  04. Croix-Rousse Jacquard Acoustics — Anisotropic Brushed Silk Waves     (T2, Dark)
  05. Rovaniemi Ionosphere Array      — Spectral Plasma Aurora             (T3, Dark)
  06. Cremona Luthier Harmonics       — Acoustic Chladni Nodal Plates      (T2, Daylight)
  07. Ghent Barometry Foundry         — Liquid Mercury Refraction          (T3, Dark)
  08. Valparaíso Trench Cartography   — Bathymetric Sonar Contours         (T2, Dark)
  09. Bologna Optical Photolab        — Chromatic Slit-Scan Diffraction    (T3, Dark)
  10. Haarlem Lithographic Press      — Procedural Halftone Dithering      (T2, Daylight)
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
OUT_PATH = STAGING_DIR / "pack_ogl_webgl2_v2.jsonl"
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
VERIFIER_WORLD = "W24_cinema_film_grain_vermilion"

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


def _make_row(
    rid: str,
    tier: str,
    prompt: str,
    think: str,
    svelte_code: str,
) -> dict[str, Any]:
    return {
        "id": rid,
        "source": "v9_compact_ts7_mastery",
        "eval_bucket": "motion_webgl",
        "interaction_mode": "single_shot",
        "motion_tier": tier,
        "mode": "think",
        "is_multimodal": False,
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


# =============================================================================
# 01. Arequipa Altiplano Geodesy — Domain-Warped FBM Topography (T2)
# =============================================================================
def build_01_arequipa_fbm_topography() -> dict[str, Any]:
    prompt = (
        "Build a T2 domain-warped FBM topographic relief observatory for Arequipa Altiplano Geodesy "
        "(Peruvian Cordillera) in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use warm volcanic slate "
        "and terracotta-ochre OKLCH tokens with crisp 2px corners and zero blur, Fraunces Variable display, "
        "Rethink Sans Variable editorial copy, and JetBrains Mono Variable coordinates. Include elevation "
        "basin presets, a warp-gain slider, live pointer elevation survey, and reduced-motion static rendering."
    )
    think = (
        "Arequipa Geodesy pairs a top Fraunces Variable masthead with a panoramic domain-warped FBM relief "
        "stage in warm slate and ochre OKLCH (<=2px corners). Mount OGL Renderer on `<canvas>` in one `$effect` "
        "reading zero UI `$state`; sync basin and warp via a plain bridge. Resize via `renderer.setSize`, render "
        "1 static frame on reduced motion, and dispose with `WEBGL_lose_context`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const BASINS = { misti: ['Misti Caldera', 3680, 2140, 2.3, 15], colca: ['Colca Canyon', 2940, 1860, 3.0, 19], salinas: ['Salinas Basin', 4120, 1280, 1.8, 12] } as const;
  type Key = keyof typeof BASINS;
  const KEYS = ['misti', 'colca', 'salinas'] as const;

  let canvasEl = $state<HTMLCanvasElement | null>(null);
  let basinKey = $state<Key>('misti');
  let warp = $state(1.15);
  let alt = $state(4820);
  const b = $derived(BASINS[basinKey]);

  const br = { k: 'misti' as Key, wp: 1.15, px: 0.5, py: 0.5, draw: null as (() => void) | null };
  $effect(() => { br.k = basinKey; br.wp = warp; br.draw?.(); });

  $effect(() => {
    const canvas = canvasEl, host = canvas?.parentElement;
    if (!canvas || !host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ canvas, dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true }); }
    catch { return; }
    const gl = renderer.gl;

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uT,uS,uB,uW;uniform vec2 uR,uP;varying vec2 vUv;
float h2(vec2 p){p=fract(p*vec2(234.3,435.3));return fract(p.x*p.y*(p.x+34.2));}
float vn(vec2 p){vec2 i=floor(p),f=fract(p),u=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1.,0.)),u.x),mix(h2(i+vec2(0.,1.)),h2(i+1.),u.x),u.y);}
float fbm(vec2 p){float s=0.,a=.52;mat2 m=mat2(.8,-.6,.6,.8);for(int i=0;i<4;i++){s+=a*vn(p);p=m*p*2.04+1.7;a*=.5;}return s;}
float el(vec2 p,float t){vec2 q=vec2(fbm(p+t*.14),fbm(p+5.2-t*.1));return fbm(p+1.8*vec2(fbm(p+2.2*uW*q+t*.12),fbm(p+2.*uW*q+4.1-t*.1)));}
void main(){
  vec2 asp=vec2(uR.x/max(uR.y,1.),1.),p=(vUv-.5)*asp*uS,m=(uP-.5)*asp*uS;
  float d=length(p-m),h=clamp(el(p,uT)+exp(-d*1.9)*.16*sin(d*7.5-uT*2.1),0.,1.);
  float mi=1.-smoothstep(.025,.095,abs(fract(h*uB)-.5)),mj=1.-smoothstep(.018,.065,abs(fract(h*uB*.25)-.5));
  vec3 c=mix(mix(vec3(.08,.07,.07),vec3(.66,.34,.17),smoothstep(.15,.72,h)),vec3(.92,.8,.56),smoothstep(.72,.96,h))+vec3(.78,.56,.36)*mi*.24;
  gl_FragColor=vec4(mix(c,vec3(.96,.84,.58),clamp(mj*.65+exp(-abs(d-.28)*28.)*.75,0.,1.)),1.);
}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uT: { value: 0 }, uS: { value: 2.3 }, uB: { value: 15 }, uW: { value: 1.15 }, uR: { value: [1, 1] }, uP: { value: [0.5, 0.5] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const frame = (now: number): void => {
      const c = BASINS[br.k];
      program.uniforms.uT.value = reduced ? 3.2 : (now - t0) * 0.001;
      program.uniforms.uS.value = c[3]; program.uniforms.uB.value = c[4]; program.uniforms.uW.value = br.wp; program.uniforms.uP.value = [br.px, br.py];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(frame);
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uR.value = [w, h]; if (reduced) frame(t0); };
    const move = (ev: PointerEvent): void => {
      const r = host.getBoundingClientRect(); if (!r.width || !r.height) return;
      br.px = Math.max(0, Math.min(1, (ev.clientX - r.left) / r.width)); br.py = Math.max(0, Math.min(1, 1 - (ev.clientY - r.top) / r.height));
      const c = BASINS[br.k]; alt = Math.round(c[1] + c[2] * (0.5 + 0.42 * Math.sin(br.px * 4.4) * Math.cos(br.py * 3.7)));
      if (reduced) frame(t0);
    };

    br.draw = reduced ? () => frame(t0) : null;
    sync(); const ro = new ResizeObserver(sync); ro.observe(host); window.addEventListener('pointermove', move, { passive: true }); frame(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); window.removeEventListener('pointermove', move); br.draw = null; gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  });
</script>

<main class="geo">
  <header class="mast">
    <div><span class="ky">AREQUIPA GEODESY</span><h1>Altiplano Topographic Warp</h1><p class="ld">{b[0]} · Probe <strong>{alt} m</strong> · {b[4]} bands.</p></div>
    <div class="ct">
      <div class="tb" role="radiogroup" aria-label="Basin">{#each KEYS as k (k)}<button type="button" role="radio" aria-checked={basinKey === k} class={['bt', basinKey === k && 'on']} onclick={() => (basinKey = k)}>{BASINS[k][0]}</button>{/each}</div>
      <label class="sl"><span>WARP {warp.toFixed(2)}×</span><input type="range" min="0.5" max="1.9" step="0.05" bind:value={warp} /></label>
    </div>
  </header>
  <section class="vp"><canvas class="gl" bind:this={canvasEl} aria-label="FBM topography"></canvas></section>
</main>

<style>
  :global(:root){--bg:oklch(.13 .012 38);--pnl:oklch(.17 .014 38);--ink:oklch(.955 .012 82);--mut:oklch(.865 .016 78);--acc:oklch(.74 .155 54);--ln:oklch(.32 .02 42)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .geo{min-height:100svh;max-width:84rem;margin:0 auto;padding:1rem;box-sizing:border-box;display:grid;grid-template-rows:auto minmax(23rem,1fr);gap:.8rem}
  .mast{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1fr);gap:.85rem;align-items:end;background:var(--pnl);border:1px solid var(--ln);border-top:2px solid var(--acc);border-radius:2px;padding:.88rem 1rem}
  .ky,.sl span,.ld strong{font-family:'JetBrains Mono Variable',monospace}
  .ky{display:block;font-size:.7rem;color:var(--acc);margin-bottom:.2rem}
  h1{margin:0 0 .22rem;font:600 clamp(2.3rem,3.8vw,3rem)/1.02 'Fraunces Variable',Georgia,serif}
  .ld{margin:0;font-size:.94rem;color:var(--mut)}
  .ld strong{color:var(--ink);font-variant-numeric:tabular-nums}
  .ct{display:grid;gap:.45rem}
  .tb{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.35rem}
  .bt{padding:.48rem .54rem;border:1px solid var(--ln);border-radius:1px;background:var(--bg);color:var(--ink);cursor:pointer;font:600 .8rem/1.1 inherit}
  .bt.on{background:var(--acc);border-color:var(--acc);color:oklch(.14 .015 38)}
  .sl{display:grid;gap:.16rem;font-size:.72rem;color:var(--mut)}
  .sl input{width:100%;accent-color:var(--acc)}
  .vp{position:relative;border:1px solid var(--ln);border-radius:2px;overflow:hidden}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  button:focus-visible,input:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.mast,.tb{grid-template-columns:1fr}}
</style>"""
    return _make_row("v9_ogl2_01_arequipa_fbm_topography", "T2", prompt, think, code)


# =============================================================================
# 02. Hakata Optical Glassworks — Interference Caustic Rings (T3)
# =============================================================================
def build_02_hakata_caustic_rings() -> dict[str, Any]:
    prompt = (
        "Design a T3 interference caustic rings optical bench for Hakata Optical Glassworks in Fukuoka "
        "using Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Style with deep flint-indigo and pale "
        "silver-aqua OKLCH tokens (zero blur, <=2px corners), Instrument Serif display, Plus Jakarta Sans "
        "Variable copy, and JetBrains Mono Variable specs. Include borosilicate glass melt presets, a "
        "refractive index slider, a bespoke inline SVG optical ray emblem, live pointer focal tracking, "
        "and strict reduced-motion and WebGL cleanup."
    )
    think = (
        "Hakata Optical Glassworks pairs a left flint-indigo rail (Instrument Serif, inline SVG lens mark, "
        "melt tabs, refractive trim) with a full-height WebGL2 caustic chamber. Mount OGL Renderer on `<canvas>` "
        "using custom fullscreen `Geometry` and `Vec2` focal uniform; five RGB-dispersed circular phase emitters "
        "form caustic rings. Sync controls via a non-reactive handle and dispose with `WEBGL_lose_context`."
    )
    code = r"""<script lang="ts">
  import { Geometry, Mesh, Program, Renderer, Vec2 } from 'ogl';

  const MELTS = [['bk7', 'Crown BK-7', 1.52, 64.2, 0.032, 16], ['sf11', 'Flint SF-11', 1.78, 25.8, 0.068, 22], ['caf2', 'Fluorite CaF-2', 1.43, 95.1, 0.018, 13]] as const;

  let canvasEl = $state<HTMLCanvasElement | null>(null);
  let idx = $state(1);
  let trim = $state(0);
  let fmm = $state(84.2);
  const act = $derived(MELTS[idx]);
  const nd = $derived(+(act[2] + trim).toFixed(2));

  const opt = { idx: 1, tr: 0, f: new Vec2(0.5, 0.5), r: new Vec2(1, 1), draw: null as (() => void) | null };
  $effect(() => { opt.idx = idx; opt.tr = trim; opt.draw?.(); });

  $effect(() => {
    const canvas = canvasEl, host = canvas?.parentElement;
    if (!canvas || !host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ canvas, dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true }); }
    catch { return; }
    const gl = renderer.gl;

    const geometry = new Geometry(gl, { position: { size: 2, data: new Float32Array([-1, -1, 3, -1, -1, 3]) }, uv: { size: 2, data: new Float32Array([0, 0, 2, 0, 0, 2]) } });
    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uT,uN,uD,uK;uniform vec2 uR,uF;varying vec2 vUv;
float rf(vec2 p,vec2 f,float t,float s){
  float k=uK*(.72+uN*.24)+s*5.,a=0.;
  for(int i=0;i<5;i++){float fi=float(i),an=fi*1.257+t*(.3+fi*.05);float r=length(p-mix(vec2(cos(an),sin(an))*.36,f,.35));a+=cos(r*k-t*2.2+fi)/(.65+r*2.);}
  return pow(smoothstep(.12,.96,1.-abs(a*.32+cos(length(p-f)*k*1.2-t*2.8)*exp(-length(p-f)*2.2)*.68)),2.5);
}
void main(){
  vec2 asp=vec2(uR.x/max(uR.y,1.),1.),p=(vUv-.5)*asp*1.65,f=(uF-.5)*asp*1.65;
  float r=rf(p,f,uT,-uD*12.),g=rf(p,f,uT,0.),b=rf(p,f,uT,uD*14.);
  gl_FragColor=vec4(clamp(vec3(.04,.055,.115)+vec3(r*.86,g*.96,b*1.08)*vec3(.68,.86,.98)+pow(g,3.)*.45+vec3(.72,.92,.98)*exp(-abs(length(p-f)-.22)*42.)*.45,0.,1.),1.);
}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uT: { value: 0 }, uN: { value: 1.78 }, uD: { value: 0.068 }, uK: { value: 22 }, uR: { value: opt.r }, uF: { value: opt.f } } });
    const mesh = new Mesh(gl, { geometry, program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const step = (now: number): void => {
      const m = MELTS[opt.idx];
      program.uniforms.uT.value = reduced ? 2.6 : (now - t0) * 0.001;
      program.uniforms.uN.value = m[2] + opt.tr; program.uniforms.uD.value = m[4]; program.uniforms.uK.value = m[5];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(step);
    };
    const fit = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); opt.r.set(w, h); if (reduced) step(t0); };
    const move = (ev: PointerEvent): void => {
      const b = host.getBoundingClientRect(); if (!b.width || !b.height) return;
      const nx = Math.max(0, Math.min(1, (ev.clientX - b.left) / b.width)), ny = Math.max(0, Math.min(1, 1 - (ev.clientY - b.top) / b.height));
      opt.f.set(nx, ny); fmm = +(50 + Math.hypot(nx - 0.5, ny - 0.5) * 95).toFixed(1);
      if (reduced) step(t0);
    };

    opt.draw = reduced ? () => step(t0) : null;
    fit(); const ro = new ResizeObserver(fit); ro.observe(host); window.addEventListener('pointermove', move, { passive: true }); step(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); window.removeEventListener('pointermove', move); opt.draw = null; gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  });
</script>

<main class="bn">
  <aside class="rl">
    <div>
      <div class="mk"><svg class="ic" viewBox="0 0 36 24" aria-hidden="true"><path d="M2 12H13M23 12H34M16 3C12 8 12 16 16 21C20 16 20 8 16 3Z" fill="none" stroke="currentColor" stroke-width="1.5" /></svg><span class="tg">HAKATA GLASSWORKS · FUKUOKA</span></div>
      <h1>Caustic Interferometer</h1>
      <p class="cp">Abbe {act[3]} · Focus <strong>{fmm.toFixed(1)} mm</strong>. Sweep chamber to shift dispersion.</p>
    </div>
    <div class="sk">
      <div class="ml" role="tablist" aria-label="Glass melts">{#each MELTS as m, i (m[0])}<button type="button" role="tab" aria-selected={idx === i} class={['mb', idx === i && 'on']} onclick={() => (idx = i)}>{m[1]} · {m[2].toFixed(2)}</button>{/each}</div>
      <label class="tn"><span>INDEX nD {nd.toFixed(2)}</span><input type="range" min="-0.15" max="0.22" step="0.01" bind:value={trim} /></label>
    </div>
  </aside>
  <section class="ch"><canvas class="gl" bind:this={canvasEl} aria-label="Interference caustic rings"></canvas></section>
</main>

<style>
  :global(:root){--bg:oklch(.13 .026 262);--srf:oklch(.17 .028 262);--ink:oklch(.96 .008 90);--mut:oklch(.865 .018 242);--acc:oklch(.84 .105 204);--ln:oklch(.32 .038 258)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  .bn{min-height:100svh;padding:1rem;box-sizing:border-box;display:grid;grid-template-columns:minmax(18rem,22rem) minmax(0,1fr);gap:.9rem}
  .rl,.ch{border:1px solid var(--ln);border-radius:2px}
  .rl{background:var(--srf);padding:1rem;display:flex;flex-direction:column;justify-content:space-between;gap:1rem}
  .mk{display:flex;align-items:center;gap:.45rem;color:var(--acc);margin-bottom:.35rem}
  .ic{width:2rem;height:1.3rem}
  .tg,.tn span,.cp strong{font-family:'JetBrains Mono Variable',monospace}
  .tg{font-size:.68rem}
  h1{margin:0 0 .3rem;font:400 clamp(2.45rem,3.6vw,3.2rem)/1.0 'Instrument Serif',Georgia,serif}
  .cp{margin:0;font-size:.94rem;color:var(--mut)}
  .cp strong{color:var(--ink);font-variant-numeric:tabular-nums}
  .sk,.ml{display:grid;gap:.55rem}
  .ml{gap:.36rem}
  .mb{padding:.52rem .64rem;border:1px solid var(--ln);border-radius:0px;background:var(--bg);color:var(--ink);text-align:left;cursor:pointer;font:600 .84rem/1.2 inherit}
  .mb.on{background:var(--acc);border-color:var(--acc);color:oklch(.14 .025 258)}
  .tn{display:grid;gap:.18rem;font-size:.72rem;color:var(--mut)}
  .tn input{width:100%;accent-color:var(--acc)}
  .ch{position:relative;min-height:23rem;overflow:hidden}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  button:focus-visible,input:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.bn{grid-template-columns:1fr}.ch{min-height:20rem}}
</style>"""
    return _make_row("v9_ogl2_02_hakata_caustic_rings", "T3", prompt, think, code)


# =============================================================================
# 03. Auvergne Lithosphere Lab — Voronoi Basalt Convection (T3)
# =============================================================================
def build_03_auvergne_voronoi_basalt() -> dict[str, Any]:
    prompt = (
        "Create a T3 Voronoi basalt convection fracture simulator for Auvergne Lithosphere Lab "
        "(Clermont-Ferrand) in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use volcanic soot and "
        "ember-vermilion OKLCH tokens (no blur, <=2px radius), Syne Variable display, Rethink Sans "
        "Variable copy, and JetBrains Mono Variable sensor metrics. Put the WebGL convection canvas "
        "on the left with a right-hand inspector sidebar featuring thermal regime toggles, cell-scale "
        "steppers, pointer hotspot glow, and clean WebGL2 teardown."
    )
    think = (
        "Auvergne Lithosphere Lab places a WebGL2 basalt viewport left of a vermilion-accented inspector "
        "rail in Syne Variable and OKLCH charcoal tokens. The `#version 300 es` fragment shader computes 2D "
        "Voronoi `F1`/`F2` cell borders for glowing magma seams around the pointer probe. Sync regime and "
        "lattice density through a non-reactive object and clean up with `WEBGL_lose_context`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const REGIMES = [['q', 'Quiescent Crust', 840, 0.62, 0.55], ['u', 'Mantle Upwelling', 1120, 1.05, 1.05], ['f', 'Fissure Surge', 1265, 1.48, 1.45]] as const;

  let canvasEl = $state<HTMLCanvasElement | null>(null);
  let idx = $state(1);
  let cells = $state(5);
  let temp = $state(1088);
  const reg = $derived(REGIMES[idx]);

  const gpu = { idx: 1, cl: 5, mx: 0.45, my: 0.55, draw: null as (() => void) | null };
  $effect(() => { gpu.idx = idx; gpu.cl = cells; gpu.draw?.(); });

  $effect(() => {
    const canvas = canvasEl, host = canvas?.parentElement;
    if (!canvas || !host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ canvas, dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true }); }
    catch { return; }
    const gl = renderer.gl;

    const vertex = `#version 300 es
in vec2 position;in vec2 uv;out vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `#version 300 es
precision highp float;uniform float uT,uF,uS,uC;uniform vec2 uR,uM;in vec2 vUv;out vec4 fragColor;
vec2 h2(vec2 p){vec3 a=fract(p.xyx*vec3(123.3,234.3,345.6));a+=dot(a,a+34.4);return fract(vec2(a.x*a.y,a.y*a.z));}
void main(){
  vec2 asp=vec2(uR.x/max(uR.y,1.),1.),st=(vUv-.5)*asp*uC,mp=(uM-.5)*asp*uC,p=st+vec2(uT*.12*uS,-uT*.08*uS),n=floor(p),f=fract(p);
  float d1=8.,d2=8.,id=0.;
  for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 g=vec2(float(i),float(j)),o=h2(n+g),r=g+.5+.38*sin(uT*.75*uS+6.283*o)-f;float d=dot(r,r);if(d<d1){d2=d1;d1=d;id=o.x;}else if(d<d2)d2=d;}
  float ed=sqrt(d2)-sqrt(d1),ht=exp(-length(st-mp)*1.15),ck=1.-smoothstep(.02,.14+ht*.08,ed);
  vec3 rk=mix(vec3(.055,.052,.056),vec3(.125,.112,.108),sqrt(d1)*.75+id*.25),em=mix(vec3(.68,.16,.06),vec3(.98,.48,.14),clamp(uF*.65+ht*.45,0.,1.));
  fragColor=vec4(clamp(mix(rk+em*(ck*.95+exp(-ed*6.5)*(.55+.45*sin(uT*1.4+id*9.))*.5*uF),vec3(1.,.87,.58),smoothstep(.76,.99,ck*(.75+ht*.45))),0.,1.),1.);
}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uT: { value: 0 }, uF: { value: 1.05 }, uS: { value: 1.05 }, uC: { value: 5 }, uR: { value: [1, 1] }, uM: { value: [0.45, 0.55] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const step = (now: number): void => {
      const r = REGIMES[gpu.idx];
      program.uniforms.uT.value = reduced ? 4.1 : (now - t0) * 0.001;
      program.uniforms.uF.value = r[3]; program.uniforms.uS.value = r[4]; program.uniforms.uC.value = gpu.cl; program.uniforms.uM.value = [gpu.mx, gpu.my];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(step);
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uR.value = [w, h]; if (reduced) step(t0); };
    const move = (ev: PointerEvent): void => {
      const r = host.getBoundingClientRect(); if (!r.width || !r.height) return;
      gpu.mx = Math.max(0, Math.min(1, (ev.clientX - r.left) / r.width)); gpu.my = Math.max(0, Math.min(1, 1 - (ev.clientY - r.top) / r.height));
      temp = Math.round(REGIMES[gpu.idx][2] - Math.hypot(gpu.mx - 0.5, gpu.my - 0.5) * 190);
      if (reduced) step(t0);
    };

    gpu.draw = reduced ? () => step(t0) : null;
    sync(); const ro = new ResizeObserver(sync); ro.observe(host); window.addEventListener('pointermove', move, { passive: true }); step(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); window.removeEventListener('pointermove', move); gpu.draw = null; gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  });
</script>

<main class="lt">
  <section class="pl"><canvas class="gl" bind:this={canvasEl} aria-label="Basalt convection shader"></canvas></section>
  <aside class="ins">
    <div><span class="ey">AUVERGNE LITHOSPHERE · CLERMONT</span><h1>Basalt Convection</h1><p class="sm">Probe <strong>{temp}°C</strong> · Flux <strong>{reg[3].toFixed(2)} W/m²</strong>.</p></div>
    <div class="gp">{#each REGIMES as it, i (it[0])}<button type="button" class={['rb', idx === i && 'on']} onclick={() => (idx = i)}><span>{it[1]}</span><strong>{it[2]}°C</strong></button>{/each}</div>
    <div class="st"><button type="button" onclick={() => (cells = Math.max(3, cells - 1))} aria-label="Decrease lattice">−</button><strong>{cells} × {cells} CELLS</strong><button type="button" onclick={() => (cells = Math.min(9, cells + 1))} aria-label="Increase lattice">+</button></div>
  </aside>
</main>

<style>
  :global(:root){--bg:oklch(.125 .008 28);--pnl:oklch(.165 .01 28);--ink:oklch(.955 .01 74);--mut:oklch(.865 .014 70);--acc:oklch(.67 .21 28);--hi:oklch(.87 .12 52);--ln:oklch(.32 .018 28)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .lt{min-height:100svh;padding:1rem;box-sizing:border-box;display:grid;grid-template-columns:minmax(0,1fr) minmax(18rem,22rem);gap:.9rem}
  .pl,.ins{border:1px solid var(--ln);border-radius:2px}
  .pl{position:relative;min-height:23rem;overflow:hidden}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  .ins{background:var(--pnl);padding:1rem;display:flex;flex-direction:column;justify-content:space-between;gap:.9rem;border-right:3px solid var(--acc)}
  .ey,.rb strong,.st strong,.sm strong{font-family:'JetBrains Mono Variable',monospace}
  .ey{display:block;font-size:.68rem;color:var(--hi);margin-bottom:.22rem}
  h1{margin:0 0 .28rem;font:700 clamp(2.25rem,3.2vw,2.85rem)/1.02 'Syne Variable',sans-serif}
  .sm{margin:0;font-size:.94rem;color:var(--mut)}
  .sm strong{color:var(--ink);font-variant-numeric:tabular-nums}
  .gp{display:grid;gap:.36rem}
  .rb{display:flex;justify-content:space-between;align-items:center;padding:.52rem .64rem;border:1px solid var(--ln);border-radius:0px;background:var(--bg);color:var(--ink);cursor:pointer;font-family:inherit;font-size:.88rem}
  .rb strong{font-size:.74rem;color:var(--hi)}
  .rb.on{background:var(--acc);border-color:var(--acc);color:oklch(.12 .01 28)}
  .rb.on strong{color:oklch(.14 .012 28)}
  .st{display:grid;grid-template-columns:2.2rem 1fr 2.2rem;align-items:center;border:1px solid var(--ln);background:var(--bg)}
  .st strong{text-align:center;font-size:.82rem;font-variant-numeric:tabular-nums}
  .st button{height:2.1rem;border:0;background:oklch(.2 .012 28);color:var(--ink);cursor:pointer}
  button:focus-visible{outline:2px solid var(--hi);outline-offset:2px}
  @media(max-width:860px){.lt{grid-template-columns:1fr}.pl{min-height:20rem}}
</style>"""
    return _make_row("v9_ogl2_03_auvergne_voronoi_basalt", "T3", prompt, think, code)


# =============================================================================
# 04. Croix-Rousse Jacquard Acoustics — Anisotropic Brushed Silk Waves (T2)
# =============================================================================
def build_04_lyon_brushed_silk() -> dict[str, Any]:
    prompt = (
        "Build a T2 anisotropic brushed silk wave studio for Croix-Rousse Jacquard Acoustics in Lyon "
        "using Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use warm espresso-noir and champagne-brass "
        "OKLCH tokens with crisp 0px/2px edges and zero blur, Cormorant Garamond display, Rethink Sans "
        "Variable body, and JetBrains Mono Variable weave metrics. Provide dye-bath palette buttons, "
        "warp-tension stepper controls, pointer grazing-lamp sheen interaction, and clean WebGL2 teardown."
    )
    think = (
        "Croix-Rousse Jacquard pairs a split Cormorant Garamond header with a panoramic anisotropic silk "
        "WebGL2 stage in espresso-noir and champagne-brass OKLCH. Micro-ribbed warp/weft grooves drive dual "
        "tangent sheen lobes under a pointer grazing lamp. Sync dye bath and warp tension via a plain handle, "
        "honor reduced motion with 1 frame, and dispose with `WEBGL_lose_context`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const DYES = [['LY-01', 'Antique Brass', [0.16, 0.12, 0.09], [0.92, 0.78, 0.52]], ['LY-02', 'Madder Plum', [0.17, 0.08, 0.11], [0.89, 0.56, 0.58]], ['LY-03', 'Celadon Ash', [0.09, 0.14, 0.13], [0.72, 0.88, 0.78]]] as const;

  let canvasEl = $state<HTMLCanvasElement | null>(null);
  let idx = $state(0);
  let ten = $state(42);
  let deg = $state(34);
  const dye = $derived(DYES[idx]);

  const lm = { idx: 0, t: 42, lx: 0.55, ly: 0.52, draw: null as (() => void) | null };
  $effect(() => { lm.idx = idx; lm.t = ten; lm.draw?.(); });

  $effect(() => {
    const canvas = canvasEl, host = canvas?.parentElement;
    if (!canvas || !host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ canvas, dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true }); }
    catch { return; }
    const gl = renderer.gl;

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uT,uK;uniform vec2 uR,uL;uniform vec3 uB,uS;varying vec2 vUv;
float cl(vec2 p,float t){return sin(p.x*3.1*uK+p.y*1.4-t*1.1)*.5+cos(p.y*4.2-p.x*1.9+t*.85)*.35+sin((p.x+p.y)*5.6+t*1.4)*.15;}
void main(){
  vec2 asp=vec2(uR.x/max(uR.y,1.),1.),p=(vUv-.5)*asp*2.1,lp=(uL-.5)*asp*2.1;
  float h=cl(p,uT),hx=cl(p+vec2(.02,0.),uT),hy=cl(p+vec2(0.,.02),uT);
  vec3 N=normalize(vec3((h-hx)*6.5,(h-hy)*6.5,1.)),T=normalize(cross(N,vec3(0.,1.,0.))),L=normalize(vec3(lp-p,.72));
  float sth=sqrt(max(0.,1.-pow(dot(T,normalize(L+vec3(0.,0.,1.))),2.))),nl=max(dot(N,L),0.),ap=pow(sth,18.)*nl,wv=.9+.22*sin(vUv.y*220.+h*6.);
  gl_FragColor=vec4(clamp(uB*(.6+.5*nl)*wv+uS*(pow(sth,5.)*.45+ap*.8)*wv+pow(ap,2.)*.42,0.,1.),1.);
}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uT: { value: 0 }, uK: { value: 1 }, uR: { value: [1, 1] }, uL: { value: [0.55, 0.52] }, uB: { value: [...DYES[0][2]] }, uS: { value: [...DYES[0][3]] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const frame = (now: number): void => {
      const d = DYES[lm.idx];
      program.uniforms.uT.value = reduced ? 2.2 : (now - t0) * 0.001;
      program.uniforms.uK.value = lm.t / 42; program.uniforms.uL.value = [lm.lx, lm.ly];
      program.uniforms.uB.value = [...d[2]]; program.uniforms.uS.value = [...d[3]];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(frame);
    };
    const fit = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uR.value = [w, h]; if (reduced) frame(t0); };
    const move = (ev: PointerEvent): void => {
      const r = host.getBoundingClientRect(); if (!r.width || !r.height) return;
      lm.lx = Math.max(0, Math.min(1, (ev.clientX - r.left) / r.width)); lm.ly = Math.max(0, Math.min(1, 1 - (ev.clientY - r.top) / r.height));
      deg = Math.round(Math.atan2(lm.ly - 0.5, lm.lx - 0.5) * (180 / Math.PI));
      if (reduced) frame(t0);
    };

    lm.draw = reduced ? () => frame(t0) : null;
    fit(); const ro = new ResizeObserver(fit); ro.observe(host); window.addEventListener('pointermove', move, { passive: true }); frame(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); window.removeEventListener('pointermove', move); lm.draw = null; gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  });
</script>

<main class="at">
  <header class="tp">
    <div><span class="fl">CROIX-ROUSSE JACQUARD · LYON</span><h1>Anisotropic Silk Wave</h1><p class="bl">Lamp <strong>{deg}°</strong> · Dye <strong>{dye[1]}</strong> · 8-harness satin.</p></div>
    <div class="br">
      <div class="sws" role="radiogroup" aria-label="Dye bath">{#each DYES as d, i (d[0])}<button type="button" role="radio" aria-checked={idx === i} class={['sw', idx === i && 'on']} onclick={() => (idx = i)}>{d[1]}</button>{/each}</div>
      <div class="tn"><span>TENSION</span><div class="tb"><button type="button" onclick={() => (ten = Math.max(24, ten - 6))} aria-label="Dec">−</button><strong>{ten} N</strong><button type="button" onclick={() => (ten = Math.min(72, ten + 6))} aria-label="Inc">+</button></div></div>
    </div>
  </header>
  <section class="st"><canvas class="gl" bind:this={canvasEl} aria-label="Anisotropic brushed silk waves"></canvas></section>
</main>

<style>
  :global(:root){--bg:oklch(.135 .016 48);--srf:oklch(.175 .018 48);--ink:oklch(.955 .014 82);--mut:oklch(.865 .018 76);--brs:oklch(.81 .11 82);--ln:oklch(.32 .024 52)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .at{min-height:100svh;max-width:84rem;margin:0 auto;padding:1rem;box-sizing:border-box;display:grid;grid-template-rows:auto minmax(23rem,1fr);gap:.8rem}
  .tp{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:.9rem;align-items:end;background:var(--srf);border:1px solid var(--ln);border-radius:2px;padding:.9rem 1rem}
  .fl,.tn span,.tb strong,.bl strong{font-family:'JetBrains Mono Variable',monospace}
  .fl{display:block;font-size:.68rem;color:var(--brs);margin-bottom:.2rem}
  h1{margin:0 0 .22rem;font:600 clamp(2.5rem,4vw,3.3rem)/.98 'Cormorant Garamond',Georgia,serif}
  .bl{margin:0;font-size:.94rem;color:var(--mut)}
  .bl strong{color:var(--ink);font-variant-numeric:tabular-nums}
  .br{display:grid;gap:.48rem}
  .sws{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.36rem}
  .sw{padding:.48rem .52rem;border:1px solid var(--ln);border-radius:0px;background:var(--bg);color:var(--ink);cursor:pointer;font:600 .8rem/1.1 inherit}
  .sw.on{background:var(--brs);border-color:var(--brs);color:oklch(.14 .018 48)}
  .tn{display:flex;justify-content:space-between;align-items:center;border-top:1px solid var(--ln);padding-top:.42rem;font-size:.7rem;color:var(--mut)}
  .tb{display:inline-grid;grid-template-columns:1.9rem 4rem 1.9rem;align-items:center;border:1px solid var(--ln);background:var(--bg)}
  .tb button{height:1.85rem;border:0;background:oklch(.21 .02 48);color:var(--ink);cursor:pointer}
  .tb strong{text-align:center;font-size:.8rem;color:var(--ink);font-variant-numeric:tabular-nums}
  .st{position:relative;border:1px solid var(--ln);border-radius:2px;overflow:hidden}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  button:focus-visible{outline:2px solid var(--brs);outline-offset:2px}
  @media(max-width:840px){.tp,.sws{grid-template-columns:1fr}}
</style>"""
    return _make_row("v9_ogl2_04_lyon_brushed_silk", "T2", prompt, think, code)


# =============================================================================
# 05. Rovaniemi Ionosphere Array — Spectral Plasma Aurora (T3)
# =============================================================================
def build_05_rovaniemi_plasma_aurora() -> dict[str, Any]:
    prompt = (
        "Build a T3 spectral plasma aurora observatory for Rovaniemi Ionosphere Array in Lapland "
        "using Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use polar-night slate and boreal-emerald "
        "OKLCH tokens with zero blur and <=2px corners, Bricolage Grotesque Variable display, Plus Jakarta "
        "Sans Variable body, and JetBrains Mono Variable geomagnetic readouts. Overlay a solid title plaque "
        "and bottom-right Kp-storm dock with a bespoke inline SVG flux gauge over a full-bleed aurora curtain "
        "shader with pointer geomagnetic shear and reduced-motion static framing."
    )
    think = (
        "Rovaniemi Ionosphere Array overlays solid polar-slate plaques (Bricolage Grotesque display and a "
        "bottom-right Kp storm dock with inline SVG flux arc) over a full-bleed WebGL2 aurora stage. Six "
        "folded plasma curtains emit oxygen-green and nitrogen-crimson bands with pointer shear. Sync storm "
        "index via a plain handle and tear down cleanly with `WEBGL_lose_context`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const STORMS = [['Kp 3', 'Quiet Arc', 0.62, 0.86, 0.18, 142], ['Kp 5', 'G1 Substorm', 1.05, 1.18, 0.44, 318], ['Kp 7', 'G3 Corona', 1.52, 1.46, 0.78, 584]] as const;

  let canvasEl = $state<HTMLCanvasElement | null>(null);
  let idx = $state(1);
  let shear = $state(12);
  const st = $derived(STORMS[idx]);
  const dash = $derived(Math.round((st[5] / 650) * 88));

  const io = { idx: 1, px: 0.5, py: 0.5, draw: null as (() => void) | null };
  $effect(() => { io.idx = idx; io.draw?.(); });

  $effect(() => {
    const canvas = canvasEl, host = canvas?.parentElement;
    if (!canvas || !host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ canvas, dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true }); }
    catch { return; }
    const gl = renderer.gl;

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uT,uS,uG,uC;uniform vec2 uR,uP;varying vec2 vUv;
float sh(vec2 p){p=fract(p*vec2(127.1,311.7));p+=dot(p,p+45.3);return fract(p.x*p.y);}
void main(){
  float asp=uR.x/max(uR.y,1.),shr=(uP.x-.5)*.9,tlt=(uP.y-.5)*.45;
  vec2 sc=floor(vUv*vec2(140.*asp,90.));
  vec3 sky=mix(vec3(.025,.042,.088),vec3(.012,.02,.045),vUv.y)+vec3(.76,.88,.98)*step(.992,sh(sc))*smoothstep(.2,.7,vUv.y)*.6;
  vec3 au=vec3(0.);
  for(int i=0;i<6;i++){
    float fi=float(i),x=(vUv.x-.5)*asp*(1.5+fi*.22)+shr*(.3+vUv.y*.7);
    float dy=vUv.y-(.34+fi*.065+sin(x*(2.6+fi*.45)+uT*.55*uS+fi*1.4)*.16+sin(x*5.8-uT*.85*uS)*.06+tlt*.18);
    float cur=exp(-max(0.,dy)*(4.8-fi*.3))*smoothstep(-.045,.04,dy)*(.62+.38*sin(x*19.+uT*.7*uS+fi*2.));
    au+=mix(mix(vec3(.14,.92,.58),vec3(.12,.76,.86),smoothstep(.04,.22,dy)),vec3(.84,.24,.48),smoothstep(.16,.42,dy)*(.35+uC*.65))*cur*(.42-fi*.02);
  }
  gl_FragColor=vec4(clamp(sky+au*uG*.62,0.,1.),1.);
}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uT: { value: 0 }, uS: { value: 1.05 }, uG: { value: 1.18 }, uC: { value: 0.44 }, uR: { value: [1, 1] }, uP: { value: [0.5, 0.5] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const frame = (now: number): void => {
      const s = STORMS[io.idx];
      program.uniforms.uT.value = reduced ? 3.4 : (now - t0) * 0.001;
      program.uniforms.uS.value = s[2]; program.uniforms.uG.value = s[3]; program.uniforms.uC.value = s[4]; program.uniforms.uP.value = [io.px, io.py];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(frame);
    };
    const fit = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uR.value = [w, h]; if (reduced) frame(t0); };
    const move = (ev: PointerEvent): void => {
      const b = host.getBoundingClientRect(); if (!b.width || !b.height) return;
      io.px = Math.max(0, Math.min(1, (ev.clientX - b.left) / b.width)); io.py = Math.max(0, Math.min(1, 1 - (ev.clientY - b.top) / b.height));
      shear = Math.round((io.px - 0.5) * 64);
      if (reduced) frame(t0);
    };

    io.draw = reduced ? () => frame(t0) : null;
    fit(); const ro = new ResizeObserver(fit); ro.observe(host); window.addEventListener('pointermove', move, { passive: true }); frame(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); window.removeEventListener('pointermove', move); io.draw = null; gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  });
</script>

<main class="pl">
  <div class="sk"><canvas class="gl" bind:this={canvasEl} aria-label="Spectral plasma aurora curtains"></canvas></div>
  <header class="pq hd"><span class="st">ROVANIEMI ARRAY · 66.50°N</span><h1>Spectral Plasma Aurora</h1><p class="ds">557.7 nm / 630.0 nm curtains · Flux <strong>{st[5]} nT</strong> · Shear <strong>{shear}°</strong>.</p></header>
  <section class="pq dk" aria-label="Geomagnetic storm">
    <svg class="ac" viewBox="0 0 64 36" aria-hidden="true"><path d="M6 32 A26 26 0 0 1 58 32" fill="none" stroke="oklch(.32 .04 220)" stroke-width="4" /><path d="M6 32 A26 26 0 0 1 58 32" fill="none" stroke="var(--acc)" stroke-width="4" stroke-dasharray={`${dash} 90`} /></svg>
    <div class="kp" role="radiogroup" aria-label="Kp band">{#each STORMS as s, i (s[0])}<button type="button" role="radio" aria-checked={idx === i} class={['kb', idx === i && 'on']} onclick={() => (idx = i)}><span>{s[0]}</span><strong>{s[1]}</strong></button>{/each}</div>
  </section>
</main>

<style>
  :global(:root){--bg:oklch(.12 .022 238);--crd:oklch(.155 .024 238 / .95);--ink:oklch(.965 .008 210);--mut:oklch(.875 .016 218);--acc:oklch(.83 .17 158);--ln:oklch(.33 .04 226)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  .pl{position:relative;min-height:100svh;padding:1rem;box-sizing:border-box;display:flex;flex-direction:column;justify-content:space-between;gap:1rem;overflow:hidden}
  .sk{position:absolute;inset:0}
  .gl{width:100%;height:100%;display:block}
  .pq{position:relative;z-index:2;background:var(--crd);border:1px solid var(--ln);border-radius:2px;padding:.9rem 1rem}
  .hd{width:min(30rem,100%);border-left:3px solid var(--acc)}
  .st,.ds strong,.kb span{font-family:'JetBrains Mono Variable',monospace}
  .st{display:block;font-size:.68rem;color:var(--acc);margin-bottom:.2rem}
  h1{margin:0 0 .25rem;font:700 clamp(2.25rem,3.6vw,3rem)/1.02 'Bricolage Grotesque Variable',sans-serif}
  .ds{margin:0;font-size:.94rem;color:var(--mut)}
  .ds strong{color:var(--ink);font-variant-numeric:tabular-nums}
  .dk{align-self:flex-end;width:min(33rem,100%);display:grid;grid-template-columns:3.8rem minmax(0,1fr);align-items:center;gap:.75rem}
  .ac{width:3.8rem;height:2.15rem}
  .kp{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.36rem}
  .kb{padding:.44rem .52rem;border:1px solid var(--ln);border-radius:0px;background:var(--bg);color:var(--ink);text-align:left;cursor:pointer;display:grid;font-family:inherit}
  .kb span{font-size:.66rem;color:var(--mut)}
  .kb.on{background:var(--acc);border-color:var(--acc);color:oklch(.13 .02 220)}
  .kb.on span{color:oklch(.2 .025 220)}
  button:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:680px){.dk,.kp{grid-template-columns:1fr}}
</style>"""
    return _make_row("v9_ogl2_05_rovaniemi_plasma_aurora", "T3", prompt, think, code)


# =============================================================================
# 06. Cremona Luthier Harmonics — Acoustic Chladni Nodal Plates (T2, Daylight)
# =============================================================================
def build_06_cremona_chladni_plates() -> dict[str, Any]:
    prompt = (
        "Design a T2 daylight acoustic Chladni nodal plate laboratory for Cremona Luthier Harmonics "
        "in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use warm archival alabaster paper, deep sumi "
        "charcoal ink, and luthier crimson OKLCH tokens (no blur, <=2px corners), Newsreader Variable "
        "display, Rethink Sans Variable body, and JetBrains Mono Variable frequency specs. Provide integer "
        "eigenmode m/n steppers, spruce plate presets, a bespoke inline SVG harmonic bar diagram, pointer "
        "bow-excitation shifting, and clean reduced-motion and WebGL2 disposal."
    )
    think = (
        "Cremona Luthier Harmonics is a daylight archival bench on alabaster OKLCH paper with Newsreader "
        "Variable headings. The WebGL2 plate solves the Chladni standing-wave equation `cos(n*pi*x)*cos(m*pi*y) "
        "- cos(m*pi*x)*cos(n*pi*y)` with pointer bowing ripples and fine sand on spruce grain. Mode steppers "
        "sync through a non-reactive handle, honor reduced motion, and release via `WEBGL_lose_context`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const MODES = [['X-Mode', 2, 3], ['Ring Mode', 3, 5], ['Bridge Hill', 4, 7]] as const;

  let canvasEl = $state<HTMLCanvasElement | null>(null);
  let m = $state(3);
  let n = $state(5);
  let bow = $state(50);
  const hz = $derived(10 * (m * m + n * n));

  const pl = { m: 3, n: 5, bx: 0.5, by: 0.5, draw: null as (() => void) | null };
  $effect(() => { pl.m = m; pl.n = n; pl.draw?.(); });

  $effect(() => {
    const canvas = canvasEl, host = canvas?.parentElement;
    if (!canvas || !host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ canvas, dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true }); }
    catch { return; }
    const gl = renderer.gl;

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uT;uniform vec2 uM,uR,uB;varying vec2 vUv;
void main(){
  float pi=3.14159;vec2 asp=vec2(uR.x/max(uR.y,1.),1.),p=(vUv-.5)*asp*1.85,bw=(uB-.5)*asp*1.85;
  float mo=.24*sin(uT*1.2),f=(1.+mo)*cos(uM.y*pi*p.x*.52)*cos(uM.x*pi*p.y*.52)-(1.-mo)*cos(uM.x*pi*p.x*.52)*cos(uM.y*pi*p.y*.52)+.28*sin(length(p-bw)*14.-uT*2.3)*exp(-length(p-bw)*1.4);
  vec3 sp=mix(vec3(.935,.905,.845),vec3(.88,.84,.76),.25+.25*sin(p.x*36.));
  gl_FragColor=vec4(clamp(mix(mix(sp,vec3(.12,.105,.095),clamp(exp(-abs(f)*10.5)*1.15,0.,1.)),vec3(.66,.16,.12),exp(-abs(length(p-bw)-.09)*52.)*.82),0.,1.),1.);
}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uT: { value: 0 }, uM: { value: [3, 5] }, uR: { value: [1, 1] }, uB: { value: [0.5, 0.5] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const tick = (now: number): void => {
      program.uniforms.uT.value = reduced ? 1.9 : (now - t0) * 0.001;
      program.uniforms.uM.value = [pl.m, pl.n]; program.uniforms.uB.value = [pl.bx, pl.by];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(tick);
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uR.value = [w, h]; if (reduced) tick(t0); };
    const move = (ev: PointerEvent): void => {
      const r = host.getBoundingClientRect(); if (!r.width || !r.height) return;
      pl.bx = Math.max(0, Math.min(1, (ev.clientX - r.left) / r.width)); pl.by = Math.max(0, Math.min(1, 1 - (ev.clientY - r.top) / r.height));
      bow = Math.round(pl.bx * 100);
      if (reduced) tick(t0);
    };

    pl.draw = reduced ? () => tick(t0) : null;
    sync(); const ro = new ResizeObserver(sync); ro.observe(host); window.addEventListener('pointermove', move, { passive: true }); tick(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); window.removeEventListener('pointermove', move); pl.draw = null; gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  });
</script>

<main class="st">
  <header class="hd">
    <div><span class="ky">CREMONA LUTHIER HARMONICS</span><h1>Chladni Nodal Plate</h1></div>
    <p class="in">Spruce resonance <strong>{hz} Hz</strong> · Bow <strong>{bow}%</strong> · Mode ({m},{n}).</p>
  </header>
  <div class="gd">
    <section class="pbx"><canvas class="gl" bind:this={canvasEl} aria-label="Chladni nodal figure"></canvas></section>
    <aside class="pn">
      <div class="ls">{#each MODES as r (r[0])}<button type="button" class={['pb', m === r[1] && n === r[2] && 'on']} onclick={() => { m = r[1]; n = r[2]; }}>{r[0]} ({r[1]},{r[2]})</button>{/each}</div>
      <div class="ax">
        <div class="ct"><button type="button" onclick={() => (m = Math.max(1, m - 1))} aria-label="Dec m">−</button><strong>M {m}</strong><button type="button" onclick={() => (m = Math.min(8, m + 1))} aria-label="Inc m">+</button></div>
        <div class="ct"><button type="button" onclick={() => (n = Math.max(1, n - 1))} aria-label="Dec n">−</button><strong>N {n}</strong><button type="button" onclick={() => (n = Math.min(9, n + 1))} aria-label="Inc n">+</button></div>
      </div>
      <svg class="bs" viewBox="0 0 88 30" aria-hidden="true"><rect x="4" y={28 - m * 3} width="16" height={m * 3} fill="var(--ink)" /><rect x="26" y={28 - n * 2.5} width="16" height={n * 2.5} fill="var(--acc)" /><rect x="48" y={28 - (m + n)} width="16" height={m + n} fill="var(--ink)" /></svg>
    </aside>
  </div>
</main>

<style>
  :global(:root){--bg:oklch(.962 .012 84);--crd:oklch(.99 .005 84);--ink:oklch(.16 .01 55);--mut:oklch(.35 .014 55);--acc:oklch(.5 .19 26);--ln:oklch(.76 .018 76)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .st{min-height:100svh;max-width:82rem;margin:0 auto;padding:1rem;box-sizing:border-box;display:grid;grid-template-rows:auto 1fr;gap:.82rem}
  .hd{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr);gap:.9rem;align-items:end;border-bottom:1px solid var(--ln);padding-bottom:.7rem}
  .ky,.ct strong,.in strong{font-family:'JetBrains Mono Variable',monospace}
  .ky{display:block;font-size:.68rem;color:var(--acc);margin-bottom:.2rem}
  h1{margin:0;font:500 clamp(2.4rem,3.8vw,3.2rem)/1.0 'Newsreader Variable',Georgia,serif}
  .in{margin:0;font-size:.94rem;color:var(--mut)}
  .in strong{color:var(--ink);font-variant-numeric:tabular-nums}
  .gd{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(17rem,21rem);gap:.9rem}
  .pbx,.pn{border:1px solid var(--ln);border-radius:2px}
  .pbx{position:relative;min-height:23rem;overflow:hidden}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  .pn{background:var(--crd);padding:.95rem;display:flex;flex-direction:column;justify-content:space-between;gap:.8rem}
  .ls{display:grid;gap:.35rem}
  .pb{padding:.52rem .62rem;border:1px solid var(--ln);border-radius:0px;background:var(--bg);color:var(--ink);text-align:left;cursor:pointer;font:600 .86rem/1.2 inherit}
  .pb.on{background:var(--ink);border-color:var(--ink);color:var(--crd)}
  .ax{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.48rem}
  .ct{display:grid;grid-template-columns:2rem 1fr 2rem;align-items:center;border:1px solid var(--ln);background:var(--bg)}
  .ct button{height:2rem;border:0;background:oklch(.91 .014 82);color:var(--ink);cursor:pointer}
  .ct strong{text-align:center;font-size:.82rem;font-variant-numeric:tabular-nums}
  .bs{width:100%;height:2rem;border-top:1px solid var(--ln);padding-top:.45rem}
  button:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.hd,.gd{grid-template-columns:1fr}.pbx{min-height:20rem}}
</style>"""
    return _make_row("v9_ogl2_06_cremona_chladni_plates", "T2", prompt, think, code)


# =============================================================================
# 07. Ghent Barometry Foundry — Liquid Mercury Refraction (T3)
# =============================================================================
def build_07_ghent_liquid_mercury() -> dict[str, Any]:
    prompt = (
        "Build a T3 liquid mercury refraction and capillary meniscus bench for Ghent Barometry Foundry "
        "in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use dark chrome graphite and liquid-silver OKLCH "
        "tokens (zero blur, <=2px corners), Unbounded Variable display, Space Grotesk Variable copy, and "
        "JetBrains Mono Variable barometric readouts. Include a compact top control bar with viscosity presets "
        "and a live pause toggle, pointer-damped mercury wake ripples with Fresnel chrome reflections, and "
        "clean reduced-motion and WebGL2 disposal."
    )
    think = (
        "Ghent Barometry Foundry frames a full-bleed dark-chrome mercury pool with a top Unbounded Variable "
        "control bar and a bottom pressure plaque. Capillary swells and an inertia-damped pointer wake drive "
        "finite-difference normals for Fresnel studio reflections with RGB refraction. Sync alloy presets and "
        "freeze toggle via a plain handle and dispose cleanly via `WEBGL_lose_context`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const FLUIDS = [['hg20', 'Hg 20°C', 1.0, 4.8, 1013.2], ['hg00', 'Cryo Hg', 0.68, 6.2, 1028.6], ['gal', 'Galinstan', 1.38, 3.9, 994.4]] as const;

  let canvasEl = $state<HTMLCanvasElement | null>(null);
  let idx = $state(0);
  let paused = $state(false);
  let deltaPa = $state(0);
  const fl = $derived(FLUIDS[idx]);

  const sim = { idx: 0, p: false, tx: 0.5, ty: 0.5, cx: 0.5, cy: 0.5, vel: 0, draw: null as (() => void) | null };
  $effect(() => { sim.idx = idx; sim.p = paused; sim.draw?.(); });

  $effect(() => {
    const canvas = canvasEl, host = canvas?.parentElement;
    if (!canvas || !host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ canvas, dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true }); }
    catch { return; }
    const gl = renderer.gl;

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uT,uK,uV;uniform vec2 uR,uW;varying vec2 vUv;
float sf(vec2 p,vec2 w,float t){float r=length(p-w);return sin(p.x*uK+t*1.2)*cos(p.y*uK*.78-t*.9)*.22+sin((p.x*.7-p.y*.9)*uK*1.35+t*1.5)*.14+exp(-r*2.3)*sin(r*16.-t*3.1)*(.16+uV*.32);}
vec3 env(vec3 d){return vec3(.055,.062,.082)+vec3(.84,.89,.96)*smoothstep(.32,.86,sin(d.y*5.2+d.x*2.1))*.72+vec3(.95,.97,1.)*smoothstep(.55,.96,cos(d.x*4.4-d.y*1.8))*.45+vec3(.58,.82,.98)*pow(clamp(1.-abs(d.z),0.,1.),2.2)*.42;}
void main(){
  vec2 asp=vec2(uR.x/max(uR.y,1.),1.),p=(vUv-.5)*asp*1.8,w=(uW-.5)*asp*1.8;
  float h=sf(p,w,uT),hx=sf(p+vec2(.018,0.),w,uT),hy=sf(p+vec2(0.,.018),w,uT);
  vec3 N=normalize(vec3((h-hx)*7.8,(h-hy)*7.8,1.)),V=normalize(vec3(-p*.25,1.)),R=reflect(-V,N);
  float fr=.22+.78*pow(1.-max(dot(N,V),0.),3.4),sp=pow(max(dot(R,normalize(vec3(.35,.55,.76))),0.),28.);
  vec3 ch=vec3(env(normalize(R+vec3(.04,0.,0.))).r,env(R).g,env(normalize(R-vec3(.04,.02,0.))).b);
  gl_FragColor=vec4(clamp(mix(vec3(.04,.045,.06),ch,fr)+vec3(.96,.98,1.)*sp*.75,0.,1.),1.);
}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uT: { value: 0 }, uK: { value: 4.8 }, uV: { value: 0 }, uR: { value: [1, 1] }, uW: { value: [0.5, 0.5] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0, last = performance.now(), clk = reduced ? 2.4 : 0;

    const loop = (now: number): void => {
      const f = FLUIDS[sim.idx], dt = Math.min(0.05, (now - last) * 0.001); last = now;
      if (!reduced && !sim.p) clk += dt * f[2];
      sim.cx += (sim.tx - sim.cx) * 0.14; sim.cy += (sim.ty - sim.cy) * 0.14; sim.vel *= 0.92;
      program.uniforms.uT.value = clk; program.uniforms.uK.value = f[3]; program.uniforms.uV.value = sim.vel; program.uniforms.uW.value = [sim.cx, sim.cy];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(loop);
    };
    const fit = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uR.value = [w, h]; if (reduced) loop(last); };
    const move = (ev: PointerEvent): void => {
      const b = host.getBoundingClientRect(); if (!b.width || !b.height) return;
      const nx = Math.max(0, Math.min(1, (ev.clientX - b.left) / b.width)), ny = Math.max(0, Math.min(1, 1 - (ev.clientY - b.top) / b.height));
      sim.vel = Math.min(1, sim.vel + Math.hypot(nx - sim.tx, ny - sim.ty) * 4.5); sim.tx = nx; sim.ty = ny; deltaPa = Math.round((nx - 0.5) * 44);
      if (reduced) { sim.cx = nx; sim.cy = ny; loop(last); }
    };

    sim.draw = reduced ? () => loop(last) : null;
    fit(); const ro = new ResizeObserver(fit); ro.observe(host); window.addEventListener('pointermove', move, { passive: true }); loop(last);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); window.removeEventListener('pointermove', move); sim.draw = null; gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  });
</script>

<main class="fn">
  <div class="pl"><canvas class="gl" bind:this={canvasEl} aria-label="Liquid mercury capillary reflection"></canvas></div>
  <header class="br">
    <div><span class="ky">GHENT BAROMETRY FOUNDRY</span><h1>Mercury Meniscus</h1></div>
    <nav class="ac" aria-label="Alloy presets">
      {#each FLUIDS as f, i (f[0])}<button type="button" class={['bt', idx === i && 'on']} onclick={() => (idx = i)}>{f[1]}</button>{/each}
      <button type="button" class="bt gh" onclick={() => (paused = !paused)}>{paused ? 'Resume' : 'Freeze'}</button>
    </nav>
  </header>
  <section class="gg"><p class="nt">Column <strong>{(fl[4] + deltaPa * 0.1).toFixed(1)} hPa</strong> · Wake <strong>{deltaPa >= 0 ? `+${deltaPa}` : deltaPa} Pa</strong>.</p></section>
</main>

<style>
  :global(:root){--bg:oklch(.12 .01 258);--pnl:oklch(.155 .012 258 / .95);--ink:oklch(.965 .005 250);--mut:oklch(.865 .014 242);--sil:oklch(.84 .08 228);--ln:oklch(.32 .02 252)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Space Grotesk Variable',sans-serif}
  .fn{position:relative;min-height:100svh;padding:1rem;box-sizing:border-box;display:flex;flex-direction:column;justify-content:space-between;gap:1rem;overflow:hidden}
  .pl{position:absolute;inset:0}
  .gl{width:100%;height:100%;display:block}
  .br,.gg{position:relative;z-index:2;background:var(--pnl);border:1px solid var(--ln);border-radius:2px;padding:.82rem 1rem}
  .br{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:.6rem;border-top:2px solid var(--sil)}
  .ky,.bt,.nt strong{font-family:'JetBrains Mono Variable',monospace}
  .ky{display:block;font-size:.66rem;color:var(--sil);margin-bottom:.18rem}
  h1{margin:0;font:600 clamp(2.15rem,3.4vw,2.75rem)/1.04 'Unbounded Variable',sans-serif}
  .ac{display:flex;flex-wrap:wrap;gap:.35rem}
  .bt{padding:.42rem .66rem;border:1px solid var(--ln);border-radius:1px;background:var(--bg);color:var(--ink);font-size:.74rem;cursor:pointer}
  .bt.on{background:var(--sil);border-color:var(--sil);color:oklch(.13 .014 256);font-weight:600}
  .bt.gh{border-color:var(--sil)}
  .gg{width:min(28rem,100%)}
  .nt{margin:0;font-size:.94rem;color:var(--mut)}
  .nt strong{color:var(--ink);font-variant-numeric:tabular-nums}
  button:focus-visible{outline:2px solid var(--sil);outline-offset:2px}
</style>"""
    return _make_row("v9_ogl2_07_ghent_liquid_mercury", "T3", prompt, think, code)


# =============================================================================
# 08. Valparaíso Trench Cartography — Bathymetric Sonar Contours (T2)
# =============================================================================
def build_08_valparaiso_sonar_contours() -> dict[str, Any]:
    prompt = (
        "Create a T2 bathymetric sonar contour chart for Valparaíso Trench Cartography (Chilean Abyssal "
        "Margin) in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use abyssal maritime slate and sonar "
        "cyan-mint OKLCH tokens (no blur, <=2px corners), Archivo Variable display, Rethink Sans Variable "
        "body, and JetBrains Mono Variable coordinates. Include 4 swath sector buttons, click-to-drop "
        "acoustic beacon ping coordinates, a rotating GLSL sonar sweep over seabed contours, a bespoke "
        "inline SVG trench profile, and strict WebGL2 disposal."
    )
    think = (
        "Valparaíso Trench Cartography uses a three-band hydrographic chart: Archivo Variable masthead, "
        "central WebGL2 sonar viewport, and bottom four-sector swath selector beside an inline SVG profile. "
        "GLSL renders seabed contours under a rotating sonar beam and clicked acoustic ping beacon using "
        "OGL `Vec2` uniforms synced via a plain handle with `WEBGL_lose_context` cleanup."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle, Vec2 } from 'ogl';

  const SWATHS = [['VP-N', 'Aconcagua', 4820, 1.1, 14, 0.95], ['VP-C', 'Richards Deep', 7640, 1.6, 18, 1.25], ['VP-S', 'San Antonio', 3910, 0.9, 11, 0.8], ['VP-W', 'Fernandez', 5490, 1.3, 16, 1.1]] as const;

  let canvasEl = $state<HTMLCanvasElement | null>(null);
  let idx = $state(1);
  let bLat = $state(33.04);
  let bLon = $state(72.62);
  const sw = $derived(SWATHS[idx]);

  const sn = { idx: 1, bc: new Vec2(0.58, 0.44), cr: new Vec2(0.5, 0.5), r: new Vec2(1, 1), draw: null as (() => void) | null };
  $effect(() => { sn.idx = idx; sn.draw?.(); });

  function drop(ev: MouseEvent): void {
    const r = (ev.currentTarget as HTMLCanvasElement).getBoundingClientRect(); if (!r.width || !r.height) return;
    const nx = Math.max(0.05, Math.min(0.95, (ev.clientX - r.left) / r.width)), ny = Math.max(0.05, Math.min(0.95, 1 - (ev.clientY - r.top) / r.height));
    sn.bc.set(nx, ny); bLat = +(32.2 + (1 - ny) * 1.9).toFixed(2); bLon = +(71.8 + nx * 1.8).toFixed(2); sn.draw?.();
  }

  $effect(() => {
    const canvas = canvasEl, host = canvas?.parentElement;
    if (!canvas || !host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ canvas, dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true }); }
    catch { return; }
    const gl = renderer.gl;

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uT,uSl,uBd,uSw;uniform vec2 uR,uBc,uCr;varying vec2 vUv;
void main(){
  vec2 asp=vec2(uR.x/max(uR.y,1.),1.),p=(vUv-.5)*asp*2.,bc=(uBc-.5)*asp*2.,cr=(uCr-.5)*asp*2.;
  float h=clamp(.5+.28*sin(p.x*2.6*uSl+cos(p.y*1.9))+.2*cos(p.y*3.1-p.x*1.4*uSl+uT*.3),0.,1.);
  float iso=1.-smoothstep(.025,.09,abs(fract(h*uBd)-.5)),rc=length(p);
  float bm=exp(-mod(mod(uT*uSw,6.283)-3.1416-atan(p.y,p.x)+6.283,6.283)*3.1)*smoothstep(1.65,.1,rc);
  float bd=length(p-bc),pg=exp(-abs(bd-fract(uT*.55)*.75)*32.)*(1.-fract(uT*.55));
  vec3 c=mix(vec3(.028,.068,.092),vec3(.075,.195,.245),h)+vec3(.32,.88,.84)*(iso*.42+bm*(.4+iso*.55));
  gl_FragColor=vec4(clamp(c+vec3(.76,.98,.92)*(pg*.85+exp(-bd*26.)*.9+exp(-length(p-cr)*5.)*.22),0.,1.),1.);
}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uT: { value: 0 }, uSl: { value: 1.58 }, uBd: { value: 18 }, uSw: { value: 1.25 }, uR: { value: sn.r }, uBc: { value: sn.bc }, uCr: { value: sn.cr } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const frame = (now: number): void => {
      const s = SWATHS[sn.idx];
      program.uniforms.uT.value = reduced ? 1.8 : (now - t0) * 0.001;
      program.uniforms.uSl.value = s[3]; program.uniforms.uBd.value = s[4]; program.uniforms.uSw.value = s[5];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(frame);
    };
    const sync = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); sn.r.set(w, h); if (reduced) frame(t0); };
    const move = (ev: PointerEvent): void => {
      const b = host.getBoundingClientRect(); if (!b.width || !b.height) return;
      sn.cr.set(Math.max(0, Math.min(1, (ev.clientX - b.left) / b.width)), Math.max(0, Math.min(1, 1 - (ev.clientY - b.top) / b.height)));
      if (reduced) frame(t0);
    };

    sn.draw = reduced ? () => frame(t0) : null;
    sync(); const ro = new ResizeObserver(sync); ro.observe(host); window.addEventListener('pointermove', move, { passive: true }); frame(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); window.removeEventListener('pointermove', move); sn.draw = null; gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  });
</script>

<main class="ch">
  <header class="cb">
    <div><span class="ky">VALPARAÍSO CARTOGRAPHY</span><h1>Bathymetric Sonar Swath</h1></div>
    <p class="bf">Depth <strong>{sw[2].toLocaleString()} m</strong> · Ping <strong>{bLat}°S {bLon}°W</strong>.</p>
  </header>
  <section class="sb"><canvas class="gl" bind:this={canvasEl} onclick={drop} aria-label="Bathymetric sonar sweep"></canvas></section>
  <footer class="dk">
    <div class="sc" role="radiogroup" aria-label="Swath">{#each SWATHS as s, i (s[0])}<button type="button" role="radio" aria-checked={idx === i} class={['bt', idx === i && 'on']} onclick={() => (idx = i)}>{s[1]} · {s[2]} m</button>{/each}</div>
    <svg class="sv" viewBox="0 0 120 32" aria-hidden="true"><path d="M2 8 L28 11 L48 26 L68 29 L88 15 L118 9" fill="none" stroke="var(--acc)" stroke-width="1.8" /></svg>
  </footer>
</main>

<style>
  :global(:root){--bg:oklch(.135 .022 225);--srf:oklch(.175 .025 225);--ink:oklch(.955 .01 215);--mut:oklch(.865 .018 212);--acc:oklch(.83 .14 190);--ln:oklch(.33 .036 220)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .ch{min-height:100svh;max-width:84rem;margin:0 auto;padding:1rem;box-sizing:border-box;display:grid;grid-template-rows:auto minmax(22rem,1fr) auto;gap:.8rem}
  .cb{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr);gap:.9rem;align-items:end;background:var(--srf);border:1px solid var(--ln);border-radius:2px;padding:.85rem 1rem}
  .ky,.bf strong{font-family:'JetBrains Mono Variable',monospace}
  .ky{display:block;font-size:.68rem;color:var(--acc);margin-bottom:.18rem}
  h1{margin:0;font:700 clamp(2.3rem,3.6vw,3rem)/1.02 'Archivo Variable',sans-serif}
  .bf{margin:0;font-size:.94rem;color:var(--mut)}
  .bf strong{color:var(--ink);font-variant-numeric:tabular-nums}
  .sb{position:relative;border:1px solid var(--ln);border-radius:2px;overflow:hidden}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block;cursor:crosshair}
  .dk{display:grid;grid-template-columns:minmax(0,1fr) 7.5rem;gap:.65rem;align-items:center}
  .sc{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:.36rem}
  .bt{padding:.52rem .58rem;border:1px solid var(--ln);border-radius:0px;background:var(--srf);color:var(--ink);text-align:left;cursor:pointer;font:600 .8rem/1.1 inherit}
  .bt.on{background:var(--acc);border-color:var(--acc);color:oklch(.13 .02 220)}
  .sv{width:100%;height:2.2rem;background:var(--srf);border:1px solid var(--ln);border-radius:2px;padding:.2rem;box-sizing:border-box}
  button:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:900px){.cb,.dk{grid-template-columns:1fr}.sc{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style>"""
    return _make_row("v9_ogl2_08_valparaiso_sonar_contours", "T2", prompt, think, code)


# =============================================================================
# 09. Bologna Optical Photolab — Chromatic Slit-Scan Diffraction (T3)
# =============================================================================
def build_09_bologna_slitscan_diffraction() -> dict[str, Any]:
    prompt = (
        "Build a T3 chromatic slit-scan diffraction studio for Bologna Optical Photolab in Svelte 5.60 "
        "+ OGL WebGL2 + Native Modern CSS. Use 35mm darkroom carbon, safelight vermilion, and archival "
        "cream OKLCH tokens (no blur, <=2px corners), Space Grotesk Variable display, Plus Jakarta Sans "
        "Variable body, and JetBrains Mono Variable optical specs. Compose a three-column darkroom bench "
        "with emulsion index notes on the left, a live slit-scan spectral diffraction viewport in the center, "
        "grating pitch and dispersion sliders on the right, and strict WebGL2 cleanup."
    )
    think = (
        "Bologna Optical Photolab uses a three-column darkroom bench: Space Grotesk index rail left, WebGL2 "
        "slit-scan gate center, grating sliders right. The `#version 300 es` fragment shader splits five "
        "spectral wavelengths across a temporal slit-scan delay with Fraunhofer fringes and a vermilion "
        "pointer aperture line. Sync presets via a plain handle and dispose cleanly with `WEBGL_lose_context`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const STOCKS = [['500t', '500T Anamorphic', 22, 0.72, 1.0], ['ortho', 'Ortho Grating', 34, 0.44, 0.76], ['prism', 'Dichroic Split', 16, 1.18, 1.32]] as const;

  let canvasEl = $state<HTMLCanvasElement | null>(null);
  let idx = $state(0);
  let pitch = $state(22);
  let disp = $state(0.72);
  let slit = $state(50);

  const lb = { idx: 0, pt: 22, dp: 0.72, ax: 0.5, ay: 0.5, draw: null as (() => void) | null };
  $effect(() => { lb.idx = idx; lb.pt = pitch; lb.dp = disp; lb.draw?.(); });

  $effect(() => {
    const canvas = canvasEl, host = canvas?.parentElement;
    if (!canvas || !host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ canvas, dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true }); }
    catch { return; }
    const gl = renderer.gl;

    const vertex = `#version 300 es
in vec2 position;in vec2 uv;out vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `#version 300 es
precision highp float;uniform float uT,uP,uD,uV;uniform vec2 uR,uA;in vec2 vUv;out vec4 fragColor;
vec3 sp(float t){return pow(max(.5+.5*cos(6.28318*(t+vec3(.02,.34,.68))),0.),vec3(1.15));}
float gr(vec2 p,float t){vec2 q=fract(p*vec2(193.7,317.3)+t*.13);q+=dot(q,q+27.1);return fract(q.x*q.y)-.5;}
void main(){
  vec2 asp=vec2(uR.x/max(uR.y,1.),1.),p=(vUv-.5)*asp,ap=(uA-.5)*asp;
  float sd=abs(p.x-ap.x),sm=exp(-sd*3.2),st=uT*uV-sd*2.4;
  vec3 acc=vec3(0.);
  for(int i=0;i<5;i++){float fi=float(i)*.25,sh=(fi-.5)*.14*uD;float fr=.5+.5*cos((p.y-ap.y*.4+sh)*uP+sin(p.x*7.5-st*1.9+fi*1.3)*2.4);acc+=sp(fi*.82+.06)*pow(fr,2.2)*(.34+.82*exp(-abs(p.y-.22*sin(p.x*3.8+st*1.3+sh*5.))*5.4)+.45*sm);}
  fragColor=vec4(clamp(vec3(.045,.04,.044)+acc*.38+vec3(.98,.42,.24)*exp(-sd*95.)*.55+gr(floor(vUv*uR*.5),floor(uT*12.))*.045,0.,1.),1.);
}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uT: { value: 0 }, uP: { value: 22 }, uD: { value: 0.72 }, uV: { value: 1 }, uR: { value: [1, 1] }, uA: { value: [0.5, 0.5] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const frame = (now: number): void => {
      program.uniforms.uT.value = reduced ? 2.75 : (now - t0) * 0.001;
      program.uniforms.uP.value = lb.pt; program.uniforms.uD.value = lb.dp; program.uniforms.uV.value = STOCKS[lb.idx][4]; program.uniforms.uA.value = [lb.ax, lb.ay];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(frame);
    };
    const fit = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uR.value = [w, h]; if (reduced) frame(t0); };
    const move = (ev: PointerEvent): void => {
      const b = host.getBoundingClientRect(); if (!b.width || !b.height) return;
      lb.ax = Math.max(0, Math.min(1, (ev.clientX - b.left) / b.width)); lb.ay = Math.max(0, Math.min(1, 1 - (ev.clientY - b.top) / b.height));
      slit = Math.round(lb.ax * 100);
      if (reduced) frame(t0);
    };

    lb.draw = reduced ? () => frame(t0) : null;
    fit(); const ro = new ResizeObserver(fit); ro.observe(host); window.addEventListener('pointermove', move, { passive: true }); frame(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); window.removeEventListener('pointermove', move); lb.draw = null; gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  });
</script>

<main class="dr">
  <aside class="ix">
    <div><span class="ky">BOLOGNA PHOTOLAB · 35MM</span><h1>Slit-Scan Diffraction</h1><p class="cp">Chromatic grating · Slit <strong>{slit}%</strong>. Sweep to shift aperture.</p></div>
    <div class="slst" role="radiogroup" aria-label="Optical stock">{#each STOCKS as st, i (st[0])}<button type="button" role="radio" aria-checked={idx === i} class={['sb', idx === i && 'on']} onclick={() => { idx = i; pitch = st[2]; disp = st[3]; }}>{st[1]}</button>{/each}</div>
  </aside>
  <section class="gt"><canvas class="gl" bind:this={canvasEl} aria-label="Slit-scan diffraction shader"></canvas></section>
  <aside class="ct">
    <label class="sl"><span>PITCH <strong>{pitch} lp/mm</strong></span><input type="range" min="10" max="42" step="1" bind:value={pitch} /></label>
    <label class="sl"><span>DISPERSION <strong>{disp.toFixed(2)}</strong></span><input type="range" min="0.25" max="1.4" step="0.03" bind:value={disp} /></label>
  </aside>
</main>

<style>
  :global(:root){--bg:oklch(.125 .006 25);--srf:oklch(.165 .008 25);--ink:oklch(.955 .008 72);--mut:oklch(.865 .014 68);--ver:oklch(.67 .22 26);--hi:oklch(.88 .11 50);--ln:oklch(.32 .016 26)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  .dr{min-height:100svh;padding:1rem;box-sizing:border-box;display:grid;grid-template-columns:minmax(15rem,18rem) minmax(0,1fr) minmax(12rem,14.5rem);gap:.85rem}
  .ix,.gt,.ct{border:1px solid var(--ln);border-radius:2px}
  .ix,.ct{background:var(--srf);padding:.95rem;display:flex;flex-direction:column;justify-content:space-between;gap:.9rem}
  .ix{border-top:2px solid var(--ver)}
  .ky,.cp strong,.sl span{font-family:'JetBrains Mono Variable',monospace}
  .ky{display:block;font-size:.66rem;color:var(--hi);margin-bottom:.22rem}
  h1{margin:0 0 .32rem;font:700 clamp(2.25rem,3vw,2.75rem)/1.02 'Space Grotesk Variable',sans-serif}
  .cp{margin:0;font-size:.94rem;color:var(--mut)}
  .cp strong{color:var(--ink);font-variant-numeric:tabular-nums}
  .gt{position:relative;min-height:23rem;overflow:hidden}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  .slst{display:grid;gap:.35rem}
  .sb{padding:.48rem .58rem;border:1px solid var(--ln);border-radius:0px;background:var(--bg);color:var(--ink);text-align:left;cursor:pointer;font-family:inherit;font-size:.86rem;font-weight:600}
  .sb.on{background:var(--ver);border-color:var(--ver);color:oklch(.12 .008 25)}
  .sl{display:grid;gap:.18rem;font-size:.7rem;color:var(--mut)}
  .sl strong{color:var(--ink);font-variant-numeric:tabular-nums}
  .sl input{width:100%;accent-color:var(--ver)}
  button:focus-visible,input:focus-visible{outline:2px solid var(--hi);outline-offset:2px}
  @media(max-width:980px){.dr{grid-template-columns:1fr}.gt{min-height:20rem}}
</style>"""
    return _make_row("v9_ogl2_09_bologna_slitscan_diffraction", "T3", prompt, think, code)


# =============================================================================
# 10. Haarlem Lithographic Press — Procedural Halftone Dithering (T2, Daylight)
# =============================================================================
def build_10_haarlem_halftone_dither() -> dict[str, Any]:
    prompt = (
        "Build a T2 daylight procedural halftone and Bayer dithering press studio for Haarlem Lithographic "
        "Press in Svelte 5.60 + OGL WebGL2 + Native Modern CSS. Use crisp newsprint white, litho jet-ink, "
        "and press-vermilion OKLCH tokens (no blur, <=2px corners), Syne Variable display, Space Grotesk "
        "Variable copy, and JetBrains Mono Variable press specs. Provide screen-angle buttons, LPI dot-pitch "
        "slider, halftone-vs-Bayer screening toggle, a bespoke inline SVG printer registration mark, pointer "
        "loupe magnification, and clean WebGL2 teardown."
    )
    think = (
        "Haarlem Lithographic Press pairs a daylight newsprint sidebar (Syne Variable, inline SVG registration "
        "mark, screen angle and LPI controls) with a full-height WebGL2 halftone and Bayer dithering plate. "
        "`#version 300 es` GLSL screens a flowing tonal wave via rotated AM dots or a 4×4 Bayer matrix under "
        "a pointer vermilion loupe, synced via a plain handle with `WEBGL_lose_context` teardown."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  const ANGLES = [15, 45, 75] as const;

  let canvasEl = $state<HTMLCanvasElement | null>(null);
  let deg = $state<number>(45);
  let lpi = $state(44);
  let bayer = $state(false);
  let ink = $state(48);

  const pr = { deg: 45, lpi: 44, m: 0, lx: 0.5, ly: 0.5, draw: null as (() => void) | null };
  $effect(() => { pr.deg = deg; pr.lpi = lpi; pr.m = bayer ? 1 : 0; pr.draw?.(); });

  $effect(() => {
    const canvas = canvasEl, host = canvas?.parentElement;
    if (!canvas || !host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ canvas, dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true }); }
    catch { return; }
    const gl = renderer.gl;

    const vertex = `#version 300 es
in vec2 position;in vec2 uv;out vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `#version 300 es
precision highp float;uniform float uT,uA,uL,uM;uniform vec2 uR,uP;in vec2 vUv;out vec4 fragColor;
float by4(vec2 px){const float M[16]=float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.);return M[int(mod(px.y,4.))*4+int(mod(px.x,4.))]/16.;}
void main(){
  vec2 asp=vec2(uR.x/max(uR.y,1.),1.),p=(vUv-.5)*asp*1.65,lp=(uP-.5)*asp*1.65;
  float dl=length(p-lp),inL=smoothstep(.28,.26,dl);vec2 sp=mix(p,lp+(p-lp)*.48,inL);
  float tn=clamp(.5+.34*sin(sp.x*3.1+uT*.75)*cos(sp.y*2.4-uT*.5)+.22*sin(length(sp)*5.-uT*1.2),.05,.95);
  float ca=cos(uA),sa=sin(uA),rd=sqrt(1.-tn)*.62,dm=1.-smoothstep(rd-.05,rd+.05,length(fract(mat2(ca,-sa,sa,ca)*sp*(uL*.65))-.5));
  float ik=mix(dm,step(by4(floor((vUv*uR)/mix(4.,8.,inL))),1.-tn),uM);
  vec3 vm=vec3(.82,.22,.14),c=mix(vec3(.95,.94,.91),mix(vec3(.09,.1,.13),vm,smoothstep(.6,.9,.5+.5*sin(sp.x*2.2-sp.y*2.6+uT*.6))*.68),ik);
  fragColor=vec4(clamp(mix(c,vm,exp(-abs(dl-.27)*58.)*.9),0.,1.),1.);
}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uT: { value: 0 }, uA: { value: Math.PI / 4 }, uL: { value: 44 }, uM: { value: 0 }, uR: { value: [1, 1] }, uP: { value: [0.5, 0.5] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafId = 0; const t0 = performance.now();

    const frame = (now: number): void => {
      program.uniforms.uT.value = reduced ? 2.1 : (now - t0) * 0.001;
      program.uniforms.uA.value = (pr.deg * Math.PI) / 180; program.uniforms.uL.value = pr.lpi; program.uniforms.uM.value = pr.m; program.uniforms.uP.value = [pr.lx, pr.ly];
      renderer.render({ scene: mesh });
      if (!reduced) rafId = requestAnimationFrame(frame);
    };
    const fit = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uR.value = [w, h]; if (reduced) frame(t0); };
    const move = (ev: PointerEvent): void => {
      const b = host.getBoundingClientRect(); if (!b.width || !b.height) return;
      pr.lx = Math.max(0, Math.min(1, (ev.clientX - b.left) / b.width)); pr.ly = Math.max(0, Math.min(1, 1 - (ev.clientY - b.top) / b.height));
      ink = Math.round(28 + 52 * (0.5 + 0.5 * Math.sin(pr.lx * 4.2) * Math.cos(pr.ly * 3.1)));
      if (reduced) frame(t0);
    };

    pr.draw = reduced ? () => frame(t0) : null;
    fit(); const ro = new ResizeObserver(fit); ro.observe(host); window.addEventListener('pointermove', move, { passive: true }); frame(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); window.removeEventListener('pointermove', move); pr.draw = null; gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  });
</script>

<main class="pr">
  <aside class="fl">
    <div>
      <div class="rg"><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="7" fill="none" stroke="currentColor" stroke-width="1.5" /><path d="M12 1V23M1 12H23" stroke="currentColor" stroke-width="1.5" /></svg><span class="ky">HAARLEM LITHO PRESS</span></div>
      <h1>Halftone &amp; Bayer Plate</h1>
      <p class="cp">Coverage <strong>{ink}%</strong> · Angle <strong>{deg}°</strong>.</p>
    </div>
    <div class="ct">
      <div class="p2"><button type="button" class={['mb', !bayer && 'on']} onclick={() => (bayer = false)}>AM Halftone</button><button type="button" class={['mb', bayer && 'on']} onclick={() => (bayer = true)}>4×4 Bayer</button></div>
      <div class="p3">{#each ANGLES as a (a)}<button type="button" class={['mb', deg === a && 'on']} onclick={() => (deg = a)}>{a}°</button>{/each}</div>
      <label class="pt"><span>RULING {lpi} LPI</span><input type="range" min="22" max="76" step="2" bind:value={lpi} /></label>
    </div>
  </aside>
  <section class="lp"><canvas class="gl" bind:this={canvasEl} aria-label="Halftone and Bayer dithering canvas"></canvas></section>
</main>

<style>
  :global(:root){--bg:oklch(.972 .006 90);--crd:oklch(1 0 0);--ink:oklch(.14 .01 250);--mut:oklch(.34 .012 250);--acc:oklch(.54 .21 26);--ln:oklch(.76 .008 250)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Space Grotesk Variable',sans-serif}
  .pr{min-height:100svh;padding:1rem;box-sizing:border-box;display:grid;grid-template-columns:minmax(18rem,22rem) minmax(0,1fr);gap:.9rem}
  .fl,.lp{border:1px solid var(--ln);border-radius:2px}
  .fl{background:var(--crd);padding:1rem;display:flex;flex-direction:column;justify-content:space-between;gap:.9rem;border-top:3px solid var(--ink)}
  .rg{display:flex;align-items:center;gap:.44rem;color:var(--acc);margin-bottom:.28rem}
  .ic{width:1.2rem;height:1.2rem}
  .ky,.mb,.pt span,.cp strong{font-family:'JetBrains Mono Variable',monospace}
  .ky{font-size:.68rem}
  h1{margin:0 0 .32rem;font:700 clamp(2.25rem,3.3vw,2.9rem)/1.02 'Syne Variable',sans-serif}
  .cp{margin:0;font-size:.94rem;color:var(--mut)}
  .cp strong{color:var(--ink);font-variant-numeric:tabular-nums}
  .ct{display:grid;gap:.6rem}
  .p2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.35rem}
  .p3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.35rem}
  .mb{padding:.44rem .48rem;border:1px solid var(--ln);border-radius:0px;background:var(--bg);color:var(--ink);font-size:.74rem;font-weight:600;cursor:pointer}
  .mb.on{background:var(--ink);border-color:var(--ink);color:var(--crd)}
  .pt{display:grid;gap:.18rem;font-size:.72rem;color:var(--mut)}
  .pt input{width:100%;accent-color:var(--acc)}
  .lp{position:relative;min-height:23rem;overflow:hidden}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  button:focus-visible,input:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.pr{grid-template-columns:1fr}.lp{min-height:20rem}}
</style>"""
    return _make_row("v9_ogl2_10_haarlem_halftone_dither", "T2", prompt, think, code)


def build_all_rows() -> list[dict[str, Any]]:
    return [
        build_01_arequipa_fbm_topography(),
        build_02_hakata_caustic_rings(),
        build_03_auvergne_voronoi_basalt(),
        build_04_lyon_brushed_silk(),
        build_05_rovaniemi_plasma_aurora(),
        build_06_cremona_chladni_plates(),
        build_07_ghent_liquid_mercury(),
        build_08_valparaiso_sonar_contours(),
        build_09_bologna_slitscan_diffraction(),
        build_10_haarlem_halftone_dither(),
    ]


def _audit_ogl_contract(rid: str, svelte_code: str) -> list[str]:
    errs: list[str] = []
    if "new Renderer({" not in svelte_code or "canvas" not in svelte_code:
        errs.append("missing_renderer_canvas_ctor")
    if "renderer.setSize(" not in svelte_code:
        errs.append("missing_renderer_setSize")
    if "WEBGL_lose_context" not in svelte_code:
        errs.append("missing_webgl_lose_context")
    for bad in ("gl.resize(", "renderer.resize(", ".dispose(", ".destroy("):
        if bad in svelte_code:
            errs.append(f"forbidden_call:{bad}")
    style_m = re.search(r"<style[^>]*>(.*?)</style>", svelte_code, re.S | re.I)
    if not style_m:
        errs.append("missing_style_block")
    else:
        css = style_m.group(1)
        if re.search(r"#[0-9a-fA-F]{3,8}\b", css):
            errs.append("hex_color_in_style")
        for m in re.finditer(r"border-radius\s*:\s*([0-9.]+)(px|rem|%)", css, re.I):
            val = float(m.group(1))
            unit = m.group(2).lower()
            if (unit == "px" and val > 2.0) or (unit == "rem" and val > 0.125) or (unit == "%" and val > 0):
                errs.append(f"radius_exceeds_2px:{val}{unit}")
    return [f"{rid}:{e}" for e in errs]


def _verify_worker(item: tuple[str, dict[str, str], str]) -> dict[str, Any]:
    rid, files, tier = item
    from visual_kinematics_verifier import verify_candidate

    res = verify_candidate(files, aesthetic_world=VERIFIER_WORLD, motion_tier=tier)
    rt = res.get("runtime") or {}
    hygiene = res.get("hygiene") or {}
    static_checks = res.get("static_checks") or {}
    return {
        "id": rid,
        "tier": tier,
        "passed": bool(res.get("passed")),
        "failure_reasons": res.get("failure_reasons") or [],
        "hygiene_violations": hygiene.get("violations") or [],
        "svelte_check_ok": bool(static_checks.get("svelte_check", {}).get("ok")),
        "oxlint_ok": bool(static_checks.get("oxlint", {}).get("ok")),
        "vite_build_ok": bool(static_checks.get("vite_build", {}).get("ok")),
        "static_errors": {
            k: v.get("stderr", "")[-500:]
            for k, v in static_checks.items()
            if not v.get("ok")
        },
        "leaked_rafs": rt.get("leaked_rafs_after_unmount", 0),
        "leaked_webgl": rt.get("leaked_webgl_contexts", 0),
        "webgl_errors": rt.get("webgl_errors") or [],
        "min_canvas_host_coverage": rt.get("min_canvas_host_coverage", 0.0),
        "min_canvas_non_blank": rt.get("min_canvas_non_blank", 0.0),
        "delta_time": rt.get("delta_time", 0.0),
        "delta_pointer": rt.get("delta_pointer", 0.0),
        "reduced_motion_delta": rt.get("reduced_motion_delta", 1.0),
        "apca_body": rt.get("apca_lc_body"),
        "apca_h1": rt.get("apca_lc_h1"),
        "h1_body_ratio": rt.get("h1_body_ratio"),
    }


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    t0 = time.perf_counter()
    rows = build_all_rows()
    print(f"[pack_ogl_webgl2_v2] Built {len(rows)} diverse OGL WebGL2 apps", flush=True)

    # 1. Policy, forbidden-city, and OGL strict contract audit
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
        files = extract_files_from_row(r)
        contract_errs = _audit_ogl_contract(r["id"], files.get("src/App.svelte", ""))
        if contract_errs:
            print("CONTRACT FAIL:", contract_errs, flush=True)
            return 1

    # 2. Benchmark leakage firewall
    fw = LeakageFirewall(BENCHMARK_PATHS)
    leak_rep = fw.check_corpus(rows, check_intra_clones=True)
    print(
        f"[pack_ogl_webgl2_v2] LeakageFirewall: passed={leak_rep['passed']} "
        f"leaks={len(leak_rep['leaks'])} entity_leaks={len(leak_rep['entity_leaks'])} "
        f"intra_clones={len(leak_rep['clones'])}",
        flush=True,
    )
    if not leak_rep["passed"]:
        print("LEAKAGE DETAIL:", json.dumps(leak_rep, indent=2), flush=True)
        return 1

    # 3. 5-shingle Jaccard diversity (<0.50 pairwise across all 10 + 1.0 clone_ratio vs existing packs)
    dedup, dstats = cluster_dedup_rows(rows, threshold=0.50, max_per_cluster=1)
    sigs = [(r["id"], row_code_signature(r)) for r in rows]
    max_pair = (0.0, "", "")
    for i in range(len(sigs)):
        for j in range(i + 1, len(sigs)):
            sim = shingle_jaccard(sigs[i][1], sigs[j][1])
            if sim > max_pair[0]:
                max_pair = (sim, sigs[i][0], sigs[j][0])
    print(
        f"[pack_ogl_webgl2_v2] Standalone dedup (<0.50): {dstats} | "
        f"max_pair={max_pair[0]:.4f} ({max_pair[1]} vs {max_pair[2]})",
        flush=True,
    )
    if len(dedup) != len(rows) or dstats["clone_ratio"] != 1.0 or max_pair[0] >= 0.50:
        print("STANDALONE SHINGLE DIVERSITY FAIL!", flush=True)
        return 1

    existing_rows = (
        _load_jsonl(STAGING_DIR / "compact_ts7_mastery.jsonl")
        + _load_jsonl(STAGING_DIR / "pack_webgl_ts7.jsonl")
        + _load_jsonl(STAGING_DIR / "pack_ogl_strict_ts7.jsonl")
    )
    combined = existing_rows + rows
    comb_dedup, comb_stats = cluster_dedup_rows(combined, threshold=0.70, max_per_cluster=1)
    print(f"[pack_ogl_webgl2_v2] Combined dedup (vs all existing OGL/WebGL packs): {comb_stats}", flush=True)
    if len(comb_dedup) != len(combined) or comb_stats["clone_ratio"] != 1.0:
        print(f"COMBINED CLONE DETECTED: {len(comb_dedup)}/{len(combined)}", flush=True)
        return 1

    # 4. Exact Qwen3.8 supervised token count check (~1,800-2,700 tokens)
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
    min_sup = min(c for _, c in tok_counts)
    max_sup = max(c for _, c in tok_counts)
    print(f"[pack_ogl_webgl2_v2] Qwen3.8 supervised tokens: min={min_sup} max={max_sup}", flush=True)
    for rid, c in tok_counts:
        print(f"  [TOK] {rid}: {c}", flush=True)
    if max_sup > 2700 or min_sup < 1800:
        print(f"TOKEN BUDGET OUT OF RANGE: min={min_sup} max={max_sup} (target 1800-2700)", flush=True)
        return 1

    # 5. Real @sveltejs/mcp svelte-autofixer check (10/10 0-issue clean)
    items = [
        {"id": r["id"], "filename": "App.svelte", "code": extract_files_from_row(r)["src/App.svelte"]}
        for r in rows
    ]
    in_p = Path("/tmp/v9_pack_ogl_v2_af_in.json")
    out_p = Path("/tmp/v9_pack_ogl_v2_af_out.json")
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
        f"[pack_ogl_webgl2_v2] @sveltejs/mcp svelte-autofixer: "
        f"{len(items) - len(bad_af)}/{len(items)} 0-issue clean, "
        f"{len(items) - len(sugg_af)}/{len(items)} 0-suggestion clean",
        flush=True,
    )
    if bad_af:
        for b in bad_af:
            print("  AF ISSUE:", b["id"], b["issues"], flush=True)
        return 1

    # 6. 100% LIVE verify_candidate on all 10 apps (2 Chromium workers)
    jobs = [(r["id"], extract_files_from_row(r), str(r["motion_tier"])) for r in rows]
    print(f"[pack_ogl_webgl2_v2] Running LIVE verify_candidate ({VERIFIER_WORLD}) on {len(jobs)} apps...", flush=True)
    v_res: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        futs = [pool.submit(_verify_worker, j) for j in jobs]
        for fut in as_completed(futs):
            rec = fut.result()
            v_res.append(rec)
            apca_b = rec["apca_body"]
            apca_s = f"{apca_b:.1f}" if isinstance(apca_b, (int, float)) else "None"
            print(
                f"  [{'PASS' if rec['passed'] else 'FAIL'}] {rec['id']} ({rec['tier']}) "
                f"apca_b={apca_s} dt={rec['delta_time']:.4f} rm={rec['reduced_motion_delta']:.4f} "
                f"cov={rec['min_canvas_host_coverage']:.2f} nb={rec['min_canvas_non_blank']:.3f} "
                f"raf={rec['leaked_rafs']} gl={rec['leaked_webgl']} {rec['failure_reasons']}",
                flush=True,
            )
            if not rec["passed"]:
                if rec["hygiene_violations"]:
                    print("    HYGIENE:", rec["hygiene_violations"], flush=True)
                if rec["static_errors"]:
                    print("    STATIC:", rec["static_errors"], flush=True)
                if rec["webgl_errors"]:
                    print("    WEBGL:", rec["webgl_errors"], flush=True)

    failed = [x for x in v_res if not x["passed"]]
    bad_static = [x for x in v_res if not (x["svelte_check_ok"] and x["oxlint_ok"] and x["vite_build_ok"])]
    bad_leak = [x for x in v_res if x["leaked_rafs"] != 0 or x["leaked_webgl"] != 0 or x["hygiene_violations"]]
    bad_cov = [x for x in v_res if float(x["min_canvas_host_coverage"]) < 0.85 or float(x["min_canvas_non_blank"]) < 0.05]
    bad_motion = [x for x in v_res if float(x["delta_time"]) < 0.010 or float(x["reduced_motion_delta"]) > 0.01]

    print(
        f"[pack_ogl_webgl2_v2] Summary: pass={len(v_res) - len(failed)}/{len(v_res)} "
        f"| static_ok={len(v_res) - len(bad_static)}/{len(v_res)} "
        f"| zero_leaks_hygiene={len(v_res) - len(bad_leak)}/{len(v_res)} "
        f"| canvas_ok={len(v_res) - len(bad_cov)}/{len(v_res)} "
        f"| motion_rm_ok={len(v_res) - len(bad_motion)}/{len(v_res)} "
        f"in {time.perf_counter() - t0:.1f}s",
        flush=True,
    )
    if failed or bad_static or bad_leak or bad_cov or bad_motion:
        if bad_cov:
            print("BAD CANVAS:", [(x["id"], x["min_canvas_host_coverage"], x["min_canvas_non_blank"]) for x in bad_cov], flush=True)
        if bad_motion:
            print("BAD MOTION/RM:", [(x["id"], x["delta_time"], x["reduced_motion_delta"]) for x in bad_motion], flush=True)
        return 1

    write_jsonl(OUT_PATH, rows)
    print(f"[pack_ogl_webgl2_v2] CERTIFIED & WROTE {len(rows)} rows -> {OUT_PATH}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
