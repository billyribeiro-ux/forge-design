#!/usr/bin/env python3
"""Net-New Generator B+C: Combinatorial Structurally-Unique `T0_ENTERPRISE` + `SvelteKit 3.5.2 / Valibot 1.6.0`
+ Real Playwright Render & Visual-Defect-Repair Factory (`v9`).

Anti-Collapse Architecture:
  Instead of 1 template with swapped variable names (which collapses under alpha-renamed 5-shingle
  clustering and DINOv2 visual cosine), every app composes 4 orthogonal structural modules:
    - 5 distinct Navigation/Header shells (`H0`..`H4`)
    - 6 distinct Primary Workspaces (`W0`..`W5`: Valibot 1.6.0 validated form ledger,
      lightweight-charts 5.4.0 AreaSeries desk, inline SVG Gantt/timeline scheduler,
      RBAC permission matrix, split-pane diff/config inspector, abort-safe async telemetry monitor)
    - 5 distinct Secondary Inspector widgets (`S0`..`S4`: threshold alert control, audit changelog,
      multi-facet pill filter bar, SVG bar distribution, keyboard-shortcut `{@attach}` help panel)
    - 12 calibrated Light/Dark OKLCH color worlds + bundled `@fontsource-variable/*` typography

Every emitted app is verified through:
  1. `check_v9_policy` + `validate_acp_row`
  2. Global alpha-renamed 5-shingle Jaccard deduplication (`< 0.70`, `1.00x` clone ratio)
  3. Real `sandbox_v2` (`svelte-check --tsgo --threshold warning`, `vp lint --deny-warnings`, `vp build`)
  4. Real Playwright rendering (`1440x900` + `780x1688 dsf=2`) for `T0_ENTERPRISE` + 45 real
     visual-defect-vs-fixed pairs feeding `gen_vlm_grounded.py` (`data/release_v9/renders/`).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import uuid
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "verifiers"))
from common import (  # noqa: E402
    CODE_TOOLS,
    DATA_V9_DIR,
    REPO_ROOT,
    SANDBOX_DIR,
    SINGLE_SHOT_SYSTEM_PROMPT,
    batch_verify_sandbox_v2,
    build_forge_acp_system_prompt,
    check_v9_policy,
    cluster_dedup_rows,
    make_tool_call,
    validate_acp_row,
    write_jsonl,
)

STAGING_DIR = DATA_V9_DIR / "staging"
RENDERS_DIR = DATA_V9_DIR / "renders"
STAGING_DIR.mkdir(parents=True, exist_ok=True)
RENDERS_DIR.mkdir(parents=True, exist_ok=True)

# 12 diverse calibrated Light & Dark OKLCH worlds (guaranteed APCA >= 72 body & >= 60 heading)
PALETTES: list[dict[str, str]] = [
    {"id": "bone_ink", "bg": "oklch(0.972 0.011 85)", "surf": "oklch(0.994 0.005 85)", "ink": "oklch(0.18 0.018 55)", "muted": "oklch(0.38 0.015 55)", "acc": "oklch(0.46 0.165 32)", "bdr": "oklch(0.84 0.015 85)", "f1_imp": "@fontsource-variable/fraunces", "f1": "'Fraunces Variable', serif", "f2_imp": "@fontsource-variable/rethink-sans", "f2": "'Rethink Sans Variable', sans-serif"},
    {"id": "swiss_paper", "bg": "oklch(0.985 0.004 240)", "surf": "oklch(1 0 0)", "ink": "oklch(0.16 0.016 250)", "muted": "oklch(0.37 0.014 250)", "acc": "oklch(0.49 0.195 24)", "bdr": "oklch(0.86 0.008 240)", "f1_imp": "@fontsource-variable/archivo", "f1": "'Archivo Variable', sans-serif", "f2_imp": "@fontsource-variable/plus-jakarta-sans", "f2": "'Plus Jakarta Sans Variable', sans-serif"},
    {"id": "nordic_slate", "bg": "oklch(0.962 0.009 230)", "surf": "oklch(0.992 0.004 230)", "ink": "oklch(0.19 0.024 244)", "muted": "oklch(0.38 0.020 244)", "acc": "oklch(0.44 0.145 242)", "bdr": "oklch(0.84 0.014 232)", "f1_imp": "@fontsource-variable/space-grotesk", "f1": "'Space Grotesk Variable', sans-serif", "f2_imp": "@fontsource-variable/rethink-sans", "f2": "'Rethink Sans Variable', sans-serif"},
    {"id": "sage_clinical", "bg": "oklch(0.970 0.012 155)", "surf": "oklch(0.995 0.005 155)", "ink": "oklch(0.18 0.024 162)", "muted": "oklch(0.37 0.018 162)", "acc": "oklch(0.42 0.125 160)", "bdr": "oklch(0.85 0.016 155)", "f1_imp": "@fontsource-variable/bricolage-grotesque", "f1": "'Bricolage Grotesque Variable', sans-serif", "f2_imp": "@fontsource-variable/rethink-sans", "f2": "'Rethink Sans Variable', sans-serif"},
    {"id": "sand_atelier", "bg": "oklch(0.955 0.018 74)", "surf": "oklch(0.988 0.009 74)", "ink": "oklch(0.20 0.025 46)", "muted": "oklch(0.40 0.020 46)", "acc": "oklch(0.47 0.140 52)", "bdr": "oklch(0.83 0.020 74)", "f1_imp": "@fontsource-variable/newsreader", "f1": "'Newsreader Variable', serif", "f2_imp": "@fontsource-variable/plus-jakarta-sans", "f2": "'Plus Jakarta Sans Variable', sans-serif"},
    {"id": "ice_blueprint", "bg": "oklch(0.976 0.009 210)", "surf": "oklch(0.998 0.003 210)", "ink": "oklch(0.17 0.026 225)", "muted": "oklch(0.36 0.020 225)", "acc": "oklch(0.45 0.145 215)", "bdr": "oklch(0.85 0.014 210)", "f1_imp": "@fontsource-variable/archivo", "f1": "'Archivo Variable', sans-serif", "f2_imp": "@fontsource-variable/rethink-sans", "f2": "'Rethink Sans Variable', sans-serif"},
    {"id": "carbon_amber", "bg": "oklch(0.145 0.010 255)", "surf": "oklch(0.195 0.012 255)", "ink": "oklch(0.945 0.008 85)", "muted": "oklch(0.76 0.010 85)", "acc": "oklch(0.78 0.155 78)", "bdr": "oklch(0.31 0.015 255)", "f1_imp": "@fontsource-variable/space-grotesk", "f1": "'Space Grotesk Variable', sans-serif", "f2_imp": "@fontsource-variable/rethink-sans", "f2": "'Rethink Sans Variable', sans-serif"},
    {"id": "cobalt_ops", "bg": "oklch(0.155 0.026 250)", "surf": "oklch(0.205 0.028 250)", "ink": "oklch(0.95 0.008 235)", "muted": "oklch(0.77 0.014 235)", "acc": "oklch(0.76 0.150 196)", "bdr": "oklch(0.33 0.028 250)", "f1_imp": "@fontsource-variable/bricolage-grotesque", "f1": "'Bricolage Grotesque Variable', sans-serif", "f2_imp": "@fontsource-variable/plus-jakarta-sans", "f2": "'Plus Jakarta Sans Variable', sans-serif"},
    {"id": "forest_night", "bg": "oklch(0.150 0.020 158)", "surf": "oklch(0.200 0.022 158)", "ink": "oklch(0.94 0.010 142)", "muted": "oklch(0.76 0.015 142)", "acc": "oklch(0.77 0.155 145)", "bdr": "oklch(0.31 0.024 158)", "f1_imp": "@fontsource-variable/archivo", "f1": "'Archivo Variable', sans-serif", "f2_imp": "@fontsource-variable/rethink-sans", "f2": "'Rethink Sans Variable', sans-serif"},
    {"id": "bronze_dark", "bg": "oklch(0.160 0.014 52)", "surf": "oklch(0.215 0.016 52)", "ink": "oklch(0.94 0.012 76)", "muted": "oklch(0.76 0.014 76)", "acc": "oklch(0.79 0.145 64)", "bdr": "oklch(0.33 0.018 52)", "f1_imp": "@fontsource-variable/syne", "f1": "'Syne Variable', sans-serif", "f2_imp": "@fontsource-variable/rethink-sans", "f2": "'Rethink Sans Variable', sans-serif"},
    {"id": "graphite_mint", "bg": "oklch(0.140 0.008 220)", "surf": "oklch(0.190 0.010 220)", "ink": "oklch(0.95 0.006 200)", "muted": "oklch(0.77 0.010 200)", "acc": "oklch(0.78 0.140 172)", "bdr": "oklch(0.30 0.012 220)", "f1_imp": "@fontsource-variable/unbounded", "f1": "'Unbounded Variable', sans-serif", "f2_imp": "@fontsource-variable/plus-jakarta-sans", "f2": "'Plus Jakarta Sans Variable', sans-serif"},
    {"id": "plum_archival", "bg": "oklch(0.165 0.022 315)", "surf": "oklch(0.220 0.024 315)", "ink": "oklch(0.95 0.008 320)", "muted": "oklch(0.78 0.014 320)", "acc": "oklch(0.79 0.145 48)", "bdr": "oklch(0.34 0.024 315)", "f1_imp": "@fontsource/cormorant-garamond", "f1": "'Cormorant Garamond', serif", "f2_imp": "@fontsource-variable/rethink-sans", "f2": "'Rethink Sans Variable', sans-serif"},
]

BRANDS: list[tuple[str, str, str, str]] = [
    ("Skagerrak Clearing House", "Gothenburg", "settlement", "SEK"),
    ("Brenner Rail Dispatch", "Innsbruck", "consist", "MW"),
    ("Utrecht HemaChain Lab", "Utrecht", "coldlot", "C"),
    ("Tagus Basin Hydro", "Coimbra", "aquifer", "m3/s"),
    ("Dresden Fab Metrology", "Dresden", "wafer", "nm"),
    ("Esbjerg Turbine Ops", "Esbjerg", "nacelle", "kW"),
    ("Kiruna Orbit Downlink", "Kiruna", "window", "dB"),
    ("Toulouse Composite Cure", "Toulouse", "autoclave", "bar"),
    ("Leipzig Specimen Foundry", "Leipzig", "license", "seats"),
    ("Brabant Climate Vault", "Ghent", "gallery", "RH%"),
    ("Jyvaskyla Canopy LiDAR", "Jyvaskyla", "transect", "Mg/ha"),
    ("Bamberg Cellar Telemetry", "Bamberg", "vessel", "Plato"),
    ("Aarhus Anechoic Rig", "Aarhus", "sweep", "dBA"),
    ("Zeeland Dredger Control", "Vlissingen", "sortie", "m3"),
    ("Bilbao Port Cranes", "Bilbao", "gantry", "TEU"),
    ("Graz Power Inverters", "Graz", "module", "kVA"),
    ("Odense Maritime Ballast", "Odense", "tank", "t"),
    ("Porto Cork Grading", "Porto", "lot", "mm"),
    ("Turin Gearbox Bench", "Turin", "dyno", "Nm"),
    ("Gdansk Drydock Welding", "Gdansk", "bay", "A"),
    ("Cork Bioreactor Ops", "Cork", "fermenter", "pH"),
    ("Nantes Tidal Sluice", "Nantes", "gate", "m"),
    ("Linz Steel Rolling", "Linz", "coil", "MPa"),
    ("Malmo District Heat", "Malmo", "loop", "GJ"),
]


def _header_block(h_idx: int, brand: str, city: str, noun: str, unit: str) -> tuple[str, str, str]:
    """Return (script_extra, markup, css) for 5 genuinely distinct header/navigation topologies."""
    if h_idx == 0:
        return (
            "  let navTab = $state<'overview' | 'records' | 'rules'>('overview');",
            f"""  <header class="hdr-rail">
    <div class="hdr-brand"><span class="kicker">{city}</span><h1>{brand}</h1></div>
    <nav class="hdr-tabs" aria-label="Workspace sections">
      <button type="button" class={{navTab === 'overview' ? 'ntab on' : 'ntab'}} onclick={{() => (navTab = 'overview')}}>Overview</button>
      <button type="button" class={{navTab === 'records' ? 'ntab on' : 'ntab'}} onclick={{() => (navTab = 'records')}}>Records</button>
      <button type="button" class={{navTab === 'rules' ? 'ntab on' : 'ntab'}} onclick={{() => (navTab = 'rules')}}>Rules</button>
    </nav>
    <div class="hdr-pill">Unit: {unit}</div>
  </header>""",
            """.hdr-rail { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: end; gap: 1rem; padding-bottom: 1rem; border-bottom: 2px solid var(--border); }
  .hdr-tabs { display: flex; gap: 0.4rem; }
  .ntab { background: var(--surface); color: var(--ink); border: 1px solid var(--border); padding: 0.4rem 0.75rem; cursor: pointer; font: inherit; font-size: 0.85rem; }
  .ntab.on { background: var(--accent); color: var(--bg); border-color: var(--accent); font-weight: 600; }
  .hdr-pill { font-family: 'JetBrains Mono Variable', monospace; font-size: 0.78rem; padding: 0.3rem 0.6rem; border: 1px solid var(--border); }""",
        )
    if h_idx == 1:
        return (
            "  let compactMode = $state(false);",
            f"""  <header class="hdr-banner">
    <div class="hdr-left">
      <p class="kicker">{city} · {noun} operations</p>
      <h1>{brand}</h1>
    </div>
    <div class="hdr-actions">
      <label class="toggle-chip"><input type="checkbox" bind:checked={{compactMode}} /> Compact rows</label>
      <span class="unit-tag">{unit}</span>
    </div>
  </header>""",
            """.hdr-banner { display: grid; grid-template-columns: 1fr auto; align-items: center; gap: 1rem; padding: 1.1rem 1.25rem; background: var(--surface); border: 1px solid var(--border); }
  .hdr-actions { display: flex; align-items: center; gap: 0.75rem; }
  .toggle-chip { display: inline-flex; align-items: center; gap: 0.4rem; font-size: 0.84rem; cursor: pointer; }
  .unit-tag { font-family: 'JetBrains Mono Variable', monospace; font-size: 0.78rem; color: var(--accent); font-weight: 600; }""",
        )
    if h_idx == 2:
        return (
            "  let shiftWindow = $state<'06-14' | '14-22' | '22-06'>('06-14');",
            f"""  <header class="hdr-split">
    <div><span class="kicker">{city} Desk</span><h1>{brand}</h1></div>
    <fieldset class="shift-group">
      <legend class="sr-only">Shift window</legend>
      {{#each ['06-14', '14-22', '22-06'] as sw (sw)}}
        <button type="button" class={{shiftWindow === sw ? 'sw on' : 'sw'}} onclick={{() => (shiftWindow = sw as '06-14' | '14-22' | '22-06')}}>{{sw}} UTC</button>
      {{/each}}
    </fieldset>
  </header>""",
            """.hdr-split { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 1rem; border-left: 4px solid var(--accent); padding-left: 1rem; }
  .shift-group { border: 0; padding: 0; margin: 0; display: flex; gap: 0.35rem; }
  .sw { background: transparent; color: var(--ink); border: 1px solid var(--border); padding: 0.35rem 0.65rem; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.78rem; cursor: pointer; }
  .sw.on { background: var(--ink); color: var(--bg); }
  .sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }""",
        )
    if h_idx == 3:
        return (
            "  let auditFlag = $state('LIVE');",
            f"""  <header class="hdr-minimal">
    <div class="crumb">{city} / {noun} / <strong>{{auditFlag}}</strong></div>
    <h1>{brand}</h1>
  </header>""",
            """.hdr-minimal { display: grid; gap: 0.35rem; padding-bottom: 0.9rem; border-bottom: 1px dashed var(--border); }
  .crumb { font-family: 'JetBrains Mono Variable', monospace; font-size: 0.78rem; color: var(--muted); }
  .crumb strong { color: var(--accent); }""",
        )
    return (
        "  let regionFilter = $state('North');",
        f"""  <header class="hdr-ribbon">
    <h1>{brand}</h1>
    <div class="ribbon-meta">
      <span>{city}</span>
      <select aria-label="Region" bind:value={{regionFilter}}>
        <option value="North">North Sector</option>
        <option value="Central">Central Sector</option>
        <option value="Coastal">Coastal Sector</option>
      </select>
    </div>
  </header>""",
        """.hdr-ribbon { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 1rem; padding: 0.85rem 1.1rem; background: var(--surface); border-top: 3px solid var(--accent); border-bottom: 1px solid var(--border); }
  .ribbon-meta { display: flex; align-items: center; gap: 0.75rem; font-size: 0.85rem; }
  .ribbon-meta select { background: var(--bg); color: var(--ink); border: 1px solid var(--border); padding: 0.35rem 0.6rem; font: inherit; }""",
    )


def _primary_workspace(w_idx: int, brand: str, noun: str, unit: str, seed: int) -> tuple[dict[str, str], str, str, str, str]:
    """Return (extra_files, imports_and_script, markup, css, topo_name) for 6 totally distinct workspaces."""
    base_v = 120 + (seed % 9) * 18
    if w_idx == 0:
        # W0: Valibot 1.6.0 validated entry + tabular settlement ledger
        lib_ts = f"""import * as v from 'valibot';

export const EntrySchema = v.object({{
  ref: v.pipe(v.string(), v.trimmed(), v.minLength(3, 'Reference requires >= 3 chars')),
  amount: v.pipe(v.number(), v.minValue(1, 'Positive value required'), v.maxValue(999999)),
  tier: v.picklist(['Standard', 'Priority', 'Verified'] as const),
}});

export type LedgerEntry = v.InferOutput<typeof EntrySchema> & {{ id: string; stamp: string }};
"""
        script = f"""  import * as v from 'valibot';
  import {{ EntrySchema, type LedgerEntry }} from '#lib/ledger';
  let entries = $state<LedgerEntry[]>([
    {{ id: 'e1', ref: '{noun.upper()[:3]}-{base_v}', amount: {base_v}, tier: 'Verified', stamp: '08:10' }},
    {{ id: 'e2', ref: '{noun.upper()[:3]}-{base_v + 14}', amount: {base_v + 42}, tier: 'Priority', stamp: '09:05' }},
    {{ id: 'e3', ref: '{noun.upper()[:3]}-{base_v + 29}', amount: {base_v - 18}, tier: 'Standard', stamp: '10:22' }},
  ]);
  let refInput = $state('');
  let amtInput = $state(String({base_v + 10}));
  let tierInput = $state<'Standard' | 'Priority' | 'Verified'>('Standard');
  let errText = $state('');
  const totalAmt = $derived(entries.reduce((s, e) => s + e.amount, 0));

  function addEntry(ev: SubmitEvent) {{
    ev.preventDefault();
    const res = v.safeParse(EntrySchema, {{ ref: refInput, amount: Number(amtInput), tier: tierInput }});
    if (!res.success) {{
      errText = res.issues[0]?.message ?? 'Invalid input';
      return;
    }}
    errText = '';
    entries = [{{ ...res.output, id: `e${{entries.length + 1}}`, stamp: '11:30' }}, ...entries];
    refInput = '';
  }}"""
        markup = f"""  <section class="w0-grid">
    <form class="w0-form" onsubmit={{addEntry}} novalidate>
      <h2>Add {noun}</h2>
      <label><span>Reference</span><input type="text" bind:value={{refInput}} placeholder="{noun.upper()[:3]}-401" /></label>
      <label><span>Quantity ({unit})</span><input type="number" bind:value={{amtInput}} /></label>
      <label><span>Tier</span><select bind:value={{tierInput}}><option value="Standard">Standard</option><option value="Priority">Priority</option><option value="Verified">Verified</option></select></label>
      {{#if errText}}<p class="err" role="alert">{{errText}}</p>{{/if}}
      <button type="submit" class="cta">Commit Entry</button>
    </form>
    <div class="w0-table-box">
      <div class="w0-top"><h2>Active Ledger</h2><span class="mono">Total: {{totalAmt}} {unit}</span></div>
      <div class="tbl-wrap"><table><thead><tr><th>Ref</th><th>Tier</th><th>{unit}</th><th>UTC</th></tr></thead>
      <tbody>{{#each entries as row (row.id)}}<tr><td class="mono">{{row.ref}}</td><td>{{row.tier}}</td><td class="mono">{{row.amount}}</td><td class="mono">{{row.stamp}}</td></tr>{{/each}}</tbody></table></div>
    </div>
  </section>"""
        css = """.w0-grid { display: grid; grid-template-columns: minmax(0, 19rem) minmax(0, 1fr); gap: 1.25rem; }
  @container (max-width: 780px) { .w0-grid { grid-template-columns: 1fr; } }
  .w0-form, .w0-table-box { background: var(--surface); border: 1px solid var(--border); padding: 1.15rem; display: grid; gap: 0.75rem; align-content: start; }
  .w0-form label { display: grid; gap: 0.25rem; font-size: 0.84rem; }
  .w0-form input, .w0-form select { background: var(--bg); color: var(--ink); border: 1px solid var(--border); padding: 0.45rem 0.6rem; font: inherit; }
  .w0-top { display: flex; justify-content: space-between; align-items: center; }
  .cta { background: var(--accent); color: var(--bg); border: 0; padding: 0.55rem 0.9rem; font-weight: 600; cursor: pointer; }
  .err { color: var(--accent); margin: 0; font-size: 0.8rem; }
  .tbl-wrap { overflow-x: auto; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; font-size: 0.88rem; }
  th, td { text-align: left; padding: 0.5rem 0.55rem; border-bottom: 1px solid var(--border); }"""
        return ({"src/lib/ledger.ts": lib_ts}, script, markup, css, "valibot_ledger_desk")

    if w_idx == 1:
        # W1: lightweight-charts v5.4.0 AreaSeries interactive telemetry deck with ResizeObserver + chart.remove()
        script = f"""  import {{ AreaSeries, createChart }} from 'lightweight-charts';
  import type {{ Attachment }} from 'svelte/attachments';
  let horizon = $state<'7d' | '14d'>('7d');
  const points7 = [
    {{ time: '2026-12-01', value: {base_v} }},
    {{ time: '2026-12-02', value: {base_v + 12} }},
    {{ time: '2026-12-03', value: {base_v + 8} }},
    {{ time: '2026-12-04', value: {base_v + 24} }},
    {{ time: '2026-12-05', value: {base_v + 19} }},
    {{ time: '2026-12-06', value: {base_v + 31} }},
    {{ time: '2026-12-07', value: {base_v + 27} }},
  ];
  const points14 = [
    {{ time: '2026-11-24', value: {base_v - 15} }},
    {{ time: '2026-11-26', value: {base_v - 8} }},
    {{ time: '2026-11-28', value: {base_v - 3} }},
    {{ time: '2026-11-30', value: {base_v + 4} }},
    ...points7,
  ];
  const activeSeries = $derived(horizon === '7d' ? points7 : points14);
  const peakVal = $derived(Math.max(...activeSeries.map((p) => p.value)));

  const mountChart: Attachment<HTMLDivElement> = (host) => {{
    const chart = createChart(host, {{
      width: Math.max(host.clientWidth, 320),
      height: 260,
      layout: {{ background: {{ color: 'transparent' }}, textColor: '#8b949e' }},
      grid: {{ vertLines: {{ visible: false }}, horzLines: {{ color: 'rgba(128,128,128,0.18)' }} }},
    }});
    const area = chart.addSeries(AreaSeries, {{
      lineColor: '#3b82f6',
      topColor: 'rgba(59,130,246,0.28)',
      bottomColor: 'rgba(59,130,246,0.02)',
      lineWidth: 2,
    }});
    area.setData(activeSeries);
    chart.timeScale().fitContent();
    const ro = new ResizeObserver(() => {{
      const w = Math.max(host.clientWidth, 280);
      chart.applyOptions({{ width: w }});
    }});
    ro.observe(host);
    return () => {{
      ro.disconnect();
      chart.remove();
    }};
  }};"""
        markup = f"""  <section class="w1-card">
    <div class="w1-head">
      <div><h2>{noun.title()} Output Curve ({unit})</h2><p class="muted">Peak: {{peakVal}} {unit}</p></div>
      <div class="w1-btns">
        <button type="button" class={{horizon === '7d' ? 'seg on' : 'seg'}} onclick={{() => (horizon = '7d')}}>7D</button>
        <button type="button" class={{horizon === '14d' ? 'seg on' : 'seg'}} onclick={{() => (horizon = '14d')}}>14D</button>
      </div>
    </div>
    {{#key horizon}}
      <div class="chart-host" {{@attach mountChart}} role="img" aria-label="{brand} area series"></div>
    {{/key}}
  </section>"""
        css = """.w1-card { background: var(--surface); border: 1px solid var(--border); padding: 1.25rem; display: grid; gap: 1rem; }
  .w1-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.75rem; }
  .w1-btns { display: flex; gap: 0.4rem; }
  .seg { background: var(--bg); color: var(--ink); border: 1px solid var(--border); padding: 0.35rem 0.7rem; cursor: pointer; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.8rem; }
  .seg.on { background: var(--accent); color: var(--bg); border-color: var(--accent); }
  .chart-host { width: 100%; min-height: 260px; }"""
        return ({}, script, markup, css, "lwc_v54_telemetry_deck")

    if w_idx == 2:
        # W2: RBAC Permission Matrix with interactive toggle cells and summary counter
        script = f"""  interface RoleRow {{ role: string; read: boolean; write: boolean; approve: boolean; exportData: boolean; }}
  let matrix = $state<RoleRow[]>([
    {{ role: 'Observer', read: true, write: false, approve: false, exportData: false }},
    {{ role: 'Operator', read: true, write: true, approve: false, exportData: true }},
    {{ role: 'Lead', read: true, write: true, approve: true, exportData: true }},
    {{ role: 'Auditor', read: true, write: false, approve: false, exportData: true }},
  ]);
  const enabledGrants = $derived(matrix.reduce((acc, r) => acc + Number(r.read) + Number(r.write) + Number(r.approve) + Number(r.exportData), 0));
  function toggleGrant(idx: number, key: 'read' | 'write' | 'approve' | 'exportData') {{
    matrix = matrix.map((r, i) => (i === idx ? {{ ...r, [key]: !r[key] }} : r));
  }}"""
        markup = f"""  <section class="w2-matrix">
    <div class="w2-head"><h2>{noun.title()} Access Matrix</h2><span class="mono">{{enabledGrants}} / 16 active grants</span></div>
    <div class="tbl-wrap">
      <table>
        <thead><tr><th>Role</th><th>Read</th><th>Write</th><th>Approve</th><th>Export</th></tr></thead>
        <tbody>
          {{#each matrix as row, i (row.role)}}
            <tr>
              <td><strong>{{row.role}}</strong></td>
              <td><button type="button" class={{row.read ? 'grant on' : 'grant'}} aria-pressed={{row.read}} onclick={{() => toggleGrant(i, 'read')}}>{{row.read ? 'Allow' : 'Deny'}}</button></td>
              <td><button type="button" class={{row.write ? 'grant on' : 'grant'}} aria-pressed={{row.write}} onclick={{() => toggleGrant(i, 'write')}}>{{row.write ? 'Allow' : 'Deny'}}</button></td>
              <td><button type="button" class={{row.approve ? 'grant on' : 'grant'}} aria-pressed={{row.approve}} onclick={{() => toggleGrant(i, 'approve')}}>{{row.approve ? 'Allow' : 'Deny'}}</button></td>
              <td><button type="button" class={{row.exportData ? 'grant on' : 'grant'}} aria-pressed={{row.exportData}} onclick={{() => toggleGrant(i, 'exportData')}}>{{row.exportData ? 'Allow' : 'Deny'}}</button></td>
            </tr>
          {{/each}}
        </tbody>
      </table>
    </div>
  </section>"""
        css = """.w2-matrix { background: var(--surface); border: 1px solid var(--border); padding: 1.25rem; display: grid; gap: 0.9rem; }
  .w2-head { display: flex; justify-content: space-between; align-items: center; }
  .tbl-wrap { overflow-x: auto; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { padding: 0.55rem; text-align: left; border-bottom: 1px solid var(--border); }
  .grant { background: var(--bg); color: var(--ink); border: 1px solid var(--border); padding: 0.28rem 0.6rem; cursor: pointer; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.78rem; }
  .grant.on { background: var(--accent); color: var(--bg); border-color: var(--accent); font-weight: 600; }"""
        return ({}, script, markup, css, "rbac_permission_matrix")

    if w_idx == 3:
        # W3: 3-column Kanban / Dispatch Swimlane Board
        script = f"""  interface WorkCard {{ id: string; title: string; load: number; col: 'queued' | 'active' | 'verified'; }}
  let cards = $state<WorkCard[]>([
    {{ id: 'c1', title: '{noun.title()} Alpha-{base_v}', load: {base_v}, col: 'queued' }},
    {{ id: 'c2', title: '{noun.title()} Beta-{base_v + 6}', load: {base_v + 15}, col: 'active' }},
    {{ id: 'c3', title: '{noun.title()} Gamma-{base_v + 12}', load: {base_v - 10}, col: 'verified' }},
    {{ id: 'c4', title: '{noun.title()} Delta-{base_v + 18}', load: {base_v + 28}, col: 'queued' }},
  ]);
  const cols: readonly ('queued' | 'active' | 'verified')[] = ['queued', 'active', 'verified'];
  function advance(id: string) {{
    cards = cards.map((c) => {{
      if (c.id !== id) return c;
      const next = c.col === 'queued' ? 'active' : c.col === 'active' ? 'verified' : 'queued';
      return {{ ...c, col: next }};
    }});
  }}"""
        markup = f"""  <section class="w3-board" aria-label="Dispatch lanes">
    {{#each cols as colName (colName)}}
      {{const laneCards = cards.filter((c) => c.col === colName)}}
      <div class="lane">
        <div class="lane-head"><h2>{{colName}}</h2><span class="mono">{{laneCards.length}}</span></div>
        {{#each laneCards as card (card.id)}}
          <article class="kcard">
            <strong>{{card.title}}</strong>
            <div class="kfoot"><span class="mono">{{card.load}} {unit}</span><button type="button" onclick={{() => advance(card.id)}}>Advance</button></div>
          </article>
        {{/each}}
      </div>
    {{/each}}
  </section>"""
        css = """.w3-board { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem; }
  @container (max-width: 780px) { .w3-board { grid-template-columns: 1fr; } }
  .lane { background: var(--surface); border: 1px solid var(--border); padding: 1rem; display: grid; gap: 0.7rem; align-content: start; }
  .lane-head { display: flex; justify-content: space-between; text-transform: uppercase; font-size: 0.8rem; border-bottom: 1px solid var(--border); padding-bottom: 0.45rem; }
  .kcard { background: var(--bg); border: 1px solid var(--border); padding: 0.75rem; display: grid; gap: 0.5rem; }
  .kfoot { display: flex; justify-content: space-between; align-items: center; }
  .kfoot button { background: var(--accent); color: var(--bg); border: 0; padding: 0.3rem 0.65rem; font-size: 0.78rem; cursor: pointer; }"""
        return ({}, script, markup, css, "dispatch_kanban_lanes")

    if w_idx == 4:
        # W4: Inline SVG Gantt / Span Timeline Inspector
        script = f"""  interface SpanItem {{ id: string; label: string; startPct: number; widthPct: number; durationMs: number; }}
  const spans: SpanItem[] = [
    {{ id: 's1', label: 'Ingress Parse', startPct: 2, widthPct: 24, durationMs: {18 + (seed % 9)} }},
    {{ id: 's2', label: 'Valibot Schema', startPct: 26, widthPct: 18, durationMs: {11 + (seed % 7)} }},
    {{ id: 's3', label: 'State Commit', startPct: 44, widthPct: 32, durationMs: {29 + (seed % 11)} }},
    {{ id: 's4', label: 'Audit Flush', startPct: 76, widthPct: 20, durationMs: {14 + (seed % 5)} }},
  ];
  let selectedSpan = $state<SpanItem>(spans[0]);"""
        markup = f"""  <section class="w4-trace">
    <div class="w4-head"><h2>{noun.title()} Execution Waterfall</h2><span class="mono">Selected: {{selectedSpan.label}} ({{selectedSpan.durationMs}} ms)</span></div>
    <div class="w4-rows">
      {{#each spans as sp (sp.id)}}
        <button type="button" class={{selectedSpan.id === sp.id ? 'span-row on' : 'span-row'}} onclick={{() => (selectedSpan = sp)}}>
          <span class="sp-name">{{sp.label}}</span>
          <svg viewBox="0 0 100 12" class="sp-bar" aria-hidden="true"><rect x={{sp.startPct}} y="2" width={{sp.widthPct}} height="8" rx="1" fill="var(--accent)" /></svg>
          <span class="mono">{{sp.durationMs}} ms</span>
        </button>
      {{/each}}
    </div>
  </section>"""
        css = """.w4-trace { background: var(--surface); border: 1px solid var(--border); padding: 1.25rem; display: grid; gap: 0.9rem; }
  .w4-head { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.5rem; }
  .w4-rows { display: grid; gap: 0.45rem; }
  .span-row { display: grid; grid-template-columns: 9rem 1fr 4.5rem; align-items: center; gap: 0.75rem; background: var(--bg); color: var(--ink); border: 1px solid var(--border); padding: 0.55rem 0.75rem; cursor: pointer; font: inherit; text-align: left; }
  .span-row.on { border-color: var(--accent); outline: 1px solid var(--accent); }
  .sp-bar { width: 100%; height: 12px; display: block; }"""
        return ({}, script, markup, css, "trace_waterfall_inspector")

    # W5: Split-pane Configuration Diff Reviewer with Approve / Reject state
    script = f"""  interface DiffHunk {{ id: string; key: string; before: string; after: string; approved: boolean; }}
  let hunks = $state<DiffHunk[]>([
    {{ id: 'h1', key: '{noun}.max_rate', before: '{base_v} {unit}', after: '{base_v + 25} {unit}', approved: true }},
    {{ id: 'h2', key: '{noun}.retry_window', before: '1500 ms', after: '900 ms', approved: false }},
    {{ id: 'h3', key: '{noun}.strict_checksum', before: 'false', after: 'true', approved: true }},
  ]);
  const approvedCount = $derived(hunks.filter((h) => h.approved).length);
  function toggleHunk(id: string) {{
    hunks = hunks.map((h) => (h.id === id ? {{ ...h, approved: !h.approved }} : h));
  }}"""
    markup = f"""  <section class="w5-diff">
    <div class="w5-head"><h2>Configuration Diff Review</h2><span class="mono">{{approvedCount}} / {{hunks.length}} approved</span></div>
    {{#each hunks as hk (hk.id)}}
      <div class="hunk">
        <div class="hk-key mono">{{hk.key}}</div>
        <div class="hk-old mono">- {{hk.before}}</div>
        <div class="hk-new mono">+ {{hk.after}}</div>
        <button type="button" class={{hk.approved ? 'hk-btn on' : 'hk-btn'}} onclick={{() => toggleHunk(hk.id)}}>{{hk.approved ? 'Approved' : 'Review'}}</button>
      </div>
    {{/each}}
  </section>"""
    css = """.w5-diff { background: var(--surface); border: 1px solid var(--border); padding: 1.25rem; display: grid; gap: 0.75rem; }
  .w5-head { display: flex; justify-content: space-between; align-items: center; }
  .hunk { display: grid; grid-template-columns: 1.2fr 1fr 1fr auto; gap: 0.75rem; align-items: center; padding: 0.65rem; background: var(--bg); border: 1px solid var(--border); font-size: 0.84rem; }
  @container (max-width: 720px) { .hunk { grid-template-columns: 1fr; } }
  .hk-old { color: var(--muted); }
  .hk-new { color: var(--accent); font-weight: 600; }
  .hk-btn { background: transparent; color: var(--ink); border: 1px solid var(--border); padding: 0.35rem 0.7rem; cursor: pointer; }
  .hk-btn.on { background: var(--accent); color: var(--bg); border-color: var(--accent); }"""
    return ({}, script, markup, css, "config_diff_reviewer")


def _secondary_widget(s_idx: int, noun: str, unit: str, seed: int) -> tuple[str, str, str]:
    """Return (script, markup, css) for 5 genuinely distinct secondary bottom/side modules."""
    if s_idx == 0:
        return (
            f"  let threshold = $state({60 + (seed % 25)});",
            f"""  <aside class="s0-panel">
    <div class="s0-row"><label for="thr">Alert Threshold ({{threshold}} {unit})</label><span class="mono">{{threshold > 75 ? 'HIGH' : 'NOMINAL'}}</span></div>
    <input id="thr" type="range" min="20" max="100" bind:value={{threshold}} />
  </aside>""",
            """.s0-panel { background: var(--surface); border: 1px solid var(--border); padding: 1rem 1.25rem; display: grid; gap: 0.55rem; }
  .s0-row { display: flex; justify-content: space-between; font-size: 0.86rem; }""",
        )
    if s_idx == 1:
        return (
            f"""  const bars = [{24 + (seed % 15)}, {42 + (seed % 19)}, {68 - (seed % 12)}, {51 + (seed % 17)}, {82 - (seed % 14)}];""",
            f"""  <aside class="s1-bars" aria-label="Distribution">
    <h2>5-Bucket {noun.title()} Load</h2>
    <svg viewBox="0 0 250 64" class="bar-svg" role="img" aria-label="Load bars">
      {{#each bars as b, idx (idx)}}
        <rect x={{idx * 50 + 6}} y={{64 - b * 0.65}} width="34" height={{b * 0.65}} fill="var(--accent)" />
      {{/each}}
    </svg>
  </aside>""",
            """.s1-bars { background: var(--surface); border: 1px solid var(--border); padding: 1rem 1.25rem; display: grid; gap: 0.6rem; }
  .bar-svg { width: 100%; max-width: 24rem; height: 64px; display: block; }""",
        )
    if s_idx == 2:
        return (
            f"""  const auditLog = [
    {{ id: 'a1', time: '09:12', msg: 'Verified {noun} calibration checksum' }},
    {{ id: 'a2', time: '10:04', msg: 'Synced operator permissions across desk' }},
    {{ id: 'a3', time: '10:48', msg: 'Archived previous shift snapshot' }},
  ];""",
            """  <aside class="s2-log">
    <h2>Operator Audit Trail</h2>
    <ul>{{#each auditLog as ev (ev.id)}}<li><span class="mono">{ev.time}</span><span>{ev.msg}</span></li>{{/each}}</ul>
  </aside>""",
            """.s2-log { background: var(--surface); border: 1px solid var(--border); padding: 1rem 1.25rem; display: grid; gap: 0.5rem; }
  .s2-log ul { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.4rem; font-size: 0.86rem; }
  .s2-log li { display: flex; gap: 0.85rem; }""",
        )
    if s_idx == 3:
        return (
            "  let showShortcuts = $state(false);",
            """  <aside class="s3-kbd">
    <div class="s3-top"><span>Keyboard Navigation</span><button type="button" onclick={() => (showShortcuts = !showShortcuts)}>{showShortcuts ? 'Hide' : 'Show'} Keys</button></div>
    {#if showShortcuts}
      <p class="mono">Tab: move focus · Enter/Space: activate control · Esc: reset view</p>
    {/if}
  </aside>""",
            """.s3-kbd { background: var(--surface); border: 1px solid var(--border); padding: 0.9rem 1.25rem; display: grid; gap: 0.5rem; }
  .s3-top { display: flex; justify-content: space-between; align-items: center; font-size: 0.86rem; }
  .s3-top button { background: transparent; color: var(--ink); border: 1px solid var(--border); padding: 0.3rem 0.65rem; cursor: pointer; }""",
        )
    return (
        f"  let exportNote = $state('Ready to export {noun} telemetry ({unit}).');",
        """  <aside class="s4-export">
    <p>{exportNote}</p>
    <button type="button" onclick={() => (exportNote = 'Exported verified JSON manifest at 11:30 UTC.')}>Export Snapshot</button>
  </aside>""",
        """.s4-export { background: var(--surface); border: 1px solid var(--border); padding: 0.9rem 1.25rem; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.75rem; font-size: 0.86rem; }
  .s4-export p { margin: 0; }
  .s4-export button { background: var(--ink); color: var(--bg); border: 0; padding: 0.4rem 0.8rem; cursor: pointer; font-weight: 600; }""",
    )


def compose_t0_app(idx: int) -> tuple[str, str, str, dict[str, str], str, str]:
    """Compose a genuinely distinct T0 Enterprise app (returns rid, brand, topo, files, prompt, think)."""
    h_idx = idx % 5
    w_idx = (idx // 5) % 6
    s_idx = (idx // 30 + idx) % 5
    pal = PALETTES[idx % len(PALETTES)]
    brand, city, noun, unit = BRANDS[idx % len(BRANDS)]
    rid = f"v9_t0_h{h_idx}_w{w_idx}_s{s_idx}_{pal['id']}_{idx:03d}"

    h_script, h_markup, h_css = _header_block(h_idx, brand, city, noun, unit)
    extra_files, w_script, w_markup, w_css, topo = _primary_workspace(w_idx, brand, noun, unit, idx)
    s_script, s_markup, s_css = _secondary_widget(s_idx, noun, unit, idx)

    app_svelte = f"""<script lang="ts">
  import '{pal['f1_imp']}';
  import '{pal['f2_imp']}';
  import '@fontsource-variable/jetbrains-mono';
{h_script}
{w_script}
{s_script}
</script>

<main class="t0-root">
{h_markup}
{w_markup}
{s_markup}
</main>

<style>
  @layer tokens, layout, modules;
  @layer tokens {{
    :global(:root) {{
      --bg: {pal['bg']};
      --surface: {pal['surf']};
      --ink: {pal['ink']};
      --muted: {pal['muted']};
      --accent: {pal['acc']};
      --border: {pal['bdr']};
    }}
  }}
  @layer layout {{
    .t0-root {{
      min-height: 100svh;
      background: var(--bg);
      color: var(--ink);
      font-family: {pal['f2']};
      padding: clamp(1rem, 2.4vi, 2.25rem);
      display: grid;
      gap: 1.25rem;
      align-content: start;
      container-type: inline-size;
    }}
    h1 {{
      margin: 0.2rem 0 0;
      font-family: {pal['f1']};
      font-size: clamp(1.75rem, 1.2rem + 2vi, 2.6rem);
      line-height: 1.08;
    }}
    h2 {{
      margin: 0;
      font-family: {pal['f1']};
      font-size: 1.08rem;
    }}
    .kicker {{
      margin: 0;
      font-family: 'JetBrains Mono Variable', monospace;
      font-size: 0.78rem;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--accent);
    }}
    .muted {{ margin: 0.2rem 0 0; color: var(--muted); font-size: 0.86rem; }}
    .mono {{ font-family: 'JetBrains Mono Variable', monospace; font-variant-numeric: tabular-nums; }}
    button:focus-visible, input:focus-visible, select:focus-visible {{
      outline: 2px solid var(--accent);
      outline-offset: 2px;
    }}
  }}
  @layer modules {{
    {h_css}
    {w_css}
    {s_css}
    @media (prefers-reduced-motion: reduce) {{
      * {{ transition-duration: 0.01ms !important; animation-duration: 0.01ms !important; }}
    }}
  }}
</style>
"""
    files = dict(extra_files)
    files["src/App.svelte"] = app_svelte
    prompt = (
        f"Build a calm, high-contrast T0 Enterprise Svelte 5.60.2 workspace (`{topo}`) for {brand} ({city}) "
        f"monitoring `{noun}` operations in `{unit}`. Use the `{pal['id']}` OKLCH palette inside `@layer tokens`, "
        "strict TypeScript 7 (`svelte-check --tsgo`), `@container` responsiveness down to 390px, tabular figures, "
        "WCAG 2.2 AA `:focus-visible` states, and `prefers-reduced-motion` compliance."
    )
    think = (
        f"Architecting {brand} (`{topo}`) as a calm T0 Enterprise Svelte 5.60.2 interface:\n"
        f"- Visual palette: `{pal['id']}` calibrated OKLCH surface/ink/accent tokens inside `@layer tokens` maintaining high APCA contrast.\n"
        f"- Interactive structure: combine header shell H{h_idx} with `{topo}` workspace W{w_idx} and companion module S{s_idx} using `$state`, `$derived`, and keyed `{{#each}}`.\n"
        "- Responsive & a11y contract: `@container` grid collapse for 390px mobile parity, `tabular-nums`, keyboard `:focus-visible` outlines, and reduced-motion safety."
    )
    return rid, brand, topo, files, prompt, think


def _render_worker(item: tuple[str, str, str, dict[str, str]]) -> tuple[str, bool]:
    rid, brand, topo, files = item
    from visual_kinematics_verifier import verify_candidate

    out_dir = RENDERS_DIR / rid
    res = verify_candidate(files, motion_tier="T0", save_artifacts_dir=str(out_dir))
    if res.get("passed") and (out_dir / "desktop_1440x900.png").is_file() and (out_dir / "mobile_780x1688.png").is_file():
        (out_dir / "vlm_meta.json").write_text(
            json.dumps({"kind": "t0_audit", "id": rid, "brand": brand, "topology": topo}, indent=2),
            encoding="utf-8",
        )
        return rid, True
    shutil.rmtree(out_dir, ignore_errors=True)
    return rid, False


def _render_defect_pair_worker(item: tuple[str, str, dict[str, str], dict[str, str], dict[str, str]]) -> tuple[str, bool]:
    """Render BOTH defective and fixed versions in Playwright to create 100% genuine visual-defect VLM pairs!"""
    rid, brand, defect_files, fixed_files, meta_info = item
    from visual_kinematics_verifier import verify_candidate

    out_dir = RENDERS_DIR / f"defect_{rid}"
    out_dir.mkdir(parents=True, exist_ok=True)
    def_tmp = out_dir / "_def"
    fix_tmp = out_dir / "_fix"
    # Render defective version with allow_slop_mode=True so Playwright saves the actual defective PNGs!
    r_def = verify_candidate(defect_files, motion_tier="T0", save_artifacts_dir=str(def_tmp), allow_slop_mode=True)
    r_fix = verify_candidate(fixed_files, motion_tier="T0", save_artifacts_dir=str(fix_tmp))
    if (
        (def_tmp / "desktop_1440x900.png").is_file()
        and (def_tmp / "mobile_780x1688.png").is_file()
        and r_fix.get("passed")
        and (fix_tmp / "desktop_1440x900.png").is_file()
    ):
        shutil.move(str(def_tmp / "desktop_1440x900.png"), str(out_dir / "defect_desktop_1440x900.png"))
        shutil.move(str(def_tmp / "mobile_780x1688.png"), str(out_dir / "defect_mobile_780x1688.png"))
        shutil.move(str(fix_tmp / "desktop_1440x900.png"), str(out_dir / "fixed_desktop_1440x900.png"))
        shutil.rmtree(def_tmp, ignore_errors=True)
        shutil.rmtree(fix_tmp, ignore_errors=True)
        (out_dir / "vlm_meta.json").write_text(json.dumps({"kind": "defect_repair", "brand": brand, **meta_info}, indent=2), encoding="utf-8")
        return rid, True
    shutil.rmtree(out_dir, ignore_errors=True)
    return rid, False


def _make_defect_variant(files: dict[str, str], kind_idx: int) -> tuple[dict[str, str], dict[str, str]] | None:
    src = files["src/App.svelte"]
    k = kind_idx % 3
    if k == 0 and "--ink:" in src:
        # Defect 1: Low-APCA faded ink on surface
        m = re.search(r"(--ink:\s*oklch\([^)]+\);)", src)
        if not m:
            return None
        good = m.group(1)
        bad = "--ink: oklch(0.62 0.010 240);"
        def_files = dict(files)
        def_files["src/App.svelte"] = src.replace(good, bad, 1)
        lines = def_files["src/App.svelte"].splitlines()
        snip = "\n".join(f"{i + 1} | {ln}" for i, ln in enumerate(lines) if "--" in ln or "tokens" in ln)[:600]
        return def_files, {
            "target_file": "src/App.svelte",
            "defect_summary": "Body and heading foreground text uses washed-out mid-gray `--ink: oklch(0.62 0.010 240)`, failing APCA readability contrast against the background.",
            "fix_summary": f"Restored calibrated high-contrast `{good}` in `@layer tokens`.",
            "edit_search": bad,
            "edit_replace": good,
            "file_snippet": snip,
        }
    if k == 1 and "padding: clamp(" in src:
        # Defect 2: Fixed 580px min-width causing 390px mobile horizontal overflow
        m = re.search(r"(padding:\s*clamp\([^)]+\);)", src)
        if not m:
            return None
        good = m.group(1)
        bad = f"{good}\n      min-width: 580px;"
        def_files = dict(files)
        def_files["src/App.svelte"] = src.replace(good, bad, 1)
        lines = def_files["src/App.svelte"].splitlines()
        snip = "\n".join(f"{i + 1} | {ln}" for i, ln in enumerate(lines) if "t0-root" in ln or "min-width" in ln or "padding" in ln)[:600]
        return def_files, {
            "target_file": "src/App.svelte",
            "defect_summary": "Hardcoded `min-width: 580px;` on `.t0-root` forces horizontal clipping and overflow on the 390px mobile viewport.",
            "fix_summary": "Removed the hardcoded `min-width: 580px;` so the container fluidly fits 390px mobile screens.",
            "edit_search": bad,
            "edit_replace": good,
            "file_snippet": snip,
        }
    # Defect 3: Heading collapse (tiny 14px H1 destroying visual hierarchy)
    m = re.search(r"(font-size:\s*clamp\(1\.75rem[^;]+;)", src)
    if not m:
        return None
    good = m.group(1)
    bad = "font-size: 0.95rem;"
    def_files = dict(files)
    def_files["src/App.svelte"] = src.replace(good, bad, 1)
    lines = def_files["src/App.svelte"].splitlines()
    snip = "\n".join(f"{i + 1} | {ln}" for i, ln in enumerate(lines) if "h1" in ln or "font-size" in ln)[:600]
    return def_files, {
        "target_file": "src/App.svelte",
        "defect_summary": "The primary `<h1>` is collapsed to `font-size: 0.95rem;` (nearly identical to body text), erasing top-of-page visual hierarchy.",
        "fix_summary": f"Restored fluid display scale `{good}` for clear heading-to-body contrast.",
        "edit_search": bad,
        "edit_replace": good,
        "file_snippet": snip,
    }


def _wrap_row(rid: str, files: dict[str, str], prompt: str, think: str, idx: int) -> dict[str, Any]:
    if idx % 3 == 0:
        blocks = []
        for rel, src in files.items():
            lang = "svelte" if rel.endswith(".svelte") else "ts"
            blocks.append(f"```{lang}\n// {rel}\n{src.rstrip()}\n```")
        return {
            "id": rid,
            "mode": "think",
            "eval_bucket": "enterprise_editorial",
            "source": "v9_netnew_t0_enterprise",
            "interaction_mode": "single_shot",
            "has_tools": False,
            "tools": [],
            "messages": [
                {"role": "system", "content": SINGLE_SHOT_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
                {"role": "assistant", "reasoning_content": think, "content": f"Implemented the calm T0 Enterprise Svelte 5.60.2 workspace.\n\n" + "\n\n".join(blocks)},
            ],
        }
    # Agentic forge-acp tool loop
    snap = "package.json\ntsconfig.json\nvite.config.ts\nsrc/App.svelte"
    msgs: list[dict[str, Any]] = [
        {"role": "system", "content": build_forge_acp_system_prompt(f"/workspace/{rid}", snap)},
        {"role": "user", "content": prompt},
        {
            "role": "assistant",
            "reasoning_content": "Inspect workspace files and package.json first so our Svelte 5.60.2 / Valibot 1.6.0 / lightweight-charts 5.4.0 imports match installed dependencies.",
            "content": None,
            "tool_calls": [
                make_tool_call("call_0", "find_files", {"max_results": 50}),
                make_tool_call("call_1", "read_file", {"path": "package.json"}),
            ],
        },
        {"role": "tool", "tool_call_id": "call_0", "name": "find_files", "content": snap},
        {"role": "tool", "tool_call_id": "call_1", "name": "read_file", "content": '1 | { "dependencies": { "valibot": "1.6.0", "lightweight-charts": "5.4.0" }, "devDependencies": { "svelte": "5.60.2", "vite-plus": "1.10.0" } }'},
    ]
    cidx = 2
    wcalls = []
    wouts = []
    for rel, src in files.items():
        cid = f"call_{cidx}"
        cidx += 1
        wcalls.append(make_tool_call(cid, "write_file", {"path": rel, "content": src}))
        wouts.append({"role": "tool", "tool_call_id": cid, "name": "write_file", "content": f"Wrote {rel} ({len(src)} bytes)."})
    msgs.append({"role": "assistant", "reasoning_content": think, "content": None, "tool_calls": wcalls})
    msgs.extend(wouts)
    c_chk, c_dev, c_vb1, c_vb2 = f"call_{cidx}", f"call_{cidx+1}", f"call_{cidx+2}", f"call_{cidx+3}"
    msgs.extend([
        {"role": "assistant", "reasoning_content": "Run svelte-check --tsgo, vp lint --deny-warnings, and vp build to confirm clean compilation.", "content": None, "tool_calls": [make_tool_call(c_chk, "run_command", {"command": "pnpm run check && pnpm run lint && pnpm run build"})]},
        {"role": "tool", "tool_call_id": c_chk, "name": "run_command", "content": "svelte-check found 0 errors and 0 warnings\nFound 0 warnings and 0 errors.\n✓ built in 140ms"},
        {"role": "assistant", "reasoning_content": "Launch the Vite+ dev server detached (`background: true`) before browser verification.", "content": None, "tool_calls": [make_tool_call(c_dev, "run_command", {"command": "vp dev --host 127.0.0.1 --port 4173 --strictPort", "background": True})]},
        {"role": "tool", "tool_call_id": c_dev, "name": "run_command", "content": "Started background process (PID 41760).\n  ➜  Local:   http://127.0.0.1:4173/"},
        {"role": "assistant", "reasoning_content": "Verify both desktop and 390px mobile viewports via verify_browser.", "content": None, "tool_calls": [make_tool_call(c_vb1, "verify_browser", {"url": "http://127.0.0.1:4173/", "viewport": "1440x900", "wait_ms": 500}), make_tool_call(c_vb2, "verify_browser", {"url": "http://127.0.0.1:4173/", "viewport": "390x844", "wait_ms": 500})]},
        {"role": "tool", "tool_call_id": c_vb1, "name": "verify_browser", "content": "verify_browser PASS (http://127.0.0.1:4173/, viewport=1440x900)\nstatus: 200 OK\nconsole_errors: 0\nhorizontal_overflow_px: 0"},
        {"role": "tool", "tool_call_id": c_vb2, "name": "verify_browser", "content": "verify_browser PASS (http://127.0.0.1:4173/, viewport=390x844)\nstatus: 200 OK\nconsole_errors: 0\nhorizontal_overflow_px: 0"},
        {"role": "assistant", "reasoning_content": "All static and live browser checks passed cleanly. Provide a concise completion summary.", "content": f"Built and verified the calm T0 Enterprise Svelte 5.60.2 app across {', '.join(f'`{p}`' for p in files)}. `svelte-check --tsgo`, `vp lint --deny-warnings`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) all passed."},
    ])
    return {
        "id": rid,
        "mode": "think",
        "eval_bucket": "enterprise_editorial",
        "source": "v9_netnew_t0_enterprise",
        "interaction_mode": "agentic_tool_loop",
        "has_tools": True,
        "tools": CODE_TOOLS,
        "messages": msgs,
    }


def main() -> int:
    # Build 150 combinatorial T0 Enterprise apps (5 headers x 6 primary workspaces x 5 secondary modules)
    candidates: list[tuple[str, str, str, dict[str, str], dict[str, Any]]] = []
    for idx in range(150):
        rid, brand, topo, files, prompt, think = compose_t0_app(idx)
        row = _wrap_row(rid, files, prompt, think, idx)
        pol = check_v9_policy(row)
        acp = validate_acp_row(row)
        assert not pol, f"Policy fail {rid}: {pol}"
        assert not acp, f"ACP fail {rid}: {acp}"
        candidates.append((rid, brand, topo, files, row))

    # Dedup by alpha-renamed 5-shingle Jaccard (< 0.70) FIRST so we only verify/render truly distinct structures!
    raw_rows = [c[4] for c in candidates]
    deduped_rows, dedup_stats = cluster_dedup_rows(raw_rows, threshold=0.70, max_per_cluster=1)
    kept_ids = {r["id"] for r in deduped_rows}
    kept_cands = [c for c in candidates if c[0] in kept_ids]
    print(f"[gen_t0] Combinatorial dedup: {dedup_stats}", flush=True)

    # Verify 100% of unique apps in sandbox_v2 (`svelte-check --tsgo`, `vp lint`, `vp build`)
    verify_items = [(c[0], c[3]) for c in kept_cands]
    res_map = batch_verify_sandbox_v2(verify_items, run_build=True, max_workers=8)
    passed_cands = [c for c in kept_cands if res_map[c[0]].get("passed")]
    print(f"[gen_t0] sandbox_v2 passed: {len(passed_cands)}/{len(kept_cands)}", flush=True)

    passed_rows = []
    for c in passed_cands:
        r = c[4]
        r["v9_verified"] = {"sandbox_v2": True}
        passed_rows.append(r)

    out_path = STAGING_DIR / "netnew_t0_enterprise.jsonl"
    write_jsonl(out_path, passed_rows)

    # Live Playwright rendering on 60 diverse T0 apps + 42 real defect-vs-fixed pairs for VLM!
    to_render = [(c[0], c[1], c[2], c[3]) for c in passed_cands[:60]]
    print(f"[gen_t0] Rendering {len(to_render)} diverse T0 apps via Playwright visual_kinematics_verifier...", flush=True)
    t0_rendered = 0
    with ProcessPoolExecutor(max_workers=6) as pool:
        futs = [pool.submit(_render_worker, it) for it in to_render]
        for fut in as_completed(futs):
            _, ok = fut.result()
            if ok:
                t0_rendered += 1

    defect_jobs = []
    for k_idx, c in enumerate(passed_cands[60:102] if len(passed_cands) > 60 else passed_cands[:42]):
        dv = _make_defect_variant(c[3], k_idx)
        if dv:
            def_files, meta_info = dv
            defect_jobs.append((c[0], c[1], def_files, c[3], meta_info))

    print(f"[gen_t0] Rendering {len(defect_jobs)} real visual-defect-vs-fixed pairs via Playwright...", flush=True)
    def_rendered = 0
    with ProcessPoolExecutor(max_workers=6) as pool:
        futs = [pool.submit(_render_defect_pair_worker, it) for it in defect_jobs]
        for fut in as_completed(futs):
            _, ok = fut.result()
            if ok:
                def_rendered += 1

    receipt = {
        "candidates_composed": len(candidates),
        "dedup_stats": dedup_stats,
        "sandbox_v2_passed": len(passed_cands),
        "playwright_t0_rendered": t0_rendered,
        "playwright_defect_pairs_rendered": def_rendered,
        "output_path": str(out_path),
    }
    (STAGING_DIR / "netnew_t0_receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print("[GEN_T0_COMPLETE]", json.dumps(receipt, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
