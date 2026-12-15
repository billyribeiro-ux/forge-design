#!/usr/bin/env python3
"""Author & 100% live-verify Forge-Design-27B v9 LWC + Pure-RAF v2 Pack.

Writes 10 genuinely unique, Google-grade single-file Svelte 5.60.2 + TypeScript 7 apps
to `/Users/billyribeiro/forge-design-27b/data/release_v9/staging/pack_lwc_raf_v2.jsonl`:
  - 6x T0 Enterprise `lightweight-charts@5.4.0` financial/telemetry analytics workspaces
    (`eval_bucket="enterprise_editorial"`, `motion_tier="T0"`):
      1. Valparaiso Refined Copper Forward Curve & Smelter Warehouse Desk (Area + Line)
      2. Jurong Marine Bunker Fuel OHLC & Delivery Barge Ledger (Candlestick + Histogram, dark)
      3. Salta Puna Lithium Brine Salinity & Yield Monitor (BaselineSeries)
      4. Kaohsiung 3nm Lithography Fab Throughput Console (Histogram + Line, dark)
      5. Dublin Euro-Area Sovereign Curve & Auction Ledger (Area + Multi-Line)
      6. Nagoya 60Hz BESS Frequency-Response Telemetry Desk (Area + PriceLines)
  - 4x T1/T2 Pure-RAF Interactive Editorial / Craft Studios
    (`eval_bucket="motion_webgl"`, `motion_tier="T1"` or `"T2"`):
      7. Lyon Silk Jacquard Punch-Card Weave Studio (T2, 2D Canvas RAF)
      8. Leipzig Letterpress Kinetic Specimen & Leading Calibrator (T1, SVG RAF, dark)
      9. Cremona Violin Soundboard Chladni Nodal Studio (T2, 2D Canvas RAF, dark)
     10. Porto Cobalt Azulejo Glaze & Tessellation Studio (T1, SVG RAF)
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
OUT_PATH = STAGING_DIR / "pack_lwc_raf_v2.jsonl"
STAGING_DIR.mkdir(parents=True, exist_ok=True)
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
EXISTING_PACK_PATHS = [
    STAGING_DIR / "pack_lwc_ts7.jsonl",
    STAGING_DIR / "pack_raf_editorial_ts7.jsonl",
    STAGING_DIR / "pack_ogl_strict_ts7.jsonl",
    STAGING_DIR / "pack_gsap_ts7.jsonl",
    STAGING_DIR / "pack_webgl_ts7.jsonl",
    STAGING_DIR / "compact_ts7_mastery.jsonl",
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
    read_jsonl,
    row_code_signature,
    shingle_jaccard,
    write_jsonl,
)
from leakage_firewall import LeakageFirewall, jaccard, word_ngrams  # noqa: E402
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
# 1. Valparaiso Refined Copper Forward Curve & Smelter Warehouse Desk (T0, LWC)
# =============================================================================
def build_01_valparaiso_copper() -> dict[str, Any]:
    prompt = (
        "Build a T0 commodities settlement workspace for Fundición Ventanas Copper Desk in Valparaíso "
        "using Svelte 5.60 and `lightweight-charts` v5 (`AreaSeries` paired with a dashed `LineSeries` forward benchmark). "
        "Use daylight mineral-stone OKLCH tokens with oxidized-copper accents, 0px corners, Space Grotesk Variable "
        "headings, Rethink Sans Variable prose, and JetBrains Mono Variable figures. Add grade and horizon switchers "
        "and a semantic tabular-nums warrant table."
    )
    think = (
        "T0 daylight copper desk: mineral stone `oklch(0.984 0.004 82)`, slate ink `oklch(0.155 0.012 248)`, copper accent, 0px rules; "
        "Space Grotesk Variable + Rethink Sans Variable + JetBrains Mono Variable; `AreaSeries` + dashed `LineSeries` (`ColorType.Solid`, `import type`), grade/horizon controls, tabular warrant table, `ResizeObserver`, `chart.remove()`."
    )
    code = r"""<script lang="ts">
  import { AreaSeries, ColorType, createChart, LineSeries, LineStyle } from 'lightweight-charts';
  import type { IChartApi, ISeriesApi, UTCTimestamp } from 'lightweight-charts';

  type GradeKey = 'cathode' | 'blister' | 'feed';
  const GRADES = {
    cathode: { label: 'Grade A', spot: 9420, spread: 84, amp: 135 },
    blister: { label: 'Blister', spot: 9115, spread: 118, amp: 152 },
    feed: { label: 'Feed', spot: 8790, spread: 146, amp: 168 }
  } as const;
  const LOTS = [
    { code: 'VLP-881', g: 'cathode', quay: 'Quintero 2', mt: 1250, b: 78 },
    { code: 'VLP-889', g: 'blister', quay: 'Ventanas', mt: 1640, b: 112 },
    { code: 'VLP-892', g: 'feed', quay: 'Quintero 4', mt: 2480, b: 144 }
  ] as const;

  let grade = $state<GradeKey>('cathode');
  let days = $state<14 | 30 | 60>(30);
  let chartEl = $state<HTMLDivElement | null>(null);
  const spec = $derived(GRADES[grade]);
  const curve = $derived.by(() => Array.from({ length: days }, (_, i) => {
    const spot = +(spec.spot + Math.sin(i * 0.34) * spec.amp + Math.cos(i * 0.19) * 44 + i * 3.1).toFixed(2);
    return { time: (1762905600 + i * 86400) as UTCTimestamp, spot, fwd: +(spot + spec.spread - Math.sin(i * 0.22) * 26).toFixed(2) };
  }));
  const last = $derived(curve[curve.length - 1]);

  $effect(() => {
    const host = chartEl;
    if (!host) return;
    const pts = curve;
    const chart: IChartApi = createChart(host, {
      width: Math.max(260, Math.floor(host.clientWidth)), height: 264,
      layout: { background: { type: ColorType.Solid, color: 'rgb(252,250,246)' }, textColor: 'rgb(26,33,44)', fontSize: 12 },
      grid: { vertLines: { color: 'rgb(225,220,211)' }, horzLines: { color: 'rgb(225,220,211)' } },
      rightPriceScale: { borderColor: 'rgb(198,192,182)' }
    });
    const spot: ISeriesApi<'Area'> = chart.addSeries(AreaSeries, { lineColor: 'rgb(164,72,34)', topColor: 'rgba(164,72,34,0.32)', bottomColor: 'rgba(164,72,34,0.06)', lineWidth: 2 });
    const fwd: ISeriesApi<'Line'> = chart.addSeries(LineSeries, { color: 'rgb(39,76,118)', lineWidth: 2, lineStyle: LineStyle.Dashed });
    spot.setData(pts.map((p) => ({ time: p.time, value: p.spot })));
    fwd.setData(pts.map((p) => ({ time: p.time, value: p.fwd })));
    chart.timeScale().fitContent();
    const ro = new ResizeObserver((e) => { const w = e[0]?.contentRect.width; if (w && w > 0) chart.applyOptions({ width: Math.floor(w) }); });
    ro.observe(host);
    return () => { ro.disconnect(); chart.remove(); };
  });
</script>

<main class="desk">
  <header class="mast">
    <div>
      <span class="eye">FUNDICIÓN VENTANAS · VALPARAÍSO</span>
      <h1>Refined Copper Forward Curve</h1>
      <p class="dek">Spot cathode settlement benchmarked against 3-month coastal forward basis.</p>
    </div>
    <div class="row" role="group" aria-label="Copper grade">
      {#each (['cathode', 'blister', 'feed'] as const) as k (k)}<button type="button" class={['btn', grade === k && 'on']} onclick={() => (grade = k)}>{GRADES[k].label}</button>{/each}
    </div>
  </header>

  <section class="box">
    <div class="bar">
      <div><h2>{spec.label} · {days}D ($/MT)</h2><span class="eye">SPOT ${last.spot.toFixed(2)} · 3M FWD ${last.fwd.toFixed(2)}</span></div>
      <div class="row" role="group" aria-label="Horizon">{#each ([14, 30, 60] as const) as h (h)}<button type="button" class={['btn sm', days === h && 'on']} onclick={() => (days = h)}>{h}D</button>{/each}</div>
    </div>
    <div class="chart" bind:this={chartEl}></div>
  </section>

  <section class="box">
    <h2>Warehouse Warrant Register</h2>
    <div class="x"><table>
      <thead><tr><th scope="col">Warrant</th><th scope="col">Quay</th><th scope="col">Tonnage</th><th scope="col">Basis</th></tr></thead>
      <tbody>{#each LOTS as l (l.code)}<tr class={[l.g === grade && 'hi']}><td class="m">{l.code}</td><td>{l.quay}</td><td class="m rt">{l.mt.toLocaleString()} MT</td><td class="m rt">+${l.b}/t</td></tr>{/each}</tbody>
    </table></div>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.984 0.004 82); --sf: oklch(0.996 0.002 82); --alt: oklch(0.952 0.008 78); --ink: oklch(0.155 0.012 248); --mut: oklch(0.36 0.014 248); --ln: oklch(0.82 0.01 80); --acc: oklch(0.46 0.14 38); --fd: 'Space Grotesk Variable', sans-serif; --fb: 'Rethink Sans Variable', sans-serif; --fm: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  .desk { max-width: 76rem; margin: 0 auto; padding: clamp(1rem, 3vw, 2rem); box-sizing: border-box; display: grid; gap: 0.9rem; }
  .mast, .bar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 0.6rem; }
  .mast { padding-bottom: 0.7rem; border-bottom: 2px solid var(--ink); }
  .bar { align-items: flex-start; margin-bottom: 0.58rem; }
  .eye { display: block; font: 600 0.72rem/1.2 var(--fm); letter-spacing: 0.08em; color: var(--mut); }
  h1 { margin: 0.2rem 0 0; font: 700 clamp(2rem, 3.2vw, 2.5rem)/1.06 var(--fd); }
  h2 { margin: 0 0 0.5rem; font: 700 1rem/1.2 var(--fd); }
  .bar h2 { margin: 0; }
  .dek { margin: 0.3rem 0 0; max-width: 42rem; font-size: 1rem; line-height: 1.5; color: var(--ink); }
  .row { display: flex; flex-wrap: wrap; gap: 0.34rem; }
  .box, .btn { border: 1px solid var(--ln); border-radius: 0px; background: var(--sf); color: var(--ink); }
  .box { min-width: 0; padding: 0.84rem 0.96rem; }
  .btn { padding: 0.4rem 0.7rem; font: 600 0.8rem/1 var(--fb); cursor: pointer; }
  .btn.sm { padding: 0.32rem 0.54rem; font: 600 0.74rem/1 var(--fm); }
  .btn.on { background: var(--acc); border-color: var(--acc); color: var(--sf); }
  .btn:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .chart { width: 100%; height: 264px; }
  .x { overflow-x: auto; max-width: 100%; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { padding: 0.48rem 0.56rem; text-align: left; border-bottom: 1px solid var(--ln); font-size: 0.85rem; white-space: nowrap; }
  th { font: 600 0.7rem/1 var(--fm); text-transform: uppercase; color: var(--mut); background: var(--alt); }
  tr.hi td { background: oklch(0.955 0.018 48); font-weight: 600; }
  .m { font-family: var(--fm); }
  .rt { text-align: right; }
</style>"""
    return _make_row("v9_lwc_v2_01_valparaiso_copper_curve", "T0", "enterprise_editorial", prompt, think, code)


# =============================================================================
# 2. Jurong Marine Bunker Fuel OHLC & Delivery Barge Ledger (T0, LWC Dark)
# =============================================================================
def build_02_jurong_bunker() -> dict[str, Any]:
    prompt = (
        "Design a dark-mode T0 marine bunker fuel trading desk for Pasir Panjang Bunkering Operations in Singapore "
        "using Svelte 5.60 and `lightweight-charts` v5 (`CandlestickSeries` combined with a lower `HistogramSeries` volume overlay). "
        "Style with deep night-desk OKLCH surfaces, emerald/coral candles, 2px edges, Archivo Variable headings, "
        "Plus Jakarta Sans Variable copy, and JetBrains Mono Variable numbers. Include fuel tabs, 20D/40D window toggles, "
        "and a sortable semantic tabular-nums barge ledger."
    )
    think = (
        "Dark T0 desk: `oklch(0.135 0.009 245)`, ice ink `oklch(0.955 0.006 235)`, jade/coral, 2px; "
        "Archivo Variable + Plus Jakarta Sans Variable + JetBrains Mono Variable; `CandlestickSeries` + `HistogramSeries` (`ColorType.Solid`, `import type`), sortable barge table, `ResizeObserver`, `chart.remove()`."
    )
    code = r"""<script lang="ts">
  import { CandlestickSeries, ColorType, createChart, HistogramSeries } from 'lightweight-charts';
  import type { IChartApi, ISeriesApi, Time } from 'lightweight-charts';

  type Fuel = 'vlsfo' | 'lsmgo' | 'hsfo';
  const FUELS = { vlsfo: { name: 'VLSFO', base: 618, sw: 14, v: 4800 }, lsmgo: { name: 'LSMGO', base: 742, sw: 17, v: 2950 }, hsfo: { name: 'HSFO', base: 486, sw: 11, v: 5400 } } as const;
  const BARGES = [
    { id: 'SG-204', name: 'MT Sentosa', f: 'vlsfo', mt: 1450, px: 624.5 },
    { id: 'SG-209', name: 'MT Jurong', f: 'lsmgo', mt: 820, px: 749.0 },
    { id: 'SG-215', name: 'MT Bukom', f: 'hsfo', mt: 2100, px: 489.2 }
  ] as const;

  let fuel = $state<Fuel>('vlsfo');
  let win = $state<20 | 40>(20);
  let sortBy = $state<'mt' | 'px'>('mt');
  let hostEl = $state<HTMLDivElement | null>(null);
  const spec = $derived(FUELS[fuel]);
  const bars = $derived.by(() => Array.from({ length: win }, (_, i) => {
    const o = spec.base + Math.sin(i * 0.41) * spec.sw + i * 0.35, mv = Math.cos(i * 0.78) * spec.sw * 0.6, c = o + mv;
    return { time: new Date(Date.UTC(2026, 9, 1 + i)).toISOString().slice(0, 10) as Time, open: +o.toFixed(1), high: +(Math.max(o, c) + 4.5).toFixed(1), low: +(Math.min(o, c) - 4).toFixed(1), close: +c.toFixed(1), vol: Math.round(spec.v + Math.abs(mv) * 145), up: c >= o };
  }));
  const ordered = $derived([...BARGES].sort((a, b) => b[sortBy] - a[sortBy]));

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    const rows = bars;
    const chart: IChartApi = createChart(host, {
      width: Math.max(260, Math.floor(host.clientWidth)), height: 264,
      layout: { background: { type: ColorType.Solid, color: 'rgb(20,24,32)' }, textColor: 'rgb(225,232,242)', fontSize: 12 },
      grid: { vertLines: { color: 'rgb(37,44,58)' }, horzLines: { color: 'rgb(37,44,58)' } }
    });
    const cs: ISeriesApi<'Candlestick'> = chart.addSeries(CandlestickSeries, { upColor: 'rgb(52,198,148)', downColor: 'rgb(228,96,82)', wickUpColor: 'rgb(52,198,148)', wickDownColor: 'rgb(228,96,82)', borderVisible: false });
    const vs: ISeriesApi<'Histogram'> = chart.addSeries(HistogramSeries, { priceFormat: { type: 'volume' }, priceScaleId: '' });
    vs.priceScale().applyOptions({ scaleMargins: { top: 0.74, bottom: 0 } });
    cs.setData(rows);
    vs.setData(rows.map((r) => ({ time: r.time, value: r.vol, color: r.up ? 'rgba(52,198,148,0.42)' : 'rgba(228,96,82,0.42)' })));
    chart.timeScale().fitContent();
    const ro = new ResizeObserver((e) => { const w = e[0]?.contentRect.width; if (w && w > 0) chart.applyOptions({ width: Math.floor(w) }); });
    ro.observe(host);
    return () => { ro.disconnect(); chart.remove(); };
  });
</script>

<main class="desk">
  <header class="top">
    <div><span class="k">PASIR PANJANG · SINGAPORE</span><h1>Marine Bunker OHLC</h1><p class="intro">Ex-wharf bunker fuel candles, volume, and barge receipts.</p></div>
    <div class="row" role="tablist" aria-label="Fuel">{#each (['vlsfo', 'lsmgo', 'hsfo'] as const) as f (f)}<button type="button" role="tab" aria-selected={fuel === f} class={['btn', fuel === f && 'on']} onclick={() => (fuel = f)}>{FUELS[f].name}</button>{/each}</div>
  </header>
  <section class="card">
    <div class="bar"><h2>{spec.name} · {win}D</h2><div class="row"><button type="button" class={['btn sm', win === 20 && 'on']} onclick={() => (win = 20)}>20D</button><button type="button" class={['btn sm', win === 40 && 'on']} onclick={() => (win = 40)}>40D</button></div></div>
    <div class="stage" bind:this={hostEl}></div>
  </section>
  <section class="card">
    <div class="bar"><h2>Barge Ledger</h2><div class="row"><button type="button" class={['btn sm', sortBy === 'mt' && 'on']} onclick={() => (sortBy = 'mt')}>MT</button><button type="button" class={['btn sm', sortBy === 'px' && 'on']} onclick={() => (sortBy = 'px')}>$/MT</button></div></div>
    <div class="tbl"><table><thead><tr><th scope="col">ID</th><th scope="col">Barge</th><th scope="col">MT</th><th scope="col">Settle</th></tr></thead><tbody>{#each ordered as r (r.id)}<tr class={[r.f === fuel && 'hi']}><td class="m">{r.id}</td><td>{r.name}</td><td class="m rt">{r.mt}</td><td class="m rt up">${r.px}</td></tr>{/each}</tbody></table></div>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.135 0.009 245); --sf: oklch(0.178 0.011 245); --alt: oklch(0.215 0.012 245); --ink: oklch(0.955 0.006 235); --mut: oklch(0.76 0.012 240); --ln: oklch(0.30 0.014 245); --up: oklch(0.76 0.16 160); --fd: 'Archivo Variable', sans-serif; --fb: 'Plus Jakarta Sans Variable', sans-serif; --fm: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  .desk { max-width: 76rem; margin: 0 auto; padding: clamp(1rem, 3vw, 2rem); box-sizing: border-box; display: grid; gap: 0.9rem; }
  .top, .bar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.6rem; }
  .top { padding-bottom: 0.7rem; border-bottom: 1px solid var(--ln); }
  .bar { margin-bottom: 0.54rem; }
  .k { font: 600 0.72rem/1.2 var(--fm); color: var(--up); }
  h1 { margin: 0.2rem 0 0; font: 700 clamp(2rem, 3.1vw, 2.5rem)/1.06 var(--fd); }
  h2 { margin: 0; font: 700 1rem/1.2 var(--fd); }
  .intro { margin: 0.3rem 0 0; font-size: 0.98rem; line-height: 1.5; }
  .row { display: flex; gap: 0.34rem; }
  .card, .btn { border: 1px solid var(--ln); border-radius: 2px; background: var(--sf); color: var(--ink); }
  .card { min-width: 0; padding: 0.84rem 0.96rem; }
  .btn { padding: 0.38rem 0.68rem; font: 600 0.78rem/1 var(--fb); cursor: pointer; }
  .btn.sm { font-family: var(--fm); font-size: 0.74rem; }
  .btn.on { background: var(--up); border-color: var(--up); color: var(--bg); }
  .btn:focus-visible { outline: 2px solid var(--up); outline-offset: 2px; }
  .stage { width: 100%; height: 264px; }
  .tbl { overflow-x: auto; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { padding: 0.46rem 0.54rem; text-align: left; border-bottom: 1px solid var(--ln); font-size: 0.85rem; }
  th { font: 600 0.7rem/1 var(--fm); color: var(--mut); background: var(--alt); }
  tr.hi td { background: oklch(0.205 0.022 165); }
  .m { font-family: var(--fm); }
  .rt { text-align: right; }
  .up { color: var(--up); }
</style>"""
    return _make_row("v9_lwc_v2_02_singapore_bunker_ohlc", "T0", "enterprise_editorial", prompt, think, code)


# =============================================================================
# 3. Salta Puna Lithium Brine Evaporation Pond Salinity Monitor (T0, LWC)
# =============================================================================
def build_03_salta_lithium() -> dict[str, Any]:
    prompt = (
        "Create a T0 industrial brine telemetry console for Planta Salar del Hombre Muerto in Salta "
        "using Svelte 5.60 and `lightweight-charts` v5 `BaselineSeries`. Plot Li+ brine concentration (mg/L) "
        "above and below a selectable harvest cutoff (680 / 720 / 760 mg/L) across evaporation circuits. "
        "Use daylight mineral-paper OKLCH tokens with brine-teal and terracotta accents, 1px hairline borders, "
        "Fraunces Variable display, Rethink Sans Variable body, JetBrains Mono Variable numbers, and a semantic pond table."
    )
    think = (
        "T0 broadsheet brine monitor: alabaster `oklch(0.976 0.009 74)`, umber ink `oklch(0.16 0.015 45)`, teal & terracotta accents, 1px rules; "
        "Fraunces Variable + Rethink Sans Variable + JetBrains Mono Variable; `BaselineSeries` (`ColorType.Solid`, `import type`), cutoff/circuit controls, tabular pond table, `ResizeObserver`, `chart.remove()`."
    )
    code = r"""<script lang="ts">
  import { BaselineSeries, ColorType, createChart } from 'lightweight-charts';
  import type { IChartApi, ISeriesApi, UTCTimestamp } from 'lightweight-charts';

  type Cid = 'alpha' | 'beta' | 'gamma';
  const CIRCUITS = {
    alpha: { title: 'Circuit Alpha', mean: 734, d: 58, r: 1.82 },
    beta: { title: 'Circuit Beta', mean: 706, d: 64, r: 2.04 },
    gamma: { title: 'Circuit Gamma', mean: 762, d: 49, r: 1.68 }
  } as const;
  const PONDS = [
    { cell: 'PN-01A', cid: 'alpha', ha: 48.5, li: 742, st: 'Harvest Ready' },
    { cell: 'PN-07B', cid: 'beta', ha: 61.4, li: 694, st: 'Halite Precip.' },
    { cell: 'PN-11C', cid: 'gamma', ha: 39.2, li: 776, st: 'Pumping Feed' }
  ] as const;

  let cid = $state<Cid>('alpha');
  let cutoff = $state<680 | 720 | 760>(720);
  let chartHost = $state<HTMLDivElement | null>(null);
  const cfg = $derived(CIRCUITS[cid]);
  const trace = $derived.by(() => Array.from({ length: 28 }, (_, i) => ({
    time: (1763510400 + i * 43200) as UTCTimestamp,
    value: +(cfg.mean + Math.sin(i * 0.46) * cfg.d + Math.cos(i * 0.21) * 18).toFixed(1)
  })));
  const above = $derived(trace.filter((p) => p.value >= cutoff).length);

  $effect(() => {
    const host = chartHost;
    if (!host) return;
    const pts = trace, price = cutoff;
    const chart: IChartApi = createChart(host, {
      width: Math.max(260, Math.floor(host.clientWidth)), height: 256,
      layout: { background: { type: ColorType.Solid, color: 'rgb(252,249,243)' }, textColor: 'rgb(34,28,22)', fontSize: 12 },
      grid: { vertLines: { color: 'rgb(227,220,207)' }, horzLines: { color: 'rgb(227,220,207)' } },
      timeScale: { timeVisible: true }
    });
    const series: ISeriesApi<'Baseline'> = chart.addSeries(BaselineSeries, {
      baseValue: { type: 'price', price },
      topLineColor: 'rgb(18,118,114)', topFillColor1: 'rgba(18,118,114,0.34)', topFillColor2: 'rgba(18,118,114,0.06)',
      bottomLineColor: 'rgb(176,74,42)', bottomFillColor1: 'rgba(176,74,42,0.06)', bottomFillColor2: 'rgba(176,74,42,0.34)', lineWidth: 2
    });
    series.setData(pts);
    chart.timeScale().fitContent();
    const ro = new ResizeObserver((e) => { const w = e[0]?.contentRect.width; if (w && w > 0) chart.applyOptions({ width: Math.floor(w) }); });
    ro.observe(host);
    return () => { ro.disconnect(); chart.remove(); };
  });
</script>

<main class="sheet">
  <header class="head">
    <div>
      <span class="k">SALAR DEL HOMBRE MUERTO · SALTA PUNA</span>
      <h1>Lithium Brine Concentration</h1>
      <p class="lead">Solar pond Li+ assay profile benchmarked against carbonate extraction cutoffs.</p>
    </div>
    <div class="seg" role="tablist" aria-label="Circuits">
      {#each (['alpha', 'beta', 'gamma'] as const) as id (id)}<button type="button" role="tab" aria-selected={cid === id} class={['btn', cid === id && 'on']} onclick={() => (cid = id)}>{id.toUpperCase()}</button>{/each}
    </div>
  </header>

  <section class="card">
    <div class="bar">
      <h2>{cfg.title} · Mg/Li {cfg.r} · {above}/{trace.length} ≥ {cutoff}</h2>
      <div class="seg">{#each ([680, 720, 760] as const) as lim (lim)}<button type="button" class={['btn sm', cutoff === lim && 'on']} onclick={() => (cutoff = lim)}>{lim}</button>{/each}</div>
    </div>
    <div class="slot" bind:this={chartHost}></div>
  </section>

  <section class="card">
    <h2>Evaporation Pond Register</h2>
    <div class="x"><table>
      <thead><tr><th scope="col">Cell</th><th scope="col">Area</th><th scope="col">Li+ Assay</th><th scope="col">Stage</th></tr></thead>
      <tbody>{#each PONDS as p (p.cell)}<tr class={[p.cid === cid && 'sel']}><td class="m">{p.cell}</td><td class="m rt">{p.ha} ha</td><td class={['m', 'rt', p.li >= cutoff ? 'tl' : 'tr']}>{p.li} mg/L</td><td>{p.st}</td></tr>{/each}</tbody>
    </table></div>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.976 0.009 74); --sf: oklch(0.994 0.004 74); --alt: oklch(0.944 0.014 72); --ink: oklch(0.16 0.015 45); --mut: oklch(0.37 0.018 48); --ln: oklch(0.81 0.016 70); --tl: oklch(0.44 0.12 185); --tr: oklch(0.50 0.16 32); --fd: 'Fraunces Variable', Georgia, serif; --fb: 'Rethink Sans Variable', sans-serif; --fm: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  .sheet { max-width: 76rem; margin: 0 auto; padding: clamp(1rem, 3vw, 2rem); box-sizing: border-box; display: grid; gap: 0.9rem; }
  .head, .bar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 0.65rem; }
  .head { padding-bottom: 0.72rem; border-bottom: 3px double var(--ink); }
  .bar { align-items: center; margin-bottom: 0.6rem; }
  .k { font: 600 0.72rem/1.2 var(--fm); letter-spacing: 0.08em; color: var(--mut); }
  h1 { margin: 0.2rem 0 0; font: 600 clamp(2rem, 3.3vw, 2.6rem)/1.06 var(--fd); }
  h2 { margin: 0 0 0.55rem; font: 600 1.02rem/1.2 var(--fd); }
  .bar h2 { margin: 0; }
  .lead { margin: 0.34rem 0 0; max-width: 42rem; font-size: 1rem; line-height: 1.5; color: var(--ink); }
  .seg { display: flex; flex-wrap: wrap; gap: 0.34rem; }
  .card, .btn { border: 1px solid var(--ln); border-radius: 1px; background: var(--sf); color: var(--ink); }
  .card { min-width: 0; padding: 0.85rem 0.98rem; }
  .btn { padding: 0.42rem 0.72rem; font: 600 0.78rem/1 var(--fm); cursor: pointer; }
  .btn.sm { padding: 0.34rem 0.56rem; font-size: 0.74rem; }
  .btn.on { background: var(--tl); border-color: var(--tl); color: var(--sf); }
  .btn:focus-visible { outline: 2px solid var(--tl); outline-offset: 2px; }
  .slot { width: 100%; height: 256px; }
  .x { overflow-x: auto; max-width: 100%; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { padding: 0.5rem 0.58rem; text-align: left; border-bottom: 1px solid var(--ln); font-size: 0.85rem; white-space: nowrap; }
  th { font: 600 0.7rem/1 var(--fm); text-transform: uppercase; color: var(--mut); background: var(--alt); }
  tr.sel td { background: oklch(0.95 0.018 184); font-weight: 600; }
  .m { font-family: var(--fm); }
  .rt { text-align: right; }
  .tl { color: var(--tl); font-weight: 700; }
  .tr { color: var(--tr); font-weight: 700; }
</style>"""
    return _make_row("v9_lwc_v2_03_salta_lithium_baseline", "T0", "enterprise_editorial", prompt, think, code)


# =============================================================================
# 4. Kaohsiung 3nm Lithography Fab Lot Throughput Console (T0, LWC Dark)
# =============================================================================
def build_04_kaohsiung_fab() -> dict[str, Any]:
    prompt = (
        "Build a dark-mode T0 semiconductor foundry throughput workspace for Kaohsiung Fab 18 Metrology "
        "in Svelte 5.60 and `lightweight-charts` v5 (`HistogramSeries` wafer-start bars paired with a `LineSeries` target curve). "
        "Use a left sidebar for lithography bay filters (`All Bays`, `EUV-A`, `EUV-B`, `DUV-C`), "
        "deep slate-cobalt OKLCH tokens, cyan-steel accents, 2px borders, Bricolage Grotesque Variable headings, "
        "Plus Jakarta Sans Variable text, JetBrains Mono Variable figures, and a semantic FOUP lot table."
    )
    think = (
        "Dark T0 fab console: slate-cobalt `oklch(0.13 0.014 252)`, chalk ink `oklch(0.95 0.008 240)`, cyan-steel `oklch(0.78 0.15 205)`, 2px borders; "
        "Bricolage Grotesque Variable + Plus Jakarta Sans Variable + JetBrains Mono Variable; sidebar filters drive `HistogramSeries` + `LineSeries` (`ColorType.Solid`, `import type`) & FOUP table; `ResizeObserver`, `chart.remove()`."
    )
    code = r"""<script lang="ts">
  import { ColorType, createChart, HistogramSeries, LineSeries } from 'lightweight-charts';
  import type { IChartApi, ISeriesApi, UTCTimestamp } from 'lightweight-charts';

  type Bay = 'all' | 'euv-a' | 'euv-b' | 'duv-c';
  const BAYS = [
    { id: 'all' as Bay, label: 'All Bays', takt: 168, k: 1.0 },
    { id: 'euv-a' as Bay, label: 'EUV-A', takt: 62, k: 0.37 },
    { id: 'euv-b' as Bay, label: 'EUV-B', takt: 58, k: 0.35 },
    { id: 'duv-c' as Bay, label: 'DUV-C', takt: 48, k: 0.28 }
  ] as const;
  const LOTS = [
    { lot: 'KH-3091', bay: 'euv-a', layer: 'M0-Cut', y: 96.4 },
    { lot: 'KH-3094', bay: 'euv-b', layer: 'Fin-Gate', y: 95.8 },
    { lot: 'KH-3098', bay: 'duv-c', layer: 'Via-4', y: 98.1 }
  ] as const;

  let bay = $state<Bay>('all');
  let mode = $state<'starts' | 'var'>('starts');
  let chartBox = $state<HTMLDivElement | null>(null);
  const cur = $derived(BAYS.find((b) => b.id === bay) ?? BAYS[0]);
  const rows = $derived(bay === 'all' ? LOTS : LOTS.filter((l) => l.bay === bay));

  $effect(() => {
    const host = chartBox;
    if (!host) return;
    const cfg = cur, m = mode;
    const chart: IChartApi = createChart(host, {
      width: Math.max(240, Math.floor(host.clientWidth)), height: 252,
      layout: { background: { type: ColorType.Solid, color: 'rgb(18,23,33)' }, textColor: 'rgb(228,235,246)', fontSize: 12 },
      grid: { vertLines: { color: 'rgb(36,44,62)' }, horzLines: { color: 'rgb(36,44,62)' } },
      timeScale: { timeVisible: true }
    });
    const hist: ISeriesApi<'Histogram'> = chart.addSeries(HistogramSeries, {});
    const line: ISeriesApi<'Line'> = chart.addSeries(LineSeries, { color: 'rgb(234,186,78)', lineWidth: 2 });
    const raw = Array.from({ length: 24 }, (_, hr) => {
      const act = Math.round((166 + Math.sin((hr - 3) * 0.42) * 18) * cfg.k);
      return { time: (1764028800 + hr * 3600) as UTCTimestamp, act, d: act - cfg.takt };
    });
    hist.setData(raw.map((r) => ({ time: r.time, value: m === 'starts' ? r.act : r.d, color: r.d >= 0 ? 'rgb(86,194,224)' : 'rgb(230,148,66)' })));
    line.setData(raw.map((r) => ({ time: r.time, value: m === 'starts' ? cfg.takt : 0 })));
    chart.timeScale().fitContent();
    const ro = new ResizeObserver((e) => { const w = e[0]?.contentRect.width; if (w && w > 0) chart.applyOptions({ width: Math.floor(w) }); });
    ro.observe(host);
    return () => { ro.disconnect(); chart.remove(); };
  });
</script>

<main class="shell">
  <aside class="side" aria-label="Bay controls">
    <span class="eye">KAOHSIUNG FAB 18</span>
    <h1>3nm Fab Throughput</h1>
    <p class="desc">Hourly EUV and DUV wafer-start cadence vs shift takt.</p>
    <div class="list" role="radiogroup" aria-label="Bay">
      {#each BAYS as b (b.id)}<button type="button" role="radio" aria-checked={bay === b.id} class={['bbtn', bay === b.id && 'on']} onclick={() => (bay = b.id)}><span>{b.label}</span><small>{b.takt}</small></button>{/each}
    </div>
  </aside>

  <section class="main">
    <div class="card">
      <div class="bar">
        <h2>{cur.label} · 24H {mode === 'starts' ? 'Starts' : 'Delta'}</h2>
        <div class="row"><button type="button" class={['mbtn', mode === 'starts' && 'on']} onclick={() => (mode = 'starts')}>Starts</button><button type="button" class={['mbtn', mode === 'var' && 'on']} onclick={() => (mode = 'var')}>Delta</button></div>
      </div>
      <div class="host" bind:this={chartBox}></div>
    </div>
    <div class="card">
      <h2>FOUP Queue</h2>
      <div class="x"><table>
        <thead><tr><th scope="col">Lot</th><th scope="col">Bay</th><th scope="col">Layer</th><th scope="col">Yield</th></tr></thead>
        <tbody>{#each rows as r (r.lot)}<tr><td class="m">{r.lot}</td><td class="m">{r.bay.toUpperCase()}</td><td>{r.layer}</td><td class="m rt cy">{r.y}%</td></tr>{/each}</tbody>
      </table></div>
    </div>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.13 0.014 252); --sf: oklch(0.178 0.016 252); --alt: oklch(0.215 0.018 252); --ink: oklch(0.95 0.008 240); --mut: oklch(0.76 0.015 242); --ln: oklch(0.30 0.02 250); --cy: oklch(0.78 0.15 205); --fd: 'Bricolage Grotesque Variable', sans-serif; --fb: 'Plus Jakarta Sans Variable', sans-serif; --fm: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  .shell { max-width: 76rem; margin: 0 auto; padding: clamp(1rem, 3vw, 2rem); box-sizing: border-box; display: grid; grid-template-columns: 16.5rem minmax(0, 1fr); gap: 0.9rem; align-items: start; }
  .side, .main { display: grid; gap: 0.75rem; min-width: 0; }
  .eye { font: 600 0.7rem/1.2 var(--fm); color: var(--cy); }
  h1 { margin: 0; font: 700 clamp(2rem, 3vw, 2.45rem)/1.05 var(--fd); }
  h2 { margin: 0 0 0.55rem; font: 700 1rem/1.2 var(--fd); }
  .bar h2 { margin: 0; }
  .desc { margin: 0; font-size: 0.96rem; line-height: 1.5; }
  .card, .bbtn, .mbtn { border: 1px solid var(--ln); border-radius: 2px; background: var(--sf); color: var(--ink); }
  .card { min-width: 0; padding: 0.84rem 0.96rem; }
  .list { display: grid; gap: 0.34rem; }
  .bbtn { width: 100%; padding: 0.48rem 0.66rem; display: flex; justify-content: space-between; cursor: pointer; font: 600 0.84rem/1.2 var(--fb); }
  .bbtn small { font-family: var(--fm); color: var(--mut); }
  .bbtn.on, .mbtn.on { background: var(--cy); border-color: var(--cy); color: var(--bg); }
  .bbtn.on small { color: var(--bg); }
  .bbtn:focus-visible, .mbtn:focus-visible { outline: 2px solid var(--cy); outline-offset: 2px; }
  .bar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.5rem; margin-bottom: 0.56rem; }
  .row { display: flex; gap: 0.32rem; }
  .mbtn { padding: 0.32rem 0.56rem; font: 600 0.74rem/1 var(--fm); cursor: pointer; }
  .host { width: 100%; height: 252px; }
  .x { overflow-x: auto; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { padding: 0.48rem 0.54rem; text-align: left; border-bottom: 1px solid var(--ln); font-size: 0.85rem; }
  th { font: 600 0.7rem/1 var(--fm); color: var(--mut); background: var(--alt); }
  .m { font-family: var(--fm); }
  .rt { text-align: right; }
  .cy { color: var(--cy); }
  @media (max-width: 58rem) { .shell { grid-template-columns: 1fr; } }
</style>"""
    return _make_row("v9_lwc_v2_04_kaohsiung_wafer_histogram", "T0", "enterprise_editorial", prompt, think, code)


# =============================================================================
# 5. Dublin Euro-Area Sovereign Curve & Auction Allocation Ledger (T0, LWC)
# =============================================================================
def build_05_dublin_sovereign() -> dict[str, Any]:
    prompt = (
        "Create a T0 fixed-income analytics broadsheet for Hibernia Debt Management Desk in Dublin "
        "in Svelte 5.60 and `lightweight-charts` v5. Plot simultaneous 2Y, 10Y, and 30Y sovereign yield curves "
        "(`AreaSeries` on 10Y plus toggleable `LineSeries` overlays for 2Y and 30Y) with 30D/90D/180D horizon selectors. "
        "Use daylight ivory-charcoal OKLCH tokens, 0px hairline borders, Newsreader Variable headings, Rethink Sans Variable body, "
        "JetBrains Mono Variable rates, and a semantic benchmark bond table."
    )
    think = (
        "T0 Swiss-ivory fixed-income desk: `oklch(0.986 0.003 95)`, ink `oklch(0.145 0.006 250)`, cobalt/emerald/vermilion curves, 0px rules; "
        "Newsreader Variable + Rethink Sans Variable + JetBrains Mono Variable; `AreaSeries` (10Y) + toggleable `LineSeries` (2Y/30Y), `ColorType.Solid`, `import type`, tabular auction table, `ResizeObserver`, `chart.remove()`."
    )
    code = r"""<script lang="ts">
  import { AreaSeries, ColorType, createChart, LineSeries } from 'lightweight-charts';
  import type { IChartApi, ISeriesApi, Time } from 'lightweight-charts';

  const BONDS = [
    { isin: 'IE00B4TV0D44', tenor: '2Y', yld: 2.38, cov: 2.84 },
    { isin: 'IE00BH3SQB22', tenor: '10Y', yld: 2.94, cov: 2.41 },
    { isin: 'IE00BFZRQ242', tenor: '30Y', yld: 3.42, cov: 2.18 }
  ] as const;

  let span = $state<30 | 90 | 180>(90);
  let show2Y = $state(true);
  let show30Y = $state(true);
  let chartNode = $state<HTMLDivElement | null>(null);

  const pts = $derived.by(() => Array.from({ length: span }, (_, i) => ({
    time: new Date(Date.UTC(2026, 4, 1 + i)).toISOString().slice(0, 10) as Time,
    y2: +(2.32 + Math.sin(i * 0.16) * 0.11).toFixed(3),
    y10: +(2.86 + Math.sin(i * 0.14) * 0.14 + i * 0.001).toFixed(3),
    y30: +(3.34 + Math.cos(i * 0.11) * 0.12 + i * 0.001).toFixed(3)
  })));
  const last = $derived(pts[pts.length - 1]);

  $effect(() => {
    const host = chartNode;
    if (!host) return;
    const data = pts, inc2 = show2Y, inc30 = show30Y;
    const chart: IChartApi = createChart(host, {
      width: Math.max(260, Math.floor(host.clientWidth)), height: 262,
      layout: { background: { type: ColorType.Solid, color: 'rgb(253,253,250)' }, textColor: 'rgb(22,26,34)', fontSize: 12 },
      grid: { vertLines: { color: 'rgb(228,226,219)' }, horzLines: { color: 'rgb(228,226,219)' } }
    });
    const s10: ISeriesApi<'Area'> = chart.addSeries(AreaSeries, { lineColor: 'rgb(29,78,168)', topColor: 'rgba(29,78,168,0.28)', bottomColor: 'rgba(29,78,168,0.05)', lineWidth: 2 });
    s10.setData(data.map((p) => ({ time: p.time, value: p.y10 })));
    if (inc2) { const s2: ISeriesApi<'Line'> = chart.addSeries(LineSeries, { color: 'rgb(24,122,82)', lineWidth: 2 }); s2.setData(data.map((p) => ({ time: p.time, value: p.y2 }))); }
    if (inc30) { const s30: ISeriesApi<'Line'> = chart.addSeries(LineSeries, { color: 'rgb(178,56,36)', lineWidth: 2 }); s30.setData(data.map((p) => ({ time: p.time, value: p.y30 }))); }
    chart.timeScale().fitContent();
    const ro = new ResizeObserver((e) => { const w = e[0]?.contentRect.width; if (w && w > 0) chart.applyOptions({ width: Math.floor(w) }); });
    ro.observe(host);
    return () => { ro.disconnect(); chart.remove(); };
  });
</script>

<main class="sheet">
  <header class="mast">
    <div>
      <span class="dt">HIBERNIA DEBT DESK · DUBLIN</span>
      <h1>Euro Sovereign Yield Curve</h1>
      <p class="deck">Sovereign benchmark yields, 2s10s slope (+{((last.y10 - last.y2) * 100).toFixed(1)} bps), and auction cover.</p>
    </div>
    <div class="row" role="group" aria-label="Window">{#each ([30, 90, 180] as const) as d (d)}<button type="button" class={['hbtn', span === d && 'on']} onclick={() => (span = d)}>{d}D</button>{/each}</div>
  </header>

  <section class="frame">
    <div class="bar">
      <h2>Yield Curves (%)</h2>
      <div class="row"><span class="chip core">10Y</span><button type="button" class={['chip', show2Y && 'c2']} onclick={() => (show2Y = !show2Y)}>2Y</button><button type="button" class={['chip', show30Y && 'c30']} onclick={() => (show30Y = !show30Y)}>30Y</button></div>
    </div>
    <div class="stage" bind:this={chartNode}></div>
  </section>

  <section class="frame">
    <h2>Auction Book</h2>
    <div class="x"><table><thead><tr><th scope="col">ISIN</th><th scope="col">Tenor</th><th scope="col">Yield</th><th scope="col">Cover</th></tr></thead><tbody>{#each BONDS as b (b.isin)}<tr><td class="m">{b.isin}</td><td>{b.tenor}</td><td class="m rt">{b.yld}%</td><td class="m rt">{b.cov}×</td></tr>{/each}</tbody></table></div>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.986 0.003 95); --sf: oklch(0.998 0.001 95); --alt: oklch(0.952 0.005 95); --ink: oklch(0.145 0.006 250); --mut: oklch(0.36 0.01 250); --ln: oklch(0.81 0.006 95); --c10: oklch(0.42 0.14 256); --c2: oklch(0.44 0.13 155); --c30: oklch(0.50 0.17 28); --fd: 'Newsreader Variable', Georgia, serif; --fb: 'Rethink Sans Variable', sans-serif; --fm: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  .sheet { max-width: 76rem; margin: 0 auto; padding: clamp(1rem, 3vw, 2rem); box-sizing: border-box; display: grid; gap: 0.9rem; }
  .mast, .bar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 0.6rem; }
  .mast { padding-bottom: 0.7rem; border-bottom: 2px solid var(--ink); }
  .bar { align-items: center; margin-bottom: 0.56rem; }
  .dt { display: block; font: 600 0.72rem/1.2 var(--fm); color: var(--mut); }
  h1 { margin: 0.2rem 0 0; font: 600 clamp(2.15rem, 3.5vw, 2.75rem)/1.04 var(--fd); }
  h2 { margin: 0 0 0.52rem; font: 600 1.04rem/1.2 var(--fd); }
  .bar h2 { margin: 0; }
  .deck { margin: 0.3rem 0 0; font-size: 1rem; line-height: 1.5; color: var(--ink); }
  .frame, .chip, .hbtn { border: 1px solid var(--ln); border-radius: 0px; background: var(--sf); color: var(--ink); }
  .frame { min-width: 0; padding: 0.84rem 0.96rem; }
  .row { display: flex; flex-wrap: wrap; gap: 0.32rem; }
  .chip, .hbtn { padding: 0.36rem 0.6rem; font: 600 0.75rem/1 var(--fm); cursor: pointer; }
  .chip.core { background: var(--c10); border-color: var(--c10); color: var(--sf); }
  .chip.c2 { background: var(--c2); border-color: var(--c2); color: var(--sf); }
  .chip.c30 { background: var(--c30); border-color: var(--c30); color: var(--sf); }
  .hbtn.on { background: var(--ink); border-color: var(--ink); color: var(--sf); }
  .chip:focus-visible, .hbtn:focus-visible { outline: 2px solid var(--c10); outline-offset: 2px; }
  .stage { width: 100%; height: 262px; }
  .x { overflow-x: auto; max-width: 100%; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { padding: 0.48rem 0.56rem; text-align: left; border-bottom: 1px solid var(--ln); font-size: 0.85rem; white-space: nowrap; }
  th { font: 600 0.7rem/1 var(--fm); text-transform: uppercase; color: var(--mut); background: var(--alt); }
  .m { font-family: var(--fm); }
  .rt { text-align: right; }
</style>"""
    return _make_row("v9_lwc_v2_05_dublin_sovereign_spread", "T0", "enterprise_editorial", prompt, think, code)


# =============================================================================
# 6. Nagoya 60Hz Battery Storage Frequency-Response Telemetry Desk (T0, LWC)
# =============================================================================
def build_06_nagoya_bess() -> dict[str, Any]:
    prompt = (
        "Build a T0 utility-scale battery storage telemetry console for Mikawa Bay BESS Dispatch in Nagoya "
        "using Svelte 5.60 and `lightweight-charts` v5 `AreaSeries` with upper and lower dashed reserve price lines. "
        "Provide daylight cool-concrete OKLCH tokens with signal indigo accents, 2px borders, Syne Variable "
        "display headings, Space Grotesk Variable copy, JetBrains Mono Variable metrics, substation and channel mode "
        "selectors (`Active Power MW` vs `State of Charge %`), and a semantic inverter rack table."
    )
    think = (
        "T0 cool-concrete BESS desk: `oklch(0.962 0.006 225)`, dark ink `oklch(0.16 0.016 248)`, indigo `oklch(0.44 0.15 262)`, 2px borders; "
        "Syne Variable + Space Grotesk Variable + JetBrains Mono Variable; `AreaSeries` (`ColorType.Solid`, `import type`) with ceiling/floor price lines, MW/SoC switcher, tabular rack matrix, `ResizeObserver`, `chart.remove()`."
    )
    code = r"""<script lang="ts">
  import { AreaSeries, ColorType, createChart, LineStyle } from 'lightweight-charts';
  import type { IChartApi, ISeriesApi, UTCTimestamp } from 'lightweight-charts';

  type SiteId = 'mikawa' | 'atsumi' | 'chita';
  const SITES = {
    mikawa: { name: 'Mikawa-1', hz: 60.02, mw: 120, soc: 74.6, base: 68 },
    atsumi: { name: 'Atsumi-4', hz: 59.98, mw: 90, soc: 62.1, base: 49 },
    chita: { name: 'Chita-2', hz: 60.01, mw: 150, soc: 81.3, base: 92 }
  } as const;
  const RACKS = [
    { id: 'INV-M01', site: 'mikawa' as SiteId, soc: 75.2, mw: 34.8 },
    { id: 'INV-A04', site: 'atsumi' as SiteId, soc: 62.1, mw: 49.2 },
    { id: 'INV-C01', site: 'chita' as SiteId, soc: 82.0, mw: 46.6 }
  ] as const;

  let siteId = $state<SiteId>('mikawa');
  let ch = $state<'mw' | 'soc'>('mw');
  let hostNode = $state<HTMLDivElement | null>(null);
  const site = $derived(SITES[siteId]);

  $effect(() => {
    const host = hostNode;
    if (!host) return;
    const st = site, isMw = ch === 'mw';
    const chart: IChartApi = createChart(host, {
      width: Math.max(260, Math.floor(host.clientWidth)), height: 256,
      layout: { background: { type: ColorType.Solid, color: 'rgb(248,250,252)' }, textColor: 'rgb(24,30,42)', fontSize: 12 },
      grid: { vertLines: { color: 'rgb(218,224,232)' }, horzLines: { color: 'rgb(218,224,232)' } },
      timeScale: { timeVisible: true }
    });
    const area: ISeriesApi<'Area'> = chart.addSeries(AreaSeries, {
      lineColor: isMw ? 'rgb(64,72,188)' : 'rgb(20,124,102)',
      topColor: isMw ? 'rgba(64,72,188,0.30)' : 'rgba(20,124,102,0.30)',
      bottomColor: isMw ? 'rgba(64,72,188,0.05)' : 'rgba(20,124,102,0.05)', lineWidth: 2
    });
    area.setData(Array.from({ length: 28 }, (_, i) => ({
      time: (1764460800 + i * 900) as UTCTimestamp,
      value: isMw ? +(st.base + Math.sin(i * 0.36) * 22).toFixed(1) : +(st.soc + Math.cos(i * 0.26) * 9).toFixed(1)
    })));
    area.createPriceLine({ price: isMw ? st.mw * 0.85 : 85, color: 'rgb(180,62,46)', lineWidth: 1, lineStyle: LineStyle.Dashed, axisLabelVisible: true, title: 'CAP' });
    area.createPriceLine({ price: isMw ? st.mw * 0.25 : 25, color: 'rgb(20,124,102)', lineWidth: 1, lineStyle: LineStyle.Dashed, axisLabelVisible: true, title: 'MIN' });
    chart.timeScale().fitContent();
    const ro = new ResizeObserver((e) => { const w = e[0]?.contentRect.width; if (w && w > 0) chart.applyOptions({ width: Math.floor(w) }); });
    ro.observe(host);
    return () => { ro.disconnect(); chart.remove(); };
  });
</script>

<main class="app">
  <header class="hdr">
    <div><span class="eye">CHUBU 60HZ · NAGOYA BESS</span><h1>Battery Frequency Desk</h1><p class="lead">Substation megawatt dispatch, state-of-charge envelopes, and reserve telemetry.</p></div>
    <div class="row" role="tablist" aria-label="Substations">{#each (['mikawa', 'atsumi', 'chita'] as const) as id (id)}<button type="button" role="tab" aria-selected={siteId === id} class={['btn', siteId === id && 'on']} onclick={() => (siteId = id)}>{SITES[id].name}</button>{/each}</div>
  </header>
  <section class="box">
    <div class="bar"><h2>{site.name} · {site.hz} Hz · SoC {site.soc}%</h2><div class="row"><button type="button" class={['btn sm', ch === 'mw' && 'on']} onclick={() => (ch = 'mw')}>MW</button><button type="button" class={['btn sm', ch === 'soc' && 'on']} onclick={() => (ch = 'soc')}>SoC %</button></div></div>
    <div class="stage" bind:this={hostNode}></div>
  </section>
  <section class="box">
    <h2>Inverter Racks</h2>
    <div class="x"><table><thead><tr><th scope="col">Rack</th><th scope="col">Site</th><th scope="col">SoC</th><th scope="col">MW</th></tr></thead><tbody>{#each RACKS as r (r.id)}<tr class={[r.site === siteId && 'on']}><td class="m">{r.id}</td><td>{SITES[r.site].name}</td><td class="m rt">{r.soc}%</td><td class="m rt">{r.mw}</td></tr>{/each}</tbody></table></div>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.962 0.006 225); --sf: oklch(0.994 0.002 225); --alt: oklch(0.932 0.009 225); --ink: oklch(0.16 0.016 248); --mut: oklch(0.36 0.018 248); --ln: oklch(0.80 0.012 228); --acc: oklch(0.44 0.15 262); --fd: 'Syne Variable', sans-serif; --fb: 'Space Grotesk Variable', sans-serif; --fm: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  .app { max-width: 76rem; margin: 0 auto; padding: clamp(1rem, 3vw, 2rem); box-sizing: border-box; display: grid; gap: 0.9rem; }
  .hdr, .bar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.6rem; }
  .hdr { padding-bottom: 0.72rem; border-bottom: 1px solid var(--ink); }
  .bar { margin-bottom: 0.58rem; }
  .eye { font: 600 0.72rem/1.2 var(--fm); color: var(--mut); }
  h1 { margin: 0.2rem 0 0; font: 700 clamp(2rem, 3.1vw, 2.5rem)/1.06 var(--fd); }
  h2 { margin: 0 0 0.54rem; font: 700 1rem/1.2 var(--fd); }
  .bar h2 { margin: 0; }
  .lead { margin: 0.32rem 0 0; font-size: 0.98rem; line-height: 1.5; color: var(--ink); }
  .row { display: flex; flex-wrap: wrap; gap: 0.34rem; }
  .box, .btn { border: 1px solid var(--ln); border-radius: 2px; background: var(--sf); color: var(--ink); }
  .box { min-width: 0; padding: 0.84rem 0.96rem; }
  .btn { padding: 0.38rem 0.68rem; font: 600 0.78rem/1 var(--fb); cursor: pointer; }
  .btn.sm { font-family: var(--fm); font-size: 0.74rem; }
  .btn.on { background: var(--acc); border-color: var(--acc); color: var(--sf); }
  .btn:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
  .stage { width: 100%; height: 256px; }
  .x { overflow-x: auto; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { padding: 0.48rem 0.56rem; text-align: left; border-bottom: 1px solid var(--ln); font-size: 0.85rem; }
  th { font: 600 0.7rem/1 var(--fm); color: var(--mut); background: var(--alt); }
  tr.on td { background: oklch(0.935 0.022 260); font-weight: 600; }
  .m { font-family: var(--fm); }
  .rt { text-align: right; }
</style>"""
    return _make_row("v9_lwc_v2_06_nagoya_grid_frequency", "T0", "enterprise_editorial", prompt, think, code)


# =============================================================================
# 7. Lyon Silk Jacquard Punch-Card Weave Studio (T2, Pure-RAF 2D Canvas)
# =============================================================================
def build_07_lyon_jacquard() -> dict[str, Any]:
    prompt = (
        "Build a T2 interactive silk Jacquard weave draft studio for Maison Croix-Rousse in Lyon using Svelte 5.60 "
        "and a live 2D Canvas driven by `requestAnimationFrame`. Use warm silk-ivory OKLCH tokens, cochineal vermilion "
        "and Lyon indigo thread accents, 0px borders, Cormorant Garamond display typography, Rethink Sans Variable copy, "
        "and JetBrains Mono Variable specs. Include weave presets (Twill, Damask, Herringbone, Basket), "
        "shuttle tempo and warp density sliders, pointer crosshair, clean `$effect` RAF teardown, and `prefers-reduced-motion` static framing."
    )
    think = (
        "T2 textile studio: silk paper `oklch(0.962 0.011 84)`, ink `oklch(0.155 0.012 40)`, vermilion & indigo, 0px rules; "
        "Cormorant Garamond + Rethink Sans Variable + JetBrains Mono Variable; 2D Canvas RAF weave draft with pointer reticle, reduced-motion static proof, `cancelAnimationFrame` & `ro.disconnect()`."
    )
    code = r"""<script lang="ts">
  type Weave = 'twill' | 'damask' | 'herring' | 'basket';
  const WEAVES = [
    { id: 'twill' as Weave, name: 'Twill 3/1', p: 84 },
    { id: 'damask' as Weave, name: 'Damask', p: 112 },
    { id: 'herring' as Weave, name: 'Herringbone', p: 96 },
    { id: 'basket' as Weave, name: 'Basket 2/2', p: 72 }
  ] as const;

  let weave = $state<Weave>('twill');
  let density = $state(18);
  let tempo = $state(1.15);
  let hostEl = $state<HTMLDivElement | null>(null);
  let canvasEl = $state<HTMLCanvasElement | null>(null);
  const cur = $derived(WEAVES.find((w) => w.id === weave) ?? WEAVES[0]);

  function warpUp(c: number, r: number, k: Weave): boolean {
    if (k === 'twill') return (c + r) % 4 !== 0;
    if (k === 'basket') return ((c >> 1) + (r >> 1)) % 2 === 0;
    if (k === 'herring') return (((Math.floor(c / 6) & 1) ? c - r + 96 : c + r) % 4) < 2;
    return (c * 2 + r * 3) % 5 < 2;
  }

  $effect(() => {
    const host = hostEl, canvas = canvasEl, ctx = canvas?.getContext('2d');
    if (!host || !canvas || !ctx) return;
    const kind = weave, cols = density, spd = tempo;
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)');
    let w = 320, h = 320, dpr = 1, pu = 0.5, pv = 0.5;
    const onMove = (ev: PointerEvent): void => { const r = host.getBoundingClientRect(); pu = (ev.clientX - r.left) / Math.max(1, r.width); pv = (ev.clientY - r.top) / Math.max(1, r.height); };
    host.addEventListener('pointermove', onMove);
    const sync = (): void => { w = Math.max(300, host.clientWidth); h = Math.max(300, host.clientHeight); dpr = Math.min(window.devicePixelRatio || 1, 2); canvas.width = Math.floor(w * dpr); canvas.height = Math.floor(h * dpr); };
    const draw = (t: number): void => {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.fillStyle = 'rgb(244,240,231)'; ctx.fillRect(0, 0, w, h);
      const cell = Math.max(16, Math.floor(w / cols)), rows = Math.ceil(h / cell) + 1;
      const sy = (t * 28) % cell, sh = Math.floor(((t * 1.45) % 1) * rows);
      for (let r = -1; r < rows; r++) {
        const y = r * cell + sy, ir = ((r - Math.floor((t * 28) / cell)) % 64 + 64) % 64;
        for (let c = 0; c <= cols; c++) {
          ctx.fillStyle = warpUp(c, ir, kind) ? (Math.abs(r - sh) <= 1 ? 'rgb(186,56,36)' : 'rgb(36,54,114)') : 'rgb(228,220,206)';
          ctx.fillRect(c * cell + 2, y + 2, cell - 4, cell - 4);
        }
      }
      ctx.fillStyle = 'rgba(186,56,36,0.24)'; ctx.fillRect(0, ((sh * cell + sy) % h) - 4, w, cell + 8);
      ctx.strokeStyle = 'rgb(24,20,18)'; ctx.strokeRect(pu * w - cell * 0.7, pv * h - cell * 0.7, cell * 1.4, cell * 1.4);
    };
    sync();
    const ro = new ResizeObserver(() => { sync(); if (mq.matches) draw(0.42); });
    ro.observe(host);
    if (mq.matches) { draw(0.42); return () => { ro.disconnect(); host.removeEventListener('pointermove', onMove); }; }
    let alive = true, rafId = 0, ph = 0.25, prev = performance.now();
    const tick = (now: number): void => { if (!alive) return; ph += Math.min(0.05, (now - prev) / 1000) * spd; prev = now; draw(ph); rafId = requestAnimationFrame(tick); };
    rafId = requestAnimationFrame(tick);
    return () => { alive = false; cancelAnimationFrame(rafId); ro.disconnect(); host.removeEventListener('pointermove', onMove); };
  });
</script>

<main class="atelier">
  <section class="stage">
    <div class="bar"><span class="m">CROIX-ROUSSE · LYON</span><span class="m">{cur.p} PICKS</span></div>
    <div class="cwrap" bind:this={hostEl}><canvas bind:this={canvasEl}></canvas></div>
  </section>
  <aside class="rail">
    <span class="eye">JACQUARD STUDIO</span>
    <h1>Silk Jacquard Draft</h1>
    <p class="lead">Warp-and-weft brocade draft modeled on Croix-Rousse punched cards.</p>
    <div class="g2" role="tablist" aria-label="Weaves">{#each WEAVES as w (w.id)}<button type="button" role="tab" aria-selected={weave === w.id} class={['wbtn', weave === w.id && 'on']} onclick={() => (weave = w.id)}>{w.name}</button>{/each}</div>
    <label class="box"><span class="sr"><span>Warp Ends</span><strong>{density}</strong></span><input type="range" min="12" max="26" step="2" bind:value={density} /></label>
    <label class="box"><span class="sr"><span>Tempo</span><strong>{tempo.toFixed(2)}×</strong></span><input type="range" min="0.5" max="2.4" step="0.05" bind:value={tempo} /></label>
  </aside>
</main>

<style>
  :global(:root) { --bg: oklch(0.962 0.011 84); --sf: oklch(0.99 0.006 84); --ink: oklch(0.155 0.012 40); --mut: oklch(0.36 0.015 44); --ln: oklch(0.76 0.018 78); --v: oklch(0.50 0.19 25); --ind: oklch(0.36 0.11 262); --fd: 'Cormorant Garamond', Georgia, serif; --fb: 'Rethink Sans Variable', sans-serif; --fm: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  .atelier { max-width: 76rem; margin: 0 auto; min-height: 100svh; padding: clamp(1rem, 3vw, 2rem); box-sizing: border-box; display: grid; grid-template-columns: 1.25fr 0.85fr; gap: 1.3rem; align-items: center; }
  .stage, .wbtn, .box { border: 1px solid var(--ln); border-radius: 0px; background: var(--sf); color: var(--ink); }
  .stage { min-width: 0; display: grid; }
  .bar { display: flex; justify-content: space-between; padding: 0.5rem 0.72rem; border-bottom: 1px solid var(--ln); }
  .m, .eye { font: 600 0.72rem/1.2 var(--fm); color: var(--mut); }
  .eye { color: var(--v); }
  .cwrap { position: relative; width: 100%; height: 26rem; overflow: hidden; }
  canvas { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
  .rail { display: grid; gap: 0.72rem; min-width: 0; }
  h1 { margin: 0; font: 600 clamp(2.8rem, 4.6vw, 3.8rem)/0.96 var(--fd); }
  .lead { margin: 0; font-size: 1rem; line-height: 1.54; color: var(--ink); }
  .g2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.38rem; }
  .wbtn { padding: 0.5rem; font: 600 0.78rem/1 var(--fm); cursor: pointer; }
  .wbtn.on { background: var(--ind); border-color: var(--ind); color: var(--sf); }
  .wbtn:focus-visible, input:focus-visible { outline: 2px solid var(--v); outline-offset: 2px; }
  .box { padding: 0.62rem 0.72rem; display: grid; gap: 0.34rem; }
  .sr { display: flex; justify-content: space-between; font: 600 0.78rem/1 var(--fm); }
  input[type='range'] { width: 100%; accent-color: var(--v); }
  @media (max-width: 56rem) { .atelier { grid-template-columns: 1fr; } .cwrap { height: 20rem; } }
  @media (prefers-reduced-motion: reduce) { * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; } }
</style>"""
    return _make_row("v9_raf_v2_01_lyon_jacquard_loom", "T2", "motion_webgl", prompt, think, code)


# =============================================================================
# 8. Leipzig Letterpress Kinetic Specimen & Leading Calibrator (T1, SVG RAF Dark)
# =============================================================================
def build_08_leipzig_letterpress() -> dict[str, Any]:
    prompt = (
        "Create a dark-mode T1 kinetic letterpress specimen & leading calibrator for Offizin Plagwitz in Leipzig "
        "in Svelte 5.60 with an animated inline `<svg>` driven by `requestAnimationFrame`. Use darkroom charcoal and "
        "signal vermilion OKLCH tokens, 0px hairlines, Fraunces Variable display typography, Rethink Sans Variable body, "
        "and JetBrains Mono Variable measurements. Provide foundry cut presets, leading and ink-impression sliders, "
        "pointer registration tracking, clean `$effect` RAF cancellation, and `prefers-reduced-motion` settled proof."
    )
    think = (
        "T1 darkroom studio: charcoal `oklch(0.125 0.006 25)`, cream ink `oklch(0.95 0.008 70)`, vermilion `oklch(0.62 0.23 26)`, 0px rules; "
        "Fraunces Variable + Rethink Sans Variable + JetBrains Mono Variable; RAF `<svg>` ink-roller & slug proof with pointer line, reduced-motion static proof, clean RAF cancel."
    )
    code = r"""<script lang="ts">
  const CUTS = [
    { id: 'antiqua', name: 'Antiqua 18pt', pica: '18 / 22 pt', lead: 22, ink: 74 },
    { id: 'plakat', name: 'Plakat 36pt', pica: '36 / 38 pt', lead: 34, ink: 88 },
    { id: 'bleisatz', name: 'Bleisatz 12pt', pica: '12 / 16 pt', lead: 16, ink: 62 }
  ] as const;

  let cut = $state('antiqua');
  let leading = $state(22);
  let inkLoad = $state(74);
  let phase = $state(0.5);
  let ptrX = $state(420);

  const spec = $derived(CUTS.find((c) => c.id === cut) ?? CUTS[0]);
  const rollerX = $derived((Math.sin(phase * 0.72) * 0.42 + 0.5) * 680 + 40);
  const bars = $derived.by(() => Array.from({ length: 7 }, (_, i) => ({
    id: i, y: Math.min(316, 48 + i * (leading * 1.48)),
    w: 220 + (Math.sin(phase * 1.15 + i * 0.82) * 0.5 + 0.5) * 390,
    h: 8 + (inkLoad / 100) * 14, acc: i === 2 || i === 5
  })));

  function track(ev: PointerEvent): void {
    const r = (ev.currentTarget as SVGSVGElement).getBoundingClientRect();
    ptrX = Math.max(40, Math.min(800, ((ev.clientX - r.left) / Math.max(1, r.width)) * 840));
  }

  $effect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { phase = 0.85; return; }
    let alive = true, rafId = 0, prev = performance.now();
    const tick = (now: number): void => {
      if (!alive) return;
      phase += Math.min(0.05, (now - prev) / 1000) * 1.15;
      prev = now; rafId = requestAnimationFrame(tick);
    };
    rafId = requestAnimationFrame(tick);
    return () => { alive = false; cancelAnimationFrame(rafId); };
  });
</script>

<main class="press">
  <header class="mast">
    <div class="copy">
      <span class="eye">OFFIZIN PLAGWITZ · LEIPZIG BLEISATZ</span>
      <h1>Letterpress Specimen Bench</h1>
      <p class="lead">Kinetic hot-metal slug leading study and ink-roller proof sheet for rotary broadsheets.</p>
    </div>
    <div class="tabs" role="tablist" aria-label="Foundry cuts">
      {#each CUTS as c (c.id)}<button type="button" role="tab" aria-selected={cut === c.id} class={['cbtn', cut === c.id && 'on']} onclick={() => { cut = c.id; leading = c.lead; inkLoad = c.ink; }}>{c.name}</button>{/each}
    </div>
  </header>

  <section class="frame proof" aria-label="Animated proof">
    <div class="meta"><span>{spec.name}</span><span>{spec.pica}</span><span>{Math.round(rollerX)} mm</span></div>
    <svg class="sheet" viewBox="0 0 840 360" role="img" aria-label="Kinetic letterpress proof" onpointermove={track}>
      <rect width="840" height="360" fill="var(--plate)" />
      <rect x={rollerX - 78} y="0" width="156" height="360" fill="var(--vs)" />
      <line x1={rollerX} y1="0" x2={rollerX} y2="360" stroke="var(--v)" stroke-width="2" />
      <line x1={ptrX} y1="12" x2={ptrX} y2="348" stroke="var(--ln)" stroke-dasharray="5 5" />
      {#each bars as b (b.id)}
        <rect x="44" y={b.y} width={b.w} height={b.h} fill={b.acc ? 'var(--v)' : 'var(--ink)'} />
      {/each}
      <g transform={`translate(768 62) rotate(${((phase * 48) % 360).toFixed(1)})`}>
        <circle r="24" fill="none" stroke="var(--v)" stroke-width="2" />
        <line x1="-30" y1="0" x2="30" y2="0" stroke="var(--ink)" stroke-width="1.5" />
        <line x1="0" y1="-30" x2="0" y2="30" stroke="var(--ink)" stroke-width="1.5" />
      </g>
    </svg>
  </section>

  <section class="deck">
    <label class="frame ctrl"><span class="row"><span>Leading</span><strong>{leading} pt</strong></span><input type="range" min="14" max="36" step="1" bind:value={leading} /></label>
    <label class="frame ctrl"><span class="row"><span>Ink Load</span><strong>{inkLoad}%</strong></span><input type="range" min="40" max="100" step="2" bind:value={inkLoad} /></label>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.125 0.006 25); --sf: oklch(0.17 0.008 25); --plate: oklch(0.105 0.006 25); --ink: oklch(0.95 0.008 70); --mut: oklch(0.76 0.01 64); --ln: oklch(0.30 0.01 30); --v: oklch(0.62 0.23 26); --vs: oklch(0.62 0.23 26 / 0.22); --fd: 'Fraunces Variable', Georgia, serif; --fb: 'Rethink Sans Variable', sans-serif; --fm: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  .press { max-width: 76rem; margin: 0 auto; padding: clamp(1rem, 3vw, 2rem); box-sizing: border-box; display: grid; gap: 0.9rem; }
  .mast { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 0.8rem; padding-bottom: 0.7rem; border-bottom: 1px solid var(--ln); }
  .copy { max-width: 44rem; display: grid; gap: 0.28rem; }
  .eye { font: 600 0.72rem/1.2 var(--fm); letter-spacing: 0.08em; color: var(--v); }
  h1 { margin: 0; font: 600 clamp(2.5rem, 4.2vw, 3.45rem)/1.02 var(--fd); }
  .lead { margin: 0; font-size: 1rem; line-height: 1.54; color: var(--ink); }
  .tabs { display: flex; flex-wrap: wrap; gap: 0.34rem; }
  .frame, .cbtn { border: 1px solid var(--ln); border-radius: 0px; background: var(--sf); color: var(--ink); }
  .cbtn { padding: 0.42rem 0.7rem; font: 600 0.78rem/1 var(--fm); cursor: pointer; }
  .cbtn.on { background: var(--v); border-color: var(--v); color: var(--bg); }
  .cbtn:focus-visible, input:focus-visible { outline: 2px solid var(--v); outline-offset: 2px; }
  .proof { min-width: 0; overflow: hidden; }
  .meta { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.6rem; padding: 0.5rem 0.8rem; border-bottom: 1px solid var(--ln); font: 600 0.74rem/1 var(--fm); font-variant-numeric: tabular-nums; color: var(--mut); }
  .sheet { width: 100%; height: auto; display: block; }
  .deck { display: grid; grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr)); gap: 0.72rem; }
  .ctrl { padding: 0.74rem 0.86rem; display: grid; gap: 0.38rem; }
  .row { display: flex; justify-content: space-between; font: 600 0.78rem/1 var(--fm); font-variant-numeric: tabular-nums; color: var(--mut); }
  .row strong { color: var(--ink); font: 700 0.94rem/1.2 var(--fm); font-variant-numeric: tabular-nums; }
  input[type='range'] { width: 100%; accent-color: var(--v); }
  @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; } }
</style>"""
    return _make_row("v9_raf_v2_02_leipzig_type_specimen", "T1", "motion_webgl", prompt, think, code)


# =============================================================================
# 9. Cremona Violin Soundboard Chladni Nodal Studio (T2, 2D Canvas RAF Dark)
# =============================================================================
def build_09_cremona_chladni() -> dict[str, Any]:
    prompt = (
        "Build a dark-mode T2 violin soundboard Chladni nodal acoustics studio for Bottega Torrazzo in Cremona "
        "using Svelte 5.60 and a 2D Canvas standing-wave solver driven by `requestAnimationFrame`. "
        "Style with walnut-espresso dark OKLCH tokens, burnished spruce-brass accents, 2px borders, Instrument Serif "
        "display headings, Plus Jakarta Sans Variable prose, and JetBrains Mono Variable specs. "
        "Add eigenmode presets (M2 X-Mode, M5 Ring, B1+ Body, Cross 718), bow excitation drive slider, pointer impulse, "
        "clean `$effect` RAF + `ResizeObserver` teardown, and `prefers-reduced-motion` static nodal diagram."
    )
    think = (
        "T2 dark luthier studio: walnut `oklch(0.14 0.016 52)`, parchment ink `oklch(0.95 0.014 78)`, brass `oklch(0.78 0.13 78)`, 2px rules; "
        "Instrument Serif + Plus Jakarta Sans Variable + JetBrains Mono Variable; 2D Canvas RAF Chladni solver with pointer impulse, reduced-motion static plate, `cancelAnimationFrame` & `ro.disconnect()`."
    )
    code = r"""<script lang="ts">
  const MODES = [
    { id: 'm2', label: 'M2 X-Mode', hz: 168, n: 2, m: 3 },
    { id: 'm5', label: 'M5 Ring', hz: 354, n: 3, m: 4 },
    { id: 'b1', label: 'B1+ Body', hz: 532, n: 4, m: 5 },
    { id: 'cr', label: 'Cross 718', hz: 718, n: 5, m: 2 }
  ] as const;

  let modeId = $state('m5');
  let drive = $state(1.3);
  let hostBox = $state<HTMLDivElement | null>(null);
  let canvasRef = $state<HTMLCanvasElement | null>(null);
  const active = $derived(MODES.find((m) => m.id === modeId) ?? MODES[1]);

  $effect(() => {
    const host = hostBox, canvas = canvasRef, ctx = canvas?.getContext('2d');
    if (!host || !canvas || !ctx) return;
    const { n, m } = active, gain = drive;
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)');
    let w = 320, h = 320, dpr = 1, bx = 0.5, by = 0.5;
    const onPtr = (ev: PointerEvent): void => { const r = host.getBoundingClientRect(); bx = (ev.clientX - r.left) / Math.max(1, r.width); by = (ev.clientY - r.top) / Math.max(1, r.height); };
    host.addEventListener('pointermove', onPtr);
    const grains = Array.from({ length: 240 }, (_, i) => ({ x: ((i * 73) % 100) / 100, y: ((i * 41 + 19) % 100) / 100 }));
    const sync = (): void => { w = Math.max(300, host.clientWidth); h = Math.max(300, host.clientHeight); dpr = Math.min(window.devicePixelRatio || 1, 2); canvas.width = Math.floor(w * dpr); canvas.height = Math.floor(h * dpr); };
    const paint = (t: number): void => {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.fillStyle = 'rgb(22,17,13)'; ctx.fillRect(0, 0, w, h);
      const cols = 30, rows = 20, cw = w / cols, ch = h / rows;
      for (let r = 0; r < rows; r++) {
        const v = (r + 0.5) / rows;
        for (let c = 0; c < cols; c++) {
          const u = (c + 0.5) / cols;
          const wv = Math.cos(n * 3.14 * u + t * 0.65) * Math.cos(m * 3.14 * v) - Math.cos(m * 3.14 * u) * Math.cos(n * 3.14 * v - t * 0.45);
          const lum = Math.min(1, Math.exp(-Math.abs(wv) * 3.8) * 0.85 + Math.exp(-Math.hypot(u - bx, v - by) * 5) * 0.25);
          ctx.fillStyle = `rgba(218,176,98,${(0.08 + lum * 0.52).toFixed(2)})`;
          ctx.fillRect(c * cw + 1, r * ch + 1, cw - 2, ch - 2);
        }
      }
      ctx.fillStyle = 'rgb(248,236,206)';
      for (const g of grains) {
        const gx = ((g.x + Math.sin(t * 0.9 + g.y * 9) * 0.018 * gain) % 1 + 1) % 1;
        const gy = ((g.y + Math.cos(t * 0.8 + g.x * 9) * 0.018 * gain) % 1 + 1) % 1;
        ctx.fillRect(gx * w - 1, gy * h - 1, 2.2, 2.2);
      }
    };
    sync();
    const ro = new ResizeObserver(() => { sync(); if (mq.matches) paint(0.6); });
    ro.observe(host);
    if (mq.matches) { paint(0.6); return () => { ro.disconnect(); host.removeEventListener('pointermove', onPtr); }; }
    let alive = true, rafId = 0, ph = 0.2, prev = performance.now();
    const step = (now: number): void => { if (!alive) return; ph += Math.min(0.05, (now - prev) / 1000) * gain; prev = now; paint(ph); rafId = requestAnimationFrame(step); };
    rafId = requestAnimationFrame(step);
    return () => { alive = false; cancelAnimationFrame(rafId); ro.disconnect(); host.removeEventListener('pointermove', onPtr); };
  });
</script>

<main class="bench">
  <aside class="rail">
    <span class="eye">BOTTEGA TORRAZZO · CREMONA</span>
    <h1>Soundboard Chladni Lab</h1>
    <p class="lead">Spruce plate eigenmode visualizer for tap-tone graduation and nodal balancing.</p>
    <div class="modes" role="tablist" aria-label="Modes">{#each MODES as item (item.id)}<button type="button" role="tab" aria-selected={modeId === item.id} class={['box mbtn', modeId === item.id && 'on']} onclick={() => (modeId = item.id)}><span>{item.label}</span><small>{item.hz} Hz</small></button>{/each}</div>
    <label class="box sbox"><span class="sr"><span>Bow Drive</span><strong>{drive.toFixed(2)}×</strong></span><input type="range" min="0.5" max="2.5" step="0.05" bind:value={drive} /></label>
  </aside>
  <section class="box stage" aria-label="Chladni plate">
    <div class="phead"><span class="m">MODE ({active.n},{active.m})</span><span class="m">{active.hz} HZ</span></div>
    <div class="phost" bind:this={hostBox}><canvas bind:this={canvasRef}></canvas></div>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.14 0.016 52); --sf: oklch(0.188 0.02 52); --ink: oklch(0.95 0.014 78); --mut: oklch(0.77 0.02 74); --ln: oklch(0.32 0.024 56); --br: oklch(0.78 0.13 78); --fd: 'Instrument Serif', Georgia, serif; --fb: 'Plus Jakarta Sans Variable', sans-serif; --fm: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  .bench { max-width: 76rem; margin: 0 auto; min-height: 100svh; padding: clamp(1rem, 3vw, 2rem); box-sizing: border-box; display: grid; grid-template-columns: 20rem minmax(0, 1fr); gap: 1.25rem; align-items: center; }
  .rail { display: grid; gap: 0.7rem; min-width: 0; }
  .eye, .m { font: 600 0.72rem/1.2 var(--fm); color: var(--mut); }
  .eye { color: var(--br); }
  h1 { margin: 0; font: 400 clamp(2.7rem, 4.4vw, 3.6rem)/0.98 var(--fd); }
  .lead { margin: 0; font-size: 1rem; line-height: 1.54; color: var(--ink); }
  .box { border: 1px solid var(--ln); border-radius: 2px; background: var(--sf); color: var(--ink); }
  .modes { display: grid; gap: 0.34rem; }
  .mbtn { width: 100%; padding: 0.48rem 0.66rem; display: flex; justify-content: space-between; font: 600 0.84rem/1.1 var(--fb); cursor: pointer; }
  .mbtn small { font-family: var(--fm); color: var(--mut); }
  .mbtn.on { background: var(--br); border-color: var(--br); color: var(--bg); }
  .mbtn.on small { color: var(--bg); }
  .mbtn:focus-visible, input:focus-visible { outline: 2px solid var(--br); outline-offset: 2px; }
  .sbox { padding: 0.6rem 0.7rem; display: grid; gap: 0.32rem; }
  .sr { display: flex; justify-content: space-between; font: 600 0.76rem/1 var(--fm); }
  input[type='range'] { width: 100%; accent-color: var(--br); }
  .stage { min-width: 0; display: grid; overflow: hidden; }
  .phead { display: flex; justify-content: space-between; padding: 0.5rem 0.76rem; border-bottom: 1px solid var(--ln); }
  .phost { position: relative; width: 100%; height: 25rem; overflow: hidden; }
  canvas { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
  @media (max-width: 58rem) { .bench { grid-template-columns: 1fr; } .phost { height: 20rem; } }
  @media (prefers-reduced-motion: reduce) { * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; } }
</style>"""
    return _make_row("v9_raf_v2_03_cremona_acoustics_plate", "T2", "motion_webgl", prompt, think, code)


# =============================================================================
# 10. Porto Cobalt Azulejo Glaze & Geometric Tessellation Studio (T1, SVG RAF)
# =============================================================================
def build_10_porto_azulejo() -> dict[str, Any]:
    prompt = (
        "Design a daylight T1 ceramic tile tessellation and glaze study for Oficina Miragaia in Porto using Svelte 5.60 "
        "and an interactive inline `<svg>` frieze animated via `requestAnimationFrame`. Use coastal limestone OKLCH tokens "
        "with tin-glaze cobalt and warm ochre accents, 1px borders, Unbounded Variable display typography, "
        "Rethink Sans Variable prose, and JetBrains Mono Variable kiln specs. Include motif presets (Estrela, Diamante, Corda Seca), "
        "sheen cadence control, pointer light tilt, clean `$effect` RAF teardown, and `prefers-reduced-motion` static frieze."
    )
    think = (
        "T1 daylight ceramic studio: limestone `oklch(0.972 0.008 92)`, cobalt ink `oklch(0.17 0.03 255)`, cobalt & ochre, 1px rules; "
        "Unbounded Variable + Rethink Sans Variable + JetBrains Mono Variable; RAF 4x3 `<svg>` frieze with pointer tilt, reduced-motion freeze, clean RAF cancel."
    )
    code = r"""<script lang="ts">
  const MOTIFS = [
    { id: 'estrela', label: 'Estrela', c: 1020, co: '2.4% CoO' },
    { id: 'diamante', label: 'Diamante', c: 1045, co: '3.1% CoO' },
    { id: 'corda', label: 'Corda Seca', c: 990, co: '1.9% CoO' }
  ] as const;

  let motif = $state('estrela');
  let pace = $state(1.0);
  let phase = $state(0.4);
  let tilt = $state(0);

  const spec = $derived(MOTIFS.find((m) => m.id === motif) ?? MOTIFS[0]);
  const tiles = $derived.by(() => Array.from({ length: 12 }, (_, idx) => {
    const r = Math.floor(idx / 4), c = idx % 4, off = r * 0.55 + c * 0.35;
    return { key: idx, cx: 110 + c * 200, cy: 86 + r * 144, deg: (phase * 36 + off * 40 + tilt * 18) % 360, sc: 0.78 + Math.sin(phase * 1.4 + off) * 0.14, alt: (r + c) % 2 === 0 };
  }));
  const sheenX = $derived(((phase * 140) % 1020) - 120);

  function onTilt(ev: PointerEvent): void {
    const r = (ev.currentTarget as SVGSVGElement).getBoundingClientRect();
    tilt = ((ev.clientX - r.left) / Math.max(1, r.width) - 0.5) * 2;
  }

  $effect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { phase = 0.65; return; }
    let alive = true, rafId = 0, prev = performance.now();
    const tick = (now: number): void => {
      if (!alive) return;
      phase += Math.min(0.05, (now - prev) / 1000) * pace;
      prev = now; rafId = requestAnimationFrame(tick);
    };
    rafId = requestAnimationFrame(tick);
    return () => { alive = false; cancelAnimationFrame(rafId); };
  });
</script>

<main class="studio">
  <header class="top">
    <div class="copy">
      <span class="eye">OFICINA MIRAGAIA · PORTO AZULEJARIA</span>
      <h1>Cobalt Azulejo Glaze Study</h1>
      <p class="lead">Tin-glazed stoneware tessellation frieze examining rosette symmetry and kiln-glaze sheen.</p>
    </div>
    <div class="tabs" role="tablist" aria-label="Tile motifs">
      {#each MOTIFS as m (m.id)}<button type="button" role="tab" aria-selected={motif === m.id} class={['tbtn', motif === m.id && 'on']} onclick={() => (motif = m.id)}>{m.label}</button>{/each}
    </div>
  </header>

  <section class="frame fbox" aria-label="Animated ceramic frieze">
    <svg class="frieze" viewBox="0 0 820 460" role="img" aria-label="Geometric cobalt and ochre ceramic tile frieze" onpointermove={onTilt}>
      <rect width="820" height="460" fill="var(--tile)" />
      {#each tiles as t (t.key)}
        <rect x={t.cx - 94} y={t.cy - 66} width="188" height="132" fill="none" stroke="var(--ln)" />
        <g transform={`translate(${t.cx} ${t.cy}) rotate(${t.deg.toFixed(1)}) scale(${t.sc.toFixed(2)})`}>
          {#if motif === 'estrela'}
            <polygon points="0,-52 16,-16 52,0 16,16 0,52 -16,16 -52,0 -16,-16" fill={t.alt ? 'var(--cob)' : 'var(--och)'} />
            <circle r="14" fill="var(--tile)" stroke="var(--ink)" stroke-width="2" />
          {:else if motif === 'diamante'}
            <rect x="-36" y="-36" width="72" height="72" fill={t.alt ? 'var(--cob)' : 'var(--cobs)'} stroke="var(--ink)" stroke-width="2" />
            <polygon points="0,-24 24,0 0,24 -24,0" fill="var(--och)" />
          {:else}
            <circle r="44" fill="none" stroke="var(--cob)" stroke-width="10" stroke-dasharray="28 14" />
            <rect x="-18" y="-18" width="36" height="36" fill="var(--och)" />
          {/if}
        </g>
      {/each}
      <polygon points={`${sheenX},0 ${sheenX + 110},0 ${sheenX + 10},460 ${sheenX - 100},460`} fill="var(--glz)" />
    </svg>
  </section>

  <section class="foot">
    <label class="frame card"><span class="row"><span>Sheen Cadence</span><strong>{pace.toFixed(2)}×</strong></span><input type="range" min="0.4" max="2.2" step="0.05" bind:value={pace} /></label>
    <div class="frame card"><span class="eye">KILN FIRING</span><strong class="val">{spec.c} °C · Bisque + Glaze</strong></div>
    <div class="frame card"><span class="eye">PIGMENT</span><strong class="val">{spec.co} · Tin Enamel</strong></div>
  </section>
</main>

<style>
  :global(:root) { --bg: oklch(0.972 0.008 92); --tile: oklch(0.992 0.004 92); --ink: oklch(0.17 0.03 255); --mut: oklch(0.36 0.035 255); --ln: oklch(0.80 0.018 245); --cob: oklch(0.43 0.17 258); --cobs: oklch(0.62 0.12 256); --och: oklch(0.56 0.16 68); --glz: oklch(0.43 0.17 258 / 0.16); --fd: 'Unbounded Variable', sans-serif; --fb: 'Rethink Sans Variable', sans-serif; --fm: 'JetBrains Mono Variable', monospace; }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  .studio { max-width: 76rem; margin: 0 auto; padding: clamp(1rem, 3vw, 2rem); box-sizing: border-box; display: grid; gap: 0.9rem; }
  .top { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 0.8rem; padding-bottom: 0.72rem; border-bottom: 2px solid var(--cob); }
  .copy { max-width: 44rem; display: grid; gap: 0.28rem; }
  .eye { font: 600 0.72rem/1.2 var(--fm); letter-spacing: 0.08em; color: var(--cob); }
  h1 { margin: 0; font: 700 clamp(2.35rem, 3.6vw, 3.05rem)/1.06 var(--fd); }
  .lead { margin: 0; font-size: 1rem; line-height: 1.54; color: var(--ink); }
  .tabs { display: flex; flex-wrap: wrap; gap: 0.34rem; }
  .frame, .tbtn { border: 1px solid var(--ln); border-radius: 1px; background: var(--tile); color: var(--ink); }
  .tbtn { padding: 0.42rem 0.74rem; font: 600 0.78rem/1 var(--fm); cursor: pointer; }
  .tbtn.on { background: var(--cob); border-color: var(--cob); color: var(--tile); }
  .tbtn:focus-visible, input:focus-visible { outline: 2px solid var(--cob); outline-offset: 2px; }
  .fbox { min-width: 0; overflow: hidden; }
  .frieze { width: 100%; height: auto; display: block; }
  .foot { display: grid; grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr)); gap: 0.72rem; }
  .card { padding: 0.74rem 0.86rem; display: grid; gap: 0.36rem; }
  .row { display: flex; justify-content: space-between; font: 600 0.78rem/1 var(--fm); font-variant-numeric: tabular-nums; color: var(--mut); }
  .row strong, .val { color: var(--ink); font: 700 0.94rem/1.2 var(--fm); font-variant-numeric: tabular-nums; }
  input[type='range'] { width: 100%; accent-color: var(--cob); }
  @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; } }
</style>"""
    return _make_row("v9_raf_v2_04_porto_azulejo_kiln", "T1", "motion_webgl", prompt, think, code)


def build_all_rows() -> list[dict[str, Any]]:
    return [
        build_01_valparaiso_copper(),
        build_02_jurong_bunker(),
        build_03_salta_lithium(),
        build_04_kaohsiung_fab(),
        build_05_dublin_sovereign(),
        build_06_nagoya_bess(),
        build_07_lyon_jacquard(),
        build_08_leipzig_letterpress(),
        build_09_cremona_chladni(),
        build_10_porto_azulejo(),
    ]


STYLE_BLOCK_RE = re.compile(r"<style\b[^>]*>(.*?)</style>", re.I | re.S)
HEX_COLOR_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b")
RADIUS_RE = re.compile(r"border-radius\s*:\s*([^;}\n]+)", re.I)


def _check_contract(row: dict[str, Any]) -> list[str]:
    errs: list[str] = []
    files = extract_files_from_row(row)
    code = files.get("src/App.svelte", "")
    if not code:
        return ["missing_src_app_svelte"]

    styles = "\n".join(STYLE_BLOCK_RE.findall(code))
    if HEX_COLOR_RE.search(styles):
        errs.append("hex_literal_in_style")
    if "oklch(" not in styles.lower():
        errs.append("missing_oklch_in_style")

    for m in RADIUS_RE.finditer(styles):
        raw = m.group(1).strip().lower()
        for tok in raw.split():
            if tok in {"0", "0px", "1px", "2px", "0rem", "0.0625rem", "0.125rem"}:
                continue
            errs.append(f"disallowed_border_radius:{tok}")

    if row["eval_bucket"] == "enterprise_editorial":
        if "ColorType.Solid" not in code:
            errs.append("missing_ColorType_Solid")
        if "import type {" not in code:
            errs.append("missing_import_type")
        if "<table" not in code.lower():
            errs.append("missing_semantic_table")
        if "tabular-nums" not in styles:
            errs.append("missing_tabular_nums")
        if "ResizeObserver" not in code or "chart.remove()" not in code:
            errs.append("missing_resize_or_chart_remove")
    else:
        if "requestAnimationFrame" not in code or "cancelAnimationFrame" not in code:
            errs.append("missing_raf_or_cancel")
        if "prefers-reduced-motion" not in code:
            errs.append("missing_reduced_motion")

    blob = json.dumps(row, ensure_ascii=False).lower()
    for city in FORBIDDEN_CITIES:
        if re.search(rf"\b{re.escape(city)}\b", blob):
            errs.append(f"forbidden_city:{city}")
    return errs


def _verify_worker(item: tuple[str, dict[str, str], str, str]) -> dict[str, Any]:
    rid, files, tier, bucket = item
    from visual_kinematics_verifier import verify_candidate

    res = verify_candidate(files, aesthetic_world="W24_cinema_film_grain_vermilion", motion_tier=tier)
    rt = res.get("runtime") or {}
    sc = res.get("static_checks") or {}
    hyg = res.get("hygiene") or {}

    extra_fails: list[str] = []
    if not sc.get("svelte_check", {}).get("ok"):
        extra_fails.append("svelte_check_not_ok")
    if not sc.get("oxlint", {}).get("ok"):
        extra_fails.append("oxlint_not_ok")
    if not sc.get("vite_build", {}).get("ok"):
        extra_fails.append("vite_build_not_ok")
    if hyg.get("violations"):
        extra_fails.append(f"hygiene_nonempty:{len(hyg['violations'])}")
    if rt.get("leaked_rafs_after_unmount", 0) != 0:
        extra_fails.append(f"leaked_rafs:{rt.get('leaked_rafs_after_unmount')}")

    apca_b = rt.get("apca_lc_body")
    if apca_b is None or apca_b < 68.0:
        extra_fails.append(f"apca_body_below_68:{apca_b}")
    min_ratio = 1.7 if tier == "T0" else 2.3
    ratio = rt.get("h1_body_ratio")
    if ratio is None or ratio < min_ratio:
        extra_fails.append(f"h1_ratio_below_{min_ratio}:{ratio}")

    if bucket == "enterprise_editorial":
        mnb = rt.get("min_canvas_non_blank")
        if mnb is None or mnb < 0.05:
            extra_fails.append(f"lwc_min_canvas_non_blank_below_0.05:{mnb}")
    else:
        dt = float(rt.get("delta_time") or 0.0)
        dp = float(rt.get("delta_pointer") or 0.0)
        if max(dt, dp) < 0.012:
            extra_fails.append(f"raf_motion_below_0.012:dt={dt:.4f},dp={dp:.4f}")
        rm = float(rt.get("reduced_motion_delta") or 0.0)
        if rm > 0.01:
            extra_fails.append(f"reduced_motion_delta_above_0.01:{rm:.4f}")

    all_fails = list(res.get("failure_reasons") or []) + extra_fails
    return {
        "id": rid,
        "tier": tier,
        "bucket": bucket,
        "passed": bool(res.get("passed")) and not extra_fails,
        "failure_reasons": all_fails,
        "hygiene_violations": hyg.get("violations") or [],
        "static_checks": sc,
        "leaked_rafs": rt.get("leaked_rafs_after_unmount", 0),
        "min_canvas_non_blank": rt.get("min_canvas_non_blank"),
        "min_canvas_host_coverage": rt.get("min_canvas_host_coverage"),
        "apca_body": apca_b,
        "apca_h1": rt.get("apca_lc_h1"),
        "h1_body_ratio": ratio,
        "delta_time": rt.get("delta_time", 0.0),
        "delta_pointer": rt.get("delta_pointer", 0.0),
        "reduced_motion_delta": rt.get("reduced_motion_delta", 0.0),
        "desktop_overflow": rt.get("desktop_overflow_px", 0),
        "mobile_overflow": rt.get("mobile_overflow_px", 0),
    }


def main() -> int:
    t0 = time.perf_counter()
    rows = build_all_rows()
    print(f"[pack_lwc_raf_v2] Authored {len(rows)} single-file TS7 apps (6x LWC T0 + 4x RAF T1/T2)", flush=True)

    # 1. Policy + strict contract checks
    for r in rows:
        p = check_v9_policy(r)
        if p:
            print("POLICY FAIL:", r["id"], p, flush=True)
            return 1
        c = _check_contract(r)
        if c:
            print("CONTRACT FAIL:", r["id"], c, flush=True)
            return 1
    print("[pack_lwc_raf_v2] Static policy & contract: 10/10 clean", flush=True)

    # 2. Pairwise 5-shingle alpha-renamed Jaccard (< 0.50 intra-pack) & cross-pack uniqueness
    sigs = [(r["id"], row_code_signature(r)) for r in rows]
    max_intra = 0.0
    max_pair = ("", "")
    for i in range(len(sigs)):
        for j in range(i + 1, len(sigs)):
            sim = shingle_jaccard(sigs[i][1], sigs[j][1])
            if sim > max_intra:
                max_intra = sim
                max_pair = (sigs[i][0], sigs[j][0])
    print(f"[pack_lwc_raf_v2] Max intra-pack 5-shingle Jaccard: {max_intra:.4f} ({max_pair[0]} vs {max_pair[1]})", flush=True)
    if max_intra >= 0.50:
        print(f"INTRA-PACK JACCARD >= 0.50: {max_intra:.4f} on {max_pair}", flush=True)
        return 1

    dedup, dstats = cluster_dedup_rows(rows, threshold=0.70, max_per_cluster=1)
    print(f"[pack_lwc_raf_v2] cluster_dedup_rows: {dstats}", flush=True)
    if len(dedup) != len(rows) or dstats["clone_ratio"] != 1.0:
        print("CLONE RATIO FAIL:", dstats, flush=True)
        return 1

    max_cross = 0.0
    max_cross_pair = ("", "")
    for ep in EXISTING_PACK_PATHS:
        if not ep.is_file():
            continue
        for ex in read_jsonl(ep):
            ex_sig = row_code_signature(ex)
            if not ex_sig:
                continue
            for rid, rsig in sigs:
                sim = shingle_jaccard(rsig, ex_sig)
                if sim > max_cross:
                    max_cross = sim
                    max_cross_pair = (rid, str(ex.get("id", ep.name)))
    print(f"[pack_lwc_raf_v2] Max cross-pack 5-shingle Jaccard: {max_cross:.4f} ({max_cross_pair[0]} vs {max_cross_pair[1]})", flush=True)
    if max_cross >= 0.65:
        print(f"CROSS-PACK CLONE RISK: {max_cross:.4f} on {max_cross_pair}", flush=True)
        return 1

    # 3. LeakageFirewall against all frozen benchmarks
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
        f"[pack_lwc_raf_v2] LeakageFirewall: passed={leak_rep['passed']} "
        f"leaks={len(leak_rep['leaks'])} entity_leaks={len(leak_rep['entity_leaks'])} "
        f"clones={len(leak_rep['clones'])} max_5gram={max_5g:.4f}",
        flush=True,
    )
    if not leak_rep["passed"] or leak_rep["leaks"] or leak_rep["entity_leaks"] or leak_rep["clones"] or max_5g >= 0.20:
        print("LEAKAGE FAIL:", json.dumps(leak_rep, indent=2), flush=True)
        return 1

    # 4. Exact Qwen3.8 supervised token count check (~1,800-2,700 target)
    from vlm_trajectory_format import encode_sft_example, load_qwen38_processor, verify_chat_template_pin

    verify_chat_template_pin(PROC_DIR)
    proc = load_qwen38_processor(PROC_DIR)
    tok_counts: list[tuple[str, int]] = []
    for r in rows:
        enc = encode_sft_example(proc, r, max_seq_len=16384, image_root=REPO_ROOT, require_nonempty_think=True)
        sup = int(enc["supervised_token_count"])
        tok_counts.append((r["id"], sup))
        print(f"  [TOK] {r['id']}: {sup} supervised tokens", flush=True)
    over = [(rid, s) for rid, s in tok_counts if s > 2700]
    if over:
        print("OVER-LENGTH (>2700):", over, flush=True)
        return 1
    print(
        f"[pack_lwc_raf_v2] Tokenization OK: min={min(s for _, s in tok_counts)} max={max(s for _, s in tok_counts)} <= 2700",
        flush=True,
    )

    # 5. Real @sveltejs/mcp svelte-autofixer (10/10 zero-issue clean)
    items = [
        {"id": r["id"], "filename": "App.svelte", "code": extract_files_from_row(r)["src/App.svelte"]}
        for r in rows
    ]
    in_p = Path("/tmp/v9_pack_lwc_raf_v2_af_in.json")
    out_p = Path("/tmp/v9_pack_lwc_raf_v2_af_out.json")
    in_p.write_text(json.dumps(items), encoding="utf-8")
    cp = subprocess.run(
        [NODE24, str(REPO_ROOT / "pipeline" / "v9" / "run_autofixer_batch.mjs"), str(in_p), str(out_p)],
        capture_output=True,
        text=True,
        timeout=180,
    )
    if cp.returncode != 0:
        print("AUTOFIXER ERR:", cp.stderr[-500:], flush=True)
        return 1
    af_rep = json.loads(out_p.read_text(encoding="utf-8"))
    in_p.unlink(missing_ok=True)
    out_p.unlink(missing_ok=True)
    bad_af = [x for x in af_rep.get("results", []) if x.get("issues_count", 0) > 0]
    print(
        f"[pack_lwc_raf_v2] svelte-autofixer: {len(items) - len(bad_af)}/{len(items)} 0-issue clean "
        f"(fully_clean={af_rep.get('fully_clean_count')}/{len(items)})",
        flush=True,
    )
    if bad_af:
        for b in bad_af:
            print("  AF BAD:", b["id"], b["issues"], flush=True)
        return 1

    # 6. 100% LIVE visual_kinematics_verifier.verify_candidate under W24_cinema_film_grain_vermilion
    jobs = [
        (r["id"], extract_files_from_row(r), str(r["motion_tier"]), str(r["eval_bucket"]))
        for r in rows
    ]
    print(
        f"[pack_lwc_raf_v2] Running 100% LIVE verify_candidate on {len(jobs)} apps (aesthetic_world=W24_cinema_film_grain_vermilion)...",
        flush=True,
    )
    v_res: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        futs = [pool.submit(_verify_worker, j) for j in jobs]
        for fut in as_completed(futs):
            rec = fut.result()
            v_res.append(rec)
            apca_s = f"{rec['apca_body']:.1f}" if rec["apca_body"] is not None else "None"
            rat_s = f"{rec['h1_body_ratio']:.2f}" if rec["h1_body_ratio"] is not None else "None"
            mnb_s = f"{rec['min_canvas_non_blank']:.3f}" if rec["min_canvas_non_blank"] is not None else "None"
            dt_s = f"{rec['delta_time']:.4f}" if rec["delta_time"] is not None else "None"
            dp_s = f"{rec['delta_pointer']:.4f}" if rec["delta_pointer"] is not None else "None"
            rm_s = f"{rec['reduced_motion_delta']:.4f}" if rec["reduced_motion_delta"] is not None else "None"
            print(
                f"  [{'PASS' if rec['passed'] else 'FAIL'}] {rec['id']} ({rec['tier']}, {rec['bucket']}) "
                f"apca={apca_s} ratio={rat_s} cnb={mnb_s} dt={dt_s} dp={dp_s} rm={rm_s} "
                f"raf={rec['leaked_rafs']} ov=({rec['desktop_overflow']},{rec['mobile_overflow']}) {rec['failure_reasons']}",
                flush=True,
            )
            if not rec["passed"]:
                if rec["hygiene_violations"]:
                    print("    HYGIENE:", rec["hygiene_violations"], flush=True)
                for k, sc_v in (rec["static_checks"] or {}).items():
                    if not sc_v.get("ok"):
                        print(f"    STATIC {k}:", sc_v.get("stderr", "")[-500:], flush=True)

    failed = [x for x in v_res if not x["passed"]]
    print(
        f"[pack_lwc_raf_v2] Live verify_candidate: {len(v_res) - len(failed)}/{len(v_res)} PASS in {time.perf_counter() - t0:.1f}s",
        flush=True,
    )
    if failed:
        return 1

    write_jsonl(OUT_PATH, rows)
    print(f"[pack_lwc_raf_v2] CERTIFIED & WROTE {len(rows)} rows -> {OUT_PATH}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
