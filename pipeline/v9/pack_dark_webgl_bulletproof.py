#!/usr/bin/env python3
"""Author & 100% live-verify Forge-Design-27B v9 Dark-Mode Bulletproof WebGL Pack.

Outputs `/Users/billyribeiro/forge-design-27b/data/release_v9/staging/pack_dark_webgl_bulletproof.jsonl`
containing 10 genuinely diverse, compact (1,800-2,700 supervised tokens) single-file
Svelte 5.60.2 + TypeScript 7 (`svelte-check --tsgo`) T3 dark-mode flagship WebGL stages
with guaranteed APCA body contrast >= 75.0 and 100% `{@attach}` + `MediaQuery` teardown:

  Group A — 5x Dark-Mode OGL (`ogl@1.0.11`) WebGL2 Shaders (`{@attach glAttach}`, T3):
    01. Institut für Magnetik · Dresden          — Ferrofluid Rosensweig Spires
    02. Stanley Marine Geochemistry · Falklands  — Abyssal Hydrothermal Plume Atlas
    03. Laboratoire Aérothermique · Bordeaux     — Supersonic Schlieren Shock Field
    04. Teine Cryophysics Station · Sapporo      — Dendritic Hoarfrost Sublimation
    05. Estación Radiofísica · Cádiz             — Ionospheric Scintillation Radar

  Group B — 5x Dark-Mode Three.js (`0.187.0`) + Custom GLSL Stages (`{@attach stageAttach}`, T3):
    06. Oberpfaffenhofen Photonics · Bavaria     — Optical Echelle Diffraction Stage
    07. Plasmaphysik Institut · Karlsruhe        — Stellarator Flux-Surface Torus
    08. Observatoire Spatial · Toulouse          — Synthetic Aperture Interferometer
    09. Ångström Acoustics · Uppsala             — Piezoelectric Quartz Eigenmode
    10. Southern Ocean Acoustics · Hobart        — Deep SOFAR Acoustic Waveguide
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
OUT_PATH = STAGING_DIR / "pack_dark_webgl_bulletproof.jsonl"
OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
NODE24 = "/Users/billyribeiro/.local/share/mise/installs/node/24.22.0/bin/node"
SVELTE_COMPILER_JS = REPO_ROOT / "sandbox_v2" / "node_modules" / "svelte" / "src" / "compiler" / "index.js"
PROC_DIR = Path(
    "/Users/billyribeiro/.cache/huggingface/hub/models--Qwen--Qwen3.8-27B/"
    "snapshots/37561816e66b5b9153b1b64c10968c18c1e6f4a0"
)
BENCHMARK_PATHS = [
    REPO_ROOT / "evals" / "canary_10.jsonl",
    REPO_ROOT / "evals" / "arena_briefs_20.jsonl",
    REPO_ROOT / "evals" / "arena_enterprise_20.jsonl",
]
EXISTING_PACK_PATHS = [
    STAGING_DIR / "compact_ts7_mastery.jsonl",
    STAGING_DIR / "pack_webgl_ts7.jsonl",
    STAGING_DIR / "pack_gsap_ts7.jsonl",
    STAGING_DIR / "pack_lwc_ts7.jsonl",
    STAGING_DIR / "pack_raf_editorial_ts7.jsonl",
    STAGING_DIR / "pack_ogl_strict_ts7.jsonl",
    STAGING_DIR / "pack_gsap_editorial_v2.jsonl",
    STAGING_DIR / "pack_ogl_webgl2_v2.jsonl",
    STAGING_DIR / "pack_three_stage_v2.jsonl",
    STAGING_DIR / "pack_lwc_raf_v2.jsonl",
    STAGING_DIR / "pack_attach_motion_ts7.jsonl",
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
    "geneva",
    "berlin",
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
    prompt: str,
    think: str,
    svelte_code: str,
) -> dict[str, Any]:
    return {
        "id": rid,
        "source": "v9_compact_ts7_mastery",
        "eval_bucket": "motion_webgl",
        "interaction_mode": "single_shot",
        "motion_tier": "T3",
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
# 01. Institut für Magnetik · Dresden — Ferrofluid Rosensweig Spires (OGL T3)
# =============================================================================
def build_01_dresden_ferrofluid_spires() -> dict[str, Any]:
    prompt = (
        "Build a dark-mode interactive ferrofluid Rosensweig instability stage for Institut für Magnetik "
        "in Dresden using Svelte 5.60 + Native Modern CSS + OGL WebGL2. Render colloidal magnetite spires "
        "reacting to coil flux presets, carrier viscosity, and pointer dipole position via `{@attach glAttach}` "
        "with `Attachment<HTMLCanvasElement>` and `MediaQuery('(prefers-reduced-motion: reduce)')`. Sync UI "
        "presets through a mutable uniform bridge + `$effect` so preset switches never rebuild WebGL. Use "
        "iron-black OKLCH HUD cards (`oklch(0.14 ... / 0.92)`), bright warm-ivory body copy (APCA Lc >= 75), "
        "tungsten copper highlights, <=2px corners, Syne display, Rethink Sans copy, and JetBrains Mono metrics."
    )
    think = (
        "Dresden ferrofluid stage: dark iron HUD (`oklch(.135 .015 262 / .94)`) + `oklch(.92 .01 80)` copy (APCA > 85). "
        "Mount OGL via `{@attach glAttach}` + `MediaQuery`, sync presets/viscosity via ref + `$effect`, `renderer.setSize`, `WEBGL_lose_context`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const REG = [['sub', 'Subcritical', 14.2, 4, [0.68, 0.52, 0.36]], ['hex', 'Hexagonal', 26.8, 6, [0.92, 0.61, 0.32]], ['sup', 'Superlattice', 39.5, 9, [0.98, 0.48, 0.26]]] as const;
  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(1), visc = $state(1.15), dip = $state.raw({ mt: 26.8, mm: 4.1, k: 312 });
  const cur = $derived(REG[idx]);

  const br = { ord: 6, v: 1.15, tn: [0.92, 0.61, 0.32] as readonly [number, number, number], px: 0.52, py: 0.48, draw: null as (() => void) | null };
  $effect(() => { const r = REG[idx]; br.ord = r[3]; br.v = visc; br.tn = r[4]; br.draw?.(); });

  const glAttach: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement; if (!host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ canvas, dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true }); } catch { return; }
    const gl = renderer.gl, isRed = reduced.current;
    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uT,uO,uV;uniform vec2 uR,uD;uniform vec3 uC;varying vec2 vUv;
float sp(vec2 p,float o,float t){float a=atan(p.y,p.x),r=length(p);return clamp(.5+.28*cos(r*11.-t*2.2)+.22*cos(a*o+sin(r*4.-t*1.4))+.18*sin(p.x*7.+t)*sin(p.y*7.-t),0.,1.);}
void main(){vec2 asp=vec2(uR.x/max(uR.y,1.),1.),q=(vUv-.5)*asp*2.4,dp=(uD-.5)*asp*2.4;float d=length(q-dp),tv=uT/max(uV*.7,.35);
vec2 pl=q+normalize(q-dp+1e-4)*exp(-d*1.7)*.32/max(uV,.4);float h=sp(pl,uO,tv),hx=sp(pl+vec2(.02,0.),uO,tv),hy=sp(pl+vec2(0.,.02),uO,tv);
vec3 n=normalize(vec3((h-hx)*14.,(h-hy)*14.,1.));float glt=pow(max(dot(n,vec3(.42,.58,.7)),0.),10.),rm=pow(1.-max(n.z,0.),2.1);
gl_FragColor=vec4(mix(vec3(.03,.035,.055),vec3(.11,.15,.22),h)+uC*(rm*.7+smoothstep(.84,.98,abs(sin(d*12.-uT*2.1)))*exp(-d*.9)*.45)+vec3(.96,.91,.84)*glt*.6,1.);}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uT: { value: 0 }, uO: { value: 6 }, uV: { value: 1.15 }, uR: { value: [1, 1] }, uD: { value: [0.52, 0.48] }, uC: { value: [0.92, 0.61, 0.32] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    let rafId = 0; const t0 = performance.now();
    const render = (now: number) => {
      const u = program.uniforms;
      u.uT.value = isRed ? 2.6 : (now - t0) * 0.001; u.uO.value = br.ord; u.uV.value = br.v; u.uD.value = [br.px, br.py]; u.uC.value = [...br.tn];
      renderer.render({ scene: mesh }); if (!isRed) rafId = requestAnimationFrame(render);
    };
    const sync = () => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uR.value = [w, h]; if (isRed) render(t0); };
    br.draw = isRed ? () => render(t0) : null;
    sync(); const ro = new ResizeObserver(sync); ro.observe(host); render(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); br.draw = null; gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  };
</script>

{#snippet chip(k: string, v: string)}<div class="ch"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<main class="sh" onpointermove={(e) => { br.px = Math.max(0.05, Math.min(0.95, e.clientX / (innerWidth || 1))); br.py = Math.max(0.05, Math.min(0.95, 1 - e.clientY / (innerHeight || 1))); dip = { mt: +(cur[2] * (0.9 + br.px * 0.22)).toFixed(1), mm: dip.mm, k: Math.round(295 + br.py * 28) }; br.draw?.(); }}>
  <div class="bg"><canvas class="gl" {@attach glAttach} aria-label="Ferrofluid Rosensweig spires"></canvas></div>
  <header class="hd tl"><span class="ky">INSTITUT FÜR MAGNETIK · DRESDEN</span><h1>Ferrofluid Rosensweig Spires</h1><p>Normal-field magnetite colloid instability measured across coupled Helmholtz coils.</p></header>
  <section class="hd dk" aria-label="Coil flux controls">
    <div class="rw" role="group" aria-label="Flux regime">{#each REG as r, i (r[0])}<button type="button" class={['rb', idx === i && 'on']} aria-pressed={idx === i} onclick={() => { idx = i; dip = { mt: r[2], mm: +(5.8 - r[3] * 0.28).toFixed(1), k: Math.round(294 + r[2] * 0.72) }; }}>{r[1]}</button>{/each}</div>
    <label class="sl">VISCOSITY {visc.toFixed(2)} Pa·s<input type="range" min="0.55" max="2.1" step="0.05" bind:value={visc} /></label>
    <div class="cs">{@render chip('FLUX', `${dip.mt} mT`)}{@render chip('PITCH', `${dip.mm} mm`)}{@render chip('COIL', `${dip.k} K`)}</div>
  </section>
</main>

<style>
  :global(:root){--bg:oklch(.11 .014 265);--hud:oklch(.135 .015 262 / .94);--ink:oklch(.97 .008 82);--copy:oklch(.92 .01 80);--acc:oklch(.77 .14 58);--ln:oklch(.31 .02 258)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .sh{position:relative;min-height:100svh;padding:1rem;box-sizing:border-box;display:flex;flex-direction:column;justify-content:space-between;gap:.9rem;overflow:hidden}
  .bg,.gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  .hd{position:relative;z-index:2;background:var(--hud);border:1px solid var(--ln);border-radius:2px;padding:.88rem .98rem}
  .tl{width:min(27rem,100%);border-left:3px solid var(--acc);box-sizing:border-box}
  .ky,.sl,.ch{font-family:'JetBrains Mono Variable',monospace}
  .ky{display:block;font-size:.7rem;color:var(--acc);margin-bottom:.2rem}
  h1{margin:0 0 .24rem;font:700 clamp(2.25rem,3.6vw,3rem)/1.02 'Syne Variable',sans-serif}
  .tl p{margin:0;font-size:.95rem;color:var(--copy)}
  .dk,.sl,.ch{display:grid;gap:.4rem}
  .dk{align-self:flex-end;width:min(25rem,100%);box-sizing:border-box}
  .rw,.cs{display:grid;grid-template-columns:repeat(3,1fr);gap:.32rem}
  .rb{padding:.42rem;border:1px solid var(--ln);border-radius:1px;background:var(--bg);color:var(--ink);font:600 .76rem/1.1 inherit;cursor:pointer}
  .rb.on{background:var(--acc);border-color:var(--acc);color:oklch(.12 .014 265)}
  .sl{gap:.2rem;font-size:.7rem;color:var(--copy)}
  input{width:100%;accent-color:var(--acc)}
  .cs{padding-top:.42rem;border-top:1px solid var(--ln)}
  .ch{gap:.08rem;font-size:.66rem;color:var(--acc)}
  .ch strong{font-size:.84rem;color:var(--ink);font-variant-numeric:tabular-nums}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:720px){.dk{align-self:stretch}.rw{grid-template-columns:1fr}}
</style>"""
    return _make_row("v9_dwg_01_dresden_ferrofluid_spires", prompt, think, code)


# =============================================================================
# 02. Stanley Marine Geochemistry · Falklands — Abyssal Plume Atlas (OGL T3)
# =============================================================================
def build_02_falkland_abyssal_plume() -> dict[str, Any]:
    prompt = (
        "Create an interactive deep-sea hydrothermal plume atlas for Stanley Marine Geochemistry in the "
        "Falkland Trench using Svelte 5.60 + Native Modern CSS + OGL WebGL2. Mount the WebGL2 shader with "
        "`{@attach glAttach}` (`Attachment<HTMLCanvasElement>`), respect `MediaQuery('(prefers-reduced-motion: reduce)')`, "
        "and keep chimney preset switching decoupled via a plain uniform bridge + `$effect`. Structure it with "
        "an asymmetric dark benthic sidebar (`oklch(0.135 ...)`), high-contrast body text (`oklch(0.92 ...)` "
        "for APCA >= 75), sulfur-amber accents, Fraunces Variable display, Plus Jakarta Sans copy, and JetBrains Mono telemetry."
    )
    think = (
        "Falkland plume atlas: dark benthic rail (`oklch(.135 .02 226)`) + `oklch(.92 .01 195)` copy (APCA > 85). "
        "OGL `{@attach glAttach}` + `MediaQuery`, ref + `$effect`, `WEBGL_lose_context`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const VENTS = [['a04', 'Chimney A-04', 348, 2840, 1.15, [0.95, 0.56, 0.22]], ['flg', 'Diffuse Flange', 192, 2915, 0.78, [0.34, 0.79, 0.74]], ['blk', 'Sulfide Spire', 394, 3120, 1.52, [0.98, 0.42, 0.24]]] as const;
  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(0), buoy = $state(1.2), ctd = $state.raw({ ph: 3.14, h2s: 6.8 });
  const cur = $derived(VENTS[idx]);

  const rf = { bs: 1.15, by: 1.2, glw: [0.95, 0.56, 0.22] as readonly [number, number, number], mx: 0.5, my: 0.35, paint: null as (() => void) | null };
  $effect(() => { const v = VENTS[idx]; rf.bs = v[4]; rf.by = buoy; rf.glw = v[5]; rf.paint?.(); });

  const glAttach: Attachment<HTMLCanvasElement> = (canvas) => {
    const box = canvas.parentElement; if (!box) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ canvas, dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true }); } catch { return; }
    const gl = renderer.gl, frozen = reduced.current;
    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uT,uB,uY;uniform vec2 uR,uP;uniform vec3 uG;varying vec2 vUv;
float ed(vec2 p,float t){return sin(p.x*2.1+cos(p.y*1.9-t*1.4))*.5+cos(p.x*4.2-p.y*3.+t*1.8)*.3;}
void main(){vec2 asp=vec2(uR.x/max(uR.y,1.),1.),p=(vUv-vec2(.5,.14))*asp*2.2;float rs=uT*.92*uY;vec2 ad=vec2(p.x,p.y-rs*.55);
float w1=ed(ad*1.3,rs),w2=ed((ad+vec2(w1*.4,-w1*.35))*2.2,rs*1.15),sp=.24+vUv.y*.7;
float dn=clamp((exp(-pow((p.x+.26+w1*.28)/sp,2.))+exp(-pow((p.x-.3+w2*.24)/(sp*.85),2.))*.85)*(.65+.45*(w2*.5+.5))*uB,0.,1.35);
gl_FragColor=vec4(mix(vec3(.025,.055,.085),vec3(.06,.18,.25),clamp(dn*.75+vUv.y*.25,0.,1.))+uG*pow(clamp(dn,0.,1.),1.7)*(1.15-vUv.y*.45)+vec3(.45,.88,.86)*(smoothstep(.86,.98,abs(sin(vUv.y*24.+w1*1.4)))*.2+exp(-length((vUv-uP)*asp)*4.5)*.3),1.);}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uT: { value: 0 }, uB: { value: 1.15 }, uY: { value: 1.2 }, uR: { value: [1, 1] }, uP: { value: [0.5, 0.35] }, uG: { value: [0.95, 0.56, 0.22] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    let rafId = 0; const t0 = performance.now();
    const tick = (now: number) => {
      const u = program.uniforms;
      u.uT.value = frozen ? 3.2 : (now - t0) * 0.001; u.uB.value = rf.bs; u.uY.value = rf.by; u.uP.value = [rf.mx, rf.my]; u.uG.value = [...rf.glw];
      renderer.render({ scene: mesh }); if (!frozen) rafId = requestAnimationFrame(tick);
    };
    const fit = () => { const w = box.clientWidth || 1, h = box.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uR.value = [w, h]; if (frozen) tick(t0); };
    rf.paint = frozen ? () => tick(t0) : null;
    fit(); const ro = new ResizeObserver(fit); ro.observe(box); tick(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); rf.paint = null; gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  };
</script>

{#snippet row(k: string, v: string)}<div class="sr"><dt>{k}</dt><dd>{v}</dd></div>{/snippet}

<div class="at">
  <aside class="rl">
    <header><span class="tg">STANLEY GEOCHEMISTRY · FALKLANDS</span><h1>Hydrothermal Plume Atlas</h1><p>Convective sulfide jets and thermocline buoyancy fronts along abyssal vents.</p></header>
    <div class="vl" role="group" aria-label="Vent station">{#each VENTS as v, i (v[0])}<button type="button" class={['vb', idx === i && 'on']} aria-pressed={idx === i} onclick={() => { idx = i; ctd = { ph: +(4.4 - v[2] * 0.0036).toFixed(2), h2s: +(v[4] * 5.9).toFixed(1) }; }}><span>{v[1]}</span><small>{v[2]}°C</small></button>{/each}</div>
    <label class="sl">BUOYANCY {buoy.toFixed(2)}×<input type="range" min="0.5" max="2.0" step="0.05" bind:value={buoy} /></label>
    <dl class="dl" aria-label="CTD telemetry">{@render row('DEPTH', `${cur[3]} m`)}{@render row('FLUID pH', `${ctd.ph}`)}{@render row('H2S FLUX', `${ctd.h2s} mmol`)}</dl>
  </aside>
  <main class="vp" onpointermove={(e) => { rf.mx = e.clientX / (innerWidth || 1); rf.my = 1 - e.clientY / (innerHeight || 1); rf.paint?.(); }}><canvas class="gl" {@attach glAttach} aria-label="Hydrothermal plume"></canvas></main>
</div>

<style>
  :global(:root){--bg:oklch(.105 .018 228);--rl:oklch(.135 .02 226);--ink:oklch(.97 .008 190);--copy:oklch(.92 .01 195);--acc:oklch(.8 .15 76);--ln:oklch(.3 .028 222)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  .at{min-height:100svh;display:grid;grid-template-columns:19rem 1fr}
  .rl{background:var(--rl);border-right:1px solid var(--ln);padding:1rem;box-sizing:border-box;display:flex;flex-direction:column;gap:.75rem}
  .tg,.vb small,.sl,.dl{font-family:'JetBrains Mono Variable',monospace}
  .tg{display:block;font-size:.69rem;color:var(--acc);margin-bottom:.16rem}
  h1{margin:0 0 .24rem;font:600 clamp(2.25rem,3.2vw,2.85rem)/1.02 'Fraunces Variable',serif}
  .rl p{margin:0;font-size:.94rem;color:var(--copy)}
  .vl,.sl,.dl{display:grid;gap:.28rem}
  .vb{display:flex;justify-content:space-between;padding:.46rem .56rem;border:1px solid var(--ln);border-radius:2px;background:var(--bg);color:var(--ink);font:600 .83rem/1.15 inherit;cursor:pointer}
  .vb.on{background:var(--acc);border-color:var(--acc);color:oklch(.12 .02 226)}
  .sl{font-size:.7rem;color:var(--copy)}
  input{width:100%;accent-color:var(--acc)}
  .dl{margin:auto 0 0;padding-top:.55rem;border-top:1px solid var(--ln)}
  .sr{display:flex;justify-content:space-between;font-size:.72rem;color:var(--copy)}
  .sr dd{margin:0;color:var(--ink);font-weight:600;font-variant-numeric:tabular-nums}
  .vp{position:relative;min-height:26rem;overflow:hidden}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.at{grid-template-columns:1fr}.rl{border-right:0;border-bottom:1px solid var(--ln)}.vp{min-height:22rem}}
</style>"""
    return _make_row("v9_dwg_02_falkland_abyssal_plume", prompt, think, code)


# =============================================================================
# 03. Laboratoire Aérothermique · Bordeaux — Schlieren Shock Field (OGL T3)
# =============================================================================
def build_03_bordeaux_schlieren_shock() -> dict[str, Any]:
    prompt = (
        "Design a supersonic Schlieren density-gradient tunnel monitor for Laboratoire Aérothermique in "
        "Bordeaux with Svelte 5.60 + Native Modern CSS + OGL WebGL2. Attach the WebGL2 shader via "
        "`{@attach glAttach}` (`Attachment<HTMLCanvasElement>`) with `MediaQuery('(prefers-reduced-motion: reduce)')` "
        "and a plain ref + `$effect` uniform bridge for Mach presets and knife-edge angle. Frame the optical "
        "viewport between a darkroom instrument header (with bespoke inline SVG knife-edge reticle) and a "
        "4-column telemetry footer. Enforce dark OKLCH surfaces, bright warm-ivory copy (APCA >= 75), "
        "vermilion accents, <=2px corners, Archivo display, Rethink Sans body, and JetBrains Mono metrics."
    )
    think = (
        "Bordeaux Schlieren tunnel: 3-row darkroom bench (`oklch(.142 .012 248)` + `oklch(.92 .01 85)` copy -> APCA > 85) "
        "with inline SVG reticle, OGL `{@attach glAttach}` + `MediaQuery`, ref + `$effect` Mach sync, `WEBGL_lose_context`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const MACH = [['m14', 1.4, 184, 45.6], ['m22', 2.2, 312, 27.0], ['m31', 3.1, 468, 18.8]] as const;
  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(1), knife = $state(32), flow = $state.raw({ m: 2.2, gr: 1.48, p0: 312 });
  const cur = $derived(MACH[idx]);

  const rf = { m: 2.2, kr: (32 * Math.PI) / 180, px: 0.44, py: 0.5, once: null as (() => void) | null };
  $effect(() => { rf.m = MACH[idx][1]; rf.kr = (knife * Math.PI) / 180; rf.once?.(); });

  const glAttach: Attachment<HTMLCanvasElement> = (canvas) => {
    const bay = canvas.parentElement; if (!bay) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ canvas, dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true }); } catch { return; }
    const gl = renderer.gl, isRed = reduced.current;
    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uT,uM,uK;uniform vec2 uR,uP;varying vec2 vUv;
float rho(vec2 p,float m,float t){float sl=1./max(sqrt(max(m*m-1.,.2)),.35),xs=p.x+.75;
return exp(-abs(abs(p.y)-max(xs,0.)*sl*.62)*16.)*step(0.,xs)*1.15+exp(-abs(p.y)*4.2)*(.55+.45*sin(xs*(6.5+m*2.2)-t*4.4)*cos(p.y*8.5/max(sl,.4)))*step(0.,xs)*.72+sin(p.x*14.-t*5.2+cos(p.y*11.))*.14;}
void main(){vec2 asp=vec2(uR.x/max(uR.y,1.),1.),p=(vUv-.5)*asp*2.,kd=vec2(cos(uK),sin(uK))*.014;
float gr=(rho(p+kd,uM,uT)-rho(p,uM,uT))*18.,sc=clamp(.46+gr*.95,0.,1.),rt=exp(-abs(length(p-(uP-.5)*asp*2.)-.14)*34.);
gl_FragColor=vec4(mix(vec3(.04,.045,.06),vec3(.76,.79,.83),pow(sc,1.25))+vec3(.95,.36,.22)*(smoothstep(.72,.98,abs(gr))*.68+rt*.78),1.);}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uT: { value: 0 }, uM: { value: 2.2 }, uK: { value: rf.kr }, uR: { value: [1, 1] }, uP: { value: [0.44, 0.5] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    let rafId = 0; const t0 = performance.now();
    const draw = (now: number) => {
      const u = program.uniforms;
      u.uT.value = isRed ? 2.1 : (now - t0) * 0.001; u.uM.value = rf.m; u.uK.value = rf.kr; u.uP.value = [rf.px, rf.py];
      renderer.render({ scene: mesh }); if (!isRed) rafId = requestAnimationFrame(draw);
    };
    const sync = () => { const w = bay.clientWidth || 1, h = bay.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uR.value = [w, h]; if (isRed) draw(t0); };
    rf.once = isRed ? () => draw(t0) : null;
    sync(); const ro = new ResizeObserver(sync); ro.observe(bay); draw(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); rf.once = null; gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  };
</script>

{#snippet cell(k: string, v: string)}<div class="cl"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<div class="bn">
  <header class="tp">
    <div class="tc">
      <div class="kl"><svg width="14" height="14" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.5" fill="none" stroke="currentColor" stroke-width="1.3" /><path d="M8 1.5v13M8 8h6.5" stroke="currentColor" stroke-width="1.3" /></svg><span>LABORATOIRE AÉROTHERMIQUE · BORDEAUX</span></div>
      <h1>Supersonic Schlieren Tunnel</h1>
      <p>Knife-edge optical density gradients resolving oblique shocks and Mach diamonds.</p>
    </div>
    <div class="cc">
      <div class="mt" role="group" aria-label="Mach regime">{#each MACH as it, i (it[0])}<button type="button" class={['mb', idx === i && 'on']} aria-pressed={idx === i} onclick={() => { idx = i; flow = { m: it[1], gr: +(0.72 + it[1] * 0.35).toFixed(2), p0: it[2] }; }}>Mach {it[1].toFixed(1)}</button>{/each}</div>
      <label class="kc">KNIFE CUTOFF {knife}°<input type="range" min="0" max="90" step="2" bind:value={knife} /></label>
    </div>
  </header>
  <main class="by" onpointermove={(e) => { rf.px = Math.max(0.05, Math.min(0.95, e.clientX / (innerWidth || 1))); rf.py = Math.max(0.05, Math.min(0.95, 1 - e.clientY / (innerHeight || 1))); rf.once?.(); }}><canvas class="gl" {@attach glAttach} aria-label="Supersonic Schlieren density gradient"></canvas></main>
  <footer class="ft" aria-label="Stagnation telemetry">{@render cell('MACH', `M ${flow.m.toFixed(1)}`)}{@render cell('CONE', `${cur[3]}°`)}{@render cell('P0', `${flow.p0} kPa`)}{@render cell('∂ρ/∂x', `${flow.gr} kg/m⁴`)}</footer>
</div>

<style>
  :global(:root){--bg:oklch(.115 .01 250);--pn:oklch(.142 .012 248);--ink:oklch(.97 .008 85);--copy:oklch(.92 .01 85);--acc:oklch(.69 .19 32);--ln:oklch(.31 .018 248)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .bn{min-height:100svh;max-width:86rem;margin:0 auto;padding:.85rem;box-sizing:border-box;display:grid;grid-template-rows:auto minmax(24rem,1fr) auto;gap:.65rem}
  .tp,.by,.ft{border:1px solid var(--ln);border-radius:2px}
  .tp,.ft{background:var(--pn)}
  .tp{border-top:2px solid var(--acc);padding:.86rem .98rem;display:grid;grid-template-columns:1.35fr 1fr;gap:.8rem;align-items:end}
  .kl,.kc,.cl{font-family:'JetBrains Mono Variable',monospace}
  .kl{display:inline-flex;align-items:center;gap:.36rem;font-size:.69rem;color:var(--acc);margin-bottom:.18rem}
  h1{margin:0 0 .2rem;font:700 clamp(2.25rem,3.6vw,3rem)/1.02 'Archivo Variable',sans-serif}
  .tc p{margin:0;font-size:.95rem;color:var(--copy)}
  .cc,.kc,.cl{display:grid;gap:.26rem}
  .mt{display:grid;grid-template-columns:repeat(3,1fr);gap:.28rem}
  .mb{padding:.4rem;border:1px solid var(--ln);border-radius:1px;background:var(--bg);color:var(--ink);font:600 .78rem/1.1 inherit;cursor:pointer}
  .mb.on{background:var(--acc);border-color:var(--acc);color:oklch(.11 .01 250)}
  .kc,.cl{font-size:.7rem;color:var(--copy)}
  input{width:100%;accent-color:var(--acc)}
  .by{position:relative;min-height:24rem;overflow:hidden}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  .ft{display:grid;grid-template-columns:repeat(4,1fr);gap:.48rem;padding:.56rem .98rem}
  .cl{gap:.08rem}
  .cl strong{font-size:.84rem;color:var(--ink);font-variant-numeric:tabular-nums}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:820px){.tp,.mt{grid-template-columns:1fr}.ft{grid-template-columns:1fr 1fr}}
</style>"""
    return _make_row("v9_dwg_03_bordeaux_schlieren_shock", prompt, think, code)


# =============================================================================
# 04. Teine Cryophysics Station · Sapporo — Hoarfrost Dendrites (OGL T3)
# =============================================================================
def build_04_sapporo_hoarfrost_dendrites() -> dict[str, Any]:
    prompt = (
        "Build a darkfield cryo-microscopy study of hexagonal hoarfrost dendrite sublimation for Teine "
        "Cryophysics Station in Sapporo using Svelte 5.60 + Native Modern CSS + OGL WebGL2. Mount the "
        "WebGL2 canvas via `{@attach glAttach}` (`Attachment<HTMLCanvasElement>`) with `MediaQuery` "
        "reduced-motion freeze and a plain mutable ref + `$effect` for crystal habit presets and "
        "supersaturation stepper controls. Place a right-hand dark HUD column (`oklch(0.14 ... / 0.94)`) "
        "with bright body copy (`oklch(0.92 ...)` for APCA >= 75), glacial cyan accents, <=2px corners, "
        "Instrument Serif display, Plus Jakarta Sans body, and JetBrains Mono metrics."
    )
    think = (
        "Sapporo frost stage: OGL `{@attach glAttach}` + `MediaQuery`, right dark HUD (`oklch(.138 .02 240 / .95)`, "
        "copy `oklch(.925 .008 215)` -> APCA > 85), habit presets + stepper via ref + `$effect`, `WEBGL_lose_context`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const HAB = [['pl', 'Stellar Plate', -14.2, 6, 1.05], ['fn', 'Fern Dendrite', -16.8, 12, 1.55], ['cl', 'Hollow Column', -8.4, 3, 0.72]] as const;
  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(1), sat = $state(18), ch = $state.raw({ pa: 168, um: 2.4 });
  const cur = $derived(HAB[idx]);

  const cr = { br: 12, sh: 1.55, sv: 0.18, mx: 0.36, my: 0.52, snap: null as (() => void) | null };
  $effect(() => { const h = HAB[idx]; cr.br = h[3]; cr.sh = h[4]; cr.sv = sat / 100; cr.snap?.(); });

  function step(d: number): void { sat = Math.max(6, Math.min(34, sat + d)); ch = { pa: Math.round(118 + sat * 2.8), um: +(0.9 + sat * 0.085).toFixed(1) }; }

  const glAttach: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement; if (!host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ canvas, dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true }); } catch { return; }
    const gl = renderer.gl, freeze = reduced.current;
    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uT,uB,uS,uV;uniform vec2 uR,uH;varying vec2 vUv;
void main(){vec2 asp=vec2(uR.x/max(uR.y,1.),1.),c=(vUv-vec2(.44,.5))*asp*2.3;float r=length(c),ag=atan(c.y,c.x),sc=abs(mod(ag+3.14,1.047)-.524);
vec2 hp=vec2(cos(sc),sin(sc))*r;float sp=exp(-abs(hp.y)*(20.+uS*8.))*smoothstep(1.35,.05,r),rb=exp(-abs(sin(hp.x*uB-uT*1.4)*.14-abs(hp.y))*20.)*smoothstep(1.2,.15,r);
float fr=smoothstep(.68,.99,abs(sin(r*9.-uT*1.65+cos(ag*6.)*.7)))*(.45+uV*2.2),ml=exp(-length(c-(uH-vec2(.44,.5))*asp*2.3)*3.);
gl_FragColor=vec4(mix(vec3(.025,.04,.075),vec3(.08,.15,.24),smoothstep(1.4,0.,r))+vec3(.56,.87,.96)*(sp*.95+rb*.72+fr*.34)+vec3(.95,.98,1.)*pow(clamp(sp+rb*.6,0.,1.),2.4)*.6+vec3(.92,.62,.42)*ml*.28,1.);}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uT: { value: 0 }, uB: { value: 12 }, uS: { value: 1.55 }, uV: { value: 0.18 }, uR: { value: [1, 1] }, uH: { value: [0.36, 0.52] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    let rafId = 0; const t0 = performance.now();
    const frame = (now: number) => {
      const u = program.uniforms;
      u.uT.value = freeze ? 2.8 : (now - t0) * 0.001; u.uB.value = cr.br; u.uS.value = cr.sh; u.uV.value = cr.sv; u.uH.value = [cr.mx, cr.my];
      renderer.render({ scene: mesh }); if (!freeze) rafId = requestAnimationFrame(frame);
    };
    const fit = () => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uR.value = [w, h]; if (freeze) frame(t0); };
    cr.snap = freeze ? () => frame(t0) : null;
    fit(); const ro = new ResizeObserver(fit); ro.observe(host); frame(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); cr.snap = null; gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  };
</script>

{#snippet stat(k: string, v: string)}<div class="st"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<svelte:window onpointermove={(e) => { cr.mx = e.clientX / (innerWidth || 1); cr.my = 1 - e.clientY / (innerHeight || 1); cr.snap?.(); }} />

<div class="cr">
  <main class="vp"><canvas class="gl" {@attach glAttach} aria-label="Hoarfrost dendrite growth"></canvas></main>
  <aside class="hd">
    <header><span class="ey">TEINE CRYOPHYSICS · SAPPORO</span><h1>Hoarfrost Dendrite Field</h1><p>Six-fold vapor sublimation lattice inside a supersaturated cold chamber.</p></header>
    <div class="hs" role="group" aria-label="Habit">{#each HAB as h, i (h[0])}<button type="button" class={['hb', idx === i && 'on']} aria-pressed={idx === i} onclick={() => { idx = i; step(0); }}><span>{h[1]}</span><small>{h[2]}°C</small></button>{/each}</div>
    <div class="bx"><span class="sl">SUPERSATURATION</span><div class="sr"><button type="button" class="sbtn" onclick={() => step(-2)} aria-label="Decrease">−</button><strong class="sv">+{sat}%</strong><button type="button" class="sbtn" onclick={() => step(2)} aria-label="Increase">+</button></div></div>
    <section class="sg" aria-label="Psychrometry">{@render stat('VAPOR', `${ch.pa}Pa`)}{@render stat('RATE', `${ch.um}µm/s`)}{@render stat('TEMP', `${cur[2]}°C`)}{@render stat('GROUP', 'D6h')}</section>
  </aside>
</div>

<style>
  :global(:root){--bg:oklch(.11 .018 242);--hud:oklch(.138 .02 240 / .95);--ink:oklch(.97 .006 215);--copy:oklch(.925 .008 215);--acc:oklch(.81 .11 206);--ln:oklch(.31 .026 236)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  .cr{min-height:100svh;display:grid;grid-template-columns:1fr 19rem}
  .vp{position:relative;min-height:26rem;overflow:hidden}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  .hd{background:var(--hud);border-left:1px solid var(--ln);padding:1rem;box-sizing:border-box;display:flex;flex-direction:column;gap:.75rem}
  .ey,.hb small,.sl,.sv,.st{font-family:'JetBrains Mono Variable',monospace}
  .ey{display:block;font-size:.69rem;color:var(--acc);margin-bottom:.16rem}
  h1{margin:0 0 .22rem;font:400 clamp(2.5rem,3.8vw,3.3rem)/.98 'Instrument Serif',serif}
  .hd p{margin:0;font-size:.95rem;color:var(--copy)}
  .hs,.bx,.st{display:grid;gap:.26rem}
  .hb{display:flex;justify-content:space-between;padding:.46rem .56rem;border:1px solid var(--ln);border-radius:2px;background:var(--bg);color:var(--ink);font:600 .83rem/1.15 inherit;cursor:pointer}
  .hb.on{background:var(--acc);border-color:var(--acc);color:oklch(.11 .018 242)}
  .bx{padding:.52rem;border:1px solid var(--ln);border-radius:2px;background:var(--bg)}
  .sl{font-size:.68rem;color:var(--acc)}
  .sr{display:grid;grid-template-columns:2rem 1fr 2rem;align-items:center;gap:.3rem}
  .sbtn{height:1.9rem;border:1px solid var(--ln);border-radius:1px;background:var(--hud);color:var(--ink);font:700 1rem/1 inherit;cursor:pointer}
  .sv{text-align:center;font-size:.94rem;font-variant-numeric:tabular-nums}
  .sg{margin-top:auto;padding-top:.58rem;border-top:1px solid var(--ln);display:grid;grid-template-columns:1fr 1fr;gap:.4rem}
  .st{gap:.08rem;font-size:.68rem;color:var(--copy)}
  .st strong{font-size:.82rem;color:var(--ink);font-variant-numeric:tabular-nums}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.cr{grid-template-columns:1fr}.hd{border-left:0;border-top:1px solid var(--ln)}.vp{min-height:22rem}}
</style>"""
    return _make_row("v9_dwg_04_sapporo_hoarfrost_dendrites", prompt, think, code)


# =============================================================================
# 05. Estación Radiofísica · Cádiz — Ionospheric Scintillation Radar (OGL T3)
# =============================================================================
def build_05_cadiz_ionosphere_scatter() -> dict[str, Any]:
    prompt = (
        "Create a dark-mode ionospheric plasma scintillation radar display for Estación Radiofísica de Cádiz "
        "in Svelte 5.60 + Native Modern CSS + OGL WebGL2. Mount the WebGL2 shader through `{@attach glAttach}` "
        "(`Attachment<HTMLCanvasElement>`) with `MediaQuery('(prefers-reduced-motion: reduce)')` and a plain "
        "uniform bridge + `$effect` for HF/VHF band selection and solar flux gain. Compose a large top radar "
        "viewport with a floating dark plaque (`oklch(0.135 ... / 0.94)`) over a bottom ionosonde console. "
        "Guarantee APCA body contrast >= 75 with bright copy (`oklch(0.92 ...)`), phosphor chartreuse accents, "
        "<=2px corners, Bricolage Grotesque display, Rethink Sans copy, and JetBrains Mono coordinates."
    )
    think = (
        "Cádiz ionospheric radar: top OGL WebGL2 sweep with dark plaque (`oklch(.132 .018 170 / .95)`, copy `oklch(.92 .012 150)` -> APCA > 85) "
        "over bottom ionosonde bar. `{@attach glAttach}` + `MediaQuery`, ref + `$effect`, `WEBGL_lose_context`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const BANDS = [['hf', 'HF 14.2 MHz', 5.2, 0.42], ['vhf', 'VHF 50.4 MHz', 8.6, 0.68], ['uhf', 'UHF 144 MHz', 12.4, 0.29]] as const;
  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(1), flux = $state(164), iono = $state.raw({ tec: 34.6, fof2: 9.8, az: 142 });
  const cur = $derived(BANDS[idx]);

  const rd = { kw: 8.6, fl: 1.1, ax: 0.54, ay: 0.46, draw: null as (() => void) | null };
  $effect(() => { rd.kw = BANDS[idx][2]; rd.fl = flux / 150; rd.draw?.(); });

  const glAttach: Attachment<HTMLCanvasElement> = (canvas) => {
    const pane = canvas.parentElement; if (!pane) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ canvas, dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true }); } catch { return; }
    const gl = renderer.gl, isRed = reduced.current;
    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uT,uK,uF;uniform vec2 uR,uA;varying vec2 vUv;
void main(){vec2 asp=vec2(uR.x/max(uR.y,1.),1.),p=(vUv-vec2(.56,.5))*asp*2.25;float r=length(p),th=atan(p.y,p.x);
float sw=exp(-mod(th-uT*1.15,6.28318)*1.45)*smoothstep(1.38,.08,r),pl=pow(sin(p.x*uK-uT*2.1+cos(p.y*(uK*.72)+uT*1.25))*.5+.5,1.8)*smoothstep(1.35,.12,r)*uF;
float rg=smoothstep(.92,.99,abs(sin(r*14.)))*smoothstep(1.4,.1,r),bc=exp(-length(p-(uA-vec2(.56,.5))*asp*2.25)*5.2)*.55;
gl_FragColor=vec4(mix(vec3(.025,.055,.045),vec3(.06,.17,.12),pl*.75)+vec3(.56,.93,.42)*(sw*.62+rg*.34)+vec3(.95,.78,.34)*(smoothstep(.66,.98,pl)*.52+bc),1.);}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uT: { value: 0 }, uK: { value: 8.6 }, uF: { value: 1.1 }, uR: { value: [1, 1] }, uA: { value: [0.54, 0.46] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    let rafId = 0; const t0 = performance.now();
    const render = (now: number) => {
      const u = program.uniforms;
      u.uT.value = isRed ? 2.4 : (now - t0) * 0.001; u.uK.value = rd.kw; u.uF.value = rd.fl; u.uA.value = [rd.ax, rd.ay];
      renderer.render({ scene: mesh }); if (!isRed) rafId = requestAnimationFrame(render);
    };
    const sync = () => { const w = pane.clientWidth || 1, h = pane.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uR.value = [w, h]; if (isRed) render(t0); };
    rd.draw = isRed ? () => render(t0) : null;
    sync(); const ro = new ResizeObserver(sync); ro.observe(pane); render(t0);
    return () => { cancelAnimationFrame(rafId); ro.disconnect(); rd.draw = null; gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  };
</script>

{#snippet metric(k: string, v: string)}<div class="mt"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<div class="ap">
  <main class="sc" onpointermove={(e) => { const r = (e.currentTarget as HTMLElement).getBoundingClientRect(); if (!r.width || !r.height) return; rd.ax = Math.max(0.04, Math.min(0.96, (e.clientX - r.left) / r.width)); rd.ay = Math.max(0.04, Math.min(0.96, 1 - (e.clientY - r.top) / r.height)); iono = { ...iono, az: Math.round(((Math.atan2(rd.ay - 0.5, rd.ax - 0.5) * 180) / Math.PI + 360) % 360) }; rd.draw?.(); }}>
    <canvas class="gl" {@attach glAttach} aria-label="Ionospheric plasma scintillation radar"></canvas>
    <header class="pq"><span class="og">ESTACIÓN RADIOFÍSICA · CÁDIZ</span><h1>Ionospheric Scintillation</h1><p>F-layer plasma ripples and Faraday phase scatter tracked over the Strait of Gibraltar.</p></header>
  </main>
  <footer class="br">
    <div class="bg" role="group" aria-label="Frequency band">{#each BANDS as b, i (b[0])}<button type="button" class={['bb', idx === i && 'on']} aria-pressed={idx === i} onclick={() => { idx = i; iono = { tec: +(18 + flux * 0.1 + b[3] * 9).toFixed(1), fof2: +(6.2 + flux * 0.022).toFixed(1), az: iono.az }; }}>{b[1]}</button>{/each}</div>
    <label class="fc">F10.7 FLUX {flux} sfu<input type="range" min="80" max="240" step="4" bind:value={flux} oninput={() => (iono = { tec: +(18 + flux * 0.1 + cur[3] * 9).toFixed(1), fof2: +(6.2 + flux * 0.022).toFixed(1), az: iono.az })} /></label>
    <div class="mr" aria-label="Ionosonde telemetry">{@render metric('VTEC', `${iono.tec} TECU`)}{@render metric('foF2', `${iono.fof2} MHz`)}{@render metric('S4', `${cur[3].toFixed(2)}`)}{@render metric('AZ', `${iono.az}°`)}</div>
  </footer>
</div>

<style>
  :global(:root){--bg:oklch(.11 .016 172);--hud:oklch(.132 .018 170 / .95);--ink:oklch(.97 .008 145);--copy:oklch(.92 .012 150);--acc:oklch(.83 .16 136);--ln:oklch(.3 .028 168)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .ap{min-height:100svh;display:grid;grid-template-rows:minmax(25rem,1fr) auto}
  .sc{position:relative;min-height:25rem;overflow:hidden;padding:1rem;box-sizing:border-box;display:flex;align-items:flex-start}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  .pq{position:relative;z-index:2;width:min(26rem,100%);background:var(--hud);border:1px solid var(--ln);border-top:2px solid var(--acc);border-radius:2px;padding:.88rem .98rem;box-sizing:border-box}
  .og,.fc,.mt{font-family:'JetBrains Mono Variable',monospace}
  .og{display:block;font-size:.69rem;color:var(--acc);margin-bottom:.16rem}
  h1{margin:0 0 .22rem;font:700 clamp(2.2rem,3.5vw,2.95rem)/1.02 'Bricolage Grotesque Variable',sans-serif}
  .pq p{margin:0;font-size:.94rem;color:var(--copy)}
  .br{background:oklch(.138 .018 170);border-top:1px solid var(--ln);padding:.78rem 1rem;display:grid;grid-template-columns:1.1fr .9fr 1.15fr;gap:.75rem;align-items:center}
  .bg{display:grid;grid-template-columns:repeat(3,1fr);gap:.28rem}
  .bb{padding:.42rem .28rem;border:1px solid var(--ln);border-radius:1px;background:var(--bg);color:var(--ink);font:600 .74rem/1.1 inherit;cursor:pointer}
  .bb.on{background:var(--acc);border-color:var(--acc);color:oklch(.12 .016 172)}
  .fc,.mt{display:grid;gap:.18rem;font-size:.7rem;color:var(--copy)}
  input{width:100%;accent-color:var(--acc)}
  .mr{display:grid;grid-template-columns:repeat(4,1fr);gap:.38rem}
  .mt{gap:.08rem;font-size:.66rem;color:var(--acc)}
  .mt strong{font-size:.83rem;color:var(--ink);font-variant-numeric:tabular-nums}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:920px){.br,.bg{grid-template-columns:1fr}.mr{grid-template-columns:1fr 1fr}}
</style>"""
    return _make_row("v9_dwg_05_cadiz_ionosphere_scatter", prompt, think, code)


# =============================================================================
# 06. Oberpfaffenhofen Photonics · Bavaria — Optical Diffraction (Three.js T3)
# =============================================================================
def build_06_oberpfaffenhofen_diffraction() -> dict[str, Any]:
    prompt = (
        "Build a 3D optical diffraction stage for Oberpfaffenhofen Photonics in Svelte 5.60 + Three.js "
        "+ Native Modern CSS. Render a corrugated blazed echelle grating driven by a custom GLSL "
        "`ShaderMaterial` and a rotating collimator ring using `{@attach stageAttach}` (`Attachment<HTMLCanvasElement>`) "
        "and `MediaQuery('(prefers-reduced-motion: reduce)')`. Decouple laser presets and blaze angle via a "
        "mutable ref + `$effect` and fully dispose geometries, materials, and WebGL context on unmount. Use "
        "dark optical-bench OKLCH HUD cards (`oklch(0.135 ... / 0.95)`), bright body copy (APCA >= 75), "
        "spectral amber accents, <=2px corners, Space Grotesk display, Rethink Sans copy, and JetBrains Mono metrics."
    )
    think = (
        "Oberpfaffenhofen diffraction stage: Three.js `{@attach stageAttach}` + `MediaQuery`, blazed grating "
        "`ShaderMaterial` + collimator ring. Dark HUD (`oklch(.135 .016 254 / .95)`) + `oklch(.92 .008 90)` copy (APCA > 85); full disposal + `forceContextLoss()`."
    )
    code = r"""<script lang="ts">
  import * as THREE from 'three';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const LAS = [['ar', '488nm Argon', 488, 1200, [0.32, 0.84, 0.96]], ['nd', '532nm Nd:YAG', 532, 1800, [0.44, 0.95, 0.62]], ['he', '633nm He-Ne', 633, 600, [0.98, 0.48, 0.28]]] as const;
  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(0), blaze = $state(28), bn = $state.raw({ ord: '+2', dp: 0.74, ef: 86 });
  const cur = $derived(LAS[idx]);

  const op = { nm: 488, bl: 28, rgb: [0.32, 0.84, 0.96] as readonly [number, number, number], sx: 0, sy: 0, draw: null as (() => void) | null };
  $effect(() => { const l = LAS[idx]; op.nm = l[2]; op.bl = blaze; op.rgb = l[4]; op.draw?.(); });

  const stageAttach: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement; if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true }); } catch { return; }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    const isRed = reduced.current, scene = new THREE.Scene(); scene.background = new THREE.Color(0x0a0d15);
    const cam = new THREE.PerspectiveCamera(42, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 80);

    const uT = { value: 0 }, uB = { value: 28 }, uW = { value: 488 }, uC = { value: new THREE.Vector3(...op.rgb) };
    const gGeo = new THREE.PlaneGeometry(13.5, 9, 76, 48); gGeo.rotateX(-Math.PI / 2.25);
    const grating = new THREE.Mesh(gGeo, new THREE.ShaderMaterial({
      side: THREE.DoubleSide, uniforms: { uT, uB, uW, uC },
      vertexShader: `uniform float uT,uB,uW;varying vec2 vU;varying float vD;void main(){vU=uv;vec3 p=position;float d=sin(p.x*(2.8+(uW-450.)*.008)-uT*2.4)*.24+cos(p.z*1.9+uT*1.5)*.2+sin(p.x*5.-uT*2.8)*(uB*.011);p.y+=d;vD=d;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}`,
      fragmentShader: `uniform float uT;uniform vec3 uC;varying vec2 vU;varying float vD;void main(){float gv=smoothstep(.42,.49,abs(fract(vU.x*30.-uT*.15)-.5)),ob=.5+.5*sin(vU.x*15.-uT*2.1+vD*3.6);gl_FragColor=vec4(mix(vec3(.05,.07,.12),mix(vec3(.18,.34,.78),uC,ob),.62)+vec3(.96,.74,.36)*smoothstep(.3,.8,vD+.35)*.58+uC*gv*.36,1.);}`
    })); grating.position.y = -0.6;
    const ring = new THREE.Mesh(new THREE.TorusGeometry(2.3, 0.05, 12, 56), new THREE.MeshBasicMaterial({ color: 0xe6b45c })); ring.position.y = 0.85;
    scene.add(grating, ring);

    let rafId = 0; const t0 = performance.now();
    const draw = (now: number) => {
      const t = isRed ? 2.2 : (now - t0) * 0.001;
      uT.value = t; uB.value = op.bl; uW.value = op.nm; uC.value.set(...op.rgb);
      ring.rotation.set(0.55 + t * 0.36, t * 0.52 + op.sx * 0.9, 0);
      cam.position.set(Math.sin(t * 0.36) * 1.5 + op.sx * 2, 3.5 + op.sy * 0.8, 7.1); cam.lookAt(0, 0.2, 0);
      renderer.render(scene, cam); if (!isRed) rafId = requestAnimationFrame(draw);
    };
    const sync = () => { const w = host.clientWidth || 1, h = host.clientHeight || 1; cam.aspect = w / h; cam.updateProjectionMatrix(); renderer.setSize(w, h, false); if (isRed) draw(t0); };
    op.draw = isRed ? () => draw(t0) : null;
    const ro = new ResizeObserver(sync); ro.observe(host); sync(); draw(t0);
    return () => {
      cancelAnimationFrame(rafId); ro.disconnect(); op.draw = null;
      scene.traverse((o) => { if (o instanceof THREE.Mesh) { o.geometry.dispose(); (o.material as THREE.Material).dispose(); } });
      renderer.dispose(); renderer.forceContextLoss();
    };
  };
</script>

{#snippet chip(k: string, v: string)}<div class="oc"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<main class="st" onpointermove={(e) => { op.sx = e.clientX / (innerWidth || 1) - 0.5; op.draw?.(); }}>
  <div class="cw"><canvas class="gl" {@attach stageAttach} aria-label="Optical diffraction"></canvas></div>
  <header class="cd tl"><span class="tg">OBERPFAFFENHOFEN PHOTONICS</span><h1>Optical Diffraction Stage</h1><p>Blazed echelle grating orders and coherent dispersion on a dark bench.</p></header>
  <section class="cd bt" aria-label="Controls">
    <div class="lg" role="group" aria-label="Laser">{#each LAS as l, i (l[0])}<button type="button" class={['lb', idx === i && 'on']} aria-pressed={idx === i} onclick={() => { idx = i; bn = { ord: l[2] < 510 ? '+2' : '+1', dp: +((l[2] / l[3]) * 1.8).toFixed(2), ef: Math.round(74 + blaze * 0.4) }; }}>{l[1]}</button>{/each}</div>
    <label class="bl">BLAZE {blaze}°<input type="range" min="14" max="48" step="1" bind:value={blaze} /></label>
    <div class="tm">{@render chip('LINE', `${cur[2]}nm`)}{@render chip('ORD', bn.ord)}{@render chip('DISP', `${bn.dp}`)}{@render chip('EFF', `${bn.ef}%`)}</div>
  </section>
</main>

<style>
  :global(:root){--bg:oklch(.11 .014 256);--cd:oklch(.135 .016 254 / .95);--ink:oklch(.97 .008 90);--copy:oklch(.92 .008 90);--acc:oklch(.8 .14 78);--ln:oklch(.31 .022 252)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .st{position:relative;min-height:100svh;padding:1rem;box-sizing:border-box;display:flex;flex-direction:column;justify-content:space-between;gap:.9rem;overflow:hidden}
  .cw,.gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  .cd{position:relative;z-index:2;background:var(--cd);border:1px solid var(--ln);border-radius:2px;padding:.85rem .95rem}
  .tl{width:min(27rem,100%);border-top:2px solid var(--acc);box-sizing:border-box}
  .tg,.bl,.oc{font-family:'JetBrains Mono Variable',monospace}
  .tg{display:block;font-size:.69rem;color:var(--acc);margin-bottom:.16rem}
  h1{margin:0 0 .2rem;font:700 clamp(2.25rem,3.6vw,3rem)/1.02 'Space Grotesk Variable',sans-serif}
  .tl p{margin:0;font-size:.95rem;color:var(--copy)}
  .bt{display:grid;grid-template-columns:1.15fr .8fr 1.1fr;gap:.7rem;align-items:center}
  .lg{display:grid;grid-template-columns:repeat(3,1fr);gap:.26rem}
  .lb{padding:.4rem;border:1px solid var(--ln);border-radius:1px;background:var(--bg);color:var(--ink);font:600 .74rem/1.1 inherit;cursor:pointer}
  .lb.on{background:var(--acc);border-color:var(--acc);color:oklch(.11 .014 256)}
  .bl,.oc{display:grid;gap:.16rem;font-size:.7rem;color:var(--copy)}
  input{width:100%;accent-color:var(--acc)}
  .tm{display:grid;grid-template-columns:repeat(4,1fr);gap:.36rem}
  .oc{gap:.06rem;font-size:.66rem;color:var(--acc)}
  .oc strong{font-size:.83rem;color:var(--ink);font-variant-numeric:tabular-nums}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.bt,.lg{grid-template-columns:1fr}.tm{grid-template-columns:1fr 1fr}}
</style>"""
    return _make_row("v9_dwg_06_oberpfaffenhofen_diffraction", prompt, think, code)


# =============================================================================
# 07. Plasmaphysik Institut · Karlsruhe — Stellarator Torus (Three.js T3)
# =============================================================================
def build_07_karlsruhe_stellarator_flux() -> dict[str, Any]:
    prompt = (
        "Create a 3D stellarator magnetic-confinement plasma stage for Plasmaphysik Institut Karlsruhe in "
        "Svelte 5.60 + Three.js + Native Modern CSS. Render a twisted toroidal flux-surface plasma shell "
        "with a custom GLSL `ShaderMaterial` surrounded by 10 modular toroidal field coils inside "
        "`{@attach stageAttach}` (`Attachment<HTMLCanvasElement>`) with `MediaQuery('(prefers-reduced-motion: reduce)')`. "
        "Update confinement regimes and toroidal Tesla strength through a mutable ref + `$effect` without "
        "rebuilding WebGL, and dispose every geometry, material, and WebGL context cleanly. Use dark slate "
        "OKLCH surfaces, bright body copy (`oklch(0.92 ...)` for APCA >= 75), coral-vermilion accents, "
        "<=2px corners, Unbounded display, Plus Jakarta Sans copy, and JetBrains Mono metrics."
    )
    think = (
        "Karlsruhe stellarator: header + split 3D torus bay and coil rail (`oklch(.14 .018 268)`, copy `oklch(.92 .01 80)` -> APCA > 85). "
        "Three.js `{@attach stageAttach}` `TorusKnotGeometry` plasma + coils; full disposal + `forceContextLoss()`."
    )
    code = r"""<script lang="ts">
  import * as THREE from 'three';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const MODES = [['l', 'L-Mode', 4.8, 1.9, 1.1, [0.36, 0.68, 0.96]], ['h', 'H-Mode', 9.4, 3.7, 1.75, [0.98, 0.46, 0.3]], ['q', 'Quasi-Sym', 12.6, 4.9, 2.35, [0.98, 0.76, 0.34]]] as const;
  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(1), tesla = $state(3.2), pl = $state.raw({ kev: 9.4, beta: 3.7, io: 0.89 });
  const cur = $derived(MODES[idx]);

  const rf = { tw: 1.75, bt: 3.2, rgb: [0.98, 0.46, 0.3] as readonly [number, number, number], ox: 0, paint: null as (() => void) | null };
  $effect(() => { const m = MODES[idx]; rf.tw = m[4]; rf.bt = tesla; rf.rgb = m[5]; rf.paint?.(); });

  const stageAttach: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement; if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true }); } catch { return; }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    const isRed = reduced.current, scene = new THREE.Scene(); scene.background = new THREE.Color(0x0b0b16);
    const cam = new THREE.PerspectiveCamera(42, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 80);

    const uT = { value: 0 }, uW = { value: 1.75 }, uF = { value: 3.2 }, uC = { value: new THREE.Vector3(...rf.rgb) };
    const core = new THREE.Mesh(new THREE.TorusKnotGeometry(1.75, 0.46, 140, 24, 2, 3), new THREE.ShaderMaterial({
      uniforms: { uT, uW, uF, uC },
      vertexShader: `uniform float uT,uW;varying vec3 vN,vW;varying vec2 vU;void main(){vU=uv;vec4 wp=modelMatrix*vec4(position+normal*sin(uv.x*22.-uT*3.)*.055*uW,1.);vW=wp.xyz;vN=normalize(mat3(modelMatrix)*normal);gl_Position=projectionMatrix*viewMatrix*wp;}`,
      fragmentShader: `uniform float uT,uF;uniform vec3 uC;varying vec3 vN,vW;varying vec2 vU;void main(){vec3 n=normalize(vN);float fr=pow(1.-max(dot(n,normalize(cameraPosition-vW)),0.),2.),is=smoothstep(.6,.96,.5+.5*sin(vU.x*38.-uT*3.4+vU.y*12.));gl_FragColor=vec4(mix(vec3(.08,.09,.2),uC,.48+is*.45)+uC*fr*(.75+uF*.08)+vec3(.98,.94,.88)*pow(is,3.)*.4,1.);}`
    }));
    const coils = new THREE.Group(), cGeo = new THREE.TorusGeometry(0.95, 0.04, 8, 24), cMat = new THREE.MeshBasicMaterial({ color: 0x7b86a8, wireframe: true });
    for (let i = 0; i < 8; i++) { const a = i * 0.785, m = new THREE.Mesh(cGeo, cMat); m.position.set(Math.cos(a) * 2, 0, Math.sin(a) * 2); m.rotation.y = -a; coils.add(m); }
    scene.add(core, coils);

    let rafId = 0; const t0 = performance.now();
    const draw = (now: number) => {
      const t = isRed ? 1.9 : (now - t0) * 0.001;
      uT.value = t; uW.value = rf.tw; uF.value = rf.bt; uC.value.set(...rf.rgb);
      core.rotation.set(0.32 + Math.sin(t * 0.45) * 0.15, t * 0.54 + rf.ox * 1.4, 0); coils.rotation.y = t * 0.26 + rf.ox * 0.7;
      cam.position.set(Math.sin(t * 0.3) * 1.2, 2.1, 5.6); cam.lookAt(0, 0, 0);
      renderer.render(scene, cam); if (!isRed) rafId = requestAnimationFrame(draw);
    };
    const sync = () => { const w = host.clientWidth || 1, h = host.clientHeight || 1; cam.aspect = w / h; cam.updateProjectionMatrix(); renderer.setSize(w, h, false); if (isRed) draw(t0); };
    rf.paint = isRed ? () => draw(t0) : null;
    const ro = new ResizeObserver(sync); ro.observe(host); sync(); draw(t0);
    return () => {
      cancelAnimationFrame(rafId); ro.disconnect(); rf.paint = null;
      scene.traverse((o) => { if (o instanceof THREE.Mesh) { o.geometry.dispose(); (o.material as THREE.Material).dispose(); } });
      renderer.dispose(); renderer.forceContextLoss();
    };
  };
</script>

{#snippet pr(k: string, v: string)}<div class="pr"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<div class="sh">
  <header class="hd"><span class="in">PLASMAPHYSIK · KARLSRUHE</span><h1>Stellarator Flux Torus</h1><p>Helical magnetic islands and toroidal coils in steady confinement.</p></header>
  <div class="sp">
    <main class="by" onpointermove={(e) => { rf.ox = e.clientX / (innerWidth || 1) - 0.5; rf.paint?.(); }}><canvas class="gl" {@attach stageAttach} aria-label="Stellarator torus"></canvas></main>
    <aside class="pn">
      <div class="ms" role="group" aria-label="Mode">{#each MODES as m, i (m[0])}<button type="button" class={['mb', idx === i && 'on']} aria-pressed={idx === i} onclick={() => { idx = i; pl = { kev: m[2], beta: m[3], io: +(0.6 + i * 0.2).toFixed(2) }; }}><span>{m[1]}</span><small>{m[2]}keV</small></button>{/each}</div>
      <label class="fs">FIELD {tesla.toFixed(1)}T<input type="range" min="1.6" max="5.4" step="0.2" bind:value={tesla} /></label>
      <div class="rd">{@render pr('MODE', cur[1])}{@render pr('TEMP', `${pl.kev}keV`)}{@render pr('BETA', `${pl.beta}%`)}</div>
    </aside>
  </div>
</div>

<style>
  :global(:root){--bg:oklch(.105 .016 270);--pn:oklch(.14 .018 268);--ink:oklch(.97 .008 82);--copy:oklch(.92 .01 80);--acc:oklch(.73 .18 38);--ln:oklch(.31 .026 266)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  .sh{min-height:100svh;max-width:86rem;margin:0 auto;padding:.8rem;box-sizing:border-box;display:grid;grid-template-rows:auto minmax(26rem,1fr);gap:.6rem}
  .hd,.by,.pn{border:1px solid var(--ln);border-radius:2px}
  .hd,.pn{background:var(--pn);padding:.85rem}
  .hd{border-left:3px solid var(--acc)}
  .in,.mb small,.fs,.pr{font-family:'JetBrains Mono Variable',monospace}
  .in{display:block;font-size:.69rem;color:var(--acc);margin-bottom:.15rem}
  h1{margin:0 0 .18rem;font:700 clamp(2.15rem,3.3vw,2.8rem)/1.04 'Unbounded Variable',sans-serif}
  .hd p{margin:0;font-size:.95rem;color:var(--copy)}
  .sp{display:grid;grid-template-columns:1fr 18rem;gap:.6rem}
  .by{position:relative;min-height:26rem;overflow:hidden}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  .pn{display:flex;flex-direction:column;gap:.65rem}
  .ms,.fs,.rd{display:grid;gap:.25rem}
  .mb{display:flex;justify-content:space-between;padding:.45rem .54rem;border:1px solid var(--ln);border-radius:1px;background:var(--bg);color:var(--ink);font:600 .82rem/1.15 inherit;cursor:pointer}
  .mb.on{background:var(--acc);border-color:var(--acc);color:oklch(.11 .016 270)}
  .fs,.pr{font-size:.71rem;color:var(--copy)}
  input{width:100%;accent-color:var(--acc)}
  .rd{margin-top:auto;padding-top:.5rem;border-top:1px solid var(--ln)}
  .pr{display:flex;justify-content:space-between}
  .pr strong{color:var(--ink);font-variant-numeric:tabular-nums}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.sp{grid-template-columns:1fr}.by{min-height:22rem}}
</style>"""
    return _make_row("v9_dwg_07_karlsruhe_stellarator_flux", prompt, think, code)


# =============================================================================
# 08. Observatoire Spatial · Toulouse — Orbital Interferometer (Three.js T3)
# =============================================================================
def build_08_toulouse_orbital_interferometer() -> dict[str, Any]:
    prompt = (
        "Design a 3D free-flying synthetic aperture interferometer stage for Observatoire Spatial de Toulouse "
        "in Svelte 5.60 + Three.js + Native Modern CSS. Render an `InstancedMesh` array of hexagonal collector "
        "mirrors, laser metrology baseline rays (`LineSegments`), and a custom GLSL `ShaderMaterial` wavefront "
        "fringe sphere inside `{@attach stageAttach}` (`Attachment<HTMLCanvasElement>`) with `MediaQuery` "
        "reduced-motion freeze. Decouple baseline configurations and optical phase delay through a plain ref "
        "+ `$effect` and dispose all GPU resources + WebGL context cleanly. Use dark space HUD cards "
        "(`oklch(0.135 ... / 0.94)`), bright copy (`oklch(0.92 ...)` for APCA >= 75), starlight brass accents, "
        "<=2px corners, Cormorant Garamond display, Rethink Sans body, and JetBrains Mono astrometry."
    )
    think = (
        "Toulouse interferometer: `{@attach stageAttach}` + `MediaQuery`, 16 `InstancedMesh` mirrors, `LineSegments` rays, "
        "GLSL sphere; dark plaques (`oklch(.134 .016 246 / .95)`) + `oklch(.925 .008 92)` copy; full disposal + `forceContextLoss()`."
    )
    code = r"""<script lang="ts">
  import * as THREE from 'three';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const BASES = [['c40', 'Compact 40m', 40, 2.3, 2.85], ['n120', 'Nulling 120m', 120, 3.1, 0.94], ['d280', 'Deep 280m', 280, 3.9, 0.41]] as const;
  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(1), delay = $state(1.8), ast = $state.raw({ vis: 0.91, opd: 4.2 });
  const cur = $derived(BASES[idx]);

  const sat = { rad: 3.1, ph: 1.8, yaw: 0, snap: null as (() => void) | null };
  $effect(() => { sat.rad = BASES[idx][3]; sat.ph = delay; sat.snap?.(); });

  const stageAttach: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement; if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true }); } catch { return; }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    const isRed = reduced.current, scene = new THREE.Scene(); scene.background = new THREE.Color(0x090c14);
    const cam = new THREE.PerspectiveCamera(44, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 100);

    const uT = { value: 0 }, uP = { value: 1.8 };
    const sphere = new THREE.Mesh(new THREE.IcosahedronGeometry(2.15, 5), new THREE.ShaderMaterial({
      transparent: true, side: THREE.DoubleSide, uniforms: { uT, uP },
      vertexShader: `uniform float uT,uP;varying vec3 vP,vN;void main(){vP=position;vN=normalize(normalMatrix*normal);gl_Position=projectionMatrix*modelViewMatrix*vec4(position+normal*sin(position.x*2.6+uT*2.+uP)*cos(position.y*2.6-uT*1.6)*.12,1.);}`,
      fragmentShader: `uniform float uT,uP;varying vec3 vP,vN;void main(){float fr=.5+.5*sin(length(vP.xy)*11.-uT*2.6+uP*2.2),rm=pow(1.-abs(vN.z),1.8);gl_FragColor=vec4(mix(vec3(.06,.1,.2),vec3(.24,.42,.68),fr)+vec3(.95,.8,.46)*(smoothstep(.68,.98,fr)*.72+rm*.68),.88);}`
    }));
    const nSat = 16, mirrors = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.28, 0.28, 0.08, 6), new THREE.MeshBasicMaterial({ color: 0xe6c87a, wireframe: true }), nSat);
    const rGeo = new THREE.BufferGeometry(); rGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(nSat * 6), 3));
    const rays = new THREE.LineSegments(rGeo, new THREE.LineBasicMaterial({ color: 0x6ea8e6 }));
    scene.add(sphere, mirrors, rays);

    const dummy = new THREE.Object3D();
    let rafId = 0; const t0 = performance.now();
    const draw = (now: number) => {
      const t = isRed ? 2.5 : (now - t0) * 0.001;
      uT.value = t; uP.value = sat.ph; sphere.rotation.set(t * 0.24, t * 0.46 + sat.yaw * 1.1, 0);
      const pa = rGeo.getAttribute('position') as THREE.BufferAttribute;
      for (let i = 0; i < nSat; i++) {
        const a = i * 0.393 + t * 0.36, x = Math.cos(a) * sat.rad, y = Math.sin(a * 2 + t) * 0.7, z = Math.sin(a) * sat.rad;
        dummy.position.set(x, y, z); dummy.lookAt(0, 0, 0); dummy.updateMatrix();
        mirrors.setMatrixAt(i, dummy.matrix); pa.setXYZ(i * 2, 0, 0, 0); pa.setXYZ(i * 2 + 1, x, y, z);
      }
      mirrors.instanceMatrix.needsUpdate = true; pa.needsUpdate = true;
      cam.position.set(Math.sin(t * 0.26) * 1.5 + sat.yaw * 2, 2.3, 7.2); cam.lookAt(0, 0, 0);
      renderer.render(scene, cam); if (!isRed) rafId = requestAnimationFrame(draw);
    };
    const fit = () => { const w = host.clientWidth || 1, h = host.clientHeight || 1; cam.aspect = w / h; cam.updateProjectionMatrix(); renderer.setSize(w, h, false); if (isRed) draw(t0); };
    sat.snap = isRed ? () => draw(t0) : null;
    const ro = new ResizeObserver(fit); ro.observe(host); fit(); draw(t0);
    return () => {
      cancelAnimationFrame(rafId); ro.disconnect(); sat.snap = null;
      scene.traverse((o) => { if (o instanceof THREE.Mesh || o instanceof THREE.LineSegments) { o.geometry.dispose(); (o.material as THREE.Material).dispose(); } });
      renderer.dispose(); renderer.forceContextLoss();
    };
  };
</script>

{#snippet stat(k: string, v: string)}<div class="as"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<main class="ob" onpointermove={(e) => { sat.yaw = e.clientX / (innerWidth || 1) - 0.5; sat.snap?.(); }}>
  <div class="bg"><canvas class="gl" {@attach stageAttach} aria-label="Orbital interferometer"></canvas></div>
  <header class="pq hd"><span class="ky">OBSERVATOIRE · TOULOUSE</span><h1>Synthetic Aperture Array</h1><p>Free-flying hexagonal mirrors maintaining picometer laser baselines.</p></header>
  <section class="pq sh" aria-label="Controls">
    <div class="br" role="group" aria-label="Baseline">{#each BASES as b, i (b[0])}<button type="button" class={['bb', idx === i && 'on']} aria-pressed={idx === i} onclick={() => { idx = i; ast = { vis: +(0.96 - i * 0.05).toFixed(2), opd: +(2.6 + delay).toFixed(1) }; }}>{b[1]}</button>{/each}</div>
    <label class="dl">DELAY {delay.toFixed(1)}µm<input type="range" min="0.2" max="4.0" step="0.1" bind:value={delay} /></label>
    <div class="ag">{@render stat('BASE', `${cur[2]}m`)}{@render stat('RES', `${cur[4]}mas`)}{@render stat('VIS', `${ast.vis}`)}{@render stat('OPD', `${ast.opd}nm`)}</div>
  </section>
</main>

<style>
  :global(:root){--bg:oklch(.105 .015 248);--pq:oklch(.134 .016 246 / .95);--ink:oklch(.97 .008 92);--copy:oklch(.925 .008 92);--acc:oklch(.82 .12 88);--ln:oklch(.31 .022 246)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .ob{position:relative;min-height:100svh;padding:1rem;box-sizing:border-box;display:flex;flex-direction:column;justify-content:space-between;gap:.9rem;overflow:hidden}
  .bg,.gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  .pq{position:relative;z-index:2;background:var(--pq);border:1px solid var(--ln);border-radius:2px;padding:.85rem .95rem}
  .hd{width:min(27rem,100%);border-left:3px solid var(--acc);box-sizing:border-box}
  .ky,.dl,.as{font-family:'JetBrains Mono Variable',monospace}
  .ky{display:block;font-size:.69rem;color:var(--acc);margin-bottom:.15rem}
  h1{margin:0 0 .18rem;font:600 clamp(2.55rem,4vw,3.35rem)/.98 'Cormorant Garamond',serif}
  .hd p{margin:0;font-size:.95rem;color:var(--copy)}
  .sh{display:grid;grid-template-columns:1.1fr .85fr 1.15fr;gap:.7rem;align-items:center}
  .br{display:grid;grid-template-columns:repeat(3,1fr);gap:.26rem}
  .bb{padding:.4rem .26rem;border:1px solid var(--ln);border-radius:1px;background:var(--bg);color:var(--ink);font:600 .74rem/1.1 inherit;cursor:pointer}
  .bb.on{background:var(--acc);border-color:var(--acc);color:oklch(.11 .015 248)}
  .dl,.as{display:grid;gap:.16rem;font-size:.7rem;color:var(--copy)}
  input{width:100%;accent-color:var(--acc)}
  .ag{display:grid;grid-template-columns:repeat(4,1fr);gap:.36rem}
  .as{gap:.06rem;font-size:.66rem;color:var(--acc)}
  .as strong{font-size:.83rem;color:var(--ink);font-variant-numeric:tabular-nums}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:900px){.sh,.br{grid-template-columns:1fr}.ag{grid-template-columns:1fr 1fr}}
</style>"""
    return _make_row("v9_dwg_08_toulouse_orbital_interferometer", prompt, think, code)


# =============================================================================
# 09. Ångström Acoustics · Uppsala — Piezoelectric Quartz Eigenmode (Three.js T3)
# =============================================================================
def build_09_uppsala_piezo_resonator() -> dict[str, Any]:
    prompt = (
        "Build a 3D piezoelectric quartz crystal eigenmode visualizer for Ångström Acoustics in Uppsala "
        "using Svelte 5.60 + Three.js + Native Modern CSS. Render a vibrating AT-cut quartz wafer with a "
        "custom GLSL `ShaderMaterial` showing radial Bessel shear nodes and opposing gold electrode rings "
        "via `{@attach stageAttach}` (`Attachment<HTMLCanvasElement>`) and `MediaQuery('(prefers-reduced-motion: reduce)')`. "
        "Sync harmonic overtone selectors and drive voltage through a mutable ref + `$effect` without "
        "recreating WebGL, and cleanly dispose all GPU objects and context. Pair a dark left editorial rail "
        "(`oklch(0.14 ...)`), bright body copy (APCA >= 75), bespoke inline SVG Bessel mode emblem, gold "
        "electrode accents, <=2px corners, Newsreader display, Plus Jakarta Sans copy, and JetBrains Mono metrics."
    )
    think = (
        "Uppsala quartz eigenmode: left dark rail (`oklch(.142 .014 218)`) + SVG emblem + `oklch(.92 .01 95)` copy (APCA > 85) "
        "beside Three.js `{@attach stageAttach}` wafer + gold ring; full disposal + `forceContextLoss()`."
    )
    code = r"""<script lang="ts">
  import * as THREE from 'three';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const TONES = [['n1', '1st · 5 MHz', 5, 3, 2, '1.42×10⁵'], ['n3', '3rd · 15 MHz', 15, 6, 4, '2.18×10⁵'], ['n5', '5th · 25 MHz', 25, 9, 6, '3.04×10⁵']] as const;
  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(1), drive = $state(2.4), pz = $state.raw({ nm: 14.8, c: 24.1, ph: 0.4 });
  const cur = $derived(TONES[idx]);

  const qr = { rn: 6, am: 4, v: 2.4, tx: 0, ty: 0, draw: null as (() => void) | null };
  $effect(() => { const o = TONES[idx]; qr.rn = o[3]; qr.am = o[4]; qr.v = drive; qr.draw?.(); });

  const stageAttach: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement; if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true }); } catch { return; }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    const isRed = reduced.current, scene = new THREE.Scene(); scene.background = new THREE.Color(0x0b0e10);
    const cam = new THREE.PerspectiveCamera(40, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 70);

    const uT = { value: 0 }, uN = { value: 6 }, uM = { value: 4 }, uV = { value: 2.4 };
    const wafer = new THREE.Mesh(new THREE.CylinderGeometry(2.55, 2.55, 0.24, 92, 10), new THREE.ShaderMaterial({
      uniforms: { uT, uN, uM, uV },
      vertexShader: `uniform float uT,uN,uM,uV;varying float vE;varying vec3 vP;void main(){vP=position;float r=length(position.xz)/2.55,e=sin(r*uN*3.14159-uT*3.2)*cos(atan(position.z,position.x)*uM+uT*1.4);vE=e;gl_Position=projectionMatrix*modelViewMatrix*vec4(position+vec3(0.,e*(.08+uV*.045)*smoothstep(1.05,.08,r),0.),1.);}`,
      fragmentShader: `uniform float uT;varying float vE;varying vec3 vP;void main(){float r=length(vP.xz)/2.55,nd=exp(-abs(vE)*14.),gd=smoothstep(.92,.99,abs(sin(r*22.-uT*.8)))*.24;gl_FragColor=vec4(mix(vec3(.12,.36,.52),vec3(.92,.68,.26),clamp(vE*.5+.5,0.,1.))*(.48+.52*(1.-r*.35))+vec3(.97,.94,.86)*(nd*.58+gd),1.);}`
    }));
    const eGeo = new THREE.RingGeometry(1.15, 1.6, 56); eGeo.rotateX(-Math.PI / 2);
    const elec = new THREE.Mesh(eGeo, new THREE.MeshBasicMaterial({ color: 0xe6be5c, side: THREE.DoubleSide })); elec.position.y = 0.34;
    scene.add(wafer, elec);

    let rafId = 0; const t0 = performance.now();
    const render = (now: number) => {
      const t = isRed ? 2.1 : (now - t0) * 0.001;
      uT.value = t; uN.value = qr.rn; uM.value = qr.am; uV.value = qr.v;
      wafer.rotation.y = t * 0.42 + qr.tx * 1.2; elec.rotation.y = -t * 0.25;
      cam.position.set(Math.sin(t * 0.32) * 1.4, 3.0 + qr.ty * 0.9, 5.4); cam.lookAt(0, 0, 0);
      renderer.render(scene, cam); if (!isRed) rafId = requestAnimationFrame(render);
    };
    const sync = () => { const w = host.clientWidth || 1, h = host.clientHeight || 1; cam.aspect = w / h; cam.updateProjectionMatrix(); renderer.setSize(w, h, false); if (isRed) render(t0); };
    qr.draw = isRed ? () => render(t0) : null;
    const ro = new ResizeObserver(sync); ro.observe(host); sync(); render(t0);
    return () => {
      cancelAnimationFrame(rafId); ro.disconnect(); qr.draw = null;
      scene.traverse((o) => { if (o instanceof THREE.Mesh) { o.geometry.dispose(); (o.material as THREE.Material).dispose(); } });
      renderer.dispose(); renderer.forceContextLoss();
    };
  };
</script>

{#snippet hc(k: string, v: string)}<div class="hc"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<div class="gr">
  <aside class="rl">
    <header class="rt">
      <div class="em"><svg width="14" height="14" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.5" fill="none" stroke="currentColor" stroke-width="1.3" /><path d="M1.5 8h13" stroke="currentColor" stroke-width="1.2" /></svg><span>ÅNGSTRÖM · UPPSALA</span></div>
      <h1>Quartz Eigenmode</h1>
      <p>AT-cut piezoelectric shear harmonics under vacuum electrode excitation.</p>
    </header>
    <div class="tg" role="group" aria-label="Overtone">{#each TONES as o, i (o[0])}<button type="button" class={['tb', idx === i && 'on']} aria-pressed={idx === i} onclick={() => { idx = i; pz = { nm: +(drive * (4 + o[3] * 0.3)).toFixed(1), c: 24.1, ph: +(0.2 + o[4] * 0.08).toFixed(1) }; }}><span>{o[1]}</span><small>Q {o[5]}</small></button>{/each}</div>
    <label class="dc">DRIVE {drive.toFixed(1)} V<input type="range" min="0.6" max="4.8" step="0.2" bind:value={drive} /></label>
    <section class="hg" aria-label="Metrics">{@render hc('FREQ', `${cur[2]}MHz`)}{@render hc('SHEAR', `${pz.nm}nm`)}{@render hc('TEMP', `${pz.c}°C`)}{@render hc('PHASE', `${pz.ph}°`)}</section>
  </aside>
  <main class="by" onpointermove={(e) => { qr.tx = e.clientX / (innerWidth || 1) - 0.5; qr.draw?.(); }}><canvas class="gl" {@attach stageAttach} aria-label="3D quartz eigenmode"></canvas></main>
</div>

<style>
  :global(:root){--bg:oklch(.115 .012 220);--rl:oklch(.142 .014 218);--ink:oklch(.97 .008 95);--copy:oklch(.92 .01 95);--acc:oklch(.81 .13 84);--ln:oklch(.31 .02 218)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  .gr{min-height:100svh;display:grid;grid-template-columns:19rem 1fr}
  .rl{background:var(--rl);border-right:1px solid var(--ln);padding:1rem;box-sizing:border-box;display:flex;flex-direction:column;gap:.75rem}
  .em,.tb small,.dc,.hc{font-family:'JetBrains Mono Variable',monospace}
  .em{display:inline-flex;align-items:center;gap:.34rem;font-size:.68rem;color:var(--acc);margin-bottom:.16rem}
  h1{margin:0 0 .22rem;font:600 clamp(2.3rem,3.3vw,2.95rem)/1.02 'Newsreader Variable',serif}
  .rt p{margin:0;font-size:.95rem;color:var(--copy)}
  .tg,.dc,.hc{display:grid;gap:.26rem}
  .tb{display:flex;justify-content:space-between;padding:.45rem .56rem;border:1px solid var(--ln);border-radius:2px;background:var(--bg);color:var(--ink);font:600 .82rem/1.15 inherit;cursor:pointer}
  .tb.on{background:var(--acc);border-color:var(--acc);color:oklch(.12 .012 220)}
  .dc{gap:.18rem;font-size:.7rem;color:var(--copy)}
  input{width:100%;accent-color:var(--acc)}
  .hg{margin-top:auto;padding-top:.58rem;border-top:1px solid var(--ln);display:grid;grid-template-columns:1fr 1fr;gap:.4rem}
  .hc{gap:.08rem;font-size:.66rem;color:var(--acc)}
  .hc strong{font-size:.82rem;color:var(--ink);font-variant-numeric:tabular-nums}
  .by{position:relative;min-height:26rem;overflow:hidden}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.gr{grid-template-columns:1fr}.rl{border-right:0;border-bottom:1px solid var(--ln)}.by{min-height:22rem}}
</style>"""
    return _make_row("v9_dwg_09_uppsala_piezo_resonator", prompt, think, code)


# =============================================================================
# 10. Southern Ocean Acoustics · Hobart — SOFAR Waveguide Stage (Three.js T3)
# =============================================================================
def build_10_hobart_sofar_waveguide() -> dict[str, Any]:
    prompt = (
        "Build a 3D deep-ocean SOFAR acoustic waveguide stage for Southern Ocean Acoustics Lab in Hobart "
        "using Svelte 5.60 + Three.js + Native Modern CSS. Render a curved thermocline sound-channel surface "
        "with a custom GLSL `ShaderMaterial` and a refracted acoustic eigenray arc (`TorusGeometry`) inside "
        "`{@attach stageAttach}` (`Attachment<HTMLCanvasElement>`) with `MediaQuery('(prefers-reduced-motion: reduce)')`. "
        "Keep channel profile presets and source depth decoupled via a plain ref + `$effect` and fully dispose "
        "all GPU buffers and WebGL context on unmount. Use deep Southern Ocean OKLCH dark cards (`oklch(0.138 ...)`), "
        "bright body copy (APCA >= 75), sonar aquamarine accents, <=2px corners, Fraunces Variable display, "
        "Rethink Sans body, and JetBrains Mono metrics."
    )
    think = (
        "Hobart SOFAR waveguide: 3-band dark layout (`oklch(.138 .02 230)` cards, `oklch(.92 .008 195)` copy -> APCA > 85) "
        "with Three.js `{@attach stageAttach}` thermocline `ShaderMaterial` + eigenray arc; full disposal + `forceContextLoss()`."
    )
    code = r"""<script lang="ts">
  import * as THREE from 'three';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const DUCTS = [['pol', 'Polar Duct', 320, 1458, 1.8, [0.32, 0.86, 0.94]], ['sub', 'Subantarctic', 780, 1474, 1.35, [0.28, 0.88, 0.72]], ['dep', 'Deep SOFAR', 1240, 1486, 0.95, [0.56, 0.84, 0.98]]] as const;
  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(1), depth = $state(800), mr = $state.raw({ arr: 101.8, loss: 74.2 });
  const cur = $derived(DUCTS[idx]);

  const sf = { wk: 1.35, dn: 0.5, rgb: [0.28, 0.88, 0.72] as readonly [number, number, number], px: 0, once: null as (() => void) | null };
  $effect(() => { const d = DUCTS[idx]; sf.wk = d[4]; sf.dn = (depth - 200) / 1400; sf.rgb = d[5]; sf.once?.(); });

  const stageAttach: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement; if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true }); } catch { return; }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    const isRed = reduced.current, scene = new THREE.Scene(); scene.background = new THREE.Color(0x07111a);
    const cam = new THREE.PerspectiveCamera(42, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 90);

    const uT = { value: 0 }, uK = { value: 1.35 }, uD = { value: 0.5 }, uC = { value: new THREE.Vector3(...sf.rgb) };
    const dGeo = new THREE.PlaneGeometry(14, 7.4, 68, 34); dGeo.rotateX(-Math.PI / 2.2);
    const duct = new THREE.Mesh(dGeo, new THREE.ShaderMaterial({
      side: THREE.DoubleSide, uniforms: { uT, uK, uD, uC },
      vertexShader: `uniform float uT,uK,uD;varying vec2 vU;varying float vA;void main(){vU=uv;vec3 p=position;float e=exp(-pow((vU.y-.5)*2.2,2.)),w=sin(p.x*1.25*uK-uT*2.8+uD*3.1)*cos(p.z*.85-uT);p.y+=w*(.58*e+.18);vA=w*e;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}`,
      fragmentShader: `uniform float uT;uniform vec3 uC;varying vec2 vU;varying float vA;void main(){float ct=smoothstep(.42,.49,abs(fract(vU.x*22.-uT*.25)-.5)),cs=smoothstep(-.25,.72,vA);gl_FragColor=vec4(mix(vec3(.03,.09,.15),uC*.78,cs)+vec3(.9,.98,.97)*pow(cs,2.5)*.55+uC*ct*.28,1.);}`
    })); duct.position.y = -0.35;
    const ray = new THREE.Mesh(new THREE.TorusGeometry(2.8, 0.055, 8, 48, Math.PI), new THREE.MeshBasicMaterial({ color: 0x7df2d8 })); ray.position.y = 0.2;
    scene.add(duct, ray);

    let rafId = 0; const t0 = performance.now();
    const tick = (now: number) => {
      const t = isRed ? 2.3 : (now - t0) * 0.001;
      uT.value = t; uK.value = sf.wk; uD.value = sf.dn; uC.value.set(...sf.rgb);
      ray.position.y = Math.sin(t * 1.5) * 0.24 + (0.5 - sf.dn) * 0.6;
      cam.position.set(Math.sin(t * 0.34) * 1.4 + sf.px * 2, 3.2, 7.2); cam.lookAt(0, 0.1, 0);
      renderer.render(scene, cam); if (!isRed) rafId = requestAnimationFrame(tick);
    };
    const fit = () => { const w = host.clientWidth || 1, h = host.clientHeight || 1; cam.aspect = w / h; cam.updateProjectionMatrix(); renderer.setSize(w, h, false); if (isRed) tick(t0); };
    sf.once = isRed ? () => tick(t0) : null;
    const ro = new ResizeObserver(fit); ro.observe(host); fit(); tick(t0);
    return () => {
      cancelAnimationFrame(rafId); ro.disconnect(); sf.once = null;
      scene.traverse((o) => { if (o instanceof THREE.Mesh) { o.geometry.dispose(); (o.material as THREE.Material).dispose(); } });
      renderer.dispose(); renderer.forceContextLoss();
    };
  };
</script>

{#snippet mc(k: string, v: string)}<div class="mc"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<div class="sh">
  <header class="hd">
    <div class="hc"><span class="tg">SOUTHERN OCEAN · HOBART</span><h1>SOFAR Acoustic Waveguide</h1><p>Eigenray refraction along the Tasman thermocline sound minimum.</p></div>
    <div class="ct">
      <div class="db" role="group" aria-label="Channel">{#each DUCTS as d, i (d[0])}<button type="button" class={['bt', idx === i && 'on']} aria-pressed={idx === i} onclick={() => { idx = i; mr = { arr: +(150000 / d[3]).toFixed(1), loss: +(68.5 + i * 3.1).toFixed(1) }; }}>{d[1]}</button>{/each}</div>
      <label class="dc">DEPTH {depth}m<input type="range" min="200" max="1600" step="40" bind:value={depth} /></label>
    </div>
  </header>
  <main class="vp" onpointermove={(e) => { sf.px = e.clientX / (innerWidth || 1) - 0.5; sf.once?.(); }}><canvas class="gl" {@attach stageAttach} aria-label="SOFAR waveguide"></canvas></main>
  <footer class="ft">{@render mc('AXIS', `${cur[2]}m`)}{@render mc('SPEED', `${cur[3]}m/s`)}{@render mc('ARR', `${mr.arr}s`)}{@render mc('LOSS', `${mr.loss}dB`)}</footer>
</div>

<style>
  :global(:root){--bg:oklch(.105 .02 232);--pn:oklch(.138 .02 230);--ink:oklch(.97 .008 195);--copy:oklch(.92 .008 195);--acc:oklch(.79 .12 182);--ln:oklch(.3 .028 228)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .sh{min-height:100svh;max-width:86rem;margin:0 auto;padding:.8rem;box-sizing:border-box;display:grid;grid-template-rows:auto minmax(25rem,1fr) auto;gap:.6rem}
  .hd,.vp,.ft{border:1px solid var(--ln);border-radius:2px}
  .hd,.ft{background:var(--pn);padding:.8rem .95rem}
  .hd{border-top:2px solid var(--acc);display:grid;grid-template-columns:1.35fr 1fr;gap:.75rem;align-items:end}
  .tg,.dc,.mc{font-family:'JetBrains Mono Variable',monospace}
  .tg{display:block;font-size:.69rem;color:var(--acc);margin-bottom:.14rem}
  h1{margin:0 0 .16rem;font:600 clamp(2.25rem,3.6vw,3rem)/1.02 'Fraunces Variable',serif}
  .hc p{margin:0;font-size:.95rem;color:var(--copy)}
  .ct,.dc,.mc{display:grid;gap:.22rem}
  .db{display:grid;grid-template-columns:repeat(3,1fr);gap:.26rem}
  .bt{padding:.4rem;border:1px solid var(--ln);border-radius:1px;background:var(--bg);color:var(--ink);font:600 .76rem/1.1 inherit;cursor:pointer}
  .bt.on{background:var(--acc);border-color:var(--acc);color:oklch(.11 .02 232)}
  .dc{font-size:.7rem;color:var(--copy)}
  input{width:100%;accent-color:var(--acc)}
  .vp{position:relative;min-height:25rem;overflow:hidden}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  .ft{display:grid;grid-template-columns:repeat(4,1fr);gap:.45rem;padding:.52rem .95rem}
  .mc{gap:.06rem;font-size:.68rem;color:var(--acc)}
  .mc strong{font-size:.84rem;color:var(--ink);font-variant-numeric:tabular-nums}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:820px){.hd,.db{grid-template-columns:1fr}.ft{grid-template-columns:1fr 1fr}}
</style>"""
    return _make_row("v9_dwg_10_hobart_sofar_waveguide", prompt, think, code)


def build_all_rows() -> list[dict[str, Any]]:
    return [
        # 5x Dark-Mode OGL WebGL2 Shaders (T3)
        build_01_dresden_ferrofluid_spires(),
        build_02_falkland_abyssal_plume(),
        build_03_bordeaux_schlieren_shock(),
        build_04_sapporo_hoarfrost_dendrites(),
        build_05_cadiz_ionosphere_scatter(),
        # 5x Dark-Mode Three.js 0.187.0 + Custom GLSL ShaderMaterial Stages (T3)
        build_06_oberpfaffenhofen_diffraction(),
        build_07_karlsruhe_stellarator_flux(),
        build_08_toulouse_orbital_interferometer(),
        build_09_uppsala_piezo_resonator(),
        build_10_hobart_sofar_waveguide(),
    ]


def _audit_contract(row: dict[str, Any], svelte_code: str) -> list[str]:
    rid = str(row["id"])
    errs: list[str] = []
    if "{@attach " not in svelte_code:
        errs.append("missing_attach_directive")
    if "from 'svelte/attachments'" not in svelte_code:
        errs.append("missing_svelte_attachments_import")
    if "MediaQuery" not in svelte_code or "from 'svelte/reactivity'" not in svelte_code:
        errs.append("missing_MediaQuery")
    if "Attachment<HTMLCanvasElement>" not in svelte_code:
        errs.append("missing_canvas_attachment_type")
    if "$state.raw" not in svelte_code:
        errs.append("missing_state_raw")
    if "{#snippet " not in svelte_code or "{@render " not in svelte_code:
        errs.append("missing_snippet_render")

    style_m = re.search(r"<style[^>]*>(.*?)</style>", svelte_code, re.S | re.I)
    if not style_m:
        errs.append("missing_style_block")
    else:
        css = style_m.group(1)
        if "oklch(" not in css:
            errs.append("missing_oklch_in_style")
        if re.search(r"#[0-9a-fA-F]{3,8}\b", css):
            errs.append("hex_color_in_style")
        if "backdrop-filter" in css:
            errs.append("forbidden_backdrop_filter")
        for m in re.finditer(r"border-radius\s*:\s*([0-9.]+)(px|rem|%)", css, re.I):
            val = float(m.group(1))
            unit = m.group(2).lower()
            if (unit == "px" and val > 2.0) or (unit == "rem" and val > 0.125) or (unit == "%" and val > 0):
                errs.append(f"radius_exceeds_2px:{val}{unit}")
        no_rm = re.sub(
            r"@media\s*\([^)]*prefers-reduced-motion[^)]*\)\s*\{(?:[^{}]*|\{[^{}]*\})*\}",
            "",
            css,
            flags=re.S,
        )
        if "!important" in no_rm:
            errs.append("important_outside_reduced_motion")

    if "from 'ogl'" in svelte_code:
        for req in ("{@attach glAttach}", "renderer.setSize(", "new Triangle(", "new Program(", "new Mesh(", "ResizeObserver", "WEBGL_lose_context"):
            if req not in svelte_code:
                errs.append(f"ogl_missing:{req}")
        for bad in (".dispose(", ".destroy(", "renderer.resize(", "gl.resize("):
            if bad in svelte_code:
                errs.append(f"ogl_forbidden:{bad}")
    elif "from 'three'" in svelte_code:
        for req in ("{@attach stageAttach}", "THREE.ShaderMaterial", "ResizeObserver", "renderer.dispose()", "renderer.forceContextLoss()"):
            if req not in svelte_code:
                errs.append(f"three_missing:{req}")
    else:
        errs.append("unknown_webgl_engine")

    return [f"{rid}:{e}" for e in errs]


def _check_svelte_compiler(rows: list[dict[str, Any]]) -> list[str]:
    payload = [
        {"id": r["id"], "code": extract_files_from_row(r)["src/App.svelte"]}
        for r in rows
    ]
    in_p = Path("/tmp/v9_pack_dwg_compiler_in.json")
    in_p.write_text(json.dumps(payload), encoding="utf-8")
    js = f"""
import fs from 'node:fs';
import {{ compile }} from '{SVELTE_COMPILER_JS}';
const items = JSON.parse(fs.readFileSync('{in_p}', 'utf8'));
const errs = [];
for (const it of items) {{
  try {{
    const res = compile(it.code, {{ filename: 'App.svelte', runes: true }});
    if (res.warnings && res.warnings.length > 0) {{
      errs.push(`${{it.id}}:warnings=${{res.warnings.map((w) => w.code + ':' + w.message).join(' | ')}}`);
    }}
  }} catch (e) {{
    errs.push(`${{it.id}}:compile_error=${{String(e)}}`);
  }}
}}
console.log(JSON.stringify(errs));
"""
    cp = subprocess.run([NODE24, "--input-type=module", "-e", js], capture_output=True, text=True, timeout=60)
    in_p.unlink(missing_ok=True)
    if cp.returncode != 0:
        return [f"compiler_runner_failed:{cp.stderr[-400:]}"]
    return json.loads(cp.stdout.strip() or "[]")


def _verify_worker(item: tuple[str, dict[str, str], str]) -> dict[str, Any]:
    rid, files, kind = item
    from visual_kinematics_verifier import verify_candidate

    res = verify_candidate(files, aesthetic_world=VERIFIER_WORLD, motion_tier="T3")
    rt = res.get("runtime") or {}
    hygiene = res.get("hygiene") or {}
    static_checks = res.get("static_checks") or {}
    return {
        "id": rid,
        "kind": kind,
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
    print(f"[pack_dark_webgl_bulletproof] Built {len(rows)} Dark-Mode T3 WebGL apps (5 OGL + 5 Three.js)", flush=True)

    # 1. Policy, forbidden-city, and strict contract audit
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
        contract_errs = _audit_contract(r, files.get("src/App.svelte", ""))
        if contract_errs:
            print("CONTRACT FAIL:", contract_errs, flush=True)
            return 1

    # 2. Zero svelte@5.60.2 compiler errors and warnings (runes: true)
    comp_errs = _check_svelte_compiler(rows)
    print(f"[pack_dark_webgl_bulletproof] svelte/compiler (runes:true): {len(rows) - len(comp_errs)}/{len(rows)} 0-warning clean", flush=True)
    if comp_errs:
        for ce in comp_errs:
            print("  COMPILER WARN/ERR:", ce, flush=True)
        return 1

    # 3. Benchmark leakage firewall
    fw = LeakageFirewall(BENCHMARK_PATHS)
    leak_rep = fw.check_corpus(rows, check_intra_clones=True)
    print(
        f"[pack_dark_webgl_bulletproof] LeakageFirewall: passed={leak_rep['passed']} "
        f"leaks={len(leak_rep['leaks'])} entity_leaks={len(leak_rep['entity_leaks'])} "
        f"intra_clones={len(leak_rep['clones'])}",
        flush=True,
    )
    if not leak_rep["passed"]:
        print("LEAKAGE DETAIL:", json.dumps(leak_rep, indent=2), flush=True)
        return 1

    # 4. 5-shingle alpha-renamed Jaccard diversity (<0.45 pairwise AND vs ALL existing packs)
    dedup, dstats = cluster_dedup_rows(rows, threshold=0.45, max_per_cluster=1)
    sigs = [(r["id"], row_code_signature(r)) for r in rows]
    max_pair = (0.0, "", "")
    for i in range(len(sigs)):
        for j in range(i + 1, len(sigs)):
            sim = shingle_jaccard(sigs[i][1], sigs[j][1])
            if sim > max_pair[0]:
                max_pair = (sim, sigs[i][0], sigs[j][0])
    print(
        f"[pack_dark_webgl_bulletproof] Standalone dedup (<0.45): {dstats} | "
        f"max_pair={max_pair[0]:.4f} ({max_pair[1]} vs {max_pair[2]})",
        flush=True,
    )
    if len(dedup) != len(rows) or dstats["clone_ratio"] != 1.0 or max_pair[0] >= 0.45:
        print("STANDALONE SHINGLE DIVERSITY FAIL!", flush=True)
        return 1

    existing_rows: list[dict[str, Any]] = []
    for pth in EXISTING_PACK_PATHS:
        existing_rows.extend(_load_jsonl(pth))
    ex_sigs = [(str(r.get("id", "")), row_code_signature(r)) for r in existing_rows]
    max_vs_ex = (0.0, "", "")
    for rid, s in sigs:
        for eid, es in ex_sigs:
            sim = shingle_jaccard(s, es)
            if sim > max_vs_ex[0]:
                max_vs_ex = (sim, rid, eid)
    combined = existing_rows + rows
    comb_dedup, comb_stats = cluster_dedup_rows(combined, threshold=0.70, max_per_cluster=1)
    print(
        f"[pack_dark_webgl_bulletproof] Cross-pack Jaccard vs {len(existing_rows)} existing rows: "
        f"max_sim={max_vs_ex[0]:.4f} ({max_vs_ex[1]} vs {max_vs_ex[2]}) | comb_clone_ratio={comb_stats['clone_ratio']}",
        flush=True,
    )
    if max_vs_ex[0] >= 0.45 or len(comb_dedup) != len(combined) or comb_stats["clone_ratio"] != 1.0:
        print("CROSS-PACK DIVERSITY FAIL!", flush=True)
        return 1

    # 5. Exact Qwen3.8 supervised token count check (1,800-2,700 tokens)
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
    print(f"[pack_dark_webgl_bulletproof] Qwen3.8 supervised tokens: min={min_sup} max={max_sup}", flush=True)
    for rid, c in tok_counts:
        flag = " [OUT]" if c < 1800 or c > 2700 else ""
        print(f"  [TOK] {rid}: {c}{flag}", flush=True)
    if max_sup > 2700 or min_sup < 1800:
        print(f"TOKEN BUDGET OUT OF RANGE: min={min_sup} max={max_sup} (target 1800-2700)", flush=True)
        return 1

    # 6. Real @sveltejs/mcp svelte-autofixer check (10/10 0-issue clean)
    items = [
        {"id": r["id"], "filename": "App.svelte", "code": extract_files_from_row(r)["src/App.svelte"]}
        for r in rows
    ]
    in_p = Path("/tmp/v9_pack_dwg_af_in.json")
    out_p = Path("/tmp/v9_pack_dwg_af_out.json")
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
        f"[pack_dark_webgl_bulletproof] @sveltejs/mcp svelte-autofixer: "
        f"{len(items) - len(bad_af)}/{len(items)} 0-issue clean, "
        f"{len(items) - len(sugg_af)}/{len(items)} 0-suggestion clean",
        flush=True,
    )
    if bad_af:
        for b in bad_af:
            print("  AF ISSUE:", b["id"], b["issues"], flush=True)
        return 1

    # 7. 100% LIVE verify_candidate on all 10 apps (2 Chromium workers)
    jobs = []
    for r in rows:
        files = extract_files_from_row(r)
        kind = "ogl" if "from 'ogl'" in files["src/App.svelte"] else "three"
        jobs.append((r["id"], files, kind))
    print(f"[pack_dark_webgl_bulletproof] Running LIVE verify_candidate ({VERIFIER_WORLD}, T3) on {len(jobs)} apps...", flush=True)
    v_res: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        futs = [pool.submit(_verify_worker, j) for j in jobs]
        for fut in as_completed(futs):
            rec = fut.result()
            v_res.append(rec)
            apca_b = rec["apca_body"]
            apca_s = f"{apca_b:.1f}" if isinstance(apca_b, (int, float)) else "None"
            print(
                f"  [{'PASS' if rec['passed'] else 'FAIL'}] {rec['id']} ({rec['kind']}) "
                f"apca_b={apca_s} dt={rec['delta_time']:.4f} dp={rec['delta_pointer']:.4f} "
                f"rm={rec['reduced_motion_delta']:.4f} cov={rec['min_canvas_host_coverage']:.2f} "
                f"nb={rec['min_canvas_non_blank']:.3f} raf={rec['leaked_rafs']} gl={rec['leaked_webgl']} "
                f"{rec['failure_reasons']}",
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
    bad_apca = [x for x in v_res if not isinstance(x["apca_body"], (int, float)) or float(x["apca_body"]) < 75.0]
    bad_cov = [x for x in v_res if float(x["min_canvas_host_coverage"]) < 0.95 or float(x["min_canvas_non_blank"]) < 0.08]
    bad_motion = [x for x in v_res if float(x["delta_time"]) < 0.025 or float(x["reduced_motion_delta"]) != 0.0]

    print(
        f"[pack_dark_webgl_bulletproof] Summary: pass={len(v_res) - len(failed)}/{len(v_res)} "
        f"| static_ok={len(v_res) - len(bad_static)}/{len(v_res)} "
        f"| apca>=75={len(v_res) - len(bad_apca)}/{len(v_res)} "
        f"| canvas_ok={len(v_res) - len(bad_cov)}/{len(v_res)} "
        f"| motion_rm_ok={len(v_res) - len(bad_motion)}/{len(v_res)} "
        f"| zero_leaks_hygiene={len(v_res) - len(bad_leak)}/{len(v_res)} "
        f"in {time.perf_counter() - t0:.1f}s",
        flush=True,
    )
    if failed or bad_static or bad_leak or bad_apca or bad_cov or bad_motion:
        if bad_apca:
            print("BAD APCA (<75):", [(x["id"], x["apca_body"]) for x in bad_apca], flush=True)
        if bad_cov:
            print("BAD CANVAS:", [(x["id"], x["min_canvas_host_coverage"], x["min_canvas_non_blank"]) for x in bad_cov], flush=True)
        if bad_motion:
            print("BAD MOTION/RM:", [(x["id"], x["delta_time"], x["reduced_motion_delta"]) for x in bad_motion], flush=True)
        return 1

    write_jsonl(OUT_PATH, rows)
    print(f"[pack_dark_webgl_bulletproof] CERTIFIED & WROTE {len(rows)} rows -> {OUT_PATH}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
