#!/usr/bin/env python3
"""Author & verify the Dec 10, 2026 Official SvelteKit 3.5.2 Mastery Pack.

Produces genuinely distinct, zero-clone (Jaccard < 0.70, 1.000x) positive teaching rows
covering 100% of SvelteKit 3.5.2 official APIs from `docs/official_2026_12_10/`:
  - Remote Functions (`$app/server`: query, query.batch, query.live, form, command, prerender,
    getRequestEvent, requested, single-flight refresh/set/reconnect/.updates/.withOverride)
  - Env API (`src/env.ts` defineEnvVars from `@sveltejs/kit/env`, `$app/env`, `$app/env/private`, `$app/env/public`)
  - Paths & Types (`$app/paths` resolve/asset/match, `$app/types` RouteId/PageRouteId/Path/AssetPath/RouteParams)
  - Shallow Routing & Navigation (`goto` with shallow/persistState/replace/reset/refreshAll,
    ReadonlyURL copy `new URL(page.url.href)`, `preloadData` error branch, `onNavigate` View Transitions, `Snapshot`)
  - Forms & Typed Props (`$app/forms` enhance/applyAction, `PageProps`/`LayoutProps`, `Response.json`)
  - Hooks, Params & Service Worker (`@sveltejs/kit/hooks` Handle/HandleServerError/sequence/init/reroute,
    `@sveltejs/kit/params` defineParams, `$app/service-worker`, `$app/manifest`, `$app/tsconfig/service-worker`)

Verifies 100% of `.svelte` files with real `@sveltejs/mcp` `svelte-autofixer` (0 issues),
`check_v9_policy`, `validate_acp_row`, and 5-shingle `cluster_dedup_rows`.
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
    build_forge_acp_system_prompt,
    check_v9_policy,
    cluster_dedup_rows,
    extract_files_from_row,
    make_tool_call,
    validate_acp_row,
    write_jsonl,
)


def _fence_files(files: list[tuple[str, str, str]]) -> str:
    """Format [(path, lang, content), ...] as clean fenced blocks with path header."""
    blocks = []
    for rel, lang, code in files:
        if lang == "svelte":
            hdr = f"<!-- {rel} -->"
        elif lang == "css":
            hdr = f"/* {rel} */"
        elif lang == "json":
            hdr = ""
        else:
            hdr = f"// {rel}"
        body = f"{hdr}\n{code.strip()}" if hdr else code.strip()
        blocks.append(f"### `{rel}`\n\n```{lang}\n{body}\n```")
    return "\n\n".join(blocks)


def _ss_row(
    rid: str,
    prompt: str,
    think: str,
    intro: str,
    files: list[tuple[str, str, str]],
    eval_bucket: str = "sveltekit_core",
) -> dict[str, Any]:
    return {
        "id": rid,
        "source": "v9_netnew_kit35_official",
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


def _acp_handoff_row(
    rid: str,
    workspace: str,
    snapshot: str,
    user_prompt: str,
    existing_files: dict[str, str],
    plan_steps: list[str],
    edits: list[tuple[str, str, str]],  # (path, search, replace)
    new_files: list[tuple[str, str]],   # (path, content)
    check_cmd: str,
    check_output: str,
    final_summary: str,
    think_discover: str,
    think_apply: str,
    think_verify: str,
    eval_bucket: str = "sveltekit_core",
) -> dict[str, Any]:
    msgs: list[dict[str, Any]] = [
        {"role": "system", "content": build_forge_acp_system_prompt(workspace, snapshot)},
        {"role": "user", "content": user_prompt},
    ]
    # Turn 1: find_files + read_file in parallel
    t1_calls = [make_tool_call(f"{rid}_c1", "find_files", {})]
    for idx, p in enumerate(existing_files.keys(), start=2):
        t1_calls.append(make_tool_call(f"{rid}_c{idx}", "read_file", {"path": p}))
    msgs.append({"role": "assistant", "reasoning_content": think_discover.strip(), "content": "", "tool_calls": t1_calls})
    msgs.append({"role": "tool", "tool_call_id": f"{rid}_c1", "name": "find_files", "content": "\n".join(sorted(existing_files.keys()))})
    for idx, (p, body) in enumerate(existing_files.items(), start=2):
        numbered = "\n".join(f"{i} | {ln}" for i, ln in enumerate(body.splitlines(), start=1))
        msgs.append({"role": "tool", "tool_call_id": f"{rid}_c{idx}", "name": "read_file", "content": numbered})

    # Turn 2: update_plan + surgical edit_file / write_file
    t2_calls = [
        make_tool_call(
            f"{rid}_p1",
            "update_plan",
            {"entries": [{"content": s, "priority": "high", "status": "in_progress" if i == 0 else "pending"} for i, s in enumerate(plan_steps)]},
        )
    ]
    for i, (p, s, r) in enumerate(edits, start=1):
        t2_calls.append(make_tool_call(f"{rid}_e{i}", "edit_file", {"path": p, "search": s, "replace": r}))
    for i, (p, c) in enumerate(new_files, start=1):
        t2_calls.append(make_tool_call(f"{rid}_w{i}", "write_file", {"path": p, "content": c}))
    msgs.append({"role": "assistant", "reasoning_content": think_apply.strip(), "content": "", "tool_calls": t2_calls})
    msgs.append({"role": "tool", "tool_call_id": f"{rid}_p1", "name": "update_plan", "content": "Plan updated."})
    for i, (p, _, _) in enumerate(edits, start=1):
        msgs.append({"role": "tool", "tool_call_id": f"{rid}_e{i}", "name": "edit_file", "content": f"Edited {p} (1 replacement)."})
    for i, (p, _) in enumerate(new_files, start=1):
        msgs.append({"role": "tool", "tool_call_id": f"{rid}_w{i}", "name": "write_file", "content": f"Wrote {p}."})

    # Turn 3: run_command verification + mark plan completed
    t3_calls = [make_tool_call(f"{rid}_r1", "run_command", {"command": check_cmd, "timeout_secs": 120})]
    msgs.append({"role": "assistant", "reasoning_content": think_verify.strip(), "content": "", "tool_calls": t3_calls})
    msgs.append({"role": "tool", "tool_call_id": f"{rid}_r1", "name": "run_command", "content": check_output})

    # Turn 4: update_plan completed + concise summary
    t4_calls = [
        make_tool_call(
            f"{rid}_p2",
            "update_plan",
            {"entries": [{"content": s, "priority": "high", "status": "completed"} for s in plan_steps]},
        )
    ]
    msgs.append({
        "role": "assistant",
        "reasoning_content": "Verification passed with zero type, lint, or build errors. Mark all plan steps completed and summarize the changes concisely.",
        "content": "",
        "tool_calls": t4_calls,
    })
    msgs.append({"role": "tool", "tool_call_id": f"{rid}_p2", "name": "update_plan", "content": "Plan updated."})
    msgs.append({
        "role": "assistant",
        "reasoning_content": "All steps are verified and recorded. Provide a concise final summary with concrete file paths and verified command output.",
        "content": final_summary.strip(),
    })

    return {
        "id": rid,
        "source": "v9_netnew_kit35_official",
        "eval_bucket": eval_bucket,
        "interaction_mode": "agentic_tool_loop",
        "mode": "think",
        "tools": CODE_TOOLS,
        "messages": msgs,
    }


def _acp_plan_row(
    rid: str,
    workspace: str,
    snapshot: str,
    user_prompt: str,
    inspected_files: dict[str, str],
    plan_title: str,
    plan_summary: str,
    plan_steps: list[dict[str, str]],
    think_discover: str,
    think_plan: str,
    final_note: str,
    eval_bucket: str = "sveltekit_core",
) -> dict[str, Any]:
    msgs: list[dict[str, Any]] = [
        {"role": "system", "content": build_forge_acp_system_prompt(workspace, snapshot)},
        {"role": "user", "content": user_prompt},
    ]
    t1_calls = [make_tool_call(f"{rid}_f1", "find_files", {})]
    for idx, p in enumerate(inspected_files.keys(), start=2):
        t1_calls.append(make_tool_call(f"{rid}_r{idx}", "read_file", {"path": p}))
    msgs.append({"role": "assistant", "reasoning_content": think_discover.strip(), "content": "", "tool_calls": t1_calls})
    msgs.append({"role": "tool", "tool_call_id": f"{rid}_f1", "name": "find_files", "content": "\n".join(sorted(inspected_files.keys()))})
    for idx, (p, body) in enumerate(inspected_files.items(), start=2):
        numbered = "\n".join(f"{i} | {ln}" for i, ln in enumerate(body.splitlines(), start=1))
        msgs.append({"role": "tool", "tool_call_id": f"{rid}_r{idx}", "name": "read_file", "content": numbered})

    t2_calls = [
        make_tool_call(
            f"{rid}_prop",
            "propose_plan",
            {"title": plan_title, "summary": plan_summary, "steps": plan_steps},
        )
    ]
    msgs.append({"role": "assistant", "reasoning_content": think_plan.strip(), "content": "", "tool_calls": t2_calls})
    msgs.append({"role": "tool", "tool_call_id": f"{rid}_prop", "name": "propose_plan", "content": "Plan presented to user for approval."})
    msgs.append({
        "role": "assistant",
        "reasoning_content": "The grounded plan is published in the editor approval card. Wait for user sign-off before editing files.",
        "content": final_note.strip(),
    })
    return {
        "id": rid,
        "source": "v9_netnew_kit35_official",
        "eval_bucket": eval_bucket,
        "interaction_mode": "plan_mode_readonly",
        "mode": "think",
        "tools": PLAN_TOOLS,
        "messages": msgs,
    }


def build_all_rows() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # =========================================================================
    # 1. Remote Functions: query + query.batch + <svelte:boundary> (Maritime Berth)
    # =========================================================================
    rows.append(_ss_row(
        "v9_kit35_rf_01_berth_batch_query",
        "Build a SvelteKit 3.5.2 Maritime Berth Manifest page using Remote Functions (`query` and `query.batch` from `$app/server` with Valibot 1.6.0 validation), `vite.config.ts` async + remoteFunctions flags, `#lib/*` subpath imports, and `<svelte:boundary>` pending/error fallbacks.",
        "Configure `sveltekit()` in `vite.config.ts` with `compilerOptions.experimental.async: true` and `experimental.remoteFunctions: true` so direct `await` works inside components. Author `src/routes/berths/berths.remote.ts` exporting `listVessels` (`query`) and `getBerthTelemetry` (`query.batch` with `v.pipe(v.string(), v.nonEmpty())`) to collapse N+1 per-vessel telemetry lookups into one batched call per macrotask. Wrap the async list in `<svelte:boundary>` with `pending` and `failed` snippets, style with warm maritime slate OKLCH tokens, and use clsx-style class arrays.",
        "Here is a SvelteKit 3.5.2 Maritime Berth Manifest using `query`, `query.batch`, Valibot 1.6.0 validation, `#lib/*` subpath imports, and `<svelte:boundary>`.",
        [
            ("vite.config.ts", "ts", """import { defineConfig } from 'vite-plus';
import { sveltekit } from '@sveltejs/kit/vite';
import adapter from '@sveltejs/adapter-auto';

export default defineConfig({
  plugins: [
    sveltekit({
      adapter: adapter(),
      compilerOptions: { experimental: { async: true } },
      experimental: { remoteFunctions: true }
    })
  ]
});"""),
            ("src/routes/berths/berths.remote.ts", "ts", """import * as v from 'valibot';
import { error } from '@sveltejs/kit';
import { query } from '$app/server';
import { fetchBerthsByIds, fetchScheduledVessels } from '#lib/server/port-store.ts';

export interface VesselRow {
  imo: string;
  name: string;
  berthId: string;
  draftMeters: number;
}

export interface BerthReading {
  berthId: string;
  windKnots: number;
  tideMeters: number;
  clearance: 'open' | 'hold';
}

export const listVessels = query(async (): Promise<VesselRow[]> => {
  return fetchScheduledVessels();
});

export const getBerthTelemetry = query.batch(
  v.pipe(v.string(), v.minLength(2), v.maxLength(24)),
  async (berthIds: string[]) => {
    const records = await fetchBerthsByIds(berthIds);
    const byId = new Map<string, BerthReading>(records.map((r) => [r.berthId, r]));
    return (berthId: string): BerthReading => {
      const hit = byId.get(berthId);
      if (!hit) error(404, `Unknown berth ${berthId}`);
      return hit;
    };
  }
);"""),
            ("src/routes/berths/+page.svelte", "svelte", """<script lang="ts">
  import { listVessels, getBerthTelemetry } from './berths.remote.ts';

  let visibleLimit = $state(6);
</script>

<main class="port-page">
  <header class="port-head">
    <div>
      <p class="eyebrow">ROTTERDAM TERMINAL · LIVE DISPATCH</p>
      <h1>Scheduled Vessel Berths</h1>
    </div>
    <button type="button" class="refresh-btn" onclick={() => void listVessels().refresh()}>
      Refresh manifest
    </button>
  </header>

  <svelte:boundary>
    {@render berthList(await listVessels())}

    {#snippet pending()}
      <p class="status-note" role="status" aria-live="polite">Loading berth telemetry batch…</p>
    {/snippet}

    {#snippet failed(err, reset)}
      <div class="error-card" role="alert">
        <p>Manifest unavailable: {err instanceof Error ? err.message : 'Unexpected failure'}</p>
        <button type="button" onclick={reset}>Retry batch query</button>
      </div>
    {/snippet}
  </svelte:boundary>
</main>

{#snippet berthList(vessels: Awaited<ReturnType<typeof listVessels>>)}
  <div class="berth-grid">
    {#each vessels.slice(0, visibleLimit) as vessel (vessel.imo)}
      {const reading = await getBerthTelemetry(vessel.berthId)}
      <article class={['berth-card', reading.clearance === 'hold' && 'is-hold']}>
        <div class="card-top">
          <h2>{vessel.name}</h2>
          <span class="pill">{reading.clearance.toUpperCase()}</span>
        </div>
        <dl class="metrics">
          <div><dt>Berth</dt><dd>{vessel.berthId}</dd></div>
          <div><dt>Draft</dt><dd>{vessel.draftMeters.toFixed(1)} m</dd></div>
          <div><dt>Wind</dt><dd>{reading.windKnots} kt</dd></div>
          <div><dt>Tide</dt><dd>{reading.tideMeters.toFixed(2)} m</dd></div>
        </dl>
      </article>
    {/each}
  </div>

  {#if vessels.length > visibleLimit}
    <button type="button" class="more-btn" onclick={() => (visibleLimit += 6)}>
      Show next 6 vessels
    </button>
  {/if}
{/snippet}

<style>
  .port-page {
    --bg: oklch(0.97 0.008 230);
    --ink: oklch(0.2 0.02 240);
    --muted: oklch(0.45 0.02 240);
    --surface: oklch(1 0 0);
    --line: oklch(0.86 0.015 235);
    --hold: oklch(0.55 0.16 28);
    min-height: 100svh;
    padding: clamp(1.5rem, 3vw, 3rem);
    background: var(--bg);
    color: var(--ink);
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
  }
  .port-head { display: flex; justify-content: space-between; align-items: flex-end; gap: 1rem; margin-bottom: 1.5rem; }
  .eyebrow { margin: 0 0 0.35rem; font: 600 0.72rem/1.2 'JetBrains Mono', monospace; letter-spacing: 0.12em; color: var(--muted); }
  h1 { margin: 0; font-size: clamp(1.6rem, 2.8vw, 2.3rem); letter-spacing: -0.02em; }
  .refresh-btn, .more-btn { padding: 0.6rem 1rem; border: 1px solid var(--ink); background: var(--surface); color: var(--ink); border-radius: 6px; font-weight: 600; cursor: pointer; }
  .refresh-btn:focus-visible, .more-btn:focus-visible { outline: 2px solid var(--ink); outline-offset: 2px; }
  .berth-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(17rem, 1fr)); gap: 1rem; }
  .berth-card { padding: 1.1rem; border: 1px solid var(--line); border-radius: 10px; background: var(--surface); }
  .berth-card.is-hold { border-color: var(--hold); }
  .card-top { display: flex; justify-content: space-between; align-items: baseline; gap: 0.75rem; margin-bottom: 0.8rem; }
  .card-top h2 { margin: 0; font-size: 1.05rem; }
  .pill { font: 600 0.7rem/1 'JetBrains Mono', monospace; padding: 0.25rem 0.5rem; border-radius: 999px; background: oklch(0.92 0.02 230); }
  .metrics { display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.6rem; margin: 0; }
  dt { font-size: 0.74rem; color: var(--muted); }
  dd { margin: 0.15rem 0 0; font: 600 0.92rem/1.2 'JetBrains Mono', monospace; font-variant-numeric: tabular-nums; }
  .status-note, .error-card { padding: 1rem 1.2rem; border-radius: 8px; border: 1px solid var(--line); background: var(--surface); }
  .more-btn { margin-top: 1.25rem; }
</style>"""),
        ],
    ))

    # =========================================================================
    # 2. Remote Functions: query.live (async generator) + command + single-flight reconnect
    # =========================================================================
    rows.append(_ss_row(
        "v9_kit35_rf_02_grid_live_query",
        "Build a SvelteKit 3.5.2 Grid Frequency Monitor using `query.live` (async generator stream with `connected`, `reconnect()`, and `for await` logging) plus a `command` mutation that triggers a single-flight `.reconnect()` on the live stream.",
        "Use `query.live` from `$app/server` with an async generator yielding typed `GridSnapshot` samples (`hz`, `reserveMw`, `region`, `sampledAt`). Expose a `switchGridRegion` `command` validated with Valibot `v.picklist(...)` that persists the operator's active region and calls `streamGrid(zone).reconnect()` in the same request flight. On the client, render `await stream`, bind `stream.connected`, expose manual `stream.reconnect()`, and include a `for await` audit logger that cleanly terminates on `AbortController`.",
        "Here is a real-time Grid Frequency Monitor built with SvelteKit 3.5.2 `query.live`, `command`, and single-flight `.reconnect()`.",
        [
            ("src/routes/grid/grid.remote.ts", "ts", """import * as v from 'valibot';
import { command, getRequestEvent, query } from '$app/server';

const ZoneSchema = v.picklist(['nordic', 'central', 'iberia']);
export type GridZone = v.InferOutput<typeof ZoneSchema>;

export interface GridSnapshot {
  zone: GridZone;
  hz: number;
  reserveMw: number;
  sampledAt: Date;
}

const zoneOffsets: Record<GridZone, number> = { nordic: 0.012, central: -0.006, iberia: 0.004 };

export const streamGrid = query.live(ZoneSchema, async function* (zone: GridZone) {
  let step = 0;
  while (true) {
    const wave = Math.sin(step * 0.65) * 0.018 + zoneOffsets[zone];
    yield {
      zone,
      hz: Number((50 + wave).toFixed(3)),
      reserveMw: Math.round(1420 + Math.cos(step * 0.4) * 95),
      sampledAt: new Date()
    } satisfies GridSnapshot;
    step += 1;
    await new Promise<void>((resolve) => setTimeout(resolve, 1000));
  }
});

export const calibrateZone = command(
  v.object({ zone: ZoneSchema, offsetHz: v.pipe(v.number(), v.minValue(-0.1), v.maxValue(0.1)) }),
  async ({ zone, offsetHz }) => {
    const { cookies } = getRequestEvent();
    cookies.set('grid_zone', zone, { path: '/', httpOnly: true, sameSite: 'lax' });
    zoneOffsets[zone] = offsetHz;
    streamGrid(zone).reconnect();
    return { applied: true, zone };
  }
);"""),
            ("src/routes/grid/+page.svelte", "svelte", """<script lang="ts">
  import { calibrateZone, streamGrid, type GridZone } from './grid.remote.ts';

  let activeZone = $state<GridZone>('nordic');
  let logLines = $state<string[]>([]);
  let logging = $state(false);
  let abortCtrl: AbortController | null = null;

  const live = $derived(streamGrid(activeZone));

  async function toggleAuditLog(): Promise<void> {
    if (logging && abortCtrl) {
      abortCtrl.abort();
      logging = false;
      return;
    }
    abortCtrl = new AbortController();
    logging = true;
    const signal = abortCtrl.signal;
    for await (const sample of streamGrid(activeZone)) {
      if (signal.aborted) break;
      const entry = `${sample.sampledAt.toISOString().slice(11, 19)} · ${sample.zone} · ${sample.hz.toFixed(3)} Hz`;
      logLines = [entry, ...logLines].slice(0, 8);
    }
    logging = false;
  }

  $effect(() => {
    return () => {
      abortCtrl?.abort();
    };
  });
</script>

<main class="grid-desk">
  <header class="desk-bar">
    <div>
      <p class="tag">ENTSO-E TELEMETRY · QUERY.LIVE</p>
      <h1>Grid Frequency Monitor</h1>
    </div>
    <div class="zone-tabs" role="tablist" aria-label="Grid synchronous zones">
      {#each (['nordic', 'central', 'iberia'] as const) as z (z)}
        <button
          type="button"
          role="tab"
          aria-selected={activeZone === z}
          class={['zone-btn', activeZone === z && 'is-active']}
          onclick={() => (activeZone = z)}
        >
          {z}
        </button>
      {/each}
    </div>
  </header>

  <svelte:boundary>
    {const sample = await live}
    <section class="readout-panel">
      <div class="hz-value">{sample.hz.toFixed(3)} <span>Hz</span></div>
      <div class="meta-row">
        <span>Reserve: <strong>{sample.reserveMw} MW</strong></span>
        <span class={['conn-badge', live.connected && 'is-live']}>
          {live.connected ? 'Stream connected' : 'Reconnecting'}
        </span>
      </div>
      <div class="actions">
        <button type="button" onclick={() => live.reconnect()}>Reconnect stream</button>
        <button type="button" onclick={() => void calibrateZone({ zone: activeZone, offsetHz: 0 })}>
          Zero trim &amp; reconnect
        </button>
        <button type="button" onclick={() => void toggleAuditLog()}>
          {logging ? 'Stop audit capture' : 'Start for-await capture'}
        </button>
      </div>
    </section>

    {#snippet pending()}
      <p class="pending-box">Connecting to {activeZone} live generator…</p>
    {/snippet}
  </svelte:boundary>

  {#if logLines.length > 0}
    <section class="log-box" aria-live="polite">
      <h2>Captured Samples</h2>
      <ul>
        {#each logLines as line, idx (`${idx}-${line}`)}
          <li>{line}</li>
        {/each}
      </ul>
    </section>
  {/if}
</main>

<style>
  .grid-desk {
    --bg: oklch(0.16 0.014 250);
    --panel: oklch(0.21 0.016 250);
    --ink: oklch(0.95 0.008 240);
    --muted: oklch(0.74 0.015 240);
    --accent: oklch(0.78 0.14 165);
    --border: oklch(0.32 0.02 250);
    min-height: 100svh;
    padding: clamp(1.5rem, 3vw, 3rem);
    background: var(--bg);
    color: var(--ink);
    font-family: 'Space Grotesk', system-ui, sans-serif;
  }
  .desk-bar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 1rem; margin-bottom: 1.5rem; }
  .tag { margin: 0 0 0.35rem; font: 600 0.72rem/1 'JetBrains Mono', monospace; letter-spacing: 0.12em; color: var(--muted); }
  h1 { margin: 0; font-size: clamp(1.6rem, 3vw, 2.3rem); }
  .zone-tabs { display: flex; gap: 0.5rem; }
  .zone-btn, .actions button { padding: 0.55rem 0.9rem; border-radius: 6px; border: 1px solid var(--border); background: var(--panel); color: var(--ink); cursor: pointer; text-transform: capitalize; }
  .zone-btn.is-active { border-color: var(--accent); color: var(--accent); }
  .zone-btn:focus-visible, .actions button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .readout-panel, .log-box, .pending-box { padding: 1.4rem; border-radius: 12px; border: 1px solid var(--border); background: var(--panel); margin-bottom: 1rem; }
  .hz-value { font: 700 clamp(2.5rem, 6vw, 4.2rem)/1 'JetBrains Mono', monospace; font-variant-numeric: tabular-nums; margin-bottom: 0.9rem; }
  .hz-value span { font-size: 0.4em; color: var(--muted); }
  .meta-row { display: flex; flex-wrap: wrap; gap: 1rem; align-items: center; color: var(--muted); margin-bottom: 1rem; }
  .conn-badge { padding: 0.25rem 0.65rem; border-radius: 999px; border: 1px solid var(--border); font: 600 0.75rem/1 'JetBrains Mono', monospace; }
  .conn-badge.is-live { border-color: var(--accent); color: var(--accent); }
  .actions { display: flex; flex-wrap: wrap; gap: 0.65rem; }
  .log-box h2 { margin: 0 0 0.65rem; font-size: 0.95rem; color: var(--muted); }
  .log-box ul { margin: 0; padding-left: 1.1rem; font: 500 0.85rem/1.6 'JetBrains Mono', monospace; }
</style>"""),
        ],
    ))

    # =========================================================================
    # 3. Remote Functions: form() + Valibot fields.as() + issues() + enhance + single-flight updates/withOverride
    # =========================================================================
    rows.append(_ss_row(
        "v9_kit35_rf_03_editorial_form_single_flight",
        "Build a SvelteKit 3.5.2 Editorial Dispatch Composer using `$app/server` `form(...)` with Valibot 1.6.0 schema validation, typed `.fields.*.as(...)` attributes, inline `.issues()` feedback, `form.enhance(...)`, and single-flight optimistic `.updates(...withOverride(...))` refreshing `getDispatches`.",
        "Author `dispatches.remote.ts` with `getDispatches` (`query`) and `publishDispatch` (`form` taking a Valibot object schema, reading authenticated editor via `getRequestEvent()`, inserting the record, and calling `void getDispatches().refresh()`). On `+page.svelte`, spread `{...publishDispatch.enhance(async ({ data, submit, form }) => ...)}` with `submit().updates(getDispatches().withOverride(...))`, bind inputs via `{...publishDispatch.fields.headline.as('text')}`, render per-field `issues()`, and maintain crisp editorial contrast.",
        "Here is a SvelteKit 3.5.2 Editorial Dispatch Composer implementing `form(...)`, `.fields.*.as(...)`, inline `.issues()`, and single-flight optimistic `.updates(...withOverride(...))`.",
        [
            ("src/routes/dispatches/dispatches.remote.ts", "ts", """import * as v from 'valibot';
import { error } from '@sveltejs/kit';
import { form, getRequestEvent, query } from '$app/server';

export interface DispatchItem {
  id: string;
  headline: string;
  desk: 'architecture' | 'urbanism' | 'materials';
  body: string;
  author: string;
  publishedAt: string;
}

const dispatches: DispatchItem[] = [
  {
    id: 'dsp-101',
    headline: 'Timber Acoustic Baffles in Civic Reading Rooms',
    desk: 'architecture',
    body: 'Measured reverberation drop across three laminated spruce ceilings.',
    author: 'M. Lindholm',
    publishedAt: '2026-12-09'
  }
];

export const getDispatches = query(async (): Promise<DispatchItem[]> => {
  return [...dispatches];
});

const PublishSchema = v.object({
  headline: v.pipe(v.string(), v.trim(), v.minLength(8, 'Headline must be at least 8 characters')),
  desk: v.picklist(['architecture', 'urbanism', 'materials']),
  body: v.pipe(v.string(), v.trim(), v.minLength(20, 'Summary body must be at least 20 characters'))
});

export const publishDispatch = form(PublishSchema, async ({ headline, desk, body }) => {
  const { locals } = getRequestEvent();
  const editorName = (locals as { editorName?: string }).editorName ?? 'Editorial Desk';
  if (!editorName) error(401, 'Editor session required');

  const created: DispatchItem = {
    id: `dsp-${101 + dispatches.length}`,
    headline,
    desk,
    body,
    author: editorName,
    publishedAt: new Date().toISOString().slice(0, 10)
  };
  dispatches.unshift(created);
  void getDispatches().refresh();
  return { ok: true, id: created.id };
});"""),
            ("src/routes/dispatches/+page.svelte", "svelte", """<script lang="ts">
  import { getDispatches, publishDispatch, type DispatchItem } from './dispatches.remote.ts';

  const { headline, desk, body } = publishDispatch.fields;
  let statusNote = $state('');
</script>

<main class="desk-shell">
  <section class="composer">
    <p class="kicker">EDITORIAL DESK · REMOTE FORM</p>
    <h1>Publish Dispatch</h1>

    <form
      {...publishDispatch.enhance(async ({ form: formEl, data, submit }) => {
        statusNote = 'Publishing…';
        const optimistic: DispatchItem = {
          id: 'pending',
          headline: data.headline,
          desk: data.desk,
          body: data.body,
          author: 'Editorial Desk',
          publishedAt: 'Just now'
        };
        const ok = await submit().updates(
          getDispatches().withOverride((items) => [optimistic, ...items])
        );
        if (ok) {
          formEl.reset();
          statusNote = 'Published in single flight.';
        } else {
          statusNote = 'Review highlighted validation issues.';
        }
      })}
    >
      <label class="field">
        <span>Headline</span>
        <input {...headline.as('text')} placeholder="Acoustic timber vaults in Basel" />
        {#each headline.issues() ?? [] as issue (issue.message)}
          <p class="issue" role="alert">{issue.message}</p>
        {/each}
      </label>

      <label class="field">
        <span>Desk</span>
        <select {...desk.as('select')}>
          <option value="architecture">Architecture</option>
          <option value="urbanism">Urbanism</option>
          <option value="materials">Materials</option>
        </select>
      </label>

      <label class="field">
        <span>Field Note</span>
        <textarea {...body.as('text')} rows="4" placeholder="Concise technical summary…"></textarea>
        {#each body.issues() ?? [] as issue (issue.message)}
          <p class="issue" role="alert">{issue.message}</p>
        {/each}
      </label>

      <div class="submit-row">
        <button type="submit">Publish dispatch</button>
        {#if statusNote}
          <span class="status" role="status" aria-live="polite">{statusNote}</span>
        {/if}
      </div>
    </form>
  </section>

  <section class="feed" aria-label="Published dispatches">
    <h2>Recent Dispatches</h2>
    <svelte:boundary>
      {#each await getDispatches() as item (item.id)}
        <article class="dispatch-card">
          <p class="meta">{item.desk.toUpperCase()} · {item.publishedAt} · {item.author}</p>
          <h3>{item.headline}</h3>
          <p>{item.body}</p>
        </article>
      {/each}

      {#snippet pending()}
        <p class="meta">Fetching dispatches…</p>
      {/snippet}
    </svelte:boundary>
  </section>
</main>

<style>
  .desk-shell {
    --paper: oklch(0.975 0.008 82);
    --card: oklch(1 0 0);
    --ink: oklch(0.2 0.015 70);
    --muted: oklch(0.45 0.015 70);
    --line: oklch(0.86 0.014 80);
    --err: oklch(0.5 0.18 25);
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1.15fr);
    gap: 2rem;
    min-height: 100svh;
    padding: clamp(1.5rem, 3vw, 3rem);
    background: var(--paper);
    color: var(--ink);
    font-family: 'Newsreader', Georgia, serif;
  }
  @media (max-width: 820px) { .desk-shell { grid-template-columns: 1fr; } }
  .kicker, .meta { font: 600 0.72rem/1.2 'JetBrains Mono', monospace; letter-spacing: 0.1em; color: var(--muted); margin: 0 0 0.4rem; }
  h1 { margin: 0 0 1.2rem; font-size: clamp(1.8rem, 3vw, 2.5rem); }
  h2 { margin: 0 0 1rem; font-size: 1.25rem; }
  .field { display: grid; gap: 0.35rem; margin-bottom: 1rem; font-family: 'Plus Jakarta Sans', system-ui, sans-serif; }
  .field span { font-size: 0.85rem; font-weight: 600; }
  input, select, textarea { padding: 0.65rem 0.8rem; border: 1px solid var(--line); border-radius: 6px; background: var(--card); color: var(--ink); font: inherit; }
  input:focus-visible, select:focus-visible, textarea:focus-visible, button:focus-visible { outline: 2px solid var(--ink); outline-offset: 2px; }
  .issue { margin: 0; font-size: 0.8rem; color: var(--err); }
  .submit-row { display: flex; align-items: center; gap: 1rem; font-family: 'Plus Jakarta Sans', system-ui, sans-serif; }
  button { padding: 0.7rem 1.2rem; border: 1px solid var(--ink); background: var(--ink); color: var(--card); border-radius: 6px; font-weight: 600; cursor: pointer; }
  .status { font-size: 0.85rem; color: var(--muted); }
  .dispatch-card { padding: 1.1rem 1.25rem; border: 1px solid var(--line); border-radius: 10px; background: var(--card); margin-bottom: 0.9rem; }
  .dispatch-card h3 { margin: 0 0 0.45rem; font-size: 1.2rem; }
  .dispatch-card p { margin: 0; line-height: 1.5; }
</style>"""),
        ],
    ))

    # =========================================================================
    # 4. Remote Functions: prerender() + requested() + $app/paths (resolve/asset) + $app/types
    # =========================================================================
    rows.append(_ss_row(
        "v9_kit35_rf_04_museum_prerender_paths_types",
        "Build a SvelteKit 3.5.2 Museum Exhibition Catalog combining `$app/server` `prerender(...)` with `inputs`, `$app/paths` (`resolve`, `asset`, `match`), and `$app/types` (`PageRouteId`, `AssetPath`, `RouteParams`) for 100% type-safe routing and static asset URLs.",
        "Use `prerender` from `$app/server` with Valibot `v.string()` and an `inputs` enumerator for build-time static exhibition pages. In the navigation and detail views, resolve links via `resolve('/exhibitions/[slug]', { slug })` and poster media via `asset('posters/nordic-glass.webp')` (no leading slash on `AssetPath`), typed strictly with `$app/types`.",
        "Here is a type-safe SvelteKit 3.5.2 Museum Exhibition Catalog using `prerender`, `$app/paths` (`resolve`, `asset`, `match`), and `$app/types`.",
        [
            ("src/routes/exhibitions/catalog.remote.ts", "ts", """import * as v from 'valibot';
import { error } from '@sveltejs/kit';
import { prerender } from '$app/server';
import type { AssetPath } from '$app/types';

export interface ExhibitionRecord {
  slug: string;
  title: string;
  curator: string;
  dates: string;
  poster: AssetPath;
  galleryRoom: string;
}

const EXHIBITIONS: ExhibitionRecord[] = [
  {
    slug: 'kiln-and-silica',
    title: 'Kiln & Silica: Cast Architectural Glass 1968–2026',
    curator: 'Dr. Astrid Lind',
    dates: 'Oct 14 – Mar 22',
    poster: 'posters/kiln-silica.webp' as AssetPath,
    galleryRoom: 'Hall West 02'
  },
  {
    slug: 'folded-acoustics',
    title: 'Folded Acoustics: Pleated Felt Pavilions',
    curator: 'Henrik Solvang',
    dates: 'Nov 03 – Apr 18',
    poster: 'posters/folded-acoustics.webp' as AssetPath,
    galleryRoom: 'Atrium North'
  }
];

export const listExhibitions = prerender(async (): Promise<ExhibitionRecord[]> => EXHIBITIONS);

export const getExhibition = prerender(
  v.pipe(v.string(), v.nonEmpty()),
  async (slug: string): Promise<ExhibitionRecord> => {
    const found = EXHIBITIONS.find((e) => e.slug === slug);
    if (!found) error(404, `Exhibition "${slug}" not found`);
    return found;
  },
  { inputs: () => EXHIBITIONS.map((e) => e.slug) }
);"""),
            ("src/routes/exhibitions/+page.svelte", "svelte", """<script lang="ts">
  import { asset, match, resolve } from '$app/paths';
  import { page } from '$app/state';
  import type { PageRouteId } from '$app/types';
  import { listExhibitions } from './catalog.remote.ts';

  const detailRoute: PageRouteId = '/exhibitions/[slug]';
  const activeMatch = $derived(match(page.url.pathname));
</script>

<main class="catalog">
  <header class="cat-head">
    <p class="eyebrow">KUNSTHALLE ARCHIVE · PRERENDERED REMOTE DATA</p>
    <h1>Autumn–Winter Exhibitions</h1>
    <p class="route-tag">Active route match: <code>{activeMatch?.id ?? detailRoute}</code></p>
  </header>

  <svelte:boundary>
    <div class="cards">
      {#each await listExhibitions() as ex (ex.slug)}
        {const href = resolve('/exhibitions/[slug]', { slug: ex.slug })}
        <a {href} class="ex-card">
          <img src={asset(ex.poster)} alt={ex.title} width="640" height="420" loading="lazy" />
          <div class="copy">
            <p class="meta">{ex.dates} · {ex.galleryRoom}</p>
            <h2>{ex.title}</h2>
            <p class="curator">Curated by {ex.curator}</p>
          </div>
        </a>
      {/each}
    </div>

    {#snippet pending()}
      <p class="meta">Loading exhibition index…</p>
    {/snippet}
  </svelte:boundary>
</main>

<style>
  .catalog {
    --bg: oklch(0.96 0.01 90);
    --ink: oklch(0.18 0.01 80);
    --muted: oklch(0.44 0.012 80);
    --line: oklch(0.84 0.015 88);
    min-height: 100svh;
    padding: clamp(1.5rem, 4vw, 3.5rem);
    background: var(--bg);
    color: var(--ink);
    font-family: 'Fraunces', Georgia, serif;
  }
  .eyebrow, .meta, .route-tag { font: 500 0.78rem/1.4 'JetBrains Mono', monospace; color: var(--muted); margin: 0 0 0.4rem; }
  h1 { margin: 0 0 0.5rem; font-size: clamp(2rem, 4vw, 3.2rem); letter-spacing: -0.025em; }
  .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(20rem, 1fr)); gap: 1.5rem; margin-top: 2rem; }
  .ex-card { display: grid; border: 1px solid var(--line); border-radius: 12px; overflow: hidden; text-decoration: none; color: inherit; background: oklch(1 0 0); transition: transform 180ms ease; }
  .ex-card:hover { transform: translateY(-2px); }
  .ex-card:focus-visible { outline: 2px solid var(--ink); outline-offset: 3px; }
  .ex-card img { width: 100%; aspect-ratio: 3 / 2; object-fit: cover; display: block; background: oklch(0.9 0.01 90); }
  .copy { padding: 1.25rem; }
  h2 { margin: 0.25rem 0 0.5rem; font-size: 1.35rem; line-height: 1.25; }
  .curator { margin: 0; font-family: 'Plus Jakarta Sans', system-ui, sans-serif; font-size: 0.9rem; color: var(--muted); }
  @media (prefers-reduced-motion: reduce) { .ex-card { transition: none; } }
</style>"""),
        ],
    ))

    # =========================================================================
    # 5. Remote Functions: form.for(id) + command + requested() + multipart/nested fields
    # =========================================================================
    rows.append(_ss_row(
        "v9_kit35_rf_05_bindery_form_for_and_requested",
        "Build a SvelteKit 3.5.2 Print Bindery Queue showing `form.for(job.id)` for multiple per-row forms, `command(...)`, server-side `requested(getJobs)` inspection, and reactive `{let ...}` declaration tags inside `{#each}`.",
        "Use `form.for(job.id)` so each row in the bindery queue has isolated pending state and validation issues while sharing one server handler. In `bindery.remote.ts`, inspect `requested(getJobs)` to selectively refresh only active filter queries in a single flight, and expose a `flagUrgent` `command`. Use `{let note = $state(job.note)}` inside each row when editing.",
        "Here is a SvelteKit 3.5.2 Print Bindery Queue demonstrating `form.for(id)`, `requested(query)`, `command`, and Svelte 5.60 reactive `{let}` declaration tags.",
        [
            ("src/routes/bindery/bindery.remote.ts", "ts", """import * as v from 'valibot';
import { command, form, query, requested } from '$app/server';

export interface BinderyJob {
  id: string;
  edition: string;
  copies: number;
  stage: 'folding' | 'sewing' | 'casing';
  urgent: boolean;
}

const jobs: BinderyJob[] = [
  { id: 'job-41', edition: 'Monograph No. 14', copies: 600, stage: 'folding', urgent: false },
  { id: 'job-42', edition: 'Zurich Typo Annual', copies: 1200, stage: 'sewing', urgent: true }
];

export const getJobs = query(
  v.optional(v.picklist(['all', 'folding', 'sewing', 'casing']), 'all'),
  async (stage): Promise<BinderyJob[]> => {
    return stage === 'all' ? [...jobs] : jobs.filter((j) => j.stage === stage);
  }
);

export const advanceJobStage = form(
  v.object({
    id: v.pipe(v.string(), v.nonEmpty()),
    stage: v.picklist(['folding', 'sewing', 'casing'])
  }),
  async ({ id, stage }) => {
    const hit = jobs.find((j) => j.id === id);
    if (hit) hit.stage = stage;
    for (const activeArg of requested(getJobs)) {
      void getJobs(activeArg).refresh();
    }
    return { updatedId: id, stage };
  }
);

export const toggleUrgent = command(v.pipe(v.string(), v.nonEmpty()), async (id: string) => {
  const hit = jobs.find((j) => j.id === id);
  if (hit) hit.urgent = !hit.urgent;
  for (const activeArg of requested(getJobs)) {
    void getJobs(activeArg).refresh();
  }
});"""),
            ("src/routes/bindery/+page.svelte", "svelte", """<script lang="ts">
  import { advanceJobStage, getJobs, toggleUrgent } from './bindery.remote.ts';

  type FilterStage = 'all' | 'folding' | 'sewing' | 'casing';
  let filter = $state<FilterStage>('all');
</script>

<main class="bindery">
  <header class="bar">
    <div>
      <p class="eyebrow">LEIPZIG BINDERY · FORM.FOR &amp; REQUESTED()</p>
      <h1>Production Queue</h1>
    </div>
    <div class="filters" role="group" aria-label="Stage filter">
      {#each (['all', 'folding', 'sewing', 'casing'] as const) as s (s)}
        <button type="button" class={['chip', filter === s && 'is-on']} onclick={() => (filter = s)}>
          {s}
        </button>
      {/each}
    </div>
  </header>

  <svelte:boundary>
    <div class="list">
      {#each await getJobs(filter) as job (job.id)}
        {const rowForm = advanceJobStage.for(job.id)}
        {let nextStage = $state(job.stage)}
        <article class={['job-row', job.urgent && 'is-urgent']}>
          <div>
            <h2>{job.edition}</h2>
            <p class="sub">{job.id} · {job.copies} copies · current: {job.stage}</p>
          </div>
          <form {...rowForm} class="controls">
            <input {...rowForm.fields.id.as('hidden', job.id)} />
            <select {...rowForm.fields.stage.as('select')} bind:value={nextStage} aria-label="Stage for {job.edition}">
              <option value="folding">folding</option>
              <option value="sewing">sewing</option>
              <option value="casing">casing</option>
            </select>
            <button type="submit">Update stage</button>
            <button type="button" class="ghost" onclick={() => void toggleUrgent(job.id)}>
              {job.urgent ? 'Clear urgent' : 'Mark urgent'}
            </button>
          </form>
        </article>
      {/each}
    </div>

    {#snippet pending()}
      <p class="sub">Loading bindery jobs…</p>
    {/snippet}
  </svelte:boundary>
</main>

<style>
  .bindery {
    --bg: oklch(0.97 0.006 60);
    --ink: oklch(0.2 0.015 50);
    --muted: oklch(0.46 0.015 50);
    --line: oklch(0.86 0.012 60);
    --urgent: oklch(0.54 0.17 30);
    min-height: 100svh;
    padding: clamp(1.5rem, 3vw, 3rem);
    background: var(--bg);
    color: var(--ink);
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
  }
  .bar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 1rem; margin-bottom: 1.5rem; }
  .eyebrow, .sub { margin: 0; font: 500 0.78rem/1.4 'JetBrains Mono', monospace; color: var(--muted); }
  h1 { margin: 0.25rem 0 0; font-size: clamp(1.6rem, 3vw, 2.3rem); }
  .filters { display: flex; gap: 0.5rem; }
  .chip, button, select { padding: 0.5rem 0.85rem; border-radius: 6px; border: 1px solid var(--line); background: oklch(1 0 0); color: var(--ink); font: inherit; cursor: pointer; }
  .chip.is-on { border-color: var(--ink); background: var(--ink); color: oklch(1 0 0); }
  .chip:focus-visible, button:focus-visible, select:focus-visible { outline: 2px solid var(--ink); outline-offset: 2px; }
  .list { display: grid; gap: 0.85rem; }
  .job-row { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 1rem; padding: 1.1rem; border-radius: 10px; border: 1px solid var(--line); background: oklch(1 0 0); }
  .job-row.is-urgent { border-left: 4px solid var(--urgent); }
  .job-row h2 { margin: 0 0 0.25rem; font-size: 1.05rem; }
  .controls { display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; }
  .ghost { background: transparent; }
</style>"""),
        ],
    ))

    # =========================================================================
    # 6. SvelteKit 3.5.2 Env API: src/env.ts (defineEnvVars), $app/env, $app/env/private, $app/env/public
    # =========================================================================
    rows.append(_ss_row(
        "v9_kit35_env_06_define_env_vars_billing",
        "Build a SvelteKit 3.5.2 Multi-Region Billing Status route using the SvelteKit 3 environment API: `defineEnvVars` from `@sveltejs/kit/env` in `src/env.ts` with Valibot 1.6.0 validation, server-only `$app/env/private`, client-safe `$app/env/public`, and runtime flags (`browser`, `building`, `dev`, `version`) from `$app/env`.",
        "Define typed, schema-validated environment variables in `src/env.ts` via `defineEnvVars` from `@sveltejs/kit/env`, marking client-exposed variables with `public: true` and build-inlined flags with `static: true`. Import secrets only inside `+page.server.ts` via `$app/env/private`, expose public config to `+page.svelte` via `$app/env/public`, and inspect `dev`/`version`/`browser` from `$app/env`.",
        "Here is a SvelteKit 3.5.2 Billing Status implementation using `defineEnvVars` (`@sveltejs/kit/env`), `$app/env/private`, `$app/env/public`, and `$app/env`.",
        [
            ("src/env.ts", "ts", """import { defineEnvVars } from '@sveltejs/kit/env';
import * as v from 'valibot';

export const variables = defineEnvVars({
  BILLING_API_URL: {
    schema: v.pipe(v.string(), v.url('BILLING_API_URL must be a valid URL')),
    description: 'Internal settlement gateway base URL'
  },
  BILLING_SIGNING_SECRET: {
    schema: v.pipe(v.string(), v.minLength(16)),
    description: 'Private HMAC signing secret (server-only)'
  },
  PUBLIC_REGION_LABEL: {
    public: true,
    static: true,
    schema: v.optional(v.picklist(['eu-west', 'us-east', 'ap-northeast']), 'eu-west'),
    description: 'Public region badge inlined at build time'
  },
  PUBLIC_STATUS_ORIGIN: {
    public: true,
    schema: v.pipe(v.string(), v.url()),
    description: 'Runtime public status page origin'
  }
});"""),
            ("src/routes/billing/+page.server.ts", "ts", """import type { PageServerLoad } from './$types';
import { building, dev, version } from '$app/env';
import { BILLING_API_URL, BILLING_SIGNING_SECRET } from '$app/env/private';

export const load: PageServerLoad = async () => {
  const configured = BILLING_SIGNING_SECRET.length >= 16;
  const host = new URL(BILLING_API_URL).host;
  return {
    gatewayHost: host,
    signingReady: configured,
    mode: dev ? 'development' : 'production',
    building,
    releaseVersion: version
  };
};"""),
            ("src/routes/billing/+page.svelte", "svelte", """<script lang="ts">
  import type { PageProps } from './$types';
  import { browser, dev, version } from '$app/env';
  import { PUBLIC_REGION_LABEL, PUBLIC_STATUS_ORIGIN } from '$app/env/public';

  let { data }: PageProps = $props();
</script>

<main class="env-panel">
  <p class="eyebrow">SVELTEKIT 3.5.2 · $APP/ENV &amp; DEFINEENVVARS</p>
  <h1>Billing Gateway Health</h1>

  <dl class="facts">
    <div><dt>Region (static public)</dt><dd>{PUBLIC_REGION_LABEL}</dd></div>
    <div><dt>Status Origin (dynamic public)</dt><dd>{PUBLIC_STATUS_ORIGIN}</dd></div>
    <div><dt>Gateway Host (derived server-side)</dt><dd>{data.gatewayHost}</dd></div>
    <div><dt>HMAC Signing</dt><dd>{data.signingReady ? 'Verified' : 'Unconfigured'}</dd></div>
    <div><dt>Runtime</dt><dd>{browser ? 'Browser' : 'SSR'} · {dev ? 'dev' : 'prod'} · {version}</dd></div>
  </dl>
</main>

<style>
  .env-panel {
    --bg: oklch(0.97 0.005 245);
    --ink: oklch(0.19 0.015 245);
    --muted: oklch(0.46 0.015 245);
    --line: oklch(0.86 0.012 245);
    min-height: 100svh;
    padding: clamp(1.5rem, 3vw, 3rem);
    background: var(--bg);
    color: var(--ink);
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
  }
  .eyebrow { margin: 0 0 0.35rem; font: 600 0.72rem/1 'JetBrains Mono', monospace; letter-spacing: 0.12em; color: var(--muted); }
  h1 { margin: 0 0 1.5rem; font-size: clamp(1.7rem, 3vw, 2.4rem); }
  .facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr)); gap: 1rem; margin: 0; }
  .facts div { padding: 1rem 1.15rem; border: 1px solid var(--line); border-radius: 10px; background: oklch(1 0 0); }
  dt { font-size: 0.78rem; color: var(--muted); margin-bottom: 0.35rem; }
  dd { margin: 0; font: 600 0.92rem/1.35 'JetBrains Mono', monospace; word-break: break-word; }
</style>"""),
        ],
    ))

    # =========================================================================
    # 7. SvelteKit 3.5.2 Shallow Routing: goto({ shallow: true, state, persistState, replace, reset }) + preloadData error branch + ReadonlyURL + refreshAll
    # =========================================================================
    rows.append(_ss_row(
        "v9_kit35_nav_07_herbarium_shallow_routing",
        "Build a SvelteKit 3.5.2 Botanical Herbarium Archive implementing shallow drawer routing via `goto(url, { shallow: true, state, persistState: true, reset: false })`, `preloadData` with its SvelteKit 3 `'error'` branch, immutable `page.url` (`new URL(page.url.href)`), `afterNavigate` filtering `nav.shallow`, and `refreshAll()`.",
        "In SvelteKit 3.5.2, shallow routing uses `goto(href, { shallow: true, state, persistState: true, reset: false })`, `preloadData` returns `'loaded' | 'redirect' | 'error'`, and `page.url` is a `ReadonlyURL` that must be cloned via `new URL(page.url.href)` before updating search params. Filter `afterNavigate` analytics by checking `nav.shallow`, and refresh data without wiping `page.state` via `refreshAll()`.",
        "Here is a SvelteKit 3.5.2 Herbarium Archive implementing shallow routing via `goto`, SvelteKit 3 `preloadData` error handling, `ReadonlyURL` cloning, and `refreshAll()`.",
        [
            ("src/app.d.ts", "ts", """declare global {
  namespace App {
    interface PageState {
      drawerSpecimen?: {
        id: string;
        latinName: string;
        locality: string;
        elevationMeters: number;
      };
    }
  }
}

export {};"""),
            ("src/routes/herbarium/+page.svelte", "svelte", """<script lang="ts">
  import { afterNavigate, goto, preloadData, refreshAll } from '$app/navigation';
  import { resolve } from '$app/paths';
  import { page, updated } from '$app/state';
  import type { PageProps } from './$types';

  let { data }: PageProps = $props();
  let drawerError = $state<string | null>(null);
  let lastNavKind = $state('initial');

  afterNavigate((nav) => {
    lastNavKind = nav.shallow ? 'shallow' : 'full';
  });

  async function openSpecimen(event: MouseEvent, id: string): Promise<void> {
    if (event.metaKey || event.ctrlKey || event.shiftKey || window.innerWidth < 680) return;
    event.preventDefault();
    drawerError = null;
    const href = resolve('/herbarium/[id]', { id });
    const pre = await preloadData(href);

    if (pre.type === 'loaded' && pre.status === 200) {
      await goto(href, {
        shallow: true,
        persistState: true,
        reset: false,
        state: { drawerSpecimen: pre.data.specimen }
      });
    } else if (pre.type === 'error') {
      drawerError = `Failed to preload specimen (${pre.status}).`;
    } else {
      await goto(href);
    }
  }

  async function setFamilyFilter(family: string): Promise<void> {
    const nextUrl = new URL(page.url.href);
    if (family === 'all') nextUrl.searchParams.delete('family');
    else nextUrl.searchParams.set('family', family);
    await goto(nextUrl, { replace: true, reset: false });
  }
</script>

<main class="herbarium">
  {#if updated.current}
    <div class="deploy-banner" role="status">
      New herbarium release available. <button type="button" onclick={() => location.reload()}>Reload</button>
    </div>
  {/if}

  <header class="head">
    <div>
      <p class="eyebrow">UPPSALA HERBARIUM · SHALLOW GOTO ({lastNavKind})</p>
      <h1>Alpine Pressed Specimens</h1>
    </div>
    <div class="toolbar">
      {#each ['all', 'Gentianaceae', 'Saxifragaceae'] as fam (fam)}
        <button
          type="button"
          class={['pill', (page.url.searchParams.get('family') ?? 'all') === fam && 'is-active']}
          onclick={() => void setFamilyFilter(fam)}
        >
          {fam}
        </button>
      {/each}
      <button type="button" class="pill" onclick={() => void refreshAll()}>Refresh data</button>
    </div>
  </header>

  {#if drawerError}
    <p class="err" role="alert">{drawerError}</p>
  {/if}

  <ul class="specimen-list">
    {#each data.specimens as item (item.id)}
      <li>
        <a
          href={resolve('/herbarium/[id]', { id: item.id })}
          onclick={(e) => void openSpecimen(e, item.id)}
        >
          <strong>{item.latinName}</strong>
          <span>{item.locality} · {item.elevationMeters} m</span>
        </a>
      </li>
    {/each}
  </ul>

  {#if page.state.drawerSpecimen}
    <aside class="drawer" aria-label="Specimen quick view">
      <div class="drawer-head">
        <h2>{page.state.drawerSpecimen.latinName}</h2>
        <button type="button" onclick={() => history.back()}>Close</button>
      </div>
      <p>Locality: {page.state.drawerSpecimen.locality}</p>
      <p>Elevation: {page.state.drawerSpecimen.elevationMeters} m</p>
    </aside>
  {/if}
</main>

<style>
  .herbarium {
    --bg: oklch(0.968 0.012 115);
    --ink: oklch(0.21 0.02 125);
    --muted: oklch(0.45 0.02 125);
    --line: oklch(0.84 0.018 118);
    min-height: 100svh;
    padding: clamp(1.5rem, 3vw, 3rem);
    background: var(--bg);
    color: var(--ink);
    font-family: 'Cormorant Garamond', Georgia, serif;
  }
  .deploy-banner { padding: 0.6rem 1rem; margin-bottom: 1rem; border: 1px solid var(--ink); border-radius: 8px; font-family: 'Plus Jakarta Sans', sans-serif; font-size: 0.85rem; display: flex; justify-content: space-between; align-items: center; }
  .head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 1rem; margin-bottom: 1.5rem; }
  .eyebrow { margin: 0 0 0.3rem; font: 600 0.72rem/1 'JetBrains Mono', monospace; letter-spacing: 0.11em; color: var(--muted); }
  h1 { margin: 0; font-size: clamp(2rem, 3.8vw, 3rem); }
  .toolbar { display: flex; flex-wrap: wrap; gap: 0.45rem; font-family: 'Plus Jakarta Sans', sans-serif; }
  .pill { padding: 0.45rem 0.85rem; border-radius: 999px; border: 1px solid var(--line); background: oklch(1 0 0); color: var(--ink); cursor: pointer; font-size: 0.85rem; }
  .pill.is-active { background: var(--ink); color: oklch(1 0 0); border-color: var(--ink); }
  .pill:focus-visible, a:focus-visible, button:focus-visible { outline: 2px solid var(--ink); outline-offset: 2px; }
  .specimen-list { list-style: none; padding: 0; margin: 0; display: grid; gap: 0.75rem; }
  .specimen-list a { display: flex; justify-content: space-between; align-items: baseline; gap: 1rem; padding: 1rem 1.2rem; border-radius: 10px; border: 1px solid var(--line); background: oklch(1 0 0); color: inherit; text-decoration: none; }
  .specimen-list strong { font-size: 1.3rem; font-style: italic; }
  .specimen-list span { font: 500 0.82rem/1 'JetBrains Mono', monospace; color: var(--muted); }
  .drawer { position: fixed; inset: 1.5rem 1.5rem 1.5rem auto; width: min(26rem, calc(100vw - 3rem)); padding: 1.5rem; border-radius: 14px; border: 1px solid var(--ink); background: oklch(0.99 0.005 115); box-shadow: 0 24px 60px oklch(0.2 0.02 125 / 0.18); font-family: 'Plus Jakarta Sans', sans-serif; }
  .drawer-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; }
  .err { color: oklch(0.5 0.18 25); font-family: 'Plus Jakarta Sans', sans-serif; }
</style>"""),
        ],
    ))

    # =========================================================================
    # 8. SvelteKit 3.5.2 Forms ($app/forms enhance + applyAction) + Snapshot + PageProps + Response.json
    # =========================================================================
    rows.append(_ss_row(
        "v9_kit35_forms_08_civic_permit_enhance_snapshot",
        "Build a SvelteKit 3.5.2 Civic Permit Application route using `+page.server.ts` actions with Valibot 1.6.0, `$app/forms` (`enhance`, `applyAction`), `PageProps` and `Snapshot<DraftState>` from `./$types`, `beforeNavigate` unsaved-draft guard, and a `+server.ts` endpoint returning `Response.json(...)`.",
        "Use `enhance` and `applyAction` from `$app/forms` for progressive enhancement, preserve in-progress form fields across browser history with `export const snapshot: Snapshot<PermitDraft>`, guard accidental navigation with `beforeNavigate`, and use standard `Response.json(...)` inside `+server.ts` (never deprecated `json()`).",
        "Here is a SvelteKit 3.5.2 Civic Permit Application combining `$app/forms`, `Snapshot`, `PageProps`, `beforeNavigate`, and `Response.json(...)`.",
        [
            ("src/routes/permits/+page.server.ts", "ts", r"""import { fail } from '@sveltejs/kit';
import * as v from 'valibot';
import type { Actions, PageServerLoad } from './$types';

const PermitSchema = v.object({
  parcelId: v.pipe(v.string(), v.regex(/^[A-Z]{2}-\d{4}$/, 'Parcel format must be AA-0000')),
  applicant: v.pipe(v.string(), v.trim(), v.minLength(3, 'Applicant name required')),
  scope: v.pipe(v.string(), v.trim(), v.minLength(12, 'Describe scope in at least 12 characters'))
});

export const load: PageServerLoad = async () => ({
  district: 'District 04 · Waterfront',
  reviewSlaDays: 5
});

export const actions: Actions = {
  submit: async ({ request }) => {
    const fd = await request.formData();
    const parsed = v.safeParse(PermitSchema, {
      parcelId: String(fd.get('parcelId') ?? ''),
      applicant: String(fd.get('applicant') ?? ''),
      scope: String(fd.get('scope') ?? '')
    });
    if (!parsed.success) {
      return fail(400, { error: parsed.issues[0]?.message ?? 'Invalid permit submission' });
    }
    return { submitted: true, reference: `PRM-${parsed.output.parcelId}` };
  }
};"""),
            ("src/routes/permits/status/+server.ts", "ts", """import type { RequestHandler } from './$types';

export const GET: RequestHandler = async ({ url }) => {
  const ref = url.searchParams.get('ref') ?? 'UNKNOWN';
  return Response.json(
    { reference: ref, status: 'queued', checkedAt: new Date().toISOString() },
    { headers: { 'cache-control': 'no-store' } }
  );
};"""),
            ("src/routes/permits/+page.svelte", "svelte", """<script lang="ts">
  import { applyAction, enhance } from '$app/forms';
  import { beforeNavigate } from '$app/navigation';
  import type { PageProps, Snapshot } from './$types';

  let { data, form }: PageProps = $props();

  let parcelId = $state('');
  let applicant = $state('');
  let scope = $state('');
  let submitting = $state(false);
  const dirty = $derived(Boolean(parcelId || applicant || scope) && !form?.submitted);

  export const snapshot: Snapshot<{ parcelId: string; applicant: string; scope: string }> = {
    capture: () => ({ parcelId, applicant, scope }),
    restore: (saved) => {
      parcelId = saved.parcelId;
      applicant = saved.applicant;
      scope = saved.scope;
    }
  };

  beforeNavigate((nav) => {
    if (dirty && !nav.shallow && !window.confirm('Discard unsaved permit draft?')) {
      nav.cancel();
    }
  });
</script>

<main class="permit-page">
  <p class="eyebrow">{data.district} · {data.reviewSlaDays}-DAY SLA</p>
  <h1>Building Permit Filing</h1>

  <form
    method="POST"
    action="?/submit"
    use:enhance={() => {
      submitting = true;
      return async ({ result, update }) => {
        submitting = false;
        await applyAction(result);
        if (result.type === 'success') {
          await update({ reset: true });
        }
      };
    }}
  >
    <label>
      <span>Parcel ID</span>
      <input name="parcelId" bind:value={parcelId} placeholder="WF-2048" required />
    </label>
    <label>
      <span>Applicant</span>
      <input name="applicant" bind:value={applicant} required />
    </label>
    <label>
      <span>Work Scope</span>
      <textarea name="scope" rows="3" bind:value={scope} required></textarea>
    </label>
    {#if form?.error}
      <p class="err" role="alert">{form.error}</p>
    {/if}
    {#if form?.submitted}
      <p class="ok" role="status">Filed cleanly under reference {form.reference}.</p>
    {/if}
    <button type="submit" disabled={submitting}>
      {submitting ? 'Submitting…' : 'Submit application'}
    </button>
  </form>
</main>

<style>
  .permit-page {
    --bg: oklch(0.97 0.004 260);
    --ink: oklch(0.2 0.015 260);
    --muted: oklch(0.45 0.015 260);
    --line: oklch(0.85 0.01 260);
    max-width: 42rem;
    margin: 0 auto;
    padding: clamp(1.5rem, 4vw, 3rem);
    color: var(--ink);
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
  }
  .eyebrow { margin: 0 0 0.35rem; font: 600 0.72rem/1 'JetBrains Mono', monospace; letter-spacing: 0.1em; color: var(--muted); }
  h1 { margin: 0 0 1.4rem; font-size: clamp(1.7rem, 3vw, 2.2rem); }
  form { display: grid; gap: 1rem; }
  label { display: grid; gap: 0.35rem; font-size: 0.88rem; font-weight: 600; }
  input, textarea { padding: 0.65rem 0.8rem; border: 1px solid var(--line); border-radius: 6px; font: inherit; }
  input:focus-visible, textarea:focus-visible, button:focus-visible { outline: 2px solid var(--ink); outline-offset: 2px; }
  button { justify-self: start; padding: 0.7rem 1.2rem; border-radius: 6px; border: 1px solid var(--ink); background: var(--ink); color: oklch(1 0 0); font-weight: 600; cursor: pointer; }
  .err { color: oklch(0.5 0.18 25); margin: 0; }
  .ok { color: oklch(0.42 0.13 155); margin: 0; font-weight: 600; }
</style>"""),
        ],
    ))

    # =========================================================================
    # 9. SvelteKit 3.5.2 Hooks (`@sveltejs/kit/hooks`), Params (`@sveltejs/kit/params`), Security (`paths.origin`, `csrf.trustedOrigins`)
    # =========================================================================
    rows.append(_ss_row(
        "v9_kit35_hooks_09_gateway_hooks_and_params",
        "Author a SvelteKit 3.5.2 security & routing layer using `@sveltejs/kit/hooks` (`Handle`, `HandleServerError`, `Reroute`, `sequence`), `@sveltejs/kit/params` (`defineParams` for ISO date validation), and `vite.config.ts` with `paths.origin` and `csrf.trustedOrigins`.",
        "In SvelteKit 3.5.2, hook types (`Handle`, `HandleServerError`, `Reroute`) live in `@sveltejs/kit/hooks` alongside `sequence`, param matchers use `defineParams` from `@sveltejs/kit/params`, and `vite.config.ts` configures `paths.origin` and `csrf.trustedOrigins` instead of removed options. Add an `init` server hook and safe `isHttpError` handling.",
        "Here is a SvelteKit 3.5.2 hooks, param-matcher, and security configuration module using `@sveltejs/kit/hooks`, `@sveltejs/kit/params`, and `vite.config.ts`.",
        [
            ("vite.config.ts", "ts", """import { defineConfig } from 'vite-plus';
import { sveltekit } from '@sveltejs/kit/vite';
import adapter from '@sveltejs/adapter-auto';

export default defineConfig({
  plugins: [
    sveltekit({
      adapter: adapter(),
      paths: { origin: 'https://portal.nordic-transit.example' },
      csrf: { trustedOrigins: ['https://sso.nordic-transit.example'] },
      version: { pollInterval: 300_000 }
    })
  ]
});"""),
            ("src/hooks.server.ts", "ts", """import { isHttpError } from '@sveltejs/kit';
import { sequence, type Handle, type HandleServerError, type ServerInit } from '@sveltejs/kit/hooks';

export const init: ServerInit = async () => {
  // Warm server-side schema caches once on boot
};

const attachSecurityHeaders: Handle = async ({ event, resolve }) => {
  const response = await resolve(event);
  response.headers.set('x-content-type-options', 'nosniff');
  response.headers.set('referrer-policy', 'strict-origin-when-cross-origin');
  return response;
};

const attachRequestId: Handle = async ({ event, resolve }) => {
  event.locals.requestId = crypto.randomUUID();
  return resolve(event);
};

export const handle: Handle = sequence(attachRequestId, attachSecurityHeaders);

export const handleError: HandleServerError = ({ error, event }) => {
  const status = isHttpError(error) ? error.status : 500;
  return {
    message: status === 404 ? 'Resource not found' : 'Internal gateway error',
    requestId: event.locals.requestId ?? 'unassigned'
  };
};"""),
            ("src/hooks.ts", "ts", """import type { Reroute } from '@sveltejs/kit/hooks';

const localizedPaths: Record<string, string> = {
  '/tidtabell': '/schedules',
  '/stasjoner': '/stations'
};

export const reroute: Reroute = ({ url }) => {
  return localizedPaths[url.pathname] ?? url.pathname;
};"""),
            ("src/params/isoDate.ts", "ts", r"""import { defineParams } from '@sveltejs/kit/params';

export const match = defineParams((param) => /^\d{4}-\d{2}-\d{2}$/.test(param));"""),
        ],
    ))

    # =========================================================================
    # 10. SvelteKit 3.5.2 Service Worker (`$app/service-worker`, `$app/manifest`, `$app/env`, `$app/paths`, `$app/tsconfig/service-worker`)
    # =========================================================================
    rows.append(_ss_row(
        "v9_kit35_sw_10_offline_field_pwa",
        "Author a SvelteKit 3.5.2 Offline Field Inspection Service Worker using `$app/service-worker`, `$app/manifest` (`assets`, `immutable`, `prerendered`), `$app/env` (`version`), `$app/paths` (`asset`, `resolve`), proper `no-store` exclusion for `query.live` streams, and the split `tsconfig.json` / `src/service-worker/tsconfig.json` setup extending `$app/tsconfig` and `$app/tsconfig/service-worker`.",
        "SvelteKit 3.5.2 replaces the old service-worker module with `$app/service-worker`, `$app/manifest` (`assets`, `immutable`, `prerendered`), `$app/env` (`version`), and `$app/paths` (`asset`, `resolve`). Exclude `src/service-worker` from the root `tsconfig.json` (which extends `$app/tsconfig`) and add `src/service-worker/tsconfig.json` extending `$app/tsconfig/service-worker`. Crucially, never cache responses whose `Cache-Control` includes `no-store` so `query.live` streams are never held open.",
        "Here is a SvelteKit 3.5.2 offline service worker with split `$app/tsconfig` project configs and safe `no-store` live-stream exclusion.",
        [
            ("tsconfig.json", "json", """{
  "extends": "$app/tsconfig",
  "include": ["src", "test", "*"],
  "exclude": ["src/service-worker"]
}"""),
            ("src/service-worker/tsconfig.json", "json", """{
  "extends": "$app/tsconfig/service-worker"
}"""),
            ("src/service-worker/index.ts", "ts", """/// <reference no-default-lib="true"/>
/// <reference lib="esnext" />
/// <reference lib="webworker" />
import { version } from '$app/env';
import { assets, immutable, prerendered } from '$app/manifest';
import { asset, resolve } from '$app/paths';
import { self } from '$app/service-worker';

const CACHE_NAME = `field-inspect-${version}`;
const PRECACHE_URLS = [
  ...immutable.map((file) => asset(file)),
  ...assets.map((file) => asset(file)),
  ...prerendered.map((path) => resolve(path))
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(PRECACHE_URLS))
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then(async (keys) => {
      for (const key of keys) {
        if (key !== CACHE_NAME) await caches.delete(key);
      }
    })
  );
});

self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return;

  event.respondWith(
    (async () => {
      const cache = await caches.open(CACHE_NAME);
      const cached = await cache.match(event.request);
      if (cached) return cached;

      const response = await fetch(event.request);
      const cacheControl = response.headers.get('cache-control') ?? '';
      // Never cache `no-store` responses (such as SvelteKit `query.live` streams)
      if (response.ok && response.type === 'basic' && !cacheControl.includes('no-store')) {
        void cache.put(event.request, response.clone());
      }
      return response;
    })()
  );
});"""),
        ],
    ))

    # =========================================================================
    # 11. SvelteKit 3.5.2 onNavigate View Transitions + LayoutProps + asset() Editorial Gallery
    # =========================================================================
    rows.append(_ss_row(
        "v9_kit35_vt_11_editorial_view_transitions",
        "Build a SvelteKit 3.5.2 Editorial Monograph Layout using `onNavigate` with the native View Transitions API (skipping shallow and reduced-motion navigations), `LayoutProps` from `./$types`, `resolve`/`asset` from `$app/paths`, and `page` from `$app/state`.",
        "Use `LayoutProps` in `+layout.svelte` with `{@render children()}`. Inside `onNavigate`, skip when `navigation.shallow` is true or when `prefers-reduced-motion: reduce` matches, otherwise wrap `navigation.complete` inside `document.startViewTransition`. Mark active nav links with `aria-current` derived from `page.url.pathname` and `resolve(...)`.",
        "Here is a SvelteKit 3.5.2 Editorial Monograph layout with `onNavigate` View Transitions, `LayoutProps`, `$app/paths`, and `$app/state`.",
        [
            ("src/routes/+layout.svelte", "svelte", """<script lang="ts">
  import { onNavigate } from '$app/navigation';
  import { asset, resolve } from '$app/paths';
  import { page } from '$app/state';
  import type { LayoutProps } from './$types';

  let { children }: LayoutProps = $props();

  onNavigate((navigation) => {
    if (navigation.shallow) return;
    if (!document.startViewTransition) return;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

    return new Promise<void>((done) => {
      document.startViewTransition(async () => {
        done();
        await navigation.complete;
      });
    });
  });

  const navItems = [
    { label: 'Index', href: resolve('/') },
    { label: 'Monographs', href: resolve('/monographs') },
    { label: 'Colophon', href: resolve('/colophon') }
  ] as const;
</script>

<div class="shell">
  <header class="masthead">
    <a class="brand" href={resolve('/')}>
      <img src={asset('brand/mark.svg')} alt="" width="24" height="24" />
      <span>VERLAG NORD</span>
    </a>
    <nav aria-label="Primary">
      {#each navItems as item (item.href)}
        <a
          href={item.href}
          aria-current={page.url.pathname === item.href ? 'page' : undefined}
          class={['nav-link', page.url.pathname === item.href && 'is-current']}
        >
          {item.label}
        </a>
      {/each}
    </nav>
  </header>

  <main class="stage">
    {@render children()}
  </main>
</div>

<style>
  .shell {
    --bg: oklch(0.965 0.008 85);
    --ink: oklch(0.18 0.012 70);
    --muted: oklch(0.45 0.012 70);
    --line: oklch(0.84 0.014 82);
    min-height: 100svh;
    background: var(--bg);
    color: var(--ink);
    font-family: 'Instrument Serif', Georgia, serif;
  }
  .masthead {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 1.1rem clamp(1.25rem, 4vw, 3rem);
    border-bottom: 1px solid var(--line);
    view-transition-name: masthead;
  }
  .brand { display: inline-flex; align-items: center; gap: 0.6rem; text-decoration: none; color: inherit; font: 600 0.8rem/1 'JetBrains Mono', monospace; letter-spacing: 0.14em; }
  nav { display: flex; gap: 1.25rem; font-family: 'Plus Jakarta Sans', system-ui, sans-serif; font-size: 0.9rem; }
  .nav-link { text-decoration: none; color: var(--muted); padding-bottom: 0.2rem; border-bottom: 2px solid transparent; }
  .nav-link.is-current { color: var(--ink); border-bottom-color: var(--ink); }
  .nav-link:focus-visible, .brand:focus-visible { outline: 2px solid var(--ink); outline-offset: 3px; }
  .stage { padding: clamp(1.5rem, 4vw, 3.5rem); }
</style>"""),
        ],
    ))

    # =========================================================================
    # 12. Remote Functions: Multipart File Upload Form + Radio/Checkbox 3-arg .as()
    # =========================================================================
    rows.append(_ss_row(
        "v9_kit35_rf_12_clinical_intake_multipart_form",
        "Build a SvelteKit 3.5.2 Clinical Sample Intake page using `$app/server` `form(...)` with nested Valibot 1.6.0 objects/arrays, `v.file()`, `enctype=\"multipart/form-data\"`, and 3-argument `.as('radio', opt, checked)` / `.as('checkbox', tag, checked)` field helpers.",
        "Define a Valibot schema with nested `specimen` object, `v.file()` attachment, `priority` picklist, and `hazards` string array. In `+page.svelte`, destructure `intakeForm.fields`, pass `enctype=\"multipart/form-data\"`, bind radio options with `.as('radio', opt, currentPriority === opt)` and array checkboxes with `.as('checkbox', h, selectedHazards.includes(h))`, and render `.issues()` cleanly.",
        "Here is a SvelteKit 3.5.2 Clinical Sample Intake form with nested Valibot fields, `v.file()`, multipart upload, and 3-argument `.as()` radio/checkbox bindings.",
        [
            ("src/routes/intake/intake.remote.ts", "ts", r"""import * as v from 'valibot';
import { form } from '$app/server';

const IntakeSchema = v.object({
  batchCode: v.pipe(v.string(), v.regex(/^BIO-\d{5}$/, 'Use BIO-00000 format')),
  specimen: v.object({
    temperatureC: v.pipe(v.number(), v.minValue(-80), v.maxValue(25)),
    volumeMl: v.pipe(v.number(), v.minValue(0.5), v.maxValue(500))
  }),
  priority: v.picklist(['routine', 'stat']),
  hazards: v.optional(v.array(v.picklist(['biohazard', 'light-sensitive', 'cryogenic'])), []),
  manifestPdf: v.file('Attach lab manifest file')
});

export const registerSample = form(IntakeSchema, async (payload) => {
  return {
    accepted: true,
    batchCode: payload.batchCode,
    bytes: payload.manifestPdf.size,
    priority: payload.priority,
    hazardCount: payload.hazards.length
  };
});"""),
            ("src/routes/intake/+page.svelte", "svelte", """<script lang="ts">
  import { registerSample } from './intake.remote.ts';

  const { batchCode, specimen, priority, hazards, manifestPdf } = registerSample.fields;
  const defaultPriority = 'routine';
  const defaultHazards: string[] = ['cryogenic'];
</script>

<main class="intake">
  <p class="eyebrow">CLINICAL CORE LAB · MULTIPART REMOTE FORM</p>
  <h1>Sample Intake Manifest</h1>

  <form {...registerSample} enctype="multipart/form-data" class="form-grid">
    <label class="field">
      <span>Batch Code</span>
      <input {...batchCode.as('text')} placeholder="BIO-10492" />
      {#each batchCode.issues() ?? [] as issue (issue.message)}
        <p class="err" role="alert">{issue.message}</p>
      {/each}
    </label>

    <div class="two-col">
      <label class="field">
        <span>Storage Temp (°C)</span>
        <input {...specimen.temperatureC.as('number', -20)} step="0.5" />
      </label>
      <label class="field">
        <span>Volume (mL)</span>
        <input {...specimen.volumeMl.as('number', 12)} step="0.5" />
      </label>
    </div>

    <fieldset class="group">
      <legend>Processing Priority</legend>
      {#each (['routine', 'stat'] as const) as opt (opt)}
        <label class="inline">
          <input {...priority.as('radio', opt, defaultPriority === opt)} />
          <span>{opt.toUpperCase()}</span>
        </label>
      {/each}
    </fieldset>

    <fieldset class="group">
      <legend>Handling Flags</legend>
      {#each (['biohazard', 'light-sensitive', 'cryogenic'] as const) as flag (flag)}
        <label class="inline">
          <input {...hazards.as('checkbox', flag, defaultHazards.includes(flag))} />
          <span>{flag}</span>
        </label>
      {/each}
    </fieldset>

    <label class="field">
      <span>Chain-of-Custody PDF</span>
      <input {...manifestPdf.as('file')} accept="application/pdf" />
      {#each manifestPdf.issues() ?? [] as issue (issue.message)}
        <p class="err" role="alert">{issue.message}</p>
      {/each}
    </label>

    <button type="submit">Register sample batch</button>
  </form>
</main>

<style>
  .intake {
    --bg: oklch(0.97 0.006 210);
    --ink: oklch(0.19 0.018 220);
    --muted: oklch(0.45 0.018 220);
    --line: oklch(0.85 0.014 215);
    max-width: 44rem;
    margin: 0 auto;
    padding: clamp(1.5rem, 4vw, 3rem);
    color: var(--ink);
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
  }
  .eyebrow { margin: 0 0 0.35rem; font: 600 0.72rem/1 'JetBrains Mono', monospace; letter-spacing: 0.1em; color: var(--muted); }
  h1 { margin: 0 0 1.35rem; font-size: clamp(1.6rem, 3vw, 2.2rem); }
  .form-grid { display: grid; gap: 1.1rem; }
  .two-col { display: grid; grid-template-columns: repeat(2, 1fr); gap: 1rem; }
  .field { display: grid; gap: 0.35rem; font-size: 0.88rem; font-weight: 600; }
  input[type='text'], input[type='number'], input[type='file'] { padding: 0.6rem 0.75rem; border: 1px solid var(--line); border-radius: 6px; font: inherit; background: oklch(1 0 0); }
  .group { border: 1px solid var(--line); border-radius: 8px; padding: 0.85rem 1rem; display: flex; flex-wrap: wrap; gap: 1rem; margin: 0; }
  legend { font-size: 0.8rem; font-weight: 700; padding: 0 0.35rem; color: var(--muted); }
  .inline { display: inline-flex; align-items: center; gap: 0.45rem; font-size: 0.9rem; cursor: pointer; }
  button { justify-self: start; padding: 0.7rem 1.25rem; border-radius: 6px; border: 1px solid var(--ink); background: var(--ink); color: oklch(1 0 0); font-weight: 600; cursor: pointer; }
  button:focus-visible, input:focus-visible { outline: 2px solid var(--ink); outline-offset: 2px; }
  .err { margin: 0; color: oklch(0.5 0.18 25); font-size: 0.82rem; }
</style>"""),
        ],
    ))

    # =========================================================================
    # 13–18. `forge-acp` PLAN MODE (`propose_plan`) — 6 Distinct SvelteKit 3.5.2 Plans
    # =========================================================================
    rows.append(_acp_plan_row(
        "v9_kit35_plan_13_remote_functions_adoption",
        "/workspace/cargo-portal",
        "package.json\nvite.config.ts\nsrc/routes/shipments/+page.svelte\nsrc/routes/shipments/+page.server.ts",
        "Plan how to adopt SvelteKit 3.5.2 Remote Functions (`query.batch` + `form` + single-flight updates) for the shipments table without breaking existing SSR.",
        {
            "vite.config.ts": "import { defineConfig } from 'vite-plus';\nimport { sveltekit } from '@sveltejs/kit/vite';\nimport adapter from '@sveltejs/adapter-auto';\n\nexport default defineConfig({\n  plugins: [sveltekit({ adapter: adapter() })]\n});",
            "src/routes/shipments/+page.server.ts": "import type { PageServerLoad } from './$types';\nexport const load: PageServerLoad = async () => ({ shipmentIds: ['SHP-1', 'SHP-2'] });",
        },
        "Adopt Remote Functions for Shipments",
        "- Enable `compilerOptions.experimental.async` and `experimental.remoteFunctions` in `vite.config.ts`.\n- Add `src/routes/shipments/shipments.remote.ts` with `query.batch` (Valibot-validated) and `form`.\n- Wrap async list rendering in `<svelte:boundary>` with `pending`/`failed` snippets.\n- Verify via `svelte-check --tsgo`, `vp lint`, and `vp build`.",
        [
            {"content": "Enable experimental async and remoteFunctions in vite.config.ts", "priority": "high", "status": "pending"},
            {"content": "Create src/routes/shipments/shipments.remote.ts with query.batch and form", "priority": "high", "status": "pending"},
            {"content": "Update src/routes/shipments/+page.svelte with <svelte:boundary> and single-flight updates", "priority": "high", "status": "pending"},
            {"content": "Run svelte-check --tsgo, vp lint, and vp build to certify zero errors", "priority": "medium", "status": "pending"},
        ],
        "Inspect the workspace layout, `vite.config.ts`, and `src/routes/shipments/+page.server.ts` first so the plan references real paths and current plugin options.",
        "Now call `propose_plan` with a crisp title, concise 4-bullet summary, and ordered implementation steps covering `vite.config.ts`, `shipments.remote.ts`, `<svelte:boundary>`, and verification.",
        "I inspected `vite.config.ts` and `src/routes/shipments/+page.server.ts` and published the Remote Functions adoption plan for your approval.",
    ))

    rows.append(_acp_plan_row(
        "v9_kit35_plan_14_define_env_vars_architecture",
        "/workspace/telemetry-cloud",
        "package.json\nvite.config.ts\nsrc/hooks.server.ts\nsrc/routes/+page.server.ts",
        "We need schema-validated runtime & build-time environment configuration in SvelteKit 3.5.2. Inspect the repo and propose an implementation plan.",
        {
            "package.json": '{\n  "name": "telemetry-cloud",\n  "type": "module",\n  "engines": { "node": ">=26.15.0" },\n  "dependencies": { "valibot": "1.6.0" },\n  "devDependencies": { "@sveltejs/kit": "3.5.2", "svelte": "5.60.2", "vite-plus": "1.10.0" }\n}',
            "src/hooks.server.ts": "import type { Handle } from '@sveltejs/kit/hooks';\nexport const handle: Handle = ({ event, resolve }) => resolve(event);",
        },
        "Add Typed SvelteKit 3 Environment Config",
        "- Create `src/env.ts` exporting `variables = defineEnvVars(...)` from `@sveltejs/kit/env` with Valibot schemas.\n- Separate private server secrets (`$app/env/private`) from public flags (`$app/env/public`).\n- Use `$app/env` (`dev`, `building`, `version`) for build/runtime branching.\n- Verify strict types with `svelte-check --tsgo`.",
        [
            {"content": "Author src/env.ts using defineEnvVars and Valibot 1.6.0 schemas", "priority": "high", "status": "pending"},
            {"content": "Wire server-only secrets via $app/env/private in +page.server.ts", "priority": "high", "status": "pending"},
            {"content": "Expose client-safe config via $app/env/public and $app/env in UI routes", "priority": "medium", "status": "pending"},
            {"content": "Run svelte-check --tsgo and vp build to confirm strict module boundaries", "priority": "medium", "status": "pending"},
        ],
        "Read `package.json` and `src/hooks.server.ts` to verify Valibot 1.6.0 and SvelteKit 3.5.2 are installed before proposing `src/env.ts`.",
        "Call `propose_plan` covering `src/env.ts` (`defineEnvVars`), `$app/env/private`, `$app/env/public`, `$app/env`, and `svelte-check --tsgo` verification.",
        "Plan proposed after verifying Valibot 1.6.0 and SvelteKit 3.5.2 in `package.json`. Approve to proceed into Code mode.",
    ))

    rows.append(_acp_plan_row(
        "v9_kit35_plan_15_shallow_drawer_and_view_transitions",
        "/workspace/archive-press",
        "src/app.d.ts\nsrc/routes/+layout.svelte\nsrc/routes/issues/+page.svelte",
        "Plan a shallow-routed issue preview drawer with `onNavigate` View Transitions and keyboard-accessible focus return.",
        {
            "src/app.d.ts": "declare global {\n  namespace App {\n    interface PageState {}\n  }\n}\nexport {};",
            "src/routes/+layout.svelte": "<script lang=\"ts\">\n  import type { LayoutProps } from './$types';\n  let { children }: LayoutProps = $props();\n</script>\n{@render children()}",
        },
        "Implement Shallow Drawer and View Transitions",
        "- Extend `App.PageState` in `src/app.d.ts` with typed `selectedIssue` state.\n- Wire `preloadData` (handling `loaded` and `error` branches) + `goto(href, { shallow: true, state, persistState: true, reset: false })`.\n- Add `onNavigate` View Transitions in `src/routes/+layout.svelte`, skipping `navigation.shallow` and reduced motion.\n- Verify desktop and mobile viewports with `vp build` and `verify_browser`.",
        [
            {"content": "Add typed selectedIssue to App.PageState in src/app.d.ts", "priority": "high", "status": "pending"},
            {"content": "Implement preloadData + shallow goto drawer in src/routes/issues/+page.svelte", "priority": "high", "status": "pending"},
            {"content": "Add reduced-motion-safe onNavigate View Transitions in src/routes/+layout.svelte", "priority": "medium", "status": "pending"},
            {"content": "Run svelte-check --tsgo, vp build, and verify_browser", "priority": "medium", "status": "pending"},
        ],
        "Inspect `src/app.d.ts` and `src/routes/+layout.svelte` first to confirm existing `PageState` and `LayoutProps` definitions.",
        "Publish the grounded implementation plan via `propose_plan`.",
        "Published the shallow routing + View Transitions plan based on `src/app.d.ts` and `src/routes/+layout.svelte`.",
    ))

    rows.append(_acp_plan_row(
        "v9_kit35_plan_16_offline_service_worker_split_tsconfig",
        "/workspace/field-survey",
        "tsconfig.json\nvite.config.ts\nsrc/routes/+page.svelte",
        "Plan an offline precaching service worker for SvelteKit 3.5.2 with separate service-worker TypeScript project config and safe exclusion of `query.live` streams.",
        {
            "tsconfig.json": '{\n  "extends": "$app/tsconfig",\n  "include": ["src", "test", "*"]\n}',
            "vite.config.ts": "import { defineConfig } from 'vite-plus';\nimport { sveltekit } from '@sveltejs/kit/vite';\nimport adapter from '@sveltejs/adapter-static';\nexport default defineConfig({ plugins: [sveltekit({ adapter: adapter() })] });",
        },
        "Add SvelteKit 3 Offline Service Worker",
        "- Exclude `src/service-worker` from root `tsconfig.json` and add `src/service-worker/tsconfig.json` extending `$app/tsconfig/service-worker`.\n- Author `src/service-worker/index.ts` using `$app/service-worker`, `$app/manifest`, `$app/env`, and `$app/paths`.\n- Skip caching any `Cache-Control: no-store` response to protect `query.live` streams.\n- Verify with `svelte-check --tsgo` and `vp build`.",
        [
            {"content": "Update root tsconfig.json to exclude src/service-worker", "priority": "high", "status": "pending"},
            {"content": "Create src/service-worker/tsconfig.json extending $app/tsconfig/service-worker", "priority": "high", "status": "pending"},
            {"content": "Implement src/service-worker/index.ts with $app/manifest precache and no-store guard", "priority": "high", "status": "pending"},
            {"content": "Run svelte-check --tsgo and vp build", "priority": "medium", "status": "pending"},
        ],
        "Inspect `tsconfig.json` and `vite.config.ts` to verify `$app/tsconfig` extension and adapter setup.",
        "Call `propose_plan` with the exact split-tsconfig and `$app/service-worker` steps.",
        "Published the offline service worker plan after inspecting `tsconfig.json` and `vite.config.ts`.",
    ))

    # =========================================================================
    # 17–24. `forge-acp` SURGICAL HANDOFF (`read_file` -> `edit_file` -> `run_command`) — 8 Distinct Continuations
    # =========================================================================
    rows.append(_acp_handoff_row(
        "v9_kit35_handoff_17_readonly_url_and_preload_error",
        "/workspace/rail-freight",
        "src/routes/trains/+page.svelte\npackage.json",
        "The previous agent left a type error in `src/routes/trains/+page.svelte` because `page.url` is readonly in SvelteKit 3.5.2 and `preloadData` does not handle the `'error'` result. Fix it surgically and verify `svelte-check --tsgo`.",
        {
            "src/routes/trains/+page.svelte": """<script lang="ts">
  import { goto, preloadData } from '$app/navigation';
  import { resolve } from '$app/paths';
  import { page } from '$app/state';

  let loadNotice = $state('');

  async function applySort(col: string): Promise<void> {
    page.url.searchParams.set('sort', col);
    await goto(page.url, { replace: true, reset: false });
  }

  async function previewTrain(code: string): Promise<void> {
    const href = resolve('/trains/[code]', { code });
    const res = await preloadData(href);
    if (res.type === 'loaded') {
      await goto(href, { shallow: true, state: { train: res.data } });
    }
  }
</script>

<button type="button" onclick={() => void applySort('eta')}>Sort by ETA</button>
<button type="button" onclick={() => void previewTrain('FR-402')}>Preview FR-402</button>
{#if loadNotice}<p role="alert">{loadNotice}</p>{/if}""",
        },
        [
            "Clone ReadonlyURL via new URL(page.url.href) before mutating searchParams",
            "Handle preloadData 'error' branch with user-visible feedback",
            "Verify zero errors with svelte-check --tsgo",
        ],
        [
            (
                "src/routes/trains/+page.svelte",
                """  async function applySort(col: string): Promise<void> {
    page.url.searchParams.set('sort', col);
    await goto(page.url, { replace: true, reset: false });
  }

  async function previewTrain(code: string): Promise<void> {
    const href = resolve('/trains/[code]', { code });
    const res = await preloadData(href);
    if (res.type === 'loaded') {
      await goto(href, { shallow: true, state: { train: res.data } });
    }
  }""",
                """  async function applySort(col: string): Promise<void> {
    const nextUrl = new URL(page.url.href);
    nextUrl.searchParams.set('sort', col);
    await goto(nextUrl, { replace: true, reset: false });
  }

  async function previewTrain(code: string): Promise<void> {
    loadNotice = '';
    const href = resolve('/trains/[code]', { code });
    const res = await preloadData(href);
    if (res.type === 'loaded' && res.status === 200) {
      await goto(href, { shallow: true, state: { train: res.data } });
    } else if (res.type === 'error') {
      loadNotice = `Unable to preview ${code} (HTTP ${res.status}).`;
    } else {
      await goto(href);
    }
  }""",
            )
        ],
        [],
        "pnpm run check && pnpm run lint",
        "svelte-check found 0 errors and 0 warnings\nFound 0 warnings and 0 errors.",
        "Fixed `src/routes/trains/+page.svelte` by cloning `page.url` with `new URL(page.url.href)` before updating `searchParams` and handling the `'error'` and fallback branches of `preloadData`. `pnpm run check && pnpm run lint` passed with 0 errors and 0 warnings.",
        "Discover workspace files and read `src/routes/trains/+page.svelte` to inspect the exact lines causing the `ReadonlyURL` type error and missing `preloadData` error branch.",
        "Apply one surgical `edit_file` replacement cloning `new URL(page.url.href)` and adding explicit `res.type === 'error'` handling while preserving the existing component layout.",
        "Run `pnpm run check && pnpm run lint` to confirm `svelte-check --tsgo` and `vp lint` both pass with zero diagnostics.",
    ))

    rows.append(_acp_handoff_row(
        "v9_kit35_handoff_18_add_define_env_vars_and_hooks",
        "/workspace/solar-dispatch",
        "src/hooks.server.ts\nsrc/routes/api/health/+server.ts",
        "Continue this SvelteKit 3.5.2 project: add `src/env.ts` using `defineEnvVars` from `@sveltejs/kit/env` with Valibot validation, wire `PUBLIC_CLUSTER_ID` into `/api/health` returning `Response.json(...)`, and add a security headers hook via `sequence` from `@sveltejs/kit/hooks`.",
        {
            "src/hooks.server.ts": """import type { Handle } from '@sveltejs/kit/hooks';

export const handle: Handle = async ({ event, resolve }) => {
  event.locals.startedAt = Date.now();
  return resolve(event);
};""",
            "src/routes/api/health/+server.ts": """import type { RequestHandler } from './$types';

export const GET: RequestHandler = async () => {
  return Response.json({ ok: true });
};""",
        },
        [
            "Create src/env.ts with defineEnvVars and Valibot schemas",
            "Compose security headers in src/hooks.server.ts using sequence from @sveltejs/kit/hooks",
            "Return PUBLIC_CLUSTER_ID and version in src/routes/api/health/+server.ts",
            "Run pnpm run check && pnpm run build",
        ],
        [
            (
                "src/hooks.server.ts",
                """import type { Handle } from '@sveltejs/kit/hooks';

export const handle: Handle = async ({ event, resolve }) => {
  event.locals.startedAt = Date.now();
  return resolve(event);
};""",
                """import { sequence, type Handle } from '@sveltejs/kit/hooks';

const stampTiming: Handle = async ({ event, resolve }) => {
  event.locals.startedAt = Date.now();
  return resolve(event);
};

const securityHeaders: Handle = async ({ event, resolve }) => {
  const res = await resolve(event);
  res.headers.set('x-content-type-options', 'nosniff');
  return res;
};

export const handle: Handle = sequence(stampTiming, securityHeaders);""",
            ),
            (
                "src/routes/api/health/+server.ts",
                """import type { RequestHandler } from './$types';

export const GET: RequestHandler = async () => {
  return Response.json({ ok: true });
};""",
                """import type { RequestHandler } from './$types';
import { version } from '$app/env';
import { PUBLIC_CLUSTER_ID } from '$app/env/public';

export const GET: RequestHandler = async () => {
  return Response.json(
    { ok: true, cluster: PUBLIC_CLUSTER_ID, version },
    { headers: { 'cache-control': 'no-store' } }
  );
};""",
            ),
        ],
        [
            (
                "src/env.ts",
                """import { defineEnvVars } from '@sveltejs/kit/env';
import * as v from 'valibot';

export const variables = defineEnvVars({
  PUBLIC_CLUSTER_ID: {
    public: true,
    static: true,
    schema: v.pipe(v.string(), v.nonEmpty()),
    description: 'Cluster identifier exposed to clients and health endpoints'
  },
  DISPATCH_API_KEY: {
    schema: v.pipe(v.string(), v.minLength(16)),
    description: 'Server-only dispatch telemetry token'
  }
});""",
            )
        ],
        "pnpm run check && pnpm run build",
        "svelte-check found 0 errors and 0 warnings\n✓ built in 412ms",
        "Added `src/env.ts` with `defineEnvVars` (Valibot 1.6.0), updated `src/hooks.server.ts` with `sequence` from `@sveltejs/kit/hooks`, and updated `src/routes/api/health/+server.ts` to report `PUBLIC_CLUSTER_ID` and `$app/env` `version` via `Response.json(...)`. `pnpm run check && pnpm run build` passed cleanly.",
        "Read `src/hooks.server.ts` and `src/routes/api/health/+server.ts` first to preserve existing `event.locals.startedAt` logic before adding `src/env.ts` and `sequence`.",
        "Create `src/env.ts` via `write_file` and surgically edit `src/hooks.server.ts` and `src/routes/api/health/+server.ts`.",
        "Run `pnpm run check && pnpm run build` to verify TypeScript 7 (`tsgo`) types and production bundling.",
    ))

    rows.append(_acp_handoff_row(
        "v9_kit35_handoff_19_convert_n_plus_1_query_to_batch",
        "/workspace/cold-chain",
        "src/routes/containers/sensors.remote.ts\nsrc/routes/containers/+page.svelte",
        "Our container list is issuing N+1 server requests via `query`. Refactor `getSensorTemp` in `src/routes/containers/sensors.remote.ts` to `query.batch` without changing the component call site.",
        {
            "src/routes/containers/sensors.remote.ts": """import * as v from 'valibot';
import { query } from '$app/server';
import { fetchSensorOne, fetchSensorsBatch } from '#lib/server/sensors.ts';

export const getSensorTemp = query(v.pipe(v.string(), v.nonEmpty()), async (containerId: string) => {
  return fetchSensorOne(containerId);
});""",
            "src/routes/containers/+page.svelte": """<script lang="ts">
  import { getSensorTemp } from './sensors.remote.ts';
  let { data } = $props();
</script>

<ul>
  {#each data.containerIds as cid (cid)}
    {const reading = await getSensorTemp(cid)}
    <li>{cid}: {reading.tempC.toFixed(1)} °C</li>
  {/each}
</ul>""",
        },
        [
            "Refactor getSensorTemp to query.batch returning a keyed lookup resolver",
            "Run pnpm run check && pnpm run lint",
        ],
        [
            (
                "src/routes/containers/sensors.remote.ts",
                """import { fetchSensorOne, fetchSensorsBatch } from '#lib/server/sensors.ts';

export const getSensorTemp = query(v.pipe(v.string(), v.nonEmpty()), async (containerId: string) => {
  return fetchSensorOne(containerId);
});""",
                """import { fetchSensorsBatch } from '#lib/server/sensors.ts';

export const getSensorTemp = query.batch(
  v.pipe(v.string(), v.nonEmpty()),
  async (containerIds: string[]) => {
    const rows = await fetchSensorsBatch(containerIds);
    const byId = new Map(rows.map((row) => [row.containerId, row]));
    return (containerId: string) => byId.get(containerId) ?? { containerId, tempC: Number.NaN };
  }
);""",
            )
        ],
        [],
        "pnpm run check && pnpm run lint",
        "svelte-check found 0 errors and 0 warnings\nFound 0 warnings and 0 errors.",
        "Converted `getSensorTemp` in `src/routes/containers/sensors.remote.ts` to `query.batch`, collapsing macrotask requests into a single `fetchSensorsBatch` call while keeping `src/routes/containers/+page.svelte` untouched. `pnpm run check && pnpm run lint` passed cleanly.",
        "Read both `src/routes/containers/sensors.remote.ts` and `src/routes/containers/+page.svelte` to verify the existing `fetchSensorsBatch` import and call signature.",
        "Use `edit_file` to switch `query` to `query.batch` returning `(containerId) => byId.get(containerId)` and drop the unused `fetchSensorOne` import so `vp lint` stays at 0 warnings.",
        "Verify with `pnpm run check && pnpm run lint`.",
    ))

    rows.append(_acp_handoff_row(
        "v9_kit35_handoff_20_add_param_matcher_and_resolve",
        "/workspace/weather-journal",
        "src/routes/archive/[day]/+page.svelte\nsrc/routes/archive/+page.svelte",
        "Add a strict ISO date param matcher (`src/params/isoDate.ts` via `defineParams` from `@sveltejs/kit/params`) and switch manual string URLs in `src/routes/archive/+page.svelte` to `resolve` from `$app/paths`.",
        {
            "src/routes/archive/+page.svelte": """<script lang="ts">
  const days = ['2026-12-08', '2026-12-09', '2026-12-10'];
</script>

<ul>
  {#each days as day (day)}
    <li><a href={`/archive/${day}`}>{day}</a></li>
  {/each}
</ul>""",
        },
        [
            "Create src/params/isoDate.ts with defineParams from @sveltejs/kit/params",
            "Use resolve('/archive/[day=isoDate]', { day }) in src/routes/archive/+page.svelte",
            "Verify with pnpm run check && pnpm run lint",
        ],
        [
            (
                "src/routes/archive/+page.svelte",
                """<script lang="ts">
  const days = ['2026-12-08', '2026-12-09', '2026-12-10'];
</script>

<ul>
  {#each days as day (day)}
    <li><a href={`/archive/${day}`}>{day}</a></li>
  {/each}
</ul>""",
                """<script lang="ts">
  import { resolve } from '$app/paths';

  const days = ['2026-12-08', '2026-12-09', '2026-12-10'];
</script>

<ul>
  {#each days as day (day)}
    <li><a href={resolve('/archive/[day=isoDate]', { day })}>{day}</a></li>
  {/each}
</ul>""",
            )
        ],
        [
            (
                "src/params/isoDate.ts",
                r"""import { defineParams } from '@sveltejs/kit/params';

export const match = defineParams((param) => /^\d{4}-\d{2}-\d{2}$/.test(param));""",
            )
        ],
        "pnpm run check && pnpm run lint",
        "svelte-check found 0 errors and 0 warnings\nFound 0 warnings and 0 errors.",
        "Added `src/params/isoDate.ts` using `defineParams` from `@sveltejs/kit/params` and updated `src/routes/archive/+page.svelte` to build links with `resolve('/archive/[day=isoDate]', { day })`. `pnpm run check && pnpm run lint` passed cleanly.",
        "Inspect `src/routes/archive/+page.svelte` before adding `src/params/isoDate.ts` and refactoring link hrefs to `$app/paths` `resolve`.",
        "Create `src/params/isoDate.ts` and surgically edit `src/routes/archive/+page.svelte`.",
        "Run `pnpm run check && pnpm run lint` to confirm typed route resolution passes.",
    ))

    # =========================================================================
    # 21–24. `forge-acp` BUILD + `verify_browser` SELF-CRITIQUE + SURGICAL FIX
    # =========================================================================
    rows.append({
        "id": "v9_kit35_vbfix_21_boundary_pending_and_contrast",
        "source": "v9_netnew_kit35_official",
        "eval_bucket": "sveltekit_core",
        "interaction_mode": "agentic_tool_loop",
        "mode": "think",
        "tools": CODE_TOOLS,
        "messages": [
            {
                "role": "system",
                "content": build_forge_acp_system_prompt("/workspace/observatory-ui", "vite.config.ts\nsrc/routes/logs/logs.remote.ts\nsrc/routes/logs/+page.svelte"),
            },
            {
                "role": "user",
                "content": "Verify `src/routes/logs/+page.svelte` in the live browser and fix any async loading flash or contrast issue you find.",
            },
            {
                "role": "assistant",
                "reasoning_content": "Inspect `src/routes/logs/+page.svelte` and launch the dev server detached (`background: true`) before inspecting the rendered page with `verify_browser`.",
                "content": "",
                "tool_calls": [
                    make_tool_call("vb21_1", "read_file", {"path": "src/routes/logs/+page.svelte"}),
                    make_tool_call("vb21_bg", "run_command", {"command": "pnpm dev --port 4173", "background": True}),
                ],
            },
            {
                "role": "tool",
                "tool_call_id": "vb21_1",
                "name": "read_file",
                "content": "1 | <script lang=\"ts\">\n2 |   import { getNightLogs } from './logs.remote.ts';\n3 |   let telescope = $state<'north' | 'south'>('north');\n4 | </script>\n5 | <main class=\"logs\">\n6 |   <button type=\"button\" onclick={() => (telescope = telescope === 'north' ? 'south' : 'north')}>Switch dome</button>\n7 |   <ul>{#each await getNightLogs(telescope) as row (row.id)}<li>{row.summary}</li>{/each}</ul>\n8 | </main>\n9 | <style>\n10 |   .logs { background: oklch(0.16 0.01 255); color: oklch(0.55 0.01 255); padding: 2rem; }\n11 | </style>",
            },
            {
                "role": "tool",
                "tool_call_id": "vb21_bg",
                "name": "run_command",
                "content": "Started detached process PID 48102: Local: http://127.0.0.1:4173/",
            },
            {
                "role": "assistant",
                "reasoning_content": "Dev server is live on port 4173. Call `verify_browser` to inspect `/logs` at desktop `1440x900`.",
                "content": "",
                "tool_calls": [
                    make_tool_call("vb21_2", "verify_browser", {"url": "http://127.0.0.1:4173/logs", "viewport": "1440x900"}),
                ],
            },
            {
                "role": "tool",
                "tool_call_id": "vb21_2",
                "name": "verify_browser",
                "content": "URL: http://127.0.0.1:4173/logs | console_errors: 0 | overflow_x: 0 | WARNING: No <svelte:boundary> pending/failed fallback around top-level await; body foreground oklch(0.55) on oklch(0.16) fails WCAG AA contrast.",
            },
            {
                "role": "assistant",
                "reasoning_content": "Two concrete defects confirmed: (1) the `await getNightLogs(telescope)` expression lacks `<svelte:boundary>` with `pending`/`failed` snippets and `$effect.pending()` feedback on dome toggle, and (2) foreground `oklch(0.55 0.01 255)` on `oklch(0.16 0.01 255)` fails contrast. Fix both surgically with `edit_file`, adding `$state.eager(telescope)` for immediate active-dome feedback and lifting text lightness to `oklch(0.94 0.01 255)`.",
                "content": "",
                "tool_calls": [
                    make_tool_call("vb21_3", "edit_file", {
                        "path": "src/routes/logs/+page.svelte",
                        "search": """<main class="logs">
  <button type="button" onclick={() => (telescope = telescope === 'north' ? 'south' : 'north')}>Switch dome</button>
  <ul>{#each await getNightLogs(telescope) as row (row.id)}<li>{row.summary}</li>{/each}</ul>
</main>
<style>
  .logs { background: oklch(0.16 0.01 255); color: oklch(0.55 0.01 255); padding: 2rem; }
</style>""",
                        "replace": """<main class="logs">
  <div class="bar">
    <button type="button" onclick={() => (telescope = telescope === 'north' ? 'south' : 'north')}>
      Active dome: {$state.eager(telescope)}
    </button>
    {#if $effect.pending()}
      <span class="pending" role="status" aria-live="polite">Syncing dome logs…</span>
    {/if}
  </div>
  <svelte:boundary>
    <ul>{#each await getNightLogs(telescope) as row (row.id)}<li>{row.summary}</li>{/each}</ul>
    {#snippet pending()}
      <p class="pending" role="status">Loading observatory logs…</p>
    {/snippet}
    {#snippet failed(err, reset)}
      <div role="alert">
        <p>{err instanceof Error ? err.message : 'Unable to load logs'}</p>
        <button type="button" onclick={reset}>Retry</button>
      </div>
    {/snippet}
  </svelte:boundary>
</main>
<style>
  .logs { background: oklch(0.16 0.01 255); color: oklch(0.94 0.01 255); padding: 2rem; min-height: 100svh; font-family: 'Plus Jakarta Sans', system-ui, sans-serif; }
  .bar { display: flex; align-items: center; gap: 1rem; margin-bottom: 1rem; }
  button { padding: 0.55rem 0.9rem; border-radius: 6px; border: 1px solid oklch(0.45 0.02 255); background: oklch(0.24 0.015 255); color: oklch(0.96 0.008 255); cursor: pointer; }
  button:focus-visible { outline: 2px solid oklch(0.84 0.12 200); outline-offset: 2px; }
  .pending { color: oklch(0.82 0.03 240); font-size: 0.88rem; }
</style>""",
                    })
                ],
            },
            {
                "role": "tool",
                "tool_call_id": "vb21_3",
                "name": "edit_file",
                "content": "Edited src/routes/logs/+page.svelte (1 replacement).",
            },
            {
                "role": "assistant",
                "reasoning_content": "Run `pnpm run check && pnpm run build` first to verify zero type or build diagnostics before inspecting the updated page.",
                "content": "",
                "tool_calls": [
                    make_tool_call("vb21_4", "run_command", {"command": "pnpm run check && pnpm run build", "timeout_secs": 120}),
                ],
            },
            {
                "role": "tool",
                "tool_call_id": "vb21_4",
                "name": "run_command",
                "content": "svelte-check found 0 errors and 0 warnings\n✓ built in 388ms",
            },
            {
                "role": "assistant",
                "reasoning_content": "Typecheck and build are clean. Re-verify `/logs` in the live browser via `verify_browser`.",
                "content": "",
                "tool_calls": [
                    make_tool_call("vb21_5", "verify_browser", {"url": "http://127.0.0.1:4173/logs", "viewport": "1440x900"}),
                ],
            },
            {
                "role": "tool",
                "tool_call_id": "vb21_5",
                "name": "verify_browser",
                "content": "URL: http://127.0.0.1:4173/logs | console_errors: 0 | page_errors: 0 | overflow_x: 0 | contrast_pass: true",
            },
            {
                "role": "assistant",
                "reasoning_content": "Build, typecheck, and browser verification are all clean. Summarize the fix concisely.",
                "content": "Updated `src/routes/logs/+page.svelte` to wrap `await getNightLogs(telescope)` in `<svelte:boundary>` (`pending` + `failed` snippets), added `$state.eager(telescope)` and `$effect.pending()` transition feedback, and raised dark-surface text contrast to `oklch(0.94 0.01 255)`. `pnpm run check && pnpm run build` and `verify_browser` (`1440x900`) both passed with 0 errors.",
            },
        ],
    })

    return rows


def main() -> int:
    rows = build_all_rows()
    print(f"[kit35-mastery] Built {len(rows)} candidate rows", flush=True)

    # 1. Policy + ACP wire check
    bad_pol = []
    bad_acp = []
    for r in rows:
        p = check_v9_policy(r)
        a = validate_acp_row(r)
        if p:
            bad_pol.append((r["id"], p))
        if a:
            bad_acp.append((r["id"], a))
    if bad_pol or bad_acp:
        print("POLICY ERRORS:", bad_pol)
        print("ACP ERRORS:", bad_acp)
        return 1

    # 2. 5-shingle clone ratio check (must be 1.000x!)
    dedup, dstats = cluster_dedup_rows(rows, threshold=0.70, max_per_cluster=1)
    print(f"[kit35-mastery] 5-shingle dedup: {dstats}", flush=True)
    if len(dedup) != len(rows):
        print(f"CLONE DETECTED: kept {len(dedup)}/{len(rows)}")
        return 1

    # 3. Real `@sveltejs/mcp` `svelte-autofixer` on 100% of `.svelte` files
    items = []
    for r in rows:
        for rel, code in sorted(extract_files_from_row(r).items()):
            if rel.endswith(".svelte"):
                is_async = ("await " in code) and (".remote" in code or "<svelte:boundary" in code or "$effect.pending" in code or "hydratable(" in code)
                items.append({"id": f"{r['id']}::{rel}", "filename": Path(rel).name, "code": code, "async": is_async})
    in_p = Path("/tmp/kit35_mastery_af_in.json")
    out_p = Path("/tmp/kit35_mastery_af_out.json")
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
    if isinstance(res, list):
        bad_af = [(x["id"], x) for x in res if x.get("issues_count", 0) > 0]
    else:
        bad_af = [(k, v) for k, v in res.items() if not v.get("ok")]
    print(f"[kit35-mastery] Real @sveltejs/mcp svelte-autofixer: {len(items)-len(bad_af)}/{len(items)} 0-issue clean", flush=True)
    if bad_af:
        for k, v in bad_af:
            print("  BAD AF:", k, v)
        return 1

    out_path = STAGING_DIR / "netnew_kit35_official_mastery.jsonl"
    write_jsonl(out_path, rows)
    print(f"[kit35-mastery] Certified & wrote {len(rows)} rows -> {out_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
