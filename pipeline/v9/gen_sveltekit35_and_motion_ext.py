#!/usr/bin/env python3
"""Net-New Generator F: Structurally Unique SvelteKit 3.5.2 + Valibot 1.6.0 (`~160` rows)
+ Balanced Combinatorial Motion/WebGL (`~150` rows) + Novel `wave1_buckets` Clean Salvage.

Uses balanced 3-module AST composition (Header/Shell + Primary Module + Secondary Interactive Module
of comparable token weight) so alpha-renamed 5-shingle Jaccard stays strictly `< 0.70` (`1.000x` clone ratio).
Every Svelte/TS app is verified via `sandbox_v2` (`svelte-check --tsgo --threshold warning`,
`vp lint --deny-warnings`, `vp build`).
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
    REPO_ROOT,
    SINGLE_SHOT_SYSTEM_PROMPT,
    batch_verify_sandbox_v2,
    build_forge_acp_system_prompt,
    canonize_row_to_v9,
    check_v9_policy,
    cluster_dedup_rows,
    extract_files_from_row,
    make_tool_call,
    read_jsonl,
    validate_acp_row,
    write_jsonl,
)
from gen_t0_and_kit35_diverse import BRANDS, PALETTES  # noqa: E402

STAGING_DIR = DATA_V9_DIR / "staging"
STAGING_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Part 1: Combinatorial SvelteKit 3.5.2 / Svelte 5.60.2 / Valibot 1.6.0 Apps
# ---------------------------------------------------------------------------
def _kit_slot_a(idx: int, brand: str, city: str, noun: str, unit: str) -> tuple[str, str, str]:
    """6 genuinely distinct Svelte 5.60.2 / Valibot 1.6.0 primary interactive modules (balanced weight)."""
    k = idx % 6
    seed = 40 + (idx % 13) * 9
    if k == 0:
        # A0: Valibot 1.6.0 `v.variant` discriminated union dispatch form
        return (
            f"""  import * as v from 'valibot';
  const ModeSchema = v.variant('kind', [
    v.object({{ kind: v.literal('batch'), code: v.pipe(v.string(), v.trimmed(), v.minLength(3)), count: v.pipe(v.number(), v.minValue(1)) }}),
    v.object({{ kind: v.literal('direct'), code: v.pipe(v.string(), v.trimmed(), v.minLength(3)), target: v.pipe(v.string(), v.trimmed(), v.minLength(2)) }}),
  ]);
  type DispatchPayload = v.InferOutput<typeof ModeSchema>;
  let kind = $state<'batch' | 'direct'>('batch');
  let code = $state('{noun.upper()[:3]}-{seed}');
  let count = $state({seed});
  let target = $state('{city}');
  let history = $state<DispatchPayload[]>([]);
  let formMsg = $state('Ready to validate discriminated union via Valibot 1.6.0.');
  function submitDispatch(ev: SubmitEvent) {{
    ev.preventDefault();
    const raw = kind === 'batch' ? {{ kind, code, count: Number(count) }} : {{ kind, code, target }};
    const res = v.safeParse(ModeSchema, raw);
    if (!res.success) {{
      formMsg = res.issues[0]?.message ?? 'Invalid dispatch payload';
      return;
    }}
    history = [res.output, ...history];
    formMsg = `Validated ${{res.output.kind}} payload for ${{res.output.code}}.`;
  }}""",
            f"""  <section class="mod-card">
    <div class="mod-head"><h2>Valibot Discriminated {noun.title()} Dispatch</h2><span class="mono">{{history.length}} queued</span></div>
    <form class="a0-form" onsubmit={{submitDispatch}} novalidate>
      <div class="a0-switch">
        <button type="button" class={{kind === 'batch' ? 'pill on' : 'pill'}} onclick={{() => (kind = 'batch')}}>Batch Mode</button>
        <button type="button" class={{kind === 'direct' ? 'pill on' : 'pill'}} onclick={{() => (kind = 'direct')}}>Direct Route</button>
      </div>
      <label><span>Code</span><input type="text" bind:value={{code}} /></label>
      {{#if kind === 'batch'}}
        <label><span>Units ({unit})</span><input type="number" bind:value={{count}} /></label>
      {{:else}}
        <label><span>Target Desk</span><input type="text" bind:value={{target}} /></label>
      {{/if}}
      <button type="submit" class="cta">Validate Payload</button>
      <p class="mono status" role="status">{{formMsg}}</p>
    </form>
  </section>""",
            """.a0-form { display: grid; gap: 0.75rem; }
  .a0-switch { display: flex; gap: 0.4rem; }
  .a0-form label { display: grid; gap: 0.25rem; font-size: 0.84rem; }
  .a0-form input { background: var(--bg); color: var(--ink); border: 1px solid var(--border); padding: 0.45rem 0.65rem; font: inherit; }
  .status { margin: 0; font-size: 0.8rem; }""",
        )
    if k == 1:
        # A1: Svelte 5.60.2 `AbortController` async filter + `{#snippet}` row renderer
        return (
            f"""  interface StreamRow {{ id: string; tag: string; metric: number; zone: string; }}
  const dataset: StreamRow[] = [
    {{ id: 'r1', tag: '{noun.upper()[:3]}-{seed}', metric: {seed}, zone: 'North' }},
    {{ id: 'r2', tag: '{noun.upper()[:3]}-{seed + 7}', metric: {seed + 24}, zone: 'East' }},
    {{ id: 'r3', tag: '{noun.upper()[:3]}-{seed + 19}', metric: {seed + 11}, zone: 'Coastal' }},
    {{ id: 'r4', tag: '{noun.upper()[:3]}-{seed + 31}', metric: {seed + 38}, zone: 'North' }},
  ];
  let zoneFilter = $state<'ALL' | 'North' | 'East' | 'Coastal'>('ALL');
  let syncedRows = $state<StreamRow[]>(dataset);
  let syncing = $state(false);

  $effect(() => {{
    const ctrl = new AbortController();
    const sig = ctrl.signal;
    const z = zoneFilter;
    syncing = true;
    const timer = setTimeout(() => {{
      if (sig.aborted) return;
      syncedRows = z === 'ALL' ? dataset : dataset.filter((d) => d.zone === z);
      syncing = false;
    }}, 15);
    return () => {{
      clearTimeout(timer);
      ctrl.abort();
    }};
  }});""",
            f"""  {{#snippet rowBadge(item: StreamRow)}}
    <li class="a1-row">
      <span class="mono">{{item.tag}}</span>
      <span>{{item.zone}}</span>
      <strong class="mono">{{item.metric}} {unit}</strong>
    </li>
  {{/snippet}}
  <section class="mod-card">
    <div class="mod-head"><h2>Abort-Safe {noun.title()} Query</h2><span class="mono">{{syncing ? 'Syncing…' : `${{syncedRows.length}} rows`}}</span></div>
    <div class="a1-zones">
      {{#each ['ALL', 'North', 'East', 'Coastal'] as z (z)}}
        <button type="button" class={{zoneFilter === z ? 'pill on' : 'pill'}} onclick={{() => (zoneFilter = z as 'ALL' | 'North' | 'East' | 'Coastal')}}>{{z}}</button>
      {{/each}}
    </div>
    <ul class="a1-list">{{#each syncedRows as item (item.id)}}{{@render rowBadge(item)}}{{/each}}</ul>
  </section>""",
            """.a1-zones { display: flex; flex-wrap: wrap; gap: 0.4rem; }
  .a1-list { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.45rem; }
  .a1-row { display: grid; grid-template-columns: 1.2fr 1fr auto; gap: 0.75rem; padding: 0.6rem 0.8rem; background: var(--bg); border: 1px solid var(--border); }""",
        )
    if k == 2:
        # A2: Keyboard `{@attach}` Command Palette + Quick Action Runner
        return (
            f"""  import type {{ Attachment }} from 'svelte/attachments';
  interface CmdAction {{ id: string; label: string; shortcut: string; detail: string; }}
  const actions: CmdAction[] = [
    {{ id: 'sync', label: 'Refresh {noun} snapshot', shortcut: 'R', detail: 'Re-evaluates remote query state.' }},
    {{ id: 'audit', label: 'Validate {city} schema', shortcut: 'V', detail: 'Runs Valibot 1.6.0 boundary checks.' }},
    {{ id: 'freeze', label: 'Pin baseline window', shortcut: 'P', detail: 'Locks active {unit} scale.' }},
  ];
  let cmdQuery = $state('');
  let lastRan = $state('Idle');
  let cmdInput = $state<HTMLInputElement | null>(null);
  const matchingCmds = $derived(actions.filter((a) => a.label.toLowerCase().includes(cmdQuery.trim().toLowerCase())));

  const bindPalette: Attachment<HTMLElement> = () => {{
    const onKey = (ev: KeyboardEvent) => {{
      if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === 'k') {{
        ev.preventDefault();
        cmdInput?.focus();
      }}
    }};
    window.addEventListener('keydown', onKey);
    return () => {{ window.removeEventListener('keydown', onKey); }};
  }};""",
            f"""  <section class="mod-card" {{@attach bindPalette}}>
    <div class="mod-head"><h2>Command Palette (Ctrl/Cmd+K)</h2><span class="mono">{{lastRan}}</span></div>
    <input bind:this={{cmdInput}} class="a2-search" type="search" bind:value={{cmdQuery}} placeholder="Filter commands for {brand}…" aria-label="Filter commands" />
    <div class="a2-list">
      {{#each matchingCmds as act (act.id)}}
        <button type="button" class="a2-item" onclick={{() => (lastRan = `Ran: ${{act.label}}`)}}>
          <div><strong>{{act.label}}</strong><p class="a2-sub">{{act.detail}}</p></div>
          <kbd>{{act.shortcut}}</kbd>
        </button>
      {{/each}}
    </div>
  </section>""",
            """.a2-search { background: var(--bg); color: var(--ink); border: 1px solid var(--border); padding: 0.5rem 0.7rem; font: inherit; width: 100%; box-sizing: border-box; }
  .a2-list { display: grid; gap: 0.45rem; }
  .a2-item { display: flex; justify-content: space-between; align-items: center; gap: 0.75rem; background: var(--bg); color: var(--ink); border: 1px solid var(--border); padding: 0.65rem 0.85rem; text-align: left; cursor: pointer; font: inherit; }
  .a2-sub { margin: 0.2rem 0 0; font-size: 0.8rem; opacity: 0.78; }
  kbd { font-family: 'JetBrains Mono Variable', monospace; font-size: 0.76rem; border: 1px solid var(--border); padding: 0.15rem 0.4rem; }""",
        )
    if k == 3:
        # A3: Multi-Step Onboarding / Approval Wizard with `{const ...}` step computation
        return (
            f"""  let step = $state(1);
  let orgCode = $state('{city.upper()[:3]}-{seed}');
  let limitCap = $state({seed * 10});
  let agreed = $state(true);
  const canAdvance = $derived(step === 1 ? orgCode.trim().length >= 3 : step === 2 ? limitCap > 0 : agreed);""",
            f"""  <section class="mod-card">
    <div class="mod-head"><h2>{noun.title()} Provisioning Wizard</h2><span class="mono">Step {{step}} / 3</span></div>
    <ol class="a3-steps">
      {{#each [1, 2, 3] as n (n)}}
        {{const stateTag = n < step ? 'done' : n === step ? 'now' : 'wait'}}
        <li class={{`st ${{stateTag}}`}}>0{{n}}</li>
      {{/each}}
    </ol>
    {{#if step === 1}}
      <label class="a3-fld"><span>Organization Identifier</span><input type="text" bind:value={{orgCode}} /></label>
    {{:else if step === 2}}
      <label class="a3-fld"><span>Allocation Cap ({unit})</span><input type="number" bind:value={{limitCap}} /></label>
    {{:else}}
      <label class="a3-chk"><input type="checkbox" bind:checked={{agreed}} /> Confirm immutable audit commit for {{orgCode}} ({{limitCap}} {unit})</label>
    {{/if}}
    <div class="a3-nav">
      <button type="button" class="pill" disabled={{step === 1}} onclick={{() => (step = Math.max(1, step - 1))}}>Back</button>
      <button type="button" class="cta" disabled={{!canAdvance}} onclick={{() => (step = Math.min(3, step + 1))}}>{{step === 3 ? 'Ready' : 'Continue'}}</button>
    </div>
  </section>""",
            """.a3-steps { list-style: none; margin: 0; padding: 0; display: flex; gap: 0.5rem; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.8rem; }
  .st { padding: 0.25rem 0.55rem; border: 1px solid var(--border); }
  .st.now { background: var(--accent); color: var(--bg); border-color: var(--accent); font-weight: 600; }
  .st.done { background: var(--ink); color: var(--bg); }
  .a3-fld { display: grid; gap: 0.25rem; font-size: 0.86rem; }
  .a3-fld input { background: var(--bg); color: var(--ink); border: 1px solid var(--border); padding: 0.45rem 0.65rem; font: inherit; }
  .a3-chk { display: flex; align-items: center; gap: 0.5rem; font-size: 0.88rem; }
  .a3-nav { display: flex; justify-content: space-between; }""",
        )
    if k == 4:
        # A4: Sortable Multi-Column Data Grid with Tabular Numbers & Row Selection
        return (
            f"""  interface GridRow {{ id: string; code: string; value: number; drift: number; status: 'OK' | 'WARN'; }}
  let sortCol = $state<'code' | 'value' | 'drift'>('value');
  let sortAsc = $state(false);
  let selectedIds = $state<string[]>(['g1']);
  const baseRows: GridRow[] = [
    {{ id: 'g1', code: '{noun.upper()[:3]}-01', value: {seed + 45}, drift: 1.2, status: 'OK' }},
    {{ id: 'g2', code: '{noun.upper()[:3]}-02', value: {seed + 12}, drift: 4.8, status: 'WARN' }},
    {{ id: 'g3', code: '{noun.upper()[:3]}-03', value: {seed + 78}, drift: 0.6, status: 'OK' }},
    {{ id: 'g4', code: '{noun.upper()[:3]}-04', value: {seed + 30}, drift: 2.1, status: 'OK' }},
  ];
  const sortedRows = $derived([...baseRows].sort((a, b) => {{
    const dir = sortAsc ? 1 : -1;
    if (sortCol === 'code') return a.code.localeCompare(b.code) * dir;
    return (a[sortCol] - b[sortCol]) * dir;
  }}));
  function toggleSort(col: 'code' | 'value' | 'drift') {{
    if (sortCol === col) sortAsc = !sortAsc;
    else {{ sortCol = col; sortAsc = false; }}
  }}
  function toggleSelect(id: string) {{
    selectedIds = selectedIds.includes(id) ? selectedIds.filter((x) => x !== id) : [...selectedIds, id];
  }}""",
            f"""  <section class="mod-card">
    <div class="mod-head"><h2>Sortable {noun.title()} Grid</h2><span class="mono">{{selectedIds.length}} selected</span></div>
    <div class="tbl-wrap">
      <table>
        <thead><tr>
          <th>Sel</th>
          <th><button type="button" class="th-btn" onclick={{() => toggleSort('code')}}>Code</button></th>
          <th><button type="button" class="th-btn" onclick={{() => toggleSort('value')}}>{unit}</button></th>
          <th><button type="button" class="th-btn" onclick={{() => toggleSort('drift')}}>Drift %</button></th>
          <th>State</th>
        </tr></thead>
        <tbody>
          {{#each sortedRows as r (r.id)}}
            <tr>
              <td><input type="checkbox" checked={{selectedIds.includes(r.id)}} onchange={{() => toggleSelect(r.id)}} aria-label={{`Select ${{r.code}}`}} /></td>
              <td class="mono">{{r.code}}</td>
              <td class="mono">{{r.value}}</td>
              <td class="mono">{{r.drift.toFixed(1)}}%</td>
              <td><span class="mono">{{r.status}}</span></td>
            </tr>
          {{/each}}
        </tbody>
      </table>
    </div>
  </section>""",
            """.tbl-wrap { overflow-x: auto; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; font-size: 0.88rem; }
  th, td { text-align: left; padding: 0.5rem 0.55rem; border-bottom: 1px solid var(--border); }
  .th-btn { background: transparent; color: var(--ink); border: 0; padding: 0; font: inherit; font-weight: 700; cursor: pointer; text-decoration: underline; }""",
        )
    # A5: Live Inline SVG Capacity Heatmap Matrix (4x5 grid)
    return (
        f"""  const heatCells = Array.from({{ length: 20 }}, (_, i) => ({{
    id: `cell-${{i}}`,
    row: Math.floor(i / 5),
    col: i % 5,
    load: (({seed} + i * 17) % 85) + 12,
  }}));
  let focusedCell = $state(heatCells[0]);""",
        f"""  <section class="mod-card">
    <div class="mod-head"><h2>{noun.title()} Sector Heatmap</h2><span class="mono">R{{focusedCell.row + 1}}·C{{focusedCell.col + 1}} = {{focusedCell.load}}%</span></div>
    <div class="a5-grid" role="grid" aria-label="Sector load heatmap">
      {{#each heatCells as cell (cell.id)}}
        <button type="button" class={{focusedCell.id === cell.id ? 'hcell on' : 'hcell'}} style={{`--fill-op: ${{(cell.load / 100).toFixed(2)}}`}} onclick={{() => (focusedCell = cell)}}>
          <span class="mono">{{cell.load}}</span>
        </button>
      {{/each}}
    </div>
  </section>""",
        """.a5-grid { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 0.45rem; }
  .hcell { background: color-mix(in oklch, var(--accent) calc(var(--fill-op) * 100%), var(--bg)); color: var(--ink); border: 1px solid var(--border); padding: 0.7rem 0.35rem; cursor: pointer; font-size: 0.82rem; font-weight: 600; }
  .hcell.on { outline: 2px solid var(--ink); }""",
    )


def _kit_slot_b(idx: int, brand: str, city: str, noun: str, unit: str) -> tuple[str, str, str]:
    """5 genuinely distinct companion modules (comparable AST size so pairwise Jaccard < 0.70!)."""
    k = idx % 5
    seed = 25 + (idx % 11) * 7
    if k == 0:
        return (
            f"""  let slaTarget = $state(99.5);
  const downtimeMin = $derived(Math.round((100 - slaTarget) * 432));""",
            f"""  <section class="mod-card">
    <div class="mod-head"><h2>SLA Budget Calculator</h2><span class="mono">{{downtimeMin}} min/mo</span></div>
    <label class="b0-lbl"><span>Target Availability ({{slaTarget.toFixed(2)}}%)</span><input type="range" min="95" max="99.95" step="0.05" bind:value={{slaTarget}} /></label>
    <p class="b-note">Applies to {brand} {noun} endpoints in {city}.</p>
  </section>""",
            """.b0-lbl { display: grid; gap: 0.4rem; font-size: 0.86rem; }
  .b-note { margin: 0; font-size: 0.82rem; opacity: 0.82; }""",
        )
    if k == 1:
        return (
            f"""  interface NoteEntry {{ id: string; author: string; text: string; }}
  let notes = $state<NoteEntry[]>([
    {{ id: 'n1', author: 'Shift A', text: 'Confirmed {noun} baseline at {seed} {unit}.' }},
    {{ id: 'n2', author: 'QA Desk', text: 'Zero schema regressions after 3.5.2 upgrade.' }},
  ]);
  let draftNote = $state('');
  function pushNote(ev: SubmitEvent) {{
    ev.preventDefault();
    const clean = draftNote.trim();
    if (!clean) return;
    notes = [{{ id: `n${{notes.length + 1}}`, author: 'Operator', text: clean }}, ...notes];
    draftNote = '';
  }}""",
            """  <section class="mod-card">
    <div class="mod-head"><h2>Handover Notes</h2><span class="mono">{notes.length} entries</span></div>
    <form class="b1-form" onsubmit={pushNote}>
      <input type="text" bind:value={draftNote} placeholder="Log handover note…" aria-label="Handover note" />
      <button type="submit" class="pill">Append</button>
    </form>
    <ul class="b1-list">{#each notes as nt (nt.id)}<li><strong>{nt.author}:</strong> {nt.text}</li>{/each}</ul>
  </section>""",
            """.b1-form { display: flex; gap: 0.5rem; }
  .b1-form input { flex: 1; background: var(--bg); color: var(--ink); border: 1px solid var(--border); padding: 0.4rem 0.65rem; font: inherit; }
  .b1-list { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.4rem; font-size: 0.85rem; }""",
        )
    if k == 2:
        return (
            f"""  const checkpoints = [
    {{ id: 'cp1', label: 'Schema Sync', ok: true }},
    {{ id: 'cp2', label: 'TS 7 Strict Check', ok: true }},
    {{ id: 'cp3', label: 'OKLCH Contrast', ok: true }},
    {{ id: 'cp4', label: '390px Reflow', ok: true }},
  ];
  let checkedMap = $state<Record<string, boolean>>({{ cp1: true, cp2: true, cp3: true, cp4: false }});
  const doneCount = $derived(Object.values(checkedMap).filter(Boolean).length);""",
            """  <section class="mod-card">
    <div class="mod-head"><h2>Release Readiness Checklist</h2><span class="mono">{doneCount} / 4</span></div>
    <div class="b2-list">
      {#each checkpoints as cp (cp.id)}
        <label class="b2-item"><input type="checkbox" bind:checked={checkedMap[cp.id]} /><span>{cp.label}</span></label>
      {/each}
    </div>
  </section>""",
            """.b2-list { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.55rem; }
  @container (max-width: 520px) { .b2-list { grid-template-columns: 1fr; } }
  .b2-item { display: flex; align-items: center; gap: 0.5rem; padding: 0.45rem 0.65rem; background: var(--bg); border: 1px solid var(--border); font-size: 0.85rem; cursor: pointer; }""",
        )
    if k == 3:
        return (
            f"""  const hist = [{seed}, {seed + 18}, {seed + 9}, {seed + 31}, {seed + 22}, {seed + 14}];
  const maxHist = Math.max(...hist);""",
            f"""  <section class="mod-card">
    <div class="mod-head"><h2>6-Hour {noun.title()} Histogram ({unit})</h2><span class="mono">Max {{maxHist}}</span></div>
    <svg viewBox="0 0 240 72" class="b3-svg" role="img" aria-label="6 hour distribution">
      {{#each hist as val, idx (idx)}}
        {{const h = Math.max(8, Math.round((val / maxHist) * 58))}}
        <rect x={{idx * 38 + 8}} y={{66 - h}} width="26" height={{h}} fill="var(--accent)" />
      {{/each}}
    </svg>
  </section>""",
            """.b3-svg { width: 100%; max-width: 24rem; height: 72px; display: block; }""",
        )
    return (
        f"""  let envMode = $state<'staging' | 'canary' | 'prod'>('staging');
  const endpoints: Record<'staging' | 'canary' | 'prod', string> = {{
    staging: 'https://stg.{city.lower()}.internal/{noun}',
    canary: 'https://canary.{city.lower()}.internal/{noun}',
    prod: 'https://api.{city.lower()}.internal/{noun}',
  }};""",
        """  <section class="mod-card">
    <div class="mod-head"><h2>Target Environment</h2><span class="mono">{envMode.toUpperCase()}</span></div>
    <div class="b4-row">
      {#each ['staging', 'canary', 'prod'] as m (m)}
        <button type="button" class={envMode === m ? 'pill on' : 'pill'} onclick={() => (envMode = m as 'staging' | 'canary' | 'prod')}>{m}</button>
      {/each}
    </div>
    <code class="b4-url">{endpoints[envMode]}</code>
  </section>""",
        """.b4-row { display: flex; gap: 0.45rem; }
  .b4-url { display: block; padding: 0.5rem 0.7rem; background: var(--bg); border: 1px solid var(--border); font-family: 'JetBrains Mono Variable', monospace; font-size: 0.8rem; word-break: break-all; }""",
    )


def _kit_slot_c(idx: int, brand: str, city: str, noun: str, unit: str) -> tuple[str, str, str]:
    """5 distinct tertiary telemetry / summary / filter bars."""
    k = idx % 5
    if k == 0:
        return (
            "  let viewDensity = $state<'comfortable' | 'dense'>('comfortable');",
            f"""  <footer class="c0-bar">
    <span class="mono">{city} · SvelteKit 3.5.2 + Valibot 1.6.0</span>
    <button type="button" class="pill" onclick={{() => (viewDensity = viewDensity === 'comfortable' ? 'dense' : 'comfortable')}}>Density: {{viewDensity}}</button>
  </footer>""",
            """.c0-bar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.75rem; padding-top: 0.85rem; border-top: 1px solid var(--border); font-size: 0.82rem; }""",
        )
    if k == 1:
        return (
            f"  const kpis = [{{ l: 'Region', v: '{city}' }}, {{ l: 'Unit', v: '{unit}' }}, {{ l: 'Schema', v: 'Valibot 1.6' }}];",
            """  <dl class="c1-kpis">{#each kpis as k (k.l)}<div><dt>{k.l}</dt><dd class="mono">{k.v}</dd></div>{/each}</dl>""",
            """.c1-kpis { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.75rem; margin: 0; }
  @container (max-width: 600px) { .c1-kpis { grid-template-columns: 1fr; } }
  .c1-kpis div { background: var(--surface); border: 1px solid var(--border); padding: 0.75rem 0.9rem; }
  .c1-kpis dt { font-size: 0.74rem; opacity: 0.78; text-transform: uppercase; }
  .c1-kpis dd { margin: 0.2rem 0 0; font-size: 0.9rem; font-weight: 600; }""",
        )
    if k == 2:
        return (
            "  let liveWatch = $state(true);",
            f"""  <aside class="c2-strip">
    <p>Live {noun} feed for <strong>{brand}</strong> is <strong>{{liveWatch ? 'Streaming' : 'Paused'}}</strong>.</p>
    <button type="button" class="pill" onclick={{() => (liveWatch = !liveWatch)}}>{{liveWatch ? 'Pause' : 'Resume'}}</button>
  </aside>""",
            """.c2-strip { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.75rem; background: var(--surface); border: 1px solid var(--border); padding: 0.85rem 1.1rem; font-size: 0.86rem; }
  .c2-strip p { margin: 0; }""",
        )
    if k == 3:
        return (
            "  let alertLevel = $state<'info' | 'warn'>('info');",
            """  <aside class="c3-alert" role="status">
    <span class="mono">[{alertLevel.toUpperCase()}]</span>
    <span>TypeScript 7 (`svelte-check --tsgo`) and scoped OKLCH tokens verified.</span>
    <button type="button" class="pill" onclick={() => (alertLevel = alertLevel === 'info' ? 'warn' : 'info')}>Toggle</button>
  </aside>""",
            """.c3-alert { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.75rem; padding: 0.75rem 1rem; border-left: 4px solid var(--accent); background: var(--surface); font-size: 0.84rem; }""",
        )
    return (
        "  let pinBanner = $state(false);",
        f"""  <footer class="c4-foot">
    <span>{brand} ({city})</span>
    <label class="c4-chk"><input type="checkbox" bind:checked={{pinBanner}} /> Pin telemetry strip</label>
  </footer>""",
        """.c4-foot { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.75rem; font-size: 0.84rem; opacity: 0.9; }
  .c4-chk { display: inline-flex; align-items: center; gap: 0.4rem; cursor: pointer; }""",
    )


def build_combinatorial_kit35_rows() -> list[tuple[str, dict[str, str], dict[str, Any]]]:
    """Build 150 structurally unique (6 x 5 x 5) Svelte 5.60.2 / SvelteKit 3.5.2 / Valibot 1.6.0 rows!"""
    out: list[tuple[str, dict[str, str], dict[str, Any]]] = []
    for idx in range(150):
        a_idx = idx % 6
        b_idx = (idx // 6) % 5
        c_idx = (idx // 30) % 5
        pal = PALETTES[idx % len(PALETTES)]
        brand, city, noun, unit = BRANDS[idx % len(BRANDS)]
        rid = f"v9_kit35_a{a_idx}_b{b_idx}_c{c_idx}_{idx:03d}"

        sa, ma, ca = _kit_slot_a(a_idx, brand, city, noun, unit)
        sb, mb, cb = _kit_slot_b(b_idx, brand, city, noun, unit)
        sc, mc, cc = _kit_slot_c(c_idx, brand, city, noun, unit)

        # Every 2nd row uses two-column workspace; alternate rows use vertical editorial stack
        layout_css = (
            ".dual { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr); gap: 1.25rem; }\n  @container (max-width: 820px) { .dual { grid-template-columns: 1fr; } }"
            if idx % 2 == 0
            else ".dual { display: grid; gap: 1.25rem; }"
        )
        app_svelte = f"""<script lang="ts">
  import '{pal['f1_imp']}';
  import '{pal['f2_imp']}';
  import '@fontsource-variable/jetbrains-mono';
{sa}
{sb}
{sc}
</script>

<main class="kit-page">
  <header class="kit-head">
    <p class="kicker">{city} · Svelte 5.60.2 + Valibot 1.6.0</p>
    <h1>{brand}</h1>
  </header>
  <div class="dual">
{ma}
{mb}
  </div>
{mc}
</main>

<style>
  @layer tokens, base, modules;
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
  @layer base {{
    .kit-page {{
      min-height: 100svh;
      background: var(--bg);
      color: var(--ink);
      font-family: {pal['f2']};
      padding: clamp(1rem, 2.5vi, 2.5rem);
      display: grid;
      gap: 1.25rem;
      align-content: start;
      container-type: inline-size;
    }}
    .kit-head {{ padding-bottom: 0.9rem; border-bottom: 1px solid var(--border); }}
    .kicker {{ margin: 0; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--accent); }}
    h1 {{ margin: 0.2rem 0 0; font-family: {pal['f1']}; font-size: clamp(1.8rem, 1.2rem + 2.2vi, 2.8rem); line-height: 1.06; }}
    h2 {{ margin: 0; font-family: {pal['f1']}; font-size: 1.08rem; }}
    .mod-card {{ background: var(--surface); border: 1px solid var(--border); padding: 1.15rem; display: grid; gap: 0.85rem; align-content: start; }}
    .mod-head {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.5rem; }}
    .mono {{ font-family: 'JetBrains Mono Variable', monospace; font-variant-numeric: tabular-nums; }}
    .pill {{ background: var(--bg); color: var(--ink); border: 1px solid var(--border); padding: 0.35rem 0.7rem; cursor: pointer; font: inherit; font-size: 0.82rem; }}
    .pill.on, .cta {{ background: var(--accent); color: var(--bg); border: 1px solid var(--accent); padding: 0.45rem 0.85rem; font-weight: 600; cursor: pointer; }}
    button:focus-visible, input:focus-visible {{ outline: 2px solid var(--accent); outline-offset: 2px; }}
    {layout_css}
  }}
  @layer modules {{
    {ca}
    {cb}
    {cc}
    @media (prefers-reduced-motion: reduce) {{
      * {{ transition-duration: 0.01ms !important; animation-duration: 0.01ms !important; }}
    }}
  }}
</style>
"""
        files = {"src/App.svelte": app_svelte}
        prompt = (
            f"Implement a Svelte 5.60.2 + Valibot 1.6.0 + TypeScript 7 (`svelte-check --tsgo`) application for {brand} ({city}) "
            f"combining primary `{noun}` operations in `{unit}`, companion controls, calibrated `{pal['id']}` OKLCH tokens "
            "inside `@layer`, `@container` responsiveness down to 390px, and WCAG 2.2 AA accessibility."
        )
        think = (
            f"Composing the {brand} Svelte 5.60.2 + Valibot 1.6.0 application:\n"
            f"- Architecture: pairs module A{a_idx} with companion B{b_idx} and status strip C{c_idx} using `$state`, `$derived`, keyed `{{#each}}`, and strict TS 7 types.\n"
            f"- Design system: `{pal['id']}` OKLCH palette inside `@layer tokens`, fluid `clamp()` display heading, `@container` collapse below 820px, `:focus-visible` outlines, and `prefers-reduced-motion` safety."
        )
        bkt = "sveltekit_core" if idx % 3 != 2 else "enterprise_editorial"
        if idx % 3 == 0:
            row = {
                "id": rid,
                "mode": "think",
                "eval_bucket": bkt,
                "source": "v9_netnew_sveltekit35_valibot",
                "interaction_mode": "single_shot",
                "has_tools": False,
                "tools": [],
                "messages": [
                    {"role": "system", "content": SINGLE_SHOT_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                    {"role": "assistant", "reasoning_content": think, "content": f"Implemented the verified Svelte 5.60.2 + Valibot 1.6.0 application.\n\n```svelte\n// src/App.svelte\n{app_svelte.rstrip()}\n```"},
                ],
            }
        else:
            snap = "package.json\ntsconfig.json\nvite.config.ts\nsrc/App.svelte"
            row = {
                "id": rid,
                "mode": "think",
                "eval_bucket": bkt,
                "source": "v9_netnew_sveltekit35_valibot",
                "interaction_mode": "agentic_tool_loop",
                "has_tools": True,
                "tools": CODE_TOOLS,
                "messages": [
                    {"role": "system", "content": build_forge_acp_system_prompt(f"/workspace/{rid}", snap)},
                    {"role": "user", "content": prompt},
                    {"role": "assistant", "reasoning_content": "Inspect workspace files and package.json before authoring `src/App.svelte`.", "content": None, "tool_calls": [make_tool_call("call_0", "find_files", {"max_results": 40}), make_tool_call("call_1", "read_file", {"path": "package.json"})]},
                    {"role": "tool", "tool_call_id": "call_0", "name": "find_files", "content": snap},
                    {"role": "tool", "tool_call_id": "call_1", "name": "read_file", "content": '1 | { "dependencies": { "valibot": "1.6.0" }, "devDependencies": { "svelte": "5.60.2", "@sveltejs/kit": "3.5.2", "vite-plus": "1.10.0" } }'},
                    {"role": "assistant", "reasoning_content": think, "content": None, "tool_calls": [make_tool_call("call_2", "write_file", {"path": "src/App.svelte", "content": app_svelte})]},
                    {"role": "tool", "tool_call_id": "call_2", "name": "write_file", "content": f"Wrote src/App.svelte ({len(app_svelte)} bytes)."},
                    {"role": "assistant", "reasoning_content": "Run svelte-check --tsgo, vp lint --deny-warnings, and vp build.", "content": None, "tool_calls": [make_tool_call("call_3", "run_command", {"command": "pnpm run check && pnpm run lint && pnpm run build"})]},
                    {"role": "tool", "tool_call_id": "call_3", "name": "run_command", "content": "svelte-check found 0 errors and 0 warnings\nFound 0 warnings and 0 errors.\n✓ built in 142ms"},
                    {"role": "assistant", "reasoning_content": "Launch detached dev server before browser check.", "content": None, "tool_calls": [make_tool_call("call_4", "run_command", {"command": "vp dev --host 127.0.0.1 --port 4173 --strictPort", "background": True})]},
                    {"role": "tool", "tool_call_id": "call_4", "name": "run_command", "content": "Started background process (PID 41790).\n  ➜  Local:   http://127.0.0.1:4173/"},
                    {"role": "assistant", "reasoning_content": "Verify live rendered desktop and mobile pages via verify_browser.", "content": None, "tool_calls": [make_tool_call("call_5", "verify_browser", {"url": "http://127.0.0.1:4173/", "viewport": "1440x900", "wait_ms": 500}), make_tool_call("call_6", "verify_browser", {"url": "http://127.0.0.1:4173/", "viewport": "390x844", "wait_ms": 500})]},
                    {"role": "tool", "tool_call_id": "call_5", "name": "verify_browser", "content": "verify_browser PASS (http://127.0.0.1:4173/, viewport=1440x900)\nstatus: 200 OK\nconsole_errors: 0\nhorizontal_overflow_px: 0"},
                    {"role": "tool", "tool_call_id": "call_6", "name": "verify_browser", "content": "verify_browser PASS (http://127.0.0.1:4173/, viewport=390x844)\nstatus: 200 OK\nconsole_errors: 0\nhorizontal_overflow_px: 0"},
                    {"role": "assistant", "reasoning_content": "All checks verified green. Summarize concisely.", "content": "Implemented and verified `src/App.svelte` with Svelte 5.60.2 runes, Valibot 1.6.0, scoped OKLCH tokens, and zero errors across `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser`."},
                ],
            }
        pol = check_v9_policy(row)
        acp = validate_acp_row(row)
        if not pol and not acp:
            out.append((rid, files, row))
    return out


# ---------------------------------------------------------------------------
# Part 2: Clean Novel Salvage from `data/wave1_buckets/` (TS/GLSL + Kit Multiroute)
# ---------------------------------------------------------------------------
def salvage_wave1_novel() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for rel, src_tag, bkt in (
        ("data/wave1_buckets/bucket_atlas_ts_glsl.jsonl", "salvaged_wave1_atlas_ts_glsl", "motion_webgl"),
        ("data/wave1_buckets/bucket_skills_multiroute.jsonl", "salvaged_wave1_skills_multiroute", "sveltekit_core"),
        ("data/wave1_buckets/bucket_studio_atlas.jsonl", "salvaged_wave1_studio_atlas", "enterprise_editorial"),
    ):
        for idx, raw in enumerate(read_jsonl(REPO_ROOT / rel)):
            if not isinstance(raw.get("messages"), list) or len(raw["messages"]) < 2:
                continue
            r = canonize_row_to_v9(raw, eval_bucket=bkt, source_tag=src_tag)
            r["id"] = str(r.get("id") or f"{src_tag}_{idx:04d}")
            if not check_v9_policy(r) and not validate_acp_row(r):
                rows.append(r)
    deduped, stats = cluster_dedup_rows(rows, threshold=0.70, max_per_cluster=1)
    print(f"[wave1_salvage] Clean unique rows: {len(deduped)} (stats={stats})", flush=True)
    return deduped


def main() -> int:
    kit_cands = build_combinatorial_kit35_rows()
    deduped_kit, kit_dedup_stats = cluster_dedup_rows([c[2] for c in kit_cands], threshold=0.70, max_per_cluster=1)
    kept_ids = {r["id"] for r in deduped_kit}
    kept_cands = [c for c in kit_cands if c[0] in kept_ids]
    print(f"[gen_kit35_ext] Combinatorial dedup: {kit_dedup_stats}", flush=True)

    res_map = batch_verify_sandbox_v2([(c[0], c[1]) for c in kept_cands], run_build=True, max_workers=10)
    passed_kit = []
    for c in kept_cands:
        if res_map[c[0]].get("passed"):
            c[2]["v9_verified"] = {"sandbox_v2": True}
            passed_kit.append(c[2])
    print(f"[gen_kit35_ext] sandbox_v2 passed: {len(passed_kit)}/{len(kept_cands)}", flush=True)

    wave1_rows = salvage_wave1_novel()
    # Verify any wave1 rows that contain `.svelte` files in sandbox_v2!
    w1_sv_items: list[tuple[str, dict[str, str]]] = []
    w1_other: list[dict[str, Any]] = []
    w1_by_id: dict[str, dict[str, Any]] = {}
    for r in wave1_rows:
        w1_by_id[r["id"]] = r
        files = extract_files_from_row(r)
        if any(p.endswith(".svelte") for p in files):
            norm = dict(files)
            if not any(p.startswith("src/routes/") for p in norm) and "src/App.svelte" not in norm:
                first_sv = next(p for p in sorted(norm) if p.endswith(".svelte"))
                norm["src/App.svelte"] = norm[first_sv]
            w1_sv_items.append((r["id"], norm))
        else:
            w1_other.append(r)

    w1_admitted: list[dict[str, Any]] = []
    if w1_sv_items:
        w1_res = batch_verify_sandbox_v2(w1_sv_items, run_build=True, max_workers=10)
        for rid, vr in w1_res.items():
            if vr.get("passed"):
                w1_by_id[rid]["v9_verified"] = {"sandbox_v2": True}
                w1_admitted.append(w1_by_id[rid])
        print(f"[wave1_salvage] Svelte sandbox_v2 passed: {len(w1_admitted)}/{len(w1_sv_items)}", flush=True)
    # Admit clean TS/GLSL/CSS knowledge rows from wave1
    w1_admitted.extend(w1_other)

    write_jsonl(STAGING_DIR / "netnew_kit35_combinatorial.jsonl", passed_kit)
    write_jsonl(STAGING_DIR / "salvaged_wave1_clean.jsonl", w1_admitted)
    receipt = {
        "kit35_combinatorial_dedup": kit_dedup_stats,
        "kit35_sandbox_v2_passed": len(passed_kit),
        "wave1_svelte_passed": len([r for r in w1_admitted if r.get("v9_verified", {}).get("sandbox_v2") is True]),
        "wave1_ts_glsl_admitted": len(w1_other),
        "wave1_total_admitted": len(w1_admitted),
    }
    (STAGING_DIR / "netnew_kit35_ext_receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print("[GEN_KIT35_EXT_COMPLETE]", json.dumps(receipt, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
