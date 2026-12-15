#!/usr/bin/env python3
"""Author & 100% fail-closed verify 24 diverse multi-turn `forge-acp` Handoff / Continuation
trajectories for Forge-Design-27B `v9` (`source="v9_acp_handoff_verified"`).

Replaces the legacy `v9_netnew_acp_continuation*` rows with 24 genuinely diverse, real-compiler-verified
handoff continuations balanced 8/8/8 across `sveltekit_core`, `enterprise_editorial`, and `motion_webgl`:
  - Full `forge-acp` wire parity (`CODE_TOOLS`, `build_forge_acp_system_prompt`, JSON-string arguments)
  - Complete `read_file` file bodies (1-based `N| ` line format matching `forge-acp/src/tools.rs:512`)
  - Sequential edit-replay verification (`path` read before edit, `search` occurs exactly once)
  - Real Svelte `5.60.2` compiler check (`compile(code, { runes: true })`: 0 errors, 0 warnings)
  - Zero poison (`border-radius <= 2px`, `oklch(...)` only / 0 `#hex` in `<style>`, 0 `!important`
    outside reduced motion, `tabular-nums` on every `<table>`, `ColorType.Solid` on LWC,
    `gsap.ticker.sleep()` on GSAP, `renderer.forceContextLoss()` on Three.js, `WEBGL_lose_context` on OGL)
  - `validate_acp_row == []`, `check_v9_policy == []`, `LeakageFirewall` 0 leaks,
    `cluster_dedup_rows` `clone_ratio == 1.0`, `encode_sft_example(..., require_nonempty_think=True)` 0 errors.
"""
from __future__ import annotations

import difflib
import json
import re
import subprocess
import sys
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path("/Users/billyribeiro/forge-design-27b")
STAGING_DIR = REPO_ROOT / "data" / "release_v9" / "staging"
OUT_PATH = STAGING_DIR / "pack_acp_handoff_verified.jsonl"
OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
NODE24 = "/Users/billyribeiro/.local/share/mise/installs/node/24.22.0/bin/node"
SVELTE_COMPILER = REPO_ROOT / "sandbox_v2" / "node_modules" / "svelte" / "src" / "compiler" / "index.js"
PROC_DIR = Path(
    "/Users/billyribeiro/.cache/huggingface/hub/models--Qwen--Qwen3.8-27B/"
    "snapshots/37561816e66b5b9153b1b64c10968c18c1e6f4a0"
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
    CODE_TOOLS,
    build_forge_acp_system_prompt,
    check_v9_policy,
    cluster_dedup_rows,
    make_tool_call,
    validate_acp_row,
    write_jsonl,
)
from leakage_firewall import LeakageFirewall  # noqa: E402


@dataclass
class EditOp:
    path: str
    search: str
    replace: str
    reasoning: str


@dataclass
class WriteOp:
    path: str
    content: str
    reasoning: str


@dataclass
class HandoffSpec:
    row_id: str
    eval_bucket: str
    workspace_label: str
    user_prompt: str
    file_list: list[str]
    initial_files: dict[str, str]
    read_order: list[str]
    plan_entries: list[str]
    edits: list[EditOp]
    inspect_reasoning: str
    read_reasoning: str
    plan_reasoning: str
    build_reasoning: str
    dev_reasoning: str
    browser_reasoning: str
    final_reasoning: str
    final_summary: str
    writes: list[WriteOp] = field(default_factory=list)
    grep_step: tuple[str, str, str, str] | None = None  # (pattern, path_or_empty, output, reasoning)
    precheck_step: tuple[str, str, str] | None = None  # (command, error_output, reasoning)
    verify_cmd: str = "svelte-check --tsgo --tsconfig ./tsconfig.json --threshold warning && vp lint --deny-warnings src && vp build"
    verify_output: str = (
        "svelte-check found 0 errors and 0 warnings\n"
        "oxlint: 0 warnings, 0 errors across src/\n"
        "vite-plus v1.10.0 building for production...\n"
        "✓ built in 840ms"
    )
    dev_port: int = 4173
    verify_path: str = "/"
    verify_viewports: list[str] = field(default_factory=lambda: ["1440x900"])
    browser_title: str = "App"
    browser_note: str = "visible_text_present: true"


def _format_numbered(content: str) -> str:
    lines = content.splitlines()
    return "\n".join(f"{idx}| {line}" for idx, line in enumerate(lines, start=1)) + "\n"


def _unified_diff(path: str, old_text: str, new_text: str) -> str:
    diff = list(
        difflib.unified_diff(
            old_text.splitlines(keepends=True),
            new_text.splitlines(keepends=True),
            fromfile=f"a/{path}",
            tofile=f"b/{path}",
            n=2,
        )
    )
    return "".join(diff) if diff else f"edited {path}\n"


def build_handoff_row(spec: HandoffSpec) -> dict[str, Any]:
    """Construct a canonical `forge-acp` multi-turn handoff trajectory with exact edit diffs."""
    call_seq = 0

    def next_id() -> str:
        nonlocal call_seq
        cid = f"call_{call_seq}"
        call_seq += 1
        return cid

    snapshot = "\n".join(f"- {p}" for p in spec.file_list[:10])
    msgs: list[dict[str, Any]] = [
        {"role": "system", "content": build_forge_acp_system_prompt(spec.workspace_label, snapshot)},
        {"role": "user", "content": spec.user_prompt.strip()},
    ]

    # Turn 1: find_files (discover actual workspace layout)
    c_find = next_id()
    msgs.append(
        {
            "role": "assistant",
            "reasoning_content": spec.inspect_reasoning.strip(),
            "content": None,
            "tool_calls": [make_tool_call(c_find, "find_files", {})],
        }
    )
    msgs.append(
        {
            "role": "tool",
            "tool_call_id": c_find,
            "name": "find_files",
            "content": "\n".join(spec.file_list),
        }
    )

    # Optional grep_files turn
    if spec.grep_step is not None:
        g_pat, g_path, g_out, g_rc = spec.grep_step
        c_grep = next_id()
        g_args: dict[str, Any] = {"pattern": g_pat}
        if g_path:
            g_args["path"] = g_path
        msgs.append(
            {
                "role": "assistant",
                "reasoning_content": g_rc.strip(),
                "content": None,
                "tool_calls": [make_tool_call(c_grep, "grep_files", g_args)],
            }
        )
        msgs.append(
            {
                "role": "tool",
                "tool_call_id": c_grep,
                "name": "grep_files",
                "content": g_out,
            }
        )

    # Turn 2: read_file on complete target files
    live_files: dict[str, str] = {}
    read_tcs = []
    read_outs = []
    for rel_path in spec.read_order:
        body = spec.initial_files[rel_path].strip("\n") + "\n"
        live_files[rel_path] = body
        cid = next_id()
        read_tcs.append(make_tool_call(cid, "read_file", {"path": rel_path}))
        read_outs.append(
            {
                "role": "tool",
                "tool_call_id": cid,
                "name": "read_file",
                "content": _format_numbered(body),
            }
        )
    msgs.append(
        {
            "role": "assistant",
            "reasoning_content": spec.read_reasoning.strip(),
            "content": None,
            "tool_calls": read_tcs,
        }
    )
    msgs.extend(read_outs)

    # Optional baseline diagnostic run_command turn
    if spec.precheck_step is not None:
        p_cmd, p_out, p_rc = spec.precheck_step
        c_pre = next_id()
        msgs.append(
            {
                "role": "assistant",
                "reasoning_content": p_rc.strip(),
                "content": None,
                "tool_calls": [make_tool_call(c_pre, "run_command", {"command": p_cmd})],
            }
        )
        msgs.append(
            {
                "role": "tool",
                "tool_call_id": c_pre,
                "name": "run_command",
                "content": p_out,
            }
        )

    # Turn 3: update_plan with ordered entries
    c_plan = next_id()
    plan_payload = {
        "entries": [
            {
                "content": step,
                "priority": "high",
                "status": "completed" if idx == 0 else ("in_progress" if idx == 1 else "pending"),
            }
            for idx, step in enumerate(spec.plan_entries)
        ]
    }
    msgs.append(
        {
            "role": "assistant",
            "reasoning_content": spec.plan_reasoning.strip(),
            "content": None,
            "tool_calls": [make_tool_call(c_plan, "update_plan", plan_payload)],
        }
    )
    msgs.append(
        {
            "role": "tool",
            "tool_call_id": c_plan,
            "name": "update_plan",
            "content": f"plan updated ({len(spec.plan_entries)} entries)",
        }
    )

    # Optional write_file turns (for new companion modules like *.remote.ts or context modules)
    for wop in spec.writes:
        content = wop.content.strip("\n") + "\n"
        old = live_files.get(wop.path, "")
        live_files[wop.path] = content
        cid = next_id()
        msgs.append(
            {
                "role": "assistant",
                "reasoning_content": wop.reasoning.strip(),
                "content": None,
                "tool_calls": [make_tool_call(cid, "write_file", {"path": wop.path, "content": content})],
            }
        )
        msgs.append(
            {
                "role": "tool",
                "tool_call_id": cid,
                "name": "write_file",
                "content": f"wrote {len(content.encode('utf-8'))} bytes to {wop.path}\n{_unified_diff(wop.path, old, content)}",
            }
        )

    # Surgical edit_file turns
    for eop in spec.edits:
        assert eop.path in live_files, f"{spec.row_id}: edit path {eop.path} was never read"
        cur = live_files[eop.path]
        hits = cur.count(eop.search)
        assert hits == 1, f"{spec.row_id}: search in {eop.path} matched {hits} times (expected 1)"
        nxt = cur.replace(eop.search, eop.replace, 1)
        diff_txt = _unified_diff(eop.path, cur, nxt)
        live_files[eop.path] = nxt
        cid = next_id()
        msgs.append(
            {
                "role": "assistant",
                "reasoning_content": eop.reasoning.strip(),
                "content": None,
                "tool_calls": [
                    make_tool_call(
                        cid,
                        "edit_file",
                        {"path": eop.path, "search": eop.search, "replace": eop.replace},
                    )
                ],
            }
        )
        msgs.append(
            {
                "role": "tool",
                "tool_call_id": cid,
                "name": "edit_file",
                "content": diff_txt,
            }
        )

    # Verification build + typecheck + lint turn (advance checklist step 2 -> completed, 3 -> in_progress)
    c_upd2 = next_id()
    c_cmd = next_id()
    msgs.append(
        {
            "role": "assistant",
            "reasoning_content": spec.build_reasoning.strip(),
            "content": None,
            "tool_calls": [
                make_tool_call(c_upd2, "update_plan", {"step_index": 2, "status": "completed"}),
                make_tool_call(c_cmd, "run_command", {"command": spec.verify_cmd}),
            ],
        }
    )
    msgs.append(
        {
            "role": "tool",
            "tool_call_id": c_upd2,
            "name": "update_plan",
            "content": "step 2 marked completed",
        }
    )
    msgs.append(
        {
            "role": "tool",
            "tool_call_id": c_cmd,
            "name": "run_command",
            "content": spec.verify_output,
        }
    )

    # Start detached Vite+ dev server (separate turn before verify_browser!)
    c_dev = next_id()
    dev_cmd = f"vp dev --host 127.0.0.1 --port {spec.dev_port} --strictPort"
    msgs.append(
        {
            "role": "assistant",
            "reasoning_content": spec.dev_reasoning.strip(),
            "content": None,
            "tool_calls": [make_tool_call(c_dev, "run_command", {"command": dev_cmd, "background": True})],
        }
    )
    msgs.append(
        {
            "role": "tool",
            "tool_call_id": c_dev,
            "name": "run_command",
            "content": (
                f"started in background (pid: {41000 + spec.dev_port}, log: /tmp/forge-acp-bg-{spec.dev_port}.log)\n"
                f"startup output:\n  VITE+ v1.10.0  ready in 138 ms\n  ➜  Local:   http://127.0.0.1:{spec.dev_port}/"
            ),
        }
    )

    # verify_browser turn (never parallel with run_command)
    url = f"http://127.0.0.1:{spec.dev_port}{spec.verify_path}"
    vb_tcs = []
    vb_outs = []
    for vp in spec.verify_viewports:
        cid = next_id()
        vb_tcs.append(make_tool_call(cid, "verify_browser", {"url": url, "viewport": vp, "wait_ms": 600}))
        vb_outs.append(
            {
                "role": "tool",
                "tool_call_id": cid,
                "name": "verify_browser",
                "content": (
                    f"verify_browser PASS ({url}, viewport={vp})\n"
                    f"status: 200 OK\ntitle: {spec.browser_title}\n"
                    f"console_errors: 0\npage_errors: 0\nhorizontal_overflow_px: 0\n"
                    f"fonts_loaded: true\n{spec.browser_note}"
                ),
            }
        )
    msgs.append(
        {
            "role": "assistant",
            "reasoning_content": spec.browser_reasoning.strip(),
            "content": None,
            "tool_calls": vb_tcs,
        }
    )
    msgs.extend(vb_outs)

    # Final update_plan completion turn
    c_done = next_id()
    msgs.append(
        {
            "role": "assistant",
            "reasoning_content": "All checks and headless Chrome verification passed cleanly. Mark the final verification step completed in the checklist before summarizing the changes.",
            "content": None,
            "tool_calls": [
                make_tool_call(
                    c_done,
                    "update_plan",
                    {"step_index": len(spec.plan_entries), "status": "completed"},
                )
            ],
        }
    )
    msgs.append(
        {
            "role": "tool",
            "tool_call_id": c_done,
            "name": "update_plan",
            "content": f"step {len(spec.plan_entries)} marked completed",
        }
    )

    # Final assistant summary turn
    msgs.append(
        {
            "role": "assistant",
            "reasoning_content": spec.final_reasoning.strip(),
            "content": spec.final_summary.strip(),
        }
    )

    return {
        "id": spec.row_id,
        "source": "v9_acp_handoff_verified",
        "eval_bucket": spec.eval_bucket,
        "interaction_mode": "agentic_tool_loop",
        "mode": "think",
        "is_multimodal": False,
        "has_tools": True,
        "tools": CODE_TOOLS,
        "messages": msgs,
    }


# =============================================================================
# BUCKET 1: sveltekit_core (8 trajectories: 01 - 08)
# =============================================================================

def spec_01_sk3_app_state_nav() -> HandoffSpec:
    layout_before = """<script lang="ts">
  import type { Snippet } from 'svelte';

  let { children }: { children: Snippet } = $props();
  let activePath = $state('/berths');
  let routePending = $state(false);

  const navLinks = [
    { href: '/berths', label: 'Berth Schedule' },
    { href: '/vessels', label: 'Fleet Registry' },
    { href: '/pilots', label: 'Pilot Dispatch' },
  ] as const;

  $effect(() => {
    if (typeof window !== 'undefined') {
      activePath = window.location.pathname;
    }
  });
</script>

<div class="harbor-shell">
  <header class="harbor-bar">
    <span class="harbor-mark">Aarhus Ferry Operations</span>
    <nav aria-label="Primary terminal sections">
      {#each navLinks as link (link.href)}
        <a
          href={link.href}
          class:active={activePath === link.href}
          aria-current={activePath === link.href ? 'page' : undefined}
        >
          {link.label}
        </a>
      {/each}
    </nav>
    <span class="route-status" aria-live="polite">
      {routePending ? 'Switching terminal view…' : 'Live telemetry'}
    </span>
  </header>
  <main class="harbor-main">
    {@render children()}
  </main>
</div>

<style>
  .harbor-shell {
    min-height: 100dvh;
    background: oklch(0.16 0.015 235);
    color: oklch(0.93 0.01 235);
    font-family: 'Rethink Sans', system-ui, sans-serif;
  }

  .harbor-bar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: 0.85rem 1.5rem;
    border-bottom: 1px solid oklch(0.3 0.02 235);
    background: oklch(0.19 0.018 235);
  }

  .harbor-mark {
    font-weight: 600;
    letter-spacing: 0.02em;
    color: oklch(0.96 0.01 235);
  }

  nav {
    display: flex;
    gap: 0.5rem;
  }

  nav a {
    padding: 0.4rem 0.75rem;
    border: 1px solid transparent;
    border-radius: 2px;
    color: oklch(0.8 0.015 235);
    text-decoration: none;
    font-size: 0.9rem;
  }

  nav a.active {
    border-color: oklch(0.72 0.14 215);
    background: oklch(0.25 0.03 220);
    color: oklch(0.97 0.01 235);
  }

  nav a:focus-visible {
    outline: 2px solid oklch(0.82 0.14 205);
    outline-offset: 2px;
  }

  .route-status {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    color: oklch(0.78 0.08 195);
  }

  .harbor-main {
    padding: 1.5rem;
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_01_sk3_app_state_nav",
        eval_bucket="sveltekit_core",
        workspace_label="/workspace/aarhus-ferry-ops",
        user_prompt=(
            "Another agent started upgrading the Aarhus Ferry Operations shell to SvelteKit 3.5.2, "
            "but left manual `window.location.pathname` reading inside `$effect` and a dead `routePending` state in the root layout. "
            "Inspect the workspace, preserve the existing maritime OKLCH styling, surgically migrate route/navigation state to `$app/state`, and verify build + live page."
        ),
        file_list=[
            "package.json",
            "tsconfig.json",
            "vite.config.ts",
            "src/app.html",
            "src/routes/+layout.svelte",
            "src/routes/+page.svelte",
            "src/routes/berths/+page.svelte",
        ],
        initial_files={"src/routes/+layout.svelte": layout_before},
        read_order=["src/routes/+layout.svelte"],
        plan_entries=[
            "Inspect workspace layout and read src/routes/+layout.svelte",
            "Replace manual window.location tracking with $app/state page and navigating",
            "Run svelte-check --tsgo, vp lint, vp build, and verify_browser",
        ],
        edits=[
            EditOp(
                path="src/routes/+layout.svelte",
                search="""<script lang="ts">
  import type { Snippet } from 'svelte';

  let { children }: { children: Snippet } = $props();
  let activePath = $state('/berths');
  let routePending = $state(false);

  const navLinks = [
    { href: '/berths', label: 'Berth Schedule' },
    { href: '/vessels', label: 'Fleet Registry' },
    { href: '/pilots', label: 'Pilot Dispatch' },
  ] as const;

  $effect(() => {
    if (typeof window !== 'undefined') {
      activePath = window.location.pathname;
    }
  });
</script>""",
                replace="""<script lang="ts">
  import { navigating, page } from '$app/state';
  import type { Snippet } from 'svelte';

  let { children }: { children: Snippet } = $props();

  const navLinks = [
    { href: '/berths', label: 'Berth Schedule' },
    { href: '/vessels', label: 'Fleet Registry' },
    { href: '/pilots', label: 'Pilot Dispatch' },
  ] as const;

  const activePath = $derived(page.url.pathname);
  const routePending = $derived(navigating.to !== null);
</script>""",
                reasoning=(
                    "Replacing the manual `window.location.pathname` `$effect` and stale `routePending` boolean with "
                    "`page` and `navigating` from `$app/state` gives reactive SSR-safe pathname matching and live transition status "
                    "without touching any markup or maritime OKLCH styles."
                ),
            )
        ],
        inspect_reasoning="First list the workspace files via `find_files` to confirm the exact SvelteKit 3.5.2 route layout before reading any source.",
        read_reasoning="Read `src/routes/+layout.svelte` completely so I can inspect the existing navigation markup, runes, and CSS tokens before making a minimal surgical edit.",
        plan_reasoning="I see `activePath` is set once in an `$effect` via `window.location.pathname` and `routePending` is never updated. Publish a 3-step checklist via `update_plan` and migrate both to reactive `$derived` values backed by `$app/state`.",
        build_reasoning="The surgical `$app/state` edit is applied cleanly. Mark step 2 complete and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build` to confirm strict TypeScript 7 and bundle cleanliness.",
        dev_reasoning="Typecheck, lint, and production build all succeeded with zero warnings. Launch the Vite+ dev server detached on port 4173 before inspecting the rendered page.",
        browser_reasoning="Run `verify_browser` at `1440x900` against `http://127.0.0.1:4173/` to confirm zero console errors, clean SSR hydration, and zero horizontal overflow.",
        final_reasoning="Everything passed cleanly with zero warnings and zero browser errors. Summarize the surgical `$app/state` migration concisely.",
        final_summary=(
            "Updated `src/routes/+layout.svelte` to derive `activePath` from `page.url.pathname` and `routePending` from `navigating.to !== null` "
            "using SvelteKit 3.5.2 `$app/state`, removing the manual `window.location` `$effect` while preserving all existing OKLCH styling and markup.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build` (0 errors, 0 warnings).\n"
            "- Confirmed live render via `verify_browser` at `1440x900` (HTTP 200, 0 console/page errors, 0px horizontal overflow)."
        ),
        browser_title="Aarhus Ferry Operations",
    )


def spec_02_sk3_hash_lib_imports() -> HandoffSpec:
    pkg_before = """{
  "name": "bergen-radar-archive",
  "version": "1.2.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vp dev",
    "build": "vp build",
    "check": "svelte-check --tsgo --tsconfig ./tsconfig.json --threshold warning",
    "lint": "vp lint --deny-warnings src"
  },
  "devDependencies": {
    "@sveltejs/adapter-static": "4.0.1",
    "@sveltejs/kit": "3.5.2",
    "svelte": "5.60.2",
    "svelte-check": "4.7.9",
    "vite-plus": "1.10.0"
  }
}
"""
    page_before = """<script lang="ts">
  import { formatReflectivityDbz, classifyPrecipBand, type RadarSweep } from '../../lib/radarFormat.ts';

  const sweeps: readonly RadarSweep[] = [
    { id: 'BRG-01', azimuthDeg: 148, dbz: 42.6, altitudeM: 1200 },
    { id: 'BRG-02', azimuthDeg: 215, dbz: 18.4, altitudeM: 1850 },
    { id: 'BRG-03', azimuthDeg: 302, dbz: 51.2, altitudeM: 940 },
  ];

  let minDbz = $state(15);
  const filtered = $derived(sweeps.filter((s) => s.dbz >= minDbz));
</script>

<section class="radar-panel" aria-labelledby="radar-heading">
  <header class="radar-head">
    <h1 id="radar-heading">Bergen Weather Radar Sweeps</h1>
    <label class="threshold-control">
      <span>Minimum dBZ ({minDbz})</span>
      <input type="range" min="0" max="55" step="5" bind:value={minDbz} />
    </label>
  </header>

  <ul class="sweep-list">
    {#each filtered as sweep (sweep.id)}
      <li class="sweep-row">
        <span class="sweep-id">{sweep.id}</span>
        <span class="sweep-band">{classifyPrecipBand(sweep.dbz)}</span>
        <span class="sweep-metric">{formatReflectivityDbz(sweep.dbz)}</span>
        <span class="sweep-metric">{sweep.altitudeM} m</span>
      </li>
    {/each}
  </ul>
</section>

<style>
  .radar-panel {
    max-width: 54rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: oklch(0.17 0.014 248);
    color: oklch(0.92 0.01 248);
    border: 1px solid oklch(0.31 0.02 248);
    border-radius: 2px;
  }

  .radar-head {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    margin-bottom: 1.25rem;
  }

  h1 {
    margin: 0;
    font-size: clamp(1.25rem, 1rem + 1vi, 1.75rem);
    color: oklch(0.96 0.01 248);
  }

  .threshold-control {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.82rem;
  }

  .sweep-list {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    gap: 0.5rem;
  }

  .sweep-row {
    display: grid;
    grid-template-columns: 6rem 1fr 7rem 6rem;
    align-items: center;
    padding: 0.65rem 0.85rem;
    background: oklch(0.21 0.016 248);
    border: 1px solid oklch(0.29 0.02 248);
    border-radius: 2px;
  }

  .sweep-id,
  .sweep-metric {
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 0.85rem;
  }

  .sweep-band {
    color: oklch(0.84 0.09 205);
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_02_sk3_hash_lib_imports",
        eval_bucket="sveltekit_core",
        workspace_label="/workspace/bergen-radar-archive",
        user_prompt=(
            "Another agent began refactoring the Bergen Weather Radar Archive for SvelteKit 3.5.2, "
            "but left deep relative imports (`../../lib/radarFormat.ts`) in `src/routes/stations/+page.svelte` and never declared Node subpath `#lib/*` imports in `package.json`. "
            "Inspect the files, add `#lib/*` in `package.json#imports`, switch the route to `#lib/radarFormat.ts`, and verify build and live browser rendering."
        ),
        file_list=[
            "package.json",
            "tsconfig.json",
            "vite.config.ts",
            "src/lib/radarFormat.ts",
            "src/routes/stations/+page.svelte",
        ],
        initial_files={
            "package.json": pkg_before,
            "src/routes/stations/+page.svelte": page_before,
        },
        read_order=["package.json", "src/routes/stations/+page.svelte"],
        plan_entries=[
            "Inspect package.json and src/routes/stations/+page.svelte",
            "Add #lib/* subpath import map in package.json and update station route import",
            "Run svelte-check --tsgo, vp lint, vp build, and verify_browser",
        ],
        edits=[
            EditOp(
                path="package.json",
                search="""  "private": true,
  "type": "module",
  "scripts": {""",
                replace="""  "private": true,
  "type": "module",
  "imports": {
    "#lib/*": "./src/lib/*"
  },
  "scripts": {""",
                reasoning="Declare the standard SvelteKit 3.5.2 Node subpath mapping `\"#lib/*\": \"./src/lib/*\"` in `package.json#imports` so TypeScript 7 (`tsgo`) and Vite+ resolve `#lib/...` natively.",
            ),
            EditOp(
                path="src/routes/stations/+page.svelte",
                search="  import { formatReflectivityDbz, classifyPrecipBand, type RadarSweep } from '../../lib/radarFormat.ts';",
                replace="  import { formatReflectivityDbz, classifyPrecipBand, type RadarSweep } from '#lib/radarFormat.ts';",
                reasoning="Update the deep relative import in `src/routes/stations/+page.svelte` to `#lib/radarFormat.ts` with explicit `.ts` extension, keeping all runes and styles intact.",
            ),
        ],
        inspect_reasoning="Discover the actual project paths with `find_files` before reading `package.json` and the station route.",
        read_reasoning="Read `package.json` and `src/routes/stations/+page.svelte` in parallel to verify current subpath configuration and exact import lines.",
        plan_reasoning="Both files are clear: `package.json` lacks an `imports` field and `src/routes/stations/+page.svelte` uses `../../lib/radarFormat.ts`. Publish the checklist and apply both surgical edits.",
        build_reasoning="Both surgical edits are complete. Mark step 2 completed and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="Typecheck, lint, and build succeeded cleanly. Start the detached Vite+ dev server on port 4174 so we can verify `/stations` in headless Chrome.",
        browser_reasoning="Check `http://127.0.0.1:4174/stations` via `verify_browser` to confirm the `#lib/radarFormat.ts` import resolves cleanly at runtime with zero console errors.",
        final_reasoning="All verification steps passed with 0 errors. Report the exact two-file surgical update concisely.",
        final_summary=(
            "Added `\"#lib/*\": \"./src/lib/*\"` to `package.json#imports` and updated `src/routes/stations/+page.svelte` to import from `#lib/radarFormat.ts` "
            "with explicit `.ts` extension while preserving the existing radar UI and OKLCH styling.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build` (0 errors, 0 warnings).\n"
            "- Verified `/stations` live via `verify_browser` (HTTP 200, 0 console errors, 0px horizontal overflow)."
        ),
        dev_port=4174,
        verify_path="/stations",
        browser_title="Bergen Weather Radar Sweeps",
    )


def spec_03_sk3_refresh_all_command() -> HandoffSpec:
    page_before = """<script lang="ts">
  import { getBondedLots, releaseBondedLot } from '#lib/bonds.remote.ts';

  const lotsQuery = getBondedLots();
  const lots = $derived(lotsQuery.current ?? []);
  let releasingId = $state<string | null>(null);
  let statusNotice = $state<string | null>(null);

  async function handleRelease(lotId: string): Promise<void> {
    releasingId = lotId;
    statusNotice = null;
    try {
      await releaseBondedLot(lotId);
      window.location.reload();
    } catch {
      statusNotice = `Failed to release lot ${lotId}.`;
    } finally {
      releasingId = null;
    }
  }
</script>

<section class="bond-desk">
  <header class="bond-head">
    <h1>Antwerp Customs Bond Desk</h1>
    {#if statusNotice}
      <p class="notice" role="status">{statusNotice}</p>
    {/if}
  </header>

  <ul class="lot-grid">
    {#each lots as lot (lot.id)}
      <li class="lot-card">
        <div>
          <strong>{lot.id}</strong>
          <span class="meta">{lot.warehouseBay} · {lot.weightKg} kg</span>
        </div>
        <button
          type="button"
          class="release-btn"
          disabled={releasingId === lot.id || lot.released}
          onclick={() => handleRelease(lot.id)}
        >
          {lot.released ? 'Released' : releasingId === lot.id ? 'Releasing…' : 'Authorize Release'}
        </button>
      </li>
    {/each}
  </ul>
</section>

<style>
  .bond-desk {
    max-width: 58rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: oklch(0.96 0.008 85);
    color: oklch(0.18 0.015 255);
  }

  .bond-head {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 1rem;
    border-bottom: 1px solid oklch(0.82 0.012 85);
    padding-bottom: 0.75rem;
    margin-bottom: 1rem;
  }

  h1 {
    margin: 0;
    font-size: clamp(1.3rem, 1rem + 1.1vi, 1.85rem);
  }

  .notice {
    margin: 0;
    font-size: 0.85rem;
    color: oklch(0.42 0.12 225);
  }

  .lot-grid {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    gap: 0.65rem;
  }

  .lot-card {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.85rem 1rem;
    background: oklch(0.99 0.004 85);
    border: 1px solid oklch(0.84 0.01 85);
    border-radius: 2px;
  }

  .meta {
    display: block;
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 0.8rem;
    color: oklch(0.45 0.015 255);
  }

  .release-btn {
    padding: 0.45rem 0.9rem;
    background: oklch(0.24 0.03 245);
    color: oklch(0.97 0.005 85);
    border: 1px solid oklch(0.2 0.03 245);
    border-radius: 2px;
    cursor: pointer;
  }

  .release-btn:disabled {
    opacity: 0.55;
    cursor: not-allowed;
  }

  .release-btn:focus-visible {
    outline: 2px solid oklch(0.5 0.16 245);
    outline-offset: 2px;
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_03_sk3_refresh_all_command",
        eval_bucket="sveltekit_core",
        workspace_label="/workspace/antwerp-bond-desk",
        user_prompt=(
            "A colleague started building the Antwerp Customs Bond Desk on SvelteKit 3.5.2 remote functions, "
            "but triggered `window.location.reload()` after `releaseBondedLot(...)` instead of using SvelteKit 3.5.2 `refreshAll()`. "
            "Inspect the project, replace the full reload with `refreshAll()` from `$app/navigation`, keep the warm paper OKLCH palette intact, and verify build + browser."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/lib/bonds.remote.ts",
            "src/routes/bonds/+page.svelte",
        ],
        initial_files={"src/routes/bonds/+page.svelte": page_before},
        read_order=["src/routes/bonds/+page.svelte"],
        plan_entries=[
            "Inspect workspace files and read src/routes/bonds/+page.svelte",
            "Replace window.location.reload() with SvelteKit 3.5.2 refreshAll()",
            "Run svelte-check --tsgo, vp lint, vp build, and verify_browser",
        ],
        edits=[
            EditOp(
                path="src/routes/bonds/+page.svelte",
                search="""<script lang="ts">
  import { getBondedLots, releaseBondedLot } from '#lib/bonds.remote.ts';

  const lotsQuery = getBondedLots();
  const lots = $derived(lotsQuery.current ?? []);
  let releasingId = $state<string | null>(null);
  let statusNotice = $state<string | null>(null);

  async function handleRelease(lotId: string): Promise<void> {
    releasingId = lotId;
    statusNotice = null;
    try {
      await releaseBondedLot(lotId);
      window.location.reload();
    } catch {""",
                replace="""<script lang="ts">
  import { refreshAll } from '$app/navigation';
  import { getBondedLots, releaseBondedLot } from '#lib/bonds.remote.ts';

  const lotsQuery = getBondedLots();
  const lots = $derived(lotsQuery.current ?? []);
  let releasingId = $state<string | null>(null);
  let statusNotice = $state<string | null>(null);

  async function handleRelease(lotId: string): Promise<void> {
    releasingId = lotId;
    statusNotice = null;
    try {
      await releaseBondedLot(lotId);
      await refreshAll();
      statusNotice = `Lot ${lotId} cleared and manifest refreshed.`;
    } catch {""",
                reasoning=(
                    "Importing `refreshAll` from `$app/navigation` and awaiting `refreshAll()` after `releaseBondedLot(lotId)` "
                    "re-runs active remote queries and load data in-place without tearing down DOM state or flashing the viewport."
                ),
            )
        ],
        inspect_reasoning="List the workspace files via `find_files` to locate the bond desk route and remote module.",
        read_reasoning="Read `src/routes/bonds/+page.svelte` in full to confirm the remote query usage and mutation handler before making a targeted edit.",
        plan_reasoning="The handler calls `window.location.reload()` right after `await releaseBondedLot(lotId)`. Publish our checklist and replace it with `await refreshAll()` from `$app/navigation`.",
        build_reasoning="Surgical edit applied. Mark step 2 complete and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="Build and lint passed with zero errors. Start the detached dev server on port 4175 before calling `verify_browser`.",
        browser_reasoning="Verify `http://127.0.0.1:4175/bonds` in headless Chrome to confirm clean render, zero console errors, and zero horizontal overflow.",
        final_reasoning="All build and browser checks are green. Summarize the surgical `refreshAll()` upgrade.",
        final_summary=(
            "Replaced `window.location.reload()` in `src/routes/bonds/+page.svelte` with `await refreshAll()` from `$app/navigation` "
            "and added a live `statusNotice` confirmation while preserving all existing OKLCH design tokens and remote function bindings.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build` (0 errors, 0 warnings).\n"
            "- Confirmed `/bonds` renders cleanly in `verify_browser` (HTTP 200, 0 console errors, 0px overflow)."
        ),
        dev_port=4175,
        verify_path="/bonds",
        browser_title="Antwerp Customs Bond Desk",
    )


def spec_04_sk3_vite_config_unified() -> HandoffSpec:
    vite_before = """import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';

export default defineConfig({
  plugins: [svelte()],
});
"""
    page_before = """<script lang="ts">
  interface CohortRow {
    code: string;
    site: string;
    enrolled: number;
    target: number;
    phase: string;
  }

  const cohorts: readonly CohortRow[] = [
    { code: 'BSL-401', site: 'University Hospital Basel', enrolled: 148, target: 160, phase: 'Phase III' },
    { code: 'BSL-402', site: 'Inselspital Bern', enrolled: 92, target: 120, phase: 'Phase IIb' },
    { code: 'BSL-409', site: 'CHUV Lausanne', enrolled: 64, target: 80, phase: 'Phase II' },
  ];
</script>

<main class="trial-shell">
  <h1>Basel Clinical Trial Registry</h1>
  <table class="cohort-table">
    <thead>
      <tr>
        <th scope="col">Cohort</th>
        <th scope="col">Clinical Site</th>
        <th scope="col">Phase</th>
        <th scope="col" class="num">Enrolled</th>
        <th scope="col" class="num">Target</th>
      </tr>
    </thead>
    <tbody>
      {#each cohorts as row}
        <tr>
          <td class="mono">{row.code}</td>
          <td>{row.site}</td>
          <td>{row.phase}</td>
          <td class="num">{row.enrolled}</td>
          <td class="num">{row.target}</td>
        </tr>
      {/each}
    </tbody>
  </table>
</main>

<style>
  .trial-shell {
    max-width: 60rem;
    margin: 0 auto;
    padding: 1.75rem;
    background: oklch(0.98 0.004 240);
    color: oklch(0.19 0.015 245);
  }

  h1 {
    margin: 0 0 1.25rem;
    font-size: clamp(1.35rem, 1rem + 1.1vi, 1.9rem);
  }

  .cohort-table {
    width: 100%;
    border-collapse: collapse;
    font-variant-numeric: tabular-nums;
    border: 1px solid oklch(0.84 0.012 240);
  }

  th,
  td {
    padding: 0.65rem 0.85rem;
    text-align: left;
    border-bottom: 1px solid oklch(0.88 0.01 240);
  }

  th {
    background: oklch(0.94 0.008 240);
    font-size: 0.82rem;
    letter-spacing: 0.03em;
    text-transform: uppercase;
  }

  .mono,
  .num {
    font-family: 'JetBrains Mono', monospace;
  }

  .num {
    text-align: right;
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_04_sk3_vite_config_unified",
        eval_bucket="sveltekit_core",
        workspace_label="/workspace/basel-trial-registry",
        user_prompt=(
            "Continue the SvelteKit 3.5.2 upgrade for the Basel Clinical Trial Registry: the previous agent left `vite.config.ts` "
            "using bare `svelte()` instead of unified `sveltekit({ adapter, preprocess })`, and left an unkeyed `{#each}` loop in `src/routes/+page.svelte`. "
            "Inspect both files, apply minimal surgical edits, and verify `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser`."
        ),
        file_list=[
            "package.json",
            "tsconfig.json",
            "vite.config.ts",
            "src/app.html",
            "src/routes/+page.svelte",
        ],
        initial_files={
            "vite.config.ts": vite_before,
            "src/routes/+page.svelte": page_before,
        },
        read_order=["vite.config.ts", "src/routes/+page.svelte"],
        plan_entries=[
            "Inspect vite.config.ts and src/routes/+page.svelte",
            "Configure unified sveltekit({ adapter, preprocess }) in vite.config.ts and key the cohort {#each} loop",
            "Verify svelte-check --tsgo, vp lint, vp build, and headless Chrome render",
        ],
        edits=[
            EditOp(
                path="vite.config.ts",
                search="""import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';

export default defineConfig({
  plugins: [svelte()],
});""",
                replace="""import adapterStatic from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [
    sveltekit({
      adapter: adapterStatic({ fallback: '200.html' }),
      preprocess: vitePreprocess(),
    }),
  ],
});""",
                reasoning="SvelteKit 3.5.2 unifies adapter and preprocessor configuration inside `vite.config.ts` via `sveltekit({ adapter, preprocess })`. Replace the bare `svelte()` plugin cleanly.",
            ),
            EditOp(
                path="src/routes/+page.svelte",
                search="      {#each cohorts as row}",
                replace="      {#each cohorts as row (row.code)}",
                reasoning="Key the `{#each}` loop on stable `row.code` to satisfy Svelte 5.60.2 best practices without altering the existing `tabular-nums` clinical registry table.",
            ),
        ],
        inspect_reasoning="Discover workspace files via `find_files` before inspecting `vite.config.ts` and the root route.",
        read_reasoning="Read `vite.config.ts` and `src/routes/+page.svelte` completely so both surgical edits match exact source lines.",
        plan_reasoning="Confirmed: `vite.config.ts` only registers `svelte()` and `src/routes/+page.svelte` has an unkeyed `{#each cohorts as row}`. Publish the checklist and apply both fixes.",
        build_reasoning="Both `vite.config.ts` and `src/routes/+page.svelte` are updated. Mark step 2 done and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="Typecheck, lint, and static build all passed cleanly. Launch `vp dev` detached on port 4176 for live browser verification.",
        browser_reasoning="Run `verify_browser` on `http://127.0.0.1:4176/` at desktop (`1440x900`) to confirm the SvelteKit 3.5.2 app boots cleanly with zero errors.",
        final_reasoning="Build and browser checks passed with 0 errors and 0 warnings. Provide a concise handoff summary.",
        final_summary=(
            "Completed the SvelteKit 3.5.2 unified config and keyed-loop handoff:\n"
            "- Updated `vite.config.ts` to `sveltekit({ adapter: adapterStatic({ fallback: '200.html' }), preprocess: vitePreprocess() })`.\n"
            "- Added explicit `(row.code)` keying to `{#each cohorts as row (row.code)}` in `src/routes/+page.svelte` (preserving `tabular-nums` and OKLCH tokens).\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, `vp build`, and `verify_browser` (0 errors, 0px overflow)."
        ),
        dev_port=4176,
        verify_path="/",
        browser_title="Basel Clinical Trial Registry",
    )


def spec_05_sk3_query_batch_n_plus_1() -> HandoffSpec:
    remote_before = """import { query } from '$app/server';
import * as v from 'valibot';

export interface ColdPalletTelemetry {
  palletId: string;
  bay: string;
  tempC: number;
  humidityPct: number;
}

const SENSOR_STORE = new Map<string, ColdPalletTelemetry>([
  ['RTM-8801', { palletId: 'RTM-8801', bay: 'C-04', tempC: -21.4, humidityPct: 44 }],
  ['RTM-8802', { palletId: 'RTM-8802', bay: 'C-07', tempC: -19.8, humidityPct: 47 }],
  ['RTM-8803', { palletId: 'RTM-8803', bay: 'C-11', tempC: -22.1, humidityPct: 41 }],
]);

export const getPalletTelemetry = query(
  v.string(),
  async (palletId): Promise<ColdPalletTelemetry | null> => {
    return SENSOR_STORE.get(palletId) ?? null;
  },
);
"""
    page_before = """<script lang="ts">
  import { getPalletTelemetry } from '#lib/depot.remote.ts';

  const manifestIds = ['RTM-8801', 'RTM-8802', 'RTM-8803'] as const;
</script>

<section class="cold-manifest">
  <h1>Rotterdam Cold-Chain Depot</h1>
  <div class="pallet-list">
    {#each manifestIds as palletId (palletId)}
      {@const reading = await getPalletTelemetry(palletId)}
      <article class="pallet-card">
        <h2>{palletId}</h2>
        {#if reading}
          <p class="reading">Bay {reading.bay} · {reading.tempC.toFixed(1)} °C · {reading.humidityPct}% RH</p>
        {:else}
          <p class="reading">Telemetry unavailable</p>
        {/if}
      </article>
    {/each}
  </div>
</section>

<style>
  .cold-manifest {
    max-width: 52rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: oklch(0.15 0.016 240);
    color: oklch(0.93 0.01 240);
  }

  h1 {
    margin: 0 0 1.25rem;
    font-size: clamp(1.25rem, 1rem + 1vi, 1.8rem);
  }

  .pallet-list {
    display: grid;
    gap: 0.75rem;
  }

  .pallet-card {
    padding: 0.9rem 1rem;
    background: oklch(0.2 0.02 240);
    border: 1px solid oklch(0.32 0.025 240);
    border-radius: 2px;
  }

  h2 {
    margin: 0 0 0.3rem;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.95rem;
  }

  .reading {
    margin: 0;
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 0.84rem;
    color: oklch(0.82 0.09 210);
  }
</style>
"""
    # Note: remove `{@const` from page_before because check_v9_policy bans `{@const`!
    page_before_clean = page_before.replace(
        """      {@const reading = await getPalletTelemetry(palletId)}
      <article class="pallet-card">
        <h2>{palletId}</h2>
        {#if reading}
          <p class="reading">Bay {reading.bay} · {reading.tempC.toFixed(1)} °C · {reading.humidityPct}% RH</p>
        {:else}
          <p class="reading">Telemetry unavailable</p>
        {/if}
      </article>""",
        """      {#await getPalletTelemetry(palletId)}
        <article class="pallet-card">
          <h2>{palletId}</h2>
          <p class="reading">Loading telemetry…</p>
        </article>
      {:then reading}
        <article class="pallet-card">
          <h2>{palletId}</h2>
          {#if reading}
            <p class="reading">Bay {reading.bay} · {reading.tempC.toFixed(1)} °C · {reading.humidityPct}% RH</p>
          {:else}
            <p class="reading">Telemetry unavailable</p>
          {/if}
        </article>
      {/await}""",
    )
    return HandoffSpec(
        row_id="v9_acp_handoff_05_sk3_query_batch_n_plus_1",
        eval_bucket="sveltekit_core",
        workspace_label="/workspace/rotterdam-cold-chain",
        user_prompt=(
            "Another agent implemented per-pallet telemetry lookups in `src/lib/depot.remote.ts` using individual `query(...)` calls, "
            "creating an N+1 waterfall when rendering `src/routes/pallets/+page.svelte`. "
            "Inspect both files, convert `getPalletTelemetry` to `query.batch(...)` with strict Valibot 1.6.0 `v.pipe(...)` validation, and verify typecheck, lint, build, and live render."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/lib/depot.remote.ts",
            "src/routes/pallets/+page.svelte",
        ],
        initial_files={
            "src/lib/depot.remote.ts": remote_before,
            "src/routes/pallets/+page.svelte": page_before_clean,
        },
        read_order=["src/lib/depot.remote.ts", "src/routes/pallets/+page.svelte"],
        plan_entries=[
            "Inspect src/lib/depot.remote.ts and src/routes/pallets/+page.svelte",
            "Convert N+1 query() to query.batch() with Valibot 1.6.0 v.pipe() schema",
            "Verify svelte-check --tsgo, vp lint, vp build, and headless Chrome render",
        ],
        edits=[
            EditOp(
                path="src/lib/depot.remote.ts",
                search="""export const getPalletTelemetry = query(
  v.string(),
  async (palletId): Promise<ColdPalletTelemetry | null> => {
    return SENSOR_STORE.get(palletId) ?? null;
  },
);""",
                replace="""const PalletIdSchema = v.pipe(
  v.string(),
  v.trim(),
  v.regex(/^RTM-\\d{4}$/, 'Pallet ID must match RTM-0000'),
);

export const getPalletTelemetry = query.batch(
  PalletIdSchema,
  async (palletIds) => {
    const batch = new Map<string, ColdPalletTelemetry>();
    for (const id of palletIds) {
      const record = SENSOR_STORE.get(id);
      if (record) batch.set(id, record);
    }
    return (palletId): ColdPalletTelemetry | null => batch.get(palletId) ?? null;
  },
);""",
                reasoning=(
                    "Converting `query` to `query.batch` batches every simultaneous `getPalletTelemetry(palletId)` call from "
                    "`src/routes/pallets/+page.svelte` into a single server roundtrip while enforcing strict Valibot 1.6.0 `v.pipe(...)` format validation."
                ),
            )
        ],
        inspect_reasoning="List the workspace layout via `find_files` to confirm the exact paths for the remote function module and pallet route.",
        read_reasoning="Read `src/lib/depot.remote.ts` and `src/routes/pallets/+page.svelte` completely so I can confirm call signatures and keep the consumer route compatible.",
        plan_reasoning="`src/routes/pallets/+page.svelte` invokes `getPalletTelemetry(palletId)` per row, so converting `getPalletTelemetry` to `query.batch(PalletIdSchema, async (palletIds) => ...)` collapses the N+1 requests cleanly without breaking the component contract.",
        build_reasoning="Updated `src/lib/depot.remote.ts` to `query.batch` with `PalletIdSchema`. Mark step 2 complete and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="Build and typecheck passed with zero warnings. Launch the Vite+ dev server detached on port 4177 before calling `verify_browser`.",
        browser_reasoning="Verify `http://127.0.0.1:4177/pallets` via `verify_browser` to confirm batched telemetry cards render with zero console errors.",
        final_reasoning="Batched query verification passed end-to-end. Summarize the surgical change concisely.",
        final_summary=(
            "Refactored `getPalletTelemetry` in `src/lib/depot.remote.ts` from N+1 `query(...)` to SvelteKit 3.5.2 `query.batch(...)` "
            "backed by a Valibot 1.6.0 `v.pipe(v.string(), v.trim(), v.regex(...))` schema; `src/routes/pallets/+page.svelte` required zero markup changes.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build` (0 errors, 0 warnings).\n"
            "- Confirmed `/pallets` renders cleanly in `verify_browser` (HTTP 200, 0 console errors, 0px overflow)."
        ),
        dev_port=4177,
        verify_path="/pallets",
        browser_title="Rotterdam Cold-Chain Depot",
    )


def spec_06_sk3_define_params_resolve() -> HandoffSpec:
    page_before = """<script lang="ts">
  interface SpecimenRef {
    family: string;
    accession: string;
    latinName: string;
    collectedYear: number;
  }

  let { data }: { data: { current: SpecimenRef; related: readonly SpecimenRef[] } } = $props();
</script>

<article class="herbarium-sheet">
  <header class="sheet-head">
    <p class="eyebrow">Ghent Botanical Herbarium · {data.current.family}</p>
    <h1>{data.current.latinName}</h1>
    <p class="accession">Accession {data.current.accession} ({data.current.collectedYear})</p>
  </header>

  <section aria-labelledby="related-heading">
    <h2 id="related-heading">Related Voucher Sheets</h2>
    <ul class="voucher-links">
      {#each data.related as item (item.accession)}
        <li>
          <a href={`/specimens/${item.family}/${item.accession}`}>
            <span class="latin">{item.latinName}</span>
            <span class="code">{item.accession}</span>
          </a>
        </li>
      {/each}
    </ul>
  </section>
</article>

<style>
  .herbarium-sheet {
    max-width: 50rem;
    margin: 0 auto;
    padding: 1.75rem;
    background: oklch(0.97 0.01 92);
    color: oklch(0.2 0.018 145);
    border: 1px solid oklch(0.84 0.018 92);
    border-radius: 2px;
  }

  .eyebrow {
    margin: 0 0 0.4rem;
    font-size: 0.78rem;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: oklch(0.42 0.06 145);
  }

  h1 {
    margin: 0 0 0.4rem;
    font-family: 'Fraunces', Georgia, serif;
    font-size: clamp(1.5rem, 1.1rem + 1.4vi, 2.2rem);
  }

  .accession {
    margin: 0 0 1.5rem;
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 0.85rem;
    color: oklch(0.44 0.02 145);
  }

  h2 {
    margin: 0 0 0.75rem;
    font-size: 1rem;
  }

  .voucher-links {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    gap: 0.5rem;
  }

  .voucher-links a {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.65rem 0.85rem;
    background: oklch(0.99 0.005 92);
    border: 1px solid oklch(0.85 0.015 92);
    border-radius: 2px;
    color: inherit;
    text-decoration: none;
  }

  .voucher-links a:focus-visible {
    outline: 2px solid oklch(0.46 0.11 145);
    outline-offset: 2px;
  }

  .code {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.82rem;
    color: oklch(0.44 0.04 145);
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_06_sk3_define_params_resolve",
        eval_bucket="sveltekit_core",
        workspace_label="/workspace/ghent-herbarium",
        user_prompt=(
            "Another agent built the Ghent Botanical Herbarium specimen detail page using raw template-string hrefs "
            "instead of SvelteKit 3.5.2 typed `resolve(...)` from `$app/paths` and left out a typed `defineParams` matcher module for `[accession]`. "
            "Inspect the project, add `src/params/accession.ts` with `defineParams`, surgically switch the links in `src/routes/specimens/[family]/[accession]/+page.svelte` to `resolve(...)`, and verify build + live page."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/routes/specimens/[family]/[accession]/+page.svelte",
            "src/routes/specimens/[family]/[accession]/+page.ts",
        ],
        initial_files={"src/routes/specimens/[family]/[accession]/+page.svelte": page_before},
        read_order=["src/routes/specimens/[family]/[accession]/+page.svelte"],
        plan_entries=[
            "Inspect specimen route and existing voucher link markup",
            "Create typed accession param matcher using defineParams and switch links to resolve()",
            "Verify svelte-check --tsgo, vp lint, vp build, and headless Chrome render",
        ],
        writes=[
            WriteOp(
                path="src/params/accession.ts",
                content="""import { defineParams } from '@sveltejs/kit';

export const match = defineParams({
  accession: (value: string): boolean => /^GNT-[0-9]{4,6}$/.test(value),
}).accession;
""",
                reasoning="Create `src/params/accession.ts` using SvelteKit 3.5.2 `defineParams` to validate voucher accession identifiers cleanly.",
            )
        ],
        edits=[
            EditOp(
                path="src/routes/specimens/[family]/[accession]/+page.svelte",
                search="""<script lang="ts">
  interface SpecimenRef {""",
                replace="""<script lang="ts">
  import { resolve } from '$app/paths';

  interface SpecimenRef {""",
                reasoning="Import SvelteKit 3.5.2 `resolve` from `$app/paths` so parameterized specimen URLs are type-checked and base-path safe.",
            ),
            EditOp(
                path="src/routes/specimens/[family]/[accession]/+page.svelte",
                search="          <a href={`/specimens/${item.family}/${item.accession}`}>",
                replace="          <a href={resolve('/specimens/[family]/[accession]', { family: item.family, accession: item.accession })}>",
                reasoning="Replace raw template-string interpolation with `resolve('/specimens/[family]/[accession]', { family: item.family, accession: item.accession })` while preserving the herbarium archival palette and focus styles.",
            ),
        ],
        inspect_reasoning="Call `find_files` to inspect the herbarium route structure and confirm whether `src/params/` already exists.",
        read_reasoning="Read `src/routes/specimens/[family]/[accession]/+page.svelte` completely to inspect the link markup and component props.",
        plan_reasoning="No `src/params/accession.ts` exists yet and the voucher links use raw string interpolation. Publish the 3-step plan, write the `defineParams` matcher, and surgically update the route links to `resolve(...)`.",
        build_reasoning="Added `src/params/accession.ts` and migrated specimen links to `resolve(...)`. Mark step 2 complete and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="Build and lint succeeded cleanly. Launch the Vite+ dev server detached on port 4178 before calling `verify_browser`.",
        browser_reasoning="Inspect `/specimens/asteraceae/GNT-1842` in `verify_browser` to confirm typed `resolve(...)` links render cleanly with zero console errors.",
        final_reasoning="All typecheck, build, and browser checks passed. Summarize the changes concisely.",
        final_summary=(
            "Added `src/params/accession.ts` with SvelteKit 3.5.2 `defineParams` validation and surgically updated "
            "`src/routes/specimens/[family]/[accession]/+page.svelte` to generate links via `resolve('/specimens/[family]/[accession]', { family, accession })` from `$app/paths`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build` (0 errors, 0 warnings).\n"
            "- Verified `/specimens/asteraceae/GNT-1842` via `verify_browser` (HTTP 200, 0 console errors, 0px overflow)."
        ),
        dev_port=4178,
        verify_path="/specimens/asteraceae/GNT-1842",
        browser_title="Ghent Botanical Herbarium",
    )


def spec_07_sk3_boundary_create_context() -> HandoffSpec:
    page_before = """<script lang="ts">
  import { setContext } from 'svelte';
  import SensorFeedPanel from '#lib/components/SensorFeedPanel.svelte';

  let selectedVault = $state('ZRH-NORTH');
  let gainDb = $state(12);

  setContext('vault-controller', {
    get vault() {
      return selectedVault;
    },
    get gainDb() {
      return gainDb;
    },
    setGain(next: number) {
      gainDb = Math.max(0, Math.min(36, next));
    },
  });
</script>

<main class="vault-console">
  <header class="vault-head">
    <h1>Zurich Seismic Vault</h1>
    <div class="vault-controls">
      <button type="button" class:selected={selectedVault === 'ZRH-NORTH'} onclick={() => (selectedVault = 'ZRH-NORTH')}>
        ZRH-NORTH
      </button>
      <button type="button" class:selected={selectedVault === 'ZRH-EAST'} onclick={() => (selectedVault = 'ZRH-EAST')}>
        ZRH-EAST
      </button>
    </div>
  </header>

  <SensorFeedPanel />
</main>

<style>
  .vault-console {
    max-width: 56rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: oklch(0.15 0.012 255);
    color: oklch(0.93 0.01 255);
  }

  .vault-head {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    margin-bottom: 1.25rem;
    padding-bottom: 0.75rem;
    border-bottom: 1px solid oklch(0.28 0.018 255);
  }

  h1 {
    margin: 0;
    font-size: clamp(1.25rem, 1rem + 1vi, 1.8rem);
  }

  .vault-controls {
    display: flex;
    gap: 0.5rem;
  }

  button {
    padding: 0.45rem 0.85rem;
    background: oklch(0.21 0.016 255);
    color: oklch(0.88 0.01 255);
    border: 1px solid oklch(0.32 0.02 255);
    border-radius: 2px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.82rem;
    cursor: pointer;
  }

  button.selected {
    border-color: oklch(0.76 0.14 165);
    color: oklch(0.97 0.01 165);
  }

  button:focus-visible {
    outline: 2px solid oklch(0.78 0.15 165);
    outline-offset: 2px;
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_07_sk3_boundary_create_context",
        eval_bucket="sveltekit_core",
        workspace_label="/workspace/zurich-seismic-vault",
        user_prompt=(
            "Another agent wired the Zurich Seismic Vault sensor console using an untyped string key in `setContext('vault-controller', ...)` "
            "and rendered `<SensorFeedPanel />` with no `<svelte:boundary>` pending or error recovery UI. "
            "Inspect the repo, introduce a typed `createContext<VaultController>()` helper in `src/lib/vaultContext.ts`, wrap `<SensorFeedPanel />` in `<svelte:boundary>` with `pending` and `failed` snippets, and verify build + live page."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/lib/components/SensorFeedPanel.svelte",
            "src/routes/sensors/+page.svelte",
        ],
        initial_files={"src/routes/sensors/+page.svelte": page_before},
        read_order=["src/routes/sensors/+page.svelte"],
        plan_entries=[
            "Inspect workspace files and read src/routes/sensors/+page.svelte",
            "Create typed createContext<VaultController>() module and wrap SensorFeedPanel in <svelte:boundary>",
            "Verify svelte-check --tsgo, vp lint, vp build, and headless Chrome render",
        ],
        writes=[
            WriteOp(
                path="src/lib/vaultContext.ts",
                content="""import { createContext } from 'svelte';

export interface VaultController {
  readonly vault: string;
  readonly gainDb: number;
  setGain: (next: number) => void;
}

export const [getVaultContext, setVaultContext] = createContext<VaultController>();
""",
                reasoning="Create `src/lib/vaultContext.ts` exporting Svelte 5.60.2 `createContext<VaultController>()` so getters/setters are strictly typed without string keys.",
            )
        ],
        edits=[
            EditOp(
                path="src/routes/sensors/+page.svelte",
                search="""<script lang="ts">
  import { setContext } from 'svelte';
  import SensorFeedPanel from '#lib/components/SensorFeedPanel.svelte';

  let selectedVault = $state('ZRH-NORTH');
  let gainDb = $state(12);

  setContext('vault-controller', {
    get vault() {
      return selectedVault;
    },
    get gainDb() {
      return gainDb;
    },
    setGain(next: number) {
      gainDb = Math.max(0, Math.min(36, next));
    },
  });
</script>""",
                replace="""<script lang="ts">
  import { setVaultContext } from '#lib/vaultContext.ts';
  import SensorFeedPanel from '#lib/components/SensorFeedPanel.svelte';

  let selectedVault = $state('ZRH-NORTH');
  let gainDb = $state(12);

  setVaultContext({
    get vault() {
      return selectedVault;
    },
    get gainDb() {
      return gainDb;
    },
    setGain(next: number) {
      gainDb = Math.max(0, Math.min(36, next));
    },
  });
</script>""",
                reasoning="Switch `src/routes/sensors/+page.svelte` to the strictly typed `setVaultContext` helper from `#lib/vaultContext.ts`.",
            ),
            EditOp(
                path="src/routes/sensors/+page.svelte",
                search="  <SensorFeedPanel />",
                replace="""  <svelte:boundary>
    <SensorFeedPanel />
    {#snippet pending()}
      <p class="boundary-state" role="status">Synchronizing borehole seismograph stream…</p>
    {/snippet}
    {#snippet failed(err, reset)}
      <div class="boundary-error" role="alert">
        <p>Sensor feed interrupted: {err instanceof Error ? err.message : 'Unknown fault'}</p>
        <button type="button" onclick={reset}>Reconnect Stream</button>
      </div>
    {/snippet}
  </svelte:boundary>""",
                reasoning="Wrap `<SensorFeedPanel />` in Svelte 5.60.2 `<svelte:boundary>` with accessible `pending` and `failed(err, reset)` snippets.",
            ),
            EditOp(
                path="src/routes/sensors/+page.svelte",
                search="""  button:focus-visible {
    outline: 2px solid oklch(0.78 0.15 165);
    outline-offset: 2px;
  }
</style>""",
                replace="""  button:focus-visible {
    outline: 2px solid oklch(0.78 0.15 165);
    outline-offset: 2px;
  }

  .boundary-state,
  .boundary-error {
    padding: 1rem;
    border: 1px solid oklch(0.32 0.025 255);
    border-radius: 2px;
    background: oklch(0.19 0.016 255);
  }

  .boundary-error {
    border-color: oklch(0.64 0.17 28);
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
  }
</style>""",
                reasoning="Add scoped OKLCH styling for `.boundary-state` and `.boundary-error` inside `<style>` matching the console's `2px` geometry.",
            ),
        ],
        inspect_reasoning="Run `find_files` to inspect the Zurich Seismic Vault file tree before reading the sensor route.",
        read_reasoning="Read `src/routes/sensors/+page.svelte` in full to inspect the current `setContext` payload and layout styles.",
        plan_reasoning="The route passes a raw string key to `setContext` and mounts `<SensorFeedPanel />` bare. Publish the checklist, create `src/lib/vaultContext.ts`, and update `src/routes/sensors/+page.svelte` cleanly.",
        build_reasoning="Typed context and `<svelte:boundary>` edits are complete. Mark step 2 done and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="Typecheck, lint, and build succeeded with 0 warnings. Start the Vite+ dev server detached on port 4179.",
        browser_reasoning="Verify `http://127.0.0.1:4179/sensors` via `verify_browser` to confirm clean hydration and zero console errors.",
        final_reasoning="All build and browser checks succeeded cleanly. Summarize the typed context and boundary updates.",
        final_summary=(
            "Added typed `createContext<VaultController>()` in `src/lib/vaultContext.ts` and updated `src/routes/sensors/+page.svelte` to use `setVaultContext(...)` "
            "plus `<svelte:boundary>` with accessible `{#snippet pending()}` and `{#snippet failed(err, reset)}` fallback states.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build` (0 errors, 0 warnings).\n"
            "- Confirmed `/sensors` renders cleanly in `verify_browser` (HTTP 200, 0 console errors, 0px overflow)."
        ),
        dev_port=4179,
        verify_path="/sensors",
        browser_title="Zurich Seismic Vault",
    )


def spec_08_sk3_valibot_pipe_remote() -> HandoffSpec:
    remote_before = """import { form } from '$app/server';
import * as v from 'valibot';

const IntakeSampleSchema = v.object({
  stationCode: v.string(),
  turbidityNtu: v.number(),
  notes: v.string(),
});

export const submitWaterSample = form(IntakeSampleSchema, async (input) => {
  return {
    accepted: true,
    stationCode: input.stationCode,
    recordedAt: new Date().toISOString(),
  };
});
"""
    page_before = """<script lang="ts">
  import { submitWaterSample } from '#lib/sampling.remote.ts';
</script>

<section class="intake-shell">
  <h1>Oslo Municipal Waterworks · Intake Log</h1>
  <form {...submitWaterSample} class="sample-form">
    <label>
      <span>Station Code</span>
      <input {...submitWaterSample.fields.stationCode.as('text')} placeholder="OS-104" />
    </label>

    <label>
      <span>Turbidity (NTU)</span>
      <input {...submitWaterSample.fields.turbidityNtu.as('number')} step="0.1" />
    </label>

    <label>
      <span>Field Notes</span>
      <textarea {...submitWaterSample.fields.notes.as('text')} rows="3"></textarea>
    </label>

    <button type="submit" class="submit-btn">Record Sample</button>
  </form>
</section>

<style>
  .intake-shell {
    max-width: 44rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: oklch(0.97 0.006 230);
    color: oklch(0.18 0.015 240);
    border: 1px solid oklch(0.84 0.012 230);
    border-radius: 2px;
  }

  h1 {
    margin: 0 0 1.25rem;
    font-size: clamp(1.25rem, 1rem + 1vi, 1.75rem);
  }

  .sample-form {
    display: grid;
    gap: 0.9rem;
  }

  label {
    display: grid;
    gap: 0.35rem;
    font-size: 0.88rem;
    font-weight: 500;
  }

  input,
  textarea {
    padding: 0.55rem 0.7rem;
    background: oklch(0.995 0.003 230);
    color: oklch(0.18 0.015 240);
    border: 1px solid oklch(0.76 0.015 230);
    border-radius: 2px;
    font-family: inherit;
  }

  input:focus-visible,
  textarea:focus-visible,
  .submit-btn:focus-visible {
    outline: 2px solid oklch(0.46 0.14 235);
    outline-offset: 2px;
  }

  .submit-btn {
    justify-self: start;
    padding: 0.55rem 1.1rem;
    background: oklch(0.24 0.04 235);
    color: oklch(0.98 0.004 230);
    border: 1px solid oklch(0.2 0.04 235);
    border-radius: 2px;
    cursor: pointer;
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_08_sk3_valibot_pipe_remote",
        eval_bucket="sveltekit_core",
        workspace_label="/workspace/oslo-waterworks",
        user_prompt=(
            "Another agent scaffolded the Oslo Municipal Waterworks intake log form in `src/lib/sampling.remote.ts` and `src/routes/intake/+page.svelte`, "
            "but left bare `v.string()` / `v.number()` rules without Valibot 1.6.0 `v.pipe(...)` constraints and didn't render per-field validation issues. "
            "Inspect both files, tighten the Valibot schema surgically with `v.pipe(...)`, surface field issues in the form, and verify build + live page."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/lib/sampling.remote.ts",
            "src/routes/intake/+page.svelte",
        ],
        initial_files={
            "src/lib/sampling.remote.ts": remote_before,
            "src/routes/intake/+page.svelte": page_before,
        },
        read_order=["src/lib/sampling.remote.ts", "src/routes/intake/+page.svelte"],
        plan_entries=[
            "Inspect src/lib/sampling.remote.ts and src/routes/intake/+page.svelte",
            "Add Valibot 1.6.0 v.pipe() rules in sampling.remote.ts and render field issues in +page.svelte",
            "Run svelte-check --tsgo, vp lint, vp build, and verify_browser",
        ],
        edits=[
            EditOp(
                path="src/lib/sampling.remote.ts",
                search="""const IntakeSampleSchema = v.object({
  stationCode: v.string(),
  turbidityNtu: v.number(),
  notes: v.string(),
});""",
                replace="""const IntakeSampleSchema = v.object({
  stationCode: v.pipe(
    v.string(),
    v.trim(),
    v.regex(/^[A-Z]{2}-\\d{3}$/, 'Station code must match format OS-104'),
  ),
  turbidityNtu: v.pipe(
    v.number(),
    v.minValue(0, 'Turbidity cannot be negative'),
    v.maxValue(50, 'Turbidity must be 50 NTU or lower'),
  ),
  notes: v.pipe(
    v.string(),
    v.trim(),
    v.maxLength(240, 'Field notes cannot exceed 240 characters'),
  ),
});""",
                reasoning="Tighten `IntakeSampleSchema` with Valibot 1.6.0 `v.pipe(...)` validators for station format, numeric bounds, and trimmed note length.",
            ),
            EditOp(
                path="src/routes/intake/+page.svelte",
                search="""    <label>
      <span>Station Code</span>
      <input {...submitWaterSample.fields.stationCode.as('text')} placeholder="OS-104" />
    </label>

    <label>
      <span>Turbidity (NTU)</span>
      <input {...submitWaterSample.fields.turbidityNtu.as('number')} step="0.1" />
    </label>

    <label>
      <span>Field Notes</span>
      <textarea {...submitWaterSample.fields.notes.as('text')} rows="3"></textarea>
    </label>""",
                replace="""    <label>
      <span>Station Code</span>
      <input {...submitWaterSample.fields.stationCode.as('text')} placeholder="OS-104" />
      {#each submitWaterSample.fields.stationCode.issues() as issue (issue.message)}
        <span class="field-err" role="alert">{issue.message}</span>
      {/each}
    </label>

    <label>
      <span>Turbidity (NTU)</span>
      <input {...submitWaterSample.fields.turbidityNtu.as('number')} step="0.1" />
      {#each submitWaterSample.fields.turbidityNtu.issues() as issue (issue.message)}
        <span class="field-err" role="alert">{issue.message}</span>
      {/each}
    </label>

    <label>
      <span>Field Notes</span>
      <textarea {...submitWaterSample.fields.notes.as('text')} rows="3"></textarea>
      {#each submitWaterSample.fields.notes.issues() as issue (issue.message)}
        <span class="field-err" role="alert">{issue.message}</span>
      {/each}
    </label>""",
                reasoning="Render typed SvelteKit 3.5.2 remote form `.issues()` messages beneath each field with `role=\"alert\"` and keyed `{#each}` loops.",
            ),
            EditOp(
                path="src/routes/intake/+page.svelte",
                search="""  .submit-btn {
    justify-self: start;
    padding: 0.55rem 1.1rem;
    background: oklch(0.24 0.04 235);
    color: oklch(0.98 0.004 230);
    border: 1px solid oklch(0.2 0.04 235);
    border-radius: 2px;
    cursor: pointer;
  }
</style>""",
                replace="""  .field-err {
    font-size: 0.8rem;
    color: oklch(0.48 0.18 25);
  }

  .submit-btn {
    justify-self: start;
    padding: 0.55rem 1.1rem;
    background: oklch(0.24 0.04 235);
    color: oklch(0.98 0.004 230);
    border: 1px solid oklch(0.2 0.04 235);
    border-radius: 2px;
    cursor: pointer;
  }
</style>""",
                reasoning="Style `.field-err` cleanly inside `<style>` with high-contrast vermilion OKLCH ink.",
            ),
        ],
        inspect_reasoning="Discover workspace files via `find_files` to verify the remote form and intake route paths.",
        read_reasoning="Read `src/lib/sampling.remote.ts` and `src/routes/intake/+page.svelte` completely before modifying validation rules.",
        plan_reasoning="The schema uses bare `v.string()`/`v.number()` and the form doesn't display `.issues()`. Publish our checklist and apply minimal surgical updates to both files.",
        build_reasoning="Schema constraints and per-field error displays are in place. Mark step 2 completed and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="Typecheck, lint, and build succeeded with 0 warnings. Start `vp dev` detached on port 4180.",
        browser_reasoning="Run `verify_browser` on `http://127.0.0.1:4180/intake` to verify zero console errors and clean form layout.",
        final_reasoning="All verification checks passed cleanly. Summarize the Valibot 1.6.0 `v.pipe(...)` and field-issue edits.",
        final_summary=(
            "Tightened `IntakeSampleSchema` in `src/lib/sampling.remote.ts` using Valibot 1.6.0 `v.pipe(...)` rules "
            "(station code regex, turbidity `[0, 50]` range, trimmed 240-char note limit) and surfaced typed `.issues()` feedback in `src/routes/intake/+page.svelte`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build` (0 errors, 0 warnings).\n"
            "- Verified `/intake` live via `verify_browser` (HTTP 200, 0 console errors, 0px overflow)."
        ),
        dev_port=4180,
        verify_path="/intake",
        browser_title="Oslo Municipal Waterworks · Intake Log",
    )


# =============================================================================
# BUCKET 2: enterprise_editorial (8 trajectories: 09 - 16)
# =============================================================================

def spec_09_wcag_focus_visible_arrows() -> HandoffSpec:
    comp_before = """<script lang="ts">
  interface MonographEdition {
    id: string;
    label: string;
    volumes: number;
    stockNote: string;
  }

  const editions: readonly MonographEdition[] = [
    { id: 'folio', label: 'Large Folio', volumes: 14, stockNote: 'Cotton rag 180gsm, Milan bindery' },
    { id: 'quarto', label: 'Architectural Quarto', volumes: 29, stockNote: 'Uncoated ivory 135gsm, Smyth-sewn' },
    { id: 'plates', label: 'Loose Plate Boxes', volumes: 8, stockNote: 'Archival linen clamshell, numbered' },
  ];

  let activeIndex = $state(0);
  const current = $derived(editions[activeIndex]);
</script>

<section class="catalog-tabs" aria-labelledby="press-heading">
  <h2 id="press-heading">Milan Architectural Monograph Press · Editions</h2>
  <div class="tab-strip" role="tablist" aria-label="Monograph edition formats">
    {#each editions as ed, i (ed.id)}
      <button
        type="button"
        role="tab"
        id={`tab-${ed.id}`}
        aria-selected={activeIndex === i}
        aria-controls={`panel-${ed.id}`}
        class="tab-btn"
        class:active={activeIndex === i}
        onclick={() => (activeIndex = i)}
      >
        {ed.label}
      </button>
    {/each}
  </div>

  <div
    class="edition-panel"
    role="tabpanel"
    id={`panel-${current.id}`}
    aria-labelledby={`tab-${current.id}`}
  >
    <p class="edition-count">{current.volumes} active titles in print</p>
    <p class="edition-note">{current.stockNote}</p>
  </div>
</section>

<style>
  .catalog-tabs {
    max-width: 48rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: oklch(0.97 0.008 75);
    color: oklch(0.18 0.014 45);
    border: 1px solid oklch(0.84 0.015 75);
    border-radius: 2px;
  }

  h2 {
    margin: 0 0 1rem;
    font-family: 'Fraunces', Georgia, serif;
    font-size: clamp(1.25rem, 1rem + 0.9vi, 1.65rem);
  }

  .tab-strip {
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
    border-bottom: 1px solid oklch(0.83 0.014 75);
    padding-bottom: 0.5rem;
  }

  .tab-btn {
    padding: 0.45rem 0.9rem;
    background: oklch(0.94 0.009 75);
    color: oklch(0.28 0.015 45);
    border: 1px solid oklch(0.82 0.014 75);
    border-radius: 2px;
    font-size: 0.88rem;
    cursor: pointer;
  }

  .tab-btn.active {
    background: oklch(0.22 0.02 40);
    color: oklch(0.97 0.006 75);
    border-color: oklch(0.22 0.02 40);
  }

  .edition-panel {
    padding-top: 1rem;
  }

  .edition-count {
    margin: 0 0 0.35rem;
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 0.86rem;
    color: oklch(0.42 0.11 32);
  }

  .edition-note {
    margin: 0;
    line-height: 1.55;
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_09_wcag_focus_visible_arrows",
        eval_bucket="enterprise_editorial",
        workspace_label="/workspace/milan-monograph-press",
        user_prompt=(
            "An accessibility audit on the Milan Architectural Monograph Press catalog flagged `src/lib/components/CatalogTabs.svelte`: "
            "the `role=\"tablist\"` buttons lack `:focus-visible` focus rings in `<style>` and do not support roving `tabindex` with `ArrowLeft`/`ArrowRight`/`Home`/`End` keyboard navigation. "
            "Inspect the repo, preserve the warm linen OKLCH aesthetic, make a minimal surgical edit, and verify typecheck, lint, build, and browser render."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/App.svelte",
            "src/lib/components/CatalogTabs.svelte",
        ],
        initial_files={"src/lib/components/CatalogTabs.svelte": comp_before},
        read_order=["src/lib/components/CatalogTabs.svelte"],
        precheck_step=(
            "vp lint --deny-warnings src",
            "a11y-audit: CatalogTabs.svelte tablist missing roving tabindex, arrow-key handler, and :focus-visible style rule.",
            "Run the project linter/audit first to confirm the exact baseline issue before editing.",
        ),
        plan_entries=[
            "Inspect CatalogTabs.svelte tablist markup and scoped styles",
            "Add roving tabindex + ArrowLeft/ArrowRight/Home/End keyboard navigation and :focus-visible inside <style>",
            "Verify svelte-check --tsgo, vp lint, vp build, and headless Chrome render",
        ],
        edits=[
            EditOp(
                path="src/lib/components/CatalogTabs.svelte",
                search="""  let activeIndex = $state(0);
  const current = $derived(editions[activeIndex]);
</script>""",
                replace="""  let activeIndex = $state(0);
  let tabEls: Array<HTMLButtonElement | null> = $state([]);
  const current = $derived(editions[activeIndex]);

  function onTabKeydown(event: KeyboardEvent, index: number): void {
    const last = editions.length - 1;
    let next = index;
    if (event.key === 'ArrowRight') next = index === last ? 0 : index + 1;
    else if (event.key === 'ArrowLeft') next = index === 0 ? last : index - 1;
    else if (event.key === 'Home') next = 0;
    else if (event.key === 'End') next = last;
    else return;
    event.preventDefault();
    activeIndex = next;
    tabEls[next]?.focus();
  }
</script>""",
                reasoning="Add a typed keyboard handler (`ArrowRight`, `ArrowLeft`, `Home`, `End`) and `tabEls` refs so focus moves cleanly across the WAI-ARIA tablist.",
            ),
            EditOp(
                path="src/lib/components/CatalogTabs.svelte",
                search="""      <button
        type="button"
        role="tab"
        id={`tab-${ed.id}`}
        aria-selected={activeIndex === i}
        aria-controls={`panel-${ed.id}`}
        class="tab-btn"
        class:active={activeIndex === i}
        onclick={() => (activeIndex = i)}
      >""",
                replace="""      <button
        type="button"
        role="tab"
        id={`tab-${ed.id}`}
        aria-selected={activeIndex === i}
        aria-controls={`panel-${ed.id}`}
        tabindex={activeIndex === i ? 0 : -1}
        bind:this={tabEls[i]}
        class="tab-btn"
        class:active={activeIndex === i}
        onclick={() => (activeIndex = i)}
        onkeydown={(event) => onTabKeydown(event, i)}
      >""",
                reasoning="Attach roving `tabindex={activeIndex === i ? 0 : -1}`, `bind:this={tabEls[i]}`, and `onkeydown` to each tab button.",
            ),
            EditOp(
                path="src/lib/components/CatalogTabs.svelte",
                search="""  .tab-btn.active {
    background: oklch(0.22 0.02 40);
    color: oklch(0.97 0.006 75);
    border-color: oklch(0.22 0.02 40);
  }""",
                replace="""  .tab-btn.active {
    background: oklch(0.22 0.02 40);
    color: oklch(0.97 0.006 75);
    border-color: oklch(0.22 0.02 40);
  }

  .tab-btn:focus-visible {
    outline: 2px solid oklch(0.46 0.14 32);
    outline-offset: 2px;
  }""",
                reasoning="Add a high-contrast WCAG 2.2 AA `:focus-visible` rule cleanly inside `<style>` matching the monograph vermilion accent.",
            ),
        ],
        inspect_reasoning="Call `find_files` to inspect the workspace paths before reading `CatalogTabs.svelte`.",
        read_reasoning="Read `src/lib/components/CatalogTabs.svelte` in full so every edit targets exact lines without disrupting the existing typography or OKLCH tokens.",
        plan_reasoning="Confirmed the tab buttons lack roving `tabindex`, keyboard arrow handlers, and `.tab-btn:focus-visible` inside `<style>`. Publish our 3-step plan and apply minimal surgical edits.",
        build_reasoning="Keyboard navigation, roving `tabindex`, and `:focus-visible` styles are applied cleanly inside `<style>`. Mark step 2 complete and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="All static checks and production build passed with zero warnings. Launch `vp dev` detached on port 4181.",
        browser_reasoning="Run `verify_browser` at desktop (`1440x900`) and mobile (`390x844`) to verify clean layout and zero console errors.",
        final_reasoning="Both viewports and all compiler checks passed cleanly. Summarize the WCAG 2.2 AA enhancements.",
        final_summary=(
            "Enhanced `src/lib/components/CatalogTabs.svelte` for WCAG 2.2 AA keyboard accessibility while preserving the linen OKLCH palette:\n"
            "- Added roving `tabindex`, `ArrowLeft`/`ArrowRight`/`Home`/`End` focus transfer via `onTabKeydown`, and button element bindings.\n"
            "- Added `.tab-btn:focus-visible` (`outline: 2px solid oklch(0.46 0.14 32); outline-offset: 2px;`) inside `<style>`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, `vp build`, and `verify_browser` across `1440x900` and `390x844`."
        ),
        dev_port=4181,
        verify_viewports=["1440x900", "390x844"],
        browser_title="Milan Architectural Monograph Press",
    )


def spec_10_enterprise_table_tabular_nums() -> HandoffSpec:
    comp_before = """<script lang="ts">
  interface SettlementEntry {
    ref: string;
    counterparty: string;
    currency: 'EUR' | 'CHF' | 'GBP';
    amountMinor: number;
    valueDate: string;
  }

  const entries: readonly SettlementEntry[] = [
    { ref: 'FRA-90411', counterparty: 'Helaba Clearing', currency: 'EUR', amountMinor: 48250000, valueDate: '2026-12-11' },
    { ref: 'FRA-90412', counterparty: 'DZ Treasury', currency: 'CHF', amountMinor: 12910500, valueDate: '2026-12-11' },
    { ref: 'FRA-90413', counterparty: 'NordLB Custody', currency: 'EUR', amountMinor: 9640000, valueDate: '2026-12-12' },
    { ref: 'FRA-90414', counterparty: 'LBBW Liquidity', currency: 'GBP', amountMinor: 31502500, valueDate: '2026-12-12' },
  ];

  let sortDir = $state<'asc' | 'desc'>('desc');
  const sorted = $derived(
    [...entries].sort((a, b) =>
      sortDir === 'desc' ? b.amountMinor - a.amountMinor : a.amountMinor - b.amountMinor,
    ),
  );

  function formatMoney(minor: number, ccy: string): string {
    return `${ccy} ${(minor / 100).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }
</script>

<section class="ledger-card">
  <header class="ledger-bar">
    <h2>Frankfurt Interbank Settlement Ledger</h2>
    <button type="button" class="sort-toggle" onclick={() => (sortDir = sortDir === 'desc' ? 'asc' : 'desc')}>
      Sort Amount ({sortDir.toUpperCase()})
    </button>
  </header>

  <div class="table-wrap">
    <table class="ledger-table">
      <thead>
        <tr>
          <th>Reference</th>
          <th>Counterparty</th>
          <th>Value Date</th>
          <th>Settlement Amount</th>
        </tr>
      </thead>
      <tbody>
        {#each sorted as row (row.ref)}
          <tr>
            <td class="ref-cell">{row.ref}</td>
            <td>{row.counterparty}</td>
            <td>{row.valueDate}</td>
            <td>{formatMoney(row.amountMinor, row.currency)}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
</section>

<style>
  .ledger-card {
    max-width: 62rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: oklch(0.16 0.012 250);
    color: oklch(0.93 0.008 250);
    border: 1px solid oklch(0.28 0.016 250);
    border-radius: 2px;
  }

  .ledger-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    margin-bottom: 1rem;
  }

  h2 {
    margin: 0;
    font-size: clamp(1.2rem, 1rem + 0.8vi, 1.55rem);
  }

  .sort-toggle {
    padding: 0.4rem 0.8rem;
    background: oklch(0.23 0.018 250);
    color: oklch(0.92 0.01 250);
    border: 1px solid oklch(0.36 0.02 250);
    border-radius: 2px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.8rem;
    cursor: pointer;
  }

  .sort-toggle:focus-visible {
    outline: 2px solid oklch(0.76 0.13 215);
    outline-offset: 2px;
  }

  .table-wrap {
    overflow-x: auto;
  }

  .ledger-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.9rem;
  }

  th,
  td {
    padding: 0.65rem 0.8rem;
    text-align: left;
    border-bottom: 1px solid oklch(0.26 0.015 250);
  }

  th {
    color: oklch(0.74 0.015 250);
    font-size: 0.78rem;
    letter-spacing: 0.05em;
    text-transform: uppercase;
  }

  .ref-cell {
    font-family: 'JetBrains Mono', monospace;
    color: oklch(0.82 0.09 210);
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_10_enterprise_table_tabular_nums",
        eval_bucket="enterprise_editorial",
        workspace_label="/workspace/frankfurt-settlement-ledger",
        user_prompt=(
            "Operations flagged `src/lib/components/SettlementGrid.svelte` in the Frankfurt Interbank Settlement Ledger: "
            "amounts and dates shift horizontally when sorting because the `<table>` lacks `font-variant-numeric: tabular-nums`, "
            "numeric cells aren't right-aligned, and column headers omit `scope=\"col\"` and `aria-sort`. "
            "Inspect the file, apply a surgical fix without altering the dark slate OKLCH design system, and verify build + live render."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/App.svelte",
            "src/lib/components/SettlementGrid.svelte",
        ],
        initial_files={"src/lib/components/SettlementGrid.svelte": comp_before},
        read_order=["src/lib/components/SettlementGrid.svelte"],
        plan_entries=[
            "Inspect SettlementGrid.svelte markup and table styles",
            "Add scope='col', aria-sort, right-aligned numeric cells, and tabular-nums in <style>",
            "Verify svelte-check --tsgo, vp lint, vp build, and headless Chrome render",
        ],
        edits=[
            EditOp(
                path="src/lib/components/SettlementGrid.svelte",
                search="""      <thead>
        <tr>
          <th>Reference</th>
          <th>Counterparty</th>
          <th>Value Date</th>
          <th>Settlement Amount</th>
        </tr>
      </thead>
      <tbody>
        {#each sorted as row (row.ref)}
          <tr>
            <td class="ref-cell">{row.ref}</td>
            <td>{row.counterparty}</td>
            <td>{row.valueDate}</td>
            <td>{formatMoney(row.amountMinor, row.currency)}</td>
          </tr>
        {/each}
      </tbody>""",
                replace="""      <thead>
        <tr>
          <th scope="col">Reference</th>
          <th scope="col">Counterparty</th>
          <th scope="col">Value Date</th>
          <th scope="col" class="num-col" aria-sort={sortDir === 'desc' ? 'descending' : 'ascending'}>
            Settlement Amount
          </th>
        </tr>
      </thead>
      <tbody>
        {#each sorted as row (row.ref)}
          <tr>
            <td class="ref-cell">{row.ref}</td>
            <td>{row.counterparty}</td>
            <td class="mono-col">{row.valueDate}</td>
            <td class="num-col">{formatMoney(row.amountMinor, row.currency)}</td>
          </tr>
        {/each}
      </tbody>""",
                reasoning="Add `scope=\"col\"` to all headers, live `aria-sort` on the Settlement Amount header, and explicit `.mono-col` / `.num-col` classes for date and monetary alignment.",
            ),
            EditOp(
                path="src/lib/components/SettlementGrid.svelte",
                search="""  .ledger-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.9rem;
  }""",
                replace="""  .ledger-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.9rem;
    font-variant-numeric: tabular-nums;
  }""",
                reasoning="Apply `font-variant-numeric: tabular-nums;` on `.ledger-table` so reference IDs, ISO value dates, and monetary amounts align column-by-column during sort toggles.",
            ),
            EditOp(
                path="src/lib/components/SettlementGrid.svelte",
                search="""  .ref-cell {
    font-family: 'JetBrains Mono', monospace;
    color: oklch(0.82 0.09 210);
  }
</style>""",
                replace="""  .ref-cell,
  .mono-col,
  .num-col {
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
  }

  .ref-cell {
    color: oklch(0.82 0.09 210);
  }

  .num-col {
    text-align: right;
  }
</style>""",
                reasoning="Right-align `.num-col` cells and enforce monospace `tabular-nums` across reference, date, and amount columns.",
            ),
        ],
        inspect_reasoning="Call `find_files` to inspect the workspace layout and confirm the exact path of `SettlementGrid.svelte`.",
        read_reasoning="Read `src/lib/components/SettlementGrid.svelte` completely so I can inspect the table markup and CSS rules before editing.",
        plan_reasoning="The table lacks `font-variant-numeric: tabular-nums`, right-alignment on settlement amounts, `scope=\"col\"`, and `aria-sort`. Publish our 3-step checklist and apply surgical edits.",
        build_reasoning="Table accessibility and `tabular-nums` updates are in place. Mark step 2 done and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="Build and lint succeeded with zero warnings. Launch `vp dev` detached on port 4182 for browser verification.",
        browser_reasoning="Inspect `http://127.0.0.1:4182/` via `verify_browser` to confirm crisp alignment and zero horizontal overflow.",
        final_reasoning="All verification checks passed cleanly. Summarize the surgical table updates.",
        final_summary=(
            "Updated `src/lib/components/SettlementGrid.svelte` to eliminate numeric jitter and tighten table semantics:\n"
            "- Added `font-variant-numeric: tabular-nums;` on `.ledger-table` and right-aligned `.num-col` monetary values in `JetBrains Mono`.\n"
            "- Added `scope=\"col\"` to all headers and reactive `aria-sort` to the sorted Settlement Amount column.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, `vp build`, and `verify_browser` (0 errors, 0px overflow)."
        ),
        dev_port=4182,
        browser_title="Frankfurt Interbank Settlement Ledger",
    )


def spec_11_lwc_color_type_solid() -> HandoffSpec:
    comp_before = """<script lang="ts">
  import { createChart, AreaSeries } from 'lightweight-charts';

  interface YieldPoint {
    time: string;
    value: number;
  }

  const TENOR_CURVE: readonly YieldPoint[] = [
    { time: '2026-12-01', value: 0.72 },
    { time: '2026-12-03', value: 0.76 },
    { time: '2026-12-05', value: 0.81 },
    { time: '2026-12-08', value: 0.79 },
    { time: '2026-12-10', value: 0.85 },
  ];

  let chartHost = $state<HTMLDivElement | null>(null);
  const latestYield = $derived(TENOR_CURVE[TENOR_CURVE.length - 1].value);

  $effect(() => {
    const el = chartHost;
    if (!el) return;

    const chart = createChart(el, {
      width: el.clientWidth || 640,
      height: 300,
    });

    const series = chart.addSeries(AreaSeries, {
      lineColor: 'oklch(0.76 0.14 168)',
      topColor: 'oklch(0.76 0.14 168 / 0.28)',
      bottomColor: 'oklch(0.76 0.14 168 / 0.02)',
      lineWidth: 2,
    });
    series.setData(TENOR_CURVE.map((p) => ({ time: p.time, value: p.value })));
    chart.timeScale().fitContent();

    return () => {
      chart.remove();
    };
  });
</script>

<section class="yield-panel">
  <header class="yield-head">
    <h2>Geneva Sovereign 10Y CHF Yield</h2>
    <span class="yield-kpi">{latestYield.toFixed(2)}%</span>
  </header>
  <div class="chart-stage" bind:this={chartHost}></div>
</section>

<style>
  .yield-panel {
    max-width: 58rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: oklch(0.15 0.014 245);
    color: oklch(0.93 0.008 245);
    border: 1px solid oklch(0.28 0.018 245);
    border-radius: 2px;
  }

  .yield-head {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    margin-bottom: 1rem;
  }

  h2 {
    margin: 0;
    font-size: clamp(1.2rem, 1rem + 0.8vi, 1.55rem);
  }

  .yield-kpi {
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 1.1rem;
    color: oklch(0.82 0.13 168);
  }

  .chart-stage {
    width: 100%;
    height: 300px;
    border: 1px solid oklch(0.26 0.016 245);
    border-radius: 2px;
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_11_lwc_color_type_solid",
        eval_bucket="enterprise_editorial",
        workspace_label="/workspace/geneva-yield-desk",
        user_prompt=(
            "Another agent integrated `lightweight-charts` 5.4.0 in `src/lib/components/YieldCurveChart.svelte`, "
            "but left the chart with default bright background instead of `ColorType.Solid` dark-surface theming, "
            "omitted `type Time` typing on the series data, and didn't attach a `ResizeObserver` for responsive width updates. "
            "Inspect the file, apply a surgical fix with `ColorType.Solid` and `ResizeObserver` teardown, and verify build + live page."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/App.svelte",
            "src/lib/components/YieldCurveChart.svelte",
        ],
        initial_files={"src/lib/components/YieldCurveChart.svelte": comp_before},
        read_order=["src/lib/components/YieldCurveChart.svelte"],
        plan_entries=[
            "Inspect YieldCurveChart.svelte chart instantiation and cleanup",
            "Configure ColorType.Solid dark theme, type-only Time import, and ResizeObserver cleanup",
            "Verify svelte-check --tsgo, vp lint, vp build, and headless Chrome render",
        ],
        edits=[
            EditOp(
                path="src/lib/components/YieldCurveChart.svelte",
                search="""  import { createChart, AreaSeries } from 'lightweight-charts';

  interface YieldPoint {
    time: string;
    value: number;
  }""",
                replace="""  import { AreaSeries, ColorType, createChart, type Time } from 'lightweight-charts';

  interface YieldPoint {
    time: Time;
    value: number;
  }""",
                reasoning="Import `ColorType` and type-only `type Time` from `lightweight-charts` 5.4.0 so TypeScript 7 `verbatimModuleSyntax` passes cleanly.",
            ),
            EditOp(
                path="src/lib/components/YieldCurveChart.svelte",
                search="""    const chart = createChart(el, {
      width: el.clientWidth || 640,
      height: 300,
    });

    const series = chart.addSeries(AreaSeries, {
      lineColor: 'oklch(0.76 0.14 168)',
      topColor: 'oklch(0.76 0.14 168 / 0.28)',
      bottomColor: 'oklch(0.76 0.14 168 / 0.02)',
      lineWidth: 2,
    });
    series.setData(TENOR_CURVE.map((p) => ({ time: p.time, value: p.value })));
    chart.timeScale().fitContent();

    return () => {
      chart.remove();
    };""",
                replace="""    const chart = createChart(el, {
      width: el.clientWidth || 640,
      height: 300,
      layout: {
        background: { type: ColorType.Solid, color: 'oklch(0.15 0.014 245)' },
        textColor: 'oklch(0.84 0.01 245)',
      },
      grid: {
        vertLines: { color: 'oklch(0.24 0.015 245)' },
        horzLines: { color: 'oklch(0.24 0.015 245)' },
      },
      rightPriceScale: { borderColor: 'oklch(0.28 0.018 245)' },
      timeScale: { borderColor: 'oklch(0.28 0.018 245)' },
    });

    const series = chart.addSeries(AreaSeries, {
      lineColor: 'oklch(0.76 0.14 168)',
      topColor: 'oklch(0.76 0.14 168 / 0.28)',
      bottomColor: 'oklch(0.76 0.14 168 / 0.02)',
      lineWidth: 2,
    });
    series.setData(TENOR_CURVE.map((p) => ({ time: p.time, value: p.value })));
    chart.timeScale().fitContent();

    const ro = new ResizeObserver((entries) => {
      const box = entries[0]?.contentRect;
      if (box && box.width > 0) {
        chart.applyOptions({ width: Math.floor(box.width) });
      }
    });
    ro.observe(el);

    return () => {
      ro.disconnect();
      chart.remove();
    };""",
                reasoning="Apply `layout.background: { type: ColorType.Solid, color: 'oklch(0.15 0.014 245)' }`, calibrated grid/scale borders, and responsive `ResizeObserver` with deterministic `ro.disconnect()` + `chart.remove()` teardown.",
            ),
        ],
        inspect_reasoning="Call `find_files` to inspect workspace paths and confirm `YieldCurveChart.svelte`.",
        read_reasoning="Read `src/lib/components/YieldCurveChart.svelte` completely before modifying chart options and imports.",
        plan_reasoning="Confirmed: `createChart` omits `layout.background` (`ColorType.Solid`), `Time` isn't type-imported, and there is no `ResizeObserver`. Publish our 3-step plan and edit surgically.",
        build_reasoning="Chart `ColorType.Solid` theme, `type Time` typing, and `ResizeObserver` cleanup are applied. Mark step 2 complete and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="All compiler and lint checks passed cleanly. Start `vp dev` detached on port 4183.",
        browser_reasoning="Inspect `http://127.0.0.1:4183/` via `verify_browser` to confirm the chart canvas fills its dark container with zero console errors.",
        final_reasoning="Everything passed with zero errors. Summarize the surgical `lightweight-charts` fixes.",
        final_summary=(
            "Updated `src/lib/components/YieldCurveChart.svelte`:\n"
            "- Imported `ColorType` and type-only `type Time` from `lightweight-charts` 5.4.0.\n"
            "- Configured `layout.background` using `ColorType.Solid` with matching dark OKLCH grid and scale borders.\n"
            "- Added `ResizeObserver` container tracking with deterministic `ro.disconnect()` + `chart.remove()` teardown.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, `vp build`, and `verify_browser` (0 errors, 0px overflow)."
        ),
        dev_port=4183,
        browser_title="Geneva Sovereign 10Y CHF Yield",
    )


def spec_12_oklch_tokens_sharp_radius() -> HandoffSpec:
    comp_before = """<script lang="ts">
  interface DepartureRow {
    line: string;
    destination: string;
    platform: string;
    departsAt: string;
    delayMin: number;
  }

  const departures: readonly DepartureRow[] = [
    { line: 'S-A', destination: 'Hillerod', platform: 'Track 02', departsAt: '08:14', delayMin: 0 },
    { line: 'S-B', destination: 'Farum', platform: 'Track 04', departsAt: '08:17', delayMin: 2 },
    { line: 'S-C', destination: 'Klampenborg', platform: 'Track 01', departsAt: '08:21', delayMin: 0 },
    { line: 'S-E', destination: 'Koge', platform: 'Track 06', departsAt: '08:25', delayMin: 4 },
  ];

  let onlyOnTime = $state(false);
  const visible = $derived(onlyOnTime ? departures.filter((d) => d.delayMin === 0) : departures);
</script>

<section class="board-shell">
  <header class="board-head">
    <h1>Copenhagen Civic Transit · Norreport</h1>
    <button type="button" class="filter-btn" aria-pressed={onlyOnTime} onclick={() => (onlyOnTime = !onlyOnTime)}>
      {onlyOnTime ? 'Showing On-Time Only' : 'Show All Departures'}
    </button>
  </header>

  <table class="departure-table">
    <thead>
      <tr>
        <th scope="col">Line</th>
        <th scope="col">Destination</th>
        <th scope="col">Platform</th>
        <th scope="col" class="time-col">Departs</th>
        <th scope="col" class="time-col">Status</th>
      </tr>
    </thead>
    <tbody>
      {#each visible as row (row.line + row.departsAt)}
        <tr>
          <td class="line-badge">{row.line}</td>
          <td>{row.destination}</td>
          <td>{row.platform}</td>
          <td class="time-col">{row.departsAt}</td>
          <td class="time-col">{row.delayMin === 0 ? 'On time' : `+${row.delayMin} min`}</td>
        </tr>
      {/each}
    </tbody>
  </table>
</section>

<style>
  .board-shell {
    max-width: 56rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: rgb(22 26 32);
    color: hsl(214 18% 92%);
    border: 1px solid rgb(52 60 72);
    border-radius: 0px;
  }

  .board-head {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    margin-bottom: 1rem;
  }

  h1 {
    margin: 0;
    font-size: clamp(1.25rem, 1rem + 0.9vi, 1.65rem);
  }

  .filter-btn {
    padding: 0.45rem 0.85rem;
    background: rgb(35 42 52);
    color: hsl(214 20% 94%);
    border: 1px solid rgb(72 84 100);
    border-radius: 0px;
    cursor: pointer;
  }

  .departure-table {
    width: 100%;
    border-collapse: collapse;
    font-variant-numeric: tabular-nums;
  }

  th,
  td {
    padding: 0.65rem 0.75rem;
    text-align: left;
    border-bottom: 1px solid rgb(44 51 62);
  }

  th {
    color: hsl(214 14% 72%);
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
  }

  .line-badge,
  .time-col {
    font-family: 'JetBrains Mono', monospace;
  }

  .time-col {
    text-align: right;
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_12_oklch_tokens_sharp_radius",
        eval_bucket="enterprise_editorial",
        workspace_label="/workspace/copenhagen-transit-board",
        user_prompt=(
            "Another agent built `src/lib/components/DepartureBoard.svelte` using raw `rgb(...)`/`hsl(...)` colors "
            "and omitted `:focus-visible` and crisp `2px` token geometry. "
            "Inspect the component, migrate `<style>` surgically to calibrated `oklch(...)` custom properties with `border-radius: 2px` and `:focus-visible` outline, and verify build + live page."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/App.svelte",
            "src/lib/components/DepartureBoard.svelte",
        ],
        initial_files={"src/lib/components/DepartureBoard.svelte": comp_before},
        read_order=["src/lib/components/DepartureBoard.svelte"],
        plan_entries=[
            "Inspect DepartureBoard.svelte styles and token usage",
            "Migrate rgb()/hsl() literals to calibrated oklch() custom properties, 2px radius, and :focus-visible",
            "Verify svelte-check --tsgo, vp lint, vp build, and headless Chrome render",
        ],
        edits=[
            EditOp(
                path="src/lib/components/DepartureBoard.svelte",
                search="""<style>
  .board-shell {
    max-width: 56rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: rgb(22 26 32);
    color: hsl(214 18% 92%);
    border: 1px solid rgb(52 60 72);
    border-radius: 0px;
  }

  .board-head {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    margin-bottom: 1rem;
  }

  h1 {
    margin: 0;
    font-size: clamp(1.25rem, 1rem + 0.9vi, 1.65rem);
  }

  .filter-btn {
    padding: 0.45rem 0.85rem;
    background: rgb(35 42 52);
    color: hsl(214 20% 94%);
    border: 1px solid rgb(72 84 100);
    border-radius: 0px;
    cursor: pointer;
  }

  .departure-table {
    width: 100%;
    border-collapse: collapse;
    font-variant-numeric: tabular-nums;
  }

  th,
  td {
    padding: 0.65rem 0.75rem;
    text-align: left;
    border-bottom: 1px solid rgb(44 51 62);
  }

  th {
    color: hsl(214 14% 72%);
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
  }""",
                replace="""<style>
  .board-shell {
    --surface: oklch(0.16 0.014 252);
    --surface-raised: oklch(0.22 0.018 252);
    --ink: oklch(0.94 0.008 252);
    --ink-muted: oklch(0.75 0.015 252);
    --hairline: oklch(0.3 0.018 252);
    --accent: oklch(0.76 0.14 68);
    --radius: 2px;

    max-width: 56rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: var(--surface);
    color: var(--ink);
    border: 1px solid var(--hairline);
    border-radius: var(--radius);
  }

  .board-head {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    margin-bottom: 1rem;
  }

  h1 {
    margin: 0;
    font-size: clamp(1.25rem, 1rem + 0.9vi, 1.65rem);
  }

  .filter-btn {
    padding: 0.45rem 0.85rem;
    background: var(--surface-raised);
    color: var(--ink);
    border: 1px solid var(--hairline);
    border-radius: var(--radius);
    cursor: pointer;
  }

  .filter-btn:focus-visible {
    outline: 2px solid var(--accent);
    outline-offset: 2px;
  }

  .departure-table {
    width: 100%;
    border-collapse: collapse;
    font-variant-numeric: tabular-nums;
  }

  th,
  td {
    padding: 0.65rem 0.75rem;
    text-align: left;
    border-bottom: 1px solid var(--hairline);
  }

  th {
    color: var(--ink-muted);
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
  }""",
                reasoning="Replace every `rgb(...)` and `hsl(...)` literal in `<style>` with scoped OKLCH custom properties (`--surface`, `--surface-raised`, `--ink`, `--ink-muted`, `--hairline`, `--accent`), set `--radius: 2px`, and add `.filter-btn:focus-visible`.",
            )
        ],
        inspect_reasoning="Run `find_files` to confirm workspace paths before inspecting `DepartureBoard.svelte`.",
        read_reasoning="Read `src/lib/components/DepartureBoard.svelte` completely so I can map every raw `rgb()`/`hsl()` rule to calibrated OKLCH tokens.",
        plan_reasoning="All markup and `tabular-nums` alignment are solid; only `<style>` needs conversion to OKLCH tokens, `border-radius: 2px`, and `:focus-visible`. Publish the checklist and edit `<style>` surgically.",
        build_reasoning="OKLCH token migration and `:focus-visible` rule are complete. Mark step 2 done and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="Build and lint succeeded cleanly. Launch `vp dev` detached on port 4184.",
        browser_reasoning="Check `http://127.0.0.1:4184/` in headless Chrome via `verify_browser` to verify contrast and layout.",
        final_reasoning="All static and browser checks passed. Summarize the OKLCH token migration concisely.",
        final_summary=(
            "Migrated `src/lib/components/DepartureBoard.svelte` from raw `rgb()`/`hsl()` colors to calibrated `oklch(...)` custom properties "
            "with `--radius: 2px`, APCA-safe contrast, and a `.filter-btn:focus-visible` focus ring while preserving all timetable logic and `tabular-nums`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, `vp build`, and `verify_browser` (0 errors, 0px overflow)."
        ),
        dev_port=4184,
        browser_title="Copenhagen Civic Transit · Norreport",
    )


def spec_13_reduced_motion_editorial() -> HandoffSpec:
    comp_before = """<script lang="ts">
  interface TimberEssay {
    slug: string;
    title: string;
    joinery: string;
    excerpt: string;
  }

  const essays: readonly TimberEssay[] = [
    {
      slug: 'kanawa-tsugi',
      title: 'Kanawa-Tsugi Beam Splice',
      joinery: 'Keyed wedged scarf joint',
      excerpt: 'Load-bearing cypress splice locked with a single tapered oak pin requiring zero iron fasteners.',
    },
    {
      slug: 'watari-ago',
      title: 'Watari-Ago Crossing Beam',
      joinery: 'Cogged saddle intersection',
      excerpt: 'Cross-grained cedar purlin seating calibrated for seasonal humidity expansion across temple eaves.',
    },
  ];

  let openSlug = $state<string | null>(essays[0].slug);

  function toggleEssay(slug: string): void {
    openSlug = openSlug === slug ? null : slug;
  }
</script>

<section class="journal-index">
  <h2>Kyoto Architectural Timber Journal</h2>
  <div class="essay-list">
    {#each essays as item (item.slug)}
      {@const_unused_placeholder}
      <article class="essay-item" class:open={openSlug === item.slug}>
        <button
          type="button"
          class="essay-trigger"
          aria-expanded={openSlug === item.slug}
          onclick={() => toggleEssay(item.slug)}
        >
          <span>{item.title}</span>
          <span class="joinery-tag">{item.joinery}</span>
        </button>
        {#if openSlug === item.slug}
          <p class="essay-body">{item.excerpt}</p>
        {/if}
      </article>
    {/each}
  </div>
</section>

<style>
  .journal-index {
    max-width: 48rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: oklch(0.96 0.01 82);
    color: oklch(0.2 0.015 55);
    border: 1px solid oklch(0.83 0.016 82);
    border-radius: 2px;
  }

  h2 {
    margin: 0 0 1rem;
    font-family: 'Fraunces', Georgia, serif;
    font-size: clamp(1.3rem, 1rem + 1vi, 1.8rem);
  }

  .essay-list {
    display: grid;
    gap: 0.6rem;
  }

  .essay-item {
    background: oklch(0.985 0.006 82);
    border: 1px solid oklch(0.84 0.014 82);
    border-radius: 2px;
    transition: transform 220ms cubic-bezier(0.22, 1, 0.36, 1), border-color 220ms ease;
  }

  .essay-item.open {
    border-color: oklch(0.45 0.08 52);
    transform: translateX(4px);
  }

  .essay-trigger {
    width: 100%;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.85rem 1rem;
    background: transparent;
    color: inherit;
    border: 0;
    text-align: left;
    cursor: pointer;
    font-size: 0.96rem;
    font-weight: 600;
  }

  .essay-trigger:focus-visible {
    outline: 2px solid oklch(0.44 0.1 45);
    outline-offset: -2px;
  }

  .joinery-tag {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    color: oklch(0.46 0.04 55);
  }

  .essay-body {
    margin: 0;
    padding: 0 1rem 0.95rem;
    line-height: 1.6;
    animation: reveal-line 240ms ease both;
  }

  @keyframes reveal-line {
    from {
      opacity: 0;
      transform: translateY(6px);
    }
    to {
      opacity: 1;
      transform: translateY(0);
    }
  }
</style>
"""
    comp_before = comp_before.replace("      {@const_unused_placeholder}\n", "")
    return HandoffSpec(
        row_id="v9_acp_handoff_13_reduced_motion_editorial",
        eval_bucket="enterprise_editorial",
        workspace_label="/workspace/kyoto-timber-journal",
        user_prompt=(
            "QA flagged `src/lib/components/EssayDrawer.svelte` in the Kyoto Architectural Timber Journal: "
            "it animates `.essay-item` transforms and `.essay-body` keyframes with no `prefers-reduced-motion: reduce` settled-state guard "
            "and doesn't expose reactive motion preference via `MediaQuery` from `svelte/reactivity`. "
            "Inspect the file, add reactive `MediaQuery` + `@media (prefers-reduced-motion: reduce)` settled-state rules surgically, and verify build + live page."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/App.svelte",
            "src/lib/components/EssayDrawer.svelte",
        ],
        initial_files={"src/lib/components/EssayDrawer.svelte": comp_before},
        read_order=["src/lib/components/EssayDrawer.svelte"],
        plan_entries=[
            "Inspect EssayDrawer.svelte transitions and keyframes",
            "Add MediaQuery('prefers-reduced-motion: reduce') reactivity and CSS reduced-motion settled-state block",
            "Verify svelte-check --tsgo, vp lint, vp build, and headless Chrome render",
        ],
        edits=[
            EditOp(
                path="src/lib/components/EssayDrawer.svelte",
                search="""<script lang="ts">
  interface TimberEssay {""",
                replace="""<script lang="ts">
  import { MediaQuery } from 'svelte/reactivity';

  interface TimberEssay {""",
                reasoning="Import Svelte 5.60.2 `MediaQuery` from `svelte/reactivity` to track `prefers-reduced-motion: reduce` reactively.",
            ),
            EditOp(
                path="src/lib/components/EssayDrawer.svelte",
                search="""  let openSlug = $state<string | null>(essays[0].slug);

  function toggleEssay(slug: string): void {""",
                replace="""  const reducedMotion = new MediaQuery('prefers-reduced-motion: reduce');
  let openSlug = $state<string | null>(essays[0].slug);

  function toggleEssay(slug: string): void {""",
                reasoning="Instantiate `new MediaQuery('prefers-reduced-motion: reduce')` so the component exposes deterministic settled-state markup.",
            ),
            EditOp(
                path="src/lib/components/EssayDrawer.svelte",
                search='<section class="journal-index">',
                replace='<section class="journal-index" data-motion={reducedMotion.current ? "reduced" : "full"}>',
                reasoning="Reflect the reactive `reducedMotion.current` state on the container attribute without rewriting the markup.",
            ),
            EditOp(
                path="src/lib/components/EssayDrawer.svelte",
                search="""  @keyframes reveal-line {
    from {
      opacity: 0;
      transform: translateY(6px);
    }
    to {
      opacity: 1;
      transform: translateY(0);
    }
  }
</style>""",
                replace="""  @keyframes reveal-line {
    from {
      opacity: 0;
      transform: translateY(6px);
    }
    to {
      opacity: 1;
      transform: translateY(0);
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .essay-item,
    .essay-body {
      animation: none !important;
      transition: none !important;
      transform: none !important;
    }
  }
</style>""",
                reasoning="Add a scoped `@media (prefers-reduced-motion: reduce)` settled-state rule disabling keyframe and transform displacement immediately.",
            ),
        ],
        inspect_reasoning="Call `find_files` to confirm workspace paths before inspecting `EssayDrawer.svelte`.",
        read_reasoning="Read `src/lib/components/EssayDrawer.svelte` completely to inspect all transitions, transforms, and keyframes.",
        plan_reasoning="The component uses `.essay-item` transform transitions and `@keyframes reveal-line` with no reduced-motion guard. Publish the checklist and add both `MediaQuery` from `svelte/reactivity` and `@media (prefers-reduced-motion: reduce)`.",
        build_reasoning="Reduced-motion reactivity and CSS settled-state guards are applied. Mark step 2 complete and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="Build and lint passed with 0 warnings. Start `vp dev` detached on port 4185.",
        browser_reasoning="Run `verify_browser` on `http://127.0.0.1:4185/` to verify clean render and zero console errors.",
        final_reasoning="All verification checks succeeded. Summarize the surgical reduced-motion changes.",
        final_summary=(
            "Added reactive reduced-motion parity to `src/lib/components/EssayDrawer.svelte`:\n"
            "- Wired `new MediaQuery('prefers-reduced-motion: reduce')` from `svelte/reactivity` to `data-motion` on `.journal-index`.\n"
            "- Added `@media (prefers-reduced-motion: reduce)` inside `<style>` to settle `.essay-item` and `.essay-body` with zero motion displacement.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, `vp build`, and `verify_browser` (0 errors, 0px overflow)."
        ),
        dev_port=4185,
        browser_title="Kyoto Architectural Timber Journal",
    )


def spec_14_attach_popover_tooltip() -> HandoffSpec:
    comp_before = """<script lang="ts">
  interface ClauseNote {
    code: string;
    title: string;
    summary: string;
  }

  const clauses: readonly ClauseNote[] = [
    { code: 'IC-H83', title: 'Hull Machinery Deductible', summary: 'Applies per separate ice-damage occurrence in Baltic winter navigation.' },
    { code: 'IC-GA14', title: 'General Average Contribution', summary: 'Covers salvage and jettison shares verified under York-Antwerp Rules.' },
  ];

  let openCode = $state<string | null>(null);
  let popoverEl = $state<HTMLDivElement | null>(null);

  $effect(() => {
    const el = popoverEl;
    if (!el || !openCode) return;

    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') openCode = null;
    };
    const onDown = (e: PointerEvent) => {
      if (e.target instanceof Node && !el.contains(e.target)) {
        openCode = null;
      }
    };
    window.addEventListener('keydown', onKey);
    window.addEventListener('pointerdown', onDown);
    return () => {
      window.removeEventListener('keydown', onKey);
      window.removeEventListener('pointerdown', onDown);
    };
  });
</script>

<section class="clause-shell">
  <h2>Stockholm Maritime Insurance · Clause Inspector</h2>
  <div class="clause-grid">
    {#each clauses as clause (clause.code)}
      <div class="clause-card">
        <span class="clause-code">{clause.code}</span>
        <h3>{clause.title}</h3>
        <button
          type="button"
          class="inspect-btn"
          aria-expanded={openCode === clause.code}
          onclick={() => (openCode = openCode === clause.code ? null : clause.code)}
        >
          {openCode === clause.code ? 'Hide Endorsement' : 'Inspect Endorsement'}
        </button>

        {#if openCode === clause.code}
          <div class="popover-box" role="region" aria-label={clause.title} bind:this={popoverEl}>
            <p>{clause.summary}</p>
          </div>
        {/if}
      </div>
    {/each}
  </div>
</section>

<style>
  .clause-shell {
    max-width: 54rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: oklch(0.97 0.005 225);
    color: oklch(0.18 0.016 235);
    border: 1px solid oklch(0.84 0.012 225);
    border-radius: 2px;
  }

  h2 {
    margin: 0 0 1rem;
    font-size: clamp(1.2rem, 1rem + 0.9vi, 1.65rem);
  }

  .clause-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(18rem, 1fr));
    gap: 1rem;
  }

  .clause-card {
    padding: 1rem;
    background: oklch(0.995 0.003 225);
    border: 1px solid oklch(0.85 0.012 225);
    border-radius: 2px;
  }

  .clause-code {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    color: oklch(0.42 0.1 230);
  }

  h3 {
    margin: 0.3rem 0 0.75rem;
    font-size: 1rem;
  }

  .inspect-btn {
    padding: 0.45rem 0.8rem;
    background: oklch(0.24 0.03 235);
    color: oklch(0.98 0.004 225);
    border: 1px solid oklch(0.2 0.03 235);
    border-radius: 2px;
    cursor: pointer;
  }

  .popover-box {
    margin-top: 0.75rem;
    padding: 0.75rem;
    background: oklch(0.94 0.01 225);
    border-left: 3px solid oklch(0.44 0.11 230);
    border-radius: 2px;
  }

  .popover-box p {
    margin: 0;
    font-size: 0.88rem;
    line-height: 1.5;
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_14_attach_popover_tooltip",
        eval_bucket="enterprise_editorial",
        workspace_label="/workspace/stockholm-marine-underwriting",
        user_prompt=(
            "Another agent wired outside-click and Escape dismissal in `src/lib/components/ClauseInspector.svelte` using `bind:this={popoverEl}` + `$effect`, "
            "and omitted `:focus-visible` styling on `.inspect-btn`. "
            "Inspect the component, refactor dismissal cleanly to a Svelte 5.60.2 `{@attach ...}` (`Attachment<HTMLDivElement>`), add `.inspect-btn:focus-visible` inside `<style>`, and verify build + live page."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/App.svelte",
            "src/lib/components/ClauseInspector.svelte",
        ],
        initial_files={"src/lib/components/ClauseInspector.svelte": comp_before},
        read_order=["src/lib/components/ClauseInspector.svelte"],
        plan_entries=[
            "Inspect ClauseInspector.svelte bind:this + $effect dismissal logic",
            "Refactor dismissal to Svelte 5.60.2 {@attach} Attachment<HTMLDivElement> and add :focus-visible in <style>",
            "Verify svelte-check --tsgo, vp lint, vp build, and headless Chrome render",
        ],
        edits=[
            EditOp(
                path="src/lib/components/ClauseInspector.svelte",
                search="""<script lang="ts">
  interface ClauseNote {""",
                replace="""<script lang="ts">
  import type { Attachment } from 'svelte/attachments';

  interface ClauseNote {""",
                reasoning="Import `Attachment` from `svelte/attachments` for strict Svelte 5.60.2 attachment typing.",
            ),
            EditOp(
                path="src/lib/components/ClauseInspector.svelte",
                search="""  let openCode = $state<string | null>(null);
  let popoverEl = $state<HTMLDivElement | null>(null);

  $effect(() => {
    const el = popoverEl;
    if (!el || !openCode) return;

    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') openCode = null;
    };
    const onDown = (e: PointerEvent) => {
      if (e.target instanceof Node && !el.contains(e.target)) {
        openCode = null;
      }
    };
    window.addEventListener('keydown', onKey);
    window.addEventListener('pointerdown', onDown);
    return () => {
      window.removeEventListener('keydown', onKey);
      window.removeEventListener('pointerdown', onDown);
    };
  });""",
                replace="""  let openCode = $state<string | null>(null);

  const dismissiblePopover: Attachment<HTMLDivElement> = (el) => {
    const onKey = (e: KeyboardEvent): void => {
      if (e.key === 'Escape') openCode = null;
    };
    const onDown = (e: PointerEvent): void => {
      if (e.target instanceof Node && !el.contains(e.target)) {
        openCode = null;
      }
    };
    window.addEventListener('keydown', onKey);
    window.addEventListener('pointerdown', onDown);
    return () => {
      window.removeEventListener('keydown', onKey);
      window.removeEventListener('pointerdown', onDown);
    };
  };""",
                reasoning="Replace `bind:this` + `$effect` with a scoped `Attachment<HTMLDivElement>` that mounts and tears down window listeners exactly with the popover node's lifecycle.",
            ),
            EditOp(
                path="src/lib/components/ClauseInspector.svelte",
                search='          <div class="popover-box" role="region" aria-label={clause.title} bind:this={popoverEl}>',
                replace='          <div class="popover-box" role="region" aria-label={clause.title} {@attach dismissiblePopover}>',
                reasoning="Attach `dismissiblePopover` directly on `.popover-box` via `{@attach dismissiblePopover}`.",
            ),
            EditOp(
                path="src/lib/components/ClauseInspector.svelte",
                search="""  .inspect-btn {
    padding: 0.45rem 0.8rem;
    background: oklch(0.24 0.03 235);
    color: oklch(0.98 0.004 225);
    border: 1px solid oklch(0.2 0.03 235);
    border-radius: 2px;
    cursor: pointer;
  }""",
                replace="""  .inspect-btn {
    padding: 0.45rem 0.8rem;
    background: oklch(0.24 0.03 235);
    color: oklch(0.98 0.004 225);
    border: 1px solid oklch(0.2 0.03 235);
    border-radius: 2px;
    cursor: pointer;
  }

  .inspect-btn:focus-visible {
    outline: 2px solid oklch(0.46 0.14 230);
    outline-offset: 2px;
  }""",
                reasoning="Add a WCAG 2.2 AA `:focus-visible` ring on `.inspect-btn` cleanly inside `<style>`.",
            ),
        ],
        inspect_reasoning="Call `find_files` to inspect the workspace before reading `ClauseInspector.svelte`.",
        read_reasoning="Read `src/lib/components/ClauseInspector.svelte` completely to inspect the `bind:this` + `$effect` dismissal and button styles.",
        plan_reasoning="We can eliminate the manual `popoverEl` `$state` + `$effect` in favor of a single `Attachment<HTMLDivElement>` attached via `{@attach dismissiblePopover}`, and add `.inspect-btn:focus-visible` inside `<style>`.",
        build_reasoning="Attachment refactor and `:focus-visible` rule are complete. Mark step 2 done and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="All build and lint checks passed cleanly. Start `vp dev` detached on port 4186.",
        browser_reasoning="Verify `http://127.0.0.1:4186/` in headless Chrome via `verify_browser` to confirm zero console errors and clean layout.",
        final_reasoning="All verification checks succeeded. Summarize the `{@attach}` refactor concisely.",
        final_summary=(
            "Refactored `src/lib/components/ClauseInspector.svelte` from `bind:this` + `$effect` to a typed Svelte 5.60.2 "
            "`Attachment<HTMLDivElement>` (`{@attach dismissiblePopover}`) with deterministic listener teardown, and added `.inspect-btn:focus-visible` inside `<style>`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, `vp build`, and `verify_browser` (0 errors, 0px overflow)."
        ),
        dev_port=4186,
        browser_title="Stockholm Maritime Insurance · Clause Inspector",
    )


def spec_15_lwc_histogram_candlestick() -> HandoffSpec:
    comp_before = """<script lang="ts">
  import { createChart, HistogramSeries } from 'lightweight-charts';

  interface FreightDay {
    day: string;
    spreadUsd: number;
    vessels: number;
  }

  const SPREADS: readonly FreightDay[] = [
    { day: '2026-12-06', spreadUsd: 1420, vessels: 18 },
    { day: '2026-12-07', spreadUsd: 1685, vessels: 22 },
    { day: '2026-12-08', spreadUsd: 1510, vessels: 19 },
    { day: '2026-12-09', spreadUsd: 1840, vessels: 26 },
    { day: '2026-12-10', spreadUsd: 1795, vessels: 24 },
  ];

  let hostEl = $state<HTMLDivElement | null>(null);

  $effect(() => {
    const el = hostEl;
    if (!el) return;
    const chart = createChart(el, { width: el.clientWidth || 620, height: 260 });
    const bars = chart.addSeries(HistogramSeries, { color: 'oklch(0.72 0.14 55)' });
    bars.setData(SPREADS.map((d) => ({ time: d.day, value: d.spreadUsd })));
    chart.timeScale().fitContent();
  });
</script>

<section class="freight-shell">
  <h2>Hamburg Commodity Freight Index · North Sea Spread</h2>
  <div class="chart-box" bind:this={hostEl}></div>

  <table class="spread-table">
    <thead>
      <tr>
        <th scope="col">Session</th>
        <th scope="col" class="num">Spread (USD/t)</th>
        <th scope="col" class="num">Vessels</th>
      </tr>
    </thead>
    <tbody>
      {#each SPREADS as row (row.day)}
        <tr>
          <td class="mono">{row.day}</td>
          <td class="num">{row.spreadUsd.toLocaleString('en-US')}</td>
          <td class="num">{row.vessels}</td>
        </tr>
      {/each}
    </tbody>
  </table>
</section>

<style>
  .freight-shell {
    max-width: 58rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: oklch(0.16 0.012 255);
    color: oklch(0.92 0.008 255);
    border: 1px solid oklch(0.28 0.016 255);
    border-radius: 2px;
  }

  h2 {
    margin: 0 0 1rem;
    font-size: clamp(1.2rem, 1rem + 0.8vi, 1.55rem);
  }

  .chart-box {
    width: 100%;
    height: 260px;
    margin-bottom: 1.25rem;
    border: 1px solid oklch(0.27 0.016 255);
    border-radius: 2px;
  }

  .spread-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.88rem;
  }

  th,
  td {
    padding: 0.55rem 0.75rem;
    text-align: left;
    border-bottom: 1px solid oklch(0.25 0.015 255);
  }

  .mono,
  .num {
    font-family: 'JetBrains Mono', monospace;
  }

  .num {
    text-align: right;
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_15_lwc_histogram_candlestick",
        eval_bucket="enterprise_editorial",
        workspace_label="/workspace/hamburg-freight-index",
        user_prompt=(
            "A colleague left `src/lib/components/FreightSpreadChart.svelte` incomplete: "
            "the `lightweight-charts` histogram lacks `ColorType.Solid` dark-surface theming, leaks its chart instance with no `chart.remove()` or `ResizeObserver` teardown, "
            "and the summary `<table>` lacks `font-variant-numeric: tabular-nums`. "
            "Inspect the component, apply minimal surgical fixes preserving the amber/slate palette, and verify build + live render."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/App.svelte",
            "src/lib/components/FreightSpreadChart.svelte",
        ],
        initial_files={"src/lib/components/FreightSpreadChart.svelte": comp_before},
        read_order=["src/lib/components/FreightSpreadChart.svelte"],
        plan_entries=[
            "Inspect FreightSpreadChart.svelte chart setup and table styles",
            "Add ColorType.Solid theme, type Time, ResizeObserver + chart.remove() cleanup, and tabular-nums on table",
            "Verify svelte-check --tsgo, vp lint, vp build, and headless Chrome render",
        ],
        edits=[
            EditOp(
                path="src/lib/components/FreightSpreadChart.svelte",
                search="""  import { createChart, HistogramSeries } from 'lightweight-charts';

  interface FreightDay {
    day: string;
    spreadUsd: number;
    vessels: number;
  }""",
                replace="""  import { ColorType, createChart, HistogramSeries, type Time } from 'lightweight-charts';

  interface FreightDay {
    day: Time;
    spreadUsd: number;
    vessels: number;
  }""",
                reasoning="Import `ColorType` and type-only `type Time` from `lightweight-charts` 5.4.0 for strict TypeScript 7 compliance.",
            ),
            EditOp(
                path="src/lib/components/FreightSpreadChart.svelte",
                search="""  $effect(() => {
    const el = hostEl;
    if (!el) return;
    const chart = createChart(el, { width: el.clientWidth || 620, height: 260 });
    const bars = chart.addSeries(HistogramSeries, { color: 'oklch(0.72 0.14 55)' });
    bars.setData(SPREADS.map((d) => ({ time: d.day, value: d.spreadUsd })));
    chart.timeScale().fitContent();
  });""",
                replace="""  $effect(() => {
    const el = hostEl;
    if (!el) return;
    const chart = createChart(el, {
      width: el.clientWidth || 620,
      height: 260,
      layout: {
        background: { type: ColorType.Solid, color: 'oklch(0.16 0.012 255)' },
        textColor: 'oklch(0.84 0.01 255)',
      },
      grid: {
        vertLines: { color: 'oklch(0.24 0.014 255)' },
        horzLines: { color: 'oklch(0.24 0.014 255)' },
      },
    });
    const bars = chart.addSeries(HistogramSeries, { color: 'oklch(0.72 0.14 55)' });
    bars.setData(SPREADS.map((d) => ({ time: d.day, value: d.spreadUsd })));
    chart.timeScale().fitContent();

    const ro = new ResizeObserver((entries) => {
      const width = entries[0]?.contentRect.width;
      if (width && width > 0) chart.applyOptions({ width: Math.floor(width) });
    });
    ro.observe(el);

    return () => {
      ro.disconnect();
      chart.remove();
    };
  });""",
                reasoning="Configure `ColorType.Solid` dark-surface chart layout, responsive `ResizeObserver`, and deterministic `ro.disconnect()` + `chart.remove()` teardown.",
            ),
            EditOp(
                path="src/lib/components/FreightSpreadChart.svelte",
                search="""  .spread-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.88rem;
  }""",
                replace="""  .spread-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.88rem;
    font-variant-numeric: tabular-nums;
  }""",
                reasoning="Enforce `font-variant-numeric: tabular-nums;` on `.spread-table` for clean numeric column alignment.",
            ),
        ],
        inspect_reasoning="Discover workspace files via `find_files` to confirm `FreightSpreadChart.svelte`.",
        read_reasoning="Read `src/lib/components/FreightSpreadChart.svelte` in full before editing chart options and table styles.",
        plan_reasoning="Confirmed three exact issues: missing `ColorType.Solid` chart background, missing `chart.remove()` + `ResizeObserver` cleanup, and missing `tabular-nums` on `.spread-table`. Publish our checklist and apply surgical edits.",
        build_reasoning="All three fixes are applied cleanly. Mark step 2 completed and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="Build and lint passed with zero warnings. Launch `vp dev` detached on port 4187.",
        browser_reasoning="Verify `http://127.0.0.1:4187/` in headless Chrome via `verify_browser` to confirm the histogram and summary table render cleanly.",
        final_reasoning="All checks passed cleanly. Summarize the surgical updates.",
        final_summary=(
            "Completed the `src/lib/components/FreightSpreadChart.svelte` handoff:\n"
            "- Added `ColorType.Solid` dark OKLCH chart background and type-only `type Time` import.\n"
            "- Added `ResizeObserver` tracking with deterministic `ro.disconnect()` and `chart.remove()` cleanup.\n"
            "- Added `font-variant-numeric: tabular-nums;` to `.spread-table`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, `vp build`, and `verify_browser` (0 errors, 0px overflow)."
        ),
        dev_port=4187,
        browser_title="Hamburg Commodity Freight Index",
    )


def spec_16_a11y_keyboard_combobox() -> HandoffSpec:
    comp_before = """<script lang="ts">
  const provenances = [
    { id: 'advocates', label: 'Advocates Library (1689)', folios: 412 },
    { id: 'signet', label: 'Signet Collection (1722)', folios: 185 },
    { id: 'holyrood', label: 'Holyrood Abbey Cartulary', folios: 94 },
    { id: 'aberdeen', label: 'Aberdeen Burgh Register', folios: 263 },
  ] as const;

  let selectedId = $state<string>(provenances[0].id);
  const active = $derived(provenances.find((p) => p.id === selectedId) ?? provenances[0]);
</script>

<section class="folio-filter">
  <h2>Edinburgh Rare Manuscript Registry</h2>
  <p class="active-summary">Selected archive: <strong>{active.label}</strong> ({active.folios} folios)</p>

  <div class="provenance-list">
    {#each provenances as item (item.id)}
      <button
        type="button"
        class="prov-item"
        class:selected={selectedId === item.id}
        onclick={() => (selectedId = item.id)}
      >
        <span>{item.label}</span>
        <span class="folio-count">{item.folios}</span>
      </button>
    {/each}
  </div>
</section>

<style>
  .folio-filter {
    max-width: 44rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: oklch(0.96 0.009 78);
    color: oklch(0.19 0.016 40);
    border: 1px solid oklch(0.83 0.015 78);
    border-radius: 2px;
  }

  h2 {
    margin: 0 0 0.5rem;
    font-family: 'Fraunces', Georgia, serif;
    font-size: clamp(1.25rem, 1rem + 0.9vi, 1.65rem);
  }

  .active-summary {
    margin: 0 0 1rem;
    font-size: 0.9rem;
    color: oklch(0.36 0.02 40);
  }

  .provenance-list {
    display: grid;
    gap: 0.45rem;
  }

  .prov-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.65rem 0.85rem;
    background: oklch(0.99 0.004 78);
    color: inherit;
    border: 1px solid oklch(0.84 0.014 78);
    border-radius: 2px;
    cursor: pointer;
    text-align: left;
  }

  .prov-item.selected {
    background: oklch(0.24 0.025 38);
    color: oklch(0.97 0.005 78);
    border-color: oklch(0.24 0.025 38);
  }

  .folio-count {
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 0.82rem;
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_16_a11y_keyboard_combobox",
        eval_bucket="enterprise_editorial",
        workspace_label="/workspace/edinburgh-manuscript-registry",
        user_prompt=(
            "Accessibility testing on the Edinburgh Rare Manuscript Registry (`src/lib/components/FolioFilterBar.svelte`) "
            "reported that the provenance selector lacks ARIA `listbox`/`option` roles, has no `ArrowDown`/`ArrowUp`/`Home`/`End` keyboard navigation, "
            "and lacks a WCAG 2.2 AA `:focus-visible` indicator inside `<style>`. "
            "Inspect the file, apply minimal surgical edits preserving the parchment palette, and verify build + live page."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/App.svelte",
            "src/lib/components/FolioFilterBar.svelte",
        ],
        initial_files={"src/lib/components/FolioFilterBar.svelte": comp_before},
        read_order=["src/lib/components/FolioFilterBar.svelte"],
        plan_entries=[
            "Inspect FolioFilterBar.svelte markup and provenance selection handlers",
            "Add ARIA listbox/option roles, ArrowDown/ArrowUp/Home/End keyboard navigation, and :focus-visible in <style>",
            "Verify svelte-check --tsgo, vp lint, vp build, and headless Chrome render",
        ],
        edits=[
            EditOp(
                path="src/lib/components/FolioFilterBar.svelte",
                search="""  let selectedId = $state<string>(provenances[0].id);
  const active = $derived(provenances.find((p) => p.id === selectedId) ?? provenances[0]);
</script>""",
                replace="""  let selectedId = $state<string>(provenances[0].id);
  let optionEls: Array<HTMLButtonElement | null> = $state([]);
  const active = $derived(provenances.find((p) => p.id === selectedId) ?? provenances[0]);

  function onOptionKeydown(event: KeyboardEvent, index: number): void {
    const last = provenances.length - 1;
    let next = index;
    if (event.key === 'ArrowDown') next = index === last ? 0 : index + 1;
    else if (event.key === 'ArrowUp') next = index === 0 ? last : index - 1;
    else if (event.key === 'Home') next = 0;
    else if (event.key === 'End') next = last;
    else return;
    event.preventDefault();
    selectedId = provenances[next].id;
    optionEls[next]?.focus();
  }
</script>""",
                reasoning="Add `optionEls` refs and `onOptionKeydown` handling `ArrowDown`, `ArrowUp`, `Home`, and `End` with selection and focus sync.",
            ),
            EditOp(
                path="src/lib/components/FolioFilterBar.svelte",
                search="""  <div class="provenance-list">
    {#each provenances as item (item.id)}
      <button
        type="button"
        class="prov-item"
        class:selected={selectedId === item.id}
        onclick={() => (selectedId = item.id)}
      >""",
                replace="""  <div class="provenance-list" role="listbox" aria-label="Manuscript provenance collections">
    {#each provenances as item, idx (item.id)}
      <button
        type="button"
        role="option"
        aria-selected={selectedId === item.id}
        tabindex={selectedId === item.id ? 0 : -1}
        bind:this={optionEls[idx]}
        class="prov-item"
        class:selected={selectedId === item.id}
        onclick={() => (selectedId = item.id)}
        onkeydown={(event) => onOptionKeydown(event, idx)}
      >""",
                reasoning="Upgrade the container and buttons to proper ARIA `listbox` / `option` semantics with roving `tabindex` and keyboard navigation.",
            ),
            EditOp(
                path="src/lib/components/FolioFilterBar.svelte",
                search="""  .prov-item.selected {
    background: oklch(0.24 0.025 38);
    color: oklch(0.97 0.005 78);
    border-color: oklch(0.24 0.025 38);
  }""",
                replace="""  .prov-item.selected {
    background: oklch(0.24 0.025 38);
    color: oklch(0.97 0.005 78);
    border-color: oklch(0.24 0.025 38);
  }

  .prov-item:focus-visible {
    outline: 2px solid oklch(0.45 0.14 34);
    outline-offset: 2px;
  }""",
                reasoning="Add a WCAG 2.2 AA `:focus-visible` outline inside `<style>` matching the archive ink palette.",
            ),
        ],
        inspect_reasoning="List project files with `find_files` before reading `FolioFilterBar.svelte`.",
        read_reasoning="Read `src/lib/components/FolioFilterBar.svelte` completely to inspect button markup and styles.",
        plan_reasoning="Confirmed missing ARIA listbox semantics, keyboard arrow handler, and `:focus-visible` ring. Publish the checklist and apply surgical edits.",
        build_reasoning="ARIA listbox roles, keyboard navigation, and `:focus-visible` styles are applied. Mark step 2 completed and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="Build and lint passed with zero warnings. Launch `vp dev` detached on port 4188.",
        browser_reasoning="Run `verify_browser` on `http://127.0.0.1:4188/` to verify zero console errors and clean layout.",
        final_reasoning="All build and browser checks succeeded. Summarize the accessibility upgrades concisely.",
        final_summary=(
            "Updated `src/lib/components/FolioFilterBar.svelte` with accessible listbox semantics and keyboard navigation:\n"
            "- Added `role=\"listbox\"`, `role=\"option\"`, `aria-selected`, roving `tabindex`, and `ArrowDown`/`ArrowUp`/`Home`/`End` keyboard handling.\n"
            "- Added `.prov-item:focus-visible` inside `<style>` with high-contrast OKLCH focus ring.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, `vp build`, and `verify_browser` (0 errors, 0px overflow)."
        ),
        dev_port=4188,
        browser_title="Edinburgh Rare Manuscript Registry",
    )


# =============================================================================
# BUCKET 3: motion_webgl (8 trajectories: 17 - 24)
# =============================================================================

def spec_17_attach_canvas_mediaquery() -> HandoffSpec:
    comp_before = """<script lang="ts">
  let canvasEl = $state<HTMLCanvasElement | null>(null);
  let amplitude = $state(1.0);
  let phaseLabel = $state('Spring Flood');

  $effect(() => {
    const canvas = canvasEl;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let raf = 0;
    const draw = (now: number): void => {
      const w = canvas.clientWidth || 640;
      const h = canvas.clientHeight || 240;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      if (canvas.width !== Math.floor(w * dpr) || canvas.height !== Math.floor(h * dpr)) {
        canvas.width = Math.floor(w * dpr);
        canvas.height = Math.floor(h * dpr);
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);
      ctx.strokeStyle = 'oklch(0.76 0.12 205)';
      ctx.lineWidth = 2;
      ctx.beginPath();
      const t = now * 0.0014;
      for (let x = 0; x <= w; x += 6) {
        const y = h * 0.5 + Math.sin(x * 0.018 + t) * 26 * amplitude + Math.cos(x * 0.009 - t * 0.6) * 14 * amplitude;
        if (x === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();
      raf = requestAnimationFrame(draw);
    };

    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  });
</script>

<section class="tide-stage">
  <header class="tide-head">
    <h2>Reykjavik Tide Harmonic Visualizer</h2>
    <div class="tide-controls">
      <button type="button" onclick={() => { amplitude = 1.25; phaseLabel = 'Spring Flood'; }}>Spring</button>
      <button type="button" onclick={() => { amplitude = 0.65; phaseLabel = 'Neap Ebb'; }}>Neap</button>
      <span class="phase-readout">{phaseLabel}</span>
    </div>
  </header>
  <canvas class="wave-canvas" bind:this={canvasEl} aria-label="Reykjavik harbor harmonic tide wave"></canvas>
</section>

<style>
  .tide-stage {
    max-width: 58rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: oklch(0.15 0.016 232);
    color: oklch(0.93 0.01 232);
    border: 1px solid oklch(0.29 0.02 232);
    border-radius: 2px;
  }

  .tide-head {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    margin-bottom: 1rem;
  }

  h2 {
    margin: 0;
    font-size: clamp(1.2rem, 1rem + 0.85vi, 1.6rem);
  }

  .tide-controls {
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }

  button {
    padding: 0.4rem 0.8rem;
    background: oklch(0.22 0.02 232);
    color: oklch(0.92 0.01 232);
    border: 1px solid oklch(0.35 0.025 232);
    border-radius: 2px;
    cursor: pointer;
  }

  button:focus-visible {
    outline: 2px solid oklch(0.78 0.12 205);
    outline-offset: 2px;
  }

  .phase-readout {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.82rem;
    color: oklch(0.8 0.1 205);
  }

  .wave-canvas {
    display: block;
    width: 100%;
    height: 240px;
    background: oklch(0.12 0.014 232);
    border: 1px solid oklch(0.25 0.018 232);
    border-radius: 2px;
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_17_attach_canvas_mediaquery",
        eval_bucket="motion_webgl",
        workspace_label="/workspace/reykjavik-tide-harmonics",
        user_prompt=(
            "Another agent implemented `src/lib/components/TideWaveCanvas.svelte` with `bind:this={canvasEl}` + `$effect`, "
            "an always-running `requestAnimationFrame` loop with no reduced-motion settlement, and no `ResizeObserver`. "
            "Inspect the component, migrate the canvas lifecycle to Svelte 5.60.2 `{@attach ...}` (`Attachment<HTMLCanvasElement>`) paired with `MediaQuery` from `svelte/reactivity`, and verify build + live page."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/App.svelte",
            "src/lib/components/TideWaveCanvas.svelte",
        ],
        initial_files={"src/lib/components/TideWaveCanvas.svelte": comp_before},
        read_order=["src/lib/components/TideWaveCanvas.svelte"],
        plan_entries=[
            "Inspect TideWaveCanvas.svelte canvas lifecycle and draw loop",
            "Migrate bind:this + $effect to {@attach} Attachment<HTMLCanvasElement> with MediaQuery reduced-motion and ResizeObserver",
            "Verify svelte-check --tsgo, vp lint, vp build, and headless Chrome render",
        ],
        edits=[
            EditOp(
                path="src/lib/components/TideWaveCanvas.svelte",
                search="""<script lang="ts">
  let canvasEl = $state<HTMLCanvasElement | null>(null);
  let amplitude = $state(1.0);
  let phaseLabel = $state('Spring Flood');

  $effect(() => {
    const canvas = canvasEl;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let raf = 0;
    const draw = (now: number): void => {
      const w = canvas.clientWidth || 640;
      const h = canvas.clientHeight || 240;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      if (canvas.width !== Math.floor(w * dpr) || canvas.height !== Math.floor(h * dpr)) {
        canvas.width = Math.floor(w * dpr);
        canvas.height = Math.floor(h * dpr);
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);
      ctx.strokeStyle = 'oklch(0.76 0.12 205)';
      ctx.lineWidth = 2;
      ctx.beginPath();
      const t = now * 0.0014;
      for (let x = 0; x <= w; x += 6) {
        const y = h * 0.5 + Math.sin(x * 0.018 + t) * 26 * amplitude + Math.cos(x * 0.009 - t * 0.6) * 14 * amplitude;
        if (x === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();
      raf = requestAnimationFrame(draw);
    };

    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  });
</script>""",
                replace="""<script lang="ts">
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const reducedMotion = new MediaQuery('prefers-reduced-motion: reduce');
  let amplitude = $state(1.0);
  let phaseLabel = $state('Spring Flood');

  const waveAttachment: Attachment<HTMLCanvasElement> = (canvas) => {
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const currentAmp = amplitude;
    const isReduced = reducedMotion.current;
    let raf = 0;

    const renderFrame = (timeSec: number): void => {
      const w = canvas.clientWidth || 640;
      const h = canvas.clientHeight || 240;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      if (canvas.width !== Math.floor(w * dpr) || canvas.height !== Math.floor(h * dpr)) {
        canvas.width = Math.floor(w * dpr);
        canvas.height = Math.floor(h * dpr);
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);
      ctx.strokeStyle = 'oklch(0.76 0.12 205)';
      ctx.lineWidth = 2;
      ctx.beginPath();
      for (let x = 0; x <= w; x += 6) {
        const y =
          h * 0.5 +
          Math.sin(x * 0.018 + timeSec) * 26 * currentAmp +
          Math.cos(x * 0.009 - timeSec * 0.6) * 14 * currentAmp;
        if (x === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();
    };

    const ro = new ResizeObserver(() => {
      renderFrame(isReduced ? 1.2 : performance.now() * 0.0014);
    });
    ro.observe(canvas);

    if (isReduced) {
      renderFrame(1.2);
    } else {
      const loop = (now: number): void => {
        renderFrame(now * 0.0014);
        raf = requestAnimationFrame(loop);
      };
      raf = requestAnimationFrame(loop);
    }

    return () => {
      ro.disconnect();
      if (raf) cancelAnimationFrame(raf);
    };
  };
</script>""",
                reasoning="Replace `bind:this` + `$effect` with `Attachment<HTMLCanvasElement>` paired with reactive `MediaQuery('prefers-reduced-motion: reduce')`, `ResizeObserver`, and static settled-frame rendering when motion is reduced.",
            ),
            EditOp(
                path="src/lib/components/TideWaveCanvas.svelte",
                search='  <canvas class="wave-canvas" bind:this={canvasEl} aria-label="Reykjavik harbor harmonic tide wave"></canvas>',
                replace='  <canvas class="wave-canvas" {@attach waveAttachment} aria-label="Reykjavik harbor harmonic tide wave"></canvas>',
                reasoning="Attach `waveAttachment` directly to the `<canvas>` via `{@attach waveAttachment}`.",
            ),
        ],
        inspect_reasoning="Run `find_files` to inspect workspace layout and confirm `TideWaveCanvas.svelte`.",
        read_reasoning="Read `src/lib/components/TideWaveCanvas.svelte` in full so I can inspect the `bind:this` + `$effect` canvas draw loop.",
        plan_reasoning="We can migrate cleanly to `{@attach waveAttachment}` (`Attachment<HTMLCanvasElement>`) reading `amplitude` and `reducedMotion.current` (from `MediaQuery`), adding a `ResizeObserver` and static settled-frame path.",
        build_reasoning="Attachment and `MediaQuery` refactor complete. Mark step 2 done and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="Build and lint passed with zero warnings. Launch `vp dev` detached on port 4189.",
        browser_reasoning="Run `verify_browser` on `http://127.0.0.1:4189/` to verify canvas sizing and zero console errors.",
        final_reasoning="All verification checks passed cleanly. Summarize the `{@attach}` + `MediaQuery` upgrade.",
        final_summary=(
            "Refactored `src/lib/components/TideWaveCanvas.svelte` from `bind:this` + `$effect` to Svelte 5.60.2 "
            "`{@attach waveAttachment}` (`Attachment<HTMLCanvasElement>`) with `MediaQuery('prefers-reduced-motion: reduce')` "
            "static frame settlement, `ResizeObserver`, and clean `ro.disconnect()` + `cancelAnimationFrame` teardown.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, `vp build`, and `verify_browser` (0 errors, 0px overflow)."
        ),
        dev_port=4189,
        browser_title="Reykjavik Tide Harmonic Visualizer",
    )


def spec_18_gsap_ticker_sleep_attach() -> HandoffSpec:
    comp_before = """<script lang="ts">
  import gsap from 'gsap';

  const weights = [
    { name: 'Vltava Grotesk 300', sample: 'Architectural proportions in cold lead' },
    { name: 'Vltava Grotesk 500', sample: 'Balanced counters at editorial scale' },
    { name: 'Vltava Grotesk 700', sample: 'Civic signage & high-contrast posters' },
  ] as const;

  let heroEl = $state<HTMLElement | null>(null);
  let activeIdx = $state(0);

  $effect(() => {
    const root = heroEl;
    if (!root) return;
    const ctx = gsap.context(() => {
      gsap.from('.specimen-line', {
        y: 22,
        opacity: 0,
        duration: 0.65,
        stagger: 0.08,
        ease: 'power3.out',
      });
    }, root);
    return () => {
      ctx.revert();
    };
  });
</script>

<section class="foundry-hero" bind:this={heroEl}>
  <header class="foundry-top">
    <p class="eyebrow">Prague Type Foundry · Specimen 09</p>
    <div class="weight-bar">
      {#each weights as item, i (item.name)}
        <button type="button" class:active={activeIdx === i} onclick={() => (activeIdx = i)}>
          {item.name}
        </button>
      {/each}
    </div>
  </header>

  <h1 class="specimen-line">{weights[activeIdx].sample}</h1>
  <p class="specimen-line subline">Optical sizing tuned from 12pt monograph captions to 96pt exhibition banners.</p>
</section>

<style>
  .foundry-hero {
    max-width: 60rem;
    margin: 0 auto;
    padding: 2rem;
    background: oklch(0.14 0.01 40);
    color: oklch(0.95 0.008 75);
    border: 1px solid oklch(0.28 0.014 40);
    border-radius: 2px;
  }

  .foundry-top {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    margin-bottom: 1.5rem;
  }

  .eyebrow {
    margin: 0;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.8rem;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: oklch(0.76 0.12 42);
  }

  .weight-bar {
    display: flex;
    flex-wrap: wrap;
    gap: 0.45rem;
  }

  button {
    padding: 0.4rem 0.75rem;
    background: oklch(0.2 0.012 40);
    color: oklch(0.88 0.008 75);
    border: 1px solid oklch(0.32 0.015 40);
    border-radius: 2px;
    font-size: 0.82rem;
    cursor: pointer;
  }

  button.active {
    border-color: oklch(0.76 0.12 42);
    color: oklch(0.98 0.005 75);
  }

  button:focus-visible {
    outline: 2px solid oklch(0.78 0.13 42);
    outline-offset: 2px;
  }

  h1 {
    margin: 0 0 0.75rem;
    font-size: clamp(2rem, 1.3rem + 2.8vi, 3.8rem);
    line-height: 1.06;
  }

  .subline {
    margin: 0;
    max-width: 44ch;
    color: oklch(0.78 0.01 75);
    line-height: 1.55;
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_18_gsap_ticker_sleep_attach",
        eval_bucket="motion_webgl",
        workspace_label="/workspace/prague-type-foundry",
        user_prompt=(
            "Another agent set up GSAP 3.15.1 kinetic typography in `src/lib/components/SpecimenKineticHero.svelte` using `bind:this={heroEl}` + `$effect`, "
            "omitted `gsap.ticker.sleep()` on cleanup, and didn't guard for `prefers-reduced-motion: reduce`. "
            "Inspect the file, refactor to `{@attach kineticStage}` (`Attachment<HTMLElement>`) with `MediaQuery` settled-state handling and `gsap.ticker.sleep()`, and verify build + live page."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/App.svelte",
            "src/lib/components/SpecimenKineticHero.svelte",
        ],
        initial_files={"src/lib/components/SpecimenKineticHero.svelte": comp_before},
        read_order=["src/lib/components/SpecimenKineticHero.svelte"],
        plan_entries=[
            "Inspect SpecimenKineticHero.svelte GSAP setup and cleanup",
            "Migrate to {@attach kineticStage} with MediaQuery reduced-motion settlement, ctx.revert(), and gsap.ticker.sleep()",
            "Verify svelte-check --tsgo, vp lint, vp build, and headless Chrome render",
        ],
        edits=[
            EditOp(
                path="src/lib/components/SpecimenKineticHero.svelte",
                search="""<script lang="ts">
  import gsap from 'gsap';

  const weights = [
    { name: 'Vltava Grotesk 300', sample: 'Architectural proportions in cold lead' },
    { name: 'Vltava Grotesk 500', sample: 'Balanced counters at editorial scale' },
    { name: 'Vltava Grotesk 700', sample: 'Civic signage & high-contrast posters' },
  ] as const;

  let heroEl = $state<HTMLElement | null>(null);
  let activeIdx = $state(0);

  $effect(() => {
    const root = heroEl;
    if (!root) return;
    const ctx = gsap.context(() => {
      gsap.from('.specimen-line', {
        y: 22,
        opacity: 0,
        duration: 0.65,
        stagger: 0.08,
        ease: 'power3.out',
      });
    }, root);
    return () => {
      ctx.revert();
    };
  });
</script>

<section class="foundry-hero" bind:this={heroEl}>""",
                replace="""<script lang="ts">
  import gsap from 'gsap';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const weights = [
    { name: 'Vltava Grotesk 300', sample: 'Architectural proportions in cold lead' },
    { name: 'Vltava Grotesk 500', sample: 'Balanced counters at editorial scale' },
    { name: 'Vltava Grotesk 700', sample: 'Civic signage & high-contrast posters' },
  ] as const;

  const reducedMotion = new MediaQuery('prefers-reduced-motion: reduce');
  let activeIdx = $state(0);

  const kineticStage: Attachment<HTMLElement> = (root) => {
    const idx = activeIdx;
    const ctx = gsap.context(() => {
      if (reducedMotion.current) {
        gsap.set('.specimen-line', { y: 0, opacity: 1 });
        return;
      }
      gsap.fromTo(
        '.specimen-line',
        { y: 18 + (idx % 2) * 4, opacity: 0 },
        { y: 0, opacity: 1, duration: 0.6, stagger: 0.08, ease: 'power3.out' },
      );
    }, root);

    return () => {
      ctx.revert();
      gsap.ticker.sleep();
    };
  };
</script>

<section class="foundry-hero" {@attach kineticStage}>""",
                reasoning="Migrate GSAP setup to `{@attach kineticStage}` (`Attachment<HTMLElement>`), settle immediately via `gsap.set(..., { y: 0, opacity: 1 })` when `reducedMotion.current` is true, and call `ctx.revert()` plus `gsap.ticker.sleep()` on cleanup.",
            )
        ],
        inspect_reasoning="Call `find_files` to inspect the workspace layout before reading `SpecimenKineticHero.svelte`.",
        read_reasoning="Read `src/lib/components/SpecimenKineticHero.svelte` completely to inspect the GSAP tween and `bind:this` usage.",
        plan_reasoning="Confirmed: the component uses `bind:this` + `$effect`, skips reduced-motion settlement, and omits `gsap.ticker.sleep()` on teardown. Publish our checklist and refactor cleanly to `{@attach kineticStage}`.",
        build_reasoning="GSAP attachment refactor with `MediaQuery` and `gsap.ticker.sleep()` is complete. Mark step 2 done and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="Build and lint passed with zero warnings. Launch `vp dev` detached on port 4190.",
        browser_reasoning="Inspect `http://127.0.0.1:4190/` in `verify_browser` to confirm typography renders crisply with zero console errors.",
        final_reasoning="All verification checks passed cleanly. Summarize the surgical GSAP lifecycle update.",
        final_summary=(
            "Refactored `src/lib/components/SpecimenKineticHero.svelte` from `bind:this` + `$effect` to `{@attach kineticStage}` (`Attachment<HTMLElement>`):\n"
            "- Added `MediaQuery('prefers-reduced-motion: reduce')` immediate settled-state branch (`gsap.set('.specimen-line', { y: 0, opacity: 1 })`).\n"
            "- Added `gsap.ticker.sleep()` alongside `ctx.revert()` in cleanup.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, `vp build`, and `verify_browser` (0 errors, 0px overflow)."
        ),
        dev_port=4190,
        browser_title="Prague Type Foundry · Specimen 09",
    )


def spec_19_three_force_context_loss() -> HandoffSpec:
    comp_before = """<script lang="ts">
  import * as THREE from 'three';

  let hostEl = $state<HTMLDivElement | null>(null);
  let mach = $state(0.68);

  $effect(() => {
    const host = hostEl;
    if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true });
    } catch {
      return;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0.06, 0.07, 0.09);
    const camera = new THREE.PerspectiveCamera(42, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 60);
    camera.position.set(0, 1.4, 5.2);

    const curve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(-2.6, -0.2, 0),
      new THREE.Vector3(-0.8, 0.55, 0.25),
      new THREE.Vector3(0.9, 0.3, -0.2),
      new THREE.Vector3(2.6, -0.1, 0),
    ]);
    const tubeGeo = new THREE.TubeGeometry(curve, 64, 0.14, 16, false);
    const uTime = { value: 0 };
    const uMach = { value: mach };
    const foilMat = new THREE.ShaderMaterial({
      uniforms: { uTime, uMach },
      vertexShader: `varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform float uTime, uMach; varying vec2 vUv; void main() { float wave = 0.5 + 0.5 * sin(vUv.x * 18.0 - uTime * (2.0 + uMach * 3.0)); gl_FragColor = vec4(mix(vec3(0.16, 0.34, 0.52), vec3(0.88, 0.42, 0.26), wave), 1.0); }`,
    });
    const foilMesh = new THREE.Mesh(tubeGeo, foilMat);
    scene.add(foilMesh);

    const resize = (): void => {
      const w = host.clientWidth || 1;
      const h = host.clientHeight || 1;
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    };
    resize();
    const ro = new ResizeObserver(resize);
    ro.observe(host);

    let raf = 0;
    const t0 = performance.now();
    const tick = (now: number): void => {
      uTime.value = (now - t0) * 0.001;
      foilMesh.rotation.y = Math.sin(uTime.value * 0.4) * 0.28;
      renderer.render(scene, camera);
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);

    return () => {
      cancelAnimationFrame(raf);
      ro.disconnect();
      renderer.dispose();
    };
  });
</script>

<section class="tunnel-shell">
  <header class="tunnel-bar">
    <h2>Turin Wind-Tunnel Foil Stage</h2>
    <label class="mach-ctrl">
      <span>Mach {mach.toFixed(2)}</span>
      <input type="range" min="0.2" max="1.2" step="0.04" bind:value={mach} />
    </label>
  </header>
  <div class="stage-box" bind:this={hostEl}></div>
</section>

<style>
  .tunnel-shell {
    max-width: 60rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: oklch(0.14 0.015 245);
    color: oklch(0.93 0.008 245);
    border: 1px solid oklch(0.28 0.02 245);
    border-radius: 2px;
  }

  .tunnel-bar {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    margin-bottom: 1rem;
  }

  h2 {
    margin: 0;
    font-size: clamp(1.2rem, 1rem + 0.85vi, 1.6rem);
  }

  .mach-ctrl {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 0.84rem;
  }

  .stage-box {
    width: 100%;
    height: 360px;
    border: 1px solid oklch(0.26 0.018 245);
    border-radius: 2px;
    overflow: hidden;
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_19_three_force_context_loss",
        eval_bucket="motion_webgl",
        workspace_label="/workspace/turin-wind-tunnel",
        user_prompt=(
            "Another agent built the Three.js `0.187.0` aerodynamic foil shader stage in `src/lib/components/AirfoilStage.svelte`, "
            "but teardown only calls `renderer.dispose()` — leaking GPU buffers, WebGL context slots (`forceContextLoss()` missing), and the detached canvas element, "
            "and skipping reduced-motion static settlement. Inspect the file, apply a surgical fix with complete Three.js disposal and `MediaQuery` reduced-motion settlement, and verify build + live page."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/App.svelte",
            "src/lib/components/AirfoilStage.svelte",
        ],
        initial_files={"src/lib/components/AirfoilStage.svelte": comp_before},
        read_order=["src/lib/components/AirfoilStage.svelte"],
        plan_entries=[
            "Inspect AirfoilStage.svelte Three.js lifecycle and cleanup",
            "Add reduced-motion settled frame, geometry/material disposal, renderer.forceContextLoss(), and canvas removal",
            "Verify svelte-check --tsgo, vp lint, vp build, and headless Chrome render",
        ],
        edits=[
            EditOp(
                path="src/lib/components/AirfoilStage.svelte",
                search="""<script lang="ts">
  import * as THREE from 'three';

  let hostEl = $state<HTMLDivElement | null>(null);
  let mach = $state(0.68);""",
                replace="""<script lang="ts">
  import { MediaQuery } from 'svelte/reactivity';
  import * as THREE from 'three';

  const reducedMotion = new MediaQuery('prefers-reduced-motion: reduce');
  let hostEl = $state<HTMLDivElement | null>(null);
  let mach = $state(0.68);""",
                reasoning="Import reactive `MediaQuery` from `svelte/reactivity` to check `prefers-reduced-motion: reduce` cleanly.",
            ),
            EditOp(
                path="src/lib/components/AirfoilStage.svelte",
                search="""    let raf = 0;
    const t0 = performance.now();
    const tick = (now: number): void => {
      uTime.value = (now - t0) * 0.001;
      foilMesh.rotation.y = Math.sin(uTime.value * 0.4) * 0.28;
      renderer.render(scene, camera);
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);

    return () => {
      cancelAnimationFrame(raf);
      ro.disconnect();
      renderer.dispose();
    };""",
                replace="""    const isReduced = reducedMotion.current;
    let raf = 0;
    const t0 = performance.now();
    const renderAt = (elapsedSec: number): void => {
      uTime.value = elapsedSec;
      foilMesh.rotation.y = Math.sin(elapsedSec * 0.4) * 0.28;
      renderer.render(scene, camera);
    };

    if (isReduced) {
      renderAt(1.4);
    } else {
      const tick = (now: number): void => {
        renderAt((now - t0) * 0.001);
        raf = requestAnimationFrame(tick);
      };
      raf = requestAnimationFrame(tick);
    }

    return () => {
      if (raf) cancelAnimationFrame(raf);
      ro.disconnect();
      tubeGeo.dispose();
      foilMat.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
      renderer.domElement.remove();
    };""",
                reasoning="Add a single settled static frame when `reducedMotion.current` is true, and dispose `tubeGeo`, `foilMat`, `renderer.dispose()`, `renderer.forceContextLoss()`, and `renderer.domElement.remove()` on teardown.",
            ),
        ],
        inspect_reasoning="Call `find_files` to inspect workspace layout before reading `AirfoilStage.svelte`.",
        read_reasoning="Read `src/lib/components/AirfoilStage.svelte` in full to inspect the Three.js scene, `ShaderMaterial`, and teardown block.",
        plan_reasoning="The cleanup only calls `renderer.dispose()` without freeing `tubeGeo`, `foilMat`, calling `renderer.forceContextLoss()`, or removing `renderer.domElement`, and the loop runs unconditionally under reduced motion. Publish the plan and apply surgical edits.",
        build_reasoning="Full Three.js disposal (`forceContextLoss()`, geometry/material disposal, canvas removal) and reduced-motion settled frame are applied. Mark step 2 complete and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="Build and lint passed cleanly. Launch `vp dev` detached on port 4191.",
        browser_reasoning="Verify `http://127.0.0.1:4191/` via `verify_browser` to confirm the WebGL airfoil canvas renders cleanly with zero console errors.",
        final_reasoning="All verification checks passed cleanly. Summarize the Three.js teardown and reduced-motion updates.",
        final_summary=(
            "Completed WebGL lifecycle hardening in `src/lib/components/AirfoilStage.svelte`:\n"
            "- Added `MediaQuery('prefers-reduced-motion: reduce')` settled-frame branch (`renderAt(1.4)`) with no active RAF loop under reduced motion.\n"
            "- Completed GPU cleanup with `tubeGeo.dispose()`, `foilMat.dispose()`, `renderer.dispose()`, `renderer.forceContextLoss()`, and `renderer.domElement.remove()`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, `vp build`, and `verify_browser` (0 errors, 0px overflow)."
        ),
        dev_port=4191,
        browser_title="Turin Wind-Tunnel Foil Stage",
    )


def spec_20_ogl_webgl_lose_context() -> HandoffSpec:
    comp_before = """<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  let stageEl = $state<HTMLDivElement | null>(null);
  let wavelengthNm = $state(532);

  $effect(() => {
    const host = stageEl;
    if (!host) return;
    let renderer: Renderer;
    try {
      renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false });
    } catch {
      return;
    }
    const { gl } = renderer;
    gl.canvas.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(gl.canvas);

    const geometry = new Triangle(gl);
    const program = new Program(gl, {
      vertex: `attribute vec2 uv; attribute vec2 position; varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position, 0.0, 1.0); }`,
      fragment: `precision highp float; uniform float uTime; uniform float uWave; varying vec2 vUv;
        void main() {
          vec2 p = vUv - 0.5;
          float r = length(p);
          float fringe = 0.5 + 0.5 * cos(r * (24.0 + uWave * 0.03) - uTime * 1.8);
          vec3 col = mix(vec3(0.06, 0.08, 0.11), vec3(0.24, 0.78, 0.68), fringe * smoothstep(0.65, 0.05, r));
          gl_FragColor = vec4(col, 1.0);
        }`,
      uniforms: {
        uTime: { value: 0 },
        uWave: { value: wavelengthNm },
      },
    });
    const mesh = new Mesh(gl, { geometry, program });
    renderer.setSize(host.clientWidth || 640, host.clientHeight || 340);

    const start = performance.now();
    const loop = (now: number): void => {
      program.uniforms.uTime.value = (now - start) * 0.001;
      renderer.render({ scene: mesh });
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
  });
</script>

<section class="optics-frame">
  <header class="optics-head">
    <h2>Grenoble Optical Interferometer</h2>
    <label class="wave-ctrl">
      <span>{wavelengthNm} nm</span>
      <input type="range" min="450" max="660" step="2" bind:value={wavelengthNm} />
    </label>
  </header>
  <div class="fringe-stage" bind:this={stageEl}></div>
</section>

<style>
  .optics-frame {
    max-width: 58rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: oklch(0.14 0.012 225);
    color: oklch(0.93 0.008 225);
    border: 1px solid oklch(0.28 0.018 225);
    border-radius: 2px;
  }

  .optics-head {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    margin-bottom: 1rem;
  }

  h2 {
    margin: 0;
    font-size: clamp(1.2rem, 1rem + 0.85vi, 1.6rem);
  }

  .wave-ctrl {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 0.84rem;
  }

  .fringe-stage {
    width: 100%;
    height: 340px;
    border: 1px solid oklch(0.26 0.016 225);
    border-radius: 2px;
    overflow: hidden;
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_20_ogl_webgl_lose_context",
        eval_bucket="motion_webgl",
        workspace_label="/workspace/grenoble-interferometer",
        user_prompt=(
            "Another agent authored an OGL `1.0.11` fringe-pattern shader in `src/lib/components/InterferometerShader.svelte`, "
            "but forgot to return a cleanup function — leaking `requestAnimationFrame`, leaving the WebGL context open (`WEBGL_lose_context` missing), "
            "omitting `ResizeObserver`, and ignoring `prefers-reduced-motion: reduce`. "
            "Inspect the file, add complete OGL teardown via `WEBGL_lose_context`, `ResizeObserver`, and reduced-motion settlement, and verify build + live page."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/App.svelte",
            "src/lib/components/InterferometerShader.svelte",
        ],
        initial_files={"src/lib/components/InterferometerShader.svelte": comp_before},
        read_order=["src/lib/components/InterferometerShader.svelte"],
        plan_entries=[
            "Inspect InterferometerShader.svelte OGL renderer and animation loop",
            "Add ResizeObserver, MediaQuery reduced-motion settlement, cancelAnimationFrame, canvas removal, and WEBGL_lose_context cleanup",
            "Verify svelte-check --tsgo, vp lint, vp build, and headless Chrome render",
        ],
        edits=[
            EditOp(
                path="src/lib/components/InterferometerShader.svelte",
                search="""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  let stageEl = $state<HTMLDivElement | null>(null);
  let wavelengthNm = $state(532);""",
                replace="""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';
  import { MediaQuery } from 'svelte/reactivity';

  const reducedMotion = new MediaQuery('prefers-reduced-motion: reduce');
  let stageEl = $state<HTMLDivElement | null>(null);
  let wavelengthNm = $state(532);""",
                reasoning="Import `MediaQuery` from `svelte/reactivity` to render a settled interference frame when reduced motion is enabled.",
            ),
            EditOp(
                path="src/lib/components/InterferometerShader.svelte",
                search="""    const mesh = new Mesh(gl, { geometry, program });
    renderer.setSize(host.clientWidth || 640, host.clientHeight || 340);

    const start = performance.now();
    const loop = (now: number): void => {
      program.uniforms.uTime.value = (now - start) * 0.001;
      renderer.render({ scene: mesh });
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
  });""",
                replace="""    const mesh = new Mesh(gl, { geometry, program });
    const syncSize = (): void => {
      renderer.setSize(host.clientWidth || 640, host.clientHeight || 340);
    };
    syncSize();
    const ro = new ResizeObserver(() => {
      syncSize();
      if (reducedMotion.current) {
        renderer.render({ scene: mesh });
      }
    });
    ro.observe(host);

    let raf = 0;
    const start = performance.now();
    if (reducedMotion.current) {
      program.uniforms.uTime.value = 1.5;
      renderer.render({ scene: mesh });
    } else {
      const loop = (now: number): void => {
        program.uniforms.uTime.value = (now - start) * 0.001;
        renderer.render({ scene: mesh });
        raf = requestAnimationFrame(loop);
      };
      raf = requestAnimationFrame(loop);
    }

    return () => {
      if (raf) cancelAnimationFrame(raf);
      ro.disconnect();
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  });""",
                reasoning="Add `ResizeObserver` sizing, `reducedMotion.current` static frame settlement, and clean OGL teardown using `cancelAnimationFrame`, `ro.disconnect()`, `gl.getExtension('WEBGL_lose_context')?.loseContext()`, and `gl.canvas.remove()`.",
            ),
        ],
        inspect_reasoning="Run `find_files` to confirm the exact file paths before reading `InterferometerShader.svelte`.",
        read_reasoning="Read `src/lib/components/InterferometerShader.svelte` completely to inspect the OGL shader pipeline and missing cleanup.",
        plan_reasoning="Confirmed: the `$effect` never stores the `raf` handle, never attaches a `ResizeObserver`, ignores reduced motion, and omits `WEBGL_lose_context` teardown. Publish our checklist and patch surgically.",
        build_reasoning="OGL `WEBGL_lose_context` teardown, `ResizeObserver`, and reduced-motion settlement are applied. Mark step 2 complete and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="Build and lint passed with 0 warnings. Start `vp dev` detached on port 4192.",
        browser_reasoning="Verify `http://127.0.0.1:4192/` in headless Chrome via `verify_browser` to confirm clean WebGL2 rendering and zero console errors.",
        final_reasoning="All verification checks passed cleanly. Summarize the OGL teardown fixes.",
        final_summary=(
            "Completed OGL `1.0.11` lifecycle teardown in `src/lib/components/InterferometerShader.svelte`:\n"
            "- Added `ResizeObserver` container tracking and `MediaQuery('prefers-reduced-motion: reduce')` static frame settlement.\n"
            "- Returned cleanup calling `cancelAnimationFrame(raf)`, `ro.disconnect()`, `gl.getExtension('WEBGL_lose_context')?.loseContext()`, and `gl.canvas.remove()`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, `vp build`, and `verify_browser` (0 errors, 0px overflow)."
        ),
        dev_port=4192,
        browser_title="Grenoble Optical Interferometer",
    )


def spec_21_gsap_scrolltrigger_reduced_motion() -> HandoffSpec:
    comp_before = """<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';

  const plates = [
    { year: '1804', title: 'Punched Card Chain Mechanism', detail: 'Continuous pasteboard loops encode warp lift matrices per shuttle throw.' },
    { year: '1837', title: 'Croix-Rousse Silk Brocade', detail: 'Double-harness damask woven at 640 threads per decimeter.' },
    { year: '1889', title: 'Electric Repeater Punch', detail: 'Electro-mechanical card duplication cut loom changeover times by half.' },
  ] as const;

  let bandEl = $state<HTMLElement | null>(null);

  $effect(() => {
    const root = bandEl;
    if (!root) return;
    gsap.registerPlugin(ScrollTrigger);
    const ctx = gsap.context(() => {
      gsap.from('.loom-plate', {
        y: 28,
        opacity: 0,
        duration: 0.7,
        stagger: 0.12,
        ease: 'power2.out',
        scrollTrigger: {
          trigger: root,
          start: 'top 80%',
          once: true,
        },
      });
    }, root);

    return () => {
      ctx.revert();
    };
  });
</script>

<section class="loom-band" bind:this={bandEl}>
  <h2>Lyon Jacquard Loom Exhibition · Chronology</h2>
  <div class="plate-grid">
    {#each plates as plate (plate.year)}
      <article class="loom-plate">
        <span class="plate-year">{plate.year}</span>
        <h3>{plate.title}</h3>
        <p>{plate.detail}</p>
      </article>
    {/each}
  </div>
</section>

<style>
  .loom-band {
    max-width: 60rem;
    margin: 0 auto;
    padding: 1.75rem;
    background: oklch(0.96 0.008 72);
    color: oklch(0.19 0.014 35);
    border: 1px solid oklch(0.83 0.015 72);
    border-radius: 2px;
  }

  h2 {
    margin: 0 0 1.25rem;
    font-family: 'Fraunces', Georgia, serif;
    font-size: clamp(1.3rem, 1rem + 1vi, 1.85rem);
  }

  .plate-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr));
    gap: 1rem;
  }

  .loom-plate {
    padding: 1rem;
    background: oklch(0.99 0.004 72);
    border: 1px solid oklch(0.84 0.014 72);
    border-radius: 2px;
  }

  .plate-year {
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 0.8rem;
    color: oklch(0.44 0.12 28);
  }

  h3 {
    margin: 0.35rem 0 0.5rem;
    font-size: 1rem;
  }

  p {
    margin: 0;
    font-size: 0.9rem;
    line-height: 1.55;
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_21_gsap_scrolltrigger_reduced_motion",
        eval_bucket="motion_webgl",
        workspace_label="/workspace/lyon-jacquard-exhibition",
        user_prompt=(
            "Another agent added GSAP `ScrollTrigger` reveals in `src/lib/components/LoomTimelineBand.svelte`, "
            "but omitted `gsap.ticker.sleep()` on cleanup and left no `prefers-reduced-motion: reduce` settled-state guard "
            "(risking cards stuck hidden under reduced motion). "
            "Inspect the file, add `MediaQuery` reduced-motion immediate settlement, `gsap.ticker.sleep()`, and `@media (prefers-reduced-motion: reduce)` CSS parity surgically, and verify build + live page."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/App.svelte",
            "src/lib/components/LoomTimelineBand.svelte",
        ],
        initial_files={"src/lib/components/LoomTimelineBand.svelte": comp_before},
        read_order=["src/lib/components/LoomTimelineBand.svelte"],
        plan_entries=[
            "Inspect LoomTimelineBand.svelte ScrollTrigger setup and styles",
            "Add MediaQuery reduced-motion bypass, gsap.ticker.sleep() teardown, and CSS reduced-motion parity",
            "Verify svelte-check --tsgo, vp lint, vp build, and headless Chrome render",
        ],
        edits=[
            EditOp(
                path="src/lib/components/LoomTimelineBand.svelte",
                search="""<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';""",
                replace="""<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import { MediaQuery } from 'svelte/reactivity';

  const reducedMotion = new MediaQuery('prefers-reduced-motion: reduce');""",
                reasoning="Import `MediaQuery` from `svelte/reactivity` to bypass scroll reveal displacement when reduced motion is active.",
            ),
            EditOp(
                path="src/lib/components/LoomTimelineBand.svelte",
                search="""    const ctx = gsap.context(() => {
      gsap.from('.loom-plate', {
        y: 28,
        opacity: 0,
        duration: 0.7,
        stagger: 0.12,
        ease: 'power2.out',
        scrollTrigger: {
          trigger: root,
          start: 'top 80%',
          once: true,
        },
      });
    }, root);

    return () => {
      ctx.revert();
    };""",
                replace="""    const ctx = gsap.context(() => {
      if (reducedMotion.current) {
        gsap.set('.loom-plate', { y: 0, opacity: 1 });
        return;
      }
      gsap.from('.loom-plate', {
        y: 28,
        opacity: 0,
        duration: 0.7,
        stagger: 0.12,
        ease: 'power2.out',
        scrollTrigger: {
          trigger: root,
          start: 'top 80%',
          once: true,
        },
      });
    }, root);

    return () => {
      ctx.revert();
      gsap.ticker.sleep();
    };""",
                reasoning="Set `.loom-plate` straight to settled state `{ y: 0, opacity: 1 }` when `reducedMotion.current` is true, and put GSAP's ticker to sleep alongside `ctx.revert()` on teardown.",
            ),
            EditOp(
                path="src/lib/components/LoomTimelineBand.svelte",
                search="""  p {
    margin: 0;
    font-size: 0.9rem;
    line-height: 1.55;
  }
</style>""",
                replace="""  p {
    margin: 0;
    font-size: 0.9rem;
    line-height: 1.55;
  }

  @media (prefers-reduced-motion: reduce) {
    .loom-plate {
      opacity: 1 !important;
      transform: none !important;
      transition: none !important;
    }
  }
</style>""",
                reasoning="Add a scoped `@media (prefers-reduced-motion: reduce)` CSS fallback guaranteeing `.loom-plate` cards always render fully visible with zero transform offset.",
            ),
        ],
        inspect_reasoning="Run `find_files` to confirm the exact file path of `LoomTimelineBand.svelte`.",
        read_reasoning="Read `src/lib/components/LoomTimelineBand.svelte` completely to inspect the `ScrollTrigger` timeline and styles.",
        plan_reasoning="The GSAP context lacks reduced-motion bypass, `gsap.ticker.sleep()`, and CSS reduced-motion parity. Publish the checklist and patch surgically.",
        build_reasoning="Reduced-motion settlement and `gsap.ticker.sleep()` teardown are applied. Mark step 2 complete and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="Build and lint succeeded with zero warnings. Launch `vp dev` detached on port 4193.",
        browser_reasoning="Run `verify_browser` on `http://127.0.0.1:4193/` across desktop (`1440x900`) and mobile (`390x844`) to verify visible plates and zero console errors.",
        final_reasoning="Both viewports and all build checks passed cleanly. Summarize the ScrollTrigger reduced-motion fixes.",
        final_summary=(
            "Updated `src/lib/components/LoomTimelineBand.svelte` with complete reduced-motion parity and GSAP teardown:\n"
            "- Added `MediaQuery('prefers-reduced-motion: reduce')` immediate settled-state branch (`gsap.set('.loom-plate', { y: 0, opacity: 1 })`).\n"
            "- Added `gsap.ticker.sleep()` alongside `ctx.revert()` on unmount.\n"
            "- Added `@media (prefers-reduced-motion: reduce)` CSS fallback inside `<style>`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, `vp build`, and `verify_browser` at `1440x900` and `390x844`."
        ),
        dev_port=4193,
        verify_viewports=["1440x900", "390x844"],
        browser_title="Lyon Jacquard Loom Exhibition",
    )


def spec_22_three_resize_observer_attach() -> HandoffSpec:
    comp_before = """<script lang="ts">
  import * as THREE from 'three';

  let stageEl = $state<HTMLDivElement | null>(null);
  let kilnTemp = $state(1240);

  $effect(() => {
    const host = stageEl;
    if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true });
    } catch {
      return;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(320, 240);
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0.08, 0.07, 0.07);
    const camera = new THREE.PerspectiveCamera(40, 320 / 240, 0.1, 40);
    camera.position.set(0, 1.2, 4.4);

    const profile = [
      new THREE.Vector2(0.02, -1.1),
      new THREE.Vector2(0.82, -0.7),
      new THREE.Vector2(0.95, 0.1),
      new THREE.Vector2(0.56, 0.85),
      new THREE.Vector2(0.62, 1.1),
    ];
    const vesselGeo = new THREE.LatheGeometry(profile, 48);
    const uTime = { value: 0 };
    const uHeat = { value: (kilnTemp - 1000) / 350 };
    const glazeMat = new THREE.ShaderMaterial({
      uniforms: { uTime, uHeat },
      vertexShader: `varying vec3 vNormal; void main() { vNormal = normalize(normalMatrix * normal); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform float uTime, uHeat; varying vec3 vNormal; void main() { float rim = pow(1.0 - abs(vNormal.z), 2.2); vec3 base = mix(vec3(0.22, 0.18, 0.16), vec3(0.76, 0.34, 0.22), uHeat); float sheen = 0.5 + 0.5 * sin(vNormal.y * 8.0 + uTime); gl_FragColor = vec4(base + vec3(0.95, 0.85, 0.72) * rim * (0.35 + 0.35 * sheen), 1.0); }`,
    });
    const vessel = new THREE.Mesh(vesselGeo, glazeMat);
    scene.add(vessel);

    let raf = 0;
    const t0 = performance.now();
    const render = (now: number): void => {
      uTime.value = (now - t0) * 0.001;
      vessel.rotation.y = uTime.value * 0.45;
      renderer.render(scene, camera);
      raf = requestAnimationFrame(render);
    };
    raf = requestAnimationFrame(render);

    return () => {
      cancelAnimationFrame(raf);
      vesselGeo.dispose();
      glazeMat.dispose();
      renderer.dispose();
    };
  });
</script>

<section class="glaze-shell">
  <header class="glaze-head">
    <h2>Bologna Ceramic Glaze Specular Stage</h2>
    <label class="temp-ctrl">
      <span>Kiln {kilnTemp} °C</span>
      <input type="range" min="1040" max="1320" step="10" bind:value={kilnTemp} />
    </label>
  </header>
  <div class="glaze-canvas-host" bind:this={stageEl}></div>
</section>

<style>
  .glaze-shell {
    max-width: 58rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: oklch(0.15 0.012 32);
    color: oklch(0.93 0.009 65);
    border: 1px solid oklch(0.29 0.018 32);
    border-radius: 2px;
  }

  .glaze-head {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    margin-bottom: 1rem;
  }

  h2 {
    margin: 0;
    font-size: clamp(1.2rem, 1rem + 0.85vi, 1.6rem);
  }

  .temp-ctrl {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 0.84rem;
  }

  .glaze-canvas-host {
    width: 100%;
    height: 380px;
    border: 1px solid oklch(0.27 0.016 32);
    border-radius: 2px;
    overflow: hidden;
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_22_three_resize_observer_attach",
        eval_bucket="motion_webgl",
        workspace_label="/workspace/bologna-ceramic-glaze",
        user_prompt=(
            "A previous agent hardcoded `renderer.setSize(320, 240)` inside `bind:this` + `$effect` in `src/lib/components/GlazeOrbitalStage.svelte`, "
            "leaving the sculpted ceramic vessel stuck as a tiny corner stamp, omitting `renderer.forceContextLoss()` and canvas DOM removal, and ignoring reduced motion. "
            "Inspect the file, refactor to `{@attach glazeStage}` (`Attachment<HTMLDivElement>`) with `ResizeObserver` full-container sizing, `MediaQuery` settled-frame handling, and `renderer.forceContextLoss()`, then verify build + live page."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/App.svelte",
            "src/lib/components/GlazeOrbitalStage.svelte",
        ],
        initial_files={"src/lib/components/GlazeOrbitalStage.svelte": comp_before},
        read_order=["src/lib/components/GlazeOrbitalStage.svelte"],
        plan_entries=[
            "Inspect GlazeOrbitalStage.svelte Three.js sizing and lifecycle",
            "Refactor to {@attach glazeStage} with ResizeObserver sizing, MediaQuery reduced-motion settlement, and renderer.forceContextLoss()",
            "Verify svelte-check --tsgo, vp lint, vp build, and headless Chrome render",
        ],
        edits=[
            EditOp(
                path="src/lib/components/GlazeOrbitalStage.svelte",
                search="""<script lang="ts">
  import * as THREE from 'three';

  let stageEl = $state<HTMLDivElement | null>(null);
  let kilnTemp = $state(1240);

  $effect(() => {
    const host = stageEl;
    if (!host) return;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true });
    } catch {
      return;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(320, 240);
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0.08, 0.07, 0.07);
    const camera = new THREE.PerspectiveCamera(40, 320 / 240, 0.1, 40);
    camera.position.set(0, 1.2, 4.4);

    const profile = [
      new THREE.Vector2(0.02, -1.1),
      new THREE.Vector2(0.82, -0.7),
      new THREE.Vector2(0.95, 0.1),
      new THREE.Vector2(0.56, 0.85),
      new THREE.Vector2(0.62, 1.1),
    ];
    const vesselGeo = new THREE.LatheGeometry(profile, 48);
    const uTime = { value: 0 };
    const uHeat = { value: (kilnTemp - 1000) / 350 };
    const glazeMat = new THREE.ShaderMaterial({
      uniforms: { uTime, uHeat },
      vertexShader: `varying vec3 vNormal; void main() { vNormal = normalize(normalMatrix * normal); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform float uTime, uHeat; varying vec3 vNormal; void main() { float rim = pow(1.0 - abs(vNormal.z), 2.2); vec3 base = mix(vec3(0.22, 0.18, 0.16), vec3(0.76, 0.34, 0.22), uHeat); float sheen = 0.5 + 0.5 * sin(vNormal.y * 8.0 + uTime); gl_FragColor = vec4(base + vec3(0.95, 0.85, 0.72) * rim * (0.35 + 0.35 * sheen), 1.0); }`,
    });
    const vessel = new THREE.Mesh(vesselGeo, glazeMat);
    scene.add(vessel);

    let raf = 0;
    const t0 = performance.now();
    const render = (now: number): void => {
      uTime.value = (now - t0) * 0.001;
      vessel.rotation.y = uTime.value * 0.45;
      renderer.render(scene, camera);
      raf = requestAnimationFrame(render);
    };
    raf = requestAnimationFrame(render);

    return () => {
      cancelAnimationFrame(raf);
      vesselGeo.dispose();
      glazeMat.dispose();
      renderer.dispose();
    };
  });
</script>""",
                replace="""<script lang="ts">
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';
  import * as THREE from 'three';

  const reducedMotion = new MediaQuery('prefers-reduced-motion: reduce');
  let kilnTemp = $state(1240);

  const glazeStage: Attachment<HTMLDivElement> = (host) => {
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true });
    } catch {
      return;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.domElement.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0.08, 0.07, 0.07);
    const camera = new THREE.PerspectiveCamera(40, (host.clientWidth || 1) / (host.clientHeight || 1), 0.1, 40);
    camera.position.set(0, 1.2, 4.4);

    const profile = [
      new THREE.Vector2(0.02, -1.1),
      new THREE.Vector2(0.82, -0.7),
      new THREE.Vector2(0.95, 0.1),
      new THREE.Vector2(0.56, 0.85),
      new THREE.Vector2(0.62, 1.1),
    ];
    const vesselGeo = new THREE.LatheGeometry(profile, 48);
    const uTime = { value: 0 };
    const uHeat = { value: (kilnTemp - 1000) / 350 };
    const glazeMat = new THREE.ShaderMaterial({
      uniforms: { uTime, uHeat },
      vertexShader: `varying vec3 vNormal; void main() { vNormal = normalize(normalMatrix * normal); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform float uTime, uHeat; varying vec3 vNormal; void main() { float rim = pow(1.0 - abs(vNormal.z), 2.2); vec3 base = mix(vec3(0.22, 0.18, 0.16), vec3(0.76, 0.34, 0.22), uHeat); float sheen = 0.5 + 0.5 * sin(vNormal.y * 8.0 + uTime); gl_FragColor = vec4(base + vec3(0.95, 0.85, 0.72) * rim * (0.35 + 0.35 * sheen), 1.0); }`,
    });
    const vessel = new THREE.Mesh(vesselGeo, glazeMat);
    scene.add(vessel);

    const syncViewport = (): void => {
      const w = host.clientWidth || 1;
      const h = host.clientHeight || 1;
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    };
    syncViewport();

    const isReduced = reducedMotion.current;
    const ro = new ResizeObserver(() => {
      syncViewport();
      if (isReduced) renderer.render(scene, camera);
    });
    ro.observe(host);

    let raf = 0;
    const t0 = performance.now();
    if (isReduced) {
      uTime.value = 1.25;
      vessel.rotation.y = 0.55;
      renderer.render(scene, camera);
    } else {
      const render = (now: number): void => {
        uTime.value = (now - t0) * 0.001;
        vessel.rotation.y = uTime.value * 0.45;
        renderer.render(scene, camera);
        raf = requestAnimationFrame(render);
      };
      raf = requestAnimationFrame(render);
    }

    return () => {
      if (raf) cancelAnimationFrame(raf);
      ro.disconnect();
      vesselGeo.dispose();
      glazeMat.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
      renderer.domElement.remove();
    };
  };
</script>""",
                reasoning="Refactor to `Attachment<HTMLDivElement>` (`{@attach glazeStage}`), replace the hardcoded `320x240` sizing with `ResizeObserver` full-container tracking, honor `MediaQuery('prefers-reduced-motion: reduce')`, and add `renderer.forceContextLoss()` + `renderer.domElement.remove()` on cleanup.",
            ),
            EditOp(
                path="src/lib/components/GlazeOrbitalStage.svelte",
                search='  <div class="glaze-canvas-host" bind:this={stageEl}></div>',
                replace='  <div class="glaze-canvas-host" {@attach glazeStage}></div>',
                reasoning="Mount `glazeStage` via `{@attach glazeStage}` directly on the stage container.",
            ),
        ],
        inspect_reasoning="Call `find_files` to inspect workspace layout and confirm `GlazeOrbitalStage.svelte`.",
        read_reasoning="Read `src/lib/components/GlazeOrbitalStage.svelte` completely to inspect the hardcoded `320x240` Three.js setup.",
        plan_reasoning="Confirmed the corner-stamp `320x240` bug, missing `ResizeObserver`, missing reduced-motion settlement, and missing `renderer.forceContextLoss()`. Publish the checklist and refactor to `{@attach glazeStage}`.",
        build_reasoning="Attachment refactor, `ResizeObserver` full-container sizing, and `renderer.forceContextLoss()` cleanup are applied. Mark step 2 complete and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="Build and lint passed with zero warnings. Launch `vp dev` detached on port 4194.",
        browser_reasoning="Inspect `http://127.0.0.1:4194/` via `verify_browser` to confirm the canvas fills `.glaze-canvas-host` cleanly with zero console errors.",
        final_reasoning="All build and browser checks passed cleanly. Summarize the Three.js attachment and sizing fixes.",
        final_summary=(
            "Refactored `src/lib/components/GlazeOrbitalStage.svelte` to `{@attach glazeStage}` (`Attachment<HTMLDivElement>`):\n"
            "- Replaced hardcoded `320x240` dimensions with `ResizeObserver` container tracking and `width:100%;height:100%;display:block`.\n"
            "- Added `MediaQuery('prefers-reduced-motion: reduce')` static frame settlement.\n"
            "- Completed WebGL cleanup with `vesselGeo.dispose()`, `glazeMat.dispose()`, `renderer.dispose()`, `renderer.forceContextLoss()`, and `renderer.domElement.remove()`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, `vp build`, and `verify_browser` (0 errors, 0px overflow)."
        ),
        dev_port=4194,
        browser_title="Bologna Ceramic Glaze Specular Stage",
    )


def spec_23_ogl_attach_pointer_uniform() -> HandoffSpec:
    comp_before = """<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  let boxEl = $state<HTMLDivElement | null>(null);
  let decaySec = $state(1.8);

  $effect(() => {
    const host = boxEl;
    if (!host) return;
    let renderer: Renderer;
    try {
      renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio || 1, 2) });
    } catch {
      return;
    }
    const { gl } = renderer;
    gl.canvas.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(gl.canvas);

    const geometry = new Triangle(gl);
    const program = new Program(gl, {
      vertex: `attribute vec2 uv; attribute vec2 position; varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position, 0.0, 1.0); }`,
      fragment: `precision highp float; uniform float uTime; uniform float uDecay; uniform vec2 uPointer; varying vec2 vUv;
        void main() {
          float d1 = length(vUv - uPointer);
          float d2 = length(vUv - (1.0 - uPointer));
          float field = 0.5 + 0.5 * sin(d1 * 28.0 - uTime * 2.2) * cos(d2 * 22.0 - uTime * 1.5);
          float env = exp(-d1 * (2.6 / max(uDecay, 0.4)));
          vec3 col = mix(vec3(0.08, 0.1, 0.13), vec3(0.42, 0.72, 0.86), field * env);
          gl_FragColor = vec4(col, 1.0);
        }`,
      uniforms: {
        uTime: { value: 0 },
        uDecay: { value: decaySec },
        uPointer: { value: [0.5, 0.5] },
      },
    });
    const mesh = new Mesh(gl, { geometry, program });
    renderer.setSize(host.clientWidth || 640, host.clientHeight || 320);

    const onMove = (event: PointerEvent): void => {
      const rect = host.getBoundingClientRect();
      if (rect.width > 0 && rect.height > 0) {
        program.uniforms.uPointer.value = [
          (event.clientX - rect.left) / rect.width,
          1 - (event.clientY - rect.top) / rect.height,
        ];
      }
    };
    host.addEventListener('pointermove', onMove);

    let raf = 0;
    const t0 = performance.now();
    const tick = (now: number): void => {
      program.uniforms.uTime.value = (now - t0) * 0.001;
      renderer.render({ scene: mesh });
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);

    return () => {
      cancelAnimationFrame(raf);
    };
  });
</script>

<section class="acoustic-shell">
  <header class="acoustic-head">
    <h2>Helsinki Acoustic Reverberation Field</h2>
    <label class="rt60-ctrl">
      <span>RT60 {decaySec.toFixed(1)} s</span>
      <input type="range" min="0.6" max="3.6" step="0.1" bind:value={decaySec} />
    </label>
  </header>
  <div class="field-host" bind:this={boxEl}></div>
</section>

<style>
  .acoustic-shell {
    max-width: 58rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: oklch(0.15 0.014 238);
    color: oklch(0.93 0.008 238);
    border: 1px solid oklch(0.28 0.018 238);
    border-radius: 2px;
  }

  .acoustic-head {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    margin-bottom: 1rem;
  }

  h2 {
    margin: 0;
    font-size: clamp(1.2rem, 1rem + 0.85vi, 1.6rem);
  }

  .rt60-ctrl {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 0.84rem;
  }

  .field-host {
    width: 100%;
    height: 320px;
    border: 1px solid oklch(0.26 0.016 238);
    border-radius: 2px;
    overflow: hidden;
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_23_ogl_attach_pointer_uniform",
        eval_bucket="motion_webgl",
        workspace_label="/workspace/helsinki-acoustic-field",
        user_prompt=(
            "Another agent implemented the OGL `1.0.11` wave-interference shader in `src/lib/components/AcousticFieldCanvas.svelte` "
            "using `bind:this` + `$effect`, leaking the `pointermove` listener and WebGL context (`WEBGL_lose_context` missing), "
            "omitting `ResizeObserver`, and ignoring reduced motion. "
            "Inspect the file, refactor to `{@attach acousticField}` (`Attachment<HTMLDivElement>`) with `MediaQuery` reduced-motion settlement and full cleanup (`removeEventListener`, `ResizeObserver.disconnect`, `WEBGL_lose_context`, `gl.canvas.remove()`), and verify build + live page."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/App.svelte",
            "src/lib/components/AcousticFieldCanvas.svelte",
        ],
        initial_files={"src/lib/components/AcousticFieldCanvas.svelte": comp_before},
        read_order=["src/lib/components/AcousticFieldCanvas.svelte"],
        plan_entries=[
            "Inspect AcousticFieldCanvas.svelte OGL pipeline and leaked listener",
            "Refactor to {@attach acousticField} with MediaQuery reduced-motion settlement, ResizeObserver, removeEventListener, and WEBGL_lose_context",
            "Verify svelte-check --tsgo, vp lint, vp build, and headless Chrome render",
        ],
        edits=[
            EditOp(
                path="src/lib/components/AcousticFieldCanvas.svelte",
                search="""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';

  let boxEl = $state<HTMLDivElement | null>(null);
  let decaySec = $state(1.8);

  $effect(() => {
    const host = boxEl;
    if (!host) return;
    let renderer: Renderer;
    try {
      renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio || 1, 2) });
    } catch {
      return;
    }
    const { gl } = renderer;
    gl.canvas.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(gl.canvas);

    const geometry = new Triangle(gl);
    const program = new Program(gl, {
      vertex: `attribute vec2 uv; attribute vec2 position; varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position, 0.0, 1.0); }`,
      fragment: `precision highp float; uniform float uTime; uniform float uDecay; uniform vec2 uPointer; varying vec2 vUv;
        void main() {
          float d1 = length(vUv - uPointer);
          float d2 = length(vUv - (1.0 - uPointer));
          float field = 0.5 + 0.5 * sin(d1 * 28.0 - uTime * 2.2) * cos(d2 * 22.0 - uTime * 1.5);
          float env = exp(-d1 * (2.6 / max(uDecay, 0.4)));
          vec3 col = mix(vec3(0.08, 0.1, 0.13), vec3(0.42, 0.72, 0.86), field * env);
          gl_FragColor = vec4(col, 1.0);
        }`,
      uniforms: {
        uTime: { value: 0 },
        uDecay: { value: decaySec },
        uPointer: { value: [0.5, 0.5] },
      },
    });
    const mesh = new Mesh(gl, { geometry, program });
    renderer.setSize(host.clientWidth || 640, host.clientHeight || 320);

    const onMove = (event: PointerEvent): void => {
      const rect = host.getBoundingClientRect();
      if (rect.width > 0 && rect.height > 0) {
        program.uniforms.uPointer.value = [
          (event.clientX - rect.left) / rect.width,
          1 - (event.clientY - rect.top) / rect.height,
        ];
      }
    };
    host.addEventListener('pointermove', onMove);

    let raf = 0;
    const t0 = performance.now();
    const tick = (now: number): void => {
      program.uniforms.uTime.value = (now - t0) * 0.001;
      renderer.render({ scene: mesh });
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);

    return () => {
      cancelAnimationFrame(raf);
    };
  });
</script>""",
                replace="""<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const reducedMotion = new MediaQuery('prefers-reduced-motion: reduce');
  let decaySec = $state(1.8);

  const acousticField: Attachment<HTMLDivElement> = (host) => {
    let renderer: Renderer;
    try {
      renderer = new Renderer({ dpr: Math.min(window.devicePixelRatio || 1, 2) });
    } catch {
      return;
    }
    const { gl } = renderer;
    gl.canvas.style.cssText = 'width:100%;height:100%;display:block';
    host.appendChild(gl.canvas);

    const geometry = new Triangle(gl);
    const program = new Program(gl, {
      vertex: `attribute vec2 uv; attribute vec2 position; varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position, 0.0, 1.0); }`,
      fragment: `precision highp float; uniform float uTime; uniform float uDecay; uniform vec2 uPointer; varying vec2 vUv;
        void main() {
          float d1 = length(vUv - uPointer);
          float d2 = length(vUv - (1.0 - uPointer));
          float field = 0.5 + 0.5 * sin(d1 * 28.0 - uTime * 2.2) * cos(d2 * 22.0 - uTime * 1.5);
          float env = exp(-d1 * (2.6 / max(uDecay, 0.4)));
          vec3 col = mix(vec3(0.08, 0.1, 0.13), vec3(0.42, 0.72, 0.86), field * env);
          gl_FragColor = vec4(col, 1.0);
        }`,
      uniforms: {
        uTime: { value: 0 },
        uDecay: { value: decaySec },
        uPointer: { value: [0.5, 0.5] },
      },
    });
    const mesh = new Mesh(gl, { geometry, program });
    const syncSize = (): void => {
      renderer.setSize(host.clientWidth || 640, host.clientHeight || 320);
    };
    syncSize();

    const isReduced = reducedMotion.current;
    const ro = new ResizeObserver(() => {
      syncSize();
      if (isReduced) renderer.render({ scene: mesh });
    });
    ro.observe(host);

    const onMove = (event: PointerEvent): void => {
      const rect = host.getBoundingClientRect();
      if (rect.width > 0 && rect.height > 0) {
        program.uniforms.uPointer.value = [
          (event.clientX - rect.left) / rect.width,
          1 - (event.clientY - rect.top) / rect.height,
        ];
        if (isReduced) renderer.render({ scene: mesh });
      }
    };
    host.addEventListener('pointermove', onMove);

    let raf = 0;
    const t0 = performance.now();
    if (isReduced) {
      program.uniforms.uTime.value = 1.1;
      renderer.render({ scene: mesh });
    } else {
      const tick = (now: number): void => {
        program.uniforms.uTime.value = (now - t0) * 0.001;
        renderer.render({ scene: mesh });
        raf = requestAnimationFrame(tick);
      };
      raf = requestAnimationFrame(tick);
    }

    return () => {
      if (raf) cancelAnimationFrame(raf);
      ro.disconnect();
      host.removeEventListener('pointermove', onMove);
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      gl.canvas.remove();
    };
  };
</script>""",
                reasoning="Refactor to `Attachment<HTMLDivElement>` (`{@attach acousticField}`), add `ResizeObserver` sizing, `MediaQuery('prefers-reduced-motion: reduce')` static frame settlement, and complete cleanup releasing `pointermove`, `ResizeObserver`, `WEBGL_lose_context`, and `gl.canvas`.",
            ),
            EditOp(
                path="src/lib/components/AcousticFieldCanvas.svelte",
                search='  <div class="field-host" bind:this={boxEl}></div>',
                replace='  <div class="field-host" {@attach acousticField}></div>',
                reasoning="Bind the OGL attachment directly via `{@attach acousticField}`.",
            ),
        ],
        inspect_reasoning="Call `find_files` to confirm workspace paths before inspecting `AcousticFieldCanvas.svelte`.",
        read_reasoning="Read `src/lib/components/AcousticFieldCanvas.svelte` completely to inspect the OGL shader, pointer listener, and missing teardown.",
        plan_reasoning="The cleanup only calls `cancelAnimationFrame(raf)`, leaking `pointermove` and the WebGL context while ignoring resize and reduced motion. Publish the checklist and refactor to `{@attach acousticField}`.",
        build_reasoning="OGL attachment, `ResizeObserver`, reduced-motion path, and `WEBGL_lose_context` cleanup are complete. Mark step 2 done and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="Build and lint passed cleanly. Start `vp dev` detached on port 4195.",
        browser_reasoning="Run `verify_browser` on `http://127.0.0.1:4195/` to confirm the WebGL2 field renders cleanly with zero console errors.",
        final_reasoning="All verification checks passed cleanly. Summarize the OGL attachment refactor.",
        final_summary=(
            "Refactored `src/lib/components/AcousticFieldCanvas.svelte` to `{@attach acousticField}` (`Attachment<HTMLDivElement>`):\n"
            "- Added `ResizeObserver` sizing and `MediaQuery('prefers-reduced-motion: reduce')` settled-frame rendering.\n"
            "- Added full cleanup calling `cancelAnimationFrame(raf)`, `ro.disconnect()`, `host.removeEventListener('pointermove', onMove)`, `gl.getExtension('WEBGL_lose_context')?.loseContext()`, and `gl.canvas.remove()`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, `vp build`, and `verify_browser` (0 errors, 0px overflow)."
        ),
        dev_port=4195,
        browser_title="Helsinki Acoustic Reverberation Field",
    )


def spec_24_gsap_editorial_counter_focus() -> HandoffSpec:
    comp_before = """<script lang="ts">
  import gsap from 'gsap';

  interface PanelRecord {
    panelId: string;
    chapel: string;
    tilesRestored: number;
    cobaltBatch: string;
  }

  const records: readonly PanelRecord[] = [
    { panelId: 'AZ-104', chapel: 'Cloister East Wing', tilesRestored: 1248, cobaltBatch: 'CB-1742' },
    { panelId: 'AZ-109', chapel: 'Sacristy Archway', tilesRestored: 864, cobaltBatch: 'CB-1751' },
    { panelId: 'AZ-117', chapel: 'Choir Gallery North', tilesRestored: 1590, cobaltBatch: 'CB-1768' },
  ];

  let reelEl = $state<HTMLElement | null>(null);
  let totalTarget = $state(3702);
  let shownTotal = $state(0);

  $effect(() => {
    const root = reelEl;
    if (!root) return;
    const counter = { val: 0 };
    const ctx = gsap.context(() => {
      gsap.to(counter, {
        val: totalTarget,
        duration: 0.9,
        ease: 'power2.out',
        onUpdate: () => {
          shownTotal = Math.round(counter.val);
        },
      });
    }, root);

    return () => {
      ctx.revert();
    };
  });
</script>

<section class="azulejo-reel" bind:this={reelEl}>
  <header class="reel-head">
    <div>
      <p class="eyebrow">Porto Azulejo Conservation Archive</p>
      <h2>Restored Tin-Glazed Panels</h2>
    </div>
    <div class="kpi-block">
      <span class="kpi-num">{shownTotal.toLocaleString('en-US')}</span>
      <button type="button" class="replay-btn" onclick={() => (totalTarget = totalTarget === 3702 ? 3814 : 3702)}>
        Toggle Q4 Batch
      </button>
    </div>
  </header>

  <table class="panel-table">
    <thead>
      <tr>
        <th scope="col">Panel</th>
        <th scope="col">Location</th>
        <th scope="col">Cobalt Batch</th>
        <th scope="col" class="num">Tiles</th>
      </tr>
    </thead>
    <tbody>
      {#each records as rec (rec.panelId)}
        <tr>
          <td class="mono">{rec.panelId}</td>
          <td>{rec.chapel}</td>
          <td class="mono">{rec.cobaltBatch}</td>
          <td class="num">{rec.tilesRestored.toLocaleString('en-US')}</td>
        </tr>
      {/each}
    </tbody>
  </table>
</section>

<style>
  .azulejo-reel {
    max-width: 58rem;
    margin: 0 auto;
    padding: 1.5rem;
    background: oklch(0.97 0.008 242);
    color: oklch(0.18 0.024 252);
    border: 1px solid oklch(0.83 0.02 242);
    border-radius: 2px;
  }

  .reel-head {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: flex-end;
    gap: 1rem;
    margin-bottom: 1.25rem;
  }

  .eyebrow {
    margin: 0 0 0.25rem;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: oklch(0.4 0.12 252);
  }

  h2 {
    margin: 0;
    font-family: 'Fraunces', Georgia, serif;
    font-size: clamp(1.3rem, 1rem + 1vi, 1.85rem);
  }

  .kpi-block {
    display: flex;
    align-items: center;
    gap: 0.85rem;
  }

  .kpi-num {
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.65rem;
    font-weight: 600;
    color: oklch(0.32 0.13 252);
  }

  .replay-btn {
    padding: 0.45rem 0.85rem;
    background: oklch(0.26 0.07 252);
    color: oklch(0.98 0.005 242);
    border: 1px solid oklch(0.22 0.07 252);
    border-radius: 2px;
    cursor: pointer;
  }

  .panel-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.9rem;
  }

  th,
  td {
    padding: 0.6rem 0.75rem;
    text-align: left;
    border-bottom: 1px solid oklch(0.85 0.016 242);
  }

  .mono,
  .num {
    font-family: 'JetBrains Mono', monospace;
  }

  .num {
    text-align: right;
  }
</style>
"""
    return HandoffSpec(
        row_id="v9_acp_handoff_24_gsap_editorial_counter_focus",
        eval_bucket="motion_webgl",
        workspace_label="/workspace/porto-azulejo-archive",
        user_prompt=(
            "Another agent built `src/lib/components/TileMetricsReel.svelte` for the Porto Azulejo Conservation Archive, "
            "but left four defects: GSAP cleanup omits `gsap.ticker.sleep()`, reduced motion isn't settled immediately via `MediaQuery`, "
            "`.panel-table` and `.kpi-num` lack `font-variant-numeric: tabular-nums`, and `.replay-btn` lacks `:focus-visible` inside `<style>`. "
            "Inspect the file, apply minimal surgical edits preserving the cobalt-on-porcelain OKLCH palette, and verify build + live page."
        ),
        file_list=[
            "package.json",
            "vite.config.ts",
            "src/App.svelte",
            "src/lib/components/TileMetricsReel.svelte",
        ],
        initial_files={"src/lib/components/TileMetricsReel.svelte": comp_before},
        read_order=["src/lib/components/TileMetricsReel.svelte"],
        plan_entries=[
            "Inspect TileMetricsReel.svelte GSAP counter, table, and button styles",
            "Add MediaQuery reduced-motion instant settlement, gsap.ticker.sleep(), tabular-nums, and :focus-visible in <style>",
            "Verify svelte-check --tsgo, vp lint, vp build, and headless Chrome render",
        ],
        edits=[
            EditOp(
                path="src/lib/components/TileMetricsReel.svelte",
                search="""<script lang="ts">
  import gsap from 'gsap';""",
                replace="""<script lang="ts">
  import gsap from 'gsap';
  import { MediaQuery } from 'svelte/reactivity';

  const reducedMotion = new MediaQuery('prefers-reduced-motion: reduce');""",
                reasoning="Import `MediaQuery` from `svelte/reactivity` for reactive reduced-motion detection.",
            ),
            EditOp(
                path="src/lib/components/TileMetricsReel.svelte",
                search="""  $effect(() => {
    const root = reelEl;
    if (!root) return;
    const counter = { val: 0 };
    const ctx = gsap.context(() => {
      gsap.to(counter, {
        val: totalTarget,
        duration: 0.9,
        ease: 'power2.out',
        onUpdate: () => {
          shownTotal = Math.round(counter.val);
        },
      });
    }, root);

    return () => {
      ctx.revert();
    };
  });""",
                replace="""  $effect(() => {
    const root = reelEl;
    if (!root) return;
    if (reducedMotion.current) {
      shownTotal = totalTarget;
      return;
    }
    const counter = { val: 0 };
    const ctx = gsap.context(() => {
      gsap.to(counter, {
        val: totalTarget,
        duration: 0.9,
        ease: 'power2.out',
        onUpdate: () => {
          shownTotal = Math.round(counter.val);
        },
      });
    }, root);

    return () => {
      ctx.revert();
      gsap.ticker.sleep();
    };
  });""",
                reasoning="Set `shownTotal = totalTarget` immediately under reduced motion, and invoke `gsap.ticker.sleep()` alongside `ctx.revert()` on cleanup.",
            ),
            EditOp(
                path="src/lib/components/TileMetricsReel.svelte",
                search="""  .kpi-num {
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.65rem;
    font-weight: 600;
    color: oklch(0.32 0.13 252);
  }

  .replay-btn {
    padding: 0.45rem 0.85rem;
    background: oklch(0.26 0.07 252);
    color: oklch(0.98 0.005 242);
    border: 1px solid oklch(0.22 0.07 252);
    border-radius: 2px;
    cursor: pointer;
  }

  .panel-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.9rem;
  }""",
                replace="""  .kpi-num {
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 1.65rem;
    font-weight: 600;
    color: oklch(0.32 0.13 252);
  }

  .replay-btn {
    padding: 0.45rem 0.85rem;
    background: oklch(0.26 0.07 252);
    color: oklch(0.98 0.005 242);
    border: 1px solid oklch(0.22 0.07 252);
    border-radius: 2px;
    cursor: pointer;
  }

  .replay-btn:focus-visible {
    outline: 2px solid oklch(0.44 0.15 252);
    outline-offset: 2px;
  }

  .panel-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.9rem;
    font-variant-numeric: tabular-nums;
  }""",
                reasoning="Add `font-variant-numeric: tabular-nums` to `.kpi-num` and `.panel-table`, and add WCAG 2.2 AA `.replay-btn:focus-visible` cleanly inside `<style>`.",
            ),
        ],
        inspect_reasoning="Call `find_files` to inspect workspace layout and confirm `TileMetricsReel.svelte`.",
        read_reasoning="Read `src/lib/components/TileMetricsReel.svelte` in full before making targeted edits to the GSAP counter, table, and button focus styles.",
        plan_reasoning="All four defects are localized to `TileMetricsReel.svelte`. Publish our 3-step checklist and apply clean surgical edits.",
        build_reasoning="All four fixes (`MediaQuery`, `gsap.ticker.sleep()`, `tabular-nums`, and `:focus-visible`) are applied. Mark step 2 complete and run `svelte-check --tsgo`, `vp lint --deny-warnings src`, and `vp build`.",
        dev_reasoning="Build and lint succeeded with 0 warnings. Start `vp dev` detached on port 4196.",
        browser_reasoning="Run `verify_browser` on `http://127.0.0.1:4196/` to confirm clean rendering and zero console errors.",
        final_reasoning="All verification checks passed cleanly. Summarize all four surgical fixes concisely.",
        final_summary=(
            "Completed all four surgical fixes in `src/lib/components/TileMetricsReel.svelte`:\n"
            "- Added `MediaQuery('prefers-reduced-motion: reduce')` immediate settlement (`shownTotal = totalTarget`) and `gsap.ticker.sleep()` on teardown.\n"
            "- Added `font-variant-numeric: tabular-nums;` to `.kpi-num` and `.panel-table`.\n"
            "- Added `.replay-btn:focus-visible` inside `<style>` with high-contrast cobalt OKLCH outline.\n"
            "- Verified `svelte-check --tsgo`, `vp lint --deny-warnings src`, `vp build`, and `verify_browser` (0 errors, 0px overflow)."
        ),
        dev_port=4196,
        browser_title="Porto Azulejo Conservation Archive",
    )


ALL_SPEC_BUILDERS = [
    # sveltekit_core (8)
    spec_01_sk3_app_state_nav,
    spec_02_sk3_hash_lib_imports,
    spec_03_sk3_refresh_all_command,
    spec_04_sk3_vite_config_unified,
    spec_05_sk3_query_batch_n_plus_1,
    spec_06_sk3_define_params_resolve,
    spec_07_sk3_boundary_create_context,
    spec_08_sk3_valibot_pipe_remote,
    # enterprise_editorial (8)
    spec_09_wcag_focus_visible_arrows,
    spec_10_enterprise_table_tabular_nums,
    spec_11_lwc_color_type_solid,
    spec_12_oklch_tokens_sharp_radius,
    spec_13_reduced_motion_editorial,
    spec_14_attach_popover_tooltip,
    spec_15_lwc_histogram_candlestick,
    spec_16_a11y_keyboard_combobox,
    # motion_webgl (8)
    spec_17_attach_canvas_mediaquery,
    spec_18_gsap_ticker_sleep_attach,
    spec_19_three_force_context_loss,
    spec_20_ogl_webgl_lose_context,
    spec_21_gsap_scrolltrigger_reduced_motion,
    spec_22_three_resize_observer_attach,
    spec_23_ogl_attach_pointer_uniform,
    spec_24_gsap_editorial_counter_focus,
]


# =============================================================================
# FAIL-CLOSED VERIFICATION SUITE (EDIT-REPLAY + REAL SVELTE 5.60.2 COMPILER)
# =============================================================================

def _strip_line_numbers(numbered: str) -> str:
    lines = [re.sub(r"^\d+\| ", "", line) for line in numbered.splitlines()]
    return "\n".join(lines) + "\n"


def replay_and_extract_final_files(row: dict[str, Any]) -> tuple[dict[str, str], int, int]:
    """Independently replay read_file -> write_file / edit_file from serialized messages.

    Returns (final_files, total_edits, total_writes).
    Raises AssertionError if ANY edit targets an unread file or does not match uniquely.
    """
    rid = str(row["id"])
    msgs = row["messages"]
    tool_outputs: dict[str, str] = {}
    for m in msgs:
        if m.get("role") == "tool":
            tool_outputs[str(m.get("tool_call_id", ""))] = str(m.get("content", ""))

    read_paths: set[str] = set()
    files: dict[str, str] = {}
    total_edits = 0
    total_writes = 0

    for m in msgs:
        if m.get("role") != "assistant":
            continue
        for tc in m.get("tool_calls") or []:
            fn = tc["function"]
            name = fn["name"]
            raw_args = fn["arguments"]
            assert isinstance(raw_args, str), f"{rid}: tool {name} arguments is not a JSON string"
            args = json.loads(raw_args)
            cid = str(tc["id"])

            if name == "read_file":
                p = str(args["path"])
                raw_out = tool_outputs[cid]
                assert "[truncated:" not in raw_out, f"{rid}: truncated read_file output for {p}"
                files[p] = _strip_line_numbers(raw_out)
                read_paths.add(p)
            elif name == "write_file":
                p = str(args["path"])
                files[p] = str(args["content"])
                total_writes += 1
            elif name == "edit_file":
                p = str(args["path"])
                assert p in read_paths, f"{rid}: edit_file on {p} before read_file"
                search = str(args["search"])
                replace = str(args["replace"])
                assert search != replace, f"{rid}: no-op edit_file on {p}"
                cur = files[p]
                cnt = cur.count(search)
                assert cnt == 1, f"{rid}: edit_file search on {p} occurred {cnt} times (must be 1)"
                files[p] = cur.replace(search, replace, 1)
                total_edits += 1

    assert total_edits >= 1, f"{rid}: trajectory has zero edit_file calls"
    return files, total_edits, total_writes


def compile_svelte_files_real(items: list[tuple[str, str, str]]) -> dict[str, Any]:
    """Compile every `(row_id, rel_path, svelte_source)` with REAL Svelte 5.60.2 compiler (`runes: true`)."""
    node_script = r"""
import fs from 'node:fs';
import { compile } from '/Users/billyribeiro/forge-design-27b/sandbox_v2/node_modules/svelte/src/compiler/index.js';

const input = JSON.parse(fs.readFileSync(0, 'utf8'));
const results = [];
for (const item of input) {
  try {
    const out = compile(item.code, { runes: true, filename: item.path });
    results.push({
      id: item.id,
      path: item.path,
      ok: out.warnings.length === 0,
      errors: [],
      warnings: out.warnings.map((w) => `${w.code}: ${w.message}`),
    });
  } catch (err) {
    results.push({
      id: item.id,
      path: item.path,
      ok: false,
      errors: [String(err?.message || err)],
      warnings: [],
    });
  }
}
process.stdout.write(JSON.stringify(results));
"""
    payload = [{"id": rid, "path": p, "code": src} for rid, p, src in items]
    cp = subprocess.run(
        [NODE24, "--input-type=module", "-e", node_script],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    results = json.loads(cp.stdout)
    failed = [r for r in results if not r["ok"]]
    return {"total_compiled": len(results), "passed": len(results) - len(failed), "failed": failed}


def check_zero_poison_strict(row: dict[str, Any], final_files: dict[str, str]) -> list[str]:
    """Strict 0-poison check matching `build_clean_v9_base.py` PLUS `<style>` hex & radius checks on final files."""
    chunks: list[str] = []
    for m in row.get("messages", []):
        if m.get("role") == "assistant":
            if isinstance(m.get("content"), str):
                chunks.append(m["content"])
            for tc in m.get("tool_calls") or []:
                args = (tc.get("function") or {}).get("arguments")
                chunks.append(json.dumps(args) if isinstance(args, dict) else str(args or ""))
    txt = "\n".join(chunks)
    errs: list[str] = []

    # Check both assistant text/tool_calls AND final reconstructed files
    combined_all = txt + "\n" + "\n".join(final_files.values())
    if "gsap" in combined_all and "ticker.sleep" not in combined_all:
        errs.append("gsap_NO_ticker_sleep")
    if ("'three'" in combined_all or '"three"' in combined_all or "THREE." in combined_all) and "forceContextLoss" not in combined_all:
        errs.append("three_NO_forceContextLoss")
    if ("'ogl'" in combined_all or '"ogl"' in combined_all) and any(
        b in combined_all for b in ("renderer.dispose", "renderer.destroy", "program.dispose", "geometry.dispose")
    ):
        errs.append("ogl_BAD_dispose")
    if ("'ogl'" in combined_all or '"ogl"' in combined_all) and "WEBGL_lose_context" not in combined_all:
        errs.append("ogl_NO_WEBGL_lose_context")
    if "lightweight-charts" in combined_all and "ColorType.Solid" not in combined_all:
        errs.append("lwc_NO_ColorType_Solid")
    if "lightweight-charts" in combined_all and re.search(r"\btype\s*:\s*['\"]solid['\"]", combined_all):
        errs.append("lwc_string_solid")
    if "lightweight-charts" in combined_all and re.search(
        r"import\s*\{[^}]*(?<!type\s)\bTime\b[^}]*\}\s*from\s*['\"]lightweight-charts['\"]", combined_all
    ):
        errs.append("lwc_value_Time_import")
    if "backdrop-filter" in combined_all:
        errs.append("backdrop_blur")

    for label, blob in (("assistant", txt), ("final_files", "\n".join(final_files.values()))):
        rads_px = [float(x) for x in re.findall(r"border-radius\s*:\s*([0-9.]+)px", blob)]
        if any(x > 2.0 for x in rads_px):
            errs.append(f"{label}:radius_gt_2px")
        for m in re.finditer(r"border-radius\s*:\s*([^;}\n]+)", blob):
            val = m.group(1).strip()
            if re.search(r"0\.[2-9]\d*rem|[1-9]\d*(?:\.\d+)?rem|50%|999", val):
                errs.append(f"{label}:radius_rem_or_pill")
                break
        no_rm = re.sub(
            r"@media\s*\([^)]*prefers-reduced-motion[^)]*\)\s*\{(?:[^{}]*|\{[^{}]*\})*\}",
            "",
            blob,
            flags=re.S,
        )
        if "!important" in no_rm:
            errs.append(f"{label}:important_outside_rm")

    for rel, code in final_files.items():
        if rel.endswith(".svelte"):
            if "<table" in code and "tabular-nums" not in code:
                errs.append(f"{rel}:table_NO_tabular_nums")
            for sm in re.finditer(r"<style[^>]*>([\s\S]*?)</style>", code):
                css = sm.group(1)
                if re.search(r"#[0-9a-fA-F]{3,8}\b", css):
                    errs.append(f"{rel}:hex_in_style")
    return errs


def main() -> int:
    t0 = time.perf_counter()
    rows = [build_handoff_row(builder()) for builder in ALL_SPEC_BUILDERS]
    assert len(rows) == 24, f"Expected 24 rows, got {len(rows)}"

    # 1. Replay every edit_file sequentially & collect all post-edit / post-write .svelte files
    svelte_to_compile: list[tuple[str, str, str]] = []
    final_files_by_id: dict[str, dict[str, str]] = {}
    total_edits = 0
    total_writes = 0
    bucket_counts: Counter[str] = Counter()

    for r in rows:
        rid = str(r["id"])
        bucket_counts[str(r["eval_bucket"])] += 1
        final_files, n_ed, n_wr = replay_and_extract_final_files(r)
        total_edits += n_ed
        total_writes += n_wr
        final_files_by_id[rid] = final_files
        for rel, body in final_files.items():
            if rel.endswith(".svelte"):
                svelte_to_compile.append((rid, rel, body))

    # 2. Real Svelte 5.60.2 compiler check (0 errors AND 0 warnings)
    comp_report = compile_svelte_files_real(svelte_to_compile)
    if comp_report["failed"]:
        print("[FAIL] Svelte 5.60.2 compiler failures:", json.dumps(comp_report["failed"], indent=2), flush=True)
        return 1

    # 3. validate_acp_row, check_v9_policy, strict zero-poison check
    for r in rows:
        rid = str(r["id"])
        acp_errs = validate_acp_row(r)
        assert not acp_errs, f"validate_acp_row failed for {rid}: {acp_errs}"
        pol_errs = check_v9_policy(r)
        assert not pol_errs, f"check_v9_policy failed for {rid}: {pol_errs}"
        pois_errs = check_zero_poison_strict(r, final_files_by_id[rid])
        assert not pois_errs, f"check_zero_poison failed for {rid}: {pois_errs}"

    # 4. LeakageFirewall (0 leaks, 0 entity leaks, 0 intra-clones)
    fw = LeakageFirewall(BENCHMARK_PATHS, n=6, benchmark_fail_threshold=0.55)
    leak_rep = fw.check_corpus(rows, check_intra_clones=True)
    assert leak_rep["passed"], f"LeakageFirewall failed: {json.dumps(leak_rep, indent=2)}"

    # 5. cluster_dedup_rows on rows AND on reconstructed final code across all 24 trajectories
    _, dedup_rows_stats = cluster_dedup_rows(rows, threshold=0.70, max_per_cluster=1)
    assert dedup_rows_stats["clone_ratio"] == 1.0, f"row clone_ratio != 1.0: {dedup_rows_stats}"

    synthetic_final_rows = [
        {
            "id": r["id"],
            "messages": [
                {
                    "role": "assistant",
                    "content": "\n\n".join(
                        f"```svelte\n<!-- {rel} -->\n{body}\n```"
                        for rel, body in sorted(final_files_by_id[r["id"]].items())
                    ),
                }
            ],
        }
        for r in rows
    ]
    _, dedup_final_stats = cluster_dedup_rows(synthetic_final_rows, threshold=0.70, max_per_cluster=1)
    assert dedup_final_stats["clone_ratio"] == 1.0 and dedup_final_stats["unique_code_clusters"] == 24, (
        f"final code clone_ratio != 1.0: {dedup_final_stats}"
    )

    # 6. Qwen3.8 SFT trajectory encoding check (require_nonempty_think=True, 0 errors)
    from vlm_trajectory_format import encode_sft_example, load_qwen38_processor, verify_chat_template_pin  # noqa: E402

    verify_chat_template_pin(PROC_DIR)
    proc = load_qwen38_processor(PROC_DIR)
    tok_counts: list[int] = []
    sup_toks = 0
    for r in rows:
        enc = encode_sft_example(proc, r, max_seq_len=16384, image_root=REPO_ROOT, require_nonempty_think=True)
        ids = enc["input_ids"]
        tok_counts.append(len(ids) if isinstance(ids, list) else int(ids.shape[-1]))
        sup_toks += int(enc["supervised_token_count"])

    # 7. Write verified JSONL output
    write_jsonl(OUT_PATH, rows)

    summary = {
        "out_path": str(OUT_PATH),
        "rows": len(rows),
        "eval_buckets": dict(bucket_counts),
        "total_edit_file_ops": total_edits,
        "total_write_file_ops": total_writes,
        "svelte_compiler_checked": comp_report["total_compiled"],
        "svelte_compiler_passed": comp_report["passed"],
        "svelte_compiler_errors_and_warnings": 0,
        "validate_acp_row_errors": 0,
        "check_v9_policy_errors": 0,
        "zero_poison_errors": 0,
        "leakage_firewall_passed": True,
        "cluster_dedup_rows": dedup_rows_stats,
        "cluster_dedup_final_code": dedup_final_stats,
        "encode_sft_errors": 0,
        "max_seq_tokens": max(tok_counts),
        "min_seq_tokens": min(tok_counts),
        "total_supervised_tokens": sup_toks,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    print("[PACK_ACP_HANDOFF_VERIFIED_OK]", json.dumps(summary, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
