#!/usr/bin/env python3
"""Author & 100% live-verify Forge-Design-27B v9 Bulletproof LWC + GSAP Pack.

Outputs `/Users/billyribeiro/forge-design-27b/data/release_v9/staging/pack_lwc_gsap_bulletproof.jsonl`
containing 10 genuinely diverse, compact (1,800-2,700 supervised tokens) single-file Svelte 5.60.2 +
TypeScript 7 (`svelte-check --tsgo`) apps:

  Group A — 5x T0 Enterprise `lightweight-charts@5.4.0` Dashboards (`eval_bucket="enterprise_editorial"`):
    01. Umgeni Bulk Sugar Terminal · Durban   — Sucrose Export Basis & Parity Curve    (T0, Daylight, Area + Line)
    02. Oga Geothermal Dispatch · Akita       — Wellhead Steam Pressure OHLC Desk      (T0, Dark, Candlestick + Histogram)
    03. Consorzio Agrumario · Palermo         — Citrus Cold-Chain Deviation Baseline   (T0, Daylight, Baseline + PriceLine)
    04. Terminal Altamira Aromatics · Tampico — Tank-Farm Throughput & Margin Spread   (T0, Dark, Histogram + Area)
    05. Sarawak Canopy Registry · Kuching     — Tropical Carbon Vintage Settlement     (T0, Daylight, Bar + Area)

  Group B — 5x T2 GSAP + ScrollTrigger Editorial Monographs (`eval_bucket="motion_webgl"`):
    06. Qalam Scriptorium · Córdoba           — Maghribi Geometric Reed-Pen Monograph  (T2, Dark)
    07. Fonderia Epigrafica · Urbino          — Renaissance Stonecut Epigraphy Folio   (T2, Daylight)
    08. Ganga Handloom Archive · Kanpur       — Pit-Loom Warp & Shuttle Almanac        (T2, Daylight)
    09. Fort St. Elmo Pharos · Valletta       — Catadioptric Fresnel Prism Monograph   (T2, Dark)
    10. Waitaki Typographic Press · Oamaru    — Wood-Type Broadsheet & Brayer Journal  (T2, Daylight)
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
OUT_PATH = STAGING_DIR / "pack_lwc_gsap_bulletproof.jsonl"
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
    "verona",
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
# 01. Umgeni Bulk Sugar Terminal · Durban (LWC T0 Daylight — Area + Line)
# =============================================================================
def build_01_durban_sugar_terminal() -> dict[str, Any]:
    prompt = (
        "Build a daylight T0 bulk sugar export terminal desk for Umgeni Bulk Sugar Terminal in Durban "
        "using Svelte 5.60, TypeScript 7, and `lightweight-charts` v5.4 (`AreaSeries` paired with a dashed "
        "`LineSeries` export parity benchmark). Mount the chart strictly on a `<div>` via `{@attach chartAttach}` "
        "(`Attachment<HTMLDivElement>`), import `ColorType` as a value and `IChartApi`, `ISeriesApi`, "
        "`UTCTimestamp`, `Time` with `import type`, keep datasets in `$state.raw`, render KPI cards with "
        "`{#snippet}`/`{@render}`, track crosshair `Time`, clean up with `ResizeObserver` + `chart.remove()`, "
        "and include a semantic berth loading `<table>` with `tabular-nums`. Style with warm cane-parchment "
        "and deep emerald OKLCH tokens (0px corners, zero blur), Fraunces Variable display, Rethink Sans "
        "Variable copy, and JetBrains Mono Variable figures."
    )
    think = (
        "Durban Sugar Desk: daylight parchment/emerald OKLCH (`0px`), Fraunces/Rethink Sans/JetBrains Mono. "
        "`{@attach chartAttach}` on `<div>` (`ColorType.Solid`, `import type` with `Time`), `AreaSeries` + dashed "
        "`LineSeries`, `$state.raw`, `{#snippet}` KPIs, `ResizeObserver`, `chart.remove()`, tabular-nums table."
    )
    code = r"""<script lang="ts">
  import { AreaSeries, ColorType, createChart, LineSeries, LineStyle } from 'lightweight-charts';
  import type { IChartApi, ISeriesApi, Time, UTCTimestamp } from 'lightweight-charts';
  import type { Attachment } from 'svelte/attachments';

  type Grade = 'vhp' | 'ref' | 'mol';
  interface Pt { time: UTCTimestamp; fob: number; par: number; }
  const GR = { vhp: ['VHP Raw', 438, 446, 'Silo A2'], ref: ['ICUMSA 45', 542, 534, 'Silo B1'], mol: ['Molasses', 186, 192, 'Tank M4'] } as const;
  const QY = [{ q: 'MAY-01', g: 'vhp' as Grade, v: 'MV Tugela', mt: 28400, p: '99.4°Z' }, { q: 'MAY-03', g: 'ref' as Grade, v: 'MV Berea', mt: 16200, p: '99.8°Z' }, { q: 'MAY-05', g: 'mol' as Grade, v: 'MT Bluff', mt: 11850, p: '52.1°Bx' }] as const;
  const mk = (g: Grade, n: number): readonly Pt[] => Array.from({ length: n }, (_, i) => ({ time: (1761955200 + i * 86400) as UTCTimestamp, fob: +(GR[g][1] + Math.sin(i * 0.34) * 14 + Math.cos(i * 0.16) * 7 + i * 0.4).toFixed(2), par: +(GR[g][2] + Math.sin(i * 0.12) * 5 + i * 0.3).toFixed(2) }));

  let grade = $state<Grade>('vhp'), span = $state<30 | 60>(30), curT = $state<Time | null>(null);
  let pts = $state.raw<readonly Pt[]>(mk('vhp', 30));
  const spec = $derived(GR[grade]), tip = $derived(pts[pts.length - 1]), spread = $derived(+(tip.fob - tip.par).toFixed(2));
  const rf = { c: null as IChartApi | null, a: null as ISeriesApi<'Area'> | null, l: null as ISeriesApi<'Line'> | null };

  $effect(() => {
    const d = pts; if (!rf.c || !rf.a || !rf.l) return;
    rf.a.setData(d.map((p) => ({ time: p.time, value: p.fob })));
    rf.l.setData(d.map((p) => ({ time: p.time, value: p.par })));
    rf.c.timeScale().fitContent();
  });

  const chartAttach: Attachment<HTMLDivElement> = (node) => {
    const chart: IChartApi = createChart(node, {
      width: Math.max(260, Math.floor(node.clientWidth)), height: 266,
      layout: { background: { type: ColorType.Solid, color: 'rgb(252,249,242)' }, textColor: 'rgb(20,38,30)' },
      grid: { vertLines: { color: 'rgb(218,214,200)' }, horzLines: { color: 'rgb(218,214,200)' } },
      rightPriceScale: { borderColor: 'rgb(148,154,140)' },
    });
    rf.c = chart;
    rf.a = chart.addSeries(AreaSeries, { lineColor: 'rgb(19,106,76)', topColor: 'rgba(19,106,76,0.46)', bottomColor: 'rgba(19,106,76,0.14)' });
    rf.l = chart.addSeries(LineSeries, { color: 'rgb(176,78,34)', lineStyle: LineStyle.Dashed });
    chart.subscribeCrosshairMove((p) => { curT = p.time ?? null; });
    const ro = new ResizeObserver((e) => { const w = e[0]?.contentRect.width; if (w && w > 0) chart.applyOptions({ width: Math.floor(w) }); });
    ro.observe(node);
    return () => { ro.disconnect(); rf.c = rf.a = rf.l = null; chart.remove(); };
  };
</script>

{#snippet kpi(k: string, v: string)}<article class="kp"><span class="mn">{k}</span><strong>{v}</strong></article>{/snippet}

<main class="dk">
  <header class="hd">
    <div><span class="mn ac">UMGENI SUGAR · DURBAN</span><h1>Sucrose Export Basis</h1><p>Maydon Wharf FOB settlement against Indian Ocean parity.</p></div>
    <div class="gp" role="group" aria-label="Grade">{#each (['vhp', 'ref', 'mol'] as const) as k (k)}<button type="button" class={['bt', grade === k && 'on']} onclick={() => { grade = k; pts = mk(k, span); }}>{GR[k][0]}</button>{/each}</div>
  </header>
  <section class="rb" aria-label="KPIs">{@render kpi('FOB', `$${tip.fob}`)}{@render kpi('PARITY', `$${tip.par}`)}{@render kpi('BASIS', `${spread >= 0 ? '+' : ''}$${spread}`)}{@render kpi(spec[3], curT ? String(curT) : 'Spot')}</section>
  <div class="sp">
    <section class="pn">
      <div class="br"><h2>{spec[0]} ($/MT)</h2><div class="gp">{#each ([30, 60] as const) as d (d)}<button type="button" class={['bt sm', span === d && 'on']} onclick={() => { span = d; pts = mk(grade, d); }}>{d}D</button>{/each}</div></div>
      <div class="ch" {@attach chartAttach}></div>
    </section>
    <section class="pn">
      <h2>Wharf Queue</h2>
      <div class="tw"><table>
        <thead><tr><th>Berth</th><th>Vessel</th><th>MT</th><th>Pol</th></tr></thead>
        <tbody>{#each QY as r (r.q)}<tr class={[r.g === grade && 'hi']}><td class="mn">{r.q}</td><td>{r.v}</td><td class="mn rt">{r.mt.toLocaleString()}</td><td class="mn rt">{r.p}</td></tr>{/each}</tbody>
      </table></div>
    </section>
  </div>
</main>

<style>
  :global(:root){--bg:oklch(.97 .01 88);--sf:oklch(.99 .005 88);--ink:oklch(.16 .03 162);--mut:oklch(.28 .02 160);--acc:oklch(.39 .11 160);--ln:oklch(.79 .015 92);--fd:'Fraunces Variable',serif;--fm:'JetBrains Mono Variable',monospace}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .dk{max-width:76rem;margin:0 auto;padding:1.1rem;box-sizing:border-box;display:grid;gap:.65rem}
  .hd,.br,.gp{display:flex;flex-wrap:wrap;gap:.3rem;justify-content:space-between;align-items:center}
  .hd{padding-bottom:.5rem;border-bottom:2px solid var(--ink)}
  .br{margin-bottom:.34rem}
  .mn,.kp strong,th{font-family:var(--fm)}
  .mn{font-size:.69rem;font-weight:600;color:var(--mut)}
  .ac{color:var(--acc)}
  h1,h2,p{margin:0}
  h1{font:600 clamp(2.1rem,3.3vw,2.6rem)/1.03 var(--fd)}
  h2{font:600 1.04rem/1.2 var(--fd);margin-bottom:.32rem}
  .br h2{margin-bottom:0}
  .hd p{margin-top:.12rem;font-size:.94rem;color:var(--mut)}
  .bt,.kp,.pn{border:1px solid var(--ln);border-radius:0px;background:var(--sf);color:var(--ink)}
  .bt{padding:.34rem .54rem;font:600 .8rem/1 inherit;cursor:pointer}
  .bt.sm{padding:.24rem .4rem;font-family:var(--fm);font-size:.72rem}
  .bt.on{background:var(--acc);border-color:var(--acc);color:var(--sf)}
  .rb{display:grid;grid-template-columns:repeat(4,1fr);gap:.4rem}
  .kp{padding:.48rem .58rem;display:grid;gap:.06rem}
  .kp strong{font-size:1.1rem;font-variant-numeric:tabular-nums}
  .sp{display:grid;grid-template-columns:1.35fr 1fr;gap:.58rem;align-items:start}
  .pn{min-width:0;padding:.68rem .76rem}
  .ch{width:100%;height:266px}
  .tw{overflow-x:auto}
  table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
  th,td{padding:.36rem .4rem;text-align:left;border-bottom:1px solid var(--ln);font-size:.84rem;white-space:nowrap}
  th{font-size:.68rem;text-transform:uppercase;color:var(--mut);background:oklch(.94 .01 90)}
  tr.hi td{background:oklch(.92 .03 156);font-weight:600}
  .rt{text-align:right}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:900px){.sp{grid-template-columns:1fr}.rb{grid-template-columns:1fr 1fr}}
</style>"""
    return _make_row("v9_lwc_bp_01_durban_sugar_terminal", "T0", "enterprise_editorial", prompt, think, code)


# =============================================================================
# 02. Oga Geothermal Dispatch · Akita (LWC T0 Dark — Candlestick + Histogram)
# =============================================================================
def build_02_akita_geothermal_ohlc() -> dict[str, Any]:
    prompt = (
        "Design a dark-mode T0 binary-cycle geothermal steam dispatch desk for Oga Geothermal Dispatch in "
        "Akita using Svelte 5.60, TypeScript 7, and `lightweight-charts` v5.4 (`CandlestickSeries` wellhead "
        "pressure OHLC paired with `HistogramSeries` steam mass flow). Mount the chart on a `<div>` with "
        "`{@attach chartAttach}` (`Attachment<HTMLDivElement>`), use `ColorType.Solid`, `import type` for "
        "`IChartApi`/`ISeriesApi`/`UTCTimestamp`/`Time`, `$state.raw` bars, `{#snippet}`/`{@render}` metric "
        "rows, crosshair `Time` readout, `ResizeObserver`, `chart.remove()`, and a tabular-nums wellhead "
        "`<table>`. Style with volcanic slate and sulphur-amber OKLCH tokens (2px corners, zero blur), "
        "Space Grotesk Variable headings, Plus Jakarta Sans Variable prose, and JetBrains Mono Variable specs."
    )
    think = (
        "Akita Geothermal: dark slate/amber OKLCH (`2px`), `{@attach chartAttach}` on `<div>` (`ColorType.Solid`, "
        "`import type` + `Time`), `CandlestickSeries` + `HistogramSeries`, `$state.raw`, `{#snippet}` stats, `ResizeObserver`, `chart.remove()`, table."
    )
    code = r"""<script lang="ts">
  import { CandlestickSeries, ColorType, createChart, HistogramSeries } from 'lightweight-charts';
  import type { IChartApi, ISeriesApi, Time, UTCTimestamp } from 'lightweight-charts';
  import type { Attachment } from 'svelte/attachments';

  type Fld = 's' | 'u' | 'y';
  interface Bar { time: UTCTimestamp; o: number; h: number; l: number; c: number; fl: number; }
  const FL = { s: ['Sumikawa', '2,180m', 14.8, 50], u: ['Uenotai', '1,840m', 11.4, 29], y: ['Yanaizu', '2,490m', 17.2, 65] } as const;
  const WL = [{ id: 'AK-S4', f: 's' as Fld, st: 'Online', b: '15.2', mw: 26 }, { id: 'AK-U1', f: 'u' as Fld, st: 'Throttle', b: '11.6', mw: 19 }, { id: 'AK-Y7', f: 'y' as Fld, st: 'Online', b: '17.8', mw: 38 }] as const;

  function gen(f: Fld, n: number): readonly Bar[] {
    let p: number = FL[f][2];
    return Array.from({ length: n }, (_, i) => {
      const d = Math.sin(i * 0.48 + f.charCodeAt(0)) * 0.8 + Math.cos(i * 0.22) * 0.4, o = +p.toFixed(2), c = +(o + d).toFixed(2); p = c;
      return { time: (1762473600 + i * 86400) as UTCTimestamp, o, h: +(Math.max(o, c) + 0.5).toFixed(2), l: +(Math.min(o, c) - 0.5).toFixed(2), c, fl: Math.round(240 + Math.abs(d) * 120) };
    });
  }

  let field = $state<Fld>('s'), span = $state<28 | 56>(28), curT = $state<Time | null>(null);
  let bars = $state.raw<readonly Bar[]>(gen('s', 28));
  const meta = $derived(FL[field]), tip = $derived(bars[bars.length - 1]), chg = $derived(+(tip.c - tip.o).toFixed(2));
  const sl = { ch: null as IChartApi | null, cd: null as ISeriesApi<'Candlestick'> | null, vl: null as ISeriesApi<'Histogram'> | null };

  $effect(() => {
    const d = bars; if (!sl.ch || !sl.cd || !sl.vl) return;
    sl.cd.setData(d.map((b) => ({ time: b.time, open: b.o, high: b.h, low: b.l, close: b.c })));
    sl.vl.setData(d.map((b) => ({ time: b.time, value: b.fl, color: b.c >= b.o ? 'rgba(232,178,56,.56)' : 'rgba(98,176,196,.52)' })));
    sl.ch.timeScale().fitContent();
  });

  const chartAttach: Attachment<HTMLDivElement> = (host) => {
    const chart: IChartApi = createChart(host, {
      width: Math.max(260, Math.floor(host.clientWidth)), height: 264,
      layout: { background: { type: ColorType.Solid, color: 'rgb(20,23,28)' }, textColor: 'rgb(232,235,238)' },
      grid: { vertLines: { color: 'rgb(44,50,60)' }, horzLines: { color: 'rgb(44,50,60)' } },
      rightPriceScale: { borderColor: 'rgb(88,96,110)' },
    });
    sl.ch = chart;
    sl.cd = chart.addSeries(CandlestickSeries, { upColor: 'rgb(236,184,64)', downColor: 'rgb(104,186,204)', borderVisible: false });
    sl.vl = chart.addSeries(HistogramSeries, { priceFormat: { type: 'volume' }, priceScaleId: '' });
    sl.vl.priceScale().applyOptions({ scaleMargins: { top: 0.64, bottom: 0 } });
    chart.subscribeCrosshairMove((e) => { curT = e.time ?? null; });
    const ro = new ResizeObserver((ls) => { const w = ls[0]?.contentRect.width; if (w && w > 0) chart.applyOptions({ width: Math.floor(w) }); });
    ro.observe(host);
    return () => { ro.disconnect(); sl.ch = sl.cd = sl.vl = null; chart.remove(); };
  };
</script>

{#snippet statRow(k: string, v: string)}<div class="st"><span class="mn">{k}</span><strong>{v}</strong></div>{/snippet}

<div class="sh">
  <aside class="rl">
    <header class="br"><span class="mn ac">OGA · AKITA</span><h1>Steam Pressure</h1><p>Borehole pressure candles and flow.</p></header>
    <div class="fl" role="group" aria-label="Field">{#each (['s', 'u', 'y'] as const) as f (f)}<button type="button" class={['fb', field === f && 'on']} onclick={() => { field = f; bars = gen(f, span); }}>{FL[f][0]} · {FL[f][3]}MW</button>{/each}</div>
    <div class="ss">{@render statRow('BAR', `${tip.c}MPa`)}{@render statRow('CHG', `${chg >= 0 ? '+' : ''}${chg}`)}{@render statRow('TIME', curT ? String(curT) : 'Live')}</div>
  </aside>
  <main class="wk">
    <section class="pn">
      <div class="ph"><h2>{meta[0]} OHLC</h2><div class="sp">{#each ([28, 56] as const) as n (n)}<button type="button" class={['sb', span === n && 'on']} onclick={() => { span = n; bars = gen(field, n); }}>{n}D</button>{/each}</div></div>
      <div class="ch" {@attach chartAttach}></div>
    </section>
    <section class="pn">
      <h2>Wellhead Manifold</h2>
      <div class="tw"><table>
        <thead><tr><th>Well</th><th>State</th><th>Bar</th><th>MW</th></tr></thead>
        <tbody>{#each WL as w (w.id)}<tr class={[w.f === field && 'hi']}><td class="mn">{w.id}</td><td>{w.st}</td><td class="mn rt">{w.b}</td><td class="mn rt">{w.mw}</td></tr>{/each}</tbody>
      </table></div>
    </section>
  </main>
</div>

<style>
  :global(:root){--bg:oklch(.13 .01 255);--pn:oklch(.17 .01 255);--ink:oklch(.96 .01 90);--mut:oklch(.86 .01 90);--acc:oklch(.80 .14 82);--ln:oklch(.33 .02 255);--fd:'Space Grotesk Variable',sans-serif;--fm:'JetBrains Mono Variable',monospace}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  .sh{max-width:76rem;margin:0 auto;padding:1rem;box-sizing:border-box;display:grid;grid-template-columns:16rem minmax(0,1fr);gap:.6rem;align-items:start}
  .rl,.pn,.fb,.st,.sb{border:1px solid var(--ln);border-radius:2px}
  .rl,.pn{background:var(--pn);padding:.66rem}
  .rl,.wk,.fl,.ss{display:grid;gap:.36rem;min-width:0}
  .mn,.st strong,.sb,th{font-family:var(--fm)}
  .mn{font-size:.69rem;font-weight:600;color:var(--mut)}
  .ac{color:var(--acc)}
  h1,h2,p{margin:0}
  h1{font:700 clamp(2rem,2.8vw,2.4rem)/1.04 var(--fd)}
  h2{font:700 1.02rem/1.2 var(--fd);margin-bottom:.28rem}
  .ph h2{margin:0}
  .br p{font-size:.92rem;color:var(--mut)}
  .fb,.st,.sb{background:var(--bg);color:var(--ink);padding:.36rem .46rem}
  .fb,.sb{cursor:pointer;font-weight:600}
  .fb{text-align:left;font-size:.82rem}
  .fb.on,.sb.on{background:var(--acc);border-color:var(--acc);color:var(--bg)}
  .st,.ph,.sp{display:flex;gap:.26rem;justify-content:space-between;align-items:center}
  .ph{flex-wrap:wrap;margin-bottom:.32rem}
  .st strong{font-size:.86rem;font-variant-numeric:tabular-nums}
  .sb{padding:.22rem .4rem;font-size:.72rem}
  .ch{width:100%;height:264px}
  .tw{overflow-x:auto}
  table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
  th,td{padding:.34rem .4rem;text-align:left;border-bottom:1px solid var(--ln);font-size:.84rem;white-space:nowrap}
  th{font-size:.68rem;color:var(--mut);background:oklch(.21 .01 255)}
  tr.hi td{background:oklch(.24 .03 84);font-weight:600}
  .rt{text-align:right}
  :focus-visible{outline:2px solid var(--acc)}
  @media(max-width:860px){.sh{grid-template-columns:1fr}.ss{grid-template-columns:1fr 1fr}}
</style>"""
    return _make_row("v9_lwc_bp_02_akita_geothermal_ohlc", "T0", "enterprise_editorial", prompt, think, code)


# =============================================================================
# 03. Consorzio Agrumario · Palermo (LWC T0 Daylight — Baseline + PriceLine)
# =============================================================================
def build_03_palermo_citrus_coldchain() -> dict[str, Any]:
    prompt = (
        "Create a daylight T0 reefer cold-chain compliance monitor for Consorzio Agrumario in Palermo using "
        "Svelte 5.60, TypeScript 7, and `lightweight-charts` v5.4 (`BaselineSeries` splitting emerald below "
        "ceiling and blood-orange above ceiling, with `createPriceLine`). Attach via `{@attach chartAttach}` "
        "(`Attachment<HTMLDivElement>` on a `<div>`), import `ColorType`/`BaselineSeries`/`LineStyle` as values "
        "and `IChartApi`/`ISeriesApi`/`UTCTimestamp`/`Time` with `import type`, keep thermal readings in "
        "`$state.raw`, render KPI blocks with `{#snippet}`/`{@render}`, dispose with `ResizeObserver` + "
        "`chart.remove()`, and provide a sortable tabular-nums container `<table>`. Style with limestone-ivory "
        "and blood-orange OKLCH tokens (1px corners, zero blur), Newsreader Variable display, Archivo Variable "
        "copy, and JetBrains Mono Variable numbers."
    )
    think = (
        "Palermo Citrus: daylight limestone/vermilion OKLCH (`1px`), `{@attach chartAttach}` on `<div>` (`ColorType.Solid`, "
        "`import type` + `Time`), `BaselineSeries` + `createPriceLine`, `$state.raw`, `{#snippet}` KPIs, `ResizeObserver`, `chart.remove()`, table."
    )
    code = r"""<script lang="ts">
  import { BaselineSeries, ColorType, createChart, LineStyle } from 'lightweight-charts';
  import type { IChartApi, IPriceLine, ISeriesApi, Time, UTCTimestamp } from 'lightweight-charts';
  import type { Attachment } from 'svelte/attachments';

  type Cor = 'c' | 'e' | 'r';
  interface Pt { time: UTCTimestamp; value: number; }
  const CR = { c: ["Conca d'Oro", 4.1], e: ['Etna Sud', 3.7], r: ['Ribera', 4.4] } as const;
  const RF = [{ u: 'PMO-204', c: 'c' as Cor, cr: 1480, pk: 4.38 }, { u: 'PMO-219', c: 'e' as Cor, cr: 1220, pk: 4.05 }, { u: 'PMO-231', c: 'r' as Cor, cr: 1640, pk: 4.74 }] as const;
  const mk = (c: Cor): readonly Pt[] => Array.from({ length: 40 }, (_, i) => ({ time: (1763164800 + i * 86400) as UTCTimestamp, value: +(CR[c][1] + Math.sin(i * 0.38) * 0.72 + Math.cos(i * 0.2) * 0.3).toFixed(2) }));

  let corr = $state<Cor>('c'), lim = $state<3.8 | 4.2 | 4.6>(4.2), asc = $state(true), curT = $state<Time | null>(null);
  let temps = $state.raw<readonly Pt[]>(mk('c'));
  const info = $derived(CR[corr]), cur = $derived(temps[temps.length - 1].value);
  const hits = $derived(temps.filter((p) => p.value > lim).length);
  const rows = $derived([...RF].sort((a, b) => (asc ? a.pk - b.pk : b.pk - a.pk)));
  const st = { c: null as IChartApi | null, s: null as ISeriesApi<'Baseline'> | null, pl: null as IPriceLine | null };

  $effect(() => {
    const pts = temps, cap = lim; if (!st.c || !st.s) return;
    st.s.applyOptions({ baseValue: { type: 'price', price: cap } });
    st.s.setData([...pts]);
    if (st.pl) st.s.removePriceLine(st.pl);
    st.pl = st.s.createPriceLine({ price: cap, color: 'rgb(168,54,28)', lineStyle: LineStyle.Dotted, title: 'MAX' });
    st.c.timeScale().fitContent();
  });

  const chartAttach: Attachment<HTMLDivElement> = (el) => {
    const chart: IChartApi = createChart(el, {
      width: Math.max(260, Math.floor(el.clientWidth)), height: 260,
      layout: { background: { type: ColorType.Solid, color: 'rgb(253,250,245)' }, textColor: 'rgb(30,24,20)' },
      grid: { vertLines: { color: 'rgb(222,214,202)' }, horzLines: { color: 'rgb(222,214,202)' } },
      rightPriceScale: { borderColor: 'rgb(156,144,130)' },
    });
    st.c = chart;
    st.s = chart.addSeries(BaselineSeries, { baseValue: { type: 'price', price: 4.2 }, topLineColor: 'rgb(188,58,28)', topFillColor1: 'rgba(188,58,28,.44)', topFillColor2: 'rgba(188,58,28,.14)', bottomLineColor: 'rgb(42,118,68)', bottomFillColor1: 'rgba(42,118,68,.14)', bottomFillColor2: 'rgba(42,118,68,.42)' });
    chart.subscribeCrosshairMove((e) => { curT = e.time ?? null; });
    const ro = new ResizeObserver((e) => { const w = e[0]?.contentRect.width; if (w && w > 0) chart.applyOptions({ width: Math.floor(w) }); });
    ro.observe(el);
    return () => { ro.disconnect(); st.c = st.s = st.pl = null; chart.remove(); };
  };
</script>

{#snippet kpi(k: string, v: string)}<article class="kb"><span class="mn">{k}</span><strong>{v}</strong></article>{/snippet}

<main class="wp">
  <header class="tp">
    <div><span class="mn ac">AGRUMARIO · PALERMO</span><h1>Citrus Cold-Chain</h1><p>Reefer thermal excursions for Sicilian citrus exports.</p></div>
    <div class="sg" role="group" aria-label="Corridor">{#each (['c', 'e', 'r'] as const) as c (c)}<button type="button" class={['bt', corr === c && 'on']} onclick={() => { corr = c; temps = mk(c); }}>{CR[c][0]}</button>{/each}</div>
  </header>
  <section class="bx">
    <div class="hd">
      <h2>{info[0]} ({curT ? String(curT) : 'Live'})</h2>
      <div class="sg">{#each ([3.8, 4.2, 4.6] as const) as v (v)}<button type="button" class={['bt sm', lim === v && 'on']} onclick={() => (lim = v)}>{v}°C</button>{/each}</div>
    </div>
    <div class="ch" {@attach chartAttach}></div>
  </section>
  <div class="lw">
    <section class="ks" aria-label="KPIs">{@render kpi('CORE', `${cur}°C`)}{@render kpi('CAP', `${lim}°C`)}{@render kpi('HITS', `${hits}/${temps.length}`)}</section>
    <section class="bx">
      <div class="hd"><h2>Reefer Ledger</h2><button type="button" class="bt sm" onclick={() => (asc = !asc)}>{asc ? 'Peak ↑' : 'Peak ↓'}</button></div>
      <div class="tw"><table>
        <thead><tr><th>Unit</th><th>Corridor</th><th>Crates</th><th>Peak</th></tr></thead>
        <tbody>{#each rows as r (r.u)}<tr class={[r.c === corr && 'hi']}><td class="mn">{r.u}</td><td>{CR[r.c][0]}</td><td class="mn rt">{r.cr.toLocaleString()}</td><td class="mn rt">{r.pk}°C</td></tr>{/each}</tbody>
      </table></div>
    </section>
  </div>
</main>

<style>
  :global(:root){--bg:oklch(.97 .01 74);--sf:oklch(.99 .004 74);--ink:oklch(.17 .02 38);--mut:oklch(.29 .02 38);--acc:oklch(.44 .15 32);--ln:oklch(.80 .015 70);--fd:'Newsreader Variable',serif;--fm:'JetBrains Mono Variable',monospace}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Archivo Variable',sans-serif}
  .wp{max-width:76rem;margin:0 auto;padding:1.1rem;box-sizing:border-box;display:grid;gap:.65rem}
  .tp,.hd,.sg{display:flex;flex-wrap:wrap;gap:.3rem;justify-content:space-between;align-items:center}
  .tp{padding-bottom:.5rem;border-bottom:2px solid var(--ink)}
  .hd{margin-bottom:.34rem}
  .mn,.kb strong,th{font-family:var(--fm)}
  .mn{font-size:.69rem;font-weight:600;color:var(--mut)}
  .ac{color:var(--acc)}
  h1,h2,p{margin:0}
  h1{font:600 clamp(2.15rem,3.4vw,2.6rem)/1.03 var(--fd)}
  h2{font:600 1.04rem/1.2 var(--fd)}
  .tp p{margin-top:.12rem;font-size:.94rem;color:var(--mut)}
  .bt,.bx,.kb{border:1px solid var(--ln);border-radius:1px;background:var(--sf);color:var(--ink)}
  .bt{padding:.34rem .54rem;font:600 .8rem/1 inherit;cursor:pointer}
  .bt.sm{padding:.24rem .4rem;font-family:var(--fm);font-size:.72rem}
  .bt.on{background:var(--acc);border-color:var(--acc);color:var(--sf)}
  .bx{min-width:0;padding:.68rem .76rem}
  .ch{width:100%;height:260px}
  .lw{display:grid;grid-template-columns:14rem minmax(0,1fr);gap:.58rem;align-items:start}
  .ks{display:grid;gap:.36rem}
  .kb{padding:.48rem .58rem;display:grid;gap:.05rem}
  .kb strong{font-size:1.1rem;font-variant-numeric:tabular-nums}
  .tw{overflow-x:auto}
  table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
  th,td{padding:.36rem .4rem;text-align:left;border-bottom:1px solid var(--ln);font-size:.84rem;white-space:nowrap}
  th{font-size:.68rem;text-transform:uppercase;color:var(--mut);background:oklch(.94 .01 72)}
  tr.hi td{background:oklch(.93 .03 42);font-weight:600}
  .rt{text-align:right}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.lw{grid-template-columns:1fr}.ks{grid-template-columns:repeat(3,1fr)}}
</style>"""
    return _make_row("v9_lwc_bp_03_palermo_citrus_coldchain", "T0", "enterprise_editorial", prompt, think, code)


# =============================================================================
# 04. Terminal Altamira Aromatics · Tampico (LWC T0 Dark — Histogram + Area)
# =============================================================================
def build_04_tampico_petrochem_spread() -> dict[str, Any]:
    prompt = (
        "Build a dark-mode T0 petrochemical tank-farm throughput and margin workbench for Terminal Altamira "
        "Aromatics in Tampico using Svelte 5.60, TypeScript 7, and `lightweight-charts` v5.4 (`HistogramSeries` "
        "daily barrel loadings paired with an `AreaSeries` crack-spread overlay). Mount via `{@attach chartAttach}` "
        "(`Attachment<HTMLDivElement>` on a `<div>`), use `ColorType.Solid`, `import type` for `IChartApi`, "
        "`ISeriesApi`, `UTCTimestamp`, `Time`, store series arrays in `$state.raw`, render side telemetry tiles "
        "with `{#snippet}`/`{@render}`, dispose with `ResizeObserver` + `chart.remove()`, and display a semantic "
        "tabular-nums parcel `<table>`. Style with Gulf petrol-slate and copper-gold OKLCH tokens (0px corners, "
        "zero blur), Bricolage Grotesque Variable headings, Rethink Sans Variable prose, and JetBrains Mono Variable figures."
    )
    think = (
        "Tampico Aromatics: dark petrol/copper OKLCH (`0px`), `{@attach chartAttach}` on `<div>` (`ColorType.Solid`, "
        "`import type` + `Time`), `AreaSeries` + `HistogramSeries`, `$state.raw`, `{#snippet}` specs, `ResizeObserver`, `chart.remove()`, table."
    )
    code = r"""<script lang="ts">
  import { AreaSeries, ColorType, createChart, HistogramSeries } from 'lightweight-charts';
  import type { IChartApi, ISeriesApi, Time, UTCTimestamp } from 'lightweight-charts';
  import type { Attachment } from 'svelte/attachments';

  type Str = 'px' | 'bz' | 'sm';
  interface Day { time: UTCTimestamp; kb: number; sp: number; }
  const ST = { px: ['Paraxylene', 'TK-108', 34, 142], bz: ['Benzene', 'TK-204', 26, 118], sm: ['Styrene', 'TK-312', 29, 164] } as const;
  const LT = [{ id: 'ALT-701', s: 'px' as Str, j: 'East', kt: 12.4, m: '+$148' }, { id: 'ALT-709', s: 'bz' as Str, j: 'South', kt: 8.6, m: '+$121' }, { id: 'ALT-714', s: 'sm' as Str, j: 'North', kt: 10.2, m: '+$169' }] as const;
  const mk = (s: Str, n: number): readonly Day[] => Array.from({ length: n }, (_, i) => ({ time: (1763596800 + i * 86400) as UTCTimestamp, kb: +(ST[s][2] + Math.sin(i * 0.44) * 7.8).toFixed(1), sp: +(ST[s][3] + Math.sin(i * 0.31) * 18 + i * 0.5).toFixed(2) }));

  let stream = $state<Str>('px'), days = $state<24 | 48>(24), curT = $state<Time | null>(null);
  let recs = $state.raw<readonly Day[]>(mk('px', 24));
  const spec = $derived(ST[stream]), tip = $derived(recs[recs.length - 1]);
  const avg = $derived(+(recs.reduce((a, r) => a + r.kb, 0) / recs.length).toFixed(1));
  const rf = { c: null as IChartApi | null, h: null as ISeriesApi<'Histogram'> | null, a: null as ISeriesApi<'Area'> | null };

  $effect(() => {
    const arr = recs; if (!rf.c || !rf.h || !rf.a) return;
    rf.a.setData(arr.map((r) => ({ time: r.time, value: r.sp })));
    rf.h.setData(arr.map((r) => ({ time: r.time, value: r.kb, color: r.kb >= avg ? 'rgba(78,188,162,.74)' : 'rgba(220,148,74,.7)' })));
    rf.c.timeScale().fitContent();
  });

  const chartAttach: Attachment<HTMLDivElement> = (host) => {
    const chart: IChartApi = createChart(host, {
      width: Math.max(260, Math.floor(host.clientWidth)), height: 264,
      layout: { background: { type: ColorType.Solid, color: 'rgb(14,24,28)' }, textColor: 'rgb(228,238,240)' },
      grid: { vertLines: { color: 'rgb(34,52,58)' }, horzLines: { color: 'rgb(34,52,58)' } },
      rightPriceScale: { borderColor: 'rgb(74,102,110)' },
    });
    rf.c = chart;
    rf.a = chart.addSeries(AreaSeries, { lineColor: 'rgb(232,162,82)', topColor: 'rgba(232,162,82,.4)', bottomColor: 'rgba(232,162,82,.1)' });
    rf.h = chart.addSeries(HistogramSeries, { priceFormat: { type: 'volume' }, priceScaleId: '' });
    rf.h.priceScale().applyOptions({ scaleMargins: { top: 0.6, bottom: 0 } });
    chart.subscribeCrosshairMove((p) => { curT = p.time ?? null; });
    const ro = new ResizeObserver((e) => { const w = e[0]?.contentRect.width; if (w && w > 0) chart.applyOptions({ width: Math.floor(w) }); });
    ro.observe(host);
    return () => { ro.disconnect(); rf.c = rf.h = rf.a = null; chart.remove(); };
  };
</script>

{#snippet cell(k: string, v: string)}<div class="sc"><span class="mn">{k}</span><strong>{v}</strong></div>{/snippet}

<main class="bn">
  <header class="ms">
    <div><span class="mn ac">ALTAMIRA · TAMPICO</span><h1>Aromatics Margin Desk</h1><p>Gulf tank loadings and FOB crack-spread realization.</p></div>
    <div class="rw" role="group" aria-label="Stream">{#each (['px', 'bz', 'sm'] as const) as k (k)}<button type="button" class={['tb', stream === k && 'on']} onclick={() => { stream = k; recs = mk(k, days); }}>{ST[k][0]}</button>{/each}</div>
  </header>
  <div class="dk">
    <section class="pn">
      <div class="br"><h2>{spec[0]} ($/t)</h2><div class="rw">{#each ([24, 48] as const) as d (d)}<button type="button" class={['tb sm', days === d && 'on']} onclick={() => { days = d; recs = mk(stream, d); }}>{d}D</button>{/each}</div></div>
      <div class="ch" {@attach chartAttach}></div>
    </section>
    <aside class="ss" aria-label="Specs">{@render cell('SPREAD', `$${tip.sp}`)}{@render cell('RATE', `${tip.kb}kb/d`)}{@render cell('TANK', spec[1])}{@render cell('TIME', curT ? String(curT) : 'Live')}</aside>
  </div>
  <section class="pn">
    <h2>Export Parcels</h2>
    <div class="tw"><table>
      <thead><tr><th>Parcel</th><th>Stream</th><th>Jetty</th><th>kt</th><th>Margin</th></tr></thead>
      <tbody>{#each LT as r (r.id)}<tr class={[r.s === stream && 'hi']}><td class="mn">{r.id}</td><td>{ST[r.s][0]}</td><td>{r.j}</td><td class="mn rt">{r.kt}</td><td class="mn rt">{r.m}</td></tr>{/each}</tbody>
    </table></div>
  </section>
</main>

<style>
  :global(:root){--bg:oklch(.13 .02 212);--pn:oklch(.17 .02 212);--ink:oklch(.96 .01 92);--mut:oklch(.86 .01 200);--acc:oklch(.78 .13 66);--ln:oklch(.33 .02 210);--fd:'Bricolage Grotesque Variable',sans-serif;--fm:'JetBrains Mono Variable',monospace}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .bn{max-width:76rem;margin:0 auto;padding:1rem;box-sizing:border-box;display:grid;gap:.6rem}
  .ms,.br,.rw{display:flex;flex-wrap:wrap;gap:.28rem;justify-content:space-between;align-items:center}
  .ms{padding-bottom:.46rem;border-bottom:2px solid var(--acc)}
  .br{margin-bottom:.32rem}
  .mn,.sc strong,th{font-family:var(--fm)}
  .mn{font-size:.69rem;font-weight:600;color:var(--mut)}
  .ac{color:var(--acc)}
  h1,h2,p{margin:0}
  h1{font:700 clamp(2.1rem,3.3vw,2.55rem)/1.03 var(--fd)}
  h2{font:700 1.02rem/1.2 var(--fd);margin-bottom:.28rem}
  .br h2{margin:0}
  .ms p{margin-top:.1rem;font-size:.94rem;color:var(--mut)}
  .tb,.pn,.sc{border:1px solid var(--ln);border-radius:0px;background:var(--pn);color:var(--ink)}
  .tb{padding:.32rem .52rem;font:600 .8rem/1 inherit;cursor:pointer}
  .tb.sm{padding:.22rem .38rem;font-family:var(--fm);font-size:.72rem}
  .tb.on{background:var(--acc);border-color:var(--acc);color:var(--bg)}
  .dk{display:grid;grid-template-columns:minmax(0,1fr) 13.5rem;gap:.56rem;align-items:stretch}
  .pn{min-width:0;padding:.66rem .74rem}
  .ch{width:100%;height:264px}
  .ss{display:grid;gap:.32rem;align-content:start}
  .sc{padding:.42rem .52rem;display:grid}
  .sc strong{font-size:.92rem;font-variant-numeric:tabular-nums}
  .tw{overflow-x:auto}
  table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
  th,td{padding:.34rem .4rem;text-align:left;border-bottom:1px solid var(--ln);font-size:.84rem;white-space:nowrap}
  th{font-size:.68rem;text-transform:uppercase;color:var(--mut);background:oklch(.21 .02 212)}
  tr.hi td{background:oklch(.24 .03 196);font-weight:600}
  .rt{text-align:right}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.dk{grid-template-columns:1fr}.ss{grid-template-columns:1fr 1fr}}
</style>"""
    return _make_row("v9_lwc_bp_04_tampico_petrochem_spread", "T0", "enterprise_editorial", prompt, think, code)


# =============================================================================
# 05. Sarawak Canopy Registry · Kuching (LWC T0 Daylight — Bar + Area)
# =============================================================================
def build_05_kuching_timber_carbon() -> dict[str, Any]:
    prompt = (
        "Design a daylight T0 tropical forestry carbon-credit settlement console for Sarawak Canopy Registry in "
        "Kuching using Svelte 5.60, TypeScript 7, and `lightweight-charts` v5.4 (`BarSeries` OHLC vintage bars "
        "over an `AreaSeries` reserve floor index). Mount strictly on a `<div>` via `{@attach chartAttach}` "
        "(`Attachment<HTMLDivElement>`), import `ColorType`/`BarSeries`/`AreaSeries` as values and "
        "`IChartApi`/`ISeriesApi`/`UTCTimestamp`/`Time` with `import type`, keep vintage bars in `$state.raw`, "
        "use `{#snippet}`/`{@render}` for inspector KPIs, clean up via `ResizeObserver` + `chart.remove()`, and "
        "include a semantic tabular-nums concession `<table>`. Place the selector inspector rail on the right, "
        "styled with peat-cream and rainforest-pine OKLCH tokens (2px corners, zero blur), Cormorant Garamond 600 "
        "display, Plus Jakarta Sans Variable prose, and JetBrains Mono Variable numbers."
    )
    think = (
        "Kuching Carbon: daylight cream/pine OKLCH (`2px`), `{@attach chartAttach}` on `<div>` (`ColorType.Solid`, "
        "`import type` + `Time`), `BarSeries` + `AreaSeries`, `$state.raw`, right `{#snippet}` inspector, `ResizeObserver`, `chart.remove()`, table."
    )
    code = r"""<script lang="ts">
  import { AreaSeries, BarSeries, ColorType, createChart } from 'lightweight-charts';
  import type { IChartApi, ISeriesApi, Time, UTCTimestamp } from 'lightweight-charts';
  import type { Attachment } from 'svelte/attachments';

  type Bsn = 'r' | 'b' | 'l';
  interface Vin { time: UTCTimestamp; o: number; h: number; l: number; c: number; fl: number; }
  const BS = { r: ['Rajang', '64k ha', 24.4], b: ['Baram', '81k ha', 28.8], l: ['Balleh', '49k ha', 21.6] } as const;
  const LT = [{ id: 'SWK-26A', b: 'r' as Bsn, tc: 142000, st: 'Verified' }, { id: 'SWK-26B', b: 'b' as Bsn, tc: 198500, st: 'Verified' }, { id: 'SWK-26C', b: 'l' as Bsn, tc: 96400, st: 'Buffered' }] as const;

  function mk(b: Bsn, n: number): readonly Vin[] {
    let p: number = BS[b][2];
    return Array.from({ length: n }, (_, i) => {
      const d = Math.sin(i * 0.4 + b.charCodeAt(0)) * 1.1 + Math.cos(i * 0.2) * 0.5, o = +p.toFixed(2), c = +(o + d).toFixed(2); p = c;
      return { time: (1764028800 + i * 86400) as UTCTimestamp, o, h: +(Math.max(o, c) + 0.7).toFixed(2), l: +(Math.min(o, c) - 0.6).toFixed(2), c, fl: +(BS[b][2] - 2.4 + Math.sin(i * 0.15) * 0.8).toFixed(2) };
    });
  }

  let basin = $state<Bsn>('r'), days = $state<30 | 60>(30), curT = $state<Time | null>(null);
  let bars = $state.raw<readonly Vin[]>(mk('r', 30));
  const cur = $derived(BS[basin]), tip = $derived(bars[bars.length - 1]), prem = $derived(+(tip.c - tip.fl).toFixed(2));
  const rf = { c: null as IChartApi | null, b: null as ISeriesApi<'Bar'> | null, a: null as ISeriesApi<'Area'> | null };

  $effect(() => {
    const seq = bars; if (!rf.c || !rf.b || !rf.a) return;
    rf.a.setData(seq.map((p) => ({ time: p.time, value: p.fl })));
    rf.b.setData(seq.map((p) => ({ time: p.time, open: p.o, high: p.h, low: p.l, close: p.c })));
    rf.c.timeScale().fitContent();
  });

  const chartAttach: Attachment<HTMLDivElement> = (el) => {
    const chart: IChartApi = createChart(el, {
      width: Math.max(260, Math.floor(el.clientWidth)), height: 264,
      layout: { background: { type: ColorType.Solid, color: 'rgb(250,248,242)' }, textColor: 'rgb(22,36,28)' },
      grid: { vertLines: { color: 'rgb(218,215,204)' }, horzLines: { color: 'rgb(218,215,204)' } },
      rightPriceScale: { borderColor: 'rgb(144,154,140)' },
    });
    rf.c = chart;
    rf.a = chart.addSeries(AreaSeries, { lineColor: 'rgb(154,96,42)', topColor: 'rgba(154,96,42,.38)', bottomColor: 'rgba(154,96,42,.12)' });
    rf.b = chart.addSeries(BarSeries, { upColor: 'rgb(22,110,74)', downColor: 'rgb(174,64,40)', thinBars: false });
    chart.subscribeCrosshairMove((p) => { curT = p.time ?? null; });
    const ro = new ResizeObserver((e) => { const w = e[0]?.contentRect.width; if (w && w > 0) chart.applyOptions({ width: Math.floor(w) }); });
    ro.observe(el);
    return () => { ro.disconnect(); rf.c = rf.b = rf.a = null; chart.remove(); };
  };
</script>

{#snippet krow(k: string, v: string)}<div class="kr"><span class="mn">{k}</span><strong>{v}</strong></div>{/snippet}

<div class="gs">
  <main class="cl">
    <header class="hd"><span class="mn ac">SARAWAK · KUCHING</span><h1>Carbon Vintage Desk</h1><p>Carbon-unit OHLC bars over reserve floor.</p></header>
    <section class="pn">
      <div class="ph"><h2>{cur[0]} ($/t)</h2><div class="wg">{#each ([30, 60] as const) as p (p)}<button type="button" class={['wb', days === p && 'on']} onclick={() => { days = p; bars = mk(basin, p); }}>{p}D</button>{/each}</div></div>
      <div class="ch" {@attach chartAttach}></div>
    </section>
    <section class="pn">
      <h2>Audit Ledger</h2>
      <div class="tw"><table>
        <thead><tr><th>ID</th><th>Basin</th><th>tCO2e</th><th>State</th></tr></thead>
        <tbody>{#each LT as r (r.id)}<tr class={[r.b === basin && 'hi']}><td class="mn">{r.id}</td><td>{BS[r.b][0]}</td><td class="mn rt">{r.tc.toLocaleString()}</td><td>{r.st}</td></tr>{/each}</tbody>
      </table></div>
    </section>
  </main>
  <aside class="sd">
    <span class="mn ac">WATERSHED</span>
    <div class="bg" role="group" aria-label="Basin">{#each (['r', 'b', 'l'] as const) as b (b)}<button type="button" class={['bb', basin === b && 'on']} onclick={() => { basin = b; bars = mk(b, days); }}>{BS[b][0]} · {BS[b][1]}</button>{/each}</div>
    <div class="kl">{@render krow('SETTLE', `$${tip.c}`)}{@render krow('PREM', `${prem >= 0 ? '+' : ''}$${prem}`)}{@render krow('TIME', curT ? String(curT) : 'Spot')}</div>
  </aside>
</div>

<style>
  :global(:root){--bg:oklch(.97 .01 92);--sf:oklch(.99 0 92);--ink:oklch(.16 .03 154);--mut:oklch(.28 .02 154);--acc:oklch(.38 .10 154);--ln:oklch(.79 .015 94);--fd:'Cormorant Garamond',serif;--fm:'JetBrains Mono Variable',monospace}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  .gs{max-width:74rem;margin:0 auto;padding:1rem;box-sizing:border-box;display:grid;grid-template-columns:minmax(0,1fr) 15rem;gap:.6rem;align-items:start}
  .cl,.sd,.bg,.kl{display:grid;gap:.38rem;min-width:0}
  .hd{padding-bottom:.4rem;border-bottom:2px solid var(--ink)}
  .mn,.kr strong,.wb,th{font-family:var(--fm)}
  .mn{font-size:.69rem;font-weight:600;color:var(--mut)}
  .ac{color:var(--acc)}
  h1,h2,p{margin:0}
  h1{font:600 clamp(2.4rem,3.6vw,3rem)/.98 var(--fd)}
  h2{font:600 1.2rem/1.15 var(--fd);margin-bottom:.26rem}
  .ph h2{margin:0}
  .hd p{font-size:.94rem;color:var(--mut)}
  .pn,.sd,.bb,.kr,.wb{border:1px solid var(--ln);border-radius:2px;background:var(--sf);color:var(--ink)}
  .pn,.sd{padding:.64rem .72rem}
  .ph,.wg,.kr{display:flex;gap:.24rem;justify-content:space-between;align-items:center}
  .ph{flex-wrap:wrap;margin-bottom:.3rem}
  .wb,.bb{cursor:pointer;font-weight:600}
  .wb{padding:.22rem .38rem;font-size:.72rem}
  .bb,.kr{background:var(--bg);padding:.36rem .46rem}
  .bb{text-align:left;font-size:.82rem}
  .bb.on,.wb.on{background:var(--acc);border-color:var(--acc);color:var(--sf)}
  .kr strong{font-size:.86rem;font-variant-numeric:tabular-nums}
  .ch{width:100%;height:264px}
  .tw{overflow-x:auto}
  table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
  th,td{padding:.34rem .4rem;text-align:left;border-bottom:1px solid var(--ln);font-size:.84rem;white-space:nowrap}
  th{font-size:.68rem;color:var(--mut);background:oklch(.93 .01 94)}
  tr.hi td{background:oklch(.92 .03 152);font-weight:600}
  .rt{text-align:right}
  :focus-visible{outline:2px solid var(--acc)}
  @media(max-width:860px){.gs{grid-template-columns:1fr}.kl{grid-template-columns:1fr 1fr}}
</style>"""
    return _make_row("v9_lwc_bp_05_kuching_timber_carbon", "T0", "enterprise_editorial", prompt, think, code)


# =============================================================================
# 06. Qalam Scriptorium · Córdoba (GSAP + ScrollTrigger T2 Dark)
# =============================================================================
def build_06_cordoba_calligraphy_folio() -> dict[str, Any]:
    prompt = (
        "Build a dark-mode T2 typographic and geometric proportion monograph for Qalam Scriptorium in Córdoba "
        "using Svelte 5.60, TypeScript 7, and GSAP + ScrollTrigger. Mount motion via `{@attach motionAttach}` "
        "(`Attachment<HTMLElement>`) with `MediaQuery('(prefers-reduced-motion: reduce)')` from `'svelte/reactivity'`, "
        "`gsap.registerPlugin(ScrollTrigger)`, smooth continuous ambient motion on a geometric reed-pen compass SVG, "
        "a continuous horizontal specimen ribbon, a pointer-tracked plumb rule via `gsap.quickTo`, ScrollTrigger "
        "scrubbed hairline progress, `$state.raw` nib proportions, `{#snippet}`/`{@render}` script cards, and full "
        "teardown (`ctx.revert()`, `ScrollTrigger.getAll().forEach((st) => st.kill())`, `gsap.globalTimeline.clear()`, "
        "`gsap.ticker.sleep()`). Style with pitch-indigo and saffron-gold OKLCH tokens (0px corners, zero blur), "
        "Instrument Serif 400 display, Rethink Sans Variable prose, and JetBrains Mono Variable specs."
    )
    think = (
        "Córdoba Scriptorium: dark indigo/saffron OKLCH (`0px`), Instrument Serif 400/Rethink Sans/JetBrains Mono. "
        "`{@attach motionAttach}` + `MediaQuery` + `gsap.registerPlugin(ScrollTrigger)`: octagonal compass, reed sweep, "
        "ticker, `gsap.quickTo` plumb, `$state.raw`, `{#snippet}` cards, full GSAP/ScrollTrigger/ticker teardown."
    )
    code = r"""<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const HD = [
    { id: 'MG-01', n: 'Maghribi', w: 2.4, a: 34, d: 7, tx: 'Open bowls cut with a blunt Andalusi reed.' },
    { id: 'AN-02', n: 'Andalusi', w: 1.8, a: 38, d: 6, tx: 'Interlaced loops tuned for vellum quartos.' },
    { id: 'TH-03', n: 'Thuluth', w: 3.2, a: 31, d: 9, tx: 'Monumental verticals scaled to friezes.' },
  ] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let act = $state(0), rat = $state.raw({ w: 2.4, a: 34, d: 7 });
  const cur = $derived(HD[act]);
  let plumbX: ((v: number) => gsap.core.Tween) | null = null;

  const motionAttach: Attachment<HTMLElement> = (root) => {
    if (reduced.current) return;
    gsap.registerPlugin(ScrollTrigger);
    const ctx = gsap.context(() => {
      gsap.to('.ro', { rotation: 360, transformOrigin: '380px 140px', duration: 12, repeat: -1, ease: 'none' });
      gsap.to('.ri', { rotation: -360, transformOrigin: '380px 140px', duration: 8, repeat: -1, ease: 'none' });
      gsap.to('.sw', { x: 144, duration: 3, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.rt', { xPercent: -50, duration: 9, repeat: -1, ease: 'none' });
      gsap.to('.pf', { scaleX: 1, ease: 'none', scrollTrigger: { trigger: root, start: 'top top', end: 'bottom bottom', scrub: true } });
      const pl = root.querySelector('.pl');
      if (pl) plumbX = gsap.quickTo(pl, 'x', { duration: 0.3, ease: 'power3.out' });
    }, root);
    return () => { plumbX = null; ctx.revert(); ScrollTrigger.getAll().forEach((st) => st.kill()); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  };
</script>

{#snippet handCard(h: (typeof HD)[number], i: number)}
  <button type="button" class={['hc', act === i && 'on']} onclick={() => { act = i; rat = { w: h.w, a: h.a, d: h.d }; }}><span class="mn ac">{h.id} · {h.d}pt</span><strong>{h.n}</strong><p>{h.tx}</p></button>
{/snippet}

<svelte:window onpointermove={(e) => plumbX?.((e.clientX / (innerWidth || 1) - 0.5) * 290)} />

<div class="fl" {@attach motionAttach}>
  <div class="pg" aria-hidden="true"><div class="pf"></div></div>
  <header class="ms">
    <span class="mn ac">QALAM SCRIPTORIUM · CÓRDOBA</span>
    <h1>Reed-Pen Geometry</h1>
    <p>Proportional treatise on Andalusi nib angles and octagonal rosettes.</p>
    <div class="sp"><div class="bx"><span class="mn">NIB</span><strong>{rat.w}mm</strong></div><div class="bx"><span class="mn">CUT</span><strong>{rat.a}°</strong></div><div class="bx"><span class="mn">ALIF</span><strong>{rat.d}pt</strong></div></div>
  </header>
  <section class="pt" aria-label="Compass">
    <svg class="cp" viewBox="0 0 760 280" role="img" aria-label={cur.n}>
      <rect width="760" height="280" class="bg" /><path d="M0,140H760M380,0V280" class="rl" />
      <g class="sw"><rect x="64" y="42" width="194" height="38" class="bd" /><rect x="416" y="198" width="200" height="38" class="bd" /></g>
      <g class="ro"><polygon points="380,20 465,55 500,140 465,225 380,260 295,225 260,140 295,55" class="oc" /><circle cx="380" cy="140" r="118" class="cr" /></g>
      <g class="ri"><rect x="308" y="68" width="144" height="144" class="oc in" /><polygon points="380,58 462,140 380,222 298,140" class="oc dm" /></g>
      <g class="pl"><line x1="380" y1="14" x2="380" y2="266" class="pln" /><rect x="364" y="124" width="32" height="32" class="pmk" /></g>
    </svg>
  </section>
  <div class="rb" aria-hidden="true"><div class="rt"><span>CÓRDOBA · {cur.id} · {cur.n.toUpperCase()} · </span><span>CÓRDOBA · {cur.id} · {cur.n.toUpperCase()} · </span></div></div>
  <section class="cs" aria-label="Scripts">{#each HD as h, i (h.id)}{@render handCard(h, i)}{/each}</section>
</div>

<style>
  :global(:root){--bg:oklch(.12 .02 266);--sf:oklch(.17 .02 264);--ink:oklch(.96 .01 86);--mut:oklch(.87 .01 86);--acc:oklch(.81 .14 82);--ln:oklch(.34 .03 262);--fd:'Instrument Serif',serif;--fm:'JetBrains Mono Variable',monospace}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .fl{max-width:74rem;margin:0 auto;min-height:120svh;padding:1rem;box-sizing:border-box;display:grid;gap:.65rem;align-content:start}
  .pg,.bx,.pt,.rb,.hc{border:1px solid var(--ln);background:var(--sf);border-radius:0px}
  .pg,.rb{overflow:hidden}
  .pg{position:sticky;top:0;z-index:5;height:5px}
  .pf{width:100%;height:100%;background:var(--acc);transform-origin:left;transform:scaleX(.2)}
  .ms,.bx,.hc{display:grid;gap:.16rem}
  .ms{text-align:center;justify-items:center}
  .mn,.bx strong,.rt{font-family:var(--fm)}
  .mn{font-size:.69rem;font-weight:600;color:var(--mut)}
  .ac,.rt{color:var(--acc)}
  h1,p{margin:0}
  h1{font:400 clamp(2.6rem,5.2vw,4rem)/.96 var(--fd)}
  .ms p{font-size:.95rem;color:var(--mut)}
  .sp,.cs{display:grid;grid-template-columns:repeat(3,1fr);gap:.4rem}
  .sp{width:min(24rem,100%);margin-top:.12rem}
  .bx{padding:.34rem .48rem}
  .bx strong{font-size:.86rem;font-variant-numeric:tabular-nums}
  .pt{padding:.42rem}
  .cp{width:100%;height:auto;display:block}
  .bg{fill:oklch(.11 .02 266)}
  .rl{stroke:var(--ln);stroke-width:1.1}
  .bd{fill:oklch(.81 .14 82/.34);stroke:var(--acc);stroke-width:1.6}
  .cr{fill:none;stroke:var(--mut);stroke-width:1.4;stroke-dasharray:8 6}
  .oc{fill:oklch(.81 .14 82/.20);stroke:var(--acc);stroke-width:2.2}
  .oc.in{fill:oklch(.62 .11 258/.28);stroke:var(--ink)}
  .oc.dm{fill:oklch(.81 .14 82/.28)}
  .pln{stroke:var(--ink);stroke-width:2}
  .pmk{fill:var(--acc);stroke:var(--bg);stroke-width:2}
  .rb{padding:.28rem 0}
  .rt{display:flex;width:max-content;white-space:nowrap;font-size:.74rem;font-weight:600;letter-spacing:.12em}
  .hc{text-align:left;padding:.6rem .68rem;color:var(--ink);cursor:pointer}
  .hc strong{font:400 1.38rem/1.05 var(--fd)}
  .hc p{font-size:.84rem;color:var(--mut)}
  .hc.on{border-color:var(--acc);background:oklch(.21 .03 262)}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:820px){.cs,.sp{grid-template-columns:1fr}}
  @media(prefers-reduced-motion:reduce){.ro,.ri,.sw,.rt,.pf,.pl{transform:none!important;opacity:1!important}}
</style>"""
    return _make_row("v9_gsap_bp_06_cordoba_calligraphy_folio", "T2", "motion_webgl", prompt, think, code)


# =============================================================================
# 07. Fonderia Epigrafica · Urbino (GSAP + ScrollTrigger T2 Daylight)
# =============================================================================
def build_07_urbino_stonecut_specimen() -> dict[str, Any]:
    prompt = (
        "Create a daylight T2 Renaissance stonecut epigraphy monograph for Fonderia Epigrafica in Urbino using "
        "Svelte 5.60, TypeScript 7, and GSAP + ScrollTrigger. Use `{@attach motionAttach}` (`Attachment<HTMLElement>`) "
        "and `MediaQuery('(prefers-reduced-motion: reduce)')` from `'svelte/reactivity'`, `gsap.registerPlugin(ScrollTrigger)`, "
        "a sticky left chapter rail with a ScrollTrigger scrubbed chisel-depth gauge, a kinetic V-cut sunlight refraction "
        "SVG plate with oscillating mason dividers and `gsap.quickTo` sun-azimuth rule, continuous inscription frieze, "
        "`$state.raw` bevel specifications, `{#snippet}`/`{@render}` tablet buttons, and full GSAP/ScrollTrigger/ticker "
        "teardown. Style with travertine-ivory and oxblood-terracotta OKLCH tokens (1px corners, zero blur), "
        "Cormorant Garamond 600 display, Plus Jakarta Sans Variable prose, and JetBrains Mono Variable coordinates."
    )
    think = (
        "Urbino Epigraphy: daylight travertine/oxblood OKLCH (`1px`), `{@attach motionAttach}` + `MediaQuery` + "
        "`gsap.registerPlugin(ScrollTrigger)`, sticky gauge, sun bevels, calipers, `gsap.quickTo`, `$state.raw`, `{#snippet}`, full teardown."
    )
    code = r"""<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const TB = [
    { id: 'URB-I', t: 'Palazzo Architrave', b: 60, st: 11.2, s: 'Serena', tx: 'Deep 60° V-trench for sharp chiaroscuro.' },
    { id: 'URB-II', t: 'Cortile Tablet', b: 54, st: 9.8, s: 'Travertino', tx: 'Flared serifs resist weathering.' },
    { id: 'URB-III', t: 'Studiolo Frieze', b: 64, st: 8.6, s: 'Istrian', tx: 'Hairline apex for oblique light.' },
  ] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let sel = $state(0), sp = $state.raw({ b: 60, st: 11.2 });
  const cur = $derived(TB[sel]);
  let azTo: ((v: number) => gsap.core.Tween) | null = null;

  const motionAttach: Attachment<HTMLElement> = (root) => {
    if (reduced.current) return;
    gsap.registerPlugin(ScrollTrigger);
    const ctx = gsap.context(() => {
      gsap.to('.bm', { x: 265, duration: 3.4, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.ca', { rotation: 26, transformOrigin: '310px 44px', duration: 3, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.cb', { rotation: -26, transformOrigin: '310px 44px', duration: 3, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.fr', { xPercent: -50, duration: 9, repeat: -1, ease: 'none' });
      gsap.to('.gb', { scaleY: 1, ease: 'none', scrollTrigger: { trigger: root, start: 'top top', end: 'bottom bottom', scrub: true } });
      const az = root.querySelector('.az');
      if (az) azTo = gsap.quickTo(az, 'x', { duration: 0.3, ease: 'power3.out' });
    }, root);
    return () => { azTo = null; ctx.revert(); ScrollTrigger.getAll().forEach((st) => st.kill()); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  };
</script>

{#snippet tabBtn(t: (typeof TB)[number], i: number)}
  <button type="button" class={['tb', sel === i && 'on']} onclick={() => { sel = i; sp = { b: t.b, st: t.st }; }}><span class="mn">{t.id} · {t.b}°</span><strong>{t.t}</strong></button>
{/snippet}

<svelte:window onpointermove={(e) => azTo?.((e.clientX / (innerWidth || 1) - 0.5) * 250)} />

<div class="ly" {@attach motionAttach}>
  <aside class="rl">
    <div class="gg" aria-hidden="true"><div class="gb"></div></div>
    <nav class="nv" aria-label="Tablets">
      <span class="mn ac">EPIGRAFICA · URBINO</span>
      {#each TB as t, i (t.id)}{@render tabBtn(t, i)}{/each}
      <div class="mt"><div class="mr"><span class="mn">BEVEL</span><strong>{sp.b}°</strong></div><div class="mr"><span class="mn">STEM</span><strong>{sp.st}mm</strong></div></div>
    </nav>
  </aside>
  <main class="cl">
    <header class="hd"><span class="mn ac">{cur.s} · {cur.id}</span><h1>V-Cut Epigraphy</h1><p>Raking-light shadow geometry and mallet-cut serif bevels.</p></header>
    <div class="fz" aria-hidden="true"><div class="fr"><span>URBINO · {cur.id} · </span><span>URBINO · {cur.id} · </span></div></div>
    <section class="pt" aria-label="Refraction">
      <svg class="ep" viewBox="0 0 620 270" role="img" aria-label={cur.t}>
        <rect width="620" height="270" class="sl" /><path d="M0,68H620M0,202H620M310,0V270" class="gl" />
        <g class="bm"><polygon points="40,0 200,0 132,270 0,270" class="sn" /><polygon points="216,0 306,0 240,270 150,270" class="sn s2" /></g>
        <polygon points="310,56 418,204 310,164" class="lt" /><polygon points="310,56 202,204 310,164" class="sd" /><rect x="230" y="196" width="160" height="14" class="sf" />
        <line x1="310" y1="44" x2="214" y2="220" class="ca cm" /><line x1="310" y1="44" x2="406" y2="220" class="cb cm" />
        <g class="az"><line x1="310" y1="14" x2="310" y2="256" class="al" /><polygon points="310,18 322,36 298,36" class="sf" /></g>
      </svg>
      <div class="cp"><h2>{cur.t}</h2><p>{cur.tx}</p></div>
    </section>
  </main>
</div>

<style>
  :global(:root){--bg:oklch(.97 .01 78);--sf:oklch(.99 0 78);--ink:oklch(.16 .02 32);--mut:oklch(.28 .02 32);--acc:oklch(.43 .14 26);--ln:oklch(.78 .018 72);--fd:'Cormorant Garamond',serif;--fm:'JetBrains Mono Variable',monospace}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  .ly{max-width:74rem;margin:0 auto;min-height:120svh;padding:1rem;box-sizing:border-box;display:grid;grid-template-columns:14.5rem minmax(0,1fr);gap:.76rem;align-items:start}
  .rl{position:sticky;top:1rem;display:grid;grid-template-columns:6px minmax(0,1fr);gap:.42rem}
  .gg,.tb,.mt,.fz,.pt{border:1px solid var(--ln);border-radius:1px;background:var(--sf)}
  .gg,.fz{overflow:hidden}
  .gb{width:100%;height:100%;background:var(--acc);transform-origin:top;transform:scaleY(.22)}
  .nv,.cl,.hd,.cp,.tb,.mt{display:grid;gap:.34rem;min-width:0}
  .mn,.mr strong,.fr{font-family:var(--fm)}
  .mn{font-size:.69rem;font-weight:600;color:var(--mut)}
  .ac,.fr{color:var(--acc)}
  h1,h2,p{margin:0}
  h1{font:600 clamp(2.6rem,4.8vw,3.8rem)/.96 var(--fd)}
  h2{font:600 1.34rem/1.1 var(--fd)}
  .hd p,.cp p{font-size:.94rem;color:var(--mut)}
  .tb{text-align:left;padding:.44rem .52rem;gap:.04rem;color:var(--ink);cursor:pointer}
  .tb strong{font:600 1.06rem/1.15 var(--fd)}
  .tb.on{background:var(--acc);border-color:var(--acc);color:var(--sf)}
  .tb.on .mn{color:var(--bg)}
  .mt{padding:.42rem .5rem;gap:.2rem}
  .mr{display:flex;justify-content:space-between}
  .mr strong{font-size:.82rem;font-variant-numeric:tabular-nums}
  .fz{padding:.26rem 0}
  .fr{display:flex;width:max-content;white-space:nowrap;font-size:.73rem;font-weight:600;letter-spacing:.12em}
  .pt{padding:.48rem}
  .ep{width:100%;height:auto;display:block;border:1px solid var(--ln)}
  .sl{fill:oklch(.93 .01 76)}
  .gl{stroke:var(--ln);stroke-width:1.1}
  .sn{fill:oklch(.43 .14 26/.34)}
  .sn.s2{fill:oklch(.64 .1 56/.26)}
  .lt,.sd{stroke:var(--ink);stroke-width:1.8}
  .lt{fill:oklch(.85 .02 72)}
  .sd{fill:oklch(.34 .09 28)}
  .sf{fill:var(--acc)}
  .cm{stroke:var(--ink);stroke-width:1.8;stroke-dasharray:6 5}
  .al{stroke:var(--acc);stroke-width:2.2}
  .cp{padding-top:.36rem}
  :focus-visible{outline:2px solid var(--acc)}
  @media(max-width:860px){.ly{grid-template-columns:1fr}.rl{position:static}}
  @media(prefers-reduced-motion:reduce){.bm,.ca,.cb,.fr,.gb,.az{transform:none!important;opacity:1!important}}
</style>"""
    return _make_row("v9_gsap_bp_07_urbino_stonecut_specimen", "T2", "motion_webgl", prompt, think, code)


# =============================================================================
# 08. Ganga Handloom Archive · Kanpur (GSAP + ScrollTrigger T2 Daylight)
# =============================================================================
def build_08_kanpur_loom_almanac() -> dict[str, Any]:
    prompt = (
        "Build a daylight T2 textile engineering monograph for Ganga Handloom Archive in Kanpur using Svelte 5.60, "
        "TypeScript 7, and GSAP + ScrollTrigger. Mount motion with `{@attach motionAttach}` (`Attachment<HTMLElement>`) "
        "and `MediaQuery('(prefers-reduced-motion: reduce)')` from `'svelte/reactivity'`, `gsap.registerPlugin(ScrollTrigger)`, "
        "an asymmetric split hero placing the headline beside a live kinetic pit-loom shuttle and heddle SVG, a continuous "
        "indigo warp ticker, `gsap.quickTo` reed-comb pointer tracking, ScrollTrigger scrubbed shuttle gauge, `$state.raw` "
        "weave specs, `{#snippet}`/`{@render}` cloth cards, and full teardown (`ctx.revert()`, kill all ScrollTriggers, "
        "`gsap.globalTimeline.clear()`, `gsap.ticker.sleep()`). Style with unbleached khadi-linen and deep indigo OKLCH "
        "tokens (0px corners, zero blur), Fraunces Variable display, Archivo Variable copy, and JetBrains Mono Variable numbers."
    )
    think = (
        "Kanpur Handloom: daylight khadi/indigo OKLCH (`0px`), Fraunces/Archivo/JetBrains Mono. "
        "`{@attach motionAttach}` + `MediaQuery` + `gsap.registerPlugin(ScrollTrigger)`: reciprocating shuttle & heddles, "
        "ticker, scrubbed bar, `gsap.quickTo` reed, `$state.raw`, `{#snippet}` weaves, full teardown."
    )
    code = r"""<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const WV = [
    { id: 'KN-101', n: 'Indigo Khadi', e: 68, p: 64, v: 'Neel', tx: 'Hand-spun warp dipped seven cycles in indigo.' },
    { id: 'KN-204', n: 'Kora Twill', e: 84, p: 78, v: 'Raw', tx: 'Four-shaft diagonal twill beaten tight.' },
    { id: 'KN-309', n: 'Jamdani', e: 96, p: 92, v: 'Madder', tx: 'Supplementary weft inlaid by bamboo needle.' },
  ] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(0), met = $state.raw({ e: 68, p: 64, r: 18 });
  const cur = $derived(WV[idx]);
  let reedX: ((v: number) => gsap.core.Tween) | null = null;

  const motionAttach: Attachment<HTMLElement> = (root) => {
    if (reduced.current) return;
    gsap.registerPlugin(ScrollTrigger);
    const ctx = gsap.context(() => {
      gsap.to('.sh', { x: 268, duration: 2.5, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.ha', { y: 36, duration: 2.5, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.hb', { y: -36, duration: 2.5, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.tk', { xPercent: -50, duration: 9, repeat: -1, ease: 'none' });
      gsap.to('.tf', { scaleX: 1, ease: 'none', scrollTrigger: { trigger: root, start: 'top top', end: 'bottom bottom', scrub: true } });
      const rd = root.querySelector('.rd');
      if (rd) reedX = gsap.quickTo(rd, 'x', { duration: 0.28, ease: 'power3.out' });
    }, root);
    return () => { reedX = null; ctx.revert(); ScrollTrigger.getAll().forEach((st) => st.kill()); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  };
</script>

{#snippet clothCard(w: (typeof WV)[number], i: number)}
  <button type="button" class={['wc', idx === i && 'on']} onclick={() => { idx = i; met = { e: w.e, p: w.p, r: 18 + i * 4 }; }}><span class="mn ac">{w.id} · {w.v}</span><strong>{w.n}</strong><p>{w.tx}</p></button>
{/snippet}

<svelte:window onpointermove={(e) => reedX?.((e.clientX / (innerWidth || 1) - 0.5) * 200)} />

<div class="al" {@attach motionAttach}>
  <div class="tn" aria-hidden="true"><div class="tf"></div></div>
  <section class="hr">
    <header class="cp">
      <span class="mn ac">GANGA HANDLOOM · KANPUR</span>
      <h1>Pit-Loom Warp &amp; Shuttle</h1>
      <p>Kinematics of bamboo heddles, hand-thrown shuttles, and indigo vats.</p>
      <div class="ns"><div class="nb"><span class="mn">WARP</span><strong>{met.e}EPI</strong></div><div class="nb"><span class="mn">WEFT</span><strong>{met.p}PPI</strong></div><div class="nb"><span class="mn">REED</span><strong>{met.r}d</strong></div></div>
    </header>
    <div class="st">
      <svg class="lm" viewBox="0 0 560 290" role="img" aria-label={cur.n}>
        <rect width="560" height="290" class="cb" />
        <g class="ha">{#each [48, 128, 208, 288, 368, 448] as x (x)}<rect {x} y="32" width="24" height="198" class="wb in" />{/each}<rect x="24" y="40" width="512" height="10" class="fm" /></g>
        <g class="hb">{#each [88, 168, 248, 328, 408, 488] as x (x)}<rect {x} y="54" width="24" height="198" class="wb md" />{/each}<rect x="24" y="236" width="512" height="10" class="fm" /></g>
        <g class="sh"><polygon points="40,145 84,118 206,118 250,145 206,172 84,172" class="bt" /><rect x="104" y="138" width="82" height="14" class="bb" /></g>
        <g class="rd"><line x1="280" y1="14" x2="280" y2="276" class="rl" /><rect x="268" y="12" width="24" height="14" class="rc" /></g>
      </svg>
    </div>
  </section>
  <div class="tr" aria-hidden="true"><div class="tk"><span>KANPUR LOOM · {cur.id} · {cur.n.toUpperCase()} · </span><span>KANPUR LOOM · {cur.id} · {cur.n.toUpperCase()} · </span></div></div>
  <section class="lg" aria-label="Weaves">{#each WV as w, i (w.id)}{@render clothCard(w, i)}{/each}</section>
</div>

<style>
  :global(:root){--bg:oklch(.96 .01 86);--sf:oklch(.99 .005 86);--ink:oklch(.16 .036 258);--mut:oklch(.28 .03 258);--acc:oklch(.34 .12 262);--mad:oklch(.48 .14 28);--ln:oklch(.78 .018 88);--fd:'Fraunces Variable',serif;--fm:'JetBrains Mono Variable',monospace}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Archivo Variable',sans-serif}
  .al{max-width:74rem;margin:0 auto;min-height:120svh;padding:1.1rem;box-sizing:border-box;display:grid;gap:.68rem;align-content:start}
  .tn,.nb,.st,.tr,.wc{border:1px solid var(--ln);border-radius:0px;background:var(--sf)}
  .tn,.tr{overflow:hidden}
  .tn{position:sticky;top:0;z-index:5;height:5px}
  .tf{width:100%;height:100%;background:var(--acc);transform-origin:left;transform:scaleX(.2)}
  .hr{display:grid;grid-template-columns:1fr 1.15fr;gap:.74rem;align-items:center}
  .cp{display:grid;gap:.36rem}
  .mn,.nb strong,.tk{font-family:var(--fm)}
  .mn{font-size:.69rem;font-weight:600;color:var(--mut)}
  .ac,.tk{color:var(--acc)}
  h1,p{margin:0}
  h1{font:600 clamp(2.35rem,4.2vw,3.4rem)/.98 var(--fd)}
  .cp p{font-size:.94rem;color:var(--mut)}
  .ns{display:grid;grid-template-columns:repeat(3,1fr);gap:.34rem;margin-top:.12rem}
  .nb{padding:.4rem .48rem;display:grid}
  .nb strong{font-size:.86rem;font-variant-numeric:tabular-nums}
  .st{padding:.44rem}
  .lm{width:100%;height:auto;display:block}
  .cb{fill:oklch(.94 .014 86)}
  .wb.in{fill:oklch(.34 .12 262/.36);stroke:var(--acc);stroke-width:1.4}
  .wb.md{fill:oklch(.48 .14 28/.26);stroke:var(--mad);stroke-width:1.4}
  .fm{fill:var(--ink)}
  .bt{fill:var(--acc);stroke:var(--ink);stroke-width:2}
  .bb{fill:var(--bg)}
  .rl{stroke:var(--mad);stroke-width:2.2}
  .rc{fill:var(--mad)}
  .tr{padding:.28rem 0}
  .tk{display:flex;width:max-content;white-space:nowrap;font-size:.74rem;font-weight:600;letter-spacing:.12em}
  .lg{display:grid;grid-template-columns:repeat(3,1fr);gap:.44rem}
  .wc{text-align:left;padding:.64rem .7rem;color:var(--ink);display:grid;gap:.14rem;cursor:pointer}
  .wc strong{font:600 1.14rem/1.15 var(--fd)}
  .wc p{font-size:.84rem;color:var(--mut)}
  .wc.on{border-color:var(--acc);background:oklch(.92 .024 256)}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.hr,.lg{grid-template-columns:1fr}}
  @media(prefers-reduced-motion:reduce){.sh,.ha,.hb,.tk,.tf,.rd{transform:none!important;opacity:1!important}}
</style>"""
    return _make_row("v9_gsap_bp_08_kanpur_loom_almanac", "T2", "motion_webgl", prompt, think, code)


# =============================================================================
# 09. Fort St. Elmo Pharos · Valletta (GSAP + ScrollTrigger T2 Dark)
# =============================================================================
def build_09_valletta_bastion_optics() -> dict[str, Any]:
    prompt = (
        "Design a dark-mode T2 lighthouse optics monograph for Fort St. Elmo Pharos in Valletta using Svelte 5.60, "
        "TypeScript 7, and GSAP + ScrollTrigger. Mount motion via `{@attach motionAttach}` (`Attachment<HTMLElement>`) "
        "with `MediaQuery('(prefers-reduced-motion: reduce)')` from `'svelte/reactivity'`, `gsap.registerPlugin(ScrollTrigger)`, "
        "a catadioptric Fresnel prism SVG stage featuring counter-rotating concentric lens rings, sweeping refracted "
        "light cones, a continuous maritime flash-code banner, `gsap.quickTo` bearing vernier needle, ScrollTrigger "
        "scrubbed azimuth gauge, `$state.raw` lantern optics telemetry, `{#snippet}`/`{@render}` coastal sector cards, "
        "and complete GSAP/ScrollTrigger/ticker teardown. Style with limestone-nocturne charcoal and signal-vermilion "
        "OKLCH tokens (2px corners, zero blur), Syne Variable display, Rethink Sans Variable prose, and JetBrains Mono Variable numbers."
    )
    think = (
        "Valletta Pharos: dark charcoal/vermilion OKLCH (`2px`), Syne/Rethink Sans/JetBrains Mono. "
        "`{@attach motionAttach}` + `MediaQuery` + `gsap.registerPlugin(ScrollTrigger)`: rotating Fresnel rings, sweeping "
        "cones, ticker, `gsap.quickTo` vernier, `$state.raw`, `{#snippet}` sectors, full teardown."
    )
    code = r"""<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const SC = [
    { id: 'VLT-01', n: 'Grand Harbour', arc: '042°–168°', nm: 21, fl: 920, tx: 'Breakwater beacon by Ricasoli bastion.' },
    { id: 'VLT-02', n: 'Marsamxett', arc: '264°–018°', nm: 16, fl: 700, tx: 'Harbour transit guarding Dragut shoal.' },
    { id: 'VLT-03', n: 'Gozo Channel', arc: '305°–040°', nm: 26, fl: 1120, tx: 'Long-horizon catadioptric beam.' },
  ] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(0), opt = $state.raw({ nm: 21, fl: 920, sig: 'Fl(2)10s' });
  const cur = $derived(SC[idx]);
  let vTo: ((v: number) => gsap.core.Tween) | null = null;

  const motionAttach: Attachment<HTMLElement> = (root) => {
    if (reduced.current) return;
    gsap.registerPlugin(ScrollTrigger);
    const ctx = gsap.context(() => {
      gsap.to('.ol', { rotation: 360, transformOrigin: '390px 140px', duration: 12, repeat: -1, ease: 'none' });
      gsap.to('.il', { rotation: -360, transformOrigin: '390px 140px', duration: 7.5, repeat: -1, ease: 'none' });
      gsap.to('.bf', { x: 125, duration: 3.2, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.cr', { xPercent: -50, duration: 9, repeat: -1, ease: 'none' });
      gsap.to('.af', { scaleX: 1, ease: 'none', scrollTrigger: { trigger: root, start: 'top top', end: 'bottom bottom', scrub: true } });
      const vn = root.querySelector('.vn');
      if (vn) vTo = gsap.quickTo(vn, 'x', { duration: 0.3, ease: 'power3.out' });
    }, root);
    return () => { vTo = null; ctx.revert(); ScrollTrigger.getAll().forEach((st) => st.kill()); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  };
</script>

{#snippet secCard(s: (typeof SC)[number], i: number)}
  <button type="button" class={['sc', idx === i && 'on']} onclick={() => { idx = i; opt = { nm: s.nm, fl: s.fl, sig: i === 0 ? 'Fl(2)10s' : i === 1 ? 'Oc 6s' : 'Fl(3)15s' }; }}><span class="mn ac">{s.id} · {s.arc}</span><strong>{s.n}</strong><p>{s.tx}</p></button>
{/snippet}

<svelte:window onpointermove={(e) => vTo?.((e.clientX / (innerWidth || 1) - 0.5) * 290)} />

<div class="ph" {@attach motionAttach}>
  <div class="ab" aria-hidden="true"><div class="af"></div></div>
  <header class="ms">
    <div><span class="mn ac">FORT ST. ELMO · VALLETTA</span><h1>Fresnel Prism Optics</h1><p>First-order catadioptric assemblies on the Maltese headland.</p></div>
    <div class="ps"><div class="pl"><span class="mn">NM</span><strong>{opt.nm}</strong></div><div class="pl"><span class="mn">FOCAL</span><strong>{opt.fl}</strong></div><div class="pl"><span class="mn">SIG</span><strong>{opt.sig}</strong></div></div>
  </header>
  <section class="ch" aria-label="Fresnel lantern">
    <svg class="fr" viewBox="0 0 780 280" role="img" aria-label={cur.n}>
      <rect width="780" height="280" class="vd" /><path d="M0,140H780M390,0V280" class="ax" />
      <g class="bf"><polygon points="390,140 50,34 50,246" class="cn" /><polygon points="390,140 730,34 730,246" class="cn" /></g>
      <g class="ol"><circle cx="390" cy="140" r="110" class="rg" /><path d="M390,16V46M390,234V264M266,140H296M484,140H514" class="tk" /></g>
      <g class="il"><circle cx="390" cy="140" r="68" class="co" /><polygon points="390,80 450,140 390,200 330,140" class="by" /></g>
      <g class="vn"><line x1="390" y1="12" x2="390" y2="268" class="vl" /><rect x="374" y="124" width="32" height="32" class="vb" /></g>
    </svg>
  </section>
  <div class="cb" aria-hidden="true"><div class="cr"><span>VALLETTA · {cur.id} · {cur.arc} · </span><span>VALLETTA · {cur.id} · {cur.arc} · </span></div></div>
  <section class="ss" aria-label="Sectors">{#each SC as s, i (s.id)}{@render secCard(s, i)}{/each}</section>
</div>

<style>
  :global(:root){--bg:oklch(.13 .01 252);--sf:oklch(.17 .014 252);--ink:oklch(.96 .01 86);--mut:oklch(.87 .01 86);--acc:oklch(.68 .20 28);--brs:oklch(.81 .13 84);--ln:oklch(.34 .02 252);--fd:'Syne Variable',sans-serif;--fm:'JetBrains Mono Variable',monospace}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Rethink Sans Variable',sans-serif}
  .ph{max-width:74rem;margin:0 auto;min-height:120svh;padding:1rem;box-sizing:border-box;display:grid;gap:.65rem;align-content:start}
  .ab,.pl,.ch,.cb,.sc{border:1px solid var(--ln);border-radius:2px;background:var(--sf)}
  .ab,.cb{overflow:hidden}
  .ab{position:sticky;top:0;z-index:5;height:5px}
  .af{width:100%;height:100%;background:var(--acc);transform-origin:left;transform:scaleX(.2)}
  .ms{display:grid;grid-template-columns:1.35fr 1fr;gap:.66rem;align-items:end}
  .mn,.pl strong,.cr{font-family:var(--fm)}
  .mn{font-size:.69rem;font-weight:600;color:var(--mut)}
  .ac,.cr{color:var(--acc)}
  h1,p{margin:0}
  h1{font:700 clamp(1.9rem,3.5vw,2.95rem)/1 var(--fd)}
  .ms p{font-size:.94rem;color:var(--mut)}
  .ps,.ss{display:grid;grid-template-columns:repeat(3,1fr);gap:.38rem}
  .pl,.sc{display:grid;gap:.12rem;padding:.44rem .52rem}
  .pl strong{font-size:.86rem;font-variant-numeric:tabular-nums}
  .ch{padding:.42rem}
  .fr{width:100%;height:auto;display:block}
  .vd{fill:oklch(.11 .01 252)}
  .ax{stroke:var(--ln);stroke-width:1.2}
  .cn{fill:oklch(.68 .20 28/.28)}
  .rg,.vb{fill:none;stroke-width:2}
  .rg{stroke:var(--brs);stroke-dasharray:14 7}
  .tk{stroke:var(--acc);stroke-width:2.4}
  .co{fill:oklch(.81 .13 84/.18);stroke:var(--ink);stroke-width:1.8}
  .by{fill:oklch(.68 .20 28/.32);stroke:var(--acc);stroke-width:2}
  .vl{stroke:var(--brs);stroke-width:1.8}
  .vb{stroke:var(--ink)}
  .cb{padding:.26rem 0}
  .cr{display:flex;width:max-content;white-space:nowrap;font-size:.74rem;font-weight:600;letter-spacing:.12em}
  .sc{text-align:left;padding:.62rem .68rem;color:var(--ink);cursor:pointer}
  .sc strong{font:700 1.02rem/1.2 var(--fd)}
  .sc p{font-size:.84rem;color:var(--mut)}
  .sc.on{border-color:var(--acc);background:oklch(.22 .03 24)}
  :focus-visible{outline:2px solid var(--acc);outline-offset:2px}
  @media(max-width:860px){.ms,.ps,.ss{grid-template-columns:1fr}}
  @media(prefers-reduced-motion:reduce){.ol,.il,.bf,.cr,.af,.vn{transform:none!important;opacity:1!important}}
</style>"""
    return _make_row("v9_gsap_bp_09_valletta_bastion_optics", "T2", "motion_webgl", prompt, think, code)


# =============================================================================
# 10. Waitaki Typographic Press · Oamaru (GSAP + ScrollTrigger T2 Daylight)
# =============================================================================
def build_10_oamaru_limestone_press() -> dict[str, Any]:
    prompt = (
        "Create a daylight T2 wood-type broadsheet and cylinder-press monograph for Waitaki Typographic Press in "
        "Oamaru using Svelte 5.60, TypeScript 7, and GSAP + ScrollTrigger. Use `{@attach motionAttach}` "
        "(`Attachment<HTMLElement>`) with `MediaQuery('(prefers-reduced-motion: reduce)')` from `'svelte/reactivity'`, "
        "`gsap.registerPlugin(ScrollTrigger)`, a double-rule broadsheet masthead, a ScrollTrigger scrubbed impression "
        "meter, a split wood-type chase pairing a kinetic cylinder-press SVG (counter-rotating ink drums, reciprocating "
        "brayer carriage, `gsap.quickTo` proof-registration line) with live colophon specs, a continuous Southern Ocean "
        "gazetteer ticker, `$state.raw` pica measurements, `{#snippet}`/`{@render}` fount cards, and full teardown "
        "(`ctx.revert()`, kill all ScrollTriggers, `gsap.globalTimeline.clear()`, `gsap.ticker.sleep()`). Style with "
        "whitestone-chalk and Pacific-cobalt OKLCH tokens (2px corners, zero blur), Unbounded Variable display, "
        "Plus Jakarta Sans Variable prose, and JetBrains Mono Variable specs."
    )
    think = (
        "Oamaru Press: daylight chalk/cobalt OKLCH (`2px`), `{@attach motionAttach}` + `MediaQuery` + "
        "`gsap.registerPlugin(ScrollTrigger)`, ink drums, brayer, `gsap.quickTo`, `$state.raw`, `{#snippet}` founts, full teardown."
    )
    code = r"""<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const FN = [
    { id: 'OMR-18', t: 'Grotesque 18pt', w: 'Kauri', pt: 18, ld: 22, tx: 'Poster capitals for coastal bills.' },
    { id: 'OMR-36', t: 'Clarendon 36pt', w: 'Pear', pt: 36, ld: 40, tx: 'Slab serifs locked in Albion chases.' },
    { id: 'OMR-60', t: 'Egyptian 60pt', w: 'Beech', pt: 60, ld: 66, tx: 'Display blocks inked by brayers.' },
  ] as const;

  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');
  let idx = $state(0), gal = $state.raw({ pt: 18, ld: 22 });
  const cur = $derived(FN[idx]);
  let regTo: ((v: number) => gsap.core.Tween) | null = null;

  const motionAttach: Attachment<HTMLElement> = (root) => {
    if (reduced.current) return;
    gsap.registerPlugin(ScrollTrigger);
    const ctx = gsap.context(() => {
      gsap.to('.dl', { rotation: 360, transformOrigin: '146px 136px', duration: 5.5, repeat: -1, ease: 'none' });
      gsap.to('.dr', { rotation: -360, transformOrigin: '394px 136px', duration: 5.5, repeat: -1, ease: 'none' });
      gsap.to('.by', { x: 218, duration: 2.8, repeat: -1, yoyo: true, ease: 'sine.inOut' });
      gsap.to('.gr', { xPercent: -50, duration: 9, repeat: -1, ease: 'none' });
      gsap.to('.if', { scaleX: 1, ease: 'none', scrollTrigger: { trigger: root, start: 'top top', end: 'bottom bottom', scrub: true } });
      const rg = root.querySelector('.rg');
      if (rg) regTo = gsap.quickTo(rg, 'x', { duration: 0.28, ease: 'power3.out' });
    }, root);
    return () => { regTo = null; ctx.revert(); ScrollTrigger.getAll().forEach((st) => st.kill()); gsap.globalTimeline.clear(); gsap.ticker.sleep(); };
  };
</script>

{#snippet fountCard(f: (typeof FN)[number], i: number)}
  <button type="button" class={['fc', idx === i && 'on']} onclick={() => { idx = i; gal = { pt: f.pt, ld: f.ld }; }}><span class="mn ac">{f.id} · {f.w}</span><strong>{f.t}</strong><p>{f.tx}</p></button>
{/snippet}

<svelte:window onpointermove={(e) => regTo?.((e.clientX / (innerWidth || 1) - 0.5) * 215)} />

<div class="sh" {@attach motionAttach}>
  <header class="ms"><span class="mn ac">WAITAKI · OAMARU</span><h1>Wood-Type Press</h1><p>Cylinder brayers, kauri blocks, and broadsheet type.</p></header>
  <div class="im" aria-hidden="true"><div class="if"></div></div>
  <section class="ch">
    <div class="bd">
      <svg class="pr" viewBox="0 0 540 270" role="img" aria-label={cur.t}>
        <rect width="540" height="270" class="pp" /><path d="M24,60H516M24,212H516" class="rl" />
        <g class="dl"><circle cx="146" cy="136" r="64" class="dm" /><path d="M146,72V200M82,136H210" class="sp" /></g>
        <g class="dr"><circle cx="394" cy="136" r="64" class="dm a2" /><path d="M394,72V200M330,136H458" class="sp" /></g>
        <g class="by"><rect x="64" y="96" width="128" height="80" class="pb" /><rect x="78" y="114" width="100" height="16" class="sg" /><rect x="78" y="140" width="72" height="16" class="sg" /></g>
        <g class="rg"><line x1="270" y1="14" x2="270" y2="256" class="gl" /><rect x="258" y="14" width="24" height="14" class="gc" /></g>
      </svg>
    </div>
    <aside class="co" aria-label="Colophon">
      <span class="mn ac">{cur.id} · {cur.w}</span><h2>{cur.t}</h2><p>{cur.tx}</p>
      <div class="cl"><div class="cr"><span class="mn">BODY</span><strong>{gal.pt}pt</strong></div><div class="cr"><span class="mn">LEAD</span><strong>{gal.ld}pt</strong></div></div>
    </aside>
  </section>
  <div class="gz" aria-hidden="true"><div class="gr"><span>OAMARU · {cur.id} · </span><span>OAMARU · {cur.id} · </span></div></div>
  <section class="fs" aria-label="Founts">{#each FN as f, i (f.id)}{@render fountCard(f, i)}{/each}</section>
</div>

<style>
  :global(:root){--bg:oklch(.97 .006 246);--sf:oklch(.99 0 246);--ink:oklch(.16 .02 256);--mut:oklch(.28 .02 256);--acc:oklch(.38 .14 258);--ln:oklch(.78 .016 248);--fd:'Unbounded Variable',sans-serif;--fm:'JetBrains Mono Variable',monospace}
  :global(body){margin:0;background:var(--bg);color:var(--ink);font-family:'Plus Jakarta Sans Variable',sans-serif}
  .sh{max-width:74rem;margin:0 auto;min-height:120svh;padding:1rem;box-sizing:border-box;display:grid;gap:.65rem;align-content:start}
  .ms{padding:.44rem 0 .48rem;border-top:3px solid var(--ink);border-bottom:1px solid var(--ink);display:grid;gap:.14rem}
  .im,.bd,.co,.gz,.fc{border:1px solid var(--ln);border-radius:2px;background:var(--sf)}
  .im,.gz{overflow:hidden}
  .im{position:sticky;top:0;z-index:5;height:5px}
  .if{width:100%;height:100%;background:var(--acc);transform-origin:left;transform:scaleX(.2)}
  .mn,.cr strong,.gr{font-family:var(--fm)}
  .mn{font-size:.69rem;font-weight:600;color:var(--mut)}
  .ac,.gr{color:var(--acc)}
  h1,h2,p{margin:0}
  h1{font:700 clamp(1.8rem,3.4vw,2.75rem)/1.04 var(--fd)}
  h2{font:600 1.12rem/1.15 var(--fd)}
  .ms p,.co p{font-size:.94rem;color:var(--mut)}
  .ch{display:grid;grid-template-columns:1.25fr 1fr;gap:.56rem;align-items:stretch}
  .bd,.co{padding:.52rem}
  .pr{width:100%;height:auto;display:block}
  .pp{fill:oklch(.94 .01 246)}
  .rl{stroke:var(--ln);stroke-width:1.4}
  .dm{fill:oklch(.38 .14 258/.26);stroke:var(--acc);stroke-width:2.2}
  .dm.a2{fill:oklch(.22 .03 256/.2);stroke:var(--ink)}
  .sp,.pb{stroke:var(--ink);stroke-width:1.8}
  .pb{fill:var(--acc)}
  .sg{fill:var(--bg)}
  .gl{stroke:oklch(.44 .16 28);stroke-width:2}
  .gc{fill:oklch(.44 .16 28)}
  .co,.cl,.fc{display:grid;gap:.24rem;align-content:start}
  .cl{padding-top:.28rem;border-top:1px solid var(--ln)}
  .cr{display:flex;justify-content:space-between}
  .cr strong{font-size:.84rem;font-variant-numeric:tabular-nums}
  .gz{padding:.26rem 0}
  .gr{display:flex;width:max-content;white-space:nowrap;font-size:.73rem;font-weight:600;letter-spacing:.12em}
  .fs{display:grid;grid-template-columns:repeat(3,1fr);gap:.42rem}
  .fc{text-align:left;padding:.6rem .68rem;color:var(--ink);gap:.12rem;cursor:pointer}
  .fc strong{font:600 .94rem/1.2 var(--fd)}
  .fc p{font-size:.84rem;color:var(--mut)}
  .fc.on{border-color:var(--acc);background:oklch(.92 .03 252)}
  :focus-visible{outline:2px solid var(--acc)}
  @media(max-width:860px){.ch,.fs{grid-template-columns:1fr}}
  @media(prefers-reduced-motion:reduce){.dl,.dr,.by,.gr,.if,.rg{transform:none!important;opacity:1!important}}
</style>"""
    return _make_row("v9_gsap_bp_10_oamaru_limestone_press", "T2", "motion_webgl", prompt, think, code)


def build_all_rows() -> list[dict[str, Any]]:
    return [
        # 5x T0 Lightweight-Charts v5.4.0 Enterprise Dashboards
        build_01_durban_sugar_terminal(),
        build_02_akita_geothermal_ohlc(),
        build_03_palermo_citrus_coldchain(),
        build_04_tampico_petrochem_spread(),
        build_05_kuching_timber_carbon(),
        # 5x T2 GSAP + ScrollTrigger Typographic & Editorial Monographs
        build_06_cordoba_calligraphy_folio(),
        build_07_urbino_stonecut_specimen(),
        build_08_kanpur_loom_almanac(),
        build_09_valletta_bastion_optics(),
        build_10_oamaru_limestone_press(),
    ]


def _audit_contract(row: dict[str, Any], svelte_code: str) -> list[str]:
    rid = str(row["id"])
    errs: list[str] = []
    if "{@attach " not in svelte_code:
        errs.append("missing_attach_directive")
    if "from 'svelte/attachments'" not in svelte_code:
        errs.append("missing_svelte_attachments_import")
    if "$state.raw" not in svelte_code:
        errs.append("missing_state_raw")
    if "{#snippet " not in svelte_code or "{@render " not in svelte_code:
        errs.append("missing_snippet_render")
    if "motion-safe:" in svelte_code:
        errs.append("forbidden_motion_safe")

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

    if "from 'lightweight-charts'" in svelte_code:
        if "Attachment<HTMLDivElement>" not in svelte_code:
            errs.append("lwc_missing_div_attachment")
        if not re.search(r"<div\b[^>]*\{@attach\s+chartAttach\}", svelte_code):
            errs.append("lwc_attach_not_on_div")
        if re.search(r"<section\b[^>]*\{@attach", svelte_code):
            errs.append("lwc_attach_forbidden_on_section")
        if re.search(r"type\s*:\s*['\"]solid['\"]", svelte_code, re.I):
            errs.append("lwc_forbidden_string_solid")
        for req in (
            "ColorType.Solid",
            "createChart",
            "import type",
            "IChartApi",
            "ISeriesApi",
            "UTCTimestamp",
            "Time",
            "ResizeObserver",
            "chart.remove()",
            "<table",
            "tabular-nums",
        ):
            if req not in svelte_code:
                errs.append(f"lwc_missing:{req}")
    elif "from 'gsap'" in svelte_code:
        if "Attachment<HTMLElement>" not in svelte_code:
            errs.append("gsap_missing_htmlelement_attachment")
        if "{@attach motionAttach}" not in svelte_code:
            errs.append("gsap_missing_motionAttach")
        if "MediaQuery" not in svelte_code or "from 'svelte/reactivity'" not in svelte_code:
            errs.append("gsap_missing_MediaQuery")
        for req in (
            "gsap.registerPlugin(ScrollTrigger)",
            "ctx.revert()",
            "ScrollTrigger.getAll().forEach",
            "gsap.globalTimeline.clear()",
            "gsap.ticker.sleep()",
        ):
            if req not in svelte_code:
                errs.append(f"gsap_missing:{req}")
    else:
        errs.append("unknown_app_category")

    return [f"{rid}:{e}" for e in errs]


def _check_svelte_compiler(rows: list[dict[str, Any]]) -> list[str]:
    payload = [
        {"id": r["id"], "code": extract_files_from_row(r)["src/App.svelte"]}
        for r in rows
    ]
    in_p = Path("/tmp/v9_pack_lwc_gsap_bp_compiler_in.json")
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


def _verify_worker(item: tuple[str, dict[str, str], str, str]) -> dict[str, Any]:
    rid, files, tier, kind = item
    from visual_kinematics_verifier import verify_candidate

    res = verify_candidate(files, aesthetic_world=VERIFIER_WORLD, motion_tier=tier)
    rt = res.get("runtime") or {}
    hygiene = res.get("hygiene") or {}
    static_checks = res.get("static_checks") or {}
    return {
        "id": rid,
        "tier": tier,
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
        "leaked_webgl": rt.get("leaked_webgl_contexts", 0),
        "min_canvas_host_coverage": rt.get("min_canvas_host_coverage", 1.0),
        "min_canvas_non_blank": rt.get("min_canvas_non_blank", 1.0),
        "delta_time": rt.get("delta_time", 0.0),
        "delta_pointer": rt.get("delta_pointer", 0.0),
        "strobe_flicker_detected": bool(rt.get("strobe_flicker_detected", False)),
        "reduced_motion_delta": rt.get("reduced_motion_delta", 1.0),
        "apca_body": rt.get("apca_lc_body"),
        "apca_h1": rt.get("apca_lc_h1"),
        "h1_body_ratio": rt.get("h1_body_ratio"),
    }


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _row_kind(svelte_code: str) -> str:
    return "lwc" if "from 'lightweight-charts'" in svelte_code else "gsap"


def main() -> int:
    t0 = time.perf_counter()
    rows = build_all_rows()
    print(f"[pack_lwc_gsap_bulletproof] Built {len(rows)} bulletproof LWC + GSAP apps", flush=True)

    # 1. Policy, forbidden-city, and strict contract audit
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

    # 2. Zero svelte@5.60.2 compiler errors and warnings (runes: true)
    comp_errs = _check_svelte_compiler(rows)
    print(
        f"[pack_lwc_gsap_bulletproof] svelte/compiler (runes:true): {len(rows) - len(comp_errs)}/{len(rows)} 0-warning clean",
        flush=True,
    )
    if comp_errs:
        for ce in comp_errs:
            print("  COMPILER WARN/ERR:", ce, flush=True)
        return 1

    # 3. Benchmark leakage firewall
    fw = LeakageFirewall(BENCHMARK_PATHS)
    leak_rep = fw.check_corpus(rows, check_intra_clones=True)
    print(
        f"[pack_lwc_gsap_bulletproof] LeakageFirewall: passed={leak_rep['passed']} "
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
        f"[pack_lwc_gsap_bulletproof] Standalone dedup (<0.45): {dstats} | "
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
        f"[pack_lwc_gsap_bulletproof] Cross-pack Jaccard vs {len(existing_rows)} existing rows: "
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
    print(f"[pack_lwc_gsap_bulletproof] Qwen3.8 supervised tokens: min={min_sup} max={max_sup}", flush=True)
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
    in_p = Path("/tmp/v9_pack_lwc_gsap_bp_af_in.json")
    out_p = Path("/tmp/v9_pack_lwc_gsap_bp_af_out.json")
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
        f"[pack_lwc_gsap_bulletproof] @sveltejs/mcp svelte-autofixer: "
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
        jobs.append((r["id"], files, str(r["motion_tier"]), _row_kind(files["src/App.svelte"])))
    print(f"[pack_lwc_gsap_bulletproof] Running LIVE verify_candidate ({VERIFIER_WORLD}) on {len(jobs)} apps...", flush=True)
    v_res: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        futs = [pool.submit(_verify_worker, j) for j in jobs]
        for fut in as_completed(futs):
            rec = fut.result()
            v_res.append(rec)
            apca_b = rec["apca_body"]
            apca_s = f"{apca_b:.1f}" if isinstance(apca_b, (int, float)) else "None"
            print(
                f"  [{'PASS' if rec['passed'] else 'FAIL'}] {rec['id']} ({rec['kind']}/{rec['tier']}) "
                f"apca_b={apca_s} h1r={rec['h1_body_ratio'] or 0:.2f} dt={rec['delta_time']:.4f} "
                f"dp={rec['delta_pointer']:.4f} rm={rec['reduced_motion_delta']:.4f} "
                f"strobe={rec['strobe_flicker_detected']} nb={rec['min_canvas_non_blank']:.3f} "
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
    bad_leak = [x for x in v_res if x["leaked_rafs"] != 0 or x["hygiene_violations"]]
    bad_apca = [x for x in v_res if not isinstance(x["apca_body"], (int, float)) or float(x["apca_body"]) < 75.0]
    bad_lwc = [
        x for x in v_res
        if x["kind"] == "lwc" and float(x["min_canvas_non_blank"]) < 0.10
    ]
    bad_gsap = [
        x for x in v_res
        if x["kind"] == "gsap"
        and (
            max(float(x["delta_time"]), float(x["delta_pointer"])) < 0.015
            or x["strobe_flicker_detected"]
            or float(x["reduced_motion_delta"]) != 0.0
        )
    ]

    print(
        f"[pack_lwc_gsap_bulletproof] Summary: pass={len(v_res) - len(failed)}/{len(v_res)} "
        f"| static_ok={len(v_res) - len(bad_static)}/{len(v_res)} "
        f"| zero_leaks_hygiene={len(v_res) - len(bad_leak)}/{len(v_res)} "
        f"| apca>=75={len(v_res) - len(bad_apca)}/{len(v_res)} "
        f"| lwc_nb>=0.10={5 - len(bad_lwc)}/5 "
        f"| gsap_motion_rm={5 - len(bad_gsap)}/5 "
        f"in {time.perf_counter() - t0:.1f}s",
        flush=True,
    )
    if failed or bad_static or bad_leak or bad_apca or bad_lwc or bad_gsap:
        if bad_apca:
            print("BAD APCA (<75):", [(x["id"], x["apca_body"]) for x in bad_apca], flush=True)
        if bad_lwc:
            print("BAD LWC NON-BLANK (<0.10):", [(x["id"], x["min_canvas_non_blank"]) for x in bad_lwc], flush=True)
        if bad_gsap:
            print(
                "BAD GSAP MOTION/RM:",
                [(x["id"], x["delta_time"], x["delta_pointer"], x["strobe_flicker_detected"], x["reduced_motion_delta"]) for x in bad_gsap],
                flush=True,
            )
        return 1

    write_jsonl(OUT_PATH, rows)
    print(f"[pack_lwc_gsap_bulletproof] CERTIFIED & WROTE {len(rows)} rows -> {OUT_PATH}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
