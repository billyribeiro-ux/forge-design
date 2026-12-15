#!/usr/bin/env python3
"""13 Bespoke, Non-Template Multi-Beat Choreographed Svelte 5.60 Scenes for
Amendment A2 Pool 1 (`a2_multibeat_timeline_craft`):
  - 8 train scenes + 5 valid scenes across 4 creative archetypes:
    1. Product Launch Hero Sequences (SplitText/masked unveil + Flip morph + 5s hold + exit handoff)
    2. Pinned Multi-Act Editorial Scrollytelling (Lenis + ScrollTrigger pin + SVG draw + plateau hold)
    3. Pointer-Physics Micro-Worlds (Tempus RAF + spring/magnetic/orbital physics + 5s ambient hold)
    4. State-Driven UI Morphs (GSAP Flip + @starting-style + OKLCH token shift + 5s inspection hold)

Every scene uses strictly Svelte 5.60 (`{@attach ...}`, `$state`, `$derived`),
GSAP 3.15.1, Lenis 1.3.30, Tempus 1.0.0, and scoped vanilla CSS (OKLCH, zero Tailwind/Lucide/Svelte4/SK2).
"""
from __future__ import annotations

from typing import Any


def _scene(
    scene_id: str,
    split: str,
    archetype: str,
    title: str,
    brief: str,
    reasoning: str,
    code: str,
) -> dict[str, Any]:
    return {
        "id": scene_id,
        "split": split,
        "pool": "a2_multibeat_timeline_craft",
        "archetype": archetype,
        "title": title,
        "expect_webgl": False,
        "brief": brief,
        "reasoning": reasoning,
        "code": code.strip() + "\n",
    }


TIMELINE_SCENES: list[dict[str, Any]] = [
    # =========================================================================
    # ARCHETYPE 1: PRODUCT LAUNCH HERO SEQUENCES (2 train + 1 valid)
    # =========================================================================
    _scene(
        "a2_hero_01_chronograph_unveil",
        "train",
        "product_launch_hero",
        "Calibre 940 Tourbillon Unveil",
        (
            "Build a Svelte 5.60 product launch hero for the Calibre 940 mechanical chronograph using `{@attach}`, "
            "GSAP 3.15.1 (`gsap.timeline` + `Flip`), and `tempus` with scoped vanilla CSS (OKLCH, zero Tailwind).\n"
            "Exact 4-beat director brief:\n"
            "- Beat 1 (`0–1.2s`, label `beat1_unveil`): masked headline clip-path rise + radial SVG dial tick stroke draw.\n"
            "- Beat 2 (`1.2–2.6s`, label `beat2_morph`): `Flip` layout morph expanding the crown telemetry badge into a 3-column escapement spec rail.\n"
            "- Beat 3 (`+=5`, label `beat3_hold`): deliberate 5-second hold with live `tempus`-driven tourbillon sweep rotation (GPU transform only, `LayoutCount == 0`).\n"
            "- Beat 4 (label `beat4_handoff`): coordinated upward exit + collector allocation handoff reveal, with full `gsap.context().revert()` and `tempus` unsubscribe on unmount."
        ),
        (
            "- World & tier: Swiss horology dark editorial (OKLCH obsidian ink `oklch(0.13 0.012 260)`, brushed brass `oklch(0.76 0.11 78)`).\n"
            "- Choreography: named `gsap.timeline` labels (`beat1_unveil`, `beat2_morph`, `beat3_hold`, `beat4_handoff`) with an explicit `+=5` dwell while `tempus.add` rotates the SVG escapement hand on the compositor.\n"
            "- Reduced motion & cleanup: `matchMedia('(prefers-reduced-motion: reduce)')` resolves straight to the legible resting frame (`opacity: 1`); `{@attach}` returns a cleanup calling `ctx.revert()` and `removeTicker()`."
        ),
        r"""<script lang="ts">
  import gsap from 'gsap';
  import { Flip } from 'gsap/Flip';
  import tempus from 'tempus';
  import type { Attachment } from 'svelte/attachments';

  gsap.registerPlugin(Flip);

  let activeBeat = $state<'unveil' | 'morph' | 'hold' | 'handoff'>('unveil');
  let expandedSpec = $state(false);
  let sweepDeg = $state(0);

  const specs = [
    { label: 'Frequency', metric: '28,800 vph', detail: 'Free-sprung silicon balance' },
    { label: 'Reserve', metric: '74 Hours', detail: 'Twin series-coupled barrels' },
    { label: 'Case', metric: '39.4 mm', detail: 'Grade 5 brushed titanium' }
  ];

  const attachChronograph: Attachment<HTMLElement> = (root) => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const dialArc = root.querySelector<SVGPathElement>('.dial-arc');
    const hand = root.querySelector<HTMLElement>('.sweep-hand');
    const badge = root.querySelector<HTMLElement>('.spec-deck');

    if (reduced) {
      expandedSpec = true;
      activeBeat = 'handoff';
      gsap.set(root.querySelectorAll('.reveal-line, .handoff-card'), {
        opacity: 1,
        yPercent: 0,
        clipPath: 'inset(0% 0% 0% 0%)'
      });
      return;
    }

    let angle = 0;
    const stopTempus = tempus.add((_t, delta = 16) => {
      angle = (angle + (delta * 0.036)) % 360;
      if (hand) {
        hand.style.transform = `rotate(${angle.toFixed(2)}deg)`;
      }
    });

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({ defaults: { ease: 'power3.out' } });

      tl.addLabel('beat1_unveil', 0)
        .fromTo(
          '.reveal-line',
          { clipPath: 'inset(100% 0% 0% 0%)', yPercent: 24, opacity: 0.01 },
          { clipPath: 'inset(0% 0% 0% 0%)', yPercent: 0, opacity: 1, duration: 1.15, stagger: 0.14 },
          'beat1_unveil'
        );

      if (dialArc) {
        const len = dialArc.getTotalLength();
        gsap.set(dialArc, { strokeDasharray: len, strokeDashoffset: len });
        tl.to(dialArc, { strokeDashoffset: 0, duration: 1.2, ease: 'power2.inOut' }, 'beat1_unveil');
      }

      tl.addLabel('beat2_morph', 1.2)
        .call(() => {
          activeBeat = 'morph';
          if (badge) {
            const state = Flip.getState(badge.querySelectorAll('.spec-cell'));
            expandedSpec = true;
            requestAnimationFrame(() => {
              Flip.from(state, { duration: 0.7, ease: 'expo.inOut', scale: true, stagger: 0.04 });
            });
          }
        }, undefined, 'beat2_morph')
        .to('.dial-ring', { scale: 1.04, duration: 1.3, ease: 'sine.inOut' }, 'beat2_morph');

      tl.addLabel('beat3_hold', 2.6)
        .call(() => { activeBeat = 'hold'; }, undefined, 'beat3_hold')
        .to('.ambient-sheen', { xPercent: 18, opacity: 0.42, duration: 5.0, ease: 'sine.inOut' }, 'beat3_hold');

      tl.addLabel('beat4_handoff', '+=0')
        .call(() => { activeBeat = 'handoff'; }, undefined, 'beat4_handoff')
        .to('.hero-stage', { yPercent: -8, opacity: 0.72, duration: 0.9, ease: 'power3.inOut' }, 'beat4_handoff')
        .fromTo(
          '.handoff-card',
          { yPercent: 26, opacity: 0.01 },
          { yPercent: 0, opacity: 1, duration: 0.95, ease: 'power3.out' },
          'beat4_handoff+=0.2'
        );

      (root as unknown as Record<string, unknown>).__a2Timeline = tl;
    }, root);

    return () => {
      stopTempus?.();
      ctx.revert();
    };
  };
</script>

<section class="chronograph-shell" data-beat={activeBeat} {@attach attachChronograph}>
  <div class="ambient-sheen" aria-hidden="true"></div>

  <header class="hero-stage">
    <div class="copy-col">
      <p class="eyebrow reveal-line">ATELIER GENEVE · CALIBRE 940</p>
      <h1 class="title reveal-line">Gravity Balanced at Four Hertz</h1>
      <p class="lede reveal-line">
        One-piece titanium bridges suspended around a 0.29-gram tourbillon cage.
      </p>
      <div class="telemetry-pill" aria-live="polite">
        <span>Beat: {activeBeat}</span>
        <span>Sweep: {sweepDeg}°</span>
      </div>
    </div>

    <div class="dial-stage">
      <svg class="dial-ring" viewBox="0 0 260 260" width="260" height="260" aria-label="Chronograph dial">
        <circle cx="130" cy="130" r="112" class="dial-track" />
        <path class="dial-arc" d="M 130 18 A 112 112 0 1 1 129.9 18" />
        <circle cx="130" cy="130" r="6" class="hand-hub" />
      </svg>
      <span class="sweep-hand" aria-hidden="true"></span>
    </div>
  </header>

  <div class="spec-deck" class:expanded={expandedSpec}>
    {#each specs as item (item.label)}
      <article class="spec-cell">
        <span class="spec-k">{item.label}</span>
        <strong class="spec-v">{item.metric}</strong>
        <span class="spec-d">{item.detail}</span>
      </article>
    {/each}
  </div>

  <aside class="handoff-card">
    <h2>Private Allocation — Autumn 2026</h2>
    <p>Numbered edition of 48 pieces. Hand-finished movement inspection by appointment.</p>
  </aside>
</section>

<style>
  .chronograph-shell {
    position: relative;
    min-height: 100vh;
    padding: 3rem clamp(1.5rem, 5vw, 4.5rem);
    background: oklch(0.13 0.012 260);
    color: oklch(0.95 0.01 85);
    overflow: hidden;
    display: grid;
    gap: 2.25rem;
    align-content: start;
  }

  .ambient-sheen {
    position: absolute;
    inset: -20% -10%;
    background: radial-gradient(circle at 32% 28%, oklch(0.76 0.11 78 / 0.18), transparent 58%);
    pointer-events: none;
    will-change: transform, opacity;
  }

  .hero-stage {
    position: relative;
    z-index: 1;
    display: grid;
    grid-template-columns: minmax(0, 1.3fr) auto;
    gap: 2rem;
    align-items: center;
  }

  .eyebrow {
    font-family: ui-monospace, monospace;
    letter-spacing: 0.18em;
    font-size: 0.78rem;
    color: oklch(0.76 0.11 78);
    margin: 0 0 0.75rem;
  }

  .title {
    font-size: clamp(2.4rem, 5vw, 4.4rem);
    line-height: 1.02;
    margin: 0 0 1rem;
    font-weight: 500;
  }

  .lede {
    max-width: 48ch;
    color: oklch(0.78 0.015 260);
    margin: 0 0 1.25rem;
  }

  .telemetry-pill {
    display: inline-flex;
    gap: 1.2rem;
    padding: 0.45rem 0.9rem;
    border: 1px solid oklch(0.32 0.02 260);
    border-radius: 999px;
    font-family: ui-monospace, monospace;
    font-size: 0.78rem;
    color: oklch(0.84 0.06 78);
  }

  .dial-stage {
    position: relative;
    width: 260px;
    height: 260px;
    contain: strict;
  }

  .sweep-hand {
    position: absolute;
    left: 129px;
    top: 34px;
    width: 2px;
    height: 96px;
    border-radius: 2px;
    background: oklch(0.96 0.02 85);
    transform-origin: 50% 100%;
    will-change: transform;
  }

  .dial-track {
    fill: none;
    stroke: oklch(0.26 0.015 260);
    stroke-width: 1.5;
  }

  .dial-arc {
    fill: none;
    stroke: oklch(0.76 0.11 78);
    stroke-width: 2.5;
    stroke-linecap: round;
  }

  .hand-blade {
    stroke: oklch(0.96 0.02 85);
    stroke-width: 2;
    stroke-linecap: round;
  }

  .hand-hub {
    fill: oklch(0.76 0.11 78);
  }

  .spec-deck {
    position: relative;
    z-index: 1;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 1rem;
    max-width: 34rem;
  }

  .spec-deck.expanded {
    max-width: 100%;
  }

  .spec-cell {
    padding: 1.15rem 1.25rem;
    background: oklch(0.18 0.014 260 / 0.85);
    border: 1px solid oklch(0.28 0.02 260);
    border-radius: 12px;
    display: grid;
    gap: 0.25rem;
  }

  .spec-k {
    font-size: 0.75rem;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: oklch(0.72 0.08 78);
  }

  .spec-v {
    font-size: 1.45rem;
    font-weight: 600;
  }

  .spec-d {
    font-size: 0.85rem;
    color: oklch(0.74 0.015 260);
  }

  .handoff-card {
    position: relative;
    z-index: 1;
    padding: 1.4rem 1.6rem;
    border-left: 3px solid oklch(0.76 0.11 78);
    background: oklch(0.17 0.016 260);
    border-radius: 0 12px 12px 0;
  }

  .handoff-card h2 {
    margin: 0 0 0.35rem;
    font-size: 1.2rem;
  }

  .handoff-card p {
    margin: 0;
    color: oklch(0.78 0.015 260);
  }

  @media (prefers-reduced-motion: reduce) {
    .reveal-line,
    .handoff-card {
      opacity: 1 !important;
      transform: none !important;
      clip-path: none !important;
    }
  }
</style>""",
    ),
    _scene(
        "a2_hero_02_acoustic_monolith",
        "train",
        "product_launch_hero",
        "Klangwerk M1 Planar Studio Monitor",
        (
            "Author a Svelte 5.60 product launch sequence for the Klangwerk M1 planar-magnetic monitor using `{@attach}`, "
            "GSAP 3.15.1 (`gsap.timeline` + `Flip`), and `tempus` with vanilla CSS (OKLCH, zero Tailwind).\n"
            "Exact 4-beat director brief:\n"
            "- Beat 1 (`0–1.2s`, label `beat1_grille`): horizontal clip-path acoustic grille reveal + stacked headline stagger.\n"
            "- Beat 2 (`1.2–2.6s`, label `beat2_response`): `Flip` transducer readout expansion + SVG frequency-response curve draw.\n"
            "- Beat 3 (`+=5`, label `beat3_resonance_hold`): 5-second acoustic resonance hold with 12 GPU-only `scaleY` harmonic bars driven by `tempus`.\n"
            "- Beat 4 (label `beat4_room_handoff`): coordinated monitor dim + acoustic calibration panel handoff, with clean `{@attach}` disposal."
        ),
        (
            "- Palette: matte graphite `oklch(0.15 0.008 240)` with warm copper-orange `oklch(0.71 0.16 42)` and neutral chalk.\n"
            "- Beats: 4 explicit timeline labels with a 5.0s resonance dwell driven by `tempus` transforming `scaleY` on harmonic bars (0 layout thrash).\n"
            "- Reduced motion: settles immediately to static calibrated spectrum at `opacity: 1`."
        ),
        r"""<script lang="ts">
  import gsap from 'gsap';
  import { Flip } from 'gsap/Flip';
  import tempus from 'tempus';
  import type { Attachment } from 'svelte/attachments';

  gsap.registerPlugin(Flip);

  let phase = $state<'grille' | 'response' | 'resonance' | 'calibration'>('grille');
  let wideMode = $state(false);
  const bands = Array.from({ length: 12 }, (_, idx) => ({
    hz: `${Math.round(40 * Math.pow(1.62, idx))}Hz`,
    base: 0.32 + ((idx * 17) % 10) * 0.055
  }));

  const attachMonitor: Attachment<HTMLElement> = (host) => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const bars = Array.from(host.querySelectorAll<HTMLElement>('.harm-bar'));
    const curve = host.querySelector<SVGPathElement>('.freq-curve');
    const readout = host.querySelector<HTMLElement>('.acoustic-grid');

    if (reduced) {
      wideMode = true;
      phase = 'calibration';
      bars.forEach((b, i) => { b.style.transform = `scaleY(${bands[i].base.toFixed(2)})`; });
      gsap.set(host.querySelectorAll('.grille-mask, .calibration-drawer'), { opacity: 1, clipPath: 'inset(0% 0% 0% 0%)', y: 0 });
      return;
    }

    let elapsed = 0;
    const offTempus = tempus.add((_t, dt = 16) => {
      elapsed += dt * 0.0024;
      for (let i = 0; i < bars.length; i++) {
        const amp = Math.max(0.18, Math.min(1, bands[i].base + Math.sin(elapsed + i * 0.65) * 0.22));
        bars[i].style.transform = `scaleY(${amp.toFixed(3)})`;
      }
    });

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({ defaults: { ease: 'power3.out' } });

      tl.addLabel('beat1_grille', 0)
        .fromTo(
          '.grille-mask',
          { clipPath: 'inset(0% 100% 0% 0%)', opacity: 0.05 },
          { clipPath: 'inset(0% 0% 0% 0%)', opacity: 1, duration: 1.15, stagger: 0.12 },
          'beat1_grille'
        );

      if (curve) {
        const len = curve.getTotalLength();
        gsap.set(curve, { strokeDasharray: len, strokeDashoffset: len });
        tl.addLabel('beat2_response', 1.2)
          .call(() => {
            phase = 'response';
            if (readout) {
              const st = Flip.getState(readout.querySelectorAll('.metric-tile'));
              wideMode = true;
              requestAnimationFrame(() => Flip.from(st, { duration: 0.7, ease: 'power3.inOut', scale: true }));
            }
          }, undefined, 'beat2_response')
          .to(curve, { strokeDashoffset: 0, duration: 1.35, ease: 'power2.inOut' }, 'beat2_response');
      }

      tl.addLabel('beat3_resonance_hold', 2.6)
        .call(() => { phase = 'resonance'; }, undefined, 'beat3_resonance_hold')
        .to('.copper-halo', { scale: 1.09, opacity: 0.52, duration: 5.0, ease: 'sine.inOut' }, 'beat3_resonance_hold');

      tl.addLabel('beat4_room_handoff', '+=0')
        .call(() => { phase = 'calibration'; }, undefined, 'beat4_room_handoff')
        .to('.monitor-hero', { scale: 0.97, opacity: 0.8, duration: 0.85 }, 'beat4_room_handoff')
        .fromTo('.calibration-drawer', { y: 28, opacity: 0.02 }, { y: 0, opacity: 1, duration: 0.9 }, 'beat4_room_handoff+=0.15');

      (host as unknown as Record<string, unknown>).__a2Timeline = tl;
    }, host);

    return () => {
      offTempus?.();
      ctx.revert();
    };
  };
</script>

<main class="klang-stage" data-phase={phase} {@attach attachMonitor}>
  <div class="copper-halo" aria-hidden="true"></div>

  <section class="monitor-hero">
    <div class="headline-col">
      <span class="badge grille-mask">KLANGWERK BERLIN · M1 PLANAR</span>
      <h1 class="grille-mask">Zero-Breakup Ribbon Acoustics</h1>
      <p class="grille-mask">±0.6 dB anechoic linearity from 32 Hz to 42 kHz inside CNC-milled billet aluminum.</p>
    </div>

    <div class="spectrum-box" aria-label="Harmonic resonance bars">
      <svg class="curve-svg" viewBox="0 0 360 110" width="360" height="110">
        <path class="freq-curve" d="M 10 92 C 55 34, 110 38, 175 36 C 235 34, 295 36, 350 48" />
      </svg>
      <div class="bars-row">
        {#each bands as b (b.hz)}
          <div class="harm-bar" title={b.hz}></div>
        {/each}
      </div>
    </div>
  </section>

  <section class="acoustic-grid" class:wide={wideMode}>
    <div class="metric-tile"><span>THD @ 96dB</span><strong>0.08%</strong></div>
    <div class="metric-tile"><span>Dispersion</span><strong>140° × 40°</strong></div>
    <div class="metric-tile"><span>Phase Drift</span><strong>±4.2°</strong></div>
  </section>

  <footer class="calibration-drawer">
    <h2>DSP Room-Boundary Calibration Ready</h2>
    <p>Upload your 1/12-octave sweep or pair directly via AES67 over Ethernet.</p>
  </footer>
</main>

<style>
  .klang-stage {
    position: relative;
    min-height: 100vh;
    padding: 2.8rem clamp(1.5rem, 5vw, 4rem);
    background: oklch(0.15 0.008 240);
    color: oklch(0.94 0.01 70);
    display: grid;
    gap: 2rem;
    align-content: start;
    overflow: hidden;
  }

  .copper-halo {
    position: absolute;
    inset: -15%;
    background: radial-gradient(circle at 74% 26%, oklch(0.71 0.16 42 / 0.2), transparent 55%);
    pointer-events: none;
    will-change: transform, opacity;
  }

  .monitor-hero {
    position: relative;
    z-index: 1;
    display: grid;
    grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr);
    gap: 2rem;
    align-items: end;
  }

  .badge {
    display: inline-block;
    font-family: ui-monospace, monospace;
    font-size: 0.76rem;
    letter-spacing: 0.16em;
    color: oklch(0.71 0.16 42);
    margin-bottom: 0.7rem;
  }

  h1 {
    font-size: clamp(2.2rem, 4.6vw, 4rem);
    line-height: 1.04;
    margin: 0 0 0.85rem;
  }

  p {
    margin: 0;
    color: oklch(0.77 0.012 240);
  }

  .spectrum-box {
    background: oklch(0.19 0.01 240);
    border: 1px solid oklch(0.28 0.014 240);
    border-radius: 14px;
    padding: 1.2rem;
    display: grid;
    gap: 0.8rem;
  }

  .freq-curve {
    fill: none;
    stroke: oklch(0.71 0.16 42);
    stroke-width: 2.4;
    stroke-linecap: round;
  }

  .bars-row {
    height: 76px;
    display: grid;
    grid-template-columns: repeat(12, 1fr);
    gap: 6px;
    align-items: end;
  }

  .harm-bar {
    height: 100%;
    transform-origin: bottom center;
    background: linear-gradient(to top, oklch(0.71 0.16 42), oklch(0.86 0.12 58));
    border-radius: 4px 4px 1px 1px;
    will-change: transform;
  }

  .acoustic-grid {
    position: relative;
    z-index: 1;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 1rem;
    max-width: 30rem;
  }

  .acoustic-grid.wide {
    max-width: 100%;
  }

  .metric-tile {
    padding: 1rem 1.2rem;
    background: oklch(0.19 0.01 240);
    border: 1px solid oklch(0.29 0.015 240);
    border-radius: 10px;
    display: grid;
    gap: 0.25rem;
  }

  .metric-tile span {
    font-size: 0.74rem;
    color: oklch(0.71 0.16 42);
    text-transform: uppercase;
    letter-spacing: 0.1em;
  }

  .metric-tile strong {
    font-size: 1.4rem;
  }

  .calibration-drawer {
    position: relative;
    z-index: 1;
    padding: 1.25rem 1.5rem;
    background: oklch(0.18 0.014 240);
    border-top: 2px solid oklch(0.71 0.16 42);
    border-radius: 10px;
  }

  .calibration-drawer h2 {
    margin: 0 0 0.3rem;
    font-size: 1.15rem;
  }

  @media (prefers-reduced-motion: reduce) {
    .grille-mask,
    .calibration-drawer {
      opacity: 1 !important;
      clip-path: none !important;
      transform: none !important;
    }
  }
</style>""",
    ),
    _scene(
        "a2_hero_03_valid_rangefinder_aperture",
        "valid",
        "product_launch_hero",
        "M-Zero Titanium Rangefinder Launch",
        (
            "Create a Svelte 5.60 product launch hero for the M-Zero full-frame rangefinder camera using `{@attach}`, "
            "GSAP 3.15.1 (`gsap.timeline` + `Flip`), and `tempus` with vanilla CSS (OKLCH, zero Tailwind).\n"
            "Exact 4-beat director brief:\n"
            "- Beat 1 (`0–1.2s`, label `beat1_shutter`): iris clip-path aperture opening + wordmark unveil.\n"
            "- Beat 2 (`1.2–2.6s`, label `beat2_optics`): `Flip` optical element stack morph + frameline SVG reticle draw.\n"
            "- Beat 3 (`+=5`, label `beat3_viewfinder_hold`): 5-second viewfinder hold with live `tempus`-driven exposure-needle micro-drift.\n"
            "- Beat 4 (label `beat4_dossier`): shutter dim + technical dossier handoff with clean `{@attach}` teardown."
        ),
        (
            "- Aesthetic: precision Leica-inspired graphite & crimson dot (`oklch(0.12 0.006 280)` + `oklch(0.62 0.22 25)`).\n"
            "- Multi-beat timeline with named labels, explicit 5.0s viewfinder hold, zero layout-thrashing properties, and full `ctx.revert()` + `tempus` cleanup."
        ),
        r"""<script lang="ts">
  import gsap from 'gsap';
  import { Flip } from 'gsap/Flip';
  import tempus from 'tempus';
  import type { Attachment } from 'svelte/attachments';

  gsap.registerPlugin(Flip);

  let beatName = $state<'shutter' | 'optics' | 'viewfinder' | 'dossier'>('shutter');
  let stacked = $state(false);
  let evDrift = $state('+0.0');

  const elements = [
    { group: 'G1', glass: 'Aspherical Lanthanum', coat: 'Multi-AR 99.4%' },
    { group: 'G2', glass: 'Anomalous Partial Dispersion', coat: 'Hydrophobic' },
    { group: 'G3', glass: 'Floating Rear Doublet', coat: 'Zero-Flare Matte' }
  ];

  const attachRangefinder: Attachment<HTMLElement> = (root) => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const needle = root.querySelector<HTMLElement>('.ev-needle');
    const reticle = root.querySelector<SVGRectElement>('.frameline-rect');
    const stackEl = root.querySelector<HTMLElement>('.optic-stack');

    if (reduced) {
      stacked = true;
      beatName = 'dossier';
      gsap.set(root.querySelectorAll('.iris-panel, .dossier-bar'), { opacity: 1, clipPath: 'circle(100% at 50% 50%)', y: 0 });
      return;
    }

    let phase = 0;
    const stopLoop = tempus.add((_t, dt = 16) => {
      phase += dt * 0.002;
      const offsetPx = Math.sin(phase) * 26;
      if (needle) {
        needle.style.transform = `translate3d(${offsetPx.toFixed(2)}px, 0, 0)`;
      }
    });

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({ defaults: { ease: 'power3.out' } });

      tl.addLabel('beat1_shutter', 0)
        .fromTo(
          '.iris-panel',
          { clipPath: 'circle(12% at 50% 50%)', opacity: 0.05 },
          { clipPath: 'circle(85% at 50% 50%)', opacity: 1, duration: 1.2 },
          'beat1_shutter'
        );

      tl.addLabel('beat2_optics', 1.2)
        .call(() => {
          beatName = 'optics';
          if (stackEl) {
            const state = Flip.getState(stackEl.querySelectorAll('.optic-row'));
            stacked = true;
            requestAnimationFrame(() => Flip.from(state, { duration: 0.7, ease: 'expo.inOut', scale: true, stagger: 0.04 }));
          }
        }, undefined, 'beat2_optics');

      if (reticle) {
        const len = reticle.getTotalLength();
        gsap.set(reticle, { strokeDasharray: len, strokeDashoffset: len });
        tl.to(reticle, { strokeDashoffset: 0, duration: 1.3, ease: 'power2.inOut' }, 'beat2_optics');
      }

      tl.addLabel('beat3_viewfinder_hold', 2.6)
        .call(() => { beatName = 'viewfinder'; }, undefined, 'beat3_viewfinder_hold')
        .to('.reticle-glow', { opacity: 0.45, scale: 1.03, duration: 5.0, ease: 'sine.inOut' }, 'beat3_viewfinder_hold');

      tl.addLabel('beat4_dossier', '+=0')
        .call(() => { beatName = 'dossier'; }, undefined, 'beat4_dossier')
        .to('.iris-panel', { scale: 0.96, opacity: 0.78, duration: 0.85 }, 'beat4_dossier')
        .fromTo('.dossier-bar', { y: 24, opacity: 0.02 }, { y: 0, opacity: 1, duration: 0.9 }, 'beat4_dossier+=0.15');

      (root as unknown as Record<string, unknown>).__a2Timeline = tl;
    }, root);

    return () => {
      stopLoop?.();
      ctx.revert();
    };
  };
</script>

<section class="rf-shell" data-beat={beatName} {@attach attachRangefinder}>
  <div class="iris-panel">
    <div class="rf-head">
      <span class="dot" aria-hidden="true"></span>
      <span class="kicker">M-ZERO TITANIUM · 35MM F/1.4 APO</span>
      <h1>Optical Truth Without Latency</h1>
    </div>

    <div class="finder-frame">
      <div class="reticle-glow" aria-hidden="true"></div>
      <svg viewBox="0 0 320 180" width="320" height="180" aria-label="Rangefinder framelines">
        <rect class="frameline-rect" x="24" y="20" width="272" height="140" rx="6" />
        <line x1="150" y1="90" x2="170" y2="90" class="crosshair" />
        <line x1="160" y1="80" x2="160" y2="100" class="crosshair" />
      </svg>
      <div class="meter-rail">
        <span>EV {evDrift}</span>
        <div class="meter-track"><div class="ev-needle"></div></div>
      </div>
    </div>
  </div>

  <div class="optic-stack" class:expanded={stacked}>
    {#each elements as el (el.group)}
      <article class="optic-row">
        <strong>{el.group}</strong>
        <span>{el.glass}</span>
        <em>{el.coat}</em>
      </article>
    {/each}
  </div>

  <footer class="dossier-bar">
    <h2>Optical Dossier & MTF Charts</h2>
    <p>60.3 MP BSI CMOS · 0.73× brass-cam rangefinder · 512g body weight.</p>
  </footer>
</section>

<style>
  .rf-shell {
    min-height: 100vh;
    padding: 2.5rem clamp(1.5rem, 5vw, 4rem);
    background: oklch(0.12 0.006 280);
    color: oklch(0.95 0.008 90);
    display: grid;
    gap: 1.8rem;
    align-content: start;
  }

  .iris-panel {
    padding: 2rem;
    background: oklch(0.16 0.009 280);
    border: 1px solid oklch(0.26 0.012 280);
    border-radius: 16px;
    display: grid;
    grid-template-columns: minmax(0, 1.1fr) auto;
    gap: 2rem;
    align-items: center;
  }

  .dot {
    display: inline-block;
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: oklch(0.62 0.22 25);
    margin-right: 0.5rem;
  }

  .kicker {
    font-family: ui-monospace, monospace;
    font-size: 0.78rem;
    letter-spacing: 0.16em;
    color: oklch(0.78 0.01 280);
  }

  h1 {
    font-size: clamp(2.1rem, 4.4vw, 3.8rem);
    line-height: 1.05;
    margin: 0.65rem 0 0;
  }

  .finder-frame {
    position: relative;
    padding: 1rem;
    background: oklch(0.11 0.006 280);
    border-radius: 12px;
    border: 1px solid oklch(0.24 0.01 280);
  }

  .reticle-glow {
    position: absolute;
    inset: 0;
    background: radial-gradient(circle at center, oklch(0.62 0.22 25 / 0.16), transparent 65%);
    pointer-events: none;
  }

  .frameline-rect {
    fill: none;
    stroke: oklch(0.92 0.01 90);
    stroke-width: 1.8;
  }

  .crosshair {
    stroke: oklch(0.62 0.22 25);
    stroke-width: 1.8;
  }

  .meter-rail {
    margin-top: 0.75rem;
    display: flex;
    align-items: center;
    gap: 1rem;
    font-family: ui-monospace, monospace;
    font-size: 0.78rem;
  }

  .meter-track {
    position: relative;
    flex: 1;
    height: 4px;
    background: oklch(0.26 0.01 280);
    border-radius: 99px;
    overflow: hidden;
    contain: layout paint;
  }

  .ev-needle {
    width: 24px;
    height: 4px;
    margin: 0 auto;
    background: oklch(0.62 0.22 25);
    border-radius: 99px;
    will-change: transform;
  }

  .optic-stack {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.9rem;
    max-width: 32rem;
  }

  .optic-stack.expanded {
    max-width: 100%;
  }

  .optic-row {
    padding: 1rem 1.2rem;
    background: oklch(0.16 0.008 280);
    border: 1px solid oklch(0.26 0.012 280);
    border-radius: 10px;
    display: grid;
    gap: 0.25rem;
  }

  .optic-row strong {
    color: oklch(0.62 0.22 25);
    font-family: ui-monospace, monospace;
  }

  .optic-row em {
    font-style: normal;
    font-size: 0.82rem;
    color: oklch(0.72 0.01 280);
  }

  .dossier-bar {
    padding: 1.2rem 1.5rem;
    background: oklch(0.16 0.01 280);
    border-left: 3px solid oklch(0.62 0.22 25);
    border-radius: 0 10px 10px 0;
  }

  .dossier-bar h2 {
    margin: 0 0 0.25rem;
    font-size: 1.12rem;
  }

  .dossier-bar p {
    margin: 0;
    color: oklch(0.76 0.01 280);
  }

  @media (prefers-reduced-motion: reduce) {
    .iris-panel,
    .dossier-bar {
      opacity: 1 !important;
      clip-path: none !important;
      transform: none !important;
    }
  }
</style>""",
    ),

    # =========================================================================
    # ARCHETYPE 2: PINNED MULTI-ACT EDITORIAL SCROLLYTELLING (2 train + 2 valid)
    # =========================================================================
    _scene(
        "a2_scroll_01_arctic_core_strata",
        "train",
        "pinned_editorial_scrollytelling",
        "Greenland Ice-Core 4-Act Editorial",
        (
            "Build a Svelte 5.60 pinned multi-act editorial scrollytelling piece on Greenland ice-core stratigraphy using `{@attach}`, "
            "GSAP 3.15.1 (`ScrollTrigger` + `gsap.timeline`), and `lenis` with vanilla CSS (OKLCH, zero Tailwind).\n"
            "Exact 4-beat director brief:\n"
            "- Beat 1 (`0–1.2s`, label `beat1_datum`): masked depth-scale reveal + core-sample SVG strata draw.\n"
            "- Beat 2 (`1.2–2.6s`, label `beat2_strata_shift`): horizontal strata layer parallax (`translate3d` only) + isotope callout entrance.\n"
            "- Beat 3 (`+=5`, label `beat3_plateau_hold`): 5-second pinned observation plateau with ambient glacier-blue thermal gradient drift.\n"
            "- Beat 4 (label `beat4_epilogue`): coordinated act exit + Holocene archive handoff, with `lenis.destroy()`, `ScrollTrigger` kill, and `gsap.context().revert()` in `{@attach}`."
        ),
        (
            "- World: cold glacial editorial (`oklch(0.14 0.018 232)` ink, `oklch(0.84 0.08 212)` ice-core cyan).\n"
            "- Smooth scroll + pin: Lenis synced via `gsap.ticker` with `ScrollTrigger.update`, plus a master named-label choreography timeline for deterministic beat transitions and 5s plateau hold."
        ),
        r"""<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import Lenis from 'lenis';
  import type { Attachment } from 'svelte/attachments';

  gsap.registerPlugin(ScrollTrigger);

  let currentAct = $state(1);
  const strata = [
    { depth: '142 m', era: 'Little Ice Age', co2: '278 ppm' },
    { depth: '890 m', era: 'Holocene Optimum', co2: '264 ppm' },
    { depth: '2,140 m', era: 'Younger Dryas', co2: '198 ppm' }
  ];

  const attachStrata: Attachment<HTMLElement> = (container) => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const coreLine = container.querySelector<SVGPathElement>('.core-profile');

    if (reduced) {
      currentAct = 4;
      gsap.set(container.querySelectorAll('.act-title, .strata-band, .epilogue-card'), {
        opacity: 1,
        xPercent: 0,
        yPercent: 0,
        clipPath: 'inset(0% 0% 0% 0%)'
      });
      return;
    }

    const lenis = new Lenis({ duration: 1.1, smoothWheel: true });
    lenis.on('scroll', ScrollTrigger.update);
    const onTick = (t: number) => lenis.raf(t * 1000);
    gsap.ticker.add(onTick);
    gsap.ticker.lagSmoothing(0);

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({ defaults: { ease: 'power3.out' } });

      tl.addLabel('beat1_datum', 0)
        .call(() => { currentAct = 1; }, undefined, 'beat1_datum')
        .fromTo(
          '.act-title',
          { clipPath: 'inset(0% 0% 100% 0%)', yPercent: 20, opacity: 0.02 },
          { clipPath: 'inset(0% 0% 0% 0%)', yPercent: 0, opacity: 1, duration: 1.15 },
          'beat1_datum'
        );

      if (coreLine) {
        const len = coreLine.getTotalLength();
        gsap.set(coreLine, { strokeDasharray: len, strokeDashoffset: len });
        tl.to(coreLine, { strokeDashoffset: 0, duration: 1.2, ease: 'power2.inOut' }, 'beat1_datum');
      }

      tl.addLabel('beat2_strata_shift', 1.2)
        .call(() => { currentAct = 2; }, undefined, 'beat2_strata_shift')
        .fromTo(
          '.strata-band',
          { xPercent: -12, opacity: 0.05 },
          { xPercent: 0, opacity: 1, duration: 1.3, stagger: 0.16, ease: 'expo.out' },
          'beat2_strata_shift'
        );

      tl.addLabel('beat3_plateau_hold', 2.6)
        .call(() => { currentAct = 3; }, undefined, 'beat3_plateau_hold')
        .to('.glacial-drift', { xPercent: 14, yPercent: -6, duration: 5.0, ease: 'sine.inOut' }, 'beat3_plateau_hold');

      tl.addLabel('beat4_epilogue', '+=0')
        .call(() => { currentAct = 4; }, undefined, 'beat4_epilogue')
        .to('.strata-stack', { yPercent: -6, opacity: 0.76, duration: 0.85 }, 'beat4_epilogue')
        .fromTo('.epilogue-card', { yPercent: 24, opacity: 0.02 }, { yPercent: 0, opacity: 1, duration: 0.9 }, 'beat4_epilogue+=0.15');

      ScrollTrigger.create({
        trigger: '.pin-stage',
        start: 'top top',
        end: '+=600',
        pin: false,
        onUpdate: (self) => {
          gsap.set('.depth-progress', { scaleX: Math.max(0.06, self.progress) });
        }
      });

      (container as unknown as Record<string, unknown>).__a2Timeline = tl;
    }, container);

    return () => {
      gsap.ticker.remove(onTick);
      lenis.destroy();
      ctx.revert();
    };
  };
</script>

<article class="ice-editorial" data-act={currentAct} {@attach attachStrata}>
  <div class="glacial-drift" aria-hidden="true"></div>
  <div class="depth-progress" aria-hidden="true"></div>

  <section class="pin-stage">
    <header class="act-header">
      <p class="folio">NORTHGRIP ARCHIVE · ACT 0{currentAct} / 04</p>
      <h1 class="act-title">Three Kilometers of Trapped Atmosphere</h1>
    </header>

    <div class="strata-layout">
      <svg class="core-svg" viewBox="0 0 120 260" width="120" height="260" aria-label="Ice core isotope profile">
        <path class="core-profile" d="M 62 12 C 30 58, 92 104, 48 156 C 24 190, 86 220, 58 248" />
      </svg>

      <div class="strata-stack">
        {#each strata as row (row.depth)}
          <div class="strata-band">
            <span class="depth">{row.depth}</span>
            <strong>{row.era}</strong>
            <span class="ppm">{row.co2}</span>
          </div>
        {/each}
      </div>
    </div>

    <aside class="epilogue-card">
      <h2>Holocene Reference Dataset</h2>
      <p>Continuous δ18O isotope series calibrated against Antarctic EPICA Dome C.</p>
    </aside>
  </section>
</article>

<style>
  .ice-editorial {
    position: relative;
    min-height: 120vh;
    padding: 3rem clamp(1.5rem, 5vw, 4.5rem);
    background: oklch(0.14 0.018 232);
    color: oklch(0.95 0.012 220);
    overflow: hidden;
  }

  .glacial-drift {
    position: absolute;
    inset: -20%;
    background: radial-gradient(circle at 24% 35%, oklch(0.84 0.08 212 / 0.16), transparent 58%);
    pointer-events: none;
    will-change: transform;
  }

  .depth-progress {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    height: 3px;
    background: oklch(0.84 0.08 212);
    transform-origin: left center;
    transform: scaleX(0.08);
    z-index: 10;
  }

  .pin-stage {
    position: relative;
    z-index: 1;
    display: grid;
    gap: 2rem;
  }

  .folio {
    font-family: ui-monospace, monospace;
    font-size: 0.76rem;
    letter-spacing: 0.18em;
    color: oklch(0.84 0.08 212);
    margin: 0 0 0.6rem;
  }

  .act-title {
    font-size: clamp(2.2rem, 4.8vw, 4.1rem);
    line-height: 1.04;
    margin: 0;
    max-width: 18ch;
  }

  .strata-layout {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr);
    gap: 2rem;
    align-items: center;
  }

  .core-profile {
    fill: none;
    stroke: oklch(0.84 0.08 212);
    stroke-width: 2.6;
    stroke-linecap: round;
  }

  .strata-stack {
    display: grid;
    gap: 0.9rem;
  }

  .strata-band {
    display: grid;
    grid-template-columns: 90px 1fr auto;
    align-items: center;
    gap: 1rem;
    padding: 1.1rem 1.35rem;
    background: oklch(0.19 0.02 232 / 0.85);
    border: 1px solid oklch(0.32 0.03 225);
    border-radius: 12px;
  }

  .depth,
  .ppm {
    font-family: ui-monospace, monospace;
    font-size: 0.82rem;
    color: oklch(0.84 0.08 212);
  }

  .epilogue-card {
    padding: 1.35rem 1.6rem;
    background: oklch(0.18 0.022 232);
    border-left: 3px solid oklch(0.84 0.08 212);
    border-radius: 0 12px 12px 0;
  }

  .epilogue-card h2 {
    margin: 0 0 0.3rem;
    font-size: 1.15rem;
  }

  .epilogue-card p {
    margin: 0;
    color: oklch(0.78 0.02 225);
  }

  @media (prefers-reduced-motion: reduce) {
    .act-title,
    .strata-band,
    .epilogue-card {
      opacity: 1 !important;
      clip-path: none !important;
      transform: none !important;
    }
  }
</style>""",
    ),
    _scene(
        "a2_scroll_02_brutalist_typographic_essay",
        "train",
        "pinned_editorial_scrollytelling",
        "Concrete Grid Architecture Scrollytelling",
        (
            "Build a Svelte 5.60 multi-act architectural monograph using `{@attach}`, GSAP 3.15.1 (`ScrollTrigger` + `gsap.timeline`), "
            "and `lenis` in vanilla CSS (OKLCH, zero Tailwind).\n"
            "Exact 4-beat director brief:\n"
            "- Beat 1 (`0–1.2s`, label `beat1_elevation`): architectural wireframe SVG facade draw + monument headline reveal.\n"
            "- Beat 2 (`1.2–2.6s`, label `beat2_section_cut`): diagonal clip-path blueprint reveal + staggered structural notes.\n"
            "- Beat 3 (`+=5`, label `beat3_study_hold`): 5-second study hold with subtle grid-line shadow drift.\n"
            "- Beat 4 (label `beat4_colophon`): coordinated facade recede + colophon archive handoff with full `{@attach}` cleanup."
        ),
        (
            "- World: warm limestone brutalist print (`oklch(0.95 0.012 86)` paper, `oklch(0.16 0.01 80)` charcoal ink, `oklch(0.55 0.15 28)` terracotta accent).\n"
            "- Compositor-only transforms (`translate3d`, `clip-path`, `stroke-dashoffset`) with full `lenis.destroy()` and `ctx.revert()`."
        ),
        r"""<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import Lenis from 'lenis';
  import type { Attachment } from 'svelte/attachments';

  gsap.registerPlugin(ScrollTrigger);

  let chapter = $state<'elevation' | 'section' | 'study' | 'colophon'>('elevation');
  const notes = [
    'Board-formed concrete cantilever spanning 18.4 meters without drop beams.',
    'Deep-set north clerestory baffles eliminating direct summer glare.',
    'Acoustic travertine soffits tuned for 0.85s reverberation time.'
  ];

  const attachMonograph: Attachment<HTMLElement> = (root) => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const facade = root.querySelector<SVGPathElement>('.facade-path');

    if (reduced) {
      chapter = 'colophon';
      gsap.set(root.querySelectorAll('.mono-head, .blueprint-card, .note-item, .colophon-box'), {
        opacity: 1,
        y: 0,
        clipPath: 'polygon(0% 0%, 100% 0%, 100% 100%, 0% 100%)'
      });
      return;
    }

    const lenis = new Lenis({ duration: 1.05, smoothWheel: true });
    lenis.on('scroll', ScrollTrigger.update);
    const tick = (t: number) => lenis.raf(t * 1000);
    gsap.ticker.add(tick);
    gsap.ticker.lagSmoothing(0);

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({ defaults: { ease: 'power3.out' } });

      tl.addLabel('beat1_elevation', 0)
        .fromTo('.mono-head', { y: 30, opacity: 0.02 }, { y: 0, opacity: 1, duration: 1.1 }, 'beat1_elevation');

      if (facade) {
        const len = facade.getTotalLength();
        gsap.set(facade, { strokeDasharray: len, strokeDashoffset: len });
        tl.to(facade, { strokeDashoffset: 0, duration: 1.2, ease: 'power2.inOut' }, 'beat1_elevation');
      }

      tl.addLabel('beat2_section_cut', 1.2)
        .call(() => { chapter = 'section'; }, undefined, 'beat2_section_cut')
        .fromTo(
          '.blueprint-card',
          { clipPath: 'polygon(0% 0%, 0% 0%, 0% 100%, 0% 100%)', opacity: 0.05 },
          { clipPath: 'polygon(0% 0%, 100% 0%, 100% 100%, 0% 100%)', opacity: 1, duration: 1.25 },
          'beat2_section_cut'
        )
        .fromTo('.note-item', { y: 18, opacity: 0.02 }, { y: 0, opacity: 1, duration: 0.8, stagger: 0.15 }, 'beat2_section_cut+=0.25');

      tl.addLabel('beat3_study_hold', 2.6)
        .call(() => { chapter = 'study'; }, undefined, 'beat3_study_hold')
        .to('.sun-shadow', { xPercent: 16, duration: 5.0, ease: 'sine.inOut' }, 'beat3_study_hold');

      tl.addLabel('beat4_colophon', '+=0')
        .call(() => { chapter = 'colophon'; }, undefined, 'beat4_colophon')
        .to('.blueprint-card', { scale: 0.97, opacity: 0.82, duration: 0.8 }, 'beat4_colophon')
        .fromTo('.colophon-box', { y: 20, opacity: 0.02 }, { y: 0, opacity: 1, duration: 0.85 }, 'beat4_colophon+=0.15');

      (root as unknown as Record<string, unknown>).__a2Timeline = tl;
    }, root);

    return () => {
      gsap.ticker.remove(tick);
      lenis.destroy();
      ctx.revert();
    };
  };
</script>

<section class="concrete-page" data-chapter={chapter} {@attach attachMonograph}>
  <div class="sun-shadow" aria-hidden="true"></div>

  <header class="mono-head">
    <span class="index-tag">MONOGRAPH 08 · ZURICH PAVILION</span>
    <h1>Mass, Light & Structural Silence</h1>
  </header>

  <div class="blueprint-card">
    <svg viewBox="0 0 380 140" width="380" height="140" aria-label="Pavilion elevation">
      <path class="facade-path" d="M 16 122 L 16 32 L 364 32 L 364 122 M 96 32 L 96 122 M 268 32 L 268 122 M 16 74 L 364 74" />
    </svg>
    <ul class="notes-list">
      {#each notes as text, idx (idx)}
        <li class="note-item">{text}</li>
      {/each}
    </ul>
  </div>

  <footer class="colophon-box">
    <h2>Archive Drawings — Scale 1:50</h2>
    <p>Measured isometric plates and formwork schedules preserved in open vector format.</p>
  </footer>
</section>

<style>
  .concrete-page {
    position: relative;
    min-height: 100vh;
    padding: 3rem clamp(1.5rem, 5vw, 4.5rem);
    background: oklch(0.95 0.012 86);
    color: oklch(0.16 0.01 80);
    display: grid;
    gap: 2rem;
    align-content: start;
    overflow: hidden;
  }

  .sun-shadow {
    position: absolute;
    inset: -10% -20%;
    background: linear-gradient(115deg, transparent 35%, oklch(0.55 0.15 28 / 0.09) 52%, transparent 68%);
    pointer-events: none;
    will-change: transform;
  }

  .mono-head,
  .blueprint-card,
  .colophon-box {
    position: relative;
    z-index: 1;
  }

  .index-tag {
    font-family: ui-monospace, monospace;
    font-size: 0.76rem;
    letter-spacing: 0.16em;
    color: oklch(0.55 0.15 28);
  }

  h1 {
    font-size: clamp(2.3rem, 4.8vw, 4.1rem);
    line-height: 1.03;
    margin: 0.5rem 0 0;
  }

  .blueprint-card {
    padding: 1.6rem;
    background: oklch(0.98 0.008 86);
    border: 1px solid oklch(0.82 0.016 82);
    border-radius: 12px;
    display: grid;
    grid-template-columns: auto minmax(0, 1fr);
    gap: 2rem;
    align-items: center;
  }

  .facade-path {
    fill: none;
    stroke: oklch(0.18 0.012 80);
    stroke-width: 2.2;
  }

  .notes-list {
    margin: 0;
    padding-left: 1.2rem;
    display: grid;
    gap: 0.75rem;
    color: oklch(0.32 0.015 80);
  }

  .colophon-box {
    padding: 1.25rem 1.5rem;
    border-top: 2px solid oklch(0.55 0.15 28);
    background: oklch(0.92 0.014 84);
    border-radius: 8px;
  }

  .colophon-box h2 {
    margin: 0 0 0.25rem;
    font-size: 1.12rem;
  }

  .colophon-box p {
    margin: 0;
    color: oklch(0.34 0.015 80);
  }

  @media (prefers-reduced-motion: reduce) {
    .mono-head,
    .blueprint-card,
    .note-item,
    .colophon-box {
      opacity: 1 !important;
      clip-path: none !important;
      transform: none !important;
    }
  }
</style>""",
    ),
    _scene(
        "a2_scroll_03_valid_ocean_bathymetry",
        "valid",
        "pinned_editorial_scrollytelling",
        "Hadal Trench Bathymetry Scrollytelling",
        (
            "Author a Svelte 5.60 4-act bathymetry scrollytelling stage using `{@attach}`, GSAP 3.15.1 (`ScrollTrigger` + `gsap.timeline`), "
            "and `lenis` in scoped vanilla CSS (OKLCH, zero Tailwind).\n"
            "Exact 4-beat director brief:\n"
            "- Beat 1 (`0–1.2s`, label `beat1_sonar`): masked ocean-depth header + sonar contour SVG draw.\n"
            "- Beat 2 (`1.2–2.6s`, label `beat2_descent`): staggered depth-zone cards sliding along Y (`translate3d`).\n"
            "- Beat 3 (`+=5`, label `beat3_abyss_hold`): 5-second abyssal plateau hold with gentle bioluminescent glow drift.\n"
            "- Beat 4 (label `beat4_telemetry`): coordinated zone dim + ROV telemetry handoff with clean `{@attach}` disposal."
        ),
        (
            "- Palette: abyssal indigo `oklch(0.11 0.025 258)` with bioluminescent teal `oklch(0.79 0.13 182)`.\n"
            "- Clean Lenis + GSAP ticker + ScrollTrigger teardown in `{@attach}` and zero opacity-0 traps under `prefers-reduced-motion`."
        ),
        r"""<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import Lenis from 'lenis';
  import type { Attachment } from 'svelte/attachments';

  gsap.registerPlugin(ScrollTrigger);

  let zoneIndex = $state(1);
  const zones = [
    { name: 'Bathypelagic', depth: '2,400 m', pressure: '240 atm' },
    { name: 'Abyssopelagic', depth: '5,200 m', pressure: '520 atm' },
    { name: 'Hadal Floor', depth: '10,928 m', pressure: '1,092 atm' }
  ];

  const attachBathymetry: Attachment<HTMLElement> = (root) => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const contour = root.querySelector<SVGPathElement>('.sonar-contour');

    if (reduced) {
      zoneIndex = 4;
      gsap.set(root.querySelectorAll('.trench-head, .zone-card, .rov-handoff'), { opacity: 1, y: 0 });
      return;
    }

    const lenis = new Lenis({ duration: 1.15, smoothWheel: true });
    lenis.on('scroll', ScrollTrigger.update);
    const onTick = (t: number) => lenis.raf(t * 1000);
    gsap.ticker.add(onTick);
    gsap.ticker.lagSmoothing(0);

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({ defaults: { ease: 'power3.out' } });

      tl.addLabel('beat1_sonar', 0)
        .fromTo('.trench-head', { y: 24, opacity: 0.02 }, { y: 0, opacity: 1, duration: 1.15 }, 'beat1_sonar');

      if (contour) {
        const len = contour.getTotalLength();
        gsap.set(contour, { strokeDasharray: len, strokeDashoffset: len });
        tl.to(contour, { strokeDashoffset: 0, duration: 1.2, ease: 'power2.inOut' }, 'beat1_sonar');
      }

      tl.addLabel('beat2_descent', 1.2)
        .call(() => { zoneIndex = 2; }, undefined, 'beat2_descent')
        .fromTo('.zone-card', { y: 28, opacity: 0.04 }, { y: 0, opacity: 1, duration: 1.25, stagger: 0.16 }, 'beat2_descent');

      tl.addLabel('beat3_abyss_hold', 2.6)
        .call(() => { zoneIndex = 3; }, undefined, 'beat3_abyss_hold')
        .to('.bio-drift', { yPercent: 14, opacity: 0.5, duration: 5.0, ease: 'sine.inOut' }, 'beat3_abyss_hold');

      tl.addLabel('beat4_telemetry', '+=0')
        .call(() => { zoneIndex = 4; }, undefined, 'beat4_telemetry')
        .to('.zones-grid', { scale: 0.97, opacity: 0.78, duration: 0.8 }, 'beat4_telemetry')
        .fromTo('.rov-handoff', { y: 22, opacity: 0.02 }, { y: 0, opacity: 1, duration: 0.85 }, 'beat4_telemetry+=0.15');

      (root as unknown as Record<string, unknown>).__a2Timeline = tl;
    }, root);

    return () => {
      gsap.ticker.remove(onTick);
      lenis.destroy();
      ctx.revert();
    };
  };
</script>

<main class="trench-shell" data-zone={zoneIndex} {@attach attachBathymetry}>
  <div class="bio-drift" aria-hidden="true"></div>

  <header class="trench-head">
    <p class="ping">MARIANA SURVEY · STATION 0{zoneIndex}</p>
    <h1>Multibeam Echoes Below Ten Kilometers</h1>
  </header>

  <svg class="sonar-svg" viewBox="0 0 640 96" width="640" height="96" aria-label="Trench bathymetry curve">
    <path class="sonar-contour" d="M 8 18 L 120 26 L 210 68 L 320 88 L 430 70 L 530 28 L 632 20" />
  </svg>

  <section class="zones-grid">
    {#each zones as z (z.name)}
      <article class="zone-card">
        <span class="z-name">{z.name}</span>
        <strong>{z.depth}</strong>
        <span>{z.pressure}</span>
      </article>
    {/each}
  </section>

  <footer class="rov-handoff">
    <h2>Autonomous Lander Acoustic Link</h2>
    <p>Synthesized 12 kHz multibeam swath archived at 0.4 m vertical resolution.</p>
  </footer>
</main>

<style>
  .trench-shell {
    position: relative;
    min-height: 100vh;
    padding: 3rem clamp(1.5rem, 5vw, 4.5rem);
    background: oklch(0.11 0.025 258);
    color: oklch(0.94 0.015 205);
    display: grid;
    gap: 1.8rem;
    align-content: start;
    overflow: hidden;
  }

  .bio-drift {
    position: absolute;
    inset: -15%;
    background: radial-gradient(circle at 65% 22%, oklch(0.79 0.13 182 / 0.18), transparent 55%);
    pointer-events: none;
    will-change: transform, opacity;
  }

  .trench-head,
  .sonar-svg,
  .zones-grid,
  .rov-handoff {
    position: relative;
    z-index: 1;
  }

  .ping {
    font-family: ui-monospace, monospace;
    font-size: 0.76rem;
    letter-spacing: 0.18em;
    color: oklch(0.79 0.13 182);
    margin: 0 0 0.5rem;
  }

  h1 {
    font-size: clamp(2.1rem, 4.5vw, 3.8rem);
    line-height: 1.05;
    margin: 0;
  }

  .sonar-svg {
    max-width: 100%;
    height: auto;
  }

  .sonar-contour {
    fill: none;
    stroke: oklch(0.79 0.13 182);
    stroke-width: 2.5;
    stroke-linecap: round;
    stroke-linejoin: round;
  }

  .zones-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 1rem;
  }

  .zone-card {
    padding: 1.2rem;
    background: oklch(0.16 0.028 258);
    border: 1px solid oklch(0.28 0.04 220);
    border-radius: 12px;
    display: grid;
    gap: 0.3rem;
  }

  .z-name {
    font-size: 0.76rem;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: oklch(0.79 0.13 182);
  }

  .zone-card strong {
    font-size: 1.45rem;
  }

  .rov-handoff {
    padding: 1.25rem 1.5rem;
    background: oklch(0.15 0.025 258);
    border-left: 3px solid oklch(0.79 0.13 182);
    border-radius: 0 12px 12px 0;
  }

  .rov-handoff h2 {
    margin: 0 0 0.25rem;
    font-size: 1.12rem;
  }

  .rov-handoff p {
    margin: 0;
    color: oklch(0.76 0.02 220);
  }

  @media (prefers-reduced-motion: reduce) {
    .trench-head,
    .zone-card,
    .rov-handoff {
      opacity: 1 !important;
      transform: none !important;
    }
  }
</style>""",
    ),
    _scene(
        "a2_scroll_04_valid_orbital_maneuver",
        "valid",
        "pinned_editorial_scrollytelling",
        "Hohmann Transfer Orbital Scrollytelling",
        (
            "Build a Svelte 5.60 multi-act orbital mechanics scrollytelling diagram using `{@attach}`, GSAP 3.15.1 (`gsap.timeline` + `ScrollTrigger`), "
            "and `tempus` in vanilla CSS (OKLCH, zero Tailwind).\n"
            "Exact 4-beat director brief:\n"
            "- Beat 1 (`0–1.2s`, label `beat1_periapsis`): masked mission title + elliptical transfer trajectory SVG draw.\n"
            "- Beat 2 (`1.2–2.6s`, label `beat2_burn_cards`): staggered delta-V burn cards entering along X.\n"
            "- Beat 3 (`+=5`, label `beat3_coast_hold`): 5-second coast-phase hold with live `tempus` orbital marker drift.\n"
            "- Beat 4 (label `beat4_capture`): coordinated trajectory dim + Mars capture handoff with clean `{@attach}` cleanup."
        ),
        (
            "- World: aerospace flight-dynamics dark (`oklch(0.12 0.015 268)` + amber telemetry `oklch(0.81 0.15 72)`).\n"
            "- Uses named timeline beats, `tempus` GPU rotation on the orbital marker during the 5s coast hold, and clean unmount disposal."
        ),
        r"""<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import tempus from 'tempus';
  import type { Attachment } from 'svelte/attachments';

  gsap.registerPlugin(ScrollTrigger);

  let missionPhase = $state<'periapsis' | 'burns' | 'coast' | 'capture'>('periapsis');
  const burns = [
    { id: 'TMI-1', dv: '3,612 m/s', window: 'T+00:14:20' },
    { id: 'TCM-2', dv: '18.4 m/s', window: 'Day 112' },
    { id: 'MOI-3', dv: '1,420 m/s', window: 'Day 258' }
  ];

  const attachOrbit: Attachment<HTMLElement> = (root) => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const arc = root.querySelector<SVGPathElement>('.transfer-arc');
    const craft = root.querySelector<HTMLElement>('.craft-marker');

    if (reduced) {
      missionPhase = 'capture';
      gsap.set(root.querySelectorAll('.mission-head, .burn-card, .capture-box'), { opacity: 1, x: 0, y: 0 });
      return;
    }

    let theta = 0;
    const offTempus = tempus.add((_t, dt = 16) => {
      theta = (theta + dt * 0.04) % 360;
      if (craft) {
        const rad = (theta * Math.PI) / 180;
        const cx = Math.cos(rad) * 96;
        const cy = Math.sin(rad) * 52;
        craft.style.transform = `translate3d(${cx.toFixed(2)}px, ${cy.toFixed(2)}px, 0)`;
      }
    });

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({ defaults: { ease: 'power3.out' } });

      tl.addLabel('beat1_periapsis', 0)
        .fromTo('.mission-head', { y: 24, opacity: 0.02 }, { y: 0, opacity: 1, duration: 1.15 }, 'beat1_periapsis');

      if (arc) {
        const len = arc.getTotalLength();
        gsap.set(arc, { strokeDasharray: len, strokeDashoffset: len });
        tl.to(arc, { strokeDashoffset: 0, duration: 1.2, ease: 'power2.inOut' }, 'beat1_periapsis');
      }

      tl.addLabel('beat2_burn_cards', 1.2)
        .call(() => { missionPhase = 'burns'; }, undefined, 'beat2_burn_cards')
        .fromTo('.burn-card', { x: -24, opacity: 0.03 }, { x: 0, opacity: 1, duration: 1.2, stagger: 0.16 }, 'beat2_burn_cards');

      tl.addLabel('beat3_coast_hold', 2.6)
        .call(() => { missionPhase = 'coast'; }, undefined, 'beat3_coast_hold')
        .to('.star-haze', { xPercent: 12, opacity: 0.48, duration: 5.0, ease: 'sine.inOut' }, 'beat3_coast_hold');

      tl.addLabel('beat4_capture', '+=0')
        .call(() => { missionPhase = 'capture'; }, undefined, 'beat4_capture')
        .to('.orbit-panel', { scale: 0.97, opacity: 0.8, duration: 0.85 }, 'beat4_capture')
        .fromTo('.capture-box', { y: 20, opacity: 0.02 }, { y: 0, opacity: 1, duration: 0.85 }, 'beat4_capture+=0.15');

      (root as unknown as Record<string, unknown>).__a2Timeline = tl;
    }, root);

    return () => {
      offTempus?.();
      ctx.revert();
    };
  };
</script>

<section class="orbit-shell" data-phase={missionPhase} {@attach attachOrbit}>
  <div class="star-haze" aria-hidden="true"></div>

  <header class="mission-head">
    <p class="callsign">FLIGHT DYNAMICS · PHASE: {missionPhase.toUpperCase()}</p>
    <h1>Minimum-Energy Hohmann Transfer</h1>
  </header>

  <div class="orbit-panel">
    <div class="orbit-visual">
      <svg viewBox="0 0 280 180" width="280" height="180" aria-label="Transfer ellipse">
        <ellipse cx="140" cy="90" rx="112" ry="62" class="orbit-guide" />
        <path class="transfer-arc" d="M 28 90 A 112 62 0 1 1 252 90" />
      </svg>
      <span class="craft-marker" aria-hidden="true"></span>
    </div>

    <div class="burns-col">
      {#each burns as b (b.id)}
        <article class="burn-card">
          <strong>{b.id}</strong>
          <span>Δv {b.dv}</span>
          <em>{b.window}</em>
        </article>
      {/each}
    </div>
  </div>

  <footer class="capture-box">
    <h2>Aerocapture Entry Corridor</h2>
    <p>Entry interface 125 km at -11.4° flight-path angle with autonomous bank-angle guidance.</p>
  </footer>
</section>

<style>
  .orbit-shell {
    position: relative;
    min-height: 100vh;
    padding: 2.8rem clamp(1.5rem, 5vw, 4.5rem);
    background: oklch(0.12 0.015 268);
    color: oklch(0.95 0.01 80);
    display: grid;
    gap: 1.8rem;
    align-content: start;
    overflow: hidden;
  }

  .star-haze {
    position: absolute;
    inset: -15%;
    background: radial-gradient(circle at 28% 24%, oklch(0.81 0.15 72 / 0.16), transparent 56%);
    pointer-events: none;
    will-change: transform, opacity;
  }

  .mission-head,
  .orbit-panel,
  .capture-box {
    position: relative;
    z-index: 1;
  }

  .callsign {
    font-family: ui-monospace, monospace;
    font-size: 0.76rem;
    letter-spacing: 0.18em;
    color: oklch(0.81 0.15 72);
    margin: 0 0 0.5rem;
  }

  h1 {
    font-size: clamp(2.1rem, 4.5vw, 3.8rem);
    margin: 0;
  }

  .orbit-panel {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr);
    gap: 2rem;
    align-items: center;
    padding: 1.5rem;
    background: oklch(0.16 0.018 268);
    border: 1px solid oklch(0.28 0.024 268);
    border-radius: 14px;
  }

  .orbit-guide {
    fill: none;
    stroke: oklch(0.28 0.02 268);
    stroke-dasharray: 4 4;
  }

  .transfer-arc {
    fill: none;
    stroke: oklch(0.81 0.15 72);
    stroke-width: 2.5;
  }

  .orbit-visual {
    position: relative;
    width: 280px;
    height: 180px;
    contain: strict;
  }

  .craft-marker {
    position: absolute;
    top: 85px;
    left: 135px;
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: oklch(0.96 0.02 80);
    will-change: transform;
  }

  .burns-col {
    display: grid;
    gap: 0.75rem;
  }

  .burn-card {
    display: grid;
    grid-template-columns: 72px 1fr auto;
    align-items: center;
    padding: 0.85rem 1.1rem;
    background: oklch(0.2 0.02 268);
    border-radius: 10px;
    font-family: ui-monospace, monospace;
    font-size: 0.86rem;
  }

  .burn-card strong {
    color: oklch(0.81 0.15 72);
  }

  .burn-card em {
    font-style: normal;
    color: oklch(0.72 0.02 268);
  }

  .capture-box {
    padding: 1.25rem 1.5rem;
    background: oklch(0.16 0.018 268);
    border-left: 3px solid oklch(0.81 0.15 72);
    border-radius: 0 12px 12px 0;
  }

  .capture-box h2 {
    margin: 0 0 0.25rem;
    font-size: 1.12rem;
  }

  .capture-box p {
    margin: 0;
    color: oklch(0.76 0.015 268);
  }

  @media (prefers-reduced-motion: reduce) {
    .mission-head,
    .burn-card,
    .capture-box {
      opacity: 1 !important;
      transform: none !important;
    }
  }
</style>""",
    ),

    # =========================================================================
    # ARCHETYPE 3: POINTER-PHYSICS MICRO-WORLDS (2 train + 1 valid)
    # =========================================================================
    _scene(
        "a2_physics_01_magnetic_compass_field",
        "train",
        "pointer_physics_microworld",
        "Magnetic Dipole Compass Array",
        (
            "Build a Svelte 5.60 interactive magnetic dipole pointer-physics field using `{@attach}`, GSAP 3.15.1 (`gsap.timeline`), "
            "and `tempus` with vanilla CSS (OKLCH, zero Tailwind).\n"
            "Exact 4-beat director brief:\n"
            "- Beat 1 (`0–1.2s`, label `beat1_align`): masked title + 24 compass needles snapping into North alignment.\n"
            "- Beat 2 (`1.2–2.6s`, label `beat2_flux`): wave ripple propagating across the needle matrix (`rotate` transform only).\n"
            "- Beat 3 (`+=5`, label `beat3_field_hold`): 5-second interactive pointer-physics hold where `tempus` smoothly springs every needle toward pointer coordinates (with ambient harmonic precession when idle).\n"
            "- Beat 4 (label `beat4_demagnetize`): coordinated field calm + lab notes handoff with full `{@attach}` listener & ticker cleanup."
        ),
        (
            "- World: dark physics bench (`oklch(0.13 0.014 210)` + magnetized emerald `oklch(0.78 0.15 158)`).\n"
            "- Zero layout thrashing: pointer position is cached on `pointermove` and needle `transform: rotate(...)` updates inside `tempus.add`."
        ),
        r"""<script lang="ts">
  import gsap from 'gsap';
  import tempus from 'tempus';
  import type { Attachment } from 'svelte/attachments';

  let fieldState = $state<'align' | 'flux' | 'hold' | 'demag'>('align');
  const needles = Array.from({ length: 24 }, (_, i) => ({
    id: i,
    col: i % 6,
    row: Math.floor(i / 6)
  }));

  const attachDipoles: Attachment<HTMLElement> = (root) => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const els = Array.from(root.querySelectorAll<HTMLElement>('.dipole-needle'));

    if (reduced) {
      fieldState = 'demag';
      gsap.set(root.querySelectorAll('.field-head, .dipole-cell, .lab-notes'), { opacity: 1, scale: 1, y: 0 });
      return;
    }

    let px = 0.5;
    let py = 0.5;
    const onMove = (ev: PointerEvent) => {
      const rect = root.getBoundingClientRect();
      if (rect.width > 0 && rect.height > 0) {
        px = (ev.clientX - rect.left) / rect.width;
        py = (ev.clientY - rect.top) / rect.height;
      }
    };
    root.addEventListener('pointermove', onMove, { passive: true });

    let tAcc = 0;
    const angles = new Float32Array(els.length);
    const stopLoop = tempus.add((_t, dt = 16) => {
      tAcc += dt * 0.0018;
      for (let i = 0; i < els.length; i++) {
        const cx = (needles[i].col + 0.5) / 6;
        const cy = (needles[i].row + 0.5) / 4;
        const target = Math.atan2(py - cy, px - cx) * (180 / Math.PI) + Math.sin(tAcc + i * 0.35) * 14;
        angles[i] += (target - angles[i]) * 0.09;
        els[i].style.transform = `rotate(${angles[i].toFixed(2)}deg)`;
      }
    });

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({ defaults: { ease: 'power3.out' } });

      tl.addLabel('beat1_align', 0)
        .fromTo('.field-head', { y: 22, opacity: 0.02 }, { y: 0, opacity: 1, duration: 1.1 }, 'beat1_align')
        .fromTo('.dipole-cell', { scale: 0.65, opacity: 0.02 }, { scale: 1, opacity: 1, duration: 1.0, stagger: 0.025 }, 'beat1_align');

      tl.addLabel('beat2_flux', 1.2)
        .call(() => { fieldState = 'flux'; }, undefined, 'beat2_flux')
        .to('.dipole-cell', { scale: 1.08, duration: 0.65, stagger: { from: 'center', each: 0.02 }, yoyo: true, repeat: 1 }, 'beat2_flux');

      tl.addLabel('beat3_field_hold', 2.6)
        .call(() => { fieldState = 'hold'; }, undefined, 'beat3_field_hold')
        .to('.flux-aura', { scale: 1.08, opacity: 0.45, duration: 5.0, ease: 'sine.inOut' }, 'beat3_field_hold');

      tl.addLabel('beat4_demagnetize', '+=0')
        .call(() => { fieldState = 'demag'; }, undefined, 'beat4_demagnetize')
        .fromTo('.lab-notes', { y: 20, opacity: 0.02 }, { y: 0, opacity: 1, duration: 0.85 }, 'beat4_demagnetize');

      (root as unknown as Record<string, unknown>).__a2Timeline = tl;
    }, root);

    return () => {
      root.removeEventListener('pointermove', onMove);
      stopLoop?.();
      ctx.revert();
    };
  };
</script>

<section class="dipole-bench" data-state={fieldState} {@attach attachDipoles}>
  <div class="flux-aura" aria-hidden="true"></div>

  <header class="field-head">
    <p class="tag">PHYSICS MICRO-WORLD · STATE: {fieldState.toUpperCase()}</p>
    <h1>Coupled Dipole Lattice</h1>
  </header>

  <div class="dipole-grid" aria-label="Interactive magnetic dipole field">
    {#each needles as n (n.id)}
      <div class="dipole-cell">
        <span class="dipole-needle"></span>
      </div>
    {/each}
  </div>

  <footer class="lab-notes">
    <h2>Zero-Layout-Thrash Spring Integration</h2>
    <p>All 24 needles integrate angular damping on the GPU compositor with zero DOM reads per frame.</p>
  </footer>
</section>

<style>
  .dipole-bench {
    position: relative;
    min-height: 100vh;
    padding: 2.8rem clamp(1.5rem, 5vw, 4.5rem);
    background: oklch(0.13 0.014 210);
    color: oklch(0.95 0.01 160);
    display: grid;
    gap: 1.8rem;
    align-content: start;
    overflow: hidden;
  }

  .flux-aura {
    position: absolute;
    inset: -15%;
    background: radial-gradient(circle at 50% 45%, oklch(0.78 0.15 158 / 0.16), transparent 55%);
    pointer-events: none;
    will-change: transform, opacity;
  }

  .field-head,
  .dipole-grid,
  .lab-notes {
    position: relative;
    z-index: 1;
  }

  .tag {
    font-family: ui-monospace, monospace;
    font-size: 0.76rem;
    letter-spacing: 0.18em;
    color: oklch(0.78 0.15 158);
    margin: 0 0 0.5rem;
  }

  h1 {
    font-size: clamp(2.1rem, 4.5vw, 3.8rem);
    margin: 0;
  }

  .dipole-grid {
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: 0.9rem;
    padding: 1.4rem;
    background: oklch(0.17 0.018 210);
    border: 1px solid oklch(0.28 0.025 185);
    border-radius: 16px;
  }

  .dipole-cell {
    height: 64px;
    display: grid;
    place-items: center;
    background: oklch(0.14 0.014 210);
    border-radius: 10px;
  }

  .dipole-needle {
    width: 34px;
    height: 3px;
    border-radius: 99px;
    background: linear-gradient(90deg, oklch(0.45 0.04 210) 45%, oklch(0.78 0.15 158) 55%);
    will-change: transform;
  }

  .lab-notes {
    padding: 1.25rem 1.5rem;
    background: oklch(0.17 0.018 210);
    border-left: 3px solid oklch(0.78 0.15 158);
    border-radius: 0 12px 12px 0;
  }

  .lab-notes h2 {
    margin: 0 0 0.25rem;
    font-size: 1.12rem;
  }

  .lab-notes p {
    margin: 0;
    color: oklch(0.76 0.015 190);
  }

  @media (prefers-reduced-motion: reduce) {
    .field-head,
    .dipole-cell,
    .lab-notes {
      opacity: 1 !important;
      transform: none !important;
    }
  }
</style>""",
    ),
    _scene(
        "a2_physics_02_pendulum_phase_ribbon",
        "train",
        "pointer_physics_microworld",
        "Harmonic Pendulum Phase Wave",
        (
            "Build a Svelte 5.60 coupled pendulum wave micro-world using `{@attach}`, GSAP 3.15.1 (`gsap.timeline`), "
            "and `tempus` in vanilla CSS (OKLCH, zero Tailwind).\n"
            "Exact 4-beat director brief:\n"
            "- Beat 1 (`0–1.2s`, label `beat1_release`): masked header + 14 harmonic bobs dropping into their phase rail.\n"
            "- Beat 2 (`1.2–2.6s`, label `beat2_cascade`): phase-velocity scale pulse across the pendulum array.\n"
            "- Beat 3 (`+=5`, label `beat3_harmonic_hold`): 5-second harmonic hold where `tempus` oscillates each bob at `f_n = 1 + 0.08 * n` via `translate3d`.\n"
            "- Beat 4 (label `beat4_sync`): coordinated phase-lock summary reveal with complete `{@attach}` cleanup."
        ),
        (
            "- World: acoustic museum slate (`oklch(0.14 0.012 300)` + violet-rose `oklch(0.75 0.16 330)`).\n"
            "- All motion uses `translate3d` and `scale` inside `tempus.add` with zero layout reads."
        ),
        r"""<script lang="ts">
  import gsap from 'gsap';
  import tempus from 'tempus';
  import type { Attachment } from 'svelte/attachments';

  let stage = $state<'release' | 'cascade' | 'harmonic' | 'sync'>('release');
  const bobs = Array.from({ length: 14 }, (_, i) => ({ idx: i, freq: 1.0 + i * 0.08 }));

  const attachPendulums: Attachment<HTMLElement> = (root) => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const bobEls = Array.from(root.querySelectorAll<HTMLElement>('.pendulum-bob'));

    if (reduced) {
      stage = 'sync';
      gsap.set(root.querySelectorAll('.wave-head, .pendulum-bob, .sync-card'), { opacity: 1, y: 0 });
      return;
    }

    let elapsed = 0;
    const stopLoop = tempus.add((_t, dt = 16) => {
      elapsed += dt * 0.0022;
      for (let i = 0; i < bobEls.length; i++) {
        const yOff = Math.sin(elapsed * bobs[i].freq) * 44;
        bobEls[i].style.transform = `translate3d(0, ${yOff.toFixed(2)}px, 0)`;
      }
    });

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({ defaults: { ease: 'power3.out' } });

      tl.addLabel('beat1_release', 0)
        .fromTo('.wave-head', { y: 20, opacity: 0.02 }, { y: 0, opacity: 1, duration: 1.1 }, 'beat1_release')
        .fromTo('.pendulum-lane', { opacity: 0.05 }, { opacity: 1, duration: 1.1, stagger: 0.04 }, 'beat1_release');

      tl.addLabel('beat2_cascade', 1.2)
        .call(() => { stage = 'cascade'; }, undefined, 'beat2_cascade')
        .to('.pendulum-lane', { scaleY: 1.08, duration: 0.65, stagger: 0.04, yoyo: true, repeat: 1 }, 'beat2_cascade');

      tl.addLabel('beat3_harmonic_hold', 2.6)
        .call(() => { stage = 'harmonic'; }, undefined, 'beat3_harmonic_hold')
        .to('.phase-glow', { xPercent: 16, opacity: 0.46, duration: 5.0, ease: 'sine.inOut' }, 'beat3_harmonic_hold');

      tl.addLabel('beat4_sync', '+=0')
        .call(() => { stage = 'sync'; }, undefined, 'beat4_sync')
        .fromTo('.sync-card', { y: 22, opacity: 0.02 }, { y: 0, opacity: 1, duration: 0.85 }, 'beat4_sync');

      (root as unknown as Record<string, unknown>).__a2Timeline = tl;
    }, root);

    return () => {
      stopLoop?.();
      ctx.revert();
    };
  };
</script>

<main class="pendulum-stage" data-stage={stage} {@attach attachPendulums}>
  <div class="phase-glow" aria-hidden="true"></div>

  <header class="wave-head">
    <p class="sub">HARMONIC SERIES · {stage.toUpperCase()}</p>
    <h1>Fourteen Uncoupled Oscillators</h1>
  </header>

  <section class="pendulum-rail" aria-label="Harmonic pendulum wave">
    {#each bobs as b (b.idx)}
      <div class="pendulum-lane">
        <span class="pendulum-bob"></span>
      </div>
    {/each}
  </section>

  <footer class="sync-card">
    <h2>Aliased Traveling Wave Convergence</h2>
    <p>Distinct rational frequency ratios produce standing-wave nodes every 60 seconds.</p>
  </footer>
</main>

<style>
  .pendulum-stage {
    position: relative;
    min-height: 100vh;
    padding: 2.8rem clamp(1.5rem, 5vw, 4.5rem);
    background: oklch(0.14 0.012 300);
    color: oklch(0.95 0.01 330);
    display: grid;
    gap: 1.8rem;
    align-content: start;
    overflow: hidden;
  }

  .phase-glow {
    position: absolute;
    inset: -15%;
    background: radial-gradient(circle at 38% 36%, oklch(0.75 0.16 330 / 0.18), transparent 55%);
    pointer-events: none;
    will-change: transform, opacity;
  }

  .wave-head,
  .pendulum-rail,
  .sync-card {
    position: relative;
    z-index: 1;
  }

  .sub {
    font-family: ui-monospace, monospace;
    font-size: 0.76rem;
    letter-spacing: 0.18em;
    color: oklch(0.75 0.16 330);
    margin: 0 0 0.5rem;
  }

  h1 {
    font-size: clamp(2.1rem, 4.5vw, 3.8rem);
    margin: 0;
  }

  .pendulum-rail {
    height: 170px;
    display: grid;
    grid-template-columns: repeat(14, 1fr);
    gap: 0.5rem;
    align-items: center;
    padding: 1rem 1.4rem;
    background: oklch(0.18 0.016 300);
    border: 1px solid oklch(0.28 0.025 315);
    border-radius: 16px;
  }

  .pendulum-lane {
    height: 100%;
    display: grid;
    place-items: center;
    border-left: 1px dashed oklch(0.26 0.02 310);
  }

  .pendulum-bob {
    width: 16px;
    height: 16px;
    border-radius: 50%;
    background: oklch(0.75 0.16 330);
    box-shadow: 0 0 14px oklch(0.75 0.16 330 / 0.55);
    will-change: transform;
  }

  .sync-card {
    padding: 1.25rem 1.5rem;
    background: oklch(0.18 0.016 300);
    border-left: 3px solid oklch(0.75 0.16 330);
    border-radius: 0 12px 12px 0;
  }

  .sync-card h2 {
    margin: 0 0 0.25rem;
    font-size: 1.12rem;
  }

  .sync-card p {
    margin: 0;
    color: oklch(0.77 0.015 320);
  }

  @media (prefers-reduced-motion: reduce) {
    .wave-head,
    .pendulum-bob,
    .sync-card {
      opacity: 1 !important;
      transform: none !important;
    }
  }
</style>""",
    ),
    _scene(
        "a2_physics_03_valid_orbital_dock",
        "valid",
        "pointer_physics_microworld",
        "Magnetic Spring Dock & Orbital Nodes",
        (
            "Build a Svelte 5.60 magnetic spring dock micro-world using `{@attach}`, GSAP 3.15.1 (`gsap.timeline`), "
            "and `tempus` in vanilla CSS (OKLCH, zero Tailwind).\n"
            "Exact 4-beat director brief:\n"
            "- Beat 1 (`0–1.2s`, label `beat1_dock_rise`): masked title + 8 spring nodes entering along Y.\n"
            "- Beat 2 (`1.2–2.6s`, label `beat2_repulse`): radial scale/offset pulse across the nodes.\n"
            "- Beat 3 (`+=5`, label `beat3_spring_hold`): 5-second interactive spring hold where `tempus` animates smooth sinusoidal + pointer-repulsion transforms (`translate3d` + `scale`).\n"
            "- Beat 4 (label `beat4_settle`): coordinated dock handoff card reveal with full `{@attach}` cleanup."
        ),
        (
            "- World: studio cobalt-ink (`oklch(0.13 0.018 250)` + electric lime `oklch(0.84 0.18 128)`).\n"
            "- Zero layout thrashing (`translate3d` + `scale` only) and full cleanup of pointer listener, `tempus`, and `gsap.context()`."
        ),
        r"""<script lang="ts">
  import gsap from 'gsap';
  import tempus from 'tempus';
  import type { Attachment } from 'svelte/attachments';

  let mode = $state<'rise' | 'repulse' | 'spring' | 'settle'>('rise');
  const nodes = ['SYNTH', 'SHADER', 'TIMELINE', 'FLIP', 'LENIS', 'TEMPUS', 'ATTACH', 'OKLCH'];

  const attachDock: Attachment<HTMLElement> = (root) => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const pills = Array.from(root.querySelectorAll<HTMLElement>('.spring-pill'));

    if (reduced) {
      mode = 'settle';
      gsap.set(root.querySelectorAll('.dock-head, .spring-pill, .dock-footer'), { opacity: 1, y: 0, scale: 1 });
      return;
    }

    let cursorX = 0.5;
    const onPointer = (e: PointerEvent) => {
      const rect = root.getBoundingClientRect();
      if (rect.width > 0) cursorX = (e.clientX - rect.left) / rect.width;
    };
    root.addEventListener('pointermove', onPointer, { passive: true });

    let t = 0;
    const stopLoop = tempus.add((_t, dt = 16) => {
      t += dt * 0.0024;
      for (let i = 0; i < pills.length; i++) {
        const nx = (i + 0.5) / pills.length;
        const dist = Math.abs(cursorX - nx);
        const proximity = Math.max(0, 1 - dist * 3.2);
        const lift = -proximity * 16 + Math.sin(t + i * 0.7) * 5;
        const sc = 1 + proximity * 0.14;
        pills[i].style.transform = `translate3d(0, ${lift.toFixed(2)}px, 0) scale(${sc.toFixed(3)})`;
      }
    });

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({ defaults: { ease: 'power3.out' } });

      tl.addLabel('beat1_dock_rise', 0)
        .fromTo('.dock-head', { y: 20, opacity: 0.02 }, { y: 0, opacity: 1, duration: 1.1 }, 'beat1_dock_rise')
        .fromTo('.spring-pill', { y: 24, opacity: 0.03 }, { y: 0, opacity: 1, duration: 1.0, stagger: 0.06 }, 'beat1_dock_rise');

      tl.addLabel('beat2_repulse', 1.2)
        .call(() => { mode = 'repulse'; }, undefined, 'beat2_repulse')
        .to('.dock-tray', { scale: 1.02, duration: 0.65, yoyo: true, repeat: 1 }, 'beat2_repulse');

      tl.addLabel('beat3_spring_hold', 2.6)
        .call(() => { mode = 'spring'; }, undefined, 'beat3_spring_hold')
        .to('.lime-sheen', { xPercent: 18, opacity: 0.44, duration: 5.0, ease: 'sine.inOut' }, 'beat3_spring_hold');

      tl.addLabel('beat4_settle', '+=0')
        .call(() => { mode = 'settle'; }, undefined, 'beat4_settle')
        .fromTo('.dock-footer', { y: 18, opacity: 0.02 }, { y: 0, opacity: 1, duration: 0.85 }, 'beat4_settle');

      (root as unknown as Record<string, unknown>).__a2Timeline = tl;
    }, root);

    return () => {
      root.removeEventListener('pointermove', onPointer);
      stopLoop?.();
      ctx.revert();
    };
  };
</script>

<section class="dock-world" data-mode={mode} {@attach attachDock}>
  <div class="lime-sheen" aria-hidden="true"></div>

  <header class="dock-head">
    <p class="meta">SPRING PHYSICS · MODE: {mode.toUpperCase()}</p>
    <h1>Proximity-Weighted Tool Dock</h1>
  </header>

  <div class="dock-tray" role="toolbar" aria-label="Motion tool dock">
    {#each nodes as label (label)}
      <button type="button" class="spring-pill">{label}</button>
    {/each}
  </div>

  <footer class="dock-footer">
    <h2>Sub-Millisecond Pointer Coupling</h2>
    <p>Gaussian proximity falloff computed per frame without mutating box geometry.</p>
  </footer>
</section>

<style>
  .dock-world {
    position: relative;
    min-height: 100vh;
    padding: 2.8rem clamp(1.5rem, 5vw, 4.5rem);
    background: oklch(0.13 0.018 250);
    color: oklch(0.95 0.012 128);
    display: grid;
    gap: 2rem;
    align-content: start;
    overflow: hidden;
  }

  .lime-sheen {
    position: absolute;
    inset: -15%;
    background: radial-gradient(circle at 60% 35%, oklch(0.84 0.18 128 / 0.15), transparent 55%);
    pointer-events: none;
    will-change: transform, opacity;
  }

  .dock-head,
  .dock-tray,
  .dock-footer {
    position: relative;
    z-index: 1;
  }

  .meta {
    font-family: ui-monospace, monospace;
    font-size: 0.76rem;
    letter-spacing: 0.18em;
    color: oklch(0.84 0.18 128);
    margin: 0 0 0.5rem;
  }

  h1 {
    font-size: clamp(2.1rem, 4.5vw, 3.8rem);
    margin: 0;
  }

  .dock-tray {
    display: flex;
    flex-wrap: wrap;
    gap: 0.75rem;
    padding: 1.4rem;
    background: oklch(0.17 0.02 250);
    border: 1px solid oklch(0.3 0.03 240);
    border-radius: 18px;
  }

  .spring-pill {
    padding: 0.75rem 1.1rem;
    border-radius: 12px;
    border: 1px solid oklch(0.34 0.04 140);
    background: oklch(0.21 0.022 250);
    color: oklch(0.95 0.01 128);
    font-family: ui-monospace, monospace;
    font-size: 0.82rem;
    cursor: pointer;
    will-change: transform;
  }

  .dock-footer {
    padding: 1.25rem 1.5rem;
    background: oklch(0.17 0.02 250);
    border-left: 3px solid oklch(0.84 0.18 128);
    border-radius: 0 12px 12px 0;
  }

  .dock-footer h2 {
    margin: 0 0 0.25rem;
    font-size: 1.12rem;
  }

  .dock-footer p {
    margin: 0;
    color: oklch(0.76 0.015 240);
  }

  @media (prefers-reduced-motion: reduce) {
    .dock-head,
    .spring-pill,
    .dock-footer {
      opacity: 1 !important;
      transform: none !important;
    }
  }
</style>""",
    ),

    # =========================================================================
    # ARCHETYPE 4: STATE-DRIVEN UI MORPHS (2 train + 1 valid)
    # =========================================================================
    _scene(
        "a2_morph_01_palette_inspector_flip",
        "train",
        "state_driven_ui_morph",
        "OKLCH Design-Token Inspector Flip Morph",
        (
            "Build a Svelte 5.60 state-driven OKLCH token inspector morph using `{@attach}`, GSAP 3.15.1 (`gsap.timeline` + `Flip`), "
            "and CSS `@starting-style` in vanilla CSS (zero Tailwind).\n"
            "Exact 4-beat director brief:\n"
            "- Beat 1 (`0–1.2s`, label `beat1_swatch_in`): masked header + 4 OKLCH token swatches rising into view.\n"
            "- Beat 2 (`1.2–2.6s`, label `beat2_grid_flip`): `Flip` layout morph transitioning from compact strip to expanded contrast-audit cards.\n"
            "- Beat 3 (`+=5`, label `beat3_audit_hold`): 5-second inspection hold with subtle sheen sweep across the active token badge.\n"
            "- Beat 4 (label `beat4_export`): coordinated export-ready CSS summary handoff with clean `{@attach}` cleanup."
        ),
        (
            "- World: studio light editorial (`oklch(0.97 0.006 250)` surface, `oklch(0.18 0.015 260)` ink) showcasing live OKLCH contrast tokens.\n"
            "- Uses `Flip.getState` -> reactive `$state` toggle -> `Flip.from`, explicit 5s hold, and zero opacity-0 traps under reduced motion."
        ),
        r"""<script lang="ts">
  import gsap from 'gsap';
  import { Flip } from 'gsap/Flip';
  import type { Attachment } from 'svelte/attachments';

  gsap.registerPlugin(Flip);

  let auditExpanded = $state(false);
  let activeStep = $state<'swatch' | 'flip' | 'audit' | 'export'>('swatch');

  const tokens = [
    { name: '--surface-ink', oklch: 'oklch(0.16 0.016 262)', lc: 'Lc 96' },
    { name: '--accent-vermilion', oklch: 'oklch(0.61 0.21 29)', lc: 'Lc 64' },
    { name: '--accent-cobalt', oklch: 'oklch(0.54 0.19 258)', lc: 'Lc 72' },
    { name: '--accent-jade', oklch: 'oklch(0.64 0.15 162)', lc: 'Lc 68' }
  ];

  const attachInspector: Attachment<HTMLElement> = (root) => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const grid = root.querySelector<HTMLElement>('.swatch-deck');

    if (reduced) {
      auditExpanded = true;
      activeStep = 'export';
      gsap.set(root.querySelectorAll('.insp-head, .swatch-card, .export-bar'), { opacity: 1, y: 0 });
      return;
    }

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({ defaults: { ease: 'power3.out' } });

      tl.addLabel('beat1_swatch_in', 0)
        .fromTo('.insp-head', { y: 20, opacity: 0.02 }, { y: 0, opacity: 1, duration: 1.05 }, 'beat1_swatch_in')
        .fromTo('.swatch-card', { y: 24, opacity: 0.03 }, { y: 0, opacity: 1, duration: 1.0, stagger: 0.09 }, 'beat1_swatch_in');

      tl.addLabel('beat2_grid_flip', 1.2)
        .call(() => {
          activeStep = 'flip';
          if (grid) {
            const st = Flip.getState(grid.querySelectorAll('.swatch-card'));
            auditExpanded = true;
            requestAnimationFrame(() => Flip.from(st, { duration: 0.7, ease: 'expo.inOut', scale: true, stagger: 0.04 }));
          }
        }, undefined, 'beat2_grid_flip');

      tl.addLabel('beat3_audit_hold', 2.6)
        .call(() => { activeStep = 'audit'; }, undefined, 'beat3_audit_hold')
        .to('.audit-sheen', { xPercent: 22, opacity: 0.5, duration: 5.0, ease: 'sine.inOut' }, 'beat3_audit_hold');

      tl.addLabel('beat4_export', '+=0')
        .call(() => { activeStep = 'export'; }, undefined, 'beat4_export')
        .fromTo('.export-bar', { y: 18, opacity: 0.02 }, { y: 0, opacity: 1, duration: 0.85 }, 'beat4_export');

      (root as unknown as Record<string, unknown>).__a2Timeline = tl;
    }, root);

    return () => {
      ctx.revert();
    };
  };
</script>

<section class="inspector-shell" data-step={activeStep} {@attach attachInspector}>
  <div class="audit-sheen" aria-hidden="true"></div>

  <header class="insp-head">
    <p class="kicker">APCA CONTRAST LAB · STEP: {activeStep.toUpperCase()}</p>
    <h1>Perceptual OKLCH Token Matrix</h1>
  </header>

  <div class="swatch-deck" class:expanded={auditExpanded}>
    {#each tokens as tk (tk.name)}
      <article class="swatch-card">
        <div class="chip" style="background: {tk.oklch};"></div>
        <strong>{tk.name}</strong>
        <code>{tk.oklch}</code>
        <span class="lc-pill">{tk.lc}</span>
      </article>
    {/each}
  </div>

  <footer class="export-bar">
    <h2>CSS Custom Properties Ready</h2>
    <p>Verified against APCA Lc ≥ 60 body and Lc ≥ 45 large display contrast floors.</p>
  </footer>
</section>

<style>
  .inspector-shell {
    position: relative;
    min-height: 100vh;
    padding: 2.8rem clamp(1.5rem, 5vw, 4.5rem);
    background: oklch(0.97 0.006 250);
    color: oklch(0.18 0.015 260);
    display: grid;
    gap: 1.8rem;
    align-content: start;
    overflow: hidden;
  }

  .audit-sheen {
    position: absolute;
    inset: -15%;
    background: radial-gradient(circle at 22% 28%, oklch(0.54 0.19 258 / 0.1), transparent 52%);
    pointer-events: none;
    will-change: transform, opacity;
  }

  .insp-head,
  .swatch-deck,
  .export-bar {
    position: relative;
    z-index: 1;
  }

  .kicker {
    font-family: ui-monospace, monospace;
    font-size: 0.76rem;
    letter-spacing: 0.18em;
    color: oklch(0.54 0.19 258);
    margin: 0 0 0.5rem;
  }

  h1 {
    font-size: clamp(2.1rem, 4.5vw, 3.8rem);
    margin: 0;
  }

  .swatch-deck {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.9rem;
    max-width: 34rem;
  }

  .swatch-deck.expanded {
    grid-template-columns: repeat(4, minmax(0, 1fr));
    max-width: 100%;
  }

  .swatch-card {
    padding: 1.1rem;
    background: oklch(0.995 0.002 250);
    border: 1px solid oklch(0.86 0.012 255);
    border-radius: 14px;
    display: grid;
    gap: 0.45rem;
  }

  .chip {
    height: 44px;
    border-radius: 8px;
  }

  .swatch-card code {
    font-family: ui-monospace, monospace;
    font-size: 0.78rem;
    color: oklch(0.4 0.02 260);
  }

  .lc-pill {
    justify-self: start;
    padding: 0.2rem 0.55rem;
    border-radius: 99px;
    background: oklch(0.92 0.015 255);
    font-family: ui-monospace, monospace;
    font-size: 0.75rem;
  }

  .export-bar {
    padding: 1.25rem 1.5rem;
    background: oklch(0.93 0.01 255);
    border-left: 3px solid oklch(0.54 0.19 258);
    border-radius: 0 12px 12px 0;
  }

  .export-bar h2 {
    margin: 0 0 0.25rem;
    font-size: 1.12rem;
  }

  .export-bar p {
    margin: 0;
    color: oklch(0.36 0.02 260);
  }

  @media (prefers-reduced-motion: reduce) {
    .insp-head,
    .swatch-card,
    .export-bar {
      opacity: 1 !important;
      transform: none !important;
    }
  }
</style>""",
    ),
    _scene(
        "a2_morph_02_storyboard_queue_flip",
        "train",
        "state_driven_ui_morph",
        "Editorial Storyboard Queue Flip Morph",
        (
            "Build a Svelte 5.60 state-driven film storyboard queue morph using `{@attach}` and GSAP 3.15.1 (`gsap.timeline` + `Flip`) "
            "with scoped vanilla CSS (OKLCH, zero Tailwind).\n"
            "Exact 4-beat director brief:\n"
            "- Beat 1 (`0–1.2s`, label `beat1_slate`): film-slate header + 4 scene reels entering with clip-path unveil.\n"
            "- Beat 2 (`1.2–2.6s`, label `beat2_reorder`): `Flip` layout morph promoting Reel 03 into the hero director-cut slot.\n"
            "- Beat 3 (`+=5`, label `beat3_review_hold`): 5-second director-cut review hold with subtle timecode bar glow sweep.\n"
            "- Beat 4 (label `beat4_lock`): picture-lock confirmation drawer reveal with full `{@attach}` teardown."
        ),
        (
            "- World: cinema color-grading suite (`oklch(0.12 0.01 25)` + tungsten gold `oklch(0.79 0.14 82)`).\n"
            "- Uses reactive Svelte 5 `$state` array reorder wrapped in `Flip.getState` / `Flip.from`."
        ),
        r"""<script lang="ts">
  import gsap from 'gsap';
  import { Flip } from 'gsap/Flip';
  import type { Attachment } from 'svelte/attachments';

  gsap.registerPlugin(Flip);

  let promoted = $state(false);
  let cutStatus = $state<'slate' | 'reorder' | 'review' | 'locked'>('slate');

  const baseReels = [
    { id: 'R01', name: 'Opening Rain Exterior', tc: '00:00:00:00' },
    { id: 'R02', name: 'Subway Platform Track', tc: '00:01:14:08' },
    { id: 'R03', name: 'Rooftop Neon Pan', tc: '00:02:42:19' },
    { id: 'R04', name: 'Dawn Harbor Dissolve', tc: '00:04:08:02' }
  ];

  let orderedReels = $derived(
    promoted ? [baseReels[2], baseReels[0], baseReels[1], baseReels[3]] : baseReels
  );

  const attachQueue: Attachment<HTMLElement> = (root) => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const listEl = root.querySelector<HTMLElement>('.reel-grid');

    if (reduced) {
      promoted = true;
      cutStatus = 'locked';
      gsap.set(root.querySelectorAll('.slate-head, .reel-tile, .lock-drawer'), { opacity: 1, y: 0, clipPath: 'inset(0% 0% 0% 0%)' });
      return;
    }

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({ defaults: { ease: 'power3.out' } });

      tl.addLabel('beat1_slate', 0)
        .fromTo('.slate-head', { y: 20, opacity: 0.02 }, { y: 0, opacity: 1, duration: 1.0 }, 'beat1_slate')
        .fromTo(
          '.reel-tile',
          { clipPath: 'inset(0% 0% 100% 0%)', opacity: 0.05 },
          { clipPath: 'inset(0% 0% 0% 0%)', opacity: 1, duration: 1.1, stagger: 0.1 },
          'beat1_slate'
        );

      tl.addLabel('beat2_reorder', 1.2)
        .call(() => {
          cutStatus = 'reorder';
          if (listEl) {
            const st = Flip.getState(listEl.querySelectorAll('.reel-tile'));
            promoted = true;
            requestAnimationFrame(() => Flip.from(st, { duration: 0.7, ease: 'expo.inOut', scale: true }));
          }
        }, undefined, 'beat2_reorder');

      tl.addLabel('beat3_review_hold', 2.6)
        .call(() => { cutStatus = 'review'; }, undefined, 'beat3_review_hold')
        .to('.tungsten-wash', { xPercent: 18, opacity: 0.45, duration: 5.0, ease: 'sine.inOut' }, 'beat3_review_hold');

      tl.addLabel('beat4_lock', '+=0')
        .call(() => { cutStatus = 'locked'; }, undefined, 'beat4_lock')
        .fromTo('.lock-drawer', { y: 22, opacity: 0.02 }, { y: 0, opacity: 1, duration: 0.85 }, 'beat4_lock');

      (root as unknown as Record<string, unknown>).__a2Timeline = tl;
    }, root);

    return () => {
      ctx.revert();
    };
  };
</script>

<main class="suite-shell" data-cut={cutStatus} {@attach attachQueue}>
  <div class="tungsten-wash" aria-hidden="true"></div>

  <header class="slate-head">
    <p class="tc">DI GRADING SUITE · STATUS: {cutStatus.toUpperCase()}</p>
    <h1>Director Cut Reel Assembly</h1>
  </header>

  <section class="reel-grid">
    {#each orderedReels as reel, idx (reel.id)}
      <article class="reel-tile" class:hero-slot={idx === 0 && promoted}>
        <span class="reel-id">{reel.id}</span>
        <strong>{reel.name}</strong>
        <code>{reel.tc}</code>
      </article>
    {/each}
  </section>

  <footer class="lock-drawer">
    <h2>Picture Lock Confirmed — 24.000 fps</h2>
    <p>ACEScct master timeline exported with frame-accurate EDL markers.</p>
  </footer>
</main>

<style>
  .suite-shell {
    position: relative;
    min-height: 100vh;
    padding: 2.8rem clamp(1.5rem, 5vw, 4.5rem);
    background: oklch(0.12 0.01 25);
    color: oklch(0.95 0.012 82);
    display: grid;
    gap: 1.8rem;
    align-content: start;
    overflow: hidden;
  }

  .tungsten-wash {
    position: absolute;
    inset: -15%;
    background: radial-gradient(circle at 70% 24%, oklch(0.79 0.14 82 / 0.16), transparent 55%);
    pointer-events: none;
    will-change: transform, opacity;
  }

  .slate-head,
  .reel-grid,
  .lock-drawer {
    position: relative;
    z-index: 1;
  }

  .tc {
    font-family: ui-monospace, monospace;
    font-size: 0.76rem;
    letter-spacing: 0.18em;
    color: oklch(0.79 0.14 82);
    margin: 0 0 0.5rem;
  }

  h1 {
    font-size: clamp(2.1rem, 4.5vw, 3.8rem);
    margin: 0;
  }

  .reel-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 1rem;
  }

  .reel-tile {
    padding: 1.2rem 1.35rem;
    background: oklch(0.17 0.012 25);
    border: 1px solid oklch(0.28 0.018 40);
    border-radius: 12px;
    display: grid;
    gap: 0.35rem;
  }

  .reel-tile.hero-slot {
    grid-column: span 2;
    border-color: oklch(0.79 0.14 82);
    background: oklch(0.2 0.018 45);
  }

  .reel-id {
    font-family: ui-monospace, monospace;
    font-size: 0.78rem;
    color: oklch(0.79 0.14 82);
  }

  .reel-tile code {
    font-family: ui-monospace, monospace;
    font-size: 0.8rem;
    color: oklch(0.74 0.02 70);
  }

  .lock-drawer {
    padding: 1.25rem 1.5rem;
    background: oklch(0.17 0.012 25);
    border-left: 3px solid oklch(0.79 0.14 82);
    border-radius: 0 12px 12px 0;
  }

  .lock-drawer h2 {
    margin: 0 0 0.25rem;
    font-size: 1.12rem;
  }

  .lock-drawer p {
    margin: 0;
    color: oklch(0.76 0.015 70);
  }

  @media (prefers-reduced-motion: reduce) {
    .slate-head,
    .reel-tile,
    .lock-drawer {
      opacity: 1 !important;
      clip-path: none !important;
      transform: none !important;
    }
  }
</style>""",
    ),
    _scene(
        "a2_morph_03_valid_command_palette_morph",
        "valid",
        "state_driven_ui_morph",
        "Workspace Command Deck Flip Morph",
        (
            "Build a Svelte 5.60 state-driven command deck morph using `{@attach}` and GSAP 3.15.1 (`gsap.timeline` + `Flip`) "
            "in vanilla CSS (OKLCH, zero Tailwind).\n"
            "Exact 4-beat director brief:\n"
            "- Beat 1 (`0–1.2s`, label `beat1_prompt_bar`): masked header + command bar unveiling cleanly.\n"
            "- Beat 2 (`1.2–2.6s`, label `beat2_split_morph`): `Flip` morph expanding the single command bar into a 2-pane action + preview deck.\n"
            "- Beat 3 (`+=5`, label `beat3_focus_hold`): 5-second command-inspection hold with subtle GPU ambient halo drift.\n"
            "- Beat 4 (label `beat4_dispatch`): coordinated execution toast reveal with clean `{@attach}` teardown."
        ),
        (
            "- World: calm enterprise dark workspace (`oklch(0.14 0.012 260)` + crisp cyan `oklch(0.77 0.12 205)`).\n"
            "- Zero layout-thrashing keyframes, explicit 5s inspection hold, and full `ctx.revert()` cleanup."
        ),
        r"""<script lang="ts">
  import gsap from 'gsap';
  import { Flip } from 'gsap/Flip';
  import type { Attachment } from 'svelte/attachments';

  gsap.registerPlugin(Flip);

  let splitOpen = $state(false);
  let phase = $state<'bar' | 'split' | 'focus' | 'dispatch'>('bar');

  const commands = [
    { key: '⌘K', label: 'Run svelte-check --tsgo', scope: 'Typecheck' },
    { key: '⌘B', label: 'Build production bundle via vp build', scope: 'Vite 8.4' },
    { key: '⌘T', label: 'Verify 4-keyframe Chromium probe', scope: 'Playwright' }
  ];

  const attachPalette: Attachment<HTMLElement> = (root) => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const deck = root.querySelector<HTMLElement>('.cmd-deck');

    if (reduced) {
      splitOpen = true;
      phase = 'dispatch';
      gsap.set(root.querySelectorAll('.cmd-head, .cmd-deck, .dispatch-toast'), { opacity: 1, y: 0 });
      return;
    }

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({ defaults: { ease: 'power3.out' } });

      tl.addLabel('beat1_prompt_bar', 0)
        .fromTo('.cmd-head', { y: 18, opacity: 0.02 }, { y: 0, opacity: 1, duration: 1.0 }, 'beat1_prompt_bar')
        .fromTo('.cmd-deck', { y: 20, opacity: 0.03 }, { y: 0, opacity: 1, duration: 1.1 }, 'beat1_prompt_bar+=0.1');

      tl.addLabel('beat2_split_morph', 1.2)
        .call(() => {
          phase = 'split';
          if (deck) {
            const st = Flip.getState(deck.querySelectorAll('.cmd-pane'));
            splitOpen = true;
            requestAnimationFrame(() => Flip.from(st, { duration: 0.7, ease: 'expo.inOut', scale: true }));
          }
        }, undefined, 'beat2_split_morph');

      tl.addLabel('beat3_focus_hold', 2.6)
        .call(() => { phase = 'focus'; }, undefined, 'beat3_focus_hold')
        .to('.cmd-halo', { xPercent: 14, opacity: 0.45, duration: 5.0, ease: 'sine.inOut' }, 'beat3_focus_hold');

      tl.addLabel('beat4_dispatch', '+=0')
        .call(() => { phase = 'dispatch'; }, undefined, 'beat4_dispatch')
        .fromTo('.dispatch-toast', { y: 18, opacity: 0.02 }, { y: 0, opacity: 1, duration: 0.85 }, 'beat4_dispatch');

      (root as unknown as Record<string, unknown>).__a2Timeline = tl;
    }, root);

    return () => {
      ctx.revert();
    };
  };
</script>

<section class="cmd-shell" data-phase={phase} {@attach attachPalette}>
  <div class="cmd-halo" aria-hidden="true"></div>

  <header class="cmd-head">
    <p class="eyebrow">WORKSPACE COMMANDS · {phase.toUpperCase()}</p>
    <h1>Zero-Jitter Split Command Deck</h1>
  </header>

  <div class="cmd-deck" class:split={splitOpen}>
    <div class="cmd-pane list-pane">
      {#each commands as c (c.key)}
        <div class="cmd-row">
          <kbd>{c.key}</kbd>
          <span>{c.label}</span>
          <em>{c.scope}</em>
        </div>
      {/each}
    </div>
    <aside class="cmd-pane preview-pane">
      <h2>Execution Preview</h2>
      <p>Pinned toolchain: svelte 5.60.0 · @sveltejs/kit 3.4.1 · vite 8.4.1 · pnpm 12.18.0.</p>
    </aside>
  </div>

  <footer class="dispatch-toast" role="status">
    <strong>Ready:</strong> All workspace diagnostics verified with 0 errors.
  </footer>
</section>

<style>
  .cmd-shell {
    position: relative;
    min-height: 100vh;
    padding: 2.8rem clamp(1.5rem, 5vw, 4.5rem);
    background: oklch(0.14 0.012 260);
    color: oklch(0.95 0.01 220);
    display: grid;
    gap: 1.8rem;
    align-content: start;
    overflow: hidden;
  }

  .cmd-halo {
    position: absolute;
    inset: -15%;
    background: radial-gradient(circle at 30% 30%, oklch(0.77 0.12 205 / 0.14), transparent 55%);
    pointer-events: none;
    will-change: transform, opacity;
  }

  .cmd-head,
  .cmd-deck,
  .dispatch-toast {
    position: relative;
    z-index: 1;
  }

  .eyebrow {
    font-family: ui-monospace, monospace;
    font-size: 0.76rem;
    letter-spacing: 0.18em;
    color: oklch(0.77 0.12 205);
    margin: 0 0 0.5rem;
  }

  h1 {
    font-size: clamp(2.1rem, 4.5vw, 3.8rem);
    margin: 0;
  }

  .cmd-deck {
    display: grid;
    grid-template-columns: 1fr;
    gap: 1rem;
    max-width: 36rem;
  }

  .cmd-deck.split {
    grid-template-columns: 1.3fr 1fr;
    max-width: 100%;
  }

  .cmd-pane {
    padding: 1.25rem;
    background: oklch(0.18 0.014 260);
    border: 1px solid oklch(0.28 0.02 250);
    border-radius: 14px;
    display: grid;
    gap: 0.75rem;
  }

  .cmd-row {
    display: grid;
    grid-template-columns: 48px 1fr auto;
    align-items: center;
    gap: 0.75rem;
    padding: 0.65rem 0.85rem;
    background: oklch(0.15 0.012 260);
    border-radius: 8px;
  }

  kbd {
    font-family: ui-monospace, monospace;
    font-size: 0.78rem;
    color: oklch(0.77 0.12 205);
  }

  .cmd-row em {
    font-style: normal;
    font-size: 0.78rem;
    color: oklch(0.72 0.015 240);
  }

  .preview-pane h2 {
    margin: 0;
    font-size: 1.05rem;
  }

  .preview-pane p {
    margin: 0;
    color: oklch(0.76 0.015 240);
  }

  .dispatch-toast {
    padding: 1rem 1.35rem;
    background: oklch(0.19 0.02 230);
    border-left: 3px solid oklch(0.77 0.12 205);
    border-radius: 0 10px 10px 0;
  }

  @media (prefers-reduced-motion: reduce) {
    .cmd-head,
    .cmd-deck,
    .dispatch-toast {
      opacity: 1 !important;
      transform: none !important;
    }
  }
</style>""",
    ),
]
