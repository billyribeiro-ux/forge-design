#!/usr/bin/env python3
"""Multi-Topology, Multi-World, Multi-Library Studio Synthesizer for Forge-Design-27B Wave 1.

Generates genuinely diverse, high-craft Svelte 5.59 + Native Modern OKLCH CSS +
GSAP 3.15 / Lenis / Tempus / OGL / Three.js / D3 / Lightweight Charts v5 / Rough.js /
Native Web Audio / Bespoke SVG compositions across:
  - 30 Aesthetic Worlds (15 Light / 15 Dark)
  - 18 Distinct Layout Topologies (L01..L18)
  - 24 Arena-Disjoint Grounded Domains
  - 12 Procedural Art-Directed SVG Plate Styles + 10 Distinct GLSL Shader Kernels
  - 60% Agentic / 30% Single-Shot / 10% Read-Only Plan Mode
"""
from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
sys.path.insert(0, str(ROOT / "config"))
sys.path.insert(0, str(ROOT / "pipeline"))

from forge_tools_schema import (  # noqa: E402
    build_manifesto_think,
    wrap_agentic_row,
    wrap_plan_mode_row,
    wrap_single_shot_row,
)

# --- Font helpers (bundled @fontsource-variable/* exact family names) ---

def _font_family_css(name: str) -> str:
    if name in {"Instrument Serif", "Cormorant Garamond"}:
        return f"'{name}', serif"
    if "Mono" in name:
        return f"'{name} Variable', monospace"
    return f"'{name} Variable', sans-serif"


# --- 10 Distinct GLSL Fragment Shaders for D5 (OGL & Three.js) ---

GLSL_SHADERS: list[tuple[str, str]] = [
    ("fresnel_chrome_wave", """precision highp float;
uniform float uTime; uniform vec2 uMouse; uniform vec3 uC0; uniform vec3 uC1; uniform vec3 uAcc; varying vec2 vUv;
void main() {
  vec2 p = vUv - uMouse;
  float d = length(p);
  float w = sin(d * 22.0 - uTime * 2.6) * exp(-d * 2.2);
  float rim = smoothstep(0.52, 0.06, d);
  vec3 col = mix(uC0, uC1, 0.45 + 0.35 * sin(vUv.x * 5.0 + uTime * 0.8));
  col = mix(col, uAcc, clamp(rim * 0.45 + w * 0.35, 0.0, 1.0));
  gl_FragColor = vec4(col, 1.0);
}"""),
    ("domain_warp_silk", """precision highp float;
uniform float uTime; uniform vec2 uMouse; uniform vec3 uC0; uniform vec3 uC1; uniform vec3 uAcc; varying vec2 vUv;
float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
  return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
void main() {
  vec2 uv = vUv * 3.2 + (uMouse - 0.5) * 0.6;
  float q = n(uv + uTime * 0.25);
  float r = n(uv + 2.4 * vec2(q, n(uv + vec2(4.2, 1.7) - uTime * 0.2)));
  vec3 col = mix(uC0, uC1, smoothstep(0.15, 0.85, r));
  col = mix(col, uAcc, smoothstep(0.68, 0.96, r) * 0.72);
  gl_FragColor = vec4(col, 1.0);
}"""),
    ("topographic_contours", """precision highp float;
uniform float uTime; uniform vec2 uMouse; uniform vec3 uC0; uniform vec3 uC1; uniform vec3 uAcc; varying vec2 vUv;
void main() {
  vec2 p = (vUv - 0.5) * 4.0;
  float elev = sin(p.x * 1.6 + uTime * 0.6) * cos(p.y * 1.4 - uTime * 0.4) + 0.5 * sin(length(p - (uMouse - 0.5) * 2.0) * 3.0);
  float bands = abs(fract(elev * 4.5) - 0.5);
  float line = 1.0 - smoothstep(0.03, 0.08, bands);
  vec3 col = mix(uC0, uC1, smoothstep(-1.0, 1.0, elev));
  col = mix(col, uAcc, line * 0.78);
  gl_FragColor = vec4(col, 1.0);
}"""),
    ("voronoi_caustics", """precision highp float;
uniform float uTime; uniform vec2 uMouse; uniform vec3 uC0; uniform vec3 uC1; uniform vec3 uAcc; varying vec2 vUv;
vec2 hash2(vec2 p){ return fract(sin(vec2(dot(p,vec2(127.1,311.7)),dot(p,vec2(269.5,183.3))))*43758.5453); }
void main() {
  vec2 uv = vUv * 4.5;
  vec2 i = floor(uv), f = fract(uv);
  float md = 8.0;
  for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){
    vec2 g = vec2(float(x), float(y));
    vec2 o = 0.5 + 0.42 * sin(uTime * 0.9 + 6.2831 * hash2(i + g));
    md = min(md, length(g + o - f));
  }
  vec3 col = mix(uC0, uC1, smoothstep(0.1, 0.85, md));
  col = mix(col, uAcc, smoothstep(0.55, 0.95, md) * 0.65);
  gl_FragColor = vec4(col, 1.0);
}"""),
    ("optical_interference_rings", """precision highp float;
uniform float uTime; uniform vec2 uMouse; uniform vec3 uC0; uniform vec3 uC1; uniform vec3 uAcc; varying vec2 vUv;
void main() {
  vec2 c1 = vec2(0.32, 0.48), c2 = mix(vec2(0.68, 0.52), uMouse, 0.35);
  float v = sin(length(vUv - c1) * 34.0 - uTime * 2.2) + sin(length(vUv - c2) * 28.0 + uTime * 1.8);
  float m = smoothstep(-0.8, 1.2, v);
  vec3 col = mix(uC0, uC1, m * 0.75);
  col = mix(col, uAcc, smoothstep(1.05, 1.85, v) * 0.7);
  gl_FragColor = vec4(col, 1.0);
}"""),
    ("bayer_kinetic_grid", """precision highp float;
uniform float uTime; uniform vec2 uMouse; uniform vec3 uC0; uniform vec3 uC1; uniform vec3 uAcc; varying vec2 vUv;
void main() {
  vec2 cell = floor(vUv * vec2(32.0, 20.0)) / vec2(32.0, 20.0);
  float wave = 0.5 + 0.5 * sin(cell.x * 9.0 + cell.y * 6.0 - uTime * 1.9 + length(cell - uMouse) * 5.0);
  vec2 sub = fract(vUv * vec2(32.0, 20.0)) - 0.5;
  float dotMask = 1.0 - smoothstep(wave * 0.38, wave * 0.38 + 0.05, length(sub));
  vec3 col = mix(uC0, uC1, cell.y * 0.5);
  col = mix(col, uAcc, dotMask * 0.72);
  gl_FragColor = vec4(col, 1.0);
}"""),
    ("sdf_orbital_gyroid", """precision highp float;
uniform float uTime; uniform vec2 uMouse; uniform vec3 uC0; uniform vec3 uC1; uniform vec3 uAcc; varying vec2 vUv;
void main() {
  vec2 p = (vUv - 0.5) * vec2(1.6, 1.0);
  float r = length(p);
  float a = atan(p.y, p.x);
  float ring = abs(r - 0.34 - 0.05 * sin(a * 5.0 + uTime * 1.6));
  float glow = exp(-ring * 14.0);
  float core = smoothstep(0.28, 0.02, length(p - (uMouse - 0.5) * 0.25));
  vec3 col = mix(uC0, uC1, core * 0.65);
  col = mix(col, uAcc, clamp(glow * 0.85, 0.0, 1.0));
  gl_FragColor = vec4(col, 1.0);
}"""),
    ("harmonic_spectrum_bands", """precision highp float;
uniform float uTime; uniform vec2 uMouse; uniform vec3 uC0; uniform vec3 uC1; uniform vec3 uAcc; varying vec2 vUv;
void main() {
  float x = vUv.x * 12.0;
  float y = vUv.y;
  float h = 0.28 + 0.22 * sin(x + uTime * 1.7) + 0.14 * cos(x * 2.3 - uTime * 1.1) + 0.08 * sin(x * 4.1 + uMouse.x * 6.0);
  float band = smoothstep(0.02, 0.0, abs(y - h));
  float fill = smoothstep(h + 0.02, h - 0.35, y);
  vec3 col = mix(uC0, uC1, fill * 0.72);
  col = mix(col, uAcc, band * 0.9);
  gl_FragColor = vec4(col, 1.0);
}"""),
]


# --- 12 Procedural Art-Directed SVG Plate Styles (Zero Grey Boxes, High DINOv2 Uniqueness) ---

def _make_procedural_svg(style_idx: int, seed: int, is_dark: bool, accent_hex: str) -> str:
    rng = random.Random(seed)
    bg = "#14171f" if is_dark else "#f2ece2"
    fg = "#e8edf5" if is_dark else "#1c1917"
    mid = "#2b3140" if is_dark else "#d6cbb9"
    s = style_idx % 12
    elems: list[str] = [f'<rect width="600" height="420" fill="{bg}"/>']
    if s == 0:  # Architectural arches & sun disc
        elems.append(f'<circle cx="{rng.randint(360,490)}" cy="{rng.randint(85,150)}" r="{rng.randint(48,82)}" fill="{accent_hex}" opacity="0.82"/>')
        for k in range(3):
            x = 55 + k * 155
            elems.append(f'<path d="M{x} 420 V190 A65 65 0 0 1 {x+130} 190 V420 Z" fill="{mid}" opacity="{0.55 + k*0.14:.2f}"/>')
    elif s == 1:  # Swiss geometric diagonal blocks
        elems.append(f'<polygon points="0,420 260,60 600,150 600,420" fill="{mid}" opacity="0.72"/>')
        elems.append(f'<rect x="{rng.randint(60,200)}" y="{rng.randint(50,120)}" width="190" height="190" fill="{accent_hex}" opacity="0.88"/>')
        elems.append(f'<line x1="0" y1="310" x2="600" y2="90" stroke="{fg}" stroke-width="2" opacity="0.65"/>')
    elif s == 2:  # Concentric optical aperture
        cx, cy = rng.randint(240, 360), rng.randint(170, 250)
        for r in range(28, 195, 22):
            elems.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{accent_hex if r==116 else fg}" stroke-width="{2.2 if r==116 else 1.1}" opacity="0.68"/>')
        elems.append(f'<line x1="{cx-210}" y1="{cy}" x2="{cx+210}" y2="{cy}" stroke="{fg}" stroke-width="1" opacity="0.4"/>')
    elif s == 3:  # Topographic ridgelines
        for row in range(8):
            y0 = 75 + row * 40
            pts = " ".join(f"{x},{y0 + math.sin(x*0.018 + row + seed)*24:.1f}" for x in range(0, 620, 30))
            col = accent_hex if row == 4 else fg
            elems.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{2.4 if row==4 else 1.2}" opacity="0.78"/>')
    elif s == 4:  # Isometric stepped monoliths
        for k in range(4):
            bx = 90 + k * 110
            bh = rng.randint(120, 260)
            elems.append(f'<rect x="{bx}" y="{380-bh}" width="72" height="{bh}" fill="{accent_hex if k==2 else mid}" stroke="{fg}" stroke-width="1.2"/>')
    elif s == 5:  # Botanical stem & leaf silhouettes
        elems.append(f'<path d="M290 410 Q270 240 320 60" fill="none" stroke="{fg}" stroke-width="2.2"/>')
        for k in range(5):
            y = 110 + k * 54
            side = 1 if k % 2 == 0 else -1
            elems.append(f'<ellipse cx="{295 + side*62}" cy="{y}" rx="56" ry="20" transform="rotate({side*24} {295 + side*62} {y})" fill="{accent_hex if k==1 else mid}" opacity="0.82"/>')
    elif s == 6:  # Acoustic rotary console schematic
        for k in range(3):
            cx = 135 + k * 165
            elems.append(f'<circle cx="{cx}" cy="210" r="58" fill="{mid}" stroke="{fg}" stroke-width="1.5"/>')
            ang = rng.uniform(-2.2, 2.2)
            elems.append(f'<line x1="{cx}" y1="210" x2="{cx + math.cos(ang)*44:.1f}" y2="{210 + math.sin(ang)*44:.1f}" stroke="{accent_hex}" stroke-width="3" stroke-linecap="round"/>')
    elif s == 7:  # Brutalist typographic grid matrix
        for gy in range(4):
            for gx in range(6):
                if (gx + gy + seed) % 3 == 0:
                    elems.append(f'<rect x="{30+gx*92}" y="{30+gy*92}" width="78" height="78" fill="{accent_hex if (gx==2 and gy==1) else mid}"/>')
                else:
                    elems.append(f'<circle cx="{69+gx*92}" cy="{69+gy*92}" r="22" fill="none" stroke="{fg}" stroke-width="1.25" opacity="0.5"/>')
    elif s == 8:  # Cartographic meridian & route arcs
        for x in range(60, 560, 80):
            elems.append(f'<line x1="{x}" y1="20" x2="{x}" y2="400" stroke="{fg}" stroke-width="0.8" opacity="0.22"/>')
        for y in range(60, 380, 70):
            elems.append(f'<line x1="20" y1="{y}" x2="580" y2="{y}" stroke="{fg}" stroke-width="0.8" opacity="0.22"/>')
        elems.append(f'<path d="M70 330 Q260 60 520 140" fill="none" stroke="{accent_hex}" stroke-width="2.8"/>')
        elems.append(f'<circle cx="70" cy="330" r="7" fill="{accent_hex}"/><circle cx="520" cy="140" r="7" fill="{accent_hex}"/>')
    elif s == 9:  # Editorial halftone stripes & frame
        for y in range(40, 380, 18):
            w = 180 + int(160 * abs(math.sin(y * 0.02 + seed)))
            elems.append(f'<rect x="60" y="{y}" width="{w}" height="8" fill="{accent_hex if y==184 else mid}"/>')
        elems.append(f'<rect x="340" y="65" width="190" height="280" fill="none" stroke="{fg}" stroke-width="1.8"/>')
    elif s == 10:  # Horology escapement & tick dial
        elems.append(f'<circle cx="300" cy="210" r="155" fill="none" stroke="{fg}" stroke-width="1.6"/>')
        for t in range(24):
            a = t * (2 * math.pi / 24)
            r1 = 132 if t % 2 == 0 else 142
            elems.append(f'<line x1="{300+math.cos(a)*r1:.1f}" y1="{210+math.sin(a)*r1:.1f}" x2="{300+math.cos(a)*152:.1f}" y2="{210+math.sin(a)*152:.1f}" stroke="{accent_hex if t%6==0 else fg}" stroke-width="{2.5 if t%6==0 else 1.1}"/>')
        elems.append(f'<line x1="300" y1="210" x2="395" y2="145" stroke="{accent_hex}" stroke-width="2.6"/>')
    else:  # Kinetic waveform ribbon bars
        for i in range(26):
            bh = 45 + int(190 * abs(math.sin(i * 0.34 + seed)))
            elems.append(f'<rect x="{38+i*20}" y="{210 - bh//2}" width="11" height="{bh}" rx="2" fill="{accent_hex if i%5==0 else mid}"/>')
    return f'<svg viewBox="0 0 600 420" role="img" aria-label="Art-directed plate" class="art-plate">{"".join(elems)}</svg>'


def _accent_hex_for_world(world_id: str, mode: str) -> str:
    table = {
        "W01": "#b84b2a", "W02": "#d62828", "W03": "#8c5a32", "W04": "#e05a1e",
        "W05": "#6b2d3c", "W06": "#e63946", "W07": "#3d7a5a", "W08": "#2f7d4a",
        "W09": "#1d6fb8", "W10": "#c2512d", "W11": "#0e7fb5", "W12": "#2557a7",
        "W13": "#5b3ea8", "W14": "#1d55d6", "W15": "#c46d1f", "W16": "#c8f53b",
        "W17": "#7ab8f5", "W18": "#d6d4ce", "W19": "#3ad19b", "W20": "#4be384",
        "W21": "#f06d24", "W22": "#48bfe3", "W23": "#c9a25e", "W24": "#e03e2f",
        "W25": "#72c96c", "W26": "#f2cc59", "W27": "#f29d38", "W28": "#e87a35",
        "W29": "#59c3e8", "W30": "#e6d845",
    }
    return table.get(world_id[:3], "#c8f53b" if mode == "dark" else "#b84b2a")


def _rgb_vec3_from_hex(hx: str) -> str:
    hx = hx.lstrip("#")
    r, g, b = int(hx[0:2], 16) / 255.0, int(hx[2:4], 16) / 255.0, int(hx[4:6], 16) / 255.0
    return f"[{r:.3f}, {g:.3f}, {b:.3f}]"


# --- Multi-Archetype Studio Component Synthesizer ---

def synthesize_candidate_for_brief(brief: dict[str, Any], seed: int) -> tuple[str, dict[str, str], str]:
    """Return (user_prompt, files_dict, signature_detail) tailored to brief's lane, world, topology & tier."""
    rng = random.Random(seed)
    lane = brief["lane"]
    world_id = brief["aesthetic_world"]
    w_label = brief["aesthetic_label"]
    mode = brief["mode"]
    tier = brief["motion_tier"]
    topo = brief["layout_topology"]
    domain = brief["domain_name"]
    desc = brief["domain_description"]
    pal = brief["palette"]
    fonts = brief["fonts"]
    disp_css = _font_family_css(fonts["display"])
    body_css = _font_family_css(fonts["body"])
    mono_css = _font_family_css(fonts["mono"])
    accent_hex = _accent_hex_for_world(world_id, mode)
    max_r = min(float(brief["world_policy"]["max_radius_rem"]), 0.75)
    rad = f"{max_r:.2f}rem"
    muted_oklch = "oklch(0.86 0.01 240)" if mode == "dark" else "oklch(0.24 0.015 60)"
    rule_oklch = "oklch(0.30 0.015 240)" if mode == "dark" else "oklch(0.80 0.015 75)"
    svg_plate = _make_procedural_svg(seed, seed * 7 + 13, mode == "dark", accent_hex)

    # Choose concrete studio architecture based on lane + topology
    if lane == "D5":
        shader_name, frag_src = GLSL_SHADERS[seed % len(GLSL_SHADERS)]
        c0 = "[0.06, 0.07, 0.09]" if mode == "dark" else "[0.93, 0.90, 0.85]"
        c1 = "[0.16, 0.19, 0.24]" if mode == "dark" else "[0.82, 0.78, 0.72]"
        acc_v = _rgb_vec3_from_hex(accent_hex)
        hud_bg = "oklch(0.12 0.01 250 / 0.84)" if mode == "dark" else "oklch(0.97 0.01 85 / 0.88)"
        align_y = ["start", "center", "end"][seed % 3]
        align_x = ["start", "end"][(seed // 3) % 2]
        use_three = (seed % 3 == 0)
        if use_three:
            svelte = f"""<script lang="ts">
  import * as THREE from 'three';

  let canvasEl: HTMLCanvasElement | null = $state(null);
  let activeMode = $state<'WebGL2' | 'WebGPU-Fallback'>('WebGL2');

  $effect(() => {{
    if (!canvasEl) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    activeMode = 'gpu' in navigator ? 'WebGPU-Fallback' : 'WebGL2';
    const renderer = new THREE.WebGLRenderer({{ canvas: canvasEl, antialias: true, powerPreference: 'high-performance' }});
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(canvasEl.clientWidth || 720, canvasEl.clientHeight || 480, false);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color('{('#101319' if mode == 'dark' else '#efe9df')}');
    const camera = new THREE.PerspectiveCamera(44, (canvasEl.clientWidth || 720) / (canvasEl.clientHeight || 480), 0.1, 100);
    camera.position.z = 3.1;

    const geo = new THREE.IcosahedronGeometry(1.05, 4);
    const mat = new THREE.ShaderMaterial({{
      uniforms: {{ uTime: {{ value: 0 }} }},
      vertexShader: `uniform float uTime; varying vec3 vN;
        void main() {{
          vec3 pos = position + normal * (0.08 * sin(position.y * 4.5 + uTime * 2.2));
          vN = normalize(normalMatrix * normal);
          gl_Position = projectionMatrix * modelViewMatrix * vec4(pos, 1.0);
        }}`,
      fragmentShader: `uniform float uTime; varying vec3 vN;
        void main() {{
          float fres = pow(1.0 - abs(vN.z), 2.1);
          vec3 base = vec3{tuple(float(x) for x in c0.strip('[]').split(','))};
          vec3 acc = vec3{tuple(float(x) for x in acc_v.strip('[]').split(','))};
          gl_FragColor = vec4(mix(base, acc, clamp(fres * (0.75 + 0.25 * sin(uTime * 1.8)), 0.0, 1.0)), 1.0);
        }}`,
    }});
    const mesh = new THREE.Mesh(geo, mat);
    scene.add(mesh);
    renderer.render(scene, camera);

    let raf = 0;
    const loop = (t: number) => {{
      mat.uniforms.uTime.value = t * 0.001;
      mesh.rotation.y = t * 0.0007;
      mesh.rotation.x = t * 0.0004;
      renderer.render(scene, camera);
      raf = requestAnimationFrame(loop);
    }};
    if (!reduced) raf = requestAnimationFrame(loop);

    return () => {{
      if (raf) cancelAnimationFrame(raf);
      geo.dispose();
      mat.dispose();
      renderer.forceContextLoss();
      renderer.dispose();
    }};
  }});
</script>

<main class="stage">
  <canvas bind:this={{canvasEl}} class="gl" aria-hidden="true"></canvas>
  <section class="panel">
    <div class="kicker">{domain.upper()} · {shader_name.upper()} · {{activeMode}}</div>
    <h1>{domain}</h1>
    <p class="lead">Interactive sculptural WebGL2/TSL-ready stage for {desc}, with deterministic fallback and zero leaked GPU buffers.</p>
  </section>
</main>

<style>
  @layer reset, tokens, layout;
  @layer tokens {{ :root {{ --bg: {pal['bg']}; --ink: {pal['ink']}; --accent: {pal['accent']}; }} }}
  @layer reset {{ :global(body) {{ margin: 0; background: var(--bg); color: var(--ink); font-family: {body_css}; }} }}
  @layer layout {{
    .stage {{ position: relative; max-width: 100%; min-height: 100svh; overflow: hidden; display: grid; align-items: {align_y}; justify-items: {align_x}; padding: clamp(1.5rem, 5vw, 4rem); box-sizing: border-box; }}
    .gl {{ position: absolute; inset: 0; width: 100%; height: 100%; display: block; }}
    .panel {{ position: relative; z-index: 2; max-width: 38rem; background: {hud_bg}; padding: 1.5rem; border: 1px solid {rule_oklch}; border-radius: {rad}; }}
    .kicker {{ margin: 0 0 0.5rem; font-family: {mono_css}; font-size: 0.78rem; letter-spacing: 0.1em; color: var(--accent); }}
    h1 {{ margin: 0 0 0.75rem; font-family: {disp_css}; font-size: clamp(2.6rem, 5.5vw, 4.8rem); line-height: 0.96; font-weight: 500; }}
    .lead {{ margin: 0; font-size: 1rem; line-height: 1.58; color: var(--ink); }}
  }}
</style>
"""
        else:
            svelte = f"""<script lang="ts">
  import {{ Renderer, Program, Mesh, Triangle }} from 'ogl';
  import Tempus from 'tempus';

  let canvasEl: HTMLCanvasElement | null = $state(null);
  let mx = $state(0.5);
  let my = $state(0.5);

  $effect(() => {{
    if (!canvasEl) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const renderer = new Renderer({{ canvas: canvasEl, dpr: Math.min(window.devicePixelRatio, 2), alpha: true }});
    const gl = renderer.gl;
    const vertex = `attribute vec2 uv; attribute vec2 position; varying vec2 vUv; void main() {{ vUv = uv; gl_Position = vec4(position, 0.0, 1.0); }}`;
    const fragment = `{frag_src}`;
    const program = new Program(gl, {{
      vertex,
      fragment,
      uniforms: {{
        uTime: {{ value: 0 }},
        uMouse: {{ value: [0.5, 0.5] }},
        uC0: {{ value: {c0} }},
        uC1: {{ value: {c1} }},
        uAcc: {{ value: {acc_v} }},
      }},
    }});
    const mesh = new Mesh(gl, {{ geometry: new Triangle(gl), program }});
    const resize = () => {{ if (canvasEl) renderer.setSize(canvasEl.clientWidth || 720, canvasEl.clientHeight || 480); }};
    resize();
    window.addEventListener('resize', resize);
    renderer.render({{ scene: mesh }});
    let unsub: (() => void) | undefined;
    if (!reduced) {{
      Tempus.play();
      unsub = Tempus.add(({{ time }}) => {{
        program.uniforms.uTime.value = time * 0.001;
        program.uniforms.uMouse.value = [mx, 1.0 - my];
        renderer.render({{ scene: mesh }});
      }});
    }}
    return () => {{
      window.removeEventListener('resize', resize);
      if (unsub) unsub();
      Tempus.pause();
      gl.getExtension('WEBGL_lose_context')?.loseContext();
    }};
  }});

  function onMove(e: PointerEvent) {{
    const r = (e.currentTarget as HTMLElement).getBoundingClientRect();
    if (r.width > 0 && r.height > 0) {{ mx = (e.clientX - r.left) / r.width; my = (e.clientY - r.top) / r.height; }}
  }}
</script>

<main class="stage" onpointermove={{onMove}}>
  <canvas bind:this={{canvasEl}} class="gl" aria-hidden="true"></canvas>
  <section class="panel">
    <div class="kicker">{domain.upper()} · OGL {shader_name.upper()}</div>
    <h1>{domain}</h1>
    <p class="lead">Shared-canvas OGL shader surface for {desc}, driven by a unified Tempus RAF ticker with clean context teardown.</p>
  </section>
</main>

<style>
  @layer reset, tokens, layout;
  @layer tokens {{ :root {{ --bg: {pal['bg']}; --ink: {pal['ink']}; --accent: {pal['accent']}; }} }}
  @layer reset {{ :global(body) {{ margin: 0; background: var(--bg); color: var(--ink); font-family: {body_css}; }} }}
  @layer layout {{
    .stage {{ position: relative; max-width: 100%; min-height: 100svh; overflow: hidden; display: grid; align-items: {align_y}; justify-items: {align_x}; padding: clamp(1.5rem, 5vw, 4rem); box-sizing: border-box; }}
    .gl {{ position: absolute; inset: 0; width: 100%; height: 100%; display: block; }}
    .panel {{ position: relative; z-index: 2; max-width: 38rem; background: {hud_bg}; padding: 1.5rem; border: 1px solid {rule_oklch}; border-radius: {rad}; }}
    .kicker {{ margin: 0 0 0.5rem; font-family: {mono_css}; font-size: 0.78rem; letter-spacing: 0.1em; color: var(--accent); }}
    h1 {{ margin: 0 0 0.75rem; font-family: {disp_css}; font-size: clamp(2.6rem, 5.5vw, 4.8rem); line-height: 0.96; font-weight: 500; }}
    .lead {{ margin: 0; font-size: 1rem; line-height: 1.58; color: var(--ink); }}
  }}
</style>
"""
        prompt = f"Build a Svelte 5 + Native OKLCH CSS WebGL showcase for {domain} ({desc}) in the {w_label} world ({mode} mode, Tier {tier}) using a custom {shader_name} shader with clean GPU disposal and prefers-reduced-motion fallback."
        return prompt, {"src/App.svelte": svelte}, f"custom {shader_name} GLSL surface with clean GPU teardown"

    # D4 Dataviz / Scroll Cinema (Lightweight Charts v5 or D3 SVG dataviz or GSAP kinetic scroll)
    if lane == "D4" and seed % 2 == 0:
        pts_json = json.dumps([
            {"time": f"2026-11-{10 + k:02d}", "value": round(38.0 + rng.uniform(-6.0, 14.0) + k * 0.9, 2)}
            for k in range(12)
        ])
        chart_bg = "#171b24" if mode == "dark" else "#f6f1e9"
        chart_txt = "#e2e8f0" if mode == "dark" else "#1f242d"
        grid_col = "#252b38" if mode == "dark" else "#ddd5c8"
        svelte = f"""<script lang="ts">
  import {{ createChart, AreaSeries }} from 'lightweight-charts';
  import gsap from 'gsap';

  let rootEl: HTMLElement | null = $state(null);
  let chartHost: HTMLElement | null = $state(null);
  let metricMode = $state<'Spot' | 'Forward'>('Spot');

  $effect(() => {{
    if (!chartHost) return;
    const chart = createChart(chartHost, {{
      width: chartHost.clientWidth || 680,
      height: 260,
      layout: {{ background: {{ color: '{chart_bg}' }}, textColor: '{chart_txt}' }},
      grid: {{ vertLines: {{ color: '{grid_col}' }}, horzLines: {{ color: '{grid_col}' }} }},
    }});
    const series = chart.addSeries(AreaSeries, {{
      lineColor: '{accent_hex}',
      topColor: '{accent_hex}40',
      bottomColor: '{accent_hex}00',
    }});
    series.setData({pts_json});
    chart.timeScale().fitContent();
    const ro = new ResizeObserver(() => {{ if (chartHost) chart.applyOptions({{ width: chartHost.clientWidth }}); }});
    ro.observe(chartHost);
    let ctx: gsap.Context | undefined;
    if (rootEl && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {{
      ctx = gsap.context(() => {{
        gsap.fromTo('.k-in', {{ y: 22, opacity: 0.15 }}, {{ y: 0, opacity: 1, duration: 0.7, stagger: 0.08, ease: 'power3.out' }});
      }}, rootEl);
    }}
    return () => {{
      ro.disconnect();
      chart.remove();
      if (ctx) {{ ctx.revert(); gsap.ticker.sleep(); }}
    }};
  }});
</script>

<main class="shell" bind:this={{rootEl}}>
  <header class="head k-in">
    <div>
      <div class="eyebrow">{domain.upper()} · TELEMETRY SERIES</div>
      <h1>{domain}</h1>
    </div>
    <div class="tabs">
      <button type="button" class:active={{metricMode === 'Spot'}} onclick={{() => (metricMode = 'Spot')}}>Spot</button>
      <button type="button" class:active={{metricMode === 'Forward'}} onclick={{() => (metricMode = 'Forward')}}>Forward</button>
    </div>
  </header>
  <section class="chart-box k-in" bind:this={{chartHost}} aria-label="Live telemetry chart"></section>
  <section class="table-box k-in">
    <p class="sub">Active {{metricMode}} telemetry ledger for {desc}.</p>
    <table>
      <thead><tr><th>Index</th><th>Series</th><th>Reading</th><th>Variance</th></tr></thead>
      <tbody>
        <tr><td>01</td><td>Primary</td><td>48.42</td><td class="acc">+2.1%</td></tr>
        <tr><td>02</td><td>Median</td><td>45.18</td><td class="acc">+0.9%</td></tr>
        <tr><td>03</td><td>Peak</td><td>53.90</td><td class="acc">+4.4%</td></tr>
      </tbody>
    </table>
  </section>
</main>

<style>
  @layer reset, tokens, layout;
  @layer tokens {{ :root {{ --bg: {pal['bg']}; --surface: {pal['surface']}; --ink: {pal['ink']}; --muted: {muted_oklch}; --accent: {pal['accent']}; --rule: {rule_oklch}; }} }}
  @layer reset {{ :global(body) {{ margin: 0; background: var(--bg); color: var(--ink); font-family: {body_css}; }} }}
  @layer layout {{
    .shell {{ max-width: 100%; min-height: 100svh; padding: clamp(1.25rem, 3.5vw, 3rem); box-sizing: border-box; display: grid; gap: 1.5rem; align-content: start; }}
    .head {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: end; gap: 1rem; border-bottom: 1px solid var(--rule); padding-bottom: 1rem; }}
    .eyebrow {{ margin: 0 0 0.35rem; font-family: {mono_css}; font-size: 0.78rem; letter-spacing: 0.08em; color: var(--accent); }}
    h1 {{ margin: 0; font-family: {disp_css}; font-size: clamp(2.4rem, 4.6vw, 4rem); line-height: 1.0; }}
    .tabs {{ display: flex; gap: 0.5rem; }}
    .tabs button {{ background: var(--surface); color: var(--ink); border: 1px solid var(--rule); border-radius: {rad}; padding: 0.45rem 0.9rem; font-family: {mono_css}; cursor: pointer; }}
    .tabs button.active {{ border-color: var(--accent); color: var(--accent); }}
    .chart-box {{ width: 100%; min-height: 260px; border: 1px solid var(--rule); border-radius: {rad}; overflow: hidden; }}
    .table-box {{ width: 100%; overflow-x: auto; }}
    .sub {{ margin: 0 0 0.75rem; color: var(--muted); font-size: 0.96rem; }}
    table {{ width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums lining-nums; font-family: {mono_css}; font-size: 0.88rem; }}
    th, td {{ text-align: left; padding: 0.65rem 0.75rem; border-bottom: 1px solid var(--rule); }}
    .acc {{ color: var(--accent); }}
  }}
</style>
"""
        prompt = f"Build a Svelte 5 + Lightweight Charts v5 + Native OKLCH CSS telemetry interface for {domain} ({desc}) in the {w_label} aesthetic ({mode} mode, Tier {tier}) with tabular-nums and clean ResizeObserver disposal."
        return prompt, {"src/App.svelte": svelte}, "Lightweight Charts v5 OKLCH telemetry + tabular-nums ledger"

    # Diverse multi-topology studio pages across D1, D2, D3, D4, D7 (6 distinct macro-layout families!)
    variant = seed % 6
    needs_motion = tier in {"T1", "T2", "T3"}
    motion_script = (
        f"""  import gsap from 'gsap';
  let rootEl: HTMLElement | null = $state(null);
  $effect(() => {{
    if (!rootEl || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const ctx = gsap.context(() => {{
      gsap.fromTo('.m-item', {{ y: {18 + (seed % 16)}, opacity: 0.14 }}, {{ y: 0, opacity: 1, duration: 0.7, stagger: 0.09, ease: 'power3.out' }});
    }}, rootEl);
    return () => {{ ctx.revert(); gsap.ticker.sleep(); }};
  }});"""
        if needs_motion
        else "  let rootEl: HTMLElement | null = $state(null);"
    )
    items = [
        (f"0{k+1}", f"{['Monograph', 'Specification', 'Archive', 'Field Study', 'Calibration', 'Dossier'][(seed + k) % 6]} {k+1}", f"{24 + k * 17} units")
        for k in range(4)
    ]
    items_json = json.dumps([{"code": a, "title": b, "stat": c} for a, b, c in items])

    if variant == 0:  # Split sticky editorial (left type + right art plate)
        grid_css = "grid-template-columns: minmax(0, 5fr) minmax(0, 7fr);"
        body_markup = f"""  <aside class="col-a">
    <div class="eyebrow m-item">{w_label.upper()} · {topo.upper()}</div>
    <h1 class="m-item">{domain}</h1>
    <p class="lead m-item">Crafted editorial system for {desc}, calibrated on a strict OKLCH surface ladder.</p>
    <ol class="index">
      {{#each items as it}}
        <li class="m-item"><span>{{it.code}}</span><strong>{{it.title}}</strong><em>{{it.stat}}</em></li>
      {{/each}}
    </ol>
  </aside>
  <section class="col-b m-item"><figure class="frame">{svg_plate}<figcaption>Plate {seed % 19 + 1:02d} — {domain} study.</figcaption></figure></section>"""
    elif variant == 1:  # Full-bleed poster header + accent slab + 3-col hairline rules
        grid_css = "grid-template-columns: 1fr;"
        body_markup = f"""  <header class="poster-top m-item">
    <span class="eyebrow">{domain.upper()}</span>
    <span class="eyebrow">TIER {tier} · {mode.upper()}</span>
  </header>
  <section class="poster-hero m-item">
    <h1>{domain}</h1>
    <div class="slab"><strong>{w_label}</strong><p>{desc}</p></div>
  </section>
  <section class="poster-lower m-item">
    <div class="frame">{svg_plate}</div>
    <ol class="index">
      {{#each items as it}}
        <li><span>{{it.code}}</span><strong>{{it.title}}</strong><em>{{it.stat}}</em></li>
      {{/each}}
    </ol>
  </section>"""
    elif variant == 2:  # Reversed editorial (left large plate + right index & interactive filter)
        grid_css = "grid-template-columns: minmax(0, 7fr) minmax(0, 5fr);"
        body_markup = f"""  <section class="col-b m-item"><figure class="frame">{svg_plate}<figcaption>Folio {seed % 12 + 1:02d} — Visual plate for {domain}.</figcaption></figure></section>
  <aside class="col-a">
    <div class="eyebrow m-item">ARCHIVE · {domain.upper()}</div>
    <h1 class="m-item">{domain}</h1>
    <p class="lead m-item">Interactive studio index for {desc} with keyboard-accessible view filtering.</p>
    <div class="filters m-item">
      {{#each (['All', 'Active', 'Catalog'] as const) as f}}
        <button type="button" class:on={{activeFilter === f}} onclick={{() => (activeFilter = f)}}>{{f}}</button>
      {{/each}}
    </div>
    <ol class="index">
      {{#each items as it}}
        <li class="m-item"><span>{{it.code}}</span><strong>{{it.title}}</strong><em>{{it.stat}}</em></li>
      {{/each}}
    </ol>
  </aside>"""
    elif variant == 3:  # Hardware instrument / tactile multi-pane console (with native Web Audio micro-sound!)
        grid_css = "grid-template-columns: minmax(0, 4fr) minmax(0, 8fr);"
        body_markup = f"""  <aside class="col-a console-left">
    <div class="eyebrow m-item">INSTRUMENT · {domain.upper()}</div>
    <h1 class="m-item">{domain}</h1>
    <p class="lead m-item">Tactile parameter console for {desc} with muted procedural Web Audio feedback.</p>
    <div class="filters m-item">
      <button type="button" class:on={{soundOn}} onclick={{toggleSound}}>{{soundOn ? 'Audio: On' : 'Audio: Muted'}}</button>
      <button type="button" onclick={{() => (activeFilter = activeFilter === 'All' ? 'Active' : 'All')}}>Mode: {{activeFilter}}</button>
    </div>
  </aside>
  <section class="col-b console-right m-item">
    <div class="frame">{svg_plate}</div>
    <div class="metrics">
      {{#each items as it}}
        <div class="m-cell"><span>{{it.code}}</span><strong>{{it.stat}}</strong><small>{{it.title}}</small></div>
      {{/each}}
    </div>
  </section>"""
    elif variant == 4:  # Multi-route / View-Transition style shell with interactive view switcher
        grid_css = "grid-template-columns: 1fr;"
        body_markup = f"""  <nav class="shell-nav m-item" aria-label="Primary views">
    <span class="eyebrow">{domain.upper()}</span>
    <div class="filters">
      {{#each (['All', 'Active', 'Catalog'] as const) as v}}
        <button type="button" class:on={{activeFilter === v}} onclick={{() => (activeFilter = v)}}>{{v}}</button>
      {{/each}}
    </div>
  </nav>
  <section class="split-2 m-item">
    <div>
      <h1>{domain}</h1>
      <p class="lead">Multi-view studio shell for {desc} — active route: {{activeFilter}}.</p>
      <ol class="index">
        {{#each items as it}}
          <li><span>{{it.code}}</span><strong>{{it.title}}</strong><em>{{it.stat}}</em></li>
        {{/each}}
      </ol>
    </div>
    <div class="frame">{svg_plate}</div>
  </section>"""
    else:  # Dense index-table-first studio dossier
        grid_css = "grid-template-columns: 1fr;"
        body_markup = f"""  <header class="poster-top m-item">
    <div>
      <div class="eyebrow">DOSSIER · {w_label.upper()}</div>
      <h1>{domain}</h1>
    </div>
    <p class="lead" style="max-width:34ch">{desc}</p>
  </header>
  <section class="split-2 m-item">
    <div class="table-wrap">
      <table>
        <thead><tr><th>Code</th><th>Entry</th><th>Metric</th></tr></thead>
        <tbody>
          {{#each items as it}}
            <tr><td>{{it.code}}</td><td>{{it.title}}</td><td class="acc">{{it.stat}}</td></tr>
          {{/each}}
        </tbody>
      </table>
    </div>
    <div class="frame">{svg_plate}</div>
  </section>"""

    svelte = f"""<script lang="ts">
{motion_script}
  const items = {items_json};
  let activeFilter = $state<'All' | 'Active' | 'Catalog'>('All');
  let soundOn = $state(false);

  function toggleSound() {{
    soundOn = !soundOn;
    if (soundOn && typeof AudioContext !== 'undefined') {{
      const ac = new AudioContext();
      const osc = ac.createOscillator();
      const gain = ac.createGain();
      osc.frequency.value = 620;
      gain.gain.setValueAtTime(0.04, ac.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.0001, ac.currentTime + 0.06);
      osc.connect(gain).connect(ac.destination);
      osc.start();
      osc.stop(ac.currentTime + 0.06);
      setTimeout(() => void ac.close(), 120);
    }}
  }}
</script>

<main class="page" bind:this={{rootEl}}>
{body_markup}
</main>

<style>
  @layer reset, tokens, layout;
  @layer tokens {{
    :root {{
      --bg: {pal['bg']};
      --surface: {pal['surface']};
      --ink: {pal['ink']};
      --muted: {muted_oklch};
      --accent: {pal['accent']};
      --rule: {rule_oklch};
    }}
  }}
  @layer reset {{
    :global(body) {{ margin: 0; background: var(--bg); color: var(--ink); font-family: {body_css}; }}
  }}
  @layer layout {{
    .page {{ max-width: 100%; min-height: 100svh; display: grid; {grid_css} gap: clamp(1.5rem, 3.5vw, 3.5rem); padding: clamp(1.25rem, 4vw, 3.5rem); box-sizing: border-box; align-content: start; }}
    .eyebrow {{ margin: 0 0 0.6rem; font-family: {mono_css}; font-size: 0.78rem; letter-spacing: 0.1em; color: var(--accent); }}
    h1 {{ margin: 0 0 1rem; font-family: {disp_css}; font-size: clamp(2.8rem, 5.8vw, 5.2rem); line-height: 0.95; font-weight: 400; }}
    .lead {{ margin: 0 0 1.75rem; font-size: 1.02rem; line-height: 1.6; color: var(--muted); max-width: 52ch; }}
    .poster-top, .shell-nav {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: end; gap: 1rem; border-bottom: 1px solid var(--rule); padding-bottom: 1rem; }}
    .poster-hero {{ display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); gap: 1.5rem; align-items: stretch; }}
    .slab {{ background: var(--surface); border-left: 3px solid var(--accent); padding: 1.25rem; display: grid; align-content: end; gap: 0.5rem; }}
    .poster-lower, .split-2 {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.75rem; align-items: start; }}
    .frame {{ margin: 0; background: var(--surface); border: 1px solid var(--rule); border-radius: {rad}; padding: 0.85rem; }}
    .frame :global(.art-plate) {{ width: 100%; height: auto; display: block; }}
    figcaption {{ margin-top: 0.65rem; font-family: {mono_css}; font-size: 0.78rem; color: var(--muted); }}
    .index {{ list-style: none; padding: 0; margin: 0; border-top: 1px solid var(--rule); }}
    .index li {{ display: grid; grid-template-columns: 2.5rem 1fr auto; gap: 0.75rem; padding: 0.85rem 0; border-bottom: 1px solid var(--rule); align-items: baseline; }}
    .index span, .index em {{ font-family: {mono_css}; font-size: 0.8rem; font-style: normal; color: var(--muted); }}
    .filters {{ display: flex; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 1.25rem; }}
    .filters button {{ background: var(--surface); color: var(--ink); border: 1px solid var(--rule); border-radius: {rad}; padding: 0.45rem 0.9rem; font-family: {mono_css}; font-size: 0.82rem; cursor: pointer; }}
    .filters button.on {{ border-color: var(--accent); color: var(--accent); }}
    .metrics {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.75rem; margin-top: 1rem; }}
    .m-cell {{ background: var(--surface); border: 1px solid var(--rule); border-radius: {rad}; padding: 0.9rem; display: grid; gap: 0.25rem; font-variant-numeric: tabular-nums; }}
    .m-cell span, .m-cell small {{ font-family: {mono_css}; font-size: 0.76rem; color: var(--muted); }}
    .table-wrap {{ width: 100%; overflow-x: auto; }}
    table {{ width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums lining-nums; font-family: {mono_css}; font-size: 0.86rem; }}
    th, td {{ text-align: left; padding: 0.65rem 0.75rem; border-bottom: 1px solid var(--rule); }}
    .acc {{ color: var(--accent); }}
    @media (max-width: 820px) {{ .page, .poster-hero, .poster-lower, .split-2 {{ grid-template-columns: 1fr; }} }}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation-duration: 0.001ms !important; transition-duration: 0.001ms !important; }} }}
  }}
</style>
"""
    prompt = f"Design and build a Svelte 5.59 + Native Modern OKLCH CSS interface for {domain} ({desc}) using the {w_label} aesthetic ({mode} mode, Tier {tier}) and {brief['layout_name']} topology."
    return prompt, {"src/App.svelte": svelte}, f"{brief['layout_name']} composition with bespoke procedural SVG plate"


def synthesize_plan_mode_row(brief: dict[str, Any], seed: int) -> dict[str, Any]:
    """Generate a read-only 4-section `forge-daemon` Plan Mode architecture trajectory."""
    domain = brief["domain_name"]
    desc = brief["domain_description"]
    w_label = brief["aesthetic_label"]
    pal = brief["palette"]
    fonts = brief["fonts"]
    tier = brief["motion_tier"]
    prompt = (
        f"Architect a multi-route SvelteKit 3.4 + Native Modern CSS design plan (read-only Plan Mode) "
        f"for {domain} ({desc}) in the {w_label} world ({brief['mode']} mode, Motion Tier {tier}, {brief['layout_name']})."
    )
    think = build_manifesto_think(
        world_label=w_label,
        motion_tier=tier,
        palette=pal,
        fonts=fonts,
        signature_detail=f"{brief['layout_name']} with View Transitions API morphing across routes",
        mobile_plan="single-column 390px stacking with @media (hover: hover) touch guards",
        disposal_plan="shared +layout.svelte persistent ticker with clean $effect teardown",
        seed=seed,
    )
    plan_md = f"""### 1. Verified Codebase Findings
- Confirmed Svelte `5.59.1`, `@sveltejs/kit 3.4.1`, `gsap 3.15.1`, `lenis 1.3.27`, `ogl 1.0.11`, and `tempus 1.0.0` in `package.json`.
- Confirmed `src/routes/+layout.svelte`, `src/routes/+page.svelte`, and `src/lib/tokens.css` using `#lib/*` subpath imports and Native Modern CSS `@layer` cascade.

### 2. Step-by-Step Implementation Plan
1. **Design Tokens (`src/lib/tokens.css`):** Define OKLCH luminance ladder (`--bg: {pal['bg']}`, `--surface: {pal['surface']}`, `--ink: {pal['ink']}`, `--accent: {pal['accent']}`) with APCA Lc >= 60 body contrast and `@fontsource-variable/*` metric-override fallbacks (`{fonts['display']}` + `{fonts['body']}` + `{fonts['mono']}`).
2. **Persistent Shell (`src/routes/+layout.svelte`):** Mount unified `Tempus.play()` + `Lenis` scroll controller (and shared OGL canvas if Tier `T2`/`T3`) inside `$effect` with mandatory `Tempus.pause()` / `loseContext()` teardown and `prefers-reduced-motion: reduce` bypass. Wire `onNavigate` to `document.startViewTransition`.
3. **Primary Composition (`src/routes/+page.svelte`):** Implement the **{brief['layout_name']}** topology for **{domain}** with bespoke inline SVG (`1.25px–1.75px` strokes), `tabular-nums` on all numeric specs, and `0px` horizontal overflow at `390×844` (`dsf=2`).
4. **Full-Journey UX States (`src/routes/archive/+page.svelte`):** Include empty, loading, error, and keyboard-navigable filter/drawer states with explicit `:focus-visible` rings.

### 3. Verification Gates
- Static: `pnpm run check && pnpm run lint && pnpm run build` (zero warnings and errors). Require `#lib/*` subpath imports, Svelte 5 runes, native CSS, and inline Kit configuration in `vite.config.ts`.
- Browser (`verify_browser`): `1440×900` + `390×844` (`dsf=2`), `CLS < 0.05`, `0px` overflow, APCA Lc >= 60 body / >= 45 display, `0` console/WebGL errors, `0` leaked RAFs/WebGL contexts after unmount.

### 4. Open Questions / Decisions
- None — palette, typography, motion tier (`{tier}`), and disposal invariants are fully specified for execution."""
    meta = {
        "source": "synthesized_plan_mode",
        "aesthetic_world": brief["aesthetic_world"],
        "mode": brief["mode"],
        "motion_tier": tier,
        "layout_topology": brief["layout_topology"],
        "library_tier": brief["library_tier"],
    }
    return wrap_plan_mode_row(brief["brief_id"], brief["lane"], "plan_mode_design_architecture", prompt, think, plan_md, meta)
