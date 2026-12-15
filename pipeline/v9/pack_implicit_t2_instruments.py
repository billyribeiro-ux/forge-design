#!/usr/bin/env python3
"""Author & 100% live-verify Forge-Design-27B v9 Implicit T2 Kinetic Instruments Pack.

Outputs `/Users/billyribeiro/forge-design-27b/data/release_v9/staging/pack_implicit_t2_instruments.jsonl`
containing 10 genuinely diverse, Google-grade, compact (1,800-2,700 supervised tokens) single-file
Svelte 5.60.2 + TypeScript 7 (`svelte-check --tsgo`) hardware/instrument/studio interfaces whose
user prompts naturally describe real-world instruments in "Svelte 5.60 + Native Modern CSS" without
explicit motion-tier or library keywords:

  Group A — 5x Reactive Inline SVG Kinetic Instruments (`Attachment<SVGSVGElement>`):
    01. Glashütte Feinmechanik         — Marine Detent Escapement & Balance Wheel   (Daylight Ivory/Brass)
    02. Kasseler Klangbau              — 6-Channel Analog Filter Bank Oscilloscope  (Dark Charcoal/Amber)
    03. Aberdeen Marine Instruments    — Aneroid Barograph & Wind-Shear Dial Gauge  (Daylight Parchment/Teal)
    04. Uppsala Meridian Instruments   — Astronomical Armillary Orrery Console      (Dark Indigo/Gold)
    05. Stuttgarter Tonstudio Werk     — Stereo Lissajous Phase Vectorscope & VU    (Dark Carbon/Emerald)

  Group B — 5x 2D Canvas Kinetic Hardware / Studio Interfaces (`Attachment<HTMLCanvasElement>`):
    06. Nagano Magnetics Lab           — Reel-to-Reel Tape Deck & 24-Band Spectral  (Dark Graphite/Vermilion)
    07. Osservatorio Sismico Catania   — Smoked-Paper Helicorder Seismic Drum       (Daylight Chalk/Crimson)
    08. Narvik Hydroacoustics          — Multi-Beam Phased Sonar Bearing Console    (Dark Abyssal/Cyan)
    09. Wetzlar Optik Prüfwerk         — Focal-Plane Shutter Curtain Velocity Bench (Dark Titanium/Tungsten)
    10. St. Gallen Typografie Werk     — Kinetic Specimen & Baseline-Grid Console   (Dark Ink/Vermilion)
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
OUT_PATH = STAGING_DIR / "pack_implicit_t2_instruments.jsonl"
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
FORBIDDEN_PROMPT_WORDS_RE = re.compile(
    r"\b(?:t1|t2|t3|gsap|lenis|requestanimationframe|raf|ambient|animated)\b",
    re.IGNORECASE,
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
        "motion_tier": "T2",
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
# 01. Glashütte Feinmechanik — Marine Detent Escapement & Balance Wheel (SVG)
# =============================================================================
def build_01_glashutte_chronometer() -> dict[str, Any]:
    prompt = (
        "Build a mechanical horology calibration bench in Svelte 5.60 + Native Modern CSS for "
        "Glashütte Feinmechanik's marine detent escapement and free-sprung balance wheel. "
        "Style the bench on warm daylight ivory drafting linen with blued-steel and brushed-brass accents, "
        "Instrument Serif display typography, Rethink Sans Variable prose, and JetBrains Mono Variable specs. "
        "Provide beat-rate calibre selectors (14,400 / 19,800 / 28,800 vph), a mainspring torque dial, "
        "a live mechanical escapement phase diagram with sweeping impulse sector and rotating balance assembly, "
        "and a calibrated chronometer telemetry ledger."
    )
    think = (
        "Glashütte Feinmechanik bench: daylight ivory linen, iron ink, steel/brass OKLCH (`<=2px`), "
        "Instrument Serif + Rethink Sans Variable + JetBrains Mono Variable. Reactive inline SVG drives "
        "balance wheel, hairspring, escape wheel, and impulse wedge via `{@attach escapementDrive}` "
        "(`Attachment<SVGSVGElement>`) + `MediaQuery` reduced-motion guard."
    )
    code = r"""<script lang="ts">
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const { cos, sin, abs, min, max } = Math;
  const CAL = [['GF-14M', 14400, 2.0, '56h'], ['GF-19D', 19800, 2.75, '64h'], ['GF-28H', 28800, 4.0, '48h']] as const;
  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(1), torque = $state(82), ph = $state(1.35), poise = $state(0);

  const sp = $derived(CAL[idx] ?? CAL[1]);
  const amp = $derived(215 + (torque - 45) * 1.45);
  const bRot = $derived(sin(ph) * amp * 0.45 + poise * 18);
  const eRot = $derived(((ph * 75) % 360 + 360) % 360);
  const imp = $derived(0.5 + 0.46 * sin(ph * 0.78));

  const coil = $derived.by(() => {
    const br = 1 + sin(ph) * 0.14, pts: string[] = [];
    for (let i = 0; i <= 26; i++) {
      const a = i * 0.68, r = (10 + i * 2.5) * br;
      pts.push(`${i ? 'L' : 'M'}${(210 + cos(a) * r).toFixed(0)} ${(200 + sin(a) * r).toFixed(0)}`);
    }
    return pts.join(' ');
  });

  const wedge = $derived.by(() => {
    const a0 = -2.6 + sin(ph * 0.55) * 0.65, d = 1.2 + imp * 3.1, a1 = a0 + d;
    return `M210 200L${(210 + cos(a0) * 172).toFixed(0)} ${(200 + sin(a0) * 172).toFixed(0)}A172 172 0 ${d > 3.14 ? 1 : 0} 1 ${(210 + cos(a1) * 172).toFixed(0)} ${(200 + sin(a1) * 172).toFixed(0)}Z`;
  });

  const escapementDrive: Attachment<SVGSVGElement> = (svg) => {
    svg.dataset.mode = reduced.current ? 'settled' : 'running';
    if (reduced.current) return;
    let alive = true, raf = 0, prev = performance.now();
    const tick = (now: number): void => {
      if (!alive) return;
      ph += min(0.045, (now - prev) * 0.001) * sp[2] * 1.5 * (0.72 + torque / 220);
      prev = now;
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => { alive = false; cancelAnimationFrame(raf); };
  };

  function onPoise(ev: PointerEvent): void {
    const b = (ev.currentTarget as SVGSVGElement).getBoundingClientRect();
    if (b.width) poise = max(-1, min(1, ((ev.clientX - b.left) / b.width) * 2 - 1));
  }
</script>

{#snippet datum(k: string, v: string)}<div class="dm"><dt>{k}</dt><dd>{v}</dd></div>{/snippet}

<main class="at">
  <header class="ms"><p class="ey">GLASHÜTTE FEINMECHANIK · 04</p><h1>Marine Detent Escapement</h1></header>
  <section class="bn" aria-label="Horological bench">
    <figure class="pl">
      <svg class="dl" viewBox="0 0 560 390" role="img" aria-label="Balance wheel and escapement" {@attach escapementDrive} onpointermove={onPoise}>
        <rect x="4" y="4" width="552" height="382" fill="var(--p2)" stroke="var(--ln)" />
        <path d={wedge} fill="var(--st2)" />
        <circle cx="210" cy="200" r="172" fill="none" stroke="var(--ink)" stroke-width="2" />
        <g transform={`rotate(${bRot.toFixed(1)} 210 200)`}>
          <circle cx="210" cy="200" r="124" fill="none" stroke="var(--br)" stroke-width="12" />
          <line x1="86" y1="200" x2="334" y2="200" stroke="var(--ink)" stroke-width="7" />
          <rect x="198" y="76" width="24" height="38" fill="var(--st)" /><rect x="198" y="286" width="24" height="38" fill="var(--br)" />
        </g>
        <path d={coil} fill="none" stroke="var(--st)" stroke-width="2.5" />
        <g transform={`rotate(${eRot.toFixed(1)} 466 146)`}>
          <circle cx="466" cy="146" r="64" fill="var(--br2)" stroke="var(--br)" stroke-width="3" />
          <line x1="402" y1="146" x2="530" y2="146" stroke="var(--ink)" stroke-width="4" />
        </g>
        <rect x="404" y="268" width={(imp * 136).toFixed(0)} height="36" fill="var(--st)" />
        <rect x="404" y="314" width={((torque / 100) * 136).toFixed(0)} height="36" fill="var(--br)" />
      </svg>
    </figure>
    <aside class="ct">
      <fieldset class="gr"><legend>Calibre · {sp[2]} Hz</legend>
        {#each CAL as c, i (c[0])}<button type="button" class={['cb', idx === i && 'on']} aria-pressed={idx === i} onclick={() => (idx = i)}><strong>{c[0]}</strong><span>{c[1]}</span></button>{/each}
      </fieldset>
      <label class="rg"><span>TORQUE · {torque}%</span><input type="range" min="48" max="100" step="1" bind:value={torque} /></label>
      <dl class="lg">{@render datum('AMP', `${amp.toFixed(0)}°`)}{@render datum('ERR', `${abs(cos(ph) * 0.14 + poise * 0.25).toFixed(2)}ms`)}{@render datum('RES', sp[3])}</dl>
    </aside>
  </section>
</main>

<style>
  :global(:root){--p1:oklch(.96 .01 86);--p2:oklch(.93 .015 84);--ink:oklch(.18 .02 252);--mut:oklch(.34 .02 250);--st:oklch(.36 .11 248);--st2:oklch(.72 .08 244 / .48);--br:oklch(.56 .11 76);--br2:oklch(.84 .06 80 / .45);--ln:oklch(.75 .02 82)}
  :global(body){margin:0;background:var(--p1);color:var(--ink);font:400 1rem/1.4 'Rethink Sans Variable',sans-serif}
  .at{max-width:82rem;margin:0 auto;padding:.8rem;box-sizing:border-box;display:grid;gap:.65rem}
  .ms{border-bottom:2px solid var(--ink);padding-bottom:.38rem}
  .ey,legend,.rg span,dt,.cb span{font:500 .72rem/1.2 'JetBrains Mono Variable',monospace;color:var(--mut)}
  .ey{margin:0 0 .08rem;color:var(--st)}
  h1{margin:0;font:400 clamp(2.6rem,4.3vw,3.3rem)/1.02 'Instrument Serif',serif}
  .bn{display:grid;grid-template-columns:minmax(0,1.75fr) minmax(15rem,.8fr);gap:.7rem;align-items:start}
  .pl,.ct{margin:0;background:var(--p1);border:1px solid var(--ln);border-radius:2px;padding:.55rem}
  .dl{width:100%;height:auto;display:block;cursor:crosshair}
  .ct,.gr,.rg{display:grid;gap:.45rem}
  .gr{margin:0;padding:0;border:0;gap:.26rem}
  .cb,.dm{display:flex;justify-content:space-between;padding:.4rem .5rem;background:var(--p2);border:1px solid var(--ln)}
  .cb{color:var(--ink);font:inherit;cursor:pointer}
  .cb.on{background:var(--st);border-color:var(--st);color:oklch(.97 .01 86)}
  .cb.on span{color:oklch(.92 .01 86)}
  input{width:100%;accent-color:var(--st)}
  .lg{margin:0;display:grid;gap:.3rem;border-top:1px solid var(--ln);padding-top:.45rem}
  dd{margin:0;font:600 .86rem/1.2 'JetBrains Mono Variable',monospace;font-variant-numeric:tabular-nums}
  :focus-visible{outline:2px solid var(--st);outline-offset:2px}
  @media(max-width:860px){.bn{grid-template-columns:1fr}}
</style>"""
    return _make_row("v9_it2_01_glashutte_chronometer", prompt, think, code)


# =============================================================================
# 02. Kasseler Klangbau — 6-Channel Analog Filter Bank Oscilloscope (SVG)
# =============================================================================
def build_02_kassel_filter_bank() -> dict[str, Any]:
    prompt = (
        "Create a dark studio hardware interface in Svelte 5.60 + Native Modern CSS for "
        "Kasseler Klangbau's 6-channel analog filter bank with live oscilloscope trace, "
        "resonance and cutoff bank selectors, filter topology switching (Lowpass / Bandpass / Notch / Formant), "
        "and a calibrated phosphor telemetry readout. Pair Space Grotesk Variable display headings "
        "with Plus Jakarta Sans Variable interface copy and JetBrains Mono Variable measurements "
        "on deep carbon-charcoal steel panels with warm phosphor-amber metering."
    )
    think = (
        "Kasseler Klangbau filter bank: carbon-charcoal, phosphor-amber, coral OKLCH (`<=2px`), "
        "Space Grotesk Variable + Plus Jakarta Sans Variable + JetBrains Mono Variable. Reactive inline SVG "
        "drives oscilloscope trace, phosphor envelope, and 6 band meters inside `{@attach scopeDrive}` "
        "(`Attachment<SVGSVGElement>`) + `MediaQuery` reduced-motion guard."
    )
    code = r"""<script lang="ts">
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const { sin, cos, min, max, round } = Math;
  const BANKS = [
    ['lp', 'Ladder LP', '-24 dB', [1, 0.88, 0.68, 0.45, 0.28, 0.16]],
    ['bp', 'Resonant BP', '±12 dB', [0.24, 0.62, 0.98, 0.92, 0.54, 0.22]],
    ['nt', 'Twin-T Notch', '-30 dB', [0.9, 0.72, 0.18, 0.22, 0.78, 0.94]],
    ['fm', 'Formant Q', '3-peak', [0.84, 0.34, 0.96, 0.42, 0.88, 0.32]],
  ] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let bIdx = $state(0), cut = $state(1420), res = $state(0.64), clk = $state(1.1), prb = $state(0.5);

  const bank = $derived(BANKS[bIdx] ?? BANKS[0]);

  const sc = $derived.by(() => {
    const fs = 0.012 + (cut / 6000) * 0.024, rg = 52 + res * 78, p1: string[] = [], w = bank[3];
    for (let i = 0; i <= 42; i++) {
      const x = 16 + (i / 42) * 782, u = i * fs, env = 0.55 + 0.45 * sin((i / 42) * 3.14);
      const y = 148 - (w[0] * sin(u * 2.1 + clk * 2.8) + w[2] * sin(u * 4.6 - clk * 3.4 + prb * 3) * 0.65 + w[4] * cos(u * 8 + clk * 4.6) * (0.3 + res * 0.4)) * rg * env * 0.85;
      p1.push(`${x.toFixed(0)},${max(20, min(276, y)).toFixed(0)}`);
    }
    return { main: p1.join(' '), area: `16,286 ${p1.join(' ')} 798,286` };
  });

  const bars = $derived(
    bank[3].map((base, idx) => ({
      idx,
      h: round(min(0.98, max(0.14, base * (0.55 + 0.45 * (0.5 + 0.5 * sin(clk * (2.1 + idx * 0.45) + idx + prb * 2.5))) * (0.68 + res * 0.45))) * 224),
    }))
  );

  const scopeDrive: Attachment<SVGSVGElement> = (svg) => {
    svg.dataset.bank = bank[0];
    if (reduced.current) return;
    let act = true, raf = 0, last = performance.now();
    const frame = (now: number): void => {
      if (!act) return;
      clk += min(0.05, (now - last) * 0.001) * (1.25 + (cut / 5000) * 0.9);
      last = now;
      raf = requestAnimationFrame(frame);
    };
    raf = requestAnimationFrame(frame);
    return () => { act = false; cancelAnimationFrame(raf); };
  };

  function onSweep(ev: PointerEvent): void {
    const r = (ev.currentTarget as SVGSVGElement).getBoundingClientRect();
    if (r.width) prb = max(0, min(1, (ev.clientX - r.left) / r.width));
  }
</script>

{#snippet met(k: string, v: string)}<div class="mt"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<main class="rk">
  <header class="tp">
    <div><span class="bg">KASSELER KLANGBAU · FB-06</span><h1>Six-Channel Analog Filter Bank</h1><p class="ld">Resonant ladder stages with live trace.</p></div>
    <div class="ts">{@render met('MODE', bank[1])}{@render met('CUTOFF', `${cut}Hz`)}{@render met('Q', (1 + res * 11).toFixed(1))}{@render met('SLOPE', bank[2])}</div>
  </header>
  <section class="by" aria-label="Phosphor oscilloscope">
    <svg class="sc" viewBox="0 0 1120 310" role="img" aria-label="Oscilloscope waveform and 6-band spectrum" {@attach scopeDrive} onpointermove={onSweep}>
      <rect x="4" y="4" width="1112" height="302" fill="var(--scr)" stroke="var(--ln)" />
      <polygon points={sc.area} fill="var(--aw)" />
      <polyline points={sc.main} fill="none" stroke="var(--am)" stroke-width="4" />
      <line x1="818" y1="16" x2="818" y2="294" stroke="var(--ln)" />
      {#each bars as b (b.idx)}
        <rect x={838 + b.idx * 44} y="34" width="32" height="236" fill="var(--wl)" stroke="var(--ln)" />
        <rect x={840 + b.idx * 44} y={268 - b.h} width="28" height={b.h} fill={b.idx % 2 === 0 ? 'var(--am)' : 'var(--co)'} />
      {/each}
    </svg>
  </section>
  <section class="dk" aria-label="Filter controls">
    <div class="tg" role="group" aria-label="Topology">{#each BANKS as b, i (b[0])}<button type="button" class={['tb', bIdx === i && 'on']} aria-pressed={bIdx === i} onclick={() => (bIdx = i)}>{b[1]}</button>{/each}</div>
    <div class="fd">
      <label class="fa"><span>CUTOFF · {cut} Hz</span><input type="range" min="180" max="4800" step="20" bind:value={cut} /></label>
      <label class="fa"><span>RESONANCE · {round(res * 100)}%</span><input type="range" min="0.1" max="0.96" step="0.02" bind:value={res} /></label>
    </div>
  </section>
</main>

<style>
  :global(:root){--ch:oklch(.13 .01 252);--pn:oklch(.16 .014 250);--scr:oklch(.11 .014 248);--wl:oklch(.14 .012 250);--ink:oklch(.95 .01 84);--mut:oklch(.91 .01 80);--am:oklch(.80 .15 72);--aw:oklch(.76 .14 70 / .46);--co:oklch(.71 .16 34);--ln:oklch(.32 .018 250)}
  :global(body){margin:0;background:var(--ch);color:var(--ink);font:400 1rem/1.4 'Plus Jakarta Sans Variable',sans-serif}
  .rk{max-width:86rem;margin:0 auto;padding:.8rem;box-sizing:border-box;display:grid;gap:.65rem}
  .tp,.by,.dk{background:var(--pn);border:1px solid var(--ln);border-radius:2px}
  .tp{padding:.7rem .85rem;border-left:3px solid var(--am);display:grid;grid-template-columns:1.15fr 1fr;gap:.65rem;align-items:end}
  .bg,.mt span,.fa span{font:500 .7rem/1.2 'JetBrains Mono Variable',monospace;color:var(--mut)}
  .bg{display:block;color:var(--am);margin-bottom:.1rem}
  h1{margin:0;font:700 clamp(2.35rem,3.8vw,3.05rem)/1.03 'Space Grotesk Variable',sans-serif}
  .ts,.tg{display:grid;grid-template-columns:repeat(4,1fr);gap:.35rem}
  .mt{background:var(--wl);border:1px solid var(--ln);padding:.34rem .44rem;display:grid;gap:.06rem}
  .mt strong{font:600 .82rem/1.2 'JetBrains Mono Variable',monospace;font-variant-numeric:tabular-nums}
  .by{padding:.48rem}
  .sc{width:100%;height:auto;display:block;cursor:ew-resize}
  .dk{padding:.68rem .85rem;display:grid;gap:.6rem}
  .ld{margin:.12rem 0 0;color:var(--mut);font-size:.92rem}
  .tb{padding:.46rem;background:var(--wl);color:var(--ink);border:1px solid var(--ln);font:inherit;font-size:.82rem;font-weight:600;cursor:pointer}
  .tb.on{background:var(--am);border-color:var(--am);color:oklch(.14 .015 250)}
  .fd{display:grid;grid-template-columns:1fr 1fr;gap:.65rem}
  .fa{display:grid;gap:.2rem}
  input{width:100%;accent-color:var(--am)}
  :focus-visible{outline:2px solid var(--am);outline-offset:2px}
  @media(max-width:860px){.tp,.fd{grid-template-columns:1fr}.ts,.tg{grid-template-columns:1fr 1fr}}
</style>"""
    return _make_row("v9_it2_02_kassel_filter_bank", prompt, think, code)


# =============================================================================
# 03. Aberdeen Marine Instruments — Aneroid Barograph & Wind-Shear Dial (SVG)
# =============================================================================
def build_03_aberdeen_barograph() -> dict[str, Any]:
    prompt = (
        "Design a maritime meteorological instrument console in Svelte 5.60 + Native Modern CSS "
        "for Aberdeen Marine Instruments' precision aneroid barograph and wind-shear gauge. "
        "Use a daylight coastal parchment palette with deep slate-teal and signal-vermilion ink, "
        "Fraunces Variable editorial display, Plus Jakarta Sans Variable labels, and JetBrains Mono Variable "
        "hectopascal telemetry. Include sea-state station presets (Fairway / Squall / North Gale), "
        "capsule damping adjustment, a live aneroid pressure dial paired with a rolling ink-trace barogram, "
        "and station log readouts."
    )
    think = (
        "Aberdeen Marine Instruments barograph: daylight sea-chart parchment, slate-teal ink, vermilion hand "
        "OKLCH (`<=2px`), Fraunces Variable + Plus Jakarta Sans Variable + JetBrains Mono Variable. Reactive SVG "
        "couples aneroid dial and tendency sector to a rolling barogram via `{@attach baroLoop}` "
        "(`Attachment<SVGSVGElement>`) + `MediaQuery` reduced-motion guard."
    )
    code = r"""<script lang="ts">
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const { sin, cos, abs, min, max, round } = Math;
  const ST = [
    { k: 'fairway', t: 'Fairway High', b: 1021, sw: 8, kt: 14, pc: 1.2 },
    { k: 'squall', t: 'Frontal Squall', b: 999, sw: 18, kt: 34, pc: 1.75 },
    { k: 'gale', t: 'North Gale', b: 979, sw: 24, kt: 52, pc: 2.3 },
  ] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let sk = $state('squall'), damp = $state(0.42), el = $state(1.7), trim = $state(0.5);

  const sea = $derived(ST.find((s) => s.k === sk) ?? ST[1]);
  const hpa = $derived(sea.b + sin(el) * sea.sw * (1.15 - damp * 0.45) + (trim - 0.5) * 8);
  const ndeg = $derived(-132 + ((hpa - 955) / 85) * 264);
  const gust = $derived(sea.kt + cos(el * 1.4) * (7 + sea.sw * 0.45));

  const wedge = $derived.by(() => {
    const a0 = -3.87, a1 = (ndeg * 3.1416) / 180 - 1.5708, r = 148;
    return `M190 188L${(190 + cos(a0) * r).toFixed(0)} ${(188 + sin(a0) * r).toFixed(0)}A${r} ${r} 0 ${abs(a1 - a0) > 3.14 ? 1 : 0} 1 ${(190 + cos(a1) * r).toFixed(0)} ${(188 + sin(a1) * r).toFixed(0)}Z`;
  });

  const baro = $derived.by(() => {
    const pts: string[] = [];
    for (let i = 0; i <= 36; i++) {
      const x = 404 + (i / 36) * 522;
      const v = sea.b + sin(el * 1.35 - i * 0.26) * sea.sw * (1.1 - damp * 0.35) + cos(el * 0.8 - i * 0.4) * 5.8;
      pts.push(`${x.toFixed(0)},${max(42, min(336, 326 - ((v - 952) / 92) * 268)).toFixed(0)}`);
    }
    return { line: pts.join(' '), fill: `404,340 ${pts.join(' ')} 926,340` };
  });

  const baroLoop: Attachment<SVGSVGElement> = (svg) => {
    svg.dataset.station = sk;
    if (reduced.current) return;
    let live = true, raf = 0, prev = performance.now();
    const step = (now: number): void => {
      if (!live) return;
      el += min(0.05, (now - prev) * 0.001) * sea.pc;
      prev = now;
      raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => { live = false; cancelAnimationFrame(raf); };
  };

  function onShear(ev: PointerEvent): void {
    const b = (ev.currentTarget as SVGSVGElement).getBoundingClientRect();
    if (b.width) trim = max(0, min(1, (ev.clientX - b.left) / b.width));
  }
</script>

{#snippet cell(n: string, r: string)}<div class="lc"><span>{n}</span><strong>{r}</strong></div>{/snippet}

<main class="st">
  <header class="bn">
    <div><span class="kk">ABERDEEN MARINE · NORTH SEA</span><h1>Aneroid Barograph &amp; Shear Dial</h1><p class="ld">Capsule pressure and barogram.</p></div>
    <nav class="pb" aria-label="Sea state">{#each ST as s (s.k)}<button type="button" class={['pr', sk === s.k && 'on']} aria-pressed={sk === s.k} onclick={() => (sk = s.k)}>{s.t}</button>{/each}</nav>
  </header>
  <section class="fr" aria-label="Barometric dial">
    <svg class="ch" viewBox="0 0 960 376" role="img" aria-label="Aneroid gauge and barogram" {@attach baroLoop} onpointermove={onShear}>
      <rect x="8" y="8" width="944" height="360" fill="var(--bg2)" stroke="var(--ln)" />
      <path d={wedge} fill="var(--tl2)" />
      <circle cx="190" cy="188" r="150" fill="none" stroke="var(--ink)" stroke-width="2" />
      <circle cx="190" cy="188" r={(92 + sin(el) * 24).toFixed(0)} fill="none" stroke="var(--vm)" stroke-width="2.5" stroke-dasharray="6 4" />
      <g transform={`rotate(${ndeg.toFixed(1)} 190 188)`}><polygon points="184,188 190,46 196,188" fill="var(--vm)" /><rect x="187" y="188" width="6" height="44" fill="var(--ink)" /></g>
      <circle cx="190" cy="188" r="11" fill="var(--ink)" />
      <rect x="404" y="34" width="522" height="306" fill="var(--bg)" stroke="var(--ln)" />
      <polygon points={baro.fill} fill="var(--tl2)" />
      <polyline points={baro.line} fill="none" stroke="var(--tl)" stroke-width="3.4" />
    </svg>
  </section>
  <footer class="ft">
    <label class="dc"><span>DAMPING · {round(damp * 100)}%</span><input type="range" min="0.1" max="0.9" step="0.02" bind:value={damp} /></label>
    <div class="lg">{@render cell('HPA', `${hpa.toFixed(1)}`)}{@render cell('GUST', `${gust.toFixed(1)}kt`)}{@render cell('TREND', cos(el) >= 0 ? 'RISE' : 'FALL')}</div>
  </footer>
</main>

<style>
  :global(:root){--bg:oklch(.96 .01 96);--bg2:oklch(.93 .015 94);--ink:oklch(.18 .03 214);--mut:oklch(.27 .03 212);--tl:oklch(.35 .10 206);--tl2:oklch(.64 .08 202 / .48);--vm:oklch(.50 .17 28);--ln:oklch(.74 .02 92)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font:400 1rem/1.4 'Plus Jakarta Sans Variable',sans-serif}
  .st{max-width:84rem;margin:0 auto;padding:.85rem;box-sizing:border-box;display:grid;gap:.7rem}
  .bn{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:.6rem;border-bottom:2px solid var(--ink);padding-bottom:.42rem}
  .kk,.dc span,.lc span{font:500 .7rem/1.2 'JetBrains Mono Variable',monospace;color:var(--mut)}
  .kk{display:block;color:var(--tl);margin-bottom:.08rem}
  h1{margin:0;font:600 clamp(2.35rem,3.9vw,3.05rem)/1.04 'Fraunces Variable',serif}
  .pb{display:flex;gap:.3rem}
  .ld{margin:.1rem 0 0;color:var(--mut);font-size:.92rem}
  .pr{padding:.44rem .7rem;background:var(--bg2);color:var(--ink);border:1px solid var(--ln);font:inherit;font-size:.82rem;font-weight:600;cursor:pointer}
  .pr.on{background:var(--tl);border-color:var(--tl);color:oklch(.97 .01 96)}
  .fr,.ft{background:var(--bg);border:1px solid var(--ln);border-radius:2px;padding:.5rem}
  .ch{width:100%;height:auto;display:block;cursor:ew-resize}
  .ft{display:grid;grid-template-columns:minmax(12rem,.8fr) minmax(0,1.5fr);gap:.65rem;align-items:center}
  .dc,.lc{display:grid;gap:.1rem}
  input{width:100%;accent-color:var(--tl)}
  .lg{display:grid;grid-template-columns:repeat(3,1fr);gap:.34rem}
  .lc{background:var(--bg2);border:1px solid var(--ln);padding:.34rem .44rem}
  .lc strong{font:600 .85rem/1.2 'JetBrains Mono Variable',monospace;font-variant-numeric:tabular-nums}
  :focus-visible{outline:2px solid var(--tl);outline-offset:2px}
  @media(max-width:820px){.ft,.lg{grid-template-columns:1fr}}
</style>"""
    return _make_row("v9_it2_03_aberdeen_barograph", prompt, think, code)


# =============================================================================
# 04. Uppsala Meridian Instruments — Astronomical Armillary Orrery (SVG)
# =============================================================================
def build_04_uppsala_orrery() -> dict[str, Any]:
    prompt = (
        "Build a dark astronomical instrument console in Svelte 5.60 + Native Modern CSS for "
        "Uppsala Meridian Instruments' brass armillary orrery and synodic gear-train bench. "
        "Use a deep midnight-indigo and burnished-gold palette, Cormorant Garamond display typography, "
        "Rethink Sans Variable copy, and JetBrains Mono Variable ephemeris readouts. "
        "Include orbital frame selectors (Sidereal / Synodic / Nodal), an ecliptic inclination vernier, "
        "a live multi-ring armillary orrery diagram with sweeping conjunction sector and planetary carriers, "
        "and real-time right-ascension telemetry."
    )
    think = (
        "Uppsala Meridian Instruments orrery: midnight-indigo, burnished gold, pale ink OKLCH (`<=2px`), "
        "Cormorant Garamond + Rethink Sans Variable + JetBrains Mono Variable. Four planetary carriers, trails, "
        "and conjunction sector drive inline SVG via `{@attach orreryDrive}` (`Attachment<SVGSVGElement>`) "
        "+ `MediaQuery` reduced-motion guard."
    )
    code = r"""<script lang="ts">
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const { cos, sin, min, max } = Math;
  const BODIES = [
    { n: 'MERCURY', r: 66, w: 2.5, p0: 0.4, sz: 7 },
    { n: 'VENUS', r: 108, w: 1.6, p0: 2.1, sz: 9 },
    { n: 'TERRA', r: 152, w: 1.08, p0: 3.8, sz: 11 },
    { n: 'MARS', r: 194, w: 0.72, p0: 5.2, sz: 9 },
  ] as const;
  const MODES = [
    { id: 'sidereal', l: 'Sidereal', m: 1.2 },
    { id: 'synodic', l: 'Synodic', m: 1.95 },
    { id: 'nodal', l: 'Nodal', m: 2.55 },
  ] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let mId = $state<'sidereal' | 'synodic' | 'nodal'>('synodic'), tilt = $state(23.4), ep = $state(1.85), az = $state(0.45);

  const act = $derived(MODES.find((m) => m.id === mId) ?? MODES[1]);
  const sq = $derived(cos((tilt * 3.1416) / 180));

  const pos = $derived.by(() =>
    BODIES.map((b) => {
      const a = b.p0 + ep * b.w + az * 1.6, ry = max(20, b.r * sq), cx = 310 + cos(a) * b.r, cy = 224 + sin(a) * ry, t0 = a - 1.35;
      return { ...b, a, cx, cy, ry, arc: `M${(310 + cos(t0) * b.r).toFixed(0)} ${(224 + sin(t0) * ry).toFixed(0)}A${b.r} ${ry.toFixed(0)} 0 0 1 ${cx.toFixed(0)} ${cy.toFixed(0)}`, lon: ((((a * 57.3) % 360) + 360) % 360) };
    })
  );

  const beam = $derived.by(() => {
    const a1 = pos[2]?.a ?? 0, a2 = a1 + 1.4, r = 204, ry = r * sq;
    return `M310 224L${(310 + cos(a1) * r).toFixed(0)} ${(224 + sin(a1) * ry).toFixed(0)}A${r} ${ry.toFixed(0)} 0 0 1 ${(310 + cos(a2) * r).toFixed(0)} ${(224 + sin(a2) * ry).toFixed(0)}Z`;
  });

  const orreryDrive: Attachment<SVGSVGElement> = (svg) => {
    svg.dataset.frame = mId;
    if (reduced.current) return;
    let run = true, raf = 0, prev = performance.now();
    const step = (now: number): void => {
      if (!run) return;
      ep += min(0.05, (now - prev) * 0.001) * 0.98 * act.m;
      prev = now;
      raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => { run = false; cancelAnimationFrame(raf); };
  };

  function onSteer(ev: PointerEvent): void {
    const r = (ev.currentTarget as SVGSVGElement).getBoundingClientRect();
    if (r.width) az = max(0, min(1, (ev.clientX - r.left) / r.width));
  }
</script>

{#snippet card(n: string, lon: number, r: number)}<div class="ep"><span>{n}</span><strong>{lon.toFixed(1)}°</strong><em>{r}mm</em></div>{/snippet}

<main class="obs">
  <aside class="rl">
    <header><span class="og">UPPSALA MERIDIAN</span><h1>Armillary Orrery Bench</h1><p class="bl">Four geared ecliptic carriers on a brass meridian.</p></header>
    <div class="ms" role="group" aria-label="Orbital frame">
      {#each MODES as m (m.id)}<button type="button" class={['mb', mId === m.id && 'lit']} aria-pressed={mId === m.id} onclick={() => (mId = m.id)}><span>{m.l}</span><em>{m.m.toFixed(1)}×</em></button>{/each}
    </div>
    <label class="vn"><span>OBLIQUITY · {tilt.toFixed(1)}°</span><input type="range" min="0" max="58" step="0.5" bind:value={tilt} /></label>
    <div class="el">{#each pos as p (p.n)}{@render card(p.n, p.lon, p.r)}{/each}</div>
  </aside>
  <section class="dm" aria-label="Armillary sphere">
    <svg class="sp" viewBox="0 0 620 448" role="img" aria-label="Armillary orrery orbits" {@attach orreryDrive} onpointermove={onSteer}>
      <rect x="8" y="8" width="604" height="432" fill="var(--n0)" stroke="var(--rm)" />
      <circle cx="310" cy="224" r="204" fill="none" stroke="var(--gd)" stroke-width="2.2" />
      <path d={beam} fill="var(--gw)" />
      {#each pos as p (p.n)}
        <ellipse cx="310" cy="224" rx={p.r} ry={p.ry} fill="none" stroke="var(--rm)" stroke-width="1.5" />
        <path d={p.arc} fill="none" stroke="var(--gd)" stroke-width="8" />
        <line x1="310" y1="224" x2={p.cx} y2={p.cy} stroke="var(--az)" stroke-width="1.6" />
        <circle cx={p.cx} cy={p.cy} r={p.sz} fill="var(--gd)" stroke="var(--n0)" stroke-width="2" />
      {/each}
      <circle cx="310" cy="224" r="22" fill="var(--gd)" /><circle cx="310" cy="224" r="10" fill="var(--n0)" />
    </svg>
  </section>
</main>

<style>
  :global(:root){--n1:oklch(.12 .03 262);--n2:oklch(.15 .03 260);--n0:oklch(.10 .03 264);--ink:oklch(.96 .01 86);--mut:oklch(.91 .01 84);--gd:oklch(.81 .13 84);--gw:oklch(.78 .13 82 / .48);--az:oklch(.72 .10 232);--rm:oklch(.32 .04 256)}
  :global(body){margin:0;background:var(--n1);color:var(--ink);font:400 1rem/1.4 'Rethink Sans Variable',sans-serif}
  .obs{max-width:86rem;margin:0 auto;padding:.85rem;box-sizing:border-box;display:grid;grid-template-columns:minmax(16rem,.78fr) minmax(0,1.65fr);gap:.8rem}
  .rl,.dm{background:var(--n2);border:1px solid var(--rm);border-radius:2px}
  .rl{padding:.8rem;display:grid;gap:.7rem;align-content:start}
  .og,.vn span,.ep span,.ep em,.mb em{font:500 .7rem/1.2 'JetBrains Mono Variable',monospace;font-style:normal;color:var(--mut)}
  .og{display:block;margin:0 0 .14rem;color:var(--gd)}
  h1{margin:0 0 .16rem;font:600 clamp(2.55rem,3.9vw,3.25rem)/.98 'Cormorant Garamond',serif}
  .bl{margin:0;color:var(--mut);font-size:.94rem}
  .ms{display:grid;gap:.34rem}
  .mb{display:flex;justify-content:space-between;padding:.48rem .6rem;background:var(--n0);color:var(--ink);border:1px solid var(--rm);font:inherit;font-size:.84rem;font-weight:600;cursor:pointer}
  .mb.lit{background:var(--gd);border-color:var(--gd);color:oklch(.14 .02 262)}
  .mb.lit em{color:oklch(.2 .03 262)}
  .vn{display:grid;gap:.24rem}
  input{width:100%;accent-color:var(--gd)}
  .el{display:grid;grid-template-columns:1fr 1fr;gap:.36rem}
  .ep{background:var(--n0);border:1px solid var(--rm);padding:.38rem .48rem;display:grid;gap:.06rem}
  .ep strong{font:600 .88rem/1.2 'JetBrains Mono Variable',monospace;font-variant-numeric:tabular-nums}
  .dm{padding:.55rem;display:grid;align-items:center}
  .sp{width:100%;height:auto;display:block;cursor:crosshair}
  :focus-visible{outline:2px solid var(--gd);outline-offset:2px}
  @media(max-width:860px){.obs{grid-template-columns:1fr}}
</style>"""
    return _make_row("v9_it2_04_uppsala_orrery", prompt, think, code)


# =============================================================================
# 05. Stuttgarter Tonstudio Werk — Stereo Lissajous Phase Vectorscope (SVG)
# =============================================================================
def build_05_stuttgart_vectorscope() -> dict[str, Any]:
    prompt = (
        "Create a mastering-room audio telemetry console in Svelte 5.60 + Native Modern CSS for "
        "Stuttgarter Tonstudio Werk's analog stereo Lissajous vectorscope and dual ballistic VU bridge. "
        "Style the unit in deep slate-carbon steel with emerald-phosphor vector traces and warm amber peak markers, "
        "using Unbounded Variable display headings, Rethink Sans Variable labels, and JetBrains Mono Variable "
        "decibel readouts. Provide monitor bus selectors (Stereo / Mid-Side / Mono Sum), stereo width and "
        "phase-offset controls, a live vectorscope graticule, and ballistic L/R metering."
    )
    think = (
        "Stuttgarter Tonstudio Werk vectorscope: slate-carbon, emerald phosphor, amber peak OKLCH (`<=2px`), "
        "Unbounded Variable + Rethink Sans Variable + JetBrains Mono Variable. Reactive inline SVG drives "
        "Lissajous lobe polygon, ballistic L/R bars, and correlation inside `{@attach meterLoop}` "
        "(`Attachment<SVGSVGElement>`) + `MediaQuery` reduced-motion guard."
    )
    code = r"""<script lang="ts">
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const { sin, cos, abs, min, max, round } = Math;
  const BUSES = [['stereo', 'L/R Stereo', 1], ['ms', 'Mid/Side', 1.45], ['mono', 'Mono Sum', 0.25]] as const;
  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let bIdx = $state(0), wd = $state(118), sh = $state(0.65), t = $state(1.2), tr = $state(0.58);
  const cfg = $derived(BUSES[bIdx] ?? BUSES[0]);

  const sc = $derived.by(() => {
    const pts: string[] = [], sp = (wd / 100) * cfg[2], g = 0.72 + tr * 0.42;
    for (let i = 0; i <= 48; i++) {
      const a = (i / 48) * 6.283;
      const l = sin(a * 2 + t * 2.4) * 0.65 + cos(a * 5 - t * 1.6) * 0.35;
      const r = sin(a * 2 + t * 2.4 + sh * 1.9) * 0.65 + sin(a * 3 + t * 2.8) * 0.35;
      pts.push(`${(240 + (l - r) * 0.5 * sp * 170 * g).toFixed(0)},${(196 - (l + r) * 0.5 * 170 * g).toFixed(0)}`);
    }
    return {
      poly: pts.join(' '),
      corr: max(-1, min(1, cos(sh * 1.35) * (1.05 - sp * 0.25))),
      vuL: min(0.98, 0.28 + 0.66 * abs(sin(t * 2.3 + 0.4)) * g),
      vuR: min(0.98, 0.28 + 0.66 * abs(cos(t * 1.85 + sh)) * g),
    };
  });

  const meterLoop: Attachment<SVGSVGElement> = (svg) => {
    svg.dataset.bus = cfg[0];
    if (reduced.current) return;
    let alive = true, raf = 0, prev = performance.now();
    const tick = (now: number): void => {
      if (!alive) return;
      t += min(0.05, (now - prev) * 0.001) * 1.4;
      prev = now;
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => { alive = false; cancelAnimationFrame(raf); };
  };

  function onTrim(ev: PointerEvent): void {
    const r = (ev.currentTarget as SVGSVGElement).getBoundingClientRect();
    if (r.height) tr = max(0.15, min(1, 1 - (ev.clientY - r.top) / r.height));
  }
</script>

{#snippet st(k: string, v: string)}<div class="sb"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<main class="mst">
  <header class="hb">
    <div><span class="uid">STUTTGARTER TONSTUDIO · VSC-09</span><h1>Stereo Phase Vectorscope</h1></div>
    <menu class="bm" aria-label="Monitor bus">
      {#each BUSES as b, i (b[0])}<li><button type="button" class={['bb', bIdx === i && 'on']} aria-pressed={bIdx === i} onclick={() => (bIdx = i)}>{b[1]}</button></li>{/each}
    </menu>
  </header>
  <section class="brg" aria-label="Vectorscope and VU bridge">
    <svg class="msv" viewBox="0 0 980 390" role="img" aria-label="Lissajous vectorscope and VU meters" {@attach meterLoop} onpointermove={onTrim}>
      <rect x="6" y="6" width="968" height="378" fill="var(--crt)" stroke="var(--ed)" />
      <polygon points="240,22 414,196 240,370 66,196" fill="none" stroke="var(--ed)" stroke-width="2" />
      <polygon points={sc.poly} fill="var(--pf)" stroke="var(--ph)" stroke-width="3.4" />
      <line x1="478" y1="22" x2="478" y2="368" stroke="var(--ed)" />
      <rect x="510" y="54" width="430" height="68" fill="var(--sl)" stroke="var(--ed)" />
      <rect x="514" y="58" width={(sc.vuL * 422).toFixed(0)} height="60" fill="var(--ph)" />
      <rect x="510" y="160" width="430" height="68" fill="var(--sl)" stroke="var(--ed)" />
      <rect x="514" y="164" width={(sc.vuR * 422).toFixed(0)} height="60" fill="var(--ph)" />
      <rect x="510" y="268" width="430" height="54" fill="var(--sl)" stroke="var(--ed)" />
      <rect x={sc.corr >= 0 ? 725 : 725 + sc.corr * 210} y="274" width={max(8, abs(sc.corr) * 210).toFixed(0)} height="42" fill={sc.corr >= 0 ? 'var(--ph)' : 'var(--pk)'} />
    </svg>
  </section>
  <footer class="tr">
    <div class="sls">
      <label class="ct"><span>WIDTH · {wd}%</span><input type="range" min="40" max="170" step="2" bind:value={wd} /></label>
      <label class="ct"><span>PHASE · {round(sh * 90)}°</span><input type="range" min="0" max="1.6" step="0.04" bind:value={sh} /></label>
    </div>
    <div class="sg">{@render st('L VU', `${(sc.vuL * 24 - 22).toFixed(1)}dB`)}{@render st('R VU', `${(sc.vuR * 24 - 22).toFixed(1)}dB`)}{@render st('CORR', `${sc.corr >= 0 ? '+' : ''}${sc.corr.toFixed(2)}`)}</div>
  </footer>
</main>

<style>
  :global(:root){--hl:oklch(.13 .014 195);--fc:oklch(.16 .015 195);--crt:oklch(.10 .015 190);--sl:oklch(.14 .014 192);--ink:oklch(.95 .01 160);--mut:oklch(.90 .01 165);--ph:oklch(.81 .15 152);--pf:oklch(.75 .15 152 / .46);--pk:oklch(.76 .15 68);--ed:oklch(.31 .02 192)}
  :global(body){margin:0;background:var(--hl);color:var(--ink);font:400 1rem/1.4 'Rethink Sans Variable',sans-serif}
  .mst{max-width:86rem;margin:0 auto;padding:.85rem;box-sizing:border-box;display:grid;gap:.7rem}
  .hb,.brg,.tr{background:var(--fc);border:1px solid var(--ed);border-radius:2px}
  .hb{padding:.7rem .9rem;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:.7rem;border-top:2px solid var(--ph)}
  .uid,.ct span,.sb span{font:500 .7rem/1.2 'JetBrains Mono Variable',monospace;color:var(--mut)}
  .uid{display:block;color:var(--ph);margin-bottom:.12rem}
  h1{margin:0;font:600 clamp(2.2rem,3.3vw,2.75rem)/1.05 'Unbounded Variable',sans-serif}
  .bm{margin:0;padding:0;list-style:none;display:flex;gap:.35rem}
  .bb{padding:.45rem .68rem;background:var(--sl);color:var(--ink);border:1px solid var(--ed);font:inherit;font-size:.8rem;font-weight:600;cursor:pointer}
  .bb.on{background:var(--ph);border-color:var(--ph);color:oklch(.13 .02 180)}
  .brg{padding:.5rem}
  .msv{width:100%;height:auto;display:block;cursor:ns-resize}
  .tr{padding:.7rem .9rem;display:grid;grid-template-columns:1.35fr 1fr;gap:.7rem;align-items:center}
  .sls{display:grid;grid-template-columns:1fr 1fr;gap:.65rem}
  .ct{display:grid;gap:.22rem}
  input{width:100%;accent-color:var(--ph)}
  .sg{display:grid;grid-template-columns:repeat(3,1fr);gap:.35rem}
  .sb{background:var(--sl);border:1px solid var(--ed);padding:.35rem .45rem;display:grid;gap:.06rem}
  .sb strong{font:600 .82rem/1.2 'JetBrains Mono Variable',monospace;font-variant-numeric:tabular-nums}
  :focus-visible{outline:2px solid var(--ph);outline-offset:2px}
  @media(max-width:820px){.tr,.sls,.sg{grid-template-columns:1fr}}
</style>"""
    return _make_row("v9_it2_05_stuttgart_vectorscope", prompt, think, code)


# =============================================================================
# 06. Nagano Magnetics Lab — Reel-to-Reel Tape Deck & 24-Band Spectral (Canvas)
# =============================================================================
def build_06_nagano_tape_deck() -> dict[str, Any]:
    prompt = (
        "Build a dark studio mastering deck in Svelte 5.60 + Native Modern CSS for "
        "Nagano Magnetics Lab's 1/2-inch reel-to-reel tape transport and 24-band spectral bias monitor. "
        "Style the console in matte graphite-carbon with brushed-aluminum markings and vermilion-amber flux bars, "
        "pairing Bricolage Grotesque Variable display typography with Rethink Sans Variable labels and "
        "JetBrains Mono Variable timecode readouts. Include tape-speed transport selectors (7.5 / 15 / 30 ips), "
        "bias calibration control, rotating 10.5-inch reels coupled to a live 24-band spectral monitor, "
        "and calibrated head-flux telemetry."
    )
    think = (
        "Nagano Magnetics Lab tape deck: graphite-carbon, ivory ink, vermilion-amber OKLCH (`<=2px`), "
        "Bricolage Grotesque Variable + Rethink Sans Variable + JetBrains Mono Variable. High-DPI 2D canvas "
        "via `{@attach deckCanvas}` (`Attachment<HTMLCanvasElement>`) + `ResizeObserver` + `cancelAnimationFrame` "
        "renders rotating reels and 24-band flux bars; `MediaQuery` freezes on reduced motion."
    )
    code = r"""<script lang="ts">
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const { cos, sin, min, max, round, floor } = Math;
  const SPEEDS = [[7.5, '7.5 IPS', 'NAB 50µs'], [15, '15 IPS', 'IEC 35µs'], [30, '30 IPS', 'AES 17µs']] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let sIdx = $state(1), bias = $state(2.4), tel = $state.raw({ flux: '320nWb', tc: '00:14:22' });

  const mode = $derived(SPEEDS[sIdx] ?? SPEEDS[1]);
  const br = { ips: 15, bias: 2.4, px: 0.5, redraw: null as (() => void) | null };
  $effect(() => { br.ips = mode[0]; br.bias = bias; br.redraw?.(); });

  const deckCanvas: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement, ctx = canvas.getContext('2d');
    if (!host || !ctx) return;
    const isRed = reduced.current;
    let w = 960, h = 420, ph = 1.6, raf = 0, alive = true, prev = performance.now();
    const bg = 'oklch(.11 .01 258)', rim = 'oklch(.2 .01 255)', amb = 'oklch(.78 .14 72)', verm = 'oklch(.68 .19 30)';
    const disc = (x: number, y: number, r: number, f: string): void => { ctx.fillStyle = f; ctx.beginPath(); ctx.arc(x, y, r, 0, 6.28); ctx.fill(); };

    const reel = (cx: number, cy: number, r: number, a: number, tf: number): void => {
      ctx.save(); ctx.translate(cx, cy);
      disc(0, 0, r, rim); disc(0, 0, r * tf, 'oklch(.27 .03 45)');
      ctx.rotate(a);
      for (let i = 0; i < 3; i++) disc(cos(i * 2.09) * r * 0.56, sin(i * 2.09) * r * 0.56, r * 0.22, bg);
      disc(0, 0, r * 0.16, amb);
      ctx.restore();
    };

    const paint = (now: number): void => {
      if (!alive) return;
      if (!isRed) { ph += min(0.05, (now - prev) * 0.001) * (br.ips / 7); prev = now; }
      ctx.fillStyle = bg; ctx.fillRect(0, 0, w, h);
      const rr = min(w * 0.15, h * 0.31), ry = h * 0.36, lx = w * 0.24, rx = w * 0.76;
      reel(lx, ry, rr, ph * 1.3, 0.78); reel(rx, ry, rr, ph * 1.55 + 0.8, 0.62);
      ctx.fillStyle = verm; ctx.fillRect(lx, h * 0.62, rx - lx, 3);

      const px = w * 0.05, bw = (w - px * 2) / 20 - 4, by = h * 0.94, mh = h * 0.29;
      for (let i = 0; i < 20; i++) {
        const bh = max(10, min(mh, (0.5 + 0.36 * sin(ph * 2.4 + i * 0.5 + br.px * 3.5) + 0.22 * cos(ph * 3.5 - i * 0.7)) * mh * (0.75 + br.bias * 0.07)));
        ctx.fillStyle = bh > mh * 0.72 ? verm : amb;
        ctx.fillRect(px + i * (bw + 4), by - bh, bw, bh);
      }
      if (!isRed) raf = requestAnimationFrame(paint);
    };

    const sync = (): void => {
      const r = host.getBoundingClientRect(), dpr = min(devicePixelRatio || 1, 2);
      w = max(320, round(r.width)); h = max(260, round(r.height));
      canvas.width = round(w * dpr); canvas.height = round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0); paint(performance.now());
    };

    br.redraw = isRed ? () => paint(performance.now()) : null;
    const ro = new ResizeObserver(sync); ro.observe(host); sync();
    if (!isRed) raf = requestAnimationFrame(paint);
    return () => { alive = false; cancelAnimationFrame(raf); ro.disconnect(); br.redraw = null; };
  };

  function scrub(ev: PointerEvent): void {
    const r = (ev.currentTarget as HTMLElement).getBoundingClientRect();
    if (!r.width) return;
    const nx = max(0, min(1, (ev.clientX - r.left) / r.width));
    br.px = nx;
    tel = { flux: `${round(250 + nx * 180 + bias * 16)}nWb`, tc: `00:14:${floor(12 + nx * 42)}` };
    br.redraw?.();
  }
</script>

{#snippet stat(k: string, v: string)}<div class="rd"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<main class="dk">
  <header class="hd">
    <div><span class="mt">NAGANO MAGNETICS · MT-500</span><h1>Half-Inch Spectral Tape Deck</h1><p class="ld">Dual-reel transport and bias flux monitor.</p></div>
    <div class="sb" role="group" aria-label="Speed">{#each SPEEDS as s, i (s[0])}<button type="button" class={['sp', sIdx === i && 'on']} aria-pressed={sIdx === i} onclick={() => (sIdx = i)}>{s[1]}</button>{/each}</div>
  </header>
  <section class="st" onpointermove={scrub} aria-label="Tape deck"><canvas class="cv" {@attach deckCanvas} aria-label="Tape reels and spectrum"></canvas></section>
  <footer class="ft">
    <label class="bc"><span>BIAS · +{bias.toFixed(1)}dB</span><input type="range" min="0.5" max="5" step="0.1" bind:value={bias} /></label>
    <div class="rg">{@render stat('EQ', mode[2])}{@render stat('FLUX', tel.flux)}{@render stat('TC', tel.tc)}</div>
  </footer>
</main>

<style>
  :global(:root){--bg:oklch(.13 .01 260);--sf:oklch(.17 .01 258);--wl:oklch(.11 .01 260);--ink:oklch(.95 .01 82);--mut:oklch(.89 .01 80);--vm:oklch(.71 .17 34);--ln:oklch(.30 .01 256)}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font:400 1rem/1.4 'Rethink Sans Variable',sans-serif}
  .dk{min-height:100svh;max-width:86rem;margin:0 auto;padding:.8rem;box-sizing:border-box;display:grid;grid-template-rows:auto minmax(24rem,1fr) auto;gap:.65rem}
  .hd,.st,.ft{border:1px solid var(--ln);border-radius:2px}
  .hd,.ft{background:var(--sf);padding:.6rem .8rem}
  .hd{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:.6rem;border-bottom:2px solid var(--vm)}
  .mt,.bc span,.rd span{font:500 .7rem/1.2 'JetBrains Mono Variable',monospace;color:var(--mut)}
  .mt{display:block;color:var(--vm);margin-bottom:.08rem}
  h1{margin:0;font:600 clamp(2.35rem,3.8vw,3.05rem)/1.03 'Bricolage Grotesque Variable',sans-serif}
  .ld{margin:.1rem 0 0;color:var(--mut);font-size:.92rem}
  .sb{display:flex;gap:.3rem}
  .sp{padding:.4rem .66rem;background:var(--wl);color:var(--ink);border:1px solid var(--ln);font:inherit;font-size:.82rem;font-weight:600;cursor:pointer}
  .sp.on{background:var(--vm);border-color:var(--vm);color:oklch(.13 .01 30)}
  .st{position:relative;overflow:hidden;min-height:24rem;background:var(--wl);cursor:ew-resize}
  .cv{position:absolute;inset:0;width:100%;height:100%;display:block}
  .ft{display:grid;grid-template-columns:minmax(12rem,.8fr) minmax(0,1.5fr);gap:.6rem;align-items:center}
  .bc{display:grid;gap:.18rem}
  input{width:100%;accent-color:var(--vm)}
  .rg{display:grid;grid-template-columns:repeat(3,1fr);gap:.3rem}
  .rd{background:var(--wl);border:1px solid var(--ln);padding:.3rem .4rem;display:grid}
  .rd strong{font:600 .82rem/1.2 'JetBrains Mono Variable',monospace;font-variant-numeric:tabular-nums}
  :focus-visible{outline:2px solid var(--vm);outline-offset:2px}
  @media(max-width:860px){.ft,.rg{grid-template-columns:1fr}}
</style>"""
    return _make_row("v9_it2_06_nagano_tape_deck", prompt, think, code)


# =============================================================================
# 07. Osservatorio Sismico di Catania — Smoked-Paper Seismic Drum (Canvas)
# =============================================================================
def build_07_catania_seismograph() -> dict[str, Any]:
    prompt = (
        "Create a geophysical monitoring bench in Svelte 5.60 + Native Modern CSS for "
        "Osservatorio Sismico di Catania's rotating smoked-paper helicorder seismic drum recorder. "
        "Use a daylight volcanic-chalk drafting aesthetic with deep charcoal ink and terracotta-crimson stylus traces, "
        "Archivo Variable display headings, Newsreader Variable notes, and JetBrains Mono Variable station metrics. "
        "Include borehole array selectors (Caldera Rim / Rift Flank / Deep Crust), low-pass corner filter slider, "
        "a continuously advancing multi-track seismic helicorder drum, and real-time ground velocity telemetry."
    )
    think = (
        "Osservatorio Sismico di Catania drum recorder: daylight volcanic-chalk, basalt ink, crimson focus "
        "OKLCH (`<=2px`), Archivo Variable + Newsreader Variable + JetBrains Mono Variable. High-DPI 2D canvas "
        "via `{@attach drumCanvas}` (`Attachment<HTMLCanvasElement>`) + `ResizeObserver` + `cancelAnimationFrame` "
        "draws shaded drum paper and 5 stylus tracks; `MediaQuery` freezes on reduced motion."
    )
    code = r"""<script lang="ts">
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const { sin, cos, pow, min, max, round } = Math;
  const SITES = [['Caldera · CT-01', '420m', 1.24, 1.55], ['Rift · CT-04', '880m', 1.0, 1.12], ['Crust · CT-09', '1640m', 1.46, 0.88]] as const;
  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let sIdx = $state(0), corner = $state(4.8), rd = $state.raw({ pga: '0.18mm/s', fq: '2.4Hz' });

  const site = $derived(SITES[sIdx] ?? SITES[0]);
  const st = { g: 1.24, tr: 1.55, c: 4.8, cy: 0.48, redraw: null as (() => void) | null };
  $effect(() => { st.g = site[2]; st.tr = site[3]; st.c = corner; st.redraw?.(); });

  const drumCanvas: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement, ctx = canvas.getContext('2d');
    if (!host || !ctx) return;
    const isRed = reduced.current;
    let w = 960, h = 420, sc = 2.4, raf = 0, live = true, last = performance.now();

    const draw = (now: number): void => {
      if (!live) return;
      if (!isRed) { sc += min(0.05, (now - last) * 0.001) * (1.5 + st.tr * 0.72); last = now; }

      const gr = ctx.createLinearGradient(0, 0, 0, h);
      gr.addColorStop(0, 'oklch(.89 .01 78)'); gr.addColorStop(0.5, 'oklch(.96 .01 78)'); gr.addColorStop(1, 'oklch(.88 .01 76)');
      ctx.fillStyle = gr; ctx.fillRect(0, 0, w, h);

      ctx.strokeStyle = 'oklch(.74 .01 72)'; ctx.lineWidth = 1;
      for (let x = w - ((sc * 60) % 58); x > 0; x -= 58) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke(); }

      const penX = w * 0.88;
      for (let row = 0; row < 5; row++) {
        const by = ((row + 0.55) / 5) * h, foc = row === 2, ink = foc ? 'oklch(.47 .18 26)' : 'oklch(.21 .02 32)';
        ctx.beginPath();
        let ly = by;
        for (let i = 0; i <= 92; i++) {
          const x = 16 + (i / 92) * (penX - 16), u = (92 - i) * 0.1 + sc * 1.65 + row * 1.9;
          const b = pow(0.5 + 0.5 * sin(u * 0.37 + row), 3);
          ly = by + (sin(u * (1.8 + st.c * 0.35)) * 0.62 + cos(u * (4.1 + st.c * 0.4)) * 0.38) * (0.32 + b * 0.94) * st.g * (foc ? 42 : 30) * (0.75 + st.cy * 0.5);
          if (i === 0) ctx.moveTo(x, ly); else ctx.lineTo(x, ly);
        }
        ctx.strokeStyle = ink; ctx.lineWidth = foc ? 3.2 : 2.2; ctx.stroke();
        ctx.fillStyle = ink; ctx.fillRect(penX - 4, ly - 4, 9, 9);
      }
      if (!isRed) raf = requestAnimationFrame(draw);
    };

    const sync = (): void => {
      const box = host.getBoundingClientRect(), dpr = min(devicePixelRatio || 1, 2);
      w = max(320, round(box.width)); h = max(260, round(box.height));
      canvas.width = round(w * dpr); canvas.height = round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0); draw(performance.now());
    };

    st.redraw = isRed ? () => draw(performance.now()) : null;
    const ro = new ResizeObserver(sync); ro.observe(host); sync();
    if (!isRed) raf = requestAnimationFrame(draw);
    return () => { live = false; cancelAnimationFrame(raf); ro.disconnect(); st.redraw = null; };
  };

  function probe(ev: PointerEvent): void {
    const r = (ev.currentTarget as HTMLElement).getBoundingClientRect();
    if (!r.height) return;
    const ny = max(0, min(1, (ev.clientY - r.top) / r.height));
    st.cy = ny;
    rd = { pga: `${(0.08 + ny * 0.42 * site[2]).toFixed(2)}mm/s`, fq: `${(1.1 + corner * 0.35 + ny * 0.8).toFixed(1)}Hz` };
    st.redraw?.();
  }
</script>

{#snippet mbox(l: string, v: string)}<div class="bx"><span>{l}</span><strong>{v}</strong></div>{/snippet}

<main class="gl">
  <header class="tb">
    <div><span class="sc">OSSERVATORIO DI CATANIA · H-5</span><h1>Volcanic Seismic Drum Recorder</h1><p class="ld">Tri-axial smoked-paper helicorder drum.</p></div>
    <div class="sl" role="group" aria-label="Station">{#each SITES as s, i (s[0])}<button type="button" class={['sb', sIdx === i && 'on']} aria-pressed={sIdx === i} onclick={() => (sIdx = i)}>{s[0]}</button>{/each}</div>
  </header>
  <section class="db" onpointermove={probe} aria-label="Seismic drum"><canvas class="dc" {@attach drumCanvas} aria-label="Seismic helicorder chart"></canvas></section>
  <footer class="bb">
    <label class="fc"><span>LOW-PASS · {corner.toFixed(1)} Hz</span><input type="range" min="1.2" max="9.6" step="0.2" bind:value={corner} /></label>
    <div class="mr">{@render mbox('DEPTH', site[1])}{@render mbox('VEL', rd.pga)}{@render mbox('FREQ', rd.fq)}</div>
  </footer>
</main>

<style>
  :global(:root){--ck:oklch(.96 .01 78);--cd:oklch(.92 .01 76);--ink:oklch(.18 .02 30);--mut:oklch(.27 .02 32);--cr:oklch(.47 .18 26);--ln:oklch(.74 .02 74)}
  :global(body){margin:0;background:var(--ck);color:var(--ink);font:400 1rem/1.45 'Newsreader Variable',serif}
  .gl{min-height:100svh;max-width:85rem;margin:0 auto;padding:.85rem;box-sizing:border-box;display:grid;grid-template-rows:auto minmax(24rem,1fr) auto;gap:.7rem}
  .tb,.db,.bb{border:1px solid var(--ln);border-radius:2px;background:var(--ck)}
  .tb,.bb{padding:.68rem .88rem}
  .tb{border-top:3px solid var(--cr);display:grid;grid-template-columns:1.2fr 1fr;gap:.65rem;align-items:end}
  .sc,.fc span,.bx span{font:500 .7rem/1.2 'JetBrains Mono Variable',monospace;color:var(--mut)}
  .sc{display:block;color:var(--cr);margin-bottom:.1rem}
  h1{margin:0;font:700 clamp(2.35rem,3.8vw,3rem)/1.03 'Archivo Variable',sans-serif}
  .ld{margin:.1rem 0 0;color:var(--mut);font-size:.96rem}
  .sl{display:grid;grid-template-columns:repeat(3,1fr);gap:.32rem}
  .sb{padding:.44rem;background:var(--cd);color:var(--ink);border:1px solid var(--ln);font:600 .74rem/1.15 'JetBrains Mono Variable',monospace;cursor:pointer}
  .sb.on{background:var(--cr);border-color:var(--cr);color:oklch(.97 .01 78)}
  .db{position:relative;overflow:hidden;min-height:24rem;cursor:ns-resize}
  .dc{position:absolute;inset:0;width:100%;height:100%;display:block}
  .bb{display:grid;grid-template-columns:minmax(12rem,.8fr) minmax(0,1.6fr);gap:.65rem;align-items:center}
  .fc{display:grid;gap:.2rem}
  input{width:100%;accent-color:var(--cr)}
  .mr{display:grid;grid-template-columns:repeat(3,1fr);gap:.34rem}
  .bx{background:var(--cd);border:1px solid var(--ln);padding:.34rem .44rem;display:grid;gap:.06rem}
  .bx strong{font:600 .83rem/1.2 'JetBrains Mono Variable',monospace;font-variant-numeric:tabular-nums}
  :focus-visible{outline:2px solid var(--cr);outline-offset:2px}
  @media(max-width:860px){.tb,.bb,.sl{grid-template-columns:1fr}.mr{grid-template-columns:1fr 1fr}}
</style>"""
    return _make_row("v9_it2_07_catania_seismograph", prompt, think, code)


# =============================================================================
# 08. Narvik Hydroacoustics — Multi-Beam Phased Sonar Bearing Console (Canvas)
# =============================================================================
def build_08_narvik_sonar_array() -> dict[str, Any]:
    prompt = (
        "Design a dark maritime hydroacoustic rack console in Svelte 5.60 + Native Modern CSS for "
        "Narvik Hydroacoustics' 16-element phased sonar array and bearing-sweep display. "
        "Use deep abyssal-navy steel panels with cyan-phosphor sonar returns and crisp tabular telemetry, "
        "pairing Syne Variable display headings with Space Grotesk Variable controls and JetBrains Mono Variable "
        "bearing coordinates. Include pulse-mode selectors (Passive Listen / Active CW / Swept Chirp), "
        "beamwidth aperture control, a live polar sonar sweep coupled with a bearing-time waterfall strip, "
        "and hydrophone depth status."
    )
    think = (
        "Narvik Hydroacoustics sonar rack: abyssal navy, cyan phosphor, ice ink OKLCH (`<=2px`), Syne Variable "
        "+ Space Grotesk Variable + JetBrains Mono Variable. High-DPI 2D canvas via `{@attach sonarCanvas}` "
        "(`Attachment<HTMLCanvasElement>`) + `ResizeObserver` + `cancelAnimationFrame` renders polar sweep, "
        "echoes, and waterfall; `MediaQuery` holds one scan on reduced motion."
    )
    code = r"""<script lang="ts">
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const { cos, sin, exp, min, max, round } = Math;
  const MODES = [['Passive', '1.2 kHz', 1.0], ['Active CW', '6.8 kHz', 1.5], ['FM Chirp', '14.4 kHz', 2.0]] as const;
  const CONTACTS = [[0.85, 0.44], [2.35, 0.72], [4.15, 0.58]] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let mIdx = $state(1), ap = $state(18), brg = $state.raw({ deg: '084°', rng: '4.2km' });

  const act = $derived(MODES[mIdx] ?? MODES[1]);
  const sh = { rate: 1.5, ap: 18, ca: 1.4, redraw: null as (() => void) | null };
  $effect(() => { sh.rate = act[2]; sh.ap = ap; sh.redraw?.(); });

  const sonarCanvas: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement, ctx = canvas.getContext('2d');
    if (!host || !ctx) return;
    const isRed = reduced.current;
    let w = 960, h = 420, sw = 1.4, raf = 0, live = true, prev = performance.now();

    const draw = (now: number): void => {
      if (!live) return;
      if (!isRed) { sw = (sw + min(0.05, (now - prev) * 0.001) * sh.rate) % 6.283; prev = now; }
      ctx.fillStyle = 'oklch(.10 .02 242)'; ctx.fillRect(0, 0, w, h);

      const cx = w * 0.3, cy = h * 0.5, mr = min(w * 0.25, h * 0.43), brd = sh.ap * 0.0175;
      for (let k = 0; k < 4; k++) {
        ctx.fillStyle = `oklch(.76 .14 202 / ${(0.52 * (1 - k / 4)).toFixed(2)})`;
        ctx.beginPath(); ctx.moveTo(cx, cy); ctx.arc(cx, cy, mr, sw - brd * (k + 1) * 0.65, sw - brd * k * 0.65); ctx.closePath(); ctx.fill();
      }
      ctx.strokeStyle = 'oklch(.34 .04 220)'; ctx.lineWidth = 1.2;
      for (let i = 1; i <= 3; i++) { ctx.beginPath(); ctx.arc(cx, cy, (mr * i) / 3, 0, 6.28); ctx.stroke(); }

      for (const [a, d] of CONTACTS) {
        const gl = max(0.25, exp(-(((sw - a) % 6.28 + 6.28) % 6.28) * 0.85));
        ctx.fillStyle = `oklch(.86 .15 196 / ${gl.toFixed(2)})`;
        ctx.beginPath(); ctx.arc(cx + cos(a) * mr * d, cy + sin(a) * mr * d, 5 + gl * 6, 0, 6.28); ctx.fill();
      }

      const wx = w * 0.58, wy = h * 0.1, cw = (w * 0.38) / 8, ch = (h * 0.8) / 8;
      for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) {
        ctx.fillStyle = `oklch(${(0.22 + max(0, 0.5 + 0.44 * sin(sw * 2.3 - r * 0.5 + c * 0.6 + sh.ca)) * 0.58).toFixed(2)} .12 202)`;
        ctx.fillRect(wx + c * cw + 1, wy + r * ch + 1, cw - 2, ch - 2);
      }
      if (!isRed) raf = requestAnimationFrame(draw);
    };

    const sync = (): void => {
      const box = host.getBoundingClientRect(), dpr = min(devicePixelRatio || 1, 2);
      w = max(320, round(box.width)); h = max(260, round(box.height));
      canvas.width = round(w * dpr); canvas.height = round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0); draw(performance.now());
    };

    sh.redraw = isRed ? () => draw(performance.now()) : null;
    const ro = new ResizeObserver(sync); ro.observe(host); sync();
    if (!isRed) raf = requestAnimationFrame(draw);
    return () => { live = false; cancelAnimationFrame(raf); ro.disconnect(); sh.redraw = null; };
  };

  function track(ev: PointerEvent): void {
    const r = (ev.currentTarget as HTMLElement).getBoundingClientRect();
    if (!r.width || !r.height) return;
    const nx = max(0, min(1, (ev.clientX - r.left) / r.width)), ny = max(0, min(1, (ev.clientY - r.top) / r.height));
    sh.ca = nx * 6.28;
    brg = { deg: `${round(nx * 359)}°`, rng: `${(0.8 + ny * 7.6).toFixed(1)}km` };
    sh.redraw?.();
  }
</script>

{#snippet hc(k: string, v: string)}<div class="cl"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<main class="sr">
  <header class="tp">
    <div><span class="cs">NARVIK HYDROACOUSTICS · NH-16</span><h1>Phased Sonar Console</h1><p class="ld">Multi-beam sweep and waterfall.</p></div>
    <div class="pt" role="group" aria-label="Pulse">{#each MODES as m, i (m[0])}<button type="button" class={['pb', mIdx === i && 'on']} aria-pressed={mIdx === i} onclick={() => (mIdx = i)}>{m[0]}</button>{/each}</div>
  </header>
  <section class="hl" onpointermove={track} aria-label="Sonar"><canvas class="sc" {@attach sonarCanvas} aria-label="Sonar sweep"></canvas></section>
  <footer class="ft">
    <label class="bc"><span>BEAM · {ap}°</span><input type="range" min="8" max="42" step="2" bind:value={ap} /></label>
    <div class="hr">{@render hc('FREQ', act[1])}{@render hc('BRG', brg.deg)}{@render hc('RNG', brg.rng)}</div>
  </footer>
</main>

<style>
  :global(:root){--ab:oklch(.12 .03 240);--bh:oklch(.15 .03 238);--pt:oklch(.10 .02 242);--ink:oklch(.96 .01 210);--mut:oklch(.89 .01 208);--cy:oklch(.83 .14 202);--ln:oklch(.30 .04 234)}
  :global(body){margin:0;background:var(--ab);color:var(--ink);font:400 1rem/1.4 'Space Grotesk Variable',sans-serif}
  .sr{min-height:100svh;max-width:86rem;margin:0 auto;padding:.8rem;box-sizing:border-box;display:grid;grid-template-rows:auto minmax(24rem,1fr) auto;gap:.6rem}
  .tp,.hl,.ft{border:1px solid var(--ln);border-radius:2px}
  .tp,.ft{background:var(--bh);padding:.6rem .8rem}
  .tp{border-left:3px solid var(--cy);display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:.6rem}
  .cs,.bc span,.cl span{font:500 .7rem/1.2 'JetBrains Mono Variable',monospace;color:var(--mut)}
  .cs{display:block;color:var(--cy);margin-bottom:.08rem}
  h1{margin:0;font:700 clamp(2.3rem,3.6vw,2.95rem)/1.03 'Syne Variable',sans-serif}
  .ld{margin:.1rem 0 0;color:var(--mut);font-size:.92rem}
  .pt{display:flex;gap:.3rem}
  .pb{padding:.4rem .66rem;background:var(--pt);color:var(--ink);border:1px solid var(--ln);font:inherit;font-size:.8rem;font-weight:600;cursor:pointer}
  .pb.on{background:var(--cy);border-color:var(--cy);color:oklch(.13 .02 236)}
  .hl{position:relative;overflow:hidden;min-height:24rem;background:var(--pt);cursor:crosshair}
  .sc{position:absolute;inset:0;width:100%;height:100%;display:block}
  .ft{display:grid;grid-template-columns:minmax(12rem,.8fr) minmax(0,1.5fr);gap:.6rem;align-items:center}
  .bc,.cl{display:grid;gap:.1rem}
  input{width:100%;accent-color:var(--cy)}
  .hr{display:grid;grid-template-columns:repeat(3,1fr);gap:.3rem}
  .cl{background:var(--pt);border:1px solid var(--ln);padding:.3rem .4rem}
  .cl strong{font:600 .83rem/1.2 'JetBrains Mono Variable',monospace;font-variant-numeric:tabular-nums}
  :focus-visible{outline:2px solid var(--cy);outline-offset:2px}
  @media(max-width:860px){.ft,.hr{grid-template-columns:1fr}}
</style>"""
    return _make_row("v9_it2_08_narvik_sonar_array", prompt, think, code)


# =============================================================================
# 09. Wetzlar Optik Prüfwerk — Focal-Plane Shutter Curtain Bench (Canvas)
# =============================================================================
def build_09_wetzlar_shutter_bench() -> dict[str, Any]:
    prompt = (
        "Build a dark optical metrology bench in Svelte 5.60 + Native Modern CSS for "
        "Wetzlar Optik Prüfwerk's focal-plane titanium shutter curtain velocity tester. "
        "Style the console in anodized titanium-charcoal with warm tungsten-vermilion optical slit metering, "
        "Fraunces Variable display headings, Rethink Sans Variable prose, and JetBrains Mono Variable "
        "millisecond readouts. Include shutter-speed detents (1/250 s, 1/1000 s, 1/4000 s), "
        "curtain-tension vernier control, a live focal-plane slit transit visualizer with photo-diode "
        "exposure curve, and travel-time diagnostics."
    )
    think = (
        "Wetzlar Optik Prüfwerk shutter bench: titanium-charcoal, tungsten-amber, vermilion OKLCH (`<=2px`), "
        "Fraunces Variable + Rethink Sans Variable + JetBrains Mono Variable. High-DPI 2D canvas via "
        "`{@attach benchCanvas}` (`Attachment<HTMLCanvasElement>`) + `ResizeObserver` + `cancelAnimationFrame` "
        "renders traveling curtains and diode curve; `MediaQuery` holds a static pose."
    )
    code = r"""<script lang="ts">
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const { sin, exp, pow, min, max, round } = Math;
  const DETENTS = [['1/250 s', 0.44, 4.0, 0.68], ['1/1000 s', 0.24, 1.0, 0.96], ['1/4000 s', 0.11, 0.25, 1.3]] as const;
  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let dIdx = $state(1), tens = $state(64), sen = $state.raw({ c1: '3.42ms', ev: '+0.04EV' });

  const det = $derived(DETENTS[dIdx] ?? DETENTS[1]);
  const bus = { slit: 0.24, rate: 0.96, tens: 64, pos: 0.5, redraw: null as (() => void) | null };
  $effect(() => { bus.slit = det[1]; bus.rate = det[3]; bus.tens = tens; bus.redraw?.(); });

  const benchCanvas: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement, ctx = canvas.getContext('2d');
    if (!host || !ctx) return;
    const isRed = reduced.current;
    let w = 960, h = 420, cyc = 0.56, raf = 0, alive = true, prev = performance.now();

    const draw = (now: number): void => {
      if (!alive) return;
      if (!isRed) { cyc = (cyc + min(0.05, (now - prev) * 0.001) * bus.rate * (0.65 + bus.tens / 140)) % 1.38; prev = now; }
      ctx.fillStyle = 'oklch(.11 .01 58)'; ctx.fillRect(0, 0, w, h);

      const gx = w * 0.06, gy = h * 0.08, gw = w * 0.88, gh = h * 0.48;
      const gl = ctx.createLinearGradient(gx, gy, gx + gw, gy);
      gl.addColorStop(0, 'oklch(.76 .14 72)'); gl.addColorStop(1, 'oklch(.72 .16 40)');
      ctx.fillStyle = gl; ctx.fillRect(gx, gy, gw, gh);

      const lead = min(1, max(0, cyc)), trail = min(1, max(0, cyc - bus.slit));
      ctx.fillStyle = 'oklch(.18 .01 58)';
      ctx.fillRect(gx, gy, gw * trail, gh); ctx.fillRect(gx + gw * lead, gy, gw * (1 - lead), gh);
      ctx.fillStyle = 'oklch(.68 .19 32)';
      ctx.fillRect(gx + gw * trail - 2, gy, 4, gh); ctx.fillRect(gx + gw * lead - 2, gy, 4, gh);

      const cy0 = h * 0.64, ch = h * 0.28;
      ctx.fillStyle = 'oklch(.14 .01 58)'; ctx.fillRect(gx, cy0, gw, ch);
      ctx.beginPath();
      for (let i = 0; i <= 44; i++) {
        const u = i / 44, env = exp(-pow((u - lead + bus.slit * 0.5) / max(0.08, bus.slit * 0.65), 2));
        const y = cy0 + ch - 10 - max(0.05, min(0.95, env * 0.85 + 0.08 * sin(u * 24 + cyc * 9 + bus.pos * 5))) * (ch - 20);
        if (i === 0) ctx.moveTo(gx, y); else ctx.lineTo(gx + u * gw, y);
      }
      ctx.lineTo(gx + gw, cy0 + ch - 6); ctx.lineTo(gx, cy0 + ch - 6); ctx.closePath();
      ctx.fillStyle = 'oklch(.76 .14 68 / .44)'; ctx.fill();
      ctx.strokeStyle = 'oklch(.84 .14 78)'; ctx.lineWidth = 2.6; ctx.stroke();
      if (!isRed) raf = requestAnimationFrame(draw);
    };

    const sync = (): void => {
      const r = host.getBoundingClientRect(), dpr = min(devicePixelRatio || 1, 2);
      w = max(320, round(r.width)); h = max(260, round(r.height));
      canvas.width = round(w * dpr); canvas.height = round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0); draw(performance.now());
    };

    bus.redraw = isRed ? () => draw(performance.now()) : null;
    const ro = new ResizeObserver(sync); ro.observe(host); sync();
    if (!isRed) raf = requestAnimationFrame(draw);
    return () => { alive = false; cancelAnimationFrame(raf); ro.disconnect(); bus.redraw = null; };
  };

  function inspect(ev: PointerEvent): void {
    const r = (ev.currentTarget as HTMLElement).getBoundingClientRect();
    if (!r.width) return;
    const nx = max(0, min(1, (ev.clientX - r.left) / r.width)), dl = (nx - 0.5) * 0.14;
    bus.pos = nx;
    sen = { c1: `${(4.1 - tens * 0.012 + dl).toFixed(2)}ms`, ev: `${dl >= 0 ? '+' : ''}${(dl * 0.65).toFixed(2)}EV` };
    bus.redraw?.();
  }
</script>

{#snippet tile(k: string, v: string)}<div class="tl"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<main class="lab">
  <aside class="cc">
    <header><span class="tg">WETZLAR OPTIK · FP-36</span><h1>Focal-Plane Shutter Tester</h1></header>
    <div class="db" role="group" aria-label="Detent">{#each DETENTS as d, i (d[0])}<button type="button" class={['bt', dIdx === i && 'on']} aria-pressed={dIdx === i} onclick={() => (dIdx = i)}><strong>{d[0]}</strong><span>{d[2]}ms</span></button>{/each}</div>
    <label class="tc"><span>TENSION · {tens} N·mm</span><input type="range" min="36" max="92" step="1" bind:value={tens} /></label>
    <div class="sg">{@render tile('TRANSIT', sen.c1)}{@render tile('DRIFT', sen.ev)}{@render tile('SLIT', `${(det[1] * 36).toFixed(1)}mm`)}</div>
  </aside>
  <section class="gs" onpointermove={inspect} aria-label="Shutter bench"><canvas class="gc" {@attach benchCanvas} aria-label="Shutter curtains and diode curve"></canvas></section>
</main>

<style>
  :global(:root){--t1:oklch(.14 .01 58);--t2:oklch(.18 .01 58);--t0:oklch(.11 .01 58);--ink:oklch(.96 .01 82);--mut:oklch(.84 .01 78);--tu:oklch(.82 .13 76);--vm:oklch(.69 .18 32);--ln:oklch(.31 .01 60)}
  :global(body){margin:0;background:var(--t1);color:var(--ink);font:400 1rem/1.4 'Rethink Sans Variable',sans-serif}
  .lab{min-height:100svh;max-width:86rem;margin:0 auto;padding:.8rem;box-sizing:border-box;display:grid;grid-template-columns:minmax(16rem,.78fr) minmax(0,1.65fr);gap:.7rem}
  .cc,.gs{border:1px solid var(--ln);border-radius:2px}
  .cc{background:var(--t2);padding:.75rem;display:grid;gap:.65rem;align-content:start;border-top:2px solid var(--vm)}
  .tg,.tc span,.tl span,.bt span{font:500 .7rem/1.2 'JetBrains Mono Variable',monospace;color:var(--mut)}
  .tg{display:block;color:var(--tu);margin-bottom:.1rem}
  h1{margin:0;font:600 clamp(2.35rem,3.6vw,3rem)/1.03 'Fraunces Variable',serif}
  .db{display:grid;gap:.3rem}
  .bt{display:flex;justify-content:space-between;padding:.44rem .56rem;background:var(--t0);color:var(--ink);border:1px solid var(--ln);font:inherit;cursor:pointer}
  .bt.on{background:var(--tu);border-color:var(--tu);color:oklch(.14 .01 58)}
  .bt.on span{color:oklch(.22 .02 58)}
  .tc{display:grid;gap:.2rem}
  input{width:100%;accent-color:var(--tu)}
  .sg{display:grid;gap:.32rem}
  .tl{background:var(--t0);border:1px solid var(--ln);padding:.34rem .46rem;display:flex;justify-content:space-between}
  .tl strong{font:600 .84rem/1.2 'JetBrains Mono Variable',monospace;font-variant-numeric:tabular-nums}
  .gs{position:relative;overflow:hidden;min-height:25rem;background:var(--t0);cursor:ew-resize}
  .gc{position:absolute;inset:0;width:100%;height:100%;display:block}
  :focus-visible{outline:2px solid var(--tu);outline-offset:2px}
  @media(max-width:860px){.lab{grid-template-columns:1fr}.gs{min-height:21rem}}
</style>"""
    return _make_row("v9_it2_09_wetzlar_shutter_bench", prompt, think, code)


# =============================================================================
# 10. St. Gallen Typografie Werk — Kinetic Specimen & Baseline Console (Canvas)
# =============================================================================
def build_10_st_gallen_kinetic_console() -> dict[str, Any]:
    prompt = (
        "Build a kinetic typographic studio console in Svelte 5.60 + Native Modern CSS for "
        "St. Gallen Typografie Werk's optical baseline-grid plotter and variable-stroke specimen deck. "
        "Style the workspace in deep carbon-ink with stark chalk typography and signal-vermilion grid rules, "
        "pairing Space Grotesk Variable display with Newsreader Variable editorial captions and "
        "JetBrains Mono Variable typographic measurements. Include grid-architecture selectors "
        "(Modular / Columnar / Harmonic), optical weight and tracking faders, a live kinetic glyph-grid "
        "plotter surface, and specimen proportion telemetry."
    )
    think = (
        "St. Gallen Typografie Werk console: carbon-ink, chalk typography, signal vermilion OKLCH (`<=2px`), "
        "Space Grotesk Variable + Newsreader Variable + JetBrains Mono Variable. High-DPI 2D canvas via "
        "`{@attach plotterCanvas}` (`Attachment<HTMLCanvasElement>`) + `ResizeObserver` + `cancelAnimationFrame` "
        "plots modular rhythm blocks and vernier cursor; `MediaQuery` freezes on reduced motion."
    )
    code = r"""<script lang="ts">
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const { sin, hypot, min, max, round, floor } = Math;
  const ARCHS = [['modular', 'Modular 8×5', 8, '1:1.414'], ['columnar', 'Columnar 12', 12, '3:4'], ['harmonic', 'Harmonic 9', 9, '1:1.618']] as const;
  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let aIdx = $state(0), wt = $state(620), tr = $state(18), cur = $state.raw({ col: 'COL 04', base: '16pt' });

  const arch = $derived(ARCHS[aIdx] ?? ARCHS[0]);
  const bus = { arch: 'modular', cols: 8, wt: 620, tr: 18, px: 0.48, py: 0.46, redraw: null as (() => void) | null };
  $effect(() => { bus.arch = arch[0]; bus.cols = arch[2]; bus.wt = wt; bus.tr = tr; bus.redraw?.(); });

  const plotterCanvas: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement, ctx = canvas.getContext('2d');
    if (!host || !ctx) return;
    const isRed = reduced.current;
    let w = 960, h = 420, t = 1.5, raf = 0, act = true, last = performance.now();

    const draw = (now: number): void => {
      if (!act) return;
      if (!isRed) { t += min(0.05, (now - last) * 0.001) * 1.3; last = now; }
      ctx.fillStyle = 'oklch(.11 .01 260)'; ctx.fillRect(0, 0, w, h);

      const pad = 22, iw = w - 44, ih = h - 44, cols = bus.cols, cw = iw / cols, rh = ih / 5;
      const sc = (bus.wt - 200) / 700, gap = 3 + (bus.tr / 40) * 8;
      for (let r = 0; r < 5; r++) {
        for (let c = 0; c < cols; c++) {
          const ph = bus.arch === 'harmonic'
            ? sin(t * 2 + hypot(c - cols * bus.px, r - 5 * bus.py) * 0.85)
            : bus.arch === 'columnar'
              ? sin(t * 2.1 + c * 0.65 - r * 0.35 + bus.px * 4)
              : sin(t * 1.9 + c * 0.55 + r * 0.9 + bus.py * 3);
          const x = pad + c * cw + gap, y = pad + r * rh + gap, bw = max(8, cw - gap * 2);
          const bh = max(8, (rh - gap * 2) * (0.22 + (0.5 + 0.5 * ph) * (0.48 + sc * 0.28)));
          ctx.fillStyle = (c + r) % 4 === 0 && ph > 0.15 ? 'oklch(.67 .2 28)' : 'oklch(.89 .01 90)';
          ctx.fillRect(x, y + (rh - gap * 2 - bh), bw, bh);
        }
      }
      ctx.fillStyle = 'oklch(.67 .2 28)';
      ctx.fillRect(pad + ((t * 0.18 + bus.px) % 1) * iw, pad, 3, ih);
      if (!isRed) raf = requestAnimationFrame(draw);
    };

    const sync = (): void => {
      const box = host.getBoundingClientRect(), dpr = min(devicePixelRatio || 1, 2);
      w = max(320, round(box.width)); h = max(260, round(box.height));
      canvas.width = round(w * dpr); canvas.height = round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0); draw(performance.now());
    };

    bus.redraw = isRed ? () => draw(performance.now()) : null;
    const ro = new ResizeObserver(sync); ro.observe(host); sync();
    if (!isRed) raf = requestAnimationFrame(draw);
    return () => { act = false; cancelAnimationFrame(raf); ro.disconnect(); bus.redraw = null; };
  };

  function move(ev: PointerEvent): void {
    const r = (ev.currentTarget as HTMLElement).getBoundingClientRect();
    if (!r.width || !r.height) return;
    const nx = max(0, min(1, (ev.clientX - r.left) / r.width)), ny = max(0, min(1, (ev.clientY - r.top) / r.height));
    bus.px = nx; bus.py = ny;
    cur = { col: `COL ${String(min(arch[2], floor(nx * arch[2]) + 1)).padStart(2, '0')}`, base: `${round(12 + ny * 12)}pt` };
    bus.redraw?.();
  }
</script>

{#snippet dat(k: string, v: string)}<div class="dt"><span>{k}</span><strong>{v}</strong></div>{/snippet}

<main class="tc">
  <header class="fh">
    <div><span class="im">ST. GALLEN TYPOGRAFIE · DECK 08</span><h1>Optical Baseline-Grid Plotter</h1><p class="ld">Variable grotesque cadence and rhythm grid.</p></div>
    <div class="ab" role="group" aria-label="Grid">{#each ARCHS as a, i (a[0])}<button type="button" class={['bt', aIdx === i && 'on']} aria-pressed={aIdx === i} onclick={() => (aIdx = i)}>{a[1]}</button>{/each}</div>
  </header>
  <section class="ps" onpointermove={move} aria-label="Baseline plotter"><canvas class="pc" {@attach plotterCanvas} aria-label="Baseline grid specimen"></canvas></section>
  <footer class="sb">
    <div class="af">
      <label class="ax"><span>WEIGHT · {wt}</span><input type="range" min="300" max="850" step="10" bind:value={wt} /></label>
      <label class="ax"><span>TRACK · {tr}</span><input type="range" min="0" max="40" step="2" bind:value={tr} /></label>
    </div>
    <div class="ds">{@render dat('RATIO', arch[3])}{@render dat('COL', cur.col)}{@render dat('BASE', cur.base)}</div>
  </footer>
</main>

<style>
  :global(:root){--bg:oklch(.13 .01 260);--pl:oklch(.16 .01 260);--pt:oklch(.11 .01 260);--ck:oklch(.96 .005 90);--mut:oklch(.91 .005 90);--sg:oklch(.67 .2 28);--ln:oklch(.30 .01 260)}
  :global(body){margin:0;background:var(--bg);color:var(--ck);font:400 1rem/1.45 'Newsreader Variable',serif}
  .tc{min-height:100svh;max-width:86rem;margin:0 auto;padding:.85rem;box-sizing:border-box;display:grid;grid-template-rows:auto minmax(24rem,1fr) auto;gap:.7rem}
  .fh,.ps,.sb{border:1px solid var(--ln);border-radius:2px}
  .fh,.sb{background:var(--pl);padding:.68rem .88rem}
  .fh{border-bottom:2px solid var(--sg);display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:.65rem}
  .im,.ax span,.dt span{font:500 .7rem/1.2 'JetBrains Mono Variable',monospace;color:var(--mut)}
  .im{display:block;color:var(--sg);margin-bottom:.1rem}
  h1{margin:0;font:700 clamp(2.35rem,3.8vw,3.05rem)/1.02 'Space Grotesk Variable',sans-serif}
  .ld{margin:.1rem 0 0;color:var(--mut);font-size:.96rem}
  .ab{display:flex;gap:.34rem}
  .bt{padding:.44rem .7rem;background:var(--pt);color:var(--ck);border:1px solid var(--ln);font:600 .82rem/1.1 'Space Grotesk Variable',sans-serif;cursor:pointer}
  .bt.on{background:var(--sg);border-color:var(--sg);color:oklch(.98 .005 90)}
  .ps{position:relative;overflow:hidden;min-height:24rem;background:var(--pt);cursor:crosshair}
  .pc{position:absolute;inset:0;width:100%;height:100%;display:block}
  .sb{display:grid;grid-template-columns:1.1fr 1.3fr;gap:.65rem;align-items:center}
  .af{display:grid;grid-template-columns:1fr 1fr;gap:.6rem}
  .ax{display:grid;gap:.2rem}
  input{width:100%;accent-color:var(--sg)}
  .ds{display:grid;grid-template-columns:repeat(3,1fr);gap:.34rem}
  .dt{background:var(--pt);border:1px solid var(--ln);padding:.34rem .44rem;display:grid;gap:.06rem}
  .dt strong{font:600 .82rem/1.2 'JetBrains Mono Variable',monospace;font-variant-numeric:tabular-nums}
  :focus-visible{outline:2px solid var(--sg);outline-offset:2px}
  @media(max-width:860px){.sb,.af,.ds{grid-template-columns:1fr}}
</style>"""
    return _make_row("v9_it2_10_st_gallen_kinetic_console", prompt, think, code)


def build_all_rows() -> list[dict[str, Any]]:
    return [
        # Group A — 5x Reactive Inline SVG Kinetic Instruments
        build_01_glashutte_chronometer(),
        build_02_kassel_filter_bank(),
        build_03_aberdeen_barograph(),
        build_04_uppsala_orrery(),
        build_05_stuttgart_vectorscope(),
        # Group B — 5x 2D Canvas Kinetic Hardware / Studio Interfaces
        build_06_nagano_tape_deck(),
        build_07_catania_seismograph(),
        build_08_narvik_sonar_array(),
        build_09_wetzlar_shutter_bench(),
        build_10_st_gallen_kinetic_console(),
    ]


def _audit_contract(row: dict[str, Any], svelte_code: str) -> list[str]:
    rid = str(row["id"])
    errs: list[str] = []
    user_prompt = str(row["messages"][1]["content"])

    if "Svelte 5.60 + Native Modern CSS" not in user_prompt:
        errs.append("prompt_missing_svelte560_css_phrase")
    bad_prompt = FORBIDDEN_PROMPT_WORDS_RE.findall(user_prompt)
    if bad_prompt:
        errs.append(f"prompt_contains_forbidden_words:{sorted(set(bad_prompt))}")

    if "{@attach " not in svelte_code:
        errs.append("missing_attach_directive")
    if "from 'svelte/attachments'" not in svelte_code:
        errs.append("missing_svelte_attachments_import")
    if "MediaQuery" not in svelte_code or "from 'svelte/reactivity'" not in svelte_code:
        errs.append("missing_MediaQuery_import")
    if "prefers-reduced-motion: reduce" not in svelte_code:
        errs.append("missing_reduced_motion_guard")
    if "{#snippet " not in svelte_code or "{@render " not in svelte_code:
        errs.append("missing_snippet_render")
    if "document.querySelector" in svelte_code:
        errs.append("forbidden_document_querySelector")
    if "bind:this" in svelte_code:
        errs.append("forbidden_bind_this")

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

    is_canvas = "<canvas" in svelte_code
    if is_canvas:
        if "Attachment<HTMLCanvasElement>" not in svelte_code:
            errs.append("canvas_missing_Attachment_HTMLCanvasElement")
        if "ResizeObserver" not in svelte_code:
            errs.append("canvas_missing_ResizeObserver")
        if "cancelAnimationFrame" not in svelte_code:
            errs.append("canvas_missing_cancelAnimationFrame")
    else:
        if "Attachment<SVGSVGElement>" not in svelte_code:
            errs.append("svg_missing_Attachment_SVGSVGElement")
        if "<svg" not in svelte_code:
            errs.append("svg_missing_svg_element")
        if "cancelAnimationFrame" not in svelte_code:
            errs.append("svg_missing_cancelAnimationFrame")

    return [f"{rid}:{e}" for e in errs]


def _check_svelte_compiler(rows: list[dict[str, Any]]) -> list[str]:
    payload = [
        {"id": r["id"], "code": extract_files_from_row(r)["src/App.svelte"]}
        for r in rows
    ]
    in_p = Path("/tmp/v9_pack_it2_compiler_in.json")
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

    res = verify_candidate(files, aesthetic_world=VERIFIER_WORLD, motion_tier="T2")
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
        "strobe_flicker_detected": bool(rt.get("strobe_flicker_detected", False)),
        "min_canvas_host_coverage": rt.get("min_canvas_host_coverage", 1.0),
        "min_canvas_non_blank": rt.get("min_canvas_non_blank", 1.0),
        "delta_time": float(rt.get("delta_time", 0.0)),
        "delta_pointer": float(rt.get("delta_pointer", 0.0)),
        "reduced_motion_delta": float(rt.get("reduced_motion_delta", 1.0)),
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
    print(f"[pack_implicit_t2_instruments] Built {len(rows)} implicit T2 Svelte 5.60 instrument apps", flush=True)

    # 1. Policy, forbidden-city, and strict prompt/code contract audit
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

    # 2. Real svelte@5.60.2 compiler check (0 errors, 0 warnings)
    comp_errs = _check_svelte_compiler(rows)
    print(
        f"[pack_implicit_t2_instruments] svelte/compiler (runes:true): "
        f"{len(rows) - len(comp_errs)}/{len(rows)} 0-warning clean",
        flush=True,
    )
    if comp_errs:
        for ce in comp_errs:
            print("  COMPILER WARN/ERR:", ce, flush=True)
        return 1

    # 3. LeakageFirewall check
    fw = LeakageFirewall(BENCHMARK_PATHS)
    leak_rep = fw.check_corpus(rows, check_intra_clones=True)
    print(
        f"[pack_implicit_t2_instruments] LeakageFirewall: passed={leak_rep['passed']} "
        f"leaks={len(leak_rep['leaks'])} entity_leaks={len(leak_rep['entity_leaks'])} "
        f"intra_clones={len(leak_rep['clones'])}",
        flush=True,
    )
    if not leak_rep["passed"]:
        print("LEAKAGE DETAIL:", json.dumps(leak_rep, indent=2), flush=True)
        return 1

    # 4. 5-shingle alpha-renamed Jaccard diversity (<0.45 pairwise AND vs existing packs)
    dedup, dstats = cluster_dedup_rows(rows, threshold=0.45, max_per_cluster=1)
    sigs = [(r["id"], row_code_signature(r)) for r in rows]
    max_pair = (0.0, "", "")
    for i in range(len(sigs)):
        for j in range(i + 1, len(sigs)):
            sim = shingle_jaccard(sigs[i][1], sigs[j][1])
            if sim > max_pair[0]:
                max_pair = (sim, sigs[i][0], sigs[j][0])
    print(
        f"[pack_implicit_t2_instruments] Standalone dedup (<0.45): {dstats} | "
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
        f"[pack_implicit_t2_instruments] Cross-pack Jaccard vs {len(existing_rows)} existing rows: "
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
    print(f"[pack_implicit_t2_instruments] Qwen3.8 supervised tokens: min={min_sup} max={max_sup}", flush=True)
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
    in_p = Path("/tmp/v9_pack_it2_af_in.json")
    out_p = Path("/tmp/v9_pack_it2_af_out.json")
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
        f"[pack_implicit_t2_instruments] @sveltejs/mcp svelte-autofixer: "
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
        kind = "canvas" if "<canvas" in files["src/App.svelte"] else "svg"
        jobs.append((r["id"], files, kind))
    print(
        f"[pack_implicit_t2_instruments] Running LIVE verify_candidate ({VERIFIER_WORLD}, T2) on {len(jobs)} apps...",
        flush=True,
    )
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
                f"rm={rec['reduced_motion_delta']:.4f} strobe={rec['strobe_flicker_detected']} "
                f"cov={rec['min_canvas_host_coverage']:.2f} nb={rec['min_canvas_non_blank']:.3f} "
                f"raf={rec['leaked_rafs']} {rec['failure_reasons']}",
                flush=True,
            )
            if not rec["passed"]:
                if rec["hygiene_violations"]:
                    print("    HYGIENE:", rec["hygiene_violations"], flush=True)
                if rec["static_errors"]:
                    print("    STATIC:", rec["static_errors"], flush=True)

    failed = [x for x in v_res if not x["passed"]]
    bad_static = [x for x in v_res if not (x["svelte_check_ok"] and x["oxlint_ok"] and x["vite_build_ok"])]
    bad_leak = [x for x in v_res if x["leaked_rafs"] != 0 or x["hygiene_violations"] or x["strobe_flicker_detected"]]
    bad_apca = [x for x in v_res if not isinstance(x["apca_body"], (int, float)) or float(x["apca_body"]) < 74.0]
    bad_motion = [
        x
        for x in v_res
        if max(float(x["delta_time"]), float(x["delta_pointer"])) < 0.020
        or float(x["reduced_motion_delta"]) != 0.0
    ]

    print(
        f"[pack_implicit_t2_instruments] Summary: pass={len(v_res) - len(failed)}/{len(v_res)} "
        f"| static_ok={len(v_res) - len(bad_static)}/{len(v_res)} "
        f"| apca>=74={len(v_res) - len(bad_apca)}/{len(v_res)} "
        f"| zero_leaks_strobe_hygiene={len(v_res) - len(bad_leak)}/{len(v_res)} "
        f"| motion>=0.020_rm==0={len(v_res) - len(bad_motion)}/{len(v_res)} "
        f"in {time.perf_counter() - t0:.1f}s",
        flush=True,
    )
    if failed or bad_static or bad_leak or bad_apca or bad_motion:
        if bad_apca:
            print("BAD APCA:", [(x["id"], x["apca_body"]) for x in bad_apca], flush=True)
        if bad_motion:
            print(
                "BAD MOTION/RM:",
                [(x["id"], x["delta_time"], x["delta_pointer"], x["reduced_motion_delta"]) for x in bad_motion],
                flush=True,
            )
        return 1

    write_jsonl(OUT_PATH, rows)
    print(f"[pack_implicit_t2_instruments] CERTIFIED & WROTE {len(rows)} rows -> {OUT_PATH}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
