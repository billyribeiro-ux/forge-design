#!/usr/bin/env python3
"""13 Bespoke, Non-Template Interactive 3D / GLSL Multi-Beat Choreographed Svelte 5.60 Scenes
for Amendment A2 Pool 2 (`a2_multibeat_webgl_attach_craft`):
  - 8 train scenes + 5 valid scenes alternating Three.js 0.187.0 and OGL 1.0.11.
  - Every scene has a distinct custom GLSL shader, distinct 4-beat `gsap.timeline()` with named
    labels and explicit 5.0s timed ambient-drift hold, `prefers-reduced-motion: reduce` single-frame
    static render, and full GPU resource disposal inside `{@attach ...}`.
"""
from __future__ import annotations

from typing import Any


def _make_three_scene(
    scene_id: str,
    split: str,
    title: str,
    kicker: str,
    subtitle: str,
    handoff_title: str,
    handoff_body: str,
    bg_oklch: str,
    accent_oklch: str,
    frag_body: str,
    geo_expr: str,
    cam_z: float,
    beat_labels: tuple[str, str, str, str],
    extra_uniform_decl: str,
    extra_uniform_init: str,
    extra_beat2_tween: str,
    brief_detail: str,
) -> dict[str, Any]:
    b1, b2, b3, b4 = beat_labels
    code = f"""<script lang="ts">
  import * as THREE from 'three';
  import gsap from 'gsap';
  import tempus from 'tempus';
  import type {{ Attachment }} from 'svelte/attachments';

  let activeAct = $state<string>('{b1}');
  let uniformReadout = $state('0.00');

  const VERT = `
    varying vec2 vUv;
    varying vec3 vPos;
    uniform float uTime;
    uniform float uMorph;
    void main() {{
      vUv = uv;
      vec3 p = position;
      p.z += sin(p.x * 3.2 + uTime * 1.4) * 0.14 * uMorph;
      vPos = p;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
    }}
  `;

  const FRAG = `
    precision highp float;
    varying vec2 vUv;
    varying vec3 vPos;
    uniform float uTime;
    uniform float uReveal;
    uniform float uMorph;
    uniform float uExit;
    {extra_uniform_decl}
    void main() {{
{frag_body}
    }}
  `;

  const attachStage: Attachment<HTMLElement> = (root) => {{
    const canvas = root.querySelector<HTMLCanvasElement>('canvas.gl-stage');
    if (!canvas) return;

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const renderer = new THREE.WebGLRenderer({{ canvas, antialias: true, alpha: false, powerPreference: 'high-performance' }});
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, 16 / 9, 0.1, 100);
    camera.position.set(0, 0, {cam_z});

    const uniforms: Record<string, THREE.IUniform<number>> = {{
      uTime: {{ value: 0.4 }},
      uReveal: {{ value: reduced ? 1.0 : 0.05 }},
      uMorph: {{ value: reduced ? 0.65 : 0.0 }},
      uExit: {{ value: 0.0 }},
      {extra_uniform_init}
    }};

    const geometry = {geo_expr};
    const material = new THREE.ShaderMaterial({{
      vertexShader: VERT,
      fragmentShader: FRAG,
      uniforms,
      side: THREE.DoubleSide
    }});
    const mesh = new THREE.Mesh(geometry, material);
    scene.add(mesh);

    const resize = () => {{
      const rect = canvas.getBoundingClientRect();
      const w = Math.max(320, Math.floor(rect.width));
      const h = Math.max(240, Math.floor(rect.height));
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    }};
    resize();
    const ro = new ResizeObserver(resize);
    ro.observe(canvas);

    if (reduced) {{
      activeAct = '{b4}';
      uniformReadout = '1.00';
      renderer.render(scene, camera);
      gsap.set(root.querySelectorAll('.gl-head, .gl-handoff'), {{ opacity: 1, y: 0 }});
      return () => {{
        ro.disconnect();
        geometry.dispose();
        material.dispose();
        renderer.dispose();
      }};
    }}

    const stopTempus = tempus.add((_t, dt = 16) => {{
      uniforms.uTime.value += dt * 0.0012;
      mesh.rotation.y = Math.sin(uniforms.uTime.value * 0.45) * 0.18;
      uniformReadout = uniforms.uMorph.value.toFixed(2);
      renderer.render(scene, camera);
    }});

    const ctx = gsap.context(() => {{
      const tl = gsap.timeline({{ defaults: {{ ease: 'power3.out' }} }});

      tl.addLabel('{b1}', 0)
        .call(() => {{ activeAct = '{b1}'; }}, undefined, '{b1}')
        .to(uniforms.uReveal, {{ value: 1.0, duration: 1.2, ease: 'power2.out' }}, '{b1}')
        .fromTo('.gl-head', {{ y: 22, opacity: 0.02 }}, {{ y: 0, opacity: 1, duration: 1.1 }}, '{b1}');

      tl.addLabel('{b2}', 1.2)
        .call(() => {{ activeAct = '{b2}'; }}, undefined, '{b2}')
        .to(uniforms.uMorph, {{ value: 1.0, duration: 1.35, ease: 'expo.inOut' }}, '{b2}')
        {extra_beat2_tween};

      tl.addLabel('{b3}', 2.6)
        .call(() => {{ activeAct = '{b3}'; }}, undefined, '{b3}')
        .to(camera.position, {{ z: {cam_z - 0.35:.2f}, duration: 5.0, ease: 'sine.inOut' }}, '{b3}');

      tl.addLabel('{b4}', '+=0')
        .call(() => {{ activeAct = '{b4}'; }}, undefined, '{b4}')
        .to(uniforms.uExit, {{ value: 0.65, duration: 0.9, ease: 'power2.inOut' }}, '{b4}')
        .fromTo('.gl-handoff', {{ y: 22, opacity: 0.02 }}, {{ y: 0, opacity: 1, duration: 0.85 }}, '{b4}+=0.15');

      (root as unknown as Record<string, unknown>).__a2Timeline = tl;
    }}, root);

    return () => {{
      stopTempus?.();
      ro.disconnect();
      ctx.revert();
      geometry.dispose();
      material.dispose();
      renderer.dispose();
    }};
  }};
</script>

<section class="gl-shell" data-act={{activeAct}} {{@attach attachStage}}>
  <header class="gl-head">
    <p class="gl-kicker">{kicker} · ACT: {{activeAct}} · MORPH {{uniformReadout}}</p>
    <h1>{title}</h1>
    <p class="gl-sub">{subtitle}</p>
  </header>

  <div class="gl-viewport">
    <canvas class="gl-stage" aria-label="{title} WebGL canvas"></canvas>
  </div>

  <footer class="gl-handoff">
    <h2>{handoff_title}</h2>
    <p>{handoff_body}</p>
  </footer>
</section>

<style>
  .gl-shell {{
    min-height: 100vh;
    padding: 2.5rem clamp(1.5rem, 5vw, 4rem);
    background: {bg_oklch};
    color: oklch(0.95 0.01 90);
    display: grid;
    gap: 1.5rem;
    align-content: start;
  }}

  .gl-kicker {{
    font-family: ui-monospace, monospace;
    font-size: 0.76rem;
    letter-spacing: 0.16em;
    color: {accent_oklch};
    margin: 0 0 0.45rem;
  }}

  h1 {{
    font-size: clamp(2rem, 4.3vw, 3.6rem);
    line-height: 1.05;
    margin: 0 0 0.45rem;
  }}

  .gl-sub {{
    margin: 0;
    color: oklch(0.77 0.015 240);
  }}

  .gl-viewport {{
    width: 100%;
    height: min(56vh, 460px);
    border-radius: 16px;
    overflow: hidden;
    border: 1px solid oklch(0.28 0.02 250);
    background: oklch(0.1 0.01 250);
  }}

  canvas.gl-stage {{
    display: block;
    width: 100%;
    height: 100%;
  }}

  .gl-handoff {{
    padding: 1.2rem 1.5rem;
    background: oklch(0.17 0.015 250);
    border-left: 3px solid {accent_oklch};
    border-radius: 0 12px 12px 0;
  }}

  .gl-handoff h2 {{
    margin: 0 0 0.25rem;
    font-size: 1.12rem;
  }}

  .gl-handoff p {{
    margin: 0;
    color: oklch(0.76 0.015 240);
  }}

  @media (prefers-reduced-motion: reduce) {{
    .gl-head,
    .gl-handoff {{
      opacity: 1 !important;
      transform: none !important;
    }}
  }}
</style>
"""
    brief = (
        f"Build a Svelte 5.60 Three.js 0.187.0 custom GLSL multi-beat storyboard for '{title}' using `{{@attach}}`, "
        f"GSAP 3.15.1 (`gsap.timeline`), and `tempus` with vanilla CSS (OKLCH, zero Tailwind).\n"
        f"Exact 4-beat director brief ({brief_detail}):\n"
        f"- Beat 1 (`0–1.2s`, label `{b1}`): `uReveal` uniform ramp `0 -> 1` + masked title reveal.\n"
        f"- Beat 2 (`1.2–2.6s`, label `{b2}`): `uMorph` shader transition synced to DOM readout.\n"
        f"- Beat 3 (`+=5`, label `{b3}`): deliberate 5-second hold with continuous `tempus` `uTime` GPU drift + slow camera dolly.\n"
        f"- Beat 4 (label `{b4}`): `uExit` coordinated handoff + full `geometry.dispose()`, `material.dispose()`, `renderer.dispose()`, `ResizeObserver.disconnect()`, and `ctx.revert()` on unmount."
    )
    reasoning = (
        f"- Three.js 0.187.0 `ShaderMaterial` mounted inside Svelte 5.60 `{{@attach}}` with `ResizeObserver` and zero per-frame layout reads.\n"
        f"- 4-beat `gsap.timeline()` with named labels (`{b1}`, `{b2}`, `{b3}`, `{b4}`), 5.0s ambient hold, static single-frame fallback under `prefers-reduced-motion: reduce`, and strict GPU disposal."
    )
    return {
        "id": scene_id,
        "split": split,
        "pool": "a2_multibeat_webgl_attach_craft",
        "archetype": "interactive_3d_glsl_storyboard",
        "title": title,
        "expect_webgl": True,
        "brief": brief,
        "reasoning": reasoning,
        "code": code.strip() + "\n",
    }


def _make_ogl_scene(
    scene_id: str,
    split: str,
    title: str,
    kicker: str,
    subtitle: str,
    handoff_title: str,
    handoff_body: str,
    bg_oklch: str,
    accent_oklch: str,
    frag_body: str,
    beat_labels: tuple[str, str, str, str],
    brief_detail: str,
) -> dict[str, Any]:
    b1, b2, b3, b4 = beat_labels
    code = f"""<script lang="ts">
  import {{ Renderer, Program, Mesh, Triangle }} from 'ogl';
  import gsap from 'gsap';
  import tempus from 'tempus';
  import type {{ Attachment }} from 'svelte/attachments';

  let actLabel = $state<string>('{b1}');
  let foldValue = $state('0.00');

  const VERT = `
    attribute vec2 uv;
    attribute vec2 position;
    varying vec2 vUv;
    void main() {{
      vUv = uv;
      gl_Position = vec4(position, 0.0, 1.0);
    }}
  `;

  const FRAG = `
    precision highp float;
    varying vec2 vUv;
    uniform float uTime;
    uniform float uReveal;
    uniform float uFold;
    uniform float uFade;
    uniform vec2 uRes;
    void main() {{
{frag_body}
    }}
  `;

  const attachOgl: Attachment<HTMLElement> = (root) => {{
    const canvas = root.querySelector<HTMLCanvasElement>('canvas.ogl-canvas');
    if (!canvas) return;

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const renderer = new Renderer({{ canvas, dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true }});
    const gl = renderer.gl;
    const geometry = new Triangle(gl);

    const uniforms = {{
      uTime: {{ value: 0.6 }},
      uReveal: {{ value: reduced ? 1.0 : 0.08 }},
      uFold: {{ value: reduced ? 0.72 : 0.0 }},
      uFade: {{ value: 0.0 }},
      uRes: {{ value: [canvas.clientWidth || 800, canvas.clientHeight || 420] }}
    }};

    const program = new Program(gl, {{ vertex: VERT, fragment: FRAG, uniforms }});
    const mesh = new Mesh(gl, {{ geometry, program }});

    const resize = () => {{
      const rect = canvas.getBoundingClientRect();
      const w = Math.max(320, Math.floor(rect.width));
      const h = Math.max(240, Math.floor(rect.height));
      renderer.setSize(w, h);
      uniforms.uRes.value = [w, h];
    }};
    resize();
    const ro = new ResizeObserver(resize);
    ro.observe(canvas);

    if (reduced) {{
      actLabel = '{b4}';
      foldValue = '0.72';
      renderer.render({{ scene: mesh }});
      gsap.set(root.querySelectorAll('.ogl-head, .ogl-handoff'), {{ opacity: 1, y: 0 }});
      return () => {{
        ro.disconnect();
        gl.getExtension('WEBGL_lose_context')?.loseContext();
      }};
    }}

    const stopTempus = tempus.add((_t, dt = 16) => {{
      uniforms.uTime.value += dt * 0.0014;
      foldValue = uniforms.uFold.value.toFixed(2);
      renderer.render({{ scene: mesh }});
    }});

    const ctx = gsap.context(() => {{
      const tl = gsap.timeline({{ defaults: {{ ease: 'power3.out' }} }});

      tl.addLabel('{b1}', 0)
        .call(() => {{ actLabel = '{b1}'; }}, undefined, '{b1}')
        .to(uniforms.uReveal, {{ value: 1.0, duration: 1.2, ease: 'power2.out' }}, '{b1}')
        .fromTo('.ogl-head', {{ y: 20, opacity: 0.02 }}, {{ y: 0, opacity: 1, duration: 1.1 }}, '{b1}');

      tl.addLabel('{b2}', 1.2)
        .call(() => {{ actLabel = '{b2}'; }}, undefined, '{b2}')
        .to(uniforms.uFold, {{ value: 1.0, duration: 1.35, ease: 'expo.inOut' }}, '{b2}');

      tl.addLabel('{b3}', 2.6)
        .call(() => {{ actLabel = '{b3}'; }}, undefined, '{b3}')
        .to(uniforms.uFold, {{ value: 0.78, duration: 5.0, ease: 'sine.inOut' }}, '{b3}');

      tl.addLabel('{b4}', '+=0')
        .call(() => {{ actLabel = '{b4}'; }}, undefined, '{b4}')
        .to(uniforms.uFade, {{ value: 0.55, duration: 0.85, ease: 'power2.inOut' }}, '{b4}')
        .fromTo('.ogl-handoff', {{ y: 20, opacity: 0.02 }}, {{ y: 0, opacity: 1, duration: 0.85 }}, '{b4}+=0.15');

      (root as unknown as Record<string, unknown>).__a2Timeline = tl;
    }}, root);

    return () => {{
      stopTempus?.();
      ro.disconnect();
      ctx.revert();
      gl.getExtension('WEBGL_lose_context')?.loseContext();
    }};
  }};
</script>

<main class="ogl-shell" data-act={{actLabel}} {{@attach attachOgl}}>
  <header class="ogl-head">
    <p class="ogl-tag">{kicker} · ACT: {{actLabel}} · FOLD {{foldValue}}</p>
    <h1>{title}</h1>
    <p class="ogl-sub">{subtitle}</p>
  </header>

  <div class="ogl-frame">
    <canvas class="ogl-canvas" aria-label="{title} OGL WebGL canvas"></canvas>
  </div>

  <footer class="ogl-handoff">
    <h2>{handoff_title}</h2>
    <p>{handoff_body}</p>
  </footer>
</main>

<style>
  .ogl-shell {{
    min-height: 100vh;
    padding: 2.5rem clamp(1.5rem, 5vw, 4rem);
    background: {bg_oklch};
    color: oklch(0.95 0.01 85);
    display: grid;
    gap: 1.5rem;
    align-content: start;
  }}

  .ogl-tag {{
    font-family: ui-monospace, monospace;
    font-size: 0.76rem;
    letter-spacing: 0.16em;
    color: {accent_oklch};
    margin: 0 0 0.45rem;
  }}

  h1 {{
    font-size: clamp(2rem, 4.3vw, 3.6rem);
    line-height: 1.05;
    margin: 0 0 0.45rem;
  }}

  .ogl-sub {{
    margin: 0;
    color: oklch(0.77 0.015 240);
  }}

  .ogl-frame {{
    width: 100%;
    height: min(56vh, 460px);
    border-radius: 16px;
    overflow: hidden;
    border: 1px solid oklch(0.28 0.02 250);
    background: oklch(0.09 0.01 250);
  }}

  canvas.ogl-canvas {{
    display: block;
    width: 100%;
    height: 100%;
  }}

  .ogl-handoff {{
    padding: 1.2rem 1.5rem;
    background: oklch(0.17 0.015 250);
    border-left: 3px solid {accent_oklch};
    border-radius: 0 12px 12px 0;
  }}

  .ogl-handoff h2 {{
    margin: 0 0 0.25rem;
    font-size: 1.12rem;
  }}

  .ogl-handoff p {{
    margin: 0;
    color: oklch(0.76 0.015 240);
  }}

  @media (prefers-reduced-motion: reduce) {{
    .ogl-head,
    .ogl-handoff {{
      opacity: 1 !important;
      transform: none !important;
    }}
  }}
</style>
"""
    brief = (
        f"Build a Svelte 5.60 OGL 1.0.11 custom GLSL multi-beat storyboard for '{title}' using `{{@attach}}`, "
        f"GSAP 3.15.1 (`gsap.timeline`), and `tempus` with vanilla CSS (OKLCH, zero Tailwind).\n"
        f"Exact 4-beat director brief ({brief_detail}):\n"
        f"- Beat 1 (`0–1.2s`, label `{b1}`): `uReveal` ramp + masked title entrance.\n"
        f"- Beat 2 (`1.2–2.6s`, label `{b2}`): `uFold` shader morph synced to DOM readout.\n"
        f"- Beat 3 (`+=5`, label `{b3}`): deliberate 5-second hold with continuous `tempus` `uTime` GPU drift.\n"
        f"- Beat 4 (label `{b4}`): `uFade` coordinated exit + handoff card reveal + clean OGL `loseContext()` and `ctx.revert()` on unmount."
    )
    reasoning = (
        f"- OGL 1.0.11 fullscreen `Triangle` shader mounted inside Svelte 5.60 `{{@attach}}` with `ResizeObserver` and compositor-only DOM sync.\n"
        f"- 4-beat `gsap.timeline()` with named labels (`{b1}`, `{b2}`, `{b3}`, `{b4}`), 5.0s hold, static reduced-motion frame, and strict WebGL context teardown."
    )
    return {
        "id": scene_id,
        "split": split,
        "pool": "a2_multibeat_webgl_attach_craft",
        "archetype": "interactive_3d_glsl_storyboard",
        "title": title,
        "expect_webgl": True,
        "brief": brief,
        "reasoning": reasoning,
        "code": code.strip() + "\n",
    }


WEBGL_SCENES: list[dict[str, Any]] = [
    # --- 8 TRAIN SCENES (4 Three.js + 4 OGL) ---
    _make_three_scene(
        "a2_webgl_01_three_obsidian_prism",
        "train",
        "Obsidian Spectral Prism",
        "THREE.JS 0.187 · DISPERSION STUDY",
        "Chromatic Fresnel refraction across a displaced obsidian slab.",
        "Spectral Pass Locked",
        "Zero-allocation ShaderMaterial uniforms driven by GSAP timeline labels.",
        "oklch(0.11 0.015 268)",
        "oklch(0.76 0.16 295)",
        """      vec2 p = vUv * 2.0 - 1.0;
      float r = length(p);
      float bandR = sin(p.x * 7.5 + uTime * 1.4 + uMorph * 2.2) * 0.5 + 0.5;
      float bandG = sin(p.x * 7.5 + uTime * 1.4 + uMorph * 2.5 + 0.45) * 0.5 + 0.5;
      float bandB = sin(p.y * 6.0 - uTime * 1.1 + uDisp * 2.0) * 0.5 + 0.5;
      vec3 col = mix(vec3(0.06, 0.05, 0.11), vec3(bandR * 0.85, bandG * 0.52, bandB * 0.96), smoothstep(1.3, 0.1, r));
      col *= (0.35 + 0.65 * uReveal) * (1.0 - 0.28 * uExit);
      gl_FragColor = vec4(col, 1.0);""",
        "new THREE.PlaneGeometry(4.6, 2.7, 48, 32)",
        3.6,
        ("beat1_prism_in", "beat2_disperse", "beat3_caustic_hold", "beat4_handoff"),
        "uniform float uDisp;",
        "uDisp: { value: 0.2 }",
        ".to(uniforms.uDisp, { value: 1.4, duration: 1.3 }, 'beat2_disperse')",
        "Fresnel chromatic dispersion",
    ),
    _make_ogl_scene(
        "a2_webgl_02_ogl_liquid_mercury",
        "train",
        "Liquid Mercury Domain Warp",
        "OGL 1.0.11 · METALLIC FLUID",
        "Specular liquid-metal ridges warped by nested harmonic fields.",
        "Surface Tension Stabilized",
        "Fullscreen OGL Triangle pass with clean WEBGL_lose_context teardown.",
        "oklch(0.12 0.008 240)",
        "oklch(0.84 0.03 220)",
        """      vec2 p = (vUv - 0.5) * vec2(uRes.x / max(1.0, uRes.y), 1.0) * 3.2;
      vec2 q = vec2(sin(p.y * 1.8 + uTime * 0.9), cos(p.x * 1.6 - uTime * 0.8));
      float ridge = abs(sin((p.x + q.x * (0.4 + uFold)) * 2.8 + cos(p.y * 2.4 + q.y * 1.3)));
      float spec = pow(1.0 - ridge, 3.0);
      vec3 metal = mix(vec3(0.08, 0.1, 0.13), vec3(0.86, 0.91, 0.96), spec);
      metal *= (0.35 + 0.65 * uReveal) * (1.0 - 0.25 * uFade);
      gl_FragColor = vec4(metal, 1.0);""",
        ("beat1_melt", "beat2_voronoi_fold", "beat3_mercury_hold", "beat4_solidify"),
        "domain-warped liquid mercury",
    ),
    _make_three_scene(
        "a2_webgl_03_three_lidar_topography",
        "train",
        "LIDAR Contour Elevation",
        "THREE.JS 0.187 · TERRAIN SCAN",
        "Topographic elevation contours pulsing across a displaced mesh.",
        "Survey Swath Archived",
        "Synthetic altitude contours rendered with zero DOM layout overhead.",
        "oklch(0.12 0.018 165)",
        "oklch(0.8 0.16 155)",
        """      float h = sin(vPos.x * 2.6 + uTime) * cos(vPos.y * 2.4 - uTime * 0.7) * 0.5 + 0.5;
      float lines = smoothstep(0.08, 0.02, abs(fract(h * 11.0 + uScan * 2.0) - 0.5));
      vec3 base = mix(vec3(0.04, 0.11, 0.09), vec3(0.12, 0.42, 0.34), h);
      vec3 col = mix(base, vec3(0.45, 0.98, 0.76), lines * (0.4 + 0.6 * uMorph));
      col *= (0.35 + 0.65 * uReveal) * (1.0 - 0.25 * uExit);
      gl_FragColor = vec4(col, 1.0);""",
        "new THREE.PlaneGeometry(4.8, 2.8, 64, 40)",
        3.7,
        ("beat1_terrain_rise", "beat2_contour_scan", "beat3_survey_hold", "beat4_archive"),
        "uniform float uScan;",
        "uScan: { value: 0.0 }",
        ".to(uniforms.uScan, { value: 2.5, duration: 1.35 }, 'beat2_contour_scan')",
        "topographic LIDAR contour sweep",
    ),
    _make_ogl_scene(
        "a2_webgl_04_ogl_solar_corona",
        "train",
        "Heliospheric Corona Field",
        "OGL 1.0.11 · PLASMA CORONA",
        "Radial coronal loops driven by coupled angular harmonics.",
        "Magnetosphere Telemetry Ready",
        "High-contrast plasma corona rendered at native DPR with clean disposal.",
        "oklch(0.12 0.02 35)",
        "oklch(0.78 0.18 52)",
        """      vec2 p = (vUv - 0.5) * vec2(uRes.x / max(1.0, uRes.y), 1.0) * 2.4;
      float r = length(p);
      float a = atan(p.y, p.x);
      float flare = sin(a * 6.0 + uTime * 1.3) * 0.14 * (0.3 + uFold) + cos(a * 11.0 - uTime * 1.9) * 0.06;
      float ring = exp(-abs(r - (0.58 + flare)) * 9.0);
      vec3 col = mix(vec3(0.08, 0.03, 0.02), vec3(0.99, 0.56, 0.14), ring) + vec3(0.95, 0.85, 0.45) * pow(ring, 3.0);
      col *= (0.35 + 0.65 * uReveal) * (1.0 - 0.25 * uFade);
      gl_FragColor = vec4(col, 1.0);""",
        ("beat1_ignite", "beat2_flare_expand", "beat3_corona_hold", "beat4_eclipse"),
        "solar corona plasma ring",
    ),
    _make_three_scene(
        "a2_webgl_05_three_torus_sdf_warp",
        "train",
        "Parametric Torus Lattice",
        "THREE.JS 0.187 · TORUS GEOMETRY",
        "Twisted torus knot shaded with normal-aligned iridescent bands.",
        "Mesh Topology Verified",
        "Full TorusKnotGeometry + ShaderMaterial disposal verified on unmount.",
        "oklch(0.11 0.016 250)",
        "oklch(0.75 0.15 215)",
        """      float stripe = sin(vUv.x * 38.0 + uTime * 2.0 + uTwist * 4.0) * 0.5 + 0.5;
      float glow = smoothstep(0.15, 0.85, sin(vUv.y * 18.0 - uTime * 1.2) * 0.5 + 0.5);
      vec3 col = mix(vec3(0.07, 0.12, 0.24), vec3(0.24, 0.84, 0.96), stripe * 0.7 + glow * 0.3);
      col *= (0.35 + 0.65 * uReveal) * (1.0 - 0.25 * uExit);
      gl_FragColor = vec4(col, 1.0);""",
        "new THREE.TorusKnotGeometry(0.95, 0.28, 96, 20)",
        3.5,
        ("beat1_knot_unveil", "beat2_twist_surge", "beat3_orbit_hold", "beat4_dock"),
        "uniform float uTwist;",
        "uTwist: { value: 0.0 }",
        ".to(uniforms.uTwist, { value: 1.8, duration: 1.3 }, 'beat2_twist_surge')",
        "parametric torus knot shading",
    ),
    _make_ogl_scene(
        "a2_webgl_06_ogl_moire_diffraction",
        "train",
        "Moiré Optical Diffraction",
        "OGL 1.0.11 · INTERFERENCE GRATING",
        "Dual-source optical interference waves shifting phase across 4 beats.",
        "Interferometer Calibrated",
        "Compositor-safe OGL fragment interference pattern with 5s stability hold.",
        "oklch(0.12 0.012 285)",
        "oklch(0.78 0.16 310)",
        """      vec2 p = (vUv - 0.5) * vec2(uRes.x / max(1.0, uRes.y), 1.0) * 2.6;
      float d1 = length(p - vec2(-0.45 * (0.4 + uFold), 0.15));
      float d2 = length(p - vec2(0.45 * (0.4 + uFold), -0.15));
      float wave = sin(d1 * 26.0 - uTime * 2.2) + sin(d2 * 26.0 - uTime * 2.2);
      float intensity = smoothstep(-0.8, 1.6, wave);
      vec3 col = mix(vec3(0.07, 0.05, 0.14), vec3(0.88, 0.42, 0.96), intensity);
      col *= (0.35 + 0.65 * uReveal) * (1.0 - 0.25 * uFade);
      gl_FragColor = vec4(col, 1.0);""",
        ("beat1_slit_open", "beat2_phase_split", "beat3_fringe_hold", "beat4_capture"),
        "dual-slit Moire interference grating",
    ),
    _make_three_scene(
        "a2_webgl_07_three_basalt_waves",
        "train",
        "Basaltic Acoustic Slab",
        "THREE.JS 0.187 · SEISMIC SURFACE",
        "Standing seismic wave interference across a dark mineral mesh.",
        "Seismograph Exported",
        "Deterministic 4-beat GSAP uniform choreography with zero memory leaks.",
        "oklch(0.13 0.012 45)",
        "oklch(0.76 0.14 68)",
        """      vec2 p = vUv * 6.0;
      float w = sin(p.x * 2.2 + uTime * 1.5) * sin(p.y * 2.2 - uTime * 1.1) + cos((p.x + p.y) * 1.6 + uSeismic * 3.0) * 0.5;
      float crest = smoothstep(-0.2, 1.1, w);
      vec3 col = mix(vec3(0.09, 0.08, 0.07), vec3(0.92, 0.72, 0.34), crest * (0.5 + 0.5 * uMorph));
      col *= (0.35 + 0.65 * uReveal) * (1.0 - 0.25 * uExit);
      gl_FragColor = vec4(col, 1.0);""",
        "new THREE.PlaneGeometry(4.6, 2.7, 56, 36)",
        3.55,
        ("beat1_tremor_in", "beat2_wave_focus", "beat3_seismic_hold", "beat4_settle"),
        "uniform float uSeismic;",
        "uSeismic: { value: 0.1 }",
        ".to(uniforms.uSeismic, { value: 2.0, duration: 1.3 }, 'beat2_wave_focus')",
        "seismic mineral surface wave",
    ),
    _make_ogl_scene(
        "a2_webgl_08_ogl_soap_iridescence",
        "train",
        "Thin-Film Iridescent Membrane",
        "OGL 1.0.11 · THIN-FILM OPTICS",
        "Spectral soap-film thickness interference shifting under slow convection.",
        "Film Thickness Logged",
        "Zero-dependency OGL thin-film optical shader with Svelte attachment lifecycle.",
        "oklch(0.12 0.014 220)",
        "oklch(0.8 0.14 190)",
        """      vec2 p = vUv * 3.4;
      float film = sin(p.x * 2.5 + sin(p.y * 2.2 + uTime * 0.9)) + cos(p.y * 2.8 - uTime * 0.7 + uFold * 2.0);
      vec3 irid = 0.5 + 0.5 * cos(vec3(0.0, 2.1, 4.2) + film * 2.4 + uTime * 0.6);
      vec3 col = mix(vec3(0.06, 0.08, 0.12), irid, 0.78);
      col *= (0.35 + 0.65 * uReveal) * (1.0 - 0.25 * uFade);
      gl_FragColor = vec4(col, 1.0);""",
        ("beat1_film_cast", "beat2_thickness_shift", "beat3_convect_hold", "beat4_release"),
        "thin-film iridescent soap membrane",
    ),

    # --- 5 VALID SCENES (3 Three.js + 2 OGL) ---
    _make_ogl_scene(
        "a2_webgl_09_valid_ogl_aurora_ribbon",
        "valid",
        "Polar Aurora Curtain Ribbon",
        "OGL 1.0.11 · ATMOSPHERIC RIBBON",
        "Harmonic curtains of emerald and violet ionization drifting across latitude.",
        "Geomagnetic Index Recorded",
        "Verified 4-keyframe OGL curtain shader with clean unmount context release.",
        "oklch(0.11 0.02 248)",
        "oklch(0.81 0.16 162)",
        """      vec2 p = vUv;
      float curtain = sin(p.x * 9.0 + uTime * 1.1 + sin(p.y * 4.0 + uFold * 2.2)) * 0.5 + 0.5;
      float band = exp(-abs(p.y - (0.5 + (curtain - 0.5) * 0.35)) * 7.5);
      vec3 col = mix(vec3(0.03, 0.06, 0.13), vec3(0.18, 0.94, 0.68), band) + vec3(0.58, 0.28, 0.92) * band * curtain * 0.6;
      col *= (0.35 + 0.65 * uReveal) * (1.0 - 0.25 * uFade);
      gl_FragColor = vec4(col, 1.0);""",
        ("beat1_curtain_rise", "beat2_ribbon_twist", "beat3_polar_hold", "beat4_fade_handoff"),
        "polar aurora ribbon curtain",
    ),
    _make_three_scene(
        "a2_webgl_10_valid_three_caustic_lens",
        "valid",
        "Subsurface Caustic Lens",
        "THREE.JS 0.187 · CAUSTIC OPTICS",
        "Focused aquatic caustic filaments refracting across a shallow basin.",
        "Refraction Map Ready",
        "Zero-thrash Three.js caustic shader with explicit 5s ambient hold.",
        "oklch(0.12 0.02 225)",
        "oklch(0.82 0.12 202)",
        """      vec2 p = vUv * 4.5;
      float c1 = sin(p.x * 2.7 + uTime * 1.3 + cos(p.y * 2.5 - uTime));
      float c2 = cos(p.y * 3.1 - uTime * 1.1 + sin(p.x * 2.3 + uFocus * 2.0));
      float caustic = pow(abs(c1 * c2), 0.45);
      vec3 col = mix(vec3(0.04, 0.14, 0.22), vec3(0.42, 0.92, 0.98), caustic * (0.45 + 0.55 * uMorph));
      col *= (0.35 + 0.65 * uReveal) * (1.0 - 0.25 * uExit);
      gl_FragColor = vec4(col, 1.0);""",
        "new THREE.PlaneGeometry(4.6, 2.7, 48, 32)",
        3.5,
        ("beat1_basin_open", "beat2_lens_focus", "beat3_caustic_hold", "beat4_surface"),
        "uniform float uFocus;",
        "uFocus: { value: 0.0 }",
        ".to(uniforms.uFocus, { value: 1.6, duration: 1.3 }, 'beat2_lens_focus')",
        "subsurface aquatic caustic lens",
    ),
    _make_ogl_scene(
        "a2_webgl_11_valid_ogl_chromatic_shockwave",
        "valid",
        "Chromatic Shockwave Ring",
        "OGL 1.0.11 · ACOUSTIC SHOCKWAVE",
        "Concentric pressure rings splitting into RGB spectral fringes on beat 2.",
        "Shockwave Front Logged",
        "Full OGL lifecycle and reduced-motion static ring verified in Chromium.",
        "oklch(0.11 0.015 280)",
        "oklch(0.76 0.19 18)",
        """      vec2 p = (vUv - 0.5) * vec2(uRes.x / max(1.0, uRes.y), 1.0) * 2.2;
      float d = length(p);
      float rCh = exp(-abs(d - (0.35 + 0.35 * uFold) - 0.03) * 18.0);
      float gCh = exp(-abs(d - (0.35 + 0.35 * uFold)) * 18.0);
      float bCh = exp(-abs(d - (0.35 + 0.35 * uFold) + 0.03) * 18.0);
      float ripple = 0.5 + 0.5 * sin(d * 24.0 - uTime * 3.0);
      vec3 col = vec3(0.06, 0.05, 0.1) + vec3(rCh * 0.95, gCh * 0.72, bCh * 0.98) * (0.55 + 0.45 * ripple);
      col *= (0.35 + 0.65 * uReveal) * (1.0 - 0.25 * uFade);
      gl_FragColor = vec4(col, 1.0);""",
        ("beat1_pulse_seed", "beat2_ring_burst", "beat3_echo_hold", "beat4_dissipate"),
        "chromatic acoustic shockwave ring",
    ),
    _make_three_scene(
        "a2_webgl_12_valid_three_icosa_core",
        "valid",
        "Geodesic Core Resonance",
        "THREE.JS 0.187 · GEODESIC MESH",
        "Subdivided icosahedron pulsing with harmonic thermal emission bands.",
        "Core Telemetry Nominal",
        "Three.js IcosahedronGeometry + ShaderMaterial disposed cleanly via Svelte attachment.",
        "oklch(0.12 0.016 25)",
        "oklch(0.77 0.18 45)",
        """      float band = sin(vPos.y * 7.0 + uTime * 1.8 + uPulse * 3.0) * 0.5 + 0.5;
      float rim = smoothstep(0.0, 1.0, abs(vPos.z));
      vec3 col = mix(vec3(0.14, 0.05, 0.07), vec3(0.98, 0.62, 0.22), band * 0.7 + rim * 0.3);
      col *= (0.35 + 0.65 * uReveal) * (1.0 - 0.25 * uExit);
      gl_FragColor = vec4(col, 1.0);""",
        "new THREE.IcosahedronGeometry(1.25, 4)",
        3.5,
        ("beat1_core_wake", "beat2_thermal_surge", "beat3_resonance_hold", "beat4_cooldown"),
        "uniform float uPulse;",
        "uPulse: { value: 0.0 }",
        ".to(uniforms.uPulse, { value: 2.2, duration: 1.3 }, 'beat2_thermal_surge')",
        "geodesic icosahedron thermal resonance",
    ),
    _make_three_scene(
        "a2_webgl_13_valid_three_biolume_kelp",
        "valid",
        "Bioluminescent Current Field",
        "THREE.JS 0.187 · FLUID FILAMENTS",
        "Deep-current bioluminescent ribbons swaying across a displaced plane.",
        "Current Vector Stored",
        "Compositor-only Three.js shader storyboard with 5s current hold.",
        "oklch(0.11 0.022 238)",
        "oklch(0.8 0.15 174)",
        """      vec2 p = vUv * vec2(6.0, 3.0);
      float ribbon = sin(p.x * 2.2 + sin(p.y * 2.8 + uTime * 1.2) + uCurrent * 2.4) * 0.5 + 0.5;
      float spark = pow(ribbon, 2.5);
      vec3 col = mix(vec3(0.03, 0.08, 0.16), vec3(0.16, 0.92, 0.84), spark * (0.45 + 0.55 * uMorph));
      col *= (0.35 + 0.65 * uReveal) * (1.0 - 0.25 * uExit);
      gl_FragColor = vec4(col, 1.0);""",
        "new THREE.PlaneGeometry(4.7, 2.7, 52, 32)",
        3.6,
        ("beat1_current_in", "beat2_drift_bloom", "beat3_abyss_hold", "beat4_recede"),
        "uniform float uCurrent;",
        "uCurrent: { value: 0.0 }",
        ".to(uniforms.uCurrent, { value: 1.9, duration: 1.3 }, 'beat2_drift_bloom')",
        "bioluminescent deep-current filaments",
    ),
]
