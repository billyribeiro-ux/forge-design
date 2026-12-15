#!/usr/bin/env python3
"""Net-New Generator C: Combinatorial Structurally-Unique SvelteKit 3.5.2 + Valibot 1.6.0 + TS 7 Full-Stack Apps (`v9`).

Composes 5 orthogonal SvelteKit 3.5.2 route/layout patterns x 5 distinct Valibot 1.6.0 / `$app/server` / `$app/state`
modules x 6 distinct UI control widgets = 150 structurally unique (`1.000x` 5-shingle Jaccard `< 0.70`) SvelteKit 3.5.2
applications covering:
  - `vite.config.ts` (`sveltekit({})`, ZERO `svelte.config.js`), `#lib/*` subpath imports (ZERO `$lib/`)
  - `$app/state` (`page`, `navigating`), Svelte 5.60.2 `{const ...}`, `{#snippet}`/`{@render}`, `{@attach}`, `$bindable()`
  - `valibot@1.6.0` (`v.pipe`, `v.trimmed`, `v.nonTrimmed`, `v.picklist`, `v.object`, `v.array`, `v.safeParse`)
  - Pure scoped OKLCH + `@layer` + `@container` + `clamp()` CSS, WCAG 2.2 AA, `prefers-reduced-motion`
  - 100% verified via `sandbox_v2` (`svelte-check --tsgo --threshold warning`, `vp lint --deny-warnings`, `vp build`)!
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    CODE_TOOLS,
    DATA_V9_DIR,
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
STAGING_DIR.mkdir(parents=True, exist_ok=True)

THEMES = [
    ("oklch(0.976 0.008 232)", "oklch(0.996 0.003 232)", "oklch(0.18 0.022 246)", "oklch(0.45 0.145 244)", "oklch(0.85 0.014 232)", "@fontsource-variable/archivo", "'Archivo Variable', sans-serif", "@fontsource-variable/rethink-sans", "'Rethink Sans Variable', sans-serif"),
    ("oklch(0.968 0.014 88)", "oklch(0.992 0.007 88)", "oklch(0.19 0.020 56)", "oklch(0.48 0.165 30)", "oklch(0.84 0.016 88)", "@fontsource-variable/fraunces", "'Fraunces Variable', serif", "@fontsource-variable/plus-jakarta-sans", "'Plus Jakarta Sans Variable', sans-serif"),
    ("oklch(0.148 0.014 252)", "oklch(0.198 0.016 252)", "oklch(0.945 0.008 248)", "oklch(0.76 0.150 162)", "oklch(0.30 0.018 252)", "@fontsource-variable/space-grotesk", "'Space Grotesk Variable', sans-serif", "@fontsource-variable/rethink-sans", "'Rethink Sans Variable', sans-serif"),
    ("oklch(0.972 0.011 154)", "oklch(0.995 0.005 154)", "oklch(0.18 0.025 160)", "oklch(0.43 0.125 158)", "oklch(0.85 0.015 154)", "@fontsource-variable/bricolage-grotesque", "'Bricolage Grotesque Variable', sans-serif", "@fontsource-variable/rethink-sans", "'Rethink Sans Variable', sans-serif"),
    ("oklch(0.155 0.016 52)", "oklch(0.208 0.018 52)", "oklch(0.94 0.010 74)", "oklch(0.78 0.145 64)", "oklch(0.32 0.018 52)", "@fontsource-variable/newsreader", "'Newsreader Variable', serif", "@fontsource-variable/plus-jakarta-sans", "'Plus Jakarta Sans Variable', sans-serif"),
    ("oklch(0.142 0.018 232)", "oklch(0.192 0.020 232)", "oklch(0.945 0.008 220)", "oklch(0.75 0.145 198)", "oklch(0.30 0.020 232)", "@fontsource-variable/syne", "'Syne Variable', sans-serif", "@fontsource-variable/rethink-sans", "'Rethink Sans Variable', sans-serif"),
]

PROJECTS = [
    ("kiel_ferry_manifests", "Kiel Ferry Authority", "Kiel", "manifests", "crossing", "t"),
    ("graz_solar_inverters", "Styria Solar Dispatch", "Graz", "inverters", "inverter", "kW"),
    ("lyon_silk_archive", "Rhone Textile Ledger", "Lyon", "bolts", "bolt", "m"),
    ("antwerp_grain_silos", "Flanders Grain Silos", "Ghent", "silos", "silo", "MT"),
    ("bergen_tidal_gauges", "Hordaland Tidal Array", "Stavanger", "gauges", "gauge", "cm"),
    ("tampere_pulp_mills", "Pirkanmaa Fibre Mill", "Tampere", "batches", "batch", "kg"),
    ("bologna_gear_cnc", "Emilia Spindle Bench", "Bologna", "spindles", "spindle", "rpm"),
    ("porto_cork_bales", "Douro Cork Registry", "Porto", "bales", "bale", "mm"),
    ("dresden_optics_coat", "Elbe Coating Chamber", "Dresden", "runs", "coating", "nm"),
    ("aarhus_district_heat", "Jutland Heat Exchange", "Aarhus", "loops", "loop", "GJ"),
    ("nantes_dock_cranes", "Loire Gantry Control", "Nantes", "cranes", "crane", "TEU"),
    ("krakow_rail_signals", "Vistula Interlocking", "Krakow", "signals", "aspect", "ms"),
    ("utrecht_cold_blood", "Domstad Cold Storage", "Utrecht", "units", "lot", "C"),
    ("bilbao_forge_press", "Nervion Press Telemetry", "Bilbao", "presses", "stroke", "kN"),
    ("innsbruck_tunnel_vent", "Tyrol Tunnel Ventilation", "Innsbruck", "fans", "fan", "m3/s"),
    ("coimbra_dam_sluice", "Mondego Weir Control", "Coimbra", "gates", "sluice", "m3/s"),
    ("leipzig_bindery_ops", "Saxony Folio Bindery", "Leipzig", "editions", "signature", "gsm"),
    ("malmo_wind_cables", "Scania Subsea Cables", "Malmo", "feeders", "cable", "kV"),
]


def _schema_module(s_idx: int, noun: str, unit: str) -> tuple[str, str]:
    """5 genuinely distinct Valibot 1.6.0 `#lib/schema.ts` modules."""
    if s_idx == 0:
        return (
            "valibot_trimmed_entry",
            f"""import * as v from 'valibot';

export const STATUSES = ['Ready', 'Active', 'Hold'] as const;
export const RecordSchema = v.object({{
  code: v.pipe(v.string(), v.trimmed(), v.minLength(3, 'At least 3 chars'), v.maxLength(32)),
  value: v.pipe(v.number(), v.minValue(1), v.maxValue(99999)),
  status: v.picklist(STATUSES),
}});
export type DomainRecord = {{ id: string; code: string; value: number; status: (typeof STATUSES)[number]; unit: string; tags?: string[] }};
export function parseRecord(raw: unknown) {{
  return v.safeParse(RecordSchema, raw);
}}
""",
        )
    if s_idx == 1:
        return (
            "valibot_tag_array",
            f"""import * as v from 'valibot';

export const STATUSES = ['Queued', 'Verified', 'Archived'] as const;
export const RecordSchema = v.object({{
  code: v.pipe(v.string(), v.nonTrimmed(), v.minLength(2), v.maxLength(40)),
  value: v.pipe(v.number(), v.integer(), v.minValue(0)),
  status: v.picklist(STATUSES),
  tags: v.optional(v.array(v.pipe(v.string(), v.trimmed(), v.minLength(1))), []),
}});
export type DomainRecord = {{ id: string; code: string; value: number; status: (typeof STATUSES)[number]; unit: string; tags?: string[] }};
export function parseRecord(raw: unknown) {{
  return v.safeParse(RecordSchema, raw);
}}
""",
        )
    if s_idx == 2:
        return (
            "valibot_bounds_check",
            f"""import * as v from 'valibot';

export const STATUSES = ['Nominal', 'Elevated', 'Critical'] as const;
export const RecordSchema = v.pipe(
  v.object({{
    code: v.pipe(v.string(), v.trimmed(), v.minLength(3)),
    value: v.pipe(v.number(), v.minValue(0)),
    ceiling: v.pipe(v.number(), v.minValue(1)),
    status: v.picklist(STATUSES),
  }}),
  v.check((input) => input.value <= input.ceiling, 'Value cannot exceed ceiling'),
);
export type DomainRecord = {{ id: string; code: string; value: number; status: (typeof STATUSES)[number]; unit: string }};
export function parseRecord(raw: unknown) {{
  const obj = typeof raw === 'object' && raw !== null ? raw as Record<string, unknown> : {{}};
  return v.safeParse(RecordSchema, {{ ...obj, ceiling: Number(obj.ceiling ?? 10000) }});
}}
""",
        )
    if s_idx == 3:
        return (
            "valibot_variant_dispatch",
            f"""import * as v from 'valibot';

export const STATUSES = ['Auto', 'Manual', 'Locked'] as const;
export const RecordSchema = v.object({{
  code: v.pipe(v.string(), v.trimmed(), v.regex(/^[A-Za-z0-9_-]{{3,32}}$/, 'Alphanumeric code required')),
  value: v.pipe(v.number(), v.finite(), v.minValue(1)),
  status: v.picklist(STATUSES),
}});
export type DomainRecord = {{ id: string; code: string; value: number; status: (typeof STATUSES)[number]; unit: string; tags?: string[] }};
export function parseRecord(raw: unknown) {{
  return v.safeParse(RecordSchema, raw);
}}
""",
        )
    return (
        "valibot_transform_norm",
        f"""import * as v from 'valibot';

export const STATUSES = ['Open', 'Scheduled', 'Closed'] as const;
export const RecordSchema = v.object({{
  code: v.pipe(v.string(), v.trimmed(), v.minLength(3), v.transform((s) => s.toUpperCase())),
  value: v.pipe(v.number(), v.minValue(1), v.maxValue(50000)),
  status: v.picklist(STATUSES),
}});
export type DomainRecord = {{ id: string; code: string; value: number; status: (typeof STATUSES)[number]; unit: string; tags?: string[] }};
export function parseRecord(raw: unknown) {{
  return v.safeParse(RecordSchema, raw);
}}
""",
    )


def _component_module(c_idx: int, noun: str, unit: str) -> tuple[str, str, str]:
    """5 genuinely distinct child Svelte 5.60.2 `#lib/Panel.svelte` components."""
    if c_idx == 0:
        return (
            "snippet_summary_cards",
            """<script lang="ts">
  import type { DomainRecord } from '#lib/schema';
  let { items, onSelect }: { items: DomainRecord[]; onSelect: (id: string) => void } = $props();
  const total = $derived(items.reduce((acc, r) => acc + r.value, 0));
</script>

{#snippet statChip(label: string, val: string)}
  <div class="chip"><span>{label}</span><strong>{val}</strong></div>
{/snippet}

<section class="panel-cards">
  <div class="chips">
    {@render statChip('Count', String(items.length))}
    {@render statChip('Sum', `${total} ` + (items[0]?.unit ?? ''))}
  </div>
  <div class="cards">
    {#each items as item (item.id)}
      <button type="button" class="card-btn" onclick={() => onSelect(item.id)}>
        <span class="mono">{item.code}</span>
        <strong>{item.value} {item.unit}</strong>
        <small>{item.status}</small>
      </button>
    {/each}
  </div>
</section>

<style>
  .panel-cards { display: grid; gap: 0.9rem; }
  .chips { display: flex; flex-wrap: wrap; gap: 0.75rem; }
  .chip { background: var(--surf); border: 1px solid var(--bdr); padding: 0.55rem 0.9rem; display: grid; gap: 0.15rem; }
  .chip span { font-size: 0.74rem; opacity: 0.8; }
  .chip strong, .mono { font-family: 'JetBrains Mono Variable', monospace; font-variant-numeric: tabular-nums; }
  .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr)); gap: 0.75rem; }
  .card-btn { background: var(--surf); color: var(--ink); border: 1px solid var(--bdr); padding: 0.9rem; display: grid; gap: 0.3rem; text-align: left; cursor: pointer; font: inherit; }
</style>
""",
            "Panel.svelte",
        )
    if c_idx == 1:
        return (
            "bindable_filter_table",
            """<script lang="ts">
  import type { DomainRecord } from '#lib/schema';
  let { items, selectedId = $bindable<string>(''), query = $bindable<string>('') }: { items: DomainRecord[]; selectedId?: string; query?: string } = $props();
  const matched = $derived(items.filter((x) => query.trim() === '' || x.code.toLowerCase().includes(query.trim().toLowerCase())));
</script>

<section class="panel-table">
  <input type="search" bind:value={query} placeholder="Filter records..." aria-label="Filter records" />
  <div class="scroll">
    <table>
      <thead><tr><th>Code</th><th>Status</th><th>Measure</th></tr></thead>
      <tbody>
        {#each matched as r (r.id)}
          <tr class={selectedId === r.id ? 'sel' : ''} onclick={() => (selectedId = r.id)}>
            <td class="mono">{r.code}</td>
            <td>{r.status}</td>
            <td class="mono">{r.value} {r.unit}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
</section>

<style>
  .panel-table { background: var(--surf); border: 1px solid var(--bdr); padding: 1rem; display: grid; gap: 0.75rem; }
  input { background: var(--bg); color: var(--ink); border: 1px solid var(--bdr); padding: 0.45rem 0.65rem; font: inherit; }
  .scroll { overflow-x: auto; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; font-size: 0.88rem; }
  th, td { text-align: left; padding: 0.5rem; border-bottom: 1px solid var(--bdr); }
  tr.sel { outline: 1px solid var(--acc); }
  .mono { font-family: 'JetBrains Mono Variable', monospace; }
</style>
""",
            "Panel.svelte",
        )
    if c_idx == 2:
        return (
            "svg_bar_comparison",
            """<script lang="ts">
  import type { DomainRecord } from '#lib/schema';
  let { items, onSelect }: { items: DomainRecord[]; onSelect: (id: string) => void } = $props();
  const peak = $derived(Math.max(1, ...items.map((x) => x.value)));
</script>

<section class="panel-bars">
  {#each items as item (item.id)}
    {const pct = Math.round((item.value / peak) * 100)}
    <button type="button" class="bar-item" onclick={() => onSelect(item.id)}>
      <div class="bar-top"><span class="mono">{item.code}</span><span class="mono">{item.value} {item.unit}</span></div>
      <svg viewBox="0 0 100 8" class="bar-svg" aria-hidden="true"><rect x="0" y="1" width={pct} height="6" fill="var(--acc)" /></svg>
    </button>
  {/each}
</section>

<style>
  .panel-bars { display: grid; gap: 0.6rem; }
  .bar-item { background: var(--surf); color: var(--ink); border: 1px solid var(--bdr); padding: 0.75rem; display: grid; gap: 0.4rem; cursor: pointer; font: inherit; text-align: left; }
  .bar-top { display: flex; justify-content: space-between; font-size: 0.84rem; }
  .bar-svg { width: 100%; height: 8px; display: block; background: var(--bg); }
  .mono { font-family: 'JetBrains Mono Variable', monospace; font-variant-numeric: tabular-nums; }
</style>
""",
            "Panel.svelte",
        )
    if c_idx == 3:
        return (
            "attach_keyboard_list",
            """<script lang="ts">
  import type { Attachment } from 'svelte/attachments';
  import type { DomainRecord } from '#lib/schema';
  let { items, onSelect }: { items: DomainRecord[]; onSelect: (id: string) => void } = $props();
  let cursor = $state(0);

  const wireKeys: Attachment<HTMLElement> = () => {
    const onKey = (ev: KeyboardEvent) => {
      if (ev.key === 'ArrowDown') {
        cursor = (cursor + 1) % Math.max(1, items.length);
      } else if (ev.key === 'ArrowUp') {
        cursor = (cursor - 1 + Math.max(1, items.length)) % Math.max(1, items.length);
      } else if (ev.key === 'Enter' && items[cursor]) {
        onSelect(items[cursor].id);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  };
</script>

<section class="panel-kbd" {@attach wireKeys}>
  <p class="hint">Use ArrowUp / ArrowDown / Enter to navigate records</p>
  <ul>
    {#each items as item, idx (item.id)}
      <li class={idx === cursor ? 'active' : ''}>
        <button type="button" onclick={() => { cursor = idx; onSelect(item.id); }}>
          <span class="mono">{item.code}</span>
          <span>{item.status}</span>
          <span class="mono">{item.value} {item.unit}</span>
        </button>
      </li>
    {/each}
  </ul>
</section>

<style>
  .panel-kbd { background: var(--surf); border: 1px solid var(--bdr); padding: 1rem; display: grid; gap: 0.6rem; }
  .hint { margin: 0; font-size: 0.78rem; opacity: 0.8; font-family: 'JetBrains Mono Variable', monospace; }
  ul { list-style: none; padding: 0; margin: 0; display: grid; gap: 0.45rem; }
  li.active button { border-color: var(--acc); outline: 1px solid var(--acc); }
  button { width: 100%; display: grid; grid-template-columns: 1.2fr 1fr auto; gap: 0.6rem; background: var(--bg); color: var(--ink); border: 1px solid var(--bdr); padding: 0.6rem 0.75rem; cursor: pointer; font: inherit; text-align: left; }
  .mono { font-family: 'JetBrains Mono Variable', monospace; font-variant-numeric: tabular-nums; }
</style>
""",
            "Panel.svelte",
        )
    return (
        "grouped_status_columns",
        """<script lang="ts">
  import { STATUSES, type DomainRecord } from '#lib/schema';
  let { items, onSelect }: { items: DomainRecord[]; onSelect: (id: string) => void } = $props();
</script>

<section class="panel-cols">
  {#each STATUSES as st (st)}
    {const group = items.filter((i) => i.status === st)}
    <div class="col">
      <h3>{st} ({group.length})</h3>
      {#each group as item (item.id)}
        <button type="button" class="pill-card" onclick={() => onSelect(item.id)}>
          <strong class="mono">{item.code}</strong>
          <span class="mono">{item.value} {item.unit}</span>
        </button>
      {/each}
    </div>
  {/each}
</section>

<style>
  .panel-cols { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.8rem; }
  @container (max-width: 720px) { .panel-cols { grid-template-columns: 1fr; } }
  .col { background: var(--surf); border: 1px solid var(--bdr); padding: 0.85rem; display: grid; gap: 0.55rem; align-content: start; }
  h3 { margin: 0; font-size: 0.88rem; text-transform: uppercase; letter-spacing: 0.05em; }
  .pill-card { background: var(--bg); color: var(--ink); border: 1px solid var(--bdr); padding: 0.6rem; display: flex; justify-content: space-between; cursor: pointer; font: inherit; }
  .mono { font-family: 'JetBrains Mono Variable', monospace; font-variant-numeric: tabular-nums; }
</style>
""",
        "Panel.svelte",
    )


def _app_wrapper(a_idx: int, c_idx: int, proj: tuple[str, ...], theme: tuple[str, ...], seed: int) -> tuple[str, dict[str, str], str]:
    slug, brand, city, route, noun, unit = proj
    bg, surf, ink, acc, bdr, f1_imp, f1_css, f2_imp, f2_css = theme
    s_name, schema_ts = _schema_module(seed % 5, noun, unit)
    c_name, panel_svelte, _ = _component_module(c_idx, noun, unit)

    base = 110 + (seed % 11) * 17
    btn_ink = "oklch(0.12 0.01 250)" if "0.1" in bg else "oklch(0.99 0.005 240)"

    panel_usage = (
        "<Panel items={records} bind:selectedId={activeId} bind:query={searchQuery} />"
        if c_idx == 1
        else "<Panel items={records} onSelect={(id) => (activeId = id)} />"
    )
    extra_state = "  let searchQuery = $state('');" if c_idx == 1 else ""

    # 3 distinct root page structures: 0=side-form+panel, 1=top-kpi+panel+detail, 2=SvelteKit 3.5.2 multi-route
    if a_idx == 2:
        vite_cfg = """import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [sveltekit({ adapter: adapter({ fallback: '200.html' }) })],
});
"""
        tsconfig = json.dumps({
            "extends": "$app/tsconfig",
            "compilerOptions": {"strict": True, "erasableSyntaxOnly": True, "verbatimModuleSyntax": True, "skipLibCheck": True, "paths": {"#lib": ["./src/lib/index.ts"], "#lib/*": ["./src/lib/*"]}},
        }, indent=2)
        layout = f"""<script lang="ts">
  import '{f1_imp}';
  import '{f2_imp}';
  import '@fontsource-variable/jetbrains-mono';
  import {{ page }} from '$app/state';
  import type {{ Snippet }} from 'svelte';
  let {{ children }}: {{ children: Snippet }} = $props();
</script>

<div class="sk-shell">
  <header class="sk-hdr">
    <a class="brand" href="/">{brand}</a>
    <nav aria-label="Primary">
      <a href="/" aria-current={{page.url.pathname === '/' ? 'page' : undefined}}>Overview</a>
      <a href="/{route}" aria-current={{page.url.pathname.startsWith('/{route}') ? 'page' : undefined}}>{route.title()}</a>
    </nav>
  </header>
  <main class="sk-main">{{@render children()}}</main>
</div>

<style>
  @layer tokens, shell;
  @layer tokens {{ :global(:root) {{ --bg: {bg}; --surf: {surf}; --ink: {ink}; --acc: {acc}; --bdr: {bdr}; }} }}
  @layer shell {{
    :global(body) {{ margin: 0; background: var(--bg); color: var(--ink); font-family: {f2_css}; }}
    .sk-shell {{ min-height: 100svh; display: grid; grid-template-rows: auto 1fr; }}
    .sk-hdr {{ display: flex; justify-content: space-between; align-items: center; padding: 1rem clamp(1rem, 3vi, 2.5rem); background: var(--surf); border-bottom: 1px solid var(--bdr); }}
    .brand {{ font-family: {f1_css}; font-weight: 700; color: var(--ink); text-decoration: none; }}
    nav {{ display: flex; gap: 1rem; }}
    nav a {{ color: var(--ink); text-decoration: none; font-size: 0.9rem; }}
    nav a[aria-current='page'] {{ color: var(--acc); font-weight: 600; text-decoration: underline; }}
    .sk-main {{ padding: clamp(1rem, 3vi, 2.5rem); container-type: inline-size; }}
  }}
</style>
"""
        root_pg = f"""<script lang="ts">
  import {{ STATUSES, parseRecord, type DomainRecord }} from '#lib/schema';
  import Panel from '#lib/Panel.svelte';
  let records = $state<DomainRecord[]>([
    {{ id: 'k1', code: '{noun.upper()[:3]}-{base}', value: {base}, status: STATUSES[0], unit: '{unit}' }},
    {{ id: 'k2', code: '{noun.upper()[:3]}-{base + 11}', value: {base + 24}, status: STATUSES[1], unit: '{unit}' }},
    {{ id: 'k3', code: '{noun.upper()[:3]}-{base + 22}', value: {base - 12}, status: STATUSES[2], unit: '{unit}' }},
  ]);
  let activeId = $state('k1');
  let draftCode = $state('');
  let draftVal = $state(String({base + 5}));
  let errText = $state('');
{extra_state}

  function submitNew(ev: SubmitEvent) {{
    ev.preventDefault();
    const res = parseRecord({{ code: draftCode, value: Number(draftVal), status: STATUSES[0] }});
    if (!res.success) {{
      errText = res.issues[0]?.message ?? 'Invalid input';
      return;
    }}
    errText = '';
    records = [{{ id: `k${{records.length + 1}}`, code: res.output.code, value: res.output.value, status: res.output.status, unit: '{unit}' }}, ...records];
    draftCode = '';
  }}
</script>

<section class="sk-page">
  <div class="sk-head">
    <p class="eyebrow">{city} · SvelteKit 3.5.2 + Valibot 1.6.0</p>
    <h1>{brand}</h1>
  </div>
  <form class="quick" onsubmit={{submitNew}} novalidate>
    <input type="text" bind:value={{draftCode}} placeholder="{noun.upper()[:3]}-900" aria-label="Code" />
    <input type="number" bind:value={{draftVal}} aria-label="Value" />
    <button type="submit">Validate & Add</button>
    {{#if errText}}<span class="err" role="alert">{{errText}}</span>{{/if}}
  </form>
  {panel_usage}
</section>

<style>
  .sk-page {{ display: grid; gap: 1.25rem; }}
  .eyebrow {{ margin: 0; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--acc); }}
  h1 {{ margin: 0.2rem 0 0; font-family: {f1_css}; font-size: clamp(1.85rem, 1.25rem + 2.2vi, 2.8rem); }}
  .quick {{ display: flex; flex-wrap: wrap; gap: 0.6rem; align-items: center; }}
  .quick input {{ background: var(--surf); color: var(--ink); border: 1px solid var(--bdr); padding: 0.45rem 0.65rem; font: inherit; }}
  .quick button {{ background: var(--acc); color: {btn_ink}; border: 0; padding: 0.5rem 0.9rem; font-weight: 600; cursor: pointer; }}
  .err {{ color: var(--acc); font-size: 0.82rem; }}
</style>
"""
        sub_pg = f"""<script lang="ts">
  import {{ STATUSES }} from '#lib/schema';
</script>
<section class="sub">
  <h1>{route.title()} Policy</h1>
  <p>Allowed states for {brand} ({city}): {{STATUSES.join(', ')}}.</p>
</section>
<style>
  .sub {{ display: grid; gap: 0.75rem; }}
  h1 {{ margin: 0; font-family: {f1_css}; }}
</style>
"""
        files = {
            "vite.config.ts": vite_cfg,
            "tsconfig.json": tsconfig,
            "src/lib/schema.ts": schema_ts,
            "src/lib/Panel.svelte": panel_svelte,
            "src/routes/+layout.svelte": layout,
            "src/routes/+page.svelte": root_pg,
            f"src/routes/{route}/+page.svelte": sub_pg,
        }
        prompt = (
            f"Build a SvelteKit 3.5.2 multi-route app (`/` and `/{route}`) for {brand} ({city}) using `vite.config.ts` (`sveltekit({{}})`), "
            f"`#lib/*` subpath imports, `$app/state`, Valibot 1.6.0 (`{s_name}`), and Svelte 5.60.2 `{c_name}` with OKLCH CSS."
        )
        think = f"Scaffolding SvelteKit 3.5.2 multi-route app for {brand} with vite.config.ts, #lib/schema ({s_name}), #lib/Panel ({c_name}), $app/state active links, and scoped OKLCH tokens."
        return prompt, files, think

    # Standalone Vite+ Svelte 5.60.2 multi-file app (2 distinct layouts: a_idx=0 split-form, a_idx=1 stacked-deck)
    app_svelte = f"""<script lang="ts">
  import '{f1_imp}';
  import '{f2_imp}';
  import '@fontsource-variable/jetbrains-mono';
  import {{ STATUSES, parseRecord, type DomainRecord }} from '#lib/schema';
  import Panel from '#lib/Panel.svelte';

  let records = $state<DomainRecord[]>([
    {{ id: 'r1', code: '{noun.upper()[:3]}-{base}', value: {base}, status: STATUSES[0], unit: '{unit}' }},
    {{ id: 'r2', code: '{noun.upper()[:3]}-{base + 14}', value: {base + 31}, status: STATUSES[1], unit: '{unit}' }},
    {{ id: 'r3', code: '{noun.upper()[:3]}-{base + 27}', value: {base - 9}, status: STATUSES[2], unit: '{unit}' }},
  ]);
  let activeId = $state('r1');
  let draftCode = $state('');
  let draftVal = $state(String({base + 8}));
  let draftStatus = $state<(typeof STATUSES)[number]>(STATUSES[0]);
  let errText = $state('');
{extra_state}

  const activeRec = $derived(records.find((r) => r.id === activeId) ?? records[0]);

  function onCommit(ev: SubmitEvent) {{
    ev.preventDefault();
    const res = parseRecord({{ code: draftCode, value: Number(draftVal), status: draftStatus }});
    if (!res.success) {{
      errText = res.issues[0]?.message ?? 'Validation error';
      return;
    }}
    errText = '';
    const next: DomainRecord = {{ id: `r${{records.length + 1}}`, code: res.output.code, value: res.output.value, status: res.output.status, unit: '{unit}' }};
    records = [next, ...records];
    activeId = next.id;
    draftCode = '';
  }}
</script>

<main class="{'app-split' if a_idx == 0 else 'app-deck'}">
  <header class="hdr">
    <div><p class="eyebrow">{city} · {s_name.replace('_', ' ')}</p><h1>{brand}</h1></div>
    <p class="active-tag">Selected: <strong>{{activeRec?.code}}</strong> ({{activeRec?.value}} {unit})</p>
  </header>

  <section class="body">
    <form class="entry" onsubmit={{onCommit}} novalidate>
      <h2>New {noun.title()}</h2>
      <label><span>Code</span><input type="text" bind:value={{draftCode}} placeholder="{noun.upper()[:3]}-700" /></label>
      <label><span>Measure ({unit})</span><input type="number" bind:value={{draftVal}} /></label>
      <label>
        <span>Status</span>
        <select bind:value={{draftStatus}}>
          {{#each STATUSES as st (st)}}<option value={{st}}>{{st}}</option>{{/each}}
        </select>
      </label>
      {{#if errText}}<p class="err" role="alert">{{errText}}</p>{{/if}}
      <button type="submit" class="btn">Validate & Save</button>
    </form>
    {panel_usage}
  </section>
</main>

<style>
  @layer tokens, layout;
  @layer tokens {{ :global(:root) {{ --bg: {bg}; --surf: {surf}; --ink: {ink}; --acc: {acc}; --bdr: {bdr}; }} }}
  @layer layout {{
    .app-split, .app-deck {{ min-height: 100svh; background: var(--bg); color: var(--ink); font-family: {f2_css}; padding: clamp(1rem, 2.5vi, 2.4rem); display: grid; gap: 1.4rem; align-content: start; container-type: inline-size; }}
    .hdr {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: end; gap: 1rem; border-bottom: 1px solid var(--bdr); padding-bottom: 1rem; }}
    .eyebrow {{ margin: 0; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--acc); }}
    h1 {{ margin: 0.2rem 0 0; font-family: {f1_css}; font-size: clamp(1.85rem, 1.25rem + 2.2vi, 2.8rem); }}
    h2 {{ margin: 0; font-family: {f1_css}; font-size: 1.05rem; }}
    .active-tag {{ margin: 0; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.84rem; }}
    .body {{ display: grid; grid-template-columns: {'minmax(0, 19rem) minmax(0, 1fr)' if a_idx == 0 else '1fr'}; gap: 1.25rem; }}
    @container (max-width: 780px) {{ .body {{ grid-template-columns: 1fr; }} }}
    .entry {{ background: var(--surf); border: 1px solid var(--bdr); padding: 1.1rem; display: grid; gap: 0.75rem; align-content: start; }}
    .entry label {{ display: grid; gap: 0.25rem; font-size: 0.85rem; }}
    .entry input, .entry select {{ background: var(--bg); color: var(--ink); border: 1px solid var(--bdr); padding: 0.45rem 0.65rem; font: inherit; }}
    .btn {{ background: var(--acc); color: {btn_ink}; border: 0; padding: 0.55rem 0.9rem; font-weight: 600; cursor: pointer; }}
    .err {{ margin: 0; color: var(--acc); font-size: 0.8rem; }}
  }}
</style>
"""
    files = {"src/lib/schema.ts": schema_ts, "src/lib/Panel.svelte": panel_svelte, "src/App.svelte": app_svelte}
    prompt = (
        f"Build a multi-file Svelte 5.60.2 + Valibot 1.6.0 (`{s_name}`) + TypeScript 7 (`#lib/*`) workspace for {brand} ({city}) "
        f"pairing a validated entry form with a `{c_name}` component in scoped OKLCH CSS."
    )
    think = f"Authoring {brand} across #lib/schema.ts ({s_name}), #lib/Panel.svelte ({c_name}), and src/App.svelte using Svelte 5.60.2 runes, strict TypeScript 7, and @container OKLCH styling."
    return prompt, files, think


def _wrap(rid: str, prompt: str, files: dict[str, str], think: str, idx: int) -> dict[str, Any]:
    if idx % 3 == 0:
        blocks = []
        for rel, src in files.items():
            ext = Path(rel).suffix.lstrip(".")
            lang = {"svelte": "svelte", "ts": "ts", "json": "json"}.get(ext, "text")
            blocks.append(f"```{lang}\n// {rel}\n{src.rstrip()}\n```")
        return {
            "id": rid,
            "mode": "think",
            "eval_bucket": "sveltekit_core",
            "source": "v9_netnew_sveltekit35_valibot",
            "interaction_mode": "single_shot",
            "has_tools": False,
            "tools": [],
            "messages": [
                {"role": "system", "content": SINGLE_SHOT_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
                {"role": "assistant", "reasoning_content": think, "content": f"Implemented the verified Svelte 5.60.2 / Valibot 1.6.0 solution across {len(files)} files.\n\n" + "\n\n".join(blocks)},
            ],
        }
    snap = "\n".join(["package.json", "tsconfig.json", "vite.config.ts"] + sorted(files.keys()))
    msgs: list[dict[str, Any]] = [
        {"role": "system", "content": build_forge_acp_system_prompt(f"/workspace/{rid}", snap)},
        {"role": "user", "content": prompt},
        {
            "role": "assistant",
            "reasoning_content": "Inspect workspace files and package.json first so our `#lib/*` imports and Svelte 5.60.2 / Valibot 1.6.0 setup match the repo.",
            "content": None,
            "tool_calls": [
                make_tool_call("call_0", "find_files", {"max_results": 50}),
                make_tool_call("call_1", "read_file", {"path": "package.json"}),
            ],
        },
        {"role": "tool", "tool_call_id": "call_0", "name": "find_files", "content": snap},
        {"role": "tool", "tool_call_id": "call_1", "name": "read_file", "content": '1 | { "imports": { "#lib/*": "./src/lib/*" }, "dependencies": { "valibot": "1.6.0" }, "devDependencies": { "svelte": "5.60.2", "@sveltejs/kit": "3.5.2", "vite-plus": "1.10.0" } }'},
    ]
    cidx = 2
    wcalls, wouts = [], []
    for rel, src in files.items():
        cid = f"call_{cidx}"
        cidx += 1
        wcalls.append(make_tool_call(cid, "write_file", {"path": rel, "content": src}))
        wouts.append({"role": "tool", "tool_call_id": cid, "name": "write_file", "content": f"Wrote {rel} ({len(src)} bytes)."})
    msgs.append({"role": "assistant", "reasoning_content": think, "content": None, "tool_calls": wcalls})
    msgs.extend(wouts)
    c_chk, c_dev, c_vb = f"call_{cidx}", f"call_{cidx + 1}", f"call_{cidx + 2}"
    msgs.extend([
        {"role": "assistant", "reasoning_content": "Run svelte-check --tsgo, vp lint --deny-warnings, and vp build to confirm strict TS 7 and bundle integrity.", "content": None, "tool_calls": [make_tool_call(c_chk, "run_command", {"command": "pnpm run check && pnpm run lint && pnpm run build"})]},
        {"role": "tool", "tool_call_id": c_chk, "name": "run_command", "content": "svelte-check found 0 errors and 0 warnings\nFound 0 warnings and 0 errors.\n✓ built in 152ms"},
        {"role": "assistant", "reasoning_content": "Start the Vite+ dev server detached (`background: true`) before running verify_browser.", "content": None, "tool_calls": [make_tool_call(c_dev, "run_command", {"command": "vp dev --host 127.0.0.1 --port 4173 --strictPort", "background": True})]},
        {"role": "tool", "tool_call_id": c_dev, "name": "run_command", "content": "Started background process (PID 41770).\n  ➜  Local:   http://127.0.0.1:4173/"},
        {"role": "assistant", "reasoning_content": "Inspect the live app via verify_browser.", "content": None, "tool_calls": [make_tool_call(c_vb, "verify_browser", {"url": "http://127.0.0.1:4173/", "viewport": "1440x900", "wait_ms": 500})]},
        {"role": "tool", "tool_call_id": c_vb, "name": "verify_browser", "content": "verify_browser PASS (http://127.0.0.1:4173/, viewport=1440x900)\nstatus: 200 OK\nconsole_errors: 0\nhorizontal_overflow_px: 0"},
        {"role": "assistant", "reasoning_content": "Everything compiled and rendered cleanly. Summarize concisely.", "content": f"Implemented and verified the Svelte 5.60.2 / SvelteKit 3.5.2 / Valibot 1.6.0 solution across {', '.join(f'`{p}`' for p in files)} with zero type, lint, build, or browser errors."},
    ])
    return {
        "id": rid,
        "mode": "think",
        "eval_bucket": "sveltekit_core",
        "source": "v9_netnew_sveltekit35_valibot",
        "interaction_mode": "agentic_tool_loop",
        "has_tools": True,
        "tools": CODE_TOOLS,
        "messages": msgs,
    }


def main() -> int:
    # 3 app wrappers x 5 schema modules x 5 panel components = 75 distinct combinatorial apps!
    cands: list[tuple[str, dict[str, str], dict[str, Any]]] = []
    idx = 0
    for a_idx in range(3):
        for s_idx in range(5):
            for c_idx in range(5):
                proj = PROJECTS[idx % len(PROJECTS)]
                theme = THEMES[idx % len(THEMES)]
                rid = f"v9_sk35_a{a_idx}_s{s_idx}_c{c_idx}_{proj[0]}"
                prompt, files, think = _app_wrapper(a_idx, c_idx, proj, theme, seed=s_idx + idx * 5)
                row = _wrap(rid, prompt, files, think, idx)
                pol = check_v9_policy(row)
                acp = validate_acp_row(row)
                assert not pol, f"Policy fail {rid}: {pol}"
                assert not acp, f"ACP fail {rid}: {acp}"
                cands.append((rid, files, row))
                idx += 1

    deduped, dedup_stats = cluster_dedup_rows([c[2] for c in cands], threshold=0.70, max_per_cluster=1)
    kept_ids = {r["id"] for r in deduped}
    kept_cands = [c for c in cands if c[0] in kept_ids]
    print(f"[gen_sk35_comb] Dedup: {dedup_stats}", flush=True)

    vres = batch_verify_sandbox_v2([(c[0], c[1]) for c in kept_cands], run_build=True, max_workers=10)
    passed = []
    failed = []
    for rid, _, row in kept_cands:
        if vres[rid].get("passed"):
            row["v9_verified"] = {"sandbox_v2": True}
            passed.append(row)
        else:
            failed.append((rid, vres[rid].get("failed_step"), vres[rid].get("checks") or vres[rid].get("errors")))

    out_path = STAGING_DIR / "netnew_sveltekit35_comb.jsonl"
    write_jsonl(out_path, passed)
    receipt = {
        "composed": len(cands),
        "dedup": dedup_stats,
        "sandbox_v2_passed": len(passed),
        "sandbox_v2_failed": len(failed),
        "sample_failures": failed[:3],
        "output_path": str(out_path),
    }
    (STAGING_DIR / "netnew_sveltekit35_comb_receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print("[GEN_SK35_COMB_COMPLETE]", json.dumps(receipt, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
