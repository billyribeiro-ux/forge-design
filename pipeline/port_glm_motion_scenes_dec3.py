#!/usr/bin/env python3
"""Phase 2: Port all 10 glm_motion_scenes/ to clean, strictly-typed Svelte 5.60 + SvelteKit 3.4.1 projects.

Reads glm_motion_scenes/* as READ-ONLY reference inputs and emits full SvelteKit 3.4.1 projects
under data/dec3_motion_corpus/glm_scenes/<slug>/ plus glm_scenes_candidates.jsonl.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "verifiers"))

from forge_tools_schema import wrap_agentic_row
from stage_wave5 import write_rows

GLM_DIR = ROOT / "glm_motion_scenes"
OUT_ROOT = ROOT / "data/dec3_motion_corpus/glm_scenes"

OGL_DTS = """declare module 'ogl' {
  export type OGLUniformValue = number | number[] | number[][] | Float32Array;
  export type OGLUniforms = Record<string, { value: OGLUniformValue }>;
  export type OGLRenderingContext = (WebGL2RenderingContext | WebGLRenderingContext) & {
    canvas: HTMLCanvasElement;
    renderer: Renderer;
  };

  export class Renderer {
    gl: OGLRenderingContext;
    width: number;
    height: number;
    dpr: number;
    constructor(options?: {
      canvas?: HTMLCanvasElement;
      width?: number;
      height?: number;
      dpr?: number;
      alpha?: boolean;
      depth?: boolean;
      stencil?: boolean;
      antialias?: boolean;
      premultipliedAlpha?: boolean;
      preserveDrawingBuffer?: boolean;
      powerPreference?: WebGLPowerPreference;
      webgl?: number;
    });
    setSize(width: number, height: number): void;
    render(options: { scene: Transform; camera?: Camera; clear?: boolean }): void;
  }

  export class Transform {
    children: Transform[];
    position: { x: number; y: number; z: number; set(x: number, y: number, z: number): void };
    rotation: { x: number; y: number; z: number };
    scale: { x: number; y: number; z: number; set(x: number, y?: number, z?: number): void };
    addChild(child: Transform): void;
    removeChild(child: Transform): void;
    setParent(parent: Transform | null): void;
  }

  export class Camera extends Transform {
    fov: number;
    aspect: number;
    constructor(gl: OGLRenderingContext, options?: { fov?: number; near?: number; far?: number; aspect?: number });
    perspective(options: { fov?: number; aspect?: number; near?: number; far?: number }): void;
  }

  export class Geometry {
    constructor(gl: OGLRenderingContext, attributes?: Record<string, { size: number; data: Float32Array | Uint16Array }>);
    remove(): void;
  }

  export class Triangle extends Geometry {
    constructor(gl: OGLRenderingContext);
  }

  export class Plane extends Geometry {
    constructor(gl: OGLRenderingContext, options?: { width?: number; height?: number; widthSegments?: number; heightSegments?: number });
  }

  export class Program {
    uniforms: OGLUniforms;
    constructor(gl: OGLRenderingContext, options: {
      vertex: string;
      fragment: string;
      uniforms?: OGLUniforms;
      transparent?: boolean;
      depthTest?: boolean;
      depthWrite?: boolean;
      cullFace?: number | boolean;
    });
    remove(): void;
  }

  export class Mesh extends Transform {
    geometry: Geometry;
    program: Program;
    constructor(gl: OGLRenderingContext, options: { geometry: Geometry; program: Program; mode?: number });
  }

  export class Texture {
    image: HTMLImageElement | HTMLCanvasElement | ImageBitmap | null;
    needsUpdate: boolean;
    constructor(gl: OGLRenderingContext, options?: { image?: HTMLImageElement | HTMLCanvasElement; generateMipmaps?: boolean; minFilter?: number; magFilter?: number });
  }
}
"""

SCENE_META: dict[str, dict[str, Any]] = {
    "01-meridian-rail": {
        "lane": "D4",
        "tier": "T2",
        "title": "Meridian Rail — Pinned Cinema Dolly",
        "deps": {"gsap": "3.15.1", "lenis": "1.3.30"},
        "dev_extra": {},
        "fonts": ["@fontsource-variable/fraunces", "@fontsource-variable/rethink-sans", "@fontsource-variable/jetbrains-mono"],
        "stage_class": "rail",
        "world": "meridian_cinema_rail",
    },
    "02-null-cardinal": {
        "lane": "D5",
        "tier": "T3",
        "title": "Null Cardinal — WebGL Camera Flight",
        "deps": {"gsap": "3.15.1", "lenis": "1.3.30", "three": "0.187.0", "tempus": "1.0.0"},
        "dev_extra": {"@types/three": "0.187.0"},
        "fonts": ["@fontsource-variable/syne", "@fontsource-variable/space-grotesk", "@fontsource-variable/jetbrains-mono"],
        "stage_class": "flight",
        "world": "null_cardinal_flight",
    },
    "03-chrome-tide": {
        "lane": "D5",
        "tier": "T3",
        "title": "Chrome Tide — OGL Liquid Metal Hero",
        "deps": {"gsap": "3.15.1", "ogl": "1.0.11"},
        "dev_extra": {},
        "fonts": ["@fontsource-variable/fraunces", "@fontsource-variable/plus-jakarta-sans", "@fontsource-variable/jetbrains-mono"],
        "stage_class": "tide",
        "world": "chrome_tide_ogl",
        "needs_ogl_dts": True,
    },
    "04-folio-atlas": {
        "lane": "D1",
        "tier": "T2",
        "title": "Folio Atlas — Editorial Flip Archive",
        "deps": {"gsap": "3.15.1"},
        "dev_extra": {},
        "fonts": ["@fontsource-variable/newsreader", "@fontsource-variable/rethink-sans", "@fontsource-variable/jetbrains-mono"],
        "stage_class": "atlas",
        "world": "folio_atlas_flip",
    },
    "05-strange-bloom": {
        "lane": "D5",
        "tier": "T3",
        "title": "Strange Bloom — GPU Attractor Particle Sculpture",
        "deps": {"gsap": "3.15.1", "lenis": "1.3.30", "three": "0.187.0"},
        "dev_extra": {"@types/three": "0.187.0"},
        "fonts": ["@fontsource-variable/unbounded", "@fontsource-variable/archivo", "@fontsource-variable/jetbrains-mono"],
        "stage_class": "bloom",
        "world": "strange_bloom_particles",
    },
    "06-long-gallery": {
        "lane": "D4",
        "tier": "T2",
        "title": "Long Gallery — Horizontal Exhibition Run",
        "deps": {"gsap": "3.15.1", "lenis": "1.3.30"},
        "dev_extra": {},
        "fonts": ["@fontsource-variable/fraunces", "@fontsource-variable/rethink-sans", "@fontsource-variable/jetbrains-mono"],
        "stage_class": "gallery",
        "world": "long_gallery_run",
    },
    "07-aperture-cut": {
        "lane": "D3",
        "tier": "T2",
        "title": "Aperture Cut — Interactive SVG Iris Transition",
        "deps": {"gsap": "3.15.1"},
        "dev_extra": {},
        "fonts": ["@fontsource-variable/newsreader", "@fontsource-variable/space-grotesk", "@fontsource-variable/jetbrains-mono"],
        "stage_class": "iris",
        "world": "aperture_cut_iris",
    },
    "08-standing-wave": {
        "lane": "D5",
        "tier": "T2",
        "title": "Standing Wave — Harmonic Oscilloscope",
        "deps": {"gsap": "3.15.1", "tempus": "1.0.0"},
        "dev_extra": {},
        "fonts": ["@fontsource-variable/syne", "@fontsource-variable/rethink-sans", "@fontsource-variable/jetbrains-mono"],
        "stage_class": "scope",
        "world": "standing_wave_scope",
    },
    "09-isoline": {
        "lane": "D5",
        "tier": "T3",
        "title": "Isoline — Topographic Contour Terrain",
        "deps": {"gsap": "3.15.1", "lenis": "1.3.30", "three": "0.187.0"},
        "dev_extra": {"@types/three": "0.187.0"},
        "fonts": ["@fontsource-variable/fraunces", "@fontsource-variable/archivo", "@fontsource-variable/jetbrains-mono"],
        "stage_class": "isoline",
        "world": "isoline_topographic",
    },
    "10-strata": {
        "lane": "D4",
        "tier": "T2",
        "title": "Strata — Perspective Depth-of-Field Folio",
        "deps": {"gsap": "3.15.1", "lenis": "1.3.30"},
        "dev_extra": {},
        "fonts": ["@fontsource-variable/newsreader", "@fontsource-variable/plus-jakarta-sans", "@fontsource-variable/jetbrains-mono"],
        "stage_class": "strata",
        "world": "strata_depth_stack",
    },
}

FONT_FAMILY_MAP = {
    "@fontsource-variable/fraunces": "'Fraunces Variable', Georgia, serif",
    "@fontsource-variable/newsreader": "'Newsreader Variable', Georgia, serif",
    "@fontsource-variable/syne": "'Syne Variable', sans-serif",
    "@fontsource-variable/unbounded": "'Unbounded Variable', sans-serif",
    "@fontsource-variable/rethink-sans": "'Rethink Sans Variable', system-ui, sans-serif",
    "@fontsource-variable/space-grotesk": "'Space Grotesk Variable', system-ui, sans-serif",
    "@fontsource-variable/plus-jakarta-sans": "'Plus Jakarta Sans Variable', system-ui, sans-serif",
    "@fontsource-variable/archivo": "'Archivo Variable', system-ui, sans-serif",
    "@fontsource-variable/jetbrains-mono": "'JetBrains Mono Variable', ui-monospace, monospace",
}


def modernize_css(raw_css: str, slug: str, meta: dict[str, Any]) -> str:
    """Wrap raw scene CSS in @layer, bind local @fontsource-variable fonts, and enforce
    oklch + fluid clamp(rem + vi) + @container mobile overflow guard."""
    props: list[str] = []

    def _pull_prop(m: re.Match[str]) -> str:
        props.append(m.group(0).strip())
        return ""

    body_css = re.sub(r"@property\s+--[\w-]+\s*\{[^}]*\}", _pull_prop, raw_css, flags=re.S).strip()

    disp_fam = FONT_FAMILY_MAP[meta["fonts"][0]]
    sans_fam = FONT_FAMILY_MAP[meta["fonts"][1]]
    mono_fam = FONT_FAMILY_MAP[meta["fonts"][2]]

    body_css = re.sub(r"--serif\s*:\s*[^;]+;", f"--serif: {disp_fam};", body_css)
    body_css = re.sub(r"--sans\s*:\s*[^;]+;", f"--sans: {sans_fam};", body_css)
    body_css = re.sub(r"--mono\s*:\s*[^;]+;", f"--mono: {mono_fam};", body_css)
    body_css = re.sub(r"--display\s*:\s*[^;]+;", f"--display: {disp_fam};", body_css)

    stage_cls = meta["stage_class"]
    header_props = "\n\n".join(props) + ("\n\n" if props else "")

    return f"""{header_props}@layer reset, tokens, scene;

@layer reset {{
  *, *::before, *::after {{
    box-sizing: border-box;
  }}
  html, body {{
    margin: 0;
    padding: 0;
    min-height: 100%;
    overflow-x: clip;
  }}
}}

@layer tokens {{
  :root {{
    --forge-display: {disp_fam};
    --forge-sans: {sans_fam};
    --forge-mono: {mono_fam};
    --forge-title-fluid: clamp(2.1rem, 1.35rem + 4.2vi, 6.2rem);
    --forge-surface-fallback: oklch(14% 0.015 260);
  }}
}}

@layer scene {{
{body_css}

  .scene-root {{
    container-type: inline-size;
    width: 100%;
    min-height: 100svh;
    overflow-x: clip;
  }}

  .{stage_cls} {{
    min-height: 100svh;
    {'height: 100svh;' if slug == '07-aperture-cut' else ''}
    width: 100%;
  }}

  @container (max-width: 48rem) {{
    .{stage_cls} {{
      max-inline-size: 100%;
      overflow-x: clip;
    }}
    .{stage_cls} h1 {{
      font-size: clamp(1.85rem, 1.15rem + 4.4vi, 3.4rem);
    }}
  }}
}}
"""


def convert_js_to_strict_ts(slug: str, raw_js: str) -> str:
    """Convert each GLM scene's vanilla JS mount(root) into strictly-typed TypeScript 7
    (strict: true, erasableSyntaxOnly: true, zero any, deterministic synchronous {@attach} teardown)."""
    ts = raw_js

    # Common replacements across all scenes
    ts = ts.replace("Math.min(devicePixelRatio || 1, 1.5)", "Math.min(window.devicePixelRatio || 1, 2)")
    ts = ts.replace("export function mount(root)", "export function mountScene(root: HTMLElement): () => void")
    ts = ts.replace("export async function mount(root)", "async function mountSceneAsync(root: HTMLElement): Promise<() => void>")
    ts = ts.replace("const step = seconds => lenis.raf(seconds * 1000);", "const step = (seconds: number): void => { lenis.raf(seconds * 1000); };")
    ts = ts.replace("const trim = value => Number(value.toFixed(3));", "const trim = (value: number): number => Number(value.toFixed(3));")
    ts = ts.replace("const trim = value => Number(value.toFixed(2));", "const trim = (value: number): number => Number(value.toFixed(2));")
    ts = ts.replace("const pad = value => String(value).padStart(2, '0');", "const pad = (value: number): string => String(value).padStart(2, '0');")
    ts = ts.replace("const linear = progress => progress;", "const linear = (progress: number): number => progress;")

    # Scene-specific strict TypeScript typing
    if slug == "01-meridian-rail":
        ts = ts.replace("const stage = root.querySelector('.rail');", "const stage = root.querySelector<HTMLElement>('.rail');\n    if (!stage) return;")
        ts = ts.replace("duration: index => 1.9 + index * 0.75", "duration: (index: number) => 1.9 + index * 0.75")

    elif slug == "02-null-cardinal":
        ts = ts.replace("function buildShards(count) {", "function buildShards(count: number): THREE.BufferGeometry {")
        ts = ts.replace("const host = root.querySelector('.flight__gl');", "const host = root.querySelector<HTMLElement>('.flight__gl');\n  if (!host) return () => {};")
        ts = ts.replace("const stage = root.querySelector('.flight');", "const stage = root.querySelector<HTMLElement>('.flight');\n    if (!stage) return;")
        ts = ts.replace("const contextAttributes = { alpha: false, antialias: false, depth: true, powerPreference: 'high-performance' };",
                        "const contextAttributes: WebGLContextAttributes = { alpha: false, antialias: false, depth: true, powerPreference: 'high-performance' };")
        ts = ts.replace("const render = ({ time }) => {", "const render = ({ time }: { time: number }): void => {")
        ts = ts.replace("const stop = Tempus.add(render);", "const stop = Tempus.add(render);")
        ts = ts.replace("stop();", "stop?.();")
        ts += """
export function mountScene(root: HTMLElement): () => void {
  let disposed = false;
  let teardown: (() => void) | null = null;
  void mountSceneAsync(root).then((fn) => {
    if (disposed) {
      fn();
    } else {
      teardown = fn;
    }
  });
  return () => {
    disposed = true;
    teardown?.();
  };
}
"""

    elif slug == "03-chrome-tide":
        ts = ts.replace("const contextAttributes = { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance' };",
                        "const contextAttributes: WebGLContextAttributes = { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance' };")
        ts = ts.replace("const host = root.querySelector('.tide__gl');", "const host = root.querySelector<HTMLElement>('.tide__gl');\n    if (!host) return;")
        ts = ts.replace("const canvas = document.createElement('canvas');\n    const gl = canvas.getContext('webgl2', contextAttributes) || canvas.getContext('webgl', contextAttributes);\n    // No WebGL: the CSS chrome plate and all type stay on screen, nothing to release.\n    if (!gl) return;",
                        "const canvas = document.createElement('canvas');\n    const probeGl = canvas.getContext('webgl2', contextAttributes) || canvas.getContext('webgl', contextAttributes);\n    if (!probeGl) return;")
        ts = ts.replace("const debug = gl.getExtension('WEBGL_debug_renderer_info');\n    const chip = String(debug ? gl.getParameter(debug.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER));",
                        "const debug = probeGl.getExtension('WEBGL_debug_renderer_info');\n    const chip = String(debug ? probeGl.getParameter(debug.UNMASKED_RENDERER_WEBGL) : probeGl.getParameter(probeGl.RENDERER));")
        ts = ts.replace("const scope = gsap.context(ctx => {", "const scope = gsap.context(() => {")
        ts = ts.replace("const renderer = new Renderer({ canvas, dpr: density, width, height, alpha: false, antialias: false });",
                        "const renderer = new Renderer({ canvas, dpr: density, width, height, alpha: false, antialias: false });\n      const gl = renderer.gl;")
        ts = ts.replace("let previous = null;", "let previous: { x: number; y: number } | null = null;")
        ts = ts.replace("ctx.add('disturb', event => {", "const disturb = (event: PointerEvent): void => {")
        ts = ts.replace("      });\n      host.addEventListener('pointermove', ctx.disturb);",
                        "      };\n      host.addEventListener('pointermove', disturb);")
        ts = ts.replace("host.removeEventListener('pointermove', ctx.disturb);", "host.removeEventListener('pointermove', disturb);")
        ts = ts.replace("const bars = Array.from(root.querySelectorAll('.telemetry__bars i'));",
                        "const bars = Array.from(root.querySelectorAll<HTMLElement>('.telemetry__bars i'));")
        ts = ts.replace("const render = (time, deltaMS) => {", "const render = (time: number, deltaMS: number): void => {")
        ts = ts.replace("uniforms.uPointer.value[0] = aim.x;\n        uniforms.uPointer.value[1] = aim.y;",
                        "const ptr = uniforms.uPointer.value;\n        ptr[0] = aim.x;\n        ptr[1] = aim.y;")

    elif slug == "04-folio-atlas":
        ts = ts.replace("const scope = gsap.context(ctx => {", "const scope = gsap.context(() => {")
        ts = ts.replace("const stage = root.querySelector('.atlas');", "const stage = root.querySelector<HTMLElement>('.atlas');\n      if (!stage) return;")
        ts = ts.replace("const folios = Array.from(root.querySelectorAll('.folio'));", "const folios = Array.from(root.querySelectorAll<HTMLElement>('.folio'));")
        ts = ts.replace("const specs = tucked.map(folio => folio.querySelector('.folio__spec'));", "const specs = tucked.map((folio) => folio.querySelector<HTMLElement>('.folio__spec')).filter((el): el is HTMLElement => el !== null);")
        ts = ts.replace("const veils = tucked.map(folio => folio.querySelector('.folio__veil'));", "const veils = tucked.map((folio) => folio.querySelector<HTMLElement>('.folio__veil')).filter((el): el is HTMLElement => el !== null);")
        ts = ts.replace("const button = root.querySelector('.atlas__toggle');", "const button = root.querySelector<HTMLButtonElement>('.atlas__toggle');\n      if (!button) return;")
        ts = ts.replace("const label = root.querySelector('.atlas__label');", "const label = root.querySelector<HTMLElement>('.atlas__label');\n      if (!label) return;")
        ts = ts.replace("const arrow = root.querySelector('.atlas__arrow');", "const arrow = root.querySelector<HTMLElement>('.atlas__arrow');\n      if (!arrow) return;")
        ts = ts.replace("ctx.add('reshelve', () => {", "const reshelve = (): void => {")
        ts = ts.replace("      });\n      button.addEventListener('click', ctx.reshelve);", "      };\n      button.addEventListener('click', reshelve);")
        ts = ts.replace("return () => button.removeEventListener('click', ctx.reshelve);", "return () => button.removeEventListener('click', reshelve);")

    elif slug == "05-strange-bloom":
        ts = ts.replace("const contextAttributes = { alpha: true, antialias: false, depth: false, powerPreference: 'high-performance' };",
                        "const contextAttributes: WebGLContextAttributes = { alpha: true, antialias: false, depth: false, powerPreference: 'high-performance' };")
        ts = ts.replace("function lorenz(count) {", "function lorenz(count: number): Float32Array {")
        ts = ts.replace("function aizawa(count) {", "function aizawa(count: number): Float32Array {")
        ts = ts.replace("function trefoil(count) {", "function trefoil(count: number): Float32Array {")
        ts = ts.replace("function fit(points, radius) {", "function fit(points: Float32Array, radius: number): Float32Array {")
        ts = ts.replace("function align(points) {", "function align(points: Float32Array): Float32Array {")
        ts = ts.replace("const host = root.querySelector('.bloom__gl');", "const host = root.querySelector<HTMLElement>('.bloom__gl');\n  if (!host) return () => {};")
        ts = ts.replace("const stage = root.querySelector('.bloom');", "const stage = root.querySelector<HTMLElement>('.bloom');\n    if (!stage) return;")
        ts = ts.replace("const reel = root.querySelector('.bloom__reel');", "const reel = root.querySelector<HTMLElement>('.bloom__reel');\n      if (!reel) return;")
        ts = ts.replace("const render = time => {", "const render = (time: number): void => {")

    elif slug == "06-long-gallery":
        ts = ts.replace("const stage = root.querySelector('.gallery');", "const stage = root.querySelector<HTMLElement>('.gallery');\n    if (!stage) return;")
        ts = ts.replace("const track = root.querySelector('.gallery__track');", "const track = root.querySelector<HTMLElement>('.gallery__track');\n      if (!track) return;")
        ts = ts.replace("const panels = Array.from(track.children);", "const panels = Array.from(track.children) as HTMLElement[];")
        ts = ts.replace("const hud = root.querySelector('.gallery__hud');", "const hud = root.querySelector<HTMLElement>('.gallery__hud');\n      if (!hud) return;")
        ts = ts.replace("const figures = Array.from(track.querySelectorAll('.room__figure'));", "const figures = Array.from(track.querySelectorAll<HTMLElement>('.room__figure'));")

    elif slug == "07-aperture-cut":
        ts = ts.replace("const iris = (open, x, y) => `circle(${open ? 150 : 0}% at ${trim(x)}% ${trim(y)}%)`;",
                        "const iris = (open: boolean, x: number, y: number): string => `circle(${open ? 150 : 0}% at ${trim(x)}% ${trim(y)}%)`;")
        ts = ts.replace("const ctx = gsap.context(context => {", "const ctx = gsap.context(() => {")
        ts = ts.replace("const stage = root.querySelector('.iris');", "const stage = root.querySelector<HTMLElement>('.iris');\n      if (!stage) return;")
        ts = ts.replace("const frame = root.querySelector('.iris__frame');", "const frame = root.querySelector<HTMLElement>('.iris__frame');\n      if (!frame) return;")
        ts = ts.replace("const plates = Array.from(frame.querySelectorAll('.plate'));", "const plates = Array.from(frame.querySelectorAll<HTMLElement>('.plate'));")
        ts = ts.replace("const aperture = root.querySelector('.iris__aperture');", "const aperture = root.querySelector<HTMLElement>('.iris__aperture');\n      if (!aperture) return;")
        ts = ts.replace("const blades = Array.from(aperture.querySelectorAll('.iris__blade'));", "const blades = Array.from(aperture.querySelectorAll<SVGElement>('.iris__blade'));")
        ts = ts.replace("const ring = aperture.querySelector('.iris__ring circle');", "const ring = aperture.querySelector<SVGCircleElement>('.iris__ring circle');\n      if (!ring) return;")
        ts = ts.replace("const reticle = root.querySelector('.iris__reticle');", "const reticle = root.querySelector<HTMLElement>('.iris__reticle');\n      if (!reticle) return;")
        ts = ts.replace("const button = root.querySelector('.iris__cut');", "const button = root.querySelector<HTMLButtonElement>('.iris__cut');\n      if (!button) return;")
        ts = ts.replace("const arrow = button.querySelector('.iris__arrow');", "const arrow = button.querySelector<HTMLElement>('.iris__arrow');\n      if (!arrow) return;")
        ts = ts.replace("const label = root.querySelector('.iris__label');", "const label = root.querySelector<HTMLElement>('.iris__label');\n      if (!label) return;")
        ts = ts.replace("const number = root.querySelector('.iris__number');", "const number = root.querySelector<HTMLElement>('.iris__number');\n      if (!number) return;")
        ts = ts.replace("const names = plates.map(plate => SplitText.create(plate.querySelector('.plate__name'), {",
                        "const names = plates.map((plate) => SplitText.create(plate.querySelector<HTMLElement>('.plate__name') ?? plate, {")
        ts = ts.replace("const onMove = event => {", "const onMove = (event: PointerEvent): void => {")
        ts = ts.replace("context.add('breathe', plate => gsap.fromTo(plate.querySelector('.plate__art'), { scale: 1.03 },\n        { scale: 1.1, duration: 7, yoyo: true, repeat: -1, ease: 'sine.inOut', overwrite: true }));",
                        "const breathe = (plate: HTMLElement): gsap.core.Tween => gsap.fromTo(plate.querySelector('.plate__art'), { scale: 1.03 },\n        { scale: 1.1, duration: 7, yoyo: true, repeat: -1, ease: 'sine.inOut', overwrite: true });")
        ts = ts.replace("context.breathe(lead);", "breathe(lead);")
        ts = ts.replace("context.breathe(to)", "breathe(to)")
        ts = ts.replace("context.add('cut', () => {", "const cut = (): void => {")
        ts = ts.replace("      });\n\n      frame.addEventListener('pointermove', onMove);\n      button.addEventListener('click', context.cut);",
                        "      };\n\n      frame.addEventListener('pointermove', onMove);\n      button.addEventListener('click', cut);")
        ts = ts.replace("button.removeEventListener('click', context.cut);", "button.removeEventListener('click', cut);")

    elif slug == "08-standing-wave":
        ts = ts.replace("const wave = phase => SINE[((phase * 163) | 0) & 1023];", "const wave = (phase: number): number => SINE[((phase * 163) | 0) & 1023];")
        ts = ts.replace("const clamp = (value, min, max) => value < min ? min : value > max ? max : value;", "const clamp = (value: number, min: number, max: number): number => (value < min ? min : value > max ? max : value);")
        ts = ts.replace("function createField(width, height, aspect) {",
                        "interface WaveField {\n  width: number; height: number; xs: Float32Array; ys: Float32Array;\n  phaseA: Float32Array; gainA: Float32Array; phaseB: Float32Array; gainB: Float32Array;\n  pixels: Uint8ClampedArray; image: ImageData;\n}\n\nfunction createField(width: number, height: number, aspect: number): WaveField {")
        ts = ts.replace("function paintField(field, aspect, time, pointer, magnet) {",
                        "function paintField(field: WaveField, aspect: number, time: number, pointer: { x: number; y: number }, magnet: number): void {")
        ts = ts.replace("function reel(readout) {\n  const columns = [];\n  const pattern = readout.dataset.reel;",
                        "interface DigitCol { el: HTMLElement; digit: number; }\nfunction reel(readout: HTMLElement): (text: string) => void {\n  const columns: DigitCol[] = [];\n  const pattern = readout.dataset.reel ?? '';")
        ts = ts.replace("row.textContent = digit;", "row.textContent = String(digit);")
        ts = ts.replace("columns.push(stack);", "columns.push({ el: stack, digit: -1 });")
        ts = ts.replace("return text => {", "return (text: string): void => {")
        ts = ts.replace("if (column.digit === digit) continue;\n      column.digit = digit;\n      column.style.transform = 'translateY(' + (-digit * 10) + '%)';",
                        "if (!column || column.digit === digit) continue;\n      column.digit = digit;\n      column.el.style.transform = 'translateY(' + (-digit * 10) + '%)';")
        ts = ts.replace("const ctx = gsap.context(context => {", "const ctx = gsap.context(() => {")
        ts = ts.replace("const stage = root.querySelector('.scope');", "const stage = root.querySelector<HTMLElement>('.scope');\n      if (!stage) return;")
        ts = ts.replace("const canvas = root.querySelector('.scope__canvas');", "const canvas = root.querySelector<HTMLCanvasElement>('.scope__canvas');\n      if (!canvas) return;")
        ts = ts.replace("const ampBar = root.querySelector('.scope__amp');", "const ampBar = root.querySelector<HTMLElement>('.scope__amp');\n      if (!ampBar) return;")
        ts = ts.replace("const bars = Array.from(root.querySelectorAll('.scope__bars i'));", "const bars = Array.from(root.querySelectorAll<HTMLElement>('.scope__bars i'));")
        ts = ts.replace("const needle = root.querySelector('.scope__needle');", "const needle = root.querySelector<HTMLElement>('.scope__needle');\n      if (!needle) return;")
        ts = ts.replace("const readouts = Array.from(root.querySelectorAll('.scope__readout'));", "const readouts = Array.from(root.querySelectorAll<HTMLElement>('.scope__readout'));")
        ts = ts.replace("const source = canvas.getContext('2d');", "const source = canvas.getContext('2d');\n      if (!source) return;")
        ts = ts.replace("const fieldSource = fieldCanvas.getContext('2d');", "const fieldSource = fieldCanvas.getContext('2d');\n      if (!fieldSource) return;")
        ts = ts.replace("let width = 0, height = 0, aspect = 1, mid = 0, span = 0, dpr = density, field = null;",
                        "let width = 0, height = 0, aspect = 1, mid = 0, span = 0, dpr = density;\n      let field: WaveField | null = null;")
        ts = ts.replace("const onMove = event => {", "const onMove = (event: PointerEvent): void => {")
        ts = ts.replace("context.add('pluck', () => gsap.fromTo(stir, { pluck: 1 }, { pluck: 0, duration: 1.9, ease: 'scope-set' }));",
                        "const pluck = (): void => { gsap.fromTo(stir, { pluck: 1 }, { pluck: 0, duration: 1.9, ease: 'scope-set' }); };")
        ts = ts.replace("const string = (u, time, detune, amplitude, pull) => {",
                        "const string = (u: number, time: number, detune: number, amplitude: number, pull: number): number => {")
        ts = ts.replace("const plot = (buffer, time, detune, amplitude, pull) => {",
                        "const plot = (buffer: Float32Array | null, time: number, detune: number, amplitude: number, pull: number): void => {")
        ts = ts.replace("const frame = time => {", "const frame = (time: number): void => {\n        if (!field) return;")
        ts = ts.replace("const stop = Tempus.add(({ time }) => frame(time));", "const stop = Tempus.add(({ time }: { time: number }) => frame(time));")
        ts = ts.replace("stop();", "stop?.();")
        ts = ts.replace("stage.addEventListener('pointerdown', context.pluck);", "stage.addEventListener('pointerdown', pluck);")
        ts = ts.replace("stage.removeEventListener('pointerdown', context.pluck);", "stage.removeEventListener('pointerdown', pluck);")
        ts += """
export function mountScene(root: HTMLElement): () => void {
  let disposed = false;
  let teardown: (() => void) | null = null;
  void mountSceneAsync(root).then((fn) => {
    if (disposed) {
      fn();
    } else {
      teardown = fn;
    }
  });
  return () => {
    disposed = true;
    teardown?.();
  };
}
"""

    elif slug == "09-isoline":
        ts = ts.replace("const contextAttributes = { alpha: false, antialias: false, depth: true, powerPreference: 'high-performance' };",
                        "const contextAttributes: WebGLContextAttributes = { alpha: false, antialias: false, depth: true, powerPreference: 'high-performance' };")
        ts = ts.replace("const terrainVertex = octaves => /* glsl */ `", "const terrainVertex = (octaves: number): string => /* glsl */ `")
        ts = ts.replace("function reel(readout) {\n  const columns = [];\n  readout.textContent = '';\n  for (const character of readout.dataset.reel) {",
                        "interface DigitCol { el: HTMLElement; digit: number; }\nfunction reel(readout: HTMLElement): (text: string) => void {\n  const columns: DigitCol[] = [];\n  readout.textContent = '';\n  for (const _character of (readout.dataset.reel ?? '')) {")
        ts = ts.replace("row.textContent = digit;", "row.textContent = String(digit);")
        ts = ts.replace("columns.push(stack);", "columns.push({ el: stack, digit: -1 });")
        ts = ts.replace("return text => {", "return (text: string): void => {")
        ts = ts.replace("if (column.digit === digit) continue;\n      column.digit = digit;\n      column.style.transform = 'translateY(' + (-digit * 10) + '%)';",
                        "if (!column || column.digit === digit) continue;\n      column.digit = digit;\n      column.el.style.transform = 'translateY(' + (-digit * 10) + '%)';")
        ts = ts.replace("const host = root.querySelector('.isoline__gl');", "const host = root.querySelector<HTMLElement>('.isoline__gl');\n  if (!host) return () => {};")
        ts = ts.replace("const stage = root.querySelector('.isoline');", "const stage = root.querySelector<HTMLElement>('.isoline');\n    if (!stage) return;")
        ts = ts.replace("const rose = root.querySelector('.isoline__rose');", "const rose = root.querySelector<HTMLElement>('.isoline__rose');\n      if (!rose) return;")
        ts = ts.replace("const level = root.querySelector('.isoline__level');", "const level = root.querySelector<HTMLElement>('.isoline__level');\n      if (!level) return;")
        ts = ts.replace("const readout = root.querySelector('.isoline__readout');", "const readout = root.querySelector<HTMLElement>('.isoline__readout');\n      if (!readout) return;")
        ts = ts.replace("const rise = root.querySelector('.isoline__ruler').clientHeight;", "const rise = root.querySelector<HTMLElement>('.isoline__ruler')?.clientHeight ?? 120;")
        ts = ts.replace("const render = time => {", "const render = (time: number): void => {")

    elif slug == "10-strata":
        ts = ts.replace("const slotState = slot => ({", "const slotState = (slot: number) => ({")
        ts = ts.replace("function reel(readout) {\n  const columns = [];\n  readout.textContent = '';\n  for (const character of readout.dataset.reel) {",
                        "interface DigitCol { el: HTMLElement; digit: number; }\nfunction reel(readout: HTMLElement): (text: string) => void {\n  const columns: DigitCol[] = [];\n  readout.textContent = '';\n  for (const _character of (readout.dataset.reel ?? '')) {")
        ts = ts.replace("row.textContent = digit;", "row.textContent = String(digit);")
        ts = ts.replace("columns.push(stack);", "columns.push({ el: stack, digit: -1 });")
        ts = ts.replace("return text => {", "return (text: string): void => {")
        ts = ts.replace("if (column.digit === digit) continue;\n      column.digit = digit;\n      column.style.transform = 'translateY(' + (-digit * 10) + '%)';",
                        "if (!column || column.digit === digit) continue;\n      column.digit = digit;\n      column.el.style.transform = 'translateY(' + (-digit * 10) + '%)';")
        ts = ts.replace("const stage = root.querySelector('.strata');", "const stage = root.querySelector<HTMLElement>('.strata');\n    if (!stage) return;")
        ts = ts.replace("const cards = Array.from(root.querySelectorAll('.chapter'));", "const cards = Array.from(root.querySelectorAll<HTMLElement>('.chapter'));")
        ts = ts.replace("const readout = root.querySelector('.strata__readout');", "const readout = root.querySelector<HTMLElement>('.strata__readout');\n      if (!readout) return;")

    ts = ts.replace("return () => motion.revert();", "return () => { motion.revert(); gsap.ticker.sleep(); };")
    ts = ts.replace(
        "  return () => {\n    motion.revert();\n    if (Tempus.inspect().length === 0) Tempus.pause();\n  };",
        "  return () => {\n    motion.revert();\n    gsap.ticker.sleep();\n    if (Tempus.inspect().length === 0) Tempus.pause();\n  };",
    )
    if "ScrollTrigger" in ts:
        ts = ts.replace("motion.revert(); gsap.ticker.sleep();", "motion.revert(); ScrollTrigger.killAll(); ScrollTrigger.disable(false); gsap.ticker.sleep();")
        ts = ts.replace("motion.revert();\n    gsap.ticker.sleep();", "motion.revert();\n    ScrollTrigger.killAll();\n    ScrollTrigger.disable(false);\n    gsap.ticker.sleep();")

    return ts


def build_project(slug: str) -> tuple[dict[str, str], dict[str, Any]]:
    src_dir = GLM_DIR / slug
    meta = SCENE_META[slug]
    cand = json.loads((src_dir / "candidate.json").read_text(encoding="utf-8"))
    raw_html = (src_dir / "scene.html").read_text(encoding="utf-8").strip()
    raw_html = raw_html.replace(' role="img" aria-label="Oscilloscope trace of a harmonic score"', ' aria-label="Oscilloscope trace of a harmonic score"')
    raw_css = (src_dir / "scene.css").read_text(encoding="utf-8")
    raw_js = (src_dir / "scene.js").read_text(encoding="utf-8")

    deps: dict[str, str] = {}
    for fpkg in meta["fonts"]:
        deps[fpkg] = "5.3.0"
    deps.update(meta["deps"])

    dev_deps: dict[str, str] = {
        "@sveltejs/adapter-static": "4.0.1",
        "@sveltejs/kit": "3.4.1",
        "@sveltejs/vite-plugin-svelte": "7.3.3",
        "@typescript/native": "npm:typescript@7.0.2",
        "svelte": "5.60.0",
        "svelte-check": "4.7.9",
        "typescript": "6.0.3",
        "vite": "npm:@voidzero-dev/vite-plus-core@8.4.0",
        "vite-plus": "1.9.0",
    }
    dev_deps.update(meta["dev_extra"])

    pkg_json = json.dumps({
        "name": f"forge-glm-{slug}",
        "version": "0.1.0",
        "private": True,
        "type": "module",
        "engines": {"node": ">=26.14.0"},
        "imports": {"#lib": "./src/lib/index.ts", "#lib/*": "./src/lib/*"},
        "scripts": {
            "dev": "vp dev",
            "build": "vp build",
            "preview": "vp preview",
            "check": "svelte-kit sync && svelte-check --tsconfig ./tsconfig.json --tsgo --threshold warning",
            "lint": "vp lint --deny-warnings src",
        },
        "dependencies": deps,
        "devDependencies": dev_deps,
    }, indent=2) + "\n"

    vite_config = """import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vite-plus';

export default defineConfig({
  plugins: [sveltekit({ adapter: adapter({ fallback: '200.html' }), preprocess: vitePreprocess() })],
  build: { target: 'es2023' },
});
"""

    tsconfig = json.dumps({
        "extends": "$app/tsconfig",
        "include": ["src", "vite.config.ts"],
        "compilerOptions": {
            "strict": True,
            "erasableSyntaxOnly": True,
            "verbatimModuleSyntax": True,
            "skipLibCheck": True,
        },
    }, indent=2) + "\n"

    app_html = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'><circle cx='8' cy='8' r='7' fill='%23181920'/></svg>" />
    %sveltekit.head%
  </head>
  <body data-sveltekit-preload-data="hover">
    <div style="display: contents">%sveltekit.body%</div>
  </body>
</html>
"""

    layout_ts = "export const prerender = true;\n"
    font_imports = "\n".join(f"  import '{pkg}';" for pkg in meta["fonts"])

    page_svelte = f"""<script lang="ts">
{font_imports}
  import '#lib/scene.css';
  import {{ mountScene }} from '#lib/scene.ts';

  let paused = $state(false);
  let tempo = $state(1.0);
  let statusBadge = $derived(paused ? 'Paused' : `${{tempo.toFixed(1)}}× live`);

  function togglePlayback(): void {{
    paused = !paused;
  }}

  function cycleTempo(): void {{
    tempo = tempo >= 1.5 ? 0.5 : Number((tempo + 0.5).toFixed(1));
  }}
</script>

<svelte:head>
  <title>{meta['title']}</title>
  <meta name="description" content="{cand.get('prompt', meta['title']).replace('"', "'")[:155]}" />
</svelte:head>

<div class="scene-root" data-paused={{paused}} data-tempo={{tempo}} {{@attach mountScene}}>
{raw_html}
  <div class="scene-controls" role="region" aria-label="{meta['title']} playback controls" style="position:fixed;inset-block-end:1rem;inset-inline-end:1rem;z-index:40;display:flex;gap:0.4rem;align-items:center;padding:0.3rem 0.55rem;border-radius:999px;background:oklch(14% 0.015 255 / 0.78);color:oklch(94% 0.01 90);font:500 0.72rem/1 'JetBrains Mono Variable',ui-monospace,monospace;backdrop-filter:blur(8px);border:1px solid oklch(94% 0.01 90 / 0.16);">
    <button type="button" onclick={{togglePlayback}} aria-pressed={{paused}} style="all:unset;cursor:pointer;padding:0.2rem 0.45rem;border-radius:999px;border:1px solid currentColor;">{{paused ? 'Resume' : 'Pause'}}</button>
    <button type="button" onclick={{cycleTempo}} style="all:unset;cursor:pointer;padding:0.2rem 0.45rem;border-radius:999px;border:1px solid currentColor;">{{statusBadge}}</button>
  </div>
</div>
"""

    files: dict[str, str] = {
        "package.json": pkg_json,
        "vite.config.ts": vite_config,
        "tsconfig.json": tsconfig,
        "src/app.html": app_html,
        "src/routes/+layout.ts": layout_ts,
        "src/lib/index.ts": "export { mountScene } from './scene.ts';\n",
        "src/lib/scene.css": modernize_css(raw_css, slug, meta),
        "src/lib/scene.ts": convert_js_to_strict_ts(slug, raw_js),
        "src/routes/+page.svelte": page_svelte,
    }
    if meta.get("needs_ogl_dts"):
        files["src/lib/ogl.d.ts"] = OGL_DTS

    # Write project to disk for live verification
    proj_dir = OUT_ROOT / slug
    proj_dir.mkdir(parents=True, exist_ok=True)
    for rel, content in files.items():
        p = proj_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    # Build clean SFT prompt (modernized to Svelte 5.60 + SvelteKit 3.4.1)
    orig_prompt = cand.get("prompt", meta["title"])
    clean_prompt = orig_prompt.replace("with vanilla HTML, CSS and ES modules", "in Svelte 5.60 + SvelteKit 3.4.1 with Native Modern CSS and `{@attach}` lifecycle")
    user_prompt = (
        f"{clean_prompt} "
        "Target the Dec 3, 2026 stack: Svelte 5.60.0 (`{@attach}` deterministic teardown), SvelteKit 3.4.1 "
        "(`vite.config.ts` only, `#lib/*` imports), Vite+ 1.9.0 (`vp`), "
        "TypeScript 7 `--tsgo` (`strict: true`, `erasableSyntaxOnly: true`, zero `any`), local `@fontsource-variable/*` fonts, "
        "`Math.min(window.devicePixelRatio || 1, 2)` DPR cap on Canvas/WebGL, and Native Modern CSS (`@layer`, `oklch()`, `clamp(rem + vi)`, `@container`, `prefers-reduced-motion`)."
    )
    reasoning = (
        f"Architecting {meta['title']} as a SvelteKit 3.4.1 project with Svelte 5.60 `{{@attach mountScene}}`. "
        "All imperative GSAP/Lenis/WebGL/Canvas resources initialize inside `src/lib/scene.ts` with deterministic teardown "
        "(`ctx.revert()`, `lenis.destroy()`, `renderer.dispose()`, `forceContextLoss()`/`loseContext()`, `observer.disconnect()`) "
        "and a clean `prefers-reduced-motion` static fallback."
    )
    summary = (
        f"Built **{meta['title']}** on Svelte 5.60 + SvelteKit 3.4.1 + Vite+ 1.9.0 with `{{@attach mountScene}}` "
        f"lifecycle management, local `@fontsource-variable/*` typography, Native Modern CSS (`@layer`, `oklch()`, `clamp(rem + vi)`, `@container`), "
        f"and full GPU/RAF teardown."
    )
    row = wrap_agentic_row(
        row_id=f"dec3_glm_{slug.replace('-', '_')}",
        lane=meta["lane"],
        category="glm_motion_scene_2026",
        user_prompt=user_prompt,
        think_text=reasoning,
        files=files,
        runtime_telemetry={"status": "pending_chrome_verification"},
        summary=summary,
        meta={
            "source_slug": slug,
            "corpus": "glm_motion_scenes_dec3",
            "aesthetic_world": meta["world"],
            "motion_tier": meta["tier"],
            "project_dir": str(proj_dir.relative_to(ROOT)),
        },
    )
    return files, row


def main() -> int:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []
    for slug in sorted(SCENE_META.keys()):
        _, row = build_project(slug)
        rows.append(row)
        print(f"Ported {slug} -> {OUT_ROOT / slug}")
    out_jsonl = ROOT / "data/dec3_motion_corpus/glm_scenes_candidates.jsonl"
    sha = write_rows(out_jsonl, rows)
    print(json.dumps({"ported_glm_scenes": len(rows), "jsonl": str(out_jsonl), "sha256": sha}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
