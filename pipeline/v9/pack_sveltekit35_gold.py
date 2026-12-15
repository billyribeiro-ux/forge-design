#!/usr/bin/env python3
"""Author & 100% compiler-verify the Forge-Design-27B v9 Official Dec 10, 2026
SvelteKit 3.5.2 + Svelte 5.60.2 + Valibot 1.6.0 + TypeScript 7 Gold Pack (28 rows).

Outputs `/Users/billyribeiro/forge-design-27b/data/release_v9/staging/pack_sveltekit35_gold.jsonl`.
Verifies 100% of `.svelte` blocks with:
  1. Real Svelte 5.60.2 compiler (`sandbox_v2/node_modules/svelte/src/compiler/index.js`): 0 errors, 0 warnings
  2. Real `@sveltejs/mcp` `svelte-autofixer` (`run_autofixer_batch.mjs`): 0 issues
  3. `common.check_v9_policy` == [] + zero-poison CSS/HTML audit (OKLCH-only, radius <= 2px, tabular-nums)
  4. Pairwise alpha-renamed 5-shingle Jaccard < 0.50 & `cluster_dedup_rows` clone_ratio == 1.0
  5. `LeakageFirewall` against `evals/{canary_10,arena_briefs_20,arena_enterprise_20}.jsonl` (0 leaks)
  6. `encode_sft_example(..., require_nonempty_think=True)` with Qwen3.8 processor (0 errors)
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path("/Users/billyribeiro/forge-design-27b")
OUT_DIR = REPO_ROOT / "data" / "release_v9" / "staging"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_PATH = OUT_DIR / "pack_sveltekit35_gold.jsonl"
NODE24 = "/Users/billyribeiro/.local/share/mise/installs/node/24.22.0/bin/node"
COMPILER_JS = REPO_ROOT / "sandbox_v2" / "node_modules" / "svelte" / "src" / "compiler" / "index.js"
PROC_DIR = Path(
    "/Users/billyribeiro/.cache/huggingface/hub/models--Qwen--Qwen3.8-27B/snapshots/"
    "37561816e66b5b9153b1b64c10968c18c1e6f4a0"
)
BENCHMARK_PATHS = [
    REPO_ROOT / "evals" / "canary_10.jsonl",
    REPO_ROOT / "evals" / "arena_briefs_20.jsonl",
    REPO_ROOT / "evals" / "arena_enterprise_20.jsonl",
]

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
    SINGLE_SHOT_SYSTEM_PROMPT,
    check_v9_policy,
    cluster_dedup_rows,
    extract_files_from_row,
    row_code_signature,
    shingle_jaccard,
    write_jsonl,
)
from leakage_firewall import LeakageFirewall  # noqa: E402


def _fence_files(files: list[tuple[str, str, str]]) -> str:
    """Format [(path, lang, content), ...] as clean fenced blocks."""
    blocks: list[str] = []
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


def _make_row(
    rid: str,
    prompt: str,
    think: str,
    intro: str,
    files: list[tuple[str, str, str]],
) -> dict[str, Any]:
    return {
        "id": rid,
        "source": "v9_sveltekit35_gold",
        "eval_bucket": "sveltekit_core",
        "interaction_mode": "single_shot",
        "mode": "think",
        "is_multimodal": False,
        "tools": [],
        "messages": [
            {"role": "system", "content": SINGLE_SHOT_SYSTEM_PROMPT},
            {"role": "user", "content": prompt.strip()},
            {
                "role": "assistant",
                "reasoning_content": think.strip(),
                "content": f"{intro.strip()}\n\n{_fence_files(files)}",
            },
        ],
    }


def _part_1() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # 1. Fukuoka — Hakata Cold-Chain Reefer Inspection (vite.config.ts, #lib/*, query + query.batch, Valibot, <svelte:boundary>, table tabular-nums)
    rows.append(
        _make_row(
            "v9_sk35_01_fukuoka_coldchain_batch",
            "Build a SvelteKit 3.5.2 + Svelte 5.60.2 cold-chain reefer inspection ledger for Hakata Bay Cold Storage in Fukuoka. Configure Vite+ in `vite.config.ts` with `sveltekit({ adapter, preprocess })`, declare `#lib/*` Node subpath imports in `package.json`, and implement `query` and `query.batch` remote functions in `src/routes/reefers/manifest.remote.ts` validated with Valibot 1.6.0 so per-container sensor probes avoid N+1 database round-trips. Wrap the async manifest table in `<svelte:boundary>` with `pending`, `failed`, and `onerror` tracking, using daylight porcelain-slate OKLCH tokens and tabular numerals.",
            """- Wire SvelteKit 3.5.2 directly in `vite.config.ts` using `defineConfig` from `vite-plus`, `sveltekit` from `@sveltejs/kit/vite`, `vitePreprocess`, `compilerOptions.experimental.async: true`, and `experimental.remoteFunctions: true`.
- Declare `#lib` and `#lib/*` subpath imports in `package.json` pointing into `./src/lib/*`.
- Export `listReeferLots` (`query`) and `probeReeferTemp` (`query.batch` with Valibot `v.pipe(v.string(), v.regex(...))`) from `manifest.remote.ts` so every row's thermal reading batches into one lookup callback.
- Render the inspection table inside `<svelte:boundary>` with `pending`, `failed`, and `onerror` telemetry, daylight OKLCH palette, `2px` radii, and `font-variant-numeric: tabular-nums`.""",
            "Below is the SvelteKit 3.5.2 cold-chain inspection module using batched remote queries, Valibot 1.6.0 validation, `#lib/*` subpath imports, and a `<svelte:boundary>` table.",
            [
                (
                    "package.json",
                    "json",
                    """{
  "name": "hakata-coldchain-ledger",
  "type": "module",
  "imports": {
    "#lib": "./src/lib/index.ts",
    "#lib/*": "./src/lib/*"
  },
  "scripts": {
    "dev": "vp dev",
    "build": "vp build",
    "check": "svelte-check --tsgo --tsconfig ./tsconfig.json"
  }
}""",
                ),
                (
                    "vite.config.ts",
                    "ts",
                    """import adapter from '@sveltejs/adapter-auto';
import { sveltekit } from '@sveltejs/kit/vite';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vite-plus';

export default defineConfig({
  plugins: [
    sveltekit({
      adapter: adapter(),
      preprocess: vitePreprocess(),
      compilerOptions: {
        experimental: { async: true }
      },
      experimental: {
        remoteFunctions: true
      }
    })
  ]
});""",
                ),
                (
                    "src/lib/server/coldchain.ts",
                    "ts",
                    """export interface ReeferLot {
  readonly code: string;
  readonly cargo: string;
  readonly bay: string;
  readonly targetC: number;
}

export interface ThermalProbe {
  readonly code: string;
  readonly measuredC: number;
  readonly humidityPct: number;
}

const LOTS: readonly ReeferLot[] = [
  { code: 'HKT-401', cargo: 'Bluefin Loin Chilled', bay: 'B-02', targetC: -18.5 },
  { code: 'HKT-408', cargo: 'Vaccine Vial Pallet', bay: 'B-04', targetC: 4.0 },
  { code: 'HKT-415', cargo: 'Kyushu Wagyu Primal', bay: 'B-07', targetC: -2.0 }
];

const PROBES = new Map<string, ThermalProbe>([
  ['HKT-401', { code: 'HKT-401', measuredC: -18.4, humidityPct: 61 }],
  ['HKT-408', { code: 'HKT-408', measuredC: 3.9, humidityPct: 48 }],
  ['HKT-415', { code: 'HKT-415', measuredC: -1.8, humidityPct: 72 }]
]);

export async function fetchLotsByBay(bayPrefix: string): Promise<ReeferLot[]> {
  return LOTS.filter((lot) => bayPrefix === 'ALL' || lot.bay.startsWith(bayPrefix));
}

export async function fetchProbesBatch(codes: readonly string[]): Promise<Map<string, ThermalProbe>> {
  const out = new Map<string, ThermalProbe>();
  for (const code of codes) {
    const hit = PROBES.get(code);
    if (hit) out.set(code, hit);
  }
  return out;
}""",
                ),
                (
                    "src/routes/reefers/manifest.remote.ts",
                    "ts",
                    """import * as v from 'valibot';
import { query } from '$app/server';
import { fetchLotsByBay, fetchProbesBatch } from '#lib/server/coldchain.ts';

const BayFilterSchema = v.pipe(v.string(), v.regex(/^(ALL|B-\\d{2})$/));
const LotCodeSchema = v.pipe(v.string(), v.regex(/^HKT-\\d{3}$/));

export const listReeferLots = query(BayFilterSchema, async (bayPrefix) => {
  return fetchLotsByBay(bayPrefix);
});

export const probeReeferTemp = query.batch(LotCodeSchema, async (codes) => {
  const lookup = await fetchProbesBatch(codes);
  return (code) => lookup.get(code) ?? { code, measuredC: 0, humidityPct: 0 };
});""",
                ),
                (
                    "src/routes/reefers/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import { listReeferLots, probeReeferTemp } from './manifest.remote.ts';

  const bays = ['ALL', 'B-02', 'B-04', 'B-07'] as const;
  let selectedBay = $state<(typeof bays)[number]>('ALL');
  let boundaryFailures = $state(0);

  function recordBoundaryError(err: unknown): void {
    boundaryFailures += 1;
    console.error('Reefer manifest boundary error:', err);
  }
</script>

<main class="desk">
  <header class="head">
    <div>
      <p class="eyebrow">HAKATA BAY COLD STORAGE · FUKUOKA</p>
      <h1>Reefer Thermal Inspection Ledger</h1>
    </div>
    <div class="filters" role="group" aria-label="Filter cold storage bay">
      {#each bays as bay (bay)}
        <button
          type="button"
          class={['chip', selectedBay === bay && 'active']}
          aria-pressed={selectedBay === bay}
          onclick={() => (selectedBay = bay)}
        >
          {bay}
        </button>
      {/each}
    </div>
  </header>

  {#snippet probeRow(lot: { code: string; cargo: string; bay: string; targetC: number })}
    <tr>
      <td class="mono">{lot.code}</td>
      <td>{lot.cargo}</td>
      <td class="mono">{lot.bay}</td>
      <td class="num">{lot.targetC.toFixed(1)}</td>
      <td class="num">{(await probeReeferTemp(lot.code)).measuredC.toFixed(1)}</td>
      <td class="num">{(await probeReeferTemp(lot.code)).humidityPct}%</td>
    </tr>
  {/snippet}

  <svelte:boundary onerror={recordBoundaryError}>
    <div class="sheet">
      <table class="ledger">
        <thead>
          <tr>
            <th scope="col">Lot</th>
            <th scope="col">Cargo</th>
            <th scope="col">Bay</th>
            <th scope="col">Target °C</th>
            <th scope="col">Measured °C</th>
            <th scope="col">RH %</th>
          </tr>
        </thead>
        <tbody>
          {#each await listReeferLots(selectedBay) as lot (lot.code)}
            {@render probeRow(lot)}
          {/each}
        </tbody>
      </table>
    </div>

    {#snippet pending()}
      <p class="status" role="status">Batching thermal probe readings…</p>
    {/snippet}

    {#snippet failed(err, reset)}
      <div class="alert" role="alert">
        <p>{err instanceof Error ? err.message : 'Unable to read reefer manifest.'}</p>
        <button type="button" class="retry" onclick={reset}>
          Retry manifest ({boundaryFailures})
        </button>
      </div>
    {/snippet}
  </svelte:boundary>
</main>

<style>
  @layer tokens, base;
  @layer tokens {
    :global(:root) {
      --bg: oklch(0.975 0.005 240);
      --panel: oklch(0.945 0.008 242);
      --ink: oklch(0.19 0.025 250);
      --muted: oklch(0.42 0.022 250);
      --accent: oklch(0.43 0.125 235);
      --rule: oklch(0.84 0.015 245);
      --warn: oklch(0.47 0.15 26);
    }
    :global(body) {
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: 'Rethink Sans Variable', system-ui, sans-serif;
    }
  }
  @layer base {
    .desk { max-width: 68rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.5rem); display: grid; gap: 1.25rem; }
    .head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: end; gap: 1rem; border-bottom: 1px solid var(--rule); padding-bottom: 1rem; }
    .eyebrow { margin: 0 0 0.25rem; font: 600 0.75rem/1.2 'JetBrains Mono Variable', monospace; letter-spacing: 0.1em; color: var(--muted); }
    h1 { margin: 0; font-size: clamp(1.75rem, 3vw, 2.5rem); line-height: 1.08; }
    .filters { display: flex; gap: 0.45rem; flex-wrap: wrap; }
    .chip, .retry { border: 1px solid var(--rule); border-radius: 2px; background: var(--panel); color: var(--ink); padding: 0.45rem 0.8rem; font: 600 0.8rem/1 'JetBrains Mono Variable', monospace; cursor: pointer; }
    .chip.active { background: var(--accent); color: oklch(0.985 0.004 240); border-color: var(--accent); }
    .chip:focus-visible, .retry:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
    .sheet { overflow-x: auto; border: 1px solid var(--rule); border-radius: 2px; background: var(--panel); }
    .ledger { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
    th, td { padding: 0.72rem 0.9rem; text-align: left; border-bottom: 1px solid var(--rule); }
    th { font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); }
    .mono, .num { font-family: 'JetBrains Mono Variable', monospace; }
    .num { text-align: right; }
    .status, .alert { margin: 0; padding: 1rem; border: 1px solid var(--rule); border-radius: 2px; background: var(--panel); }
    .alert { border-color: var(--warn); display: flex; justify-content: space-between; align-items: center; gap: 1rem; }
    .alert p { margin: 0; color: var(--warn); }
  }
</style>""",
                ),
            ],
        )
    )

    # 2. Turin — Piedmont Induction Smelter Telemetry (query.live, connected/reconnect, command single-flight reconnect, SvelteDate, <svelte:boundary>)
    rows.append(
        _make_row(
            "v9_sk35_02_turin_smelter_live_stream",
            "Implement a SvelteKit 3.5.2 + Svelte 5.60.2 real-time induction furnace telemetry console for Acciaieria Dora in Turin. Use `query.live` from `$app/server` returning an `AsyncIterable` of furnace melt readings, expose `.connected` and `.reconnect()` controls, and pair it with a Valibot-validated `command` that adjusts target power while calling `.reconnect()` in single-flight. Display a reactive `SvelteDate` shift clock and wrap the live stream inside `<svelte:boundary>` with darkroom slag-amber OKLCH styling.",
            """- Define `streamFurnace` using `query.live(FurnaceIdSchema, async function* (id) { ... })` from `$app/server` so SSR serializes the first sample and the browser maintains a shared live stream.
- Define `setFurnaceSetpoint` using `command` + Valibot `v.object` with range checks, calling `streamFurnace(furnaceId).reconnect()` so active clients resync in the same flight.
- Use `SvelteDate` from `svelte/reactivity` for a reactive UTC shift clock cleaned up in `$effect`, and show `live.connected` + manual `live.reconnect()` alongside `<svelte:boundary>`.""",
            "Here is the Turin induction smelter live telemetry route using `query.live`, single-flight `command` reconnects, `SvelteDate`, and `<svelte:boundary>`.",
            [
                (
                    "src/routes/furnace/telemetry.remote.ts",
                    "ts",
                    """import * as v from 'valibot';
import { command, query } from '$app/server';

export interface MeltFrame {
  readonly furnaceId: string;
  readonly meltC: number;
  readonly megawatts: number;
  readonly sequence: number;
}

const FurnaceIdSchema = v.picklist(['DORA-1', 'DORA-2']);
const SetpointSchema = v.object({
  furnaceId: FurnaceIdSchema,
  megawatts: v.pipe(v.number(), v.minValue(2.5), v.maxValue(18.0))
});

const targets = new Map<string, number>([
  ['DORA-1', 11.4],
  ['DORA-2', 14.2]
]);

export const streamFurnace = query.live(FurnaceIdSchema, async function* (furnaceId) {
  let sequence = 1;
  while (true) {
    const mw = targets.get(furnaceId) ?? 10.0;
    yield {
      furnaceId,
      meltC: Math.round(1420 + mw * 14 + (sequence % 5) * 2),
      megawatts: mw,
      sequence
    } satisfies MeltFrame;
    sequence += 1;
    await new Promise((resolve) => setTimeout(resolve, 1200));
  }
});

export const setFurnaceSetpoint = command(SetpointSchema, async ({ furnaceId, megawatts }) => {
  targets.set(furnaceId, megawatts);
  streamFurnace(furnaceId).reconnect();
  return { furnaceId, megawatts };
});""",
                ),
                (
                    "src/routes/furnace/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import type { Attachment } from 'svelte/attachments';
  import { SvelteDate } from 'svelte/reactivity';
  import { setFurnaceSetpoint, streamFurnace } from './telemetry.remote.ts';

  let furnaceId = $state<'DORA-1' | 'DORA-2'>('DORA-1');
  let draftMw = $state(11.4);
  let busy = $state(false);
  let notice = $state('');

  const clock = new SvelteDate();
  const fmt = new Intl.DateTimeFormat('en-GB', { hour: '2-digit', minute: '2-digit', second: '2-digit', timeZone: 'UTC' });
  const live = $derived(streamFurnace(furnaceId));

  const tickClock: Attachment<HTMLElement> = () => {
    const timer = setInterval(() => clock.setTime(Date.now()), 1000);
    return () => clearInterval(timer);
  };

  async function applyPower(): Promise<void> {
    busy = true;
    notice = '';
    try {
      const updated = await setFurnaceSetpoint({ furnaceId, megawatts: draftMw });
      notice = `Setpoint ${updated.megawatts.toFixed(1)} MW committed to ${updated.furnaceId}.`;
    } catch (err) {
      notice = err instanceof Error ? err.message : 'Setpoint command rejected.';
    } finally {
      busy = false;
    }
  }
</script>

<main class="bay">
  <header class="bar">
    <div>
      <span class="kicker">ACCIAIERIA DORA · TURIN</span>
      <h1>Induction Furnace Live Stream</h1>
    </div>
    <p class="clock" aria-label="UTC shift clock" {@attach tickClock}>UTC {fmt.format(clock)}</p>
  </header>

  <section class="controls" aria-label="Furnace selector and setpoint">
    <div class="tabs">
      <button type="button" class={['tab', furnaceId === 'DORA-1' && 'on']} onclick={() => (furnaceId = 'DORA-1')}>DORA-1</button>
      <button type="button" class={['tab', furnaceId === 'DORA-2' && 'on']} onclick={() => (furnaceId = 'DORA-2')}>DORA-2</button>
    </div>

    <label class="field">
      <span>Target Load (MW)</span>
      <input type="number" min="2.5" max="18" step="0.2" bind:value={draftMw} />
    </label>

    <button type="button" class="commit" disabled={busy} onclick={applyPower}>
      {busy ? 'Committing…' : 'Commit Setpoint'}
    </button>
    <button type="button" class="ghost" onclick={() => live.reconnect()}>
      Reconnect Stream
    </button>
  </section>

  {#if notice}
    <p class="notice" role="status">{notice}</p>
  {/if}

  <svelte:boundary onerror={(err) => console.error('Live furnace stream error:', err)}>
    <section class="readout" aria-live="polite">
      <article class="cell">
        <span class="lbl">Stream State</span>
        <strong>{live.connected ? 'CONNECTED' : 'RECONNECTING'}</strong>
      </article>
      <article class="cell">
        <span class="lbl">Bath Temp</span>
        <strong>{(await live).meltC} °C</strong>
      </article>
      <article class="cell">
        <span class="lbl">Active Power</span>
        <strong>{(await live).megawatts.toFixed(1)} MW</strong>
      </article>
      <article class="cell">
        <span class="lbl">Frame Seq</span>
        <strong>#{(await live).sequence}</strong>
      </article>
    </section>

    {#snippet pending()}
      <p class="pending" role="status">Subscribing to induction coil telemetry…</p>
    {/snippet}

    {#snippet failed(err, reset)}
      <div class="err" role="alert">
        <p>{err instanceof Error ? err.message : 'Telemetry stream interrupted.'}</p>
        <button type="button" class="ghost" onclick={reset}>Restart Stream</button>
      </div>
    {/snippet}
  </svelte:boundary>
</main>

<style>
  :global(:root) {
    --ground: oklch(0.145 0.008 45);
    --surface: oklch(0.195 0.012 45);
    --ink: oklch(0.945 0.01 70);
    --dim: oklch(0.72 0.02 65);
    --amber: oklch(0.76 0.155 68);
    --line: oklch(0.31 0.015 48);
  }
  :global(body) { margin: 0; background: var(--ground); color: var(--ink); font-family: 'Space Grotesk Variable', system-ui, sans-serif; }
  .bay { max-width: 62rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.25rem); display: grid; gap: 1.2rem; }
  .bar { display: flex; justify-content: space-between; align-items: end; flex-wrap: wrap; gap: 1rem; border-bottom: 1px solid var(--line); padding-bottom: 0.9rem; }
  .kicker, .lbl, .clock { font-family: 'JetBrains Mono Variable', monospace; font-size: 0.76rem; letter-spacing: 0.1em; color: var(--dim); }
  h1 { margin: 0.2rem 0 0; font-size: clamp(1.7rem, 3vw, 2.4rem); }
  .clock { margin: 0; color: var(--amber); font-variant-numeric: tabular-nums; }
  .controls { display: flex; flex-wrap: wrap; gap: 0.75rem; align-items: end; background: var(--surface); border: 1px solid var(--line); border-radius: 2px; padding: 0.95rem; }
  .tabs { display: flex; gap: 0.4rem; }
  .field { display: grid; gap: 0.3rem; font-size: 0.82rem; color: var(--dim); }
  input { background: var(--ground); color: var(--ink); border: 1px solid var(--line); border-radius: 2px; padding: 0.48rem 0.6rem; width: 7rem; font-family: 'JetBrains Mono Variable', monospace; }
  .tab, .commit, .ghost { border: 1px solid var(--line); border-radius: 2px; padding: 0.52rem 0.85rem; background: var(--ground); color: var(--ink); font: 600 0.8rem/1 'JetBrains Mono Variable', monospace; cursor: pointer; }
  .tab.on, .commit { background: var(--amber); color: oklch(0.16 0.015 45); border-color: var(--amber); }
  button:focus-visible, input:focus-visible { outline: 2px solid var(--amber); outline-offset: 2px; }
  .readout { display: grid; grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr)); gap: 0.8rem; }
  .cell { background: var(--surface); border: 1px solid var(--line); border-radius: 2px; padding: 1rem; display: grid; gap: 0.45rem; }
  .cell strong { font: 600 1.45rem/1.1 'JetBrains Mono Variable', monospace; font-variant-numeric: tabular-nums; color: var(--ink); }
  .notice, .pending, .err { margin: 0; padding: 0.85rem 1rem; border: 1px solid var(--line); border-radius: 2px; background: var(--surface); }
  .err { border-color: var(--amber); display: flex; justify-content: space-between; align-items: center; gap: 1rem; }
  .err p { margin: 0; }
</style>""",
                ),
            ],
        )
    )

    # 3. Montréal — Saint-Laurent Substation Work-Order Console (remote form, Valibot, field.as, .enhance, single-flight refresh, field.issues())
    rows.append(
        _make_row(
            "v9_sk35_03_montreal_substation_form",
            "Create a SvelteKit 3.5.2 + Svelte 5.60.2 substation maintenance work-order desk for Réseau Saint-Laurent in Montréal. Author a `form` remote function in `src/routes/workorders/orders.remote.ts` validated with Valibot 1.6.0 (`v.object`, `v.pipe`, `v.picklist`, `v.boolean`), performing a single-flight `void listOrders().refresh()` on submission. Bind all controls with `field.as(...)`, render `field.issues()` inline, and progressively enhance submission with `.enhance(async (f) => ...)` so the form resets only on success.",
            """- Use `form` and `query` from `$app/server` with Valibot 1.6.0 schemas for `bayCode`, `severity`, `summary`, and `lockoutVerified`.
- Trigger single-flight `void listOrders().refresh()` inside the `form` handler so the client receives the updated list in one round-trip.
- Bind inputs with `createOrder.fields.<name>.as(...)` and display per-field validation errors via `.issues()`.
- Attach `createOrder.enhance(async (f) => ...)` to call `await f.submit()`, reset `f.element.reset()` on valid submit, and announce status cleanly.""",
            "Here is the Montréal substation work-order desk using SvelteKit 3.5.2 remote `form`, Valibot 1.6.0 field validation, `.as(...)`, and `.enhance(...)`.",
            [
                (
                    "src/routes/workorders/orders.remote.ts",
                    "ts",
                    """import * as v from 'valibot';
import { form, query } from '$app/server';

export interface WorkOrder {
  readonly id: string;
  readonly bayCode: string;
  readonly severity: 'routine' | 'priority' | 'clearance';
  readonly summary: string;
  readonly lockoutVerified: boolean;
}

const store: WorkOrder[] = [
  { id: 'WO-801', bayCode: 'MTL-230A', severity: 'priority', summary: 'SF6 pressure gauge recalibration on breaker T2', lockoutVerified: true },
  { id: 'WO-802', bayCode: 'MTL-120C', severity: 'routine', summary: 'Infrared busbar scan after load transfer', lockoutVerified: false }
];

const CreateOrderSchema = v.object({
  bayCode: v.pipe(v.string(), v.trim(), v.regex(/^MTL-\\d{3}[A-Z]$/, 'Format must match MTL-230A')),
  severity: v.picklist(['routine', 'priority', 'clearance']),
  summary: v.pipe(v.string(), v.trim(), v.minLength(12, 'Provide at least 12 characters of field detail')),
  lockoutVerified: v.optional(v.boolean(), false)
});

export const listOrders = query(async (): Promise<readonly WorkOrder[]> => {
  return [...store];
});

export const createOrder = form(CreateOrderSchema, async (payload) => {
  const created: WorkOrder = {
    id: `WO-${801 + store.length}`,
    bayCode: payload.bayCode,
    severity: payload.severity,
    summary: payload.summary,
    lockoutVerified: payload.lockoutVerified
  };
  store.unshift(created);
  void listOrders().refresh();
  return { createdId: created.id };
});""",
                ),
                (
                    "src/routes/workorders/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import { createOrder, listOrders } from './orders.remote.ts';

  let toast = $state('');
  const ordersQuery = listOrders();
</script>

<main class="grid">
  <section class="composer">
    <p class="eyebrow">RÉSEAU SAINT-LAURENT · MONTRÉAL</p>
    <h1>Log Substation Work Order</h1>

    <form
      class="form"
      {...createOrder.enhance(async (f: { submit: () => Promise<boolean>; element: HTMLFormElement; result?: { createdId?: string } }) => {
        toast = '';
        try {
          if (await f.submit()) {
            f.element.reset();
            toast = `Order ${f.result?.createdId ?? ''} dispatched.`;
          } else {
            toast = 'Check highlighted fields before dispatch.';
          }
        } catch (err) {
          toast = err instanceof Error ? err.message : 'Submission failed.';
        }
      })}
    >
      <label class="field">
        <span>Substation Bay Code</span>
        <input {...createOrder.fields.bayCode.as('text')} placeholder="MTL-230A" />
        {#each createOrder.fields.bayCode.issues() as issue (issue.message)}
          <small class="issue" role="alert">{issue.message}</small>
        {/each}
      </label>

      <label class="field">
        <span>Severity Tier</span>
        <select {...createOrder.fields.severity.as('select')}>
          <option value="routine">Routine Inspection</option>
          <option value="priority">Priority Dispatch</option>
          <option value="clearance">Clearance Hold</option>
        </select>
      </label>

      <label class="field">
        <span>Field Scope Summary</span>
        <textarea {...createOrder.fields.summary.as('text')} rows="3"></textarea>
        {#each createOrder.fields.summary.issues() as issue (issue.message)}
          <small class="issue" role="alert">{issue.message}</small>
        {/each}
      </label>

      <label class="check">
        <input {...createOrder.fields.lockoutVerified.as('checkbox')} />
        <span>Lockout / tagout permit verified</span>
      </label>

      <button type="submit" class="btn" disabled={Boolean(createOrder.pending)}>
        {createOrder.pending ? 'Dispatching…' : 'Create Work Order'}
      </button>

      {#if toast}
        <p class="toast" role="status">{toast}</p>
      {/if}
    </form>
  </section>

  <section class="queue" aria-label="Active work orders">
    <h2>Active Queue</h2>
    {#if ordersQuery.error}
      <p class="issue" role="alert">Unable to load work orders.</p>
    {:else if ordersQuery.loading}
      <p class="muted" role="status">Loading substation queue…</p>
    {:else}
      <ul class="list">
        {#each ordersQuery.current ?? [] as order (order.id)}
          <li class="item">
            <div class="meta">
              <strong>{order.id} · {order.bayCode}</strong>
              <span class="badge">{order.severity}</span>
            </div>
            <p>{order.summary}</p>
            <span class="loto">{order.lockoutVerified ? 'LOTO Verified' : 'No LOTO Required'}</span>
          </li>
        {/each}
      </ul>
    {/if}
  </section>
</main>

<style>
  :global(:root) {
    --paper: oklch(0.972 0.006 185);
    --card: oklch(0.942 0.01 185);
    --ink: oklch(0.185 0.024 205);
    --muted: oklch(0.42 0.025 205);
    --teal: oklch(0.41 0.105 192);
    --err: oklch(0.47 0.16 24);
    --rule: oklch(0.83 0.014 195);
  }
  :global(body) { margin: 0; background: var(--paper); color: var(--ink); font-family: 'Rethink Sans Variable', system-ui, sans-serif; }
  .grid { max-width: 72rem; margin: 0 auto; padding: clamp(1.2rem, 3vw, 2.4rem); display: grid; grid-template-columns: minmax(0, 24rem) minmax(0, 1fr); gap: 1.5rem; align-items: start; }
  .composer, .queue { background: var(--card); border: 1px solid var(--rule); border-radius: 2px; padding: 1.25rem; }
  .eyebrow { margin: 0 0 0.25rem; font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; letter-spacing: 0.09em; color: var(--muted); }
  h1, h2 { margin: 0 0 1rem; }
  h1 { font-size: 1.6rem; line-height: 1.15; }
  h2 { font-size: 1.15rem; }
  .form { display: grid; gap: 0.9rem; }
  .field { display: grid; gap: 0.3rem; font-size: 0.86rem; font-weight: 600; }
  input, select, textarea { font: inherit; font-weight: 400; padding: 0.55rem 0.65rem; border: 1px solid var(--rule); border-radius: 2px; background: var(--paper); color: var(--ink); }
  input:focus-visible, select:focus-visible, textarea:focus-visible, .btn:focus-visible { outline: 2px solid var(--teal); outline-offset: 2px; }
  .check { display: flex; gap: 0.55rem; align-items: center; font-size: 0.86rem; }
  .btn { border: 1px solid var(--teal); border-radius: 2px; background: var(--teal); color: oklch(0.985 0.004 185); padding: 0.65rem 1rem; font: 600 0.84rem/1 'JetBrains Mono Variable', monospace; cursor: pointer; }
  .btn:disabled { opacity: 0.55; cursor: progress; }
  .issue { color: var(--err); font-size: 0.78rem; font-weight: 500; }
  .toast, .muted { margin: 0; font-size: 0.85rem; color: var(--muted); }
  .list { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.75rem; }
  .item { background: var(--paper); border: 1px solid var(--rule); border-radius: 2px; padding: 0.9rem; display: grid; gap: 0.35rem; }
  .item p { margin: 0; line-height: 1.45; }
  .meta { display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.82rem; }
  .badge { text-transform: uppercase; border: 1px solid var(--teal); color: var(--teal); padding: 0.15rem 0.45rem; border-radius: 2px; font-size: 0.7rem; }
  .loto { font: 500 0.74rem/1.2 'JetBrains Mono Variable', monospace; color: var(--muted); }
  @media (max-width: 820px) { .grid { grid-template-columns: 1fr; } }
</style>""",
                ),
            ],
        )
    )

    # 4. Sendai — Tōhoku Botanical Herbarium Index (prerender remote function with inputs + dynamic:true, $app/paths resolve & asset, PageProps, <svelte:boundary>)
    rows.append(
        _make_row(
            "v9_sk35_04_sendai_herbarium_prerender",
            "Build a SvelteKit 3.5.2 + Svelte 5.60.2 static-hybrid botanical herbarium catalogue for Tōhoku Flora Press in Sendai. Configure `vite.config.ts` with `@sveltejs/adapter-static`, implement `prerender` remote functions in `src/routes/specimens/archive.remote.ts` using `inputs` and `dynamic: true` plus Valibot 1.6.0 validation, link routes with `resolve('/specimens/[accession]', { accession })` and plate images with `asset(...)` from `$app/paths`, and type the detail route with `PageProps` from `./$types` inside `<svelte:boundary>`.",
            """- Configure `@sveltejs/adapter-static` and `vitePreprocess()` in `vite.config.ts` alongside `experimental.async` and `experimental.remoteFunctions`.
- Export `getSpecimenIndex` (`prerender`) and `getSpecimenPlate` (`prerender(AccessionSchema, fn, { dynamic: true, inputs })`) from `archive.remote.ts`.
- Use `$app/paths` `resolve('/specimens/[accession]', { accession })` for links and `asset('plates/...')` (no leading slash per SvelteKit 3.5.2 `AssetPath`) for static botanical plate imagery.
- Type `src/routes/specimens/[accession]/+page.svelte` with `PageProps` from `./$types` and wrap `await getSpecimenPlate(params.accession)` in `<svelte:boundary>`.""",
            "Below is the Sendai botanical herbarium catalogue using SvelteKit 3.5.2 `prerender` remote functions, `$app/paths`, and `PageProps`.",
            [
                (
                    "vite.config.ts",
                    "ts",
                    """import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vite-plus';

export default defineConfig({
  plugins: [
    sveltekit({
      adapter: adapter({ fallback: '404.html' }),
      preprocess: vitePreprocess(),
      compilerOptions: { experimental: { async: true } },
      experimental: { remoteFunctions: true }
    })
  ]
});""",
                ),
                (
                    "src/routes/specimens/archive.remote.ts",
                    "ts",
                    """import * as v from 'valibot';
import { error } from '@sveltejs/kit';
import { prerender } from '$app/server';

export interface SpecimenPlate {
  readonly accession: string;
  readonly latin: string;
  readonly elevationM: number;
  readonly collectedYear: number;
  readonly plateFile: string;
  readonly notes: string;
}

const SPECIMENS: readonly SpecimenPlate[] = [
  {
    accession: 'THK-014',
    latin: 'Fagus crenata',
    elevationM: 840,
    collectedYear: 1934,
    plateFile: 'plates/fagus-crenata.webp',
    notes: 'Pressed leaf sprig from Mount Zaō northern beech ridge.'
  },
  {
    accession: 'THK-029',
    latin: 'Acer japonicum',
    elevationM: 615,
    collectedYear: 1951,
    plateFile: 'plates/acer-japonicum.webp',
    notes: 'Eleven-lobed autumn foliage mounted on kozo backing sheet.'
  },
  {
    accession: 'THK-042',
    latin: 'Camellia rusticana',
    elevationM: 490,
    collectedYear: 1962,
    plateFile: 'plates/camellia-rusticana.webp',
    notes: 'Snow-camellia petal study collected near Akiu gorge.'
  }
];

const AccessionSchema = v.pipe(v.string(), v.regex(/^THK-\\d{3}$/));

export const getSpecimenIndex = prerender(async () => {
  return SPECIMENS.map(({ accession, latin, collectedYear }) => ({ accession, latin, collectedYear }));
});

export const getSpecimenPlate = prerender(
  AccessionSchema,
  async (accession) => {
    const found = SPECIMENS.find((item) => item.accession === accession);
    if (!found) error(404, 'Specimen accession not found');
    return found;
  },
  {
    dynamic: true,
    inputs: () => SPECIMENS.map((item) => item.accession)
  }
);""",
                ),
                (
                    "src/routes/specimens/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import { resolve } from '$app/paths';
  import { getSpecimenIndex } from './archive.remote.ts';
</script>

<main class="folio">
  <header class="hdr">
    <p class="kicker">TŌHOKU FLORA PRESS · SENDAI</p>
    <h1>Pressed Herbarium Index</h1>
  </header>

  <svelte:boundary>
    <ul class="catalog">
      {#each await getSpecimenIndex() as entry (entry.accession)}
        <li>
          <a class="card" href={resolve('/specimens/[accession]', { accession: entry.accession })}>
            <span class="acc">{entry.accession}</span>
            <em class="latin">{entry.latin}</em>
            <span class="yr">{entry.collectedYear}</span>
          </a>
        </li>
      {/each}
    </ul>
    {#snippet pending()}
      <p class="note" role="status">Reading prerendered herbarium manifest…</p>
    {/snippet}
    {#snippet failed(err, reset)}
      <div class="note" role="alert">
        <p>{err instanceof Error ? err.message : 'Unable to read index.'}</p>
        <button type="button" class="btn" onclick={reset}>Reload</button>
      </div>
    {/snippet}
  </svelte:boundary>
</main>

<style>
  :global(:root) {
    --ivory: oklch(0.968 0.012 92);
    --sheet: oklch(0.938 0.016 90);
    --ink: oklch(0.21 0.028 138);
    --moss: oklch(0.39 0.075 142);
    --rule: oklch(0.81 0.02 95);
  }
  :global(body) { margin: 0; background: var(--ivory); color: var(--ink); font-family: 'Newsreader Variable', Georgia, serif; }
  .folio { max-width: 58rem; margin: 0 auto; padding: clamp(1.5rem, 4vw, 3rem); display: grid; gap: 1.5rem; }
  .hdr { border-bottom: 1px solid var(--rule); padding-bottom: 1rem; }
  .kicker { margin: 0 0 0.35rem; font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; letter-spacing: 0.12em; color: var(--moss); }
  h1 { margin: 0; font-size: clamp(2rem, 4vw, 3.1rem); font-weight: 500; }
  .catalog { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.7rem; }
  .card { display: grid; grid-template-columns: 6.5rem 1fr auto; gap: 1rem; align-items: baseline; padding: 0.95rem 1.1rem; background: var(--sheet); border: 1px solid var(--rule); border-radius: 2px; color: inherit; text-decoration: none; }
  .card:hover { border-color: var(--moss); }
  .card:focus-visible, .btn:focus-visible { outline: 2px solid var(--moss); outline-offset: 2px; }
  .acc, .yr { font: 500 0.82rem/1 'JetBrains Mono Variable', monospace; color: var(--moss); }
  .latin { font-size: 1.2rem; }
  .note { padding: 1rem; border: 1px solid var(--rule); border-radius: 2px; background: var(--sheet); }
  .btn { border: 1px solid var(--moss); border-radius: 2px; background: var(--moss); color: var(--ivory); padding: 0.45rem 0.85rem; cursor: pointer; }
</style>""",
                ),
                (
                    "src/routes/specimens/[accession]/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import { asset, resolve } from '$app/paths';
  import type { PageProps } from './$types';
  import { getSpecimenPlate } from '../archive.remote.ts';

  let { params }: PageProps = $props();
</script>

<main class="plate">
  <nav class="crumb" aria-label="Breadcrumb">
    <a href={resolve('/specimens')}>← Return to Herbarium Index</a>
  </nav>

  {#snippet specimenDetail(item: { accession: string; latin: string; elevationM: number; collectedYear: number; plateFile: string; notes: string })}
    <article class="spread">
      <figure class="fig">
        <img src={asset(item.plateFile)} alt={`Pressed botanical specimen of ${item.latin}`} width="560" height="720" />
      </figure>
      <div class="meta">
        <p class="code">{item.accession} · {item.collectedYear}</p>
        <h1>{item.latin}</h1>
        <p class="elev">Elevation: {item.elevationM} m</p>
        <p class="desc">{item.notes}</p>
      </div>
    </article>
  {/snippet}

  <svelte:boundary>
    {@render specimenDetail(await getSpecimenPlate(params.accession))}
    {#snippet pending()}
      <p class="state" role="status">Loading botanical plate…</p>
    {/snippet}
    {#snippet failed(err, reset)}
      <div class="state" role="alert">
        <p>{err instanceof Error ? err.message : 'Plate unavailable.'}</p>
        <button type="button" class="retry" onclick={reset}>Retry</button>
      </div>
    {/snippet}
  </svelte:boundary>
</main>

<style>
  .plate { max-width: 62rem; margin: 0 auto; padding: clamp(1.4rem, 3.5vw, 2.6rem); display: grid; gap: 1.2rem; }
  .crumb a { color: oklch(0.39 0.075 142); text-decoration: none; font: 600 0.82rem/1 'JetBrains Mono Variable', monospace; }
  .crumb a:focus-visible, .retry:focus-visible { outline: 2px solid oklch(0.39 0.075 142); outline-offset: 2px; }
  .spread { display: grid; grid-template-columns: minmax(0, 18rem) minmax(0, 1fr); gap: 1.8rem; align-items: start; background: oklch(0.938 0.016 90); border: 1px solid oklch(0.81 0.02 95); border-radius: 2px; padding: 1.4rem; }
  .fig { margin: 0; border: 1px solid oklch(0.81 0.02 95); background: oklch(0.968 0.012 92); }
  img { width: 100%; height: auto; display: block; }
  .code, .elev { margin: 0; font: 600 0.78rem/1.3 'JetBrains Mono Variable', monospace; color: oklch(0.39 0.075 142); }
  h1 { margin: 0.4rem 0 0.7rem; font-style: italic; font-size: clamp(1.8rem, 3.4vw, 2.7rem); font-weight: 500; }
  .desc { margin: 0.75rem 0 0; line-height: 1.6; max-width: 50ch; }
  .state { padding: 1rem; border: 1px solid oklch(0.81 0.02 95); border-radius: 2px; }
  .retry { border: 1px solid oklch(0.39 0.075 142); border-radius: 2px; background: oklch(0.39 0.075 142); color: oklch(0.968 0.012 92); padding: 0.45rem 0.8rem; cursor: pointer; }
  @media (max-width: 720px) { .spread { grid-template-columns: 1fr; } }
</style>""",
                ),
            ],
        )
    )

    # 5. Dublin — Liffey Oncology Protocol Ledger (defineParams from @sveltejs/kit/params, typed matcher route, PageProps, table tabular-nums)
    rows.append(
        _make_row(
            "v9_sk35_05_dublin_oncology_params",
            "Author a SvelteKit 3.5.2 + Svelte 5.60.2 clinical trial protocol navigator for Liffey Oncology Research in Dublin. Declare typed parameter matchers in `src/params.ts` using `defineParams` from `@sveltejs/kit/params` (a Valibot schema matcher for protocol IDs and a custom function matcher for trial phases), wire `src/routes/protocols/[phase=phase]/[code=protocol]/+page.server.ts` and `+page.svelte` with `PageProps`, resolve sibling cohort links with `$app/paths`, and render dosing schedules in a tabular-nums table.",
            """- Consolidate all route matchers inside `src/params.ts` via `defineParams` from `@sveltejs/kit/params` (SvelteKit 3.5.2 replaces the legacy `src/params/` folder).
- Provide both a Valibot schema matcher (`protocol`) and a function matcher (`phase`) returning parsed values or `undefined`.
- Type `+page.server.ts` with `PageServerLoad` and `+page.svelte` with `PageProps` from `./$types`, rendering links with `resolve('/protocols/[phase=phase]/[code=protocol]', ...)`.
- Format the cohort dosing table with `font-variant-numeric: tabular-nums` and daylight alabaster-cobalt OKLCH contrast.""",
            "Here is the Dublin oncology protocol route using SvelteKit 3.5.2 `defineParams`, typed server load, `$app/paths` resolution, and `PageProps`.",
            [
                (
                    "src/params.ts",
                    "ts",
                    """import * as v from 'valibot';
import { defineParams } from '@sveltejs/kit/params';

export const params = defineParams({
  protocol: v.pipe(
    v.string(),
    v.regex(/^LIF-\\d{4}$/),
    v.transform((code) => code.toUpperCase())
  ),
  phase: (raw) => {
    if (raw === 'phase-1' || raw === 'phase-2' || raw === 'phase-3') {
      return raw;
    }
    return undefined;
  }
});""",
                ),
                (
                    "src/routes/protocols/[phase=phase]/[code=protocol]/+page.server.ts",
                    "ts",
                    """import { error } from '@sveltejs/kit';
import type { PageServerLoad } from './$types';

export interface CohortArm {
  readonly arm: string;
  readonly doseMg: number;
  readonly enrolled: number;
  readonly medianDays: number;
}

const REGISTRY: Record<string, { title: string; lead: string; arms: readonly CohortArm[] }> = {
  'LIF-2041': {
    title: 'Carboplatin Micro-Infusion Schedule',
    lead: 'Dr. Aoife Brennan',
    arms: [
      { arm: 'Arm A · Standard', doseMg: 320, enrolled: 44, medianDays: 118 },
      { arm: 'Arm B · Split Cycle', doseMg: 260, enrolled: 48, medianDays: 142 }
    ]
  },
  'LIF-2088': {
    title: 'Targeted Kinase Maintenance Cohort',
    lead: 'Dr. Cian Gallagher',
    arms: [
      { arm: 'Arm A · 150mg QD', doseMg: 150, enrolled: 62, medianDays: 196 },
      { arm: 'Arm B · 200mg QD', doseMg: 200, enrolled: 59, medianDays: 214 }
    ]
  }
};

export const load: PageServerLoad = ({ params }) => {
  const record = REGISTRY[params.code];
  if (!record) error(404, 'Clinical protocol not registered');
  return {
    phase: params.phase,
    code: params.code,
    record,
    siblings: Object.keys(REGISTRY)
  };
};""",
                ),
                (
                    "src/routes/protocols/[phase=phase]/[code=protocol]/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import { resolve } from '$app/paths';
  import type { PageProps } from './$types';

  let { data }: PageProps = $props();
  const totalEnrolled = $derived(
    data.record.arms.reduce((acc: number, arm: { readonly enrolled: number }) => acc + arm.enrolled, 0)
  );
</script>

<main class="clinical">
  <header class="top">
    <div>
      <p class="eyebrow">LIFFEY ONCOLOGY · DUBLIN · {data.phase.toUpperCase()}</p>
      <h1>{data.code}: {data.record.title}</h1>
      <p class="lead">Principal Investigator: {data.record.lead} · Enrolled: {totalEnrolled}</p>
    </div>
    <nav class="switch" aria-label="Registered protocols">
      {#each data.siblings as sibling (sibling)}
        <a
          class={['pill', sibling === data.code && 'cur']}
          href={resolve('/protocols/[phase=phase]/[code=protocol]', { phase: data.phase, code: sibling })}
        >
          {sibling}
        </a>
      {/each}
    </nav>
  </header>

  <section class="wrap">
    <table class="arms">
      <thead>
        <tr>
          <th scope="col">Cohort Arm</th>
          <th scope="col">Dose (mg)</th>
          <th scope="col">Enrolled (n)</th>
          <th scope="col">Median Cycle (days)</th>
        </tr>
      </thead>
      <tbody>
        {#each data.record.arms as arm (arm.arm)}
          <tr>
            <td>{arm.arm}</td>
            <td class="num">{arm.doseMg}</td>
            <td class="num">{arm.enrolled}</td>
            <td class="num">{arm.medianDays}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  </section>
</main>

<style>
  :global(:root) {
    --bg: oklch(0.98 0.004 250);
    --card: oklch(0.95 0.008 250);
    --ink: oklch(0.18 0.03 255);
    --muted: oklch(0.42 0.028 255);
    --cobalt: oklch(0.42 0.14 258);
    --rule: oklch(0.84 0.015 252);
  }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Plus Jakarta Sans Variable', system-ui, sans-serif; }
  .clinical { max-width: 64rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.5rem); display: grid; gap: 1.25rem; }
  .top { display: flex; justify-content: space-between; align-items: end; flex-wrap: wrap; gap: 1rem; border-bottom: 1px solid var(--rule); padding-bottom: 1rem; }
  .eyebrow { margin: 0 0 0.25rem; font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; letter-spacing: 0.1em; color: var(--cobalt); }
  h1 { margin: 0; font-size: clamp(1.55rem, 2.8vw, 2.2rem); }
  .lead { margin: 0.35rem 0 0; color: var(--muted); font-size: 0.92rem; }
  .switch { display: flex; gap: 0.45rem; }
  .pill { border: 1px solid var(--rule); border-radius: 2px; padding: 0.45rem 0.75rem; text-decoration: none; color: var(--ink); background: var(--card); font: 600 0.78rem/1 'JetBrains Mono Variable', monospace; }
  .pill.cur { background: var(--cobalt); color: oklch(0.985 0.004 250); border-color: var(--cobalt); }
  .pill:focus-visible { outline: 2px solid var(--cobalt); outline-offset: 2px; }
  .wrap { border: 1px solid var(--rule); border-radius: 2px; background: var(--card); overflow-x: auto; }
  .arms { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { padding: 0.75rem 0.95rem; text-align: left; border-bottom: 1px solid var(--rule); }
  th { font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); }
  .num { text-align: right; font-family: 'JetBrains Mono Variable', monospace; }
</style>""",
                ),
            ],
        )
    )

    # 6. Gdańsk — Motława Drydock Security Gateway (@sveltejs/kit/hooks: Handle, HandleServerError, HandleFetch, sequence + +error.svelte reading page from $app/state)
    rows.append(
        _make_row(
            "v9_sk35_06_gdansk_drydock_hooks",
            "Implement SvelteKit 3.5.2 server hooks and an error boundary page for Motława Drydock Operations in Gdańsk. In `src/hooks.server.ts`, compose `Handle` hooks with `sequence`, inject internal telemetry auth headers in `HandleFetch`, and implement `HandleServerError` (imported from `@sveltejs/kit/hooks`) that distinguishes `kind === 'validation'` remote errors from unexpected failures while attaching a trace ID to `App.Error`. Build `src/routes/+error.svelte` using `page` from `$app/state` and `resolve` from `$app/paths`.",
            """- Import `sequence` and types `Handle`, `HandleFetch`, `HandleServerError` from `@sveltejs/kit/hooks` (the canonical SvelteKit 3.5.2 subpath).
- Augment `App.Error` and `App.Locals` in `src/app.d.ts` (`status` is built-in on SvelteKit 3 `App.Error`, plus custom `traceId`).
- Handle `kind === 'validation'` inside `handleError` without leaking internal stack traces, returning `{ status: 400, message, traceId }`.
- Render `src/routes/+error.svelte` reading `page.status` and `page.error` directly from `$app/state` with a recovery link via `resolve('/')`.""",
            "Below are the SvelteKit 3.5.2 server hooks, `App.Error` declarations, and `$app/state` error view for Motława Drydock.",
            [
                (
                    "src/app.d.ts",
                    "ts",
                    """declare global {
  namespace App {
    interface Error {
      message: string;
      traceId: string;
    }
    interface Locals {
      traceId: string;
      operatorBadge: string | null;
    }
  }
}

export {};""",
                ),
                (
                    "src/hooks.server.ts",
                    "ts",
                    """import { sequence, type Handle, type HandleFetch, type HandleServerError } from '@sveltejs/kit/hooks';

const attachTrace: Handle = async ({ event, resolve }) => {
  event.locals.traceId = crypto.randomUUID().slice(0, 12);
  event.locals.operatorBadge = event.cookies.get('drydock_badge') ?? null;
  const response = await resolve(event);
  response.headers.set('x-drydock-trace', event.locals.traceId);
  return response;
};

const enforceSecurityHeaders: Handle = async ({ event, resolve }) => {
  const response = await resolve(event);
  response.headers.set('x-frame-options', 'DENY');
  response.headers.set('referrer-policy', 'strict-origin-when-cross-origin');
  return response;
};

export const handle = sequence(attachTrace, enforceSecurityHeaders);

export const handleFetch: HandleFetch = ({ event, request, fetch }) => {
  if (request.url.startsWith('https://telemetry.motlawa.internal/')) {
    const next = new Request(request, {
      headers: new Headers(request.headers)
    });
    next.headers.set('x-drydock-trace', event.locals.traceId);
    if (event.locals.operatorBadge) {
      next.headers.set('x-operator-badge', event.locals.operatorBadge);
    }
    return fetch(next);
  }
  return fetch(request);
};

export const handleError: HandleServerError = ({ kind, error, issues, event }) => {
  const traceId = event.locals.traceId || 'untracked';
  if (kind === 'validation') {
    console.warn(`[${traceId}] Remote validation rejected:`, issues);
    return {
      status: 400,
      message: 'Submitted dock payload failed schema verification.',
      traceId
    };
  }
  if (kind === 'unknown') {
    console.error(`[${traceId}] Unexpected drydock error:`, error);
  }
  return {
    traceId
  };
};""",
                ),
                (
                    "src/routes/+error.svelte",
                    "svelte",
                    """<script lang="ts">
  import { resolve } from '$app/paths';
  import { page } from '$app/state';
</script>

<main class="fault">
  <section class="panel" role="alert">
    <p class="eyebrow">MOTŁAWA DRYDOCK GATEWAY · GDAŃSK</p>
    <h1>HTTP {page.status}</h1>
    <p class="msg">{page.error?.message ?? 'The requested dock control route could not be served.'}</p>
    <dl class="meta">
      <div>
        <dt>Trace ID</dt>
        <dd>{page.error?.traceId ?? 'unavailable'}</dd>
      </div>
      <div>
        <dt>Path</dt>
        <dd>{page.url.pathname}</dd>
      </div>
    </dl>
    <a class="back" href={resolve('/')}>Return to Dock Overview</a>
  </section>
</main>

<style>
  :global(:root) {
    --bg: oklch(0.16 0.015 245);
    --card: oklch(0.21 0.018 245);
    --ink: oklch(0.95 0.008 240);
    --dim: oklch(0.73 0.02 242);
    --signal: oklch(0.72 0.14 30);
    --rule: oklch(0.34 0.022 245);
  }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Archivo Variable', system-ui, sans-serif; }
  .fault { min-height: 100svh; display: grid; place-items: center; padding: 1.5rem; }
  .panel { max-width: 34rem; width: 100%; background: var(--card); border: 1px solid var(--rule); border-top: 3px solid var(--signal); border-radius: 2px; padding: 1.5rem; display: grid; gap: 0.9rem; }
  .eyebrow { margin: 0; font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; letter-spacing: 0.1em; color: var(--signal); }
  h1 { margin: 0; font: 700 2.6rem/1 'JetBrains Mono Variable', monospace; font-variant-numeric: tabular-nums; }
  .msg { margin: 0; line-height: 1.5; color: var(--ink); }
  .meta { margin: 0; display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; border-block: 1px solid var(--rule); padding-block: 0.75rem; }
  dt { font: 600 0.7rem/1.2 'JetBrains Mono Variable', monospace; text-transform: uppercase; color: var(--dim); }
  dd { margin: 0.25rem 0 0; font: 500 0.85rem/1.3 'JetBrains Mono Variable', monospace; word-break: break-all; }
  .back { justify-self: start; border: 1px solid var(--rule); border-radius: 2px; padding: 0.55rem 0.9rem; color: var(--ink); text-decoration: none; font: 600 0.8rem/1 'JetBrains Mono Variable', monospace; }
  .back:focus-visible { outline: 2px solid var(--signal); outline-offset: 2px; }
</style>""",
                ),
            ],
        )
    )

    # 7. Valparaíso — Cordillera Borehole Seismograph Network ($app/state page ReadonlyURL copy, navigating, updated, $app/navigation goto + refreshAll)
    rows.append(
        _make_row(
            "v9_sk35_07_valparaiso_seismic_state",
            "Build a SvelteKit 3.5.2 + Svelte 5.60.2 borehole seismograph monitoring shell for Observatorio Cordillera in Valparaíso. Use `page`, `navigating`, and `updated` from `$app/state`. Because `page.url` is a `ReadonlyURL` in SvelteKit 3, copy it with `new URL(page.url.href)` before updating query filters and navigating with `goto(nextUrl, { replace: true, reset: false })`. Provide a live deployment banner bound to `updated.current` + `updated.check()`, and a manual `refreshAll()` trigger from `$app/navigation`.",
            """- Read `page`, `navigating`, and `updated` directly from `$app/state` without store `$` prefixes.
- Copy `page.url` via `new URL(page.url.href)` before mutating `searchParams.set('band', ...)` or `searchParams.delete(...)`, then commit via `goto(url, { replace: true, reset: false })`.
- Expose `refreshAll()` from `$app/navigation` so active loaders and remote queries re-run without clearing `page.state`.
- Display an accessible deployment update banner when `updated.current` flips true and allow forcing `updated.check()`.""",
            "Here is the Valparaíso seismograph filter and status shell using `$app/state` (`ReadonlyURL` cloning, `navigating`, `updated`) and `$app/navigation` (`goto`, `refreshAll`).",
            [
                (
                    "src/routes/seismic/+page.ts",
                    "ts",
                    """import type { PageLoad } from './$types';

export interface StationReading {
  readonly id: string;
  readonly ridge: string;
  readonly band: 'micro' | 'regional' | 'teleseismic';
  readonly pgaGal: number;
}

const READINGS: readonly StationReading[] = [
  { id: 'VLP-01', ridge: 'Cerro Alegre', band: 'micro', pgaGal: 0.42 },
  { id: 'VLP-04', ridge: 'Laguna Verde', band: 'regional', pgaGal: 2.18 },
  { id: 'VLP-09', ridge: 'Placilla East', band: 'teleseismic', pgaGal: 0.91 }
];

export const load: PageLoad = ({ url }) => {
  const band = url.searchParams.get('band') ?? 'all';
  const filtered = band === 'all' ? READINGS : READINGS.filter((r) => r.band === band);
  return { band, stations: filtered, fetchedAt: new Date().toISOString() };
};""",
                ),
                (
                    "src/routes/seismic/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import { goto, refreshAll } from '$app/navigation';
  import { navigating, page, updated } from '$app/state';
  import type { PageProps } from './$types';

  let { data }: PageProps = $props();
  const bands = ['all', 'micro', 'regional', 'teleseismic'] as const;
  let syncing = $state(false);
  let checkStatus = $state('');

  const activeBand = $derived(page.url.searchParams.get('band') ?? 'all');

  async function selectBand(band: (typeof bands)[number]): Promise<void> {
    const nextUrl = new URL(page.url.href);
    if (band === 'all') {
      nextUrl.searchParams.delete('band');
    } else {
      nextUrl.searchParams.set('band', band);
    }
    await goto(nextUrl, { replace: true, reset: false });
  }

  async function syncNow(): Promise<void> {
    syncing = true;
    try {
      await refreshAll();
    } finally {
      syncing = false;
    }
  }

  async function checkRelease(): Promise<void> {
    const hasNew = await updated.check();
    checkStatus = hasNew ? 'New observatory build detected.' : 'Running current build.';
  }
</script>

<main class="obs">
  {#if updated.current}
    <div class="banner" role="status">
      <span>A newer seismograph console build is available.</span>
      <button type="button" class="btn" onclick={() => location.reload()}>Reload Console</button>
    </div>
  {/if}

  <header class="head">
    <div>
      <p class="kicker">OBSERVATORIO CORDILLERA · VALPARAÍSO</p>
      <h1>Borehole Seismograph Feed</h1>
    </div>
    <div class="actions">
      <button type="button" class="btn" disabled={syncing} onclick={syncNow}>
        {syncing ? 'Refreshing…' : 'Refresh All'}
      </button>
      <button type="button" class="ghost" onclick={checkRelease}>Check Build</button>
    </div>
  </header>

  <nav class="bands" aria-label="Frequency band filter">
    {#each bands as band (band)}
      <button
        type="button"
        class={['tab', activeBand === band && 'on']}
        aria-pressed={activeBand === band}
        onclick={() => selectBand(band)}
      >
        {band}
      </button>
    {/each}
    {#if navigating.to}
      <span class="navnote" role="status">Transitioning to {navigating.to.url.search || 'all bands'}…</span>
    {/if}
  </nav>

  {#if checkStatus}
    <p class="meta" role="status">{checkStatus}</p>
  {/if}

  <table class="tbl">
    <thead>
      <tr>
        <th scope="col">Station</th>
        <th scope="col">Ridge</th>
        <th scope="col">Band</th>
        <th scope="col">PGA (Gal)</th>
      </tr>
    </thead>
    <tbody>
      {#each data.stations as station (station.id)}
        <tr>
          <td class="mono">{station.id}</td>
          <td>{station.ridge}</td>
          <td>{station.band}</td>
          <td class="num">{station.pgaGal.toFixed(2)}</td>
        </tr>
      {/each}
    </tbody>
  </table>
</main>

<style>
  :global(:root) {
    --bg: oklch(0.965 0.006 235);
    --card: oklch(0.935 0.01 235);
    --ink: oklch(0.18 0.02 245);
    --muted: oklch(0.43 0.022 245);
    --verm: oklch(0.5 0.17 28);
    --rule: oklch(0.82 0.016 240);
  }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', system-ui, sans-serif; }
  .obs { max-width: 62rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.3rem); display: grid; gap: 1rem; }
  .banner { display: flex; justify-content: space-between; align-items: center; gap: 1rem; padding: 0.75rem 1rem; background: var(--card); border: 1px solid var(--verm); border-radius: 2px; }
  .head { display: flex; justify-content: space-between; align-items: end; flex-wrap: wrap; gap: 1rem; border-bottom: 1px solid var(--rule); padding-bottom: 0.9rem; }
  .kicker { margin: 0 0 0.25rem; font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; letter-spacing: 0.1em; color: var(--verm); }
  h1 { margin: 0; font-size: clamp(1.65rem, 3vw, 2.3rem); }
  .actions, .bands { display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; }
  .btn, .ghost, .tab { border: 1px solid var(--rule); border-radius: 2px; padding: 0.48rem 0.85rem; background: var(--card); color: var(--ink); font: 600 0.78rem/1 'JetBrains Mono Variable', monospace; cursor: pointer; }
  .btn, .tab.on { background: var(--verm); color: oklch(0.985 0.004 235); border-color: var(--verm); }
  button:focus-visible { outline: 2px solid var(--verm); outline-offset: 2px; }
  .navnote, .meta { margin: 0; font: 500 0.78rem/1.3 'JetBrains Mono Variable', monospace; color: var(--muted); }
  .tbl { width: 100%; border-collapse: collapse; background: var(--card); border: 1px solid var(--rule); font-variant-numeric: tabular-nums; }
  th, td { padding: 0.72rem 0.9rem; border-bottom: 1px solid var(--rule); text-align: left; }
  th { font: 600 0.72rem/1.2 'JetBrains Mono Variable', monospace; text-transform: uppercase; color: var(--muted); }
  .mono, .num { font-family: 'JetBrains Mono Variable', monospace; }
  .num { text-align: right; }
</style>""",
                ),
            ],
        )
    )

    # 8. Stuttgart — Neckar Wind-Tunnel Balance Console (beforeNavigate, afterNavigate, snapshot, bind:value={getter, setter} function bindings)
    rows.append(
        _make_row(
            "v9_sk35_08_stuttgart_windtunnel_bindings",
            "Create a SvelteKit 3.5.2 + Svelte 5.60.2 wind-tunnel aerodynamic test-run configuration page for Neckar Aero Lab in Stuttgart. Use Svelte 5 function bindings (`bind:value={getter, setter}`) to normalize run identifiers to uppercase alphanumeric codes and clamp dynamic pressure within `[120, 4800]` Pa. Guard unsaved edits with `beforeNavigate`, log route arrivals with `afterNavigate`, and preserve in-progress drafts across history traversal with `snapshot` from `$app/navigation`.",
            """- Use `bind:value={() => runCode, (next) => ...}` and a numeric clamped function binding for dynamic pressure so invalid characters or out-of-range Pascals never enter `$state`.
- Register `beforeNavigate` to cancel navigation when `dirty` is true (unless the operator confirms discarding) and `afterNavigate` to record the latest arrival timestamp.
- Call `snapshot({ id: 'neckar-tunnel-draft', capture, restore, reset })` from `$app/navigation` so browser back/forward restores drafts cleanly.""",
            "Below is the Stuttgart wind-tunnel configuration console combining Svelte 5 function bindings with SvelteKit 3.5.2 navigation guards and `snapshot`.",
            [
                (
                    "src/routes/tunnel/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import { afterNavigate, beforeNavigate, snapshot } from '$app/navigation';
  import { resolve } from '$app/paths';

  let runCode = $state('NCK-042');
  let pressurePa = $state(1850);
  let yawDeg = $state(0);
  let dirty = $state(false);
  let navLog = $state('Ready for calibration run.');

  interface TunnelDraft {
    runCode: string;
    pressurePa: number;
    yawDeg: number;
  }

  snapshot<TunnelDraft>({
    id: 'neckar-tunnel-draft',
    capture: () => ({ runCode, pressurePa, yawDeg }),
    restore: (saved: TunnelDraft) => {
      runCode = saved.runCode;
      pressurePa = saved.pressurePa;
      yawDeg = saved.yawDeg;
      dirty = true;
    },
    reset: () => {
      runCode = 'NCK-042';
      pressurePa = 1850;
      yawDeg = 0;
      dirty = false;
    }
  });

  beforeNavigate((navigation: { shallow?: boolean; type: string; cancel: () => void }) => {
    if (!dirty || navigation.shallow) return;
    if (navigation.type === 'leave') {
      navigation.cancel();
      return;
    }
    if (!window.confirm('Discard unsaved wind-tunnel configuration?')) {
      navigation.cancel();
    }
  });

  afterNavigate((navigation: { type: string; to: { url: URL } | null }) => {
    const dest = navigation.to?.url.pathname ?? '/tunnel';
    navLog = `Loaded ${dest} via ${navigation.type}`;
  });

  function setRunCode(raw: string): void {
    runCode = raw.toUpperCase().replace(/[^A-Z0-9-]/g, '').slice(0, 10);
    dirty = true;
  }

  function setPressure(raw: string): void {
    const parsed = Number(raw);
    if (!Number.isFinite(parsed)) return;
    pressurePa = Math.min(4800, Math.max(120, Math.round(parsed)));
    dirty = true;
  }

  function commitRun(): void {
    dirty = false;
    navLog = `Committed ${runCode} at ${pressurePa} Pa (yaw ${yawDeg}°).`;
  }
</script>

<main class="bench">
  <header class="hdr">
    <div>
      <p class="eyebrow">NECKAR AERO LAB · STUTTGART</p>
      <h1>Wind-Tunnel Balance Configuration</h1>
    </div>
    <a class="link" href={resolve('/')}>Facility Index</a>
  </header>

  <section class="card">
    <div class="fields">
      <label class="ctrl">
        <span>Run Identifier (Uppercase A–Z / 0–9)</span>
        <input type="text" bind:value={() => runCode, setRunCode} />
      </label>

      <label class="ctrl">
        <span>Dynamic Pressure (120–4800 Pa)</span>
        <input type="number" min="120" max="4800" step="10" bind:value={() => String(pressurePa), setPressure} />
      </label>

      <label class="ctrl">
        <span>Sting Yaw Angle ({yawDeg}°)</span>
        <input type="range" min="-18" max="18" step="1" bind:value={yawDeg} oninput={() => (dirty = true)} />
      </label>
    </div>

    <div class="foot">
      <span class="state">{dirty ? 'UNSAVED DRAFT (GUARD ACTIVE)' : 'SYNCHRONIZED'}</span>
      <button type="button" class="save" onclick={commitRun}>Commit Run Profile</button>
    </div>
    <p class="log" role="status">{navLog}</p>
  </section>
</main>

<style>
  :global(:root) {
    --paper: oklch(0.976 0.005 95);
    --surface: oklch(0.946 0.008 95);
    --ink: oklch(0.19 0.018 250);
    --muted: oklch(0.44 0.02 250);
    --blue: oklch(0.41 0.12 248);
    --rule: oklch(0.83 0.012 95);
  }
  :global(body) { margin: 0; background: var(--paper); color: var(--ink); font-family: 'Rethink Sans Variable', system-ui, sans-serif; }
  .bench { max-width: 54rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.4rem); display: grid; gap: 1.25rem; }
  .hdr { display: flex; justify-content: space-between; align-items: end; gap: 1rem; border-bottom: 1px solid var(--rule); padding-bottom: 0.9rem; }
  .eyebrow { margin: 0 0 0.2rem; font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; letter-spacing: 0.1em; color: var(--blue); }
  h1 { margin: 0; font-size: clamp(1.6rem, 3vw, 2.25rem); }
  .link { color: var(--blue); text-decoration: none; font: 600 0.8rem/1 'JetBrains Mono Variable', monospace; }
  .card { background: var(--surface); border: 1px solid var(--rule); border-radius: 2px; padding: 1.25rem; display: grid; gap: 1.1rem; }
  .fields { display: grid; grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr)); gap: 1rem; }
  .ctrl { display: grid; gap: 0.35rem; font-size: 0.84rem; font-weight: 600; }
  input[type='text'], input[type='number'] { font: 500 0.95rem/1.2 'JetBrains Mono Variable', monospace; padding: 0.55rem 0.65rem; border: 1px solid var(--rule); border-radius: 2px; background: var(--paper); color: var(--ink); }
  input:focus-visible, .save:focus-visible, .link:focus-visible { outline: 2px solid var(--blue); outline-offset: 2px; }
  .foot { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.75rem; border-top: 1px solid var(--rule); padding-top: 0.95rem; }
  .state, .log { margin: 0; font: 600 0.76rem/1.3 'JetBrains Mono Variable', monospace; color: var(--muted); }
  .save { border: 1px solid var(--blue); border-radius: 2px; background: var(--blue); color: oklch(0.985 0.004 95); padding: 0.58rem 1rem; font: 600 0.8rem/1 'JetBrains Mono Variable', monospace; cursor: pointer; }
</style>""",
                ),
            ],
        )
    )

    # 9. Toulouse — Garonne Flight-Test Harness Inspector ({@attach}, Attachment<T>, createAttachmentKey, fromAction, $bindable)
    rows.append(
        _make_row(
            "v9_sk35_09_toulouse_avionics_attachments",
            "Build a Svelte 5.60.2 + SvelteKit 3.5.2 flight-test wiring harness inspector for Garonne Avionics in Toulouse. Author `#lib/attachments/avionics.ts` exporting an `Attachment<HTMLElement>` factory for keyboard roving focus, a `createAttachmentKey()` programmatic props builder for bus-probe tooltips, and `fromAction()` bridging a legacy DOM resize-observer action. Forward attachments cleanly through a reusable `#lib/components/HarnessButton.svelte` wrapper component with `$bindable()` selection state, styled in dark cockpit-phosphor OKLCH.",
            """- Use `Attachment`, `createAttachmentKey`, and `fromAction` from `svelte/attachments` in `#lib/attachments/avionics.ts`.
- Forward `{@attach ...}` and programmatic attachment symbols through `HarnessButton.svelte` by spreading `...rest` onto the native `<button>` and exposing a `$bindable()` active prop.
- Attach both `{@attach ...}` and `fromAction(...)` in `src/routes/harness/+page.svelte` with complete cleanup returns so zero listeners or observers leak.""",
            "Here is the Toulouse avionics harness inspector showcasing Svelte 5.60.2 `{@attach}`, `Attachment<T>`, `createAttachmentKey()`, `fromAction()`, and `$bindable()`.",
            [
                (
                    "src/lib/attachments/avionics.ts",
                    "ts",
                    """import { createAttachmentKey, fromAction, type Attachment } from 'svelte/attachments';
import type { Action } from 'svelte/action';

export function rovingArrowFocus(onMove: (delta: -1 | 1) => void): Attachment<HTMLElement> {
  return (node) => {
    const onKey = (ev: KeyboardEvent): void => {
      if (ev.key === 'ArrowRight' || ev.key === 'ArrowDown') {
        ev.preventDefault();
        onMove(1);
      } else if (ev.key === 'ArrowLeft' || ev.key === 'ArrowUp') {
        ev.preventDefault();
        onMove(-1);
      }
    };
    node.addEventListener('keydown', onKey);
    return () => node.removeEventListener('keydown', onKey);
  };
}

export function buildProbeTriggerProps(label: string, onSelect: () => void): Record<PropertyKey, unknown> {
  return {
    'aria-label': label,
    onclick: onSelect,
    [createAttachmentKey()]: ((el: HTMLElement) => {
      el.dataset.probeReady = 'true';
      return () => {
        delete el.dataset.probeReady;
      };
    }) satisfies Attachment<HTMLElement>
  };
}

const legacyMeasureWidth: Action<HTMLElement, (widthPx: number) => void> = (node, report) => {
  let cb = report;
  const ro = new ResizeObserver((entries) => {
    const width = Math.round(entries[0]?.contentRect.width ?? node.clientWidth);
    cb(width);
  });
  ro.observe(node);
  return {
    update(next) {
      cb = next;
    },
    destroy() {
      ro.disconnect();
    }
  };
};

export function observePanelWidth(report: (widthPx: number) => void): Attachment<HTMLElement> {
  return fromAction(legacyMeasureWidth, () => report);
}""",
                ),
                (
                    "src/lib/components/HarnessButton.svelte",
                    "svelte",
                    """<script lang="ts">
  import type { Snippet } from 'svelte';
  import type { HTMLButtonAttributes } from 'svelte/elements';

  interface Props extends HTMLButtonAttributes {
    selected?: boolean;
    children?: Snippet;
  }

  let { selected = $bindable(false), children, ...rest }: Props = $props();
</script>

<button
  type="button"
  class={['hbtn', selected && 'sel']}
  aria-pressed={selected}
  {...rest}
>
  {@render children?.()}
</button>

<style>
  .hbtn {
    border: 1px solid oklch(0.35 0.025 160);
    border-radius: 2px;
    background: oklch(0.19 0.015 160);
    color: oklch(0.93 0.02 155);
    padding: 0.6rem 0.9rem;
    font: 600 0.8rem/1.2 'JetBrains Mono Variable', monospace;
    cursor: pointer;
    text-align: left;
  }
  .hbtn.sel {
    border-color: oklch(0.78 0.16 152);
    background: oklch(0.25 0.045 155);
    color: oklch(0.97 0.02 152);
  }
  .hbtn:focus-visible {
    outline: 2px solid oklch(0.78 0.16 152);
    outline-offset: 2px;
  }
</style>""",
                ),
                (
                    "src/routes/harness/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import HarnessButton from '#lib/components/HarnessButton.svelte';
  import { buildProbeTriggerProps, observePanelWidth, rovingArrowFocus } from '#lib/attachments/avionics.ts';

  interface BusChannel {
    readonly id: string;
    readonly protocol: string;
    readonly impedanceOhm: number;
  }

  const channels: readonly BusChannel[] = [
    { id: 'AFDX-A1', protocol: 'ARINC 664', impedanceOhm: 100 },
    { id: 'CAN-B4', protocol: 'ARINC 825', impedanceOhm: 120 },
    { id: 'MIL-C2', protocol: '1553B Dual', impedanceOhm: 78 }
  ];

  let activeIndex = $state(0);
  let panelWidth = $state(0);
  const current = $derived(channels[activeIndex]);

  function shiftChannel(delta: -1 | 1): void {
    activeIndex = (activeIndex + delta + channels.length) % channels.length;
  }
</script>

<main class="cockpit" {@attach observePanelWidth((w: number) => (panelWidth = w))}>
  <header class="hdr">
    <div>
      <p class="tag">GARONNE AVIONICS · TOULOUSE</p>
      <h1>Flight-Test Harness Inspector</h1>
    </div>
    <span class="width">VIEWPORT {panelWidth}px</span>
  </header>

  <div class="rail" role="toolbar" aria-label="Avionics bus channels" {@attach rovingArrowFocus(shiftChannel)}>
    {#each channels as ch, idx (ch.id)}
      <HarnessButton
        selected={activeIndex === idx}
        {...buildProbeTriggerProps(`Inspect ${ch.id}`, () => (activeIndex = idx))}
      >
        {ch.id} · {ch.protocol}
      </HarnessButton>
    {/each}
  </div>

  <section class="probe" aria-live="polite">
    <h2>{current.id}</h2>
    <p>Protocol: {current.protocol} · Termination Impedance: {current.impedanceOhm} Ω</p>
  </section>
</main>

<style>
  :global(:root) {
    --bg: oklch(0.135 0.012 162);
    --sf: oklch(0.185 0.016 162);
    --ink: oklch(0.94 0.018 155);
    --ph: oklch(0.78 0.16 152);
    --rl: oklch(0.32 0.025 160);
  }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Space Grotesk Variable', system-ui, sans-serif; }
  .cockpit { max-width: 58rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.25rem); display: grid; gap: 1.2rem; }
  .hdr { display: flex; justify-content: space-between; align-items: end; flex-wrap: wrap; gap: 0.75rem; border-bottom: 1px solid var(--rl); padding-bottom: 0.9rem; }
  .tag, .width { margin: 0; font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; letter-spacing: 0.1em; color: var(--ph); font-variant-numeric: tabular-nums; }
  h1 { margin: 0.2rem 0 0; font-size: clamp(1.6rem, 3vw, 2.25rem); }
  .rail { display: flex; flex-wrap: wrap; gap: 0.6rem; }
  .probe { background: var(--sf); border: 1px solid var(--rl); border-radius: 2px; padding: 1.15rem; }
  h2 { margin: 0 0 0.4rem; font-family: 'JetBrains Mono Variable', monospace; color: var(--ph); }
  .probe p { margin: 0; line-height: 1.5; }
</style>""",
                ),
            ],
        )
    )

    # 10. Edinburgh — Forth Cartographic Folio Workbench (createContext<T>(), LayoutProps, {#snippet}/{@render}, $derived.by())
    rows.append(
        _make_row(
            "v9_sk35_10_edinburgh_cartography_context",
            "Author a SvelteKit 3.5.2 + Svelte 5.60.2 cartographic folio workbench for Forth Map Society in Edinburgh. Define a strictly typed context in `#lib/context/folio.ts` using `createContext<FolioState>()` from `svelte`, initialize it inside `src/routes/folios/+layout.svelte` typed with `LayoutProps` from `./$types`, and consume it inside `src/routes/folios/+page.svelte` alongside a composable `#lib/components/FolioShell.svelte` using `{#snippet}` / `{@render}` slots and `$derived.by()` citation formatting.",
            """- Use Svelte 5.40+ `createContext<FolioContext>()` to generate typed `[getFolioContext, setFolioContext]` helpers without string keys or type casts.
- Type `src/routes/folios/+layout.svelte` with `LayoutProps` from `./$types` and provide reactive `$state` getters/mutators through context.
- Compose `FolioShell.svelte` with named `Snippet` props (`header`, `aside`, `children`) rendered via `{@render ...}` and compute Chicago-style map citations via `$derived.by()`.""",
            "Here is the Edinburgh cartographic folio workbench using `createContext<T>()`, `LayoutProps`, `{#snippet}` / `{@render}`, and `$derived.by()`.",
            [
                (
                    "src/lib/context/folio.ts",
                    "ts",
                    """import { createContext } from 'svelte';

export interface MapPlate {
  readonly shelfmark: string;
  readonly surveyor: string;
  readonly year: number;
  readonly scaleRatio: string;
  readonly title: string;
}

export interface FolioContext {
  readonly plates: readonly MapPlate[];
  readonly activeShelfmark: string;
  selectPlate: (shelfmark: string) => void;
}

export const [getFolioContext, setFolioContext] = createContext<FolioContext>();""",
                ),
                (
                    "src/lib/components/FolioShell.svelte",
                    "svelte",
                    """<script lang="ts">
  import type { Snippet } from 'svelte';

  interface Props {
    header?: Snippet;
    aside?: Snippet;
    children?: Snippet;
  }

  let { header, aside, children }: Props = $props();
</script>

<div class="shell">
  <header class="top">{@render header?.()}</header>
  <aside class="rail">{@render aside?.()}</aside>
  <section class="stage">{@render children?.()}</section>
</div>

<style>
  .shell { max-width: 68rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.4rem); display: grid; grid-template-columns: minmax(0, 16rem) minmax(0, 1fr); gap: 1.25rem; }
  .top { grid-column: 1 / -1; border-bottom: 1px solid oklch(0.81 0.02 78); padding-bottom: 0.9rem; }
  .rail, .stage { background: oklch(0.945 0.015 80); border: 1px solid oklch(0.81 0.02 78); border-radius: 2px; padding: 1.1rem; }
  @media (max-width: 780px) { .shell { grid-template-columns: 1fr; } }
</style>""",
                ),
                (
                    "src/routes/folios/+layout.svelte",
                    "svelte",
                    """<script lang="ts">
  import { setFolioContext, type MapPlate } from '#lib/context/folio.ts';
  import type { LayoutProps } from './$types';

  let { children }: LayoutProps = $props();

  const plates: readonly MapPlate[] = [
    { shelfmark: 'FMS-1792-A', surveyor: 'John Ainslie', year: 1792, scaleRatio: '1:63,360', title: 'Firth of Forth Soundings & Shoals' },
    { shelfmark: 'FMS-1824-C', surveyor: 'Thomas Telford', year: 1824, scaleRatio: '1:25,000', title: 'Union Canal Approaches to Lothian' },
    { shelfmark: 'FMS-1855-E', surveyor: 'Ordnance Survey', year: 1855, scaleRatio: '1:10,560', title: 'Leith Pier & Water of Leith Contours' }
  ];

  let activeShelfmark = $state(plates[0].shelfmark);

  setFolioContext({
    plates,
    get activeShelfmark() {
      return activeShelfmark;
    },
    selectPlate(shelfmark: string) {
      activeShelfmark = shelfmark;
    }
  });
</script>

{@render children()}""",
                ),
                (
                    "src/routes/folios/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import FolioShell from '#lib/components/FolioShell.svelte';
  import { getFolioContext } from '#lib/context/folio.ts';

  const folio = getFolioContext();
  let includeScale = $state(true);

  const selectedPlate = $derived(
    folio.plates.find((p: { readonly shelfmark: string }) => p.shelfmark === folio.activeShelfmark) ?? folio.plates[0]
  );

  const citation = $derived.by(() => {
    const p = selectedPlate;
    const scalePart = includeScale ? `, scale ${p.scaleRatio}` : '';
    return `${p.surveyor}. "${p.title}" (${p.year}${scalePart}). Forth Map Society, ${p.shelfmark}.`;
  });
</script>

<FolioShell>
  {#snippet header()}
    <p class="kicker">FORTH MAP SOCIETY · EDINBURGH</p>
    <h1>Cartographic Folio Workbench</h1>
  {/snippet}

  {#snippet aside()}
    <nav class="list" aria-label="Map folio plates">
      {#each folio.plates as plate (plate.shelfmark)}
        <button
          type="button"
          class={['pick', plate.shelfmark === folio.activeShelfmark && 'on']}
          aria-pressed={plate.shelfmark === folio.activeShelfmark}
          onclick={() => folio.selectPlate(plate.shelfmark)}
        >
          <span class="mark">{plate.shelfmark}</span>
          <span>{plate.title}</span>
        </button>
      {/each}
    </nav>
  {/snippet}

  <article class="detail">
    <p class="mark">{selectedPlate.shelfmark} · {selectedPlate.year} · {selectedPlate.scaleRatio}</p>
    <h2>{selectedPlate.title}</h2>
    <p class="surv">Surveyor: {selectedPlate.surveyor}</p>
    <label class="opt">
      <input type="checkbox" bind:checked={includeScale} />
      <span>Include scale ratio in archival citation</span>
    </label>
    <blockquote class="cite">{citation}</blockquote>
  </article>
</FolioShell>

<style>
  :global(body) { margin: 0; background: oklch(0.972 0.01 82); color: oklch(0.2 0.024 62); font-family: 'Fraunces Variable', Georgia, serif; }
  .kicker, .mark { margin: 0; font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; letter-spacing: 0.09em; color: oklch(0.45 0.095 62); }
  h1 { margin: 0.25rem 0 0; font-size: clamp(1.8rem, 3.2vw, 2.5rem); font-weight: 500; }
  .list { display: grid; gap: 0.55rem; }
  .pick { display: grid; gap: 0.25rem; text-align: left; padding: 0.65rem; border: 1px solid oklch(0.81 0.02 78); border-radius: 2px; background: oklch(0.972 0.01 82); color: inherit; cursor: pointer; font-family: inherit; }
  .pick.on { border-color: oklch(0.45 0.095 62); background: oklch(0.92 0.025 78); }
  .pick:focus-visible { outline: 2px solid oklch(0.45 0.095 62); outline-offset: 2px; }
  .detail { display: grid; gap: 0.75rem; }
  h2 { margin: 0; font-size: 1.55rem; font-weight: 500; }
  .surv { margin: 0; font-family: 'Rethink Sans Variable', system-ui, sans-serif; }
  .opt { display: flex; gap: 0.5rem; align-items: center; font: 500 0.85rem/1.2 'Rethink Sans Variable', system-ui, sans-serif; }
  .cite { margin: 0; padding: 0.85rem 1rem; border-left: 3px solid oklch(0.45 0.095 62); background: oklch(0.972 0.01 82); font-size: 0.96rem; line-height: 1.5; }
</style>""",
                ),
            ],
        )
    )

    return rows


def _part_2() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # 11. Adelaide — McLaren Vale Vineyard Telemetry Matrix (SvelteMap, SvelteSet, MediaQuery, SvelteURLSearchParams, $state.raw, table tabular-nums)
    rows.append(
        _make_row(
            "v9_sk35_11_adelaide_vineyard_reactivity",
            "Create a Svelte 5.60.2 + SvelteKit 3.5.2 vineyard soil-moisture and canopy sensor matrix for Willunga Ridge Viticulture near Adelaide. Use `SvelteMap`, `SvelteSet`, `MediaQuery`, and `SvelteURLSearchParams` from `svelte/reactivity` together with `$state.raw()` for immutable telemetry snapshots. Allow operators to pin vineyard blocks into a `SvelteSet`, override irrigation targets in a `SvelteMap`, switch density automatically via `MediaQuery`, and inspect live query parameters via `SvelteURLSearchParams` in a tabular-nums table.",
            """- Import `MediaQuery`, `SvelteMap`, `SvelteSet`, and `SvelteURLSearchParams` from `svelte/reactivity`.
- Hold the incoming sensor array in `$state.raw()` to avoid unnecessary deep-proxy overhead on immutable telemetry batches.
- Keep pinned block IDs in a `SvelteSet<string>`, per-block irrigation overrides in a `SvelteMap<string, number>`, and exportable filter query parameters in `SvelteURLSearchParams`.
- Use `new MediaQuery('min-width: 56rem', true)` for responsive table column density with eucalyptus-chalk OKLCH tokens and `tabular-nums`.""",
            "Here is the Adelaide vineyard telemetry matrix combining `SvelteMap`, `SvelteSet`, `MediaQuery`, `SvelteURLSearchParams`, and `$state.raw()`.",
            [
                (
                    "src/routes/vineyard/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import { MediaQuery, SvelteMap, SvelteSet, SvelteURLSearchParams } from 'svelte/reactivity';

  interface BlockSensor {
    readonly blockId: string;
    readonly varietal: string;
    readonly moisturePct: number;
    readonly leafTempC: number;
  }

  let readings = $state.raw<readonly BlockSensor[]>([
    { blockId: 'MV-01', varietal: 'Grenache', moisturePct: 24.6, leafTempC: 27.2 },
    { blockId: 'MV-04', varietal: 'Shiraz', moisturePct: 19.8, leafTempC: 29.5 },
    { blockId: 'MV-07', varietal: 'Fiano', moisturePct: 28.1, leafTempC: 25.4 },
    { blockId: 'MV-11', varietal: 'Tempranillo', moisturePct: 21.3, leafTempC: 28.8 }
  ]);

  const pinned = new SvelteSet<string>(['MV-04']);
  const dripOverrides = new SvelteMap<string, number>([['MV-04', 14]]);
  const queryDraft = new SvelteURLSearchParams('estate=willunga&sort=moisture');
  const wideScreen = new MediaQuery('min-width: 56rem', true);

  const visible = $derived.by(() => {
    const onlyPinned = queryDraft.get('pinned') === '1';
    const base = onlyPinned ? readings.filter((r) => pinned.has(r.blockId)) : [...readings];
    return queryDraft.get('sort') === 'temp'
      ? base.toSorted((a, b) => b.leafTempC - a.leafTempC)
      : base.toSorted((a, b) => a.moisturePct - b.moisturePct);
  });

  function togglePin(id: string): void {
    if (pinned.has(id)) pinned.delete(id);
    else pinned.add(id);
  }

  function bumpDrip(id: string): void {
    dripOverrides.set(id, (dripOverrides.get(id) ?? 8) + 2);
  }

  function refreshSnapshot(): void {
    readings = readings.map((r) => ({
      ...r,
      moisturePct: Math.max(15, Number((r.moisturePct - 0.3).toFixed(1)))
    }));
  }
</script>

<main class="estate">
  <header class="head">
    <div>
      <p class="eyebrow">WILLUNGA RIDGE VITICULTURE · ADELAIDE</p>
      <h1>Canopy & Soil Telemetry Matrix</h1>
    </div>
    <div class="bar">
      <button type="button" class="btn" onclick={() => queryDraft.set('sort', queryDraft.get('sort') === 'temp' ? 'moisture' : 'temp')}>
        Sort: {queryDraft.get('sort')}
      </button>
      <button type="button" class="btn" onclick={() => queryDraft.get('pinned') === '1' ? queryDraft.delete('pinned') : queryDraft.set('pinned', '1')}>
        {queryDraft.get('pinned') === '1' ? 'Show All Blocks' : `Pinned Only (${pinned.size})`}
      </button>
      <button type="button" class="accent" onclick={refreshSnapshot}>Sample Probes</button>
    </div>
  </header>

  <p class="qs">Query string: <code>?{queryDraft.toString()}</code> · Layout: {wideScreen.current ? 'Expanded' : 'Compact'}</p>

  <div class="frame">
    <table class="matrix">
      <thead>
        <tr>
          <th scope="col">Block</th>
          <th scope="col">Varietal</th>
          <th scope="col">Moisture %</th>
          {#if wideScreen.current}
            <th scope="col">Leaf °C</th>
          {/if}
          <th scope="col">Drip (L/hr)</th>
          <th scope="col">Controls</th>
        </tr>
      </thead>
      <tbody>
        {#each visible as row (row.blockId)}
          <tr>
            <td class="mono">{row.blockId}</td>
            <td>{row.varietal}</td>
            <td class="num">{row.moisturePct.toFixed(1)}</td>
            {#if wideScreen.current}
              <td class="num">{row.leafTempC.toFixed(1)}</td>
            {/if}
            <td class="num">{dripOverrides.get(row.blockId) ?? 8}</td>
            <td class="ops">
              <button type="button" class="mini" onclick={() => togglePin(row.blockId)}>
                {pinned.has(row.blockId) ? 'Unpin' : 'Pin'}
              </button>
              <button type="button" class="mini" onclick={() => bumpDrip(row.blockId)}>+2 L/hr</button>
            </td>
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
</main>

<style>
  :global(:root) {
    --bg: oklch(0.97 0.008 130);
    --sf: oklch(0.94 0.012 132);
    --ink: oklch(0.19 0.025 145);
    --mut: oklch(0.42 0.03 145);
    --euc: oklch(0.41 0.09 154);
    --rl: oklch(0.82 0.018 135);
  }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', system-ui, sans-serif; }
  .estate { max-width: 66rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.3rem); display: grid; gap: 1rem; }
  .head { display: flex; justify-content: space-between; align-items: end; flex-wrap: wrap; gap: 1rem; border-bottom: 1px solid var(--rl); padding-bottom: 0.9rem; }
  .eyebrow { margin: 0 0 0.25rem; font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; letter-spacing: 0.1em; color: var(--euc); }
  h1 { margin: 0; font-size: clamp(1.6rem, 3vw, 2.3rem); }
  .bar, .ops { display: flex; flex-wrap: wrap; gap: 0.45rem; }
  .btn, .accent, .mini { border: 1px solid var(--rl); border-radius: 2px; padding: 0.46rem 0.8rem; background: var(--sf); color: var(--ink); font: 600 0.76rem/1 'JetBrains Mono Variable', monospace; cursor: pointer; }
  .accent { background: var(--euc); color: oklch(0.985 0.005 130); border-color: var(--euc); }
  .mini { padding: 0.34rem 0.55rem; font-size: 0.72rem; }
  button:focus-visible { outline: 2px solid var(--euc); outline-offset: 2px; }
  .qs { margin: 0; font: 500 0.8rem/1.3 'JetBrains Mono Variable', monospace; color: var(--mut); }
  .frame { overflow-x: auto; border: 1px solid var(--rl); border-radius: 2px; background: var(--sf); }
  .matrix { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { padding: 0.7rem 0.85rem; text-align: left; border-bottom: 1px solid var(--rl); }
  th { font: 600 0.72rem/1.2 'JetBrains Mono Variable', monospace; text-transform: uppercase; color: var(--mut); }
  .mono, .num { font-family: 'JetBrains Mono Variable', monospace; }
  .num { text-align: right; }
</style>""",
                ),
            ],
        )
    )

    # 12. Helsinki — Kallio Cross-Laminated Timber Yard (form.for(id) isolated row forms, .as('submit', ...), Valibot v.picklist, single-flight query.set())
    rows.append(
        _make_row(
            "v9_sk35_12_helsinki_clt_form_for",
            "Build a SvelteKit 3.5.2 + Svelte 5.60.2 cross-laminated timber grading console for Kallio Puutavara in Helsinki. Use a remote `form` in `src/routes/beams/yard.remote.ts` validated by Valibot 1.6.0 (`v.object`, `v.picklist`, `v.pipe`, `v.number`) with two distinct submit buttons (`approve` and `quarantine` via `.as('submit', value)`). Render one isolated form instance per timber beam using `gradeBeam.for(beam.id)`, populate initial input values via `.as('text', value)` and `.as('number', value)`, and update the cached query in single-flight using `listBeams().set(...)`.",
            """- Export `listBeams` (`query`) and `gradeBeam` (`form`) from `yard.remote.ts`, validating `action: v.picklist(['approve', 'quarantine'])` alongside `id`, `grade`, and `moisturePct`.
- Call `listBeams().set([...beams])` inside the `form` handler so the server pushes the authoritative updated array in the same flight without re-running the query.
- Render each beam row inside a child component `#lib/components/BeamFormRow.svelte` that receives `beam` and instantiates `const rowForm = $derived(gradeBeam.for(beam.id))` so there are zero `state_referenced_locally` warnings and every form row maintains isolated `pending` and `issues` state.""",
            "Below is the Helsinki CLT yard grading console using SvelteKit 3.5.2 `form.for(id)`, dual `.as('submit', ...)` buttons, and single-flight `.set(...)`.",
            [
                (
                    "src/routes/beams/yard.remote.ts",
                    "ts",
                    """import * as v from 'valibot';
import { form, query } from '$app/server';

export interface TimberBeam {
  readonly id: string;
  readonly species: string;
  readonly grade: string;
  readonly moisturePct: number;
  readonly status: 'pending' | 'approved' | 'quarantined';
}

let beams: TimberBeam[] = [
  { id: 'CLT-901', species: 'Nordic Spruce', grade: 'GL28h', moisturePct: 11.4, status: 'pending' },
  { id: 'CLT-904', species: 'Scots Pine', grade: 'GL24c', moisturePct: 13.8, status: 'pending' },
  { id: 'CLT-909', species: 'Nordic Spruce', grade: 'GL30c', moisturePct: 10.9, status: 'approved' }
];

const GradeBeamSchema = v.object({
  id: v.pipe(v.string(), v.regex(/^CLT-\\d{3}$/)),
  grade: v.pipe(v.string(), v.trim(), v.minLength(4)),
  moisturePct: v.pipe(v.number(), v.minValue(6), v.maxValue(24)),
  action: v.picklist(['approve', 'quarantine'])
});

export const listBeams = query(async (): Promise<readonly TimberBeam[]> => {
  return [...beams];
});

export const gradeBeam = form(GradeBeamSchema, async ({ id, grade, moisturePct, action }) => {
  beams = beams.map((item) =>
    item.id === id
      ? { ...item, grade, moisturePct, status: action === 'approve' ? 'approved' : 'quarantined' }
      : item
  );
  listBeams().set([...beams]);
  return { id, status: action };
});""",
                ),
                (
                    "src/lib/components/BeamFormRow.svelte",
                    "svelte",
                    """<script lang="ts">
  import { gradeBeam, type TimberBeam } from '../../routes/beams/yard.remote.ts';

  interface Props {
    beam?: TimberBeam;
  }

  const DEFAULT_BEAM: TimberBeam = {
    id: 'CLT-901',
    species: 'Nordic Spruce',
    grade: 'GL28h',
    moisturePct: 11.4,
    status: 'pending'
  };

  let { beam = DEFAULT_BEAM }: Props = $props();
  const rowForm = $derived(gradeBeam.for(beam.id));
</script>

<form class="row" {...rowForm}>
  <input {...rowForm.fields.id.as('hidden', beam.id)} />
  <div class="id">
    <strong>{beam.id}</strong>
    <span>{beam.species}</span>
  </div>

  <label class="inp">
    <span>Grade</span>
    <input {...rowForm.fields.grade.as('text', beam.grade)} />
  </label>

  <label class="inp">
    <span>Moisture %</span>
    <input {...rowForm.fields.moisturePct.as('number', beam.moisturePct)} step="0.1" />
  </label>

  <span class={['tag', beam.status]}>{beam.status}</span>

  <div class="acts">
    <button {...rowForm.fields.action.as('submit', 'approve')} class="ok" disabled={Boolean(rowForm.pending)}>
      Approve
    </button>
    <button {...rowForm.fields.action.as('submit', 'quarantine')} class="hold" disabled={Boolean(rowForm.pending)}>
      Quarantine
    </button>
  </div>
</form>

<style>
  .row { display: grid; grid-template-columns: 10rem 8rem 7.5rem 7.5rem auto; gap: 0.8rem; align-items: end; padding: 0.9rem; background: oklch(0.955 0.014 88); border: 1px solid oklch(0.82 0.02 85); border-radius: 2px; }
  .id { display: grid; gap: 0.15rem; }
  .id strong { font-family: 'JetBrains Mono Variable', monospace; font-size: 0.88rem; }
  .id span { font-size: 0.82rem; color: oklch(0.42 0.03 85); }
  .inp { display: grid; gap: 0.25rem; font: 600 0.72rem/1.2 'JetBrains Mono Variable', monospace; color: oklch(0.42 0.03 85); }
  input { font: 500 0.86rem/1.2 'JetBrains Mono Variable', monospace; padding: 0.45rem 0.55rem; border: 1px solid oklch(0.8 0.02 85); border-radius: 2px; background: oklch(0.98 0.008 90); color: oklch(0.2 0.025 85); width: 100%; box-sizing: border-box; }
  .tag { font: 600 0.74rem/1 'JetBrains Mono Variable', monospace; text-transform: uppercase; padding: 0.45rem 0.55rem; border: 1px solid oklch(0.8 0.02 85); border-radius: 2px; text-align: center; }
  .tag.approved { border-color: oklch(0.42 0.1 148); color: oklch(0.36 0.1 148); }
  .tag.quarantined { border-color: oklch(0.49 0.16 26); color: oklch(0.47 0.16 26); }
  .acts { display: flex; gap: 0.45rem; }
  .ok, .hold { border: 1px solid oklch(0.38 0.09 148); border-radius: 2px; padding: 0.5rem 0.7rem; font: 600 0.74rem/1 'JetBrains Mono Variable', monospace; cursor: pointer; }
  .ok { background: oklch(0.38 0.09 148); color: oklch(0.985 0.006 90); }
  .hold { background: oklch(0.98 0.008 90); color: oklch(0.47 0.16 26); border-color: oklch(0.49 0.16 26); }
  input:focus-visible, button:focus-visible { outline: 2px solid oklch(0.38 0.09 148); outline-offset: 2px; }
  @media (max-width: 820px) { .row { grid-template-columns: 1fr 1fr; } }
</style>""",
                ),
                (
                    "src/routes/beams/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import BeamFormRow from '#lib/components/BeamFormRow.svelte';
  import { listBeams } from './yard.remote.ts';
</script>

<main class="yard">
  <header class="hdr">
    <p class="eyebrow">KALLIO PUUTAVARA · HELSINKI</p>
    <h1>Cross-Laminated Timber Batch Grading</h1>
  </header>

  <svelte:boundary>
    <div class="stack">
      {#each await listBeams() as beam (beam.id)}
        <BeamFormRow {beam} />
      {/each}
    </div>
    {#snippet pending()}
      <p class="msg" role="status">Loading timber yard batches…</p>
    {/snippet}
    {#snippet failed(err, reset)}
      <div class="msg" role="alert">
        <p>{err instanceof Error ? err.message : 'Unable to load beams.'}</p>
        <button type="button" class="retry" onclick={reset}>Retry</button>
      </div>
    {/snippet}
  </svelte:boundary>
</main>

<style>
  :global(body) { margin: 0; background: oklch(0.976 0.009 90); color: oklch(0.2 0.025 85); font-family: 'Rethink Sans Variable', system-ui, sans-serif; }
  .yard { max-width: 68rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.4rem); display: grid; gap: 1.25rem; }
  .hdr { border-bottom: 1px solid oklch(0.82 0.02 85); padding-bottom: 0.9rem; }
  .eyebrow { margin: 0 0 0.25rem; font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; letter-spacing: 0.1em; color: oklch(0.38 0.09 148); }
  h1 { margin: 0; font-size: clamp(1.65rem, 3vw, 2.3rem); }
  .stack { display: grid; gap: 0.75rem; }
  .msg { padding: 1rem; border: 1px solid oklch(0.82 0.02 85); border-radius: 2px; background: oklch(0.955 0.014 88); }
  .retry { border: 1px solid oklch(0.38 0.09 148); border-radius: 2px; background: oklch(0.38 0.09 148); color: oklch(0.985 0.006 90); padding: 0.45rem 0.8rem; cursor: pointer; }
</style>""",
                ),
            ],
        )
    )

    # 13. Chicago — Calumet Intermodal Rail Switching Desk (command + client .updates(query.withOverride(...)) + server requested(query, limit))
    rows.append(
        _make_row(
            "v9_sk35_13_chicago_rail_optimistic_updates",
            "Implement a SvelteKit 3.5.2 + Svelte 5.60.2 intermodal rail switching desk for Calumet Yard in Chicago. In `src/routes/yard/switch.remote.ts`, export a Valibot-validated `query` (`getTrackCars`) and a `command` (`moveRailcar`) that uses `requested(getTrackCars, 6)` from `$app/server` so the server safely refreshes only client-requested track filters up to an explicit DoS-safe limit. On the client, invoke `moveRailcar(...).updates(getTrackCars(activeTrack).withOverride(...))` for instant optimistic UI wrapped in `<svelte:boundary>`.",
            """- Use `query`, `command`, and `requested` from `$app/server` with Valibot 1.6.0 schemas.
- Inside `moveRailcar`, iterate `for (const entry of requested(getTrackCars, 6)) { void entry.refresh(); }` to enforce a bounded server refresh cap.
- On the client button handler, chain `.updates(getTrackCars(activeTrack).withOverride((cars) => ...))` so the railcar status flips optimistically and reconciles automatically in one HTTP round-trip.""",
            "Here is the Chicago intermodal switching desk using SvelteKit 3.5.2 `command(...).updates(...withOverride(...))` and server-side `requested(query, limit)`.",
            [
                (
                    "src/routes/yard/switch.remote.ts",
                    "ts",
                    """import * as v from 'valibot';
import { command, query, requested } from '$app/server';

export interface Railcar {
  readonly reportingMark: string;
  readonly track: 'TRK-A' | 'TRK-B';
  readonly cleared: boolean;
}

const TrackSchema = v.picklist(['TRK-A', 'TRK-B']);
const ToggleClearSchema = v.object({
  reportingMark: v.pipe(v.string(), v.regex(/^[A-Z]{4}-\\d{4}$/)),
  cleared: v.boolean()
});

let consist: Railcar[] = [
  { reportingMark: 'CALX-4102', track: 'TRK-A', cleared: false },
  { reportingMark: 'CALX-4189', track: 'TRK-A', cleared: true },
  { reportingMark: 'MIDW-7720', track: 'TRK-B', cleared: false }
];

export const getTrackCars = query(TrackSchema, async (track): Promise<readonly Railcar[]> => {
  return consist.filter((car) => car.track === track);
});

export const toggleCarClearance = command(ToggleClearSchema, async ({ reportingMark, cleared }) => {
  consist = consist.map((car) =>
    car.reportingMark === reportingMark ? { ...car, cleared } : car
  );
  for (const entry of requested(getTrackCars, 6)) {
    void entry.refresh();
  }
  return { reportingMark, cleared };
});""",
                ),
                (
                    "src/routes/yard/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import { getTrackCars, toggleCarClearance } from './switch.remote.ts';

  interface RailcarItem {
    readonly reportingMark: string;
    readonly track: 'TRK-A' | 'TRK-B';
    readonly cleared: boolean;
  }

  let activeTrack = $state<'TRK-A' | 'TRK-B'>('TRK-A');
  let errMsg = $state('');

  async function flipClearance(reportingMark: string, nextCleared: boolean): Promise<void> {
    errMsg = '';
    try {
      await toggleCarClearance({ reportingMark, cleared: nextCleared }).updates(
        getTrackCars(activeTrack).withOverride((cars: readonly RailcarItem[]) =>
          cars.map((car: RailcarItem) =>
            car.reportingMark === reportingMark ? { ...car, cleared: nextCleared } : car
          )
        )
      );
    } catch (err) {
      errMsg = err instanceof Error ? err.message : 'Switch command failed.';
    }
  }
</script>

<main class="desk">
  <header class="hdr">
    <div>
      <p class="eyebrow">CALUMET INTERMODAL YARD · CHICAGO</p>
      <h1>Consist Switching Desk</h1>
    </div>
    <div class="tabs" role="group" aria-label="Select classification track">
      <button type="button" class={['tab', activeTrack === 'TRK-A' && 'on']} onclick={() => (activeTrack = 'TRK-A')}>TRK-A</button>
      <button type="button" class={['tab', activeTrack === 'TRK-B' && 'on']} onclick={() => (activeTrack = 'TRK-B')}>TRK-B</button>
    </div>
  </header>

  {#if errMsg}
    <p class="err" role="alert">{errMsg}</p>
  {/if}

  <svelte:boundary>
    <ul class="cars">
      {#each await getTrackCars(activeTrack) as car (car.reportingMark)}
        <li class="car">
          <span class="mark">{car.reportingMark}</span>
          <span class={['badge', car.cleared && 'go']}>{car.cleared ? 'CLEARED FOR PULL' : 'HOLDING'}</span>
          <button type="button" class="toggle" onclick={() => flipClearance(car.reportingMark, !car.cleared)}>
            {car.cleared ? 'Hold Car' : 'Clear Car'}
          </button>
        </li>
      {/each}
    </ul>
    {#snippet pending()}
      <p class="note" role="status">Fetching classification track consist…</p>
    {/snippet}
    {#snippet failed(err, reset)}
      <div class="note" role="alert">
        <p>{err instanceof Error ? err.message : 'Unable to fetch track consist.'}</p>
        <button type="button" class="toggle" onclick={reset}>Retry</button>
      </div>
    {/snippet}
  </svelte:boundary>
</main>

<style>
  :global(:root) {
    --bg: oklch(0.15 0.008 60);
    --sf: oklch(0.2 0.012 60);
    --ink: oklch(0.95 0.008 75);
    --ochre: oklch(0.77 0.145 78);
    --rl: oklch(0.33 0.015 62);
  }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Archivo Variable', system-ui, sans-serif; }
  .desk { max-width: 58rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.3rem); display: grid; gap: 1.15rem; }
  .hdr { display: flex; justify-content: space-between; align-items: end; flex-wrap: wrap; gap: 1rem; border-bottom: 1px solid var(--rl); padding-bottom: 0.9rem; }
  .eyebrow { margin: 0 0 0.25rem; font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; letter-spacing: 0.1em; color: var(--ochre); }
  h1 { margin: 0; font-size: clamp(1.65rem, 3vw, 2.3rem); }
  .tabs { display: flex; gap: 0.45rem; }
  .tab, .toggle { border: 1px solid var(--rl); border-radius: 2px; padding: 0.5rem 0.85rem; background: var(--sf); color: var(--ink); font: 600 0.78rem/1 'JetBrains Mono Variable', monospace; cursor: pointer; }
  .tab.on { background: var(--ochre); color: oklch(0.16 0.01 60); border-color: var(--ochre); }
  button:focus-visible { outline: 2px solid var(--ochre); outline-offset: 2px; }
  .cars { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.65rem; }
  .car { display: grid; grid-template-columns: 1fr auto auto; gap: 0.9rem; align-items: center; background: var(--sf); border: 1px solid var(--rl); border-radius: 2px; padding: 0.9rem 1rem; }
  .mark { font: 600 0.95rem/1 'JetBrains Mono Variable', monospace; }
  .badge { font: 600 0.74rem/1 'JetBrains Mono Variable', monospace; color: oklch(0.76 0.02 70); }
  .badge.go { color: var(--ochre); }
  .err, .note { margin: 0; padding: 0.9rem 1rem; background: var(--sf); border: 1px solid var(--rl); border-radius: 2px; }
  .err { border-color: oklch(0.68 0.17 28); color: oklch(0.84 0.12 28); }
</style>""",
                ),
            ],
        )
    )

    # 14. Bologna — Emilia Biologics Cold-Room Vault (vite.config.ts adapter-cloudflare + csrf.trustedOrigins + csp, getRequestEvent() auth guard in remote.ts)
    rows.append(
        _make_row(
            "v9_sk35_14_bologna_biologics_request_event",
            "Author a SvelteKit 3.5.2 + Svelte 5.60.2 biologics cold-room release vault for Farmacia Industriale Emilia in Bologna. Configure `vite.config.ts` with `@sveltejs/adapter-cloudflare`, `vitePreprocess()`, strict `csrf.trustedOrigins` (SvelteKit 3 security model), and `csp` directives. In `src/routes/vault/release.remote.ts`, enforce cookie-backed authentication inside remote functions using `getRequestEvent()` from `$app/server` and SvelteKit 3's `error(401, message, extra)` signature, wrapped in `<svelte:boundary>`.",
            """- Configure `@sveltejs/adapter-cloudflare`, `csrf.trustedOrigins`, `csp.mode: 'auto'`, `compilerOptions.experimental.async: true`, and `experimental.remoteFunctions: true` in `vite.config.ts`.
- Call `getRequestEvent()` from `$app/server` inside every authenticated `query` and `command` to verify the signed `vault_session` cookie (throwing `error(401, 'Pharmacist session required')` if absent).
- Render cold-room lot releases inside `<svelte:boundary>` with warm terracotta-ivory OKLCH tokens.""",
            "Below is the Bologna biologics cold-room release vault using SvelteKit 3.5.2 `csrf.trustedOrigins`, `getRequestEvent()` auth guards, and `<svelte:boundary>`.",
            [
                (
                    "vite.config.ts",
                    "ts",
                    """import adapter from '@sveltejs/adapter-cloudflare';
import { sveltekit } from '@sveltejs/kit/vite';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vite-plus';

export default defineConfig({
  plugins: [
    sveltekit({
      adapter: adapter(),
      preprocess: vitePreprocess(),
      csrf: {
        trustedOrigins: ['https://qa.emilia-biologics.it']
      },
      csp: {
        mode: 'auto',
        directives: {
          'default-src': ['self']
        }
      },
      compilerOptions: { experimental: { async: true } },
      experimental: { remoteFunctions: true }
    })
  ]
});""",
                ),
                (
                    "src/routes/vault/release.remote.ts",
                    "ts",
                    """import * as v from 'valibot';
import { error } from '@sveltejs/kit';
import { command, getRequestEvent, query } from '$app/server';

export interface BiologicBatch {
  readonly lot: string;
  readonly compound: string;
  readonly storageC: number;
  readonly releasedBy: string | null;
}

const batches: BiologicBatch[] = [
  { lot: 'EML-2601', compound: 'Monoclonal Buffer 4B', storageC: -70.2, releasedBy: null },
  { lot: 'EML-2608', compound: 'Lyophilized Reagent 9', storageC: 2.4, releasedBy: 'Dr. L. Ferri' }
];

function requirePharmacist(): string {
  const { cookies } = getRequestEvent();
  const pharmacist = cookies.get('vault_pharmacist');
  if (!pharmacist) {
    error(401, 'Authenticated pharmacist cookie required');
  }
  return pharmacist;
}

export const getVaultBatches = query(async (): Promise<readonly BiologicBatch[]> => {
  requirePharmacist();
  return [...batches];
});

export const signBatchRelease = command(
  v.pipe(v.string(), v.regex(/^EML-\\d{4}$/)),
  async (lot) => {
    const pharmacist = requirePharmacist();
    const idx = batches.findIndex((b) => b.lot === lot);
    if (idx === -1) error(404, 'Biologic lot not found');
    batches[idx] = { ...batches[idx], releasedBy: pharmacist };
    void getVaultBatches().refresh();
    return batches[idx];
  }
);""",
                ),
                (
                    "src/routes/vault/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import { getVaultBatches, signBatchRelease } from './release.remote.ts';

  let statusMsg = $state('');

  async function releaseLot(lot: string): Promise<void> {
    statusMsg = '';
    try {
      const signed = await signBatchRelease(lot);
      statusMsg = `Lot ${signed.lot} released by ${signed.releasedBy}.`;
    } catch (err) {
      statusMsg = err instanceof Error ? err.message : 'Release signature failed.';
    }
  }
</script>

<main class="vault">
  <header class="hdr">
    <p class="eyebrow">FARMACIA INDUSTRIALE EMILIA · BOLOGNA</p>
    <h1>Cold-Room Biologics Release Vault</h1>
  </header>

  {#if statusMsg}
    <p class="notice" role="status">{statusMsg}</p>
  {/if}

  <svelte:boundary>
    <div class="grid">
      {#each await getVaultBatches() as batch (batch.lot)}
        <article class="card">
          <div class="top">
            <span class="lot">{batch.lot}</span>
            <span class="temp">{batch.storageC.toFixed(1)} °C</span>
          </div>
          <h2>{batch.compound}</h2>
          {#if batch.releasedBy}
            <p class="signed">Released by {batch.releasedBy}</p>
          {:else}
            <button type="button" class="sign" onclick={() => releaseLot(batch.lot)}>
              Countersign Release
            </button>
          {/if}
        </article>
      {/each}
    </div>
    {#snippet pending()}
      <p class="notice" role="status">Verifying pharmacist session & cold-room manifest…</p>
    {/snippet}
    {#snippet failed(err, reset)}
      <div class="alert" role="alert">
        <p>{err instanceof Error ? err.message : 'Vault access denied.'}</p>
        <button type="button" class="sign" onclick={reset}>Re-check Session</button>
      </div>
    {/snippet}
  </svelte:boundary>
</main>

<style>
  :global(:root) {
    --bg: oklch(0.972 0.01 70);
    --sf: oklch(0.942 0.015 68);
    --ink: oklch(0.2 0.028 40);
    --terra: oklch(0.47 0.13 38);
    --rl: oklch(0.82 0.02 65);
  }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', system-ui, sans-serif; }
  .vault { max-width: 60rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.4rem); display: grid; gap: 1.2rem; }
  .hdr { border-bottom: 1px solid var(--rl); padding-bottom: 0.9rem; }
  .eyebrow { margin: 0 0 0.25rem; font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; letter-spacing: 0.1em; color: var(--terra); }
  h1 { margin: 0; font-size: clamp(1.65rem, 3vw, 2.3rem); }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(17rem, 1fr)); gap: 0.95rem; }
  .card { background: var(--sf); border: 1px solid var(--rl); border-radius: 2px; padding: 1.1rem; display: grid; gap: 0.65rem; }
  .top { display: flex; justify-content: space-between; font: 600 0.8rem/1 'JetBrains Mono Variable', monospace; color: var(--terra); font-variant-numeric: tabular-nums; }
  h2 { margin: 0; font-size: 1.15rem; }
  .signed { margin: 0; font: 600 0.78rem/1.2 'JetBrains Mono Variable', monospace; color: oklch(0.38 0.09 148); }
  .sign { justify-self: start; border: 1px solid var(--terra); border-radius: 2px; background: var(--terra); color: oklch(0.985 0.005 70); padding: 0.52rem 0.9rem; font: 600 0.78rem/1 'JetBrains Mono Variable', monospace; cursor: pointer; }
  .sign:focus-visible { outline: 2px solid var(--terra); outline-offset: 2px; }
  .notice, .alert { margin: 0; padding: 0.9rem 1rem; border: 1px solid var(--rl); border-radius: 2px; background: var(--sf); }
  .alert { border-color: var(--terra); display: flex; justify-content: space-between; align-items: center; gap: 1rem; }
  .alert p { margin: 0; }
</style>""",
                ),
            ],
        )
    )

    # 15. Auckland — Waitematā Commuter Ferry Schedule (shallow routing via goto({ shallow: true, persistState: true, state }), preloadData error branch, page.state drawer)
    rows.append(
        _make_row(
            "v9_sk35_15_auckland_ferry_shallow",
            "Build a SvelteKit 3.5.2 + Svelte 5.60.2 commuter ferry timetable with an inline shallow-routed vessel detail drawer for Waitematā Ferry Transit in Auckland. Preload the vessel route using `preloadData(href)` from `$app/navigation`, handling all three SvelteKit 3 result branches (`loaded`, `redirect`, and `error`), and open the drawer using `goto(href, { shallow: true, persistState: true, state: { vessel } })` reading `page.state.vessel` from `$app/state`. Include a `src/app.d.ts` typing `App.PageState`.",
            """- Declare `App.PageState` in `src/app.d.ts` so `page.state.vessel` is strictly typed.
- Use `preloadData(href)` and handle `result.type === 'loaded'`, `result.type === 'error'` (added in SvelteKit 3), and fallback navigation cleanly.
- Open the detail drawer with `goto(href, { shallow: true, persistState: true, state: { vessel } })` and dismiss with `goto(resolve('/ferries'), { shallow: true, replace: true, state: {} })`.""",
            "Here is the Auckland commuter ferry timetable using SvelteKit 3.5.2 shallow `goto(..., { shallow: true, persistState: true })` and `preloadData` error-branch handling.",
            [
                (
                    "src/app.d.ts",
                    "ts",
                    """export interface VesselBrief {
  readonly code: string;
  readonly routeName: string;
  readonly departure: string;
  readonly capacity: number;
  readonly pier: string;
}

declare global {
  namespace App {
    interface PageState {
      vessel?: VesselBrief;
    }
  }
}""",
                ),
                (
                    "src/routes/ferries/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import { goto, preloadData } from '$app/navigation';
  import { resolve } from '$app/paths';
  import { page } from '$app/state';
  import type { VesselBrief } from '../../app.d.ts';

  const sailings: readonly VesselBrief[] = [
    { code: 'WMT-104', routeName: 'Devonport Express', departure: '07:40', capacity: 280, pier: 'Pier 2A' },
    { code: 'WMT-211', routeName: 'Waiheke Fast Cat', departure: '08:05', capacity: 360, pier: 'Pier 4B' },
    { code: 'WMT-319', routeName: 'Half Moon Bay', departure: '08:20', capacity: 210, pier: 'Pier 1C' }
  ];

  let preloadNotice = $state('');

  async function inspectSailing(ev: MouseEvent, item: VesselBrief): Promise<void> {
    if (ev.metaKey || ev.ctrlKey || ev.shiftKey) return;
    ev.preventDefault();
    preloadNotice = '';
    const href = resolve('/ferries/[code]', { code: item.code });
    const pre = await preloadData(href);

    if (pre.type === 'loaded' && pre.status === 200) {
      await goto(href, { shallow: true, persistState: true, state: { vessel: item } });
    } else if (pre.type === 'error') {
      preloadNotice = `Sailing ${item.code} unavailable (${pre.status}): ${pre.error.message}`;
    } else {
      await goto(href);
    }
  }

  async function closeDrawer(): Promise<void> {
    await goto(resolve('/ferries'), { shallow: true, replace: true, state: {} });
  }
</script>

<main class="terminal">
  <header class="hdr">
    <p class="eyebrow">WAITEMATĀ FERRY TRANSIT · AUCKLAND</p>
    <h1>Morning Harbour Departures</h1>
  </header>

  {#if preloadNotice}
    <p class="warn" role="alert">{preloadNotice}</p>
  {/if}

  <ul class="board">
    {#each sailings as item (item.code)}
      <li>
        <a
          class="sailing"
          href={resolve('/ferries/[code]', { code: item.code })}
          onclick={(ev) => inspectSailing(ev, item)}
        >
          <span class="dep">{item.departure}</span>
          <strong>{item.routeName}</strong>
          <span class="pier">{item.pier}</span>
        </a>
      </li>
    {/each}
  </ul>

  {#if page.state.vessel}
    <aside class="drawer" aria-label="Selected vessel details">
      <div class="dhead">
        <h2>{page.state.vessel.routeName} ({page.state.vessel.code})</h2>
        <button type="button" class="close" onclick={closeDrawer}>Close</button>
      </div>
      <p>Departs {page.state.vessel.departure} from {page.state.vessel.pier} · Rated capacity {page.state.vessel.capacity} passengers.</p>
    </aside>
  {/if}
</main>

<style>
  :global(:root) {
    --bg: oklch(0.97 0.008 228);
    --sf: oklch(0.94 0.014 228);
    --ink: oklch(0.18 0.032 238);
    --sea: oklch(0.4 0.115 226);
    --rl: oklch(0.82 0.018 230);
  }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Plus Jakarta Sans Variable', system-ui, sans-serif; }
  .terminal { max-width: 58rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.4rem); display: grid; gap: 1.15rem; }
  .hdr { border-bottom: 1px solid var(--rl); padding-bottom: 0.9rem; }
  .eyebrow { margin: 0 0 0.25rem; font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; letter-spacing: 0.1em; color: var(--sea); }
  h1 { margin: 0; font-size: clamp(1.65rem, 3vw, 2.3rem); }
  .board { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.6rem; }
  .sailing { display: grid; grid-template-columns: 5rem 1fr auto; gap: 1rem; align-items: baseline; padding: 0.95rem 1.05rem; background: var(--sf); border: 1px solid var(--rl); border-radius: 2px; color: inherit; text-decoration: none; }
  .sailing:hover { border-color: var(--sea); }
  .sailing:focus-visible, .close:focus-visible { outline: 2px solid var(--sea); outline-offset: 2px; }
  .dep, .pier { font: 600 0.84rem/1 'JetBrains Mono Variable', monospace; color: var(--sea); font-variant-numeric: tabular-nums; }
  .drawer { background: var(--sf); border: 1px solid var(--sea); border-radius: 2px; padding: 1.15rem; display: grid; gap: 0.6rem; }
  .dhead { display: flex; justify-content: space-between; align-items: center; gap: 1rem; }
  h2 { margin: 0; font-size: 1.2rem; }
  .drawer p { margin: 0; line-height: 1.5; }
  .close { border: 1px solid var(--sea); border-radius: 2px; background: var(--sea); color: oklch(0.985 0.004 228); padding: 0.42rem 0.75rem; font: 600 0.76rem/1 'JetBrains Mono Variable', monospace; cursor: pointer; }
  .warn { margin: 0; padding: 0.8rem 1rem; border: 1px solid oklch(0.48 0.16 26); border-radius: 2px; color: oklch(0.46 0.16 26); background: var(--sf); }
</style>""",
                ),
            ],
        )
    )

    # 16. Seville — Guadalquivir Concentrated Solar Field (function bindings bind:value={g,s} + readonly bind:clientWidth={null,fn}, $state.raw, $derived.by)
    rows.append(
        _make_row(
            "v9_sk35_16_seville_solar_function_bindings",
            "Design a Svelte 5.60.2 + SvelteKit 3.5.2 concentrated solar heliostat array calibrator for Planta Solar Guadalquivir in Seville. Use Svelte 5 function bindings (`bind:value={getter, setter}`) to clamp heliostat azimuth `[0, 360]` and elevation `[5, 85]` degrees, plus a readonly dimension function binding (`bind:clientWidth={null, onViewportWidth}`) to adapt the mirror grid columns. Store the mirror field in `$state.raw()` and compute total receiver flux in `$derived.by()` with sun-baked limestone and burnt-sienna OKLCH styling.",
            """- Use `bind:value={() => String(azimuth), setAzimuth}` and `bind:value={() => String(elevation), setElevation}` for validated, clamped numeric inputs.
- Use Svelte 5's readonly function binding `bind:clientWidth={null, onContainerWidth}` to track container width without two-way binding errors.
- Store the heliostat mirror array in `$state.raw()` and aggregate estimated thermal megawatts in `$derived.by()` using cosine incidence efficiency.""",
            "Here is the Seville heliostat calibration console using Svelte 5.60.2 function bindings, readonly `bind:clientWidth={null, fn}`, `$state.raw()`, and `$derived.by()`.",
            [
                (
                    "src/routes/heliostats/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  interface MirrorSector {
    readonly id: string;
    readonly mirrors: number;
    readonly reflectivity: number;
  }

  let sectors = $state.raw<readonly MirrorSector[]>([
    { id: 'SEC-N1', mirrors: 48, reflectivity: 0.93 },
    { id: 'SEC-N2', mirrors: 52, reflectivity: 0.91 },
    { id: 'SEC-E1', mirrors: 44, reflectivity: 0.94 },
    { id: 'SEC-W1', mirrors: 46, reflectivity: 0.89 }
  ]);

  let azimuth = $state(182);
  let elevation = $state(54);
  let stageWidth = $state(720);

  const summary = $derived.by(() => {
    const rad = (elevation * Math.PI) / 180;
    const incidence = Math.max(0.25, Math.sin(rad));
    let totalMirrors = 0;
    let fluxMw = 0;
    for (const s of sectors) {
      totalMirrors += s.mirrors;
      fluxMw += s.mirrors * s.reflectivity * incidence * 0.042;
    }
    return { totalMirrors, fluxMw: Number(fluxMw.toFixed(2)) };
  });

  function setAzimuth(raw: string): void {
    const n = Number(raw);
    if (!Number.isFinite(n)) return;
    azimuth = ((Math.round(n) % 360) + 360) % 360;
  }

  function setElevation(raw: string): void {
    const n = Number(raw);
    if (!Number.isFinite(n)) return;
    elevation = Math.min(85, Math.max(5, Math.round(n)));
  }

  function onContainerWidth(width: number): void {
    stageWidth = Math.round(width);
  }

  function washSectors(): void {
    sectors = sectors.map((s) => ({
      ...s,
      reflectivity: Math.min(0.96, Number((s.reflectivity + 0.01).toFixed(2)))
    }));
  }
</script>

<main class="field" bind:clientWidth={null, onContainerWidth}>
  <header class="hdr">
    <div>
      <p class="eyebrow">PLANTA SOLAR GUADALQUIVIR · SEVILLE</p>
      <h1>Heliostat Field Flux Calibrator</h1>
    </div>
    <p class="kpi">{summary.fluxMw} MWth · {summary.totalMirrors} mirrors · {stageWidth}px</p>
  </header>

  <section class="panel" aria-label="Tracking coordinates">
    <label class="ctrl">
      <span>Azimuth (0–359°)</span>
      <input type="number" bind:value={() => String(azimuth), setAzimuth} />
    </label>
    <label class="ctrl">
      <span>Elevation (5–85°)</span>
      <input type="number" bind:value={() => String(elevation), setElevation} />
    </label>
    <button type="button" class="wash" onclick={washSectors}>Log Mirror Wash (+1%)</button>
  </section>

  <section class="sectors">
    {#each sectors as sector (sector.id)}
      <article class="tile">
        <strong>{sector.id}</strong>
        <span>{sector.mirrors} heliostats</span>
        <span class="refl">Reflectivity {(sector.reflectivity * 100).toFixed(0)}%</span>
      </article>
    {/each}
  </section>
</main>

<style>
  :global(:root) {
    --bg: oklch(0.972 0.012 78);
    --sf: oklch(0.942 0.018 76);
    --ink: oklch(0.2 0.03 44);
    --sienna: oklch(0.48 0.145 42);
    --rl: oklch(0.82 0.022 72);
  }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', system-ui, sans-serif; }
  .field { max-width: 62rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.4rem); display: grid; gap: 1.2rem; }
  .hdr { display: flex; justify-content: space-between; align-items: end; flex-wrap: wrap; gap: 1rem; border-bottom: 1px solid var(--rl); padding-bottom: 0.9rem; }
  .eyebrow, .kpi { margin: 0; font: 600 0.76rem/1.2 'JetBrains Mono Variable', monospace; letter-spacing: 0.09em; color: var(--sienna); font-variant-numeric: tabular-nums; }
  h1 { margin: 0.2rem 0 0; font-size: clamp(1.65rem, 3vw, 2.3rem); }
  .panel { display: flex; flex-wrap: wrap; gap: 0.9rem; align-items: end; background: var(--sf); border: 1px solid var(--rl); border-radius: 2px; padding: 1rem; }
  .ctrl { display: grid; gap: 0.3rem; font: 600 0.76rem/1.2 'JetBrains Mono Variable', monospace; }
  input { font: 500 0.92rem/1.2 'JetBrains Mono Variable', monospace; padding: 0.5rem 0.65rem; border: 1px solid var(--rl); border-radius: 2px; background: var(--bg); color: var(--ink); width: 8rem; }
  .wash { border: 1px solid var(--sienna); border-radius: 2px; background: var(--sienna); color: oklch(0.985 0.006 78); padding: 0.56rem 0.95rem; font: 600 0.78rem/1 'JetBrains Mono Variable', monospace; cursor: pointer; }
  input:focus-visible, .wash:focus-visible { outline: 2px solid var(--sienna); outline-offset: 2px; }
  .sectors { display: grid; grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr)); gap: 0.85rem; }
  .tile { background: var(--sf); border: 1px solid var(--rl); border-radius: 2px; padding: 1rem; display: grid; gap: 0.35rem; font-variant-numeric: tabular-nums; }
  .tile strong { font-family: 'JetBrains Mono Variable', monospace; color: var(--sienna); }
  .refl { font: 500 0.82rem/1.2 'JetBrains Mono Variable', monospace; }
</style>""",
                ),
            ],
        )
    )

    # 17. Vancouver — Fraser Watershed LiDAR Cutblock Atlas (src/env.ts defineEnvVars, $app/env/private, $app/env/public, $app/env, vite.config.ts tracing)
    rows.append(
        _make_row(
            "v9_sk35_17_vancouver_lidar_env_api",
            "Create a SvelteKit 3.5.2 + Svelte 5.60.2 LiDAR forestry cutblock atlas for Fraser Watershed Survey in Vancouver. Define typed, Valibot-validated environment variables in `src/env.ts` using `defineEnvVars` from `@sveltejs/kit/env`, import server secrets from `$app/env/private` in `#lib/server/lidar.ts`, import public map configuration from `$app/env/public` and `dev`/`version` from `$app/env` in `+page.svelte`, and enable `tracing: { server: true }` in `vite.config.ts`.",
            """- Use SvelteKit 3.5.2's `defineEnvVars` from `@sveltejs/kit/env` in `src/env.ts` with Valibot schemas so missing/invalid environment variables fail fast at startup.
- Consume private secrets strictly from `$app/env/private` inside `#lib/server/lidar.ts` and public variables from `$app/env/public` alongside `dev` and `version` from `$app/env`.
- Enable `tracing: { server: true }` in `vite.config.ts` via `sveltekit(...)` from `@sveltejs/kit/vite`.""",
            "Below is the Vancouver LiDAR cutblock atlas using SvelteKit 3.5.2 `defineEnvVars`, `$app/env/*`, and OpenTelemetry `tracing.server`.",
            [
                (
                    "vite.config.ts",
                    "ts",
                    """import adapter from '@sveltejs/adapter-auto';
import { sveltekit } from '@sveltejs/kit/vite';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vite-plus';

export default defineConfig({
  plugins: [
    sveltekit({
      adapter: adapter(),
      preprocess: vitePreprocess(),
      tracing: { server: true }
    })
  ]
});""",
                ),
                (
                    "src/env.ts",
                    "ts",
                    """import * as v from 'valibot';
import { defineEnvVars } from '@sveltejs/kit/env';

export const envVars = defineEnvVars({
  private: {
    LIDAR_BUCKET_TOKEN: v.pipe(v.string(), v.minLength(16)),
    LIDAR_API_ORIGIN: v.pipe(v.string(), v.url())
  },
  public: {
    WATERSHED_REGION: v.optional(v.string(), 'fraser-lower'),
    TILE_CACHE_TTL_SEC: v.pipe(v.optional(v.string(), '900'), v.toNumber())
  }
});""",
                ),
                (
                    "src/lib/server/lidar.ts",
                    "ts",
                    """import { LIDAR_API_ORIGIN, LIDAR_BUCKET_TOKEN } from '$app/env/private';

export interface CutblockSurvey {
  readonly blockCode: string;
  readonly canopyHeightM: number;
  readonly hectares: number;
  readonly originHost: string;
}

export async function loadCutblocks(): Promise<readonly CutblockSurvey[]> {
  const originHost = new URL(LIDAR_API_ORIGIN).host;
  const authReady = LIDAR_BUCKET_TOKEN.length >= 16;
  if (!authReady) return [];
  return [
    { blockCode: 'FRW-108', canopyHeightM: 34.2, hectares: 42.5, originHost },
    { blockCode: 'FRW-114', canopyHeightM: 29.8, hectares: 31.0, originHost },
    { blockCode: 'FRW-121', canopyHeightM: 41.6, hectares: 58.2, originHost }
  ];
}""",
                ),
                (
                    "src/routes/cutblocks/+page.server.ts",
                    "ts",
                    """import { loadCutblocks } from '#lib/server/lidar.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async () => {
  return {
    blocks: await loadCutblocks()
  };
};""",
                ),
                (
                    "src/routes/cutblocks/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import { dev, version } from '$app/env';
  import { TILE_CACHE_TTL_SEC, WATERSHED_REGION } from '$app/env/public';
  import type { PageProps } from './$types';

  let { data }: PageProps = $props();
</script>

<main class="atlas">
  <header class="hdr">
    <div>
      <p class="eyebrow">FRASER WATERSHED SURVEY · VANCOUVER</p>
      <h1>LiDAR Cutblock Canopy Atlas</h1>
    </div>
    <p class="meta">Region: {WATERSHED_REGION} · TTL: {TILE_CACHE_TTL_SEC}s · Build: {dev ? 'dev' : version}</p>
  </header>

  <table class="tbl">
    <thead>
      <tr>
        <th scope="col">Cutblock</th>
        <th scope="col">Mean Canopy (m)</th>
        <th scope="col">Area (ha)</th>
        <th scope="col">Ingest Host</th>
      </tr>
    </thead>
    <tbody>
      {#each data.blocks as block (block.blockCode)}
        <tr>
          <td class="mono">{block.blockCode}</td>
          <td class="num">{block.canopyHeightM.toFixed(1)}</td>
          <td class="num">{block.hectares.toFixed(1)}</td>
          <td class="mono">{block.originHost}</td>
        </tr>
      {/each}
    </tbody>
  </table>
</main>

<style>
  :global(:root) {
    --bg: oklch(0.968 0.008 165);
    --sf: oklch(0.938 0.014 166);
    --ink: oklch(0.185 0.026 170);
    --cedar: oklch(0.37 0.088 162);
    --rl: oklch(0.81 0.018 168);
  }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', system-ui, sans-serif; }
  .atlas { max-width: 62rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.3rem); display: grid; gap: 1.15rem; }
  .hdr { display: flex; justify-content: space-between; align-items: end; flex-wrap: wrap; gap: 1rem; border-bottom: 1px solid var(--rl); padding-bottom: 0.9rem; }
  .eyebrow, .meta { margin: 0; font: 600 0.74rem/1.3 'JetBrains Mono Variable', monospace; color: var(--cedar); }
  h1 { margin: 0.25rem 0 0; font-size: clamp(1.65rem, 3vw, 2.3rem); }
  .tbl { width: 100%; border-collapse: collapse; background: var(--sf); border: 1px solid var(--rl); font-variant-numeric: tabular-nums; }
  th, td { padding: 0.75rem 0.9rem; text-align: left; border-bottom: 1px solid var(--rl); }
  th { font: 600 0.72rem/1.2 'JetBrains Mono Variable', monospace; text-transform: uppercase; color: var(--cedar); }
  .mono, .num { font-family: 'JetBrains Mono Variable', monospace; }
  .num { text-align: right; }
</style>""",
                ),
            ],
        )
    )

    # 18. Kraków — Vistula Fine Press Specimen Catalogue (onNavigate View Transitions, $app/paths resolve + match + asset, prerender query)
    rows.append(
        _make_row(
            "v9_sk35_18_krakow_press_view_transitions",
            "Author a SvelteKit 3.5.2 + Svelte 5.60.2 fine-press editorial specimen catalogue for Oficyna Wisła in Kraków. Wire `onNavigate` in `src/routes/+layout.svelte` with `document.startViewTransition` (respecting `prefers-reduced-motion`), use `match` + `preloadCode` to warm hovered links from `$app/paths` and `$app/navigation`, resolve edition routes via `resolve('/editions/[slug]', { slug })`, load specimen colophon plates via `asset('editions/...')`, and serve catalogue metadata from a `prerender` remote function.",
            """- Guard `document.startViewTransition` inside `onNavigate` by checking both feature support and `prefers-reduced-motion: reduce`.
- Combine `$app/paths` `match(pathname)` with `$app/navigation` `preloadCode(matched.id)` on intent focus/hover.
- Serve static monograph entries via `prerender` from `$app/server` and reference static plates with `asset('editions/...')` (no leading slash).""",
            "Here is the Kraków fine-press catalogue using `onNavigate` View Transitions, `$app/paths` (`resolve`, `match`, `asset`), and `prerender` remote functions.",
            [
                (
                    "src/routes/+layout.svelte",
                    "svelte",
                    """<script lang="ts">
  import { onNavigate } from '$app/navigation';
  import type { LayoutProps } from './$types';

  let { children }: LayoutProps = $props();

  onNavigate((navigation: { complete: Promise<void> }) => {
    if (!document.startViewTransition) return;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    return new Promise<void>((done) => {
      document.startViewTransition(async () => {
        done();
        await navigation.complete;
      });
    });
  });
</script>

{@render children()}""",
                ),
                (
                    "src/routes/editions/press.remote.ts",
                    "ts",
                    """import { prerender } from '$app/server';

export interface PressEdition {
  readonly slug: string;
  readonly title: string;
  readonly typeface: string;
  readonly year: number;
  readonly plate: string;
}

const EDITIONS: readonly PressEdition[] = [
  { slug: 'antykwa-torunska', title: 'Antykwa Toruńska Monograph', typeface: 'Antykwa 14pt', year: 1968, plate: 'editions/antykwa.webp' },
  { slug: 'wawel-broadside', title: 'Wawel Woodcut Broadside', typeface: 'Bodoni Roman 18pt', year: 1974, plate: 'editions/wawel.webp' }
];

export const getEditions = prerender(async () => EDITIONS);""",
                ),
                (
                    "src/routes/editions/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import { preloadCode } from '$app/navigation';
  import { asset, match, resolve } from '$app/paths';
  import { getEditions } from './press.remote.ts';

  let warmedRoute = $state('');

  async function warmLink(href: string): Promise<void> {
    const matched = await match(href);
    if (matched) {
      await preloadCode(matched.id);
      warmedRoute = matched.id;
    }
  }
</script>

<main class="press">
  <header class="hdr">
    <p class="eyebrow">OFICYNA WISŁA · KRAKÓW</p>
    <h1>Letterpress Specimen Editions</h1>
    {#if warmedRoute}
      <p class="hint" role="status">Preloaded route module: {warmedRoute}</p>
    {/if}
  </header>

  <svelte:boundary>
    <div class="grid">
      {#each await getEditions() as ed (ed.slug)}
        <a
          class="folio"
          href={resolve('/editions/[slug]', { slug: ed.slug })}
          onpointerenter={() => warmLink(resolve('/editions/[slug]', { slug: ed.slug }))}
        >
          <img src={asset(ed.plate)} alt={`Specimen plate for ${ed.title}`} width="420" height="280" />
          <div class="meta">
            <span class="yr">{ed.year} · {ed.typeface}</span>
            <h2>{ed.title}</h2>
          </div>
        </a>
      {/each}
    </div>
    {#snippet pending()}
      <p class="hint" role="status">Loading prerendered press catalogue…</p>
    {/snippet}
    {#snippet failed(err, reset)}
      <div class="hint" role="alert">
        <p>{err instanceof Error ? err.message : 'Catalogue unavailable.'}</p>
        <button type="button" class="retry" onclick={reset}>Retry</button>
      </div>
    {/snippet}
  </svelte:boundary>
</main>

<style>
  :global(:root) {
    --cream: oklch(0.972 0.011 85);
    --sheet: oklch(0.942 0.015 84);
    --ink: oklch(0.19 0.025 24);
    --crim: oklch(0.45 0.165 24);
    --rl: oklch(0.82 0.02 80);
  }
  :global(body) { margin: 0; background: var(--cream); color: var(--ink); font-family: 'Cormorant Garamond', Georgia, serif; }
  .press { max-width: 62rem; margin: 0 auto; padding: clamp(1.4rem, 3.5vw, 2.8rem); display: grid; gap: 1.4rem; }
  .hdr { border-bottom: 1px solid var(--rl); padding-bottom: 0.95rem; }
  .eyebrow, .yr, .hint { margin: 0; font: 600 0.74rem/1.3 'JetBrains Mono Variable', monospace; letter-spacing: 0.1em; color: var(--crim); }
  h1 { margin: 0.25rem 0 0; font-size: clamp(2rem, 4vw, 3rem); font-weight: 600; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(18rem, 1fr)); gap: 1.1rem; }
  .folio { display: grid; background: var(--sheet); border: 1px solid var(--rl); border-radius: 2px; color: inherit; text-decoration: none; overflow: hidden; }
  .folio:hover { border-color: var(--crim); }
  .folio:focus-visible, .retry:focus-visible { outline: 2px solid var(--crim); outline-offset: 2px; }
  img { width: 100%; height: auto; display: block; border-bottom: 1px solid var(--rl); }
  .meta { padding: 1rem; display: grid; gap: 0.35rem; }
  h2 { margin: 0; font-size: 1.45rem; font-weight: 600; }
  .retry { border: 1px solid var(--crim); border-radius: 2px; background: var(--crim); color: var(--cream); padding: 0.45rem 0.8rem; cursor: pointer; }
</style>""",
                ),
            ],
        )
    )

    # 19. Singapore — Jurong Lithography Reticle Registry (createSubscriber from svelte/reactivity, SvelteMap, {@attach} clipboard attachment, table tabular-nums)
    rows.append(
        _make_row(
            "v9_sk35_19_singapore_reticle_subscriber",
            "Build a Svelte 5.60.2 + SvelteKit 3.5.2 semiconductor lithography reticle registry for Jurong Fab 4 in Singapore. Implement a reactive `CleanroomChannel` class in `#lib/reactivity/channel.svelte.ts` using `createSubscriber` from `svelte/reactivity` to bridge `BroadcastChannel` reticle handoff messages with Svelte's effect graph. Track reticle chamber assignments in a `SvelteMap`, attach a one-click mask-ID copy behavior via `{@attach copyOnClick(id)}`, and render the reticle table with `tabular-nums` in dark cleanroom-cyan OKLCH.",
            """- Use `createSubscriber` from `svelte/reactivity` in `#lib/reactivity/channel.svelte.ts` so the `BroadcastChannel` opens only while reactive readers exist and closes cleanly when all effects teardown.
- Pair `SvelteMap` chamber tracking with an inline/factory `{@attach}` clipboard attachment returning its event listener teardown.
- Render reticle lots in an accessible dark cleanroom-cyan OKLCH `<table>` with `font-variant-numeric: tabular-nums`.""",
            "Below is the Singapore lithography reticle registry combining `createSubscriber`, `SvelteMap`, and `{@attach}`.",
            [
                (
                    "src/lib/reactivity/channel.svelte.ts",
                    "ts",
                    """import { createSubscriber } from 'svelte/reactivity';

export interface ReticleEvent {
  readonly maskId: string;
  readonly chamber: string;
  readonly atIso: string;
}

export class CleanroomChannel {
  #latest: ReticleEvent | null = null;
  #channelName: string;
  #subscribe: () => void;

  constructor(channelName: string) {
    this.#channelName = channelName;
    this.#subscribe = createSubscriber((update) => {
      if (typeof BroadcastChannel === 'undefined') return;
      const bc = new BroadcastChannel(this.#channelName);
      const onMsg = (ev: MessageEvent<ReticleEvent>): void => {
        this.#latest = ev.data;
        update();
      };
      bc.addEventListener('message', onMsg);
      return () => {
        bc.removeEventListener('message', onMsg);
        bc.close();
      };
    });
  }

  get latest(): ReticleEvent | null {
    this.#subscribe();
    return this.#latest;
  }

  publish(event: ReticleEvent): void {
    this.#latest = event;
    if (typeof BroadcastChannel !== 'undefined') {
      const bc = new BroadcastChannel(this.#channelName);
      bc.postMessage(event);
      bc.close();
    }
  }
}""",
                ),
                (
                    "src/routes/reticles/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import type { Attachment } from 'svelte/attachments';
  import { SvelteMap } from 'svelte/reactivity';
  import { CleanroomChannel } from '#lib/reactivity/channel.svelte.ts';

  interface ReticleLot {
    readonly maskId: string;
    readonly nodeNm: number;
    readonly exposureCount: number;
  }

  const lots: readonly ReticleLot[] = [
    { maskId: 'JRG-EUV-102', nodeNm: 3, exposureCount: 4120 },
    { maskId: 'JRG-EUV-118', nodeNm: 5, exposureCount: 6890 },
    { maskId: 'JRG-DUV-209', nodeNm: 14, exposureCount: 11400 }
  ];

  const assignments = new SvelteMap<string, string>([
    ['JRG-EUV-102', 'SCAN-01'],
    ['JRG-EUV-118', 'STOCKER-B'],
    ['JRG-DUV-209', 'SCAN-04']
  ]);

  const bus = new CleanroomChannel('jurong-reticle-handoff');
  let copiedId = $state('');

  function copyOnClick(text: string): Attachment<HTMLButtonElement> {
    return (btn) => {
      const handler = async (): Promise<void> => {
        if (navigator.clipboard) {
          await navigator.clipboard.writeText(text);
        }
        copiedId = text;
      };
      btn.addEventListener('click', handler);
      return () => btn.removeEventListener('click', handler);
    };
  }

  function transfer(maskId: string): void {
    const nextChamber = assignments.get(maskId) === 'STOCKER-B' ? 'SCAN-02' : 'STOCKER-B';
    assignments.set(maskId, nextChamber);
    bus.publish({ maskId, chamber: nextChamber, atIso: new Date().toISOString() });
  }
</script>

<main class="fab">
  <header class="hdr">
    <div>
      <p class="eyebrow">JURONG FAB 4 · SINGAPORE</p>
      <h1>Lithography Reticle Registry</h1>
    </div>
    <p class="sync" role="status">
      {#if bus.latest}
        Last handoff: {bus.latest.maskId} → {bus.latest.chamber}
      {:else}
        Channel idle (multi-tab sync ready)
      {/if}
    </p>
  </header>

  <div class="sheet">
    <table class="tbl">
      <thead>
        <tr>
          <th scope="col">Mask ID</th>
          <th scope="col">Node (nm)</th>
          <th scope="col">Exposures</th>
          <th scope="col">Chamber</th>
          <th scope="col">Actions</th>
        </tr>
      </thead>
      <tbody>
        {#each lots as lot (lot.maskId)}
          <tr>
            <td class="mono">{lot.maskId}</td>
            <td class="num">{lot.nodeNm}</td>
            <td class="num">{lot.exposureCount.toLocaleString('en-US')}</td>
            <td class="mono">{assignments.get(lot.maskId) ?? 'UNASSIGNED'}</td>
            <td class="ops">
              <button type="button" class="btn" onclick={() => transfer(lot.maskId)}>Transfer</button>
              <button type="button" class="ghost" {@attach copyOnClick(lot.maskId)}>
                {copiedId === lot.maskId ? 'Copied' : 'Copy ID'}
              </button>
            </td>
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
</main>

<style>
  :global(:root) {
    --bg: oklch(0.14 0.015 225);
    --sf: oklch(0.19 0.02 225);
    --ink: oklch(0.95 0.012 215);
    --cyan: oklch(0.79 0.125 208);
    --rl: oklch(0.32 0.028 225);
  }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Space Grotesk Variable', system-ui, sans-serif; }
  .fab { max-width: 64rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.3rem); display: grid; gap: 1.15rem; }
  .hdr { display: flex; justify-content: space-between; align-items: end; flex-wrap: wrap; gap: 1rem; border-bottom: 1px solid var(--rl); padding-bottom: 0.9rem; }
  .eyebrow, .sync { margin: 0; font: 600 0.74rem/1.3 'JetBrains Mono Variable', monospace; color: var(--cyan); }
  h1 { margin: 0.25rem 0 0; font-size: clamp(1.6rem, 3vw, 2.25rem); }
  .sheet { overflow-x: auto; border: 1px solid var(--rl); border-radius: 2px; background: var(--sf); }
  .tbl { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { padding: 0.72rem 0.9rem; text-align: left; border-bottom: 1px solid var(--rl); }
  th { font: 600 0.72rem/1.2 'JetBrains Mono Variable', monospace; text-transform: uppercase; color: oklch(0.74 0.03 215); }
  .mono, .num { font-family: 'JetBrains Mono Variable', monospace; }
  .num { text-align: right; }
  .ops { display: flex; gap: 0.45rem; }
  .btn, .ghost { border: 1px solid var(--rl); border-radius: 2px; padding: 0.38rem 0.65rem; font: 600 0.74rem/1 'JetBrains Mono Variable', monospace; cursor: pointer; }
  .btn { background: var(--cyan); color: oklch(0.15 0.02 225); border-color: var(--cyan); }
  .ghost { background: var(--bg); color: var(--ink); }
  button:focus-visible { outline: 2px solid var(--cyan); outline-offset: 2px; }
</style>""",
                ),
            ],
        )
    )

    # 20. Bristol — Severn Estuary Tidal Array Console (nested <svelte:boundary>, query.live + query.batch, refreshAll())
    rows.append(
        _make_row(
            "v9_sk35_20_bristol_tidal_nested_boundaries",
            "Create a SvelteKit 3.5.2 + Svelte 5.60.2 marine tidal turbine operations dashboard for Severn Tidal Works in Bristol. Combine a `query.live` tidal-head stream and a `query.batch` nacelle vibration diagnostic query in `src/routes/tidal/array.remote.ts` (validated with Valibot 1.6.0). Isolate the live tide gauge and the turbine diagnostic cards inside separate `<svelte:boundary>` blocks with independent `pending`, `failed`, and `onerror` handlers, plus a `refreshAll()` toolbar action.",
            """- Export `streamTidalHead` (`query.live`) and `getNacelleDiag` (`query.batch` with Valibot `v.pipe(v.string(), v.regex(...))`) from `array.remote.ts`.
- Wrap the live tide readout and the batched turbine grid in two separate `<svelte:boundary>` islands so a nacelle diagnostic outage never blanks the live tidal gauge.
- Provide `refreshAll()` from `$app/navigation` to refresh batched diagnostics without dropping client state.""",
            "Here is the Bristol tidal array console isolating `query.live` and `query.batch` inside independent `<svelte:boundary>` panels.",
            [
                (
                    "src/routes/tidal/array.remote.ts",
                    "ts",
                    """import * as v from 'valibot';
import { query } from '$app/server';

export interface TideSample {
  readonly headMeters: number;
  readonly flowKnots: number;
  readonly phase: 'flood' | 'ebb';
}

export interface NacelleDiag {
  readonly unitId: string;
  readonly rpm: number;
  readonly vibrationMmS: number;
}

const UnitSchema = v.pipe(v.string(), v.regex(/^SEV-\\d{2}$/));

const NACELLES = new Map<string, NacelleDiag>([
  ['SEV-01', { unitId: 'SEV-01', rpm: 14.2, vibrationMmS: 1.18 }],
  ['SEV-02', { unitId: 'SEV-02', rpm: 13.9, vibrationMmS: 1.44 }],
  ['SEV-03', { unitId: 'SEV-03', rpm: 14.5, vibrationMmS: 0.96 }]
]);

export const streamTidalHead = query.live(async function* (): AsyncGenerator<TideSample> {
  let step = 0;
  while (true) {
    yield {
      headMeters: Number((8.4 + Math.sin(step * 0.4) * 0.6).toFixed(2)),
      flowKnots: Number((5.2 + Math.cos(step * 0.4) * 0.4).toFixed(2)),
      phase: step % 2 === 0 ? 'flood' : 'ebb'
    };
    step += 1;
    await new Promise((r) => setTimeout(r, 1500));
  }
});

export const getNacelleDiag = query.batch(UnitSchema, async (unitIds) => {
  return (unitId) => NACELLES.get(unitId) ?? { unitId, rpm: 0, vibrationMmS: 0 };
});""",
                ),
                (
                    "src/routes/tidal/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import { refreshAll } from '$app/navigation';
  import { getNacelleDiag, streamTidalHead } from './array.remote.ts';

  const unitIds = ['SEV-01', 'SEV-02', 'SEV-03'] as const;
  const tide = streamTidalHead();
  let refreshing = $state(false);
  let tideErrs = $state(0);
  let unitErrs = $state(0);

  async function refreshDiagnostics(): Promise<void> {
    refreshing = true;
    try {
      await refreshAll();
    } finally {
      refreshing = false;
    }
  }
</script>

<main class="estuary">
  <header class="hdr">
    <div>
      <p class="eyebrow">SEVERN TIDAL WORKS · BRISTOL</p>
      <h1>Estuary Turbine Array Console</h1>
    </div>
    <button type="button" class="btn" disabled={refreshing} onclick={refreshDiagnostics}>
      {refreshing ? 'Refreshing…' : 'Refresh Diagnostics'}
    </button>
  </header>

  <svelte:boundary onerror={() => (tideErrs += 1)}>
    <section class="tide" aria-label="Live estuary tide stream">
      <div class="stat">
        <span>Tidal Head</span>
        <strong>{(await tide).headMeters} m</strong>
      </div>
      <div class="stat">
        <span>Current Flow</span>
        <strong>{(await tide).flowKnots} kt</strong>
      </div>
      <div class="stat">
        <span>Phase</span>
        <strong>{(await tide).phase.toUpperCase()}</strong>
      </div>
      <div class="stat">
        <span>Link</span>
        <strong>{tide.connected ? 'LIVE' : 'OFFLINE'}</strong>
      </div>
    </section>
    {#snippet pending()}
      <p class="note" role="status">Connecting estuary tide gauge…</p>
    {/snippet}
    {#snippet failed(err, reset)}
      <div class="err" role="alert">
        <p>{err instanceof Error ? err.message : 'Tide stream error.'} ({tideErrs})</p>
        <button type="button" class="btn" onclick={reset}>Reconnect Gauge</button>
      </div>
    {/snippet}
  </svelte:boundary>

  {#snippet nacelleCard(id: string)}
    <article class="unit">
      <h2>{id}</h2>
      <p>Rotor: {(await getNacelleDiag(id)).rpm.toFixed(1)} RPM</p>
      <p>Vibration: {(await getNacelleDiag(id)).vibrationMmS.toFixed(2)} mm/s</p>
    </article>
  {/snippet}

  <svelte:boundary onerror={() => (unitErrs += 1)}>
    <section class="units" aria-label="Nacelle vibration diagnostics">
      {#each unitIds as id (id)}
        {@render nacelleCard(id)}
      {/each}
    </section>

    {#snippet pending()}
      <p class="note" role="status">Batching nacelle accelerometers…</p>
    {/snippet}
    {#snippet failed(err, reset)}
      <div class="err" role="alert">
        <p>{err instanceof Error ? err.message : 'Diagnostic batch error.'} ({unitErrs})</p>
        <button type="button" class="btn" onclick={reset}>Retry Diagnostics</button>
      </div>
    {/snippet}
  </svelte:boundary>
</main>

<style>
  :global(:root) {
    --bg: oklch(0.16 0.016 205);
    --sf: oklch(0.21 0.02 205);
    --ink: oklch(0.95 0.012 190);
    --foam: oklch(0.8 0.115 178);
    --rl: oklch(0.34 0.025 202);
  }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', system-ui, sans-serif; }
  .estuary { max-width: 62rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.3rem); display: grid; gap: 1.2rem; }
  .hdr { display: flex; justify-content: space-between; align-items: end; flex-wrap: wrap; gap: 1rem; border-bottom: 1px solid var(--rl); padding-bottom: 0.9rem; }
  .eyebrow { margin: 0 0 0.25rem; font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; letter-spacing: 0.1em; color: var(--foam); }
  h1 { margin: 0; font-size: clamp(1.65rem, 3vw, 2.3rem); }
  .btn { border: 1px solid var(--foam); border-radius: 2px; background: var(--foam); color: oklch(0.16 0.02 205); padding: 0.5rem 0.9rem; font: 600 0.78rem/1 'JetBrains Mono Variable', monospace; cursor: pointer; }
  .btn:focus-visible { outline: 2px solid var(--foam); outline-offset: 2px; }
  .tide, .units { display: grid; grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr)); gap: 0.85rem; }
  .stat, .unit { background: var(--sf); border: 1px solid var(--rl); border-radius: 2px; padding: 1rem; display: grid; gap: 0.35rem; font-variant-numeric: tabular-nums; }
  .stat span { font: 600 0.72rem/1.2 'JetBrains Mono Variable', monospace; text-transform: uppercase; color: oklch(0.75 0.025 190); }
  .stat strong { font: 600 1.35rem/1.1 'JetBrains Mono Variable', monospace; color: var(--foam); }
  .unit h2 { margin: 0; font: 600 1rem/1.2 'JetBrains Mono Variable', monospace; color: var(--foam); }
  .unit p { margin: 0; font-family: 'JetBrains Mono Variable', monospace; font-size: 0.86rem; }
  .note, .err { margin: 0; padding: 0.95rem 1rem; background: var(--sf); border: 1px solid var(--rl); border-radius: 2px; }
  .err { border-color: var(--foam); display: flex; justify-content: space-between; align-items: center; gap: 1rem; }
  .err p { margin: 0; }
</style>""",
                ),
            ],
        )
    )

    return rows


def _part_3() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    # 21. Montevideo — Río de la Plata Pasture Lot Ledger (src/hooks.ts Transport + Reroute, custom class across server/client, remote query)
    rows.append(
        _make_row(
            "v9_sk35_21_montevideo_transport_reroute",
            "Author a SvelteKit 3.5.2 + Svelte 5.60.2 pasture-raised cattle traceability ledger for Cooperativa Río de la Plata in Montevideo. Implement a custom `DecimalMass` value class in `#lib/domain/mass.ts`, register it in `src/hooks.ts` via `transport: Transport` and `reroute: Reroute` (imported from `@sveltejs/kit/hooks`) so `/es/lotes` transparently resolves to `/lots` while `DecimalMass` instances survive server-to-client devalue serialization from a remote `query`.",
            """- Import `Transport` and `Reroute` from `@sveltejs/kit/hooks` in `src/hooks.ts`.
- Encode `DecimalMass` instances as `[grams]` tuples in `transport.DecimalMass.encode` and reconstruct them in `decode`, allowing `getPastureLots` (`query` from `$app/server`) to return rich class methods directly to `+page.svelte`.
- Map `/es/lotes` to `/lots` inside `reroute` without exposing an extra route tree.""",
            "Below is the Montevideo traceability ledger using SvelteKit 3.5.2 `transport` and `reroute` hooks with a custom transported `DecimalMass` class.",
            [
                (
                    "src/lib/domain/mass.ts",
                    "ts",
                    """export class DecimalMass {
  readonly grams: number;

  constructor(grams: number) {
    this.grams = Math.round(grams);
  }

  toKilograms(): string {
    return (this.grams / 1000).toFixed(2);
  }

  add(other: DecimalMass): DecimalMass {
    return new DecimalMass(this.grams + other.grams);
  }
}""",
                ),
                (
                    "src/hooks.ts",
                    "ts",
                    """import type { Reroute, Transport } from '@sveltejs/kit/hooks';
import { DecimalMass } from '#lib/domain/mass.ts';

const ALIAS_MAP: Record<string, string> = {
  '/es/lotes': '/lots',
  '/pt/lotes': '/lots'
};

export const reroute: Reroute = ({ url }) => {
  return ALIAS_MAP[url.pathname];
};

export const transport: Transport = {
  DecimalMass: {
    encode: (value) => value instanceof DecimalMass && [value.grams],
    decode: ([grams]: [number]) => new DecimalMass(grams)
  }
};""",
                ),
                (
                    "src/routes/lots/trace.remote.ts",
                    "ts",
                    """import { query } from '$app/server';
import { DecimalMass } from '#lib/domain/mass.ts';

export interface PastureLot {
  readonly earTag: string;
  readonly estancia: string;
  readonly liveWeight: DecimalMass;
}

export const getPastureLots = query(async (): Promise<readonly PastureLot[]> => {
  return [
    { earTag: 'UY-44019', estancia: 'Durazno Norte', liveWeight: new DecimalMass(482_500) },
    { earTag: 'UY-44028', estancia: 'Tacuarembó Sur', liveWeight: new DecimalMass(509_200) },
    { earTag: 'UY-44041', estancia: 'Soriano Paso', liveWeight: new DecimalMass(468_750) }
  ];
});""",
                ),
                (
                    "src/routes/lots/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import { DecimalMass } from '#lib/domain/mass.ts';
  import { getPastureLots } from './trace.remote.ts';

  const lotsQuery = getPastureLots();
  const totalMass = $derived.by(() => {
    const rows = lotsQuery.current ?? [];
    return rows.reduce(
      (sum: DecimalMass, item: { readonly liveWeight: DecimalMass }) => sum.add(item.liveWeight),
      new DecimalMass(0)
    );
  });
</script>

<main class="ledger">
  <header class="hdr">
    <div>
      <p class="eyebrow">COOPERATIVA RÍO DE LA PLATA · MONTEVIDEO</p>
      <h1>Pasture Traceability Lot Ledger</h1>
    </div>
    <p class="tot">Total Live Mass: {totalMass.toKilograms()} kg</p>
  </header>

  {#if lotsQuery.error}
    <p class="err" role="alert">Unable to load traceability ledger.</p>
  {:else if lotsQuery.loading}
    <p class="note" role="status">Decoding transported mass records…</p>
  {:else}
    <table class="tbl">
      <thead>
        <tr>
          <th scope="col">Ear Tag</th>
          <th scope="col">Estancia</th>
          <th scope="col">Live Weight (kg)</th>
        </tr>
      </thead>
      <tbody>
        {#each lotsQuery.current ?? [] as lot (lot.earTag)}
          <tr>
            <td class="mono">{lot.earTag}</td>
            <td>{lot.estancia}</td>
            <td class="num">{lot.liveWeight.toKilograms()}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  {/if}
</main>

<style>
  :global(:root) {
    --bg: oklch(0.97 0.011 80);
    --sf: oklch(0.94 0.016 78);
    --ink: oklch(0.2 0.03 52);
    --umber: oklch(0.44 0.095 52);
    --rl: oklch(0.82 0.02 74);
  }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', system-ui, sans-serif; }
  .ledger { max-width: 58rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.3rem); display: grid; gap: 1.15rem; }
  .hdr { display: flex; justify-content: space-between; align-items: end; flex-wrap: wrap; gap: 1rem; border-bottom: 1px solid var(--rl); padding-bottom: 0.9rem; }
  .eyebrow, .tot { margin: 0; font: 600 0.76rem/1.2 'JetBrains Mono Variable', monospace; color: var(--umber); font-variant-numeric: tabular-nums; }
  h1 { margin: 0.2rem 0 0; font-size: clamp(1.65rem, 3vw, 2.3rem); }
  .tbl { width: 100%; border-collapse: collapse; background: var(--sf); border: 1px solid var(--rl); font-variant-numeric: tabular-nums; }
  th, td { padding: 0.74rem 0.9rem; border-bottom: 1px solid var(--rl); text-align: left; }
  th { font: 600 0.72rem/1.2 'JetBrains Mono Variable', monospace; text-transform: uppercase; color: var(--umber); }
  .mono, .num { font-family: 'JetBrains Mono Variable', monospace; }
  .num { text-align: right; }
  .note, .err { margin: 0; padding: 0.9rem 1rem; background: var(--sf); border: 1px solid var(--rl); border-radius: 2px; }
  .err { border-color: oklch(0.47 0.16 26); color: oklch(0.47 0.16 26); }
</style>""",
                ),
            ],
        )
    )

    # 22. Nagoya — Chūbu Six-Axis Robotics Cell Scheduler (.svelte.ts reactive class, createContext, $bindable, $state.raw, $derived.by, {#snippet}/{@render})
    rows.append(
        _make_row(
            "v9_sk35_22_nagoya_robotics_cell_state",
            "Build a Svelte 5.60.2 + SvelteKit 3.5.2 six-axis robotics cell scheduler for Chūbu Mechatronics in Nagoya. Create a rune-powered `CellScheduler` class in `#lib/state/cell.svelte.ts` using `$state.raw()` for queued weld cycles and `$derived.by()` for cycle-time totals, distribute it via `createContext<CellScheduler>()` from `svelte`, build a `$bindable()` joint-velocity ceiling editor `#lib/components/VelocityCap.svelte`, and compose the page with `{#snippet}` / `{@render}` in dark graphite-emerald OKLCH.",
            """- Author `CellScheduler` inside `#lib/state/cell.svelte.ts` (using `.svelte.ts` so class fields support `$state`, `$state.raw`, and `$derived.by`).
- Share the scheduler instance per request/component tree via `createContext<CellScheduler>()` (avoiding module-level shared SSR singletons).
- Expose `bind:limit` via `$bindable()` in `VelocityCap.svelte` and render action rows through a typed `{#snippet}` in `src/routes/robotics/+page.svelte`.""",
            "Here is the Nagoya robotics cell scheduler combining `.svelte.ts` reactive classes, `createContext<T>()`, `$bindable()`, `$state.raw()`, and `$derived.by()`.",
            [
                (
                    "src/lib/state/cell.svelte.ts",
                    "ts",
                    """import { createContext } from 'svelte';

export interface WeldJob {
  readonly code: string;
  readonly passes: number;
  readonly baseSec: number;
}

export class CellScheduler {
  velocityPct = $state(85);
  jobs = $state.raw<readonly WeldJob[]>([
    { code: 'CHB-W12', passes: 6, baseSec: 42 },
    { code: 'CHB-W19', passes: 4, baseSec: 31 },
    { code: 'CHB-W24', passes: 8, baseSec: 54 }
  ]);

  totalAdjustedSec = $derived.by(() => {
    const scale = 100 / Math.max(25, this.velocityPct);
    let sum = 0;
    for (const job of this.jobs) {
      sum += job.baseSec * scale;
    }
    return Math.round(sum);
  });

  enqueue(code: string, passes: number, baseSec: number): void {
    this.jobs = [...this.jobs, { code, passes, baseSec }];
  }
}

export const [getCellScheduler, setCellScheduler] = createContext<CellScheduler>();""",
                ),
                (
                    "src/lib/components/VelocityCap.svelte",
                    "svelte",
                    """<script lang="ts">
  interface Props {
    limit?: number;
  }

  let { limit = $bindable(85) }: Props = $props();
</script>

<label class="cap">
  <span>Joint Velocity Ceiling: <strong>{limit}%</strong></span>
  <input type="range" min="30" max="100" step="5" bind:value={limit} />
</label>

<style>
  .cap { display: grid; gap: 0.4rem; padding: 0.9rem 1rem; background: oklch(0.2 0.015 162); border: 1px solid oklch(0.34 0.024 162); border-radius: 2px; font: 600 0.8rem/1.2 'JetBrains Mono Variable', monospace; color: oklch(0.92 0.015 160); }
  strong { color: oklch(0.77 0.145 156); font-variant-numeric: tabular-nums; }
  input:focus-visible { outline: 2px solid oklch(0.77 0.145 156); outline-offset: 2px; }
</style>""",
                ),
                (
                    "src/routes/robotics/+layout.svelte",
                    "svelte",
                    """<script lang="ts">
  import { CellScheduler, setCellScheduler } from '#lib/state/cell.svelte.ts';
  import type { LayoutProps } from './$types';

  let { children }: LayoutProps = $props();
  setCellScheduler(new CellScheduler());
</script>

{@render children()}""",
                ),
                (
                    "src/routes/robotics/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import VelocityCap from '#lib/components/VelocityCap.svelte';
  import { getCellScheduler, type WeldJob } from '#lib/state/cell.svelte.ts';

  const cell = getCellScheduler();
  let seq = $state(30);

  function appendCycle(): void {
    cell.enqueue(`CHB-W${seq}`, 5, 38);
    seq += 1;
  }
</script>

<main class="floor">
  <header class="hdr">
    <div>
      <p class="eyebrow">CHŪBU MECHATRONICS · NAGOYA</p>
      <h1>Six-Axis Cell Cycle Scheduler</h1>
    </div>
    <p class="kpi">Cycle Total: {cell.totalAdjustedSec}s</p>
  </header>

  <div class="bar">
    <VelocityCap bind:limit={cell.velocityPct} />
    <button type="button" class="add" onclick={appendCycle}>Queue Weld Cycle</button>
  </div>

  {#snippet jobRow(job: WeldJob)}
    <li class="item">
      <span class="code">{job.code}</span>
      <span>{job.passes} passes</span>
      <span class="sec">{Math.round(job.baseSec * (100 / Math.max(25, cell.velocityPct)))}s</span>
    </li>
  {/snippet}

  <ul class="list">
    {#each cell.jobs as job (job.code)}
      {@render jobRow(job)}
    {/each}
  </ul>
</main>

<style>
  :global(:root) {
    --bg: oklch(0.145 0.01 162);
    --sf: oklch(0.2 0.015 162);
    --ink: oklch(0.945 0.014 160);
    --em: oklch(0.77 0.145 156);
    --rl: oklch(0.34 0.024 162);
  }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Space Grotesk Variable', system-ui, sans-serif; }
  .floor { max-width: 58rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.3rem); display: grid; gap: 1.15rem; }
  .hdr { display: flex; justify-content: space-between; align-items: end; flex-wrap: wrap; gap: 1rem; border-bottom: 1px solid var(--rl); padding-bottom: 0.9rem; }
  .eyebrow, .kpi { margin: 0; font: 600 0.76rem/1.2 'JetBrains Mono Variable', monospace; color: var(--em); font-variant-numeric: tabular-nums; }
  h1 { margin: 0.2rem 0 0; font-size: clamp(1.6rem, 3vw, 2.25rem); }
  .bar { display: grid; grid-template-columns: 1fr auto; gap: 0.85rem; align-items: stretch; }
  .add { border: 1px solid var(--em); border-radius: 2px; background: var(--em); color: oklch(0.15 0.015 162); padding: 0 1rem; font: 600 0.8rem/1 'JetBrains Mono Variable', monospace; cursor: pointer; }
  .add:focus-visible { outline: 2px solid var(--em); outline-offset: 2px; }
  .list { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.6rem; }
  .item { display: grid; grid-template-columns: 8rem 1fr auto; gap: 1rem; padding: 0.85rem 1rem; background: var(--sf); border: 1px solid var(--rl); border-radius: 2px; font-family: 'JetBrains Mono Variable', monospace; font-variant-numeric: tabular-nums; }
  .code, .sec { color: var(--em); }
  @media (max-width: 640px) { .bar { grid-template-columns: 1fr; } .add { padding: 0.7rem 1rem; } }
</style>""",
                ),
            ],
        )
    )

    # 23. Tampere — Näsijärvi Cellulose Fiber Lab (remote form with field.set/value programmatic preset, Valibot v.pipe numeric bounds, .enhance preserving state)
    rows.append(
        _make_row(
            "v9_sk35_23_tampere_pulp_form_presets",
            "Create a SvelteKit 3.5.2 + Svelte 5.60.2 cellulose tensile assay submission form for Näsijärvi Fiber Lab in Tampere. Use a Valibot 1.6.0-validated remote `form` in `src/routes/assays/pulp.remote.ts` with numeric min/max pipes and trimmed string rules. On the client, expose one-click assay calibration presets that populate form inputs programmatically via `submitAssay.fields.<name>.set(...)` and read live values via `.value()`, paired with `.enhance(...)` that keeps the form populated on validation issues.",
            """- Validate `sampleCode`, `kappaNumber`, and `tensileIndex` in `pulp.remote.ts` using Valibot `v.pipe`, `v.trim`, `v.number`, `v.minValue`, and `v.maxValue`.
- Use SvelteKit 3.5.2 remote form field methods `.set(val)` and `.value()` to apply standard birch/spruce calibration presets cleanly.
- Render all inputs with `.as(...)` and display `.issues()` per field while progressively enhancing submission with `.enhance(async (f) => ...)`.""",
            "Here is the Tampere cellulose lab form using SvelteKit 3.5.2 remote `form` `.set()` / `.value()` presets, Valibot 1.6.0 pipes, and `.enhance(...)`.",
            [
                (
                    "src/routes/assays/pulp.remote.ts",
                    "ts",
                    """import * as v from 'valibot';
import { form } from '$app/server';

const AssaySchema = v.object({
  sampleCode: v.pipe(v.string(), v.trim(), v.regex(/^NSJ-\\d{4}$/, 'Sample code must match NSJ-4201')),
  kappaNumber: v.pipe(v.number(), v.minValue(10, 'Kappa must be >= 10'), v.maxValue(65, 'Kappa must be <= 65')),
  tensileIndex: v.pipe(v.number(), v.minValue(35, 'Tensile index >= 35 Nm/g'), v.maxValue(120, 'Tensile index <= 120 Nm/g'))
});

export const submitAssay = form(AssaySchema, async ({ sampleCode, kappaNumber, tensileIndex }) => {
  const grade = tensileIndex >= 80 && kappaNumber <= 24 ? 'Kraft-Prime' : 'Standard-Board';
  return { sampleCode, grade, recordedAt: new Date().toISOString() };
});""",
                ),
                (
                    "src/routes/assays/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import { submitAssay } from './pulp.remote.ts';

  let feedback = $state('');

  function loadBirchPreset(): void {
    submitAssay.fields.sampleCode.set('NSJ-3104');
    submitAssay.fields.kappaNumber.set(18.5);
    submitAssay.fields.tensileIndex.set(86);
    feedback = 'Loaded bleached birch reference preset.';
  }

  function loadSprucePreset(): void {
    submitAssay.fields.sampleCode.set('NSJ-3188');
    submitAssay.fields.kappaNumber.set(31.0);
    submitAssay.fields.tensileIndex.set(74);
    feedback = 'Loaded unbleached spruce kraft preset.';
  }
</script>

<main class="lab">
  <header class="hdr">
    <div>
      <p class="eyebrow">NÄSIJÄRVI FIBER LAB · TAMPERE</p>
      <h1>Cellulose Tensile Assay Entry</h1>
    </div>
    <div class="presets">
      <button type="button" class="ghost" onclick={loadBirchPreset}>Birch Preset</button>
      <button type="button" class="ghost" onclick={loadSprucePreset}>Spruce Preset</button>
    </div>
  </header>

  <form
    class="sheet"
    {...submitAssay.enhance(async (f: { submit: () => Promise<boolean>; result?: { sampleCode?: string; grade?: string } }) => {
      feedback = '';
      if (await f.submit()) {
        feedback = `Recorded ${f.result?.sampleCode ?? ''} as ${f.result?.grade ?? 'graded'}.`;
      } else {
        feedback = 'Assay values out of specification — review field notices.';
      }
    })}
  >
    <label class="field">
      <span>Sample Code</span>
      <input {...submitAssay.fields.sampleCode.as('text')} placeholder="NSJ-3104" />
      {#each submitAssay.fields.sampleCode.issues() as iss (iss.message)}
        <small class="err" role="alert">{iss.message}</small>
      {/each}
    </label>

    <label class="field">
      <span>Kappa Number (10–65)</span>
      <input {...submitAssay.fields.kappaNumber.as('number')} step="0.5" />
      {#each submitAssay.fields.kappaNumber.issues() as iss (iss.message)}
        <small class="err" role="alert">{iss.message}</small>
      {/each}
    </label>

    <label class="field">
      <span>Tensile Index (35–120 Nm/g)</span>
      <input {...submitAssay.fields.tensileIndex.as('number')} step="1" />
      {#each submitAssay.fields.tensileIndex.issues() as iss (iss.message)}
        <small class="err" role="alert">{iss.message}</small>
      {/each}
    </label>

    <div class="foot">
      <span class="preview">Active code: {submitAssay.fields.sampleCode.value() || 'unset'}</span>
      <button type="submit" class="btn" disabled={Boolean(submitAssay.pending)}>
        {submitAssay.pending ? 'Recording…' : 'Record Assay'}
      </button>
    </div>

    {#if feedback}
      <p class="note" role="status">{feedback}</p>
    {/if}
  </form>
</main>

<style>
  :global(:root) {
    --bg: oklch(0.974 0.007 152);
    --sf: oklch(0.944 0.011 152);
    --ink: oklch(0.19 0.024 158);
    --spruce: oklch(0.38 0.085 156);
    --err: oklch(0.47 0.16 25);
    --rl: oklch(0.82 0.016 155);
  }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', system-ui, sans-serif; }
  .lab { max-width: 52rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.4rem); display: grid; gap: 1.2rem; }
  .hdr { display: flex; justify-content: space-between; align-items: end; flex-wrap: wrap; gap: 1rem; border-bottom: 1px solid var(--rl); padding-bottom: 0.9rem; }
  .eyebrow { margin: 0 0 0.25rem; font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; letter-spacing: 0.1em; color: var(--spruce); }
  h1 { margin: 0; font-size: clamp(1.6rem, 3vw, 2.25rem); }
  .presets { display: flex; gap: 0.45rem; }
  .ghost, .btn { border: 1px solid var(--rl); border-radius: 2px; padding: 0.48rem 0.85rem; font: 600 0.78rem/1 'JetBrains Mono Variable', monospace; cursor: pointer; }
  .ghost { background: var(--sf); color: var(--ink); }
  .btn { background: var(--spruce); color: oklch(0.985 0.005 152); border-color: var(--spruce); }
  .sheet { background: var(--sf); border: 1px solid var(--rl); border-radius: 2px; padding: 1.25rem; display: grid; gap: 0.95rem; }
  .field { display: grid; gap: 0.3rem; font-size: 0.85rem; font-weight: 600; }
  input { font: 500 0.92rem/1.2 'JetBrains Mono Variable', monospace; padding: 0.54rem 0.65rem; border: 1px solid var(--rl); border-radius: 2px; background: var(--bg); color: var(--ink); }
  input:focus-visible, button:focus-visible { outline: 2px solid var(--spruce); outline-offset: 2px; }
  .err { color: var(--err); font-size: 0.78rem; }
  .foot { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.75rem; border-top: 1px solid var(--rl); padding-top: 0.9rem; }
  .preview, .note { margin: 0; font: 500 0.8rem/1.3 'JetBrains Mono Variable', monospace; color: var(--spruce); }
</style>""",
                ),
            ],
        )
    )

    # 24. Denver — Front Range Airfield NOTAM Briefing (SvelteURLSearchParams + ReadonlyURL copy + goto, MediaQuery split pane, SvelteSet acks, table tabular-nums)
    rows.append(
        _make_row(
            "v9_sk35_24_denver_notam_briefing",
            "Build a SvelteKit 3.5.2 + Svelte 5.60.2 airfield NOTAM dispatch briefing console for Front Range Aviation in Denver. Synchronize severity filters with the URL by copying `page.url` via `new URL(page.url.href)` and calling `goto(nextUrl, { replace: true, reset: false })`, maintain live acknowledgement state in a `SvelteSet`, use `MediaQuery('(min-width: 60rem)', true)` for desktop split detail vs compact list view, and render runway bulletins in a `tabular-nums` table.",
            """- Copy SvelteKit 3's readonly `page.url` via `new URL(page.url.href)` before modifying `searchParams` and calling `goto(nextUrl, { replace: true, reset: false })`.
- Track acknowledged NOTAM IDs in a reactive `SvelteSet<string>` and adapt detail pane placement using `MediaQuery` from `svelte/reactivity`.
- Format runway lengths and effective timestamps in a `font-variant-numeric: tabular-nums` table with high-altitude daylight-indigo OKLCH tokens.""",
            "Here is the Denver airfield NOTAM console using `$app/state` `ReadonlyURL` cloning, `MediaQuery`, `SvelteSet`, and `tabular-nums`.",
            [
                (
                    "src/routes/notams/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import { goto } from '$app/navigation';
  import { page } from '$app/state';
  import { MediaQuery, SvelteSet } from 'svelte/reactivity';

  interface NotamItem {
    readonly id: string;
    readonly runway: string;
    readonly category: 'runway' | 'navaid' | 'airspace';
    readonly effectiveUtc: string;
    readonly detail: string;
  }

  const bulletins: readonly NotamItem[] = [
    { id: 'DEN-0412', runway: '16R/34L', category: 'runway', effectiveUtc: '14:00Z', detail: 'Edge lighting circuit B operating on standby generator.' },
    { id: 'DEN-0418', runway: '08/26', category: 'navaid', effectiveUtc: '15:30Z', detail: 'ILS glideslope flight inspection in progress; expect momentary drops.' },
    { id: 'DEN-0425', runway: '17L/35R', category: 'airspace', effectiveUtc: '16:15Z', detail: 'Temporary survey UAS corridor 1.5 NM east below 1,200 ft AGL.' }
  ];

  const categories = ['all', 'runway', 'navaid', 'airspace'] as const;
  const acknowledged = new SvelteSet<string>();
  const splitMode = new MediaQuery('min-width: 60rem', true);
  let focusedId = $state(bulletins[0].id);

  const activeCategory = $derived(page.url.searchParams.get('cat') ?? 'all');
  const filtered = $derived(
    activeCategory === 'all' ? bulletins : bulletins.filter((b) => b.category === activeCategory)
  );
  const focused = $derived(filtered.find((b) => b.id === focusedId) ?? filtered[0] ?? null);

  async function setCategory(cat: (typeof categories)[number]): Promise<void> {
    const nextUrl = new URL(page.url.href);
    if (cat === 'all') nextUrl.searchParams.delete('cat');
    else nextUrl.searchParams.set('cat', cat);
    await goto(nextUrl, { replace: true, reset: false });
  }

  function toggleAck(id: string): void {
    if (acknowledged.has(id)) acknowledged.delete(id);
    else acknowledged.add(id);
  }
</script>

<main class="ops">
  <header class="hdr">
    <div>
      <p class="eyebrow">FRONT RANGE AVIATION · DENVER</p>
      <h1>Airfield NOTAM Dispatch Briefing</h1>
    </div>
    <p class="count">Acknowledged {acknowledged.size} / {bulletins.length}</p>
  </header>

  <nav class="filters" aria-label="NOTAM category">
    {#each categories as cat (cat)}
      <button
        type="button"
        class={['tab', activeCategory === cat && 'on']}
        aria-pressed={activeCategory === cat}
        onclick={() => setCategory(cat)}
      >
        {cat}
      </button>
    {/each}
  </nav>

  <div class={['workspace', splitMode.current && 'split']}>
    <table class="tbl">
      <thead>
        <tr>
          <th scope="col">ID</th>
          <th scope="col">Runway</th>
          <th scope="col">UTC</th>
          <th scope="col">Ack</th>
        </tr>
      </thead>
      <tbody>
        {#each filtered as item (item.id)}
          <tr class={[focused?.id === item.id && 'sel']}>
            <td>
              <button type="button" class="pick" onclick={() => (focusedId = item.id)}>{item.id}</button>
            </td>
            <td class="mono">{item.runway}</td>
            <td class="mono">{item.effectiveUtc}</td>
            <td>
              <button type="button" class="ack" onclick={() => toggleAck(item.id)}>
                {acknowledged.has(item.id) ? 'ACK' : 'Mark'}
              </button>
            </td>
          </tr>
        {/each}
      </tbody>
    </table>

    {#if focused}
      <aside class="detail" aria-live="polite">
        <p class="eyebrow">{focused.id} · {focused.category.toUpperCase()}</p>
        <h2>Runway {focused.runway}</h2>
        <p>{focused.detail}</p>
      </aside>
    {/if}
  </div>
</main>

<style>
  :global(:root) {
    --bg: oklch(0.976 0.005 258);
    --sf: oklch(0.946 0.009 258);
    --ink: oklch(0.18 0.032 262);
    --ind: oklch(0.4 0.135 264);
    --rl: oklch(0.83 0.016 260);
  }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Plus Jakarta Sans Variable', system-ui, sans-serif; }
  .ops { max-width: 68rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.3rem); display: grid; gap: 1.1rem; }
  .hdr { display: flex; justify-content: space-between; align-items: end; flex-wrap: wrap; gap: 1rem; border-bottom: 1px solid var(--rl); padding-bottom: 0.9rem; }
  .eyebrow, .count { margin: 0; font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; letter-spacing: 0.09em; color: var(--ind); font-variant-numeric: tabular-nums; }
  h1 { margin: 0.2rem 0 0; font-size: clamp(1.65rem, 3vw, 2.3rem); }
  .filters { display: flex; flex-wrap: wrap; gap: 0.45rem; }
  .tab, .ack, .pick { border: 1px solid var(--rl); border-radius: 2px; background: var(--sf); color: var(--ink); padding: 0.42rem 0.75rem; font: 600 0.76rem/1 'JetBrains Mono Variable', monospace; cursor: pointer; }
  .tab.on { background: var(--ind); color: oklch(0.985 0.004 258); border-color: var(--ind); }
  .pick { border: none; background: transparent; padding: 0; color: var(--ind); text-decoration: underline; }
  button:focus-visible { outline: 2px solid var(--ind); outline-offset: 2px; }
  .workspace { display: grid; gap: 1rem; }
  .workspace.split { grid-template-columns: minmax(0, 1fr) minmax(0, 22rem); align-items: start; }
  .tbl { width: 100%; border-collapse: collapse; background: var(--sf); border: 1px solid var(--rl); font-variant-numeric: tabular-nums; }
  th, td { padding: 0.7rem 0.85rem; border-bottom: 1px solid var(--rl); text-align: left; }
  th { font: 600 0.72rem/1.2 'JetBrains Mono Variable', monospace; text-transform: uppercase; color: var(--ind); }
  tr.sel { background: oklch(0.91 0.018 260); }
  .mono { font-family: 'JetBrains Mono Variable', monospace; }
  .detail { background: var(--sf); border: 1px solid var(--rl); border-radius: 2px; padding: 1.1rem; display: grid; gap: 0.55rem; }
  h2 { margin: 0; font-size: 1.25rem; }
  .detail p { margin: 0; line-height: 1.5; }
</style>""",
                ),
            ],
        )
    )

    # 25. Porto Alegre — Guaíba Cooperative Grain Silo Telemetry (defineParams Valibot + function matchers, multi-param route, remote query + command, <svelte:boundary>)
    rows.append(
        _make_row(
            "v9_sk35_25_porto_alegre_silo_params_remote",
            r"Author a SvelteKit 3.5.2 + Svelte 5.60.2 grain silo moisture aeration monitor for Cooperativa Guaíba in Porto Alegre. Declare `zone` (function matcher) and `silo` (Valibot `v.pipe(v.string(), v.regex(/^SL-\d{3}$/))`) in `src/params.ts` via `defineParams` from `@sveltejs/kit/params`. Build `src/routes/silos/[zone=zone]/[code=silo]/+page.svelte` calling Valibot-validated `getSiloState` (`query`) and `toggleAeration` (`command`) inside `<svelte:boundary>`, with sibling links built via `$app/paths` `resolve`.",
            """- Define `zone` and `silo` parameter matchers in `src/params.ts` via `defineParams` from `@sveltejs/kit/params`.
- Export `getSiloState` (`query`) and `toggleAeration` (`command` with single-flight `void getSiloState(code).refresh()`) from `silos.remote.ts`.
- Read matched route `params` from `PageProps` in `src/routes/silos/[zone=zone]/[code=silo]/+page.svelte`, wrap `await getSiloState(params.code)` in `<svelte:boundary>`, and link sibling silos with `resolve('/silos/[zone=zone]/[code=silo]', ...)`.""",
            "Here is the Porto Alegre grain silo monitor pairing `defineParams`, Valibot-validated remote `query`/`command`, `$app/paths` `resolve`, and `<svelte:boundary>`.",
            [
                (
                    "src/params.ts",
                    "ts",
                    """import * as v from 'valibot';
import { defineParams } from '@sveltejs/kit/params';

export const params = defineParams({
  zone: (value) => (value === 'north' || value === 'south' ? value : undefined),
  silo: v.pipe(v.string(), v.regex(/^SL-\\d{3}$/))
});""",
                ),
                (
                    "src/routes/silos/silos.remote.ts",
                    "ts",
                    """import * as v from 'valibot';
import { error } from '@sveltejs/kit';
import { command, query } from '$app/server';

export interface SiloStatus {
  readonly code: string;
  readonly grain: string;
  readonly moisturePct: number;
  readonly aerationOn: boolean;
}

const SiloCodeSchema = v.pipe(v.string(), v.regex(/^SL-\\d{3}$/));

const silos = new Map<string, SiloStatus>([
  ['SL-101', { code: 'SL-101', grain: 'Long-Grain Rice', moisturePct: 13.4, aerationOn: true }],
  ['SL-102', { code: 'SL-102', grain: 'Soybean Lot B', moisturePct: 14.8, aerationOn: false }]
]);

export const getSiloState = query(SiloCodeSchema, async (code) => {
  const hit = silos.get(code);
  if (!hit) error(404, 'Silo record not found');
  return hit;
});

export const toggleAeration = command(SiloCodeSchema, async (code) => {
  const hit = silos.get(code);
  if (!hit) error(404, 'Silo record not found');
  const next: SiloStatus = { ...hit, aerationOn: !hit.aerationOn };
  silos.set(code, next);
  void getSiloState(code).refresh();
  return next;
});""",
                ),
                (
                    "src/routes/silos/[zone=zone]/[code=silo]/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import { resolve } from '$app/paths';
  import type { PageProps } from './$types';
  import { getSiloState, toggleAeration } from '../../silos.remote.ts';

  let { params }: PageProps = $props();
  let switching = $state(false);
  const codes = ['SL-101', 'SL-102'] as const;

  async function flipFan(): Promise<void> {
    switching = true;
    try {
      await toggleAeration(params.code);
    } finally {
      switching = false;
    }
  }
</script>

<main class="coop">
  <header class="hdr">
    <div>
      <p class="eyebrow">COOPERATIVA GUAÍBA · PORTO ALEGRE · ZONE {params.zone.toUpperCase()}</p>
      <h1>Silo {params.code} Aeration Telemetry</h1>
    </div>
    <nav class="nav" aria-label="Zone silos">
      {#each codes as code (code)}
        <a
          class={['tab', code === params.code && 'on']}
          href={resolve('/silos/[zone=zone]/[code=silo]', { zone: params.zone, code })}
        >
          {code}
        </a>
      {/each}
    </nav>
  </header>

  {#snippet siloCard(item: { code: string; grain: string; moisturePct: number; aerationOn: boolean })}
    <section class="card">
      <p class="grain">{item.grain}</p>
      <p class="metric">Kernel Moisture: <strong>{item.moisturePct.toFixed(1)}%</strong></p>
      <p class="metric">Aeration Fan: <strong>{item.aerationOn ? 'RUNNING' : 'STANDBY'}</strong></p>
      <button type="button" class="btn" disabled={switching} onclick={flipFan}>
        {item.aerationOn ? 'Stop Aeration Fan' : 'Start Aeration Fan'}
      </button>
    </section>
  {/snippet}

  <svelte:boundary>
    {@render siloCard(await getSiloState(params.code))}
    {#snippet pending()}
      <p class="note" role="status">Reading silo moisture probes…</p>
    {/snippet}
    {#snippet failed(err, reset)}
      <div class="note" role="alert">
        <p>{err instanceof Error ? err.message : 'Silo probe error.'}</p>
        <button type="button" class="btn" onclick={reset}>Retry</button>
      </div>
    {/snippet}
  </svelte:boundary>
</main>

<style>
  :global(:root) {
    --bg: oklch(0.972 0.012 96);
    --sf: oklch(0.942 0.016 94);
    --ink: oklch(0.2 0.028 110);
    --olive: oklch(0.41 0.09 116);
    --rl: oklch(0.82 0.02 96);
  }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', system-ui, sans-serif; }
  .coop { max-width: 56rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.3rem); display: grid; gap: 1.2rem; }
  .hdr { display: flex; justify-content: space-between; align-items: end; flex-wrap: wrap; gap: 1rem; border-bottom: 1px solid var(--rl); padding-bottom: 0.9rem; }
  .eyebrow { margin: 0 0 0.25rem; font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; color: var(--olive); }
  h1 { margin: 0; font-size: clamp(1.6rem, 3vw, 2.25rem); }
  .nav { display: flex; gap: 0.45rem; }
  .tab, .btn { border: 1px solid var(--rl); border-radius: 2px; padding: 0.48rem 0.85rem; text-decoration: none; font: 600 0.78rem/1 'JetBrains Mono Variable', monospace; cursor: pointer; }
  .tab { background: var(--sf); color: var(--ink); }
  .tab.on, .btn { background: var(--olive); color: oklch(0.985 0.006 96); border-color: var(--olive); }
  .tab:focus-visible, .btn:focus-visible { outline: 2px solid var(--olive); outline-offset: 2px; }
  .card { background: var(--sf); border: 1px solid var(--rl); border-radius: 2px; padding: 1.25rem; display: grid; gap: 0.7rem; }
  .grain { margin: 0; font-size: 1.3rem; font-weight: 600; }
  .metric { margin: 0; font-family: 'JetBrains Mono Variable', monospace; font-variant-numeric: tabular-nums; }
  .btn { justify-self: start; }
  .note { padding: 1rem; border: 1px solid var(--rl); border-radius: 2px; background: var(--sf); }
</style>""",
                ),
            ],
        )
    )

    # 26. Ghent — Leie Limestone Quarry Ledger ({@attach}, createAttachmentKey, fromAction, $bindable, {#snippet}/{@render})
    rows.append(
        _make_row(
            "v9_sk35_26_ghent_quarry_attachments_bindable",
            "Create a Svelte 5.60.2 + SvelteKit 3.5.2 architectural limestone block cutting ledger for Carrière de la Leie in Ghent. Build `#lib/attachments/quarry.ts` combining a `createAttachmentKey()` keyboard-shortcut card enhancer, a typed `Attachment<HTMLElement>` highlight pulse, and `fromAction()` adapting a legacy DOM click-outside action. Pair with a `$bindable()` kerf-allowance slider `#lib/components/KerfSlider.svelte` and `{#snippet}` cut-ticket rendering in linen-indigo OKLCH.",
            """- Use `Attachment`, `createAttachmentKey`, and `fromAction` from `svelte/attachments` in `#lib/attachments/quarry.ts`.
- Expose `$bindable(6)` kerf width (mm) from `KerfSlider.svelte` so the quarry ledger recomputes net usable ashlar depth reactively.
- Attach `fromAction(outsideClick, () => closeInspector)` and `{@attach ...}` directly in `+page.svelte` with zero leaked listeners.""",
            "Below is the Ghent limestone quarry ledger using `createAttachmentKey()`, `fromAction()`, `Attachment<T>`, `$bindable()`, and `{#snippet}`.",
            [
                (
                    "src/lib/attachments/quarry.ts",
                    "ts",
                    """import { createAttachmentKey, fromAction, type Attachment } from 'svelte/attachments';
import type { Action } from 'svelte/action';

const legacyClickOutside: Action<HTMLElement, () => void> = (node, onOutside) => {
  let handler = onOutside;
  const onDown = (ev: PointerEvent): void => {
    if (ev.target instanceof Node && !node.contains(ev.target)) {
      handler();
    }
  };
  document.addEventListener('pointerdown', onDown);
  return {
    update(next) {
      handler = next;
    },
    destroy() {
      document.removeEventListener('pointerdown', onDown);
    }
  };
};

export function onClickOutside(cb: () => void): Attachment<HTMLElement> {
  return fromAction(legacyClickOutside, () => cb);
}

export function hotkeySelectProps(key: string, onTrigger: () => void): Record<PropertyKey, unknown> {
  return {
    'data-hotkey': key,
    onclick: onTrigger,
    [createAttachmentKey()]: ((el: HTMLElement) => {
      const onKey = (ev: KeyboardEvent): void => {
        if (ev.altKey && ev.key.toLowerCase() === key.toLowerCase()) {
          ev.preventDefault();
          onTrigger();
          el.focus();
        }
      };
      window.addEventListener('keydown', onKey);
      return () => window.removeEventListener('keydown', onKey);
    }) satisfies Attachment<HTMLElement>
  };
}""",
                ),
                (
                    "src/lib/components/KerfSlider.svelte",
                    "svelte",
                    """<script lang="ts">
  interface Props {
    kerfMm?: number;
  }

  let { kerfMm = $bindable(6) }: Props = $props();
</script>

<label class="kerf">
  <span>Saw Kerf Allowance: <strong>{kerfMm} mm</strong></span>
  <input type="range" min="3" max="14" step="1" bind:value={kerfMm} />
</label>

<style>
  .kerf { display: grid; gap: 0.35rem; padding: 0.85rem 1rem; background: oklch(0.942 0.012 86); border: 1px solid oklch(0.81 0.018 84); border-radius: 2px; font: 600 0.78rem/1.2 'JetBrains Mono Variable', monospace; color: oklch(0.22 0.03 265); }
  strong { color: oklch(0.39 0.12 266); font-variant-numeric: tabular-nums; }
  input:focus-visible { outline: 2px solid oklch(0.39 0.12 266); outline-offset: 2px; }
</style>""",
                ),
                (
                    "src/routes/quarry/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import KerfSlider from '#lib/components/KerfSlider.svelte';
  import { hotkeySelectProps, onClickOutside } from '#lib/attachments/quarry.ts';

  interface StoneBlock {
    readonly ref: string;
    readonly bed: string;
    readonly grossDepthMm: number;
    readonly key: string;
  }

  const blocks: readonly StoneBlock[] = [
    { ref: 'LEI-201', bed: 'Tournai Blue-Grey', grossDepthMm: 420, key: '1' },
    { ref: 'LEI-209', bed: 'Ghent Crinoid', grossDepthMm: 360, key: '2' },
    { ref: 'LEI-214', bed: 'Flanders Ashlar', grossDepthMm: 510, key: '3' }
  ];

  let kerfMm = $state(6);
  let activeRef = $state<string | null>(blocks[0].ref);
  const activeBlock = $derived(blocks.find((b) => b.ref === activeRef) ?? null);
</script>

<main class="quarry">
  <header class="hdr">
    <p class="eyebrow">CARRIÈRE DE LA LEIE · GHENT</p>
    <h1>Limestone Block Cut-Ticket Desk</h1>
  </header>

  <KerfSlider bind:kerfMm />

  {#snippet blockTicket(block: StoneBlock)}
    <button
      type="button"
      class={['card', activeRef === block.ref && 'on']}
      {...hotkeySelectProps(block.key, () => (activeRef = block.ref))}
    >
      <span class="ref">{block.ref} (Alt+{block.key})</span>
      <strong>{block.bed}</strong>
      <span class="net">Net depth: {block.grossDepthMm - kerfMm * 2} mm</span>
    </button>
  {/snippet}

  <section class="grid" aria-label="Quarry stone blocks">
    {#each blocks as block (block.ref)}
      {@render blockTicket(block)}
    {/each}
  </section>

  {#if activeBlock}
    <aside class="panel" {@attach onClickOutside(() => (activeRef = null))}>
      <h2>Active Cut Ticket: {activeBlock.ref}</h2>
      <p>Bed: {activeBlock.bed} · Gross {activeBlock.grossDepthMm} mm · Net after dual saw kerf: {activeBlock.grossDepthMm - kerfMm * 2} mm.</p>
    </aside>
  {/if}
</main>

<style>
  :global(:root) {
    --bg: oklch(0.972 0.008 86);
    --sf: oklch(0.942 0.012 86);
    --ink: oklch(0.2 0.03 265);
    --ind: oklch(0.39 0.12 266);
    --rl: oklch(0.81 0.018 84);
  }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', system-ui, sans-serif; }
  .quarry { max-width: 60rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.3rem); display: grid; gap: 1.15rem; }
  .hdr { border-bottom: 1px solid var(--rl); padding-bottom: 0.9rem; }
  .eyebrow, .ref, .net { margin: 0; font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; color: var(--ind); font-variant-numeric: tabular-nums; }
  h1 { margin: 0.25rem 0 0; font-size: clamp(1.65rem, 3vw, 2.3rem); }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(15rem, 1fr)); gap: 0.85rem; }
  .card { display: grid; gap: 0.35rem; text-align: left; padding: 1rem; background: var(--sf); border: 1px solid var(--rl); border-radius: 2px; color: inherit; cursor: pointer; }
  .card.on { border-color: var(--ind); background: oklch(0.915 0.018 265); }
  .card:focus-visible { outline: 2px solid var(--ind); outline-offset: 2px; }
  .panel { background: var(--sf); border: 1px solid var(--ind); border-radius: 2px; padding: 1.1rem; display: grid; gap: 0.45rem; }
  h2 { margin: 0; font-size: 1.2rem; }
  .panel p { margin: 0; line-height: 1.5; }
</style>""",
                ),
            ],
        )
    )

    # 27. Osaka — Kansai Rolling-Stock Bogie Ultrasonic Audit (+layout.svelte LayoutProps + navigating + updated + asset + resolve; +page.svelte PageProps + beforeNavigate + afterNavigate + refreshAll + command)
    rows.append(
        _make_row(
            "v9_sk35_27_osaka_bogie_audit_shell",
            "Implement a multi-route SvelteKit 3.5.2 + Svelte 5.60.2 rolling-stock bogie ultrasonic axle audit workspace for Kansai Rail Workshops in Osaka. Build `src/routes/bogies/+layout.svelte` typed with `LayoutProps`, displaying `navigating` status, `updated.current` release notice, a schematic via `asset('diagrams/bogie-axle.svg')`, and links via `resolve('/bogies/[serial]', { serial })`. Build `src/routes/bogies/[serial]/+page.svelte` typed with `PageProps`, wiring `beforeNavigate` unsaved-note confirmation, `afterNavigate` scroll-top focus, `refreshAll()`, and a Valibot-validated `signOffAxle` `command`.",
            """- Wire `LayoutProps` in `src/routes/bogies/+layout.svelte` using `$app/state` (`navigating`, `updated`), `$app/paths` (`asset`, `resolve`), and `{@render children()}`.
- Wire `PageProps` in `src/routes/bogies/[serial]/+page.svelte` with `beforeNavigate`, `afterNavigate`, `refreshAll()`, and `signOffAxle` remote `command`.
- Keep all CSS calibrated in cool alabaster and vermilion OKLCH with `2px` radii and focus-visible rings.""",
            "Here is the multi-route Osaka bogie ultrasonic inspection shell with `LayoutProps`, `PageProps`, navigation lifecycle hooks, `$app/paths`, and a remote `command`.",
            [
                (
                    "src/routes/bogies/audit.remote.ts",
                    "ts",
                    """import * as v from 'valibot';
import { command } from '$app/server';

const SignOffSchema = v.object({
  serial: v.pipe(v.string(), v.regex(/^KNS-\\d{4}$/)),
  inspectorNote: v.pipe(v.string(), v.trim(), v.minLength(6))
});

export const signOffAxle = command(SignOffSchema, async ({ serial, inspectorNote }) => {
  return {
    serial,
    inspectorNote,
    signedAt: new Date().toISOString()
  };
});""",
                ),
                (
                    "src/routes/bogies/+layout.svelte",
                    "svelte",
                    """<script lang="ts">
  import { asset, resolve } from '$app/paths';
  import { navigating, page, updated } from '$app/state';
  import type { LayoutProps } from './$types';

  let { children }: LayoutProps = $props();
  const serials = ['KNS-5102', 'KNS-5108', 'KNS-5114'] as const;
</script>

<div class="shell">
  <aside class="rail">
    <p class="eyebrow">KANSAI RAIL WORKSHOPS · OSAKA</p>
    <img src={asset('diagrams/bogie-axle.svg')} alt="Bogie axle ultrasonic scan diagram" width="220" height="96" />
    <nav class="nav" aria-label="Bogie serials">
      {#each serials as serial (serial)}
        <a
          class={['item', page.params.serial === serial && 'on']}
          href={resolve('/bogies/[serial]', { serial })}
        >
          {serial}
        </a>
      {/each}
    </nav>
    {#if navigating.to}
      <p class="hint" role="status">Loading {navigating.to.url.pathname}…</p>
    {/if}
    {#if updated.current}
      <p class="update" role="status">New depot release available.</p>
    {/if}
  </aside>

  <main class="main">
    {@render children()}
  </main>
</div>

<style>
  :global(:root) {
    --bg: oklch(0.976 0.004 250);
    --sf: oklch(0.946 0.007 250);
    --ink: oklch(0.185 0.02 252);
    --verm: oklch(0.49 0.175 26);
    --rl: oklch(0.83 0.012 250);
  }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', system-ui, sans-serif; }
  .shell { max-width: 68rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.3rem); display: grid; grid-template-columns: minmax(0, 15.5rem) minmax(0, 1fr); gap: 1.4rem; align-items: start; }
  .rail { background: var(--sf); border: 1px solid var(--rl); border-radius: 2px; padding: 1rem; display: grid; gap: 0.85rem; }
  .eyebrow { margin: 0; font: 600 0.72rem/1.3 'JetBrains Mono Variable', monospace; color: var(--verm); }
  img { width: 100%; height: auto; display: block; border: 1px solid var(--rl); background: var(--bg); }
  .nav { display: grid; gap: 0.4rem; }
  .item { padding: 0.5rem 0.7rem; border: 1px solid var(--rl); border-radius: 2px; text-decoration: none; color: inherit; background: var(--bg); font: 600 0.8rem/1 'JetBrains Mono Variable', monospace; }
  .item.on { background: var(--verm); color: oklch(0.985 0.004 250); border-color: var(--verm); }
  .item:focus-visible { outline: 2px solid var(--verm); outline-offset: 2px; }
  .hint, .update { margin: 0; font: 500 0.76rem/1.3 'JetBrains Mono Variable', monospace; color: var(--verm); }
  .main { min-width: 0; }
  @media (max-width: 780px) { .shell { grid-template-columns: 1fr; } }
</style>""",
                ),
                (
                    "src/routes/bogies/[serial]/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import { afterNavigate, beforeNavigate, refreshAll } from '$app/navigation';
  import type { PageProps } from './$types';
  import { signOffAxle } from '../audit.remote.ts';

  let { params }: PageProps = $props();
  let note = $state('');
  let receipt = $state('');
  let dirty = $state(false);
  let busy = $state(false);

  beforeNavigate((nav: { shallow?: boolean; cancel: () => void }) => {
    if (!dirty || nav.shallow) return;
    if (!window.confirm('Leave before signing off ultrasonic inspection notes?')) {
      nav.cancel();
    }
  });

  afterNavigate(() => {
    note = '';
    dirty = false;
    receipt = '';
  });

  async function commitSignOff(): Promise<void> {
    busy = true;
    try {
      const res = await signOffAxle({ serial: params.serial, inspectorNote: note });
      dirty = false;
      receipt = `Signed ${res.serial} at ${res.signedAt}`;
      await refreshAll();
    } catch (err) {
      receipt = err instanceof Error ? err.message : 'Sign-off rejected.';
    } finally {
      busy = false;
    }
  }
</script>

<section class="audit">
  <header class="hdr">
    <h1>Bogie Serial {params.serial}</h1>
    <button type="button" class="ghost" onclick={() => refreshAll()}>Refresh Inspection</button>
  </header>

  <label class="field">
    <span>Ultrasonic Axle Findings</span>
    <textarea rows="4" bind:value={note} oninput={() => (dirty = true)} placeholder="Zero subsurface inclusions on journals A/B…"></textarea>
  </label>

  <div class="bar">
    <button type="button" class="btn" disabled={busy || note.trim().length < 6} onclick={commitSignOff}>
      {busy ? 'Signing…' : 'Sign Off Axle'}
    </button>
    {#if receipt}
      <p class="msg" role="status">{receipt}</p>
    {/if}
  </div>
</section>

<style>
  .audit { background: oklch(0.946 0.007 250); border: 1px solid oklch(0.83 0.012 250); border-radius: 2px; padding: 1.25rem; display: grid; gap: 1rem; }
  .hdr { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.75rem; }
  h1 { margin: 0; font-size: 1.55rem; font-family: 'JetBrains Mono Variable', monospace; }
  .field { display: grid; gap: 0.35rem; font-weight: 600; font-size: 0.86rem; }
  textarea { font: inherit; font-weight: 400; padding: 0.6rem; border: 1px solid oklch(0.83 0.012 250); border-radius: 2px; background: oklch(0.976 0.004 250); color: oklch(0.185 0.02 252); }
  .bar { display: flex; flex-wrap: wrap; gap: 0.85rem; align-items: center; }
  .btn, .ghost { border: 1px solid oklch(0.49 0.175 26); border-radius: 2px; padding: 0.52rem 0.9rem; font: 600 0.78rem/1 'JetBrains Mono Variable', monospace; cursor: pointer; }
  .btn { background: oklch(0.49 0.175 26); color: oklch(0.985 0.004 250); }
  .ghost { background: oklch(0.976 0.004 250); color: oklch(0.49 0.175 26); }
  textarea:focus-visible, button:focus-visible { outline: 2px solid oklch(0.49 0.175 26); outline-offset: 2px; }
  .msg { margin: 0; font: 500 0.8rem/1.3 'JetBrains Mono Variable', monospace; color: oklch(0.36 0.09 152); }
</style>""",
                ),
            ],
        )
    )

    # 28. Palermo — Conca d'Oro Cold-Press Citrus Export Registry (Full-stack showcase: package.json #lib/*, vite.config.ts adapter-vercel + preprocess, hooks.server.ts Handle+HandleFetch+HandleServerError, prerender + query.batch + form(.as+.enhance), <svelte:boundary>, $app/paths)
    rows.append(
        _make_row(
            "v9_sk35_28_palermo_citrus_fullstack",
            "Author a complete full-stack SvelteKit 3.5.2 + Svelte 5.60.2 + Valibot 1.6.0 cold-press blood-orange oil export registry for Consorzio Conca d'Oro in Palermo. Include `package.json` (`#lib/*`), `vite.config.ts` (`@sveltejs/adapter-vercel`, `vitePreprocess()`, `experimental.async`, `experimental.remoteFunctions`), `src/hooks.server.ts` (`Handle`, `HandleFetch`, `HandleServerError` from `@sveltejs/kit/hooks`), `src/routes/exports/citrus.remote.ts` (`prerender`, `query.batch`, `form` with single-flight refresh), and `src/routes/exports/+page.svelte` combining `<svelte:boundary>`, `field.as(...)`, `.enhance(...)`, `$app/paths` (`asset`, `resolve`), and a `tabular-nums` export table.",
            """- Wire the complete Dec 10, 2026 SvelteKit 3.5.2 stack end-to-end: `package.json` `#lib/*` imports, `vite.config.ts` with `defineConfig` from `vite-plus` and `sveltekit({ adapter, preprocess, compilerOptions, experimental })` from `@sveltejs/kit/vite`.
- Export `Handle`, `HandleFetch`, and `HandleServerError` (handling `kind === 'validation'`) from `src/hooks.server.ts`.
- Export `getOrchardOrigins` (`prerender`), `getLotCertificates` (`query.batch`), and `registerExportLot` (`form` with Valibot 1.6.0) from `citrus.remote.ts`.
- Render the export form and `<svelte:boundary>` certificate table in citrus-travertine OKLCH with `tabular-nums` and `2px` radii.""",
            "Below is the full-stack Palermo citrus export registry unifying SvelteKit 3.5.2 configuration, server hooks, remote functions (`prerender`, `query.batch`, `form`), and `<svelte:boundary>`.",
            [
                (
                    "package.json",
                    "json",
                    """{
  "name": "conca-doro-export-registry",
  "type": "module",
  "imports": {
    "#lib": "./src/lib/index.ts",
    "#lib/*": "./src/lib/*"
  },
  "scripts": {
    "dev": "vp dev",
    "build": "vp build",
    "check": "svelte-check --tsgo --tsconfig ./tsconfig.json"
  }
}""",
                ),
                (
                    "vite.config.ts",
                    "ts",
                    """import adapter from '@sveltejs/adapter-vercel';
import { sveltekit } from '@sveltejs/kit/vite';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vite-plus';

export default defineConfig({
  plugins: [
    sveltekit({
      adapter: adapter({ runtime: 'nodejs24.x' }),
      preprocess: vitePreprocess(),
      compilerOptions: { experimental: { async: true } },
      experimental: { remoteFunctions: true }
    })
  ]
});""",
                ),
                (
                    "src/hooks.server.ts",
                    "ts",
                    """import type { Handle, HandleFetch, HandleServerError } from '@sveltejs/kit/hooks';

export const handle: Handle = async ({ event, resolve }) => {
  const response = await resolve(event);
  response.headers.set('x-registry-origin', 'palermo-consorzio');
  return response;
};

export const handleFetch: HandleFetch = ({ request, fetch }) => {
  if (request.url.startsWith('https://customs.conca-doro.it/')) {
    const proxied = new Request(request, { headers: new Headers(request.headers) });
    proxied.headers.set('x-consortium-client', 'sveltekit-3.5');
    return fetch(proxied);
  }
  return fetch(request);
};

export const handleError: HandleServerError = ({ kind, issues, error }) => {
  if (kind === 'validation') {
    console.warn('Export schema rejected:', issues);
    return { status: 400, message: 'Invalid export lot declaration.' };
  }
  console.error('Export registry error:', error);
  return { message: 'Export registry temporarily unavailable.' };
};""",
                ),
                (
                    "src/routes/exports/citrus.remote.ts",
                    "ts",
                    """import * as v from 'valibot';
import { form, prerender, query } from '$app/server';

export interface ExportLot {
  readonly code: string;
  readonly orchard: string;
  readonly liters: number;
}

export interface PhytoCert {
  readonly code: string;
  readonly brix: number;
  readonly sealed: boolean;
}

const origins = ['Monreale', 'Bagheria', 'Misilmeri'] as const;

const lots: ExportLot[] = [
  { code: 'PLM-104', orchard: 'Monreale', liters: 420 },
  { code: 'PLM-109', orchard: 'Bagheria', liters: 315 }
];

const certs = new Map<string, PhytoCert>([
  ['PLM-104', { code: 'PLM-104', brix: 12.6, sealed: true }],
  ['PLM-109', { code: 'PLM-109', brix: 13.1, sealed: true }]
]);

const LotCodeSchema = v.pipe(v.string(), v.regex(/^PLM-\\d{3}$/));
const RegisterLotSchema = v.object({
  code: LotCodeSchema,
  orchard: v.picklist(origins),
  liters: v.pipe(v.number(), v.minValue(50), v.maxValue(5000))
});

export const getOrchardOrigins = prerender(async () => [...origins]);

export const listExportLots = query(async (): Promise<readonly ExportLot[]> => [...lots]);

export const getLotCertificate = query.batch(LotCodeSchema, async (codes) => {
  return (code) => certs.get(code) ?? { code, brix: 12.0, sealed: false };
});

export const registerExportLot = form(RegisterLotSchema, async ({ code, orchard, liters }) => {
  lots.unshift({ code, orchard, liters });
  certs.set(code, { code, brix: 12.8, sealed: true });
  void listExportLots().refresh();
  return { code };
});""",
                ),
                (
                    "src/routes/exports/+page.svelte",
                    "svelte",
                    """<script lang="ts">
  import { asset, resolve } from '$app/paths';
  import { getLotCertificate, getOrchardOrigins, listExportLots, registerExportLot } from './citrus.remote.ts';

  let statusNote = $state('');
</script>

<main class="consortium">
  <header class="hdr">
    <div class="brand">
      <img src={asset('seals/conca-doro.svg')} alt="Consorzio Conca d'Oro seal" width="44" height="44" />
      <div>
        <p class="eyebrow">CONSORZIO CONCA D'ORO · PALERMO</p>
        <h1>Cold-Press Citrus Export Registry</h1>
      </div>
    </div>
    <a class="link" href={resolve('/exports')}>Refresh Route</a>
  </header>

  {#snippet certRow(lot: { code: string; orchard: string; liters: number })}
    <tr>
      <td class="mono">{lot.code}</td>
      <td>{lot.orchard}</td>
      <td class="num">{lot.liters}</td>
      <td class="num">{(await getLotCertificate(lot.code)).brix.toFixed(1)}</td>
      <td class="mono">{(await getLotCertificate(lot.code)).sealed ? 'SEALED' : 'OPEN'}</td>
    </tr>
  {/snippet}

  <svelte:boundary>
    <form
      class="composer"
      {...registerExportLot.enhance(async (f: { submit: () => Promise<boolean>; element: HTMLFormElement; result?: { code?: string } }) => {
        statusNote = '';
        if (await f.submit()) {
          f.element.reset();
          statusNote = `Registered lot ${f.result?.code ?? ''}.`;
        } else {
          statusNote = 'Verify lot code (PLM-###) and volume.';
        }
      })}
    >
      <label class="field">
        <span>Lot Code</span>
        <input {...registerExportLot.fields.code.as('text')} placeholder="PLM-112" />
      </label>

      <label class="field">
        <span>Orchard Origin</span>
        <select {...registerExportLot.fields.orchard.as('select')}>
          {#each await getOrchardOrigins() as origin (origin)}
            <option value={origin}>{origin}</option>
          {/each}
        </select>
      </label>

      <label class="field">
        <span>Volume (L)</span>
        <input {...registerExportLot.fields.liters.as('number')} />
      </label>

      <button type="submit" class="btn" disabled={Boolean(registerExportLot.pending)}>Register Lot</button>
    </form>

    {#if statusNote}
      <p class="note" role="status">{statusNote}</p>
    {/if}

    <div class="sheet">
      <table class="tbl">
        <thead>
          <tr>
            <th scope="col">Lot</th>
            <th scope="col">Orchard</th>
            <th scope="col">Volume (L)</th>
            <th scope="col">Brix °</th>
            <th scope="col">Seal</th>
          </tr>
        </thead>
        <tbody>
          {#each await listExportLots() as lot (lot.code)}
            {@render certRow(lot)}
          {/each}
        </tbody>
      </table>
    </div>

    {#snippet pending()}
      <p class="note" role="status">Loading export registry and phytosanitary certificates…</p>
    {/snippet}
    {#snippet failed(err, reset)}
      <div class="alert" role="alert">
        <p>{err instanceof Error ? err.message : 'Unable to load export registry.'}</p>
        <button type="button" class="btn" onclick={reset}>Retry</button>
      </div>
    {/snippet}
  </svelte:boundary>
</main>

<style>
  :global(:root) {
    --bg: oklch(0.974 0.011 80);
    --sf: oklch(0.944 0.016 78);
    --ink: oklch(0.195 0.028 38);
    --citrus: oklch(0.49 0.165 36);
    --rl: oklch(0.82 0.02 74);
  }
  :global(body) { margin: 0; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', system-ui, sans-serif; }
  .consortium { max-width: 66rem; margin: 0 auto; padding: clamp(1.25rem, 3vw, 2.4rem); display: grid; gap: 1.15rem; }
  .hdr { display: flex; justify-content: space-between; align-items: end; flex-wrap: wrap; gap: 1rem; border-bottom: 1px solid var(--rl); padding-bottom: 0.9rem; }
  .brand { display: flex; align-items: center; gap: 0.85rem; }
  .eyebrow { margin: 0 0 0.2rem; font: 600 0.74rem/1.2 'JetBrains Mono Variable', monospace; letter-spacing: 0.09em; color: var(--citrus); }
  h1 { margin: 0; font-size: clamp(1.6rem, 3vw, 2.25rem); }
  .link { color: var(--citrus); text-decoration: none; font: 600 0.8rem/1 'JetBrains Mono Variable', monospace; }
  .composer { display: grid; grid-template-columns: repeat(auto-fit, minmax(11rem, 1fr)); gap: 0.8rem; align-items: end; background: var(--sf); border: 1px solid var(--rl); border-radius: 2px; padding: 1rem; }
  .field { display: grid; gap: 0.3rem; font-size: 0.82rem; font-weight: 600; }
  input, select { font: 500 0.88rem/1.2 'JetBrains Mono Variable', monospace; padding: 0.5rem 0.6rem; border: 1px solid var(--rl); border-radius: 2px; background: var(--bg); color: var(--ink); }
  .btn { border: 1px solid var(--citrus); border-radius: 2px; background: var(--citrus); color: oklch(0.985 0.005 80); padding: 0.56rem 0.9rem; font: 600 0.78rem/1 'JetBrains Mono Variable', monospace; cursor: pointer; }
  input:focus-visible, select:focus-visible, .btn:focus-visible, .link:focus-visible { outline: 2px solid var(--citrus); outline-offset: 2px; }
  .sheet { overflow-x: auto; background: var(--sf); border: 1px solid var(--rl); border-radius: 2px; }
  .tbl { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { padding: 0.72rem 0.9rem; border-bottom: 1px solid var(--rl); text-align: left; }
  th { font: 600 0.72rem/1.2 'JetBrains Mono Variable', monospace; text-transform: uppercase; color: var(--citrus); }
  .mono, .num { font-family: 'JetBrains Mono Variable', monospace; }
  .num { text-align: right; }
  .note, .alert { margin: 0; padding: 0.9rem 1rem; background: var(--sf); border: 1px solid var(--rl); border-radius: 2px; }
  .alert { border-color: var(--citrus); display: flex; justify-content: space-between; align-items: center; gap: 1rem; }
  .alert p { margin: 0; }
</style>""",
                ),
            ],
        )
    )

    return rows


def build_all_rows() -> list[dict[str, Any]]:
    return _part_1() + _part_2() + _part_3()


def extract_all_svelte_blocks(row: dict[str, Any]) -> list[tuple[str, str]]:
    """Extract every fenced `.svelte` block in assistant content (including `[code=matcher]` routes)."""
    out: list[tuple[str, str]] = []
    for m in row.get("messages") or []:
        if m.get("role") != "assistant":
            continue
        content = m.get("content") or ""
        for idx, match in enumerate(re.finditer(r"```svelte\n(.*?)```", content, re.S), start=1):
            body = match.group(1)
            lines = body.splitlines()
            first = lines[0].strip() if lines else ""
            pm = re.match(r"^<!--\s*([^\s>]+?\.svelte)\s*-->", first)
            if pm:
                rel = pm.group(1)
                code = "\n".join(lines[1:])
            else:
                rel = f"block_{idx}.svelte"
                code = body
            out.append((rel, code))
    return out


def check_css_and_poison(row: dict[str, Any]) -> list[str]:
    errs: list[str] = []
    rid = row["id"]
    hex_re = re.compile(r"#[0-9a-fA-F]{3,8}\b")
    style_re = re.compile(r"<style\b[^>]*>([\s\S]*?)</style>", re.I)
    radius_re = re.compile(r"border-radius\s*:\s*([^;}\n]+)", re.I)
    content = "\n".join(
        str(m.get("content") or "")
        for m in row.get("messages") or []
        if m.get("role") == "assistant"
    )
    if "backdrop-filter" in content:
        errs.append(f"{rid}:backdrop_filter")
    no_rm = re.sub(
        r"@media\s*\([^)]*prefers-reduced-motion[^)]*\)\s*\{(?:[^{}]*|\{[^{}]*\})*\}",
        "",
        content,
        flags=re.S,
    )
    if "!important" in no_rm:
        errs.append(f"{rid}:important_outside_rm")
    for rel, code in extract_all_svelte_blocks(row):
        if "<table" in code and "tabular-nums" not in code:
            errs.append(f"{rid}:{rel}:table_missing_tabular_nums")
        for sm in style_re.finditer(code):
            css = sm.group(1)
            hm = hex_re.search(css)
            if hm:
                errs.append(f"{rid}:{rel}:hex_in_style:{hm.group(0)}")
            for rm in radius_re.finditer(css):
                val = rm.group(1).strip()
                if re.search(r"0\.[2-9]\d*rem|[1-9]\d*(?:\.\d+)?rem|50%|999", val):
                    errs.append(f"{rid}:{rel}:radius_rem_or_pill:{val}")
                for px_s in re.findall(r"([0-9.]+)px", val):
                    if float(px_s) > 2.001:
                        errs.append(f"{rid}:{rel}:radius_gt_2px:{px_s}px")
    return errs


def verify_svelte_compiler(svelte_items: list[dict[str, Any]]) -> dict[str, Any]:
    """Compile 100% of extracted `.svelte` blocks using real Svelte 5.60.2 compiler."""
    in_p = Path("/tmp/v9_pack_sk35_gold_compile_in.json")
    out_p = Path("/tmp/v9_pack_sk35_gold_compile_out.json")
    in_p.write_text(json.dumps(svelte_items), encoding="utf-8")
    runner = f"""
import fs from 'node:fs';
import {{ compile }} from {json.dumps(str(COMPILER_JS))};
const items = JSON.parse(fs.readFileSync({json.dumps(str(in_p))}, 'utf8'));
const results = [];
let okCount = 0;
let warnTotal = 0;
let errTotal = 0;
for (const it of items) {{
  const opts = it.async
    ? {{ runes: true, filename: it.filename, experimental: {{ async: true }} }}
    : {{ runes: true, filename: it.filename }};
  try {{
    const res = compile(it.code, opts);
    const warnings = (res.warnings || []).map((w) => ({{ code: w.code, message: w.message }}));
    warnTotal += warnings.length;
    if (warnings.length === 0) okCount += 1;
    results.push({{ id: it.id, async: Boolean(it.async), ok: warnings.length === 0, error: null, warnings }});
  }} catch (err) {{
    errTotal += 1;
    results.push({{ id: it.id, async: Boolean(it.async), ok: false, error: `${{err?.code || 'ERR'}}: ${{err?.message || String(err)}}`, warnings: [] }});
  }}
}}
fs.writeFileSync({json.dumps(str(out_p))}, JSON.stringify({{ total: items.length, ok_count: okCount, error_count: errTotal, warning_count: warnTotal, results }}, null, 2));
"""
    cp = subprocess.run([NODE24, "--input-type=module", "-e", runner], capture_output=True, text=True, timeout=120)
    if cp.returncode != 0:
        raise RuntimeError(f"Compiler runner failed: {cp.stderr[-500:]}")
    rep = json.loads(out_p.read_text(encoding="utf-8"))
    in_p.unlink(missing_ok=True)
    out_p.unlink(missing_ok=True)
    return rep


def main() -> int:
    t0 = time.perf_counter()
    rows = build_all_rows()
    assert len(rows) == 28, f"Expected 28 rows, got {len(rows)}"
    print(f"[pack-sk35-gold] Built {len(rows)} SvelteKit 3.5.2 + Svelte 5.60.2 gold rows", flush=True)

    # 1. Policy & zero-poison CSS/HTML check
    policy_fails: list[tuple[str, list[str]]] = []
    css_fails: list[str] = []
    for r in rows:
        pv = check_v9_policy(r)
        if pv:
            policy_fails.append((r["id"], pv))
        css_fails.extend(check_css_and_poison(r))
    if policy_fails or css_fails:
        print("POLICY FAILS:", policy_fails, flush=True)
        print("CSS/POISON FAILS:", css_fails, flush=True)
        return 1
    print("[pack-sk35-gold] common.check_v9_policy & CSS/zero-poison: 28/28 clean", flush=True)

    # 2. Pairwise alpha-renamed 5-shingle Jaccard (< 0.50) + cluster_dedup_rows (clone_ratio == 1.0)
    sigs = [(r["id"], row_code_signature(r)) for r in rows]
    max_j = 0.0
    max_pair = ("", "")
    over_half: list[tuple[str, str, float]] = []
    for i in range(len(sigs)):
        for j in range(i + 1, len(sigs)):
            jac = shingle_jaccard(sigs[i][1], sigs[j][1])
            if jac > max_j:
                max_j = jac
                max_pair = (sigs[i][0], sigs[j][0])
            if jac >= 0.50:
                over_half.append((sigs[i][0], sigs[j][0], round(jac, 4)))
    dedup, dstats = cluster_dedup_rows(rows, threshold=0.50, max_per_cluster=1)
    print(
        f"[pack-sk35-gold] 5-shingle max_jaccard={max_j:.4f} ({max_pair[0]} vs {max_pair[1]}), dedup={dstats}",
        flush=True,
    )
    if over_half or len(dedup) != len(rows) or dstats.get("clone_ratio") != 1.0:
        print("JACCARD/DEDUP FAIL:", over_half, dstats, flush=True)
        return 1

    # 3. LeakageFirewall against canary_10 + arena_briefs_20 + arena_enterprise_20
    fw = LeakageFirewall(BENCHMARK_PATHS, n=6, benchmark_fail_threshold=0.50)
    leak_rep = fw.check_corpus(rows, check_intra_clones=True)
    print(
        f"[pack-sk35-gold] LeakageFirewall: passed={leak_rep['passed']} "
        f"leaks={len(leak_rep['leaks'])} entity_leaks={len(leak_rep['entity_leaks'])} clones={len(leak_rep['clones'])}",
        flush=True,
    )
    if not leak_rep["passed"]:
        print("LEAKAGE FAIL:", json.dumps(leak_rep, indent=2), flush=True)
        return 1

    # 4. Real Svelte 5.60.2 compiler check (0 errors AND 0 warnings across 100% of .svelte blocks)
    svelte_items: list[dict[str, Any]] = []
    for r in rows:
        blocks = extract_all_svelte_blocks(r)
        assert blocks, f"Row {r['id']} has 0 .svelte blocks"
        for rel, code in blocks:
            is_async = bool(re.search(r"(?:\{#each\s+await\b|\{\s*await\b|\(\s*await\b|\{@render\s+\w+\(\s*await\b)", code))
            svelte_items.append(
                {
                    "id": f"{r['id']}::{rel}",
                    "filename": Path(rel).name,
                    "code": code,
                    "async": is_async,
                }
            )
    comp_rep = verify_svelte_compiler(svelte_items)
    sync_n = sum(1 for x in svelte_items if not x["async"])
    async_n = sum(1 for x in svelte_items if x["async"])
    print(
        f"[pack-sk35-gold] Real Svelte 5.60.2 compiler: {comp_rep['ok_count']}/{comp_rep['total']} clean "
        f"(errors={comp_rep['error_count']}, warnings={comp_rep['warning_count']}, sync={sync_n}, async={async_n})",
        flush=True,
    )
    if comp_rep["error_count"] > 0 or comp_rep["warning_count"] > 0:
        for res in comp_rep["results"]:
            if not res["ok"]:
                print("  COMPILE BAD:", res["id"], res["error"], res["warnings"], flush=True)
        return 1

    # 5. Real @sveltejs/mcp svelte-autofixer across 100% of .svelte blocks
    af_in = Path("/tmp/v9_pack_sk35_gold_af_in.json")
    af_out = Path("/tmp/v9_pack_sk35_gold_af_out.json")
    af_in.write_text(json.dumps(svelte_items), encoding="utf-8")
    cp = subprocess.run(
        [NODE24, str(REPO_ROOT / "pipeline" / "v9" / "run_autofixer_batch.mjs"), str(af_in), str(af_out)],
        capture_output=True,
        text=True,
        timeout=180,
    )
    if cp.returncode != 0:
        print("AUTOFIXER ERR:", cp.stderr[-600:], flush=True)
        return 1
    af_rep = json.loads(af_out.read_text(encoding="utf-8"))
    af_in.unlink(missing_ok=True)
    af_out.unlink(missing_ok=True)
    bad_af = [x for x in af_rep.get("results", []) if x.get("issues_count", 0) > 0]
    sugg_af = [x for x in af_rep.get("results", []) if x.get("suggestions_count", 0) > 0]
    print(
        f"[pack-sk35-gold] @sveltejs/mcp svelte-autofixer: "
        f"{len(svelte_items) - len(bad_af)}/{len(svelte_items)} 0-issue clean "
        f"(fully_clean={af_rep.get('fully_clean_count')}/{len(svelte_items)})",
        flush=True,
    )
    if bad_af:
        for b in bad_af:
            print("  AF ISSUE:", b["id"], b["issues"], flush=True)
        return 1
    if sugg_af:
        for s in sugg_af[:10]:
            print("  AF SUGG:", s["id"], s["suggestions"], flush=True)

    # 6. Qwen3.8 encode_sft_example(..., require_nonempty_think=True)
    from vlm_trajectory_format import encode_sft_example, load_qwen38_processor, verify_chat_template_pin

    verify_chat_template_pin(PROC_DIR)
    proc = load_qwen38_processor(PROC_DIR)
    sup_counts: list[int] = []
    for r in rows:
        enc = encode_sft_example(proc, r, max_seq_len=16384, image_root=REPO_ROOT, require_nonempty_think=True)
        sup_counts.append(int(enc["supervised_token_count"]))
    print(
        f"[pack-sk35-gold] encode_sft_example (require_nonempty_think=True): 28/28 ok "
        f"(min={min(sup_counts)}, max={max(sup_counts)}, total={sum(sup_counts)} supervised tokens)",
        flush=True,
    )

    write_jsonl(OUT_PATH, rows)
    print(
        f"[pack-sk35-gold] CERTIFIED & WROTE {len(rows)} rows -> {OUT_PATH} in {time.perf_counter() - t0:.1f}s",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
