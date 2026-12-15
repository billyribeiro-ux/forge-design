#!/usr/bin/env python3
"""Author & 100% live-verify Forge-Design-27B v9 Idiomatic Svelte 5.60 {@attach} + MediaQuery Pack.

Outputs `/Users/billyribeiro/forge-design-27b/data/release_v9/staging/pack_attach_motion_ts7.jsonl`
containing 16 genuinely diverse, compact (~1,800-2,700 supervised tokens) single-file Svelte 5.60.2 +
TypeScript 7 (`svelte-check --tsgo`) apps built with `{@attach ...}`, `MediaQuery`, `$state.raw`,
and `{#snippet}` / `{@render}`:

  Group A — 4x T2/T3 OGL WebGL2 Shader Apps (`eval_bucket="motion_webgl"`):
    01. Observatório Astronómico de Coimbra — Armillary Meridian Wavefront     (T2, Dark)
    02. Cisterna Acustica di Matera         — Subterranean Karst Caustics      (T3, Daylight)
    03. Wajima Urushi Studio · Kanazawa     — Anisotropic Lacquer & Gold Veins (T3, Dark)
    04. Instytut Bursztynu · Gdańsk         — Birefringent Amber Polarimetry   (T2, Dark)

  Group B — 4x T3 Three.js 0.187.0 + Custom GLSL Apps (`eval_bucket="motion_webgl"`):
    05. Schiffbau Hydrodynamik · Kiel       — Hydrofoil Kelvin Wake Surface    (T3, Dark)
    06. Cava Fantiscritti · Carrara         — Calcite Vein Marble Monolith     (T3, Daylight)
    07. Saline Conti Vecchi · Cagliari      — Halophilic Crystal Point Lattice (T3, Dark)
    08. Mostné Laboratórium · Bratislava    — Cable-Stayed Harmonic Truss      (T3, Dark)

  Group C — 4x T1/T2 GSAP + Lenis Editorial Apps (`eval_bucket="motion_webgl"`):
    09. Taller Damasquinado · Toledo        — Steel-and-Gold Inlay Monograph   (T1, Dark)
    10. Takon Paperitehdas · Tampere        — Fourdrinier Calender Journal     (T2, Daylight)
    11. Archivo Dolménico · Antequera       — Solstice Megalithic Atlas        (T1, Daylight)
    12. Tähetorn Meridian Archive · Tartu   — Struve Arc Triangulation Almanac (T2, Dark)

  Group D — 4x T0 Enterprise lightweight-charts@5.4.0 Apps (`eval_bucket="enterprise_editorial"`):
    13. Bałtycki Terminal · Gdynia          — Container Slot Index & Quay Desk (T0, Daylight)
    14. Tiroler Wasserkraft · Innsbruck     — Alpine Pumped-Storage OHLC Desk  (T0, Dark)
    15. Laboratório Fotónica · Braga        — Silicon Wafer Yield Baseline     (T0, Daylight)
    16. Scotia HVDC Control · Halifax       — Subsea Intertie Load Console     (T0, Dark)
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
OUT_PATH = STAGING_DIR / "pack_attach_motion_ts7.jsonl"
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
    tier: str,
    eval_bucket: str,
    prompt: str,
    think: str,
    svelte_code: str,
) -> dict[str, Any]:
    return {
        "id": rid,
        "source": "v9_compact_ts7_mastery",
        "eval_bucket": eval_bucket,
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
# 01. Observatório Astronómico de Coimbra — Armillary Meridian Wavefront (OGL T2)
# =============================================================================
def build_01_coimbra_astrolabe_optics() -> dict[str, Any]:
    prompt = (
        "Build a T2 armillary meridian wavefront observatory for Observatório Astronómico de Coimbra "
        "in Svelte 5.60 + TypeScript 7 + OGL WebGL2. Use idiomatic `{@attach canvasAttach}` with "
        "`Attachment<HTMLCanvasElement>`, `MediaQuery('(prefers-reduced-motion: reduce)')`, `$state.raw` "
        "for live ephemeris readings, and `{#snippet}`/`{@render}` for instrument badges. Style with deep "
        "indigo-nocturne and burnished brass OKLCH tokens (<=2px corners, zero blur), Fraunces Variable "
        "display, Rethink Sans Variable copy, and JetBrains Mono Variable coordinates. Keep WebGL setup "
        "decoupled from UI state so epoch preset switching updates shader uniforms without context rebuilds."
    )
    think = (
        "Coimbra Meridian Observatory: indigo/brass OKLCH (`<=2px`, Fraunces/Rethink Sans/JetBrains Mono). "
        "Mount OGL via `{@attach canvasAttach}` + `MediaQuery`, sync epoch/gain through plain bridge + `$effect`, "
        "keep ephemeris in `$state.raw`, render footer via `{#snippet}`, resize via `renderer.setSize`, lose context on teardown."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const EP = { sol: ['June Solstice', 23.44, 7, 0.41, [0.91, 0.72, 0.34]], eq: ['Vernal Equinox', 0, 5, 0.08, [0.76, 0.84, 0.94]], per: ['Perihelion', -22.8, 9, -0.37, [0.94, 0.56, 0.34]] } as const;
  type Key = keyof typeof EP;
  const KEYS: readonly Key[] = ['sol', 'eq', 'per'];

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let epoch = $state<Key>('sol');
  let gain = $state(1.25);
  let eph = $state.raw({ ra: '14h 22m', alt: 61.4, ph: 0.84 });
  const cur = $derived(EP[epoch]);

  const br = { ord: 7, tlt: 0.41, gn: 1.25, tn: [0.91, 0.72, 0.34] as readonly [number, number, number], px: 0.52, py: 0.48, draw: null as (() => void) | null };
  $effect(() => { const s = EP[epoch]; br.ord = s[2]; br.tlt = s[3]; br.tn = s[4]; br.gn = gain; br.draw?.(); });

  const canvasAttach: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement; if (!host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ canvas, dpr: Math.min(devicePixelRatio || 1, 2), alpha: false, antialias: true }); } catch { return; }
    const gl = renderer.gl, isRed = reduced.current;
    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uT,uO,uL,uG;uniform vec2 uR,uP;uniform vec3 uC;varying vec2 vUv;
void main(){vec2 a=vec2(uR.x/max(uR.y,1.),1.),q=(vUv-.5)*a*2.2,m=(uP-.5)*a*2.2;float r=length(q),ag=atan(q.y,q.x)+uL,d=length(q-m);
float f=clamp(.5+.36*sin(r*14.-uT*2.1+cos(ag*uO+uT*.85)*uG)+.32*exp(-d*2.4)*sin(d*18.-uT*2.6),0.,1.);
float mr=smoothstep(.96,.995,abs(cos(ag*6.+uT*.22)))*smoothstep(1.35,.15,r),rg=smoothstep(.88,.99,abs(sin(r*9.5-uT*.7)));
gl_FragColor=vec4(mix(vec3(.04,.06,.11),vec3(.13,.19,.31),f)+uC*(rg*.34+mr*.48+smoothstep(.65,.98,f)*.38)+vec3(.96,.91,.82)*exp(-abs(d-.22)*30.)*.65,1.);}`;
    const program = new Program(gl, { vertex, fragment, uniforms: { uT: { value: 0 }, uO: { value: 7 }, uL: { value: 0.41 }, uG: { value: 1.25 }, uR: { value: [1, 1] }, uP: { value: [0.52, 0.48] }, uC: { value: [0.91, 0.72, 0.34] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    let raf = 0; const t0 = performance.now();
    const draw = (now: number) => {
      const u = program.uniforms;
      u.uT.value = isRed ? 2.4 : (now - t0) * 0.001; u.uO.value = br.ord; u.uL.value = br.tlt; u.uG.value = br.gn; u.uP.value = [br.px, br.py]; u.uC.value = [...br.tn];
      renderer.render({ scene: mesh });
      if (!isRed) raf = requestAnimationFrame(draw);
    };
    const sync = () => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uR.value = [w, h]; if (isRed) draw(t0); };
    br.draw = isRed ? () => draw(t0) : null;
    sync(); const ro = new ResizeObserver(sync); ro.observe(host); draw(t0);
    return () => { cancelAnimationFrame(raf); ro.disconnect(); br.draw = null; gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  };
  function onMove(ev: PointerEvent) {
    const r = (ev.currentTarget as HTMLElement).getBoundingClientRect(); if (!r.width || !r.height) return;
    br.px = Math.max(0, Math.min(1, (ev.clientX - r.left) / r.width)); br.py = Math.max(0, Math.min(1, 1 - (ev.clientY - r.top) / r.height));
    eph = { ra: `${Math.floor(10 + br.px * 12)}h ${Math.floor(br.py * 59)}m`, alt: +(24 + br.py * 62).toFixed(1), ph: +(0.4 + 0.55 * Math.abs(Math.sin(br.px * 3.14))).toFixed(2) };
    br.draw?.();
  }
</script>

{#snippet badge(k: string, v: string)}<div class="st"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<main class="obs" onpointermove={onMove}>
  <header class="top">
    <div><span class="ky">OBSERVATÓRIO DE COIMBRA</span><h1>Armillary Meridian Wavefront</h1><p class="ld">Polar harmonic interference calibrated to Santa Clara meridian circles.</p></div>
    <div class="ct">
      <div class="md" role="group" aria-label="Epoch">{#each KEYS as id (id)}<button type="button" aria-pressed={epoch === id} class={['tb', epoch === id && 'on']} onclick={() => (epoch = id)}>{EP[id][0]}</button>{/each}</div>
      <label class="rg">GAIN {gain.toFixed(2)}×<input type="range" min="0.5" max="2.2" step="0.05" bind:value={gain} /></label>
    </div>
  </header>
  <section class="vp"><canvas class="gl" {@attach canvasAttach} aria-label="Armillary meridian shader"></canvas></section>
  <footer class="ft" aria-label="Ephemeris">{@render badge('EPOCH', cur[0])}{@render badge('DECL', `${cur[1]}°`)}{@render badge('RA', eph.ra)}{@render badge('ALT', `${eph.alt}°`)}</footer>
</main>

<style>
  :global(:root){--bg:oklch(.13 .022 258);--sf:oklch(.17 .024 256);--ink:oklch(.955 .012 86);--mut:oklch(.84 .018 84);--acc:oklch(.79 .13 82);--ln:oklch(.32 .03 252)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .obs{min-height:100svh;max-width:84rem;margin:0 auto;padding:.9rem;box-sizing:border-box;display:grid;grid-template-rows:auto minmax(22rem,1fr) auto;gap:.7rem}
  .top,.ft,.vp{border:1px solid var(--ln);border-radius:2px}
  .top,.ft{background:var(--sf)}
  .top{display:grid;grid-template-columns:1.3fr 1fr;gap:.85rem;align-items:end;padding:.85rem;border-top:2px solid var(--acc)}
  .ky,.rg,.st{font-family:'JetBrains Mono Variable',monospace;font-size:.7rem;color:var(--mut)}
  .ky{display:block;color:var(--acc);margin-bottom:.14rem}
  h1{margin:0 0 .18rem;font:600 clamp(2.3rem,3.8vw,3rem)/1.02 'Fraunces Variable',serif}
  .ld{margin:0;font-size:.94rem;color:var(--mut)}
  .ct,.rg,.st{display:grid;gap:.3rem}
  .md{display:grid;grid-template-columns:repeat(3,1fr);gap:.3rem}
  .tb{padding:.42rem;border:1px solid var(--ln);border-radius:1px;background:var(--bg);color:var(--ink);font:600 .78rem/1.1 inherit;cursor:pointer}
  .tb.on{background:var(--acc);border-color:var(--acc);color:oklch(.14 .02 258)}
  input{width:100%;accent-color:var(--acc)}
  .vp{position:relative;overflow:hidden;min-height:22rem}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  .ft{display:grid;grid-template-columns:repeat(4,1fr);gap:.45rem;padding:.55rem .85rem}
  .st strong{font-size:.84rem;color:var(--ink);font-variant-numeric:tabular-nums}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.top,.md{grid-template-columns:1fr}.ft{grid-template-columns:1fr 1fr}}
</style>"""
    return _make_row("v9_attach_01_coimbra_astrolabe_optics", "T2", "motion_webgl", prompt, think, code)


# =============================================================================
# 02. Cisterna Acustica di Matera — Subterranean Karst Caustics (OGL T3 Daylight)
# =============================================================================
def build_02_matera_karst_acoustics() -> dict[str, Any]:
    prompt = (
        "Design a daylight T3 subterranean karst standing-wave caustic bench for Cisterna Acustica di Matera "
        "in Svelte 5.60 + TypeScript 7 + OGL WebGL2. Use `{@attach canvasAttach}` (`Attachment<HTMLCanvasElement>`), "
        "`MediaQuery('(prefers-reduced-motion: reduce)')`, `$state.raw` for modal frequency vectors, and "
        "`{#snippet}`/`{@render}` for chamber metrics. Style with warm travertine limestone and burnt-sienna "
        "OKLCH tokens (<=2px corners, zero blur), Cormorant Garamond 600 display, Plus Jakarta Sans Variable "
        "prose, and JetBrains Mono Variable acoustic figures. Mount an asymmetric left control rail beside a "
        "full-height WebGL2 resonant basin using custom `Geometry` and `Vec2` pointer focus."
    )
    think = (
        "Matera Karst Acoustics: daylight travertine/sienna OKLCH (`<=2px`, Cormorant Garamond 600/Plus Jakarta Sans/JetBrains Mono). "
        "Mount OGL via `{@attach canvasAttach}` + `MediaQuery` using custom `Geometry` & `Vec2`, sync controls via plain bridge + `$effect`, "
        "`$state.raw` modes, `{#snippet}` metric rows, and `WEBGL_lose_context`."
    )
    code = r"""<script lang="ts">
  import { Geometry, Mesh, Program, Renderer, Vec2 } from 'ogl';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const CH = [['pal', 'Palombaro', 15.2, 4.8, 118, [118, 236, 354]], ['grv', 'Gravina Vault', 9.6, 3.1, 164, [164, 328, 492]], ['hyp', 'Sasso Hypogeum', 18.8, 6.2, 92, [92, 184, 276]]] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let sel = $state(0);
  let damp = $state(0.55);
  let modes = $state.raw<readonly number[]>([118, 236, 354]);
  const ch = $derived(CH[sel]);

  const hd = { fq: 118, dp: 0.55, fc: new Vec2(0.45, 0.52), draw: null as (() => void) | null };
  function pick(i: number): void { sel = i; modes = CH[i][5]; }
  $effect(() => { hd.fq = CH[sel][4]; hd.dp = damp; hd.draw?.(); });

  const canvasAttach: Attachment<HTMLCanvasElement> = (canvas) => {
    const box = canvas.parentElement;
    if (!box) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ canvas, dpr: Math.min(devicePixelRatio || 1, 2), alpha: false, antialias: true }); } catch { return; }
    const gl = renderer.gl, isRed = reduced.current;

    const geometry = new Geometry(gl, { position: { size: 2, data: new Float32Array([-1, -1, 3, -1, -1, 3]) }, uv: { size: 2, data: new Float32Array([0, 0, 2, 0, 0, 2]) } });
    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uT,uF,uD;uniform vec2 uR,uC;varying vec2 vUv;
float sr(vec2 p,vec2 c,float k,float t){float d=length(p-c);return sin(d*k-t*2.4)*exp(-d*uD*1.15);}
void main(){
  vec2 a=vec2(uR.x/max(uR.y,1.),1.),p=(vUv-.5)*a*2.6,f=(uC-.5)*a*2.6;
  float k=8.5+uF*.06,s=sr(p,vec2(-.72,-.36),k,uT)+sr(p,vec2(.78,-.24),k*1.08,uT*1.12)+sr(p,vec2(.12,.68),k*.94,uT*.92)+sr(p,f,k*1.25,uT*1.35)*1.2;
  vec3 col=mix(mix(vec3(.95,.92,.86),vec3(.78,.56,.34),pow(clamp(.5+.28*s,0.,1.),1.8)*.72),vec3(.48,.22,.13),smoothstep(.64,.96,abs(s)*.42)*.78);
  gl_FragColor=vec4(mix(col,vec3(.19,.13,.1),smoothstep(.02,0.,.025-abs(length(p-f)-.24))*.5),1.);
}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uT: { value: 0 }, uF: { value: 118 }, uD: { value: 0.55 }, uR: { value: new Vec2(1, 1) }, uC: { value: hd.fc } } });
    const mesh = new Mesh(gl, { geometry, program });
    let raf = 0; const t0 = performance.now();

    const step = (now: number): void => {
      program.uniforms.uT.value = isRed ? 1.9 : (now - t0) * 0.001;
      program.uniforms.uF.value = hd.fq; program.uniforms.uD.value = hd.dp;
      renderer.render({ scene: mesh });
      if (!isRed) raf = requestAnimationFrame(step);
    };
    const resize = (): void => { const w = box.clientWidth || 1, h = box.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uR.value.set(w, h); if (isRed) step(t0); };
    const onPtr = (ev: PointerEvent): void => {
      const r = box.getBoundingClientRect(); if (!r.width || !r.height) return;
      hd.fc.set(Math.max(0, Math.min(1, (ev.clientX - r.left) / r.width)), Math.max(0, Math.min(1, 1 - (ev.clientY - r.top) / r.height)));
      if (isRed) step(t0);
    };

    hd.draw = isRed ? () => step(t0) : null;
    resize(); const ro = new ResizeObserver(resize); ro.observe(box); window.addEventListener('pointermove', onPtr, { passive: true }); step(t0);
    return () => { cancelAnimationFrame(raf); ro.disconnect(); window.removeEventListener('pointermove', onPtr); hd.draw = null; gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  };
</script>

{#snippet mcard(t: string, v: string)}<div class="mc"><span>{t}</span><strong>{v}</strong></div>{/snippet}

<div class="ly">
  <aside class="rl">
    <header class="hd"><span class="ey">CISTERNA ACUSTICA · MATERA</span><h1>Karst Resonance Basin</h1><p>Standing-wave pressure caustics across carved calcarenite cistern vaults.</p></header>
    <div class="st" role="radiogroup" aria-label="Cistern chamber">{#each CH as it, i (it[0])}<button type="button" role="radio" aria-checked={sel === i} class={['cb', sel === i && 'on']} onclick={() => pick(i)}><span>{it[1]}</span><small>{it[4]} Hz</small></button>{/each}</div>
    <label class="ct"><span>DAMPING {damp.toFixed(2)}</span><input type="range" min="0.2" max="1.1" step="0.05" bind:value={damp} /></label>
    <div class="mg">{@render mcard('DEPTH', `${ch[2]} m`)}{@render mcard('RT60', `${ch[3]} s`)}{@render mcard('MODES', modes.join('/'))}</div>
  </aside>
  <main class="bs"><canvas class="gl" {@attach canvasAttach} aria-label="Karst standing wave caustic field"></canvas></main>
</div>

<style>
  :global(:root){--bg:oklch(.962 .011 82);--pn:oklch(.935 .014 78);--ink:oklch(.18 .025 42);--mut:oklch(.36 .03 44);--acc:oklch(.45 .145 36);--ln:oklch(.79 .022 72)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  .ly{min-height:100svh;display:grid;grid-template-columns:minmax(17rem,19.5rem) minmax(0,1fr)}
  .rl{background:var(--pn);border-right:1px solid var(--ln);padding:1.15rem 1rem;display:flex;flex-direction:column;gap:.88rem;box-sizing:border-box}
  .ey,.cb small,.ct span,.mc{font-family:'JetBrains Mono Variable',monospace}
  .ey{display:block;font-size:.7rem;font-weight:600;color:var(--acc);margin-bottom:.2rem}
  h1{margin:0 0 .28rem;font:600 clamp(2.45rem,3.6vw,3.1rem)/.98 'Cormorant Garamond',serif}
  .hd p{margin:0;font-size:.94rem;line-height:1.48;color:var(--mut)}
  .st{display:grid;gap:.34rem}
  .cb{display:flex;justify-content:space-between;align-items:center;padding:.5rem .6rem;border:1px solid var(--ln);border-radius:2px;background:var(--bg);color:var(--ink);font:600 .84rem/1.2 inherit;cursor:pointer}
  .cb small{font-size:.72rem;color:var(--mut)}
  .cb.on{background:var(--acc);border-color:var(--acc);color:oklch(.98 .006 82)}
  .cb.on small{color:oklch(.94 .01 82)}
  .ct{display:grid;gap:.18rem;font-size:.72rem;color:var(--mut)}
  .ct input{width:100%;accent-color:var(--acc)}
  .mg{display:grid;gap:.38rem;margin-top:auto;padding-top:.7rem;border-top:1px solid var(--ln)}
  .mc{display:flex;justify-content:space-between;padding:.4rem .5rem;background:var(--bg);border:1px solid var(--ln);border-radius:1px;font-size:.7rem;color:var(--mut)}
  .mc strong{font-size:.78rem;color:var(--ink);font-variant-numeric:tabular-nums}
  .bs{position:relative;min-height:24rem;overflow:hidden}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  button:focus-visible,input:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:840px){.ly{grid-template-columns:1fr}.rl{border-right:0;border-bottom:1px solid var(--ln)}.bs{min-height:22rem}}
</style>"""
    return _make_row("v9_attach_02_matera_karst_acoustics", "T3", "motion_webgl", prompt, think, code)


# =============================================================================
# 03. Wajima Urushi Studio · Kanazawa — Anisotropic Lacquer Curl Veins (OGL T3)
# =============================================================================
def build_03_kanazawa_urushi_lacquer() -> dict[str, Any]:
    prompt = (
        "Create a T3 full-bleed WebGL2 lacquer shear and gold-leaf vein showcase for Wajima Urushi Studio in "
        "Kanazawa using Svelte 5.60 + TypeScript 7 + OGL. Use `{@attach canvasAttach}` (`Attachment<HTMLCanvasElement>`), "
        "`MediaQuery('(prefers-reduced-motion: reduce)')`, `$state.raw` for brush pass coordinates, and "
        "`{#snippet}`/`{@render}` for coat specifications. Pair urushi lacquer charcoal, cinnabar vermilion, and "
        "gold OKLCH tokens (<=2px corners, zero blur) with Instrument Serif 400 display, Rethink Sans Variable "
        "copy, and JetBrains Mono Variable readings. Place solid high-contrast editorial plaques over the live stage."
    )
    think = (
        "Wajima Urushi Studio (Kanazawa): full-bleed OGL lacquer shear under opaque urushi OKLCH plaques (`<=2px`, "
        "Instrument Serif 400/Rethink Sans/JetBrains Mono). Mount via `{@attach canvasAttach}` + `MediaQuery`, sync "
        "coat/shear via plain ref + `$effect`, `$state.raw` brush pass, `{#snippet}` specs, `WEBGL_lose_context`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const COATS = [['roiro', 'Kuro-Roiro', 72, 42, [0.07, 0.05, 0.05], [0.92, 0.74, 0.28]], ['shu', 'Shu-Urushi', 64, 38, [0.29, 0.06, 0.04], [0.96, 0.82, 0.42]], ['nashiji', 'Nashiji Gold', 96, 56, [0.14, 0.09, 0.05], [0.98, 0.66, 0.24]]] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(1);
  let shear = $state(1.35);
  let pass = $state.raw({ x: 50, y: 50, g: 94 });
  const coat = $derived(COATS[idx]);

  const rf = { b: [0.29, 0.06, 0.04] as readonly [number, number, number], v: [0.96, 0.82, 0.42] as readonly [number, number, number], sh: 1.35, px: 0.5, py: 0.5, draw: null as (() => void) | null };
  $effect(() => { const c = COATS[idx]; rf.b = c[4]; rf.v = c[5]; rf.sh = shear; rf.draw?.(); });

  const canvasAttach: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement;
    if (!host) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ canvas, dpr: Math.min(devicePixelRatio || 1, 2), alpha: false, antialias: true }); } catch { return; }
    const gl = renderer.gl, isRed = reduced.current;

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uT,uS;uniform vec2 uR,uP;uniform vec3 uB,uV;varying vec2 vUv;
float n2(vec2 p){return sin(p.x)*cos(p.y)+.5*sin(p.x*2.1-p.y*1.7);}
void main(){
  vec2 a=vec2(uR.x/max(uR.y,1.),1.),p=(vUv-.5)*a*3.1,m=(uP-.5)*a*3.1;
  float t=uT*.55; vec2 q=p+vec2(n2(p+vec2(t,-t*.7)),n2(p*1.4+vec2(-t*.8,t*1.1)))*.58*uS;
  float rg=exp(-abs(sin(q.x*3.4+cos(q.y*2.8-t*1.3)*1.8)+cos(length(q-m)*4.2-t*2.1)*.55)*6.5);
  float sh=pow(clamp(.5+.5*sin(q.y*4.8+q.x*1.9-t*1.4),0.,1.),3.),gr=fract(sin(dot(floor(vUv*uR*.35),vec2(12.99,78.23)))*43758.5);
  gl_FragColor=vec4(uB*(.72+.68*sh)+uV*(rg*.92+smoothstep(.92,.995,gr)*sh*.45)+vec3(.98,.46,.28)*exp(-length(p-m)*2.8)*.26,1.);
}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uT: { value: 0 }, uS: { value: 1.35 }, uR: { value: [1, 1] }, uP: { value: [0.5, 0.5] }, uB: { value: [0.29, 0.06, 0.04] }, uV: { value: [0.96, 0.82, 0.42] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    let raf = 0; const t0 = performance.now();

    const frame = (now: number) => {
      const u = program.uniforms;
      u.uT.value = isRed ? 3.1 : (now - t0) * 0.001; u.uS.value = rf.sh; u.uP.value = [rf.px, rf.py]; u.uB.value = [...rf.b]; u.uV.value = [...rf.v];
      renderer.render({ scene: mesh });
      if (!isRed) raf = requestAnimationFrame(frame);
    };
    const fit = () => { const w = host.clientWidth || 1, h = host.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uR.value = [w, h]; if (isRed) frame(t0); };
    rf.draw = isRed ? () => frame(t0) : null;
    fit(); const ro = new ResizeObserver(fit); ro.observe(host); frame(t0);
    return () => { cancelAnimationFrame(raf); ro.disconnect(); rf.draw = null; gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  };
  function onMove(ev: PointerEvent) {
    rf.px = Math.max(0, Math.min(1, ev.clientX / (innerWidth || 1))); rf.py = Math.max(0, Math.min(1, 1 - ev.clientY / (innerHeight || 1)));
    pass = { x: Math.round(rf.px * 100), y: Math.round(rf.py * 100), g: Math.round(88 + 10 * Math.sin(rf.px * 3.14)) };
    rf.draw?.();
  }
</script>

{#snippet specRow(k: string, v: string)}<div class="sr"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<main class="st" onpointermove={onMove}>
  <div class="bg"><canvas class="gl" {@attach canvasAttach} aria-label="Urushi lacquer flow"></canvas></div>
  <header class="pl hd"><span class="tg">WAJIMA URUSHI · KANAZAWA</span><h1>Lacquer & Gold Leaf</h1><p>Anisotropic tree-sap curing veins dusted with gold filings in a muro cabinet.</p></header>
  <section class="pl dk" aria-label="Coat controls">
    <div class="rw" role="group" aria-label="Finish">{#each COATS as it, i (it[0])}<button type="button" aria-pressed={idx === i} class={['pb', idx === i && 'on']} onclick={() => (idx = i)}>{it[1]}</button>{/each}</div>
    <label class="sl">SHEAR {shear.toFixed(2)}<input type="range" min="0.5" max="2.1" step="0.05" bind:value={shear} /></label>
    <div class="sp">{@render specRow('CURE', `${coat[2]}h`)}{@render specRow('DEPTH', `${coat[3]}µm`)}{@render specRow('PASS', `${pass.x},${pass.y} · ${pass.g}GU`)}</div>
  </section>
</main>

<style>
  :global(:root){--bg:oklch(.12 .015 24);--pn:oklch(.155 .016 26);--ink:oklch(.955 .012 78);--mut:oklch(.84 .018 76);--acc:oklch(.78 .14 78);--ln:oklch(.32 .024 32)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .st{position:relative;min-height:100svh;padding:1rem;box-sizing:border-box;display:flex;flex-direction:column;justify-content:space-between;gap:.85rem;overflow:hidden}
  .bg,.gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  .pl{position:relative;z-index:2;background:var(--pn);border:1px solid var(--ln);border-radius:2px;padding:.82rem .9rem}
  .hd{width:min(25rem,100%);border-left:3px solid oklch(.64 .19 28)}
  .tg,.sl,.sr{font-family:'JetBrains Mono Variable',monospace;font-size:.72rem;color:var(--mut)}
  .tg{display:block;color:var(--acc);margin-bottom:.14rem}
  h1{margin:0 0 .18rem;font:400 clamp(2.6rem,4.4vw,3.5rem)/.98 'Instrument Serif',serif}
  .hd p{margin:0;font-size:.94rem;color:var(--mut)}
  .dk,.sl,.sp{display:grid;gap:.34rem}
  .dk{align-self:flex-end;width:min(22rem,100%)}
  .rw{display:grid;grid-template-columns:repeat(3,1fr);gap:.28rem}
  .pb{padding:.38rem;border:1px solid var(--ln);border-radius:1px;background:var(--bg);color:var(--ink);font:600 .75rem/1.1 inherit;cursor:pointer}
  .pb.on{background:var(--acc);border-color:var(--acc);color:oklch(.13 .015 24)}
  input{width:100%;accent-color:var(--acc)}
  .sp{padding-top:.34rem;border-top:1px solid var(--ln)}
  .sr{display:flex;justify-content:space-between;font-variant-numeric:tabular-nums}
  .sr strong{color:var(--ink)}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:640px){.rw{grid-template-columns:1fr}}
</style>"""
    return _make_row("v9_attach_03_kanazawa_urushi_lacquer", "T3", "motion_webgl", prompt, think, code)


# =============================================================================
# 04. Instytut Bursztynu · Gdańsk — Birefringent Amber Polarimetry (OGL T2)
# =============================================================================
def build_04_gdansk_amber_polarimetry() -> dict[str, Any]:
    prompt = (
        "Build a T2 cross-polarized birefringent amber stress-fringe observatory for Instytut Bursztynu in Gdańsk "
        "using Svelte 5.60 + TypeScript 7 + OGL WebGL2. Use `{@attach canvasAttach}` (`Attachment<HTMLCanvasElement>`), "
        "`MediaQuery('(prefers-reduced-motion: reduce)')`, `$state.raw` for wavelength retardance readings, "
        "`{#snippet}`/`{@render}` for spectral chips, and a bespoke inline SVG polariscope reticle. Use a reversed "
        "right-hand inspector layout with Baltic resin charcoal and honey-amber OKLCH tokens (<=2px corners, zero blur), "
        "Bricolage Grotesque Variable display, Archivo Variable copy, and JetBrains Mono Variable specs."
    )
    think = (
        "Gdańsk Amber Polarimetry: left OGL photoelastic fringe chamber + right resin-charcoal panel (`<=2px`, "
        "Bricolage Grotesque/Archivo/JetBrains Mono, inline SVG polariscope). Mount OGL via `{@attach canvasAttach}` "
        "+ `MediaQuery`, sync controls via plain bridge + `$effect`, `$state.raw` bands, `{#snippet}` chips, `WEBGL_lose_context`."
    )
    code = r"""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const RES = [['suc', 'Succinite', 1.542, 1.35, [589, 532, 468]], ['ged', 'Gedanite', 1.518, 0.96, [612, 548, 492]], ['gls', 'Glessite', 1.556, 1.68, [574, 514, 452]]] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let spec = $state(0);
  let ang = $state(45);
  let bands = $state.raw<readonly number[]>([589, 532, 468]);
  const cur = $derived(RES[spec]);

  const br = { st: 1.35, ag: 0.785, px: 0.48, py: 0.52, draw: null as (() => void) | null };
  function pick(i: number): void { spec = i; bands = RES[i][4]; }
  $effect(() => { br.st = RES[spec][3]; br.ag = (ang * Math.PI) / 180; br.draw?.(); });

  const canvasAttach: Attachment<HTMLCanvasElement> = (canvas) => {
    const box = canvas.parentElement;
    if (!box) return;
    let renderer: Renderer;
    try { renderer = new Renderer({ canvas, dpr: Math.min(devicePixelRatio || 1, 2), alpha: false, antialias: true }); } catch { return; }
    const gl = renderer.gl, isRed = reduced.current;

    const vertex = `attribute vec2 position,uv;varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position,0.,1.);}`;
    const fragment = `precision highp float;uniform float uT,uS,uA;uniform vec2 uR,uP;varying vec2 vUv;
void main(){
  vec2 a=vec2(uR.x/max(uR.y,1.),1.),p=(vUv-.5)*a*2.4,m=(uP-.5)*a*2.4;
  float dm=length(p-m),rt=(1./(length(p-vec2(-.55,.22))+.35)+.85/(length(p-vec2(.48,-.32))+.38)+.75/(dm+.32))*uS*3.8;
  float iso=abs(sin(atan(p.y-m.y,p.x-m.x)*2.+uA*2.-uT*.55));
  vec3 fr=.5+.5*cos(rt*vec3(1.,1.24,1.58)-uT*1.85+vec3(.1,.8,1.9));
  vec3 am=mix(vec3(.16,.09,.04),vec3(.92,.62,.18),fr.r*.65+fr.g*.35)+vec3(.98,.84,.46)*pow(fr.b,2.2)*iso*.42;
  gl_FragColor=vec4(mix(am*(.38+.62*iso),vec3(.99,.92,.72),exp(-abs(dm-.26)*26.)*.7),1.);
}`;

    const program = new Program(gl, { vertex, fragment, uniforms: { uT: { value: 0 }, uS: { value: 1.35 }, uA: { value: 0.785 }, uR: { value: [1, 1] }, uP: { value: [0.48, 0.52] } } });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    let raf = 0; const t0 = performance.now();

    const frame = (now: number) => {
      program.uniforms.uT.value = isRed ? 2.2 : (now - t0) * 0.001;
      program.uniforms.uS.value = br.st; program.uniforms.uA.value = br.ag; program.uniforms.uP.value = [br.px, br.py];
      renderer.render({ scene: mesh });
      if (!isRed) raf = requestAnimationFrame(frame);
    };
    const sync = () => { const w = box.clientWidth || 1, h = box.clientHeight || 1; renderer.setSize(w, h); program.uniforms.uR.value = [w, h]; if (isRed) frame(t0); };
    const move = (ev: PointerEvent) => {
      const r = box.getBoundingClientRect(); if (!r.width || !r.height) return;
      br.px = Math.max(0, Math.min(1, (ev.clientX - r.left) / r.width)); br.py = Math.max(0, Math.min(1, 1 - (ev.clientY - r.top) / r.height));
      if (isRed) frame(t0);
    };
    br.draw = isRed ? () => frame(t0) : null;
    sync(); const ro = new ResizeObserver(sync); ro.observe(box); window.addEventListener('pointermove', move, { passive: true }); frame(t0);
    return () => { cancelAnimationFrame(raf); ro.disconnect(); window.removeEventListener('pointermove', move); br.draw = null; gl.getExtension('WEBGL_lose_context')?.loseContext(); };
  };
</script>

{#snippet nmChip(o: number, nm: number)}<span class="cp">λ{o} {nm}nm</span>{/snippet}

<div class="bn">
  <section class="ch"><canvas class="gl" {@attach canvasAttach} aria-label="Amber stress fringes"></canvas></section>
  <aside class="pn">
    <div class="mk"><svg viewBox="0 0 28 28" width="24" height="24" aria-hidden="true"><rect x="2" y="2" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.5" /><polygon points="14,5 23,14 14,23 5,14" fill="none" stroke="currentColor" stroke-width="1.5" /></svg><span class="ey">INSTYTUT BURSZTYNU · GDAŃSK</span></div>
    <h1>Amber Polarimetry</h1>
    <p class="dk">Cross-polarized retardation fringes mapping Eocene resin stress.</p>
    <div class="tb" role="radiogroup" aria-label="Specimen">{#each RES as r, i (r[0])}<button type="button" role="radio" aria-checked={spec === i} class={['rb', spec === i && 'on']} onclick={() => pick(i)}><span>{r[1]}</span><small>n={r[2]}</small></button>{/each}</div>
    <label class="dl"><span>ANALYZER {ang}°</span><input type="range" min="0" max="180" step="1" bind:value={ang} /></label>
    <div class="cs" aria-label="Bands">{#each bands as nm, i (i)}{@render nmChip(i + 1, nm)}{/each}</div>
    <div class="ft"><span>STRESS</span><strong>{cur[3]} MPa</strong></div>
  </aside>
</div>

<style>
  :global(:root){--bg:oklch(.13 .016 58);--pn:oklch(.165 .018 56);--ink:oklch(.955 .014 84);--mut:oklch(.84 .02 80);--acc:oklch(.77 .155 72);--ln:oklch(.32 .028 60)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Archivo Variable',sans-serif}
  .bn{min-height:100svh;display:grid;grid-template-columns:1fr minmax(17rem,19.5rem)}
  .ch{position:relative;min-height:24rem;overflow:hidden}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  .pn{background:var(--pn);border-left:1px solid var(--ln);padding:1.1rem .95rem;display:flex;flex-direction:column;gap:.8rem;box-sizing:border-box}
  .mk{display:flex;align-items:center;gap:.45rem;color:var(--acc)}
  .ey,.rb small,.dl,.cp,.ft{font-family:'JetBrains Mono Variable',monospace}
  .ey{font-size:.68rem;font-weight:600}
  h1{margin:0;font:700 clamp(2.15rem,3.2vw,2.7rem)/1.02 'Bricolage Grotesque Variable',sans-serif}
  .dk{margin:0;font-size:.93rem;color:var(--mut)}
  .tb,.dl{display:grid;gap:.3rem}
  .rb,.cp{border:1px solid var(--ln);background:var(--bg);color:var(--ink)}
  .rb{display:flex;justify-content:space-between;padding:.46rem .56rem;border-radius:2px;font:600 .82rem/1.2 inherit;cursor:pointer}
  .rb small,.dl,.ft{font-size:.72rem;color:var(--mut)}
  .rb.on{background:var(--acc);border-color:var(--acc);color:oklch(.14 .018 58)}
  .rb.on small{color:oklch(.2 .02 58)}
  input{width:100%;accent-color:var(--acc)}
  .cs{display:flex;flex-wrap:wrap;gap:.28rem}
  .cp{padding:.22rem .4rem;border-radius:1px;font-size:.72rem;font-variant-numeric:tabular-nums}
  .ft{margin-top:auto;padding-top:.6rem;border-top:1px solid var(--ln);display:flex;justify-content:space-between}
  .ft strong{color:var(--acc);font-variant-numeric:tabular-nums}
  button:focus-visible,input:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.bn{grid-template-columns:1fr}.pn{border-left:0;border-top:1px solid var(--ln)}.ch{min-height:22rem}}
</style>"""
    return _make_row("v9_attach_04_gdansk_amber_polarimetry", "T2", "motion_webgl", prompt, think, code)


# =============================================================================
# 05. Schiffbau Hydrodynamik · Kiel — Hydrofoil Kelvin Wake Surface (Three.js T3)
# =============================================================================
def build_05_kiel_hydrofoil_vortex() -> dict[str, Any]:
    prompt = (
        "Build a T3 3D hydrofoil Kelvin wake and cavitation stage for Schiffbau Hydrodynamik in Kiel using "
        "Svelte 5.60 + TypeScript 7 + Three.js 0.187.0 with a custom GLSL `ShaderMaterial`. Use `{@attach stageAttach}` "
        "(`Attachment<HTMLCanvasElement>`), `MediaQuery('(prefers-reduced-motion: reduce)')`, `$state.raw` telemetry, "
        "`{#snippet}`/`{@render}` HUD stats, Baltic navy/teal OKLCH tokens (<=2px corners, zero blur), Space Grotesk, "
        "Rethink Sans, and JetBrains Mono. Dispose GPU objects and call `renderer.dispose()` + `renderer.forceContextLoss()`."
    )
    think = (
        "Kiel Hydrofoil: Baltic navy/teal OKLCH (`<=2px`), `{@attach stageAttach}` + `MediaQuery`, "
        "Kelvin-wake GLSL `ShaderMaterial` synced via ref + `$effect`, `$state.raw` hull metrics, `{#snippet}` HUD, dispose + `forceContextLoss()`."
    )
    code = r"""<script lang="ts">
  import * as THREE from 'three';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const REG = [['cr', 'Cruise 28kt', 28, 0.42, 0.25], ['fl', 'Foiling 42kt', 42, 0.68, 0.58], ['cv', 'Cavitation 56kt', 56, 0.94, 0.92]] as const;
  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(1), aoa = $state(6.5), hyd = $state.raw({ lift: 148, drag: 14.2, sig: 0.48 });
  const cur = $derived(REG[idx]);
  const rf = { amp: 0.68, cav: 0.58, aoa: 6.5, px: 0, draw: null as (() => void) | null };
  function calc(i: number, a: number) { const r = REG[i], lift = Math.round(r[2] * a * 0.54); hyd = { lift, drag: +(lift * (0.075 + r[4] * 0.035)).toFixed(1), sig: +(Math.max(0.12, 1.08 - r[4] * 0.72 - a * 0.02)).toFixed(2) }; }
  $effect(() => { const r = REG[idx]; rf.amp = r[3]; rf.cav = r[4]; rf.aoa = aoa; rf.draw?.(); });

  const stageAttach: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement; if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true }); } catch { return; }
    renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
    const isRed = reduced.current, scene = new THREE.Scene(); scene.background = new THREE.Color(0x0a1320);
    const cam = new THREE.PerspectiveCamera(42, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 90);
    const uT = { value: 0 }, uA = { value: 0.68 }, uC = { value: 0.58 }, uO = { value: 6.5 };
    const wakeGeo = new THREE.PlaneGeometry(13, 8.5, 72, 44); wakeGeo.rotateX(-Math.PI / 2);
    const wakeMat = new THREE.ShaderMaterial({
      side: THREE.DoubleSide, uniforms: { uT, uA, uC, uO },
      vertexShader: `uniform float uT,uA,uO;varying float vH;varying vec2 vU;void main(){vU=uv;vec3 p=position;float h=(exp(-abs(p.z-abs(p.x)*.38)*.75)*sin(p.x*2.4-uT*3.2+p.z)*(.42+uO*.045)+sin(p.x*.9+uT*1.6)*cos(p.z-uT)*.28)*uA;p.y+=h;vH=h;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}`,
      fragmentShader: `uniform float uC;varying float vH;varying vec2 vU;void main(){float g=smoothstep(.45,.49,abs(fract(vU.x*26.)-.5))+smoothstep(.45,.49,abs(fract(vU.y*16.)-.5)),cr=smoothstep(-.45,.65,vH);gl_FragColor=vec4(mix(mix(vec3(.05,.12,.22),vec3(.14,.62,.68),cr),vec3(.88,.96,.98),smoothstep(.58,.96,cr)*(.45+uC*.55)+clamp(g,0.,1.)*.22),1.);}`
    });
    const foil = new THREE.Mesh(new THREE.BoxGeometry(2.8, 0.12, 0.72), new THREE.MeshBasicMaterial({ color: 0x6ce5e8, wireframe: true }));
    foil.position.set(-1.6, 0.72, 0); scene.add(new THREE.Mesh(wakeGeo, wakeMat), foil);

    let raf = 0; const t0 = performance.now();
    const draw = (now: number) => {
      const t = isRed ? 1.8 : (now - t0) * 0.001;
      uT.value = t; uA.value = rf.amp; uC.value = rf.cav; uO.value = rf.aoa;
      foil.rotation.z = -(rf.aoa * Math.PI) / 180; foil.position.y = 0.65 + Math.sin(t * 1.8) * 0.14;
      cam.position.set(Math.sin(t * 0.36) * 1.4 + rf.px * 2.2, 4.4, 7.6); cam.lookAt(0, 0.1, 0);
      renderer.render(scene, cam); if (!isRed) raf = requestAnimationFrame(draw);
    };
    const fit = () => { const w = host.clientWidth || 1, h = host.clientHeight || 1; cam.aspect = w / h; cam.updateProjectionMatrix(); renderer.setSize(w, h, false); if (isRed) draw(t0); };
    rf.draw = isRed ? () => draw(t0) : null;
    const ro = new ResizeObserver(fit); ro.observe(host); fit(); draw(t0);
    return () => {
      cancelAnimationFrame(raf); ro.disconnect(); rf.draw = null;
      scene.traverse((o) => { if (o instanceof THREE.Mesh) { o.geometry.dispose(); (o.material as THREE.Material).dispose(); } });
      renderer.dispose(); renderer.forceContextLoss();
    };
  };
</script>

{#snippet hudStat(k: string, v: string)}<div class="hs"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<main class="tw" onpointermove={(e) => { rf.px = e.clientX / (innerWidth || 1) - 0.5; rf.draw?.(); }}>
  <header class="br">
    <div><span class="ey">SCHIFFBAU · KIEL</span><h1>Hydrofoil Kelvin Wake</h1><p class="sb">Towing-tank cavitation surface and pressure contours.</p></div>
    <div class="ct">
      <div class="bs" role="group" aria-label="Speed">{#each REG as it, i (it[0])}<button type="button" aria-pressed={idx === i} class={['mb', idx === i && 'on']} onclick={() => { idx = i; calc(i, aoa); }}>{it[1]}</button>{/each}</div>
      <label class="sl">AOA {aoa.toFixed(1)}°<input type="range" min="2" max="12" step="0.5" bind:value={aoa} oninput={() => calc(idx, aoa)} /></label>
    </div>
  </header>
  <section class="tk">
    <canvas class="gl" {@attach stageAttach} aria-label="3D hydrofoil wake"></canvas>
    <div class="hd" aria-label="Telemetry">{@render hudStat('SPEED', `${cur[2]}kt`)}{@render hudStat('LIFT', `${hyd.lift}kN`)}{@render hudStat('DRAG', `${hyd.drag}kN`)}{@render hudStat('σ', `${hyd.sig}`)}</div>
  </section>
</main>

<style>
  :global(:root){--bg:oklch(.13 .02 246);--pn:oklch(.165 .022 244);--ink:oklch(.955 .01 215);--mut:oklch(.84 .016 218);--acc:oklch(.76 .125 194);--ln:oklch(.32 .03 238)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .tw{min-height:100svh;max-width:84rem;margin:0 auto;padding:.85rem;box-sizing:border-box;display:grid;grid-template-rows:auto minmax(25rem,1fr);gap:.65rem}
  .br,.tk,.hd{border:1px solid var(--ln);border-radius:2px}
  .br,.hd{background:var(--pn)}
  .br{border-top:2px solid var(--acc);padding:.74rem .84rem;display:grid;grid-template-columns:1.3fr 1fr;gap:.75rem;align-items:end}
  .ey,.sl,.hs{font:400 .68rem/1.2 'JetBrains Mono Variable',monospace;color:var(--mut)}
  .ey{display:block;color:var(--acc);margin-bottom:.12rem}
  h1{margin:0 0 .14rem;font:700 clamp(2.2rem,3.6vw,2.9rem)/1.02 'Space Grotesk Variable',sans-serif}
  .sb{margin:0;font-size:.94rem;color:var(--mut)}
  .ct,.sl,.hs{display:grid;gap:.24rem}
  .bs{display:grid;grid-template-columns:repeat(3,1fr);gap:.26rem}
  .mb{padding:.36rem;border:1px solid var(--ln);border-radius:1px;background:var(--bg);color:var(--ink);font:600 .75rem/1.1 inherit;cursor:pointer}
  .mb.on{background:var(--acc);border-color:var(--acc);color:oklch(.13 .02 246)}
  input{width:100%;accent-color:var(--acc)}
  .tk{position:relative;overflow:hidden;min-height:25rem}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  .hd{position:absolute;left:.7rem;bottom:.7rem;z-index:2;display:flex;flex-wrap:wrap;gap:.55rem;padding:.44rem .66rem}
  .hs strong{font-size:.82rem;color:var(--ink);font-variant-numeric:tabular-nums}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.br,.bs{grid-template-columns:1fr}}
</style>"""
    return _make_row("v9_attach_05_kiel_hydrofoil_vortex", "T3", "motion_webgl", prompt, think, code)


# =============================================================================
# 06. Cava Fantiscritti · Carrara — Calcite Vein Marble Monolith (Three.js T3)
# =============================================================================
def build_06_carrara_quarry_strata() -> dict[str, Any]:
    prompt = (
        "Design a daylight T3 3D veined marble sculpture study for Cava Fantiscritti in Carrara using Svelte 5.60, "
        "TypeScript 7, and Three.js 0.187.0 with a custom volumetric GLSL calcite-vein `ShaderMaterial`. Use "
        "`{@attach stageAttach}` (`Attachment<HTMLCanvasElement>`), `MediaQuery('(prefers-reduced-motion: reduce)')`, "
        "`$state.raw` for quarry block specs, and `{#snippet}`/`{@render}` for geological facts. Pair Apuan marble "
        "chalk and deep graphite OKLCH tokens (<=2px corners, zero blur) with Newsreader Variable display, "
        "Plus Jakarta Sans Variable copy, and JetBrains Mono Variable coordinates. Ensure complete Three.js disposal."
    )
    think = (
        "Carrara Marble Monolith: daylight Apuan chalk/graphite OKLCH (`<=2px`, Newsreader/Plus Jakarta Sans/JetBrains Mono). "
        "Mount `WebGLRenderer({ canvas })` via `{@attach stageAttach}` + `MediaQuery`, render calcite-veined `TorusKnotGeometry` "
        "from plain ref + `$effect`, `$state.raw` block mass, `{#snippet}` facts, full Three.js disposal + `forceContextLoss()`."
    )
    code = r"""<script lang="ts">
  import * as THREE from 'three';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const CUTS = [['st', 'Statuario', [0.94, 0.93, 0.91], [0.24, 0.27, 0.31], 2710, 'N38°E'], ['cl', 'Calacatta Oro', [0.96, 0.94, 0.89], [0.56, 0.43, 0.25], 2725, 'N52°E'], ['bd', 'Bardiglio', [0.46, 0.49, 0.53], [0.16, 0.19, 0.24], 2740, 'N24°E']] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(0);
  let shear = $state(1.4);
  let blk = $state.raw({ kg: 4820, dip: 44 });
  const cur = $derived(CUTS[idx]);

  const rf = { b: [0.94, 0.93, 0.91] as readonly [number, number, number], v: [0.24, 0.27, 0.31] as readonly [number, number, number], sh: 1.4, px: 0, draw: null as (() => void) | null };
  function pick(i: number): void { idx = i; blk = { kg: Math.round(CUTS[i][4] * 1.78), dip: 38 + i * 9 }; }
  $effect(() => { const c = CUTS[idx]; rf.b = c[2]; rf.v = c[3]; rf.sh = shear; rf.draw?.(); });

  const stageAttach: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement;
    if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true }); } catch { return; }
    renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
    const isRed = reduced.current;

    const scene = new THREE.Scene(); scene.background = new THREE.Color(0xefede7);
    const cam = new THREE.PerspectiveCamera(40, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 60);
    cam.position.set(0, 0.4, 5.4);

    const uT = { value: 0 }, uS = { value: 1.4 }, uB = { value: new THREE.Vector3(0.94, 0.93, 0.91) }, uV = { value: new THREE.Vector3(0.24, 0.27, 0.31) };
    const mat = new THREE.ShaderMaterial({
      uniforms: { uT, uS, uB, uV },
      vertexShader: `varying vec3 vP,vN,vW;void main(){vP=position;vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;vN=normalize(mat3(modelMatrix)*normal);gl_Position=projectionMatrix*viewMatrix*w;}`,
      fragmentShader: `uniform float uT,uS;uniform vec3 uB,uV;varying vec3 vP,vN,vW;void main(){vec3 p=vP*2.4;float wp=sin(p.x*1.8+cos(p.y*2.1-uT*.65))*cos(p.z*1.9+uT*.5),vn=pow(1.-abs(sin((p.x*1.4+p.y*2.2+wp*uS)*3.4-uT*.45)),3.2);vec3 n=normalize(vN);float df=.42+.58*max(dot(n,normalize(vec3(.65,.85,.55))),0.),rm=pow(1.-max(dot(n,normalize(cameraPosition-vW)),0.),2.6)*.28;gl_FragColor=vec4(mix(uB,uV,vn*.85)*df+vec3(1.,.98,.94)*rm,1.);}`
    });
    const knot = new THREE.Mesh(new THREE.TorusKnotGeometry(1.38, 0.46, 140, 28), mat);
    const ring = new THREE.Mesh(new THREE.RingGeometry(2.15, 2.22, 72), new THREE.MeshBasicMaterial({ color: 0x3b3d42, side: THREE.DoubleSide }));
    ring.rotation.x = Math.PI / 2; ring.position.y = -1.75;
    scene.add(knot, ring);

    let raf = 0; const t0 = performance.now();
    const frame = (now: number) => {
      const t = isRed ? 1.4 : (now - t0) * 0.001;
      uT.value = t; uS.value = rf.sh; uB.value.set(...rf.b); uV.value.set(...rf.v);
      knot.rotation.y = t * 0.58 + rf.px * 1.4; knot.rotation.x = Math.sin(t * 0.42) * 0.32;
      cam.lookAt(0, 0, 0); renderer.render(scene, cam);
      if (!isRed) raf = requestAnimationFrame(frame);
    };
    const fit = () => { const w = host.clientWidth || 1, h = host.clientHeight || 1; cam.aspect = w / h; cam.updateProjectionMatrix(); renderer.setSize(w, h, false); if (isRed) frame(t0); };
    rf.draw = isRed ? () => frame(t0) : null;
    const ro = new ResizeObserver(fit); ro.observe(host); fit(); frame(t0);
    return () => {
      cancelAnimationFrame(raf); ro.disconnect(); rf.draw = null;
      scene.traverse((o) => { if (o instanceof THREE.Mesh) { o.geometry.dispose(); (o.material as THREE.Material).dispose(); } });
      renderer.dispose(); renderer.forceContextLoss();
    };
  };
</script>

{#snippet stoneFact(k: string, v: string)}<div class="fc"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<svelte:window onpointermove={(e) => { rf.px = e.clientX / (innerWidth || 1) - 0.5; rf.draw?.(); }} />

<div class="qr">
  <aside class="fl">
    <header><span class="ey">CAVA FANTISCRITTI · CARRARA</span><h1>Calcite Vein Monolith</h1><p>Metamorphic shear planes across freshly quarried Apuan marble.</p></header>
    <div class="ct" role="group" aria-label="Marble cut">{#each CUTS as it, i (it[0])}<button type="button" aria-pressed={idx === i} class={['cb', idx === i && 'on']} onclick={() => pick(i)}><span>{it[1]}</span><small>{it[5]}</small></button>{/each}</div>
    <label class="sl">SHEAR {shear.toFixed(2)}<input type="range" min="0.5" max="2.4" step="0.05" bind:value={shear} /></label>
    <div class="fs">{@render stoneFact('DENSITY', `${cur[4]}kg/m³`)}{@render stoneFact('MASS', `${blk.kg.toLocaleString()}kg`)}{@render stoneFact('DIP', `${blk.dip}°`)}</div>
  </aside>
  <main class="cy"><canvas class="gl" {@attach stageAttach} aria-label="3D marble monolith"></canvas></main>
</div>

<style>
  :global(:root){--bg:oklch(.958 .008 86);--pn:oklch(.93 .01 84);--ink:oklch(.165 .014 252);--mut:oklch(.35 .016 250);--ln:oklch(.8 .012 82)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  .qr{min-height:100svh;display:grid;grid-template-columns:minmax(17rem,19.5rem) 1fr}
  .fl{background:var(--pn);border-right:1px solid var(--ln);padding:1.15rem .95rem;display:flex;flex-direction:column;gap:.84rem;box-sizing:border-box}
  .ey,.cb small,.sl,.fc{font-family:'JetBrains Mono Variable',monospace}
  .ey{display:block;font-size:.7rem;font-weight:600;color:var(--mut);margin-bottom:.16rem}
  h1{margin:0 0 .26rem;font:600 clamp(2.3rem,3.4vw,2.95rem)/1.02 'Newsreader Variable',serif}
  .fl p{margin:0;font-size:.94rem;color:var(--mut)}
  .ct,.sl,.fs{display:grid;gap:.3rem}
  .cb{display:flex;justify-content:space-between;padding:.48rem .56rem;border:1px solid var(--ln);border-radius:1px;background:var(--bg);color:var(--ink);font:600 .84rem/1.2 inherit;cursor:pointer}
  .cb small,.sl,.fc{font-size:.72rem;color:var(--mut)}
  .cb.on{background:var(--ink);border-color:var(--ink);color:var(--bg)}
  .cb.on small{color:oklch(.84 .01 86)}
  input{width:100%;accent-color:var(--ink)}
  .fs{margin-top:auto;padding-top:.65rem;border-top:1px solid var(--ln)}
  .fc{display:flex;justify-content:space-between}
  .fc strong{color:var(--ink);font-variant-numeric:tabular-nums}
  .cy{position:relative;min-height:25rem;overflow:hidden}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  button:focus-visible,input:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
  @media(max-width:860px){.qr{grid-template-columns:1fr}.fl{border-right:0;border-bottom:1px solid var(--ln)}.cy{min-height:22rem}}
</style>"""
    return _make_row("v9_attach_06_carrara_quarry_strata", "T3", "motion_webgl", prompt, think, code)


# =============================================================================
# 07. Saline Conti Vecchi · Cagliari — Halophilic Crystal Lattice (Three.js T3)
# =============================================================================
def build_07_cagliari_saltpan_photonics() -> dict[str, Any]:
    prompt = (
        "Create a T3 3D halophilic crystal point-cloud stage for Saline Conti Vecchi in Cagliari using Svelte 5.60, "
        "TypeScript 7, and Three.js 0.187.0 with GLSL `Points` `ShaderMaterial` and a wireframe halite octahedron. "
        "Use `{@attach stageAttach}` (`Attachment<HTMLCanvasElement>`), `MediaQuery('(prefers-reduced-motion: reduce)')`, "
        "`$state.raw` brine metrics, `{#snippet}`/`{@render}` readouts, night-salt/coral OKLCH tokens (0px corners, "
        "zero blur), Syne, Archivo, and JetBrains Mono. Dispose GPU buffers and context."
    )
    think = (
        "Cagliari Saltpan: 4,200 halite `Points` + GLSL `ShaderMaterial` in night-salt/coral OKLCH (`0px`), "
        "`{@attach stageAttach}` + `MediaQuery`, ref + `$effect`, `$state.raw` brine stats, `{#snippet}` readouts, dispose + `forceContextLoss()`."
    )
    code = r"""<script lang="ts">
  import * as THREE from 'three';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const STG = [['ev', 'Evaporation', 14.5, 0.65, [0.46, 0.78, 0.88]], ['nc', 'Nucleation', 24.8, 1.05, [0.95, 0.56, 0.52]], ['hv', 'Harvest', 27.4, 1.38, [0.98, 0.78, 0.52]]] as const;
  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(1), bm = $state(24.8), cr = $state.raw({ gl: 286, tp: 31.4 });
  const cur = $derived(STG[idx]);
  const br = { pl: 1.05, bm: 24.8, tn: [0.95, 0.56, 0.52] as readonly [number, number, number], px: 0, draw: null as (() => void) | null };
  $effect(() => { const s = STG[idx]; br.pl = s[3]; br.bm = bm; br.tn = s[4]; br.draw?.(); });

  const stageAttach: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement; if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true }); } catch { return; }
    renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
    const isRed = reduced.current, scene = new THREE.Scene(); scene.background = new THREE.Color(0x120d11);
    const cam = new THREE.PerspectiveCamera(44, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 80);
    const n = 4200, pos = new Float32Array(n * 3), sd = new Float32Array(n);
    for (let i = 0; i < n; i++) { const r = Math.sqrt(i / n) * 4.4, a = i * 2.4; pos.set([Math.cos(a) * r, ((i % 13) - 6) * 0.11, Math.sin(a) * r], i * 3); sd[i] = (i % 97) / 97; }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('aS', new THREE.BufferAttribute(sd, 1));
    const uT = { value: 0 }, uP = { value: 1.05 }, uB = { value: 24.8 }, uC = { value: new THREE.Vector3(0.95, 0.56, 0.52) };
    const ptMat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uT, uP, uB, uC },
      vertexShader: `attribute float aS;uniform float uT,uP,uB;varying float vL;void main(){vec3 p=position;float r=length(p.xz);p.y+=sin(r*2.4-uT*1.9+aS*6.28)*uP*uB*.022;vL=clamp(.42+.55*sin(r*1.8-uT*1.5+aS*4.),0.,1.);vec4 mv=modelViewMatrix*vec4(p,1.);gl_PointSize=clamp((34.+vL*20.)/max(1.,-mv.z),3.5,14.);gl_Position=projectionMatrix*mv;}`,
      fragmentShader: `uniform vec3 uC;varying float vL;void main(){vec2 d=abs(gl_PointCoord-.5);if(d.x+d.y>.5)discard;gl_FragColor=vec4(mix(vec3(.34,.18,.26),uC,vL)+vec3(.98,.94,.92)*pow(vL,3.)*.45,.85);}`
    });
    const cloud = new THREE.Points(geo, ptMat), core = new THREE.Mesh(new THREE.OctahedronGeometry(1.15, 1), new THREE.MeshBasicMaterial({ color: 0xf49b94, wireframe: true }));
    scene.add(cloud, core);

    let raf = 0; const t0 = performance.now();
    const draw = (now: number) => {
      const t = isRed ? 1.7 : (now - t0) * 0.001;
      uT.value = t; uP.value = br.pl; uB.value = br.bm; uC.value.set(...br.tn);
      cloud.rotation.y = t * 0.34 + br.px * 1.2; core.rotation.set(t * 0.28, -t * 0.55, 0);
      cam.position.set(Math.sin(t * 0.28) * 1.1, 2.8, 6.4); cam.lookAt(0, 0, 0);
      renderer.render(scene, cam); if (!isRed) raf = requestAnimationFrame(draw);
    };
    const fit = () => { const w = host.clientWidth || 1, h = host.clientHeight || 1; cam.aspect = w / h; cam.updateProjectionMatrix(); renderer.setSize(w, h, false); if (isRed) draw(t0); };
    br.draw = isRed ? () => draw(t0) : null;
    const ro = new ResizeObserver(fit); ro.observe(host); fit(); draw(t0);
    return () => {
      cancelAnimationFrame(raf); ro.disconnect(); br.draw = null;
      scene.traverse((o) => { if (o instanceof THREE.Mesh || o instanceof THREE.Points) { o.geometry.dispose(); (o.material as THREE.Material).dispose(); } });
      renderer.dispose(); renderer.forceContextLoss();
    };
  };
</script>

{#snippet brineReadout(k: string, v: string)}<div class="br"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<main class="pn" onpointermove={(e) => { br.px = e.clientX / (innerWidth || 1) - 0.5; br.draw?.(); }}>
  <div class="sg"><canvas class="gl" {@attach stageAttach} aria-label="3D halite lattice"></canvas></div>
  <section class="cd ct" aria-label="Brine">
    <div class="rw" role="group" aria-label="Stage">{#each STG as s, i (s[0])}<button type="button" aria-pressed={idx === i} class={['sb', idx === i && 'on']} onclick={() => { idx = i; bm = s[2]; cr = { gl: Math.round(bm * 11.5), tp: +(26.2 + i * 3.4).toFixed(1) }; }}>{s[1]}</button>{/each}</div>
    <label class="sl">SALINITY {bm.toFixed(1)}°Bé<input type="range" min="10" max="29" step="0.2" bind:value={bm} oninput={() => (cr = { gl: Math.round(bm * 11.5), tp: cr.tp })} /></label>
    <div class="ss">{@render brineReadout('NACL', `${cr.gl}g/L`)}{@render brineReadout('TEMP', `${cr.tp}°C`)}{@render brineReadout('STAGE', cur[1])}</div>
  </section>
  <header class="cd tl"><span class="ey">SALINE CONTI VECCHI · CAGLIARI</span><h1>Halophilic Crystal Lattice</h1><p>Halite nucleation across Sardinian brine basins.</p></header>
</main>

<style>
  :global(:root){--bg:oklch(.13 .018 352);--pn:oklch(.165 .02 350);--ink:oklch(.955 .012 24);--mut:oklch(.84 .018 22);--acc:oklch(.75 .14 22);--ln:oklch(.32 .028 352)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Archivo Variable',sans-serif}
  .pn{position:relative;min-height:100svh;padding:1rem;box-sizing:border-box;display:flex;flex-direction:column;justify-content:space-between;gap:.7rem;overflow:hidden}
  .sg,.gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  .cd{position:relative;z-index:2;background:var(--pn);border:1px solid var(--ln);border-radius:0px;padding:.74rem .84rem}
  .ct,.sl,.ss,.rw{display:grid;gap:.2rem}
  .ct{align-self:flex-end;width:min(22rem,100%);gap:.36rem}
  .tl{width:min(25rem,100%);border-top:2px solid var(--acc)}
  .ey,.sl,.br{font:400 .7rem/1.2 'JetBrains Mono Variable',monospace;color:var(--mut)}
  .ey{display:block;color:var(--acc);margin-bottom:.12rem}
  h1{margin:0 0 .14rem;font:700 clamp(2.1rem,3.6vw,2.85rem)/1.02 'Syne Variable',sans-serif}
  .tl p{margin:0;font-size:.93rem;color:var(--mut)}
  .rw{grid-template-columns:repeat(3,1fr)}
  .sb{padding:.34rem;border:1px solid var(--ln);background:var(--bg);color:var(--ink);font:600 .73rem/1.1 inherit;cursor:pointer}
  .sb.on{background:var(--acc);border-color:var(--acc);color:oklch(.13 .018 352)}
  input{width:100%;accent-color:var(--acc)}
  .ss{padding-top:.28rem;border-top:1px solid var(--ln)}
  .br{display:flex;justify-content:space-between}
  .br strong{color:var(--ink);font-variant-numeric:tabular-nums}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:640px){.rw{grid-template-columns:1fr}}
</style>"""
    return _make_row("v9_attach_07_cagliari_saltpan_photonics", "T3", "motion_webgl", prompt, think, code)


# =============================================================================
# 08. Mostné Laboratórium · Bratislava — Cable-Stayed Harmonic Truss (Three.js T3)
# =============================================================================
def build_08_bratislava_danube_truss() -> dict[str, Any]:
    prompt = (
        "Build a T3 3D cable-stayed bridge harmonic vibration workbench for Mostné Laboratórium in Bratislava using "
        "Svelte 5.60, TypeScript 7, and Three.js 0.187.0 with a GLSL modal-strain `ShaderMaterial` deck, pylon, and "
        "stays. Use `{@attach stageAttach}` (`Attachment<HTMLCanvasElement>`), `MediaQuery('(prefers-reduced-motion: reduce)')`, "
        "`$state.raw` span metrics, `{#snippet}`/`{@render}` load cells, steel-charcoal/amber OKLCH tokens (<=2px, "
        "zero blur), Unbounded, Rethink Sans, and JetBrains Mono."
    )
    think = (
        "Bratislava Truss: steel-charcoal/amber OKLCH (`<=2px`), `{@attach stageAttach}` + `MediaQuery`, GLSL deck + stays "
        "via ref + `$effect`, `$state.raw` span metrics, `{#snippet}` cells, dispose + `forceContextLoss()`."
    )
    code = r"""<script lang="ts">
  import * as THREE from 'three';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const LDS = [['lm', 'Laminar 45', 45, 1, 0.34], ['vx', 'Vortex 92', 92, 2, 0.62], ['gs', 'Gust 140', 140, 3, 0.92]] as const;
  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(1), stif = $state(1.0), sp = $state.raw({ hz: 0.84, mm: 118, mn: 42.6 });
  const cur = $derived(LDS[idx]);
  const rf = { md: 2, am: 0.62, st: 1.0, px: 0, draw: null as (() => void) | null };
  function calc(i: number, st: number) { const l = LDS[i]; sp = { hz: +(0.42 * l[3] * Math.sqrt(st)).toFixed(2), mm: Math.round((l[4] * 190) / st), mn: +(28 + l[2] * 0.16 * st).toFixed(1) }; }
  $effect(() => { const l = LDS[idx]; rf.md = l[3]; rf.am = l[4]; rf.st = stif; rf.draw?.(); });

  const stageAttach: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement; if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true }); } catch { return; }
    renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
    const isRed = reduced.current, scene = new THREE.Scene(); scene.background = new THREE.Color(0x131519);
    const cam = new THREE.PerspectiveCamera(42, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 100);
    const uT = { value: 0 }, uM = { value: 2 }, uA = { value: 0.62 }, uS = { value: 1 };
    const deckMat = new THREE.ShaderMaterial({
      uniforms: { uT, uM, uA, uS },
      vertexShader: `uniform float uT,uM,uA,uS;varying float vS;varying vec2 vU;void main(){vU=uv;vec3 p=position;float n=(p.x+6.2)/12.4,e=sin(n*3.1416),d=sin(n*3.1416*uM+uT*2.6)*e*uA/max(.5,uS)*.78+cos(n*3.1416*uM-uT*2.1)*p.z*e*.16*uA;p.y+=d;vS=abs(d)*1.4;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}`,
      fragmentShader: `varying float vS;varying vec2 vU;void main(){float rb=smoothstep(.42,.49,abs(fract(vU.x*30.)-.5));vec3 c=mix(mix(vec3(.22,.25,.3),vec3(.96,.68,.18),clamp(vS*1.3,0.,1.)),vec3(.98,.38,.18),smoothstep(.65,1.25,vS));gl_FragColor=vec4(c+vec3(.92,.94,.96)*rb*.22,1.);}`
    });
    const pylon = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.34, 5.2, 8), new THREE.MeshBasicMaterial({ color: 0x8f98a6, wireframe: true }));
    pylon.position.y = 2.2;
    const pts: THREE.Vector3[] = [];
    for (let s = -4; s <= 4; s++) if (s) for (const z of [0.85, -0.85]) pts.push(new THREE.Vector3(0, 4.4 - Math.abs(s) * 0.25, 0), new THREE.Vector3(s * 1.35, 0.14, z));
    scene.add(new THREE.Mesh(new THREE.BoxGeometry(12.4, 0.24, 1.9, 64, 2, 6), deckMat), pylon, new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: 0xf0aa32 })));

    let raf = 0; const t0 = performance.now();
    const frame = (now: number) => {
      const t = isRed ? 1.5 : (now - t0) * 0.001;
      uT.value = t; uM.value = rf.md; uA.value = rf.am; uS.value = rf.st;
      cam.position.set(Math.sin(t * 0.34) * 2.2 + rf.px * 2.6, 3.3, 8.8); cam.lookAt(0, 0.8, 0);
      renderer.render(scene, cam); if (!isRed) raf = requestAnimationFrame(frame);
    };
    const fit = () => { const w = host.clientWidth || 1, h = host.clientHeight || 1; cam.aspect = w / h; cam.updateProjectionMatrix(); renderer.setSize(w, h, false); if (isRed) frame(t0); };
    rf.draw = isRed ? () => frame(t0) : null;
    const ro = new ResizeObserver(fit); ro.observe(host); fit(); frame(t0);
    return () => {
      cancelAnimationFrame(raf); ro.disconnect(); rf.draw = null;
      scene.traverse((o) => { if (o instanceof THREE.Mesh || o instanceof THREE.Line) { o.geometry.dispose(); (o.material as THREE.Material).dispose(); } });
      renderer.dispose(); renderer.forceContextLoss();
    };
  };
</script>

{#snippet loadCell(k: string, v: string)}<div class="cl"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<main class="br" onpointermove={(e) => { rf.px = e.clientX / (innerWidth || 1) - 0.5; rf.draw?.(); }}>
  <header class="hd">
    <div class="in"><span class="ey">MOSTNÉ LAB · BRATISLAVA</span><h1>Danube Harmonic Truss</h1><p>Aeroelastic modal strain for cable-stayed steel girders.</p></div>
    <div class="ct">
      <div class="md" role="group" aria-label="Wind">{#each LDS as it, i (it[0])}<button type="button" aria-pressed={idx === i} class={['lb', idx === i && 'on']} onclick={() => { idx = i; calc(i, stif); }}>{it[1]}</button>{/each}</div>
      <label class="sl">EI {stif.toFixed(2)}<input type="range" min="0.6" max="1.8" step="0.05" bind:value={stif} oninput={() => calc(idx, stif)} /></label>
      <div class="cs">{@render loadCell('WIND', `${cur[2]}km/h`)}{@render loadCell('FREQ', `${sp.hz}Hz`)}{@render loadCell('SPAN', `${sp.mm}mm`)}{@render loadCell('STAY', `${sp.mn}MN`)}</div>
    </div>
  </header>
  <section class="vp"><canvas class="gl" {@attach stageAttach} aria-label="3D bridge"></canvas></section>
</main>

<style>
  :global(:root){--bg:oklch(.14 .01 255);--pn:oklch(.18 .012 254);--ink:oklch(.955 .008 88);--mut:oklch(.84 .012 86);--acc:oklch(.79 .16 74);--ln:oklch(.33 .018 252)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .br{min-height:100svh;max-width:84rem;margin:0 auto;padding:.85rem;box-sizing:border-box;display:grid;grid-template-rows:auto minmax(24rem,1fr);gap:.6rem}
  .hd,.vp{border:1px solid var(--ln);border-radius:2px}
  .hd{background:var(--pn);border-left:3px solid var(--acc);padding:.72rem .82rem;display:grid;grid-template-columns:1.15fr 1fr;gap:.7rem;align-items:end}
  .ey,.sl,.cl{font:400 .68rem/1.2 'JetBrains Mono Variable',monospace;color:var(--mut)}
  .ey{display:block;color:var(--acc);margin-bottom:.12rem}
  h1{margin:0 0 .14rem;font:600 clamp(2.05rem,3.1vw,2.6rem)/1.08 'Unbounded Variable',sans-serif}
  .in p{margin:0;font-size:.94rem;color:var(--mut)}
  .ct,.sl,.cl,.md,.cs{display:grid;gap:.24rem}
  .md{grid-template-columns:repeat(3,1fr)}
  .cs{grid-template-columns:repeat(4,1fr);padding-top:.26rem;border-top:1px solid var(--ln)}
  .lb{padding:.34rem;border:1px solid var(--ln);border-radius:1px;background:var(--bg);color:var(--ink);font:600 .74rem/1.1 inherit;cursor:pointer}
  .lb.on{background:var(--acc);border-color:var(--acc);color:oklch(.14 .01 255)}
  input{width:100%;accent-color:var(--acc)}
  .cl strong{font-size:.78rem;color:var(--ink);font-variant-numeric:tabular-nums}
  .vp{position:relative;overflow:hidden;min-height:24rem}
  .gl{position:absolute;inset:0;width:100%;height:100%;display:block}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:900px){.hd,.md{grid-template-columns:1fr}.cs{grid-template-columns:1fr 1fr}}
</style>"""
    return _make_row("v9_attach_08_bratislava_danube_truss", "T3", "motion_webgl", prompt, think, code)


# =============================================================================
# 09. Taller Damasquinado · Toledo — Steel-and-Gold Inlay Monograph (GSAP T1)
# =============================================================================
def build_09_toledo_damascene_folio() -> dict[str, Any]:
    prompt = (
        "Build a T1 dark editorial monograph for Taller Damasquinado in Toledo showcasing forged-steel and gold-wire "
        "inlay plates using Svelte 5.60, TypeScript 7, GSAP + ScrollTrigger, and Lenis. Use `{@attach motionAttach}` "
        "(`Attachment<HTMLElement>`), `MediaQuery('(prefers-reduced-motion: reduce)')`, `$state.raw` archive records, "
        "`{#snippet}`/`{@render}` spec strips, iron/gold OKLCH tokens (<=2px, zero blur), Cormorant Garamond 600, "
        "Rethink Sans, and JetBrains Mono, with sticky progress rule, rosette orbit, and `gsap.ticker.sleep()` teardown."
    )
    think = (
        "Toledo Damascene: forged-iron/gold OKLCH (`<=2px`), `{@attach motionAttach}` + `MediaQuery` + GSAP + Lenis, "
        "rosette orbit + ribbon, `$state.raw` specs, `{#snippet}` cells, `ctx.revert()`, `lenis.destroy()`, `gsap.ticker.sleep()`."
    )
    code = r"""<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import Lenis from 'lenis';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const PL = [{ id: 'TD-1592', era: 'Mudejar', title: 'Alcázar Star', mm: 0.28, lpi: 64, note: 'Blued steel inlaid with 24K wire.', r: [24, 52, 82] }, { id: 'TD-1648', era: 'Plateresque', title: 'Zocodover Disc', mm: 0.22, lpi: 82, note: 'Double wire arabesques in steel.', r: [20, 46, 76] }, { id: 'TD-1714', era: 'Baroque', title: 'Tagus Shield', mm: 0.34, lpi: 54, note: 'Gold ribbon bevels for candle glare.', r: [28, 56, 86] }] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(0), tw = $state(0), meta = $state.raw<readonly [string, string][]>([['WIRE', '0.28mm'], ['HATCH', '64lpi'], ['ALLOY', '24K Au']]);
  const pl = $derived(PL[idx]);
  const rf = { svg: null as SVGSVGElement | null, tl: null as gsap.core.Timeline | null };

  function pick(i: number) {
    if (i === idx) return;
    idx = i; tw = (tw + 30) % 180;
    const p = PL[i]; meta = [['WIRE', `${p.mm}mm`], ['HATCH', `${p.lpi}lpi`], ['ALLOY', i === 1 ? 'Ag+24K' : '24K Au']];
    if (reduced.current || !rf.svg) return;
    rf.tl?.kill();
    rf.tl = gsap.timeline().fromTo(rf.svg.querySelectorAll('.in'), { opacity: 0.5, scale: 0.92, transformOrigin: '260px 128px' }, { opacity: 1, scale: 1, duration: 0.4, stagger: 0.05 });
  }

  const motionAttach: Attachment<HTMLElement> = (root) => {
    rf.svg = root.querySelector('svg.rs');
    if (reduced.current) return () => { rf.svg = null; };
    gsap.registerPlugin(ScrollTrigger);
    const lenis = new Lenis({ duration: 1, smoothWheel: true });
    lenis.on('scroll', ScrollTrigger.update);
    const onTick = (t: number) => lenis.raf(t * 1000);
    gsap.ticker.add(onTick);
    const ctx = gsap.context(() => {
      gsap.to('.rt', { xPercent: -25, duration: 7.5, repeat: -1, ease: 'none' });
      gsap.to('.so', { rotation: 360, transformOrigin: '260px 128px', duration: 14, repeat: -1, ease: 'none' });
      gsap.to('.si', { rotation: -360, transformOrigin: '260px 128px', duration: 9, repeat: -1, ease: 'none' });
      gsap.to('.px', { y: -10, duration: 2.4, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.gf', { scaleY: 1, ease: 'none', scrollTrigger: { trigger: root, start: 'top top', end: 'bottom bottom', scrub: true } });
    }, root);
    return () => { rf.tl?.kill(); rf.tl = null; rf.svg = null; gsap.ticker.remove(onTick); lenis.destroy(); ScrollTrigger.getAll().forEach((s) => s.kill()); ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  };
</script>

{#snippet metaCell(k: string, v: string)}<div class="mc"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<div class="fl" {@attach motionAttach}>
  <aside class="ix">
    <div class="gg" aria-hidden="true"><div class="gf"></div></div>
    <nav class="ls" aria-label="Plates">
      <span class="ey">DAMASQUINADO · TOLEDO</span>
      {#each PL as it, i (it.id)}<button type="button" class={['ib', idx === i && 'on']} aria-pressed={idx === i} onclick={() => pick(i)}><span class="ey">{it.id}</span><span class="it">{it.title}</span></button>{/each}
    </nav>
  </aside>
  <main class="bd">
    <header class="hd">
      <span class="ey gd">{pl.era}</span><h1>Steel & Gold Inlay</h1><p>Archival registry of chisel-hatched Toledo damascene plates.</p>
      <div class="rb" aria-hidden="true"><div class="rt"><span>TOLEDO · 24K INLAY · {pl.id} · </span><span>TOLEDO · 24K INLAY · {pl.id} · </span></div></div>
    </header>
    <section class="px" aria-live="polite">
      <div class="pb"><span class="ey">{pl.id}</span><span class="ey gd">{pl.mm}MM</span></div>
      <svg class="rs" viewBox="0 0 520 256" role="img" aria-label={pl.title}>
        <rect width="520" height="256" class="ir" />
        <g class="so">{#each pl.r as r (r)}<rect x={260 - r} y={128 - r} width={r * 2} height={r * 2} transform={`rotate(${tw + r * 0.5},260,128)`} class="in" />{/each}</g>
        <g class="si"><polygon points="260,36 352,128 260,220 168,128" class="in hi" /></g>
      </svg>
      <h2>{pl.title}</h2><p>{pl.note}</p>
      <div class="ms">{#each meta as [k, v] (k)}{@render metaCell(k, v)}{/each}</div>
    </section>
  </main>
</div>

<style>
  :global(:root){--bg:oklch(.13 .01 258);--sf:oklch(.17 .012 256);--ink:oklch(.955 .012 84);--mut:oklch(.84 .016 82);--gd:oklch(.8 .135 84);--ln:oklch(.32 .018 256);--fd:'Cormorant Garamond',serif;--fm:'JetBrains Mono Variable',monospace}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .fl{max-width:74rem;margin:0 auto;min-height:120svh;padding:clamp(1rem,2.4vw,1.6rem);box-sizing:border-box;display:grid;grid-template-columns:15rem 1fr;gap:1rem;align-items:start}
  .ix{position:sticky;top:1rem;display:grid;grid-template-columns:6px 1fr;gap:.5rem}
  .gg,.rb,.ib,.px,.rs{border:1px solid var(--ln)}
  .gg,.rb,.px{background:var(--sf)}
  .gg,.rb{overflow:hidden}
  .gf{width:100%;height:100%;transform-origin:top;transform:scaleY(.22);background:var(--gd)}
  .ls,.bd,.hd,.px,.ib,.mc{display:grid;gap:.38rem}
  .ey,.mc,.rt{font:400 .68rem/1.2 var(--fm);color:var(--mut)}
  .gd,.rt{color:var(--gd)}
  h1,h2,p{margin:0}
  h1{font:600 clamp(2.7rem,5vw,4rem)/.96 var(--fd)}
  h2{font:600 clamp(1.5rem,2.3vw,2rem)/1.06 var(--fd)}
  p{font-size:.96rem;color:var(--mut)}
  .rb{padding:.32rem 0}
  .rt{display:flex;width:max-content;white-space:nowrap;font-weight:600;letter-spacing:.12em}
  .ib,.px{border-radius:2px}
  .ib{text-align:left;padding:.52rem;background:var(--bg);color:var(--ink);cursor:pointer;gap:.1rem}
  .ib.on{background:var(--sf);border-color:var(--gd)}
  .it{font:600 1.05rem/1.2 var(--fd)}
  .px{padding:.76rem .84rem}
  .pb{display:flex;justify-content:space-between}
  .rs{width:100%;height:auto;display:block}
  .ir{fill:oklch(.115 .012 258)}
  .in{fill:oklch(.8 .135 84/.12);stroke:var(--gd);stroke-width:1.8}
  .in.hi{stroke:oklch(.92 .09 86);stroke-width:2.2}
  .ms{display:grid;grid-template-columns:repeat(3,1fr);gap:.36rem;padding-top:.38rem;border-top:1px solid var(--ln)}
  .mc{gap:.05rem}
  .mc strong{font-size:.82rem;color:var(--ink);font-variant-numeric:tabular-nums}
  :focus-visible{outline:2px solid var(--gd);outline-offset:2px}
  @media(max-width:840px){.fl,.ms{grid-template-columns:1fr}.ix{position:static}}
  @media(prefers-reduced-motion:reduce){.rt,.so,.si,.px,.gf,.in{transform:none!important;opacity:1!important}}
</style>"""
    return _make_row("v9_attach_09_toledo_damascene_folio", "T1", "motion_webgl", prompt, think, code)


# =============================================================================
# 10. Takon Paperitehdas · Tampere — Fourdrinier Calender Journal (GSAP T2 Daylight)
# =============================================================================
def build_10_tampere_papermill_journal() -> dict[str, Any]:
    prompt = (
        "Create a daylight T2 industrial editorial specimen for Takon Paperitehdas in Tampere showcasing Fourdrinier "
        "birch-pulp calendering using Svelte 5.60, TypeScript 7, GSAP + ScrollTrigger, and Lenis. Use `{@attach motionAttach}` "
        "(`Attachment<HTMLElement>`), `MediaQuery('(prefers-reduced-motion: reduce)')`, `$state.raw` nip specs, "
        "`{#snippet}`/`{@render}` gsm cards, birch/spruce OKLCH tokens (<=2px, zero blur), Fraunces, Plus Jakarta Sans, "
        "and JetBrains Mono, with rolling drums, `gsap.quickTo` caliper rule, and ScrollTrigger deckle bar."
    )
    think = (
        "Tampere Paper Mill: daylight birch/spruce OKLCH (`<=2px`), `{@attach motionAttach}` + `MediaQuery` + GSAP + Lenis, "
        "calender drums + `gsap.quickTo` caliper, `$state.raw` nip specs, `{#snippet}` gsm cards, teardown + `gsap.ticker.sleep()`."
    )
    code = r"""<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import Lenis from 'lenis';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const GR = [{ c: 'TK-120', n: 'Birch Offset', g: 120, u: 148, f: 'Cold Calender' }, { c: 'TK-240', n: 'Archival Board', g: 240, u: 312, f: 'Twin-Wire' }, { c: 'TK-310', n: 'Carton Duplex', g: 310, u: 425, f: 'High-Nip' }] as const;
  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(0), rd = $state.raw({ nip: 42, mpm: 680, cal: 0.148 });
  const cur = $derived(GR[idx]);

  let setX: ((v: number) => gsap.core.Tween) | null = null;
  const motionAttach: Attachment<HTMLElement> = (root) => {
    if (reduced.current) return;
    gsap.registerPlugin(ScrollTrigger);
    const lenis = new Lenis({ duration: 1, smoothWheel: true });
    lenis.on('scroll', ScrollTrigger.update);
    const onTick = (t: number) => lenis.raf(t * 1000);
    gsap.ticker.add(onTick);
    const ctx = gsap.context(() => {
      gsap.to('.da,.dc', { rotation: 360, transformOrigin: 'center', duration: 4.2, repeat: -1, ease: 'none' });
      gsap.to('.db', { rotation: -360, transformOrigin: 'center', duration: 3.8, repeat: -1, ease: 'none' });
      gsap.to('.wd', { strokeDashoffset: -96, duration: 1.4, repeat: -1, ease: 'none' });
      gsap.to('.tr', { xPercent: -25, duration: 4.5, repeat: -1, ease: 'none' });
      gsap.to('.pbx', { y: -9, duration: 2.2, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.dkb', { scaleX: 1, ease: 'none', scrollTrigger: { trigger: root, start: 'top top', end: 'bottom bottom', scrub: true } });
      const cm = root.querySelector('.cm');
      if (cm) setX = gsap.quickTo(cm, 'x', { duration: 0.3, ease: 'power3.out' });
    }, root);
    return () => { setX = null; gsap.ticker.remove(onTick); lenis.destroy(); ScrollTrigger.getAll().forEach((s) => s.kill()); ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  };
</script>

{#snippet gradeTile(g: (typeof GR)[number], i: number)}
  <button type="button" class={['gc', idx === i && 'on']} aria-pressed={idx === i} onclick={() => { idx = i; rd = { nip: 36 + i * 14, mpm: 720 - i * 85, cal: +(g.u / 1000).toFixed(3) }; }}>
    <span class="mn ac">{g.c} · {g.g}G</span><strong>{g.n}</strong><span class="ds">{g.f} · {g.u}µm</span>
  </button>
{/snippet}

<svelte:window onpointermove={(e) => setX?.((e.clientX / (innerWidth || 1) - 0.5) * 260)} />

<div class="ml" {@attach motionAttach}>
  <div class="dkt" aria-hidden="true"><div class="dkb"></div></div>
  <header class="ms">
    <div><span class="mn ac">TAKON · TAMPERE</span><h1>Fourdrinier Calender</h1><p>Birch pulp pressing and gloss-nip caliper telemetry.</p></div>
    <div class="rd">
      <div class="rp"><span class="mn">NIP</span><strong>{rd.nip}bar</strong></div>
      <div class="rp"><span class="mn">WEB</span><strong>{rd.mpm}m/m</strong></div>
      <div class="rp"><span class="mn">CAL</span><strong>{rd.cal}mm</strong></div>
    </div>
  </header>
  <div class="tk" aria-hidden="true"><div class="tr"><span>TAMPERE MILL · {cur.c} · {cur.g} GSM · </span><span>TAMPERE MILL · {cur.c} · {cur.g} GSM · </span></div></div>
  <section class="pbx" aria-label="Calender">
    <svg viewBox="0 0 720 220" class="psv" role="img" aria-label="Calender press">
      <rect width="720" height="220" class="kf" /><path d="M20,156H170L360,64L550,156H700" fill="none" class="wd" />
      {#each ([[170, 'da', 'dr'], [360, 'db', 'dr ad'], [550, 'dc', 'dr']] as const) as [cx, g, dc] (g)}<g class={g}><circle {cx} cy="110" r="46" class={dc} /><path d={`M${cx},64V156M${cx - 46},110H${cx + 46}`} class="sk" /></g>{/each}
      <g class="cm"><path d="M360,14V206" class="cl" /><rect x="348" y="14" width="24" height="9" class="ch" /></g>
    </svg>
  </section>
  <section class="gr" aria-label="Grades">{#each GR as g, i (g.c)}{@render gradeTile(g, i)}{/each}</section>
</div>

<style>
  :global(:root){--bg:oklch(.958 .015 86);--sf:oklch(.928 .018 84);--ink:oklch(.175 .032 156);--mut:oklch(.35 .032 154);--acc:oklch(.36 .095 152);--ln:oklch(.77 .024 84);--fd:'Fraunces Variable',serif;--fm:'JetBrains Mono Variable',monospace}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  .ml{max-width:74rem;margin:0 auto;min-height:120svh;padding:clamp(1rem,2.4vw,1.6rem);box-sizing:border-box;display:grid;gap:.7rem;align-content:start}
  .dkt,.rp,.tk,.pbx,.gc{border:1px solid var(--ln);background:var(--sf)}
  .dkt,.tk{overflow:hidden}
  .dkt{position:sticky;top:0;z-index:4;height:5px}
  .dkb{width:100%;height:100%;transform-origin:left;transform:scaleX(.18);background:var(--acc)}
  .ms{display:grid;grid-template-columns:1.4fr 1fr;gap:.7rem;align-items:end;padding-bottom:.56rem;border-bottom:2px solid var(--ink)}
  .mn,.rp strong,.tr{font-family:var(--fm)}
  .mn{display:block;font-size:.68rem;font-weight:600;color:var(--mut)}
  .ac,.tr{color:var(--acc)}
  h1,p{margin:0}
  h1{margin:.1rem 0 .14rem;font:600 clamp(2.5rem,4.5vw,3.6rem)/.98 var(--fd)}
  p{font-size:.95rem;color:var(--mut)}
  .rd,.gr{display:grid;grid-template-columns:repeat(3,1fr);gap:.4rem}
  .rp,.pbx,.gc{border-radius:2px}
  .rp,.gc{display:grid;gap:.12rem;padding:.5rem .58rem}
  .rp strong{font-size:.84rem;font-variant-numeric:tabular-nums}
  .tk{padding:.3rem 0}
  .tr{display:flex;width:max-content;white-space:nowrap;font-weight:600;font-size:.74rem;letter-spacing:.12em}
  .pbx{padding:.48rem}
  .psv{width:100%;height:auto;display:block}
  .kf{fill:oklch(.972 .01 86)}
  .wd{stroke:var(--acc);stroke-width:4;stroke-dasharray:14 10}
  .dr{fill:oklch(.91 .018 84);stroke:var(--ink);stroke-width:2.2}
  .ad{fill:oklch(.86 .038 150)}
  .sk{stroke:var(--ink);stroke-width:1.6}
  .cl{stroke:oklch(.45 .14 34);stroke-width:2;stroke-dasharray:5 4}
  .ch{fill:oklch(.45 .14 34)}
  .gc{text-align:left;color:var(--ink);cursor:pointer;padding:.62rem}
  .gc strong{font:600 1.08rem/1.2 var(--fd)}
  .ds{font-size:.8rem;color:var(--mut)}
  .gc.on{background:var(--ink);border-color:var(--ink);color:var(--bg)}
  .gc.on .ac,.gc.on .ds{color:oklch(.86 .016 86)}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:840px){.ms,.rd,.gr{grid-template-columns:1fr}}
  @media(prefers-reduced-motion:reduce){.da,.db,.dc,.wd,.tr,.dkb,.cm,.pbx{transform:none!important;animation:none!important;opacity:1!important}}
</style>"""
    return _make_row("v9_attach_10_tampere_papermill_journal", "T2", "motion_webgl", prompt, think, code)


# =============================================================================
# 11. Archivo Dolménico · Antequera — Solstice Megalithic Atlas (GSAP T1 Daylight)
# =============================================================================
def build_11_antequera_limestone_atlas() -> dict[str, Any]:
    prompt = (
        "Design a daylight T1 architectural alignment atlas for Archivo Dolménico in Antequera using Svelte 5.60, "
        "TypeScript 7, GSAP + ScrollTrigger, and Lenis. Use `{@attach motionAttach}` (`Attachment<HTMLElement>`), "
        "`MediaQuery('(prefers-reduced-motion: reduce)')`, `$state.raw` for chamber alignment readings, and "
        "`{#snippet}`/`{@render}` for monument cards. Style with Andalusian limestone chalk and deep olive-umber "
        "OKLCH tokens (<=2px corners, zero blur), Instrument Serif 400 display, Archivo Variable copy, and "
        "JetBrains Mono Variable bearings. Animate a sweeping solstice beam, rotating compass vernier, continuous "
        "bearing tape, and ScrollTrigger azimuth progress rail with full cleanup and `gsap.ticker.sleep()`."
    )
    think = (
        "Antequera Megalithic Atlas: daylight limestone/olive OKLCH (`<=2px`, Instrument Serif 400/Archivo/JetBrains Mono). "
        "Mount GSAP + ScrollTrigger + Lenis via `{@attach motionAttach}` + `MediaQuery`, orbit vernier, drift solstice beam, "
        "`$state.raw` bearings, `{#snippet}` monument cards, full cleanup with `gsap.ticker.sleep()`."
    )
    code = r"""<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import Lenis from 'lenis';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const DL = [
    { id: 'AQ-01', n: 'Dolmen de Menga', az: 45.2, len: 27.5, tg: 'Peña Massif', nt: 'Thirty-two orthostats align axially with the limestone massif.' },
    { id: 'AQ-02', n: 'Dolmen de Viera', az: 96.4, len: 21.4, tg: 'Equinox Dawn', nt: 'Slab corridor channels direct equinoctial sunrise onto the backstone.' },
    { id: 'AQ-03', n: 'El Romeral Tholos', az: 199.1, len: 34.0, tg: 'Camorro Peak', nt: 'Corbelled dome turns southward toward El Torcal karst summit.' }
  ] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(0);
  let brg = $state.raw({ deg: 45.2, span: 27.5, cap: 180 });
  const cur = $derived(DL[idx]);
  function pick(i: number): void { idx = i; const d = DL[i]; brg = { deg: d.az, span: d.len, cap: i === 0 ? 180 : i === 1 ? 42 : 24 }; }

  const motionAttach: Attachment<HTMLElement> = (root) => {
    if (reduced.current) return;
    gsap.registerPlugin(ScrollTrigger);
    const lenis = new Lenis({ duration: 1, smoothWheel: true });
    lenis.on('scroll', ScrollTrigger.update);
    const onTick = (t: number) => lenis.raf(t * 1000);
    gsap.ticker.add(onTick);
    const ctx = gsap.context(() => {
      gsap.to('.vr', { rotation: 360, transformOrigin: '130px 125px', duration: 8, repeat: -1, ease: 'none' });
      gsap.to('.sb', { x: 64, duration: 2.1, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.dg', { y: -10, duration: 2.3, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.ti', { xPercent: -25, duration: 4.5, repeat: -1, ease: 'none' });
      gsap.to('.af', { scaleX: 1, ease: 'none', scrollTrigger: { trigger: root, start: 'top top', end: 'bottom bottom', scrub: true } });
    }, root);
    return () => { gsap.ticker.remove(onTick); lenis.destroy(); ScrollTrigger.getAll().forEach((s) => s.kill()); ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  };
</script>

{#snippet monCard(d: (typeof DL)[number], i: number)}
  <button type="button" class={['dc', idx === i && 'on']} aria-pressed={idx === i} onclick={() => pick(i)}>
    <span class="mn ac">{d.id} · {d.az}°</span><strong>{d.n}</strong><span class="su">{d.tg} · {d.len}m</span>
  </button>
{/snippet}

<div class="at" {@attach motionAttach}>
  <div class="ab" aria-hidden="true"><div class="af"></div></div>
  <header class="tp"><span class="mn ac">ARCHIVO DOLMÉNICO · ANTEQUERA</span><h1>Megalithic Solstice Alignments</h1><p>Orthostat corridor surveys recording axial bearings across Andalusian karst.</p></header>
  <div class="ta" aria-hidden="true"><div class="ti"><span>MENGA 45.2° · VIERA 96.4° · ROMERAL 199.1° · </span><span>MENGA 45.2° · VIERA 96.4° · ROMERAL 199.1° · </span></div></div>
  <div class="cl">
    <section class="dg" aria-live="polite">
      <div class="dh"><span class="mn">{cur.id} · {cur.tg}</span><span class="mn ac">CAP {brg.cap}t</span></div>
      <svg viewBox="0 0 600 245" class="pl" role="img" aria-label={cur.n}>
        <rect width="600" height="245" class="ck" />
        <g class="vr"><circle cx="130" cy="125" r="74" class="rg" /><path d="M130,38V212" class="ax" /><polygon points="130,54 140,74 120,74" class="nd" /></g>
        <g><rect x="260" y="76" width="290" height="96" class="st" /><rect x="278" y="92" width="252" height="64" class="vd" /><polygon points="278,96 510,114 510,136 278,152" class="sb" /></g>
      </svg>
      <h2>{cur.n}</h2><p>{cur.nt}</p>
      <div class="sp"><span class="mn">AZ {brg.deg}°</span><span class="mn">SPAN {brg.span}m</span></div>
    </section>
    <aside class="pk" aria-label="Directory">{#each DL as d, i (d.id)}{@render monCard(d, i)}{/each}</aside>
  </div>
</div>

<style>
  :global(:root){--bg:oklch(.966 .009 92);--sf:oklch(.938 .013 90);--ink:oklch(.18 .028 118);--mut:oklch(.36 .028 115);--acc:oklch(.42 .09 112);--ln:oklch(.79 .018 92);--fd:'Instrument Serif',serif;--fm:'JetBrains Mono Variable',monospace}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Archivo Variable',sans-serif}
  .at{max-width:74rem;margin:0 auto;min-height:120svh;padding:clamp(1rem,2.4vw,1.6rem);box-sizing:border-box;display:grid;gap:.8rem;align-content:start}
  .ab,.ta,.dg,.pl,.dc{border:1px solid var(--ln)}
  .ab,.ta,.dg{background:var(--sf)}
  .ab,.ta{overflow:hidden}
  .ab{position:sticky;top:0;z-index:4;height:5px}
  .af{width:100%;height:100%;transform-origin:left;transform:scaleX(.2);background:var(--acc)}
  .tp,.dg,.pk,.dc{display:grid;gap:.44rem}
  .mn,.ti{font-family:var(--fm)}
  .mn{font-size:.7rem;font-weight:600;color:var(--mut);font-variant-numeric:tabular-nums}
  .ac,.ti{color:var(--acc)}
  h1,h2,p{margin:0}
  h1{font:400 clamp(2.85rem,5.2vw,4.2rem)/.95 var(--fd)}
  h2{font:400 clamp(1.7rem,2.5vw,2.15rem)/1.04 var(--fd)}
  p{font-size:.95rem;color:var(--mut)}
  .ta{padding:.36rem 0}
  .ti{display:flex;width:max-content;white-space:nowrap;font:600 .74rem/1 var(--fm);letter-spacing:.12em}
  .cl{display:grid;grid-template-columns:1.45fr 1fr;gap:.8rem;align-items:start}
  .dg,.dc{border-radius:2px}
  .dg{padding:.84rem .92rem}
  .dh,.sp{display:flex;justify-content:space-between;gap:.4rem}
  .sp{padding-top:.4rem;border-top:1px solid var(--ln)}
  .pl{width:100%;height:auto;display:block}
  .ck{fill:oklch(.98 .006 92)}
  .rg{fill:none;stroke:var(--ink);stroke-width:1.8;stroke-dasharray:6 4}
  .ax{stroke:var(--ln);stroke-width:1.3}
  .nd{fill:var(--acc)}
  .st{fill:oklch(.84 .02 92);stroke:var(--ink);stroke-width:2}
  .vd{fill:oklch(.24 .024 116)}
  .sb{fill:oklch(.75 .16 74/.78)}
  .dc{gap:.14rem;text-align:left;padding:.7rem .8rem;background:var(--bg);color:var(--ink);cursor:pointer}
  .dc strong{font:400 1.28rem/1.1 var(--fd)}
  .su{font-size:.8rem;color:var(--mut)}
  .dc.on{background:var(--ink);border-color:var(--ink);color:var(--bg)}
  .dc.on .ac,.dc.on .su{color:oklch(.86 .015 92)}
  button:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.cl{grid-template-columns:1fr}}
  @media(prefers-reduced-motion:reduce){.vr,.sb,.ti,.af,.dg{transform:none!important;opacity:1!important}}
</style>"""
    return _make_row("v9_attach_11_antequera_limestone_atlas", "T1", "motion_webgl", prompt, think, code)


# =============================================================================
# 12. Tähetorn Meridian Archive · Tartu — Struve Arc Triangulation (GSAP T2 Dark)
# =============================================================================
def build_12_tartu_meridian_almanac() -> dict[str, Any]:
    prompt = (
        "Build a dark T2 geodetic meridian almanac for Tähetorn Meridian Archive in Tartu on the Struve Geodetic Arc "
        "using Svelte 5.60, TypeScript 7, GSAP + ScrollTrigger, and Lenis. Use `{@attach motionAttach}` "
        "(`Attachment<HTMLElement>`), `MediaQuery('(prefers-reduced-motion: reduce)')`, `$state.raw` baseline metrics, "
        "`{#snippet}`/`{@render}` station cards, slate-indigo/vermilion OKLCH tokens (0px, zero blur), Syne, "
        "Rethink Sans, and JetBrains Mono, with vernier orbit, `gsap.quickTo` reticle, and `gsap.ticker.sleep()` teardown."
    )
    think = (
        "Tartu Struve Meridian: slate-indigo/vermilion OKLCH (`0px`), `{@attach motionAttach}` + `MediaQuery` + GSAP + Lenis, "
        "orbiting transit dial + `gsap.quickTo` reticle, `$state.raw` chord stats, `{#snippet}` cards, teardown + `gsap.ticker.sleep()`."
    )
    code = r"""<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import Lenis from 'lenis';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const ST = [{ c: 'ST-01', s: 'Tartu Dome', lt: '58°22′N', km: 4.51, er: 0.42, nt: 'Fraunhofer refractor meridian anchor.' }, { c: 'ST-02', s: 'Simuna Line', lt: '59°02′N', km: 4.51, er: 0.36, nt: 'Iron-bar baseline across winter plain.' }, { c: 'ST-03', s: 'Võivere Cairn', lt: '59°03′N', km: 11.8, er: 0.51, nt: 'North marker linking Gulf triangles.' }] as const;
  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(0), snap = $state.raw({ km: 4.51, err: 0.42, deg: 26.72 });
  const cur = $derived(ST[idx]);

  let mx: ((v: number) => gsap.core.Tween) | null = null;
  const motionAttach: Attachment<HTMLElement> = (root) => {
    if (reduced.current) return;
    gsap.registerPlugin(ScrollTrigger);
    const lenis = new Lenis({ duration: 1, smoothWheel: true });
    lenis.on('scroll', ScrollTrigger.update);
    const onTick = (t: number) => lenis.raf(t * 1000);
    gsap.ticker.add(onTick);
    const ctx = gsap.context(() => {
      gsap.to('.do', { rotation: 360, transformOrigin: '360px 120px', duration: 14, repeat: -1, ease: 'none' });
      gsap.to('.di', { rotation: -360, transformOrigin: '360px 120px', duration: 9, repeat: -1, ease: 'none' });
      gsap.to('.st', { x: 84, duration: 3.2, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.br', { xPercent: -25, duration: 7, repeat: -1, ease: 'none' });
      gsap.to('.af', { scaleX: 1, ease: 'none', scrollTrigger: { trigger: root, start: 'top top', end: 'bottom bottom', scrub: true } });
      const rt = root.querySelector('.rt');
      if (rt) mx = gsap.quickTo(rt, 'x', { duration: 0.3, ease: 'power3.out' });
    }, root);
    return () => { mx = null; gsap.ticker.remove(onTick); lenis.destroy(); ScrollTrigger.getAll().forEach((s) => s.kill()); ctx.revert(); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  };
</script>

{#snippet stCard(s: (typeof ST)[number], i: number)}
  <button type="button" class={['sc', idx === i && 'on']} aria-pressed={idx === i} onclick={() => { idx = i; snap = { km: s.km, err: s.er, deg: +(26.4 + i * 0.18).toFixed(2) }; }}>
    <span class="mn ac">{s.c} · {s.lt}</span><strong>{s.s}</strong><p>{s.nt}</p>
  </button>
{/snippet}

<svelte:window onpointermove={(e) => mx?.((e.clientX / (innerWidth || 1) - 0.5) * 240)} />

<div class="al" {@attach motionAttach}>
  <div class="at" aria-hidden="true"><div class="af"></div></div>
  <header class="ms">
    <div><span class="mn ac">TÄHETORN · TARTU</span><h1>Struve Geodetic Arc</h1><p>Triangulation baselines along the 26°43′E meridian.</p></div>
    <div class="rd">
      <div class="bx"><span class="mn">CHORD</span><strong>{snap.km}km</strong></div>
      <div class="bx"><span class="mn">ERR</span><strong>±{snap.err}″</strong></div>
      <div class="bx"><span class="mn">ARC</span><strong>{snap.deg}°E</strong></div>
    </div>
  </header>
  <div class="bn" aria-hidden="true"><div class="br"><span>TARTU MERIDIAN · {cur.c} · 2,820 KM · </span><span>TARTU MERIDIAN · {cur.c} · 2,820 KM · </span></div></div>
  <section class="tb" aria-label="Transit">
    <svg viewBox="0 0 720 240" class="ts" role="img" aria-label={cur.s}>
      <rect width="720" height="240" class="sk" /><path d="M360,0V240M0,120H720" class="md" />
      <g class="st"><path d="M60,64H560" class="wr" /><rect x="210" y="60" width="8" height="8" class="sr" /></g>
      <g class="do"><circle cx="360" cy="120" r="92" class="rg" /><path d="M360,20V40M360,200V220" class="tk" /></g>
      <g class="di"><polygon points="360,52 428,120 360,188 292,120" class="dm" /></g>
      <g class="rt"><rect x="344" y="104" width="32" height="32" class="rb" /><path d="M360,90V150M330,120H390" class="rc" /></g>
    </svg>
  </section>
  <section class="gd" aria-label="Stations">{#each ST as s, i (s.c)}{@render stCard(s, i)}{/each}</section>
</div>

<style>
  :global(:root){--bg:oklch(.13 .02 262);--sf:oklch(.17 .022 260);--ink:oklch(.955 .01 86);--mut:oklch(.84 .015 84);--acc:oklch(.69 .19 28);--ln:oklch(.32 .03 258);--fd:'Syne Variable',sans-serif;--fm:'JetBrains Mono Variable',monospace}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .al{max-width:76rem;margin:0 auto;min-height:120svh;padding:clamp(1rem,2.4vw,1.6rem);box-sizing:border-box;display:grid;gap:.72rem;align-content:start}
  .at,.bx,.bn,.tb,.sc{border:1px solid var(--ln);background:var(--sf);border-radius:0px}
  .at,.bn{overflow:hidden}
  .at{position:sticky;top:0;z-index:4;height:4px}
  .af{width:100%;height:100%;transform-origin:left;transform:scaleX(.2);background:var(--acc)}
  .ms{display:grid;grid-template-columns:1.4fr 1fr;gap:.75rem;align-items:end}
  .mn,.bx strong,.br{font-family:var(--fm)}
  .mn{display:block;font-size:.68rem;font-weight:600;color:var(--mut)}
  .ac,.br{color:var(--acc)}
  h1,p{margin:0}
  h1{margin:.12rem 0 .16rem;font:700 clamp(2.25rem,4.2vw,3.2rem)/.98 var(--fd)}
  .ms p{font-size:.94rem;color:var(--mut)}
  .rd,.gd{display:grid;grid-template-columns:repeat(3,1fr);gap:.4rem}
  .bx,.sc{display:grid;gap:.14rem;padding:.5rem .58rem}
  .bx strong{font-size:.84rem;font-variant-numeric:tabular-nums}
  .bn{padding:.32rem 0}
  .br{display:flex;width:max-content;white-space:nowrap;font-weight:600;font-size:.74rem;letter-spacing:.12em}
  .tb{padding:.48rem}
  .ts{width:100%;height:auto;display:block}
  .sk{fill:oklch(.11 .02 262)}
  .md{stroke:oklch(.3 .03 258);stroke-width:1.2}
  .wr{stroke:oklch(.45 .04 252);stroke-dasharray:4 6}
  .sr{fill:oklch(.95 .02 86)}
  .rg,.rb{fill:none;stroke:oklch(.88 .02 86);stroke-width:1.6}
  .rg{stroke-dasharray:10 6}
  .tk,.rc{stroke:var(--acc);stroke-width:2}
  .dm{fill:oklch(.69 .19 28/.14);stroke:var(--acc);stroke-width:1.8}
  .sc{text-align:left;color:var(--ink);cursor:pointer;padding:.68rem;align-content:start}
  .sc strong{font:700 1rem/1.2 var(--fd)}
  .sc p{font-size:.82rem;color:var(--mut)}
  .sc.on{border-color:var(--acc);background:oklch(.2 .028 260)}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.ms,.rd,.gd{grid-template-columns:1fr}}
  @media(prefers-reduced-motion:reduce){.do,.di,.st,.br,.af,.rt{transform:none!important;opacity:1!important}}
</style>"""
    return _make_row("v9_attach_12_tartu_meridian_almanac", "T2", "motion_webgl", prompt, think, code)


# =============================================================================
# 13. Bałtycki Terminal · Gdynia — Container Slot Index Desk (LWC T0 Daylight)
# =============================================================================
def build_13_gdynia_container_freight() -> dict[str, Any]:
    prompt = (
        "Build a daylight T0 maritime terminal analytics desk for Bałtycki Terminal Kontenerowy in Gdynia using "
        "Svelte 5.60, TypeScript 7, and `lightweight-charts` v5.4 (`AreaSeries` paired with a dashed `LineSeries` "
        "contract benchmark). Use `{@attach chartAttach}` (`Attachment<HTMLDivElement>`), `ColorType.Solid`, "
        "`import type` for `IChartApi`/`ISeriesApi`/`UTCTimestamp`, `$state.raw` for series datasets, `{#snippet}`/`{@render}` "
        "for KPI cards, `ResizeObserver`, `chart.remove()`, and a semantic `<table>` with `tabular-nums`. Style "
        "with port chalk and deep cobalt-maritime OKLCH tokens (0px corners, zero blur), Space Grotesk Variable "
        "headings, Rethink Sans Variable copy, and JetBrains Mono Variable numbers."
    )
    think = (
        "Gdynia Container Desk: daylight cobalt-chalk OKLCH (`0px`), `{@attach chartAttach}` (`ColorType.Solid`, `import type`), "
        "`AreaSeries` + dashed `LineSeries`, `$state.raw` points in `$effect`, `{#snippet}` KPIs, `ResizeObserver`, `chart.remove()`, tabular-nums table."
    )
    code = r"""<script lang="ts">
  import { AreaSeries, ColorType, createChart, LineSeries, LineStyle } from 'lightweight-charts';
  import type { IChartApi, ISeriesApi, UTCTimestamp } from 'lightweight-charts';
  import type { Attachment } from 'svelte/attachments';

  type Lane = 'feeder' | 'reefer' | 'rail';
  interface Pt { time: UTCTimestamp; spot: number; bench: number; }
  const LN = { feeder: ['Baltic Feeder', 1480, 1520, 34.2], reefer: ['Cold-Chain', 2190, 2240, 29.8], rail: ['Intermodal', 1120, 1150, 41.5] } as const;
  const QY = [{ id: 'GDY-Q1', l: 'feeder', v: 'MV Helgoland', teu: 1840, h: 14.2 }, { id: 'GDY-Q2', l: 'reefer', v: 'MV Pomerania', teu: 1290, h: 11.8 }, { id: 'GDY-Q4', l: 'rail', v: 'Train 408', teu: 920, h: 6.4 }] as const;

  function curve(k: Lane, n: number): readonly Pt[] {
    const s = LN[k];
    return Array.from({ length: n }, (_, i) => ({ time: (1764547200 + i * 86400) as UTCTimestamp, spot: +(s[1] + Math.sin(i * 0.36) * 68 + Math.cos(i * 0.17) * 29 + i * 2.4).toFixed(2), bench: +(s[2] + Math.sin(i * 0.15) * 18 + i * 1.6).toFixed(2) }));
  }

  let lane = $state<Lane>('feeder'), win = $state<21 | 45 | 90>(45), pts = $state.raw<readonly Pt[]>(curve('feeder', 45));
  const spec = $derived(LN[lane]), last = $derived(pts[pts.length - 1]), diff = $derived(+(last.spot - last.bench).toFixed(2));
  function setLane(k: Lane) { lane = k; pts = curve(k, win); }
  function setWin(h: 21 | 45 | 90) { win = h; pts = curve(lane, h); }

  const rf = { c: null as IChartApi | null, a: null as ISeriesApi<'Area'> | null, b: null as ISeriesApi<'Line'> | null };
  $effect(() => {
    const d = pts; if (!rf.c || !rf.a || !rf.b) return;
    rf.a.setData(d.map((p) => ({ time: p.time, value: p.spot })));
    rf.b.setData(d.map((p) => ({ time: p.time, value: p.bench })));
    rf.c.timeScale().fitContent();
  });

  const chartAttach: Attachment<HTMLDivElement> = (host) => {
    const chart: IChartApi = createChart(host, {
      width: Math.max(260, Math.floor(host.clientWidth)), height: 260,
      layout: { background: { type: ColorType.Solid, color: 'rgb(251,252,254)' }, textColor: 'rgb(22,34,52)' },
      grid: { vertLines: { color: 'rgb(224,230,238)' }, horzLines: { color: 'rgb(224,230,238)' } }
    });
    rf.c = chart;
    rf.a = chart.addSeries(AreaSeries, { lineColor: 'rgb(29,78,137)', topColor: 'rgba(29,78,137,0.28)', bottomColor: 'rgba(29,78,137,0.04)' });
    rf.b = chart.addSeries(LineSeries, { color: 'rgb(168,76,36)', lineStyle: LineStyle.Dashed });
    const ro = new ResizeObserver((e) => { const w = e[0]?.contentRect.width; if (w && w > 0) chart.applyOptions({ width: Math.floor(w) }); });
    ro.observe(host);
    return () => { ro.disconnect(); rf.c = null; rf.a = null; rf.b = null; chart.remove(); };
  };
</script>

{#snippet kpi(k: string, v: string)}<article class="kp"><span class="mn">{k}</span><strong>{v}</strong></article>{/snippet}

<main class="dk">
  <header class="ms">
    <div><span class="mn ac">BAŁTYCKI TERMINAL · GDYNIA</span><h1>Container Slot Index</h1><p>Daily 40ft slot clearing rates against Baltic contract indices.</p></div>
    <div class="rw" role="group" aria-label="Lane">{#each (['feeder', 'reefer', 'rail'] as const) as k (k)}<button type="button" class={['bt', lane === k && 'on']} onclick={() => setLane(k)}>{LN[k][0]}</button>{/each}</div>
  </header>
  <section class="kps" aria-label="KPIs">{@render kpi('SPOT', `$${last.spot.toFixed(0)}`)}{@render kpi('BENCH', `$${last.bench.toFixed(0)}`)}{@render kpi('SPREAD', `${diff >= 0 ? '+' : ''}$${diff.toFixed(0)}`)}{@render kpi('CRANE', `${spec[3]} mph`)}</section>
  <section class="pn">
    <div class="pb"><h2>{spec[0]} Curve ({win}D)</h2><div class="rw" role="group" aria-label="Window">{#each ([21, 45, 90] as const) as h (h)}<button type="button" class={['bt sm', win === h && 'on']} onclick={() => setWin(h)}>{h}D</button>{/each}</div></div>
    <div class="ch" {@attach chartAttach}></div>
  </section>
  <section class="pn">
    <h2>Quay Allocation</h2>
    <div class="ts"><table>
      <thead><tr><th scope="col">Berth</th><th scope="col">Consist</th><th scope="col">TEU</th><th scope="col">Dwell</th></tr></thead>
      <tbody>{#each QY as r (r.id)}<tr class={[r.l === lane && 'hi']}><td class="mn">{r.id}</td><td>{r.v}</td><td class="mn rt">{r.teu.toLocaleString()}</td><td class="mn rt">{r.h}h</td></tr>{/each}</tbody>
    </table></div>
  </section>
</main>

<style>
  :global(:root){--bg:oklch(.974 .005 240);--sf:oklch(.994 .002 240);--ink:oklch(.16 .022 252);--mut:oklch(.36 .022 252);--acc:oklch(.39 .115 252);--ln:oklch(.82 .012 242);--fd:'Space Grotesk Variable',sans-serif;--fm:'JetBrains Mono Variable',monospace}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .dk{max-width:74rem;margin:0 auto;padding:clamp(1rem,2.4vw,1.6rem);box-sizing:border-box;display:grid;gap:.7rem}
  .ms,.pb,.rw{display:flex;flex-wrap:wrap;gap:.3rem;justify-content:space-between;align-items:center}
  .ms{padding-bottom:.58rem;border-bottom:2px solid var(--ink)}
  .pb{margin-bottom:.38rem}
  .mn,.kp strong,th{font-family:var(--fm)}
  .mn{font-size:.68rem;font-weight:600;color:var(--mut)}
  .ac{color:var(--acc)}
  h1,h2,p{margin:0}
  h1{margin-top:.1rem;font:700 clamp(2rem,3.2vw,2.45rem)/1.05 var(--fd)}
  h2{font:700 1rem/1.2 var(--fd);margin-bottom:.36rem}
  .pb h2{margin-bottom:0}
  .ms p{margin-top:.16rem;font-size:.94rem;color:var(--mut)}
  .bt,.kp,.pn{border:1px solid var(--ln);border-radius:0px;background:var(--sf);color:var(--ink)}
  .bt{padding:.34rem .56rem;font:600 .78rem/1 inherit;cursor:pointer}
  .bt.sm{padding:.24rem .42rem;font-family:var(--fm);font-size:.72rem}
  .bt.on{background:var(--acc);border-color:var(--acc);color:var(--sf)}
  .kps{display:grid;grid-template-columns:repeat(4,1fr);gap:.42rem}
  .kp{padding:.54rem .64rem;display:grid;gap:.1rem}
  .kp strong{font-size:1.18rem;font-variant-numeric:tabular-nums}
  .pn{min-width:0;padding:.7rem .8rem}
  .ch{width:100%;height:260px}
  .ts{overflow-x:auto}
  table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
  th,td{padding:.38rem .46rem;text-align:left;border-bottom:1px solid var(--ln);font-size:.84rem;white-space:nowrap}
  th{font-size:.68rem;text-transform:uppercase;color:var(--mut);background:oklch(.945 .008 240)}
  tr.hi td{background:oklch(.945 .018 248);font-weight:600}
  .rt{text-align:right}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:760px){.kps{grid-template-columns:1fr 1fr}}
</style>"""
    return _make_row("v9_attach_13_gdynia_container_freight", "T0", "enterprise_editorial", prompt, think, code)


# =============================================================================
# 14. Tiroler Wasserkraft · Innsbruck — Alpine Pumped-Storage OHLC (LWC T0 Dark)
# =============================================================================
def build_14_innsbruck_alpine_hydro() -> dict[str, Any]:
    prompt = (
        "Design a dark-mode T0 alpine pumped-storage dispatch desk for Tiroler Wasserkraft in Innsbruck using "
        "Svelte 5.60, TypeScript 7, and `lightweight-charts` v5.4 (`CandlestickSeries` + `HistogramSeries` volume). "
        "Use `{@attach chartAttach}` (`Attachment<HTMLDivElement>`), `ColorType.Solid`, `import type` for "
        "`IChartApi`/`ISeriesApi`/`UTCTimestamp`, `$state.raw` candles, `{#snippet}`/`{@render}` KPI tiles, "
        "`ResizeObserver`, `chart.remove()`, semantic tabular-nums `<table>`, slate/teal OKLCH (2px, zero blur), "
        "Archivo, Plus Jakarta Sans, and JetBrains Mono."
    )
    think = (
        "Innsbruck Hydro: slate/teal OKLCH (`2px`), `{@attach chartAttach}` (`ColorType.Solid`, `import type`) with "
        "`CandlestickSeries` + `HistogramSeries`, `$state.raw` bars, `{#snippet}` tiles, `ResizeObserver`, `chart.remove()`, tabular-nums table."
    )
    code = r"""<script lang="ts">
  import { CandlestickSeries, ColorType, createChart, HistogramSeries } from 'lightweight-charts';
  import type { IChartApi, ISeriesApi, UTCTimestamp } from 'lightweight-charts';
  import type { Attachment } from 'svelte/attachments';

  type Plant = 'sellrain' | 'kaunertal' | 'zillertal';
  interface Bar { time: UTCTimestamp; o: number; h: number; l: number; c: number; v: number; }
  const PL = { sellrain: ['Sellrain-Silz', 1258, 94.5], kaunertal: ['Kaunertal', 895, 88.2], zillertal: ['Mayrhofen', 470, 82.8] } as const;
  const UN = [{ u: 'TI-S1', p: 'sellrain', m: 'Generate', mw: 312, ef: '84.6%' }, { u: 'TI-K2', p: 'kaunertal', m: 'Pump', mw: -180, ef: '81.2%' }, { u: 'TI-Z4', p: 'zillertal', m: 'Spin Res', mw: 148, ef: '83.1%' }] as const;

  function makeBars(id: Plant, n: number): readonly Bar[] {
    let p: number = PL[id][2];
    return Array.from({ length: n }, (_, i) => {
      const dr = Math.sin(i * 0.42 + id.length) * 4.8 + Math.cos(i * 0.21) * 2.6, o = +p.toFixed(2), c = +(o + dr).toFixed(2); p = c;
      return { time: (1764806400 + i * 86400) as UTCTimestamp, o, h: +(Math.max(o, c) + 2.2).toFixed(2), l: +(Math.min(o, c) - 2.1).toFixed(2), c, v: Math.round(180 + Math.abs(dr) * 40) };
    });
  }

  let plant = $state<Plant>('sellrain'), span = $state<24 | 48>(24), bars = $state.raw<readonly Bar[]>(makeBars('sellrain', 24));
  const spec = $derived(PL[plant]), last = $derived(bars[bars.length - 1]), chg = $derived(+(last.c - last.o).toFixed(2));
  const rf = { ch: null as IChartApi | null, cd: null as ISeriesApi<'Candlestick'> | null, vl: null as ISeriesApi<'Histogram'> | null };

  $effect(() => {
    const d = bars; if (!rf.ch || !rf.cd || !rf.vl) return;
    rf.cd.setData(d.map((b) => ({ time: b.time, open: b.o, high: b.h, low: b.l, close: b.c })));
    rf.vl.setData(d.map((b) => ({ time: b.time, value: b.v, color: b.c >= b.o ? 'rgba(64,188,174,.36)' : 'rgba(226,108,92,.36)' })));
    rf.ch.timeScale().fitContent();
  });

  const chartAttach: Attachment<HTMLDivElement> = (host) => {
    const chart: IChartApi = createChart(host, {
      width: Math.max(260, Math.floor(host.clientWidth)), height: 256,
      layout: { background: { type: ColorType.Solid, color: 'rgb(20,26,34)' }, textColor: 'rgb(220,232,240)' },
      grid: { vertLines: { color: 'rgb(36,46,58)' }, horzLines: { color: 'rgb(36,46,58)' } }
    });
    rf.ch = chart;
    rf.cd = chart.addSeries(CandlestickSeries, { upColor: 'rgb(64,188,174)', downColor: 'rgb(226,108,92)', borderVisible: false });
    rf.vl = chart.addSeries(HistogramSeries, { priceFormat: { type: 'volume' }, priceScaleId: '' });
    rf.vl.priceScale().applyOptions({ scaleMargins: { top: 0.78, bottom: 0 } });
    const ro = new ResizeObserver((e) => { const w = e[0]?.contentRect.width; if (w && w > 0) chart.applyOptions({ width: Math.floor(w) }); });
    ro.observe(host);
    return () => { ro.disconnect(); rf.ch = rf.cd = rf.vl = null; chart.remove(); };
  };
</script>

{#snippet tile(k: string, v: string)}<div class="tl"><span class="mn">{k}</span><strong>{v}</strong></div>{/snippet}

<div class="cs">
  <aside class="rl">
    <header class="hd"><span class="mn ac">WASSERKRAFT · INNSBRUCK</span><h1>Alpine Hydro OHLC</h1><p>Pumped-storage candles & discharge.</p></header>
    <div class="pl" role="group" aria-label="Plant">{#each (['sellrain', 'kaunertal', 'zillertal'] as const) as id (id)}<button type="button" class={['pb', plant === id && 'on']} onclick={() => { plant = id; bars = makeBars(id, span); }}>{PL[id][0]}</button>{/each}</div>
    <div class="ts">{@render tile('CLEAR', `€${last.c}`)}{@render tile('CHG', `${chg >= 0 ? '+' : ''}€${chg}`)}{@render tile('HEAD', `${spec[1]}m`)}</div>
  </aside>
  <main class="mc">
    <section class="cd">
      <div class="cb"><h2>{spec[0]} OHLC</h2><div class="wr">{#each ([24, 48] as const) as n (n)}<button type="button" class={['wb', span === n && 'on']} onclick={() => { span = n; bars = makeBars(plant, n); }}>{n}D</button>{/each}</div></div>
      <div class="ch" {@attach chartAttach}></div>
    </section>
    <section class="cd">
      <h2>Turbine Dispatch</h2>
      <div class="tbx"><table>
        <thead><tr><th>Unit</th><th>Mode</th><th>MW</th><th>Eff</th></tr></thead>
        <tbody>{#each UN as r (r.u)}<tr class={[r.p === plant && 'hi']}><td class="mn">{r.u}</td><td>{r.m}</td><td class="mn rt">{r.mw}</td><td class="mn rt">{r.ef}</td></tr>{/each}</tbody>
      </table></div>
    </section>
  </main>
</div>

<style>
  :global(:root){--bg:oklch(.13 .014 242);--pn:oklch(.168 .016 242);--ink:oklch(.955 .008 215);--mut:oklch(.835 .012 220);--acc:oklch(.76 .115 182);--ln:oklch(.31 .022 240);--fd:'Archivo Variable',sans-serif;--fm:'JetBrains Mono Variable',monospace}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  .cs{max-width:76rem;margin:0 auto;min-height:100svh;padding:1rem;box-sizing:border-box;display:grid;grid-template-columns:17rem 1fr;gap:.7rem;align-items:start}
  .rl,.cd,.pb,.tl,.wb{border:1px solid var(--ln);border-radius:2px}
  .rl,.cd{background:var(--pn);padding:.7rem}
  .rl,.mc,.pl,.ts{display:grid;gap:.4rem;min-width:0}
  .mn,.tl strong,.wb,th{font-family:var(--fm)}
  .mn{font-size:.68rem;font-weight:600;color:var(--mut)}
  .ac{color:var(--acc)}
  h1,h2,p{margin:0}
  h1{margin:.08rem 0 .14rem;font:700 clamp(1.95rem,2.7vw,2.3rem)/1.05 var(--fd)}
  h2{font:700 1rem/1.2 var(--fd);margin-bottom:.32rem}
  .cb h2{margin:0}
  .hd p{font-size:.9rem;color:var(--mut)}
  .pb,.tl,.wb{background:var(--bg);color:var(--ink);padding:.36rem .46rem}
  .pb,.wb{cursor:pointer;font-weight:600}
  .pb{text-align:left;font-size:.82rem}
  .wb{padding:.22rem .42rem;font-size:.72rem}
  .tl,.cb,.wr{display:flex;gap:.26rem;align-items:center;justify-content:space-between}
  .cb{flex-wrap:wrap;margin-bottom:.34rem}
  .pb.on,.wb.on{background:var(--acc);border-color:var(--acc);color:oklch(.13 .014 242)}
  .tl strong{font-size:.9rem;font-variant-numeric:tabular-nums}
  .ch{width:100%;height:256px}
  .tbx{overflow-x:auto}
  table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
  th,td{padding:.36rem .44rem;text-align:left;border-bottom:1px solid var(--ln);font-size:.84rem;white-space:nowrap}
  th{font-size:.68rem;text-transform:uppercase;color:var(--mut);background:oklch(.2 .018 242)}
  tr.hi td{background:oklch(.22 .028 192);font-weight:600}
  .rt{text-align:right}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.cs{grid-template-columns:1fr}.ts{grid-template-columns:1fr 1fr}}
</style>"""
    return _make_row("v9_attach_14_innsbruck_alpine_hydro", "T0", "enterprise_editorial", prompt, think, code)


# =============================================================================
# 15. Laboratório Fotónica · Braga — Silicon Wafer Yield Baseline (LWC T0 Daylight)
# =============================================================================
def build_15_braga_silicon_metrology() -> dict[str, Any]:
    prompt = (
        "Build a daylight T0 photonic wafer metrology monitor for Laboratório Fotónica in Braga using Svelte 5.60, "
        "TypeScript 7, and `lightweight-charts` v5.4 (`BaselineSeries` splitting emerald above target yield and "
        "terracotta below target). Use `{@attach chartAttach}` (`Attachment<HTMLDivElement>`), `ColorType.Solid`, "
        "`import type` for `IChartApi`/`ISeriesApi`/`UTCTimestamp`, `$state.raw` for wafer yield runs, `{#snippet}`/`{@render}` "
        "for metrology KPIs, `ResizeObserver`, `chart.remove()`, and a sortable semantic tabular-nums lot `<table>`. "
        "Style with cleanroom alabaster and graphite-ochre OKLCH tokens (1px corners, zero blur), Bricolage Grotesque "
        "Variable headings, Rethink Sans Variable prose, and JetBrains Mono Variable numbers."
    )
    think = (
        "Braga Photonics Metrology: cleanroom alabaster/ochre OKLCH (`1px`, Bricolage Grotesque/Rethink Sans/JetBrains Mono). "
        "Mount `BaselineSeries` via `{@attach chartAttach}` (`ColorType.Solid`, `import type`), sync `$state.raw` yield runs "
        "in `$effect`, `{#snippet}` KPI cards, `ResizeObserver`, `chart.remove()`, sortable tabular-nums lot table."
    )
    code = r"""<script lang="ts">
  import { BaselineSeries, ColorType, createChart } from 'lightweight-charts';
  import type { IChartApi, ISeriesApi, UTCTimestamp } from 'lightweight-charts';
  import type { Attachment } from 'svelte/attachments';

  type Line = 'sin' | 'inp' | 'soi';
  interface Sample { time: UTCTimestamp; value: number; }
  const LN = { sin: ['SiN Waveguide', 94.8, 94.5, 220], inp: ['InP Laser', 89.2, 89.5, 1550], soi: ['SOI Modulator', 92.6, 92.4, 1310] } as const;
  const LT = [{ lot: 'BRG-4410', l: 'sin' as Line, w: 25, y: 96.4, d: 0.14 }, { lot: 'BRG-4418', l: 'inp' as Line, w: 18, y: 88.7, d: 0.39 }, { lot: 'BRG-4422', l: 'soi' as Line, w: 25, y: 93.8, d: 0.21 }] as const;

  function gen(k: Line, n: number): readonly Sample[] {
    const b = LN[k][1];
    return Array.from({ length: n }, (_, i) => ({ time: (1765065600 + i * 86400) as UTCTimestamp, value: +(b + Math.sin(i * 0.44) * 2.1 + Math.cos(i * 0.23) * 0.9).toFixed(2) }));
  }

  let key = $state<Line>('sin');
  let desc = $state(true);
  let runs = $state.raw<readonly Sample[]>(gen('sin', 35));
  const spec = $derived(LN[key]);
  const avg = $derived(+(runs.reduce((a, b) => a + b.value, 0) / runs.length).toFixed(2));
  const last = $derived(runs[runs.length - 1].value);
  const rows = $derived([...LT].sort((a, b) => (desc ? b.y - a.y : a.y - b.y)));
  function pick(k: Line): void { key = k; runs = gen(k, 35); }

  const rf = { c: null as IChartApi | null, s: null as ISeriesApi<'Baseline'> | null };
  $effect(() => {
    const pts = runs, tgt = LN[key][2]; if (!rf.c || !rf.s) return;
    rf.s.applyOptions({ baseValue: { type: 'price', price: tgt } });
    rf.s.setData([...pts]);
    rf.c.timeScale().fitContent();
  });

  const chartAttach: Attachment<HTMLDivElement> = (host) => {
    const chart: IChartApi = createChart(host, {
      width: Math.max(260, Math.floor(host.clientWidth)), height: 264,
      layout: { background: { type: ColorType.Solid, color: 'rgb(252,251,248)' }, textColor: 'rgb(28,30,34)', fontSize: 12 },
      grid: { vertLines: { color: 'rgb(228,224,216)' }, horzLines: { color: 'rgb(228,224,216)' } },
      rightPriceScale: { borderColor: 'rgb(198,194,186)' }
    });
    rf.c = chart;
    rf.s = chart.addSeries(BaselineSeries, {
      baseValue: { type: 'price', price: 94.5 }, topLineColor: 'rgb(30,126,88)', topFillColor1: 'rgba(30,126,88,0.28)', topFillColor2: 'rgba(30,126,88,0.04)',
      bottomLineColor: 'rgb(186,72,42)', bottomFillColor1: 'rgba(186,72,42,0.04)', bottomFillColor2: 'rgba(186,72,42,0.28)', lineWidth: 2
    });
    const ro = new ResizeObserver((e) => { const w = e[0]?.contentRect.width; if (w && w > 0) chart.applyOptions({ width: Math.floor(w) }); });
    ro.observe(host);
    return () => { ro.disconnect(); rf.c = null; rf.s = null; chart.remove(); };
  };
</script>

{#snippet pill(k: string, v: string)}<div class="mp"><span class="mn">{k}</span><strong>{v}</strong></div>{/snippet}

<main class="fb">
  <header class="tp">
    <div><span class="mn ac">LABORATÓRIO FOTÓNICA · BRAGA</span><h1>Wafer Yield Baseline</h1><p>Cleanroom optical die yield tracked against ISO Class 4 targets.</p></div>
    <div class="tb" role="group" aria-label="Line">{#each (['sin', 'inp', 'soi'] as const) as k (k)}<button type="button" class={['bt', key === k && 'on']} onclick={() => pick(k)}>{LN[k][0]}</button>{/each}</div>
  </header>
  <section class="kr" aria-label="KPIs">{@render pill('TARGET', `${spec[2]}%`)}{@render pill('MEAN', `${avg}%`)}{@render pill('LATEST', `${last}%`)}</section>
  <section class="bx">
    <div class="bh"><h2>{spec[0]} Yield (%)</h2><span class="mn">{spec[3]}nm</span></div>
    <div class="ch" {@attach chartAttach}></div>
  </section>
  <section class="bx">
    <div class="bh"><h2>Lot Metrology</h2><button type="button" class="sb" onclick={() => (desc = !desc)}>{desc ? 'High → Low' : 'Low → High'}</button></div>
    <div class="ts"><table>
      <thead><tr><th scope="col">Lot</th><th scope="col">Line</th><th scope="col">Wafers</th><th scope="col">Yield</th><th scope="col">Defects</th></tr></thead>
      <tbody>{#each rows as r (r.lot)}<tr class={[r.l === key && 'hi']}><td class="mn">{r.lot}</td><td>{LN[r.l][0]}</td><td class="mn rt">{r.w}</td><td class="mn rt">{r.y}%</td><td class="mn rt">{r.d}</td></tr>{/each}</tbody>
    </table></div>
  </section>
</main>

<style>
  :global(:root){--bg:oklch(.972 .005 88);--sf:oklch(.994 .002 88);--al:oklch(.946 .008 86);--ink:oklch(.165 .012 260);--mut:oklch(.36 .014 260);--acc:oklch(.45 .125 56);--ln:oklch(.82 .01 86);--fd:'Bricolage Grotesque Variable',sans-serif;--fm:'JetBrains Mono Variable',monospace}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .fb{max-width:74rem;margin:0 auto;padding:clamp(1rem,2.4vw,1.6rem);box-sizing:border-box;display:grid;gap:.74rem}
  .tp,.bh,.tb{display:flex;flex-wrap:wrap;gap:.32rem}
  .tp,.bh{justify-content:space-between;align-items:flex-end}
  .tp{padding-bottom:.62rem;border-bottom:2px solid var(--ink)}
  .bh{align-items:center;margin-bottom:.44rem}
  .mn,.mp strong,.sb,th{font-family:var(--fm)}
  .mn{font-size:.68rem;font-weight:600;color:var(--mut)}
  .ac{color:var(--acc)}
  h1,h2,p{margin:0}
  h1{margin-top:.12rem;font:700 clamp(2rem,3.2vw,2.45rem)/1.05 var(--fd)}
  h2{font:700 1rem/1.2 var(--fd)}
  .tp p{margin-top:.2rem;font-size:.94rem;color:var(--mut)}
  .bt,.sb,.mp,.bx{border:1px solid var(--ln);border-radius:1px;background:var(--sf);color:var(--ink)}
  .bt{padding:.36rem .62rem;font:600 .8rem/1 inherit;cursor:pointer}
  .bt.on{background:var(--ink);border-color:var(--ink);color:var(--sf)}
  .sb{padding:.26rem .5rem;font-size:.73rem;font-weight:600;cursor:pointer}
  .kr{display:grid;grid-template-columns:repeat(3,1fr);gap:.48rem}
  .mp{padding:.62rem .74rem;display:grid;gap:.1rem}
  .mp strong{font-size:1.22rem;font-variant-numeric:tabular-nums}
  .bx{min-width:0;padding:.76rem .86rem}
  .ch{width:100%;height:264px}
  .ts{overflow-x:auto}
  table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
  th,td{padding:.42rem .5rem;text-align:left;border-bottom:1px solid var(--ln);font-size:.84rem;white-space:nowrap}
  th{font-size:.68rem;text-transform:uppercase;color:var(--mut);background:var(--al)}
  tr.hi td{background:oklch(.95 .018 70);font-weight:600}
  .rt{text-align:right}
  button:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:720px){.kr{grid-template-columns:1fr}}
</style>"""
    return _make_row("v9_attach_15_braga_silicon_metrology", "T0", "enterprise_editorial", prompt, think, code)


# =============================================================================
# 16. Scotia HVDC Control · Halifax — Subsea Intertie Load Console (LWC T0 Dark)
# =============================================================================
def build_16_halifax_subsea_grid() -> dict[str, Any]:
    prompt = (
        "Create a dark-mode T0 subsea HVDC intertie load console for Scotia HVDC Control in Halifax using "
        "Svelte 5.60, TypeScript 7, and `lightweight-charts` v5.4 (`HistogramSeries` load bars overlaid with a "
        "`LineSeries` thermal ceiling). Use `{@attach chartAttach}` (`Attachment<HTMLDivElement>`), `ColorType.Solid`, "
        "`import type` for `IChartApi`/`ISeriesApi`/`UTCTimestamp`, `$state.raw` for cable load telemetry, "
        "`{#snippet}`/`{@render}` for 4 telemetry cells, `ResizeObserver`, `chart.remove()`, and a semantic "
        "tabular-nums converter station `<table>`. Style with Atlantic abyssal-navy and amber-gold OKLCH tokens "
        "(2px corners, zero blur), Newsreader Variable headings, Plus Jakarta Sans Variable prose, and JetBrains Mono Variable specs."
    )
    think = (
        "Halifax HVDC: abyssal-navy/amber OKLCH (`2px`), `{@attach chartAttach}` (`ColorType.Solid`, `import type`), "
        "`HistogramSeries` + `LineSeries`, `$state.raw` loads in `$effect`, `{#snippet}` cells, `ResizeObserver`, `chart.remove()`, tabular-nums table."
    )
    code = r"""<script lang="ts">
  import { ColorType, createChart, HistogramSeries, LineSeries } from 'lightweight-charts';
  import type { IChartApi, ISeriesApi, UTCTimestamp } from 'lightweight-charts';
  import type { Attachment } from 'svelte/attachments';

  type Pole = 'pole1' | 'pole2' | 'bipole';
  interface LoadBar { time: UTCTimestamp; mw: number; cap: number; }
  const PL = { pole1: ['Pole 1 North', 200, 250, 196], pole2: ['Pole 2 South', 200, 250, 212], bipole: ['Bipole Total', 400, 500, 408] } as const;
  const ND = [{ id: 'HFX-W1', p: 'pole1', s: 'Woodbine', kv: '200kV', mw: 198, c: 41.2 }, { id: 'HFX-B2', p: 'pole2', s: 'Bottom Brook', kv: '200kV', mw: 214, c: 44.6 }, { id: 'HFX-CL', p: 'bipole', s: 'Cabot Link', kv: '400kV', mw: 412, c: 43.1 }] as const;

  function buildLoad(k: Pole, n: number): readonly LoadBar[] {
    const p = PL[k];
    return Array.from({ length: n }, (_, i) => {
      const cap = Math.round(p[2] - Math.sin(i * 0.18) * 8);
      return { time: (1765324800 + i * 86400) as UTCTimestamp, mw: Math.min(cap + 12, Math.round(p[3] + Math.sin(i * 0.41) * (p[2] * 0.14) + Math.cos(i * 0.24) * 14)), cap };
    });
  }

  let pole = $state<Pole>('bipole'), days = $state<20 | 40>(20), loads = $state.raw<readonly LoadBar[]>(buildLoad('bipole', 20));
  const spec = $derived(PL[pole]), last = $derived(loads[loads.length - 1]), margin = $derived(last.cap - last.mw);
  const rf = { c: null as IChartApi | null, h: null as ISeriesApi<'Histogram'> | null, l: null as ISeriesApi<'Line'> | null };

  $effect(() => {
    const d = loads; if (!rf.c || !rf.h || !rf.l) return;
    rf.h.setData(d.map((b) => ({ time: b.time, value: b.mw, color: b.mw > b.cap * 0.92 ? 'rgb(228,134,64)' : 'rgb(104,178,138)' })));
    rf.l.setData(d.map((b) => ({ time: b.time, value: b.cap })));
    rf.c.timeScale().fitContent();
  });

  const chartAttach: Attachment<HTMLDivElement> = (host) => {
    const chart: IChartApi = createChart(host, {
      width: Math.max(260, Math.floor(host.clientWidth)), height: 260,
      layout: { background: { type: ColorType.Solid, color: 'rgb(16,23,35)' }, textColor: 'rgb(226,232,240)' },
      grid: { vertLines: { color: 'rgb(30,42,60)' }, horzLines: { color: 'rgb(30,42,60)' } }
    });
    rf.c = chart;
    rf.h = chart.addSeries(HistogramSeries, { color: 'rgb(104,178,138)' });
    rf.l = chart.addSeries(LineSeries, { color: 'rgb(238,184,74)' });
    const ro = new ResizeObserver((e) => { const w = e[0]?.contentRect.width; if (w && w > 0) chart.applyOptions({ width: Math.floor(w) }); });
    ro.observe(host);
    return () => { ro.disconnect(); rf.c = null; rf.h = null; rf.l = null; chart.remove(); };
  };
</script>

{#snippet cell(k: string, v: string)}<article class="tc"><span class="mn">{k}</span><strong>{v}</strong></article>{/snippet}

<main class="go">
  <header class="hd">
    <div><span class="mn ac">SCOTIA HVDC · HALIFAX</span><h1>Subsea Cable Load Console</h1><p>Cabot Strait DC intertie power transfer against thermal ratings.</p></div>
    <div class="ct" role="group" aria-label="Pole">{#each (['pole1', 'pole2', 'bipole'] as const) as k (k)}<button type="button" class={['pb', pole === k && 'on']} onclick={() => { pole = k; loads = buildLoad(k, days); }}>{PL[k][0]}</button>{/each}</div>
  </header>
  <section class="tg" aria-label="Telemetry">{@render cell('LOAD', `${last.mw}MW`)}{@render cell('CAP', `${last.cap}MW`)}{@render cell('MARGIN', `${margin >= 0 ? '+' : ''}${margin}MW`)}{@render cell('DC', `${spec[1]}kV`)}</section>
  <section class="bx">
    <div class="br"><h2>{spec[0]} Load vs Limit (MW)</h2><div class="ct" role="group" aria-label="Window">{#each ([20, 40] as const) as d (d)}<button type="button" class={['pb sm', days === d && 'on']} onclick={() => { days = d; loads = buildLoad(pole, d); }}>{d}D</button>{/each}</div></div>
    <div class="ch" {@attach chartAttach}></div>
  </section>
  <section class="bx">
    <h2>Converter Stations</h2>
    <div class="ts"><table>
      <thead><tr><th scope="col">Node</th><th scope="col">Station</th><th scope="col">kV</th><th scope="col">Load</th><th scope="col">Core</th></tr></thead>
      <tbody>{#each ND as st (st.id)}<tr class={[st.p === pole && 'hi']}><td class="mn">{st.id}</td><td>{st.s}</td><td class="mn rt">{st.kv}</td><td class="mn rt">{st.mw}MW</td><td class="mn rt">{st.c}°C</td></tr>{/each}</tbody>
    </table></div>
  </section>
</main>

<style>
  :global(:root){--bg:oklch(.125 .02 252);--pn:oklch(.165 .022 250);--ink:oklch(.955 .01 86);--mut:oklch(.84 .014 228);--acc:oklch(.8 .14 78);--ln:oklch(.31 .03 248);--fd:'Newsreader Variable',serif;--fm:'JetBrains Mono Variable',monospace}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  .go{max-width:74rem;margin:0 auto;padding:clamp(1rem,2.4vw,1.6rem);box-sizing:border-box;display:grid;gap:.7rem}
  .hd,.br,.ct{display:flex;flex-wrap:wrap;gap:.3rem;justify-content:space-between;align-items:center}
  .hd{padding-bottom:.58rem;border-bottom:2px solid var(--acc)}
  .br{margin-bottom:.38rem}
  .mn,.tc strong,th{font-family:var(--fm)}
  .mn{font-size:.68rem;font-weight:600;color:var(--mut)}
  .ac{color:var(--acc)}
  h1,h2,p{margin:0}
  h1{margin-top:.1rem;font:600 clamp(2.1rem,3.4vw,2.6rem)/1.04 var(--fd)}
  h2{font:600 1.04rem/1.2 var(--fd);margin-bottom:.36rem}
  .br h2{margin-bottom:0}
  .hd p{margin-top:.16rem;font-size:.94rem;color:var(--mut)}
  .pb,.tc,.bx{border:1px solid var(--ln);border-radius:2px;background:var(--pn);color:var(--ink)}
  .pb{padding:.34rem .56rem;font:600 .78rem/1 inherit;cursor:pointer}
  .pb.sm{padding:.24rem .42rem;font-family:var(--fm);font-size:.72rem}
  .pb.on{background:var(--acc);border-color:var(--acc);color:oklch(.13 .02 252)}
  .tg{display:grid;grid-template-columns:repeat(4,1fr);gap:.42rem}
  .tc{padding:.54rem .64rem;display:grid;gap:.1rem}
  .tc strong{font-size:1.18rem;font-variant-numeric:tabular-nums}
  .bx{min-width:0;padding:.7rem .8rem}
  .ch{width:100%;height:260px}
  .ts{overflow-x:auto}
  table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
  th,td{padding:.38rem .46rem;text-align:left;border-bottom:1px solid var(--ln);font-size:.84rem;white-space:nowrap}
  th{font-size:.68rem;text-transform:uppercase;color:var(--mut);background:oklch(.2 .024 250)}
  tr.hi td{background:oklch(.23 .032 246);font-weight:600}
  .rt{text-align:right}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:760px){.tg{grid-template-columns:1fr 1fr}}
</style>"""
    return _make_row("v9_attach_16_halifax_subsea_grid", "T0", "enterprise_editorial", prompt, think, code)


def build_all_rows() -> list[dict[str, Any]]:
    return [
        # 4x OGL WebGL2 (T2/T3)
        build_01_coimbra_astrolabe_optics(),
        build_02_matera_karst_acoustics(),
        build_03_kanazawa_urushi_lacquer(),
        build_04_gdansk_amber_polarimetry(),
        # 4x Three.js 0.187.0 + GLSL (T3)
        build_05_kiel_hydrofoil_vortex(),
        build_06_carrara_quarry_strata(),
        build_07_cagliari_saltpan_photonics(),
        build_08_bratislava_danube_truss(),
        # 4x GSAP + Lenis Editorial (T1/T2)
        build_09_toledo_damascene_folio(),
        build_10_tampere_papermill_journal(),
        build_11_antequera_limestone_atlas(),
        build_12_tartu_meridian_almanac(),
        # 4x T0 Enterprise lightweight-charts@5.4.0
        build_13_gdynia_container_freight(),
        build_14_innsbruck_alpine_hydro(),
        build_15_braga_silicon_metrology(),
        build_16_halifax_subsea_grid(),
    ]


def _audit_universal_and_category_contract(row: dict[str, Any], svelte_code: str) -> list[str]:
    rid = str(row["id"])
    errs: list[str] = []
    if "{@attach " not in svelte_code:
        errs.append("missing_attach_directive")
    if "from 'svelte/attachments'" not in svelte_code:
        errs.append("missing_svelte_attachments_import")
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
        no_rm = re.sub(r"@media\s*\([^)]*prefers-reduced-motion[^)]*\)\s*\{(?:[^{}]*|\{[^{}]*\})*\}", "", css, flags=re.S)
        if "!important" in no_rm:
            errs.append("important_outside_reduced_motion")

    if "from 'ogl'" in svelte_code:
        if "MediaQuery" not in svelte_code or "from 'svelte/reactivity'" not in svelte_code:
            errs.append("ogl_missing_MediaQuery")
        if "renderer.setSize(" not in svelte_code:
            errs.append("ogl_missing_setSize")
        if "WEBGL_lose_context" not in svelte_code:
            errs.append("ogl_missing_lose_context")
        for bad in (".dispose(", ".destroy(", "renderer.resize(", "gl.resize("):
            if bad in svelte_code:
                errs.append(f"ogl_forbidden:{bad}")
    elif "from 'three'" in svelte_code:
        if "MediaQuery" not in svelte_code or "from 'svelte/reactivity'" not in svelte_code:
            errs.append("three_missing_MediaQuery")
        if "Attachment<HTMLCanvasElement>" not in svelte_code:
            errs.append("three_missing_canvas_attachment")
        if "renderer.dispose()" not in svelte_code or "renderer.forceContextLoss()" not in svelte_code:
            errs.append("three_missing_dispose_or_forceContextLoss")
    elif "from 'gsap'" in svelte_code:
        if "MediaQuery" not in svelte_code or "from 'svelte/reactivity'" not in svelte_code:
            errs.append("gsap_missing_MediaQuery")
        for req in ("ctx.revert()", "lenis.destroy()", "gsap.ticker.sleep()"):
            if req not in svelte_code:
                errs.append(f"gsap_missing:{req}")
    elif "from 'lightweight-charts'" in svelte_code:
        if "Attachment<HTMLDivElement>" not in svelte_code:
            errs.append("lwc_missing_div_attachment")
        for req in ("ColorType.Solid", "import type", "ResizeObserver", "chart.remove()", "<table", "tabular-nums"):
            if req not in svelte_code:
                errs.append(f"lwc_missing:{req}")
    else:
        errs.append("unknown_app_category")

    return [f"{rid}:{e}" for e in errs]


def _check_svelte_compiler(rows: list[dict[str, Any]]) -> list[str]:
    payload = [
        {"id": r["id"], "code": extract_files_from_row(r)["src/App.svelte"]}
        for r in rows
    ]
    in_p = Path("/tmp/v9_pack_attach_compiler_in.json")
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


def _verify_worker(item: tuple[str, dict[str, str], str, str]) -> dict[str, Any]:
    rid, files, tier, kind = item
    from visual_kinematics_verifier import verify_candidate

    res = verify_candidate(files, aesthetic_world=VERIFIER_WORLD, motion_tier=tier)
    rt = res.get("runtime") or {}
    hygiene = res.get("hygiene") or {}
    static_checks = res.get("static_checks") or {}
    return {
        "id": rid,
        "tier": tier,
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
        "min_canvas_host_coverage": rt.get("min_canvas_host_coverage", 1.0),
        "min_canvas_non_blank": rt.get("min_canvas_non_blank", 1.0),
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


def _row_kind(svelte_code: str) -> str:
    if "from 'ogl'" in svelte_code:
        return "ogl"
    if "from 'three'" in svelte_code:
        return "three"
    if "from 'gsap'" in svelte_code:
        return "gsap"
    return "lwc"


def main() -> int:
    t0 = time.perf_counter()
    rows = build_all_rows()
    print(f"[pack_attach_motion_ts7] Built {len(rows)} idiomatic Svelte 5.60 {{@attach}} apps", flush=True)

    # 1. Policy, forbidden-city, and strict universal + category contract audit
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
        contract_errs = _audit_universal_and_category_contract(r, files.get("src/App.svelte", ""))
        if contract_errs:
            print("CONTRACT FAIL:", contract_errs, flush=True)
            return 1

    # 2. Zero svelte/compiler errors and warnings (runes: true)
    comp_errs = _check_svelte_compiler(rows)
    print(f"[pack_attach_motion_ts7] svelte/compiler (runes:true): {len(rows) - len(comp_errs)}/{len(rows)} 0-warning clean", flush=True)
    if comp_errs:
        for ce in comp_errs:
            print("  COMPILER WARN/ERR:", ce, flush=True)
        return 1

    # 3. Benchmark leakage firewall
    fw = LeakageFirewall(BENCHMARK_PATHS)
    leak_rep = fw.check_corpus(rows, check_intra_clones=True)
    print(
        f"[pack_attach_motion_ts7] LeakageFirewall: passed={leak_rep['passed']} "
        f"leaks={len(leak_rep['leaks'])} entity_leaks={len(leak_rep['entity_leaks'])} "
        f"intra_clones={len(leak_rep['clones'])}",
        flush=True,
    )
    if not leak_rep["passed"]:
        print("LEAKAGE DETAIL:", json.dumps(leak_rep, indent=2), flush=True)
        return 1

    # 4. 5-shingle alpha-renamed Jaccard diversity (<0.45 pairwise across all 16 AND vs existing packs)
    dedup, dstats = cluster_dedup_rows(rows, threshold=0.45, max_per_cluster=1)
    sigs = [(r["id"], row_code_signature(r)) for r in rows]
    max_pair = (0.0, "", "")
    for i in range(len(sigs)):
        for j in range(i + 1, len(sigs)):
            sim = shingle_jaccard(sigs[i][1], sigs[j][1])
            if sim > max_pair[0]:
                max_pair = (sim, sigs[i][0], sigs[j][0])
    print(
        f"[pack_attach_motion_ts7] Standalone dedup (<0.45): {dstats} | "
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
        f"[pack_attach_motion_ts7] Cross-pack Jaccard vs {len(existing_rows)} existing rows: "
        f"max_sim={max_vs_ex[0]:.4f} ({max_vs_ex[1]} vs {max_vs_ex[2]}) | comb_clone_ratio={comb_stats['clone_ratio']}",
        flush=True,
    )
    if max_vs_ex[0] >= 0.45 or len(comb_dedup) != len(combined) or comb_stats["clone_ratio"] != 1.0:
        print("CROSS-PACK DIVERSITY FAIL!", flush=True)
        return 1

    # 5. Exact Qwen3.8 supervised token count check (~1,800-2,700 tokens)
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
    print(f"[pack_attach_motion_ts7] Qwen3.8 supervised tokens: min={min_sup} max={max_sup}", flush=True)
    for rid, c in tok_counts:
        flag = " [OUT]" if c < 1800 or c > 2700 else ""
        print(f"  [TOK] {rid}: {c}{flag}", flush=True)
    if max_sup > 2700 or min_sup < 1800:
        print(f"TOKEN BUDGET OUT OF RANGE: min={min_sup} max={max_sup} (target 1800-2700)", flush=True)
        return 1

    # 6. Real @sveltejs/mcp svelte-autofixer check (16/16 0-issue clean)
    items = [
        {"id": r["id"], "filename": "App.svelte", "code": extract_files_from_row(r)["src/App.svelte"]}
        for r in rows
    ]
    in_p = Path("/tmp/v9_pack_attach_af_in.json")
    out_p = Path("/tmp/v9_pack_attach_af_out.json")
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
        f"[pack_attach_motion_ts7] @sveltejs/mcp svelte-autofixer: "
        f"{len(items) - len(bad_af)}/{len(items)} 0-issue clean, "
        f"{len(items) - len(sugg_af)}/{len(items)} 0-suggestion clean",
        flush=True,
    )
    if bad_af:
        for b in bad_af:
            print("  AF ISSUE:", b["id"], b["issues"], flush=True)
        return 1

    # 7. 100% LIVE verify_candidate on all 16 apps (2 Chromium workers)
    jobs = []
    for r in rows:
        files = extract_files_from_row(r)
        jobs.append((r["id"], files, str(r["motion_tier"]), _row_kind(files["src/App.svelte"])))
    print(f"[pack_attach_motion_ts7] Running LIVE verify_candidate ({VERIFIER_WORLD}) on {len(jobs)} apps...", flush=True)
    v_res: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        futs = [pool.submit(_verify_worker, j) for j in jobs]
        for fut in as_completed(futs):
            rec = fut.result()
            v_res.append(rec)
            apca_b = rec["apca_body"]
            apca_s = f"{apca_b:.1f}" if isinstance(apca_b, (int, float)) else "None"
            print(
                f"  [{'PASS' if rec['passed'] else 'FAIL'}] {rec['id']} ({rec['kind']}/{rec['tier']}) "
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
    bad_cov = [
        x for x in v_res
        if x["kind"] in {"ogl", "three"}
        and (float(x["min_canvas_host_coverage"]) < 0.90 or float(x["min_canvas_non_blank"]) < 0.05)
    ]
    bad_motion = [
        x for x in v_res
        if (x["kind"] in {"ogl", "three"} and (float(x["delta_time"]) < 0.015 or float(x["reduced_motion_delta"]) > 0.01))
        or (x["kind"] == "gsap" and (max(float(x["delta_time"]), float(x["delta_pointer"])) < 0.012 or float(x["reduced_motion_delta"]) > 0.01))
        or (x["kind"] == "lwc" and float(x["reduced_motion_delta"]) > 0.01)
    ]

    print(
        f"[pack_attach_motion_ts7] Summary: pass={len(v_res) - len(failed)}/{len(v_res)} "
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
            print("BAD MOTION/RM:", [(x["id"], x["kind"], x["delta_time"], x["delta_pointer"], x["reduced_motion_delta"]) for x in bad_motion], flush=True)
        return 1

    write_jsonl(OUT_PATH, rows)
    print(f"[pack_attach_motion_ts7] CERTIFIED & WROTE {len(rows)} rows -> {OUT_PATH}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
