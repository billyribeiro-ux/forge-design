#!/usr/bin/env python3
"""Author & 100% live-verify the Forge-Design-27B v9 RAF Instruments & T0/T1 Editorial TS7 Pack.

Outputs `/Users/billyribeiro/forge-design-27b/data/release_v9/staging/pack_raf_editorial_ts7.jsonl`
containing 9 genuinely distinct, hand-crafted, zero-clone Svelte 5.60 single-file `src/App.svelte` apps:
  - 5 pure `requestAnimationFrame` SVG / 2D Canvas interactive instruments (`motion_webgl`, T2)
  - 4 crisp T0 Enterprise & T1 Editorial Svelte 5.60 apps (`enterprise_editorial`, T0/T1)

Fail-closed verification on ALL 9/9 rows:
  1. `common.check_v9_policy` == [] + zero forbidden-city overlap
  2. 5-shingle alpha-renamed Jaccard dedup (`clone_ratio == 1.000x`, 9/9 unique clusters)
  3. Exact Qwen3.8 supervised token count (`<= 2,650`, hard gate `<= 2,750`)
  4. Strict benchmark leakage firewall (`0` entities, `0` 6-grams, `max_5gram < 0.20`)
  5. Real `@sveltejs/mcp` `svelte-autofixer` (9/9 zero-issue clean)
  6. 100% LIVE `visual_kinematics_verifier.verify_candidate(files, aesthetic_world=world, motion_tier=tier)`
     plus APCA body >= 68, h1_body_ratio >= 1.7 (T0) / >= 2.3 (T1/T2), delta_time >= 0.004 (#8).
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
OUT_DIR = REPO_ROOT / "data" / "release_v9" / "staging"
OUT_DIR.mkdir(parents=True, exist_ok=True)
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
    "geneva",
    "berlin",
)

_OMLX_SP = Path("/Applications/oMLX.app/Contents/Resources/Python/framework-mlx-base/lib/python3.11/site-packages")
for _p in (
    str(_OMLX_SP) if _OMLX_SP.is_dir() else "",
    str(REPO_ROOT / "pipeline" / "v9"),
    str(REPO_ROOT / "evals"),
    str(REPO_ROOT / "verifiers"),
    str(REPO_ROOT / "trainer"),
):
    if _p and _p not in sys.path:
        sys.path.insert(0, _p)

from common import check_v9_policy, cluster_dedup_rows, extract_files_from_row, write_jsonl  # noqa: E402
from leakage_firewall import LeakageFirewall, jaccard, word_ngrams  # noqa: E402
from run_promotion_suite import SYSTEM_PROMPT  # noqa: E402


def _make_row(
    rid: str,
    tier: str,
    eval_bucket: str,
    world: str,
    prompt: str,
    think: str,
    svelte_code: str,
) -> tuple[dict[str, Any], str]:
    row = {
        "id": rid,
        "source": "v9_compact_ts7_mastery",
        "eval_bucket": eval_bucket,
        "interaction_mode": "single_shot",
        "motion_tier": tier,
        "mode": "think",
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
    return row, world


# =============================================================================
# 1. Besancon Marine Regulator Pendulum Bench (T2, W07_atelier_linen_brass)
# =============================================================================
def build_01_besancon_regulator() -> tuple[dict[str, Any], str]:
    prompt = (
        "Build a Svelte 5.60 marine regulator pendulum bench for Atelier Doubs Horlogerie in Besançon "
        "(W07_atelier_linen_brass). Use warm linen & brushed-brass OKLCH tokens, Instrument Serif display, "
        "Rethink Sans Variable copy, and JetBrains Mono Variable specs. Add a beat-rate selector "
        "(18,000 / 21,600 / 28,800 vph), amplitude slider, and live SVG pendulum & escapement phase dial "
        "via requestAnimationFrame with clean $effect teardown and prefers-reduced-motion fallback."
    )
    think = (
        "T2 horology bench (W07_atelier_linen_brass): linen ground, charcoal ink, brass accent, 2px borders; "
        "Instrument Serif H1 + Rethink Sans Variable + JetBrains Mono Variable; RAF pendulum/phase dial with matchMedia reduced-motion fallback & unmount cancel."
    )
    code = r"""<script lang="ts">
  type Beat = 18000 | 21600 | 28800;
  const calibres = [
    { vph: 18000 as Beat, hz: 2.5, ms: 200, ref: 'Doubs 14-M' },
    { vph: 21600 as Beat, hz: 3.0, ms: 166.7, ref: 'Doubs 19-R' },
    { vph: 28800 as Beat, hz: 4.0, ms: 125, ref: 'Doubs 24-C' }
  ] as const;

  let vph = $state<Beat>(21600);
  let amp = $state(278);
  let phase = $state(0.6);

  const cal = $derived(calibres.find((c) => c.vph === vph) ?? calibres[1]);
  const swing = $derived(Math.sin(phase) * (((amp - 190) / 130) * 0.46 + 0.24));
  const bobX = $derived(240 + Math.sin(swing) * 182);
  const bobY = $derived(88 + Math.cos(swing) * 182);
  const sweep = $derived.by(() => {
    const s = ((phase % 6.283) + 6.283) % 6.283;
    const a = -1.571 + Math.max(0.35, s);
    return `M240 206V60A146 146 0 ${s > 3.141 ? 1 : 0} 1 ${(240 + Math.cos(a) * 146).toFixed(0)} ${(206 + Math.sin(a) * 146).toFixed(0)}Z`;
  });

  $effect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { phase = 0.92; return; }
    let alive = true;
    let rafId = 0;
    let prev = performance.now();
    const tick = (now: number): void => {
      if (!alive) return;
      phase += Math.min(0.05, (now - prev) / 1000) * (vph === 18000 ? 3.6 : vph === 21600 ? 4.5 : 5.8);
      prev = now;
      rafId = requestAnimationFrame(tick);
    };
    rafId = requestAnimationFrame(tick);
    return () => { alive = false; cancelAnimationFrame(rafId); };
  });
</script>

<main class="atelier">
  <section class="box" aria-label="Marine regulator dial">
    <div class="row"><span class="mut">BESANÇON OBSERVATORY · {cal.ref}</span><span class="mut">{cal.hz.toFixed(1)} Hz</span></div>
    <svg class="dial" viewBox="0 0 480 404" role="img" aria-label="Marine regulator pendulum dial">
      <rect x="8" y="8" width="464" height="388" fill="var(--sf)" stroke="var(--ln)" />
      <path d={sweep} fill="var(--acc-s)" />
      <circle cx="240" cy="206" r="172" fill="none" stroke="var(--ln)" />
      <circle cx="240" cy="206" r="146" fill="none" stroke="var(--acc)" stroke-dasharray="4 4" />
      <g transform={`rotate(${((phase * 180) / Math.PI).toFixed(1)} 240 206)`}>
        <circle cx="240" cy="206" r="50" fill="none" stroke="var(--acc)" stroke-width="3" />
        <line x1="190" y1="206" x2="290" y2="206" stroke="var(--acc)" stroke-width="2" />
        <circle cx="290" cy="206" r="5" fill="var(--ink)" />
      </g>
      <line x1="240" y1="88" x2={bobX} y2={bobY} stroke="var(--ink)" stroke-width="3" />
      <circle cx="240" cy="88" r="7" fill="var(--acc)" stroke="var(--ink)" />
      <circle cx={bobX} cy={bobY} r="28" fill="var(--acc)" stroke="var(--ink)" stroke-width="2" />
      <rect x={bobX - 4} y="348" width="8" height="16" fill="var(--ink)" />
    </svg>
  </section>

  <aside class="rail">
    <span class="mut">ATELIER DOUBS HORLOGERIE · BENCH 04</span>
    <h1>Besançon Marine Regulator</h1>
    <p class="lead">Isochronal escapement timing bench for coastal trials. Switch beat rates and balance amplitude to inspect arc phase.</p>
    <div class="rates" role="tablist" aria-label="Beat rate">
      {#each calibres as c (c.vph)}<button type="button" role="tab" aria-selected={vph === c.vph} class={['btn', vph === c.vph && 'on']} onclick={() => (vph = c.vph)}>{c.vph.toLocaleString()} vph</button>{/each}
    </div>
    <label class="box"><span class="row"><span>Amplitude</span><strong>{amp}°</strong></span><input type="range" min="240" max="310" step="2" bind:value={amp} /></label>
    <dl class="specs">
      <div class="box"><dt>Half-Period</dt><dd>{cal.ms} ms</dd></div>
      <div class="box"><dt>Deflection</dt><dd>{((swing * 180) / Math.PI).toFixed(1)}°</dd></div>
      <div class="box"><dt>Rate Drift</dt><dd>{((amp - 275) * 0.045).toFixed(2)} s/d</dd></div>
    </dl>
  </aside>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) { --bg: oklch(0.955 0.014 86); --sf: oklch(0.986 0.008 86); --ink: oklch(0.175 0.016 64); --mut: oklch(0.38 0.018 66); --acc: oklch(0.54 0.115 72); --acc-s: oklch(0.76 0.085 74 / 0.34); --ln: oklch(0.76 0.02 78); --font-display: 'Instrument Serif', Georgia, serif; --font-body: 'Rethink Sans Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  }
  @layer layout {
    .atelier { max-width: 76rem; margin: 0 auto; min-height: 100svh; padding: clamp(1.2rem, 3vw, 2.2rem); box-sizing: border-box; display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr); gap: 1.8rem; align-items: center; }
    .box, .btn { background: var(--sf); border: 1px solid var(--ln); border-radius: 2px; }
    .box { padding: 0.75rem; display: grid; gap: 0.45rem; }
    .row { display: flex; justify-content: space-between; font: 600 0.76rem/1.2 var(--font-mono); }
    .mut, dt { font: 600 0.72rem/1.2 var(--font-mono); letter-spacing: 0.09em; text-transform: uppercase; color: var(--mut); }
    .dial { width: 100%; height: auto; display: block; }
    .rail { display: grid; gap: 0.85rem; min-width: 0; }
    h1 { margin: 0; font: 400 clamp(2.6rem, 4.3vw, 3.6rem)/0.98 var(--font-display); }
    .lead { margin: 0; font-size: 1rem; line-height: 1.58; }
    .rates { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.4rem; }
    .btn { padding: 0.54rem 0.4rem; color: var(--ink); font: 600 0.76rem/1 var(--font-mono); cursor: pointer; }
    .btn.on { background: var(--ink); color: var(--sf); border-color: var(--ink); }
    .btn:focus-visible, input:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
    input[type='range'] { width: 100%; accent-color: var(--acc); }
    .specs { margin: 0; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.4rem; }
    dd { margin: 0; font: 700 1rem/1 var(--font-mono); font-variant-numeric: tabular-nums; }
    @media (max-width: 860px) { .atelier, .rates, .specs { grid-template-columns: 1fr; } }
    @media (prefers-reduced-motion: reduce) { * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; } }
  }
</style>"""
    return _make_row("v9_raf_01_besancon_marine_regulator", "T2", "motion_webgl", "W07_atelier_linen_brass", prompt, think, code)


# =============================================================================
# 2. Eindhoven Analog Modular Patchbay & SVG Oscilloscope (T2, W16_carbon_acid_telemetry)
# =============================================================================
def build_02_eindhoven_patchbay() -> tuple[dict[str, Any], str]:
    prompt = (
        "Create a dark modular audio patchbay & live SVG oscilloscope in Svelte 5.60 for Philipslaan Klanklaboratorium "
        "in Eindhoven (W16_carbon_acid_telemetry). Use Syne Variable display, Space Grotesk Variable copy, and "
        "JetBrains Mono Variable readouts. Add frequency, wavefold, and detune sliders, patch routing toggles, and "
        "a live SVG waveform driven by requestAnimationFrame with clean $effect teardown and reduced-motion fallback."
    )
    think = (
        "T2 modular rack in W16_carbon_acid_telemetry: carbon chassis, chalk ink (APCA > 92), acid-lime traces, 2px borders. "
        "Syne Variable H1 (>= 2.4x body) + Space Grotesk Variable copy + JetBrains Mono Variable readouts. "
        "Animate dual wavefolded SVG traces via RAF in $effect with matchMedia reduced-motion fallback and clean RAF cancel."
    )
    code = r"""<script lang="ts">
  const patches = [
    { id: 'sub', name: 'Sub-Fold', f: 2.2, fold: 2.4, det: 14 },
    { id: 'west', name: 'West-Coast', f: 3.6, fold: 4.1, det: 28 },
    { id: 'ring', name: 'Ring-FM', f: 4.8, fold: 3.2, det: 46 }
  ] as const;

  let active = $state('west');
  let freq = $state(3.6);
  let fold = $state(4.1);
  let detune = $state(28);
  let subMod = $state(true);
  let phase = $state(0.6);

  const scope = $derived.by(() => {
    let p1 = '';
    let p2 = '';
    let area = 'M 0 160';
    for (let i = 0; i <= 96; i++) {
      const u = i / 96;
      const x = (u * 900).toFixed(1);
      const a = Math.sin(u * 6.283 * freq + phase);
      const b = Math.sin(u * 6.283 * (freq * (1 + detune / 220)) - phase * 0.72);
      const s1 = Math.sin((a + (subMod ? 0.38 * b : 0)) * fold) * 112;
      const s2 = Math.sin((a * 0.8 + b * 0.45) * fold * 0.8) * 74;
      const c = i === 0 ? 'M' : 'L';
      p1 += `${c} ${x} ${(160 - s1).toFixed(1)} `;
      p2 += `${c} ${x} ${(160 - s2).toFixed(1)} `;
      area += ` L ${x} ${(160 - s1).toFixed(1)}`;
    }
    return { p1, p2, area: `${area} L 900 160 Z` };
  });

  $effect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { phase = 0.85; return; }
    let alive = true;
    let rafId = 0;
    let prev = performance.now();
    const loop = (now: number): void => {
      if (!alive) return;
      phase += Math.min(0.05, (now - prev) / 1000) * 2.35;
      prev = now;
      rafId = requestAnimationFrame(loop);
    };
    rafId = requestAnimationFrame(loop);
    return () => { alive = false; cancelAnimationFrame(rafId); };
  });
</script>

<main class="rack">
  <header class="head">
    <div class="copy">
      <span class="kicker">PHILIPSLAAN KLANKLABORATORIUM · EINDHOVEN</span>
      <h1>Modular Wavefolder Scope</h1>
      <p class="intro">Dual-oscillator analog wavefolder patchbay. Shape frequency, fold drive, and detune while inspecting live oscilloscope traces.</p>
    </div>
    <div class="row" role="group" aria-label="Patch presets">
      {#each patches as p (p.id)}<button type="button" class={['btn', active === p.id && 'on']} onclick={() => { active = p.id; freq = p.f; fold = p.fold; detune = p.det; }}>{p.name}</button>{/each}
    </div>
  </header>

  <section class="box" aria-label="Live SVG oscilloscope">
    <div class="meta"><span>{Math.round(freq * 110)} Hz</span><span>FOLD {fold.toFixed(1)}×</span><span>DETUNE +{detune}¢</span><span>THD {(fold * 11.4).toFixed(1)}%</span></div>
    <svg class="crt" viewBox="0 0 900 320" role="img" aria-label="Wavefolded oscilloscope waveform">
      <rect width="900" height="320" fill="var(--crt)" />
      <line x1="0" y1="160" x2="900" y2="160" stroke="var(--ln)" />
      <line x1="450" y1="0" x2="450" y2="320" stroke="var(--ln)" />
      <path d={scope.area} fill="var(--acc-f)" />
      <path d={scope.p2} fill="none" stroke="var(--ghost)" stroke-width="1.6" />
      <path d={scope.p1} fill="none" stroke="var(--acc)" stroke-width="2.8" />
    </svg>
  </section>

  <section class="deck">
    <label class="box mod"><span class="mt"><span>Frequency</span><strong>{freq.toFixed(1)}×</strong></span><input type="range" min="1.2" max="6" step="0.1" bind:value={freq} /></label>
    <label class="box mod"><span class="mt"><span>Wavefold</span><strong>{fold.toFixed(1)}×</strong></span><input type="range" min="1" max="5.6" step="0.1" bind:value={fold} /></label>
    <label class="box mod"><span class="mt"><span>Detune</span><strong>{detune} ¢</strong></span><input type="range" min="0" max="60" step="1" bind:value={detune} /></label>
    <div class="box mod"><span class="mt"><span>Sub-Mod Patch</span></span><button type="button" class={['btn', subMod && 'on']} aria-pressed={subMod} onclick={() => (subMod = !subMod)}>{subMod ? 'SUB→FOLD ON' : 'SUB→FOLD OFF'}</button></div>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) { --bg: oklch(0.13 0.008 112); --sf: oklch(0.175 0.01 112); --crt: oklch(0.105 0.009 115); --ink: oklch(0.955 0.006 105); --mut: oklch(0.77 0.012 108); --acc: oklch(0.88 0.23 126); --acc-f: oklch(0.82 0.21 126 / 0.16); --ghost: oklch(0.68 0.12 142 / 0.72); --ln: oklch(0.28 0.014 112); --font-display: 'Syne Variable', sans-serif; --font-body: 'Space Grotesk Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  }
  @layer layout {
    .rack { max-width: 76rem; margin: 0 auto; padding: clamp(1.2rem, 3vw, 2.2rem); box-sizing: border-box; display: grid; gap: 1.1rem; }
    .head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 1rem; }
    .copy { max-width: 44rem; display: grid; gap: 0.35rem; }
    .kicker { font: 600 0.74rem/1.2 var(--font-mono); letter-spacing: 0.12em; color: var(--acc); }
    h1 { margin: 0; font: 700 clamp(2.4rem, 4vw, 3.3rem)/1.02 var(--font-display); }
    .intro { margin: 0; font-size: 1rem; line-height: 1.55; }
    .row { display: flex; flex-wrap: wrap; gap: 0.4rem; }
    .box, .btn { border: 1px solid var(--ln); border-radius: 2px; background: var(--sf); }
    .btn { padding: 0.48rem 0.76rem; color: var(--ink); font: 600 0.76rem/1 var(--font-mono); text-transform: uppercase; cursor: pointer; }
    .btn.on { background: var(--acc); color: var(--bg); border-color: var(--acc); }
    .btn:focus-visible, input:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
    .meta { display: flex; flex-wrap: wrap; gap: 1rem; padding: 0.55rem 0.85rem; border-bottom: 1px solid var(--ln); font: 600 0.78rem/1 var(--font-mono); font-variant-numeric: tabular-nums; color: var(--mut); }
    .crt { width: 100%; height: auto; display: block; }
    .deck { display: grid; grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr)); gap: 0.8rem; }
    .mod { padding: 0.8rem 0.9rem; display: grid; gap: 0.48rem; }
    .mt { display: flex; justify-content: space-between; font: 600 0.78rem/1 var(--font-mono); font-variant-numeric: tabular-nums; color: var(--mut); }
    .mt strong { color: var(--ink); }
    input[type='range'] { width: 100%; accent-color: var(--acc); }
    @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; } }
  }
</style>"""
    return _make_row("v9_raf_02_eindhoven_modular_patchbay", "T2", "motion_webgl", "W16_carbon_acid_telemetry", prompt, think, code)


# =============================================================================
# 3. Brest Tide-Prediction Harmonic Analyzer (T2, W26_midnight_cobalt_blueprint)
# =============================================================================
def build_03_brest_tidal_harmonics() -> tuple[dict[str, Any], str]:
    prompt = (
        "Design a Svelte 5.60 tide-prediction harmonic analyzer for Service Marégraphique de Brest in "
        "W26_midnight_cobalt_blueprint. Use Space Grotesk Variable display headings, Rethink Sans Variable body text, "
        "and JetBrains Mono Variable coordinates. Render a live 2D Canvas tidal harmonic phase synthesizer with station "
        "presets, constituent toggles (M2/S2/K1), ResizeObserver sizing, clean requestAnimationFrame teardown in "
        "$effect, and prefers-reduced-motion support."
    )
    think = (
        "T2 CAD blueprint tidal analyzer (W26_midnight_cobalt_blueprint): cobalt board, white ink, gold accent, 2px borders; "
        "Space Grotesk Variable H1 + Rethink Sans Variable + JetBrains Mono Variable; ResizeObserver 2D Canvas RAF harmonics with reduced-motion fallback."
    )
    code = r"""<script lang="ts">
  const stations = [
    { id: 'penfeld', name: 'Penfeld Pier', m2: 2.04, s2: 0.72, k1: 0.34, datum: 4.45, c: 92 },
    { id: 'mathieu', name: 'St-Mathieu', m2: 1.88, s2: 0.65, k1: 0.28, datum: 4.18, c: 86 },
    { id: 'ouessant', name: 'Ouessant', m2: 2.16, s2: 0.79, k1: 0.39, datum: 4.62, c: 98 }
  ] as const;

  let stId = $state('penfeld');
  let m2On = $state(true);
  let s2On = $state(true);
  let k1On = $state(true);
  let hostEl = $state<HTMLDivElement | null>(null);
  let canvasEl = $state<HTMLCanvasElement | null>(null);
  const st = $derived(stations.find((s) => s.id === stId) ?? stations[0]);

  $effect(() => {
    const host = hostEl, canvas = canvasEl, ctx = canvas?.getContext('2d');
    if (!host || !canvas || !ctx) return;
    const fM2 = m2On ? st.m2 : 0, fS2 = s2On ? st.s2 : 0, fK1 = k1On ? st.k1 : 0;
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)');
    let w = 320, h = 300, dpr = 1;

    const sync = (): void => {
      w = Math.max(320, host.clientWidth); h = Math.max(300, host.clientHeight);
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.floor(w * dpr); canvas.height = Math.floor(h * dpr);
    };

    const draw = (ph: number): void => {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.fillStyle = '#0d1b36'; ctx.fillRect(0, 0, w, h);
      ctx.strokeStyle = 'rgba(130,174,240,0.22)';
      for (let i = 1; i < 5; i++) {
        ctx.beginPath(); ctx.moveTo((w / 5) * i, 0); ctx.lineTo((w / 5) * i, h);
        ctx.moveTo(0, (h / 5) * i); ctx.lineTo(w, (h / 5) * i); ctx.stroke();
      }
      ctx.beginPath();
      for (let i = 0; i <= 60; i++) {
        const u = i / 60;
        const y = h * 0.54 - (Math.sin(u * 12.56 + ph) * fM2 + Math.sin(u * 13.7 + ph * 1.1 + 0.8) * fS2 + Math.sin(u * 6.28 + ph * 0.5 + 1.4) * fK1) * h * 0.09;
        if (i === 0) ctx.moveTo(0, y); else ctx.lineTo(u * w, y);
      }
      ctx.strokeStyle = '#f2cc68'; ctx.lineWidth = 2.6; ctx.stroke();
      ctx.lineTo(w, h); ctx.lineTo(0, h); ctx.closePath();
      ctx.fillStyle = 'rgba(242,204,104,0.18)'; ctx.fill();
      const cx = (((ph * 0.12) % 0.84) + 0.08) * w;
      ctx.beginPath(); ctx.moveTo(cx, 0); ctx.lineTo(cx, h); ctx.stroke();
    };

    sync();
    const ro = new ResizeObserver(() => { sync(); if (mq.matches) draw(1.4); });
    ro.observe(host);
    if (mq.matches) { draw(1.4); return () => ro.disconnect(); }

    let alive = true, rafId = 0, ph = 0.4, prev = performance.now();
    const tick = (now: number): void => {
      if (!alive) return;
      ph += Math.min(0.05, (now - prev) / 1000) * 1.25;
      prev = now; draw(ph); rafId = requestAnimationFrame(tick);
    };
    rafId = requestAnimationFrame(tick);
    return () => { alive = false; cancelAnimationFrame(rafId); ro.disconnect(); };
  });
</script>

<main class="bp">
  <aside class="rail">
    <span class="k">SERVICE MARÉGRAPHIQUE · BREST</span>
    <h1>Tidal Harmonic Synthesizer</h1>
    <p class="lead">Atlantic harmonic tide synthesis across Finistère gauges.</p>
    <div class="list" role="tablist" aria-label="Stations">
      {#each stations as s (s.id)}<button type="button" role="tab" aria-selected={stId === s.id} class={['box stbtn', stId === s.id && 'on']} onclick={() => (stId = s.id)}><span>{s.name}</span><span>C{s.c}</span></button>{/each}
    </div>
    <div class="chips">
      <button type="button" class={['box chip', m2On && 'on']} aria-pressed={m2On} onclick={() => (m2On = !m2On)}>M2</button>
      <button type="button" class={['box chip', s2On && 'on']} aria-pressed={s2On} onclick={() => (s2On = !s2On)}>S2</button>
      <button type="button" class={['box chip', k1On && 'on']} aria-pressed={k1On} onclick={() => (k1On = !k1On)}>K1</button>
    </div>
    <dl class="readouts">
      <div class="box"><dt>Spring</dt><dd>{((st.m2 + st.s2) * 2).toFixed(2)} m</dd></div>
      <div class="box"><dt>Peak</dt><dd>{(st.datum + st.m2 + st.s2 + st.k1).toFixed(2)} m</dd></div>
    </dl>
  </aside>
  <section class="box bay"><div class="host" bind:this={hostEl}><canvas bind:this={canvasEl}></canvas></div></section>
</main>

<style>
  :global(:root) { --bg: oklch(0.155 0.045 256); --sf: oklch(0.205 0.05 256); --ink: oklch(0.96 0.01 240); --mut: oklch(0.8 0.025 245); --acc: oklch(0.84 0.14 88); --ln: oklch(0.34 0.055 256); --font-display: 'Space Grotesk Variable', sans-serif; --font-body: 'Rethink Sans Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  .bp { max-width: 80rem; margin: 0 auto; min-height: 100svh; padding: clamp(1.2rem, 3vw, 2.2rem); box-sizing: border-box; display: grid; grid-template-columns: minmax(17rem, 21rem) minmax(0, 1fr); gap: 1.25rem; }
  .rail, .list { display: grid; align-content: start; gap: 0.72rem; min-width: 0; }
  .list { gap: 0.35rem; }
  .k, dt { font: 600 0.72rem/1.2 var(--font-mono); letter-spacing: 0.1em; text-transform: uppercase; color: var(--mut); }
  .k { color: var(--acc); }
  h1 { margin: 0; font: 700 clamp(2.4rem, 3.6vw, 3.1rem)/1.02 var(--font-display); }
  .lead { margin: 0; font-size: 1rem; line-height: 1.55; }
  .box { border: 1px solid var(--ln); border-radius: 2px; background: var(--sf); color: var(--ink); }
  .stbtn { display: flex; justify-content: space-between; padding: 0.54rem 0.7rem; font: 600 0.85rem/1.2 var(--font-body); cursor: pointer; }
  .stbtn.on { background: var(--acc); color: var(--bg); border-color: var(--acc); }
  .chips { display: flex; gap: 0.4rem; }
  .chip { padding: 0.44rem 0.7rem; font: 600 0.76rem/1 var(--font-mono); cursor: pointer; }
  .chip.on { border-color: var(--acc); color: var(--acc); }
  button:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .readouts { margin: 0; display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.45rem; }
  .readouts div { padding: 0.56rem 0.66rem; }
  dd { margin: 0.24rem 0 0; font: 700 1rem/1 var(--font-mono); font-variant-numeric: tabular-nums; }
  .bay { display: flex; min-height: 26rem; min-width: 0; }
  .host { position: relative; width: 100%; height: 100%; min-height: 26rem; overflow: hidden; }
  canvas { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
  @media (max-width: 900px) { .bp { grid-template-columns: 1fr; } .bay, .host { min-height: 20rem; } }
  @media (prefers-reduced-motion: reduce) { * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; } }
</style>"""
    return _make_row("v9_raf_03_brest_tidal_harmonics", "T2", "motion_webgl", "W26_midnight_cobalt_blueprint", prompt, think, code)


# =============================================================================
# 4. Turin Seismograph Dual-Axis Lissajous Scope (T2, W05_swiss_plakat_vermilion)
# =============================================================================
def build_04_turin_lissajous_scope() -> tuple[dict[str, Any], str]:
    prompt = (
        "Build a Svelte 5.60 dual-axis seismograph Lissajous scope for Osservatorio Sismico Subalpino in Turin using "
        "W05_swiss_plakat_vermilion styling: crisp off-white paper, carbon ink, signal vermilion trace, 0px hairline "
        "grid, Archivo Variable display, Newsreader Variable body, and JetBrains Mono Variable readouts. Include X/Y "
        "frequency ratio controls and a live SVG Lissajous trace via requestAnimationFrame with clean $effect teardown "
        "and prefers-reduced-motion fallback."
    )
    think = (
        "T2 Swiss Plakat seismic scope in W05_swiss_plakat_vermilion: off-white paper, carbon ink (APCA > 95), vermilion trace, 0px hairlines. "
        "Archivo Variable H1 (>= 2.5x body) + Newsreader Variable copy + JetBrains Mono Variable ratios. "
        "Animate SVG Lissajous trace and projection crosshairs via RAF in $effect, settling at π/4 under reduced motion with clean teardown."
    )
    code = r"""<script lang="ts">
  const presets = [{ l: '3:2', x: 3, y: 2 }, { l: '4:3', x: 4, y: 3 }, { l: '5:4', x: 5, y: 4 }, { l: '5:2', x: 5, y: 2 }] as const;

  let nx = $state(3);
  let ny = $state(2);
  let speed = $state(0.95);
  let delta = $state(0.78);

  const trace = $derived.by(() => {
    let main = '';
    let echo = '';
    for (let i = 0; i <= 108; i++) {
      const t = (i / 108) * 6.283;
      const c = i === 0 ? 'M' : 'L';
      main += `${c}${(270 + Math.sin(nx * t + delta) * 202).toFixed(0)} ${(215 + Math.sin(ny * t) * 164).toFixed(0)}`;
      echo += `${c}${(270 + Math.sin(nx * t + delta - 0.35) * 170).toFixed(0)} ${(215 + Math.sin(ny * t - 0.15) * 138).toFixed(0)}`;
    }
    return { main: `${main}Z`, echo: `${echo}Z`, hx: 270 + Math.sin(delta * 1.4) * 202, hy: 215 + Math.sin((delta * 1.4 * ny) / nx) * 164 };
  });

  $effect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { delta = 0.785; return; }
    let alive = true;
    let rafId = 0;
    let prev = performance.now();
    const step = (now: number): void => {
      if (!alive) return;
      delta += Math.min(0.05, (now - prev) / 1000) * speed;
      prev = now;
      rafId = requestAnimationFrame(step);
    };
    rafId = requestAnimationFrame(step);
    return () => { alive = false; cancelAnimationFrame(rafId); };
  });
</script>

<main class="plakat">
  <header class="mast">
    <div class="mleft">
      <span class="kicker">OSSERVATORIO SISMICO SUBALPINO · TORINO</span>
      <h1>Dual-Axis Lissajous Scope</h1>
      <p class="lead">Orthogonal N-S and E-W bedrock velocity phase monitor tracking coupled harmonic ratios.</p>
    </div>
    <div class="mright">
      <div class="cell"><span>Ratio</span><strong>{nx}:{ny}</strong></div>
      <div class="cell"><span>Phase</span><strong>{Math.round((((delta * 180) / Math.PI) % 360 + 360) % 360)}°</strong></div>
    </div>
  </header>

  <section class="bgrid">
    <div class="sbox" aria-label="Dual-axis Lissajous SVG trace">
      <svg class="liss" viewBox="0 0 540 430" role="img" aria-label="Animated seismic Lissajous trace">
        <rect width="540" height="430" fill="var(--sf)" />
        <line x1="270" y1="16" x2="270" y2="414" stroke="var(--grid)" />
        <line x1="20" y1="215" x2="520" y2="215" stroke="var(--grid)" />
        <path d={trace.echo} fill="var(--acc-s)" stroke="var(--mut)" />
        <path d={trace.main} fill="none" stroke="var(--acc)" stroke-width="2.8" />
        <circle cx={trace.hx} cy={trace.hy} r="7" fill="var(--ink)" />
      </svg>
    </div>

    <aside class="ctrls">
      <span class="kicker">HARMONIC RATIOS</span>
      <div class="pgrid" role="group" aria-label="Harmonic ratios">
        {#each presets as p (p.l)}<button type="button" class={['rbtn', nx === p.x && ny === p.y && 'on']} onclick={() => { nx = p.x; ny = p.y; }}>{p.l}</button>{/each}
      </div>
      <label class="sl"><span class="st"><span>X-Axis</span><strong>{nx}</strong></span><input type="range" min="1" max="6" step="1" bind:value={nx} /></label>
      <label class="sl"><span class="st"><span>Y-Axis</span><strong>{ny}</strong></span><input type="range" min="1" max="6" step="1" bind:value={ny} /></label>
      <label class="sl"><span class="st"><span>Rate</span><strong>{speed.toFixed(2)} rad/s</strong></span><input type="range" min="0.3" max="2.2" step="0.05" bind:value={speed} /></label>
    </aside>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) { --bg: oklch(0.98 0.004 92); --sf: oklch(0.952 0.006 92); --ink: oklch(0.14 0.006 20); --mut: oklch(0.36 0.01 20); --acc: oklch(0.55 0.22 27); --acc-s: oklch(0.58 0.21 27 / 0.14); --grid: oklch(0.75 0.008 90); --ln: oklch(0.18 0.006 20); --font-display: 'Archivo Variable', sans-serif; --font-body: 'Newsreader Variable', Georgia, serif; --font-mono: 'JetBrains Mono Variable', monospace; }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  }
  @layer layout {
    .plakat { max-width: 76rem; margin: 0 auto; padding: clamp(1rem, 3vw, 2.2rem); box-sizing: border-box; }
    .mast, .bgrid { display: grid; border: 1px solid var(--ln); }
    .mast { grid-template-columns: minmax(0, 1.4fr) minmax(0, 0.6fr); }
    .bgrid { grid-template-columns: minmax(0, 1.2fr) minmax(0, 0.8fr); border-top: 0; }
    .mleft, .sbox { border-right: 1px solid var(--ln); padding: 1rem 1.15rem; }
    .mleft { display: grid; gap: 0.4rem; }
    .kicker { font: 600 0.72rem/1.2 var(--font-mono); letter-spacing: 0.1em; color: var(--acc); }
    h1 { margin: 0; font: 700 clamp(2.45rem, 4vw, 3.35rem)/0.98 var(--font-display); }
    .lead { margin: 0; font-size: 1rem; line-height: 1.55; }
    .mright { display: grid; grid-template-rows: repeat(2, 1fr); }
    .cell { padding: 0.65rem 0.9rem; border-bottom: 1px solid var(--ln); display: flex; justify-content: space-between; align-items: center; font: 600 0.85rem/1 var(--font-mono); font-variant-numeric: tabular-nums; }
    .cell:last-child { border-bottom: 0; }
    .cell span { font-size: 0.72rem; text-transform: uppercase; color: var(--mut); }
    .sbox { background: var(--sf); display: flex; align-items: center; }
    .liss { width: 100%; height: auto; display: block; }
    .ctrls { padding: 1.05rem; display: grid; align-content: start; gap: 0.78rem; }
    .pgrid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.4rem; }
    .rbtn { padding: 0.56rem 0.4rem; border: 1px solid var(--ln); border-radius: 0px; background: var(--bg); color: var(--ink); font: 700 0.85rem/1 var(--font-mono); cursor: pointer; }
    .rbtn.on { background: var(--acc); color: var(--bg); border-color: var(--acc); }
    .rbtn:focus-visible, input:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
    .sl { display: grid; gap: 0.25rem; }
    .st { display: flex; justify-content: space-between; font: 600 0.78rem/1 var(--font-mono); font-variant-numeric: tabular-nums; }
    input[type='range'] { width: 100%; accent-color: var(--acc); }
    @media (max-width: 860px) { .mast, .bgrid { grid-template-columns: 1fr; } .mleft, .sbox { border-right: 0; border-bottom: 1px solid var(--ln); } }
    @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; } }
  }
</style>"""
    return _make_row("v9_raf_04_turin_seismograph_lissajous", "T2", "motion_webgl", "W05_swiss_plakat_vermilion", prompt, think, code)


# =============================================================================
# 5. Delft Optical Interferometer Fringe Bench (T2, W16_carbon_acid_telemetry)
# =============================================================================
def build_05_delft_interferometer() -> tuple[dict[str, Any], str]:
    prompt = (
        "Build a Svelte 5.60 optical interferometer fringe bench for Delft Precisie Optica Laboratorium using "
        "W16_carbon_acid_telemetry dark styling, Unbounded Variable display, Plus Jakarta Sans Variable copy, and "
        "JetBrains Mono Variable readouts. Render a live 2D Canvas interference fringe field and intensity trace driven "
        "by requestAnimationFrame with wavelength & mirror-tilt sliders, ResizeObserver sizing, clean $effect teardown, "
        "and prefers-reduced-motion parity."
    )
    think = (
        "T2 optical interferometer (W16_carbon_acid_telemetry): dark carbon bench, chalk ink, acid-lime accent, 2px borders; "
        "Unbounded Variable H1 + Plus Jakarta Sans Variable + JetBrains Mono Variable; ResizeObserver 2D Canvas RAF fringes & reduced-motion fallback."
    )
    code = r"""<script lang="ts">
  const lasers = [{ name: 'Ar 488', nm: 488 }, { name: 'Nd 532', nm: 532 }, { name: 'Na 589', nm: 589 }, { name: 'HeNe 633', nm: 633 }] as const;
  let wavelength = $state(532);
  let tilt = $state(2.4);
  let hostEl = $state<HTMLDivElement | null>(null);
  let canvasEl = $state<HTMLCanvasElement | null>(null);

  $effect(() => {
    const host = hostEl, canvas = canvasEl, ctx = canvas?.getContext('2d');
    if (!host || !canvas || !ctx) return;
    const nm = wavelength, tl = tilt;
    const [r, g, b] = nm < 505 ? [92, 224, 246] : nm < 560 ? [168, 246, 94] : nm < 605 ? [248, 208, 86] : [252, 118, 92];
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)');
    let w = 320, h = 280, dpr = 1;

    const sync = (): void => {
      w = Math.max(320, host.clientWidth); h = Math.max(280, host.clientHeight);
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.floor(w * dpr); canvas.height = Math.floor(h * dpr);
    };

    const paint = (ph: number): void => {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.fillStyle = '#0c0f0c'; ctx.fillRect(0, 0, w, h);
      const sx = Math.floor(w * 0.56), mr = Math.min(sx * 0.44, h * 0.44), ks = (540 / nm) * (1 + tl * 0.22);

      ctx.save();
      ctx.beginPath(); ctx.arc(sx * 0.5, h * 0.5, mr, 0, 6.283); ctx.clip();
      for (let i = 28; i >= 1; i--) {
        const u = i / 28;
        ctx.fillStyle = `rgba(${r},${g},${b},${(0.08 + 0.44 * (1 + 0.92 * Math.cos(u * u * 16.5 * ks - ph))).toFixed(2)})`;
        ctx.beginPath(); ctx.arc(sx * 0.5 + Math.sin(ph * 0.4) * tl * 1.4, h * 0.5, u * mr, 0, 6.283); ctx.fill();
      }
      ctx.restore();

      const x0 = sx + 16, pw = Math.max(80, w - x0 - 16);
      ctx.beginPath();
      for (let i = 0; i <= 60; i++) {
        const u = i / 60, d = (u - 0.5) * 2;
        const y = h - 28 - 0.5 * (1 + 0.92 * Math.cos(d * d * 16.5 * ks - ph)) * (h - 70);
        if (i === 0) ctx.moveTo(x0, y); else ctx.lineTo(x0 + u * pw, y);
      }
      ctx.strokeStyle = `rgb(${r},${g},${b})`; ctx.lineWidth = 2.4; ctx.stroke();
      ctx.lineTo(x0 + pw, h - 28); ctx.lineTo(x0, h - 28); ctx.closePath();
      ctx.fillStyle = `rgba(${r},${g},${b},0.16)`; ctx.fill();
    };

    sync();
    const ro = new ResizeObserver(() => { sync(); if (mq.matches) paint(0.75); });
    ro.observe(host);
    if (mq.matches) { paint(0.75); return () => ro.disconnect(); }

    let alive = true, rafId = 0, ph = 0.2, prev = performance.now();
    const step = (now: number): void => {
      if (!alive) return;
      ph += Math.min(0.05, (now - prev) / 1000) * 1.9;
      prev = now; paint(ph); rafId = requestAnimationFrame(step);
    };
    rafId = requestAnimationFrame(step);
    return () => { alive = false; cancelAnimationFrame(rafId); ro.disconnect(); };
  });
</script>

<main class="bench">
  <header class="top">
    <div>
      <span class="k">DELFT PRECISIE OPTICA · MICHELSON BENCH</span>
      <h1>Interferometer Fringe Lab</h1>
      <p class="lead">Optical path-difference analyzer for wavelength and mirror-tilt fringe shifts.</p>
    </div>
    <div class="lasers" role="group" aria-label="Laser presets">
      {#each lasers as l (l.nm)}<button type="button" class={['box lbtn', wavelength === l.nm && 'on']} onclick={() => (wavelength = l.nm)}>{l.name}</button>{/each}
    </div>
  </header>
  <section class="box"><div class="wrap" bind:this={hostEl}><canvas bind:this={canvasEl}></canvas></div></section>
  <section class="deck">
    <label class="box card"><span class="row"><span>Wavelength</span><strong>{wavelength} nm</strong></span><input type="range" min="450" max="660" step="1" bind:value={wavelength} /></label>
    <label class="box card"><span class="row"><span>Mirror Tilt</span><strong>{tilt.toFixed(1)} μrad</strong></span><input type="range" min="0.5" max="6" step="0.1" bind:value={tilt} /></label>
    <div class="box card stat"><div><span>Pitch</span><strong>{((wavelength / 1000) / Math.max(0.2, tilt * 0.04)).toFixed(2)} μm</strong></div><div><span>k-Num</span><strong>{(1e7 / wavelength).toFixed(0)} cm⁻¹</strong></div></div>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.125 0.009 120); --sf: oklch(0.172 0.011 120); --ink: oklch(0.955 0.008 110); --mut: oklch(0.77 0.014 115); --acc: oklch(0.87 0.22 128); --ln: oklch(0.29 0.015 120); --font-display: 'Unbounded Variable', sans-serif; --font-body: 'Plus Jakarta Sans Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  .bench { max-width: 76rem; margin: 0 auto; padding: clamp(1.2rem, 3vw, 2.2rem); box-sizing: border-box; display: grid; gap: 1rem; }
  .top { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 1rem; }
  .k { font: 600 0.72rem/1.2 var(--font-mono); letter-spacing: 0.12em; color: var(--acc); }
  h1 { margin: 0.2rem 0 0.3rem; font: 700 clamp(2.35rem, 3.6vw, 3.05rem)/1.05 var(--font-display); }
  .lead { margin: 0; font-size: 1rem; line-height: 1.55; }
  .lasers { display: flex; flex-wrap: wrap; gap: 0.4rem; }
  .box { border: 1px solid var(--ln); border-radius: 2px; background: var(--sf); color: var(--ink); }
  .lbtn { padding: 0.46rem 0.72rem; font: 600 0.76rem/1 var(--font-mono); cursor: pointer; }
  .lbtn.on { background: var(--acc); color: var(--bg); border-color: var(--acc); }
  button:focus-visible, input:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .wrap, canvas { width: 100%; height: 22rem; display: block; }
  .deck { display: grid; grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr)); gap: 0.8rem; }
  .card { padding: 0.78rem 0.9rem; display: grid; gap: 0.45rem; }
  .row { display: flex; justify-content: space-between; font: 600 0.78rem/1 var(--font-mono); font-variant-numeric: tabular-nums; color: var(--mut); }
  .row strong { color: var(--ink); }
  input[type='range'] { width: 100%; accent-color: var(--acc); }
  .stat { grid-template-columns: repeat(2, 1fr); align-items: center; }
  .stat span { display: block; font: 600 0.7rem/1 var(--font-mono); text-transform: uppercase; color: var(--mut); }
  .stat strong { display: block; margin-top: 0.24rem; font: 700 0.94rem/1 var(--font-mono); font-variant-numeric: tabular-nums; }
  @media (prefers-reduced-motion: reduce) { * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; } }
</style>"""
    return _make_row("v9_raf_05_delft_optical_interferometer", "T2", "motion_webgl", "W16_carbon_acid_telemetry", prompt, think, code)


# =============================================================================
# 6. Hamburg Grain Silo Berth Settlement Ledger (T0, W01_nordic_slate_calm)
# =============================================================================
def build_06_hamburg_grain_ledger() -> tuple[dict[str, Any], str]:
    prompt = (
        "Implement a calm T0 enterprise grain silo berth settlement ledger for Elbe Getreide Silo Kontor in Hamburg "
        "using Svelte 5.60 and Native Modern CSS (W01_nordic_slate_calm). Use Bricolage Grotesque Variable display, "
        "Rethink Sans Variable copy, and JetBrains Mono Variable tabular figures. Support status filter tabs, search, "
        "a selectable hairline table, and a row inspection drawer with settlement actions, 0px/2px corners, and zero !important."
    )
    think = (
        "T0 enterprise ledger (W01_nordic_slate_calm): light slate ground, dark ink, 2px borders, zero !important; "
        "Bricolage Grotesque Variable H1 + Rethink Sans Variable + JetBrains Mono Variable tabular-nums; status filters, search, and row drawer."
    )
    code = r"""<script lang="ts">
  type Status = 'Settled' | 'Discharging' | 'Audit Hold';
  interface Lot { id: string; berth: string; vessel: string; grade: string; tons: number; moist: number; eur: number; status: Status; }

  let lots = $state<Lot[]>([
    { id: 'ELB-401', berth: 'Kai 14-N', vessel: 'MV Alsterfeld', grade: 'Wheat A', tons: 18420, moist: 13.4, eur: 4328700, status: 'Settled' },
    { id: 'ELB-402', berth: 'Kai 11-E', vessel: 'MV Nordstrand', grade: 'Barley', tons: 12680, moist: 12.8, eur: 2891040, status: 'Discharging' },
    { id: 'ELB-403', berth: 'Kai 16-S', vessel: 'MV Fehmarn', grade: 'Rye II', tons: 9540, moist: 14.9, eur: 1736280, status: 'Audit Hold' },
    { id: 'ELB-404', berth: 'Kai 09-W', vessel: 'MV Travemünde', grade: 'Rapeseed', tons: 15110, moist: 8.6, eur: 6723950, status: 'Settled' }
  ]);

  let filter = $state<'All' | Status>('All');
  let query = $state('');
  let picked = $state('ELB-401');

  const rows = $derived.by(() => {
    const q = query.trim().toLowerCase();
    return lots.filter((r) => (filter === 'All' || r.status === filter) && (!q || `${r.id} ${r.berth} ${r.vessel}`.toLowerCase().includes(q)));
  });
  const cur = $derived(rows.find((r) => r.id === picked) ?? rows[0] ?? lots[0]);
  const setStatus = (id: string, status: Status): void => { lots = lots.map((r) => (r.id === id ? { ...r, status } : r)); };
</script>

<main class="shell">
  <header class="top">
    <div>
      <span class="mut">ELBE GETREIDE SILO KONTOR · HAMBURG</span>
      <h1>Grain Silo Berth Settlement</h1>
      <p class="sub">Quay intake verification, moisture assay certification, and cargo settlement.</p>
    </div>
    <div class="row">
      <div class="box kpi"><span class="mut">Volume</span><strong>{rows.reduce((s, r) => s + r.tons, 0).toLocaleString()} t</strong></div>
      <div class="box kpi"><span class="mut">EUR</span><strong>{(rows.reduce((s, r) => s + r.eur, 0) / 1e6).toFixed(2)}M</strong></div>
    </div>
  </header>

  <section class="top">
    <div class="row" role="tablist" aria-label="Status">
      {#each (['All', 'Settled', 'Discharging', 'Audit Hold'] as const) as st (st)}<button type="button" role="tab" aria-selected={filter === st} class={['box btn', filter === st && 'on']} onclick={() => (filter = st)}>{st}</button>{/each}
    </div>
    <input class="box inp" type="search" aria-label="Search berth" placeholder="Search berth or vessel…" bind:value={query} />
  </section>

  <section class="work">
    <div class="box xscroll">
      <table>
        <thead><tr><th scope="col">Lot</th><th scope="col">Berth</th><th scope="col">Vessel</th><th scope="col">Tons</th><th scope="col">Status</th></tr></thead>
        <tbody>
          {#each rows as r (r.id)}
            <tr class={[cur.id === r.id && 'sel']} onclick={() => (picked = r.id)}>
              <td class="mono">{r.id}</td><td class="mono">{r.berth}</td><td>{r.vessel}</td>
              <td class="mono num">{r.tons.toLocaleString()}</td><td><span class="tag">{r.status}</span></td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>

    <aside class="box drawer" aria-label="Berth drawer">
      <span class="mut">{cur.id} · {cur.berth}</span>
      <h2>{cur.vessel}</h2>
      <dl class="dgrid">
        <div><dt class="mut">Grade</dt><dd>{cur.grade}</dd></div><div><dt class="mut">Moisture</dt><dd>{cur.moist.toFixed(1)}%</dd></div>
        <div><dt class="mut">EUR</dt><dd>€{cur.eur.toLocaleString()}</dd></div>
      </dl>
      <div class="row">
        <button type="button" class="box btn on" onclick={() => setStatus(cur.id, 'Settled')}>Release</button>
        <button type="button" class="box btn" onclick={() => setStatus(cur.id, 'Audit Hold')}>Hold</button>
      </div>
    </aside>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.972 0.006 238); --sf: oklch(0.996 0.002 238); --alt: oklch(0.942 0.009 238); --ink: oklch(0.175 0.018 248); --mut: oklch(0.39 0.02 248); --acc: oklch(0.45 0.14 245); --ln: oklch(0.84 0.012 240); --font-display: 'Bricolage Grotesque Variable', sans-serif; --font-body: 'Rethink Sans Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  .shell { max-width: 78rem; margin: 0 auto; padding: clamp(1.2rem, 3vw, 2.2rem); box-sizing: border-box; display: grid; gap: 1rem; }
  .top { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 0.85rem; }
  .mut { font: 600 0.7rem/1.2 var(--font-mono); letter-spacing: 0.09em; text-transform: uppercase; color: var(--mut); }
  h1 { margin: 0.2rem 0 0.3rem; font: 700 clamp(2rem, 3vw, 2.55rem)/1.08 var(--font-display); }
  h2 { margin: 0; font: 600 1.25rem/1.1 var(--font-display); }
  .sub { margin: 0; font-size: 1rem; line-height: 1.5; }
  .row { display: flex; flex-wrap: wrap; gap: 0.4rem; }
  .box { border: 1px solid var(--ln); border-radius: 2px; background: var(--sf); color: var(--ink); min-width: 0; }
  .kpi { padding: 0.56rem 0.8rem; min-width: 7rem; }
  .kpi strong, dd { display: block; margin: 0.24rem 0 0; font: 700 1rem/1.1 var(--font-mono); font-variant-numeric: tabular-nums; }
  .btn, .inp { padding: 0.45rem 0.72rem; font: 600 0.82rem/1.1 var(--font-body); }
  .btn { cursor: pointer; }
  .btn.on { background: var(--ink); color: var(--sf); border-color: var(--ink); }
  button:focus-visible, input:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .inp { width: min(16rem, 100%); box-sizing: border-box; font-weight: 400; }
  .work { display: grid; grid-template-columns: minmax(0, 1.45fr) minmax(17rem, 0.75fr); gap: 1rem; align-items: start; }
  .xscroll { overflow-x: auto; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { padding: 0.62rem 0.7rem; border-bottom: 1px solid var(--ln); text-align: left; font-size: 0.88rem; white-space: nowrap; }
  th { background: var(--alt); font: 600 0.7rem/1 var(--font-mono); text-transform: uppercase; color: var(--mut); }
  tbody tr { cursor: pointer; }
  tbody tr.sel td { background: var(--alt); font-weight: 600; }
  .mono { font-family: var(--font-mono); }
  .num { text-align: right; }
  .tag { padding: 0.16rem 0.4rem; border-radius: 2px; background: var(--alt); font: 600 0.7rem/1 var(--font-mono); }
  .drawer { padding: 0.92rem; display: grid; gap: 0.7rem; }
  .dgrid { margin: 0; display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.52rem; padding: 0.65rem 0; border-top: 1px solid var(--ln); border-bottom: 1px solid var(--ln); }
  @media (max-width: 920px) { .work { grid-template-columns: 1fr; } }
</style>"""
    return _make_row("v9_raf_06_hamburg_grain_silo_ledger", "T0", "enterprise_editorial", "W01_nordic_slate_calm", prompt, think, code)


# =============================================================================
# 7. Shigaraki Wood-Fired Pottery Catalog & Firing Curve (T1, W11_kiln_stoneware_clay)
# =============================================================================
def build_07_shigaraki_pottery() -> tuple[dict[str, Any], str]:
    prompt = (
        "Craft a T1 editorial wood-fired pottery catalog & kiln firing curve for Koka Valley Anagama Works in Shigaraki "
        "using Svelte 5.60 and Native Modern CSS (W11_kiln_stoneware_clay). Use stoneware clay OKLCH tokens, iron-oxide "
        "ink, Fraunces Variable display, Plus Jakarta Sans Variable copy, and JetBrains Mono Variable kiln telemetry. "
        "Include glaze filter tabs, vessel detail drawer, and a live SVG 96-hour kiln-temperature curve with subtle "
        "requestAnimationFrame marker, clean $effect cancel, and prefers-reduced-motion static fallback."
    )
    think = (
        "T1 ceramic catalog (W11_kiln_stoneware_clay): stoneware clay ground, iron ink, ember accent, 2px borders; "
        "Fraunces Variable H1 + Plus Jakarta Sans Variable + JetBrains Mono Variable; glaze tabs, drawer, and RAF SVG kiln curve with reduced-motion fallback."
    )
    code = r"""<script lang="ts">
  type Glaze = 'Biidoro' | 'Koge' | 'Hiiro';
  const vessels = [
    { id: 'SHG-01', name: 'Koka Chawan', glaze: 'Biidoro' as Glaze, zone: 'Front Flue', peak: 1292, jpy: 48000, note: 'Emerald ash pool over feldspar clay.' },
    { id: 'SHG-02', name: 'Anagama Tokkuri', glaze: 'Koge' as Glaze, zone: 'Ember Bed', peak: 1278, jpy: 36000, note: 'Carbonized pine-ember stoneware crust.' },
    { id: 'SHG-03', name: 'Nagara Hanaire', glaze: 'Hiiro' as Glaze, zone: 'Mid-Chamber', peak: 1254, jpy: 72000, note: 'Saggar-shielded iron-scarlet flash.' },
    { id: 'SHG-04', name: 'Mizusashi Jar', glaze: 'Biidoro' as Glaze, zone: 'Front Shelf', peak: 1286, jpy: 94000, note: 'Natural wood-ash cascade stoneware.' }
  ] as const;

  let glaze = $state<'All' | Glaze>('All');
  let picked = $state('SHG-01');
  let hour = $state(40);

  const list = $derived(glaze === 'All' ? vessels : vessels.filter((v) => v.glaze === glaze));
  const cur = $derived(list.find((v) => v.id === picked) ?? list[0] ?? vessels[0]);
  const cx = $derived(24 + (hour / 96) * 832);
  const ct = $derived(Math.round(40 + 1248 * Math.sin(Math.min(1, hour / 96) * 2.67)));
  const cy = $derived(166 - (ct / 1360) * 146);

  $effect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { hour = 72; return; }
    let alive = true, rafId = 0, prev = performance.now();
    const tick = (now: number): void => {
      if (!alive) return;
      hour = hour >= 92 ? 14 : hour + Math.min(0.05, (now - prev) / 1000) * 18;
      prev = now; rafId = requestAnimationFrame(tick);
    };
    rafId = requestAnimationFrame(tick);
    return () => { alive = false; cancelAnimationFrame(rafId); };
  });
</script>

<main class="kiln">
  <header class="mast">
    <div>
      <span class="mut">KOKA VALLEY ANAGAMA · SHIGARAKI</span>
      <h1>Wood-Fired Stoneware Catalog</h1>
      <p class="lead">Ninety-six hour red-pine reduction stoneware. Filter glazes and follow the chamber firing curve.</p>
    </div>
    <div class="tabs" role="tablist" aria-label="Glaze">
      {#each (['All', 'Biidoro', 'Koge', 'Hiiro'] as const) as g (g)}<button type="button" role="tab" aria-selected={glaze === g} class={['box btn', glaze === g && 'on']} onclick={() => (glaze = g)}>{g}</button>{/each}
    </div>
  </header>

  <section class="box pad">
    <div class="mast"><span class="mut">FIRING LOG #2026-11</span><span class="temp">{hour.toFixed(0)}h · {ct}°C</span></div>
    <svg class="svg" viewBox="0 0 880 176" role="img" aria-label="Kiln firing curve">
      <rect x="24" y="12" width="832" height="154" fill="var(--alt)" stroke="var(--ln)" />
      <rect x="24" y="12" width={Math.max(0, cx - 24)} height="154" fill="var(--acc-s)" />
      <path d="M24 162 Q 360 12 648 28 T 856 142" fill="none" stroke="var(--ink)" stroke-width="2.4" />
      <line x1={cx} y1="12" x2={cx} y2="166" stroke="var(--acc)" stroke-width="2.2" />
      <circle cx={cx} cy={cy} r="7" fill="var(--acc)" stroke="var(--sf)" stroke-width="2" />
    </svg>
  </section>

  <section class="split">
    <div class="vgrid">
      {#each list as v (v.id)}<button type="button" class={['box vcard', cur.id === v.id && 'sel']} onclick={() => (picked = v.id)}><span class="mut">{v.id} · {v.glaze}</span><strong>{v.name}</strong><span class="mono">¥{v.jpy.toLocaleString()}</span></button>{/each}
    </div>
    <aside class="box pad" aria-label="Vessel drawer">
      <span class="mut">{cur.id} · {cur.zone}</span>
      <h2>{cur.name}</h2>
      <p class="lead">{cur.note}</p>
      <dl class="specs">
        <div><dt class="mut">Peak</dt><dd>{cur.peak} °C</dd></div>
        <div><dt class="mut">Price</dt><dd>¥{cur.jpy.toLocaleString()}</dd></div>
      </dl>
    </aside>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.955 0.016 74); --sf: oklch(0.986 0.01 76); --alt: oklch(0.916 0.02 72); --ink: oklch(0.185 0.022 48); --mut: oklch(0.4 0.024 52); --acc: oklch(0.5 0.16 36); --acc-s: oklch(0.58 0.15 38 / 0.24); --ln: oklch(0.79 0.024 68); --font-display: 'Fraunces Variable', Georgia, serif; --font-body: 'Plus Jakarta Sans Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  .kiln { max-width: 78rem; margin: 0 auto; padding: clamp(1.2rem, 3vw, 2.2rem); box-sizing: border-box; display: grid; gap: 1rem; }
  .mast { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 0.85rem; }
  .mut { font: 600 0.7rem/1.2 var(--font-mono); letter-spacing: 0.09em; text-transform: uppercase; color: var(--mut); }
  h1 { margin: 0.2rem 0 0.32rem; font: 500 clamp(2.5rem, 4vw, 3.45rem)/1.02 var(--font-display); }
  h2 { margin: 0; font: 500 1.4rem/1.1 var(--font-display); }
  .lead { margin: 0; max-width: 42rem; font-size: 1rem; line-height: 1.55; }
  .tabs { display: flex; flex-wrap: wrap; gap: 0.4rem; }
  .box { border: 1px solid var(--ln); border-radius: 2px; background: var(--sf); color: var(--ink); }
  .btn { padding: 0.46rem 0.74rem; font: 600 0.82rem/1 var(--font-body); cursor: pointer; }
  .btn.on { background: var(--ink); color: var(--sf); border-color: var(--ink); }
  button:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .pad { padding: 0.9rem 1rem; display: grid; gap: 0.6rem; }
  .temp { font: 700 0.84rem/1 var(--font-mono); font-variant-numeric: tabular-nums; color: var(--acc); }
  .svg { width: 100%; height: auto; display: block; }
  .split { display: grid; grid-template-columns: minmax(0, 1.3fr) minmax(17rem, 0.7fr); gap: 1rem; align-items: start; }
  .vgrid { display: grid; grid-template-columns: repeat(auto-fit, minmax(11.5rem, 1fr)); gap: 0.7rem; }
  .vcard { padding: 0.85rem; text-align: left; cursor: pointer; display: grid; gap: 0.3rem; }
  .vcard.sel { border-color: var(--acc); background: var(--alt); }
  .vcard strong { font: 500 1.12rem/1.1 var(--font-display); }
  .mono, dd { font: 600 0.82rem/1.2 var(--font-mono); font-variant-numeric: tabular-nums; }
  .specs { margin: 0; display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.55rem; padding-top: 0.65rem; border-top: 1px solid var(--ln); }
  dd { margin: 0.2rem 0 0; }
  @media (max-width: 880px) { .split { grid-template-columns: 1fr; } }
  @media (prefers-reduced-motion: reduce) { * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; } }
</style>"""
    return _make_row("v9_raf_07_shigaraki_woodfired_pottery", "T1", "enterprise_editorial", "W11_kiln_stoneware_clay", prompt, think, code)


# =============================================================================
# 8. Edinburgh Botanical Herbarium Index (T1, W03_gallery_alabaster_ink)
# =============================================================================
def build_08_edinburgh_herbarium() -> tuple[dict[str, Any], str]:
    prompt = (
        "Build a T1 archival botanical herbarium index for Inverleith Royal Herbarium Archive in Edinburgh using "
        "Svelte 5.60 and Native Modern CSS (W03_gallery_alabaster_ink). Use gallery alabaster ground, deep botanical "
        "ink, Cormorant Garamond display, Newsreader Variable prose, and JetBrains Mono Variable accession metadata. "
        "Include family filter tabs, specimen inspection panel, and a subtle animated SVG growth-ring phase indicator "
        "via requestAnimationFrame with clean $effect teardown and prefers-reduced-motion support."
    )
    think = (
        "T1 gallery herbarium (W03_gallery_alabaster_ink): alabaster ground, botanical ink, moss accent, 2px mounts; "
        "Cormorant Garamond H1 + Newsreader Variable + JetBrains Mono Variable; family tabs & RAF SVG growth-ring phase indicator."
    )
    code = r"""<script lang="ts">
  type Family = 'Pinaceae' | 'Fagaceae' | 'Betulaceae' | 'Ericaceae';
  const specimens = [
    { code: 'EDN-84', latin: 'Pinus sylvestris', family: 'Pinaceae' as Family, place: 'Glen Affric', rings: 142, notes: 'Dense latewood resin canals from Highland summers.' },
    { code: 'EDN-07', latin: 'Quercus petraea', family: 'Fagaceae' as Family, place: 'Loch Lomond', rings: 118, notes: 'Ring-porous vessels with pressed cupule.' },
    { code: 'EDN-21', latin: 'Betula pendula', family: 'Betulaceae' as Family, place: 'Strathspey', rings: 64, notes: 'Diffuse-porous rings with lenticel bark.' },
    { code: 'EDN-96', latin: 'Calluna vulgaris', family: 'Ericaceae' as Family, place: 'Pentlands', rings: 38, notes: 'Windswept eccentric cambium stem section.' }
  ] as const;

  let fam = $state<'All' | Family>('All');
  let picked = $state('EDN-84');
  let sweep = $state(48);

  const visible = $derived(fam === 'All' ? specimens : specimens.filter((s) => s.family === fam));
  const cur = $derived(visible.find((s) => s.code === picked) ?? visible[0] ?? specimens[0]);
  const wedge = $derived.by(() => {
    const a0 = ((sweep - 90) * Math.PI) / 180, a1 = ((sweep + 72) * Math.PI) / 180;
    return `M200 154L${(200 + Math.cos(a0) * 136).toFixed(0)} ${(154 + Math.sin(a0) * 136).toFixed(0)}A136 136 0 0 1 ${(200 + Math.cos(a1) * 136).toFixed(0)} ${(154 + Math.sin(a1) * 136).toFixed(0)}Z`;
  });

  $effect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { sweep = 120; return; }
    let alive = true, rafId = 0, prev = performance.now();
    const tick = (now: number): void => {
      if (!alive) return;
      sweep = (sweep + Math.min(0.05, (now - prev) / 1000) * 88) % 360;
      prev = now; rafId = requestAnimationFrame(tick);
    };
    rafId = requestAnimationFrame(tick);
    return () => { alive = false; cancelAnimationFrame(rafId); };
  });
</script>

<main class="herb">
  <header class="fhead">
    <div>
      <span class="mut">INVERLEITH ROYAL HERBARIUM · EDINBURGH</span>
      <h1>Botanical Herbarium Index</h1>
      <p class="lead">Highland forestry vouchers and dendrochronology cores. Filter families and inspect growth-ring plates.</p>
    </div>
    <nav class="tabs" aria-label="Botanical family">
      {#each (['All', 'Pinaceae', 'Fagaceae', 'Betulaceae', 'Ericaceae'] as const) as f (f)}<button type="button" aria-pressed={fam === f} class={['box fbtn', fam === f && 'on']} onclick={() => (fam = f)}>{f}</button>{/each}
    </nav>
  </header>

  <section class="agrid">
    <div class="box twrap">
      <table>
        <thead><tr><th scope="col">Code</th><th scope="col">Binomial</th><th scope="col">Family</th><th scope="col">Rings</th></tr></thead>
        <tbody>
          {#each visible as sp (sp.code)}
            <tr class={[cur.code === sp.code && 'sel']} onclick={() => (picked = sp.code)}>
              <td class="mono">{sp.code}</td><td class="latin">{sp.latin}</td><td>{sp.family}</td><td class="mono">{sp.rings}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>

    <aside class="box plate" aria-label="Specimen inspection">
      <div class="pmeta"><span class="mut">{cur.code} · {cur.place}</span><span class="phase">{Math.round(sweep)}°</span></div>
      <svg class="rsvg" viewBox="0 0 400 306" role="img" aria-label="Growth-ring phase">
        <rect x="8" y="8" width="384" height="290" fill="var(--alt)" stroke="var(--ln)" />
        <path d={wedge} fill="var(--acc-s)" />
        {#each [34, 58, 82, 106, 130] as rad (rad)}<circle cx="200" cy="154" r={rad} fill="none" stroke="var(--ink)" stroke-width="1.2" />{/each}
      </svg>
      <h2>{cur.latin}</h2>
      <p class="lead">{cur.notes}</p>
    </aside>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.978 0.005 90); --sf: oklch(0.996 0.002 90); --alt: oklch(0.942 0.009 94); --ink: oklch(0.16 0.014 148); --mut: oklch(0.38 0.018 145); --acc: oklch(0.42 0.1 148); --acc-s: oklch(0.56 0.11 148 / 0.32); --ln: oklch(0.82 0.012 92); --font-display: 'Cormorant Garamond', Georgia, serif; --font-body: 'Newsreader Variable', Georgia, serif; --font-mono: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  .herb { max-width: 78rem; margin: 0 auto; padding: clamp(1.2rem, 3vw, 2.2rem); box-sizing: border-box; display: grid; gap: 1.1rem; }
  .fhead { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 0.85rem; padding-bottom: 0.85rem; border-bottom: 1px solid var(--ln); }
  .mut, .phase { font: 600 0.7rem/1.2 var(--font-mono); letter-spacing: 0.1em; text-transform: uppercase; color: var(--mut); }
  .phase { color: var(--acc); font-variant-numeric: tabular-nums; }
  h1 { margin: 0.2rem 0 0.32rem; font: 600 clamp(2.65rem, 4.4vw, 3.65rem)/0.98 var(--font-display); }
  h2 { margin: 0; font: 600 italic 1.55rem/1.1 var(--font-display); }
  .lead { margin: 0; max-width: 42rem; font-size: 1rem; line-height: 1.55; }
  .tabs { display: flex; flex-wrap: wrap; gap: 0.38rem; }
  .box { border: 1px solid var(--ln); border-radius: 2px; background: var(--sf); color: var(--ink); min-width: 0; }
  .fbtn { padding: 0.44rem 0.72rem; font: 600 0.76rem/1 var(--font-mono); cursor: pointer; }
  .fbtn.on { background: var(--ink); color: var(--sf); border-color: var(--ink); }
  button:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .agrid { display: grid; grid-template-columns: minmax(0, 1.12fr) minmax(18rem, 0.88fr); gap: 1.1rem; align-items: start; }
  .twrap { overflow-x: auto; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { padding: 0.66rem 0.72rem; border-bottom: 1px solid var(--ln); text-align: left; font-size: 0.92rem; white-space: nowrap; }
  th { background: var(--alt); font: 600 0.7rem/1 var(--font-mono); text-transform: uppercase; color: var(--mut); }
  tbody tr { cursor: pointer; }
  tbody tr.sel td { background: var(--alt); font-weight: 600; }
  .mono { font: 500 0.82rem/1 var(--font-mono); }
  .latin { font-style: italic; }
  .plate { padding: 0.92rem; display: grid; gap: 0.65rem; }
  .pmeta { display: flex; justify-content: space-between; align-items: center; }
  .rsvg { width: 100%; height: auto; display: block; }
  @media (max-width: 880px) { .agrid { grid-template-columns: 1fr; } }
  @media (prefers-reduced-motion: reduce) { * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; } }
</style>"""
    return _make_row("v9_raf_08_edinburgh_botanical_herbarium", "T1", "enterprise_editorial", "W03_gallery_alabaster_ink", prompt, think, code)


# =============================================================================
# 9. Montreal Freight Rail Yard Slot Allocation Matrix (T0, W09_precision_ivory_graphite)
# =============================================================================
def build_09_montreal_rail_matrix() -> tuple[dict[str, Any], str]:
    prompt = (
        "Build a T0 precision freight rail yard slot allocation matrix for Triage Ferroviaire Saint-Laurent in Montreal "
        "using Svelte 5.60 and Native Modern CSS (W09_precision_ivory_graphite). Use ivory ground, graphite ink, "
        "Space Grotesk Variable display, Plus Jakarta Sans Variable copy, and JetBrains Mono Variable tabular figures. "
        "Include corridor filter tabs, consist search, a crisp 0px/2px hairline table, and an interactive inspection rail."
    )
    think = (
        "T0 rail yard matrix (W09_precision_ivory_graphite): ivory ground, graphite ink, 0px/2px hairlines, zero !important; "
        "Space Grotesk Variable H1 + Plus Jakarta Sans Variable + JetBrains Mono Variable; corridor filter, search, and inspection rail."
    )
    code = r"""<script lang="ts">
  type Corridor = 'St-Laurent' | 'Toronto Main' | 'Abitibi' | 'Port';
  type SlotState = 'Locked' | 'Classifying' | 'Cleared';
  interface Slot { bay: string; consist: string; corridor: Corridor; cars: number; tons: number; utc: string; loco: string; state: SlotState; }

  let slots = $state<Slot[]>([
    { bay: 'BAY-01', consist: 'MTL-318', corridor: 'St-Laurent', cars: 84, tons: 9420, utc: '06:15', loco: '2× ES44AC', state: 'Cleared' },
    { bay: 'BAY-02', consist: 'MTL-404', corridor: 'Toronto Main', cars: 102, tons: 11860, utc: '06:40', loco: '3× SD70M-2', state: 'Classifying' },
    { bay: 'BAY-04', consist: 'MTL-219', corridor: 'Port', cars: 68, tons: 6740, utc: '07:05', loco: '2× ET44AC', state: 'Locked' },
    { bay: 'BAY-05', consist: 'MTL-512', corridor: 'Abitibi', cars: 76, tons: 8910, utc: '07:30', loco: '2× AC44C6M', state: 'Classifying' }
  ]);

  let corridor = $state<'All' | Corridor>('All');
  let search = $state('');
  let picked = $state('BAY-01');

  const visible = $derived.by(() => {
    const q = search.trim().toLowerCase();
    return slots.filter((s) => (corridor === 'All' || s.corridor === corridor) && (!q || `${s.bay} ${s.consist} ${s.corridor}`.toLowerCase().includes(q)));
  });
  const cur = $derived(visible.find((s) => s.bay === picked) ?? visible[0] ?? slots[0]);
  const setSlot = (bay: string, state: SlotState): void => { slots = slots.map((s) => (s.bay === bay ? { ...s, state } : s)); };
</script>

<main class="yard">
  <header class="top">
    <div>
      <span class="mut">TRIAGE FERROVIAIRE SAINT-LAURENT · MONTRÉAL</span>
      <h1>Freight Yard Slot Matrix</h1>
      <p class="lead">Track allocation, gross consist tonnage, and switch-interlock schedule across departure bays.</p>
    </div>
    <div class="row">
      <div class="box sbox"><span class="mut">Cars</span><strong>{visible.reduce((n, s) => n + s.cars, 0)}</strong></div>
      <div class="box sbox"><span class="mut">Tonnage</span><strong>{visible.reduce((n, s) => n + s.tons, 0).toLocaleString()} t</strong></div>
    </div>
  </header>

  <section class="top">
    <div class="row" role="tablist" aria-label="Rail corridor">
      {#each (['All', 'St-Laurent', 'Toronto Main', 'Abitibi', 'Port'] as const) as c (c)}<button type="button" role="tab" aria-selected={corridor === c} class={['box btn', corridor === c && 'on']} onclick={() => (corridor = c)}>{c}</button>{/each}
    </div>
    <input class="box inp" type="search" aria-label="Filter bay" placeholder="Filter bay or consist…" bind:value={search} />
  </section>

  <section class="mlayout">
    <div class="box xscroll">
      <table>
        <thead><tr><th scope="col">Bay</th><th scope="col">Consist</th><th scope="col">Corridor</th><th scope="col">Tons</th><th scope="col">State</th></tr></thead>
        <tbody>
          {#each visible as s (s.bay)}
            <tr class={[cur.bay === s.bay && 'on']} onclick={() => (picked = s.bay)}>
              <td class="mono">{s.bay}</td><td class="mono">{s.consist}</td><td>{s.corridor}</td>
              <td class="mono rt">{s.tons.toLocaleString()}</td><td><span class="st">{s.state}</span></td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>

    <aside class="box rail" aria-label="Consist rail">
      <span class="mut">{cur.bay} · {cur.utc} UTC</span>
      <h2>Consist {cur.consist}</h2>
      <dl class="rgrid">
        <div><dt class="mut">Power</dt><dd>{cur.loco}</dd></div><div><dt class="mut">Cars</dt><dd>{cur.cars}</dd></div>
      </dl>
      <div class="row">
        <button type="button" class="box btn on" onclick={() => setSlot(cur.bay, 'Cleared')}>Clear</button>
        <button type="button" class="box btn" onclick={() => setSlot(cur.bay, 'Locked')}>Lock Switch</button>
      </div>
    </aside>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.978 0.005 88); --sf: oklch(1 0 0); --alt: oklch(0.946 0.007 88); --ink: oklch(0.165 0.008 255); --mut: oklch(0.38 0.012 255); --acc: oklch(0.46 0.13 252); --ln: oklch(0.8 0.008 255); --font-display: 'Space Grotesk Variable', sans-serif; --font-body: 'Plus Jakarta Sans Variable', sans-serif; --font-mono: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); }
  .yard { max-width: 78rem; margin: 0 auto; padding: clamp(1.2rem, 3vw, 2.2rem); box-sizing: border-box; display: grid; gap: 1rem; }
  .top { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 0.85rem; }
  .mut { font: 600 0.7rem/1.2 var(--font-mono); letter-spacing: 0.09em; text-transform: uppercase; color: var(--mut); }
  h1 { margin: 0.2rem 0 0.3rem; font: 700 clamp(2rem, 3vw, 2.55rem)/1.06 var(--font-display); }
  h2 { margin: 0; font: 600 1.28rem/1.1 var(--font-display); }
  .lead { margin: 0; font-size: 1rem; line-height: 1.5; }
  .row { display: flex; flex-wrap: wrap; gap: 0.4rem; }
  .box { border: 1px solid var(--ln); border-radius: 0px; background: var(--sf); color: var(--ink); min-width: 0; }
  .sbox { padding: 0.56rem 0.8rem; min-width: 7rem; }
  .sbox strong, dd { display: block; margin: 0.24rem 0 0; font: 700 1rem/1.1 var(--font-mono); font-variant-numeric: tabular-nums; }
  .btn, .inp { padding: 0.44rem 0.7rem; font: 600 0.78rem/1.1 var(--font-mono); }
  .btn { cursor: pointer; }
  .btn.on { background: var(--ink); color: var(--sf); border-color: var(--ink); }
  button:focus-visible, input:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .inp { width: min(16rem, 100%); box-sizing: border-box; font-family: var(--font-body); font-weight: 400; }
  .mlayout { display: grid; grid-template-columns: minmax(0, 1.45fr) minmax(17rem, 0.75fr); gap: 1rem; align-items: start; }
  .xscroll { overflow-x: auto; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { padding: 0.62rem 0.7rem; border-bottom: 1px solid var(--ln); text-align: left; font-size: 0.88rem; white-space: nowrap; }
  th { background: var(--alt); font: 600 0.7rem/1 var(--font-mono); text-transform: uppercase; color: var(--mut); }
  tbody tr { cursor: pointer; }
  tbody tr.on td { background: var(--alt); font-weight: 600; }
  .mono { font-family: var(--font-mono); }
  .rt { text-align: right; }
  .st { padding: 0.16rem 0.4rem; border: 1px solid var(--ln); border-radius: 2px; background: var(--alt); font: 600 0.7rem/1 var(--font-mono); text-transform: uppercase; }
  .rail { padding: 0.92rem; display: grid; gap: 0.7rem; }
  .rgrid { margin: 0; display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.52rem; padding: 0.65rem 0; border-top: 1px solid var(--ln); border-bottom: 1px solid var(--ln); }
  @media (max-width: 920px) { .mlayout { grid-template-columns: 1fr; } }
</style>"""
    return _make_row("v9_raf_09_montreal_rail_yard_matrix", "T0", "enterprise_editorial", "W09_precision_ivory_graphite", prompt, think, code)


def _verify_worker(item: tuple[str, dict[str, str], str, str]) -> dict[str, Any]:
    rid, files, tier, world = item
    from visual_kinematics_verifier import verify_candidate

    res = verify_candidate(files, aesthetic_world=world, motion_tier=tier)
    rt = res.get("runtime") or {}
    extra_failures: list[str] = []
    if res.get("passed"):
        apca_b = rt.get("apca_lc_body") or 0.0
        if apca_b < 68.0:
            extra_failures.append(f"apca_body_below_68:{apca_b:.1f}")
        min_ratio = 1.7 if tier == "T0" else 2.3
        h1_ratio = rt.get("h1_body_ratio") or 0.0
        if h1_ratio < min_ratio:
            extra_failures.append(f"h1_body_ratio_below_{min_ratio}:{h1_ratio:.2f}")
        if rid == "v9_raf_08_edinburgh_botanical_herbarium" and float(rt.get("delta_time", 0.0)) < 0.004:
            extra_failures.append(f"delta_time_below_0.004:{rt.get('delta_time', 0.0):.4f}")

    all_failures = list(res.get("failure_reasons") or []) + extra_failures
    return {
        "id": rid,
        "tier": tier,
        "world": world,
        "passed": bool(res.get("passed")) and not extra_failures,
        "failure_reasons": all_failures,
        "static_checks": res.get("static_checks"),
        "hygiene_violations": (res.get("hygiene") or {}).get("violations", []),
        "leaked_rafs": rt.get("leaked_rafs_after_unmount", 0),
        "min_canvas_host_coverage": rt.get("min_canvas_host_coverage", 1.0),
        "apca_body": rt.get("apca_lc_body"),
        "apca_h1": rt.get("apca_lc_h1"),
        "h1_body_ratio": rt.get("h1_body_ratio"),
        "delta_time": rt.get("delta_time", 0.0),
        "reduced_motion_delta": rt.get("reduced_motion_delta", 0.0),
        "desktop_overflow_px": rt.get("desktop_overflow_px", 0),
        "mobile_overflow_px": rt.get("mobile_overflow_px", 0),
    }


def main() -> int:
    t0 = time.perf_counter()
    pairs = [
        build_01_besancon_regulator(),
        build_02_eindhoven_patchbay(),
        build_03_brest_tidal_harmonics(),
        build_04_turin_lissajous_scope(),
        build_05_delft_interferometer(),
        build_06_hamburg_grain_ledger(),
        build_07_shigaraki_pottery(),
        build_08_edinburgh_herbarium(),
        build_09_montreal_rail_matrix(),
    ]
    rows = [r for r, _ in pairs]
    worlds_by_id = {r["id"]: w for r, w in pairs}
    print(f"[pack_raf_editorial_ts7] Built {len(rows)} single-file TS7 apps", flush=True)

    # 1. Policy + forbidden city overlap check
    for r in rows:
        p = check_v9_policy(r)
        if p:
            print("POLICY FAIL:", r["id"], p)
            return 1
        blob = json.dumps(r, ensure_ascii=False).lower()
        for city in FORBIDDEN_CITIES:
            if re.search(rf"\b{city}\b", blob):
                print(f"FORBIDDEN CITY OVERLAP: {r['id']} -> {city}")
                return 1

    # 2. 5-shingle alpha-renamed dedup (must be 9/9 unique, 1.000x)
    dedup, dstats = cluster_dedup_rows(rows, threshold=0.70, max_per_cluster=1)
    print(f"[pack_raf_editorial_ts7] 5-shingle dedup: {dstats}", flush=True)
    if len(dedup) != len(rows):
        print(f"CLONE DETECTED: {len(dedup)}/{len(rows)}")
        return 1

    # 3. Strict benchmark leakage firewall (canary_10 + arena_briefs_20 + arena_enterprise_20)
    fw = LeakageFirewall(BENCHMARK_PATHS, n=6, benchmark_fail_threshold=0.55)
    leak_rep = fw.check_corpus(rows, check_intra_clones=True)
    max_5g = 0.0
    for bp in BENCHMARK_PATHS:
        for line in bp.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            b5 = word_ngrams(line, 5)
            for r in rows:
                r5 = word_ngrams(json.dumps(r["messages"][1]["content"], ensure_ascii=False), 5)
                max_5g = max(max_5g, jaccard(r5, b5))
    print(
        f"[pack_raf_editorial_ts7] Leakage firewall: passed={leak_rep['passed']} "
        f"leaks={len(leak_rep['leaks'])} entity_leaks={len(leak_rep['entity_leaks'])} "
        f"clones={len(leak_rep['clones'])} max_5gram={max_5g:.4f}",
        flush=True,
    )
    if not leak_rep["passed"] or max_5g >= 0.20:
        print("LEAKAGE FAIL:", leak_rep)
        return 1

    # 4. Exact Qwen3.8 supervised token count check (<= 2,650 target, <= 2,750 hard cap)
    from vlm_trajectory_format import encode_sft_example, load_qwen38_processor, verify_chat_template_pin

    verify_chat_template_pin(PROC_DIR)
    proc = load_qwen38_processor(PROC_DIR)
    max_sup = 0
    over_len: list[tuple[str, int]] = []
    for r in rows:
        enc = encode_sft_example(proc, r, max_seq_len=16384, image_root=REPO_ROOT, require_nonempty_think=True)
        sup = int(enc["supervised_token_count"])
        max_sup = max(max_sup, sup)
        print(f"  [TOK] {r['id']}: {sup} supervised tokens", flush=True)
        if sup > 2750:
            over_len.append((r["id"], sup))
    if over_len:
        print("OVER-LENGTH ROWS:", over_len)
        return 1
    print(f"[pack_raf_editorial_ts7] Qwen3.8 tokenization OK: max_supervised_tokens={max_sup} <= 2750", flush=True)

    # 5. Real @sveltejs/mcp svelte-autofixer (9/9 0-issue clean)
    items = [
        {"id": r["id"], "filename": "App.svelte", "code": extract_files_from_row(r)["src/App.svelte"]}
        for r in rows
    ]
    in_p = Path("/tmp/v9_raf_ed_af_in.json")
    out_p = Path("/tmp/v9_raf_ed_af_out.json")
    in_p.write_text(json.dumps(items), encoding="utf-8")
    cp = subprocess.run(
        [NODE24, str(REPO_ROOT / "pipeline" / "v9" / "run_autofixer_batch.mjs"), str(in_p), str(out_p)],
        capture_output=True,
        text=True,
        timeout=180,
    )
    if cp.returncode != 0:
        print("AUTOFIXER ERR:", cp.stderr[-500:])
        return 1
    af_rep = json.loads(out_p.read_text(encoding="utf-8"))
    in_p.unlink(missing_ok=True)
    out_p.unlink(missing_ok=True)
    bad_af = [x for x in af_rep.get("results", []) if x.get("issues_count", 0) > 0]
    print(
        f"[pack_raf_editorial_ts7] Real @sveltejs/mcp svelte-autofixer: "
        f"{len(items) - len(bad_af)}/{len(items)} 0-issue clean "
        f"(fully_clean={af_rep.get('fully_clean_count')}/{len(items)})",
        flush=True,
    )
    if bad_af:
        for b in bad_af:
            print("  AF BAD:", b["id"], b["issues"])
        return 1

    # 6. 100% LIVE verify_candidate(files, aesthetic_world=world, motion_tier=tier)
    jobs = [
        (r["id"], extract_files_from_row(r), str(r["motion_tier"]), worlds_by_id[r["id"]])
        for r in rows
    ]
    print(f"[pack_raf_editorial_ts7] Running 100% LIVE verify_candidate on {len(jobs)} apps...", flush=True)
    v_res: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        futs = [pool.submit(_verify_worker, j) for j in jobs]
        for fut in as_completed(futs):
            rec = fut.result()
            v_res.append(rec)
            apca_b = rec["apca_body"] if rec["apca_body"] is not None else 0.0
            ratio = rec["h1_body_ratio"] if rec["h1_body_ratio"] is not None else 0.0
            print(
                f"  [{'PASS' if rec['passed'] else 'FAIL'}] {rec['id']} ({rec['tier']} / {rec['world']}) "
                f"apca={apca_b:.1f} ratio={ratio:.2f} dt={rec['delta_time']:.4f} "
                f"rm={rec['reduced_motion_delta']:.4f} raf={rec['leaked_rafs']} "
                f"cov={rec['min_canvas_host_coverage']:.2f} ov={rec['desktop_overflow_px']}/{rec['mobile_overflow_px']} "
                f"{rec['failure_reasons']}",
                flush=True,
            )
            if not rec["passed"]:
                if rec.get("hygiene_violations"):
                    print("    HYGIENE:", rec["hygiene_violations"])
                sc = rec.get("static_checks") or {}
                for k, v in sc.items():
                    if not v.get("ok"):
                        print(f"    STATIC {k}:", v.get("stderr", "")[-400:])

    failed = [x for x in v_res if not x["passed"]]
    print(
        f"[pack_raf_editorial_ts7] Live verify_candidate: "
        f"{len(v_res) - len(failed)}/{len(v_res)} PASS in {time.perf_counter() - t0:.1f}s",
        flush=True,
    )
    if failed:
        return 1

    out_path = OUT_DIR / "pack_raf_editorial_ts7.jsonl"
    write_jsonl(out_path, rows)
    print(f"[pack_raf_editorial_ts7] CERTIFIED & WROTE {len(rows)} rows -> {out_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
