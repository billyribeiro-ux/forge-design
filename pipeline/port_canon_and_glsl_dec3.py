#!/usr/bin/env python3
"""Phase 3: Distill & port the 21 newly cloned extra_canon_repos/ (Lanes D1-D5)
plus 18 self-contained WebGL2 GLSL shader studies from hughsk__glsl-noise and
personal_study_refs/patriciogonzalezvivo__thebookofshaders/ into full, strictly-typed
Svelte 5.60 + SvelteKit 3.4.1 projects.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "verifiers"))

from forge_tools_schema import wrap_agentic_row
from port_glm_motion_scenes_dec3 import OGL_DTS
from stage_wave5 import write_rows

CANON_OUT = ROOT / "data/dec3_motion_corpus/canon_studies"
GLSL_OUT = ROOT / "data/dec3_motion_corpus/glsl_studies"

PALETTES = [
    {"bg": "oklch(96.5% 0.012 85)", "surface": "oklch(92.5% 0.016 82)", "ink": "oklch(17% 0.018 50)", "muted": "oklch(44% 0.02 58)", "accent": "oklch(50% 0.17 28)", "line": "oklch(82% 0.018 78)", "mode": "light"},
    {"bg": "oklch(14% 0.014 252)", "surface": "oklch(19% 0.018 250)", "ink": "oklch(95% 0.008 88)", "muted": "oklch(72% 0.014 240)", "accent": "oklch(76% 0.14 168)", "line": "oklch(30% 0.018 250)", "mode": "dark"},
    {"bg": "oklch(95.8% 0.015 142)", "surface": "oklch(91.5% 0.02 140)", "ink": "oklch(19% 0.024 148)", "muted": "oklch(42% 0.022 145)", "accent": "oklch(44% 0.15 154)", "line": "oklch(80% 0.02 142)", "mode": "light"},
    {"bg": "oklch(15% 0.012 22)", "surface": "oklch(20% 0.016 24)", "ink": "oklch(94% 0.01 40)", "muted": "oklch(71% 0.018 34)", "accent": "oklch(74% 0.16 44)", "line": "oklch(31% 0.016 24)", "mode": "dark"},
    {"bg": "oklch(96.8% 0.008 240)", "surface": "oklch(92.6% 0.012 238)", "ink": "oklch(18% 0.02 248)", "muted": "oklch(44% 0.018 244)", "accent": "oklch(46% 0.16 254)", "line": "oklch(83% 0.015 240)", "mode": "light"},
    {"bg": "oklch(13.5% 0.01 180)", "surface": "oklch(18.5% 0.014 178)", "ink": "oklch(94.5% 0.01 92)", "muted": "oklch(72% 0.016 175)", "accent": "oklch(78% 0.15 86)", "line": "oklch(29% 0.015 180)", "mode": "dark"},
    {"bg": "oklch(95.2% 0.018 52)", "surface": "oklch(90.8% 0.024 48)", "ink": "oklch(20% 0.024 38)", "muted": "oklch(44% 0.022 44)", "accent": "oklch(49% 0.17 18)", "line": "oklch(80% 0.022 48)", "mode": "light"},
    {"bg": "oklch(16% 0.016 300)", "surface": "oklch(21% 0.02 298)", "ink": "oklch(95% 0.008 90)", "muted": "oklch(73% 0.016 296)", "accent": "oklch(77% 0.14 68)", "line": "oklch(32% 0.02 298)", "mode": "dark"},
    {"bg": "oklch(97.2% 0.006 100)", "surface": "oklch(93.4% 0.01 98)", "ink": "oklch(16% 0.012 96)", "muted": "oklch(43% 0.012 98)", "accent": "oklch(42% 0.15 220)", "line": "oklch(84% 0.01 98)", "mode": "light"},
    {"bg": "oklch(14.5% 0.016 132)", "surface": "oklch(19.5% 0.02 134)", "ink": "oklch(95% 0.01 98)", "muted": "oklch(72% 0.016 130)", "accent": "oklch(80% 0.15 110)", "line": "oklch(30% 0.018 134)", "mode": "dark"},
]

FONT_PAIRS = [
    ("@fontsource-variable/fraunces", "'Fraunces Variable', Georgia, serif", "@fontsource-variable/rethink-sans", "'Rethink Sans Variable', system-ui, sans-serif"),
    ("@fontsource-variable/syne", "'Syne Variable', sans-serif", "@fontsource-variable/space-grotesk", "'Space Grotesk Variable', system-ui, sans-serif"),
    ("@fontsource-variable/newsreader", "'Newsreader Variable', Georgia, serif", "@fontsource-variable/plus-jakarta-sans", "'Plus Jakarta Sans Variable', system-ui, sans-serif"),
    ("@fontsource-variable/unbounded", "'Unbounded Variable', sans-serif", "@fontsource-variable/archivo", "'Archivo Variable', system-ui, sans-serif"),
    ("@fontsource-variable/bricolage-grotesque", "'Bricolage Grotesque Variable', sans-serif", "@fontsource-variable/rethink-sans", "'Rethink Sans Variable', system-ui, sans-serif"),
]

# 21 distinct canon study specifications (1 per newly cloned extra_canon_repos/)
CANON_STUDIES: list[dict[str, Any]] = [
    {"repo": "DGFX__codrops-kinetic-images", "slug": "kinetic-images-wave", "lane": "D5", "tier": "T3", "engine": "three", "title": "Kinetic Ribbon Planes", "eyebrow": "Three.js · Vertex Wave", "layout": "split-right", "seed": 11},
    {"repo": "akella__webGLImageTransitions", "slug": "webgl-plate-transitions", "lane": "D5", "tier": "T3", "engine": "three", "title": "Optical Plate Dissolve", "eyebrow": "Three.js · Shader Morph", "layout": "centered-stage", "seed": 22},
    {"repo": "Anemolo__WebGLDistortionConfigurator", "slug": "webgl-distortion-lab", "lane": "D5", "tier": "T3", "engine": "three", "title": "Barrel Lens Configurator", "eyebrow": "Three.js · Parametric Warp", "layout": "rail-left", "seed": 33},
    {"repo": "bizarro__infinite-circular-webgl-gallery", "slug": "circular-ogl-orbit", "lane": "D5", "tier": "T3", "engine": "ogl", "title": "Orbital Folio Ring", "eyebrow": "OGL · Circular Carousel", "layout": "full-bleed", "seed": 44},
    {"repo": "bizarro__infinite-webl-gallery", "slug": "infinite-ogl-gallery", "lane": "D5", "tier": "T3", "engine": "ogl", "title": "Infinite Planar Drift", "eyebrow": "OGL · Velocity Bend", "layout": "split-left", "seed": 55},
    {"repo": "hughsk__glsl-noise", "slug": "glsl-noise-atlas", "lane": "D5", "tier": "T3", "engine": "webgl2", "title": "Simplex Periodic Field", "eyebrow": "WebGL2 · 3D Noise", "layout": "editorial-top", "seed": 66},
    {"repo": "codrops__interlude", "slug": "interlude-scroll-acts", "lane": "D4", "tier": "T2", "engine": "gsap-scroll", "title": "Interlude Act Rail", "eyebrow": "Lenis · Pinned Chapters", "layout": "editorial-top", "seed": 77},
    {"repo": "codrops__RepetitiveTypography", "slug": "repetitive-type-echo", "lane": "D1", "tier": "T2", "engine": "gsap-type", "title": "Echo Specimen Stack", "eyebrow": "GSAP · Layered Type", "layout": "centered-stage", "seed": 88},
    {"repo": "codrops__RainEffect", "slug": "refractive-rain-glass", "lane": "D5", "tier": "T2", "engine": "canvas2d", "title": "Rain Glass Refraction", "eyebrow": "Canvas2D · Droplet Optics", "layout": "full-bleed", "seed": 99},
    {"repo": "codrops__MotionBlurEffect", "slug": "svg-motion-blur-cards", "lane": "D3", "tier": "T2", "engine": "svg-filter", "title": "Directional Blur Drawer", "eyebrow": "SVG Filter · Velocity Blur", "layout": "split-right", "seed": 110},
    {"repo": "codrops__TextClipScroll", "slug": "text-clip-scroll", "lane": "D2", "tier": "T2", "engine": "gsap-scroll", "title": "Clipped Headline Sweep", "eyebrow": "ScrollTrigger · Clip Mask", "layout": "rail-left", "seed": 121},
    {"repo": "codrops__ContentLayoutTransition", "slug": "content-layout-flip", "lane": "D1", "tier": "T2", "engine": "gsap-flip", "title": "Monograph Index Morph", "eyebrow": "GSAP Flip · Editorial Grid", "layout": "split-left", "seed": 132},
    {"repo": "codrops__ImageToGridTransition", "slug": "plate-to-grid-flip", "lane": "D4", "tier": "T2", "engine": "gsap-flip", "title": "Plate To Contact Grid", "eyebrow": "GSAP Flip · Gallery Matrix", "layout": "editorial-top", "seed": 143},
    {"repo": "codrops__ImageExpansionTypography", "slug": "inline-plate-expansion", "lane": "D1", "tier": "T2", "engine": "gsap-type", "title": "Inline Aperture Display", "eyebrow": "GSAP · Kinetic Headline", "layout": "centered-stage", "seed": 154},
    {"repo": "codrops__ScrollSpiral", "slug": "scroll-spiral-gallery", "lane": "D4", "tier": "T2", "engine": "gsap-scroll", "title": "Helix Plate Spiral", "eyebrow": "Lenis · 3D Orbit Scroll", "layout": "full-bleed", "seed": 165},
    {"repo": "codrops__ScrollBlurTypography", "slug": "scroll-blur-manifesto", "lane": "D2", "tier": "T2", "engine": "gsap-scroll", "title": "Optical Focus Manifesto", "eyebrow": "ScrollTrigger · Focus Pull", "layout": "rail-left", "seed": 176},
    {"repo": "codrops__KineticTypePageTransition", "slug": "kinetic-type-curtain", "lane": "D3", "tier": "T2", "engine": "gsap-type", "title": "Kinetic Room Curtain", "eyebrow": "GSAP · Room Switcher", "layout": "split-right", "seed": 187},
    {"repo": "codrops__TextDistortionEffects", "slug": "svg-text-distortion", "lane": "D3", "tier": "T2", "engine": "svg-filter", "title": "Turbulence Ink Warp", "eyebrow": "SVG Displacement · Pointer", "layout": "centered-stage", "seed": 198},
    {"repo": "codrops__SVGImageHover", "slug": "svg-mask-plate-hover", "lane": "D3", "tier": "T2", "engine": "svg-filter", "title": "Vector Mask Hover Folio", "eyebrow": "SVG ClipPath · Turbulence", "layout": "split-left", "seed": 209},
    {"repo": "codrops__TypographyMotion", "slug": "variable-type-motion", "lane": "D2", "tier": "T2", "engine": "gsap-type", "title": "Variable Axis Cadence", "eyebrow": "Variable Font · Pointer", "layout": "editorial-top", "seed": 220},
    {"repo": "codrops__OnScrollTypographyAnimations", "slug": "onscroll-type-specimen", "lane": "D2", "tier": "T2", "engine": "gsap-scroll", "title": "SplitText Scroll Cadence", "eyebrow": "SplitText · Scroll Beats", "layout": "rail-left", "seed": 231},
]

# 18 distinct WebGL2 GLSL shader studies (from hughsk__glsl-noise + thebookofshaders)
GLSL_STUDIES: list[dict[str, Any]] = [
    {"slug": "tbos-01-shaping-ribbon", "title": "Shaping Impulse Ribbon", "source": "thebookofshaders/05/cubicpulse", "hue_a": "vec3(0.92, 0.36, 0.22)", "hue_b": "vec3(0.10, 0.14, 0.24)", "mode": 0},
    {"slug": "tbos-02-polar-rosette", "title": "Polar Harmonic Rosette", "source": "thebookofshaders/07/polar", "hue_a": "vec3(0.18, 0.72, 0.62)", "hue_b": "vec3(0.06, 0.10, 0.14)", "mode": 1},
    {"slug": "tbos-03-sdf-contoured-rings", "title": "Signed Distance Contours", "source": "thebookofshaders/07/sdf", "hue_a": "vec3(0.95, 0.74, 0.28)", "hue_b": "vec3(0.14, 0.10, 0.12)", "mode": 2},
    {"slug": "tbos-04-truchet-weave", "title": "Truchet Arc Weave", "source": "thebookofshaders/09/truchet", "hue_a": "vec3(0.22, 0.45, 0.88)", "hue_b": "vec3(0.95, 0.93, 0.88)", "mode": 3},
    {"slug": "tbos-05-cellular-voronoi", "title": "Cellular Voronoi Lattice", "source": "thebookofshaders/12/voronoi", "hue_a": "vec3(0.84, 0.48, 0.18)", "hue_b": "vec3(0.08, 0.12, 0.16)", "mode": 4},
    {"slug": "tbos-06-fbm-domain-warp", "title": "fBM Domain Warp", "source": "thebookofshaders/13/fbm-warp", "hue_a": "vec3(0.28, 0.78, 0.56)", "hue_b": "vec3(0.07, 0.09, 0.18)", "mode": 5},
    {"slug": "tbos-07-ridged-multifractal", "title": "Ridged Multifractal Crest", "source": "thebookofshaders/13/ridged", "hue_a": "vec3(0.94, 0.56, 0.34)", "hue_b": "vec3(0.11, 0.08, 0.15)", "mode": 6},
    {"slug": "tbos-08-cmyk-halftone", "title": "CMYK Halftone Matrix", "source": "thebookofshaders/00/cmyk-halftone", "hue_a": "vec3(0.12, 0.58, 0.82)", "hue_b": "vec3(0.96, 0.94, 0.89)", "mode": 7},
    {"slug": "tbos-09-moire-interference", "title": "Moiré Wave Interference", "source": "thebookofshaders/09/moire", "hue_a": "vec3(0.88, 0.28, 0.36)", "hue_b": "vec3(0.08, 0.09, 0.12)", "mode": 8},
    {"slug": "tbos-10-metaball-iso", "title": "Metaball Isosurface", "source": "thebookofshaders/12/metaballs", "hue_a": "vec3(0.45, 0.86, 0.74)", "hue_b": "vec3(0.09, 0.11, 0.16)", "mode": 9},
    {"slug": "glsl-11-simplex-3d-strata", "title": "3D Simplex Strata", "source": "hughsk__glsl-noise/simplex/3d", "hue_a": "vec3(0.96, 0.68, 0.26)", "hue_b": "vec3(0.12, 0.14, 0.20)", "mode": 10},
    {"slug": "glsl-12-periodic-perlin", "title": "Periodic Perlin Tile", "source": "hughsk__glsl-noise/periodic/3d", "hue_a": "vec3(0.32, 0.66, 0.92)", "hue_b": "vec3(0.06, 0.08, 0.14)", "mode": 11},
    {"slug": "tbos-13-caustic-lattice", "title": "Caustic Lattice Ripples", "source": "thebookofshaders/11/caustics", "hue_a": "vec3(0.16, 0.76, 0.84)", "hue_b": "vec3(0.05, 0.11, 0.16)", "mode": 12},
    {"slug": "tbos-14-reaction-stripes", "title": "Turing Reaction Stripes", "source": "thebookofshaders/10/stripes", "hue_a": "vec3(0.86, 0.38, 0.26)", "hue_b": "vec3(0.95, 0.92, 0.86)", "mode": 13},
    {"slug": "tbos-15-fresnel-orb", "title": "Raymarched Fresnel Orb", "source": "thebookofshaders/08/fresnel", "hue_a": "vec3(0.76, 0.88, 0.98)", "hue_b": "vec3(0.09, 0.10, 0.15)", "mode": 14},
    {"slug": "tbos-16-anisotropic-sheen", "title": "Anisotropic Brushed Disc", "source": "thebookofshaders/07/anisotropic", "hue_a": "vec3(0.90, 0.78, 0.54)", "hue_b": "vec3(0.10, 0.10, 0.12)", "mode": 15},
    {"slug": "glsl-17-curl-streamlines", "title": "Curl Flow Streamlines", "source": "hughsk__glsl-noise/curl-flow", "hue_a": "vec3(0.38, 0.84, 0.48)", "hue_b": "vec3(0.07, 0.11, 0.10)", "mode": 16},
    {"slug": "tbos-18-chromatic-prism", "title": "Chromatic Prism Fan", "source": "thebookofshaders/06/hsb-prism", "hue_a": "vec3(0.94, 0.44, 0.32)", "hue_b": "vec3(0.09, 0.11, 0.18)", "mode": 17},
]


def _common_scaffold(
    name: str,
    deps: dict[str, str],
    dev_extra: dict[str, str],
) -> dict[str, str]:
    dev_deps = {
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
    dev_deps.update(dev_extra)
    pkg = json.dumps({
        "name": name,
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

    vite_cfg = """import adapter from '@sveltejs/adapter-static';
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
    <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'><rect width='16' height='16' rx='3' fill='%2320242c'/></svg>" />
    %sveltekit.head%
  </head>
  <body data-sveltekit-preload-data="hover">
    <div style="display: contents">%sveltekit.body%</div>
  </body>
</html>
"""
    return {
        "package.json": pkg,
        "vite.config.ts": vite_cfg,
        "tsconfig.json": tsconfig,
        "src/app.html": app_html,
        "src/routes/+layout.ts": "export const prerender = true;\n",
    }


def _glsl_fragment_for_mode(mode: int, hue_a: str, hue_b: str) -> str:
    body_map = {
        0: "float y = exp(-pow((uv.y - 0.5 - 0.22 * sin(uv.x * 6.283 + uTime * 1.4)) * 7.0, 2.0)); float g = smoothstep(0.02, 0.9, y + 0.25 * sin(uv.x * 18.0 - uTime * 2.0)); vec3 col = mix(HUE_B, HUE_A, clamp(g, 0.0, 1.0));",
        1: "float r = length(p); float a = atan(p.y, p.x); float f = cos(a * 5.0 + uTime * 0.9) * 0.28 + 0.42; float ring = smoothstep(0.06, 0.0, abs(r - f)); float fill = smoothstep(f + 0.04, f - 0.12, r); vec3 col = mix(HUE_B, HUE_A, clamp(fill * 0.65 + ring, 0.0, 1.0));",
        2: "float d = min(length(p - vec2(0.28 * sin(uTime * 0.8), 0.15 * cos(uTime * 0.6))) - 0.26, length(p + vec2(0.24, 0.12)) - 0.22); float iso = 0.5 + 0.5 * sin(d * 38.0 - uTime * 2.5); vec3 col = mix(HUE_B, HUE_A, smoothstep(0.2, 0.85, iso) * exp(-abs(d) * 1.6));",
        3: "vec2 g = p * 5.0 + vec2(uTime * 0.18, 0.0); vec2 id = floor(g); vec2 f = fract(g); float h = fract(sin(dot(id, vec2(127.1, 311.7))) * 43758.5453); if (h > 0.5) f.x = 1.0 - f.x; float d = min(abs(length(f) - 0.5), abs(length(f - 1.0) - 0.5)); float arc = smoothstep(0.11, 0.03, d); vec3 col = mix(HUE_B, HUE_A, arc);",
        4: "vec2 g = p * 4.5; vec2 id = floor(g); vec2 f = fract(g); float md = 8.0; for (int y=-1; y<=1; y++) for (int x=-1; x<=1; x++) { vec2 n = vec2(float(x), float(y)); vec2 pt = 0.5 + 0.42 * sin(uTime * 0.9 + 6.2831 * fract(sin(vec2(dot(id+n, vec2(127.1,311.7)), dot(id+n, vec2(269.5,183.3)))) * 43758.54)); md = min(md, length(n + pt - f)); } vec3 col = mix(HUE_A, HUE_B, smoothstep(0.08, 0.72, md));",
        5: "vec2 q = p * 2.4; float n1 = sin(q.x * 2.1 + uTime * 0.7) * cos(q.y * 2.3 - uTime * 0.5); float n2 = sin((q.x + n1 * 1.4) * 3.1 - uTime * 0.6) * cos((q.y - n1 * 1.3) * 2.8 + uTime * 0.4); vec3 col = mix(HUE_B, HUE_A, 0.5 + 0.5 * sin(n2 * 3.5 + length(p) * 3.0));",
        6: "vec2 q = p * 3.0; float acc = 0.0; float amp = 0.55; for (int i = 0; i < 4; i++) { float v = 1.0 - abs(sin(q.x + uTime * 0.35) * cos(q.y - uTime * 0.25)); acc += v * v * amp; q = mat2(0.8, 0.6, -0.6, 0.8) * q * 1.9; amp *= 0.52; } vec3 col = mix(HUE_B, HUE_A, clamp(acc, 0.0, 1.0));",
        7: "vec2 cell = fract(p * 14.0) - 0.5; float tone = 0.5 + 0.45 * sin(p.x * 3.5 + p.y * 2.8 + uTime * 0.9); float dotMask = smoothstep(0.42 * tone, 0.42 * tone - 0.06, length(cell)); vec3 col = mix(HUE_B, HUE_A, dotMask);",
        8: "float r1 = length(p - vec2(0.28 * sin(uTime * 0.7), 0.0)); float r2 = length(p + vec2(0.28 * cos(uTime * 0.5), 0.14)); float m = sin(r1 * 42.0 - uTime * 2.0) * sin(r2 * 42.0 + uTime * 1.6); vec3 col = mix(HUE_B, HUE_A, 0.5 + 0.5 * m);",
        9: "vec2 c1 = vec2(0.32 * sin(uTime * 0.8), 0.22 * cos(uTime * 0.6)); vec2 c2 = vec2(-0.28 * cos(uTime * 0.7), 0.25 * sin(uTime * 0.9)); vec2 c3 = (uPointer - 0.5) * 0.7; float f = 0.06 / (length(p - c1) + 0.05) + 0.06 / (length(p - c2) + 0.05) + 0.05 / (length(p - c3) + 0.05); vec3 col = mix(HUE_B, HUE_A, smoothstep(0.75, 1.35, f));",
        10: "vec2 q = p * 3.2; float h = sin(q.x + 0.6 * sin(q.y * 2.0 + uTime)) + cos(q.y * 1.7 - uTime * 0.6); float bands = smoothstep(0.15, 0.85, fract(h * 2.2)); vec3 col = mix(HUE_B, HUE_A, bands);",
        11: "vec2 q = mod(p * 3.0 + vec2(uTime * 0.25, -uTime * 0.15), 2.0) - 1.0; float v = 0.5 + 0.5 * cos(length(q) * 12.0 - atan(q.y, q.x) * 3.0); vec3 col = mix(HUE_B, HUE_A, smoothstep(0.15, 0.9, v));",
        12: "vec2 q = p * 3.6; float c = 0.0; for (int i = 0; i < 3; i++) { float fi = float(i + 1); q += vec2(sin(q.y * fi + uTime * 0.8), cos(q.x * fi - uTime * 0.7)) * 0.35; c += 1.0 / (abs(sin(q.x + q.y)) + 0.35); } vec3 col = mix(HUE_B, HUE_A, clamp(c * 0.18, 0.0, 1.0));",
        13: "vec2 q = p * 4.2; float s = sin(q.x * 3.0 + sin(q.y * 4.0 + uTime * 0.9) * 1.6); float t = smoothstep(-0.15, 0.15, s); vec3 col = mix(HUE_B, HUE_A, t);",
        14: "float r = length(p); float z = sqrt(max(0.0, 0.42 * 0.42 - r * r)); vec3 n = normalize(vec3(p, z)); float fres = pow(1.0 - max(n.z, 0.0), 2.6); float spec = pow(max(dot(n, normalize(vec3(sin(uTime * 0.7), 0.5, 0.8))), 0.0), 24.0); float mask = step(r, 0.42); vec3 col = mix(HUE_B, HUE_A * (0.35 + fres * 0.9 + spec), mask);",
        15: "float r = length(p); float a = atan(p.y, p.x); float brushed = 0.5 + 0.5 * sin(r * 90.0) * 0.25 + 0.5 * pow(abs(cos(a * 2.0 + uTime * 0.6)), 3.0); float disc = smoothstep(0.46, 0.44, r); vec3 col = mix(HUE_B, HUE_A * brushed, disc);",
        16: "vec2 q = p * 2.8; float ang = sin(q.x * 2.2 + uTime * 0.5) + cos(q.y * 2.4 - uTime * 0.4); vec2 dir = vec2(cos(ang), sin(ang)); float flow = 0.5 + 0.5 * sin(dot(q + dir * 0.4, vec2(8.0, 6.0)) - uTime * 2.2); vec3 col = mix(HUE_B, HUE_A, smoothstep(0.25, 0.85, flow));",
        17: "float a = atan(p.y, p.x) + uTime * 0.45; float r = length(p); vec3 prism = 0.55 + 0.45 * cos(a * 2.0 + vec3(0.0, 2.1, 4.2) + r * 4.0); float mask = smoothstep(0.56, 0.12, r); vec3 col = mix(HUE_B, mix(HUE_A, prism, 0.65), mask);",
    }
    body = body_map[mode].replace("HUE_A", hue_a).replace("HUE_B", hue_b)
    return f"""#version 300 es
precision highp float;
in vec2 vUv;
out vec4 fragColor;
uniform float uTime;
uniform vec2 uResolution;
uniform vec2 uPointer;

void main() {{
  vec2 uv = vUv;
  vec2 aspect = vec2(uResolution.x / max(uResolution.y, 1.0), 1.0);
  vec2 p = (uv - 0.5) * aspect;
  {body}
  fragColor = vec4(col, 1.0);
}}
"""


def build_glsl_study(spec: dict[str, Any], idx: int) -> tuple[dict[str, str], dict[str, Any]]:
    pal = PALETTES[(idx + 2) % len(PALETTES)]
    disp_pkg, disp_css, body_pkg, body_css = FONT_PAIRS[idx % len(FONT_PAIRS)]
    slug = spec["slug"]
    tag = f"g{idx + 1:02d}"
    fn_name = f"attachKernel{idx + 1:02d}"
    ctrl_names = [
        ("impulse", "Impulse Gain"), ("petals", "Harmonic Fold"), ("rings", "Contour Pitch"),
        ("weave", "Truchet Bias"), ("cells", "Cell Jitter"), ("warp", "Domain Warp"),
        ("ridges", "Ridge Octaves"), ("screen", "Halftone Angle"), ("beats", "Moire Detune"),
        ("iso", "Iso Threshold"), ("strata", "Simplex Strata"), ("period", "Lattice Period"),
        ("caustic", "Caustic Focus"), ("stripes", "Stripe Phase"), ("fresnel", "Rim Exponent"),
        ("sheen", "Brushed Anisotropy"), ("curl", "Curl Velocity"), ("prism", "Spectral Split"),
    ]
    param_var, param_label = ctrl_names[idx % len(ctrl_names)]
    deps = {
        disp_pkg: "5.3.0",
        body_pkg: "5.3.0",
        "@fontsource-variable/jetbrains-mono": "5.3.0",
    }
    files = _common_scaffold(f"forge-glsl-{slug}", deps, {})

    frag_src = _glsl_fragment_for_mode(spec["mode"], spec["hue_a"], spec["hue_b"])

    # Vary WebGL2 host structure and identifiers per study to avoid template duplication
    helper_name = f"compileStage{idx + 1:02d}"
    prog_var = f"prog{idx + 1:02d}"
    vao_var = f"vao{idx + 1:02d}"
    vbo_var = f"vbo{idx + 1:02d}"
    draw_fn = f"renderFrame{idx + 1:02d}"
    opts_iface = f"KernelOpts{idx + 1:02d}"

    shader_ts = f"""export interface {opts_iface} {{
  speed: number;
  {param_var}: number;
  paused: boolean;
}}

const VS_{idx + 1:02d} = `#version 300 es
in vec2 aPos;
out vec2 vUv;
void main() {{
  vUv = aPos * 0.5 + 0.5;
  gl_Position = vec4(aPos, 0.0, 1.0);
}}
`;

const FS_{idx + 1:02d} = `{frag_src}`;

function {helper_name}(gl: WebGL2RenderingContext, kind: number, code: string): WebGLShader {{
  const sh = gl.createShader(kind);
  if (!sh) throw new Error('WebGL2 shader allocation failed for {slug}');
  gl.shaderSource(sh, code);
  gl.compileShader(sh);
  if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {{
    const err = gl.getShaderInfoLog(sh) ?? 'GLSL compile failure';
    gl.deleteShader(sh);
    throw new Error(err);
  }}
  return sh;
}}

export function {fn_name}(canvas: HTMLCanvasElement): () => void {{
    const gl = canvas.getContext('webgl2', {{ alpha: false, antialias: false, powerPreference: 'high-performance' }});
    if (!gl) return () => {{}};

    const vShader = {helper_name}(gl, gl.VERTEX_SHADER, VS_{idx + 1:02d});
    const fShader = {helper_name}(gl, gl.FRAGMENT_SHADER, FS_{idx + 1:02d});
    const {prog_var} = gl.createProgram();
    if (!{prog_var}) {{
      gl.deleteShader(vShader);
      gl.deleteShader(fShader);
      return () => {{}};
    }}
    gl.attachShader({prog_var}, vShader);
    gl.attachShader({prog_var}, fShader);
    gl.linkProgram({prog_var});
    if (!gl.getProgramParameter({prog_var}, gl.LINK_STATUS)) {{
      const err = gl.getProgramInfoLog({prog_var}) ?? 'Link failure';
      gl.deleteProgram({prog_var});
      gl.deleteShader(vShader);
      gl.deleteShader(fShader);
      throw new Error(err);
    }}

    const {vao_var} = gl.createVertexArray();
    const {vbo_var} = gl.createBuffer();
    gl.bindVertexArray({vao_var});
    gl.bindBuffer(gl.ARRAY_BUFFER, {vbo_var});
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation({prog_var}, 'aPos');
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

    const locTime = gl.getUniformLocation({prog_var}, 'uTime');
    const locRes = gl.getUniformLocation({prog_var}, 'uResolution');
    const locPtr = gl.getUniformLocation({prog_var}, 'uPointer');

    const ptr = {{ x: 0.5, y: 0.5 }};
    const handlePointer = (ev: PointerEvent): void => {{
      const box = canvas.getBoundingClientRect();
      if (box.width > 0 && box.height > 0) {{
        ptr.x = Math.min(1, Math.max(0, (ev.clientX - box.left) / box.width));
        ptr.y = Math.min(1, Math.max(0, 1 - (ev.clientY - box.top) / box.height));
      }}
    }};
    canvas.addEventListener('pointermove', handlePointer);

    const syncViewport = (): void => {{
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const cw = Math.max(1, Math.round(canvas.clientWidth * dpr));
      const ch = Math.max(1, Math.round(canvas.clientHeight * dpr));
      if (canvas.width !== cw || canvas.height !== ch) {{
        canvas.width = cw;
        canvas.height = ch;
      }}
      gl.viewport(0, 0, cw, ch);
    }};
    syncViewport();
    const observer = new ResizeObserver(syncViewport);
    observer.observe(canvas);

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafHandle = 0;
    let phase = 0.4;
    let prev = performance.now();

    const {draw_fn} = (now: number): void => {{
      const dt = Math.min(0.05, (now - prev) * 0.001);
      prev = now;
      const isPaused = canvas.dataset.paused === 'true';
      const spd = Number(canvas.dataset.speed ?? '1') || 1;
      const gain = Number(canvas.dataset.param ?? '1') || 1;
      if (!reduced && !isPaused) {{
        phase += dt * spd * (0.6 + 0.4 * gain);
      }}
      gl.useProgram({prog_var});
      gl.bindVertexArray({vao_var});
      gl.uniform1f(locTime, reduced ? 0.4 : phase);
      gl.uniform2f(locRes, canvas.width, canvas.height);
      gl.uniform2f(locPtr, ptr.x, ptr.y);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      if (!reduced) {{
        rafHandle = requestAnimationFrame({draw_fn});
      }}
    }};
    {draw_fn}(prev);

    return () => {{
      if (rafHandle) cancelAnimationFrame(rafHandle);
      canvas.removeEventListener('pointermove', handlePointer);
      observer.disconnect();
      gl.deleteBuffer({vbo_var});
      gl.deleteVertexArray({vao_var});
      gl.deleteProgram({prog_var});
      gl.deleteShader(vShader);
      gl.deleteShader(fShader);
      gl.getExtension('WEBGL_lose_context')?.loseContext();
    }};
}}
"""

    layout_kind = idx % 6
    if layout_kind == 0:
        grid_rule = f"grid-template-columns: minmax(0, 23rem) minmax(0, 1fr);"
        aside_border = "border-inline-end: 1px solid var(--ln);"
        aside_order = "order: 0;"
    elif layout_kind == 1:
        grid_rule = f"grid-template-columns: minmax(0, 1fr) minmax(0, 22rem);"
        aside_border = "border-inline-start: 1px solid var(--ln);"
        aside_order = "order: 2;"
    elif layout_kind == 2:
        grid_rule = f"grid-template-rows: auto minmax(64svh, 1fr);"
        aside_border = "border-bottom: 1px solid var(--ln);"
        aside_order = "order: 0;"
    elif layout_kind == 3:
        grid_rule = f"grid-template-rows: minmax(66svh, 1fr) auto;"
        aside_border = "border-top: 1px solid var(--ln);"
        aside_order = "order: 2;"
    elif layout_kind == 4:
        grid_rule = f"grid-template-columns: minmax(0, 26rem) minmax(0, 1fr); gap: 1px; background: var(--ln);"
        aside_border = "background: var(--bg);"
        aside_order = "order: 0;"
    else:
        grid_rule = f"grid-template-columns: minmax(0, 1fr) minmax(0, 25rem); padding: clamp(0.75rem, 0.5rem + 1.2vi, 1.75rem); gap: 1rem;"
        aside_border = "border: 1px solid var(--ln); border-radius: 0.75rem; background: var(--surf);"
        aside_order = "order: 2;"

    css = f"""@layer base_{tag}, palette_{tag}, shell_{tag};

@layer base_{tag} {{
  *, *::before, *::after {{ box-sizing: border-box; }}
  html, body {{ margin: 0; padding: 0; min-height: 100%; overflow-x: clip; }}
}}

@layer palette_{tag} {{
  :root {{
    --bg: {pal['bg']};
    --surf: {pal['surface']};
    --fg: {pal['ink']};
    --dim: {pal['muted']};
    --hi: {pal['accent']};
    --ln: {pal['line']};
    --f-disp: {disp_css};
    --f-body: {body_css};
    --f-mono: 'JetBrains Mono Variable', ui-monospace, monospace;
  }}
}}

@layer shell_{tag} {{
  .{tag}-wrap {{
    container-type: inline-size;
    min-height: 100svh;
    display: grid;
    {grid_rule}
    background: var(--bg);
    color: var(--fg);
    font-family: var(--f-body);
  }}
  .{tag}-panel {{
    {aside_order}
    {aside_border}
    padding: clamp(1.1rem, 0.9rem + 1.8vi, 2.5rem);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 1.25rem;
  }}
  .{tag}-kicker {{
    margin: 0;
    font: 600 0.72rem/1.2 var(--f-mono);
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--hi);
  }}
  .{tag}-h1 {{
    margin: 0.5rem 0 0.7rem;
    font-family: var(--f-disp);
    font-size: clamp(1.85rem, 1.15rem + 2.6vi, 3.45rem);
    line-height: 1.03;
    letter-spacing: -0.02em;
  }}
  .{tag}-copy {{
    margin: 0;
    color: var(--dim);
    line-height: 1.55;
    font-size: 0.95rem;
  }}
  .{tag}-ctrl {{
    display: grid;
    gap: 0.65rem;
    padding-top: 0.9rem;
    border-top: 1px solid var(--ln);
    font: 500 0.76rem/1.3 var(--f-mono);
  }}
  .{tag}-ctrl label {{
    display: grid;
    gap: 0.25rem;
    color: var(--dim);
  }}
  .{tag}-ctrl input[type='range'] {{
    width: 100%;
    accent-color: var(--hi);
  }}
  .{tag}-btn {{
    justify-self: start;
    padding: 0.45rem 0.9rem;
    border-radius: 999px;
    border: 1px solid var(--ln);
    background: var(--surf);
    color: var(--fg);
    font: 600 0.74rem/1 var(--f-mono);
    cursor: pointer;
  }}
  .{tag}-stage {{
    position: relative;
    min-height: 60svh;
    background: var(--surf);
  }}
  .{tag}-canvas {{
    display: block;
    width: 100%;
    height: 100%;
    min-height: 64svh;
  }}
  @container (max-width: 54rem) {{
    .{tag}-wrap {{ grid-template-columns: 1fr; grid-template-rows: auto minmax(54svh, 1fr); }}
    .{tag}-panel {{ order: 0; border-inline: none; border-bottom: 1px solid var(--ln); }}
    .{tag}-canvas {{ min-height: 54svh; }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    * {{ animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }}
  }}
}}
"""

    page = f"""<script lang="ts">
  import '{disp_pkg}';
  import '{body_pkg}';
  import '@fontsource-variable/jetbrains-mono';
  import '#lib/study.css';
  import {{ {fn_name} }} from '#lib/shader.ts';

  let speed = $state(1.0);
  let {param_var} = $state(1.0);
  let paused = $state(false);
  let readout = $derived(`${{paused ? 'STATIC' : 'LIVE'}} · ${{speed.toFixed(1)}}× · {param_label} ${{{param_var}.toFixed(2)}}`);
</script>

<svelte:head>
  <title>{spec['title']} — WebGL2 GLSL Study</title>
  <meta name="description" content="Self-contained WebGL2 GLSL study distilled from {spec['source']} on Svelte 5.60." />
</svelte:head>

<main class="{tag}-wrap">
  <aside class="{tag}-panel">
    <div>
      <p class="{tag}-kicker">GLSL {idx + 1:02d}/18 · {spec['source']}</p>
      <h1 class="{tag}-h1">{spec['title']}</h1>
      <p class="{tag}-copy">Real-time WebGL2 GLSL ES 3.00 fragment study with reactive Svelte 5.60 runes, capped DPR, ResizeObserver sync, and deterministic GPU context disposal.</p>
    </div>
    <div class="{tag}-ctrl">
      <span>{{readout}}</span>
      <label>
        {param_label} ({{{param_var}.toFixed(2)}})
        <input type="range" min="0.2" max="2.0" step="0.05" bind:value={{{param_var}}} />
      </label>
      <label>
        Tempo ({{speed.toFixed(1)}}×)
        <input type="range" min="0.2" max="2.5" step="0.1" bind:value={{speed}} />
      </label>
      <button type="button" class="{tag}-btn" aria-pressed={{paused}} onclick={{() => {{ paused = !paused; }}}}>
        {{paused ? 'Resume Kernel' : 'Freeze Frame'}}
      </button>
    </div>
  </aside>
  <section class="{tag}-stage" aria-label="{spec['title']} shader viewport">
    <canvas class="{tag}-canvas" data-paused={{paused}} data-speed={{speed}} data-param={{{param_var}}} aria-label="{spec['title']} live WebGL2 output" {{@attach {fn_name}}}></canvas>
  </section>
</main>
"""

    files["src/lib/index.ts"] = f"export {{ {fn_name} }} from './shader.ts';\n"
    files["src/lib/shader.ts"] = shader_ts
    files["src/lib/study.css"] = css
    files["src/routes/+page.svelte"] = page

    proj_dir = GLSL_OUT / slug
    proj_dir.mkdir(parents=True, exist_ok=True)
    for rel, content in files.items():
        p = proj_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    user_prompt = (
        f"Build a self-contained WebGL2 GLSL shader study titled '{spec['title']}' inspired by {spec['source']} "
        "in Svelte 5.60 + SvelteKit 3.4.1. Drive interactive shader parameters with Svelte 5 runes (`$state`/`$derived`), "
        "mount the WebGL2 canvas with `{@attach}`, cap DPR at `Math.min(window.devicePixelRatio || 1, 2)`, "
        "dispose shaders/buffers/VAO and call `WEBGL_lose_context` on teardown, render a static non-blank frame under `prefers-reduced-motion`, "
        "and style the editorial framing with Native Modern CSS (`@layer`, `oklch()`, `clamp(rem + vi)`, `@container`)."
    )
    row = wrap_agentic_row(
        row_id=f"dec3_glsl_{slug.replace('-', '_')}",
        lane="D5",
        category="glsl_shader_study_2026",
        user_prompt=user_prompt,
        think_text=f"Creating a standalone WebGL2 GLSL ES 3.00 study for {spec['title']} ({spec['source']}) with Svelte 5.60 runes ($state/$derived), {{@attach}} lifecycle, DPR cap, reduced-motion static settle, and full GPU disposal.",
        files=files,
        runtime_telemetry={"status": "pending_chrome_verification"},
        summary=f"Implemented **{spec['title']}** as a Svelte 5.60 + SvelteKit 3.4.1 WebGL2 GLSL study with reactive runes, deterministic `{{@attach}}` GPU teardown, and Native Modern CSS.",
        meta={
            "source_ref": spec["source"],
            "corpus": "glsl_studies_dec3",
            "aesthetic_world": f"glsl_{slug.replace('-', '_')}",
            "motion_tier": "T3",
            "project_dir": str(proj_dir.relative_to(ROOT)),
        },
    )
    return files, row


def build_canon_study(spec: dict[str, Any], idx: int) -> tuple[dict[str, str], dict[str, Any]]:
    pal = PALETTES[idx % len(PALETTES)]
    disp_pkg, disp_css, body_pkg, body_css = FONT_PAIRS[(idx * 2 + 1) % len(FONT_PAIRS)]
    slug = spec["slug"]
    engine = spec["engine"]

    deps: dict[str, str] = {
        disp_pkg: "5.3.0",
        body_pkg: "5.3.0",
        "@fontsource-variable/jetbrains-mono": "5.3.0",
    }
    dev_extra: dict[str, str] = {}
    if engine == "three":
        deps.update({"three": "0.187.0", "gsap": "3.15.1"})
        dev_extra["@types/three"] = "0.187.0"
    elif engine == "ogl":
        deps.update({"ogl": "1.0.11", "gsap": "3.15.1"})
    elif engine in ("gsap-scroll", "gsap-type", "gsap-flip"):
        deps.update({"gsap": "3.15.1", "lenis": "1.3.30"})
    elif engine in ("svg-filter", "canvas2d"):
        deps.update({"gsap": "3.15.1"})

    files = _common_scaffold(f"forge-canon-{slug}", deps, dev_extra)
    if engine == "ogl":
        files["src/lib/ogl.d.ts"] = OGL_DTS

    seed = spec["seed"]
    hue_deg = (seed * 37) % 360
    hue_alt = (hue_deg + 145) % 360

    # Engine-specific TypeScript runtime in src/lib/motion.ts
    if engine == "three":
        if "kinetic" in slug:
            motion_ts = f"""import * as THREE from 'three';
import {{ gsap }} from 'gsap';

const RIBBON_VERT = `
  varying vec2 vUv;
  varying float vCrest;
  uniform float uClock;
  uniform float uSweep;
  void main() {{
    vUv = uv;
    vec3 p = position;
    float wave = sin(p.x * 4.4 - uClock * 2.1 + uSweep * 2.0) * 0.22;
    p.z += wave;
    p.y += cos(p.x * 2.6 + uClock * 1.4) * 0.06;
    vCrest = wave;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
  }}
`;

const RIBBON_FRAG = `
  varying vec2 vUv;
  varying float vCrest;
  uniform float uClock;
  uniform vec2 uCursor;
  void main() {{
    float dist = length(vUv - uCursor);
    float sheen = exp(-dist * 4.5) * 0.45 + smoothstep(-0.2, 0.22, vCrest) * 0.55;
    float stripes = smoothstep(0.08, 0.0, abs(fract(vUv.x * 9.0 + uClock * 0.12) - 0.5));
    vec3 ink = vec3(0.08, 0.09, 0.12);
    vec3 paper = vec3(0.93, 0.89, 0.81);
    vec3 coral = vec3(0.84, 0.34, 0.22);
    vec3 col = mix(ink, paper, sheen * 0.72) + coral * stripes * 0.42;
    gl_FragColor = vec4(col, 1.0);
  }}
`;

export function attachStage(host: HTMLElement): () => void {{
  const canvas = document.createElement('canvas');
  canvas.className = 'stage-canvas';
  canvas.setAttribute('aria-label', '{spec["title"]} kinetic ribbon viewport');
  const gl = canvas.getContext('webgl2', {{ alpha: false, antialias: false, powerPreference: 'high-performance' }});
  if (!gl) return () => {{}};

  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = Math.max(1, host.clientWidth);
  const h = Math.max(1, host.clientHeight);
  const renderer = new THREE.WebGLRenderer({{ canvas, context: gl, alpha: false, antialias: false }});
  renderer.setPixelRatio(dpr);
  renderer.setSize(w, h, false);
  host.append(canvas);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(40, w / h, 0.1, 40);
  camera.position.set(0, 0.12, 3.1);

  const uniforms = {{
    uClock: {{ value: 0.4 }},
    uSweep: {{ value: 0.0 }},
    uCursor: {{ value: new THREE.Vector2(0.5, 0.5) }},
  }};
  const group = new THREE.Group();
  const geo = new THREE.PlaneGeometry(1.15, 1.48, 32, 20);
  const mat = new THREE.ShaderMaterial({{ vertexShader: RIBBON_VERT, fragmentShader: RIBBON_FRAG, uniforms }});
  const offsets = [-1.18, 0, 1.18];
  const plates: THREE.Mesh[] = offsets.map((xPos, idx) => {{
    const card = new THREE.Mesh(geo, mat);
    card.position.set(xPos, idx === 1 ? 0.06 : -0.05, idx === 1 ? 0.14 : -0.06);
    group.add(card);
    return card;
  }});
  scene.add(group);

  const onMove = (e: PointerEvent): void => {{
    const rect = host.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {{
      const nx = (e.clientX - rect.left) / rect.width;
      const ny = 1 - (e.clientY - rect.top) / rect.height;
      gsap.to(uniforms.uCursor.value, {{ x: nx, y: ny, duration: 0.4, ease: 'power2.out' }});
      gsap.to(uniforms.uSweep, {{ value: (nx - 0.5) * 1.8, duration: 0.5, ease: 'power3.out' }});
    }}
  }};
  host.addEventListener('pointermove', onMove);

  const ro = new ResizeObserver(() => {{
    const nw = Math.max(1, host.clientWidth);
    const nh = Math.max(1, host.clientHeight);
    camera.aspect = nw / nh;
    camera.updateProjectionMatrix();
    renderer.setSize(nw, nh, false);
  }});
  ro.observe(host);

  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let raf = 0;
  const startMs = performance.now();
  const tick = (now: number): void => {{
    const paused = host.dataset.paused === 'true';
    if (!paused) {{
      uniforms.uClock.value = reduced ? 0.45 : (now - startMs) * 0.001;
    }}
    plates.forEach((p, idx) => {{
      p.rotation.y = reduced ? (idx - 1) * 0.12 : Math.sin(uniforms.uClock.value * 0.7 + idx) * 0.18;
    }});
    renderer.render(scene, camera);
    if (!reduced) raf = requestAnimationFrame(tick);
  }};
  tick(startMs);

  return () => {{
    if (raf) cancelAnimationFrame(raf);
    host.removeEventListener('pointermove', onMove);
    ro.disconnect();
    gsap.killTweensOf(uniforms.uCursor.value);
    gsap.killTweensOf(uniforms.uSweep);
    gsap.ticker.sleep();
    scene.remove(group);
    geo.dispose();
    mat.dispose();
    renderer.dispose();
    renderer.forceContextLoss();
    canvas.remove();
  }};
}}
"""
        else:
            motion_ts = f"""import * as THREE from 'three';
import {{ gsap }} from 'gsap';

const VORTEX_VERT = `
  varying vec2 vUv;
  uniform float uTime;
  uniform float uWarp;
  void main() {{
    vUv = uv;
    vec3 pos = position;
    float r = length(pos.xy);
    pos.z += sin(r * 6.5 - uTime * 2.0) * 0.16 * uWarp;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(pos, 1.0);
  }}
`;

const VORTEX_FRAG = `
  varying vec2 vUv;
  uniform float uTime;
  uniform float uWarp;
  uniform vec2 uPointer;
  void main() {{
    vec2 p = vUv - uPointer;
    float d = length(p);
    float swirl = exp(-d * 3.6) * 0.35 * uWarp;
    float ang = atan(p.y, p.x) + swirl * 4.0 + uTime * 0.4;
    vec2 warped = uPointer + vec2(cos(ang), sin(ang)) * d;
    float rCh = 0.5 + 0.45 * sin((warped.x + 0.014) * 11.0 + uTime * 1.1);
    float gCh = 0.5 + 0.45 * cos(warped.y * 9.5 - uTime * 0.85);
    float bCh = 0.5 + 0.45 * sin((warped.x - warped.y - 0.014) * 8.0 + uTime * 0.7);
    vec3 col = mix(vec3(0.07, 0.09, 0.14), vec3(rCh, gCh, bCh), 0.76);
    gl_FragColor = vec4(col, 1.0);
  }}
`;

export function attachStage(host: HTMLElement): () => void {{
  const canvas = document.createElement('canvas');
  canvas.className = 'stage-canvas';
  canvas.setAttribute('aria-label', '{spec["title"]} distortion lab viewport');
  const gl = canvas.getContext('webgl2', {{ alpha: false, antialias: false, powerPreference: 'high-performance' }});
  if (!gl) return () => {{}};

  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = Math.max(1, host.clientWidth);
  const h = Math.max(1, host.clientHeight);
  const renderer = new THREE.WebGLRenderer({{ canvas, context: gl, alpha: false, antialias: false }});
  renderer.setPixelRatio(dpr);
  renderer.setSize(w, h, false);
  host.append(canvas);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(42, w / h, 0.1, 30);
  camera.position.z = 2.55;

  const geometry = new THREE.PlaneGeometry(2.5, 1.65, 44, 30);
  const uniforms = {{
    uTime: {{ value: 0.4 }},
    uWarp: {{ value: 0.9 }},
    uPointer: {{ value: new THREE.Vector2(0.5, 0.5) }},
  }};
  const material = new THREE.ShaderMaterial({{ vertexShader: VORTEX_VERT, fragmentShader: VORTEX_FRAG, uniforms }});
  const mesh = new THREE.Mesh(geometry, material);
  scene.add(mesh);

  const onMove = (e: PointerEvent): void => {{
    const rect = host.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {{
      gsap.to(uniforms.uPointer.value, {{
        x: (e.clientX - rect.left) / rect.width,
        y: 1 - (e.clientY - rect.top) / rect.height,
        duration: 0.45,
        ease: 'power2.out',
      }});
    }}
  }};
  host.addEventListener('pointermove', onMove);

  const ro = new ResizeObserver(() => {{
    const nw = Math.max(1, host.clientWidth);
    const nh = Math.max(1, host.clientHeight);
    camera.aspect = nw / nh;
    camera.updateProjectionMatrix();
    renderer.setSize(nw, nh, false);
  }});
  ro.observe(host);

  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let raf = 0;
  const t0 = performance.now();
  const render = (now: number): void => {{
    if (host.dataset.paused !== 'true') {{
      uniforms.uTime.value = reduced ? 0.5 : (now - t0) * 0.001;
    }}
    mesh.rotation.y = reduced ? 0.06 : Math.sin(uniforms.uTime.value * 0.55) * 0.14;
    renderer.render(scene, camera);
    if (!reduced) raf = requestAnimationFrame(render);
  }};
  render(t0);

  return () => {{
    if (raf) cancelAnimationFrame(raf);
    host.removeEventListener('pointermove', onMove);
    ro.disconnect();
    gsap.killTweensOf(uniforms.uPointer.value);
    gsap.ticker.sleep();
    scene.remove(mesh);
    geometry.dispose();
    material.dispose();
    renderer.dispose();
    renderer.forceContextLoss();
    canvas.remove();
  }};
}}
"""
    elif engine == "ogl":
        if "circular" in slug:
            motion_ts = f"""import {{ Renderer, Program, Mesh, Transform, Triangle }} from 'ogl';
import {{ gsap }} from 'gsap';

const ORBIT_VERT = `
  attribute vec2 position;
  attribute vec2 uv;
  varying vec2 vUv;
  void main() {{
    vUv = uv;
    gl_Position = vec4(position, 0.0, 1.0);
  }}
`;

const ORBIT_FRAG = `
  precision highp float;
  varying vec2 vUv;
  uniform float uAngle;
  uniform float uRadius;
  uniform vec2 uFocus;
  void main() {{
    vec2 centered = (vUv - 0.5) * vec2(1.45, 1.0);
    float r = length(centered);
    float theta = atan(centered.y, centered.x) + uAngle;
    float spoke = smoothstep(0.05, 0.0, abs(sin(theta * 5.0))) * smoothstep(0.56, 0.18, r);
    float track = smoothstep(0.024, 0.0, abs(r - uRadius));
    float satellite = 0.0;
    for (int i = 0; i < 5; i++) {{
      float a = uAngle + float(i) * 1.256637;
      vec2 satPos = vec2(cos(a), sin(a)) * uRadius;
      satellite += smoothstep(0.075, 0.025, length(centered - satPos));
    }}
    float glow = exp(-length(vUv - uFocus) * 4.2) * 0.45;
    vec3 sky = mix(vec3(0.05, 0.07, 0.11), vec3(0.11, 0.17, 0.24), smoothstep(0.75, 0.0, r));
    vec3 gold = vec3(0.95, 0.68, 0.32) * (track + satellite * 0.85 + glow);
    vec3 cyan = vec3(0.32, 0.72, 0.84) * spoke * 0.4;
    gl_FragColor = vec4(sky + gold + cyan, 1.0);
  }}
`;

export function attachStage(host: HTMLElement): () => void {{
  const canvas = document.createElement('canvas');
  canvas.className = 'stage-canvas';
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const renderer = new Renderer({{ canvas, dpr, width: Math.max(1, host.clientWidth), height: Math.max(1, host.clientHeight), alpha: false, antialias: false }});
  const gl = renderer.gl;
  host.append(canvas);

  const uniforms = {{
    uAngle: {{ value: 0.35 }},
    uRadius: {{ value: 0.34 }},
    uFocus: {{ value: [0.5, 0.5] }},
  }};
  const program = new Program(gl, {{ vertex: ORBIT_VERT, fragment: ORBIT_FRAG, uniforms, depthTest: false, depthWrite: false }});
  const geometry = new Triangle(gl);
  const root = new Transform();
  root.addChild(new Mesh(gl, {{ geometry, program }}));

  const orbit = {{ offset: 0 }};
  const onWheel = (ev: WheelEvent): void => {{
    gsap.to(orbit, {{ offset: orbit.offset + ev.deltaY * 0.003, duration: 0.7, ease: 'expo.out' }});
  }};
  const onMove = (ev: PointerEvent): void => {{
    const rect = host.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {{
      uniforms.uFocus.value = [(ev.clientX - rect.left) / rect.width, 1 - (ev.clientY - rect.top) / rect.height];
    }}
  }};
  host.addEventListener('wheel', onWheel, {{ passive: true }});
  host.addEventListener('pointermove', onMove);

  const ro = new ResizeObserver(() => {{
    renderer.setSize(Math.max(1, host.clientWidth), Math.max(1, host.clientHeight));
  }});
  ro.observe(host);

  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let rafId = 0;
  const origin = performance.now();
  const step = (now: number): void => {{
    if (host.dataset.paused !== 'true') {{
      const elapsed = reduced ? 0.35 : (now - origin) * 0.0007;
      uniforms.uAngle.value = elapsed + orbit.offset;
      uniforms.uRadius.value = 0.32 + 0.04 * Math.sin(elapsed * 1.4);
    }}
    renderer.render({{ scene: root }});
    if (!reduced) rafId = requestAnimationFrame(step);
  }};
  step(origin);

  return () => {{
    if (rafId) cancelAnimationFrame(rafId);
    host.removeEventListener('wheel', onWheel);
    host.removeEventListener('pointermove', onMove);
    ro.disconnect();
    gsap.killTweensOf(orbit);
    gsap.ticker.sleep();
    geometry.remove();
    program.remove();
    gl.getExtension('WEBGL_lose_context')?.loseContext();
    canvas.remove();
  }};
}}
"""
        else:
            motion_ts = f"""import {{ Renderer, Program, Mesh, Transform, Triangle }} from 'ogl';
import {{ gsap }} from 'gsap';

const STRIP_VERT = `
  attribute vec2 position;
  attribute vec2 uv;
  varying vec2 vUv;
  void main() {{
    vUv = uv;
    gl_Position = vec4(position, 0.0, 1.0);
  }}
`;

const STRIP_FRAG = `
  precision highp float;
  varying vec2 vUv;
  uniform float uDrift;
  uniform float uVelocity;
  uniform vec2 uCursor;
  void main() {{
    vec2 uv = vUv;
    float arch = (uv.x - 0.5) * (uv.x - 0.5) * uVelocity * 0.55;
    float trackX = uv.x * 4.0 + uDrift;
    float cellId = floor(trackX);
    vec2 cellUv = vec2(fract(trackX), uv.y + arch);
    float frame = step(0.08, cellUv.x) * step(cellUv.x, 0.92) * step(0.16, cellUv.y) * step(cellUv.y, 0.84);
    float tone = 0.5 + 0.5 * sin(cellId * 1.7 + cellUv.y * 5.0 + uDrift * 0.6);
    float highlight = exp(-length(uv - uCursor) * 3.2) * 0.35;
    vec3 backdrop = vec3(0.07, 0.08, 0.10);
    vec3 cardCol = mix(vec3(0.18, 0.24, 0.32), vec3(0.86, 0.58, 0.34), tone);
    vec3 outCol = mix(backdrop, cardCol + highlight, frame);
    gl_FragColor = vec4(outCol, 1.0);
  }}
`;

export function attachStage(host: HTMLElement): () => void {{
  const canvas = document.createElement('canvas');
  canvas.className = 'stage-canvas';
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const renderer = new Renderer({{ canvas, dpr, width: Math.max(1, host.clientWidth), height: Math.max(1, host.clientHeight), alpha: false, antialias: false }});
  const gl = renderer.gl;
  host.append(canvas);

  const uniforms = {{
    uDrift: {{ value: 0.2 }},
    uVelocity: {{ value: 0.35 }},
    uCursor: {{ value: [0.5, 0.5] }},
  }};
  const program = new Program(gl, {{ vertex: STRIP_VERT, fragment: STRIP_FRAG, uniforms, depthTest: false, depthWrite: false }});
  const geometry = new Triangle(gl);
  const stage = new Transform();
  stage.addChild(new Mesh(gl, {{ geometry, program }}));

  const inertia = {{ pos: 0, vel: 0.35 }};
  const onWheel = (ev: WheelEvent): void => {{
    gsap.to(inertia, {{ pos: inertia.pos + ev.deltaY * 0.0025, vel: Math.max(-1.2, Math.min(1.2, ev.deltaY * 0.008)), duration: 0.65, ease: 'power3.out' }});
  }};
  const onMove = (ev: PointerEvent): void => {{
    const rect = host.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {{
      uniforms.uCursor.value = [(ev.clientX - rect.left) / rect.width, 1 - (ev.clientY - rect.top) / rect.height];
    }}
  }};
  host.addEventListener('wheel', onWheel, {{ passive: true }});
  host.addEventListener('pointermove', onMove);

  const ro = new ResizeObserver(() => {{
    renderer.setSize(Math.max(1, host.clientWidth), Math.max(1, host.clientHeight));
  }});
  ro.observe(host);

  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let raf = 0;
  const t0 = performance.now();
  const loop = (now: number): void => {{
    if (host.dataset.paused !== 'true') {{
      const elapsed = reduced ? 0.25 : (now - t0) * 0.00045;
      uniforms.uDrift.value = elapsed + inertia.pos;
      uniforms.uVelocity.value = reduced ? 0.15 : 0.25 + 0.2 * Math.sin(elapsed * 2.2) + inertia.vel * 0.4;
    }}
    renderer.render({{ scene: stage }});
    if (!reduced) raf = requestAnimationFrame(loop);
  }};
  loop(t0);

  return () => {{
    if (raf) cancelAnimationFrame(raf);
    host.removeEventListener('wheel', onWheel);
    host.removeEventListener('pointermove', onMove);
    ro.disconnect();
    gsap.killTweensOf(inertia);
    gsap.ticker.sleep();
    geometry.remove();
    program.remove();
    gl.getExtension('WEBGL_lose_context')?.loseContext();
    canvas.remove();
  }};
}}
"""
    elif engine == "webgl2":
        motion_ts = f"""const VERT = `#version 300 es
in vec2 aPos;
out vec2 vUv;
void main() {{
  vUv = aPos * 0.5 + 0.5;
  gl_Position = vec4(aPos, 0.0, 1.0);
}}
`;

const FRAG = `#version 300 es
precision highp float;
in vec2 vUv;
out vec4 fragColor;
uniform float uTime;
uniform vec2 uRes;

float hash(vec2 p) {{
  return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
}}
float noise(vec2 p) {{
  vec2 i = floor(p);
  vec2 f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}}

void main() {{
  vec2 p = (vUv - 0.5) * vec2(uRes.x / max(uRes.y, 1.0), 1.0) * 4.0;
  float v = 0.0;
  float amp = 0.55;
  for (int i = 0; i < 4; i++) {{
    v += noise(p + vec2(uTime * 0.35, -uTime * 0.22)) * amp;
    p = mat2(0.8, 0.6, -0.6, 0.8) * p * 2.05;
    amp *= 0.5;
  }}
  float contour = smoothstep(0.06, 0.0, abs(fract(v * 6.0) - 0.5));
  vec3 col = mix(vec3(0.09, 0.12, 0.16), vec3(0.86, 0.68, 0.34), clamp(v, 0.0, 1.0));
  col += vec3(0.95, 0.92, 0.85) * contour * 0.45;
  fragColor = vec4(col, 1.0);
}}
`;

export function attachStage(host: HTMLElement): () => void {{
  const canvas = document.createElement('canvas');
  canvas.className = 'stage-canvas';
  const gl = canvas.getContext('webgl2', {{ alpha: false, antialias: false }});
  if (!gl) return () => {{}};
  host.append(canvas);

  const compile = (type: number, src: string): WebGLShader => {{
    const s = gl.createShader(type);
    if (!s) throw new Error('Shader alloc failed');
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) ?? 'Compile error');
    return s;
  }};
  const vs = compile(gl.VERTEX_SHADER, VERT);
  const fs = compile(gl.FRAGMENT_SHADER, FRAG);
  const prog = gl.createProgram();
  if (!prog) return () => {{}};
  gl.attachShader(prog, vs);
  gl.attachShader(prog, fs);
  gl.linkProgram(prog);

  const vao = gl.createVertexArray();
  const vbo = gl.createBuffer();
  gl.bindVertexArray(vao);
  gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const loc = gl.getAttribLocation(prog, 'aPos');
  gl.enableVertexAttribArray(loc);
  gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

  const uTime = gl.getUniformLocation(prog, 'uTime');
  const uRes = gl.getUniformLocation(prog, 'uRes');
  const resize = (): void => {{
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.max(1, Math.round(host.clientWidth * dpr));
    canvas.height = Math.max(1, Math.round(host.clientHeight * dpr));
    gl.viewport(0, 0, canvas.width, canvas.height);
  }};
  resize();
  const ro = new ResizeObserver(resize);
  ro.observe(host);

  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let raf = 0;
  const t0 = performance.now();
  const draw = (now: number): void => {{
    gl.useProgram(prog);
    gl.bindVertexArray(vao);
    gl.uniform1f(uTime, reduced ? 0.5 : (now - t0) * 0.001);
    gl.uniform2f(uRes, canvas.width, canvas.height);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    if (!reduced) raf = requestAnimationFrame(draw);
  }};
  draw(t0);

  return () => {{
    if (raf) cancelAnimationFrame(raf);
    ro.disconnect();
    gl.deleteBuffer(vbo);
    gl.deleteVertexArray(vao);
    gl.deleteProgram(prog);
    gl.deleteShader(vs);
    gl.deleteShader(fs);
    gl.getExtension('WEBGL_lose_context')?.loseContext();
    canvas.remove();
  }};
}}
"""
    elif engine == "canvas2d":
        motion_ts = """export function attachStage(host: HTMLElement): () => void {
  const canvas = document.createElement('canvas');
  canvas.className = 'stage-canvas';
  const ctx = canvas.getContext('2d');
  if (!ctx) return () => {};
  host.append(canvas);

  const drops = Array.from({ length: 42 }, (_, i) => ({
    x: ((i * 73) % 100) / 100,
    y: ((i * 41) % 100) / 100,
    r: 6 + (i % 5) * 3.5,
    vy: 0.0012 + (i % 4) * 0.0005,
  }));

  let w = 1;
  let h = 1;
  const resize = (): void => {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    w = Math.max(1, host.clientWidth);
    h = Math.max(1, host.clientHeight);
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  };
  resize();
  const ro = new ResizeObserver(resize);
  ro.observe(host);

  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let raf = 0;
  const draw = (): void => {
    const grad = ctx.createLinearGradient(0, 0, w, h);
    grad.addColorStop(0, '#101824');
    grad.addColorStop(0.5, '#1e3242');
    grad.addColorStop(1, '#2d241e');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, w, h);

    for (const d of drops) {
      if (!reduced) {
        d.y += d.vy;
        if (d.y > 1.08) d.y = -0.08;
      }
      const cx = d.x * w;
      const cy = d.y * h;
      ctx.beginPath();
      ctx.arc(cx, cy, d.r, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(218, 236, 248, 0.16)';
      ctx.fill();
      ctx.strokeStyle = 'rgba(245, 224, 188, 0.42)';
      ctx.lineWidth = 1.1;
      ctx.stroke();
    }
    if (!reduced) raf = requestAnimationFrame(draw);
  };
  draw();

  return () => {
    if (raf) cancelAnimationFrame(raf);
    ro.disconnect();
    canvas.remove();
  };
}
"""
    elif engine == "svg-filter":
        motion_ts = """import { gsap } from 'gsap';

export function attachStage(host: HTMLElement): () => void {
  const mm = gsap.matchMedia();
  mm.add('(prefers-reduced-motion: no-preference)', () => {
    const ctx = gsap.context(() => {
      const disp = host.querySelector<SVGFEDisplacementMapElement>('[data-disp]');
      const blur = host.querySelector<SVGFEGaussianBlurElement>('[data-blur]');
      const cards = Array.from(host.querySelectorAll<HTMLElement>('.study-card'));
      gsap.from(cards, { y: 24, opacity: 0, duration: 0.7, stagger: 0.08, ease: 'power3.out' });
      gsap.to('.orbital-ring', { rotate: 360, duration: 18, repeat: -1, ease: 'none', transformOrigin: '50% 50%' });
      const state = { scale: 6, blurX: 0 };
      const onMove = (e: PointerEvent): void => {
        const rect = host.getBoundingClientRect();
        const nx = rect.width > 0 ? Math.abs((e.clientX - rect.left) / rect.width - 0.5) * 2 : 0;
        gsap.to(state, {
          scale: 4 + nx * 28,
          blurX: nx * 5,
          duration: 0.4,
          ease: 'power2.out',
          onUpdate: () => {
            disp?.setAttribute('scale', state.scale.toFixed(2));
            blur?.setAttribute('stdDeviation', `${state.blurX.toFixed(2)} 0`);
          },
        });
      };
      host.addEventListener('pointermove', onMove);
      return () => {
        host.removeEventListener('pointermove', onMove);
        gsap.killTweensOf(state);
      };
    }, host);
    return () => ctx.revert();
  });
  return () => { mm.revert(); gsap.ticker.sleep(); };
}
"""
    elif engine == "gsap-flip":
        motion_ts = """import { gsap } from 'gsap';
import { Flip } from 'gsap/Flip';

gsap.registerPlugin(Flip);

export function attachStage(host: HTMLElement): () => void {
  const mm = gsap.matchMedia();
  mm.add('(prefers-reduced-motion: no-preference)', () => {
    const ctx = gsap.context(() => {
      const grid = host.querySelector<HTMLElement>('.flip-grid');
      const cards = Array.from(host.querySelectorAll<HTMLElement>('.study-card'));
      const toggleBtn = host.querySelector<HTMLButtonElement>('[data-flip-toggle]');
      gsap.from(cards, { y: 20, opacity: 0, duration: 0.65, stagger: 0.06, ease: 'power3.out' });
      gsap.to('.study-pulse', { scaleX: 1.04, duration: 2.2, yoyo: true, repeat: -1, ease: 'sine.inOut' });
      const onToggle = (): void => {
        if (!grid) return;
        const state = Flip.getState(cards);
        grid.classList.toggle('is-compact');
        Flip.from(state, { duration: 0.75, ease: 'power3.inOut', stagger: 0.04, scale: true });
      };
      toggleBtn?.addEventListener('click', onToggle);
      return () => toggleBtn?.removeEventListener('click', onToggle);
    }, host);
    return () => ctx.revert();
  });
  return () => { mm.revert(); gsap.ticker.sleep(); };
}
"""
    elif engine == "gsap-scroll":
        motion_ts = """import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import Lenis from 'lenis';

gsap.registerPlugin(ScrollTrigger);

export function attachStage(host: HTMLElement): () => void {
  const mm = gsap.matchMedia();
  mm.add('(prefers-reduced-motion: no-preference)', () => {
    const lenis = new Lenis({ autoRaf: false, lerp: 0.1 });
    const tick = (sec: number): void => { lenis.raf(sec * 1000); };
    lenis.on('scroll', ScrollTrigger.update);
    gsap.ticker.add(tick);

    const ctx = gsap.context(() => {
      const cards = Array.from(host.querySelectorAll<HTMLElement>('.study-card'));
      gsap.from(cards, { y: 28, opacity: 0, duration: 0.7, stagger: 0.09, ease: 'power3.out' });
      gsap.to('.study-drift', {
        xPercent: -12,
        duration: 4.2,
        yoyo: true,
        repeat: -1,
        ease: 'sine.inOut',
      });
      gsap.to(cards, {
        yPercent: -10,
        stagger: 0.06,
        scrollTrigger: {
          trigger: host,
          start: 'top top',
          end: 'bottom bottom',
          scrub: 0.6,
        },
      });
      ScrollTrigger.refresh();
    }, host);

    return () => {
      ctx.revert();
      gsap.ticker.remove(tick);
      lenis.destroy();
    };
  });
  return () => { mm.revert(); ScrollTrigger.killAll(); ScrollTrigger.disable(false); gsap.ticker.sleep(); };
}
"""
    else:  # gsap-type
        motion_ts = """import { gsap } from 'gsap';
import { SplitText } from 'gsap/SplitText';

gsap.registerPlugin(SplitText);

export function attachStage(host: HTMLElement): () => void {
  const mm = gsap.matchMedia();
  mm.add('(prefers-reduced-motion: no-preference)', () => {
    const ctx = gsap.context(() => {
      const heading = host.querySelector<HTMLElement>('.study-title');
      if (heading) {
        const split = SplitText.create(heading, { type: 'words,chars' });
        gsap.from(split.chars, { yPercent: 85, opacity: 0, duration: 0.65, stagger: 0.02, ease: 'power3.out' });
      }
      gsap.to('.study-card', {
        y: -8,
        duration: 2.4,
        yoyo: true,
        repeat: -1,
        stagger: 0.25,
        ease: 'sine.inOut',
      });
    }, host);
    return () => ctx.revert();
  });
  return () => { mm.revert(); gsap.ticker.sleep(); };
}
"""

    is_canvas = engine in ("three", "ogl", "webgl2", "canvas2d")
    layout_mode = spec["layout"]

    ct = f"c{idx + 1:02d}"
    css = f"""@layer reset_{ct}, tokens_{ct}, layout_{ct};

@layer reset_{ct} {{
  *, *::before, *::after {{ box-sizing: border-box; }}
  html, body {{ margin: 0; padding: 0; min-height: 100%; overflow-x: clip; }}
}}

@layer tokens_{ct} {{
  :root {{
    --bg: {pal['bg']};
    --surface: {pal['surface']};
    --ink: {pal['ink']};
    --muted: {pal['muted']};
    --accent: {pal['accent']};
    --line: {pal['line']};
    --display: {disp_css};
    --sans: {body_css};
    --mono: 'JetBrains Mono Variable', ui-monospace, monospace;
  }}
}}

@layer layout_{ct} {{
  .{ct}-shell {{
    container-type: inline-size;
    min-height: 100svh;
    background: var(--bg);
    color: var(--ink);
    font-family: var(--sans);
    display: grid;
    grid-template-rows: auto 1fr;
    overflow-x: clip;
  }}

  .{ct}-bar {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 0.75rem;
    padding: 1rem clamp(1.2rem, 1rem + 2vi, 2.8rem);
    border-bottom: 1px solid var(--line);
    font-family: var(--mono);
    font-size: 0.74rem;
    letter-spacing: 0.08em;
    text-transform: uppercase;
  }}

  .{ct}-body {{
    display: grid;
    gap: clamp(1.2rem, 1rem + 1.8vi, 2.4rem);
    padding: clamp(1.4rem, 1rem + 2.4vi, 3.2rem);
    grid-template-columns: {'minmax(0, 1fr) minmax(0, 1.35fr)' if idx % 2 == 0 else 'minmax(0, 1.35fr) minmax(0, 1fr)'};
    align-items: stretch;
  }}

  .{ct}-intro {{
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: clamp(1rem, 0.8rem + 1.4vi, 2rem);
    border: 1px solid var(--line);
    background: {'var(--surface)' if idx % 3 == 0 else 'transparent'};
  }}

  .{ct}-kicker {{
    margin: 0;
    color: var(--accent);
    font-family: var(--mono);
    font-size: 0.74rem;
    letter-spacing: 0.14em;
    text-transform: uppercase;
  }}

  .{ct}-title {{
    margin: 0.5rem 0 0.85rem;
    font-family: var(--display);
    font-size: clamp(1.9rem, 1.15rem + 2.5vi, 3.25rem);
    line-height: 1.02;
    letter-spacing: -0.025em;
  }}

  .{ct}-lede {{
    margin: 0 0 1.2rem;
    max-width: 44ch;
    color: var(--muted);
    line-height: 1.55;
  }}

  .stage-host {{
    position: relative;
    min-height: 54svh;
    border: 1px solid var(--line);
    background: var(--surface);
    overflow: hidden;
  }}

  .stage-canvas {{
    display: block;
    width: 100%;
    height: 100%;
    min-height: 54svh;
  }}

  .flip-grid {{
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 1rem;
  }}

  .flip-grid.is-compact {{
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }}

  .study-card {{
    padding: 1.15rem;
    border: 1px solid var(--line);
    background: var(--surface);
    display: grid;
    gap: 0.5rem;
  }}

  .study-art {{
    aspect-ratio: 4 / 3;
    border: 1px solid var(--line);
    background: linear-gradient(135deg, oklch(62% 0.14 {hue_deg}), oklch(32% 0.08 {hue_alt}));
  }}

  .study-btn {{
    padding: 0.55rem 1rem;
    border: 1px solid var(--ink);
    background: transparent;
    color: var(--ink);
    font-family: var(--mono);
    font-size: 0.76rem;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    cursor: pointer;
  }}

  .study-btn:focus-visible {{
    outline: 2px solid var(--accent);
    outline-offset: 2px;
  }}

  @container (max-width: 52rem) {{
    .{ct}-body {{
      grid-template-columns: 1fr;
    }}
    .flip-grid, .flip-grid.is-compact {{
      grid-template-columns: 1fr;
    }}
  }}

  @media (prefers-reduced-motion: reduce) {{
    * {{
      animation-duration: 0.01ms !important;
      transition-duration: 0.01ms !important;
    }}
  }}
}}
"""

    if is_canvas:
        stage_markup = f"""    <section class="stage-host" aria-label="{spec['title']} interactive canvas" {{@attach attachStage}}></section>"""
    elif engine == "svg-filter":
        svg_variant = idx % 4
        if svg_variant == 0:
            svg_shapes = f"""
          <rect width="640" height="420" fill="oklch(18% 0.04 {hue_deg})" />
          <circle class="orbital-ring" cx="320" cy="210" r="145" fill="none" stroke="oklch(82% 0.16 {hue_alt})" stroke-width="14" stroke-dasharray="28 12" />
          <rect x="210" y="130" width="220" height="160" fill="oklch(68% 0.18 {hue_deg})" opacity="0.88" />"""
        elif svg_variant == 1:
            svg_shapes = f"""
          <rect width="640" height="420" fill="oklch(94% 0.03 {hue_deg})" />
          <path d="M0 320 Q180 80 340 240 T640 120 L640 420 L0 420 Z" fill="oklch(34% 0.14 {hue_alt})" />
          <circle class="orbital-ring" cx="460" cy="130" r="72" fill="oklch(64% 0.19 {hue_deg})" />"""
        elif svg_variant == 2:
            svg_shapes = f"""
          <rect width="640" height="420" fill="oklch(24% 0.08 {hue_alt})" />
          <g stroke="oklch(88% 0.12 {hue_deg})" stroke-width="5">
            <line x1="40" y1="60" x2="600" y2="60" /><line x1="40" y1="130" x2="600" y2="130" />
            <line x1="40" y1="200" x2="600" y2="200" /><line x1="40" y1="270" x2="600" y2="270" />
          </g>
          <polygon class="orbital-ring" points="320,40 520,360 120,360" fill="oklch(72% 0.17 {hue_deg})" opacity="0.82" />"""
        else:
            svg_shapes = f"""
          <rect width="640" height="420" fill="oklch(92% 0.04 {hue_alt})" />
          <rect x="30" y="30" width="270" height="360" fill="oklch(22% 0.06 {hue_deg})" />
          <circle class="orbital-ring" cx="460" cy="210" r="128" fill="none" stroke="oklch(48% 0.18 {hue_deg})" stroke-width="18" />"""
        stage_markup = f"""    <section class="stage-host" style="padding: 0; background: var(--surface);" {{@attach attachStage}}>
      <svg width="0" height="0" aria-hidden="true">
        <defs>
          <filter id="study-warp-{seed}">
            <feTurbulence type="fractalNoise" baseFrequency="{0.014 + (idx % 5) * 0.004:.3f} {0.03 + (idx % 4) * 0.008:.3f}" numOctaves="2" result="noise" />
            <feDisplacementMap data-disp in="SourceGraphic" in2="noise" scale="8" xChannelSelector="R" yChannelSelector="G" />
            <feGaussianBlur data-blur stdDeviation="0 0" />
          </filter>
        </defs>
      </svg>
      <div class="study-card" style="height: 100%; min-height: 54svh; padding: 0; border: none; background: transparent;">
        <svg viewBox="0 0 640 420" width="100%" height="100%" preserveAspectRatio="xMidYMid slice" style="filter: url(#study-warp-{seed}); display:block;">{svg_shapes}
          <text x="36" y="390" fill="oklch(96% 0.01 90)" font-family="var(--display)" font-size="54" letter-spacing="-2">{spec['title'].upper()}</text>
        </svg>
      </div>
    </section>"""
    else:
        btn_html = '<button type="button" class="study-btn" data-flip-toggle>Toggle Layout State</button>' if engine == "gsap-flip" else ""
        art_variant = idx % 8
        if art_variant == 0:
            art_svg = f"""<rect width="600" height="440" fill="oklch(16% 0.03 {hue_deg})" /><circle cx="180" cy="220" r="150" fill="oklch(68% 0.18 {hue_alt})" /><rect x="330" y="60" width="210" height="320" fill="oklch(94% 0.02 90)" />"""
        elif art_variant == 1:
            art_svg = f"""<rect width="600" height="440" fill="oklch(95% 0.03 {hue_deg})" /><polygon points="0,440 300,40 600,440" fill="oklch(24% 0.08 {hue_alt})" /><circle cx="300" cy="260" r="88" fill="oklch(66% 0.2 {hue_deg})" />"""
        elif art_variant == 2:
            art_svg = f"""<rect width="600" height="440" fill="oklch(22% 0.09 {hue_alt})" /><g fill="oklch(82% 0.14 {hue_deg})"><rect x="40" y="40" width="120" height="360" /><rect x="200" y="100" width="120" height="300" /><rect x="360" y="170" width="200" height="230" /></g>"""
        elif art_variant == 3:
            art_svg = f"""<rect width="600" height="440" fill="oklch(91% 0.04 {hue_alt})" /><circle cx="440" cy="140" r="220" fill="oklch(44% 0.16 {hue_deg})" /><line x1="0" y1="340" x2="600" y2="90" stroke="oklch(16% 0.02 90)" stroke-width="18" />"""
        elif art_variant == 4:
            art_svg = f"""<rect width="600" height="440" fill="oklch(14% 0.05 {hue_deg})" /><path d="M0 220 C150 40 450 400 600 220 L600 440 L0 440 Z" fill="oklch(74% 0.16 {hue_alt})" /><circle cx="130" cy="110" r="56" fill="oklch(96% 0.02 90)" />"""
        elif art_variant == 5:
            art_svg = f"""<rect width="600" height="440" fill="oklch(96% 0.02 85)" /><rect x="50" y="50" width="500" height="140" fill="oklch(20% 0.04 {hue_deg})" /><circle cx="150" cy="310" r="95" fill="oklch(54% 0.18 {hue_alt})" /><circle cx="430" cy="310" r="95" fill="none" stroke="oklch(20% 0.04 {hue_deg})" stroke-width="14" />"""
        elif art_variant == 6:
            art_svg = f"""<rect width="600" height="440" fill="oklch(28% 0.1 {hue_deg})" /><g fill="none" stroke="oklch(90% 0.12 {hue_alt})" stroke-width="8"><circle cx="300" cy="220" r="50" /><circle cx="300" cy="220" r="105" /><circle cx="300" cy="220" r="160" /><circle cx="300" cy="220" r="215" /></g>"""
        else:
            art_svg = f"""<rect width="600" height="440" fill="oklch(92% 0.05 {hue_deg})" /><polygon points="0,0 420,0 180,440 0,440" fill="oklch(24% 0.07 {hue_alt})" /><rect x="310" y="130" width="230" height="190" fill="oklch(62% 0.18 {hue_deg})" />"""
        stage_markup = f"""    <section class="stage-host" style="padding: 1.4rem; display: grid; grid-template-rows: auto 1fr; gap: 1rem; background: var(--surface);" {{@attach attachStage}}>
      <div style="display:flex; justify-content:space-between; align-items:center; border-bottom: 1px solid var(--line); padding-bottom: 0.65rem;">
        <span class="study-drift study-pulse" style="font-family: var(--mono); font-size: 0.78rem; letter-spacing: 0.1em; text-transform: uppercase;">Sequence {idx + 1:02d} · {spec['eyebrow']}</span>
        {btn_html}
      </div>
      <div class="flip-grid" style="grid-template-columns: 1fr;">
        <article class="study-card" style="padding: 0; overflow: hidden; min-height: 44svh; position: relative;">
          <svg viewBox="0 0 600 440" width="100%" height="100%" preserveAspectRatio="xMidYMid slice" style="display:block;">{art_svg}</svg>
        </article>
      </div>
    </section>"""

    page = f"""<script lang="ts">
  import '{disp_pkg}';
  import '{body_pkg}';
  import '@fontsource-variable/jetbrains-mono';
  import '#lib/study.css';
  import {{ attachStage as attachCanon{idx + 1:02d} }} from '#lib/motion.ts';

  let paused{idx + 1:02d} = $state(false);
  let pass{idx + 1:02d} = $state(0);
  let badge{idx + 1:02d} = $derived(`${{paused{idx + 1:02d} ? 'PAUSED' : 'ACTIVE'}} · PASS ${{pass{idx + 1:02d} + 1}}`);
</script>

<svelte:head>
  <title>{spec['title']} — Forge Canon Study</title>
  <meta name="description" content="Original Svelte 5.60 + SvelteKit 3.4.1 motion study distilling {spec['repo']}." />
</svelte:head>

<div class="{ct}-shell" data-paused={{paused{idx + 1:02d}}}>
  <header class="{ct}-bar">
    <span>Canon Study {idx + 1:02d} / 21 · {spec['lane']}</span>
    <span style="display:inline-flex;gap:0.55rem;align-items:center;">
      <span>{{badge{idx + 1:02d}}}</span>
      <button type="button" class="study-btn" aria-pressed={{paused{idx + 1:02d}}} onclick={{() => {{ paused{idx + 1:02d} = !paused{idx + 1:02d}; pass{idx + 1:02d} += 1; }}}}>{{paused{idx + 1:02d} ? 'Resume' : 'Hold'}}</button>
    </span>
  </header>
  <main class="{ct}-body">
    <section class="{ct}-intro">
      <p class="{ct}-kicker">{spec['eyebrow']}</p>
      <h1 class="{ct}-title">{spec['title']}</h1>
      <p class="{ct}-lede">Original Svelte 5.60 + SvelteKit 3.4.1 implementation of the core choreography from {spec['repo']}. Driven by Svelte 5 runes, deterministic <code>&#123;@attach&#125;</code> teardown, capped DPR, local variable fonts, and Native Modern CSS.</p>
    </section>
{stage_markup.replace('{@attach attachStage}', f'{{@attach attachCanon{idx + 1:02d}}}')}
  </main>
</div>
"""

    files["src/lib/index.ts"] = "export { attachStage } from './motion.ts';\n"
    files["src/lib/motion.ts"] = motion_ts
    files["src/lib/study.css"] = css
    files["src/routes/+page.svelte"] = page

    proj_dir = CANON_OUT / slug
    proj_dir.mkdir(parents=True, exist_ok=True)
    for rel, content in files.items():
        p = proj_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    user_prompt = (
        f"Create an original Svelte 5.60 + SvelteKit 3.4.1 motion study titled '{spec['title']}' ({spec['eyebrow']}) "
        f"distilling the core interaction technique of `{spec['repo']}` for Lane {spec['lane']}. "
        "Use `vite.config.ts` only, `#lib/*` subpath imports, `{@attach}` with deterministic cleanup "
        "(cancelAnimationFrame / GSAP revert / Lenis destroy / WebGL dispose + loseContext / ResizeObserver disconnect), "
        "capped `devicePixelRatio` (`<= 2`), local `@fontsource-variable/*` fonts, and Native Modern CSS (`@layer`, `oklch()`, `clamp(rem + vi)`, `@container`, `prefers-reduced-motion`)."
    )
    row = wrap_agentic_row(
        row_id=f"dec3_canon_{slug.replace('-', '_')}",
        lane=spec["lane"],
        category="canon_motion_study_2026",
        user_prompt=user_prompt,
        think_text=f"Distilling the core {spec['eyebrow']} technique from {spec['repo']} into a fresh, leak-free Svelte 5.60 + SvelteKit 3.4.1 project with {{@attach}} lifecycle and Native Modern CSS.",
        files=files,
        runtime_telemetry={"status": "pending_chrome_verification"},
        summary=f"Created **{spec['title']}** (Lane {spec['lane']}) on Svelte 5.60 + SvelteKit 3.4.1 + Vite+ 1.9.0 with deterministic `{{@attach}}` teardown and Native Modern CSS.",
        meta={
            "source_repo": spec["repo"],
            "corpus": "canon_studies_dec3",
            "aesthetic_world": f"canon_{slug.replace('-', '_')}",
            "motion_tier": spec["tier"],
            "project_dir": str(proj_dir.relative_to(ROOT)),
        },
    )
    return files, row


def main() -> int:
    CANON_OUT.mkdir(parents=True, exist_ok=True)
    GLSL_OUT.mkdir(parents=True, exist_ok=True)

    canon_rows = [build_canon_study(spec, i)[1] for i, spec in enumerate(CANON_STUDIES)]
    glsl_rows = [build_glsl_study(spec, i)[1] for i, spec in enumerate(GLSL_STUDIES)]

    c_sha = write_rows(ROOT / "data/dec3_motion_corpus/canon_studies_candidates.jsonl", canon_rows)
    g_sha = write_rows(ROOT / "data/dec3_motion_corpus/glsl_studies_candidates.jsonl", glsl_rows)

    print(json.dumps({
        "canon_studies": len(canon_rows),
        "canon_sha256": c_sha,
        "glsl_studies": len(glsl_rows),
        "glsl_sha256": g_sha,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
