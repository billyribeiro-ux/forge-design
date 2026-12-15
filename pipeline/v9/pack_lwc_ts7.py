#!/usr/bin/env python3
"""Author & 100% live-verify the Forge-Design-27B v9 lightweight-charts@5.4.0 TS7 Telemetry Pack.

Outputs `/Users/billyribeiro/forge-design-27b/data/release_v9/staging/pack_lwc_ts7.jsonl`
containing 6 genuinely distinct, hand-crafted, zero-clone Svelte 5.60 single-file `src/App.svelte`
`lightweight-charts@5.4.0` telemetry apps (5x T0 + 1x T1, `eval_bucket="enterprise_editorial"`):
  1. Hokkaido Geothermal Steam Wellhead Monitor (T0, W09_precision_ivory_graphite) — AreaSeries
  2. Panama Lock Chamber Transit Throughput (T0, W01_nordic_slate_calm) — HistogramSeries
  3. North Sea Offshore Cable Subsea Load (T0, W16_carbon_acid_telemetry) — LineSeries (dark)
  4. Marseille LNG Terminal Regasification Spread (T0, W09_precision_ivory_graphite) — CandlestickSeries
  5. Patagonia Wind Corridor Curtailment Ledger (T0, W01_nordic_slate_calm) — BaselineSeries
  6. Montreal Hydroelectric Spillway Flow Console (T1, W03_gallery_alabaster_ink) — AreaSeries + LineSeries + T1 telemetry pulse bar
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
    "/Users/billyribeiro/.cache/huggingface/hub/models--Qwen--Qwen3.8-27B/snapshots/37561816e66b5b9153b1b64c10968c18c1e6f4a0"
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
)

for _p in (
    str(REPO_ROOT / "pipeline" / "v9"),
    str(REPO_ROOT / "evals"),
    str(REPO_ROOT / "verifiers"),
    str(REPO_ROOT / "trainer"),
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from common import check_v9_policy, cluster_dedup_rows, extract_files_from_row, write_jsonl  # noqa: E402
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


WORLD_BY_ID: dict[str, str] = {
    "v9_lwc_ts7_01_hokkaido_geothermal_area": "W09_precision_ivory_graphite",
    "v9_lwc_ts7_02_panama_lock_histogram": "W01_nordic_slate_calm",
    "v9_lwc_ts7_03_north_sea_cable_line": "W16_carbon_acid_telemetry",
    "v9_lwc_ts7_04_marseille_lng_candlestick": "W09_precision_ivory_graphite",
    "v9_lwc_ts7_05_patagonia_wind_baseline": "W01_nordic_slate_calm",
    "v9_lwc_ts7_06_montreal_hydro_spillway_t1": "W03_gallery_alabaster_ink",
}


def build_lwc_ts7_rows() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # -------------------------------------------------------------------------
    # 1. Hokkaido Geothermal Steam Wellhead Monitor (T0, W09_precision_ivory_graphite)
    #    AreaSeries + wellhead selector rail + pressure KPI strip
    # -------------------------------------------------------------------------
    rows.append(
        _make_row(
            "v9_lwc_ts7_01_hokkaido_geothermal_area",
            "T0",
            "enterprise_editorial",
            (
                "Build a T0 geothermal wellhead pressure telemetry console for Iburi Steamworks (Hokkaido) "
                "in Svelte 5.60 and `lightweight-charts` v5 `AreaSeries`. Include an ivory-graphite precision "
                "palette, a pressure KPI strip, an interactive wellhead selector rail, and strict TS7 chart cleanup."
            ),
            (
                "W09_precision_ivory_graphite T0 calm, 0px edges. Ivory `oklch(0.982 0.005 90)` + graphite `oklch(0.16 0.01 255)`, Space Grotesk Variable + Rethink Sans Variable + JetBrains Mono Variable. Asymmetric 2-column inspector pairs `AreaSeries` trace with a borehole rail and pressure KPI strip; stacks at 390px. Strict `ColorType.Solid`, `ISeriesApi<'Area'>`, `import type`, `ResizeObserver`, `ro.disconnect(); chart.remove();`."
            ),
            """<script lang="ts">
  import { AreaSeries, ColorType, createChart } from 'lightweight-charts';
  import type { IChartApi, ISeriesApi, UTCTimestamp } from 'lightweight-charts';

  type WellId = 'mori-4' | 'kuttara-7' | 'shikotsu-2';
  interface Well { code: string; field: string; bar: number; tempC: number; kj: number; dry: number; valve: string; base: number; }

  const WELLS: Record<WellId, Well> = {
    'mori-4': { code: 'MORI-W4', field: 'Oshima Caldera', bar: 18.4, tempC: 246, kj: 2684, dry: 94.2, valve: '78% Open', base: 17.6 },
    'kuttara-7': { code: 'KUTT-W7', field: 'Noboribetsu Ridge', bar: 22.1, tempC: 264, kj: 2742, dry: 96.8, valve: '84% Open', base: 21.4 },
    'shikotsu-2': { code: 'SHIK-W2', field: 'Iburi North Fault', bar: 14.9, tempC: 228, kj: 2596, dry: 91.5, valve: '66% Throttled', base: 14.3 }
  };

  let wellId = $state<WellId>('kuttara-7');
  let chartHost = $state<HTMLDivElement | null>(null);
  const spec = $derived(WELLS[wellId]);

  $effect(() => {
    const host = chartHost;
    if (!host) return;
    const w = WELLS[wellId];
    const chart: IChartApi = createChart(host, {
      width: Math.max(240, Math.floor(host.clientWidth)),
      height: 276,
      layout: { background: { type: ColorType.Solid, color: '#fdfcf9' }, textColor: '#1f2630' },
      grid: { vertLines: { color: '#e6e4dc' }, horzLines: { color: '#e6e4dc' } },
      timeScale: { timeVisible: true }
    });
    const area: ISeriesApi<'Area'> = chart.addSeries(AreaSeries, {
      lineColor: '#196473', topColor: 'rgba(25, 100, 115, 0.24)', bottomColor: 'rgba(25, 100, 115, 0.02)', lineWidth: 2
    });
    const t0 = 1765411200;
    area.setData(Array.from({ length: 36 }, (_, i) => ({
      time: (t0 + i * 3600) as UTCTimestamp,
      value: Number((w.base + Math.sin(i * 0.42) * 0.65 + i * 0.03).toFixed(2))
    })));
    chart.timeScale().fitContent();
    const ro = new ResizeObserver((entries) => {
      const width = entries[0]?.contentRect.width;
      if (width && width > 0) chart.applyOptions({ width: Math.floor(width) });
    });
    ro.observe(host);
    return () => { ro.disconnect(); chart.remove(); };
  });
</script>

<main class="page">
  <header class="head">
    <span class="tag">IBURI STEAMWORKS · HOKKAIDO GEOTHERMAL GRID</span>
    <h1>Steam Wellhead Pressure Monitor</h1>
    <p class="lead">36-hour separator manifold pressure, dryness fraction, and enthalpy telemetry across Hokkaido production boreholes.</p>
  </header>

  <section class="kpis" aria-label="Wellhead pressure metrics">
    <article class="box kpi"><span>Pressure</span><strong>{spec.bar.toFixed(1)} bar</strong></article>
    <article class="box kpi"><span>Steam Temp</span><strong>{spec.tempC} °C</strong></article>
    <article class="box kpi"><span>Enthalpy</span><strong>{spec.kj} kJ/kg</strong></article>
    <article class="box kpi"><span>Dryness</span><strong>{spec.dry.toFixed(1)}%</strong></article>
  </section>

  <section class="split">
    <div class="box pad">
      <h2>Manifold Trace — {spec.code} ({spec.field})</h2>
      <div class="chart" bind:this={chartHost}></div>
    </div>
    <aside class="box pad" aria-label="Wellhead selector">
      <h2>Borehole Selector</h2>
      <div class="list" role="radiogroup" aria-label="Select wellhead">
        {#each (['mori-4', 'kuttara-7', 'shikotsu-2'] as const) as id (id)}
          <button type="button" role="radio" aria-checked={wellId === id} class={['wbtn', wellId === id && 'on']} onclick={() => (wellId = id)}>
            <span class="mono">{WELLS[id].code}</span>
            <small>{WELLS[id].field} · {WELLS[id].bar.toFixed(1)} bar</small>
          </button>
        {/each}
      </div>
      <div class="valve"><span>Throttle Valve</span><strong class="mono">{spec.valve}</strong></div>
    </aside>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) { --bg: oklch(0.982 0.005 90); --s: oklch(0.996 0.002 90); --ink: oklch(0.16 0.01 255); --mut: oklch(0.36 0.014 250); --r: oklch(0.83 0.008 90); --acc: oklch(0.42 0.11 205); --fd: 'Space Grotesk Variable', sans-serif; --fb: 'Rethink Sans Variable', sans-serif; --fm: 'JetBrains Mono Variable', monospace; }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  }
  @layer layout {
    .page { max-width: 76rem; margin: 0 auto; padding: clamp(1.1rem, 3vw, 2.2rem); box-sizing: border-box; display: grid; gap: 1.1rem; }
    .head { padding-bottom: 0.75rem; border-bottom: 1px solid var(--r); }
    .tag { font: 600 0.72rem/1.2 var(--fm); letter-spacing: 0.09em; color: var(--mut); }
    h1 { margin: 0.25rem 0 0; font-family: var(--fd); font-size: clamp(1.9rem, 3.1vw, 2.5rem); line-height: 1.08; }
    h2 { margin: 0 0 0.7rem; font-family: var(--fd); font-size: 1rem; }
    .lead { margin: 0.4rem 0 0; max-width: 44rem; font-size: 1rem; line-height: 1.5; color: var(--ink); }
    .box, .wbtn { min-width: 0; background: var(--s); border: 1px solid var(--r); border-radius: 0px; }
    .kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(11rem, 1fr)); gap: 0.75rem; }
    .kpi, .pad { padding: 0.9rem 1rem; }
    .kpi span, .valve span { display: block; font-size: 0.8rem; color: var(--mut); margin-bottom: 0.2rem; }
    .kpi strong { font: 700 1.32rem/1.15 var(--fm); font-variant-numeric: tabular-nums; }
    .split { display: grid; grid-template-columns: minmax(0, 1fr) 17.5rem; gap: 1rem; align-items: start; }
    .chart { width: 100%; height: 276px; }
    .list { display: grid; gap: 0.45rem; }
    .wbtn { width: 100%; text-align: left; padding: 0.62rem 0.75rem; background: var(--bg); color: var(--ink); cursor: pointer; display: grid; gap: 0.14rem; }
    .wbtn.on { background: var(--acc); border-color: var(--acc); color: var(--s); }
    .wbtn:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
    .mono { font: 700 0.84rem/1.2 var(--fm); font-variant-numeric: tabular-nums; }
    .valve { margin-top: 0.85rem; padding-top: 0.75rem; border-top: 1px solid var(--r); display: flex; justify-content: space-between; align-items: baseline; }
    @media (max-width: 56rem) { .split { grid-template-columns: minmax(0, 1fr); } }
  }
</style>""",
        )
    )

    # -------------------------------------------------------------------------
    # 2. Panama Lock Chamber Transit Throughput (T0, W01_nordic_slate_calm)
    #    HistogramSeries + lane filter + dispatch table
    # -------------------------------------------------------------------------
    rows.append(
        _make_row(
            "v9_lwc_ts7_02_panama_lock_histogram",
            "T0",
            "enterprise_editorial",
            (
                "Create a T0 maritime lockage throughput workspace for Miraflores & Cocoli Lock Operations (Panama) "
                "using Svelte 5.60 and `lightweight-charts` v5 `HistogramSeries`. Provide a Nordic calm slate palette, "
                "lock-lane filter buttons, hourly chamber transit histogram, and a tabular-nums vessel dispatch schedule."
            ),
            (
                "W01_nordic_slate_calm T0 calm, 2px edges. Cool slate `oklch(0.972 0.007 235)` + ink `oklch(0.17 0.02 245)`, Bricolage Grotesque Variable + Plus Jakarta Sans Variable + JetBrains Mono Variable. Lane filter buttons drive `HistogramSeries` 24h bars and a synchronized tabular-nums dispatch table scrolling cleanly at 390px. Strict `ColorType.Solid`, `ISeriesApi<'Histogram'>`, `import type`, `ResizeObserver`, `ro.disconnect(); chart.remove();`."
            ),
            """<script lang="ts">
  import { ColorType, createChart, HistogramSeries } from 'lightweight-charts';
  import type { IChartApi, ISeriesApi, UTCTimestamp } from 'lightweight-charts';

  type LaneId = 'all' | 'cocoli' | 'east' | 'west';
  interface Vessel { id: string; name: string; lane: Exclude<LaneId, 'all'>; label: string; beam: number; min: number; status: string; }

  const ROWS: readonly Vessel[] = [
    { id: 'PC-401', name: 'MV Darien Star', lane: 'cocoli', label: 'Cocoli', beam: 48.2, min: 44, status: 'Locking' },
    { id: 'PC-402', name: 'MT Isthmus Crown', lane: 'east', label: 'Miraflores East', beam: 32.1, min: 36, status: 'Cleared' },
    { id: 'PC-403', name: 'MV Balboa Meridian', lane: 'cocoli', label: 'Cocoli', beam: 49.0, min: 47, status: 'Queued' },
    { id: 'PC-404', name: 'MV Chagres Carrier', lane: 'west', label: 'Miraflores West', beam: 31.4, min: 34, status: 'Locking' }
  ];
  const LANES: ReadonlyArray<{ id: LaneId; label: string; k: number }> = [
    { id: 'all', label: 'All Lanes', k: 1.0 },
    { id: 'cocoli', label: 'Cocoli', k: 0.45 },
    { id: 'east', label: 'Miraflores East', k: 0.31 },
    { id: 'west', label: 'Miraflores West', k: 0.24 }
  ];

  let lane = $state<LaneId>('all');
  let chartHost = $state<HTMLDivElement | null>(null);
  const shown = $derived(lane === 'all' ? ROWS : ROWS.filter((d) => d.lane === lane));

  $effect(() => {
    const host = chartHost;
    if (!host) return;
    const k = LANES.find((l) => l.id === lane)?.k ?? 1.0;
    const chart: IChartApi = createChart(host, {
      width: Math.max(240, Math.floor(host.clientWidth)),
      height: 254,
      layout: { background: { type: ColorType.Solid, color: '#fcfdff' }, textColor: '#1a2636' },
      grid: { vertLines: { color: '#e4ebf3' }, horzLines: { color: '#e4ebf3' } },
      timeScale: { timeVisible: true }
    });
    const hist: ISeriesApi<'Histogram'> = chart.addSeries(HistogramSeries, { priceFormat: { type: 'volume' } });
    const t0 = 1765497600;
    hist.setData(Array.from({ length: 24 }, (_, hr) => {
      const val = Number(((Math.sin(((hr - 5) / 24) * Math.PI * 2) * 18 + 46) * k).toFixed(1));
      return { time: (t0 + hr * 3600) as UTCTimestamp, value: val, color: val >= 52 * k ? '#1e4d8c' : '#6b8eb8' };
    }));
    chart.timeScale().fitContent();
    const ro = new ResizeObserver((entries) => {
      const w = entries[0]?.contentRect.width;
      if (w && w > 0) chart.applyOptions({ width: Math.floor(w) });
    });
    ro.observe(host);
    return () => { ro.disconnect(); chart.remove(); };
  });
</script>

<main class="shell">
  <header class="head">
    <div>
      <span class="kicker">PANAMA PACIFIC LOCKS · CHAMBER OPERATIONS</span>
      <h1>Lock Chamber Transit Throughput</h1>
      <p class="summary">Hourly lockage tonnage index, water-saving basin recovery, and active chamber dispatch sequencing.</p>
    </div>
    <nav class="lanes" aria-label="Filter lock lanes">
      {#each LANES as opt (opt.id)}
        <button type="button" aria-pressed={lane === opt.id} class={['btn', lane === opt.id && 'on']} onclick={() => (lane = opt.id)}>{opt.label}</button>
      {/each}
    </nav>
  </header>

  <section class="card">
    <h2>24-Hour Transit Volume Index (PC/UMS × 10³)</h2>
    <div class="host" bind:this={chartHost}></div>
  </section>

  <section class="card">
    <h2>Chamber Dispatch Queue ({shown.length} vessels)</h2>
    <div class="scroll">
      <table>
        <thead><tr><th scope="col">Slot</th><th scope="col">Vessel</th><th scope="col">Lane</th><th scope="col">Beam</th><th scope="col">Cycle</th><th scope="col">Status</th></tr></thead>
        <tbody>
          {#each shown as r (r.id)}
            <tr><td class="num">{r.id}</td><td>{r.name}</td><td>{r.label}</td><td class="num">{r.beam.toFixed(1)} m</td><td class="num">{r.min} min</td><td><span class="pill">{r.status}</span></td></tr>
          {/each}
        </tbody>
      </table>
    </div>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) { --bg: oklch(0.972 0.007 235); --s: oklch(0.996 0.003 235); --ink: oklch(0.17 0.02 245); --sub: oklch(0.37 0.022 245); --ln: oklch(0.84 0.012 238); --acc: oklch(0.43 0.13 248); --fd: 'Bricolage Grotesque Variable', sans-serif; --fb: 'Plus Jakarta Sans Variable', sans-serif; --fm: 'JetBrains Mono Variable', monospace; }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  }
  @layer layout {
    .shell { max-width: 75rem; margin: 0 auto; padding: clamp(1.1rem, 3vw, 2.2rem); box-sizing: border-box; display: grid; gap: 1rem; }
    .head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 0.9rem; }
    .kicker { font: 600 0.72rem/1.2 var(--fm); letter-spacing: 0.1em; color: var(--sub); }
    h1 { margin: 0.25rem 0 0; font-family: var(--fd); font-size: clamp(1.95rem, 3.2vw, 2.55rem); line-height: 1.06; }
    h2 { margin: 0 0 0.7rem; font-family: var(--fd); font-size: 1rem; }
    .summary { margin: 0.42rem 0 0; max-width: 40rem; font-size: 0.98rem; line-height: 1.5; color: var(--ink); }
    .card, .btn, .pill { border: 1px solid var(--ln); border-radius: 2px; background: var(--s); }
    .card { min-width: 0; padding: 0.95rem 1.1rem; }
    .lanes { display: flex; flex-wrap: wrap; gap: 0.42rem; }
    .btn { padding: 0.46rem 0.84rem; color: var(--ink); font: 600 0.84rem/1 var(--fb); cursor: pointer; }
    .btn.on { background: var(--acc); border-color: var(--acc); color: var(--s); }
    .btn:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
    .host { width: 100%; height: 254px; }
    .scroll { overflow-x: auto; max-width: 100%; }
    table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
    th, td { padding: 0.58rem 0.65rem; text-align: left; border-bottom: 1px solid var(--ln); font-size: 0.86rem; white-space: nowrap; }
    th { font: 600 0.72rem/1 var(--fm); text-transform: uppercase; color: var(--sub); }
    .num, .pill { font-family: var(--fm); font-variant-numeric: tabular-nums; }
    .pill { display: inline-block; padding: 0.18rem 0.42rem; font-size: 0.72rem; font-weight: 600; background: oklch(0.93 0.025 245); }
  }
</style>""",
        )
    )

    # -------------------------------------------------------------------------
    # 3. North Sea Offshore Cable Subsea Load (T0, W16_carbon_acid_telemetry, dark)
    #    LineSeries + interconnector selector + alert log
    # -------------------------------------------------------------------------
    rows.append(
        _make_row(
            "v9_lwc_ts7_03_north_sea_cable_line",
            "T0",
            "enterprise_editorial",
            (
                "Design a dark-mode T0 HVDC subsea interconnector telemetry console for Dogger & Skagerrak Grid Control "
                "(North Sea Offshore Cable Subsea Load) in Svelte 5.60 and `lightweight-charts` v5 `LineSeries`. "
                "Use a carbon and acid-lime palette, interconnector selector, thermal readouts, and an alert log."
            ),
            (
                "W16_carbon_acid_telemetry dark T0 cockpit, 2px edges, zero blur. Carbon `oklch(0.13 0.008 110)` + chalk `oklch(0.96 0.006 105)` + acid-lime `oklch(0.88 0.24 126)`, Syne Variable + Space Grotesk Variable + JetBrains Mono Variable. Interconnector tabs drive `LineSeries` MW load with rated ceiling price line and a severity-filtered alert log. Strict `ColorType.Solid`, `ISeriesApi<'Line'>`, `ro.disconnect(); chart.remove();`."
            ),
            """<script lang="ts">
  import { ColorType, createChart, LineSeries, LineStyle } from 'lightweight-charts';
  import type { IChartApi, ISeriesApi, UTCTimestamp } from 'lightweight-charts';

  type CableId = 'blyth-esbjerg' | 'peterhead-kvilldal' | 'humber-eemshaven';
  interface Link { name: string; kv: number; cap: number; mw: number; temp: number; base: number; }
  interface Alert { id: string; cable: CableId; utc: string; sev: 'warn' | 'info'; msg: string; }

  const LINKS: Record<CableId, Link> = {
    'blyth-esbjerg': { name: 'Blyth–Esbjerg HVDC', kv: 525, cap: 1400, mw: 1248, temp: 41.6, base: 1180 },
    'peterhead-kvilldal': { name: 'Peterhead–Kvilldal', kv: 515, cap: 1400, mw: 1112, temp: 37.8, base: 1065 },
    'humber-eemshaven': { name: 'Humber–Eemshaven', kv: 450, cap: 1000, mw: 892, temp: 44.1, base: 845 }
  };
  const ALERTS: readonly Alert[] = [
    { id: 'AL-91', cable: 'blyth-esbjerg', utc: '14:22 UTC', sev: 'warn', msg: 'KP-318 sheath +1.9°C above baseline.' },
    { id: 'AL-89', cable: 'peterhead-kvilldal', utc: '14:15 UTC', sev: 'info', msg: 'Bipole balance verified on North DTS.' },
    { id: 'AL-88', cable: 'humber-eemshaven', utc: '14:08 UTC', sev: 'warn', msg: 'Joint J-14 margin 4.9°C at 89% export.' }
  ];

  let cable = $state<CableId>('blyth-esbjerg');
  let chartHost = $state<HTMLDivElement | null>(null);
  const link = $derived(LINKS[cable]);

  $effect(() => {
    const host = chartHost;
    if (!host) return;
    const cur = LINKS[cable];
    const chart: IChartApi = createChart(host, {
      width: Math.max(240, Math.floor(host.clientWidth)),
      height: 254,
      layout: { background: { type: ColorType.Solid, color: '#141712' }, textColor: '#e8ece2' },
      grid: { vertLines: { color: '#242921' }, horzLines: { color: '#242921' } },
      timeScale: { timeVisible: true }
    });
    const line: ISeriesApi<'Line'> = chart.addSeries(LineSeries, { color: '#c8f53b', lineWidth: 2 });
    const t0 = 1765584000;
    line.setData(Array.from({ length: 32 }, (_, i) => ({
      time: (t0 + i * 1800) as UTCTimestamp,
      value: Math.min(cur.cap - 12, Math.round(cur.base + Math.sin(i * 0.36) * 68 + i * 1.6))
    })));
    line.createPriceLine({ price: cur.cap, color: '#f59e0b', lineWidth: 1, lineStyle: LineStyle.Dashed, axisLabelVisible: true, title: 'RATED' });
    chart.timeScale().fitContent();
    const ro = new ResizeObserver((entries) => {
      const w = entries[0]?.contentRect.width;
      if (w && w > 0) chart.applyOptions({ width: Math.floor(w) });
    });
    ro.observe(host);
    return () => { ro.disconnect(); chart.remove(); };
  });
</script>

<main class="cockpit">
  <header class="top">
    <div>
      <span class="eye">NORTH SEA HVDC · SUBSEA INTERCONNECTOR DISPATCH</span>
      <h1>Offshore Cable Subsea Load</h1>
      <p class="intro">Real-time bipole power transfer, fiber-optic sheath temperature, and protection alert telemetry.</p>
    </div>
    <div class="tabs" role="tablist" aria-label="Subsea interconnectors">
      {#each (['blyth-esbjerg', 'peterhead-kvilldal', 'humber-eemshaven'] as const) as cid (cid)}
        <button type="button" role="tab" aria-selected={cable === cid} class={['tab', cable === cid && 'on']} onclick={() => (cable = cid)}>{LINKS[cid].name}</button>
      {/each}
    </div>
  </header>

  <section class="card">
    <div class="bar">
      <h2>{link.name} · ±{link.kv} kV</h2>
      <span class="mono acc">{link.mw}/{link.cap} MW · SHEATH {link.temp.toFixed(1)} °C</span>
    </div>
    <div class="host" bind:this={chartHost}></div>
  </section>

  <section class="card">
    <h2>Protection Alert Log</h2>
    <ol class="log">
      {#each ALERTS as item (item.id)}
        <li class={['lrow', item.sev, item.cable === cable && 'cur']}>
          <div class="lmeta"><span>{item.id} · {LINKS[item.cable].name}</span><span>{item.utc}</span></div>
          <p class="ltxt">{item.msg}</p>
        </li>
      {/each}
    </ol>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) { --bg: oklch(0.13 0.008 110); --s: oklch(0.175 0.01 110); --ink: oklch(0.96 0.006 105); --mut: oklch(0.79 0.012 108); --ln: oklch(0.29 0.012 110); --acc: oklch(0.88 0.24 126); --ai: oklch(0.13 0.01 110); --w: oklch(0.8 0.16 78); --fd: 'Syne Variable', sans-serif; --fb: 'Space Grotesk Variable', sans-serif; --fm: 'JetBrains Mono Variable', monospace; }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  }
  @layer layout {
    .cockpit { max-width: 75rem; margin: 0 auto; padding: clamp(1.1rem, 3vw, 2.1rem); box-sizing: border-box; display: grid; gap: 1rem; }
    .top, .bar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 0.7rem; }
    .top { padding-bottom: 0.8rem; border-bottom: 1px solid var(--ln); }
    .bar { align-items: center; margin-bottom: 0.7rem; }
    .eye { font: 600 0.72rem/1.2 var(--fm); letter-spacing: 0.11em; color: var(--acc); }
    h1 { margin: 0.25rem 0 0; font-family: var(--fd); font-size: clamp(1.95rem, 3.3vw, 2.55rem); line-height: 1.06; }
    h2 { margin: 0 0 0.65rem; font-family: var(--fd); font-size: 1rem; }
    .bar h2 { margin: 0; }
    .intro { margin: 0.4rem 0 0; max-width: 40rem; font-size: 0.98rem; line-height: 1.5; color: var(--ink); }
    .card, .tab, .lrow { border: 1px solid var(--ln); border-radius: 2px; background: var(--s); }
    .card { min-width: 0; padding: 1rem; }
    .tabs { display: flex; flex-wrap: wrap; gap: 0.4rem; }
    .tab { padding: 0.48rem 0.8rem; color: var(--ink); cursor: pointer; font: 600 0.82rem/1 var(--fb); }
    .tab.on { background: var(--acc); border-color: var(--acc); color: var(--ai); }
    .tab:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
    .mono { font: 600 0.76rem/1 var(--fm); font-variant-numeric: tabular-nums; color: var(--acc); }
    .host { width: 100%; height: 254px; }
    .log { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.5rem; }
    .lrow { padding: 0.55rem 0.72rem; background: var(--bg); border-left: 3px solid var(--acc); }
    .lrow.warn { border-left-color: var(--w); }
    .lmeta { display: flex; justify-content: space-between; font: 600 0.72rem/1.2 var(--fm); color: var(--mut); }
    .ltxt { margin: 0.18rem 0 0; font-size: 0.86rem; line-height: 1.4; }
  }
</style>""",
        )
    )

    # -------------------------------------------------------------------------
    # 4. Marseille LNG Terminal Regasification Spread (T0, W09_precision_ivory_graphite)
    #    CandlestickSeries + berth selector + variance stats
    # -------------------------------------------------------------------------
    rows.append(
        _make_row(
            "v9_lwc_ts7_04_marseille_lng_candlestick",
            "T0",
            "enterprise_editorial",
            (
                "Build a T0 regasification spread analytics desk for Fos-sur-Mer LNG Terminal (Marseille) "
                "using Svelte 5.60 and `lightweight-charts` v5 `CandlestickSeries`. Feature an ivory-graphite "
                "broadsheet palette, berth selector, latest OHLC strip, and derived variance statistics."
            ),
            (
                "W09_precision_ivory_graphite T0 broadsheet, 0px edges. Ivory `oklch(0.985 0.004 85)` + graphite `oklch(0.16 0.01 255)`, Archivo Variable + Rethink Sans Variable + JetBrains Mono Variable. Berth tabs recompute 28-session `CandlestickSeries` OHLC bars (`Time`) and `$derived` mean, sigma, and intraday range. Strict `ColorType.Solid`, `ISeriesApi<'Candlestick'>`, `ro.disconnect(); chart.remove();`."
            ),
            """<script lang="ts">
  import { CandlestickSeries, ColorType, createChart } from 'lightweight-charts';
  import type { IChartApi, ISeriesApi, Time } from 'lightweight-charts';

  type BerthKey = 'fos-cavaou' | 'fos-tonkin' | 'lavera-buf';
  interface Berth { label: string; sendOut: number; fill: number; boil: number; anchor: number; amp: number; }
  interface Bar { time: Time; open: number; high: number; low: number; close: number; }

  const BERTHS: Record<BerthKey, Berth> = {
    'fos-cavaou': { label: 'Fos-Cavaou Jetty 1', sendOut: 284, fill: 81.4, boil: 0.09, anchor: 3.45, amp: 0.42 },
    'fos-tonkin': { label: 'Fos-Tonkin Jetty 2', sendOut: 196, fill: 74.8, boil: 0.11, anchor: 3.18, amp: 0.35 },
    'lavera-buf': { label: 'Lavéra Buffer Berth', sendOut: 142, fill: 88.2, boil: 0.08, anchor: 3.72, amp: 0.51 }
  };

  let berth = $state<BerthKey>('fos-cavaou');
  let chartHost = $state<HTMLDivElement | null>(null);
  const cfg = $derived(BERTHS[berth]);

  const bars = $derived.by((): Bar[] =>
    Array.from({ length: 28 }, (_, i) => {
      const o = cfg.anchor + Math.sin(i * 0.44) * cfg.amp + i * 0.012;
      const c = o + Math.cos(i * 0.85) * (cfg.amp * 0.55);
      return { time: new Date(Date.UTC(2026, 10, 1 + i)).toISOString().slice(0, 10) as Time, open: +o.toFixed(2), high: +(Math.max(o, c) + 0.15).toFixed(2), low: +(Math.min(o, c) - 0.13).toFixed(2), close: +c.toFixed(2) };
    })
  );
  const last = $derived(bars[bars.length - 1]);
  const stats = $derived.by(() => {
    const mean = bars.reduce((a, b) => a + b.close, 0) / bars.length;
    const sigma = Math.sqrt(bars.reduce((a, b) => a + (b.close - mean) ** 2, 0) / bars.length);
    return { mean: mean.toFixed(2), sigma: sigma.toFixed(2), rng: Math.max(...bars.map((b) => b.high - b.low)).toFixed(2) };
  });

  $effect(() => {
    const host = chartHost;
    if (!host) return;
    const data = bars;
    const chart: IChartApi = createChart(host, {
      width: Math.max(240, Math.floor(host.clientWidth)),
      height: 266,
      layout: { background: { type: ColorType.Solid, color: '#ffffff' }, textColor: '#1d2229' },
      grid: { vertLines: { color: '#ece9e1' }, horzLines: { color: '#ece9e1' } }
    });
    const candles: ISeriesApi<'Candlestick'> = chart.addSeries(CandlestickSeries, {
      upColor: '#15614a', downColor: '#a63a2b', borderVisible: false, wickUpColor: '#15614a', wickDownColor: '#a63a2b'
    });
    candles.setData(data);
    chart.timeScale().fitContent();
    const ro = new ResizeObserver((entries) => {
      const w = entries[0]?.contentRect.width;
      if (w && w > 0) chart.applyOptions({ width: Math.floor(w) });
    });
    ro.observe(host);
    return () => { ro.disconnect(); chart.remove(); };
  });
</script>

<main class="sheet">
  <header class="top">
    <div>
      <span class="date">FOS-SUR-MER TERMINAL · MARSEILLE REGASIFICATION DESK</span>
      <h1>LNG Regasification Spread</h1>
      <p class="note">Daily TTF-to-PEG regasification basis (€/MWh), carrier berth send-out nomination, and dispersion metrics.</p>
    </div>
    <div class="berths" role="tablist" aria-label="LNG berths">
      {#each (['fos-cavaou', 'fos-tonkin', 'lavera-buf'] as const) as k (k)}
        <button type="button" role="tab" aria-selected={berth === k} class={['btab', berth === k && 'on']} onclick={() => (berth = k)}>{BERTHS[k].label}</button>
      {/each}
    </div>
  </header>

  <section class="box board">
    <div class="banner">
      <h2>{cfg.label} · 28D Spread (€/MWh)</h2>
      <div class="ticks"><span>O {last.open.toFixed(2)}</span><span>H {last.high.toFixed(2)}</span><span>L {last.low.toFixed(2)}</span><strong>C €{last.close.toFixed(2)}</strong></div>
    </div>
    <div class="stage" bind:this={chartHost}></div>
  </section>

  <section class="vgrid" aria-label="Variance statistics">
    <article class="box vbox"><span>Mean Basis</span><strong>€{stats.mean}/MWh</strong><small>Send-Out {cfg.sendOut} GWh/d</small></article>
    <article class="box vbox"><span>Volatility (σ)</span><strong>±€{stats.sigma}</strong><small>Tank Fill {cfg.fill}%</small></article>
    <article class="box vbox"><span>Max Range</span><strong>€{stats.rng}</strong><small>Boil-Off {cfg.boil}%/d</small></article>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) { --bg: oklch(0.985 0.004 85); --c: oklch(1 0 0); --ink: oklch(0.16 0.01 255); --mut: oklch(0.37 0.012 250); --r: oklch(0.83 0.008 85); --acc: oklch(0.42 0.1 162); --fd: 'Archivo Variable', sans-serif; --fb: 'Rethink Sans Variable', sans-serif; --fm: 'JetBrains Mono Variable', monospace; }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  }
  @layer layout {
    .sheet { max-width: 74rem; margin: 0 auto; padding: clamp(1.1rem, 3vw, 2.2rem); box-sizing: border-box; display: grid; gap: 1rem; }
    .top, .banner { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 0.7rem; }
    .top { border-bottom: 2px solid var(--ink); padding-bottom: 0.78rem; }
    .date { font: 600 0.72rem/1.2 var(--fm); letter-spacing: 0.1em; color: var(--mut); }
    h1 { margin: 0.25rem 0 0; font-family: var(--fd); font-size: clamp(1.95rem, 3.2vw, 2.55rem); line-height: 1.05; }
    h2 { margin: 0; font-family: var(--fd); font-size: 1rem; }
    .note { margin: 0.4rem 0 0; max-width: 40rem; font-size: 0.98rem; line-height: 1.5; color: var(--ink); }
    .box, .btab { border: 1px solid var(--r); border-radius: 0px; background: var(--c); }
    .berths { display: flex; flex-wrap: wrap; gap: 0.42rem; }
    .btab { padding: 0.48rem 0.85rem; color: var(--ink); font: 600 0.84rem/1 var(--fb); cursor: pointer; }
    .btab.on { background: var(--acc); border-color: var(--acc); color: var(--c); }
    .btab:focus-visible { outline: 2px solid var(--acc); outline-offset: 2px; }
    .board { min-width: 0; padding: 1rem 1.1rem; }
    .banner { align-items: baseline; margin-bottom: 0.72rem; }
    .ticks { display: flex; flex-wrap: wrap; gap: 0.65rem; font: 600 0.8rem/1 var(--fm); font-variant-numeric: tabular-nums; color: var(--mut); }
    .ticks strong { color: var(--ink); }
    .stage { width: 100%; height: 266px; }
    .vgrid { display: grid; grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr)); gap: 0.75rem; }
    .vbox { padding: 0.85rem 1rem; display: grid; gap: 0.2rem; }
    .vbox span, .vbox small { font-size: 0.78rem; color: var(--mut); }
    .vbox strong { font: 700 1.34rem/1.1 var(--fm); font-variant-numeric: tabular-nums; }
    .vbox small { font-family: var(--fm); font-variant-numeric: tabular-nums; }
  }
</style>""",
        )
    )

    # -------------------------------------------------------------------------
    # 5. Patagonia Wind Corridor Curtailment Ledger (T0, W01_nordic_slate_calm)
    #    BaselineSeries (positive/negative baseline around target MW!) + feeder tabs
    # -------------------------------------------------------------------------
    rows.append(
        _make_row(
            "v9_lwc_ts7_05_patagonia_wind_baseline",
            "T0",
            "enterprise_editorial",
            (
                "Create a T0 wind generation curtailment ledger for Chubut & Santa Cruz Corridor (Patagonia) "
                "using Svelte 5.60 and `lightweight-charts` v5 `BaselineSeries`. Render positive/negative generation "
                "around an adjustable dispatch target MW baseline, with feeder tabs and a curtailment ledger."
            ),
            (
                "W01_nordic_slate_calm T0, 2px edges. Slate `oklch(0.968 0.008 228)` + ink `oklch(0.17 0.018 242)`, Fraunces Variable + Rethink Sans Variable + JetBrains Mono Variable. Feeder tabs and ±25 MW steppers shift `BaselineSeries` `baseValue` dynamically above/below target with a tabular curtailment ledger. Strict `ColorType.Solid`, `ISeriesApi<'Baseline'>`, `ro.disconnect(); chart.remove();`."
            ),
            """<script lang="ts">
  import { BaselineSeries, ColorType, createChart } from 'lightweight-charts';
  import type { IChartApi, ISeriesApi, UTCTimestamp } from 'lightweight-charts';

  type FeederId = 'rawson-500' | 'comodoro-coast' | 'gallegos-south';
  interface Feeder { label: string; target: number; mean: number; gust: number; curt: number; cause: string; }

  const FEEDERS: Record<FeederId, Feeder> = {
    'rawson-500': { label: 'Rawson–Madryn 500kV', target: 420, mean: 432, gust: 68, curt: 58, cause: '500kV Cap' },
    'comodoro-coast': { label: 'Comodoro Coastal', target: 310, mean: 304, gust: 54, curt: 39, cause: 'Ramp Guard' },
    'gallegos-south': { label: 'Río Gallegos South', target: 245, mean: 256, gust: 46, curt: 39, cause: 'Voltage Floor' }
  };

  let feeder = $state<FeederId>('rawson-500');
  let offset = $state(0);
  let chartHost = $state<HTMLDivElement | null>(null);
  const f = $derived(FEEDERS[feeder]);
  const target = $derived(f.target + offset);

  const pts = $derived.by(() => Array.from({ length: 30 }, (_, i) => ({
    time: (1765670400 + i * 1800) as UTCTimestamp,
    value: +Math.max(80, f.mean + Math.sin(i * 0.48) * f.gust).toFixed(1)
  })));
  const surplusMwh = $derived(Math.round(pts.reduce((a, p) => a + Math.max(0, p.value - target) * 0.5, 0)));

  $effect(() => {
    const host = chartHost;
    if (!host) return;
    const data = pts;
    const price = target;
    const chart: IChartApi = createChart(host, {
      width: Math.max(240, Math.floor(host.clientWidth)),
      height: 254,
      layout: { background: { type: ColorType.Solid, color: '#fbfdff' }, textColor: '#1b2735' },
      grid: { vertLines: { color: '#e3eaf2' }, horzLines: { color: '#e3eaf2' } },
      timeScale: { timeVisible: true }
    });
    const series: ISeriesApi<'Baseline'> = chart.addSeries(BaselineSeries, {
      baseValue: { type: 'price', price },
      topLineColor: '#0f766e', topFillColor1: 'rgba(15, 118, 110, 0.26)', topFillColor2: 'rgba(15, 118, 110, 0.04)',
      bottomLineColor: '#b45309', bottomFillColor1: 'rgba(180, 83, 9, 0.05)', bottomFillColor2: 'rgba(180, 83, 9, 0.26)',
      lineWidth: 2
    });
    series.setData(data);
    chart.timeScale().fitContent();
    const ro = new ResizeObserver((entries) => {
      const w = entries[0]?.contentRect.width;
      if (w && w > 0) chart.applyOptions({ width: Math.floor(w) });
    });
    ro.observe(host);
    return () => { ro.disconnect(); chart.remove(); };
  });
</script>

<main class="wrap">
  <header class="hdr">
    <div>
      <span class="kicker">PATAGONIA WIND CORRIDOR · CHUBUT &amp; SANTA CRUZ</span>
      <h1>Wind Corridor Curtailment Ledger</h1>
      <p class="lead">30-interval wind generation plotted against dispatch target MW to track curtailment exposure.</p>
    </div>
    <div class="tabs" role="tablist" aria-label="Transmission feeders">
      {#each (['rawson-500', 'comodoro-coast', 'gallegos-south'] as const) as id (id)}
        <button type="button" role="tab" aria-selected={feeder === id} class={['btn', feeder === id && 'on']} onclick={() => { feeder = id; offset = 0; }}>{FEEDERS[id].label}</button>
      {/each}
    </div>
  </header>

  <section class="card">
    <div class="bar">
      <h2>{f.label} · Target {target} MW <span class="pos">(+{surplusMwh} MWh)</span></h2>
      <div class="tabs">
        <button type="button" class="btn sm" onclick={() => (offset -= 25)}>-25 MW</button>
        <button type="button" class="btn sm" onclick={() => (offset += 25)}>+25 MW</button>
      </div>
    </div>
    <div class="host" bind:this={chartHost}></div>
  </section>

  <section class="card">
    <h2>Curtailment Ledger</h2>
    <div class="tbl">
      <table>
        <thead><tr><th scope="col">Feeder</th><th scope="col">Target</th><th scope="col">Curtailed</th><th scope="col">Constraint</th></tr></thead>
        <tbody>
          {#each Object.entries(FEEDERS) as [id, row] (id)}
            <tr class={[id === feeder && 'hi']}><td>{row.label}</td><td class="num">{row.target} MW</td><td class="num pos">+{row.curt} MWh</td><td>{row.cause}</td></tr>
          {/each}
        </tbody>
      </table>
    </div>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) { --bg: oklch(0.968 0.008 228); --s: oklch(0.996 0.002 228); --ink: oklch(0.17 0.018 242); --mut: oklch(0.36 0.02 240); --r: oklch(0.84 0.014 232); --tl: oklch(0.45 0.1 182); --fd: 'Fraunces Variable', Georgia, serif; --fb: 'Rethink Sans Variable', sans-serif; --fm: 'JetBrains Mono Variable', monospace; }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  }
  @layer layout {
    .wrap { max-width: 74rem; margin: 0 auto; padding: clamp(1.1rem, 3vw, 2.1rem); box-sizing: border-box; display: grid; gap: 0.95rem; }
    .hdr, .bar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 0.7rem; }
    .bar { align-items: center; margin-bottom: 0.65rem; }
    .kicker { font: 600 0.72rem/1.2 var(--fm); letter-spacing: 0.1em; color: var(--mut); }
    h1 { margin: 0.25rem 0 0; font-family: var(--fd); font-size: clamp(2rem, 3.3vw, 2.6rem); line-height: 1.06; font-weight: 600; }
    h2 { margin: 0 0 0.65rem; font-family: var(--fd); font-size: 1.02rem; font-weight: 600; }
    .bar h2 { margin: 0; }
    .lead { margin: 0.4rem 0 0; max-width: 40rem; font-size: 0.98rem; line-height: 1.5; color: var(--ink); }
    .card, .btn { border: 1px solid var(--r); border-radius: 2px; background: var(--s); }
    .card { min-width: 0; padding: 0.95rem 1.05rem; }
    .tabs { display: flex; flex-wrap: wrap; gap: 0.4rem; }
    .btn { padding: 0.44rem 0.76rem; color: var(--ink); font: 600 0.8rem/1 var(--fb); cursor: pointer; }
    .btn.sm { font-family: var(--fm); font-size: 0.74rem; }
    .btn.on { background: var(--tl); border-color: var(--tl); color: var(--s); }
    .btn:focus-visible { outline: 2px solid var(--tl); outline-offset: 2px; }
    .pos { color: var(--tl); }
    .host { width: 100%; height: 254px; }
    .tbl { overflow-x: auto; max-width: 100%; }
    table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
    th, td { padding: 0.54rem 0.62rem; text-align: left; border-bottom: 1px solid var(--r); font-size: 0.86rem; white-space: nowrap; }
    th { font: 600 0.72rem/1 var(--fm); text-transform: uppercase; color: var(--mut); }
    tr.hi td { background: oklch(0.95 0.018 190); font-weight: 600; }
    .num { font-family: var(--fm); font-variant-numeric: tabular-nums; }
  }
</style>""",
        )
    )

    # -------------------------------------------------------------------------
    # 6. Montreal Hydroelectric Spillway Flow Console (T1, W03_gallery_alabaster_ink)
    #    Dual AreaSeries + LineSeries + subtle alive RAF/CSS telemetry pulse bar
    # -------------------------------------------------------------------------
    rows.append(
        _make_row(
            "v9_lwc_ts7_06_montreal_hydro_spillway_t1",
            "T1",
            "enterprise_editorial",
            (
                "Design a T1 editorial hydroelectric spillway flow console for Saint-Laurent Spillway Control (Montreal) "
                "using Svelte 5.60 and `lightweight-charts` v5 combining `AreaSeries` discharge with a `LineSeries` "
                "crest-safety envelope. Style in gallery alabaster and ink with Instrument Serif display typography, "
                "gate-bay tabs, and a subtle live acoustic-doppler telemetry pulse bar honoring `prefers-reduced-motion`."
            ),
            (
                "W03_gallery_alabaster_ink T1 subtle live motion, 0px rules. Alabaster `oklch(0.978 0.006 80)` + ink `oklch(0.15 0.008 45)`, Instrument Serif display (>= 3x ratio) + Newsreader Variable body + JetBrains Mono Variable. Dual `AreaSeries` + `LineSeries` hydrograph paired with a guarded RAF acoustic-doppler pulse bar (`prefers-reduced-motion` settled). Clean `ro.disconnect(); chart.remove();` and `cancelAnimationFrame` teardowns."
            ),
            """<script lang="ts">
  import { AreaSeries, ColorType, createChart, LineSeries, LineStyle } from 'lightweight-charts';
  import type { IChartApi, ISeriesApi, UTCTimestamp } from 'lightweight-charts';

  type BayId = 'beauharnois' | 'lachine' | 'carillon';
  interface Bay { name: string; gates: string; m3s: number; limit: number; level: number; base: number; }

  const BAYS: Record<BayId, Bay> = {
    beauharnois: { name: 'Beauharnois 1–6', gates: '4/6 Gates', m3s: 6840, limit: 7900, level: 46.22, base: 6620 },
    lachine: { name: 'Lachine Bypass', gates: '3/5 Bays', m3s: 4310, limit: 5200, level: 21.84, base: 4180 },
    carillon: { name: 'Carillon Crest', gates: '5/12 Bays', m3s: 5190, limit: 6400, level: 41.06, base: 4980 }
  };

  let bayId = $state<BayId>('beauharnois');
  let chartHost = $state<HTMLDivElement | null>(null);
  let scanPct = $state(18);
  const bay = $derived(BAYS[bayId]);

  $effect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { scanPct = 18; return; }
    let rafId = 0;
    let alive = true;
    const t0 = performance.now();
    const tick = (now: number): void => {
      if (!alive) return;
      scanPct = ((now - t0) * 0.14) % 210;
      rafId = requestAnimationFrame(tick);
    };
    rafId = requestAnimationFrame(tick);
    return () => { alive = false; cancelAnimationFrame(rafId); };
  });

  $effect(() => {
    const host = chartHost;
    if (!host) return;
    const cur = BAYS[bayId];
    const chart: IChartApi = createChart(host, {
      width: Math.max(240, Math.floor(host.clientWidth)),
      height: 256,
      layout: { background: { type: ColorType.Solid, color: '#fdfbf7' }, textColor: '#1d1b18' },
      grid: { vertLines: { color: '#eae5dc' }, horzLines: { color: '#eae5dc' } },
      timeScale: { timeVisible: true }
    });
    const flow: ISeriesApi<'Area'> = chart.addSeries(AreaSeries, {
      lineColor: '#254a91', topColor: 'rgba(37, 74, 145, 0.25)', bottomColor: 'rgba(37, 74, 145, 0.03)', lineWidth: 2
    });
    const cap: ISeriesApi<'Line'> = chart.addSeries(LineSeries, { color: '#9c2f24', lineWidth: 2, lineStyle: LineStyle.Dashed });
    const t0 = 1765756800;
    const pts = Array.from({ length: 30 }, (_, i) => ({
      time: (t0 + i * 3600) as UTCTimestamp,
      value: Math.round(cur.base + Math.sin(i * 0.34) * 290 + i * 14)
    }));
    flow.setData(pts);
    cap.setData(pts.map((pt, i) => ({ time: pt.time, value: Math.round(cur.limit - Math.cos(i * 0.22) * 85) })));
    chart.timeScale().fitContent();
    const ro = new ResizeObserver((entries) => {
      const w = entries[0]?.contentRect.width;
      if (w && w > 0) chart.applyOptions({ width: Math.floor(w) });
    });
    ro.observe(host);
    return () => { ro.disconnect(); chart.remove(); };
  });
</script>

<main class="console">
  <header class="head">
    <div>
      <span class="meta">SAINT-LAURENT HYDRO CONTROL · MONTREAL SPILLWAY</span>
      <h1>Hydroelectric Spillway Flow Console</h1>
      <p class="lead">Dual-channel forebay discharge hydrograph paired with seasonal crest envelope and acoustic-doppler pulse scan.</p>
    </div>
    <div class="tabs" role="tablist" aria-label="Spillway gate bays">
      {#each (['beauharnois', 'lachine', 'carillon'] as const) as sid (sid)}
        <button type="button" role="tab" aria-selected={bayId === sid} class={['btn', bayId === sid && 'on']} onclick={() => (bayId = sid)}>{BAYS[sid].name}</button>
      {/each}
    </div>
  </header>

  <section class="box pulse" aria-label="Live acoustic-doppler telemetry pulse">
    <div class="row"><span class="meta">DOPPLER SCAN · {bay.gates.toUpperCase()}</span><span class="meta freq">{bay.m3s.toLocaleString()} m³/s · {bay.level.toFixed(2)} m ASL</span></div>
    <div class="track" aria-hidden="true"><div class="sweep" style={`transform: translateX(${scanPct}%);`}></div></div>
  </section>

  <section class="box stage">
    <div class="row"><h2>Discharge vs Safety Envelope ({bay.name})</h2><span class="meta">SOLID: m³/s · DASHED: LIMIT</span></div>
    <div class="host" bind:this={chartHost}></div>
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {
    :global(:root) { --bg: oklch(0.978 0.006 80); --s: oklch(0.995 0.003 80); --ink: oklch(0.15 0.008 45); --mut: oklch(0.35 0.012 50); --r: oklch(0.83 0.01 78); --cb: oklch(0.41 0.13 255); --sf: oklch(0.91 0.025 250); --fd: 'Instrument Serif', Georgia, serif; --fb: 'Newsreader Variable', Georgia, serif; --fm: 'JetBrains Mono Variable', monospace; }
    :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--fb); }
  }
  @layer layout {
    .console { max-width: 74rem; margin: 0 auto; padding: clamp(1.1rem, 3vw, 2.2rem); box-sizing: border-box; display: grid; gap: 1rem; }
    .head, .row { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 0.65rem; }
    .head { padding-bottom: 0.8rem; border-bottom: 1px solid var(--ink); }
    .meta { font: 600 0.72rem/1.2 var(--fm); color: var(--mut); font-variant-numeric: tabular-nums; }
    h1 { margin: 0.25rem 0 0; font-family: var(--fd); font-size: clamp(2.45rem, 4.2vw, 3.45rem); line-height: 1.02; font-weight: 400; }
    h2 { margin: 0; font-family: var(--fd); font-size: 1.38rem; font-weight: 400; }
    .lead { margin: 0.42rem 0 0; max-width: 40rem; font-size: 1rem; line-height: 1.5; color: var(--ink); }
    .box, .btn, .track { border: 1px solid var(--r); border-radius: 0px; background: var(--s); }
    .tabs { display: flex; flex-wrap: wrap; gap: 0.42rem; }
    .btn { padding: 0.46rem 0.8rem; color: var(--ink); font: 600 0.78rem/1 var(--fm); cursor: pointer; }
    .btn.on { background: var(--ink); border-color: var(--ink); color: var(--s); }
    .btn:focus-visible { outline: 2px solid var(--cb); outline-offset: 2px; }
    .pulse { padding: 0.75rem 0.95rem; display: grid; gap: 0.48rem; }
    .freq { color: var(--cb); }
    .track { width: 100%; height: 24px; overflow: hidden; background: var(--sf); }
    .sweep { width: 32%; height: 100%; background: var(--cb); will-change: transform; }
    .stage { min-width: 0; padding: 0.95rem 1.1rem; }
    .stage .row { margin-bottom: 0.7rem; align-items: baseline; }
    .host { width: 100%; height: 256px; }
    @media (prefers-reduced-motion: reduce) { .sweep { animation: none !important; transition: none !important; } }
  }
</style>""",
        )
    )

    return rows


def _verify_worker(item: tuple[str, dict[str, str], str, str]) -> dict[str, Any]:
    rid, files, world, tier = item
    from visual_kinematics_verifier import verify_candidate

    res = verify_candidate(files, aesthetic_world=world, motion_tier=tier)
    rt = res.get("runtime") or {}
    return {
        "id": rid,
        "world": world,
        "tier": tier,
        "passed": bool(res.get("passed")),
        "failure_reasons": res.get("failure_reasons") or [],
        "hygiene_violations": (res.get("hygiene") or {}).get("violations") or [],
        "static_checks": res.get("static_checks") or {},
        "leaked_rafs": rt.get("leaked_rafs_after_unmount", 0),
        "apca_body": rt.get("apca_lc_body"),
        "apca_h1": rt.get("apca_lc_h1"),
        "h1_body_ratio": rt.get("h1_body_ratio"),
        "desktop_overflow": rt.get("desktop_overflow_px"),
        "mobile_overflow": rt.get("mobile_overflow_px"),
        "delta_time": rt.get("delta_time"),
        "reduced_motion_delta": rt.get("reduced_motion_delta"),
    }


def main() -> int:
    t0 = time.perf_counter()
    rows = build_lwc_ts7_rows()
    print(f"[pack_lwc_ts7] Built {len(rows)} lightweight-charts@5.4.0 TS7 apps", flush=True)

    # 1. Policy & forbidden city check
    for r in rows:
        p = check_v9_policy(r)
        if p:
            print("POLICY FAIL:", r["id"], p, flush=True)
            return 1
        blob = json.dumps(r, ensure_ascii=False).lower()
        for city in FORBIDDEN_CITIES:
            if re.search(rf"\b{re.escape(city)}\b", blob):
                print(f"FORBIDDEN CITY LEAK: {r['id']} contains {city!r}", flush=True)
                return 1

    # 2. Strict benchmark leakage firewall
    fw = LeakageFirewall(BENCHMARK_PATHS, n=6, benchmark_fail_threshold=0.55)
    leak_rep = fw.check_corpus(rows, check_intra_clones=True)
    if leak_rep["leaks"] or leak_rep["entity_leaks"] or leak_rep["clones"]:
        print("LEAKAGE/CLONE FAIL:", json.dumps(leak_rep, indent=2), flush=True)
        return 1
    print("[pack_lwc_ts7] Leakage firewall: 0 leaks, 0 entity leaks, 0 n-gram clones", flush=True)

    # 3. 5-shingle alpha-renamed dedup (must be 6/6 unique clusters == 1.000x)
    dedup, dstats = cluster_dedup_rows(rows, threshold=0.70, max_per_cluster=1)
    print(f"[pack_lwc_ts7] 5-shingle dedup: {dstats}", flush=True)
    if len(dedup) != len(rows) or dstats["unique_code_clusters"] != len(rows):
        print(f"CLONE DETECTED: {len(dedup)}/{len(rows)} ({dstats})", flush=True)
        return 1

    # 4. Exact Qwen3.8 assistant token count check (<= 2,650 target, <= 2,750 hard cap)
    from vlm_trajectory_format import encode_sft_example, load_qwen38_processor, verify_chat_template_pin

    verify_chat_template_pin(PROC_DIR)
    proc = load_qwen38_processor(PROC_DIR)
    max_sup = 0
    over: list[tuple[str, int]] = []
    for r in rows:
        enc = encode_sft_example(proc, r, max_seq_len=16384, image_root=REPO_ROOT, require_nonempty_think=True)
        sup = int(enc["supervised_token_count"])
        max_sup = max(max_sup, sup)
        print(f"  [tok] {r['id']}: {sup} supervised tokens", flush=True)
        if sup > 2650:
            over.append((r["id"], sup))
    if over:
        print(f"OVER-LENGTH (>2650): {over}", flush=True)
        return 1
    print(f"[pack_lwc_ts7] Qwen3.8 tokenization OK: max_supervised_tokens={max_sup} <= 2650", flush=True)

    # 5. Real @sveltejs/mcp svelte-autofixer (6/6 0-issue clean)
    items = [
        {"id": r["id"], "filename": "App.svelte", "code": extract_files_from_row(r)["src/App.svelte"]}
        for r in rows
    ]
    in_p = Path("/tmp/v9_pack_lwc_af_in.json")
    out_p = Path("/tmp/v9_pack_lwc_af_out.json")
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
        f"[pack_lwc_ts7] Real @sveltejs/mcp svelte-autofixer: {len(items) - len(bad_af)}/{len(items)} 0-issue clean "
        f"(fully_clean={af_rep.get('fully_clean_count')}/{len(items)})",
        flush=True,
    )
    if bad_af:
        for b in bad_af:
            print("  AF BAD:", b["id"], b["issues"], flush=True)
        return 1

    # 6. 100% LIVE `visual_kinematics_verifier.verify_candidate(files, aesthetic_world=world, motion_tier=tier)`
    jobs = [
        (r["id"], extract_files_from_row(r), WORLD_BY_ID[r["id"]], str(r["motion_tier"]))
        for r in rows
    ]
    print(
        f"[pack_lwc_ts7] Running 100% LIVE verify_candidate on {len(jobs)} apps (2 workers)...",
        flush=True,
    )
    v_res: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        futs = [pool.submit(_verify_worker, j) for j in jobs]
        for fut in as_completed(futs):
            rec = fut.result()
            extra_fails: list[str] = []
            apca_b = rec.get("apca_body")
            ratio = rec.get("h1_body_ratio")
            min_ratio = 2.3 if rec["tier"] == "T1" else 1.7
            if apca_b is None or apca_b < 68.0:
                extra_fails.append(f"apca_body_below_68:{apca_b}")
            if ratio is None or ratio < min_ratio:
                extra_fails.append(f"h1_ratio_below_{min_ratio}:{ratio}")
            if extra_fails:
                rec["passed"] = False
                rec["failure_reasons"].extend(extra_fails)
            v_res.append(rec)
            apca_s = f"{rec['apca_body']:.1f}" if rec["apca_body"] is not None else "None"
            rat_s = f"{rec['h1_body_ratio']:.2f}" if rec["h1_body_ratio"] is not None else "None"
            dt_s = f"{rec['delta_time']:.4f}" if rec["delta_time"] is not None else "None"
            rm_s = f"{rec['reduced_motion_delta']:.4f}" if rec["reduced_motion_delta"] is not None else "None"
            print(
                f"  [{'PASS' if rec['passed'] else 'FAIL'}] {rec['id']} ({rec['tier']}, {rec['world']}) "
                f"apca_b={apca_s} ratio={rat_s} "
                f"ov=({rec['desktop_overflow']},{rec['mobile_overflow']}) "
                f"dt={dt_s} rm={rm_s} "
                f"raf={rec['leaked_rafs']} {rec['failure_reasons']}",
                flush=True,
            )
            if not rec["passed"]:
                if rec["hygiene_violations"]:
                    print("    HYGIENE:", rec["hygiene_violations"], flush=True)
                for k, sc in (rec["static_checks"] or {}).items():
                    if not sc.get("ok"):
                        print(f"    STATIC {k}:", sc.get("stderr", "")[-400:], flush=True)

    failed = [x for x in v_res if not x["passed"]]
    print(
        f"[pack_lwc_ts7] Live verify_candidate: {len(v_res) - len(failed)}/{len(v_res)} PASS in {time.perf_counter() - t0:.1f}s",
        flush=True,
    )
    if failed:
        return 1

    out_path = OUT_DIR / "pack_lwc_ts7.jsonl"
    write_jsonl(out_path, rows)
    print(f"[pack_lwc_ts7] CERTIFIED & WROTE {len(rows)} rows -> {out_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
