#!/usr/bin/env python3
"""Author & 100% live-verify the Forge-Design-27B v9 Three.js (`0.187.0`) + GLSL Stage v2 Pack.

Outputs `/Users/billyribeiro/forge-design-27b/data/release_v9/staging/pack_three_stage_v2.jsonl`
containing 10 genuinely diverse, single-file Svelte 5.60.2 + TypeScript 7 (`svelte-check --tsgo`)
T3 Three.js + custom GLSL `ShaderMaterial` 3D stage applications (`eval_bucket="motion_webgl"`):
  01. Palais Verriere (Lyon)         — Architectural Glass Atrium Optics
  02. Kourou Geodesy (French Guiana) — Orbital Lidar Point-Cloud Sphere
  03. Salzburg Chamber Acoustics     — Parametric Acoustic Ribbon Mesh
  04. Galleria Civica (Bologna)      — Kinetic Museum Sculpture Pedestal
  05. Sendai Crustal Array           — Seismic Terrain Displacement Grid
  06. Jena Photonik                  — Photonic Lens Prism Array
  07. Toulouse Aerolab               — Wind-Tunnel Streamline Field
  08. Glashutte Chronometrie         — Horological Gear Escapement Wireframe
  09. Tromso Cryo Archive            — Glacial Ice-Core Crystal Shader
  10. Biella Jacquard Mill           — Textile Loom Wave Surface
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
OUT_PATH = STAGING_DIR / "pack_three_stage_v2.jsonl"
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
VERIFICATION_WORLD = "W24_cinema_film_grain_vermilion"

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
# 01. Architectural Glass Atrium Optics — Palais Verriere (Lyon)
# =============================================================================
def build_01_glass_atrium_optics() -> dict[str, Any]:
    prompt = (
        "Build a T3 interactive 3D architectural glass atrium optics stage for Palais Verriere in Lyon "
        "using Svelte 5.60, TypeScript 7, and Three.js with custom GLSL ShaderMaterial glazing and animated "
        "solar optics. Include sky-condition presets (Zenith, Solstice, Overcast), a solar azimuth slider, "
        "pointer parallax, warm darkroom vermilion OKLCH tokens with crisp <=2px corners, "
        "prefers-reduced-motion static settlement, and complete Three.js WebGL disposal."
    )
    think = (
        "Three.js 0.187 vaulted glass atrium for Palais Verriere (Lyon) in vermilion OKLCH (`<=2px`, Fraunces/Rethink Sans/JetBrains Mono). "
        "GLSL Fresnel `ShaderMaterial` canopy + ribs over floor grid; sync `sky`/`az` to plain `ref` in separate `$effect`; settle on reduced motion; dispose meshes, `renderer.dispose()`, `renderer.forceContextLoss()`."
    )
    code = r"""<script lang="ts">
  import * as THREE from 'three';

  type SkyKey = 'zenith' | 'solstice' | 'overcast';
  const SKIES = { zenith: ['Zenith', 5800, 8420, [0.96, 0.42, 0.28]], solstice: ['Solstice', 4300, 6180, [0.98, 0.62, 0.24]], overcast: ['Overcast', 6900, 3290, [0.64, 0.78, 0.94]] } as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let sky = $state<SkyKey>('zenith'), az = $state(142);

  const cur = $derived(SKIES[sky]);
  const lux = $derived(Math.round(cur[2] * (0.68 + 0.32 * Math.sin((az * Math.PI) / 180))));
  const ref = { a: 2.48, c: SKIES.zenith[3] as readonly [number, number, number], px: 0 };

  $effect(() => { ref.a = (az * Math.PI) / 180; ref.c = SKIES[sky][3]; });

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true }); } catch { return; }
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene(); scene.background = new THREE.Color(0x141010);
    const cam = new THREE.PerspectiveCamera(44, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 80);
    const uT = { value: 0 }, uA = { value: ref.a }, uC = { value: new THREE.Vector3(...ref.c) };

    const gMat = new THREE.ShaderMaterial({
      transparent: true, side: THREE.DoubleSide, depthWrite: false, uniforms: { uT, uA, uC },
      vertexShader: `varying vec2 vU;varying vec3 vN,vW;void main(){vU=uv;vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;vN=normalize(mat3(modelMatrix)*normal);gl_Position=projectionMatrix*viewMatrix*w;}`,
      fragmentShader: `uniform float uT,uA;uniform vec3 uC;varying vec2 vU;varying vec3 vN,vW;
void main(){float fr=pow(1.-abs(dot(normalize(vN),normalize(cameraPosition-vW))),2.),sw=.5+.5*sin(vW.z*1.5+vU.x*8.-uT*1.6+uA),ml=smoothstep(.45,.495,abs(fract(vU.x*6.)-.5));
gl_FragColor=vec4(mix(vec3(.16,.17,.22),uC,fr*.68+sw*.32)+vec3(1.,.9,.8)*(sw*.2+ml*.36),.45+fr*.42+ml*.13);}`
    });

    const kl = new THREE.DirectionalLight(0xffe6d4, 2.2); kl.position.set(5, 8, 4);
    scene.add(new THREE.AmbientLight(0xd9c2b8, 0.7), kl, new THREE.GridHelper(18, 20, 0xd46346, 0x332826));

    const cGeo = new THREE.CylinderGeometry(3.8, 3.8, 12, 32, 4, true, -Math.PI / 2, Math.PI); cGeo.rotateZ(Math.PI / 2); cGeo.rotateY(Math.PI / 2);
    const cap = new THREE.Mesh(cGeo, gMat); cap.position.set(0, 0.15, -1.5); scene.add(cap);
    const rMat = new THREE.MeshStandardMaterial({ color: 0x453b3a, metalness: 0.75, roughness: 0.32 }), bMat = new THREE.MeshStandardMaterial({ color: 0xd9684a, metalness: 0.68, roughness: 0.28 });
    const aGeo = new THREE.TorusGeometry(3.84, 0.08, 8, 36, Math.PI);
    for (let i = 0; i < 6; i++) { const m = new THREE.Mesh(aGeo, i % 2 ? bMat : rMat); m.position.set(0, 0.15, -6.4 + i * 2.1); scene.add(m); }

    const red = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let raf = 0; const t0 = performance.now();
    const draw = (now: number): void => {
      const t = red ? 1.6 : (now - t0) * 0.001;
      uT.value = t; uA.value = ref.a; uC.value.set(...ref.c);
      cam.position.set(Math.sin(t * 0.55) * 0.95 + ref.px * 2, 2.25 + Math.cos(t * 0.42) * 0.22, 8.4);
      cam.lookAt(0, 1.45, -1.8); renderer.render(scene, cam);
      if (!red) raf = requestAnimationFrame(draw);
    };
    const fit = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; cam.aspect = w / h; cam.updateProjectionMatrix(); renderer.setSize(w, h, false); if (red) draw(t0); };
    const ro = new ResizeObserver(fit); ro.observe(host); fit(); draw(t0);

    return () => {
      cancelAnimationFrame(raf); ro.disconnect();
      scene.traverse((o) => { if (o instanceof THREE.Mesh || o instanceof THREE.Line) { o.geometry.dispose(); (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose()); } });
      renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove();
    };
  });
</script>

<main class="atr" onpointermove={(e) => (ref.px = e.clientX / (innerWidth || 1) - 0.5)}>
  <div class="gl" bind:this={hostEl}></div>
  <header class="crd hd"><p class="ey">PALAIS VERRIERE · LYON</p><h1>Glass Atrium Optics</h1><p class="cp">Vaulted Fresnel glazing with solar dispersion.</p></header>
  <section class="crd dk" aria-label="Solar optics">
    <div class="rw" role="group" aria-label="Sky">
      {#each (['zenith', 'solstice', 'overcast'] as const) as k (k)}<button type="button" class={['bt', sky === k && 'on']} onclick={() => (sky = k)}>{SKIES[k][0]}</button>{/each}
    </div>
    <label class="cl">Azimuth {az}°<input type="range" min="30" max="310" bind:value={az} /></label>
    <div class="mt"><span>{cur[1]} K</span><strong>{lux} lx</strong></div>
  </section>
</main>

<style>
  :global(:root){--bg:oklch(0.13 0.01 24);--pn:oklch(0.16 0.01 24/.94);--ink:oklch(0.96 0.01 68);--ac:oklch(0.67 0.21 28);--hi:oklch(0.86 0.12 38);--ln:oklch(0.34 0.02 26)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  *{box-sizing:border-box} h1,p{margin:0}
  .atr{position:relative;min-height:100svh;overflow:hidden;display:flex;flex-direction:column;justify-content:space-between;padding:1.1rem;gap:1rem}
  .gl{position:absolute;inset:0}
  .crd{position:relative;z-index:2;background:var(--pn);border:1px solid var(--ln);border-radius:2px;padding:.85rem}
  .hd{width:min(24rem,100%);border-left:3px solid var(--ac)}
  .ey,.bt,.cl,.mt{font-family:'JetBrains Mono Variable',monospace}
  .ey{font-size:.72rem;font-weight:600;color:var(--hi)}
  h1{font:600 clamp(2.25rem,3.8vw,3rem)/1.04 'Fraunces Variable',serif;margin:.16rem 0}
  .cp{font-size:.92rem;color:oklch(0.88 0.01 66)}
  .dk{align-self:flex-end;width:min(21rem,100%);display:grid;gap:.48rem}
  .rw{display:grid;grid-template-columns:repeat(3,1fr);gap:.3rem}
  .bt{padding:.38rem;border:1px solid var(--ln);background:var(--bg);color:var(--ink);font-size:.74rem;font-weight:600;cursor:pointer}
  .bt.on{background:var(--ac);color:oklch(0.11 0.01 24)}
  .bt:focus-visible,input:focus-visible{outline:2px solid var(--hi);outline-offset:2px}
  .cl{display:grid;gap:.16rem;font-size:.74rem}
  input{accent-color:var(--ac)}
  .mt{display:flex;justify-content:space-between;padding-top:.4rem;border-top:1px solid var(--ln);font-size:.8rem;font-variant-numeric:tabular-nums}
  .mt strong{color:var(--hi)}
  @media(prefers-reduced-motion:reduce){*{transition:none;animation:none}}
</style>"""
    return _make_row("v9_three_stage2_01_glass_atrium_optics", prompt, think, code)


# =============================================================================
# 02. Orbital Lidar Point-Cloud Sphere — Kourou Geodesy (French Guiana)
# =============================================================================
def build_02_orbital_lidar_sphere() -> dict[str, Any]:
    prompt = (
        "Create a T3 3D orbital lidar point-cloud sphere stage for Kourou Geodesy in Svelte 5.60, "
        "TypeScript 7, and Three.js with custom GLSL Points ShaderMaterial geoid displacement and an "
        "animated orbital scan track. Provide a left cobalt-blueprint instrument rail with orbit inclination "
        "tabs (Polar 98°, Equatorial, Molniya), swath altitude slider, nadir telemetry readout, OKLCH tokens "
        "with <=2px corners, reduced-motion support, and full WebGL resource cleanup."
    )
    think = (
        "Cobalt-blueprint orbital lidar sphere for Kourou Geodesy (Three.js 0.187 `Points` + GLSL `ShaderMaterial`, `<=2px`, Space Grotesk/Plus Jakarta Sans/JetBrains Mono). "
        "4,200 Fibonacci points displace inside a sweeping `LineLoop` orbit; sync `idx`/`alt` via plain `ref` in separate `$effect`; settle on reduced motion; dispose GPU buffers, `renderer.dispose()`, `renderer.forceContextLoss()`."
    )
    code = r"""<script lang="ts">
  import * as THREE from 'three';

  const ORBS = [['polar', 'Polar 98°', 98.2, 0.24, 0.95], ['eq', 'Equatorial', 14.5, 0.16, 0.68], ['mol', 'Molniya 63°', 63.4, 0.31, 1.2]] as const;

  let globeEl = $state<HTMLDivElement | null>(null);
  let idx = $state(0), alt = $state(685);

  const cur = $derived(ORBS[idx]);
  const swath = $derived(Math.round(alt * 0.44));
  const ref = { inc: 1.71, rel: 0.24, spd: 0.95, scl: 1, px: 0 };

  $effect(() => { const o = ORBS[idx]; ref.inc = (o[2] * Math.PI) / 180; ref.rel = o[3]; ref.spd = o[4]; ref.scl = 0.85 + ((alt - 400) / 800) * 0.35; });

  $effect(() => {
    const box = globeEl;
    if (!box) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true }); } catch { return; }
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';
    box.appendChild(renderer.domElement);

    const scene = new THREE.Scene(); scene.background = new THREE.Color(0x091329);
    const cam = new THREE.PerspectiveCamera(42, (box.clientWidth || 1) / (box.clientHeight || 1), 0.1, 80);
    cam.position.set(0, 0.7, 5.1); cam.lookAt(0, 0, 0);

    const n = 4200, pos = new Float32Array(n * 3), gld = Math.PI * (3 - Math.sqrt(5));
    for (let i = 0; i < n; i++) {
      const y = 1 - (i / (n - 1)) * 2, r = Math.sqrt(1 - y * y) * 1.72, th = gld * i;
      pos.set([Math.cos(th) * r, y * 1.72, Math.sin(th) * r], i * 3);
    }
    const cGeo = new THREE.BufferGeometry(); cGeo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const uT = { value: 0 }, uR = { value: ref.rel }, uS = { value: 0 };
    const cMat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uT, uR, uS },
      vertexShader: `uniform float uT,uR,uS;varying float vE,vP;
void main(){vec3 d=normalize(position);float h=sin(d.x*5.+uT*.7)*cos(d.y*4.4-uT*.5)+.5*sin(d.z*6.+uT*.4);
vP=exp(-abs(dot(d,normalize(vec3(cos(uS),.28,sin(uS)))))*15.);vE=clamp(.5+h*.36,0.,1.);
vec4 mv=modelViewMatrix*vec4(position*(1.+h*uR*.36),1.);gl_PointSize=clamp((14.+vP*14.)/max(1.,-mv.z),2.,9.);gl_Position=projectionMatrix*mv;}`,
      fragmentShader: `varying float vE,vP;void main(){float d=length(gl_PointCoord-.5);if(d>.5)discard;gl_FragColor=vec4(mix(mix(vec3(.16,.44,.88),vec3(.42,.86,.96),vE),vec3(.98,.82,.36),vP*.92),smoothstep(.5,.12,d)*(.7+vP*.3));}`
    });

    const rig = new THREE.Group();
    rig.add(new THREE.Mesh(new THREE.IcosahedronGeometry(1.45, 2), new THREE.MeshBasicMaterial({ color: 0x163161, wireframe: true, transparent: true, opacity: 0.34 })), new THREE.Points(cGeo, cMat));
    const pts = Array.from({ length: 60 }, (_, s) => { const a = (s / 60) * Math.PI * 2; return new THREE.Vector3(Math.cos(a) * 2.25, 0, Math.sin(a) * 2.25); });
    const sat = new THREE.Mesh(new THREE.OctahedronGeometry(0.1), new THREE.MeshBasicMaterial({ color: 0xffe48a }));
    const orb = new THREE.Group(); orb.add(new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: 0xf0c95c })), sat);
    scene.add(rig, orb);

    const red = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let raf = 0; const t0 = performance.now();
    const draw = (now: number): void => {
      const t = red ? 1.4 : (now - t0) * 0.001, sw = t * ref.spd;
      uT.value = t; uR.value = ref.rel; uS.value = sw;
      rig.rotation.set(0.22, t * 0.4 + ref.px, 0); orb.rotation.z = ref.inc * 0.65; orb.scale.setScalar(ref.scl);
      sat.position.set(Math.cos(sw) * 2.25, 0, Math.sin(sw) * 2.25);
      renderer.render(scene, cam);
      if (!red) raf = requestAnimationFrame(draw);
    };
    const fit = (): void => { const w = box.clientWidth || 1, h = box.clientHeight || 1; cam.aspect = w / h; cam.updateProjectionMatrix(); renderer.setSize(w, h, false); if (red) draw(t0); };
    const ro = new ResizeObserver(fit); ro.observe(box); fit(); draw(t0);

    return () => {
      cancelAnimationFrame(raf); ro.disconnect();
      scene.traverse((o) => { if (o instanceof THREE.Mesh || o instanceof THREE.Points || o instanceof THREE.Line) { o.geometry.dispose(); (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose()); } });
      renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove();
    };
  });
</script>

<main class="sh">
  <aside class="rl">
    <p class="tg">KOUROU GEODESY · LIDAR</p>
    <h1>Lidar Geoid Sphere</h1>
    <div class="tb" role="tablist" aria-label="Orbit">
      {#each ORBS as o, i (o[0])}<button type="button" role="tab" aria-selected={idx === i} class={['bt', idx === i && 'on']} onclick={() => (idx = i)}><span>{o[1]}</span><strong>{o[2]}°</strong></button>{/each}
    </div>
    <label class="cl">Altitude {alt} km<input type="range" min="420" max="1180" step="5" bind:value={alt} /></label>
    <div class="rd"><span>Swath {swath} km</span><strong>{cur[2]}° inc</strong></div>
  </aside>
  <section class="st" onpointermove={(e) => (ref.px = e.clientX / (innerWidth || 1) - 0.5)} aria-label="Lidar viewport"><div class="gl" bind:this={globeEl}></div></section>
</main>

<style>
  :global(:root){--bg:oklch(0.15 0.04 256);--rl:oklch(0.19 0.05 256);--ink:oklch(0.96 0.01 240);--gd:oklch(0.85 0.14 86);--ln:oklch(0.35 0.05 254)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  *{box-sizing:border-box} h1,p{margin:0}
  .sh{min-height:100svh;display:grid;grid-template-columns:minmax(16.5rem,19rem) minmax(0,1fr)}
  .rl{background:var(--rl);border-right:1px solid var(--ln);padding:1.1rem;display:grid;align-content:start;gap:.75rem}
  .tg,.bt,.cl,.rd{font-family:'JetBrains Mono Variable',monospace}
  .tg{font-size:.72rem;font-weight:600;color:var(--gd)}
  h1{font:700 clamp(2.15rem,3.2vw,2.75rem)/1.04 'Space Grotesk Variable',sans-serif}
  .tb,.cl{display:grid;gap:.26rem}
  .bt{display:flex;justify-content:space-between;padding:.42rem .58rem;border:1px solid var(--ln);border-radius:2px;background:var(--bg);color:var(--ink);font-size:.74rem;font-weight:600;cursor:pointer}
  .bt.on{background:var(--gd);color:oklch(0.14 0.03 256)}
  .bt:focus-visible,input:focus-visible{outline:2px solid var(--gd);outline-offset:2px}
  .cl{font-size:.74rem} input{accent-color:var(--gd)}
  .rd{display:flex;justify-content:space-between;padding-top:.48rem;border-top:1px solid var(--ln);font-size:.78rem;font-variant-numeric:tabular-nums}
  .rd strong{color:var(--gd)}
  .st{position:relative;min-height:24rem} .gl{position:absolute;inset:0}
  @media(max-width:820px){.sh{grid-template-columns:1fr}.rl{border-right:0;border-bottom:1px solid var(--ln)}}
  @media(prefers-reduced-motion:reduce){*{transition:none;animation:none}}
</style>"""
    return _make_row("v9_three_stage2_02_orbital_lidar_sphere", prompt, think, code)


# =============================================================================
# 03. Parametric Acoustic Ribbon Mesh — Salzburg Chamber Acoustics
# =============================================================================
def build_03_acoustic_ribbon_mesh() -> dict[str, Any]:
    prompt = (
        "Design a T3 parametric 3D acoustic ribbon mesh visualizer for Salzburg Chamber Acoustics "
        "in Svelte 5.60, TypeScript 7, and Three.js with custom GLSL standing-wave displacement shaders. "
        "Structure it with an editorial header bar, central 3D stage of layered tensioned acoustic ribbons, "
        "and a bottom harmonic console with concert-pitch presets (A440 Chamber, Baroque 415, Sub-Bass 55) "
        "plus a string tension slider, warm walnut-brass OKLCH palette (<=2px corners), reduced-motion "
        "support, and full WebGL teardown."
    )
    think = (
        "Three-band acoustic ribbon hall for Salzburg Chamber Acoustics in Three.js 0.187 + GLSL `ShaderMaterial` (walnut/brass OKLCH, `<=2px`, Cormorant Garamond/Rethink Sans/JetBrains Mono). "
        "7 tensioned `PlaneGeometry` strips deform via standing-wave vertex shader; sync `pitch`/`tenN` to plain `wRef` in separate `$effect`; settle on reduced motion; dispose meshes, `renderer.dispose()`, `renderer.forceContextLoss()`."
    )
    code = r"""<script lang="ts">
  import * as THREE from 'three';

  type PitchId = 'a440' | 'baroque' | 'sub';
  const TUNINGS = { a440: ['A440 Chamber', 440, 3, 0.36], baroque: ['Baroque 415', 415, 4, 0.3], sub: ['Sub-Bass 55', 55, 2, 0.45] } as const;

  let boxEl = $state<HTMLDivElement | null>(null);
  let pitch = $state<PitchId>('a440'), tenN = $state(68);

  const cur = $derived(TUNINGS[pitch]);
  const vel = $derived(Math.round(Math.sqrt(tenN * 1420)));
  const wRef = { k: 3, amp: 0.36, ten: 0.68, mx: 0 };

  $effect(() => { const t = TUNINGS[pitch]; wRef.k = t[2]; wRef.amp = t[3]; wRef.ten = tenN / 100; });

  $effect(() => {
    const host = boxEl;
    if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true }); } catch { return; }
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene(); scene.background = new THREE.Color(0x15110e);
    const cam = new THREE.PerspectiveCamera(40, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 70);
    cam.position.set(0.35, 1.35, 5.9); cam.lookAt(0, 0, 0);

    const uT = { value: 0 }, uK = { value: wRef.k }, uA = { value: wRef.amp }, uN = { value: wRef.ten };
    const grp = new THREE.Group(), geo = new THREE.PlaneGeometry(6.4, 0.34, 80, 4);
    const vs = `uniform float uT,uK,uA,uN,uB;varying vec2 vU;varying float vD,vS;
void main(){vU=uv;float x=uv.x*3.1416,e=sin(x),ph=x*(uK+uB*.45)-uT*(1.8+uN*2.)+uB*.7,y=e*(sin(ph)+.35*sin(ph*2.))*uA;
vec3 p=position;p.y+=y;p.z+=cos(ph*.75)*uA*.55*e;vD=y;vS=cos(ph)*e;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}`;
    const fs = `uniform float uB;varying vec2 vU;varying float vD,vS;
void main(){vec3 br=mix(vec3(.24,.17,.12),vec3(.88,.66,.34),clamp(.45+vD*1.4,0.,1.));
gl_FragColor=vec4((mix(br,br*1.25,uB/7.)+vec3(.98,.88,.68)*pow(clamp(.5+.5*vS,0.,1.),3.)*.7)*(.58+.42*sin(vU.y*3.1416)),1.);}`;
    for (let i = 0; i < 7; i++) {
      const m = new THREE.Mesh(geo, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { uT, uK, uA, uN, uB: { value: i } }, vertexShader: vs, fragmentShader: fs }));
      m.position.set(0, (i - 3) * 0.46, (i - 3) * -0.18); m.rotation.x = -0.24; grp.add(m);
    }
    const pGeo = new THREE.CylinderGeometry(0.06, 0.06, 3.6, 10), pMat = new THREE.MeshStandardMaterial({ color: 0xb88b4a, metalness: 0.82, roughness: 0.25 });
    const lp = new THREE.Mesh(pGeo, pMat); lp.position.x = -3.26; const rp = new THREE.Mesh(pGeo, pMat); rp.position.x = 3.26;
    const kl = new THREE.DirectionalLight(0xffe8c8, 2); kl.position.set(3, 5, 6);
    scene.add(new THREE.AmbientLight(0xc9a77c, 0.6), kl, grp, lp, rp);

    const red = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let raf = 0; const t0 = performance.now();
    const step = (now: number): void => {
      const t = red ? 1.2 : (now - t0) * 0.001;
      uT.value = t; uK.value = wRef.k; uA.value = wRef.amp; uN.value = wRef.ten;
      grp.rotation.y = Math.sin(t * 0.4) * 0.2 + wRef.mx * 0.4;
      renderer.render(scene, cam);
      if (!red) raf = requestAnimationFrame(step);
    };
    const fit = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; cam.aspect = w / h; cam.updateProjectionMatrix(); renderer.setSize(w, h, false); if (red) step(t0); };
    const ro = new ResizeObserver(fit); ro.observe(host); fit(); step(t0);

    return () => {
      cancelAnimationFrame(raf); ro.disconnect();
      scene.traverse((o) => { if (o instanceof THREE.Mesh) { o.geometry.dispose(); (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose()); } });
      renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove();
    };
  });
</script>

<main class="hl">
  <header class="ms">
    <div><p class="ey">SALZBURG CHAMBER ACOUSTICS</p><h1>Parametric Acoustic Ribbons</h1></div>
    <div class="gp" role="group" aria-label="Tuning">
      {#each (['a440', 'baroque', 'sub'] as const) as id (id)}<button type="button" class={['tb', pitch === id && 'on']} onclick={() => (pitch = id)}>{TUNINGS[id][0]}</button>{/each}
    </div>
  </header>
  <section class="st" onpointermove={(e) => (wRef.mx = e.clientX / (innerWidth || 1) - 0.5)} aria-label="Ribbon stage"><div class="gl" bind:this={boxEl}></div></section>
  <footer class="br">
    <label class="cl">Tension {tenN} N<input type="range" min="25" max="120" bind:value={tenN} /></label>
    <div class="mt"><span>Pitch</span><strong>{cur[1]} Hz</strong></div>
    <div class="mt"><span>Speed</span><strong>{vel} m/s</strong></div>
  </footer>
</main>

<style>
  :global(:root){--bg:oklch(0.14 0.01 55);--br:oklch(0.18 0.02 55);--ink:oklch(0.96 0.01 75);--gd:oklch(0.81 0.14 76);--ln:oklch(0.34 0.03 58)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  *{box-sizing:border-box} h1,p{margin:0}
  .hl{min-height:100svh;display:grid;grid-template-rows:auto 1fr auto}
  .ms,.br{background:var(--br);padding:.8rem 1.2rem}
  .ms{border-bottom:1px solid var(--ln);display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:.65rem}
  .ey,.tb,.cl,.mt{font-family:'JetBrains Mono Variable',monospace}
  .ey{font-size:.72rem;font-weight:600;color:var(--gd)}
  h1{font:600 clamp(2.25rem,4vw,3.1rem)/1.03 'Cormorant Garamond',serif}
  .gp{display:flex;flex-wrap:wrap;gap:.34rem}
  .tb{padding:.4rem .6rem;border:1px solid var(--ln);background:var(--bg);color:var(--ink);font-size:.74rem;font-weight:600;cursor:pointer}
  .tb.on{background:var(--gd);color:oklch(0.13 0.01 55)}
  .tb:focus-visible,input:focus-visible{outline:2px solid var(--gd);outline-offset:2px}
  .st{position:relative;min-height:23rem;overflow:hidden} .gl{position:absolute;inset:0}
  .br{border-top:1px solid var(--ln);display:grid;grid-template-columns:minmax(11rem,1.5fr) repeat(2,1fr);gap:.7rem;align-items:center}
  .cl,.mt{display:grid;gap:.14rem;font-size:.74rem}
  strong{font-size:1rem;color:var(--gd);font-variant-numeric:tabular-nums}
  input{accent-color:var(--gd)}
  @media(max-width:720px){.br{grid-template-columns:repeat(2,1fr)}.cl{grid-column:1/-1}}
  @media(prefers-reduced-motion:reduce){*{transition:none;animation:none}}
</style>"""
    return _make_row("v9_three_stage2_03_acoustic_ribbon_mesh", prompt, think, code)


# =============================================================================
# 04. Kinetic Museum Sculpture Pedestal — Galleria Civica (Bologna)
# =============================================================================
def build_04_kinetic_sculpture_pedestal() -> dict[str, Any]:
    prompt = (
        "Build a T3 light-mode gallery kinetic museum sculpture pedestal stage for Galleria Civica in Bologna "
        "using Svelte 5.60, TypeScript 7, and Three.js. Render a hovering morphing bronze torus-knot sculpture "
        "with a custom GLSL brushed-patina & Fresnel rim ShaderMaterial above a fluted travertine plinth and "
        "wireframe datum halo. Include patina alloy presets (Cast Bronze, Verdigris, Burnished Iron), kinetic "
        "torque slider, limestone ivory OKLCH styling with <=2px corners, reduced-motion settlement, and full "
        "WebGL teardown."
    )
    think = (
        "Light-mode travertine ivory stage for Galleria Civica (Bologna) in Three.js 0.187 + GLSL (Instrument Serif/Plus Jakarta Sans/JetBrains Mono, `<=2px`, APCA >= 85). "
        "Hovering `TorusKnotGeometry` uses torsional patina `ShaderMaterial` over fluted plinth + halo; sync `idx`/`trq` to plain `gRef` in separate `$effect`; settle on reduced motion; dispose GPU resources, `renderer.dispose()`, `renderer.forceContextLoss()`."
    )
    code = r"""<script lang="ts">
  import * as THREE from 'three';

  const ALLOYS = [['CU-88', 'Cast Bronze', [0.32, 0.21, 0.14], [0.76, 0.44, 0.22], 184], ['OX-14', 'Verdigris', [0.14, 0.28, 0.25], [0.46, 0.68, 0.56], 176], ['FE-92', 'Burnished Iron', [0.18, 0.18, 0.2], [0.56, 0.48, 0.42], 212]] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let idx = $state(0), trq = $state(0.65);

  const cur = $derived(ALLOYS[idx]);
  const mom = $derived(Number((cur[4] * trq * 0.042).toFixed(2)));
  const gRef = { base: ALLOYS[0][2] as readonly [number, number, number], rim: ALLOYS[0][3] as readonly [number, number, number], trq: 0.65, px: 0 };

  $effect(() => { const a = ALLOYS[idx]; gRef.base = a[2]; gRef.rim = a[3]; gRef.trq = trq; });

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true }); } catch { return; }
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene(); scene.background = new THREE.Color(0xede8de);
    const cam = new THREE.PerspectiveCamera(40, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 60);
    cam.position.set(0.2, 1.3, 5.4); cam.lookAt(0, 0.25, 0);
    const kl = new THREE.DirectionalLight(0xfff9f0, 2.2); kl.position.set(4, 7, 5);
    scene.add(new THREE.AmbientLight(0xf5efe6, 0.85), kl);

    const uT = { value: 0 }, uQ = { value: gRef.trq }, uB = { value: new THREE.Vector3(...gRef.base) }, uR = { value: new THREE.Vector3(...gRef.rim) };
    const sMat = new THREE.ShaderMaterial({
      uniforms: { uT, uQ, uB, uR },
      vertexShader: `uniform float uT,uQ;varying vec3 vN,vW;
void main(){float w=sin(position.y*3.6+uT*(1.3+uQ*1.4))*cos(position.x*2.8-uT*.9);vec4 p=modelMatrix*vec4(position+normal*(w*.06*(.4+uQ)),1.);vW=p.xyz;vN=normalize(mat3(modelMatrix)*normal);gl_Position=projectionMatrix*viewMatrix*p;}`,
      fragmentShader: `uniform vec3 uB,uR;varying vec3 vN,vW;
void main(){vec3 N=normalize(vN),V=normalize(cameraPosition-vW),L=normalize(vec3(.6,.85,.55));
gl_FragColor=vec4(uB*(.6+max(dot(N,L),0.)*.8)+uR*(pow(1.-max(dot(N,V),0.),2.4)*.8+pow(max(dot(reflect(-L,N),V),0.),18.)*.6),1.);}`
    });

    const knot = new THREE.Mesh(new THREE.TorusKnotGeometry(1.08, 0.31, 128, 20, 2, 3), sMat); knot.position.y = 0.88;
    const plinth = new THREE.Mesh(new THREE.CylinderGeometry(1.18, 1.26, 1.5, 22), new THREE.MeshStandardMaterial({ color: 0xd6cfc2, roughness: 0.84 })); plinth.position.y = -1.45;
    const halo = new THREE.Mesh(new THREE.TorusGeometry(1.48, 0.026, 8, 44), new THREE.MeshStandardMaterial({ color: 0x8c5630, metalness: 0.72, roughness: 0.32 }));
    halo.rotation.x = Math.PI / 2; halo.position.y = -0.58;
    scene.add(knot, plinth, halo);

    const red = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let raf = 0; const t0 = performance.now();
    const draw = (now: number): void => {
      const t = red ? 1.55 : (now - t0) * 0.001;
      uT.value = t; uQ.value = gRef.trq; uB.value.set(...gRef.base); uR.value.set(...gRef.rim);
      knot.rotation.set(0.18 + Math.sin(t * 0.7) * 0.18, t * (0.45 + gRef.trq * 0.65) + gRef.px, 0);
      knot.position.y = 0.88 + Math.sin(t * 1.2) * 0.09; halo.rotation.z = -t * 0.38;
      renderer.render(scene, cam);
      if (!red) raf = requestAnimationFrame(draw);
    };
    const fit = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; cam.aspect = w / h; cam.updateProjectionMatrix(); renderer.setSize(w, h, false); if (red) draw(t0); };
    const ro = new ResizeObserver(fit); ro.observe(host); fit(); draw(t0);

    return () => {
      cancelAnimationFrame(raf); ro.disconnect();
      scene.traverse((o) => { if (o instanceof THREE.Mesh) { o.geometry.dispose(); (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose()); } });
      renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove();
    };
  });
</script>

<main class="gal" onpointermove={(e) => (gRef.px = (e.clientX / (innerWidth || 1) - 0.5) * 2)}>
  <div class="gl" bind:this={hostEl}></div>
  <article class="crd plq">
    <p class="ct">GALLERIA CIVICA · BOLOGNA</p>
    <h1>Kinetic Monolith No. 9</h1>
    <p class="nt">Toroidal study in {cur[1].toLowerCase()} over travertine.</p>
    <div class="mt"><span>{cur[0]}</span><strong>{cur[4]} kg</strong><span>{mom} N·m·s</span></div>
  </article>
  <section class="crd cl" aria-label="Exhibition controls">
    <div class="rw" role="group" aria-label="Patina">
      {#each ALLOYS as a, i (a[0])}<button type="button" class={['ab', idx === i && 'on']} onclick={() => (idx = i)}>{a[1]}</button>{/each}
    </div>
    <label class="rg">Torque {Math.round(trq * 100)}%<input type="range" min="0.15" max="1.25" step="0.05" bind:value={trq} /></label>
  </section>
</main>

<style>
  :global(:root){--bg:oklch(0.94 0.015 84);--cd:oklch(0.97 0.01 84/.94);--ink:oklch(0.18 0.02 55);--br:oklch(0.46 0.11 48);--ln:oklch(0.76 0.02 76)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  *{box-sizing:border-box} h1,p{margin:0}
  .gal{position:relative;min-height:100svh;overflow:hidden;display:flex;flex-direction:column;justify-content:space-between;padding:1.1rem;gap:1rem}
  .gl{position:absolute;inset:0}
  .crd{position:relative;z-index:2;background:var(--cd);border:1px solid var(--ln);border-radius:2px;padding:.82rem}
  .plq{align-self:flex-end;width:min(23rem,100%);border-top:2px solid var(--br)}
  .ct,.mt,.ab,.rg{font-family:'JetBrains Mono Variable',monospace}
  .ct{font-size:.72rem;font-weight:600;color:var(--br)}
  h1{font:400 clamp(2.35rem,4vw,3.1rem)/1.03 'Instrument Serif',serif;margin:.14rem 0}
  .nt{font-size:.92rem;color:oklch(0.32 0.02 55);margin-bottom:.42rem}
  .mt{display:flex;justify-content:space-between;padding-top:.38rem;border-top:1px solid var(--ln);font-size:.74rem;font-variant-numeric:tabular-nums}
  .cl{align-self:flex-start;width:min(22rem,100%);display:grid;gap:.46rem}
  .rw{display:grid;grid-template-columns:repeat(3,1fr);gap:.3rem}
  .ab{padding:.38rem;border:1px solid var(--ln);background:var(--bg);color:var(--ink);font-size:.72rem;font-weight:600;cursor:pointer}
  .ab.on{background:var(--ink);color:var(--bg)}
  .ab:focus-visible,input:focus-visible{outline:2px solid var(--br);outline-offset:2px}
  .rg{display:grid;gap:.14rem;font-size:.73rem} input{accent-color:var(--br)}
  @media(prefers-reduced-motion:reduce){*{transition:none;animation:none}}
</style>"""
    return _make_row("v9_three_stage2_04_kinetic_sculpture_pedestal", prompt, think, code)


# =============================================================================
# 05. Seismic Terrain Displacement Grid — Sendai Crustal Array
# =============================================================================
def build_05_seismic_terrain_grid() -> dict[str, Any]:
    prompt = (
        "Create a T3 3D seismic terrain displacement grid visualizer for Sendai Crustal Array in Svelte 5.60, "
        "TypeScript 7, and Three.js with a custom GLSL P-wave and S-wave epicenter displacement ShaderMaterial, "
        "wireframe datum cage, and InstancedMesh borehole sensors. Style with carbon basalt and acid-lime OKLCH "
        "telemetry tokens (<=2px corners), fault-regime buttons (Subduction, Strike-Slip, Rift), attenuation "
        "slider, tabular peak-velocity table, reduced-motion static frame, and full GPU disposal."
    )
    think = (
        "Carbon/acid-lime seismic grid for Sendai Crustal Array (Three.js 0.187 + GLSL, Syne/Space Grotesk/JetBrains Mono, `<=2px`). "
        "80x80 P/S-wave displaced mesh with `EdgesGeometry` cage and 16 `InstancedMesh` pins; sync `fault`/`damp` to `sRef`; settle on reduced motion; full GPU disposal + `forceContextLoss()`."
    )
    code = r"""<script lang="ts">
  import * as THREE from 'three';

  type FaultId = 'sub' | 'str' | 'rft';
  const FAULTS = { sub: ['Subduction', 6.8, 3.8, 0.65], str: ['Strike-Slip', 6.1, 5.2, 0.52], rft: ['Rift', 5.4, 2.9, 0.76] } as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let fault = $state<FaultId>('sub'), damp = $state(0.32);

  const cur = $derived(FAULTS[fault]);
  const rows = $derived(([['SN-01', 'Oshika', 82], ['SN-04', 'Abukuma', 64], ['SN-09', 'Kitakami', 51]] as const).map(([id, n, k]) => [id, n, (cur[3] * (1.2 - damp * 0.45) * k).toFixed(1)] as const));
  const sRef = { frq: 3.8, amp: 0.65, dmp: 0.32, ex: 0, ez: 0 };

  $effect(() => { const f = FAULTS[fault]; sRef.frq = f[2]; sRef.amp = f[3]; sRef.dmp = damp; });

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true }); } catch { return; }
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene(); scene.background = new THREE.Color(0x0b0e0b);
    const cam = new THREE.PerspectiveCamera(42, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 90);
    cam.position.set(4.8, 4.1, 5.9); cam.lookAt(0, -0.2, 0);

    const uT = { value: 0 }, uF = { value: sRef.frq }, uA = { value: sRef.amp }, uD = { value: sRef.dmp }, uE = { value: new THREE.Vector2() };
    const tGeo = new THREE.PlaneGeometry(7.4, 7.4, 80, 80); tGeo.rotateX(-Math.PI / 2);
    const tMat = new THREE.ShaderMaterial({
      side: THREE.DoubleSide, uniforms: { uT, uF, uA, uD, uE },
      vertexShader: `uniform float uT,uF,uA,uD;uniform vec2 uE;varying float vH;varying vec2 vP;
void main(){vec3 p=position;float r=length(p.xz-uE),h=(sin(r*uF-uT*3.2)+cos(r*uF*.65-uT*2.)*.6)*exp(-r*(.22+uD*.4))*uA;p.y+=h;vH=h;vP=p.xz;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}`,
      fragmentShader: `varying float vH;varying vec2 vP;
void main(){float n=clamp(.5+vH,0.,1.),i=smoothstep(.08,.015,abs(fract(vH*5.)-.5));vec2 g=abs(fract(vP*1.35)-.5);
gl_FragColor=vec4(mix(mix(vec3(.06,.09,.07),vec3(.16,.34,.17),n),vec3(.76,.96,.24),clamp(i*.72+n*n*.58,0.,1.))+vec3(.28,.42,.22)*smoothstep(.46,.495,max(g.x,g.y))*.38,1.);}`
    });
    const cage = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(7.4, 2.2, 7.4)), new THREE.LineBasicMaterial({ color: 0x3f5e34 }));
    const pins = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.03, 0.03, 1.1, 6), new THREE.MeshBasicMaterial({ color: 0xc8fa3e }), 16);
    const dum = new THREE.Object3D();
    for (let i = 0; i < 16; i++) { dum.position.set(((i & 3) - 1.5) * 1.85, 0.55, ((i >> 2) - 1.5) * 1.85); dum.updateMatrix(); pins.setMatrixAt(i, dum.matrix); }
    const wg = new THREE.Group(); wg.add(new THREE.Mesh(tGeo, tMat), cage, pins); scene.add(wg);

    const red = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let raf = 0; const t0 = performance.now();
    const tick = (now: number): void => {
      const t = red ? 1.3 : (now - t0) * 0.001;
      uT.value = t; uF.value = sRef.frq; uA.value = sRef.amp; uD.value = sRef.dmp; uE.value.set(sRef.ex, sRef.ez);
      wg.rotation.y = t * 0.24; renderer.render(scene, cam);
      if (!red) raf = requestAnimationFrame(tick);
    };
    const fit = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; cam.aspect = w / h; cam.updateProjectionMatrix(); renderer.setSize(w, h, false); if (red) tick(t0); };
    const ro = new ResizeObserver(fit); ro.observe(host); fit(); tick(t0);

    return () => {
      cancelAnimationFrame(raf); ro.disconnect();
      scene.traverse((o) => { if (o instanceof THREE.Mesh || o instanceof THREE.Line) { o.geometry.dispose(); (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose()); } });
      renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove();
    };
  });
</script>

<main class="ss" onpointermove={(e) => { sRef.ex = (e.clientX / (innerWidth || 1) - 0.5) * 3; sRef.ez = (e.clientY / (innerHeight || 1) - 0.5) * 3; }}>
  <div class="gl" bind:this={hostEl}></div>
  <header class="crd bl"><p class="ey">SENDAI CRUSTAL ARRAY</p><h1>Seismic Terrain Grid</h1></header>
  <section class="crd dw" aria-label="Telemetry">
    <div class="rw" role="group" aria-label="Fault">
      {#each (['sub', 'str', 'rft'] as const) as k (k)}<button type="button" class={['fb', fault === k && 'on']} onclick={() => (fault = k)}>{FAULTS[k][0]}</button>{/each}
    </div>
    <label class="cl">Damping {damp.toFixed(2)} ζ<input type="range" min="0.1" max="0.85" step="0.05" bind:value={damp} /></label>
    <table>
      <thead><tr><th>ID</th><th>Node</th><th>PGV</th></tr></thead>
      <tbody>{#each rows as r (r[0])}<tr><td>{r[0]}</td><td>{r[1]}</td><td class="nm">{r[2]} cm/s</td></tr>{/each}</tbody>
    </table>
  </section>
</main>

<style>
  :global(:root){--bg:oklch(0.13 0.01 118);--pn:oklch(0.16 0.01 118/.94);--ink:oklch(0.96 0.01 110);--ac:oklch(0.88 0.22 126);--ln:oklch(0.32 0.02 118)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Space Grotesk Variable',sans-serif}
  *{box-sizing:border-box} h1,p{margin:0}
  .ss{position:relative;min-height:100svh;overflow:hidden;display:flex;flex-direction:column;justify-content:space-between;padding:1.1rem;gap:1rem}
  .gl{position:absolute;inset:0}
  .crd{position:relative;z-index:2;background:var(--pn);border:1px solid var(--ln);border-radius:2px;padding:.78rem .9rem}
  .bl{align-self:flex-end;border-right:3px solid var(--ac)}
  .ey,.fb,.cl,th,.nm{font-family:'JetBrains Mono Variable',monospace}
  .ey{font-size:.72rem;font-weight:600;color:var(--ac)}
  h1{font:700 clamp(2.1rem,3.8vw,2.9rem)/1.03 'Syne Variable',sans-serif}
  .dw{align-self:flex-start;width:min(23.5rem,100%);display:grid;gap:.45rem}
  .rw{display:grid;grid-template-columns:repeat(3,1fr);gap:.3rem}
  .fb{padding:.38rem;border:1px solid var(--ln);background:var(--bg);color:var(--ink);font-size:.72rem;font-weight:600;cursor:pointer}
  .fb.on{background:var(--ac);color:oklch(0.12 0.01 118)}
  .fb:focus-visible,input:focus-visible{outline:2px solid var(--ac);outline-offset:2px}
  .cl{display:grid;gap:.14rem;font-size:.73rem} input{accent-color:var(--ac)}
  table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
  th,td{text-align:left;padding:.22rem .2rem;border-bottom:1px solid var(--ln);font-size:.78rem}
  .nm{color:var(--ac)}
  @media(prefers-reduced-motion:reduce){*{transition:none;animation:none}}
</style>"""
    return _make_row("v9_three_stage2_05_seismic_terrain_grid", prompt, think, code)


# =============================================================================
# 06. Photonic Lens Prism Array — Jena Photonik
# =============================================================================
def build_06_photonic_prism_array() -> dict[str, Any]:
    prompt = (
        "Build a T3 3D photonic lens prism array optical bench for Jena Photonik in Svelte 5.60, "
        "TypeScript 7, and Three.js with custom GLSL refractive prism shaders and a volumetric spectral "
        "dispersion beam. Place the 3D optical bench on the left and a phosphor-optical inspector rail "
        "on the right with glass substrate presets (BK7 Crown, SF11 Flint, CaF2 Fluorite), incidence angle "
        "control, Snell exit angle telemetry, OKLCH tokens with <=2px corners, reduced-motion support, and "
        "complete Three.js WebGL cleanup."
    )
    think = (
        "Dispersive 3D prism rail for Jena Photonik (left viewport + right phosphor-mint rail, Bricolage Grotesque/Rethink Sans/JetBrains Mono, `<=2px`). "
        "Three triangular prisms (`CylinderGeometry(..., 3)`) + additive spectral dispersion `ShaderMaterial` fan; sync `glass`/`inc` to plain `bRef` in separate `$effect`; settle on reduced motion; dispose GPU resources, `renderer.dispose()`, `renderer.forceContextLoss()`."
    )
    code = r"""<script lang="ts">
  import * as THREE from 'three';

  type GlassId = 'bk7' | 'sf11' | 'caf2';
  const GLASSES = { bk7: ['BK7 Crown', 1.517, 64.2, 0.72], sf11: ['SF11 Flint', 1.785, 25.8, 1.38], caf2: ['CaF2 Fluorite', 1.434, 95.2, 0.48] } as const;

  let benchEl = $state<HTMLDivElement | null>(null);
  let glass = $state<GlassId>('sf11'), inc = $state(44);

  const spec = $derived(GLASSES[glass]);
  const refr = $derived(Number(((Math.asin(Math.sin((inc * Math.PI) / 180) / spec[1]) * 180) / Math.PI).toFixed(1)));
  const bRef = { spr: 1.38, inc: 0.768, px: 0 };

  $effect(() => { bRef.spr = GLASSES[glass][3]; bRef.inc = (inc * Math.PI) / 180; });

  $effect(() => {
    const host = benchEl;
    if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true }); } catch { return; }
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene(); scene.background = new THREE.Color(0x07120f);
    const cam = new THREE.PerspectiveCamera(40, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 70);
    cam.position.set(0.2, 2.2, 5.6); cam.lookAt(0.1, 0.05, 0);

    const uT = { value: 0 }, uS = { value: bRef.spr }, uI = { value: bRef.inc };
    const bMat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { uT, uS, uI },
      vertexShader: `varying vec2 vU;void main(){vU=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader: `uniform float uT,uS,uI;varying vec2 vU;
void main(){float x=vU.x,y=vU.y-.5,fn=.05+smoothstep(.28,.98,x)*(.2+uS*.2),ev=exp(-pow(y/fn,2.)*2.4),s=clamp(y/max(fn,.05)*.5+.5,0.,1.);
vec3 rb=vec3(smoothstep(.1,.55,1.-s),sin(s*3.1416),smoothstep(.25,.92,s));float fd=smoothstep(0.,.07,x)*smoothstep(1.,.86,x);
gl_FragColor=vec4(mix(vec3(.75,.98,.9),rb,smoothstep(.3,.72,x))*ev*(.76+.24*sin(x*16.-uT*3.6+uI))*fd*1.2,ev*fd*.92);}`
    });

    const kl = new THREE.DirectionalLight(0xd8fff0, 2.2); kl.position.set(3, 6, 5);
    const rail = new THREE.Mesh(new THREE.BoxGeometry(6.8, 0.18, 0.9), new THREE.MeshStandardMaterial({ color: 0x214238, metalness: 0.78, roughness: 0.3 })); rail.position.y = -1.04;
    scene.add(new THREE.AmbientLight(0x5ae6a8, 0.65), kl, rail);
    const pGeo = new THREE.CylinderGeometry(0.8, 0.8, 1.55, 3), pMat = new THREE.MeshStandardMaterial({ color: 0x7ef5d4, roughness: 0.16, transparent: true, opacity: 0.72 }), eMat = new THREE.LineBasicMaterial({ color: 0xaefce4 });
    const prisms = [0, 1, 2].map((i) => { const g = new THREE.Group(); g.position.set(-1.55 + i * 1.55, -0.15, (i - 1) * 0.18); g.add(new THREE.Mesh(pGeo, pMat), new THREE.LineSegments(new THREE.EdgesGeometry(pGeo), eMat)); scene.add(g); return g; });
    const beam = new THREE.Mesh(new THREE.PlaneGeometry(7.6, 2.6), bMat); beam.position.set(0.1, -0.1, 0); beam.rotation.x = -0.35; scene.add(beam);

    const red = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let raf = 0; const t0 = performance.now();
    const tick = (now: number): void => {
      const t = red ? 1.5 : (now - t0) * 0.001;
      uT.value = t; uS.value = bRef.spr; uI.value = bRef.inc;
      prisms.forEach((g, i) => { g.rotation.y = bRef.inc * 0.65 + i * 0.42 + Math.sin(t * 0.95 + i) * 0.34 + bRef.px; });
      beam.rotation.z = (bRef.inc - 0.75) * 0.24 + Math.sin(t * 0.8) * 0.04; renderer.render(scene, cam);
      if (!red) raf = requestAnimationFrame(tick);
    };
    const fit = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; cam.aspect = w / h; cam.updateProjectionMatrix(); renderer.setSize(w, h, false); if (red) tick(t0); };
    const ro = new ResizeObserver(fit); ro.observe(host); fit(); tick(t0);

    return () => {
      cancelAnimationFrame(raf); ro.disconnect();
      scene.traverse((o) => { if (o instanceof THREE.Mesh || o instanceof THREE.Line) { o.geometry.dispose(); (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose()); } });
      renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove();
    };
  });
</script>

<main class="bch">
  <section class="vw" onpointermove={(e) => (bRef.px = e.clientX / (innerWidth || 1) - 0.5)} aria-label="Prism bench"><div class="gl" bind:this={benchEl}></div></section>
  <aside class="in">
    <p class="ey">JENA PHOTONIK · OPTICAL RAIL</p>
    <h1>Dispersive Prism Array</h1>
    <div class="sb" role="group" aria-label="Glass">
      {#each (['bk7', 'sf11', 'caf2'] as const) as id (id)}<button type="button" class={['gb', glass === id && 'on']} onclick={() => (glass = id)}><span>{GLASSES[id][0]}</span><strong>{GLASSES[id][1].toFixed(3)}</strong></button>{/each}
    </div>
    <label class="cl">Incidence {inc}°<input type="range" min="18" max="68" bind:value={inc} /></label>
    <div class="sp"><span>Abbe {spec[2]}</span><strong>θ₂ {refr}°</strong></div>
  </aside>
</main>

<style>
  :global(:root){--bg:oklch(0.13 0.02 168);--sd:oklch(0.17 0.02 168);--ink:oklch(0.95 0.02 156);--mt:oklch(0.84 0.18 152);--ln:oklch(0.32 0.03 166)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  *{box-sizing:border-box} h1,p{margin:0}
  .bch{min-height:100svh;display:grid;grid-template-columns:minmax(0,1fr) minmax(16.5rem,19rem)}
  .vw{position:relative;min-height:24rem} .gl{position:absolute;inset:0}
  .in{background:var(--sd);border-left:1px solid var(--ln);padding:1.1rem;display:grid;align-content:start;gap:.75rem}
  .ey,.gb,.cl,.sp{font-family:'JetBrains Mono Variable',monospace}
  .ey{font-size:.72rem;font-weight:600;color:var(--mt)}
  h1{font:700 clamp(2.1rem,3.2vw,2.75rem)/1.04 'Bricolage Grotesque Variable',sans-serif}
  .sb,.cl{display:grid;gap:.26rem}
  .gb{display:flex;justify-content:space-between;padding:.42rem .58rem;border:1px solid var(--ln);border-radius:2px;background:var(--bg);color:var(--ink);font-size:.74rem;font-weight:600;cursor:pointer}
  .gb.on{background:var(--mt);color:oklch(0.12 0.02 168)}
  .gb:focus-visible,input:focus-visible{outline:2px solid var(--mt);outline-offset:2px}
  .cl{font-size:.74rem} input{accent-color:var(--mt)}
  .sp{display:flex;justify-content:space-between;padding-top:.48rem;border-top:1px solid var(--ln);font-size:.78rem;font-variant-numeric:tabular-nums}
  .sp strong{color:var(--mt)}
  @media(max-width:820px){.bch{grid-template-columns:1fr}.in{border-left:0;border-top:1px solid var(--ln)}}
  @media(prefers-reduced-motion:reduce){*{transition:none;animation:none}}
</style>"""
    return _make_row("v9_three_stage2_06_photonic_prism_array", prompt, think, code)


# =============================================================================
# 07. Wind-Tunnel Streamline Field — Toulouse Aerolab
# =============================================================================
def build_07_wind_tunnel_streamlines() -> dict[str, Any]:
    prompt = (
        "Design a T3 3D subsonic wind-tunnel streamline field around an extruded airfoil for Toulouse Aerolab "
        "in Svelte 5.60, TypeScript 7, and Three.js. Build 24 curved 3D streamline tubes driven by a custom "
        "GLSL velocity-pulse shader. Include a top telemetry header, flight-regime buttons (Cruise 0.28M, "
        "Climb 0.19M, High-AoA), angle-of-attack slider, slate-vermilion OKLCH styling with <=2px corners, "
        "reduced-motion static rendering, and complete Three.js WebGL disposal."
    )
    think = (
        "Wind-tunnel streamline stage for Toulouse Aerolab (Three.js 0.187 + GLSL, Archivo/Rethink Sans/JetBrains Mono, slate/vermilion OKLCH, `<=2px`). "
        "Extruded wing + 24 velocity-pulse `TubeGeometry` streamlines; sync `reg`/`aoa` via `aRef`; settle on reduced motion; dispose GPU buffers, `renderer.dispose()`, `renderer.forceContextLoss()`."
    )
    code = r"""<script lang="ts">
  import * as THREE from 'three';

  type RegId = 'cruise' | 'climb' | 'stall';
  const REGS = { cruise: ['Cruise 0.28M', 0.28, 4, 1.85], climb: ['Climb 0.19M', 0.19, 9, 1.32], stall: ['High-AoA', 0.15, 15, 1.05] } as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let reg = $state<RegId>('cruise'), aoa = $state(4);

  const cur = $derived(REGS[reg]);
  const cl = $derived(Number((0.18 + aoa * 0.095 - Math.max(0, aoa - 13) * 0.14).toFixed(2)));
  const aRef = { aoa: 0.07, spd: 1.85, py: 0 };

  $effect(() => { aRef.aoa = (aoa * Math.PI) / 180; aRef.spd = REGS[reg][3]; });

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true }); } catch { return; }
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene(); scene.background = new THREE.Color(0x101318);
    const cam = new THREE.PerspectiveCamera(42, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 80);
    cam.position.set(0.15, 1.05, 5.9); cam.lookAt(0, 0, 0);
    const kl = new THREE.DirectionalLight(0xf5f8ff, 2.2); kl.position.set(4, 6, 5);
    scene.add(new THREE.AmbientLight(0x8aa2c2, 0.65), kl);

    const sh = new THREE.Shape();
    sh.moveTo(-1.35, 0); sh.bezierCurveTo(-1.1, 0.36, 0.25, 0.32, 1.45, 0.02); sh.bezierCurveTo(0.3, -0.1, -0.95, -0.18, -1.35, 0);
    const wGeo = new THREE.ExtrudeGeometry(sh, { depth: 2.4, bevelEnabled: false }); wGeo.center();
    const wing = new THREE.Mesh(wGeo, new THREE.MeshStandardMaterial({ color: 0x5c697a, metalness: 0.72, roughness: 0.28 }));

    const uT = { value: 0 }, uSp = { value: aRef.spd }, uA = { value: aRef.aoa };
    const sMat = new THREE.ShaderMaterial({
      transparent: true, uniforms: { uT, uSp, uA },
      vertexShader: `varying vec2 vU;varying vec3 vP;void main(){vU=uv;vP=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader: `uniform float uT,uSp,uA;varying vec2 vU;varying vec3 vP;
void main(){float d=smoothstep(.12,.86,.5+.5*sin(vU.x*24.-uT*(4.4*uSp)+vP.z*2.1));
gl_FragColor=vec4(mix(vec3(.42,.74,.98),vec3(.96,.34,.22),smoothstep(-.25,.75,vP.y)*(.45+uA*2.1))*(.46+d*.88),.38+d*.58);}`
    });
    const flow = new THREE.Group();
    for (let i = 0; i < 24; i++) {
      const z = -1 + (i % 4) * 0.66, y0 = -1.2 + Math.floor(i / 4) * 0.48;
      const pts = Array.from({ length: 15 }, (_, s) => { const x = -4.2 + (s / 14) * 8.4; return new THREE.Vector3(x, y0 + (y0 >= 0 ? 0.56 : -0.32) * Math.exp(-x * x * 0.45 - Math.abs(y0) * 0.85), z); });
      flow.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 28, 0.026, 6, false), sMat));
    }
    const rig = new THREE.Group(); rig.add(wing, flow); scene.add(rig);

    const red = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let raf = 0; const t0 = performance.now();
    const tick = (now: number): void => {
      const t = red ? 1.1 : (now - t0) * 0.001;
      uT.value = t; uSp.value = aRef.spd; uA.value = aRef.aoa;
      wing.rotation.z = -aRef.aoa; rig.rotation.set(0.08 + aRef.py * 0.35, -0.32 + Math.sin(t * 0.42) * 0.22, 0);
      renderer.render(scene, cam);
      if (!red) raf = requestAnimationFrame(tick);
    };
    const fit = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; cam.aspect = w / h; cam.updateProjectionMatrix(); renderer.setSize(w, h, false); if (red) tick(t0); };
    const ro = new ResizeObserver(fit); ro.observe(host); fit(); tick(t0);

    return () => {
      cancelAnimationFrame(raf); ro.disconnect();
      scene.traverse((o) => { if (o instanceof THREE.Mesh) { o.geometry.dispose(); (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose()); } });
      renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove();
    };
  });
</script>

<main class="tun">
  <header class="bar">
    <div><p class="ey">TOULOUSE AEROLAB · SUBSONIC</p><h1>Airfoil Streamline Field</h1></div>
    <div class="met"><span>Mach <strong>{cur[1].toFixed(2)}</strong></span><span>Lift Cl <strong>{cl}</strong></span></div>
  </header>
  <section class="vw" aria-label="Tunnel" onpointermove={(e) => (aRef.py = e.clientY / (innerHeight || 1) - 0.5)}>
    <div class="gl" bind:this={hostEl}></div>
    <aside class="dk" aria-label="Controls">
      <div class="rw" role="group" aria-label="Regime">
        {#each (['cruise', 'climb', 'stall'] as const) as k (k)}<button type="button" class={['rb', reg === k && 'on']} onclick={() => { reg = k; aoa = REGS[k][2]; }}>{REGS[k][0]}</button>{/each}
      </div>
      <label class="cl">AoA {aoa}°<input type="range" min="-4" max="18" bind:value={aoa} /></label>
    </aside>
  </section>
</main>

<style>
  :global(:root){--bg:oklch(0.15 0.015 248);--br:oklch(0.19 0.02 248);--ink:oklch(0.96 0.01 240);--sg:oklch(0.68 0.21 26);--hi:oklch(0.87 0.12 32);--ln:oklch(0.34 0.025 248)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  *{box-sizing:border-box} h1,p{margin:0}
  .tun{min-height:100svh;display:grid;grid-template-rows:auto 1fr}
  .bar{background:var(--br);border-bottom:1px solid var(--ln);padding:.8rem 1.2rem;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:.65rem}
  .ey,.met,.rb,.cl{font-family:'JetBrains Mono Variable',monospace}
  .ey{font-size:.72rem;font-weight:600;color:var(--hi)}
  h1{font:700 clamp(2.1rem,3.6vw,2.85rem)/1.03 'Archivo Variable',sans-serif}
  .met{display:flex;gap:.85rem;font-size:.8rem;font-variant-numeric:tabular-nums} .met strong{color:var(--hi)}
  .vw{position:relative;min-height:24rem;overflow:hidden} .gl{position:absolute;inset:0}
  .dk{position:absolute;left:1rem;right:1rem;bottom:1rem;z-index:2;max-width:22rem;background:var(--br);border:1px solid var(--ln);border-left:3px solid var(--sg);border-radius:2px;padding:.75rem .9rem;display:grid;gap:.46rem}
  .rw{display:grid;grid-template-columns:repeat(3,1fr);gap:.3rem}
  .rb{padding:.38rem;border:1px solid var(--ln);background:var(--bg);color:var(--ink);font-size:.71rem;font-weight:600;cursor:pointer}
  .rb.on{background:var(--sg);color:oklch(0.11 0.01 248)}
  .rb:focus-visible,input:focus-visible{outline:2px solid var(--hi);outline-offset:2px}
  .cl{display:grid;gap:.14rem;font-size:.74rem} input{accent-color:var(--sg)}
  @media(prefers-reduced-motion:reduce){*{transition:none;animation:none}}
</style>"""
    return _make_row("v9_three_stage2_07_wind_tunnel_streamlines", prompt, think, code)


# =============================================================================
# 08. Horological Gear Escapement Wireframe — Glashutte Chronometrie
# =============================================================================
def build_08_horological_escapement() -> dict[str, Any]:
    prompt = (
        "Create a T3 3D horological gear escapement wireframe stage for Glashutte Chronometrie in Svelte 5.60, "
        "TypeScript 7, and Three.js. Procedurally extrude a toothed escape wheel, oscillating balance wheel, "
        "hairline Archimedean balance spring, and wireframe blueprint overlays shaded with a custom GLSL "
        "anisotropic brushed-gold ShaderMaterial. Include beat-rate presets (18,000 vph, 21,600 vph, 28,800 vph), "
        "balance amplitude slider, nocturnal slate-champagne OKLCH palette (<=2px corners), reduced-motion static "
        "frame, and complete WebGL teardown."
    )
    think = (
        "3D tourbillon escapement bench for Glashutte Chronometrie in Three.js 0.187 + GLSL (Newsreader/Rethink Sans/JetBrains Mono, slate + champagne OKLCH, `<=2px`). "
        "Extruded 15-tooth escape gear + `EdgesGeometry` wireframe, oscillating balance rim, and spiral `Line` spring with gold `ShaderMaterial`; sync `bIdx`/`amp` to plain `cRef` in separate `$effect`; settle on reduced motion; dispose GPU resources, `renderer.dispose()`, `renderer.forceContextLoss()`."
    )
    code = r"""<script lang="ts">
  import * as THREE from 'three';

  const BEATS = [['v18', '18,000 vph', 2.5, 4.1], ['v21', '21,600 vph', 3.0, 5.2], ['v28', '28,800 vph', 4.0, 6.8]] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let bIdx = $state(1), amp = $state(285);

  const cur = $derived(BEATS[bIdx]);
  const ms = $derived(Math.round(1000 / cur[2]));
  const cRef = { om: 5.2, a: 2.49, px: 0 };

  $effect(() => { cRef.om = BEATS[bIdx][3]; cRef.a = (amp * Math.PI) / 360; });

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true }); } catch { return; }
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene(); scene.background = new THREE.Color(0x0f1116);
    const cam = new THREE.PerspectiveCamera(40, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 70);
    cam.position.set(0.2, 2.7, 4.9); cam.lookAt(0, 0, 0);

    const uT = { value: 0 };
    const gMat = new THREE.ShaderMaterial({
      uniforms: { uT },
      vertexShader: `varying vec3 vN,vW,vL;void main(){vL=position;vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;vN=normalize(mat3(modelMatrix)*normal);gl_Position=projectionMatrix*viewMatrix*w;}`,
      fragmentShader: `uniform float uT;varying vec3 vN,vW,vL;
void main(){vec3 N=normalize(vN),V=normalize(cameraPosition-vW),L=normalize(vec3(.55,.9,.45));float a=atan(vL.y,vL.x);
gl_FragColor=vec4(vec3(.76,.62,.38)*(.38+max(dot(N,L),0.)*.72)+vec3(.98,.91,.74)*(pow(abs(sin(a*2.+uT*.5)),3.)*.55+pow(1.-max(dot(N,V),0.),2.2)*.45),1.);}`
    });

    const sh = new THREE.Shape(), st = (Math.PI * 2) / 15;
    for (let i = 0; i < 15; i++) {
      const a = i * st;
      sh[i ? 'lineTo' : 'moveTo'](Math.cos(a) * 0.88, Math.sin(a) * 0.88);
      sh.lineTo(Math.cos(a + st * 0.45) * 1.15, Math.sin(a + st * 0.45) * 1.15);
    }
    const eGeo = new THREE.ExtrudeGeometry(sh, { depth: 0.12, bevelEnabled: false }); eGeo.center();
    const esc = new THREE.Group(); esc.position.set(-1.12, 0, -0.15); esc.rotation.x = Math.PI / 2;
    esc.add(new THREE.Mesh(eGeo, gMat), new THREE.LineSegments(new THREE.EdgesGeometry(eGeo, 20), new THREE.LineBasicMaterial({ color: 0xf4dca4 })));

    const bal = new THREE.Group(); bal.position.set(0.85, 0.16, 0.1);
    const rim = new THREE.Mesh(new THREE.TorusGeometry(1.24, 0.09, 10, 44), gMat); rim.rotation.x = Math.PI / 2;
    const sPts = Array.from({ length: 84 }, (_, i) => { const f = i / 83, a = f * Math.PI * 9, r = 0.2 + f * 0.68; return new THREE.Vector3(Math.cos(a) * r, 0.18, Math.sin(a) * r); });
    const spr = new THREE.Line(new THREE.BufferGeometry().setFromPoints(sPts), new THREE.LineBasicMaterial({ color: 0x8eb8ff }));
    bal.add(rim, new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.05, 0.09), gMat), spr);
    const cal = new THREE.Group(); cal.add(esc, bal); scene.add(cal);

    const red = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let raf = 0; const t0 = performance.now();
    const tick = (now: number): void => {
      const t = red ? 1.05 : (now - t0) * 0.001, osc = Math.sin(t * cRef.om);
      uT.value = t; bal.rotation.y = osc * cRef.a * 0.7; spr.scale.set(1 + osc * 0.07, 1, 1 + osc * 0.07); esc.rotation.z = -t * cRef.om * 0.34;
      cal.rotation.set(0.15, Math.sin(t * 0.32) * 0.24 + cRef.px, 0);
      renderer.render(scene, cam);
      if (!red) raf = requestAnimationFrame(tick);
    };
    const fit = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; cam.aspect = w / h; cam.updateProjectionMatrix(); renderer.setSize(w, h, false); if (red) tick(t0); };
    const ro = new ResizeObserver(fit); ro.observe(host); fit(); tick(t0);

    return () => {
      cancelAnimationFrame(raf); ro.disconnect();
      scene.traverse((o) => { if (o instanceof THREE.Mesh || o instanceof THREE.Line) { o.geometry.dispose(); (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose()); } });
      renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove();
    };
  });
</script>

<main class="chr" onpointermove={(e) => (cRef.px = (e.clientX / (innerWidth || 1) - 0.5) * 1.4)}>
  <div class="gl" bind:this={hostEl}></div>
  <header class="crd ms"><p class="ey">GLASHUTTE CHRONOMETRIE</p><h1>Tourbillon Gear Wireframe</h1><p class="sb">15-tooth escape wheel, blued hairspring, gold rim.</p></header>
  <section class="crd bc" aria-label="Escapement regulation">
    <div class="rw" role="group" aria-label="Beat rate">
      {#each BEATS as b, i (b[0])}<button type="button" class={['vb', bIdx === i && 'on']} onclick={() => (bIdx = i)}>{b[1]}</button>{/each}
    </div>
    <label class="cl">Amplitude {amp}°<input type="range" min="180" max="320" step="5" bind:value={amp} /></label>
    <div class="rd"><span>Rate <strong>{cur[2].toFixed(1)} Hz</strong></span><span>Cycle <strong>{ms} ms</strong></span></div>
  </section>
</main>

<style>
  :global(:root){--bg:oklch(0.13 0.01 260);--pn:oklch(0.17 0.014 260/.94);--ink:oklch(0.96 0.01 80);--ch:oklch(0.83 0.11 82);--ln:oklch(0.35 0.02 258)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  *{box-sizing:border-box} h1,p{margin:0}
  .chr{position:relative;min-height:100svh;overflow:hidden;display:flex;flex-direction:column;justify-content:space-between;padding:1.1rem;gap:1rem}
  .gl{position:absolute;inset:0}
  .crd{position:relative;z-index:2;background:var(--pn);border:1px solid var(--ln);border-radius:2px;padding:.82rem}
  .ms{width:min(25rem,100%);border-top:2px solid var(--ch)}
  .ey,.vb,.cl,.rd{font-family:'JetBrains Mono Variable',monospace}
  .ey{font-size:.72rem;font-weight:600;color:var(--ch)}
  h1{font:600 clamp(2.2rem,3.8vw,3rem)/1.03 'Newsreader Variable',serif;margin:.14rem 0}
  .sb{font-size:.92rem;color:oklch(0.88 0.02 78)}
  .bc{align-self:flex-end;width:min(22rem,100%);display:grid;gap:.46rem}
  .rw{display:grid;grid-template-columns:repeat(3,1fr);gap:.3rem}
  .vb{padding:.38rem;border:1px solid var(--ln);background:var(--bg);color:var(--ink);font-size:.71rem;font-weight:600;cursor:pointer}
  .vb.on{background:var(--ch);color:oklch(0.13 0.01 260)}
  .vb:focus-visible,input:focus-visible{outline:2px solid var(--ch);outline-offset:2px}
  .cl{display:grid;gap:.14rem;font-size:.74rem} input{accent-color:var(--ch)}
  .rd{display:flex;justify-content:space-between;padding-top:.38rem;border-top:1px solid var(--ln);font-size:.76rem;font-variant-numeric:tabular-nums}
  .rd strong{color:var(--ch)}
  @media(prefers-reduced-motion:reduce){*{transition:none;animation:none}}
</style>"""
    return _make_row("v9_three_stage2_08_horological_escapement", prompt, think, code)


# =============================================================================
# 09. Glacial Ice-Core Crystal Shader — Tromso Cryo Archive
# =============================================================================
def build_09_glacial_ice_crystal() -> dict[str, Any]:
    prompt = (
        "Build a T3 3D glacial ice-core crystal birefringence stage for Tromso Cryo Archive in Svelte 5.60, "
        "TypeScript 7, and Three.js with a custom GLSL cross-polarized crystalline grain ShaderMaterial "
        "and orbiting hexagonal ice-crystal shards (InstancedMesh). Arrange as a framed arctic gallery viewport "
        "with epoch horizon buttons (Holocene 420m, Younger Dryas 1180m, Eemian 2450m), analyzer polarization "
        "slider, deep glacial indigo-cyan OKLCH palette (<=2px corners), reduced-motion static frame, and full "
        "Three.js WebGL cleanup."
    )
    think = (
        "Framed cryo-archive viewport for Tromso Cryo Archive in Three.js 0.187 + GLSL (Unbounded/Plus Jakarta Sans/JetBrains Mono, indigo + glacial cyan OKLCH, `<=2px`). "
        "Cylindrical ice-core sample renders 3D crystal birefringence + Fresnel frost encircled by 28 `InstancedMesh` hexagonal shards; sync `ep`/`pol` to plain `iRef` in separate `$effect`; settle on reduced motion; dispose GPU resources, `renderer.dispose()`, `renderer.forceContextLoss()`."
    )
    code = r"""<script lang="ts">
  import * as THREE from 'three';

  const EPOCHS = [['hol', 'Holocene 420m', 3.8, 5.4, 278], ['dry', 'Dryas 1180m', 12.4, 8.2, 214], ['eem', 'Eemian 2450m', 124.0, 3.6, 286]] as const;

  let hostEl = $state<HTMLDivElement | null>(null);
  let ep = $state(1), pol = $state(45);

  const cur = $derived(EPOCHS[ep]);
  const dn = $derived(Number((0.0031 * (0.65 + 0.35 * Math.abs(Math.sin((pol * Math.PI) / 90)))).toFixed(4)));
  const iRef = { scl: 8.2, p: 0.785, px: 0 };

  $effect(() => { iRef.scl = EPOCHS[ep][3]; iRef.p = (pol * Math.PI) / 180; });

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true }); } catch { return; }
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene(); scene.background = new THREE.Color(0x09111f);
    const cam = new THREE.PerspectiveCamera(40, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 70);
    cam.position.set(0, 0.35, 5.3); cam.lookAt(0, 0, 0);

    const uT = { value: 0 }, uS = { value: iRef.scl }, uP = { value: iRef.p };
    const cMat = new THREE.ShaderMaterial({
      uniforms: { uT, uS, uP },
      vertexShader: `varying vec3 vN,vW,vO;void main(){vO=position;vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;vN=normalize(mat3(modelMatrix)*normal);gl_Position=projectionMatrix*viewMatrix*w;}`,
      fragmentShader: `uniform float uT,uS,uP;varying vec3 vN,vW,vO;
void main(){vec3 N=normalize(vN),V=normalize(cameraPosition-vW),p=vO*uS*.48;
float c=sin(p.x*1.7+cos(p.y*2.1))+cos(p.z*1.9-sin(p.x*1.5)),a=floor(c*2.4)*1.3+uP*2.+uT*.4,fr=pow(1.-max(dot(N,V),0.),2.2);
gl_FragColor=vec4(mix(vec3(.08,.2,.36),vec3(.36+.55*cos(a),.58+.38*cos(a+1.4),.8+.2*cos(a+2.6)),.68)+vec3(.82,.96,1.)*(fr*.8+smoothstep(.08,.01,abs(fract(c*2.4)-.5))*.42),1.);}`
    });

    const core = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 3.25, 36, 12), cMat);
    const capGeo = new THREE.TorusGeometry(1.12, 0.032, 8, 36), capMat = new THREE.MeshBasicMaterial({ color: 0x6cd8f5, wireframe: true });
    const tCap = new THREE.Mesh(capGeo, capMat); tCap.rotation.x = Math.PI / 2; tCap.position.y = 1.64;
    const bCap = new THREE.Mesh(capGeo, capMat); bCap.rotation.x = Math.PI / 2; bCap.position.y = -1.64;
    const shards = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.07, 0.07, 0.3, 6), new THREE.MeshBasicMaterial({ color: 0x9ae8ff }), 24);
    const dum = new THREE.Object3D();
    for (let i = 0; i < 24; i++) { const a = (i / 24) * Math.PI * 2, r = 1.75 + (i % 3) * 0.34; dum.position.set(Math.cos(a) * r, ((i % 7) - 3) * 0.45, Math.sin(a) * r); dum.rotation.set(i * 0.4, a, i * 0.25); dum.updateMatrix(); shards.setMatrixAt(i, dum.matrix); }
    shards.instanceMatrix.needsUpdate = true;
    const grp = new THREE.Group(); grp.add(core, tCap, bCap, shards); scene.add(grp);

    const red = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let raf = 0; const t0 = performance.now();
    const tick = (now: number): void => {
      const t = red ? 1.45 : (now - t0) * 0.001;
      uT.value = t; uS.value = iRef.scl; uP.value = iRef.p;
      core.rotation.y = t * 0.55 + iRef.px; shards.rotation.y = -t * 0.32; grp.rotation.z = Math.sin(t * 0.4) * 0.1;
      renderer.render(scene, cam);
      if (!red) raf = requestAnimationFrame(tick);
    };
    const fit = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; cam.aspect = w / h; cam.updateProjectionMatrix(); renderer.setSize(w, h, false); if (red) tick(t0); };
    const ro = new ResizeObserver(fit); ro.observe(host); fit(); tick(t0);

    return () => {
      cancelAnimationFrame(raf); ro.disconnect();
      scene.traverse((o) => { if (o instanceof THREE.Mesh) { o.geometry.dispose(); (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose()); } });
      renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove();
    };
  });
</script>

<main class="cr">
  <header class="hd">
    <div><p class="ey">TROMSO CRYO ARCHIVE</p><h1>Glacial Ice-Core Crystal</h1></div>
    <nav class="ep" aria-label="Horizon">
      {#each EPOCHS as e, i (e[0])}<button type="button" class={['eb', ep === i && 'on']} onclick={() => (ep = i)}>{e[1]}</button>{/each}
    </nav>
  </header>
  <section class="fr" onpointermove={(e) => (iRef.px = (e.clientX / (innerWidth || 1) - 0.5) * 1.6)} aria-label="Ice core"><div class="gl" bind:this={hostEl}></div></section>
  <footer class="br">
    <label class="cl ct">Analyzer {pol}°<input type="range" min="0" max="180" bind:value={pol} /></label>
    <div class="cl"><span>Age</span><strong>{cur[2]} ka</strong></div>
    <div class="cl"><span>Δn</span><strong>{dn}</strong></div>
  </footer>
</main>

<style>
  :global(:root){--bg:oklch(0.13 0.03 248);--sf:oklch(0.18 0.03 248);--ink:oklch(0.96 0.01 220);--ic:oklch(0.84 0.13 210);--ln:oklch(0.34 0.04 242)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  *{box-sizing:border-box} h1,p{margin:0}
  .cr{min-height:100svh;padding:.9rem 1.1rem;display:grid;grid-template-rows:auto 1fr auto;gap:.6rem}
  .hd{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:.6rem;padding-bottom:.42rem;border-bottom:1px solid var(--ln)}
  .ey,.eb,.cl{font-family:'JetBrains Mono Variable',monospace}
  .ey{font-size:.72rem;font-weight:600;color:var(--ic)}
  h1{font:600 clamp(1.95rem,3.2vw,2.55rem)/1.08 'Unbounded Variable',sans-serif}
  .ep{display:flex;flex-wrap:wrap;gap:.32rem}
  .eb{padding:.38rem .56rem;border:1px solid var(--ln);background:var(--sf);color:var(--ink);font-size:.72rem;font-weight:600;cursor:pointer}
  .eb.on{background:var(--ic);color:oklch(0.12 0.02 248)}
  .eb:focus-visible,input:focus-visible{outline:2px solid var(--ic);outline-offset:2px}
  .fr{position:relative;min-height:22rem;border:1px solid var(--ln);border-radius:2px;overflow:hidden} .gl{position:absolute;inset:0}
  .br{display:grid;grid-template-columns:minmax(11rem,1.4fr) repeat(2,1fr);gap:.5rem}
  .cl{background:var(--sf);border:1px solid var(--ln);border-radius:2px;padding:.48rem .62rem;display:grid;gap:.14rem;font-size:.74rem}
  .cl strong{font-size:.95rem;color:var(--ic);font-variant-numeric:tabular-nums}
  input{accent-color:var(--ic)}
  @media(max-width:720px){.br{grid-template-columns:repeat(2,1fr)}.ct{grid-column:1/-1}}
  @media(prefers-reduced-motion:reduce){*{transition:none;animation:none}}
</style>"""
    return _make_row("v9_three_stage2_09_glacial_ice_crystal", prompt, think, code)


# =============================================================================
# 10. Textile Loom Wave Surface — Biella Jacquard Mill
# =============================================================================
def build_10_textile_loom_wave() -> dict[str, Any]:
    prompt = (
        "Create a T3 3D parametric textile loom wave surface stage for Biella Jacquard Mill in Svelte 5.60, "
        "TypeScript 7, and Three.js with a custom GLSL woven warp-and-weft ShaderMaterial and suspended brass "
        "heddle bars. Place the 3D woven surface on the left and a mill specification rail on the right with "
        "weave pattern controls (Twill 2/2, Satin 5/1, Herringbone), warp tension slider, thread-count metrics, "
        "warm umber-terracotta OKLCH tokens (<=2px corners), reduced-motion static frame, and complete WebGL "
        "resource disposal."
    )
    think = (
        "Split textile-mill 3D loom stage for Biella Jacquard Mill in Three.js 0.187 + GLSL (Fraunces/Plus Jakarta Sans/JetBrains Mono, umber + terracotta + linen OKLCH, `<=2px`). "
        "84x54 `PlaneGeometry` billows under warp waves with Twill/Satin/Herringbone fragment weave beneath 3 oscillating brass heddles; sync `wIdx`/`warp` to plain `lRef` in separate `$effect`; settle on reduced motion; dispose GPU resources, `renderer.dispose()`, `renderer.forceContextLoss()`."
    )
    code = r"""<script lang="ts">
  import * as THREE from 'three';

  const WEAVES = [['twill', 'Twill 2/2', 0, 315, 84, 76], ['satin', 'Satin 5/1', 1, 268, 112, 94], ['herr', 'Herringbone', 2, 342, 92, 82]] as const;

  let loomEl = $state<HTMLDivElement | null>(null);
  let wIdx = $state(0), warp = $state(54);

  const cur = $derived(WEAVES[wIdx]);
  const crimp = $derived(Number((6.4 - warp * 0.045).toFixed(1)));
  const lRef = { mode: 0, ten: 0.54, px: 0, py: 0 };

  $effect(() => { lRef.mode = WEAVES[wIdx][2]; lRef.ten = warp / 100; });

  $effect(() => {
    const host = loomEl;
    if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true }); } catch { return; }
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene(); scene.background = new THREE.Color(0x16110e);
    const cam = new THREE.PerspectiveCamera(40, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 70);
    cam.position.set(0.3, 3.0, 5.2); cam.lookAt(0, -0.1, 0);
    const kl = new THREE.DirectionalLight(0xfff0df, 2); kl.position.set(4, 7, 4);
    scene.add(new THREE.AmbientLight(0xd2b79c, 0.65), kl);

    const uT = { value: 0 }, uM = { value: lRef.mode }, uN = { value: lRef.ten }, uD = { value: new THREE.Vector2() };
    const cGeo = new THREE.PlaneGeometry(6.2, 4.2, 80, 52); cGeo.rotateX(-Math.PI / 2);
    const cMat = new THREE.ShaderMaterial({
      side: THREE.DoubleSide, uniforms: { uT, uM, uN, uD },
      vertexShader: `uniform float uT,uN;uniform vec2 uD;varying vec2 vU;varying float vW;
void main(){vU=uv;vec3 p=position;float dy=(sin(p.x*1.5-uT*1.8)*cos(p.z*1.2+uT*.85)+sin(p.x*2.6-uT*2.2)*.3)*.38*(1.25-uN*.65)+exp(-length(p.xz-uD*2.4)*.85)*.32;p.y+=dy;vW=dy;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}`,
      fragmentShader: `uniform float uM;varying vec2 vU;varying float vW;
void main(){vec2 c=vU*vec2(80.,56.),id=floor(c),f=fract(c);
float ov=uM<.5?step(2.,mod(id.x+id.y,4.)):uM<1.5?step(4.,mod(id.x+id.y*2.,5.)):step(2.,mod(id.x*(mod(floor(id.x/6.),2.)*2.-1.)+id.y,4.));
float sh=mix(sin(f.y*3.1416),sin(f.x*3.1416),ov),sn=pow(clamp(.55+vW*1.25,0.,1.),2.2);
gl_FragColor=vec4(mix(vec3(.84,.39,.24),vec3(.88,.82,.72),ov)*(.48+sh*.58)*(.72+sn*.58)+vec3(.96,.86,.72)*sn*.16,1.);}`
    });
    const cloth = new THREE.Mesh(cGeo, cMat);
    const bGeo = new THREE.CylinderGeometry(0.036, 0.036, 6.5, 10); bGeo.rotateZ(Math.PI / 2);
    const bMat = new THREE.MeshStandardMaterial({ color: 0xc9965c, metalness: 0.8, roughness: 0.28 });
    const rods = [0, 1, 2].map((i) => { const r = new THREE.Mesh(bGeo, bMat); r.position.set(0, 0.92, -1.25 + i * 1.25); scene.add(r); return r; });
    scene.add(cloth);

    const red = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let raf = 0; const t0 = performance.now();
    const tick = (now: number): void => {
      const t = red ? 1.35 : (now - t0) * 0.001;
      uT.value = t; uM.value = lRef.mode; uN.value = lRef.ten; uD.value.set(lRef.px, lRef.py);
      rods.forEach((r, i) => { r.position.y = 0.88 + Math.sin(t * 2.2 + i * 1.9) * 0.18; });
      cloth.rotation.y = Math.sin(t * 0.3) * 0.14; renderer.render(scene, cam);
      if (!red) raf = requestAnimationFrame(tick);
    };
    const fit = (): void => { const w = host.clientWidth || 1, h = host.clientHeight || 1; cam.aspect = w / h; cam.updateProjectionMatrix(); renderer.setSize(w, h, false); if (red) tick(t0); };
    const ro = new ResizeObserver(fit); ro.observe(host); fit(); tick(t0);

    return () => {
      cancelAnimationFrame(raf); ro.disconnect();
      scene.traverse((o) => { if (o instanceof THREE.Mesh) { o.geometry.dispose(); (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose()); } });
      renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove();
    };
  });
</script>

<main class="ml">
  <section class="vw" onpointermove={(e) => { lRef.px = (e.clientX / (innerWidth || 1) - 0.5) * 2; lRef.py = (e.clientY / (innerHeight || 1) - 0.5) * 2; }} aria-label="Fabric surface"><div class="gl" bind:this={loomEl}></div></section>
  <aside class="rl">
    <p class="ey">BIELLA JACQUARD MILL</p>
    <h1>Woven Wave Surface</h1>
    <div class="wv" role="group" aria-label="Weave">
      {#each WEAVES as w, i (w[0])}<button type="button" class={['wb', wIdx === i && 'on']} onclick={() => (wIdx = i)}><span>{w[1]}</span><strong>{w[3]} gsm</strong></button>{/each}
    </div>
    <label class="cl">Tension {warp} N/cm<input type="range" min="20" max="95" bind:value={warp} /></label>
    <div class="sh"><span>{cur[4]}×{cur[5]}</span><strong>Crimp {crimp}%</strong></div>
  </aside>
</main>

<style>
  :global(:root){--bg:oklch(0.14 0.014 42);--rl:oklch(0.18 0.018 42);--ink:oklch(0.96 0.01 72);--tr:oklch(0.72 0.16 42);--li:oklch(0.89 0.04 78);--ln:oklch(0.34 0.03 46)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  *{box-sizing:border-box} h1,p{margin:0}
  .ml{min-height:100svh;display:grid;grid-template-columns:minmax(0,1fr) minmax(16.5rem,19rem)}
  .vw{position:relative;min-height:24rem} .gl{position:absolute;inset:0}
  .rl{background:var(--rl);border-left:1px solid var(--ln);padding:1.1rem;display:grid;align-content:start;gap:.75rem}
  .ey,.wb,.cl,.sh{font-family:'JetBrains Mono Variable',monospace}
  .ey{font-size:.72rem;font-weight:600;color:var(--li)}
  h1{font:600 clamp(2.15rem,3.3vw,2.8rem)/1.03 'Fraunces Variable',serif}
  .wv,.cl{display:grid;gap:.26rem}
  .wb{display:flex;justify-content:space-between;padding:.42rem .58rem;border:1px solid var(--ln);border-radius:2px;background:var(--bg);color:var(--ink);font-size:.74rem;font-weight:600;cursor:pointer}
  .wb.on{background:var(--tr);color:oklch(0.12 0.01 42)}
  .wb:focus-visible,input:focus-visible{outline:2px solid var(--li);outline-offset:2px}
  .cl{font-size:.74rem} input{accent-color:var(--tr)}
  .sh{display:flex;justify-content:space-between;padding-top:.48rem;border-top:1px solid var(--ln);font-size:.78rem;font-variant-numeric:tabular-nums}
  .sh strong{color:var(--li)}
  @media(max-width:820px){.ml{grid-template-columns:1fr}.rl{border-left:0;border-top:1px solid var(--ln)}}
  @media(prefers-reduced-motion:reduce){*{transition:none;animation:none}}
</style>"""
    return _make_row("v9_three_stage2_10_textile_loom_wave", prompt, think, code)


def build_all_rows() -> list[dict[str, Any]]:
    return [
        build_01_glass_atrium_optics(),
        build_02_orbital_lidar_sphere(),
        build_03_acoustic_ribbon_mesh(),
        build_04_kinetic_sculpture_pedestal(),
        build_05_seismic_terrain_grid(),
        build_06_photonic_prism_array(),
        build_07_wind_tunnel_streamlines(),
        build_08_horological_escapement(),
        build_09_glacial_ice_crystal(),
        build_10_textile_loom_wave(),
    ]


def _audit_three_contract(row: dict[str, Any]) -> list[str]:
    errs: list[str] = []
    files = extract_files_from_row(row)
    src = files.get("src/App.svelte", "")
    if not src:
        return ["missing_app_svelte"]

    if "renderer.dispose()" not in src:
        errs.append("missing_renderer_dispose")
    if "renderer.forceContextLoss()" not in src:
        errs.append("missing_renderer_forceContextLoss")
    if "cancelAnimationFrame(" not in src:
        errs.append("missing_cancelAnimationFrame")
    if "ShaderMaterial" not in src:
        errs.append("missing_ShaderMaterial")

    style_m = re.search(r"<style\b[^>]*>(.*?)</style\s*>", src, re.I | re.S)
    css = style_m.group(1) if style_m else ""
    if re.search(r"#[0-9a-fA-F]{3,8}\b", css):
        errs.append("hex_literal_in_style")
    if "oklch(" not in css.lower():
        errs.append("missing_oklch_in_style")
    if re.search(r"!\s*important", css, re.I):
        errs.append("important_in_style")
    for m in re.finditer(r"border-radius\s*:\s*([0-9]+(?:\.[0-9]+)?)(px|rem|%)", css, re.I):
        val = float(m.group(1))
        unit = m.group(2).lower()
        if unit == "%" or (unit == "px" and val > 2.0) or (unit == "rem" and val > 0.125):
            errs.append(f"radius_exceeds_2px:{val}{unit}")

    if row.get("is_multimodal") is not False:
        errs.append("is_multimodal_not_false")
    if row.get("source") != "v9_compact_ts7_mastery":
        errs.append("wrong_source")
    if row.get("eval_bucket") != "motion_webgl":
        errs.append("wrong_eval_bucket")
    if row.get("interaction_mode") != "single_shot":
        errs.append("wrong_interaction_mode")
    if row.get("mode") != "think":
        errs.append("wrong_mode")
    if row.get("tools") != []:
        errs.append("nonempty_tools")
    return errs


def _verify_worker(item: tuple[str, dict[str, str]]) -> dict[str, Any]:
    rid, files = item
    from visual_kinematics_verifier import verify_candidate

    res = verify_candidate(files, aesthetic_world=VERIFICATION_WORLD, motion_tier="T3")
    rt = res.get("runtime") or {}
    sc = res.get("static_checks") or {}
    return {
        "id": rid,
        "passed": bool(res.get("passed")),
        "failure_reasons": res.get("failure_reasons") or [],
        "hygiene_violations": (res.get("hygiene") or {}).get("violations") or [],
        "svelte_check_ok": bool((sc.get("svelte_check") or {}).get("ok")),
        "oxlint_ok": bool((sc.get("oxlint") or {}).get("ok")),
        "vite_build_ok": bool((sc.get("vite_build") or {}).get("ok")),
        "static_errors": {
            k: v.get("stderr", "")[-320:]
            for k, v in sc.items()
            if not v.get("ok")
        },
        "leaked_rafs_after_unmount": rt.get("leaked_rafs_after_unmount", -1),
        "leaked_webgl_contexts": rt.get("leaked_webgl_contexts", -1),
        "min_canvas_host_coverage": rt.get("min_canvas_host_coverage", 0.0),
        "min_canvas_non_blank": rt.get("min_canvas_non_blank", 0.0),
        "delta_time": rt.get("delta_time", 0.0),
        "reduced_motion_delta": rt.get("reduced_motion_delta", 1.0),
        "apca_body": rt.get("apca_lc_body"),
        "apca_h1": rt.get("apca_lc_h1"),
        "h1_body_ratio": rt.get("h1_body_ratio"),
        "desktop_overflow": rt.get("desktop_overflow_px", 0),
        "mobile_overflow": rt.get("mobile_overflow_px", 0),
        "webgl_errors": rt.get("webgl_errors") or [],
        "console_errors": rt.get("console_errors") or [],
    }


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    t0 = time.perf_counter()
    rows = build_all_rows()
    print(f"[pack_three_stage_v2] Built {len(rows)} Three.js 0.187 + GLSL ShaderMaterial T3 apps", flush=True)

    # 1. Policy + strict Three.js contract audit
    for r in rows:
        p = check_v9_policy(r)
        c = _audit_three_contract(r)
        if p or c:
            print("CONTRACT/POLICY FAIL:", r["id"], "policy=", p, "contract=", c, flush=True)
            return 1
    print("[pack_three_stage_v2] Policy + Three.js contract audit: 10/10 PASS", flush=True)

    # 2. LeakageFirewall against canary_10, arena_briefs_20, arena_enterprise_20
    fw = LeakageFirewall(BENCHMARK_PATHS, n=6, benchmark_fail_threshold=0.55)
    leak_rep = fw.check_corpus(rows, check_intra_clones=True)
    print(
        f"[pack_three_stage_v2] LeakageFirewall: passed={leak_rep['passed']} "
        f"leaks={len(leak_rep['leaks'])} entity_leaks={len(leak_rep['entity_leaks'])} "
        f"intra_clones={len(leak_rep['clones'])}",
        flush=True,
    )
    if not leak_rep["passed"]:
        print(json.dumps(leak_rep, indent=2), flush=True)
        return 1

    # 3. 5-shingle alpha-renamed dedup (standalone max pairwise < 0.50 AND combined clone_ratio == 1.0)
    dedup, dstats = cluster_dedup_rows(rows, threshold=0.50, max_per_cluster=1)
    sigs = [(r["id"], row_code_signature(r)) for r in rows]
    max_pair = (0.0, "", "")
    for i in range(len(sigs)):
        for j in range(i + 1, len(sigs)):
            sim = shingle_jaccard(sigs[i][1], sigs[j][1])
            if sim > max_pair[0]:
                max_pair = (sim, sigs[i][0], sigs[j][0])
    print(
        f"[pack_three_stage_v2] Standalone 5-shingle dedup: {dstats} | "
        f"max_pairwise_jaccard={max_pair[0]:.4f} ({max_pair[1]} vs {max_pair[2]})",
        flush=True,
    )
    if len(dedup) != len(rows) or dstats["clone_ratio"] != 1.0 or max_pair[0] >= 0.50:
        print("DEDUP/JACCARD FAIL", flush=True)
        return 1

    existing_packs = [
        STAGING_DIR / "compact_ts7_mastery.jsonl",
        STAGING_DIR / "pack_webgl_ts7.jsonl",
        STAGING_DIR / "pack_ogl_strict_ts7.jsonl",
        STAGING_DIR / "pack_gsap_ts7.jsonl",
        STAGING_DIR / "pack_raf_editorial_ts7.jsonl",
        STAGING_DIR / "pack_lwc_ts7.jsonl",
    ]
    existing_rows: list[dict[str, Any]] = []
    for ep in existing_packs:
        existing_rows.extend(_load_jsonl(ep))
    existing_sigs = [(str(r.get("id", "")), row_code_signature(r)) for r in existing_rows]
    max_ext = (0.0, "", "")
    for rid, sig in sigs:
        for eid, esig in existing_sigs:
            sim = shingle_jaccard(sig, esig)
            if sim > max_ext[0]:
                max_ext = (sim, rid, eid)
    comb_dedup, comb_stats = cluster_dedup_rows(existing_rows + rows, threshold=0.70, max_per_cluster=1)
    print(
        f"[pack_three_stage_v2] Cross-pack dedup ({len(existing_rows)} existing + {len(rows)} new): "
        f"max_ext_jaccard={max_ext[0]:.4f} ({max_ext[1]} vs {max_ext[2]}) | clone_ratio={comb_stats['clone_ratio']}",
        flush=True,
    )
    if max_ext[0] >= 0.50 or len(comb_dedup) != len(existing_rows) + len(rows):
        print("CROSS-PACK OVERLAP DETECTED", flush=True)
        return 1

    # 4. Exact Qwen3.8 supervised token count check (~1,800-2,700)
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
    min_tok = min(c for _, c in tok_counts)
    max_tok = max(c for _, c in tok_counts)
    print(f"[pack_three_stage_v2] Qwen3.8 supervised tokens: min={min_tok} max={max_tok}", flush=True)
    for rid, c in tok_counts:
        print(f"  [TOK] {rid}: {c}", flush=True)
    if max_tok > 2700:
        print("TOKEN CAP EXCEEDED (>2700)", flush=True)
        return 1

    # 5. Real @sveltejs/mcp svelte-autofixer (10/10 0-issue clean)
    items = [
        {"id": r["id"], "filename": "App.svelte", "code": extract_files_from_row(r)["src/App.svelte"]}
        for r in rows
    ]
    in_p = Path("/tmp/v9_pack_three_stage2_af_in.json")
    out_p = Path("/tmp/v9_pack_three_stage2_af_out.json")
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
        f"[pack_three_stage_v2] @sveltejs/mcp svelte-autofixer: "
        f"{len(items) - len(bad_af)}/{len(items)} 0-issue clean, "
        f"{len(items) - len(sugg_af)}/{len(items)} 0-suggestion clean",
        flush=True,
    )
    if bad_af:
        for b in bad_af:
            print("  AF ISSUE:", b["id"], b["issues"], flush=True)
        return 1

    # 6. 100% LIVE verify_candidate(files, aesthetic_world=W24, motion_tier="T3")
    jobs = [(r["id"], extract_files_from_row(r)) for r in rows]
    print(
        f"[pack_three_stage_v2] Running LIVE verify_candidate on {len(jobs)} apps "
        f"(world={VERIFICATION_WORLD}, tier=T3, 2 workers)...",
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
            print(
                f"  [{'PASS' if rec['passed'] else 'FAIL'}] {rec['id']} "
                f"apca_b={apca_str} dt={rec['delta_time']:.4f} rm={rec['reduced_motion_delta']:.4f} "
                f"cov={rec['min_canvas_host_coverage']:.2f} nb={rec['min_canvas_non_blank']:.3f} "
                f"raf={rec['leaked_rafs_after_unmount']} gl={rec['leaked_webgl_contexts']} "
                f"{rec['failure_reasons']}",
                flush=True,
            )
            if not rec["passed"]:
                if rec["hygiene_violations"]:
                    print("    HYGIENE:", rec["hygiene_violations"], flush=True)
                if rec["static_errors"]:
                    print("    STATIC:", rec["static_errors"], flush=True)
                if rec["webgl_errors"] or rec["console_errors"]:
                    print("    GL/CON:", rec["webgl_errors"], rec["console_errors"], flush=True)

    # Enforce strict contract thresholds across all 10 results
    strict_failures: list[str] = []
    for rec in v_res:
        rid = rec["id"]
        if not rec["passed"]:
            strict_failures.append(f"{rid}:verify_failed:{rec['failure_reasons']}")
        if rec["leaked_rafs_after_unmount"] != 0:
            strict_failures.append(f"{rid}:leaked_raf={rec['leaked_rafs_after_unmount']}")
        if rec["leaked_webgl_contexts"] != 0:
            strict_failures.append(f"{rid}:leaked_webgl={rec['leaked_webgl_contexts']}")
        if rec["hygiene_violations"]:
            strict_failures.append(f"{rid}:hygiene={rec['hygiene_violations']}")
        if not (rec["svelte_check_ok"] and rec["oxlint_ok"] and rec["vite_build_ok"]):
            strict_failures.append(f"{rid}:static_failed")
        if rec["min_canvas_host_coverage"] < 0.85:
            strict_failures.append(f"{rid}:low_cov={rec['min_canvas_host_coverage']:.3f}")
        if rec["min_canvas_non_blank"] < 0.05:
            strict_failures.append(f"{rid}:low_non_blank={rec['min_canvas_non_blank']:.4f}")
        if rec["delta_time"] < 0.015:
            strict_failures.append(f"{rid}:low_delta_time={rec['delta_time']:.4f}")
        if rec["reduced_motion_delta"] > 0.01:
            strict_failures.append(f"{rid}:high_rm_delta={rec['reduced_motion_delta']:.4f}")

    print(
        f"[pack_three_stage_v2] Live verification summary: "
        f"{len(v_res) - len(strict_failures)}/{len(v_res)} strict PASS in {time.perf_counter() - t0:.1f}s",
        flush=True,
    )
    if strict_failures:
        print("STRICT FAILURES:", strict_failures, flush=True)
        return 1

    write_jsonl(OUT_PATH, rows)
    print(f"[pack_three_stage_v2] CERTIFIED & WROTE {len(rows)} rows -> {OUT_PATH}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
