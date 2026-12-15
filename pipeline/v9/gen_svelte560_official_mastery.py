#!/usr/bin/env python3
"""Author & verify the Dec 10, 2026 Official Svelte 5.60.2 Mastery Pack.

Covers 100% of Svelte 5.60.2 official syntax, functions, and best practices from
`docs/official_2026_12_10/svelte_5_60_official_docs.md`:
  - Async Svelte (`await` expressions, `<svelte:boundary>` pending/failed/onerror, `$effect.pending()`,
    `$state.eager()`, `hydratable()`, `fork()`, `settled()`, `render` `transformError`)
  - Typed Context (`createContext<T>()`) + component CSS vars (`<Child --token={...} />`, `style:--cols`)
  - Reactive declaration tags (`{let x = $state(...)}`, `{const y = $derived(...)}`)
  - Function bindings (`bind:value={() => ..., (v) => ...}`)
  - Attachments (`svelte/attachments`: `createAttachmentKey`, `fromAction`, `Attachment<T>`, `{@attach}`)
  - Events & Reactive Window (`svelte/events` `on`, `svelte/reactivity/window` `innerWidth`/`scrollY`/`devicePixelRatio`, `MediaQuery`)
  - External Subscriptions (`createSubscriber`, `$effect.tracking()`)
  - Reactive Collections & Raw State (`SvelteSet`, `SvelteMap`, `SvelteURL`, `SvelteURLSearchParams`, `$state.raw`, `$state.snapshot`, `$derived.by`)
  - Effect Variants (`$effect.pre`, `$effect.root`, `$inspect.trace`)
  - Modern Motion (`svelte/motion`: `Spring`, `Tween`, `prefersReducedMotion`)
  - Modern Composition (nested `<style>`, `:global { ... }`, clsx `class={[...]}`, `<script module>` exported `{#snippet}`, recursive self-import, dynamic component)
  - `forge-acp` Plan mode + surgical handoff + `verify_browser` recovery loops

Verifies:
  - 100% real `@sveltejs/mcp` `svelte-autofixer` (0 issues)
  - Real `sandbox_v2` `svelte-check --tsgo` + `vp lint --deny-warnings` + `vp build` on standalone apps
  - 0 policy errors, 0 ACP wire errors, 1.000x clone ratio
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path("/Users/billyribeiro/forge-design-27b")
STAGING_DIR = REPO_ROOT / "data" / "release_v9" / "staging"
NODE24 = "/Users/billyribeiro/.local/share/mise/installs/node/24.22.0/bin/node"

sys.path.insert(0, str(REPO_ROOT / "pipeline" / "v9"))
from common import (  # noqa: E402
    CODE_TOOLS,
    PLAN_TOOLS,
    SINGLE_SHOT_SYSTEM_PROMPT,
    batch_verify_sandbox_v2,
    build_forge_acp_system_prompt,
    check_v9_policy,
    cluster_dedup_rows,
    extract_files_from_row,
    make_tool_call,
    validate_acp_row,
    write_jsonl,
)


def _fence_files(files: list[tuple[str, str, str]]) -> str:
    blocks = []
    for rel, lang, code in files:
        hdr = f"<!-- {rel} -->" if lang == "svelte" else (f"/* {rel} */" if lang == "css" else f"// {rel}")
        blocks.append(f"### `{rel}`\n\n```{lang}\n{hdr}\n{code.strip()}\n```")
    return "\n\n".join(blocks)


def _ss_row(
    rid: str,
    prompt: str,
    think: str,
    intro: str,
    files: list[tuple[str, str, str]],
    eval_bucket: str = "sveltekit_core",
    sandbox_testable: bool = True,
) -> tuple[dict[str, Any], bool]:
    row = {
        "id": rid,
        "source": "v9_netnew_svelte560_official",
        "eval_bucket": eval_bucket,
        "interaction_mode": "single_shot",
        "mode": "think",
        "tools": [],
        "messages": [
            {"role": "system", "content": SINGLE_SHOT_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
            {
                "role": "assistant",
                "reasoning_content": think.strip(),
                "content": f"{intro.strip()}\n\n{_fence_files(files)}",
            },
        ],
    }
    return row, sandbox_testable


def build_all_rows() -> list[tuple[dict[str, Any], bool]]:
    out: list[tuple[dict[str, Any], bool]] = []

    # =========================================================================
    # 1. Async Svelte: await + <svelte:boundary> + $effect.pending() + $state.eager()
    # =========================================================================
    out.append(_ss_row(
        "v9_sv560_01_async_boundary_eager_pending",
        "Build a Svelte 5.60.2 Currency Settlement Rate Explorer demonstrating Async Svelte (`await` expressions inside markup), `<svelte:boundary>` with `pending`, `failed`, and `onerror` handlers, `$state.eager()` for immediate active tab feedback, and `$effect.pending()` for subsequent async transition indicators.",
        "Enable Svelte 5.60.2 async rendering (`compilerOptions.experimental.async: true`) and wrap the awaited quote table in `<svelte:boundary onerror={...}>` with `{#snippet pending()}` and `{#snippet failed(err, reset)}`. Because `pending` only renders on initial mount, surface `$effect.pending()` during corridor switches and bind `aria-selected` with `$state.eager(corridor)` so button feedback is instantaneous before the new promise resolves.",
        "Here is a Svelte 5.60.2 Currency Settlement Rate Explorer using `await`, `<svelte:boundary>`, `$state.eager()`, and `$effect.pending()`.",
        [
            ("src/App.svelte", "svelte", """<script lang="ts">
  type Corridor = 'EUR-CHF' | 'EUR-NOK' | 'USD-JPY';

  interface QuoteRow {
    venue: string;
    bid: number;
    ask: number;
    spreadBps: number;
  }

  let corridor = $state<Corridor>('EUR-CHF');
  let simulateOutage = $state(false);
  let lastLoggedError = $state<string | null>(null);

  async function fetchQuotes(pair: Corridor, fail: boolean): Promise<QuoteRow[]> {
    await new Promise<void>((resolve) => setTimeout(resolve, 180));
    if (fail) {
      throw new Error(`Venue feed offline for ${pair}`);
    }
    const base = pair === 'EUR-CHF' ? 0.934 : pair === 'EUR-NOK' ? 11.62 : 151.4;
    return [
      { venue: 'EBS Zurich', bid: base, ask: base + 0.0004, spreadBps: 4.1 },
      { venue: 'LMAX London', bid: base - 0.0001, ask: base + 0.0003, spreadBps: 3.8 },
      { venue: 'CME Globex', bid: base + 0.0001, ask: base + 0.0006, spreadBps: 4.9 }
    ];
  }

  function recordError(err: unknown): void {
    lastLoggedError = err instanceof Error ? err.message : 'Unknown settlement fault';
  }
</script>

<main class="fx-shell">
  <header class="fx-head">
    <div>
      <p class="eyebrow">ASYNC SVELTE 5.60 · BOUNDARY + $STATE.EAGER + $EFFECT.PENDING</p>
      <h1>Settlement Liquidity Matrix</h1>
    </div>

    <div class="tabs" role="tablist" aria-label="Currency corridor">
      {#each (['EUR-CHF', 'EUR-NOK', 'USD-JPY'] as const) as pair (pair)}
        <button
          type="button"
          role="tab"
          aria-selected={$state.eager(corridor) === pair}
          class={['tab', $state.eager(corridor) === pair && 'is-active']}
          onclick={() => (corridor = pair)}
        >
          {pair}
        </button>
      {/each}
      <button
        type="button"
        class={['tab', simulateOutage && 'is-warn']}
        onclick={() => (simulateOutage = !simulateOutage)}
      >
        {simulateOutage ? 'Restore feed' : 'Simulate fault'}
      </button>
    </div>
  </header>

  <svelte:boundary onerror={recordError}>
    {const quotes = await fetchQuotes(corridor, simulateOutage)}

    <div class="status-line">
      <span>Settled corridor: <strong>{corridor}</strong></span>
      {#if $effect.pending()}
        <span class="pending-pill" role="status" aria-live="polite">
          Updating ({$effect.pending()} pending)…
        </span>
      {/if}
    </div>

    <table class="quote-table">
      <thead>
        <tr>
          <th scope="col">Venue</th>
          <th scope="col">Bid</th>
          <th scope="col">Ask</th>
          <th scope="col">Spread</th>
        </tr>
      </thead>
      <tbody>
        {#each quotes as q (q.venue)}
          <tr>
            <td>{q.venue}</td>
            <td class="num">{q.bid.toFixed(4)}</td>
            <td class="num">{q.ask.toFixed(4)}</td>
            <td class="num">{q.spreadBps.toFixed(1)} bps</td>
          </tr>
        {/each}
      </tbody>
    </table>

    {#snippet pending()}
      <p class="panel-note" role="status">Fetching initial liquidity quotes…</p>
    {/snippet}

    {#snippet failed(err, reset)}
      <div class="fault-card" role="alert">
        <p>{err instanceof Error ? err.message : 'Feed unavailable'}</p>
        <button
          type="button"
          onclick={() => {
            simulateOutage = false;
            reset();
          }}
        >
          Recover boundary
        </button>
      </div>
    {/snippet}
  </svelte:boundary>

  {#if lastLoggedError}
    <p class="audit-note">Last boundary telemetry event: {lastLoggedError}</p>
  {/if}
</main>

<style>
  .fx-shell {
    --bg: oklch(0.97 0.006 245);
    --ink: oklch(0.19 0.016 250);
    --muted: oklch(0.45 0.016 250);
    --line: oklch(0.85 0.012 248);
    --accent: oklch(0.42 0.14 255);
    min-height: 100svh;
    padding: clamp(1.5rem, 3vw, 3rem);
    background: var(--bg);
    color: var(--ink);
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
  }
  .fx-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 1rem; margin-bottom: 1.5rem; }
  .eyebrow, .audit-note { margin: 0 0 0.35rem; font: 600 0.72rem/1.3 'JetBrains Mono', monospace; color: var(--muted); }
  h1 { margin: 0; font-size: clamp(1.6rem, 3vw, 2.3rem); letter-spacing: -0.02em; }
  .tabs { display: flex; flex-wrap: wrap; gap: 0.45rem; }
  .tab { padding: 0.5rem 0.85rem; border-radius: 6px; border: 1px solid var(--line); background: oklch(1 0 0); color: var(--ink); font: 600 0.82rem/1 'JetBrains Mono', monospace; cursor: pointer; }
  .tab.is-active { background: var(--ink); color: oklch(1 0 0); border-color: var(--ink); }
  .tab.is-warn { border-color: oklch(0.54 0.18 28); color: oklch(0.48 0.18 28); }
  .tab:focus-visible, .fault-card button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .status-line { display: flex; align-items: center; gap: 0.9rem; margin-bottom: 0.9rem; font-size: 0.9rem; }
  .pending-pill { padding: 0.25rem 0.65rem; border-radius: 999px; background: oklch(0.92 0.04 250); color: var(--accent); font: 600 0.75rem/1 'JetBrains Mono', monospace; }
  .quote-table { width: 100%; border-collapse: collapse; background: oklch(1 0 0); border: 1px solid var(--line); border-radius: 10px; overflow: hidden; }
  th, td { text-align: left; padding: 0.8rem 1rem; border-bottom: 1px solid var(--line); }
  th { font: 600 0.76rem/1 'JetBrains Mono', monospace; color: var(--muted); text-transform: uppercase; }
  .num { font: 600 0.9rem/1 'JetBrains Mono', monospace; font-variant-numeric: tabular-nums; }
  .panel-note, .fault-card { padding: 1.2rem; border: 1px solid var(--line); border-radius: 10px; background: oklch(1 0 0); }
  .fault-card button { margin-top: 0.75rem; padding: 0.55rem 0.9rem; border-radius: 6px; border: 1px solid var(--ink); background: var(--ink); color: oklch(1 0 0); cursor: pointer; }
</style>"""),
        ],
        sandbox_testable=False,  # requires experimental.async in vite.config
    ))

    # =========================================================================
    # 2. SSR hydratable() + fork() + settled() + render(transformError, csp.nonce)
    # =========================================================================
    out.append(_ss_row(
        "v9_sv560_02_hydratable_fork_settled_ssr",
        "Author a Svelte 5.60.2 Forecast Card and custom SSR entry demonstrating `hydratable(key, fn)` to prevent duplicate client fetches during hydration, `fork()` + `commit()`/`discard()` speculative preloading on pointer intent, `settled()`, and `render(App, { transformError, csp: { nonce } })` from `svelte/server`.",
        "Use `hydratable('forecast-snapshot', () => loadForecast())` from `svelte` so SSR serializes the promise result with devalue and hydration reuses it without re-fetching. Wire `fork(() => { activeDay = day; })` on pointerenter to warm the next day's state off-screen and `commit()` on click or `discard()` on pointerleave, awaiting `settled()` after state commits. In `server.ts`, call `render(App, { csp: { nonce }, transformError })` to redact server errors before sending them to `<svelte:boundary>`.",
        "Here is a Svelte 5.60.2 forecast card and SSR handler demonstrating `hydratable()`, `fork()`, `settled()`, and `render(..., { transformError, csp })`.",
        [
            ("src/App.svelte", "svelte", """<script lang="ts">
  import { fork, hydratable, settled } from 'svelte';

  interface DaySummary {
    day: string;
    highC: number;
    windKmh: number;
  }

  const initialForecast = hydratable<DaySummary[]>('meteo-forecast-v1', () => [
    { day: 'Thu', highC: 6, windKmh: 18 },
    { day: 'Fri', highC: 4, windKmh: 26 },
    { day: 'Sat', highC: 7, windKmh: 12 }
  ]);

  let selectedIndex = $state(0);
  let lastCommitted = $state('Thu');
  let activeFork: ReturnType<typeof fork> | null = null;

  const current = $derived(initialForecast[selectedIndex] ?? initialForecast[0]);

  function warmDay(index: number): void {
    activeFork?.discard();
    activeFork = fork(() => {
      selectedIndex = index;
    });
  }

  async function selectDay(index: number): Promise<void> {
    if (activeFork) {
      await activeFork.commit();
      activeFork = null;
    } else {
      selectedIndex = index;
      await settled();
    }
    lastCommitted = initialForecast[index]?.day ?? lastCommitted;
  }

  function cancelWarm(): void {
    activeFork?.discard();
    activeFork = null;
  }
</script>

<section class="meteo">
  <p class="eyebrow">HYDRATABLE + FORK PRELOADING · SETTLED ({lastCommitted})</p>
  <h1>{current.day}: {current.highC}°C</h1>
  <p class="sub">Peak wind {current.windKmh} km/h</p>

  <div class="day-bar">
    {#each initialForecast as item, idx (item.day)}
      <button
        type="button"
        class={['day-btn', selectedIndex === idx && 'is-selected']}
        onpointerenter={() => warmDay(idx)}
        onpointerleave={cancelWarm}
        onclick={() => void selectDay(idx)}
      >
        {item.day}
      </button>
    {/each}
  </div>
</section>

<style>
  .meteo {
    --bg: oklch(0.96 0.01 230);
    --ink: oklch(0.18 0.02 240);
    --muted: oklch(0.45 0.02 240);
    padding: 2rem;
    max-width: 34rem;
    margin: 2rem auto;
    border-radius: 14px;
    border: 1px solid oklch(0.84 0.015 235);
    background: var(--bg);
    color: var(--ink);
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
  }
  .eyebrow, .sub { margin: 0 0 0.5rem; font: 600 0.76rem/1.3 'JetBrains Mono', monospace; color: var(--muted); }
  h1 { margin: 0 0 0.4rem; font-size: clamp(1.8rem, 4vw, 2.5rem); }
  .day-bar { display: flex; gap: 0.5rem; margin-top: 1.25rem; }
  .day-btn { padding: 0.5rem 0.9rem; border-radius: 6px; border: 1px solid oklch(0.8 0.015 235); background: oklch(1 0 0); color: var(--ink); cursor: pointer; font-weight: 600; }
  .day-btn.is-selected { background: var(--ink); color: oklch(1 0 0); border-color: var(--ink); }
  .day-btn:focus-visible { outline: 2px solid var(--ink); outline-offset: 2px; }
</style>"""),
            ("src/server-entry.ts", "ts", """import { render } from 'svelte/server';
import App from './App.svelte';

export async function renderForecastHtml(): Promise<Response> {
  const nonce = crypto.randomUUID();
  const { head, body } = await render(App, {
    csp: { nonce },
    transformError: (err) => {
      console.error('[ssr-boundary]', err);
      return { message: 'Forecast data temporarily unavailable' };
    }
  });
  const html = `<!doctype html><html lang="en"><head>${head}</head><body>${body}</body></html>`;
  return new Response(html, {
    headers: {
      'content-type': 'text/html; charset=utf-8',
      'content-security-policy': `script-src 'nonce-${nonce}'`
    }
  });
}"""),
        ],
        sandbox_testable=True,
    ))

    # =========================================================================
    # 3. Typed createContext<T>() + .svelte.ts reactive class + <Child --accent="..." /> + style:--cols
    # =========================================================================
    out.append(_ss_row(
        "v9_sv560_03_create_context_and_css_props",
        "Build a Svelte 5.60.2 Design Token Workspace using typed `createContext<T>()` (instead of `setContext`/`getContext`), a reactive `.svelte.ts` controller class, component CSS custom property passing (`<MetricTile --tile-accent={...} />`), and `style:--cols={columns}`.",
        "Follow Svelte 5.60.2 best practices: export `[getDensityContext, setDensityContext] = createContext<DensityState>()` from `density-context.svelte.ts` backed by a class with `$state` fields so SSR never shares global state across requests. Pass CSS tokens cleanly from parent to child via `<MetricTile --tile-accent={...} />` and set grid column count with `style:--cols={cols}`.",
        "Here is a Svelte 5.60.2 token workspace using `createContext<T>()`, a `.svelte.ts` reactive class, component CSS custom properties, and `style:--cols`.",
        [
            ("src/lib/density-context.svelte.ts", "ts", """import { createContext } from 'svelte';

export type DensityMode = 'compact' | 'comfortable';

export class DensityController {
  mode = $state<DensityMode>('comfortable');
  columns = $state<number>(3);

  toggleMode(): void {
    this.mode = this.mode === 'comfortable' ? 'compact' : 'comfortable';
  }
}

export const [getDensityContext, setDensityContext] = createContext<DensityController>();"""),
            ("src/lib/MetricTile.svelte", "svelte", """<script lang="ts">
  import { getDensityContext } from './density-context.svelte.ts';

  interface Props {
    label: string;
    reading: string;
    delta: string;
  }

  let { label, reading, delta }: Props = $props();
  const density = getDensityContext();
</script>

<article class={['tile', density.mode === 'compact' && 'is-compact']}>
  <p class="label">{label}</p>
  <p class="reading">{reading}</p>
  <p class="delta">{delta}</p>
</article>

<style>
  .tile {
    padding: 1.25rem;
    border-radius: 10px;
    border: 1px solid oklch(0.84 0.015 250);
    border-top: 3px solid var(--tile-accent, oklch(0.42 0.14 250));
    background: oklch(1 0 0);
  }
  .tile.is-compact { padding: 0.75rem 0.9rem; }
  .label { margin: 0 0 0.35rem; font-size: 0.78rem; color: oklch(0.45 0.015 250); }
  .reading { margin: 0 0 0.25rem; font: 700 1.45rem/1.1 'JetBrains Mono', monospace; font-variant-numeric: tabular-nums; }
  .delta { margin: 0; font: 600 0.78rem/1 'JetBrains Mono', monospace; color: var(--tile-accent, oklch(0.42 0.14 250)); }
</style>"""),
            ("src/App.svelte", "svelte", """<script lang="ts">
  import { DensityController, setDensityContext } from './lib/density-context.svelte.ts';
  import MetricTile from './lib/MetricTile.svelte';

  const density = setDensityContext(new DensityController());

  const metrics = [
    { id: 'p99', label: 'Edge P99 Latency', reading: '14.2 ms', delta: '-1.8 ms', accent: 'oklch(0.48 0.14 165)' },
    { id: 'err', label: '5xx Error Budget', reading: '0.012%', delta: 'Within SLO', accent: 'oklch(0.46 0.15 255)' },
    { id: 'thr', label: 'Ingest Throughput', reading: '48.4k/s', delta: '+6.2%', accent: 'oklch(0.52 0.15 55)' }
  ] as const;
</script>

<main class="board">
  <header class="head">
    <div>
      <p class="eyebrow">SVELTE 5.60 · CREATECONTEXT + COMPONENT CSS PROPS</p>
      <h1>Service Telemetry</h1>
    </div>
    <div class="controls">
      <button type="button" onclick={() => density.toggleMode()}>
        Density: {density.mode}
      </button>
      <button type="button" onclick={() => (density.columns = density.columns === 3 ? 2 : 3)}>
        Columns: {density.columns}
      </button>
    </div>
  </header>

  <section class="grid" style:--cols={density.columns}>
    {#each metrics as m (m.id)}
      <MetricTile label={m.label} reading={m.reading} delta={m.delta} --tile-accent={m.accent} />
    {/each}
  </section>
</main>

<style>
  .board {
    min-height: 100svh;
    padding: clamp(1.5rem, 3vw, 3rem);
    background: oklch(0.97 0.005 250);
    color: oklch(0.19 0.015 250);
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
  }
  .head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 1rem; margin-bottom: 1.5rem; }
  .eyebrow { margin: 0 0 0.3rem; font: 600 0.72rem/1 'JetBrains Mono', monospace; color: oklch(0.45 0.015 250); }
  h1 { margin: 0; font-size: clamp(1.6rem, 3vw, 2.2rem); }
  .controls { display: flex; gap: 0.5rem; }
  button { padding: 0.55rem 0.9rem; border-radius: 6px; border: 1px solid oklch(0.78 0.015 250); background: oklch(1 0 0); color: inherit; cursor: pointer; font-weight: 600; }
  button:focus-visible { outline: 2px solid oklch(0.2 0.02 250); outline-offset: 2px; }
  .grid { display: grid; grid-template-columns: repeat(var(--cols, 3), minmax(0, 1fr)); gap: 1rem; }
  @media (max-width: 720px) { .grid { grid-template-columns: 1fr; } }
</style>"""),
        ],
        eval_bucket="enterprise_editorial",
        sandbox_testable=True,
    ))

    # =========================================================================
    # 4. Reactive Declaration Tags ({let ... = $state(...)}, {const ... = $derived(...)})
    # =========================================================================
    out.append(_ss_row(
        "v9_sv560_04_reactive_declaration_tags_ledger",
        "Build a Svelte 5.60.2 Studio Invoice Line-Item Editor showcasing Svelte 5.56+ reactive declaration tags (`{let ... = $state(...)}` and `{const ... = $derived(...)}`) directly inside `{#if}` and `{#each}` markup blocks.",
        "Use Svelte 5.56+ declaration tags (`{let draftHours = $state(item.hours)}`, `{const lineAmount = $derived(draftHours * item.rate)}`) scoped directly inside the active row editor block so transient editing state lives strictly inside that block's lifecycle without polluting top-level component state.",
        "Here is a Svelte 5.60.2 Studio Invoice Editor using reactive `{let}` and `{const}` declaration tags inside markup blocks.",
        [
            ("src/App.svelte", "svelte", """<script lang="ts">
  interface InvoiceLine {
    id: string;
    task: string;
    hours: number;
    rate: number;
  }

  let lines = $state<InvoiceLine[]>([
    { id: 'ln-1', task: 'Typography Grid Audit', hours: 12, rate: 165 },
    { id: 'ln-2', task: 'WebGL Shader Profiling', hours: 8, rate: 190 },
    { id: 'ln-3', task: 'WCAG AA Contrast Pass', hours: 6, rate: 155 }
  ]);
  let editingId = $state<string | null>(null);
  const grandTotal = $derived(lines.reduce((acc, row) => acc + row.hours * row.rate, 0));

  function saveRow(id: string, nextTask: string, nextHours: number): void {
    lines = lines.map((row) => (row.id === id ? { ...row, task: nextTask, hours: nextHours } : row));
    editingId = null;
  }
</script>

<main class="ledger">
  <header class="head">
    <div>
      <p class="eyebrow">SVELTE 5.60 · REACTIVE DECLARATION TAGS</p>
      <h1>Invoice Line Items</h1>
    </div>
    <p class="total">Total: ${grandTotal.toLocaleString()}</p>
  </header>

  <ul class="rows">
    {#each lines as item (item.id)}
      {const subtotal = item.hours * item.rate}
      <li class="row">
        {#if editingId === item.id}
          {let draftTask = $state(item.task)}
          {let draftHours = $state(item.hours)}
          {const previewTotal = $derived(draftHours * item.rate)}
          <div class="editor">
            <input aria-label="Task name" bind:value={draftTask} />
            <input aria-label="Hours" type="number" min="1" max="200" bind:value={draftHours} />
            <span class="money">${previewTotal.toLocaleString()}</span>
            <button type="button" onclick={() => saveRow(item.id, draftTask, draftHours)}>Save</button>
            <button type="button" class="ghost" onclick={() => (editingId = null)}>Cancel</button>
          </div>
        {:else}
          <div class="summary">
            <div>
              <strong>{item.task}</strong>
              <span class="meta">{item.hours} h × ${item.rate}/h</span>
            </div>
            <div class="right">
              <span class="money">${subtotal.toLocaleString()}</span>
              <button type="button" class="ghost" onclick={() => (editingId = item.id)}>Edit</button>
            </div>
          </div>
        {/if}
      </li>
    {/each}
  </ul>
</main>

<style>
  .ledger {
    min-height: 100svh;
    max-width: 52rem;
    margin: 0 auto;
    padding: clamp(1.5rem, 3vw, 3rem);
    color: oklch(0.2 0.015 70);
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
  }
  .head { display: flex; justify-content: space-between; align-items: flex-end; gap: 1rem; margin-bottom: 1.5rem; }
  .eyebrow, .meta { margin: 0; font: 600 0.76rem/1.3 'JetBrains Mono', monospace; color: oklch(0.46 0.015 70); }
  h1 { margin: 0.25rem 0 0; font-size: clamp(1.6rem, 3vw, 2.2rem); }
  .total, .money { font: 700 1rem/1 'JetBrains Mono', monospace; font-variant-numeric: tabular-nums; }
  .rows { list-style: none; padding: 0; margin: 0; display: grid; gap: 0.75rem; }
  .row { padding: 1rem 1.15rem; border: 1px solid oklch(0.85 0.012 75); border-radius: 10px; background: oklch(1 0 0); }
  .summary, .editor { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.75rem; }
  .summary > div { display: grid; gap: 0.2rem; }
  .right { display: flex !important; align-items: center; gap: 0.75rem; }
  input { padding: 0.45rem 0.65rem; border: 1px solid oklch(0.8 0.012 75); border-radius: 6px; font: inherit; }
  button { padding: 0.45rem 0.85rem; border-radius: 6px; border: 1px solid oklch(0.22 0.015 70); background: oklch(0.22 0.015 70); color: oklch(1 0 0); cursor: pointer; font-weight: 600; }
  button.ghost { background: transparent; color: oklch(0.22 0.015 70); }
  button:focus-visible, input:focus-visible { outline: 2px solid oklch(0.22 0.015 70); outline-offset: 2px; }
</style>"""),
        ],
        eval_bucket="enterprise_editorial",
        sandbox_testable=True,
    ))

    # =========================================================================
    # 5. Function Bindings: bind:value={() => getter, (v) => setter} (OKLCH Clamper)
    # =========================================================================
    out.append(_ss_row(
        "v9_sv560_05_function_bindings_oklch_calibrator",
        "Build a Svelte 5.60.2 OKLCH Color Token Calibrator using Svelte 5 function bindings (`bind:value={() => ..., (v) => ...}`) to validate, clamp, and normalize lightness, chroma, hue, and token slugs without `$effect` synchronization loops.",
        "Use Svelte 5 function bindings (`bind:value={() => lPct, (v) => ...}`) on inputs so clamping, rounding, and slug sanitization happen synchronously during user input with zero `$effect` state syncing.",
        "Here is a Svelte 5.60.2 OKLCH Token Calibrator using function bindings (`bind:value={() => get, (v) => set}`).",
        [
            ("src/App.svelte", "svelte", """<script lang="ts">
  let tokenSlug = $state('accent-cobalt');
  let lightness = $state(0.54);
  let chroma = $state(0.16);
  let hue = $state(252);

  const clamp = (n: number, lo: number, hi: number): number => Math.min(hi, Math.max(lo, n));
  const cssValue = $derived(`oklch(${lightness.toFixed(2)} ${chroma.toFixed(3)} ${Math.round(hue)})`);
  const cssDecl = $derived(`--${tokenSlug}: ${cssValue};`);
</script>

<main class="calibrator">
  <p class="eyebrow">SVELTE 5.60 · FUNCTION BINDINGS</p>
  <h1>OKLCH Token Calibrator</h1>

  <div class="preview" style:background={cssValue}>
    <code>{cssDecl}</code>
  </div>

  <div class="controls">
    <label>
      <span>Token Slug (auto-kebab)</span>
      <input
        type="text"
        bind:value={
          () => tokenSlug,
          (next) => {
            tokenSlug = next.toLowerCase().replace(/[^a-z0-9-]+/g, '-').replace(/^-+/, '');
          }
        }
      />
    </label>

    <label>
      <span>Lightness (0.15–0.95): {lightness.toFixed(2)}</span>
      <input
        type="number"
        step="0.02"
        bind:value={
          () => lightness,
          (next) => {
            const parsed = Number(next);
            if (Number.isFinite(parsed)) lightness = clamp(parsed, 0.15, 0.95);
          }
        }
      />
    </label>

    <label>
      <span>Chroma (0.00–0.32): {chroma.toFixed(3)}</span>
      <input
        type="number"
        step="0.01"
        bind:value={
          () => chroma,
          (next) => {
            const parsed = Number(next);
            if (Number.isFinite(parsed)) chroma = clamp(parsed, 0, 0.32);
          }
        }
      />
    </label>

    <label>
      <span>Hue (0–360): {Math.round(hue)}°</span>
      <input
        type="number"
        step="5"
        bind:value={
          () => hue,
          (next) => {
            const parsed = Number(next);
            if (Number.isFinite(parsed)) hue = ((parsed % 360) + 360) % 360;
          }
        }
      />
    </label>
  </div>
</main>

<style>
  .calibrator {
    max-width: 40rem;
    margin: 0 auto;
    padding: clamp(1.5rem, 4vw, 3rem);
    color: oklch(0.2 0.015 250);
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
  }
  .eyebrow { margin: 0 0 0.3rem; font: 600 0.72rem/1 'JetBrains Mono', monospace; color: oklch(0.45 0.015 250); }
  h1 { margin: 0 0 1.25rem; font-size: clamp(1.6rem, 3vw, 2.2rem); }
  .preview { padding: 2.25rem 1.5rem; border-radius: 12px; margin-bottom: 1.5rem; color: oklch(0.99 0 0); text-shadow: 0 1px 2px oklch(0 0 0 / 0.45); font: 600 0.95rem/1.3 'JetBrains Mono', monospace; }
  .controls { display: grid; gap: 1rem; }
  label { display: grid; gap: 0.35rem; font-size: 0.88rem; font-weight: 600; }
  input { padding: 0.6rem 0.75rem; border: 1px solid oklch(0.82 0.015 250); border-radius: 6px; font: inherit; }
  input:focus-visible { outline: 2px solid oklch(0.2 0.02 250); outline-offset: 2px; }
</style>"""),
        ],
        eval_bucket="enterprise_editorial",
        sandbox_testable=True,
    ))

    # =========================================================================
    # 6. svelte/attachments: createAttachmentKey + fromAction + Attachment<T> + {@attach}
    # =========================================================================
    out.append(_ss_row(
        "v9_sv560_06_attachments_key_and_from_action",
        "Build a Svelte 5.60.2 Accessible Command Palette Trigger showcasing `svelte/attachments` (`createAttachmentKey`, `fromAction`, and `Attachment<HTMLButtonElement>`) plus `{@attach ...}`.",
        "Demonstrate all three official `svelte/attachments` APIs: a typed `Attachment<HTMLButtonElement>` factory for tooltip metadata, `fromAction(clickOutsideAction, () => open)` wrapping a legacy third-party action cleanly into `{@attach}`, and `[createAttachmentKey()]` for spreading programmatic attachment props onto a trigger button.",
        "Here is a Svelte 5.60.2 component using `createAttachmentKey`, `fromAction`, `Attachment<HTMLElement>`, and `{@attach}`.",
        [
            ("src/App.svelte", "svelte", """<script lang="ts">
  import { createAttachmentKey, fromAction, type Attachment } from 'svelte/attachments';

  let open = $state(false);
  let lastAction = $state('None');

  function clickOutsideAction(
    node: HTMLElement,
    active: boolean
  ): { update: (next: boolean) => void; destroy: () => void } {
    let enabled = active;
    const onPointerDown = (event: PointerEvent): void => {
      if (enabled && event.target instanceof Node && !node.contains(event.target)) {
        open = false;
      }
    };
    window.addEventListener('pointerdown', onPointerDown);
    return {
      update(next: boolean) {
        enabled = next;
      },
      destroy() {
        window.removeEventListener('pointerdown', onPointerDown);
      }
    };
  }

  function focusOnOpen(shouldFocus: boolean): Attachment<HTMLDivElement> {
    return (node) => {
      if (shouldFocus) node.focus();
    };
  }

  const triggerProps = {
    type: 'button' as const,
    class: 'trigger-btn',
    onclick: () => {
      open = !open;
    },
    [createAttachmentKey()]: (node: HTMLButtonElement) => {
      node.dataset.shortcut = 'K';
      return () => {
        delete node.dataset.shortcut;
      };
    }
  };
</script>

<main class="stage">
  <p class="eyebrow">SVELTE/ATTACHMENTS · CREATEATTACHMENTKEY + FROMACTION</p>
  <h1>Command Popover</h1>

  <div class="anchor" {@attach fromAction(clickOutsideAction, () => open)}>
    <button {...triggerProps} aria-expanded={open} aria-haspopup="menu">
      {open ? 'Close commands' : 'Open commands (K)'}
    </button>

    {#if open}
      <div class="menu" role="menu" tabindex="-1" {@attach focusOnOpen(open)}>
        {#each ['Export SVG Tokens', 'Inspect Contrast', 'Toggle Baseline Grid'] as cmd (cmd)}
          <button
            type="button"
            role="menuitem"
            class="menu-item"
            onclick={() => {
              lastAction = cmd;
              open = false;
            }}
          >
            {cmd}
          </button>
        {/each}
      </div>
    {/if}
  </div>

  <p class="status">Last command: <strong>{lastAction}</strong></p>
</main>

<style>
  .stage {
    min-height: 100svh;
    padding: clamp(1.5rem, 4vw, 3rem);
    color: oklch(0.2 0.015 260);
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
  }
  .eyebrow, .status { font: 600 0.78rem/1.3 'JetBrains Mono', monospace; color: oklch(0.45 0.015 260); }
  h1 { margin: 0.3rem 0 1.25rem; font-size: clamp(1.6rem, 3vw, 2.2rem); }
  .anchor { position: relative; display: inline-block; margin-bottom: 1.5rem; }
  .trigger-btn { padding: 0.65rem 1rem; border-radius: 8px; border: 1px solid oklch(0.22 0.02 260); background: oklch(0.22 0.02 260); color: oklch(1 0 0); font-weight: 600; cursor: pointer; }
  .trigger-btn:focus-visible, .menu-item:focus-visible { outline: 2px solid oklch(0.45 0.16 255); outline-offset: 2px; }
  .menu { position: absolute; top: calc(100% + 0.5rem); left: 0; min-width: 15rem; padding: 0.4rem; border-radius: 10px; border: 1px solid oklch(0.84 0.015 260); background: oklch(1 0 0); box-shadow: 0 14px 36px oklch(0.2 0.02 260 / 0.14); display: grid; gap: 0.25rem; }
  .menu-item { text-align: left; padding: 0.55rem 0.75rem; border: 0; border-radius: 6px; background: transparent; color: inherit; cursor: pointer; font: inherit; }
  .menu-item:hover { background: oklch(0.95 0.01 260); }
</style>"""),
        ],
        eval_bucket="enterprise_editorial",
        sandbox_testable=True,
    ))

    # =========================================================================
    # 7. svelte/events (on) + svelte/reactivity/window + MediaQuery
    # =========================================================================
    out.append(_ss_row(
        "v9_sv560_07_events_window_reactivity_media_query",
        "Build a Svelte 5.60.2 Responsive Viewport & Keystroke HUD using `on` from `svelte/events`, reactive window runes (`innerWidth`, `innerHeight`, `scrollY`, `devicePixelRatio`, `online`) from `svelte/reactivity/window`, and `MediaQuery` from `svelte/reactivity`.",
        "Use `svelte/reactivity/window` (`innerWidth.current`, `innerHeight.current`, `scrollY.current`, `devicePixelRatio.current`, `online.current`) and `new MediaQuery('(prefers-color-scheme: dark)')` + `new MediaQuery('(min-width: 900px)')` so viewport telemetry stays fine-grained without manual resize listeners. Register a global `keydown` listener cleanly via `on(window, 'keydown', ...)` from `svelte/events` returning its teardown inside `$effect`.",
        "Here is a Svelte 5.60.2 Responsive HUD using `svelte/events` (`on`), `svelte/reactivity/window`, and `MediaQuery`.",
        [
            ("src/App.svelte", "svelte", """<script lang="ts">
  import { on } from 'svelte/events';
  import { MediaQuery } from 'svelte/reactivity';
  import { devicePixelRatio, innerHeight, innerWidth, online, scrollY } from 'svelte/reactivity/window';

  const prefersDark = new MediaQuery('(prefers-color-scheme: dark)');
  const wideLayout = new MediaQuery('(min-width: 900px)');
  let lastKey = $state('Press any key');

  $effect(() => {
    return on(window, 'keydown', (event) => {
      lastKey = `${event.key} (${event.code})`;
    });
  });
</script>

<main class={['hud', prefersDark.current && 'is-dark']}>
  <p class="eyebrow">SVELTE/REACTIVITY/WINDOW + MEDIAQUERY + SVELTE/EVENTS</p>
  <h1>Viewport Telemetry HUD</h1>

  <dl class={['grid', wideLayout.current && 'is-wide']}>
    <div><dt>Viewport</dt><dd>{innerWidth.current ?? 0} × {innerHeight.current ?? 0} px</dd></div>
    <div><dt>Scroll Y</dt><dd>{Math.round(scrollY.current ?? 0)} px</dd></div>
    <div><dt>DPR</dt><dd>{(devicePixelRatio.current ?? 1).toFixed(2)}×</dd></div>
    <div><dt>Network</dt><dd>{online.current ? 'Online' : 'Offline'}</dd></div>
    <div><dt>Color Scheme</dt><dd>{prefersDark.current ? 'Dark' : 'Light'}</dd></div>
    <div><dt>Last Key</dt><dd>{lastKey}</dd></div>
  </dl>
</main>

<style>
  .hud {
    --bg: oklch(0.97 0.006 235);
    --card: oklch(1 0 0);
    --ink: oklch(0.2 0.015 240);
    --muted: oklch(0.45 0.015 240);
    --line: oklch(0.85 0.012 240);
    min-height: 120svh;
    padding: clamp(1.5rem, 3vw, 3rem);
    background: var(--bg);
    color: var(--ink);
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
  }
  .hud.is-dark {
    --bg: oklch(0.16 0.012 250);
    --card: oklch(0.21 0.014 250);
    --ink: oklch(0.95 0.008 240);
    --muted: oklch(0.75 0.015 240);
    --line: oklch(0.32 0.018 250);
  }
  .eyebrow { margin: 0 0 0.35rem; font: 600 0.72rem/1 'JetBrains Mono', monospace; color: var(--muted); }
  h1 { margin: 0 0 1.4rem; font-size: clamp(1.6rem, 3vw, 2.3rem); }
  .grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.9rem; margin: 0; }
  .grid.is-wide { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .grid div { padding: 1rem 1.15rem; border-radius: 10px; border: 1px solid var(--line); background: var(--card); }
  dt { font-size: 0.78rem; color: var(--muted); margin-bottom: 0.3rem; }
  dd { margin: 0; font: 600 0.98rem/1.2 'JetBrains Mono', monospace; font-variant-numeric: tabular-nums; }
</style>"""),
        ],
        eval_bucket="enterprise_editorial",
        sandbox_testable=True,
    ))

    # =========================================================================
    # 8. createSubscriber + $effect.tracking() (Lazy External Clock/Meter)
    # =========================================================================
    out.append(_ss_row(
        "v9_sv560_08_create_subscriber_and_tracking",
        "Build a Svelte 5.60.2 Lazy BroadcastChannel & Clock Bridge using `createSubscriber` from `svelte/reactivity` and `$effect.tracking()` so external subscriptions start only while actively tracked and stop automatically when unread.",
        "Wrap a `setInterval` ticker in `createSubscriber((update) => { ... return () => clearInterval(id); })` inside a `.svelte.ts` class so the timer runs ONLY while a template or `$effect` reads `.now` (verified via `$effect.tracking()`). Toggling visibility unsubscribes deterministically with zero leaks.",
        "Here is a Svelte 5.60.2 lazy subscription bridge using `createSubscriber` and `$effect.tracking()`.",
        [
            ("src/lib/lazy-clock.svelte.ts", "ts", """import { createSubscriber } from 'svelte/reactivity';

export class LazyClock {
  #subscribe: () => void;
  #intervalMs: number;
  activeListeners = $state(0);

  constructor(intervalMs = 1000) {
    this.#intervalMs = intervalMs;
    this.#subscribe = createSubscriber((update) => {
      this.activeListeners += 1;
      const timer = setInterval(update, this.#intervalMs);
      return () => {
        clearInterval(timer);
        this.activeListeners = Math.max(0, this.activeListeners - 1);
      };
    });
  }

  get isoNow(): string {
    this.#subscribe();
    return new Date().toISOString().slice(11, 19);
  }
}"""),
            ("src/App.svelte", "svelte", """<script lang="ts">
  import { LazyClock } from './lib/lazy-clock.svelte.ts';

  const clock = new LazyClock(1000);
  let showClock = $state(true);
  const setupTracking = $effect.tracking();
</script>

<main class="bridge">
  <p class="eyebrow">SVELTE/REACTIVITY · CREATESUBSCRIBER + $EFFECT.TRACKING</p>
  <h1>Lazy External Subscription</h1>

  <button type="button" onclick={() => (showClock = !showClock)}>
    {showClock ? 'Hide clock (unsubscribe)' : 'Show clock (subscribe)'}
  </button>

  <div class="card">
    {#if showClock}
      <p class="time">{clock.isoNow} UTC</p>
    {:else}
      <p class="paused">Clock unmounted — timer stopped automatically.</p>
    {/if}
    <p class="meta">
      Active external subscriptions: <strong>{clock.activeListeners}</strong> · Setup tracking:
      <code>{String(setupTracking)}</code> · Template tracking: <code>{String($effect.tracking())}</code>
    </p>
  </div>
</main>

<style>
  .bridge {
    max-width: 40rem;
    margin: 0 auto;
    padding: clamp(1.5rem, 4vw, 3rem);
    color: oklch(0.2 0.015 245);
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
  }
  .eyebrow, .meta { font: 600 0.78rem/1.4 'JetBrains Mono', monospace; color: oklch(0.45 0.015 245); }
  h1 { margin: 0.3rem 0 1.1rem; font-size: clamp(1.6rem, 3vw, 2.2rem); }
  button { padding: 0.6rem 1rem; border-radius: 6px; border: 1px solid oklch(0.22 0.015 245); background: oklch(0.22 0.015 245); color: oklch(1 0 0); font-weight: 600; cursor: pointer; margin-bottom: 1rem; }
  button:focus-visible { outline: 2px solid oklch(0.45 0.16 250); outline-offset: 2px; }
  .card { padding: 1.25rem; border: 1px solid oklch(0.85 0.012 245); border-radius: 10px; background: oklch(1 0 0); }
  .time { margin: 0 0 0.65rem; font: 700 2rem/1 'JetBrains Mono', monospace; font-variant-numeric: tabular-nums; }
  .paused { margin: 0 0 0.65rem; color: oklch(0.46 0.015 245); }
</style>"""),
        ],
        eval_bucket="enterprise_editorial",
        sandbox_testable=True,
    ))

    # =========================================================================
    # 9. SvelteSet + SvelteMap + SvelteURL + $state.raw + $state.snapshot + $derived.by
    # =========================================================================
    out.append(_ss_row(
        "v9_sv560_09_reactive_collections_raw_snapshot",
        "Build a Svelte 5.60.2 Botanical Seed Index Workbench using `SvelteSet`, `SvelteMap`, and `SvelteURL` from `svelte/reactivity`, `$state.raw` for the large immutable catalog array, `$derived.by` for multi-criteria filtering, and `$state.snapshot` for JSON export.",
        "Store the immutable catalog array in `$state.raw(...)` per Svelte 5 best practices so large payloads avoid deep proxy overhead. Track active tag filters in `new SvelteSet<string>()`, per-item operator notes in `new SvelteMap<string, string>()`, and shareable query state in `new SvelteURL('https://seeds.example/catalog')`. Compute filtered rows via `$derived.by` and serialize cleanly with `$state.snapshot`.",
        "Here is a Svelte 5.60.2 workbench combining `SvelteSet`, `SvelteMap`, `SvelteURL`, `$state.raw`, `$derived.by`, and `$state.snapshot`.",
        [
            ("src/App.svelte", "svelte", """<script lang="ts">
  import { SvelteMap, SvelteSet, SvelteURL } from 'svelte/reactivity';

  interface SeedLot {
    code: string;
    species: string;
    traits: string[];
    viabilityPct: number;
  }

  let catalog = $state.raw<SeedLot[]>([
    { code: 'SD-01', species: 'Secale cereale', traits: ['frost', 'dryland'], viabilityPct: 96 },
    { code: 'SD-02', species: 'Hordeum vulgare', traits: ['saline', 'dryland'], viabilityPct: 91 },
    { code: 'SD-03', species: 'Avena sativa', traits: ['frost', 'short-season'], viabilityPct: 94 }
  ]);

  const activeTraits = new SvelteSet<string>();
  const notes = new SvelteMap<string, string>([['SD-01', 'Cold vault rack B4']]);
  const shareUrl = new SvelteURL('https://seeds.example/catalog');
  let exportedJson = $state('');

  const filtered = $derived.by(() => {
    if (activeTraits.size === 0) return catalog;
    return catalog.filter((lot) => [...activeTraits].every((t) => lot.traits.includes(t)));
  });

  function toggleTrait(trait: string): void {
    if (activeTraits.has(trait)) activeTraits.delete(trait);
    else activeTraits.add(trait);
    if (activeTraits.size === 0) shareUrl.searchParams.delete('traits');
    else shareUrl.searchParams.set('traits', [...activeTraits].join(','));
  }

  function exportSnapshot(): void {
    const payload = {
      url: shareUrl.href,
      lots: $state.snapshot(filtered),
      notes: Object.fromEntries(notes.entries())
    };
    exportedJson = JSON.stringify(payload, null, 2);
  }
</script>

<main class="vault">
  <p class="eyebrow">SVELTESET + SVELTEMAP + SVELTEURL + $STATE.RAW + $STATE.SNAPSHOT</p>
  <h1>Nordic Seed Vault Index</h1>

  <div class="traits" role="group" aria-label="Trait filters">
    {#each ['frost', 'dryland', 'saline', 'short-season'] as trait (trait)}
      <button
        type="button"
        class={['chip', activeTraits.has(trait) && 'is-on']}
        onclick={() => toggleTrait(trait)}
      >
        {trait}
      </button>
    {/each}
    <button type="button" class="chip" onclick={exportSnapshot}>Export snapshot</button>
  </div>

  <p class="url-bar">Shareable URL: <code>{shareUrl.href}</code></p>

  <ul class="lots">
    {#each filtered as lot (lot.code)}
      <li class="lot">
        <div>
          <strong>{lot.code} · {lot.species}</strong>
          <p class="meta">Viability {lot.viabilityPct}% · {lot.traits.join(', ')}</p>
        </div>
        <input
          aria-label="Note for {lot.code}"
          value={notes.get(lot.code) ?? ''}
          oninput={(e) => notes.set(lot.code, e.currentTarget.value)}
          placeholder="Add storage note…"
        />
      </li>
    {/each}
  </ul>

  {#if exportedJson}
    <pre class="json-out">{exportedJson}</pre>
  {/if}
</main>

<style>
  .vault {
    max-width: 52rem;
    margin: 0 auto;
    padding: clamp(1.5rem, 3vw, 3rem);
    color: oklch(0.2 0.015 130);
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
  }
  .eyebrow, .meta, .url-bar { font: 600 0.78rem/1.4 'JetBrains Mono', monospace; color: oklch(0.45 0.015 130); }
  h1 { margin: 0.25rem 0 1rem; font-size: clamp(1.6rem, 3vw, 2.2rem); }
  .traits { display: flex; flex-wrap: wrap; gap: 0.45rem; margin-bottom: 0.9rem; }
  .chip { padding: 0.45rem 0.85rem; border-radius: 999px; border: 1px solid oklch(0.82 0.015 130); background: oklch(1 0 0); color: inherit; cursor: pointer; font-size: 0.85rem; }
  .chip.is-on { background: oklch(0.22 0.02 130); color: oklch(1 0 0); border-color: oklch(0.22 0.02 130); }
  .chip:focus-visible, input:focus-visible { outline: 2px solid oklch(0.22 0.02 130); outline-offset: 2px; }
  .lots { list-style: none; padding: 0; margin: 1rem 0; display: grid; gap: 0.75rem; }
  .lot { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 1rem; padding: 1rem; border: 1px solid oklch(0.85 0.012 130); border-radius: 10px; background: oklch(1 0 0); }
  input { padding: 0.5rem 0.7rem; border: 1px solid oklch(0.82 0.012 130); border-radius: 6px; font: inherit; min-width: 14rem; }
  .json-out { padding: 1rem; border-radius: 10px; background: oklch(0.17 0.012 250); color: oklch(0.93 0.01 240); overflow-x: auto; font: 500 0.8rem/1.45 'JetBrains Mono', monospace; }
</style>"""),
        ],
        eval_bucket="enterprise_editorial",
        sandbox_testable=True,
    ))

    # =========================================================================
    # 10. $effect.pre + $effect.root + $inspect.trace (Scroll-Anchored Transcript)
    # =========================================================================
    out.append(_ss_row(
        "v9_sv560_10_effect_pre_root_and_inspect_trace",
        "Build a Svelte 5.60.2 Live Courtroom Transcript Reader using `$effect.pre` to measure scroll position before DOM mutations for autoscroll anchoring, `$effect.root` for a manually controlled diagnostic effect scope with deterministic `destroy()`, and `$inspect.trace` for dependency debugging.",
        "Use `$effect.pre` to check whether the reader is pinned to the bottom BEFORE Svelte updates the DOM, then `tick()` to snap smoothly only when pinned. Manage an optional detached audit effect via `$effect.root(() => { ... })` that can be started and torn down cleanly via its returned `destroy()` function, and call `$inspect.trace('transcript-autoscroll')`.",
        "Here is a Svelte 5.60.2 Transcript Reader using `$effect.pre`, `$effect.root`, and `$inspect.trace`.",
        [
            ("src/App.svelte", "svelte", """<script lang="ts">
  import { tick } from 'svelte';

  let entries = $state<string[]>([
    '09:00 · Session convened in Chamber 02.',
    '09:04 · Structural timber core exhibit entered as EX-14.'
  ]);
  let feedEl = $state<HTMLDivElement | null>(null);
  let rootActive = $state(false);
  let rootTickCount = $state(0);
  let stopRoot: (() => void) | null = null;

  $effect.pre(() => {
    $inspect.trace('transcript-autoscroll');
    const count = entries.length;
    if (!feedEl || count === 0) return;
    const pinnedBottom = feedEl.offsetHeight + feedEl.scrollTop > feedEl.scrollHeight - 24;
    if (pinnedBottom) {
      void tick().then(() => {
        if (feedEl) feedEl.scrollTop = feedEl.scrollHeight;
      });
    }
  });

  function toggleManualRoot(): void {
    if (stopRoot) {
      stopRoot();
      stopRoot = null;
      rootActive = false;
      return;
    }
    rootActive = true;
    stopRoot = $effect.root(() => {
      $effect(() => {
        rootTickCount = entries.length;
      });
      return () => {
        rootActive = false;
      };
    });
  }

  $effect(() => {
    return () => {
      stopRoot?.();
    };
  });

  function appendLine(): void {
    const n = entries.length + 1;
    entries = [...entries, `09:${String(n * 3).padStart(2, '0')} · Witness confirmed gauge reading #${n}.`];
  }
</script>

<main class="reader">
  <p class="eyebrow">SVELTE 5.60 · $EFFECT.PRE + $EFFECT.ROOT + $INSPECT.TRACE</p>
  <h1>Transcript Stream</h1>

  <div class="bar">
    <button type="button" onclick={appendLine}>Append line</button>
    <button type="button" onclick={toggleManualRoot}>
      {rootActive ? 'Destroy $effect.root' : 'Start $effect.root'}
    </button>
    <span class="meta">Root observed count: {rootTickCount}</span>
  </div>

  <div class="feed" bind:this={feedEl} role="log" aria-live="polite">
    {#each entries as line, i (`${i}-${line}`)}
      <p>{line}</p>
    {/each}
  </div>
</main>

<style>
  .reader {
    max-width: 44rem;
    margin: 0 auto;
    padding: clamp(1.5rem, 3vw, 3rem);
    color: oklch(0.2 0.015 240);
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
  }
  .eyebrow, .meta { font: 600 0.78rem/1.3 'JetBrains Mono', monospace; color: oklch(0.45 0.015 240); }
  h1 { margin: 0.25rem 0 1rem; font-size: clamp(1.6rem, 3vw, 2.2rem); }
  .bar { display: flex; flex-wrap: wrap; align-items: center; gap: 0.65rem; margin-bottom: 1rem; }
  button { padding: 0.55rem 0.9rem; border-radius: 6px; border: 1px solid oklch(0.22 0.015 240); background: oklch(0.22 0.015 240); color: oklch(1 0 0); cursor: pointer; font-weight: 600; }
  button:focus-visible { outline: 2px solid oklch(0.45 0.16 250); outline-offset: 2px; }
  .feed { height: 14rem; overflow-y: auto; padding: 1rem; border: 1px solid oklch(0.84 0.012 240); border-radius: 10px; background: oklch(1 0 0); }
  .feed p { margin: 0 0 0.65rem; font: 500 0.88rem/1.45 'JetBrains Mono', monospace; }
</style>"""),
        ],
        eval_bucket="enterprise_editorial",
        sandbox_testable=True,
    ))

    # =========================================================================
    # 11. svelte/motion: Spring + Tween + prefersReducedMotion (Class-based Svelte 5 API)
    # =========================================================================
    out.append(_ss_row(
        "v9_sv560_11_svelte_motion_spring_tween_reduced",
        "Build a Svelte 5.60.2 Precision Acoustic Fader Panel using the Svelte 5 class-based `Spring`, `Tween`, and `prefersReducedMotion` APIs from `svelte/motion` (with cubicOut easing from `svelte/easing`), snapping instantly when `prefersReducedMotion.current` is true.",
        "Use `new Spring(0.5, { stiffness: 0.14, damping: 0.42 })` and `new Tween(0, { duration: () => (prefersReducedMotion.current ? 0 : 280), easing: cubicOut })` from `svelte/motion` so physics motion automatically honors `prefersReducedMotion.current` with zero manual RAF loops.",
        "Here is a Svelte 5.60.2 Acoustic Fader Panel using `Spring`, `Tween`, and `prefersReducedMotion` from `svelte/motion`.",
        [
            ("src/App.svelte", "svelte", """<script lang="ts">
  import { cubicOut } from 'svelte/easing';
  import { prefersReducedMotion, Spring, Tween } from 'svelte/motion';

  const gainSpring = new Spring(0.62, { stiffness: 0.14, damping: 0.45 });
  const meterTween = new Tween(62, {
    duration: () => (prefersReducedMotion.current ? 0 : 260),
    easing: cubicOut
  });

  function setPreset(level: number): void {
    void gainSpring.set(level, { instant: prefersReducedMotion.current });
    void meterTween.set(Math.round(level * 100));
  }
</script>

<main class="fader-panel">
  <p class="eyebrow">SVELTE/MOTION · SPRING + TWEEN + PREFERSREDUCEDMOTION</p>
  <h1>Mastering Bus Fader</h1>

  <div class="meter-track" aria-hidden="true">
    <div class="meter-fill" style:transform={`scaleX(${gainSpring.current})`}></div>
  </div>

  <p class="readout">
    Spring position: <strong>{(gainSpring.current * 100).toFixed(1)}%</strong> · Meter:
    <strong>{Math.round(meterTween.current)} dBFS</strong> · Reduced motion:
    <code>{String(prefersReducedMotion.current)}</code>
  </p>

  <div class="presets">
    {#each [0.15, 0.45, 0.72, 0.94] as lvl (lvl)}
      <button type="button" onclick={() => setPreset(lvl)}>{Math.round(lvl * 100)}%</button>
    {/each}
  </div>
</main>

<style>
  .fader-panel {
    --bg: oklch(0.17 0.012 260);
    --ink: oklch(0.95 0.008 250);
    --muted: oklch(0.75 0.015 250);
    --accent: oklch(0.76 0.14 175);
    min-height: 100svh;
    padding: clamp(1.5rem, 4vw, 3rem);
    background: var(--bg);
    color: var(--ink);
    font-family: 'Space Grotesk', system-ui, sans-serif;
  }
  .eyebrow, .readout { font: 500 0.8rem/1.4 'JetBrains Mono', monospace; color: var(--muted); }
  h1 { margin: 0.3rem 0 1.4rem; font-size: clamp(1.8rem, 3.5vw, 2.5rem); }
  .meter-track { height: 1.4rem; border-radius: 999px; background: oklch(0.26 0.015 260); overflow: hidden; margin-bottom: 1rem; }
  .meter-fill { height: 100%; transform-origin: left center; background: var(--accent); }
  .presets { display: flex; flex-wrap: wrap; gap: 0.6rem; margin-top: 1.25rem; }
  button { padding: 0.55rem 1rem; border-radius: 6px; border: 1px solid oklch(0.36 0.02 260); background: oklch(0.23 0.015 260); color: var(--ink); font: 600 0.88rem/1 'JetBrains Mono', monospace; cursor: pointer; }
  button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
</style>"""),
        ],
        eval_bucket="motion_webgl",
        sandbox_testable=True,
    ))

    # =========================================================================
    # 12. <script module> exported {#snippet} + Recursive Self-Import + Dynamic Component + Nested <style> + :global { ... }
    # =========================================================================
    out.append(_ss_row(
        "v9_sv560_12_module_snippet_recursive_and_nested_style",
        "Build a Svelte 5.60.2 Document Outline Explorer showcasing a `<script module>` exported `{#snippet}` badge, recursive self-import (`import OutlineNode from './OutlineNode.svelte'`), dynamic component rendering (`<ActiveInspector />`), `:global { ... }` nesting, and clsx array/object `class` attributes.",
        "Export a pure `{#snippet}` from `<script module>` for shared badge markup, render nested outline trees by self-importing `OutlineNode.svelte` directly (no legacy `<svelte:self>`), render the active inspector tab with `<ActiveInspector />` (no legacy `<svelte:component>`), and style child markup via `:global { ... }`.",
        "Here is a Svelte 5.60.2 Outline Explorer using module-exported snippets, recursive self-import, dynamic components, and `:global { ... }`.",
        [
            ("src/lib/OutlineNode.svelte", "svelte", """<script module lang="ts">
  export { levelBadge };
</script>

<script lang="ts">
  import OutlineNode from './OutlineNode.svelte';

  export interface HeadingNode {
    id: string;
    title: string;
    depth: number;
    children?: HeadingNode[];
  }

  interface Props {
    node: HeadingNode;
    activeId: string;
    onselect: (id: string) => void;
  }

  let { node, activeId, onselect }: Props = $props();
</script>

{#snippet levelBadge(depth: number)}
  <span class="depth-tag">H{depth}</span>
{/snippet}

<li class="node-item">
  <button
    type="button"
    class={['node-btn', activeId === node.id && 'is-active', { 'is-root': node.depth === 1 }]}
    onclick={() => onselect(node.id)}
  >
    {@render levelBadge(node.depth)}
    <span>{node.title}</span>
  </button>

  {#if node.children && node.children.length > 0}
    <ul class="sub-list">
      {#each node.children as child (child.id)}
        <OutlineNode node={child} {activeId} {onselect} />
      {/each}
    </ul>
  {/if}
</li>

<style>
  .node-item { list-style: none; margin: 0.25rem 0; }
  .node-btn { display: inline-flex; align-items: center; gap: 0.5rem; padding: 0.35rem 0.6rem; border: 1px solid transparent; border-radius: 6px; background: transparent; color: inherit; cursor: pointer; font: inherit; }
  .node-btn.is-active { background: oklch(0.2 0.02 250); color: oklch(1 0 0); }
  .node-btn.is-root { font-weight: 700; }
  .node-btn:focus-visible { outline: 2px solid oklch(0.45 0.16 250); outline-offset: 2px; }
  .depth-tag { font: 600 0.7rem/1 'JetBrains Mono', monospace; padding: 0.18rem 0.4rem; border-radius: 4px; background: oklch(0.9 0.015 250); color: oklch(0.25 0.02 250); }
  .sub-list { margin: 0.2rem 0 0.2rem 1.25rem; padding: 0; border-left: 1px solid oklch(0.84 0.015 250); padding-left: 0.75rem; }
</style>"""),
            ("src/lib/WordCountPanel.svelte", "svelte", """<script lang="ts">
  interface Props { sectionId: string; }
  let { sectionId }: Props = $props();
</script>
<p class="panel-copy">Inspecting word density for section <code>{sectionId}</code>.</p>"""),
            ("src/lib/HeadingAuditPanel.svelte", "svelte", """<script lang="ts">
  interface Props { sectionId: string; }
  let { sectionId }: Props = $props();
</script>
<p class="panel-copy">Heading hierarchy verified clean for section <code>{sectionId}</code>.</p>"""),
            ("src/App.svelte", "svelte", """<script lang="ts">
  import HeadingAuditPanel from './lib/HeadingAuditPanel.svelte';
  import OutlineNode, { levelBadge, type HeadingNode } from './lib/OutlineNode.svelte';
  import WordCountPanel from './lib/WordCountPanel.svelte';

  const tree: HeadingNode = {
    id: 'sec-1',
    title: 'Structural Grid',
    depth: 1,
    children: [
      { id: 'sec-1-1', title: 'OKLCH Surface Scale', depth: 2 },
      { id: 'sec-1-2', title: 'Container Breakpoints', depth: 2 }
    ]
  };

  let activeId = $state('sec-1');
  let mode = $state<'words' | 'audit'>('audit');
  const ActivePanel = $derived(mode === 'words' ? WordCountPanel : HeadingAuditPanel);
</script>

<main class="explorer">
  <header class="head">
    <h1>Outline Explorer {@render levelBadge(1)}</h1>
    <div class="tabs">
      <button type="button" class={['tab', mode === 'audit' && 'is-on']} onclick={() => (mode = 'audit')}>Audit</button>
      <button type="button" class={['tab', mode === 'words' && 'is-on']} onclick={() => (mode = 'words')}>Density</button>
    </div>
  </header>

  <ul class="root-list">
    <OutlineNode node={tree} {activeId} onselect={(id) => (activeId = id)} />
  </ul>

  <section class="inspector">
    <ActivePanel sectionId={activeId} />
  </section>
</main>

<style>
  .explorer {
    max-width: 46rem;
    margin: 0 auto;
    padding: clamp(1.5rem, 3vw, 3rem);
    color: oklch(0.2 0.015 250);
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
  }
  .head { display: flex; justify-content: space-between; align-items: center; gap: 1rem; margin-bottom: 1.25rem; }
  h1 { margin: 0; font-size: 1.75rem; display: flex; align-items: center; gap: 0.6rem; }
  .tabs { display: flex; gap: 0.45rem; }
  .tab { padding: 0.45rem 0.85rem; border-radius: 6px; border: 1px solid oklch(0.82 0.015 250); background: oklch(1 0 0); color: inherit; cursor: pointer; }
  .tab.is-on { background: oklch(0.2 0.02 250); color: oklch(1 0 0); }
  .root-list { margin: 0 0 1.25rem; padding: 0; }
  .inspector { padding: 1rem 1.2rem; border-radius: 10px; border: 1px solid oklch(0.84 0.015 250); background: oklch(1 0 0); }
  .inspector :global {
    .panel-copy { margin: 0; font-size: 0.92rem; }
  }
</style>"""),
        ],
        eval_bucket="enterprise_editorial",
        sandbox_testable=True,
    ))

    # =========================================================================
    # 13–16. `forge-acp` Agentic Trajectories (Plan Mode + Surgical Handoffs)
    # =========================================================================
    out.append(({
        "id": "v9_sv560_plan_13_typed_context_and_attachments",
        "source": "v9_netnew_svelte560_official",
        "eval_bucket": "enterprise_editorial",
        "interaction_mode": "plan_mode_readonly",
        "mode": "think",
        "tools": PLAN_TOOLS,
        "messages": [
            {"role": "system", "content": build_forge_acp_system_prompt("/workspace/design-kit", "src/lib/theme.svelte.ts\nsrc/lib/Tooltip.svelte\nsrc/App.svelte")},
            {"role": "user", "content": "Inspect the project and propose a plan to modernize context sharing to `createContext<T>()` and element tooltips to `{@attach ...}` + `createAttachmentKey()`."},
            {
                "role": "assistant",
                "reasoning_content": "Read `src/lib/theme.svelte.ts` and `src/lib/Tooltip.svelte` first so the plan matches the real component interfaces.",
                "content": "",
                "tool_calls": [
                    make_tool_call("sp13_1", "read_file", {"path": "src/lib/theme.svelte.ts"}),
                    make_tool_call("sp13_2", "read_file", {"path": "src/lib/Tooltip.svelte"}),
                ],
            },
            {"role": "tool", "tool_call_id": "sp13_1", "name": "read_file", "content": "1 | export class ThemeState { accent = $state('oklch(0.46 0.15 250)'); }"},
            {"role": "tool", "tool_call_id": "sp13_2", "name": "read_file", "content": "1 | <script lang=\"ts\">\n2 |   let { label }: { label: string } = $props();\n3 | </script>\n4 | <span class=\"tip\">{label}</span>"},
            {
                "role": "assistant",
                "reasoning_content": "Both files are clean Svelte 5 modules. Call `propose_plan` with concise bullets covering `createContext<ThemeState>()`, typed `Attachment<HTMLElement>` + `createAttachmentKey()`, and `svelte-check --tsgo` verification.",
                "content": "",
                "tool_calls": [
                    make_tool_call("sp13_3", "propose_plan", {
                        "title": "Adopt createContext and Typed Attachments",
                        "summary": "- Export `[getTheme, setTheme] = createContext<ThemeState>()` in `src/lib/theme.svelte.ts`.\n- Build a typed `Attachment<HTMLElement>` tooltip factory using `createAttachmentKey()` for spreadable triggers.\n- Verify zero warnings via `pnpm run check && pnpm run lint && pnpm run build`.",
                        "steps": [
                            {"content": "Export [getTheme, setTheme] = createContext<ThemeState>() in src/lib/theme.svelte.ts", "priority": "high", "status": "pending"},
                            {"content": "Add typed tooltip Attachment factory and createAttachmentKey helper in src/lib/Tooltip.svelte", "priority": "high", "status": "pending"},
                            {"content": "Run pnpm run check && pnpm run lint && pnpm run build", "priority": "medium", "status": "pending"},
                        ],
                    })
                ],
            },
            {"role": "tool", "tool_call_id": "sp13_3", "name": "propose_plan", "content": "Plan presented to user for approval."},
            {
                "role": "assistant",
                "reasoning_content": "Plan is submitted; wait for user approval before editing.",
                "content": "Proposed the `createContext<ThemeState>()` and `svelte/attachments` modernization plan based on `src/lib/theme.svelte.ts` and `src/lib/Tooltip.svelte`. Approve to proceed.",
            },
        ],
    }, False))

    out.append(({
        "id": "v9_sv560_handoff_14_replace_effect_sync_with_derived_and_fn_binding",
        "source": "v9_netnew_svelte560_official",
        "eval_bucket": "enterprise_editorial",
        "interaction_mode": "agentic_tool_loop",
        "mode": "think",
        "tools": CODE_TOOLS,
        "messages": [
            {"role": "system", "content": build_forge_acp_system_prompt("/workspace/pricing-calc", "src/App.svelte\npackage.json")},
            {"role": "user", "content": "Another agent left an `$effect` mutating derived state and clamping seat counts in `src/App.svelte`. Refactor it surgically to Svelte 5.60.2 best practices (`$derived` + `bind:value` function binding) and run checks."},
            {
                "role": "assistant",
                "reasoning_content": "Read `src/App.svelte` before making any edits.",
                "content": "",
                "tool_calls": [make_tool_call("sh14_1", "read_file", {"path": "src/App.svelte"})],
            },
            {
                "role": "tool",
                "tool_call_id": "sh14_1",
                "name": "read_file",
                "content": "1 | <script lang=\"ts\">\n2 |   let seats = $state(5);\n3 |   let annualTotal = $state(0);\n4 |   $effect(() => {\n5 |     if (seats < 1) seats = 1;\n6 |     if (seats > 500) seats = 500;\n7 |     annualTotal = seats * 240;\n8 |   });\n9 | </script>\n10 | <main>\n11 |   <input type=\"number\" bind:value={seats} />\n12 |   <p>Annual total: ${annualTotal}</p>\n13 | </main>",
            },
            {
                "role": "assistant",
                "reasoning_content": "Per official Svelte 5 best practices, never use `$effect` to compute derived values or clamp user input. Replace `annualTotal` with `$derived(seats * 240)` and clamp `seats` synchronously inside a function binding `bind:value={() => seats, (next) => ...}`.",
                "content": "",
                "tool_calls": [
                    make_tool_call("sh14_2", "edit_file", {
                        "path": "src/App.svelte",
                        "search": """<script lang="ts">
  let seats = $state(5);
  let annualTotal = $state(0);
  $effect(() => {
    if (seats < 1) seats = 1;
    if (seats > 500) seats = 500;
    annualTotal = seats * 240;
  });
</script>
<main>
  <input type="number" bind:value={seats} />
  <p>Annual total: ${annualTotal}</p>
</main>""",
                        "replace": """<script lang="ts">
  let seats = $state(5);
  const annualTotal = $derived(seats * 240);
</script>
<main>
  <input
    type="number"
    min="1"
    max="500"
    aria-label="Seat count"
    bind:value={
      () => seats,
      (next) => {
        const parsed = Math.round(Number(next));
        if (Number.isFinite(parsed)) seats = Math.min(500, Math.max(1, parsed));
      }
    }
  />
  <p>Annual total: ${annualTotal.toLocaleString()}</p>
</main>""",
                    })
                ],
            },
            {"role": "tool", "tool_call_id": "sh14_2", "name": "edit_file", "content": "Edited src/App.svelte (1 replacement)."},
            {
                "role": "assistant",
                "reasoning_content": "Run `pnpm run check && pnpm run lint && pnpm run build` to verify zero diagnostics.",
                "content": "",
                "tool_calls": [make_tool_call("sh14_3", "run_command", {"command": "pnpm run check && pnpm run lint && pnpm run build", "timeout_secs": 120})],
            },
            {"role": "tool", "tool_call_id": "sh14_3", "name": "run_command", "content": "svelte-check found 0 errors and 0 warnings\nFound 0 warnings and 0 errors.\n✓ built in 144ms"},
            {
                "role": "assistant",
                "reasoning_content": "All checks passed cleanly. Summarize the surgical refactor.",
                "content": "Removed the `$effect` state-sync loop in `src/App.svelte`: `annualTotal` now uses `$derived(seats * 240)` and seat bounds (`1–500`) are enforced synchronously via a Svelte 5 `bind:value` function binding. `pnpm run check && pnpm run lint && pnpm run build` passed with 0 errors and 0 warnings.",
            },
        ],
    }, False))

    out.append(({
        "id": "v9_sv560_handoff_15_window_reactivity_and_prefers_reduced",
        "source": "v9_netnew_svelte560_official",
        "eval_bucket": "motion_webgl",
        "interaction_mode": "agentic_tool_loop",
        "mode": "think",
        "tools": CODE_TOOLS,
        "messages": [
            {"role": "system", "content": build_forge_acp_system_prompt("/workspace/scroll-rail", "src/lib/ScrollIndicator.svelte\npackage.json")},
            {"role": "user", "content": "Simplify `src/lib/ScrollIndicator.svelte` to use `scrollY`/`innerHeight` from `svelte/reactivity/window` and `Spring`/`prefersReducedMotion` from `svelte/motion` instead of manual window listeners."},
            {
                "role": "assistant",
                "reasoning_content": "Read `src/lib/ScrollIndicator.svelte` first.",
                "content": "",
                "tool_calls": [make_tool_call("sh15_1", "read_file", {"path": "src/lib/ScrollIndicator.svelte"})],
            },
            {
                "role": "tool",
                "tool_call_id": "sh15_1",
                "name": "read_file",
                "content": "1 | <script lang=\"ts\">\n2 |   let pct = $state(0);\n3 |   $effect(() => {\n4 |     const onScroll = () => {\n5 |       pct = Math.min(1, window.scrollY / Math.max(1, window.innerHeight));\n6 |     };\n7 |     window.addEventListener('scroll', onScroll, { passive: true });\n8 |     return () => window.removeEventListener('scroll', onScroll);\n9 |   });\n10 | </script>\n11 | <div class=\"rail\" style:transform={`scaleX(${pct})`}></div>",
            },
            {
                "role": "assistant",
                "reasoning_content": "Replace the manual `scroll` listener with reactive `scrollY.current` and `innerHeight.current` from `svelte/reactivity/window`, smoothed via `new Spring(0)` and `prefersReducedMotion.current` from `svelte/motion`.",
                "content": "",
                "tool_calls": [
                    make_tool_call("sh15_2", "edit_file", {
                        "path": "src/lib/ScrollIndicator.svelte",
                        "search": """<script lang="ts">
  let pct = $state(0);
  $effect(() => {
    const onScroll = () => {
      pct = Math.min(1, window.scrollY / Math.max(1, window.innerHeight));
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  });
</script>
<div class="rail" style:transform={`scaleX(${pct})`}></div>""",
                        "replace": """<script lang="ts">
  import { prefersReducedMotion, Spring } from 'svelte/motion';
  import { innerHeight, scrollY } from 'svelte/reactivity/window';

  const progress = new Spring(0, { stiffness: 0.16, damping: 0.52 });

  $effect(() => {
    const target = Math.min(1, (scrollY.current ?? 0) / Math.max(1, innerHeight.current ?? 1));
    void progress.set(target, { instant: prefersReducedMotion.current });
  });
</script>
<div class="rail" aria-hidden="true" style:transform={`scaleX(${progress.current})`}></div>""",
                    })
                ],
            },
            {"role": "tool", "tool_call_id": "sh15_2", "name": "edit_file", "content": "Edited src/lib/ScrollIndicator.svelte (1 replacement)."},
            {
                "role": "assistant",
                "reasoning_content": "Run `pnpm run check && pnpm run lint && pnpm run build` to verify.",
                "content": "",
                "tool_calls": [make_tool_call("sh15_3", "run_command", {"command": "pnpm run check && pnpm run lint && pnpm run build", "timeout_secs": 120})],
            },
            {"role": "tool", "tool_call_id": "sh15_3", "name": "run_command", "content": "svelte-check found 0 errors and 0 warnings\nFound 0 warnings and 0 errors.\n✓ built in 138ms"},
            {
                "role": "assistant",
                "reasoning_content": "Verification passed cleanly.",
                "content": "Refactored `src/lib/ScrollIndicator.svelte` to track `scrollY`/`innerHeight` via `svelte/reactivity/window` and smooth progress through `Spring` + `prefersReducedMotion` from `svelte/motion`. `pnpm run check && pnpm run lint && pnpm run build` passed with 0 errors and 0 warnings.",
            },
        ],
    }, False))

    return out


def main() -> int:
    pairs = build_all_rows()
    rows = [r for r, _ in pairs]
    print(f"[sv560-mastery] Built {len(rows)} candidate rows", flush=True)

    # 1. Policy + ACP wire check
    for r in rows:
        p = check_v9_policy(r)
        a = validate_acp_row(r)
        if p or a:
            print("FAIL:", r["id"], "policy=", p, "acp=", a)
            return 1

    # 2. 5-shingle clone ratio check (must be 1.000x!)
    dedup, dstats = cluster_dedup_rows(rows, threshold=0.70, max_per_cluster=1)
    print(f"[sv560-mastery] 5-shingle dedup: {dstats}", flush=True)
    if len(dedup) != len(rows):
        print(f"CLONE DETECTED: {len(dedup)}/{len(rows)}")
        return 1

    # 3. Real `@sveltejs/mcp` `svelte-autofixer` across 100% of `.svelte` files
    items = []
    for r in rows:
        for rel, code in sorted(extract_files_from_row(r).items()):
            if rel.endswith(".svelte"):
                is_async = ("await " in code) and ("<svelte:boundary" in code or "$effect.pending" in code)
                items.append({"id": f"{r['id']}::{rel}", "filename": Path(rel).name, "code": code, "async": is_async})
    in_p = Path("/tmp/sv560_mastery_af_in.json")
    out_p = Path("/tmp/sv560_mastery_af_out.json")
    in_p.write_text(json.dumps(items), encoding="utf-8")
    cp = subprocess.run(
        [NODE24, str(REPO_ROOT / "pipeline" / "v9" / "run_autofixer_batch.mjs"), str(in_p), str(out_p)],
        capture_output=True,
        text=True,
        timeout=180,
    )
    if cp.returncode != 0:
        print("AUTOFIXER ERROR:", cp.stderr[-600:])
        return 1
    rep = json.loads(out_p.read_text(encoding="utf-8"))
    in_p.unlink(missing_ok=True)
    out_p.unlink(missing_ok=True)
    res = rep.get("results", [])
    bad_af = [(x["id"], x) for x in res if x.get("issues_count", 0) > 0]
    print(f"[sv560-mastery] Real @sveltejs/mcp svelte-autofixer: {len(items)-len(bad_af)}/{len(items)} 0-issue clean", flush=True)
    if bad_af:
        for k, v in bad_af:
            print("  BAD AF:", k, v)
        return 1

    # 4. Real `sandbox_v2` (`svelte-check --tsgo` + `vp lint --deny-warnings` + `vp build`) on standalone apps
    sb_jobs = [(r["id"], extract_files_from_row(r)) for r, sb_ok in pairs if sb_ok]
    print(f"[sv560-mastery] Running REAL sandbox_v2 check+lint+build on {len(sb_jobs)} standalone apps...", flush=True)
    sb_results = batch_verify_sandbox_v2(sb_jobs, run_build=True, max_workers=4)
    sb_bad = [(rid, res) for rid, res in sb_results.items() if not res.get("passed")]
    print(f"[sv560-mastery] Real sandbox_v2 check+lint+build: {len(sb_results)-len(sb_bad)}/{len(sb_results)} PASS", flush=True)
    if sb_bad:
        for rid, x in sb_bad:
            print("  SB FAIL:", rid, x)
        return 1

    out_path = STAGING_DIR / "netnew_svelte560_official_mastery.jsonl"
    write_jsonl(out_path, rows)
    print(f"[sv560-mastery] Certified & wrote {len(rows)} rows -> {out_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
