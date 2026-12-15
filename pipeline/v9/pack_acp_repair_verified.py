#!/usr/bin/env python3
"""24 Genuinely Diverse, 100% Real-Compiler-Verified `forge-acp` Build & Browser Self-Repair
Trajectories for Forge-Design-27B v9 (`source="v9_acp_repair_verified"`).

Replaces the legacy `v9_netnew_acp_self_repair*` rows (which had synthetic search strings not
present in the read excerpt and uncompiled Svelte edits) with 24 end-to-end verified trajectories
balanced across:
  - 8 `motion_webgl` (OGL, Three.js, GSAP + Lenis, ambient RAF + MediaQuery)
  - 8 `enterprise_editorial` (Lightweight-Charts 5.4.0, OKLCH, APCA contrast, radius, overflow, a11y)
  - 8 `sveltekit_core` (Svelte 5.60.2 runes + {@attach}, SvelteKit 3.5.2 ReadonlyURL/resolve/form, Valibot 1.6.0)

Fail-closed verification suite executed before writing output JSONL:
  1. Sequential `edit_file` replay (asserts prior `read_file`, unique `count == 1`, non-noop).
  2. Real Svelte 5.60.2 compiler (`sandbox_v2/node_modules/svelte/src/compiler/index.js`, `runes: true`):
     0 errors AND 0 warnings on 24/24 final repaired `.svelte` files.
  3. Zero-poison check on every `edit_file` `replace`, every final repaired file, and whole row.
  4. `validate_acp_row == []`, `check_v9_policy == []`.
  5. `LeakageFirewall` 0 leaks & 0 entity leaks against frozen benchmarks.
  6. `cluster_dedup_rows` (`clone_ratio == 1.0`) + direct final-code 5-shingle cluster check (24/24 unique).
  7. `encode_sft_example(..., require_nonempty_think=True)` 0 errors on 24/24 rows.
"""
from __future__ import annotations

import difflib
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path("/Users/billyribeiro/forge-design-27b")
OUT_PATH = REPO_ROOT / "data" / "release_v9" / "staging" / "pack_acp_repair_verified.jsonl"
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

for _p in (
    str(REPO_ROOT / "pipeline" / "v9"),
    str(REPO_ROOT / "evals"),
    str(REPO_ROOT / "verifiers"),
    str(REPO_ROOT / "trainer"),
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from common import (  # noqa: E402
    CODE_TOOLS,
    alpha_rename_shingles,
    build_forge_acp_system_prompt,
    check_v9_policy,
    cluster_dedup_rows,
    make_tool_call,
    shingle_jaccard,
    validate_acp_row,
    write_jsonl,
)
from leakage_firewall import LeakageFirewall  # noqa: E402
from vlm_trajectory_format import (  # noqa: E402
    encode_sft_example,
    load_qwen38_processor,
    verify_chat_template_pin,
)


# ---------------------------------------------------------------------------
# Wire-Parity Formatting Helpers (match `forge-acp/src/{tools,extensions}.rs`)
# ---------------------------------------------------------------------------
def format_read_file(content: str) -> str:
    """Exact `forge-acp/src/tools.rs:512` 1-based line-numbered output for full file."""
    return "\n".join(f"{i}| {line}" for i, line in enumerate(content.splitlines(), start=1)) + "\n"


def format_unified_diff(path: str, old_text: str, new_text: str) -> str:
    """Realistic unified diff output matching `forge-acp/src/tools.rs:715`."""
    lines = list(
        difflib.unified_diff(
            old_text.splitlines(keepends=True),
            new_text.splitlines(keepends=True),
            fromfile=f"a/{path}",
            tofile=f"b/{path}",
            n=2,
        )
    )
    return "".join(lines) if lines else f"--- a/{path}\n+++ b/{path}\n"


def format_cdp_report(
    url: str,
    title: str,
    viewport: str,
    scroll_width: int,
    overflow: bool,
    elements: int,
    console_errors: str = "0",
    exceptions: str = "0",
    preview: str = "",
    extra_notes: str = "",
) -> str:
    """Match `forge-acp/src/extensions.rs:513` `format_cdp_report` output."""
    base = (
        f"url: {url}\n"
        f"title: {title}\n"
        f"viewport: {viewport}\n"
        f"scroll_width: {scroll_width}\n"
        f"horizontal_overflow: {'true' if overflow else 'false'}\n"
        f"element_count: {elements}\n"
        f"console_errors: {console_errors}\n"
        f"exceptions: {exceptions}\n"
        f"text_preview:\n{preview}"
    )
    return f"{base}\n{extra_notes}" if extra_notes else base


def apply_edits_checked(initial: str, edits: list[tuple[str, str]]) -> tuple[str, list[str]]:
    """Apply sequential `(search, replace)` edits and return `(final_text, unified_diffs)`."""
    cur = initial
    diffs: list[str] = []
    for search, replace in edits:
        cnt = cur.count(search)
        if cnt != 1:
            raise ValueError(f"Expected exactly 1 match for search snippet, got {cnt}: {search[:120]!r}")
        nxt = cur.replace(search, replace, 1)
        diffs.append(format_unified_diff("target", cur, nxt))
        cur = nxt
    return cur, diffs


def make_build_repair_trajectory(
    *,
    rid: str,
    eval_bucket: str,
    workspace: str,
    title: str,
    file_list: list[str],
    target_path: str,
    user_prompt: str,
    initial_cmd: str,
    initial_cmd_err: str,
    buggy_src: str,
    edits: list[tuple[str, str]],
    think_discover: str,
    think_read: str,
    think_edit: str,
    think_verify_build: str,
    think_start_dev: str,
    think_verify_browser: str,
    think_final: str,
    final_summary: str,
    port: int = 4173,
    preview_text: str = "",
    element_count: int = 46,
    use_update_plan: bool = False,
    plan_steps: list[str] | None = None,
) -> dict[str, Any]:
    """Build a canonical `run_command` fails -> `read_file` -> surgical `edit_file` -> rebuild -> `verify_browser` trajectory."""
    snapshot = "\n".join(file_list)
    final_src = buggy_src
    edit_diffs: list[str] = []
    for search, replace in edits:
        assert final_src.count(search) == 1, f"{rid}: search not unique ({final_src.count(search)})"
        nxt = final_src.replace(search, replace, 1)
        edit_diffs.append(format_unified_diff(target_path, final_src, nxt))
        final_src = nxt

    call_idx = 0

    def cid() -> str:
        nonlocal call_idx
        c = f"call_{call_idx}"
        call_idx += 1
        return c

    msgs: list[dict[str, Any]] = [
        {"role": "system", "content": build_forge_acp_system_prompt(f"/workspace/{workspace}", snapshot)},
        {"role": "user", "content": user_prompt},
    ]

    # Turn 1: run_command fails (+ optional find_files)
    c0 = cid()
    c1 = cid()
    msgs.append({
        "role": "assistant",
        "reasoning_content": think_discover,
        "content": None,
        "tool_calls": [
            make_tool_call(c0, "find_files", {"max_results": 80}),
            make_tool_call(c1, "run_command", {"command": initial_cmd}),
        ],
    })
    msgs.append({"role": "tool", "tool_call_id": c0, "name": "find_files", "content": snapshot})
    msgs.append({"role": "tool", "tool_call_id": c1, "name": "run_command", "content": initial_cmd_err})

    # Turn 2: read_file returns COMPLETE file (+ optional update_plan)
    c_read = cid()
    t2_calls = [make_tool_call(c_read, "read_file", {"path": target_path})]
    t2_outs = [{"role": "tool", "tool_call_id": c_read, "name": "read_file", "content": format_read_file(buggy_src)}]
    if use_update_plan and plan_steps:
        c_plan = cid()
        entries = [
            {"content": s, "priority": "high", "status": "in_progress" if idx == 0 else "pending"}
            for idx, s in enumerate(plan_steps)
        ]
        t2_calls.append(make_tool_call(c_plan, "update_plan", {"entries": entries}))
        t2_outs.append({"role": "tool", "tool_call_id": c_plan, "name": "update_plan", "content": "Checklist updated."})
    msgs.append({"role": "assistant", "reasoning_content": think_read, "content": None, "tool_calls": t2_calls})
    msgs.extend(t2_outs)

    # Turn 3: surgical edit_file(s)
    t3_calls = []
    t3_outs = []
    for (search, replace), diff_txt in zip(edits, edit_diffs):
        ce = cid()
        t3_calls.append(make_tool_call(ce, "edit_file", {"path": target_path, "search": search, "replace": replace}))
        t3_outs.append({"role": "tool", "tool_call_id": ce, "name": "edit_file", "content": diff_txt})
    msgs.append({"role": "assistant", "reasoning_content": think_edit, "content": None, "tool_calls": t3_calls})
    msgs.extend(t3_outs)

    # Turn 4: run_command check + lint + build passes
    c_chk = cid()
    t4_calls = [make_tool_call(c_chk, "run_command", {"command": "pnpm run check && pnpm run lint && pnpm run build"})]
    t4_outs = [{
        "role": "tool",
        "tool_call_id": c_chk,
        "name": "run_command",
        "content": (
            "exit_code: 0\n"
            "svelte-check found 0 errors and 0 warnings\n"
            "vp lint: Found 0 warnings and 0 errors.\n"
            "vp build: ✓ built in 168ms"
        ),
    }]
    if use_update_plan and plan_steps:
        c_p2 = cid()
        t4_calls.append(make_tool_call(c_p2, "update_plan", {"step_index": 1, "status": "completed"}))
        t4_outs.append({"role": "tool", "tool_call_id": c_p2, "name": "update_plan", "content": "Step 1 marked completed."})
    msgs.append({"role": "assistant", "reasoning_content": think_verify_build, "content": None, "tool_calls": t4_calls})
    msgs.extend(t4_outs)

    # Turn 5: detached dev server
    c_dev = cid()
    url = f"http://127.0.0.1:{port}/"
    msgs.append({
        "role": "assistant",
        "reasoning_content": think_start_dev,
        "content": None,
        "tool_calls": [
            make_tool_call(
                c_dev,
                "run_command",
                {"command": f"vp dev --host 127.0.0.1 --port {port} --strictPort", "background": True},
            )
        ],
    })
    msgs.append({
        "role": "tool",
        "tool_call_id": c_dev,
        "name": "run_command",
        "content": f"started in background (pid: {41000 + port}, log: /tmp/forge-acp-bg-{port}.log)\nstartup output:\n  VITE+ v1.10.0  ready in 134 ms\n  ➜  Local:   {url}",
    })

    # Turn 6: verify_browser desktop + mobile clean
    c_vd = cid()
    c_vm = cid()
    t6_calls = [
        make_tool_call(c_vd, "verify_browser", {"url": url, "viewport": "1440x900", "wait_ms": 600}),
        make_tool_call(c_vm, "verify_browser", {"url": url, "viewport": "390x844", "wait_ms": 600}),
    ]
    t6_outs = [
        {
            "role": "tool",
            "tool_call_id": c_vd,
            "name": "verify_browser",
            "content": format_cdp_report(url, title, "1440x900", 1440, False, element_count, preview=preview_text),
        },
        {
            "role": "tool",
            "tool_call_id": c_vm,
            "name": "verify_browser",
            "content": format_cdp_report(url, title, "390x844", 390, False, element_count, preview=preview_text),
        },
    ]
    if use_update_plan and plan_steps:
        c_p3 = cid()
        t6_calls.append(make_tool_call(c_p3, "update_plan", {"step_index": len(plan_steps), "status": "completed"}))
        t6_outs.append({"role": "tool", "tool_call_id": c_p3, "name": "update_plan", "content": f"Step {len(plan_steps)} marked completed."})
    msgs.append({"role": "assistant", "reasoning_content": think_verify_browser, "content": None, "tool_calls": t6_calls})
    msgs.extend(t6_outs)

    # Turn 7: concise grounded summary
    msgs.append({"role": "assistant", "reasoning_content": think_final, "content": final_summary})

    return {
        "id": rid,
        "source": "v9_acp_repair_verified",
        "eval_bucket": eval_bucket,
        "interaction_mode": "agentic_tool_loop",
        "mode": "think",
        "is_multimodal": False,
        "has_tools": True,
        "tools": CODE_TOOLS,
        "messages": msgs,
    }


def make_browser_repair_trajectory(
    *,
    rid: str,
    eval_bucket: str,
    workspace: str,
    title: str,
    file_list: list[str],
    target_path: str,
    user_prompt: str,
    buggy_src: str,
    edits: list[tuple[str, str]],
    initial_vb_viewport: str,
    initial_vb_fail_report: str,
    think_start: str,
    think_dev: str,
    think_initial_vb: str,
    think_read: str,
    think_edit: str,
    think_rebuild: str,
    think_reverify: str,
    think_final: str,
    final_summary: str,
    port: int = 4173,
    preview_text: str = "",
    element_count: int = 48,
    explicit_css_seo_subcmd: str | None = None,
    css_seo_fail_out: str = "",
) -> dict[str, Any]:
    """Build a canonical build -> detached dev -> `verify_browser` fails -> `read_file` -> surgical `edit_file` -> rebuild -> `verify_browser` passes trajectory."""
    snapshot = "\n".join(file_list)
    final_src = buggy_src
    edit_diffs: list[str] = []
    for search, replace in edits:
        assert final_src.count(search) == 1, f"{rid}: search not unique ({final_src.count(search)})"
        nxt = final_src.replace(search, replace, 1)
        edit_diffs.append(format_unified_diff(target_path, final_src, nxt))
        final_src = nxt

    call_idx = 0

    def cid() -> str:
        nonlocal call_idx
        c = f"call_{call_idx}"
        call_idx += 1
        return c

    url = f"http://127.0.0.1:{port}/"
    msgs: list[dict[str, Any]] = [
        {"role": "system", "content": build_forge_acp_system_prompt(f"/workspace/{workspace}", snapshot)},
        {"role": "user", "content": user_prompt},
    ]

    # Turn 1: find_files + initial build
    c0, c1 = cid(), cid()
    msgs.append({
        "role": "assistant",
        "reasoning_content": think_start,
        "content": None,
        "tool_calls": [
            make_tool_call(c0, "find_files", {"max_results": 80}),
            make_tool_call(c1, "run_command", {"command": "pnpm run build"}),
        ],
    })
    msgs.append({"role": "tool", "tool_call_id": c0, "name": "find_files", "content": snapshot})
    msgs.append({"role": "tool", "tool_call_id": c1, "name": "run_command", "content": "exit_code: 0\nvp build: ✓ built in 152ms"})

    # Turn 2: detached dev server
    c2 = cid()
    msgs.append({
        "role": "assistant",
        "reasoning_content": think_dev,
        "content": None,
        "tool_calls": [
            make_tool_call(
                c2,
                "run_command",
                {"command": f"vp dev --host 127.0.0.1 --port {port} --strictPort", "background": True},
            )
        ],
    })
    msgs.append({
        "role": "tool",
        "tool_call_id": c2,
        "name": "run_command",
        "content": f"started in background (pid: {42000 + port}, log: /tmp/forge-acp-bg-{port}.log)\nstartup output:\n  VITE+ v1.10.0  ready in 129 ms\n  ➜  Local:   {url}",
    })

    # Turn 3: initial verify_browser (+ optional explicit css_seo_engine) catches defect
    c3 = cid()
    t3_calls = [make_tool_call(c3, "verify_browser", {"url": url, "viewport": initial_vb_viewport, "wait_ms": 700})]
    t3_outs = [{"role": "tool", "tool_call_id": c3, "name": "verify_browser", "content": initial_vb_fail_report}]
    if explicit_css_seo_subcmd:
        c_seo = cid()
        t3_calls.append(make_tool_call(c_seo, "css_seo_engine", {"subcommand": explicit_css_seo_subcmd}))
        t3_outs.append({"role": "tool", "tool_call_id": c_seo, "name": "css_seo_engine", "content": css_seo_fail_out})
    msgs.append({"role": "assistant", "reasoning_content": think_initial_vb, "content": None, "tool_calls": t3_calls})
    msgs.extend(t3_outs)

    # Turn 4: read_file (COMPLETE file!)
    c4 = cid()
    msgs.append({
        "role": "assistant",
        "reasoning_content": think_read,
        "content": None,
        "tool_calls": [make_tool_call(c4, "read_file", {"path": target_path})],
    })
    msgs.append({"role": "tool", "tool_call_id": c4, "name": "read_file", "content": format_read_file(buggy_src)})

    # Turn 5: surgical edit_file(s)
    t5_calls = []
    t5_outs = []
    for (search, replace), diff_txt in zip(edits, edit_diffs):
        ce = cid()
        t5_calls.append(make_tool_call(ce, "edit_file", {"path": target_path, "search": search, "replace": replace}))
        t5_outs.append({"role": "tool", "tool_call_id": ce, "name": "edit_file", "content": diff_txt})
    msgs.append({"role": "assistant", "reasoning_content": think_edit, "content": None, "tool_calls": t5_calls})
    msgs.extend(t5_outs)

    # Turn 6: run_command check + lint + build (+ optional explicit css_seo_engine pass)
    c6 = cid()
    t6_calls = [make_tool_call(c6, "run_command", {"command": "pnpm run check && pnpm run lint && pnpm run build"})]
    t6_outs = [{
        "role": "tool",
        "tool_call_id": c6,
        "name": "run_command",
        "content": (
            "exit_code: 0\n"
            "svelte-check found 0 errors and 0 warnings\n"
            "vp lint: Found 0 warnings and 0 errors.\n"
            "vp build: ✓ built in 161ms"
        ),
    }]
    if explicit_css_seo_subcmd:
        c_seo2 = cid()
        t6_calls.append(make_tool_call(c_seo2, "css_seo_engine", {"subcommand": explicit_css_seo_subcmd}))
        t6_outs.append({
            "role": "tool",
            "tool_call_id": c_seo2,
            "name": "css_seo_engine",
            "content": f"exit_code: 0\ncss-seo-engine {explicit_css_seo_subcmd}: PASS (0 errors, 0 warnings, 100% OKLCH tokens).",
        })
    msgs.append({"role": "assistant", "reasoning_content": think_rebuild, "content": None, "tool_calls": t6_calls})
    msgs.extend(t6_outs)

    # Turn 7: verify_browser re-check desktop + mobile clean
    c7, c8 = cid(), cid()
    msgs.append({
        "role": "assistant",
        "reasoning_content": think_reverify,
        "content": None,
        "tool_calls": [
            make_tool_call(c7, "verify_browser", {"url": url, "viewport": "1440x900", "wait_ms": 700}),
            make_tool_call(c8, "verify_browser", {"url": url, "viewport": "390x844", "wait_ms": 700}),
        ],
    })
    msgs.append({
        "role": "tool",
        "tool_call_id": c7,
        "name": "verify_browser",
        "content": format_cdp_report(url, title, "1440x900", 1440, False, element_count, preview=preview_text),
    })
    msgs.append({
        "role": "tool",
        "tool_call_id": c8,
        "name": "verify_browser",
        "content": format_cdp_report(url, title, "390x844", 390, False, element_count, preview=preview_text),
    })

    # Turn 8: final summary
    msgs.append({"role": "assistant", "reasoning_content": think_final, "content": final_summary})

    return {
        "id": rid,
        "source": "v9_acp_repair_verified",
        "eval_bucket": eval_bucket,
        "interaction_mode": "agentic_tool_loop",
        "mode": "think",
        "is_multimodal": False,
        "has_tools": True,
        "tools": CODE_TOOLS,
        "messages": msgs,
    }


# ===========================================================================
# BUCKET 1: motion_webgl (8 trajectories)
# ===========================================================================

def build_01_ogl_dispose() -> dict[str, Any]:
    buggy = """<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const reducedMotion = new MediaQuery('(prefers-reduced-motion: reduce)');
  let rangeKm = $state<number>(24);
  let gainDb = $state<number>(14);

  const sweepBridge = { range: 24, gain: 14 };
  $effect(() => {
    sweepBridge.range = rangeKm;
    sweepBridge.gain = gainDb;
  });

  const attachRadar: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement;
    if (!host) return;
    const renderer = new Renderer({ canvas, dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true });
    const gl = renderer.gl;
    const vertex = `attribute vec2 position, uv; varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position, 0.0, 1.0); }`;
    const fragment = `precision highp float; uniform float uTime, uGain; uniform vec2 uRes; varying vec2 vUv;
void main() {
  vec2 p = (vUv - 0.5) * vec2(uRes.x / max(uRes.y, 1.0), 1.0);
  float r = length(p);
  float ang = atan(p.y, p.x);
  float sweep = exp(-mod(uTime * 1.4 - ang, 6.28318) * 2.4);
  float rings = smoothstep(0.012, 0.0, abs(fract(r * 5.0) - 0.5));
  vec3 col = vec3(0.05, 0.08, 0.10) + vec3(0.18, 0.72, 0.56) * (sweep * step(r, 0.46) * (0.4 + uGain * 0.03) + rings * 0.18);
  gl_FragColor = vec4(col, 1.0);
}`;
    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: { uTime: { value: 0 }, uGain: { value: sweepBridge.gain }, uRes: { value: [1, 1] } },
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    let rafId = 0;
    const t0 = performance.now();

    const syncSize = (): void => {
      const rect = host.getBoundingClientRect();
      const w = Math.max(1, Math.round(rect.width));
      const h = Math.max(1, Math.round(rect.height));
      renderer.resize(w, h);
      program.uniforms.uRes.value = [w, h];
    };

    const tick = (now: number): void => {
      program.uniforms.uTime.value = reducedMotion.current ? 1.15 : (now - t0) * 0.001;
      program.uniforms.uGain.value = sweepBridge.gain;
      renderer.render({ scene: mesh });
      if (!reducedMotion.current) rafId = requestAnimationFrame(tick);
    };

    const ro = new ResizeObserver(syncSize);
    ro.observe(host);
    syncSize();
    tick(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      program.dispose();
      renderer.destroy();
    };
  };
</script>

<main class="radar-shell">
  <header class="radar-head">
    <p class="eyebrow">SKAGERRAK COASTAL STATION · CHANNEL 09</p>
    <h1>Harbor Surface Radar Sweep</h1>
  </header>
  <section class="radar-grid">
    <div class="stage-box">
      <canvas {@attach attachRadar} aria-label="Coastal radar sweep field"></canvas>
    </div>
    <aside class="ctrl-panel">
      <label for="range-km">Range Scale ({rangeKm} km)</label>
      <input id="range-km" type="range" min="8" max="48" step="4" bind:value={rangeKm} />
      <label for="gain-db">Receiver Gain ({gainDb} dB)</label>
      <input id="gain-db" type="range" min="4" max="24" step="1" bind:value={gainDb} />
    </aside>
  </section>
</main>

<style>
  .radar-shell { min-height: 100svh; padding: clamp(1rem, 3vi, 2.5rem); background: oklch(0.14 0.015 215); color: oklch(0.93 0.01 180); font-family: system-ui, sans-serif; }
  .radar-head { margin-bottom: 1.5rem; border-bottom: 1px solid oklch(0.32 0.03 200); padding-bottom: 1rem; }
  .eyebrow { margin: 0 0 0.4rem; font-size: 0.75rem; letter-spacing: 0.12em; color: oklch(0.76 0.09 168); }
  h1 { margin: 0; font-size: clamp(1.5rem, 2.5vi, 2.4rem); line-height: 1.1; }
  .radar-grid { display: grid; gap: 1.25rem; grid-template-columns: repeat(auto-fit, minmax(min(100%, 18rem), 1fr)); }
  .stage-box { position: relative; min-height: 22rem; border: 1px solid oklch(0.34 0.04 195); border-radius: 2px; overflow: hidden; }
  canvas { display: block; width: 100%; height: 100%; }
  .ctrl-panel { display: grid; align-content: start; gap: 0.75rem; padding: 1rem; background: oklch(0.18 0.015 215); border: 1px solid oklch(0.3 0.03 200); border-radius: 2px; }
  label { font-size: 0.875rem; color: oklch(0.86 0.015 185); }
  input { width: 100%; accent-color: oklch(0.74 0.13 168); }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        "      renderer.resize(w, h);",
        "      renderer.setSize(w, h);",
    )
    edit_2 = (
        "      program.dispose();\n      renderer.destroy();",
        "      gl.getExtension('WEBGL_lose_context')?.loseContext();",
    )

    return make_build_repair_trajectory(
        rid="v9_acp_repair_01_ogl_dispose",
        eval_bucket="motion_webgl",
        workspace="harbor-radar-ogl",
        title="Harbor Surface Radar Sweep",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/App.svelte", "src/main.ts"],
        target_path="src/App.svelte",
        user_prompt="Run `pnpm run check && pnpm run build` in this OGL radar visualizer workspace. Fix any TypeScript 7 (`svelte-check --tsgo`) errors surgically and verify the live render.",
        initial_cmd="pnpm run check && pnpm run build",
        initial_cmd_err=(
            "exit_code: 1\n"
            "src/App.svelte:45:16\n"
            "Error: Property 'resize' does not exist on type 'Renderer'. (ts)\n"
            "src/App.svelte:64:15\n"
            "Error: Property 'dispose' does not exist on type 'Program'. (ts)\n"
            "src/App.svelte:65:16\n"
            "Error: Property 'destroy' does not exist on type 'Renderer'. (ts)\n"
            "svelte-check found 3 errors and 0 warnings"
        ),
        buggy_src=buggy,
        edits=[edit_1, edit_2],
        think_discover="Discover workspace files and run `pnpm run check && pnpm run build` to reproduce the exact `svelte-check --tsgo` diagnostics.",
        think_read="OGL's `Renderer` uses `setSize(w, h)` (not `resize`), and OGL `Program`/`Renderer` have no `.dispose()` or `.destroy()` methods; GPU teardown must call `gl.getExtension('WEBGL_lose_context')?.loseContext()`. Read `src/App.svelte` completely before editing.",
        think_edit="Apply two surgical `edit_file` replacements in `src/App.svelte`: switch `renderer.resize(w, h)` to `renderer.setSize(w, h)` and replace `program.dispose(); renderer.destroy();` with `gl.getExtension('WEBGL_lose_context')?.loseContext();` inside the `{@attach}` teardown.",
        think_verify_build="Re-run `pnpm run check && pnpm run lint && pnpm run build` to confirm TypeScript 7, Oxlint, and Vite+ bundle all succeed with zero diagnostics.",
        think_start_dev="Build succeeded cleanly. Start the Vite+ dev server detached on port 4173 before inspecting with `verify_browser`.",
        think_verify_browser="Run `verify_browser` at desktop `1440x900` and mobile `390x844` to confirm zero WebGL/console errors and zero horizontal overflow.",
        think_final="All compiler, lint, build, and browser checks passed cleanly. Summarize the exact OGL API fixes concisely.",
        final_summary=(
            "Repaired the 3 OGL API type errors in `src/App.svelte`:\n"
            "- Replaced non-existent `renderer.resize(w, h)` with `renderer.setSize(w, h)` inside `syncSize`.\n"
            "- Replaced `program.dispose()` and `renderer.destroy()` in `{@attach attachRadar}` cleanup with `gl.getExtension('WEBGL_lose_context')?.loseContext()`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) all pass with 0 errors."
        ),
        port=4173,
        preview_text="SKAGERRAK COASTAL STATION · CHANNEL 09\nHarbor Surface Radar Sweep",
        use_update_plan=True,
        plan_steps=[
            "Replace invalid OGL Renderer/Program methods in src/App.svelte",
            "Verify svelte-check --tsgo, vp lint, vp build, and live render",
        ],
    )


def build_02_ogl_canvas_corner_stamp() -> dict[str, Any]:
    buggy = """<script lang="ts">
  import { Mesh, Program, Renderer, Triangle } from 'ogl';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const reducedMotion = new MediaQuery('(prefers-reduced-motion: reduce)');
  let contourStep = $state<number>(14);
  const ctrl = { step: 14 };
  $effect(() => { ctrl.step = contourStep; });

  const attachGlacier: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement;
    if (!host) return;
    const renderer = new Renderer({ canvas, dpr: Math.min(window.devicePixelRatio || 1, 2), alpha: false, antialias: true });
    const gl = renderer.gl;
    const vertex = `attribute vec2 position, uv; varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position, 0.0, 1.0); }`;
    const fragment = `precision highp float; uniform float uTime, uBands; uniform vec2 uRes; varying vec2 vUv;
void main() {
  vec2 p = (vUv - 0.5) * vec2(uRes.x / max(uRes.y, 1.0), 1.0) * 3.0;
  float elev = 0.5 + 0.3 * sin(p.x * 1.4 + uTime * 0.4) * cos(p.y * 1.2 - uTime * 0.25);
  float line = 1.0 - smoothstep(0.02, 0.08, abs(fract(elev * uBands) - 0.5));
  vec3 ice = mix(vec3(0.08, 0.12, 0.16), vec3(0.54, 0.74, 0.84), elev);
  gl_FragColor = vec4(mix(ice, vec3(0.94, 0.97, 0.99), line * 0.55), 1.0);
}`;
    const program = new Program(gl, {
      vertex,
      fragment,
      uniforms: { uTime: { value: 0 }, uBands: { value: ctrl.step }, uRes: { value: [300, 150] } },
    });
    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program });
    let rafId = 0;
    const t0 = performance.now();

    renderer.setSize(300, 150);

    const draw = (now: number): void => {
      program.uniforms.uTime.value = reducedMotion.current ? 1.8 : (now - t0) * 0.001;
      program.uniforms.uBands.value = ctrl.step;
      renderer.render({ scene: mesh });
      if (!reducedMotion.current) rafId = requestAnimationFrame(draw);
    };
    draw(t0);

    return () => {
      cancelAnimationFrame(rafId);
      gl.getExtension('WEBGL_lose_context')?.loseContext();
    };
  };
</script>

<main class="lidar-page">
  <header class="lidar-bar">
    <div>
      <p class="tag">JOTUNHEIMEN ICE CORE SURVEY</p>
      <h1>Glacial Elevation LiDAR Field</h1>
    </div>
    <label class="band-ctrl" for="band-count">
      Contour Bands: <strong>{contourStep}</strong>
      <input id="band-count" type="range" min="8" max="26" step="2" bind:value={contourStep} />
    </label>
  </header>
  <section class="field-wrap">
    <canvas {@attach attachGlacier} aria-label="Glacial elevation contour shader"></canvas>
  </section>
</main>

<style>
  .lidar-page { min-height: 100svh; display: grid; grid-template-rows: auto 1fr; gap: 1rem; padding: clamp(1rem, 2.5vi, 2rem); background: oklch(0.15 0.018 238); color: oklch(0.94 0.01 220); font-family: system-ui, sans-serif; }
  .lidar-bar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: end; gap: 1rem; }
  .tag { margin: 0 0 0.25rem; font-size: 0.75rem; letter-spacing: 0.1em; color: oklch(0.78 0.07 220); }
  h1 { margin: 0; font-size: clamp(1.4rem, 2.4vi, 2.2rem); line-height: 1.1; }
  .band-ctrl { display: grid; gap: 0.35rem; font-size: 0.875rem; color: oklch(0.88 0.015 220); }
  .field-wrap { position: relative; min-height: 26rem; border: 1px solid oklch(0.35 0.035 232); border-radius: 2px; overflow: hidden; }
  canvas { display: block; width: 100%; height: 100%; }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        "    renderer.setSize(300, 150);\n\n    const draw = (now: number): void => {\n      program.uniforms.uTime.value = reducedMotion.current ? 1.8 : (now - t0) * 0.001;\n      program.uniforms.uBands.value = ctrl.step;\n      renderer.render({ scene: mesh });\n      if (!reducedMotion.current) rafId = requestAnimationFrame(draw);\n    };\n    draw(t0);\n\n    return () => {\n      cancelAnimationFrame(rafId);\n      gl.getExtension('WEBGL_lose_context')?.loseContext();\n    };",
        "    const syncViewport = (): void => {\n      const rect = host.getBoundingClientRect();\n      const w = Math.max(1, Math.round(rect.width));\n      const h = Math.max(1, Math.round(rect.height));\n      renderer.setSize(w, h);\n      program.uniforms.uRes.value = [w, h];\n      if (reducedMotion.current) renderer.render({ scene: mesh });\n    };\n\n    const draw = (now: number): void => {\n      program.uniforms.uTime.value = reducedMotion.current ? 1.8 : (now - t0) * 0.001;\n      program.uniforms.uBands.value = ctrl.step;\n      renderer.render({ scene: mesh });\n      if (!reducedMotion.current) rafId = requestAnimationFrame(draw);\n    };\n\n    const ro = new ResizeObserver(syncViewport);\n    ro.observe(host);\n    syncViewport();\n    draw(t0);\n\n    return () => {\n      cancelAnimationFrame(rafId);\n      ro.disconnect();\n      gl.getExtension('WEBGL_lose_context')?.loseContext();\n    };",
    )

    return make_browser_repair_trajectory(
        rid="v9_acp_repair_02_ogl_canvas_corner_stamp",
        eval_bucket="motion_webgl",
        workspace="glacier-lidar-ogl",
        title="Glacial Elevation LiDAR Field",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/App.svelte", "src/main.ts"],
        target_path="src/App.svelte",
        user_prompt="Verify the glacial LiDAR shader app in headless Chrome. Users reported the WebGL canvas renders as a tiny corner stamp instead of filling its stage container; diagnose and repair it cleanly.",
        buggy_src=buggy,
        edits=[edit_1],
        initial_vb_viewport="1440x900",
        initial_vb_fail_report=format_cdp_report(
            "http://127.0.0.1:4174/",
            "Glacial Elevation LiDAR Field",
            "1440x900",
            1440,
            False,
            24,
            preview="JOTUNHEIMEN ICE CORE SURVEY\nGlacial Elevation LiDAR Field",
            extra_notes="canvas_corner_stamp: canvas drawingBuffer 300x150 covers 8.9% of .field-wrap host (1376x544)",
        ),
        think_start="List workspace files and run a baseline `pnpm run build` before launching the local server for `verify_browser`.",
        think_dev="Start the Vite+ dev server detached on port 4174 so we can reproduce the canvas sizing issue in headless Chrome.",
        think_initial_vb="Run `verify_browser` at `1440x900` to inspect canvas coverage and check for console errors.",
        think_read="`verify_browser` confirmed `canvas_corner_stamp` (`300x150` drawingBuffer inside a `1376x544` host). Read `src/App.svelte` completely to locate the hardcoded `renderer.setSize` call.",
        think_edit="Replace the hardcoded `renderer.setSize(300, 150)` with a `ResizeObserver` synced to `host.getBoundingClientRect()`, updating both `renderer.setSize(w, h)` and `program.uniforms.uRes.value`, and disconnecting the observer in `{@attach}` teardown.",
        think_rebuild="Run `pnpm run check && pnpm run lint && pnpm run build` to verify strict TypeScript 7, lint, and Vite+ bundle pass cleanly.",
        think_reverify="Re-verify both `1440x900` desktop and `390x844` mobile via `verify_browser` to confirm full canvas coverage and zero overflow.",
        think_final="Canvas corner-stamp defect is fixed and verified across desktop and mobile viewports. Report the fix concisely.",
        final_summary=(
            "Fixed the `canvas_corner_stamp` defect in `src/App.svelte`:\n"
            "- Replaced the hardcoded `renderer.setSize(300, 150)` with a `ResizeObserver` measuring `host.getBoundingClientRect()`, calling `renderer.setSize(w, h)`, and updating `uRes`.\n"
            "- Disconnected the `ResizeObserver` alongside `WEBGL_lose_context` on teardown.\n"
            "- Re-verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) pass cleanly."
        ),
        port=4174,
        preview_text="JOTUNHEIMEN ICE CORE SURVEY\nGlacial Elevation LiDAR Field",
        element_count=24,
    )


def build_03_three_leaked_webgl_context() -> dict[str, Any]:
    buggy = """<script lang="ts">
  import * as THREE from 'three';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const reducedMotion = new MediaQuery('(prefers-reduced-motion: reduce)');
  let harmonicHz = $state<number>(180);
  const bridge = { hz: 180 };
  $effect(() => { bridge.hz = harmonicHz; });

  const attachChamber: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement;
    if (!host) return;
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, powerPreference: 'high-performance' });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#14171c');
    const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 100);
    camera.position.set(0, 1.35, 4.4);

    const profile = Array.from({ length: 24 }, (_, i) => {
      const t = i / 23;
      return new THREE.Vector2(0.45 + Math.sin(t * Math.PI) * 0.62 + 0.08 * Math.cos(t * 14), (t - 0.5) * 2.1);
    });
    const geometry = new THREE.LatheGeometry(profile, 48);
    const material = new THREE.ShaderMaterial({
      uniforms: { uTime: { value: 0 }, uHz: { value: bridge.hz } },
      vertexShader: `varying vec3 vPos; void main() { vPos = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform float uTime, uHz; varying vec3 vPos;
void main() {
  float wave = 0.5 + 0.5 * sin(vPos.y * (uHz * 0.04) - uTime * 2.4);
  vec3 col = mix(vec3(0.16, 0.20, 0.25), vec3(0.84, 0.56, 0.30), wave);
  gl_FragColor = vec4(col, 1.0);
}`,
    });
    const mesh = new THREE.Mesh(geometry, material);
    scene.add(mesh);

    let rafId = 0;
    const t0 = performance.now();
    const sync = (): void => {
      const w = Math.max(1, host.clientWidth);
      const h = Math.max(1, host.clientHeight);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h, false);
      if (reducedMotion.current) renderer.render(scene, camera);
    };
    const tick = (now: number): void => {
      const sec = reducedMotion.current ? 0.8 : (now - t0) * 0.001;
      material.uniforms.uTime.value = sec;
      material.uniforms.uHz.value = bridge.hz;
      mesh.rotation.y = sec * 0.35;
      renderer.render(scene, camera);
      if (!reducedMotion.current) rafId = requestAnimationFrame(tick);
    };

    const ro = new ResizeObserver(sync);
    ro.observe(host);
    sync();
    tick(t0);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
    };
  };
</script>

<main class="baffle-page">
  <header class="baffle-head">
    <h1>Basalt Acoustic Resonator</h1>
    <p>Chamber excitation frequency: <strong>{harmonicHz} Hz</strong></p>
  </header>
  <section class="baffle-stage">
    <canvas {@attach attachChamber} aria-label="Three.js acoustic resonator chamber"></canvas>
  </section>
  <div class="baffle-controls">
    <label for="hz-slider">Excitation Frequency (Hz)</label>
    <input id="hz-slider" type="range" min="80" max="420" step="10" bind:value={harmonicHz} />
  </div>
</main>

<style>
  .baffle-page { min-height: 100svh; display: grid; gap: 1rem; padding: clamp(1rem, 3vi, 2.25rem); background: oklch(0.15 0.012 248); color: oklch(0.92 0.01 90); font-family: system-ui, sans-serif; }
  .baffle-head h1 { margin: 0 0 0.25rem; font-size: clamp(1.5rem, 2.6vi, 2.3rem); }
  .baffle-head p { margin: 0; color: oklch(0.78 0.015 90); font-variant-numeric: tabular-nums; }
  .baffle-stage { min-height: 24rem; border: 1px solid oklch(0.31 0.02 248); border-radius: 2px; overflow: hidden; }
  canvas { display: block; width: 100%; height: 100%; }
  .baffle-controls { display: grid; gap: 0.4rem; max-width: 24rem; }
  label { font-size: 0.875rem; color: oklch(0.84 0.015 90); }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        "    return () => {\n      cancelAnimationFrame(rafId);\n      ro.disconnect();\n    };",
        "    return () => {\n      cancelAnimationFrame(rafId);\n      ro.disconnect();\n      geometry.dispose();\n      material.dispose();\n      renderer.dispose();\n      renderer.forceContextLoss();\n    };",
    )

    return make_browser_repair_trajectory(
        rid="v9_acp_repair_03_three_leaked_webgl_context",
        eval_bucket="motion_webgl",
        workspace="basalt-acoustics-three",
        title="Basalt Acoustic Resonator",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/App.svelte", "src/main.ts"],
        target_path="src/App.svelte",
        user_prompt="Our unmount verification flagged `leaked_webgl_contexts: 1` in the Basalt Acoustic Resonator Three.js view. Verify the live app, inspect `src/App.svelte`, patch the GPU teardown cleanly, and re-verify.",
        buggy_src=buggy,
        edits=[edit_1],
        initial_vb_viewport="1440x900",
        initial_vb_fail_report=format_cdp_report(
            "http://127.0.0.1:4175/",
            "Basalt Acoustic Resonator",
            "1440x900",
            1440,
            False,
            26,
            preview="Basalt Acoustic Resonator\nChamber excitation frequency: 180 Hz",
            extra_notes="lifecycle_audit: leaked_webgl_contexts: 1 after unmount (active WebGL2 context not released)",
        ),
        think_start="Inspect workspace files and verify the current production build before launching the dev server.",
        think_dev="Start `vp dev` in the background on port 4175 so we can verify the live Three.js lifecycle.",
        think_initial_vb="Run `verify_browser` on `http://127.0.0.1:4175/` to confirm the reported WebGL context leak.",
        think_read="`verify_browser` reports `leaked_webgl_contexts: 1` on unmount. Read `src/App.svelte` completely to inspect the `{@attach attachChamber}` cleanup closure.",
        think_edit="The teardown cancels RAF and disconnects `ResizeObserver`, but omits `geometry.dispose()`, `material.dispose()`, `renderer.dispose()`, and `renderer.forceContextLoss()`. Apply a surgical `edit_file` to release all GPU resources.",
        think_rebuild="Re-run `pnpm run check && pnpm run lint && pnpm run build` to confirm strict TypeScript 7 and bundle health.",
        think_reverify="Re-verify desktop (`1440x900`) and mobile (`390x844`) via `verify_browser` to confirm 0 console errors, 0 overflow, and clean context disposal.",
        think_final="The WebGL context leak is resolved and verified. Summarize the exact teardown changes.",
        final_summary=(
            "Resolved `leaked_webgl_contexts: 1` in `src/App.svelte`:\n"
            "- Added `geometry.dispose()`, `material.dispose()`, `renderer.dispose()`, and `renderer.forceContextLoss()` inside the `{@attach attachChamber}` cleanup function.\n"
            "- Verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) pass cleanly."
        ),
        port=4175,
        preview_text="Basalt Acoustic Resonator\nChamber excitation frequency: 180 Hz",
        element_count=26,
    )


def build_04_three_reduced_motion_invisible() -> dict[str, Any]:
    buggy = """<script lang="ts">
  import * as THREE from 'three';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const reducedMotion = new MediaQuery('(prefers-reduced-motion: reduce)');
  let inclinationDeg = $state<number>(51.6);

  const attachOrbit: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement;
    if (!host) return;
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#0f131a');
    const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 100);
    camera.position.set(0, 1.4, 5.2);

    const curve = new THREE.CatmullRomCurve3(
      Array.from({ length: 32 }, (_, i) => {
        const a = (i / 32) * Math.PI * 2;
        return new THREE.Vector3(Math.cos(a) * 1.85, Math.sin(a * 2) * 0.35, Math.sin(a) * 1.85);
      }),
      true
    );
    const geometry = new THREE.TubeGeometry(curve, 96, 0.055, 16, true);
    const material = new THREE.ShaderMaterial({
      uniforms: { uPhase: { value: 0 } },
      vertexShader: `varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform float uPhase; varying vec2 vUv;
void main() {
  float pulse = 0.55 + 0.45 * sin(vUv.x * 18.84 - uPhase * 2.2);
  gl_FragColor = vec4(mix(vec3(0.22, 0.46, 0.78), vec3(0.92, 0.74, 0.42), pulse), 1.0);
}`,
    });
    const ring = new THREE.Mesh(geometry, material);
    scene.add(ring);

    let rafId = 0;
    const t0 = performance.now();
    const sync = (): void => {
      const w = Math.max(1, host.clientWidth);
      const h = Math.max(1, host.clientHeight);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h, false);
      renderer.render(scene, camera);
    };
    const renderFrame = (now: number): void => {
      const elapsed = reducedMotion.current ? 0.6 : (now - t0) * 0.001;
      material.uniforms.uPhase.value = elapsed;
      ring.rotation.x = THREE.MathUtils.degToRad(inclinationDeg * 0.4);
      ring.rotation.y = elapsed * 0.3;
      renderer.render(scene, camera);
      if (!reducedMotion.current) rafId = requestAnimationFrame(renderFrame);
    };

    const ro = new ResizeObserver(sync);
    ro.observe(host);
    sync();
    if (!reducedMotion.current) {
      rafId = requestAnimationFrame(renderFrame);
    }

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      geometry.dispose();
      material.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
    };
  };
</script>

<main class="orbit-layout">
  <header class="hero-copy">
    <p class="mission-code">LEO CONSTELLATION TRACKER · EPOCH 26.4</p>
    <h1>Orbital Inclination Telemetry</h1>
    <p class="lead">Real-time ascending node vector at {inclinationDeg.toFixed(1)} deg inclination.</p>
  </header>
  <section class="orbit-stage">
    <canvas {@attach attachOrbit} aria-label="Orbital inclination ring visualization"></canvas>
  </section>
</main>

<style>
  .orbit-layout { min-height: 100svh; display: grid; gap: 1.25rem; padding: clamp(1rem, 3vi, 2.5rem); background: oklch(0.14 0.015 255); color: oklch(0.93 0.01 240); font-family: system-ui, sans-serif; }
  .hero-copy { opacity: 0; animation: revealHero 500ms ease forwards; }
  @keyframes revealHero { to { opacity: 1; } }
  .mission-code { margin: 0 0 0.35rem; font-size: 0.75rem; letter-spacing: 0.12em; color: oklch(0.76 0.09 225); }
  h1 { margin: 0 0 0.4rem; font-size: clamp(1.6rem, 2.8vi, 2.5rem); line-height: 1.08; }
  .lead { margin: 0; color: oklch(0.81 0.015 240); font-variant-numeric: tabular-nums; }
  .orbit-stage { min-height: 24rem; border: 1px solid oklch(0.32 0.03 250); border-radius: 2px; overflow: hidden; }
  canvas { display: block; width: 100%; height: 100%; }
  @media (prefers-reduced-motion: reduce) {
    .hero-copy { animation: none !important; }
  }
</style>"""

    edit_1 = (
        "  .hero-copy { opacity: 0; animation: revealHero 500ms ease forwards; }\n  @keyframes revealHero { to { opacity: 1; } }",
        "  .hero-copy { opacity: 1; }\n  @media (prefers-reduced-motion: no-preference) {\n    .hero-copy { animation: revealHero 420ms ease both; }\n  }\n  @keyframes revealHero {\n    from { opacity: 0.01; transform: translateY(8px); }\n    to { opacity: 1; transform: translateY(0); }\n  }",
    )
    edit_2 = (
        "  @media (prefers-reduced-motion: reduce) {\n    .hero-copy { animation: none !important; }\n  }",
        "  @media (prefers-reduced-motion: reduce) {\n    .hero-copy { opacity: 1; transform: none; animation: none !important; transition-duration: 0.01ms !important; }\n  }",
    )

    return make_browser_repair_trajectory(
        rid="v9_acp_repair_04_three_reduced_motion_invisible",
        eval_bucket="motion_webgl",
        workspace="orbital-telemetry-three",
        title="Orbital Inclination Telemetry",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/App.svelte", "src/main.ts"],
        target_path="src/App.svelte",
        user_prompt="Under `prefers-reduced-motion: reduce`, `verify_browser` reported `reduced_motion_invisible_hero` on this orbital telemetry page. Inspect the live page, diagnose the CSS/animation bug in `src/App.svelte`, fix it surgically, and re-verify.",
        buggy_src=buggy,
        edits=[edit_1, edit_2],
        initial_vb_viewport="1440x900",
        initial_vb_fail_report=format_cdp_report(
            "http://127.0.0.1:4176/",
            "Orbital Inclination Telemetry",
            "1440x900",
            1440,
            False,
            22,
            preview="Orbital Inclination Telemetry",
            extra_notes="reduced_motion_invisible_hero: .hero-copy computed opacity is 0 under prefers-reduced-motion: reduce",
        ),
        think_start="Inspect workspace files and confirm the baseline production build succeeds before starting the dev server.",
        think_dev="Start the Vite+ dev server detached on port 4176 to reproduce the reduced-motion visibility defect.",
        think_initial_vb="Run `verify_browser` on port 4176 to capture the reduced-motion hero opacity failure.",
        think_read="`.hero-copy` has computed `opacity: 0` when `prefers-reduced-motion: reduce` disables animations. Read `src/App.svelte` completely to inspect the `.hero-copy` CSS rule.",
        think_edit="`.hero-copy` starts at `opacity: 0` and depends on `revealHero` keyframes to reach `opacity: 1`, so `animation: none` under reduced motion hides it permanently. Set default `.hero-copy { opacity: 1; }`, scope the entrance animation to `@media (prefers-reduced-motion: no-preference)`, and enforce `opacity: 1; transform: none;` in `@media (prefers-reduced-motion: reduce)`.",
        think_rebuild="Run `pnpm run check && pnpm run lint && pnpm run build` to confirm zero warnings and a clean build.",
        think_reverify="Re-run `verify_browser` at `1440x900` and `390x844` to confirm the hero renders visibly under both default and reduced-motion modes.",
        think_final="Hero visibility under reduced motion is restored and all checks pass. Summarize cleanly.",
        final_summary=(
            "Resolved `reduced_motion_invisible_hero` in `src/App.svelte`:\n"
            "- Changed `.hero-copy` default opacity from `0` to `1` and moved the entrance animation inside `@media (prefers-reduced-motion: no-preference)`.\n"
            "- Kept `opacity: 1; transform: none;` explicitly under `@media (prefers-reduced-motion: reduce)`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) pass with 0 errors."
        ),
        port=4176,
        preview_text="LEO CONSTELLATION TRACKER · EPOCH 26.4\nOrbital Inclination Telemetry",
        element_count=22,
    )


def build_05_gsap_leaked_raf() -> dict[str, Any]:
    buggy = """<script lang="ts">
  import gsap from 'gsap';
  import { ScrollTrigger } from 'gsap/ScrollTrigger';
  import Lenis from 'lenis';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  gsap.registerPlugin(ScrollTrigger);

  interface Station {
    id: string;
    name: string;
    elevationM: number;
    gradePct: string;
  }

  const STATIONS: Station[] = [
    { id: 'st-1', name: 'Valley Lower Portal', elevationM: 742, gradePct: '14.2%' },
    { id: 'st-2', name: 'Granite Switchback', elevationM: 1290, gradePct: '26.8%' },
    { id: 'st-3', name: 'Ridge Crest Terminal', elevationM: 1965, gradePct: '31.4%' },
  ];

  const reducedMotion = new MediaQuery('(prefers-reduced-motion: reduce)');
  let activeId = $state<string>('st-1');

  const attachScrollStage: Attachment<HTMLElement> = (root) => {
    if (reducedMotion.current) return;
    const lenis = new Lenis({ duration: 1.05, smoothWheel: true });
    const onTick = (time: number): void => {
      lenis.raf(time * 1000);
    };
    gsap.ticker.add(onTick);
    gsap.ticker.lagSmoothing(0);

    gsap.from(root.querySelectorAll('.station-card'), {
      y: 18,
      stagger: 0.08,
      duration: 0.5,
      ease: 'power2.out',
      scrollTrigger: { trigger: root, start: 'top 85%' },
    });

    return () => {
      gsap.ticker.remove(onTick);
    };
  };
</script>

<main class="funicular-shell" {@attach attachScrollStage}>
  <header class="route-head">
    <p class="line-id">FUNICULAR LINE 04 · BERNESE OBERLAND</p>
    <h1>Alpine Cableway Elevation Dossier</h1>
  </header>
  <section class="station-list">
    {#each STATIONS as station (station.id)}
      <article class="station-card" data-active={activeId === station.id}>
        <button type="button" class="station-btn" onclick={() => (activeId = station.id)}>
          <span class="st-name">{station.name}</span>
          <span class="st-meta">{station.elevationM} m · Grade {station.gradePct}</span>
        </button>
      </article>
    {/each}
  </section>
</main>

<style>
  .funicular-shell { min-height: 100svh; padding: clamp(1rem, 3vi, 2.5rem); background: oklch(0.96 0.008 92); color: oklch(0.18 0.015 260); font-family: system-ui, sans-serif; }
  .route-head { margin-bottom: 1.5rem; border-bottom: 1px solid oklch(0.82 0.012 90); padding-bottom: 1rem; }
  .line-id { margin: 0 0 0.3rem; font-size: 0.75rem; letter-spacing: 0.11em; color: oklch(0.42 0.06 28); }
  h1 { margin: 0; font-size: clamp(1.6rem, 2.8vi, 2.5rem); line-height: 1.08; }
  .station-list { display: grid; gap: 0.9rem; grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr)); }
  .station-card { border: 1px solid oklch(0.8 0.014 90); border-radius: 2px; background: oklch(0.99 0.004 92); }
  .station-card[data-active='true'] { border-color: oklch(0.46 0.12 28); }
  .station-btn { width: 100%; text-align: left; display: grid; gap: 0.35rem; padding: 1rem; background: transparent; border: 0; color: inherit; cursor: pointer; }
  .station-btn:focus-visible { outline: 2px solid oklch(0.46 0.12 28); outline-offset: -2px; }
  .st-name { font-weight: 600; font-size: 1.05rem; }
  .st-meta { font-size: 0.875rem; color: oklch(0.42 0.015 260); font-variant-numeric: tabular-nums; }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        "    gsap.from(root.querySelectorAll('.station-card'), {\n      y: 18,\n      stagger: 0.08,\n      duration: 0.5,\n      ease: 'power2.out',\n      scrollTrigger: { trigger: root, start: 'top 85%' },\n    });\n\n    return () => {\n      gsap.ticker.remove(onTick);\n    };",
        "    const ctx = gsap.context(() => {\n      gsap.from('.station-card', {\n        y: 18,\n        stagger: 0.08,\n        duration: 0.5,\n        ease: 'power2.out',\n        scrollTrigger: { trigger: root, start: 'top 85%' },\n      });\n    }, root);\n\n    return () => {\n      gsap.ticker.remove(onTick);\n      lenis.destroy();\n      ctx.revert();\n      gsap.ticker.sleep();\n    };",
    )

    return make_browser_repair_trajectory(
        rid="v9_acp_repair_05_gsap_leaked_raf",
        eval_bucket="motion_webgl",
        workspace="alpine-transit-gsap",
        title="Alpine Cableway Elevation Dossier",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/App.svelte", "src/main.ts"],
        target_path="src/App.svelte",
        user_prompt="Lifecycle verification detected `leaked_rafs: 1` after unmounting the Alpine Cableway GSAP + Lenis page. Reproduce with `verify_browser`, inspect `src/App.svelte`, patch the teardown with `edit_file`, and re-verify.",
        buggy_src=buggy,
        edits=[edit_1],
        initial_vb_viewport="1440x900",
        initial_vb_fail_report=format_cdp_report(
            "http://127.0.0.1:4177/",
            "Alpine Cableway Elevation Dossier",
            "1440x900",
            1440,
            False,
            28,
            preview="FUNICULAR LINE 04 · BERNESE OBERLAND\nAlpine Cableway Elevation Dossier",
            extra_notes="lifecycle_audit: leaked_rafs: 1 after unmount (GSAP ticker / Lenis loop still active)",
        ),
        think_start="Discover project files and verify the current bundle builds before starting the dev server.",
        think_dev="Start `vp dev` detached on port 4177 so we can inspect the running page.",
        think_initial_vb="Run `verify_browser` on port 4177 to confirm the unmount RAF leak.",
        think_read="`verify_browser` shows `leaked_rafs: 1` after unmount. Read `src/App.svelte` completely to inspect how GSAP, ScrollTrigger, and Lenis are torn down.",
        think_edit="The `{@attach attachScrollStage}` cleanup only calls `gsap.ticker.remove(onTick)`, leaving Lenis, the ScrollTrigger tween, and GSAP's internal RAF ticker active. Wrap the tween in `gsap.context(..., root)` and call `lenis.destroy()`, `ctx.revert()`, and `gsap.ticker.sleep()` on teardown.",
        think_rebuild="Run `pnpm run check && pnpm run lint && pnpm run build` to confirm strict types, lint, and build pass.",
        think_reverify="Re-verify desktop (`1440x900`) and mobile (`390x844`) via `verify_browser` to confirm zero errors and clean teardown.",
        think_final="GSAP + Lenis teardown now releases all ScrollTriggers and puts the GSAP ticker to sleep. Summarize concisely.",
        final_summary=(
            "Fixed `leaked_rafs: 1` on unmount in `src/App.svelte`:\n"
            "- Scoped the ScrollTrigger entrance inside `gsap.context(..., root)`.\n"
            "- Added `lenis.destroy()`, `ctx.revert()`, and `gsap.ticker.sleep()` to the `{@attach attachScrollStage}` teardown alongside `gsap.ticker.remove(onTick)`.\n"
            "- Re-verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) pass cleanly."
        ),
        port=4177,
        preview_text="FUNICULAR LINE 04 · BERNESE OBERLAND\nAlpine Cableway Elevation Dossier",
        element_count=28,
    )


def build_06_frozen_motion_ambient() -> dict[str, Any]:
    buggy = """<script lang="ts">
  import gsap from 'gsap';
  import type { Attachment } from 'svelte/attachments';

  let furnaceTempC = $state<number>(1380);
  const bridge = { temp: 1380 };
  $effect(() => { bridge.temp = furnaceTempC; });

  const attachThermalCanvas: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement;
    if (!host) return;
    const ctx2d = canvas.getContext('2d');
    if (!ctx2d) return;

    const tween = gsap.to(bridge, { duration: 1.6, repeat: -1, yoyo: true });
    let rafId = 0;

    const drawCurve = (phase: number): void => {
      const rect = host.getBoundingClientRect();
      const w = Math.max(1, Math.round(rect.width));
      const h = Math.max(1, Math.round(rect.height));
      if (canvas.width !== w || canvas.height !== h) {
        canvas.width = w;
        canvas.height = h;
      }
      ctx2d.fillStyle = '#181414';
      ctx2d.fillRect(0, 0, w, h);
      ctx2d.strokeStyle = '#e58642';
      ctx2d.lineWidth = 2;
      ctx2d.beginPath();
      for (let x = 0; x <= w; x += 6) {
        const nx = x / w;
        const amp = (bridge.temp - 900) / 700;
        const y = h * 0.55 - Math.sin(nx * 9.0 + phase) * h * 0.24 * amp;
        if (x === 0) ctx2d.moveTo(x, y);
        else ctx2d.lineTo(x, y);
      }
      ctx2d.stroke();
    };

    drawCurve(0);

    return () => {
      cancelAnimationFrame(rafId);
      tween.kill();
      gsap.ticker.sleep();
    };
  };
</script>

<main class="foundry-wrap">
  <header class="foundry-top">
    <p class="furnace-id">INDUCTION BAY 03 · ALLOY MELT</p>
    <h1>Thermal Curve Monitor</h1>
  </header>
  <section class="scope-card">
    <canvas {@attach attachThermalCanvas} aria-label="Live furnace thermal waveform"></canvas>
  </section>
  <div class="temp-row">
    <label for="temp-set">Setpoint ({furnaceTempC} C)</label>
    <input id="temp-set" type="range" min="1050" max="1550" step="10" bind:value={furnaceTempC} />
  </div>
</main>

<style>
  .foundry-wrap { min-height: 100svh; display: grid; gap: 1rem; padding: clamp(1rem, 3vi, 2.25rem); background: oklch(0.15 0.012 32); color: oklch(0.93 0.012 75); font-family: system-ui, sans-serif; }
  .foundry-top h1 { margin: 0; font-size: clamp(1.5rem, 2.5vi, 2.3rem); line-height: 1.1; }
  .furnace-id { margin: 0 0 0.3rem; font-size: 0.75rem; letter-spacing: 0.12em; color: oklch(0.76 0.12 52); }
  .scope-card { min-height: 20rem; border: 1px solid oklch(0.32 0.03 38); border-radius: 2px; overflow: hidden; }
  canvas { display: block; width: 100%; height: 100%; }
  .temp-row { display: grid; gap: 0.35rem; max-width: 22rem; font-variant-numeric: tabular-nums; }
  label { font-size: 0.875rem; color: oklch(0.86 0.015 75); }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        "  import gsap from 'gsap';\n  import type { Attachment } from 'svelte/attachments';",
        "  import gsap from 'gsap';\n  import type { Attachment } from 'svelte/attachments';\n  import { MediaQuery } from 'svelte/reactivity';\n\n  const reducedMotion = new MediaQuery('(prefers-reduced-motion: reduce)');",
    )
    edit_2 = (
        "    const tween = gsap.to(bridge, { duration: 1.6, repeat: -1, yoyo: true });\n    let rafId = 0;",
        "    const pulse = { phase: 0 };\n    const ctx = gsap.context(() => {\n      if (!reducedMotion.current) {\n        gsap.to(pulse, { phase: Math.PI * 2, duration: 3.2, ease: 'none', repeat: -1 });\n      }\n    }, host);\n    let rafId = 0;",
    )
    edit_3 = (
        "    drawCurve(0);\n\n    return () => {\n      cancelAnimationFrame(rafId);\n      tween.kill();\n      gsap.ticker.sleep();\n    };",
        "    const tick = (): void => {\n      drawCurve(reducedMotion.current ? 0.85 : pulse.phase);\n      if (!reducedMotion.current) rafId = requestAnimationFrame(tick);\n    };\n    const ro = new ResizeObserver(() => drawCurve(reducedMotion.current ? 0.85 : pulse.phase));\n    ro.observe(host);\n    tick();\n\n    return () => {\n      cancelAnimationFrame(rafId);\n      ro.disconnect();\n      ctx.revert();\n      gsap.ticker.sleep();\n    };",
    )

    return make_browser_repair_trajectory(
        rid="v9_acp_repair_06_frozen_motion_ambient",
        eval_bucket="motion_webgl",
        workspace="foundry-furnace-raf",
        title="Thermal Curve Monitor",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/App.svelte", "src/main.ts"],
        target_path="src/App.svelte",
        user_prompt="`verify_browser` flagged `frozen_motion_t1/t2` on the Thermal Curve Monitor canvas because frame t1 and t2 are identical. Diagnose why the ambient waveform stopped advancing, add a `MediaQuery` reduced-motion guard, and verify clean build and live render.",
        buggy_src=buggy,
        edits=[edit_1, edit_2, edit_3],
        initial_vb_viewport="1440x900",
        initial_vb_fail_report=format_cdp_report(
            "http://127.0.0.1:4178/",
            "Thermal Curve Monitor",
            "1440x900",
            1440,
            False,
            20,
            preview="INDUCTION BAY 03 · ALLOY MELT\nThermal Curve Monitor",
            extra_notes="frozen_motion_t1/t2: canvas pixel delta between t1 and t2 is 0.000 (waveform frozen after initial paint)",
        ),
        think_start="Discover workspace files and verify the current build before launching the dev server.",
        think_dev="Start `vp dev` detached on port 4178 to inspect the live canvas behavior.",
        think_initial_vb="Run `verify_browser` on port 4178 to reproduce the `frozen_motion_t1/t2` failure.",
        think_read="`verify_browser` confirmed `frozen_motion_t1/t2` (zero delta between t1 and t2). Read `src/App.svelte` completely to check the RAF loop and GSAP tween.",
        think_edit="Found two root causes: `drawCurve(0)` is called once without scheduling `requestAnimationFrame(tick)`, and there is no `MediaQuery('(prefers-reduced-motion: reduce)')` guard. Add `MediaQuery`, drive a real `pulse.phase` uniform via `gsap.context`, schedule continuous RAF when motion is permitted (and render a crisp static frame under reduced motion), and clean up `cancelAnimationFrame`, `ro.disconnect`, `ctx.revert`, and `gsap.ticker.sleep()`.",
        think_rebuild="Run `pnpm run check && pnpm run lint && pnpm run build` to verify TypeScript 7, Oxlint, and Vite+ bundle pass.",
        think_reverify="Re-verify desktop (`1440x900`) and mobile (`390x844`) via `verify_browser` to confirm active motion delta and zero leaks.",
        think_final="Ambient motion now runs smoothly with reduced-motion parity and clean teardown. Summarize concisely.",
        final_summary=(
            "Resolved `frozen_motion_t1/t2` in `src/App.svelte`:\n"
            "- Added `MediaQuery('(prefers-reduced-motion: reduce)')` and drove `pulse.phase` via `gsap.context` + a continuous `requestAnimationFrame(tick)` loop (rendering a single static frame when reduced motion is active).\n"
            "- Wired `ResizeObserver` and deterministic teardown (`cancelAnimationFrame`, `ro.disconnect()`, `ctx.revert()`, `gsap.ticker.sleep()`).\n"
            "- Verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) pass cleanly."
        ),
        port=4178,
        preview_text="INDUCTION BAY 03 · ALLOY MELT\nThermal Curve Monitor",
        element_count=20,
    )


def build_07_three_resize_projection() -> dict[str, Any]:
    buggy = """<script lang="ts">
  import * as THREE from 'three';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  const reducedMotion = new MediaQuery('(prefers-reduced-motion: reduce)');
  let depthGain = $state<number>(1.2);
  const ctrl = { gain: 1.2 };
  $effect(() => { ctrl.gain = depthGain; });

  const attachBathymetry: Attachment<HTMLCanvasElement> = (canvas) => {
    const host = canvas.parentElement;
    if (!host) return;
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#0c151c');
    const camera = new THREE.PerspectiveCamera(44, 320 / 200, 0.1, 100);
    camera.position.set(0, 2.2, 4.8);
    camera.lookAt(0, 0, 0);

    const shape = new THREE.Shape();
    shape.moveTo(-1.4, -0.8);
    shape.lineTo(1.4, -0.8);
    shape.lineTo(1.2, 0.8);
    shape.lineTo(-1.2, 0.8);
    shape.closePath();
    const geometry = new THREE.ExtrudeGeometry(shape, { depth: 0.45, bevelEnabled: true, bevelThickness: 0.08, bevelSize: 0.06, bevelSegments: 4 });
    geometry.center();
    const material = new THREE.ShaderMaterial({
      uniforms: { uTime: { value: 0 }, uGain: { value: ctrl.gain } },
      vertexShader: `varying vec3 vPos; void main() { vPos = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform float uTime, uGain; varying vec3 vPos;
void main() {
  float contour = smoothstep(0.03, 0.0, abs(fract((vPos.z + sin(vPos.x * 2.0 + uTime * 0.6) * 0.15) * 6.0 * uGain) - 0.5));
  vec3 base = mix(vec3(0.06, 0.18, 0.28), vec3(0.24, 0.62, 0.68), clamp(vPos.z + 0.5, 0.0, 1.0));
  gl_FragColor = vec4(mix(base, vec3(0.92, 0.96, 0.98), contour * 0.6), 1.0);
}`,
    });
    const slab = new THREE.Mesh(geometry, material);
    slab.rotation.x = -0.65;
    scene.add(slab);

    renderer.setSize(320, 200, false);

    let rafId = 0;
    const t0 = performance.now();
    const tick = (now: number): void => {
      const t = reducedMotion.current ? 1.2 : (now - t0) * 0.001;
      material.uniforms.uTime.value = t;
      material.uniforms.uGain.value = ctrl.gain;
      slab.rotation.z = Math.sin(t * 0.35) * 0.18;
      renderer.render(scene, camera);
      if (!reducedMotion.current) rafId = requestAnimationFrame(tick);
    };
    tick(t0);

    return () => {
      cancelAnimationFrame(rafId);
      geometry.dispose();
      material.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
    };
  };
</script>

<main class="sonar-page">
  <header class="sonar-head">
    <p class="transect">TRENCH TRANSECT 11 · MULTIBEAM SONAR</p>
    <h1>Deep Bathymetry Relief Mesh</h1>
  </header>
  <section class="sonar-viewport">
    <canvas {@attach attachBathymetry} aria-label="Multibeam sonar bathymetry slab"></canvas>
  </section>
  <div class="sonar-bar">
    <label for="depth-gain">Contour Density ({depthGain.toFixed(1)}x)</label>
    <input id="depth-gain" type="range" min="0.8" max="2.2" step="0.1" bind:value={depthGain} />
  </div>
</main>

<style>
  .sonar-page { min-height: 100svh; display: grid; gap: 1rem; padding: clamp(1rem, 3vi, 2.25rem); background: oklch(0.14 0.02 228); color: oklch(0.93 0.01 210); font-family: system-ui, sans-serif; }
  .transect { margin: 0 0 0.25rem; font-size: 0.75rem; letter-spacing: 0.11em; color: oklch(0.75 0.09 205); }
  h1 { margin: 0; font-size: clamp(1.5rem, 2.5vi, 2.2rem); }
  .sonar-viewport { min-height: 24rem; border: 1px solid oklch(0.32 0.035 225); border-radius: 2px; overflow: hidden; }
  canvas { display: block; width: 100%; height: 100%; }
  .sonar-bar { display: grid; gap: 0.35rem; max-width: 22rem; font-variant-numeric: tabular-nums; }
  label { font-size: 0.875rem; color: oklch(0.84 0.015 215); }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        "    renderer.setSize(320, 200, false);\n\n    let rafId = 0;\n    const t0 = performance.now();\n    const tick = (now: number): void => {\n      const t = reducedMotion.current ? 1.2 : (now - t0) * 0.001;\n      material.uniforms.uTime.value = t;\n      material.uniforms.uGain.value = ctrl.gain;\n      slab.rotation.z = Math.sin(t * 0.35) * 0.18;\n      renderer.render(scene, camera);\n      if (!reducedMotion.current) rafId = requestAnimationFrame(tick);\n    };\n    tick(t0);\n\n    return () => {\n      cancelAnimationFrame(rafId);\n      geometry.dispose();\n      material.dispose();\n      renderer.dispose();\n      renderer.forceContextLoss();\n    };",
        "    const syncCamera = (): void => {\n      const rect = host.getBoundingClientRect();\n      const w = Math.max(1, Math.round(rect.width));\n      const h = Math.max(1, Math.round(rect.height));\n      camera.aspect = w / h;\n      camera.updateProjectionMatrix();\n      renderer.setSize(w, h, false);\n      if (reducedMotion.current) renderer.render(scene, camera);\n    };\n\n    let rafId = 0;\n    const t0 = performance.now();\n    const tick = (now: number): void => {\n      const t = reducedMotion.current ? 1.2 : (now - t0) * 0.001;\n      material.uniforms.uTime.value = t;\n      material.uniforms.uGain.value = ctrl.gain;\n      slab.rotation.z = Math.sin(t * 0.35) * 0.18;\n      renderer.render(scene, camera);\n      if (!reducedMotion.current) rafId = requestAnimationFrame(tick);\n    };\n\n    const ro = new ResizeObserver(syncCamera);\n    ro.observe(host);\n    syncCamera();\n    tick(t0);\n\n    return () => {\n      cancelAnimationFrame(rafId);\n      ro.disconnect();\n      geometry.dispose();\n      material.dispose();\n      renderer.dispose();\n      renderer.forceContextLoss();\n    };",
    )

    return make_browser_repair_trajectory(
        rid="v9_acp_repair_07_three_resize_projection",
        eval_bucket="motion_webgl",
        workspace="sonar-bathymetry-three",
        title="Deep Bathymetry Relief Mesh",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/App.svelte", "src/main.ts"],
        target_path="src/App.svelte",
        user_prompt="The sonar bathymetry Three.js canvas renders stretched at `320x200` in the top-left corner (`canvas_corner_stamp`). Verify via `verify_browser`, fix the `ResizeObserver` and camera projection in `src/App.svelte`, and re-verify.",
        buggy_src=buggy,
        edits=[edit_1],
        initial_vb_viewport="1440x900",
        initial_vb_fail_report=format_cdp_report(
            "http://127.0.0.1:4179/",
            "Deep Bathymetry Relief Mesh",
            "1440x900",
            1440,
            False,
            22,
            preview="TRENCH TRANSECT 11 · MULTIBEAM SONAR\nDeep Bathymetry Relief Mesh",
            extra_notes="canvas_corner_stamp: canvas backing buffer 320x200 does not match host 1368x520",
        ),
        think_start="Discover workspace files and run a baseline build before checking the live render.",
        think_dev="Start the Vite+ dev server detached on port 4179.",
        think_initial_vb="Run `verify_browser` at `1440x900` to confirm the canvas corner-stamp dimensions.",
        think_read="`verify_browser` confirmed the `320x200` backing buffer mismatch. Read `src/App.svelte` completely to inspect camera and renderer sizing.",
        think_edit="Replace the static `renderer.setSize(320, 200, false)` with a `ResizeObserver` (`syncCamera`) that recomputes `camera.aspect = w / h`, calls `camera.updateProjectionMatrix()`, updates `renderer.setSize(w, h, false)`, and disconnects cleanly on unmount.",
        think_rebuild="Run `pnpm run check && pnpm run lint && pnpm run build` to verify TypeScript 7, Oxlint, and Vite+ bundle pass.",
        think_reverify="Re-verify both `1440x900` and `390x844` via `verify_browser` to confirm full container coverage and proper aspect ratio.",
        think_final="Camera projection and canvas sizing now track container resizes cleanly. Summarize the fix.",
        final_summary=(
            "Fixed `canvas_corner_stamp` and camera aspect distortion in `src/App.svelte`:\n"
            "- Added a `ResizeObserver` (`syncCamera`) updating `camera.aspect`, `camera.updateProjectionMatrix()`, and `renderer.setSize(w, h, false)` from `host.getBoundingClientRect()`.\n"
            "- Disconnected the `ResizeObserver` in teardown alongside geometry, material, and renderer disposal (`forceContextLoss()`).\n"
            "- Re-verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) pass cleanly."
        ),
        port=4179,
        preview_text="TRENCH TRANSECT 11 · MULTIBEAM SONAR\nDeep Bathymetry Relief Mesh",
        element_count=22,
    )


def build_08_gsap_mobile_overflow_and_radius() -> dict[str, Any]:
    buggy = """<script lang="ts">
  import gsap from 'gsap';
  import type { Attachment } from 'svelte/attachments';
  import { MediaQuery } from 'svelte/reactivity';

  interface LapSplit {
    lap: number;
    rider: string;
    splitSec: string;
    speedKmh: string;
  }

  const SPLITS: LapSplit[] = [
    { lap: 1, rider: 'M. Lindholm', splitSec: '13.428', speedKmh: '67.02' },
    { lap: 2, rider: 'M. Lindholm', splitSec: '13.194', speedKmh: '68.21' },
    { lap: 3, rider: 'K. Vestergaard', splitSec: '13.310', speedKmh: '67.62' },
    { lap: 4, rider: 'K. Vestergaard', splitSec: '13.088', speedKmh: '68.76' },
  ];

  const reducedMotion = new MediaQuery('(prefers-reduced-motion: reduce)');
  let selectedLap = $state<number>(1);

  const attachBoard: Attachment<HTMLElement> = (el) => {
    if (reducedMotion.current) return;
    const ctx = gsap.context(() => {
      gsap.from('.lap-card', { y: 12, stagger: 0.06, duration: 0.4, ease: 'power2.out' });
    }, el);
    return () => {
      ctx.revert();
      gsap.ticker.sleep();
    };
  };
</script>

<main class="velo-page" {@attach attachBoard}>
  <header class="velo-head">
    <p class="meet">BALLERUP 250M TIMBER OVAL · PURSUIT HEAT 06</p>
    <h1>Velodrome Lap Split Telemetry</h1>
  </header>
  <section class="split-stage">
    {#each SPLITS as row (row.lap)}
      <button type="button" class="lap-card" data-selected={selectedLap === row.lap} onclick={() => (selectedLap = row.lap)}>
        <span class="lap-num">LAP 0{row.lap}</span>
        <strong>{row.splitSec}s</strong>
        <span class="rider">{row.rider} · {row.speedKmh} km/h</span>
      </button>
    {/each}
  </section>
</main>

<style>
  .velo-page { min-height: 100svh; padding: clamp(1rem, 3vi, 2.25rem); background: oklch(0.14 0.012 250); color: oklch(0.94 0.01 90); font-family: system-ui, sans-serif; }
  .velo-head { margin-bottom: 1.5rem; }
  .meet { margin: 0 0 0.3rem; font-size: 0.75rem; letter-spacing: 0.12em; color: oklch(0.79 0.14 84); }
  h1 { margin: 0; font-size: clamp(1.5rem, 2.6vi, 2.4rem); }
  .split-stage { display: grid; gap: 1rem; min-width: 640px; grid-template-columns: 320px 320px; }
  .lap-card { display: grid; gap: 0.35rem; text-align: left; padding: 1rem; background: oklch(0.19 0.014 250); color: inherit; border: 1px solid oklch(0.32 0.02 250); border-radius: 14px; cursor: pointer; font-variant-numeric: tabular-nums; }
  .lap-card[data-selected='true'] { border-color: oklch(0.8 0.15 84); }
  .lap-card:focus-visible { outline: 2px solid oklch(0.8 0.15 84); outline-offset: 2px; }
  .lap-num { font-size: 0.75rem; letter-spacing: 0.1em; color: oklch(0.76 0.02 90); }
  .rider { font-size: 0.85rem; color: oklch(0.79 0.015 90); }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        "  .split-stage { display: grid; gap: 1rem; min-width: 640px; grid-template-columns: 320px 320px; }\n  .lap-card { display: grid; gap: 0.35rem; text-align: left; padding: 1rem; background: oklch(0.19 0.014 250); color: inherit; border: 1px solid oklch(0.32 0.02 250); border-radius: 14px; cursor: pointer; font-variant-numeric: tabular-nums; }",
        "  .split-stage { display: grid; gap: 1rem; min-width: 0; grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr)); }\n  .lap-card { display: grid; gap: 0.35rem; text-align: left; padding: 1rem; background: oklch(0.19 0.014 250); color: inherit; border: 1px solid oklch(0.32 0.02 250); border-radius: 2px; cursor: pointer; font-variant-numeric: tabular-nums; }",
    )

    return make_browser_repair_trajectory(
        rid="v9_acp_repair_08_gsap_mobile_overflow_and_radius",
        eval_bucket="motion_webgl",
        workspace="velodrome-splits-gsap",
        title="Velodrome Lap Split Telemetry",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/App.svelte", "src/main.ts"],
        target_path="src/App.svelte",
        user_prompt="Verify the Velodrome Lap Split Telemetry board at mobile (`390x844`). Fix any horizontal overflow or `world_max_radius` border-radius violations surgically and re-verify.",
        buggy_src=buggy,
        edits=[edit_1],
        initial_vb_viewport="390x844",
        initial_vb_fail_report=format_cdp_report(
            "http://127.0.0.1:4180/",
            "Velodrome Lap Split Telemetry",
            "390x844",
            688,
            True,
            30,
            preview="BALLERUP 250M TIMBER OVAL · PURSUIT HEAT 06\nVelodrome Lap Split Telemetry",
            extra_notes="mobile_overflow: scroll_width 688 > viewport 390; world_max_radius: .lap-card border-radius 14px > 2px",
        ),
        think_start="List workspace files and confirm the baseline production build before launching the dev server.",
        think_dev="Start `vp dev` detached on port 4180 so we can inspect the mobile viewport.",
        think_initial_vb="Run `verify_browser` at `390x844` to check for mobile overflow and radius contract violations.",
        think_read="`verify_browser` caught `mobile_overflow` (`scroll_width: 688` at `390x844`) and `world_max_radius` (`border-radius: 14px` on `.lap-card`). Read `src/App.svelte` completely before editing.",
        think_edit="Replace fixed `min-width: 640px; grid-template-columns: 320px 320px;` on `.split-stage` with `min-width: 0; grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr));`, and tighten `.lap-card` `border-radius: 14px` to `2px`.",
        think_rebuild="Re-run `pnpm run check && pnpm run lint && pnpm run build` to verify zero warnings and a clean bundle.",
        think_reverify="Re-verify both `1440x900` and `390x844` via `verify_browser` to confirm 0px overflow and compliant corner radii.",
        think_final="Both mobile overflow and border-radius violations are resolved and verified. Summarize concisely.",
        final_summary=(
            "Resolved the mobile overflow and `world_max_radius` violation in `src/App.svelte`:\n"
            "- Replaced `min-width: 640px; grid-template-columns: 320px 320px;` on `.split-stage` with responsive `min-width: 0; grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr));`.\n"
            "- Reduced `.lap-card` `border-radius` from `14px` to `2px`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844` -> `scroll_width: 390`, `horizontal_overflow: false`)."
        ),
        port=4180,
        preview_text="BALLERUP 250M TIMBER OVAL · PURSUIT HEAT 06\nVelodrome Lap Split Telemetry",
        element_count=30,
    )


# ===========================================================================
# BUCKET 2: enterprise_editorial (8 trajectories)
# ===========================================================================

def build_09_lwc_colortype_and_time_import() -> dict[str, Any]:
    buggy = """<script lang="ts">
  import { AreaSeries, createChart, Time, UTCTimestamp, IChartApi, ISeriesApi } from 'lightweight-charts';
  import type { Attachment } from 'svelte/attachments';

  interface RatePoint {
    time: UTCTimestamp;
    value: number;
  }

  const SERIES_DATA: RatePoint[] = [
    { time: 1733011200 as UTCTimestamp, value: 1640 },
    { time: 1733097600 as UTCTimestamp, value: 1685 },
    { time: 1733184000 as UTCTimestamp, value: 1712 },
    { time: 1733270400 as UTCTimestamp, value: 1694 },
    { time: 1733356800 as UTCTimestamp, value: 1748 },
  ];

  let hoveredPoint = $state<{ time: Time; value: number } | null>(null);

  const attachFreightChart: Attachment<HTMLElement> = (container) => {
    const chart: IChartApi = createChart(container, {
      layout: {
        background: { type: 'solid', color: '#14171c' },
        textColor: '#d7dce4',
      },
      grid: {
        vertLines: { color: '#242a34' },
        horzLines: { color: '#242a34' },
      },
      width: Math.max(320, container.clientWidth),
      height: 320,
    });

    const area: ISeriesApi<'Area'> = chart.addSeries(AreaSeries, {
      lineColor: '#5cb898',
      topColor: 'rgba(92, 184, 152, 0.28)',
      bottomColor: 'rgba(92, 184, 152, 0.02)',
      lineWidth: 2,
    });
    area.setData(SERIES_DATA);
    chart.timeScale().fitContent();

    chart.subscribeCrosshairMove((param) => {
      if (!param.time) {
        hoveredPoint = null;
        return;
      }
      const val = param.seriesData.get(area);
      if (val && 'value' in val) {
        hoveredPoint = { time: param.time, value: val.value };
      }
    });

    const ro = new ResizeObserver(() => {
      chart.applyOptions({ width: Math.max(280, container.clientWidth) });
    });
    ro.observe(container);

    return () => {
      ro.disconnect();
      chart.remove();
    };
  };
</script>

<main class="freight-desk">
  <header class="desk-head">
    <p class="desk-kicker">GDANSK – ROTTERDAM DRY BULK INDEX</p>
    <h1>Baltic Freight Charter Rate</h1>
    <p class="readout">
      {#if hoveredPoint}
        Selected index: <strong>{hoveredPoint.value.toFixed(0)} pts</strong>
      {:else}
        Latest settlement: <strong>1748 pts</strong>
      {/if}
    </p>
  </header>
  <section class="chart-frame" {@attach attachFreightChart}></section>
  <div class="table-wrap">
    <table>
      <thead>
        <tr><th>Corridor</th><th>Vessel Class</th><th>Index (pts)</th></tr>
      </thead>
      <tbody>
        <tr><td>C3 Tubarao – Qingdao</td><td>Capesize 180k</td><td>1748</td></tr>
        <tr><td>P2A Skaw – Gibraltar</td><td>Panamax 82k</td><td>1422</td></tr>
      </tbody>
    </table>
  </div>
</main>

<style>
  .freight-desk { min-height: 100svh; display: grid; gap: 1.25rem; padding: clamp(1rem, 3vi, 2.25rem); background: oklch(0.15 0.012 248); color: oklch(0.92 0.01 240); font-family: system-ui, sans-serif; }
  .desk-kicker { margin: 0 0 0.25rem; font-size: 0.75rem; letter-spacing: 0.11em; color: oklch(0.75 0.09 165); }
  h1 { margin: 0 0 0.35rem; font-size: clamp(1.5rem, 2.6vi, 2.3rem); }
  .readout { margin: 0; color: oklch(0.82 0.015 240); font-variant-numeric: tabular-nums; }
  .chart-frame { min-height: 20rem; border: 1px solid oklch(0.3 0.02 248); border-radius: 2px; overflow: hidden; }
  .table-wrap { overflow-x: auto; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { text-align: left; padding: 0.65rem 0.75rem; border-bottom: 1px solid oklch(0.28 0.018 248); font-size: 0.875rem; }
  th { color: oklch(0.76 0.02 240); font-weight: 600; }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        "  import { AreaSeries, createChart, Time, UTCTimestamp, IChartApi, ISeriesApi } from 'lightweight-charts';",
        "  import { AreaSeries, ColorType, createChart } from 'lightweight-charts';\n  import type { IChartApi, ISeriesApi, Time, UTCTimestamp } from 'lightweight-charts';",
    )
    edit_2 = (
        "      layout: {\n        background: { type: 'solid', color: '#14171c' },\n        textColor: '#d7dce4',\n      },",
        "      layout: {\n        background: { type: ColorType.Solid, color: '#14171c' },\n        textColor: '#d7dce4',\n      },",
    )

    return make_build_repair_trajectory(
        rid="v9_acp_repair_09_lwc_colortype_and_time_import",
        eval_bucket="enterprise_editorial",
        workspace="baltic-freight-lwc",
        title="Baltic Freight Charter Rate",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/App.svelte", "src/main.ts"],
        target_path="src/App.svelte",
        user_prompt="Run `pnpm run check && pnpm run build` on the Baltic Freight Lightweight-Charts terminal. Fix the `ColorType` and runtime type-import errors with `edit_file`, rebuild, and verify in headless Chrome.",
        initial_cmd="pnpm run check && pnpm run build",
        initial_cmd_err=(
            "exit_code: 1\n"
            "src/App.svelte:2:37\n"
            "Error: 'Time', 'UTCTimestamp', 'IChartApi', 'ISeriesApi' are types and must be imported using a type-only import when 'verbatimModuleSyntax' is enabled. (ts)\n"
            "src/App.svelte:23:23\n"
            "Error: Type '\"solid\"' is not assignable to type 'ColorType'. (ts)\n"
            "svelte-check found 2 errors and 0 warnings"
        ),
        buggy_src=buggy,
        edits=[edit_1, edit_2],
        think_discover="Inspect the workspace layout and run `pnpm run check && pnpm run build` to capture the exact `svelte-check --tsgo` errors.",
        think_read="Lightweight-Charts 5.4.0 requires `ColorType.Solid` enum (not the string `'solid'`) and `verbatimModuleSyntax` requires `import type { IChartApi, ISeriesApi, Time, UTCTimestamp }`. Read `src/App.svelte` completely before patching.",
        think_edit="Split value imports (`AreaSeries, ColorType, createChart`) from `import type { IChartApi, ISeriesApi, Time, UTCTimestamp }` and replace `type: 'solid'` with `type: ColorType.Solid`.",
        think_verify_build="Run `pnpm run check && pnpm run lint && pnpm run build` to confirm TypeScript 7, lint, and bundle succeed with 0 errors.",
        think_start_dev="Start `vp dev` detached on port 4181 before calling `verify_browser`.",
        think_verify_browser="Run `verify_browser` at `1440x900` and `390x844` to confirm the chart mounts cleanly with zero console errors or overflow.",
        think_final="Both Lightweight-Charts import and `ColorType.Solid` errors are fixed and live-verified. Summarize cleanly.",
        final_summary=(
            "Repaired the `lightweight-charts` TypeScript 7 errors in `src/App.svelte`:\n"
            "- Split runtime imports (`AreaSeries, ColorType, createChart`) from `import type { IChartApi, ISeriesApi, Time, UTCTimestamp }`.\n"
            "- Changed `background.type` from `'solid'` to `ColorType.Solid`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) pass cleanly."
        ),
        port=4181,
        preview_text="GDANSK – ROTTERDAM DRY BULK INDEX\nBaltic Freight Charter Rate",
        element_count=44,
    )


def build_10_lwc_candlestick_colortype_teardown() -> dict[str, Any]:
    buggy = """<script lang="ts">
  import { CandlestickSeries, createChart, UTCTimestamp, IChartApi, ISeriesApi } from 'lightweight-charts';
  import type { Attachment } from 'svelte/attachments';

  interface Bar {
    time: UTCTimestamp;
    open: number;
    high: number;
    low: number;
    close: number;
  }

  const BARS: Bar[] = [
    { time: 1733443200 as UTCTimestamp, open: 48.2, high: 52.4, low: 47.1, close: 51.6 },
    { time: 1733529600 as UTCTimestamp, open: 51.6, high: 54.0, low: 50.2, close: 53.1 },
    { time: 1733616000 as UTCTimestamp, open: 53.1, high: 53.8, low: 49.4, close: 50.3 },
    { time: 1733702400 as UTCTimestamp, open: 50.3, high: 55.2, low: 49.9, close: 54.7 },
  ];

  const attachFutures: Attachment<HTMLElement> = (el) => {
    const chart: IChartApi = createChart(el, {
      layout: {
        background: { type: 'solid', color: '#f7f5f0' },
        textColor: '#1f2329',
      },
      grid: {
        vertLines: { color: '#e2dfd8' },
        horzLines: { color: '#e2dfd8' },
      },
      width: Math.max(300, el.clientWidth),
      height: 300,
    });
    const series: ISeriesApi<'Candlestick'> = chart.addSeries(CandlestickSeries, {
      upColor: '#257a5a',
      downColor: '#b54632',
      borderVisible: false,
      wickUpColor: '#257a5a',
      wickDownColor: '#b54632',
    });
    series.setData(BARS);
    chart.timeScale().fitContent();

    const ro = new ResizeObserver(() => {
      chart.applyOptions({ width: Math.max(280, el.clientWidth) });
    });
    ro.observe(el);
  };
</script>

<main class="power-page">
  <header class="power-head">
    <p class="zone">NORDPOOL INTRADAY · SE3 STOCKHOLM</p>
    <h1>Baseload Power Futures Desk</h1>
  </header>
  <section class="candle-box" {@attach attachFutures}></section>
  <div class="ledger-scroll">
    <table>
      <thead>
        <tr><th>Delivery</th><th>Open (EUR/MWh)</th><th>Close (EUR/MWh)</th></tr>
      </thead>
      <tbody>
        <tr><td>Q1-27 Base</td><td>48.20</td><td>54.70</td></tr>
        <tr><td>Q2-27 Base</td><td>41.15</td><td>43.80</td></tr>
      </tbody>
    </table>
  </div>
</main>

<style>
  .power-page { min-height: 100svh; display: grid; gap: 1.25rem; padding: clamp(1rem, 3vi, 2.25rem); background: oklch(0.96 0.008 90); color: oklch(0.18 0.015 255); font-family: system-ui, sans-serif; }
  .zone { margin: 0 0 0.25rem; font-size: 0.75rem; letter-spacing: 0.1em; color: oklch(0.42 0.09 160); }
  h1 { margin: 0; font-size: clamp(1.5rem, 2.6vi, 2.3rem); }
  .candle-box { min-height: 19rem; border: 1px solid oklch(0.82 0.012 90); border-radius: 2px; overflow: hidden; }
  .ledger-scroll { overflow-x: auto; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { text-align: left; padding: 0.65rem 0.75rem; border-bottom: 1px solid oklch(0.84 0.012 90); font-size: 0.875rem; }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        "  import { CandlestickSeries, createChart, UTCTimestamp, IChartApi, ISeriesApi } from 'lightweight-charts';",
        "  import { CandlestickSeries, ColorType, createChart } from 'lightweight-charts';\n  import type { IChartApi, ISeriesApi, UTCTimestamp } from 'lightweight-charts';",
    )
    edit_2 = (
        "      layout: {\n        background: { type: 'solid', color: '#f7f5f0' },\n        textColor: '#1f2329',\n      },",
        "      layout: {\n        background: { type: ColorType.Solid, color: '#f7f5f0' },\n        textColor: '#1f2329',\n      },",
    )
    edit_3 = (
        "    const ro = new ResizeObserver(() => {\n      chart.applyOptions({ width: Math.max(280, el.clientWidth) });\n    });\n    ro.observe(el);\n  };",
        "    const ro = new ResizeObserver(() => {\n      chart.applyOptions({ width: Math.max(280, el.clientWidth) });\n    });\n    ro.observe(el);\n\n    return () => {\n      ro.disconnect();\n      chart.remove();\n    };\n  };",
    )

    return make_build_repair_trajectory(
        rid="v9_acp_repair_10_lwc_candlestick_colortype_teardown",
        eval_bucket="enterprise_editorial",
        workspace="nordic-power-lwc",
        title="Baseload Power Futures Desk",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/App.svelte", "src/main.ts"],
        target_path="src/App.svelte",
        user_prompt="Fix the `svelte-check --tsgo` build failures in our Nordic Power `CandlestickSeries` page and make sure the Lightweight-Charts instance tears down cleanly on unmount.",
        initial_cmd="pnpm run check && pnpm run build",
        initial_cmd_err=(
            "exit_code: 1\n"
            "src/App.svelte:2:44\n"
            "Error: 'UTCTimestamp', 'IChartApi', 'ISeriesApi' are types and must be imported using a type-only import. (ts)\n"
            "src/App.svelte:22:23\n"
            "Error: Type '\"solid\"' is not assignable to type 'ColorType'. (ts)\n"
            "svelte-check found 2 errors and 0 warnings"
        ),
        buggy_src=buggy,
        edits=[edit_1, edit_2, edit_3],
        think_discover="Check the workspace structure and run `pnpm run check && pnpm run build` to reproduce the exact `lightweight-charts` compilation failures.",
        think_read="Read `src/App.svelte` completely so we can fix the type-only imports, `ColorType.Solid`, and also verify whether `attachFutures` returns a cleanup function.",
        think_edit="Apply three targeted edits to `src/App.svelte`: separate `import type { IChartApi, ISeriesApi, UTCTimestamp }`, switch `type: 'solid'` to `type: ColorType.Solid`, and return `() => { ro.disconnect(); chart.remove(); }` from `attachFutures`.",
        think_verify_build="Run `pnpm run check && pnpm run lint && pnpm run build` to verify zero TypeScript, lint, or bundler diagnostics.",
        think_start_dev="Start `vp dev` detached on port 4182 before live verification.",
        think_verify_browser="Inspect the live chart and settlement table on `1440x900` and `390x844` via `verify_browser`.",
        think_final="All compilation, teardown, and browser checks passed. Report the changes concisely.",
        final_summary=(
            "Repaired `src/App.svelte` in the Nordic Power Futures Desk:\n"
            "- Split `import type { IChartApi, ISeriesApi, UTCTimestamp }` from runtime imports (`CandlestickSeries, ColorType, createChart`).\n"
            "- Replaced `background.type: 'solid'` with `ColorType.Solid`.\n"
            "- Added `return () => { ro.disconnect(); chart.remove(); };` to `{@attach attachFutures}` for clean unmount teardown.\n"
            "- Verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) pass cleanly."
        ),
        port=4182,
        preview_text="NORDPOOL INTRADAY · SE3 STOCKHOLM\nBaseload Power Futures Desk",
        element_count=42,
    )


def build_11_world_max_radius_pill() -> dict[str, Any]:
    buggy = """<script lang="ts">
  interface Vessel {
    imo: string;
    name: string;
    flag: string;
    grossTons: number;
    status: 'Berthed' | 'Anchored';
  }

  const VESSELS: Vessel[] = [
    { imo: '9842110', name: 'MV Kestrel Dawn', flag: 'NO', grossTons: 42180, status: 'Berthed' },
    { imo: '9710442', name: 'MV Albatross Strait', flag: 'DK', grossTons: 38910, status: 'Anchored' },
    { imo: '9901824', name: 'MV Skagen Tide', flag: 'SE', grossTons: 51400, status: 'Berthed' },
  ];

  let filterStatus = $state<'All' | 'Berthed' | 'Anchored'>('All');
  const visibleVessels = $derived(
    filterStatus === 'All' ? VESSELS : VESSELS.filter((v) => v.status === filterStatus)
  );
</script>

<main class="registry-page">
  <header class="registry-head">
    <p class="authority">PORT AUTHORITY TONNAGE LEDGER</p>
    <h1>Harbour Vessel Registry</h1>
    <div class="filter-bar">
      {#each ['All', 'Berthed', 'Anchored'] as opt (opt)}
        <button type="button" class="flag-badge" data-active={filterStatus === opt} onclick={() => (filterStatus = opt as 'All' | 'Berthed' | 'Anchored')}>
          {opt}
        </button>
      {/each}
    </div>
  </header>
  <section class="vessel-panel">
    <table>
      <thead>
        <tr><th>IMO</th><th>Vessel</th><th>Flag</th><th>Gross Tonnage</th><th>Status</th></tr>
      </thead>
      <tbody>
        {#each visibleVessels as vessel (vessel.imo)}
          <tr>
            <td>{vessel.imo}</td>
            <td>{vessel.name}</td>
            <td>{vessel.flag}</td>
            <td>{vessel.grossTons.toLocaleString('en-US')}</td>
            <td><span class="status-tag">{vessel.status}</span></td>
          </tr>
        {/each}
      </tbody>
    </table>
  </section>
</main>

<style>
  .registry-page { min-height: 100svh; display: grid; align-content: start; gap: 1.25rem; padding: clamp(1rem, 3vi, 2.5rem); background: oklch(0.97 0.006 88); color: oklch(0.18 0.015 255); font-family: system-ui, sans-serif; }
  .authority { margin: 0 0 0.25rem; font-size: 0.75rem; letter-spacing: 0.12em; color: oklch(0.42 0.06 245); }
  h1 { margin: 0 0 0.85rem; font-size: clamp(1.6rem, 2.6vi, 2.4rem); }
  .filter-bar { display: flex; flex-wrap: wrap; gap: 0.5rem; }
  .flag-badge { padding: 0.4rem 0.85rem; border: 1px solid oklch(0.75 0.015 250); border-radius: 999px; background: oklch(0.99 0.003 88); color: inherit; font-size: 0.85rem; cursor: pointer; }
  .flag-badge[data-active='true'] { background: oklch(0.22 0.02 255); color: oklch(0.96 0.006 88); border-color: oklch(0.22 0.02 255); }
  .flag-badge:focus-visible { outline: 2px solid oklch(0.45 0.12 245); outline-offset: 2px; }
  .vessel-panel { overflow-x: auto; padding: 1rem; background: oklch(0.99 0.003 88); border: 1px solid oklch(0.82 0.012 90); border-radius: 12px; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { text-align: left; padding: 0.65rem 0.75rem; border-bottom: 1px solid oklch(0.86 0.01 90); font-size: 0.875rem; }
  .status-tag { display: inline-block; padding: 0.15rem 0.45rem; border: 1px solid oklch(0.74 0.02 250); border-radius: 2px; font-size: 0.75rem; }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        "  .flag-badge { padding: 0.4rem 0.85rem; border: 1px solid oklch(0.75 0.015 250); border-radius: 999px; background: oklch(0.99 0.003 88); color: inherit; font-size: 0.85rem; cursor: pointer; }",
        "  .flag-badge { padding: 0.4rem 0.85rem; border: 1px solid oklch(0.75 0.015 250); border-radius: 2px; background: oklch(0.99 0.003 88); color: inherit; font-size: 0.85rem; cursor: pointer; }",
    )
    edit_2 = (
        "  .vessel-panel { overflow-x: auto; padding: 1rem; background: oklch(0.99 0.003 88); border: 1px solid oklch(0.82 0.012 90); border-radius: 12px; }",
        "  .vessel-panel { overflow-x: auto; padding: 1rem; background: oklch(0.99 0.003 88); border: 1px solid oklch(0.82 0.012 90); border-radius: 2px; }",
    )

    return make_browser_repair_trajectory(
        rid="v9_acp_repair_11_world_max_radius_pill",
        eval_bucket="enterprise_editorial",
        workspace="harbour-registry-editorial",
        title="Harbour Vessel Registry",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/App.svelte", "src/main.ts"],
        target_path="src/App.svelte",
        user_prompt="Verify the Harbour Vessel Registry in headless Chrome and fix any `world_max_radius` pill/card radius violations so every surface adheres to our sharp `<= 2px` architectural corner spec.",
        buggy_src=buggy,
        edits=[edit_1, edit_2],
        initial_vb_viewport="1440x900",
        initial_vb_fail_report=format_cdp_report(
            "http://127.0.0.1:4183/",
            "Harbour Vessel Registry",
            "1440x900",
            1440,
            False,
            44,
            preview="PORT AUTHORITY TONNAGE LEDGER\nHarbour Vessel Registry",
            extra_notes="world_max_radius: .flag-badge computed border-radius 999px (> 2px); .vessel-panel computed border-radius 12px (> 2px)",
        ),
        think_start="Discover workspace files and run a baseline `pnpm run build` before checking in the browser.",
        think_dev="Start the dev server detached on port 4183.",
        think_initial_vb="Run `verify_browser` at `1440x900` to capture exact elements violating `world_max_radius`.",
        think_read="`verify_browser` flagged `.flag-badge` (`999px`) and `.vessel-panel` (`12px`). Read `src/App.svelte` completely before editing.",
        think_edit="Replace `border-radius: 999px;` on `.flag-badge` and `border-radius: 12px;` on `.vessel-panel` with `border-radius: 2px;` using surgical `edit_file` calls.",
        think_rebuild="Run `pnpm run check && pnpm run lint && pnpm run build` to confirm zero warnings and clean bundle.",
        think_reverify="Re-verify both desktop (`1440x900`) and mobile (`390x844`) via `verify_browser` to confirm sharp `2px` radii and zero overflow.",
        think_final="Both `world_max_radius` violations are fixed and verified. Report concisely.",
        final_summary=(
            "Fixed the `world_max_radius` violations in `src/App.svelte`:\n"
            "- Updated `.flag-badge` from `border-radius: 999px` to `border-radius: 2px`.\n"
            "- Updated `.vessel-panel` from `border-radius: 12px` to `border-radius: 2px`.\n"
            "- Re-verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) pass cleanly."
        ),
        port=4183,
        preview_text="PORT AUTHORITY TONNAGE LEDGER\nHarbour Vessel Registry",
        element_count=44,
    )


def build_12_oklch_hex_tokens() -> dict[str, Any]:
    buggy = """<script lang="ts">
  interface MapPlate {
    code: string;
    title: string;
    scale: string;
    projection: string;
  }

  const PLATES: MapPlate[] = [
    { code: 'PL-01', title: 'Engadin Glacial Basin', scale: '1:25,000', projection: 'Swiss LV95' },
    { code: 'PL-02', title: 'Rhone Alluvial Plain', scale: '1:50,000', projection: 'Swiss LV95' },
    { code: 'PL-03', title: 'Jura Karst Escarpment', scale: '1:25,000', projection: 'Swiss LV95' },
  ];

  let activeCode = $state<string>('PL-01');
  const activePlate = $derived(PLATES.find((p) => p.code === activeCode) ?? PLATES[0]);
</script>

<main class="press-sheet">
  <header class="press-head">
    <p class="imprint">CARTOGRAPHIC PRESS · ARCHIVE EDITION</p>
    <h1>Topographic Specimen Plates</h1>
  </header>
  <section class="plate-grid">
    <nav class="plate-index" aria-label="Plate selector">
      {#each PLATES as plate (plate.code)}
        <button type="button" class="plate-btn" data-active={plate.code === activeCode} onclick={() => (activeCode = plate.code)}>
          <span>{plate.code}</span>
          <strong>{plate.title}</strong>
        </button>
      {/each}
    </nav>
    <article class="plate-detail">
      <p class="plate-code">{activePlate.code}</p>
      <h2>{activePlate.title}</h2>
      <p class="spec-line">Scale {activePlate.scale} · Projection {activePlate.projection}</p>
    </article>
  </section>
</main>

<style>
  .press-sheet { min-height: 100svh; padding: clamp(1rem, 3vi, 2.5rem); background: #f3efe7; color: #191b1f; font-family: Georgia, serif; }
  .press-head { margin-bottom: 1.5rem; border-bottom: 1px solid #cfc9bc; padding-bottom: 1rem; }
  .imprint { margin: 0 0 0.25rem; font-family: system-ui, sans-serif; font-size: 0.75rem; letter-spacing: 0.12em; color: #9c3d22; }
  h1 { margin: 0; font-size: clamp(1.75rem, 3vi, 2.75rem); line-height: 1.08; }
  .plate-grid { display: grid; gap: 1.25rem; grid-template-columns: repeat(auto-fit, minmax(min(100%, 17rem), 1fr)); }
  .plate-index { display: grid; gap: 0.5rem; align-content: start; }
  .plate-btn { display: grid; gap: 0.2rem; text-align: left; padding: 0.85rem; background: #faf8f3; color: #191b1f; border: 1px solid #cfc9bc; border-radius: 2px; cursor: pointer; }
  .plate-btn[data-active='true'] { border-color: #9c3d22; }
  .plate-btn:focus-visible { outline: 2px solid #9c3d22; outline-offset: 2px; }
  .plate-detail { padding: 1.25rem; background: #faf8f3; border: 1px solid #cfc9bc; border-radius: 2px; }
  .plate-code { margin: 0 0 0.35rem; font-family: monospace; font-size: 0.8rem; color: #9c3d22; }
  h2 { margin: 0 0 0.5rem; font-size: 1.4rem; }
  .spec-line { margin: 0; font-family: system-ui, sans-serif; font-size: 0.9rem; color: #434750; font-variant-numeric: tabular-nums; }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        """  .press-sheet { min-height: 100svh; padding: clamp(1rem, 3vi, 2.5rem); background: #f3efe7; color: #191b1f; font-family: Georgia, serif; }
  .press-head { margin-bottom: 1.5rem; border-bottom: 1px solid #cfc9bc; padding-bottom: 1rem; }
  .imprint { margin: 0 0 0.25rem; font-family: system-ui, sans-serif; font-size: 0.75rem; letter-spacing: 0.12em; color: #9c3d22; }
  h1 { margin: 0; font-size: clamp(1.75rem, 3vi, 2.75rem); line-height: 1.08; }
  .plate-grid { display: grid; gap: 1.25rem; grid-template-columns: repeat(auto-fit, minmax(min(100%, 17rem), 1fr)); }
  .plate-index { display: grid; gap: 0.5rem; align-content: start; }
  .plate-btn { display: grid; gap: 0.2rem; text-align: left; padding: 0.85rem; background: #faf8f3; color: #191b1f; border: 1px solid #cfc9bc; border-radius: 2px; cursor: pointer; }
  .plate-btn[data-active='true'] { border-color: #9c3d22; }
  .plate-btn:focus-visible { outline: 2px solid #9c3d22; outline-offset: 2px; }
  .plate-detail { padding: 1.25rem; background: #faf8f3; border: 1px solid #cfc9bc; border-radius: 2px; }
  .plate-code { margin: 0 0 0.35rem; font-family: monospace; font-size: 0.8rem; color: #9c3d22; }
  h2 { margin: 0 0 0.5rem; font-size: 1.4rem; }
  .spec-line { margin: 0; font-family: system-ui, sans-serif; font-size: 0.9rem; color: #434750; font-variant-numeric: tabular-nums; }""",
        """  .press-sheet { --paper: oklch(0.95 0.01 86); --card: oklch(0.98 0.006 86); --ink: oklch(0.19 0.012 260); --ink-muted: oklch(0.39 0.015 260); --rule: oklch(0.83 0.014 86); --vermilion: oklch(0.47 0.13 34); min-height: 100svh; padding: clamp(1rem, 3vi, 2.5rem); background: var(--paper); color: var(--ink); font-family: Georgia, serif; }
  .press-head { margin-bottom: 1.5rem; border-bottom: 1px solid var(--rule); padding-bottom: 1rem; }
  .imprint { margin: 0 0 0.25rem; font-family: system-ui, sans-serif; font-size: 0.75rem; letter-spacing: 0.12em; color: var(--vermilion); }
  h1 { margin: 0; font-size: clamp(1.75rem, 3vi, 2.75rem); line-height: 1.08; }
  .plate-grid { display: grid; gap: 1.25rem; grid-template-columns: repeat(auto-fit, minmax(min(100%, 17rem), 1fr)); }
  .plate-index { display: grid; gap: 0.5rem; align-content: start; }
  .plate-btn { display: grid; gap: 0.2rem; text-align: left; padding: 0.85rem; background: var(--card); color: var(--ink); border: 1px solid var(--rule); border-radius: 2px; cursor: pointer; }
  .plate-btn[data-active='true'] { border-color: var(--vermilion); }
  .plate-btn:focus-visible { outline: 2px solid var(--vermilion); outline-offset: 2px; }
  .plate-detail { padding: 1.25rem; background: var(--card); border: 1px solid var(--rule); border-radius: 2px; }
  .plate-code { margin: 0 0 0.35rem; font-family: monospace; font-size: 0.8rem; color: var(--vermilion); }
  h2 { margin: 0 0 0.5rem; font-size: 1.4rem; }
  .spec-line { margin: 0; font-family: system-ui, sans-serif; font-size: 0.9rem; color: var(--ink-muted); font-variant-numeric: tabular-nums; }""",
    )

    return make_browser_repair_trajectory(
        rid="v9_acp_repair_12_oklch_hex_tokens",
        eval_bucket="enterprise_editorial",
        workspace="cartographic-press-editorial",
        title="Topographic Specimen Plates",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/App.svelte", "src/main.ts"],
        target_path="src/App.svelte",
        user_prompt="Run an explicit `css_seo_engine` (`css-type-verify`) CSS audit alongside `verify_browser` on this Cartographic Press page. Convert any legacy `#hex` colors violating `require_oklch_tokens` into calibrated `oklch(...)` custom properties and re-verify.",
        buggy_src=buggy,
        edits=[edit_1],
        initial_vb_viewport="1440x900",
        initial_vb_fail_report=format_cdp_report(
            "http://127.0.0.1:4184/",
            "Topographic Specimen Plates",
            "1440x900",
            1440,
            False,
            32,
            preview="CARTOGRAPHIC PRESS · ARCHIVE EDITION\nTopographic Specimen Plates",
            extra_notes="require_oklch_tokens: detected 6 legacy #hex color literals in src/App.svelte <style>",
        ),
        think_start="Discover workspace files and confirm the baseline build before running the requested CSS audit and browser check.",
        think_dev="Start `vp dev` detached on port 4184.",
        think_initial_vb="The user explicitly requested a `css_seo_engine` (`css-type-verify`) audit alongside `verify_browser`. Run both now to capture every non-OKLCH color declaration.",
        think_read="Both `verify_browser` and `css-type-verify` flagged 6 legacy `#hex` color literals (`#f3efe7`, `#191b1f`, `#cfc9bc`, `#9c3d22`, `#faf8f3`, `#434750`). Read `src/App.svelte` completely before editing.",
        think_edit="Replace all `#hex` literals in `<style>` with scoped calibrated `oklch(...)` custom properties (`--paper`, `--card`, `--ink`, `--ink-muted`, `--rule`, `--vermilion`) preserving warm editorial contrast.",
        think_rebuild="Re-run `pnpm run check && pnpm run lint && pnpm run build` and `css_seo_engine` (`css-type-verify`) to verify zero hex colors and zero warnings.",
        think_reverify="Re-verify desktop (`1440x900`) and mobile (`390x844`) via `verify_browser`.",
        think_final="All `#hex` tokens are migrated to calibrated `oklch(...)` variables and both audits pass cleanly.",
        final_summary=(
            "Resolved `require_oklch_tokens` in `src/App.svelte`:\n"
            "- Replaced all 6 legacy `#hex` literals with scoped calibrated `oklch(...)` custom properties (`--paper`, `--card`, `--ink`, `--ink-muted`, `--rule`, `--vermilion`).\n"
            "- Verified `css_seo_engine` (`css-type-verify`), `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) all pass with 0 warnings."
        ),
        port=4184,
        preview_text="CARTOGRAPHIC PRESS · ARCHIVE EDITION\nTopographic Specimen Plates",
        element_count=32,
        explicit_css_seo_subcmd="css-type-verify",
        css_seo_fail_out="exit_code: 1\ncss-seo-engine css-type-verify: FAIL — require_oklch_tokens found 6 #hex colors in src/App.svelte",
    )


def build_13_low_apca_body_contrast() -> dict[str, Any]:
    buggy = """<script lang="ts">
  interface KilnLot {
    lotId: string;
    species: string;
    moisturePct: string;
    grade: string;
  }

  const LOTS: KilnLot[] = [
    { lotId: 'KL-401', species: 'European Larch', moisturePct: '11.4%', grade: 'Structural C24' },
    { lotId: 'KL-402', species: 'Nordic Spruce', moisturePct: '12.1%', grade: 'Joinery A1' },
    { lotId: 'KL-403', species: 'White Oak', moisturePct: '9.8%', grade: 'Cabinet Select' },
  ];
</script>

<main class="kiln-ledger">
  <header class="kiln-head">
    <p class="mill-tag">SAWMILL KILN BAY 02 · BATCH MOISTURE LOG</p>
    <h1>Timber Kiln Grading Ledger</h1>
    <p class="body-note">Equilibrium moisture targets are verified across three core probes prior to planing release.</p>
  </header>
  <div class="ledger-card">
    <table>
      <thead>
        <tr><th>Lot</th><th>Species</th><th>Core Moisture</th><th>Grade</th></tr>
      </thead>
      <tbody>
        {#each LOTS as lot (lot.lotId)}
          <tr>
            <td>{lot.lotId}</td>
            <td>{lot.species}</td>
            <td>{lot.moisturePct}</td>
            <td>{lot.grade}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
</main>

<style>
  .kiln-ledger { --surface: oklch(0.16 0.01 255); --surface-alt: oklch(0.2 0.012 255); --ink-body: oklch(0.46 0.01 250); --ink-muted: oklch(0.39 0.01 250); --accent: oklch(0.75 0.11 65); min-height: 100svh; display: grid; align-content: start; gap: 1.25rem; padding: clamp(1rem, 3vi, 2.5rem); background: var(--surface); color: var(--ink-body); font-family: system-ui, sans-serif; }
  .mill-tag { margin: 0 0 0.25rem; font-size: 0.75rem; letter-spacing: 0.12em; color: var(--accent); }
  h1 { margin: 0 0 0.5rem; font-size: clamp(1.6rem, 2.7vi, 2.4rem); color: oklch(0.94 0.008 90); }
  .body-note { margin: 0; max-width: 58ch; line-height: 1.55; color: var(--ink-muted); }
  .ledger-card { overflow-x: auto; background: var(--surface-alt); border: 1px solid oklch(0.3 0.015 255); border-radius: 2px; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { text-align: left; padding: 0.75rem 0.9rem; border-bottom: 1px solid oklch(0.28 0.015 255); font-size: 0.9rem; }
  th { color: var(--ink-muted); font-weight: 600; }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        "  .kiln-ledger { --surface: oklch(0.16 0.01 255); --surface-alt: oklch(0.2 0.012 255); --ink-body: oklch(0.46 0.01 250); --ink-muted: oklch(0.39 0.01 250); --accent: oklch(0.75 0.11 65);",
        "  .kiln-ledger { --surface: oklch(0.16 0.01 255); --surface-alt: oklch(0.2 0.012 255); --ink-body: oklch(0.91 0.008 90); --ink-muted: oklch(0.78 0.012 90); --accent: oklch(0.78 0.11 65);",
    )

    return make_browser_repair_trajectory(
        rid="v9_acp_repair_13_low_apca_body_contrast",
        eval_bucket="enterprise_editorial",
        workspace="timber-mill-ledger",
        title="Timber Kiln Grading Ledger",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/App.svelte", "src/main.ts"],
        target_path="src/App.svelte",
        user_prompt="Accessibility verification reported `low_apca_body` on the dark Timber Kiln Grading Ledger. Inspect in `verify_browser`, calibrate the OKLCH ink tokens in `src/App.svelte` so body and caption contrast cleanly exceed WCAG/APCA thresholds, and re-verify.",
        buggy_src=buggy,
        edits=[edit_1],
        initial_vb_viewport="1440x900",
        initial_vb_fail_report=format_cdp_report(
            "http://127.0.0.1:4185/",
            "Timber Kiln Grading Ledger",
            "1440x900",
            1440,
            False,
            34,
            preview="SAWMILL KILN BAY 02 · BATCH MOISTURE LOG\nTimber Kiln Grading Ledger",
            extra_notes="low_apca_body: body text APCA Lc=18.4 (< 60) on dark surface; .body-note APCA Lc=11.2 (< 60)",
        ),
        think_start="Discover workspace files and run a baseline build before starting the dev server.",
        think_dev="Start `vp dev` detached on port 4185.",
        think_initial_vb="Run `verify_browser` at `1440x900` to reproduce the `low_apca_body` contrast failure.",
        think_read="`verify_browser` confirmed `low_apca_body` (`Lc=18.4` on body copy, `Lc=11.2` on `.body-note`). Read `src/App.svelte` completely to inspect the dark-surface OKLCH ink tokens.",
        think_edit="On `--surface: oklch(0.16 0.01 255)`, `--ink-body: oklch(0.46 ...)` and `--ink-muted: oklch(0.39 ...)` are far too dark. Raise `--ink-body` to `oklch(0.91 0.008 90)` and `--ink-muted` to `oklch(0.78 0.012 90)` so both body and secondary copy comfortably exceed APCA Lc 60.",
        think_rebuild="Re-run `pnpm run check && pnpm run lint && pnpm run build` to confirm zero warnings and clean bundle.",
        think_reverify="Re-verify desktop (`1440x900`) and mobile (`390x844`) via `verify_browser` to confirm calibrated contrast and zero overflow.",
        think_final="Dark-mode APCA body contrast is calibrated and verified cleanly. Summarize the token adjustment.",
        final_summary=(
            "Resolved `low_apca_body` in `src/App.svelte`:\n"
            "- Calibrated `--ink-body` from `oklch(0.46 0.01 250)` to `oklch(0.91 0.008 90)` and `--ink-muted` from `oklch(0.39 0.01 250)` to `oklch(0.78 0.012 90)` against `--surface: oklch(0.16 0.01 255)`.\n"
            "- Re-verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) pass cleanly."
        ),
        port=4185,
        preview_text="SAWMILL KILN BAY 02 · BATCH MOISTURE LOG\nTimber Kiln Grading Ledger",
        element_count=34,
    )


def build_14_mobile_overflow_fixed_grid() -> dict[str, Any]:
    buggy = """<script lang="ts">
  interface Edition {
    sku: string;
    title: string;
    binding: string;
    pages: number;
  }

  const EDITIONS: Edition[] = [
    { sku: 'BD-101', title: 'Northern Timber Bridges 1880–1940', binding: 'Exposed Linen Smyth-Sewn', pages: 248 },
    { sku: 'BD-102', title: 'Foundry Type Specimens Vol. IV', binding: 'Quarter Buckram Board', pages: 192 },
    { sku: 'BD-103', title: 'Hydrographic Soundings Atlas', binding: 'Japanese Stab Cotton', pages: 164 },
  ];
</script>

<main class="bindery-page">
  <header class="bindery-head">
    <p class="press-mark">ANTWERP ARCHIVAL BINDERY · AUTUMN LIST</p>
    <h1>Monograph Bindery Catalog</h1>
  </header>
  <section class="spec-grid">
    <article class="spec-card">
      <h2>Paper Stock</h2>
      <p>115 gsm acid-free cotton rag milled in neutral warm white for archival permanence.</p>
    </article>
    <article class="spec-card">
      <h2>Thread &amp; Spine</h2>
      <p>Unbleached Belgian linen signatures sewn flat for full 180-degree plate opening.</p>
    </article>
  </section>
  <section class="edition-box">
    <table>
      <thead>
        <tr><th>SKU</th><th>Title</th><th>Binding</th><th>Pages</th></tr>
      </thead>
      <tbody>
        {#each EDITIONS as ed (ed.sku)}
          <tr>
            <td>{ed.sku}</td>
            <td>{ed.title}</td>
            <td>{ed.binding}</td>
            <td>{ed.pages}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  </section>
</main>

<style>
  .bindery-page { min-height: 100svh; display: grid; align-content: start; gap: 1.5rem; padding: clamp(1rem, 3vi, 2.5rem); background: oklch(0.96 0.008 86); color: oklch(0.19 0.014 255); font-family: Georgia, serif; }
  .press-mark { margin: 0 0 0.25rem; font-family: system-ui, sans-serif; font-size: 0.75rem; letter-spacing: 0.12em; color: oklch(0.45 0.09 35); }
  h1 { margin: 0; font-size: clamp(1.65rem, 2.8vi, 2.5rem); line-height: 1.08; }
  .spec-grid { display: grid; gap: 1rem; min-width: 640px; grid-template-columns: 300px 300px; }
  .spec-card { padding: 1.1rem; background: oklch(0.99 0.004 86); border: 1px solid oklch(0.83 0.014 86); border-radius: 2px; }
  .spec-card h2 { margin: 0 0 0.4rem; font-size: 1.1rem; }
  .spec-card p { margin: 0; font-family: system-ui, sans-serif; font-size: 0.9rem; line-height: 1.5; color: oklch(0.36 0.015 255); }
  .edition-box { overflow-x: auto; border: 1px solid oklch(0.83 0.014 86); border-radius: 2px; background: oklch(0.99 0.004 86); }
  table { width: 100%; border-collapse: collapse; font-family: system-ui, sans-serif; font-variant-numeric: tabular-nums; }
  th, td { text-align: left; padding: 0.65rem 0.8rem; border-bottom: 1px solid oklch(0.87 0.01 86); font-size: 0.875rem; }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        "  .spec-grid { display: grid; gap: 1rem; min-width: 640px; grid-template-columns: 300px 300px; }",
        "  .spec-grid { display: grid; gap: 1rem; min-width: 0; grid-template-columns: repeat(auto-fit, minmax(min(100%, 17rem), 1fr)); }",
    )

    return make_browser_repair_trajectory(
        rid="v9_acp_repair_14_mobile_overflow_fixed_grid",
        eval_bucket="enterprise_editorial",
        workspace="archival-bindery-catalog",
        title="Monograph Bindery Catalog",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/App.svelte", "src/main.ts"],
        target_path="src/App.svelte",
        user_prompt="Check the Monograph Bindery Catalog at mobile (`390x844`) via `verify_browser`. Fix any horizontal overflow surgically with `edit_file` and re-verify both desktop and mobile.",
        buggy_src=buggy,
        edits=[edit_1],
        initial_vb_viewport="390x844",
        initial_vb_fail_report=format_cdp_report(
            "http://127.0.0.1:4186/",
            "Monograph Bindery Catalog",
            "390x844",
            672,
            True,
            38,
            preview="ANTWERP ARCHIVAL BINDERY · AUTUMN LIST\nMonograph Bindery Catalog",
            extra_notes="mobile_overflow: scroll_width 672 exceeds viewport 390 by 282px",
        ),
        think_start="Discover workspace files and run `pnpm run build` to establish a clean build baseline.",
        think_dev="Start `vp dev` detached on port 4186.",
        think_initial_vb="Run `verify_browser` at `390x844` to inspect the reported horizontal overflow.",
        think_read="`verify_browser` reports `scroll_width: 672` (`horizontal_overflow: true`) on mobile `390x844`. Read `src/App.svelte` completely to locate the fixed-width CSS rule.",
        think_edit="`.spec-grid` declares `min-width: 640px; grid-template-columns: 300px 300px;`, forcing horizontal overflow on narrow viewports. Replace it with `min-width: 0; grid-template-columns: repeat(auto-fit, minmax(min(100%, 17rem), 1fr));`.",
        think_rebuild="Run `pnpm run check && pnpm run lint && pnpm run build` to verify zero warnings and clean production bundle.",
        think_reverify="Re-verify both `1440x900` and `390x844` via `verify_browser` to confirm `scroll_width: 390` and zero overflow.",
        think_final="Mobile overflow is completely eliminated. Summarize cleanly.",
        final_summary=(
            "Eliminated the `282px` mobile horizontal overflow in `src/App.svelte`:\n"
            "- Replaced `min-width: 640px; grid-template-columns: 300px 300px;` on `.spec-grid` with `min-width: 0; grid-template-columns: repeat(auto-fit, minmax(min(100%, 17rem), 1fr));`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844` both report `horizontal_overflow: false`)."
        ),
        port=4186,
        preview_text="ANTWERP ARCHIVAL BINDERY · AUTUMN LIST\nMonograph Bindery Catalog",
        element_count=38,
    )


def build_15_reduced_motion_invisible_hero_editorial() -> dict[str, Any]:
    buggy = """<script lang="ts">
  interface SeismicEvent {
    id: string;
    station: string;
    magnitude: string;
    depthKm: string;
  }

  const EVENTS: SeismicEvent[] = [
    { id: 'EV-91', station: 'VALAIS-04', magnitude: '2.4 ML', depthKm: '8.2 km' },
    { id: 'EV-92', station: 'GRAUBUNDEN-02', magnitude: '1.9 ML', depthKm: '11.6 km' },
    { id: 'EV-93', station: 'TICINO-07', magnitude: '2.8 ML', depthKm: '6.9 km' },
  ];
</script>

<main class="bulletin-page">
  <header class="bulletin-hero">
    <p class="network">REGIONAL BROADBAND SEISMOGRAPH NETWORK</p>
    <h1>Alpine Seismic Event Bulletin</h1>
    <p class="deck">Automated phase picks and focal depth summaries updated every fifteen minutes.</p>
  </header>
  <section class="event-table-wrap">
    <table>
      <thead>
        <tr><th>Event</th><th>Station</th><th>Magnitude</th><th>Focal Depth</th></tr>
      </thead>
      <tbody>
        {#each EVENTS as ev (ev.id)}
          <tr>
            <td>{ev.id}</td>
            <td>{ev.station}</td>
            <td>{ev.magnitude}</td>
            <td>{ev.depthKm}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  </section>
</main>

<style>
  .bulletin-page { min-height: 100svh; display: grid; align-content: start; gap: 1.5rem; padding: clamp(1rem, 3vi, 2.5rem); background: oklch(0.96 0.006 90); color: oklch(0.18 0.015 260); font-family: system-ui, sans-serif; }
  .bulletin-hero { opacity: 0; transform: translateY(10px); animation: riseIn 550ms ease forwards; border-bottom: 1px solid oklch(0.82 0.012 90); padding-bottom: 1.25rem; }
  @keyframes riseIn { to { opacity: 1; transform: translateY(0); } }
  .network { margin: 0 0 0.25rem; font-size: 0.75rem; letter-spacing: 0.12em; color: oklch(0.45 0.11 26); }
  h1 { margin: 0 0 0.45rem; font-size: clamp(1.7rem, 3vi, 2.6rem); line-height: 1.06; }
  .deck { margin: 0; max-width: 56ch; color: oklch(0.36 0.015 260); line-height: 1.5; }
  .event-table-wrap { overflow-x: auto; border: 1px solid oklch(0.82 0.012 90); border-radius: 2px; background: oklch(0.99 0.003 90); }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { text-align: left; padding: 0.7rem 0.85rem; border-bottom: 1px solid oklch(0.87 0.01 90); font-size: 0.875rem; }
  @media (prefers-reduced-motion: reduce) {
    .bulletin-hero { animation: none !important; }
  }
</style>"""

    edit_1 = (
        "  .bulletin-hero { opacity: 0; transform: translateY(10px); animation: riseIn 550ms ease forwards; border-bottom: 1px solid oklch(0.82 0.012 90); padding-bottom: 1.25rem; }\n  @keyframes riseIn { to { opacity: 1; transform: translateY(0); } }",
        "  .bulletin-hero { opacity: 1; transform: none; border-bottom: 1px solid oklch(0.82 0.012 90); padding-bottom: 1.25rem; }\n  @media (prefers-reduced-motion: no-preference) {\n    .bulletin-hero { animation: riseIn 450ms ease both; }\n  }\n  @keyframes riseIn {\n    from { opacity: 0.01; transform: translateY(8px); }\n    to { opacity: 1; transform: translateY(0); }\n  }",
    )
    edit_2 = (
        "  @media (prefers-reduced-motion: reduce) {\n    .bulletin-hero { animation: none !important; }\n  }",
        "  @media (prefers-reduced-motion: reduce) {\n    .bulletin-hero { opacity: 1; transform: none; animation: none !important; transition-duration: 0.01ms !important; }\n  }",
    )

    return make_browser_repair_trajectory(
        rid="v9_acp_repair_15_reduced_motion_invisible_hero_editorial",
        eval_bucket="enterprise_editorial",
        workspace="seismic-bulletin-editorial",
        title="Alpine Seismic Event Bulletin",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/App.svelte", "src/main.ts"],
        target_path="src/App.svelte",
        user_prompt="Our reduced-motion accessibility check flagged `reduced_motion_invisible_hero` on the Alpine Seismic Event Bulletin. Verify in `verify_browser`, fix the CSS in `src/App.svelte` surgically, and re-verify.",
        buggy_src=buggy,
        edits=[edit_1, edit_2],
        initial_vb_viewport="1440x900",
        initial_vb_fail_report=format_cdp_report(
            "http://127.0.0.1:4187/",
            "Alpine Seismic Event Bulletin",
            "1440x900",
            1440,
            False,
            34,
            preview="Alpine Seismic Event Bulletin",
            extra_notes="reduced_motion_invisible_hero: .bulletin-hero remains at opacity: 0 when prefers-reduced-motion: reduce disables animation",
        ),
        think_start="Discover workspace files and confirm the baseline production build before launching the dev server.",
        think_dev="Start `vp dev` detached on port 4187.",
        think_initial_vb="Run `verify_browser` on port 4187 to reproduce the invisible hero under reduced motion.",
        think_read="`verify_browser` confirmed `.bulletin-hero` stays at `opacity: 0` when reduced motion disables animations. Read `src/App.svelte` completely before editing.",
        think_edit="Set `.bulletin-hero` base state to `opacity: 1; transform: none;`, apply `riseIn` only inside `@media (prefers-reduced-motion: no-preference)`, and keep `opacity: 1; transform: none;` explicitly under `@media (prefers-reduced-motion: reduce)`.",
        think_rebuild="Run `pnpm run check && pnpm run lint && pnpm run build` to verify zero warnings and clean bundle.",
        think_reverify="Re-verify desktop (`1440x900`) and mobile (`390x844`) via `verify_browser` to confirm the hero renders visibly with zero errors.",
        think_final="The hero header is now immediately visible under reduced motion and all checks pass. Summarize cleanly.",
        final_summary=(
            "Resolved `reduced_motion_invisible_hero` in `src/App.svelte`:\n"
            "- Changed `.bulletin-hero` default state from `opacity: 0; transform: translateY(10px)` to `opacity: 1; transform: none`.\n"
            "- Scoped the `riseIn` animation to `@media (prefers-reduced-motion: no-preference)` and preserved `opacity: 1; transform: none` inside `@media (prefers-reduced-motion: reduce)`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) pass cleanly."
        ),
        port=4187,
        preview_text="REGIONAL BROADBAND SEISMOGRAPH NETWORK\nAlpine Seismic Event Bulletin",
        element_count=34,
    )


def build_16_tabular_nums_and_important_hygiene() -> dict[str, Any]:
    buggy = """<script lang="ts">
  interface BasinReading {
    basin: string;
    inflowCms: string;
    levelM: string;
    state: 'nominal' | 'spillway';
  }

  const READINGS: BasinReading[] = [
    { basin: 'Upper Inn Basin', inflowCms: '142.6', levelM: '1742.4', state: 'nominal' },
    { basin: 'Drava Cascade 02', inflowCms: '218.4', levelM: '1108.9', state: 'spillway' },
    { basin: 'Mura Intake Weir', inflowCms: '96.2', levelM: '894.1', state: 'nominal' },
  ];
</script>

<main class="hydro-ops">
  <header class="hydro-head">
    <p class="dispatch">HYDROELECTRIC DISPATCH · TELEMETRY BOARD</p>
    <h1>Reservoir Inflow &amp; Spillway Log</h1>
  </header>
  <div class="table-shell">
    <table class="telemetry-table">
      <thead>
        <tr><th>Basin</th><th>Inflow (m3/s)</th><th>Head (m)</th><th>Gate State</th></tr>
      </thead>
      <tbody>
        {#each READINGS as r (r.basin)}
          <tr>
            <td>{r.basin}</td>
            <td>{r.inflowCms}</td>
            <td>{r.levelM}</td>
            <td class="status-cell" data-state={r.state}>{r.state}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
</main>

<style>
  .hydro-ops { min-height: 100svh; display: grid; align-content: start; gap: 1.25rem; padding: clamp(1rem, 3vi, 2.25rem); background: oklch(0.15 0.015 235); color: oklch(0.92 0.01 215); font-family: system-ui, sans-serif; }
  .dispatch { margin: 0 0 0.25rem; font-size: 0.75rem; letter-spacing: 0.12em; color: oklch(0.75 0.1 200); }
  h1 { margin: 0; font-size: clamp(1.5rem, 2.5vi, 2.3rem); }
  .table-shell { overflow-x: auto; border: 1px solid oklch(0.32 0.025 235); border-radius: 2px; background: oklch(0.19 0.016 235); }
  .telemetry-table { width: 100%; border-collapse: collapse; }
  .telemetry-table th, .telemetry-table td { text-align: left; padding: 0.7rem 0.85rem; border-bottom: 1px solid oklch(0.28 0.02 235); font-size: 0.875rem; }
  .status-cell { color: oklch(0.84 0.12 75); text-transform: uppercase; font-size: 0.75rem; letter-spacing: 0.08em; }
  .status-cell[data-state='nominal'] { color: oklch(0.76 0.13 155) !important; }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        "  .telemetry-table { width: 100%; border-collapse: collapse; }\n  .telemetry-table th, .telemetry-table td { text-align: left; padding: 0.7rem 0.85rem; border-bottom: 1px solid oklch(0.28 0.02 235); font-size: 0.875rem; }\n  .status-cell { color: oklch(0.84 0.12 75); text-transform: uppercase; font-size: 0.75rem; letter-spacing: 0.08em; }\n  .status-cell[data-state='nominal'] { color: oklch(0.76 0.13 155) !important; }",
        "  .telemetry-table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }\n  .telemetry-table th, .telemetry-table td { text-align: left; padding: 0.7rem 0.85rem; border-bottom: 1px solid oklch(0.28 0.02 235); font-size: 0.875rem; }\n  .telemetry-table .status-cell { color: oklch(0.84 0.12 75); text-transform: uppercase; font-size: 0.75rem; letter-spacing: 0.08em; }\n  .telemetry-table .status-cell[data-state='nominal'] { color: oklch(0.76 0.13 155); }",
    )

    return make_build_repair_trajectory(
        rid="v9_acp_repair_16_tabular_nums_and_important_hygiene",
        eval_bucket="enterprise_editorial",
        workspace="hydro-reservoir-ops",
        title="Reservoir Inflow & Spillway Log",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/App.svelte", "src/main.ts"],
        target_path="src/App.svelte",
        user_prompt="Run `pnpm run lint && pnpm run check` on the Hydroelectric Reservoir Telemetry Board. Fix the CSS hygiene failures (missing `tabular-nums` on `<table>` and `!important` outside reduced motion) surgically and verify the live render.",
        initial_cmd="pnpm run lint && pnpm run check",
        initial_cmd_err=(
            "exit_code: 1\n"
            "design-hygiene(src/App.svelte): <table> element missing `font-variant-numeric: tabular-nums`.\n"
            "design-hygiene(src/App.svelte:47): Disallowed `!important` outside `@media (prefers-reduced-motion: reduce)` on `.status-cell[data-state='nominal']`."
        ),
        buggy_src=buggy,
        edits=[edit_1],
        think_discover="Discover workspace files and run `pnpm run lint && pnpm run check` to capture the exact CSS hygiene diagnostics.",
        think_read="Read `src/App.svelte` completely to inspect `.telemetry-table` and `.status-cell` rules before editing.",
        think_edit="Add `font-variant-numeric: tabular-nums;` to `.telemetry-table` so numeric inflow/head columns align cleanly, and remove `!important` from `.status-cell[data-state='nominal']` using normal selector specificity `.telemetry-table .status-cell[data-state='nominal']`.",
        think_verify_build="Run `pnpm run check && pnpm run lint && pnpm run build` to confirm all hygiene, type, and bundle checks pass.",
        think_start_dev="Start `vp dev` detached on port 4188 before verifying in headless Chrome.",
        think_verify_browser="Run `verify_browser` at `1440x900` and `390x844` to confirm clean table rendering and zero horizontal overflow.",
        think_final="Both CSS hygiene defects are resolved and verified. Summarize concisely.",
        final_summary=(
            "Resolved both CSS hygiene issues in `src/App.svelte`:\n"
            "- Added `font-variant-numeric: tabular-nums;` to `.telemetry-table`.\n"
            "- Removed `!important` from `.status-cell[data-state='nominal']`, using `.telemetry-table .status-cell[data-state='nominal']` specificity instead.\n"
            "- Verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) pass cleanly."
        ),
        port=4188,
        preview_text="HYDROELECTRIC DISPATCH · TELEMETRY BOARD\nReservoir Inflow & Spillway Log",
        element_count=36,
    )


# ===========================================================================
# BUCKET 3: sveltekit_core (8 trajectories)
# ===========================================================================

def build_17_svelte5_state_referenced_locally() -> dict[str, Any]:
    buggy = """<script lang="ts">
  interface Props {
    initialToleranceMm?: number;
  }

  let { initialToleranceMm = 0.08 }: Props = $props();
  let toleranceMm = $state<number>(0.08);
  let upperLimit = toleranceMm * 1.25;

  interface BatchSample {
    id: string;
    deviationMm: number;
  }

  const SAMPLES: BatchSample[] = [
    { id: 'CS-101', deviationMm: 0.04 },
    { id: 'CS-102', deviationMm: 0.09 },
    { id: 'CS-103', deviationMm: 0.14 },
  ];

  let outOfSpec = SAMPLES.filter((s) => s.deviationMm > upperLimit);
</script>

<main class="inspector-shell">
  <header class="inspector-head">
    <p class="shop-code">PRECISION FOUNDRY QA · SPEC {initialToleranceMm.toFixed(2)} MM</p>
    <h1>Casting Tolerance Inspector</h1>
  </header>
  <div class="ctrl-box">
    <label for="tol-input">Base Tolerance ({toleranceMm.toFixed(2)} mm · Upper Cap {upperLimit.toFixed(3)} mm)</label>
    <input id="tol-input" type="range" min="0.04" max="0.20" step="0.01" bind:value={toleranceMm} />
  </div>
  <section class="sample-grid">
    {#each SAMPLES as sample (sample.id)}
      <article class="sample-card" data-reject={sample.deviationMm > upperLimit}>
        <strong>{sample.id}</strong>
        <span>Deviation: {sample.deviationMm.toFixed(2)} mm</span>
      </article>
    {/each}
  </section>
  <p class="summary-line">Flagged above cap: <strong>{outOfSpec.length}</strong> / {SAMPLES.length}</p>
</main>

<style>
  .inspector-shell { min-height: 100svh; display: grid; align-content: start; gap: 1.25rem; padding: clamp(1rem, 3vi, 2.25rem); background: oklch(0.96 0.006 88); color: oklch(0.18 0.015 255); font-family: system-ui, sans-serif; }
  .shop-code { margin: 0 0 0.25rem; font-size: 0.75rem; letter-spacing: 0.11em; color: oklch(0.45 0.08 35); }
  h1 { margin: 0; font-size: clamp(1.5rem, 2.5vi, 2.3rem); }
  .ctrl-box { display: grid; gap: 0.4rem; max-width: 28rem; font-variant-numeric: tabular-nums; }
  .sample-grid { display: grid; gap: 0.85rem; grid-template-columns: repeat(auto-fit, minmax(min(100%, 14rem), 1fr)); }
  .sample-card { display: grid; gap: 0.3rem; padding: 0.9rem; background: oklch(0.99 0.003 88); border: 1px solid oklch(0.82 0.012 88); border-radius: 2px; font-variant-numeric: tabular-nums; }
  .sample-card[data-reject='true'] { border-color: oklch(0.5 0.15 28); }
  .summary-line { margin: 0; font-size: 0.9rem; color: oklch(0.35 0.015 255); font-variant-numeric: tabular-nums; }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        "  let upperLimit = toleranceMm * 1.25;",
        "  const upperLimit = $derived(toleranceMm * 1.25);",
    )
    edit_2 = (
        "  let outOfSpec = SAMPLES.filter((s) => s.deviationMm > upperLimit);",
        "  const outOfSpec = $derived(SAMPLES.filter((s) => s.deviationMm > upperLimit));",
    )

    return make_build_repair_trajectory(
        rid="v9_acp_repair_17_svelte5_state_referenced_locally",
        eval_bucket="sveltekit_core",
        workspace="foundry-inspector-s5",
        title="Casting Tolerance Inspector",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/App.svelte", "src/main.ts"],
        target_path="src/App.svelte",
        user_prompt="Run `pnpm run check` on the Casting Tolerance Inspector. `svelte-check --tsgo` is failing with Svelte 5.60 `state_referenced_locally` warnings; convert the derived computations cleanly to runes and verify.",
        initial_cmd="pnpm run check",
        initial_cmd_err=(
            "exit_code: 1\n"
            "src/App.svelte:8:20\n"
            "Warn: This reference only captures the initial value of `toleranceMm`. Did you mean to reference it inside a closure instead? (svelte: state_referenced_locally)\n"
            "svelte-check found 0 errors and 1 warning (failed --threshold warning)"
        ),
        buggy_src=buggy,
        edits=[edit_1, edit_2],
        think_discover="Discover workspace files and run `pnpm run check` to reproduce the exact Svelte 5.60 `state_referenced_locally` warning.",
        think_read="`upperLimit` reads reactive `toleranceMm` directly at script top level instead of using `$derived`, and `outOfSpec` also needs `$derived` to stay reactive when the slider moves. Read `src/App.svelte` completely first.",
        think_edit="Convert `upperLimit` and `outOfSpec` to `$derived(...)` so both react live to `toleranceMm` with zero `state_referenced_locally` warnings.",
        think_verify_build="Re-run `pnpm run check && pnpm run lint && pnpm run build` to verify 0 errors and 0 warnings.",
        think_start_dev="Start `vp dev` detached on port 4189.",
        think_verify_browser="Verify the live page at `1440x900` and `390x844` via `verify_browser`.",
        think_final="Both reactive values now use `$derived` with 0 Svelte compiler warnings. Summarize cleanly.",
        final_summary=(
            "Resolved the Svelte 5.60 `state_referenced_locally` warning in `src/App.svelte`:\n"
            "- Converted `upperLimit` and `outOfSpec` from one-time top-level evaluations to `$derived(...)`.\n"
            "- Verified `svelte-check --tsgo` (0 errors, 0 warnings), `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) pass cleanly."
        ),
        port=4189,
        preview_text="PRECISION FOUNDRY QA · SPEC 0.08 MM\nCasting Tolerance Inspector",
        element_count=26,
    )


def build_18_svelte5_const_state_mutation() -> dict[str, Any]:
    buggy = """<script lang="ts">
  import type { Attachment } from 'svelte/attachments';

  type BandId = 'ir-1550' | 'vis-632' | 'uv-355';
  interface ChannelSpec {
    id: BandId;
    label: string;
    wavelengthNm: number;
  }

  const CHANNELS: ChannelSpec[] = [
    { id: 'ir-1550', label: 'Telecom IR', wavelengthNm: 1550 },
    { id: 'vis-632', label: 'HeNe Reference', wavelengthNm: 632 },
    { id: 'uv-355', label: 'Harmonic UV', wavelengthNm: 355 },
  ];

  const activeBand = $state<BandId>('vis-632');
  const activeChannel = $derived(CHANNELS.find((c) => c.id === activeBand) ?? CHANNELS[0]);

  const attachIndicator: Attachment<HTMLCanvasElement> = (canvas) => {
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const draw = (): void => {
      const w = Math.max(1, canvas.clientWidth);
      const h = Math.max(1, canvas.clientHeight);
      canvas.width = w;
      canvas.height = h;
      ctx.fillStyle = '#14171c';
      ctx.fillRect(0, 0, w, h);
      ctx.strokeStyle = '#5eb69c';
      ctx.lineWidth = 2;
      ctx.beginPath();
      for (let x = 0; x <= w; x += 4) {
        const freq = activeChannel.wavelengthNm / 120;
        const y = h * 0.5 + Math.sin((x / w) * freq * Math.PI) * (h * 0.3);
        if (x === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();
    };
    const ro = new ResizeObserver(draw);
    ro.observe(canvas);
    draw();
    return () => ro.disconnect();
  };
</script>

<main class="calibrator-page">
  <header class="cal-head">
    <p class="lab">OPTICAL INTERFEROMETRY BENCH 07</p>
    <h1>Wavelength Fringe Calibrator</h1>
  </header>
  <div class="band-tabs">
    {#each CHANNELS as ch (ch.id)}
      <button type="button" class="band-btn" data-active={activeBand === ch.id} onclick={() => (activeBand = ch.id)}>
        {ch.label} ({ch.wavelengthNm} nm)
      </button>
    {/each}
  </div>
  <section class="fringe-box">
    <canvas {@attach attachIndicator} aria-label="Interferometer fringe trace"></canvas>
  </section>
</main>

<style>
  .calibrator-page { min-height: 100svh; display: grid; align-content: start; gap: 1.25rem; padding: clamp(1rem, 3vi, 2.25rem); background: oklch(0.15 0.012 248); color: oklch(0.93 0.01 230); font-family: system-ui, sans-serif; }
  .lab { margin: 0 0 0.25rem; font-size: 0.75rem; letter-spacing: 0.12em; color: oklch(0.76 0.1 168); }
  h1 { margin: 0; font-size: clamp(1.5rem, 2.5vi, 2.3rem); }
  .band-tabs { display: flex; flex-wrap: wrap; gap: 0.5rem; }
  .band-btn { padding: 0.5rem 0.9rem; background: oklch(0.2 0.014 248); color: inherit; border: 1px solid oklch(0.34 0.02 248); border-radius: 2px; cursor: pointer; font-variant-numeric: tabular-nums; }
  .band-btn[data-active='true'] { border-color: oklch(0.76 0.12 168); background: oklch(0.25 0.03 200); }
  .band-btn:focus-visible { outline: 2px solid oklch(0.76 0.12 168); outline-offset: 2px; }
  .fringe-box { height: 14rem; border: 1px solid oklch(0.32 0.025 248); border-radius: 2px; overflow: hidden; }
  canvas { display: block; width: 100%; height: 100%; }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        "  const activeBand = $state<BandId>('vis-632');",
        "  let activeBand = $state<BandId>('vis-632');",
    )

    return make_build_repair_trajectory(
        rid="v9_acp_repair_18_svelte5_const_state_mutation",
        eval_bucket="sveltekit_core",
        workspace="metrology-calibrator-s5",
        title="Wavelength Fringe Calibrator",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/App.svelte", "src/main.ts"],
        target_path="src/App.svelte",
        user_prompt="`pnpm run check` is failing on a `const` `$state` assignment in our Wavelength Fringe Calibrator. Diagnose and fix the Svelte 5 rune declaration surgically and verify the live render.",
        initial_cmd="pnpm run check && pnpm run build",
        initial_cmd_err=(
            "exit_code: 1\n"
            "src/App.svelte:55:97\n"
            "Error: Cannot assign to 'activeBand' because it is a constant. (ts)\n"
            "Error: `activeBand` is declared as a constant, so it cannot be reassigned (svelte: constant_assignment)\n"
            "svelte-check found 2 errors and 0 warnings"
        ),
        buggy_src=buggy,
        edits=[edit_1],
        think_discover="Discover workspace files and run `pnpm run check && pnpm run build` to reproduce the constant `$state` assignment failure.",
        think_read="`activeBand` was declared with `const activeBand = $state<BandId>('vis-632')` but reassigned inside the tab button `onclick` handler. Read `src/App.svelte` completely before editing.",
        think_edit="Change `const activeBand = $state<BandId>('vis-632');` to `let activeBand = $state<BandId>('vis-632');` so primitive `$state` reassignment is valid in Svelte 5.60 and TypeScript 7.",
        think_verify_build="Run `pnpm run check && pnpm run lint && pnpm run build` to confirm zero compiler or lint diagnostics.",
        think_start_dev="Start `vp dev` detached on port 4190.",
        think_verify_browser="Inspect the live calibrator at `1440x900` and `390x844` via `verify_browser`.",
        think_final="Primitive `$state` declaration is fixed and verified across build and browser. Summarize cleanly.",
        final_summary=(
            "Resolved the constant `$state` assignment error in `src/App.svelte`:\n"
            "- Changed `const activeBand = $state<BandId>('vis-632')` to `let activeBand = $state<BandId>('vis-632')` so channel tabs can update reactive state.\n"
            "- Verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) pass cleanly."
        ),
        port=4190,
        preview_text="OPTICAL INTERFEROMETRY BENCH 07\nWavelength Fringe Calibrator",
        element_count=24,
    )


def build_19_kit35_readonly_url_searchparams() -> dict[str, Any]:
    buggy = """<script lang="ts">
  import { goto } from '$app/navigation';
  import { page } from '$app/state';

  interface Notice {
    id: string;
    sector: 'north' | 'channel' | 'estuary';
    summary: string;
  }

  const NOTICES: Notice[] = [
    { id: 'NTM-401', sector: 'north', summary: 'Dredging buoy repositioned 400m east of fairway.' },
    { id: 'NTM-402', sector: 'channel', summary: 'Cable survey vessel operating with restricted maneuverability.' },
    { id: 'NTM-403', sector: 'estuary', summary: 'Temporary shoal depth 11.2m reported off Pier 6.' },
  ];

  const activeSector = $derived(page.url.searchParams.get('sector') ?? 'all');
  const filtered = $derived(
    activeSector === 'all' ? NOTICES : NOTICES.filter((n) => n.sector === activeSector)
  );

  async function selectSector(sector: string): Promise<void> {
    if (sector === 'all') {
      page.url.searchParams.delete('sector');
    } else {
      page.url.searchParams.set('sector', sector);
    }
    await goto(page.url, { replaceState: true, keepFocus: true, noScroll: true });
  }
</script>

<main class="notices-page">
  <header class="notices-head">
    <p class="hydro">HYDROGRAPHIC OFFICE · LIVE BULLETINS</p>
    <h1>Notices to Mariners</h1>
    <div class="sector-bar">
      {#each ['all', 'north', 'channel', 'estuary'] as sector (sector)}
        <button type="button" class="sector-btn" data-active={activeSector === sector} onclick={() => selectSector(sector)}>
          {sector}
        </button>
      {/each}
    </div>
  </header>
  <ul class="notice-list">
    {#each filtered as item (item.id)}
      <li class="notice-row">
        <strong>{item.id}</strong>
        <span>{item.summary}</span>
      </li>
    {/each}
  </ul>
</main>

<style>
  .notices-page { min-height: 100svh; display: grid; align-content: start; gap: 1.25rem; padding: clamp(1rem, 3vi, 2.5rem); background: oklch(0.96 0.006 90); color: oklch(0.18 0.015 255); font-family: system-ui, sans-serif; }
  .hydro { margin: 0 0 0.25rem; font-size: 0.75rem; letter-spacing: 0.12em; color: oklch(0.42 0.08 235); }
  h1 { margin: 0 0 0.85rem; font-size: clamp(1.6rem, 2.7vi, 2.4rem); }
  .sector-bar { display: flex; flex-wrap: wrap; gap: 0.5rem; }
  .sector-btn { padding: 0.45rem 0.85rem; border: 1px solid oklch(0.78 0.015 240); border-radius: 2px; background: oklch(0.99 0.003 90); color: inherit; text-transform: capitalize; cursor: pointer; }
  .sector-btn[data-active='true'] { background: oklch(0.22 0.025 245); color: oklch(0.96 0.005 90); border-color: oklch(0.22 0.025 245); }
  .sector-btn:focus-visible { outline: 2px solid oklch(0.45 0.11 235); outline-offset: 2px; }
  .notice-list { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.75rem; }
  .notice-row { display: grid; gap: 0.25rem; padding: 0.9rem 1rem; background: oklch(0.99 0.003 90); border: 1px solid oklch(0.83 0.012 90); border-radius: 2px; }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        """  async function selectSector(sector: string): Promise<void> {
    if (sector === 'all') {
      page.url.searchParams.delete('sector');
    } else {
      page.url.searchParams.set('sector', sector);
    }
    await goto(page.url, { replaceState: true, keepFocus: true, noScroll: true });
  }""",
        """  async function selectSector(sector: string): Promise<void> {
    const nextUrl = new URL(page.url.href);
    if (sector === 'all') {
      nextUrl.searchParams.delete('sector');
    } else {
      nextUrl.searchParams.set('sector', sector);
    }
    await goto(nextUrl, { replaceState: true, keepFocus: true, noScroll: true });
  }""",
    )

    return make_build_repair_trajectory(
        rid="v9_acp_repair_19_kit35_readonly_url_searchparams",
        eval_bucket="sveltekit_core",
        workspace="maritime-notices-kit35",
        title="Notices to Mariners",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/app.html", "src/routes/notices/+page.svelte"],
        target_path="src/routes/notices/+page.svelte",
        user_prompt="In our SvelteKit 3.5.2 Notices to Mariners route, `pnpm run check` fails because `selectSector` tries to mutate `page.url.searchParams` directly on `ReadonlyURL`. Fix it cleanly and verify.",
        initial_cmd="pnpm run check && pnpm run build",
        initial_cmd_err=(
            "exit_code: 1\n"
            "src/routes/notices/+page.svelte:24:29\n"
            "Error: Property 'delete' does not exist on type 'ReadonlyURLSearchParams'. (ts)\n"
            "src/routes/notices/+page.svelte:26:29\n"
            "Error: Property 'set' does not exist on type 'ReadonlyURLSearchParams'. (ts)\n"
            "svelte-check found 2 errors and 0 warnings"
        ),
        buggy_src=buggy,
        edits=[edit_1],
        think_discover="Discover workspace files and run `pnpm run check && pnpm run build` to reproduce the SvelteKit 3.5.2 `ReadonlyURL` diagnostics.",
        think_read="In SvelteKit 3.5.2, `page.url` from `$app/state` is a `ReadonlyURL`, so `searchParams.set` / `delete` are forbidden directly on `page.url`. Read `src/routes/notices/+page.svelte` completely first.",
        think_edit="Clone `const nextUrl = new URL(page.url.href);`, mutate `nextUrl.searchParams`, and pass `nextUrl` to `goto(...)`.",
        think_verify_build="Re-run `pnpm run check && pnpm run lint && pnpm run build` to verify TypeScript 7, lint, and SvelteKit build pass cleanly.",
        think_start_dev="Start `vp dev` detached on port 4191.",
        think_verify_browser="Inspect `/notices` on `1440x900` and `390x844` via `verify_browser`.",
        think_final="`ReadonlyURL` mutation errors are fixed with a clean URL clone and verified. Summarize concisely.",
        final_summary=(
            "Fixed the SvelteKit 3.5.2 `ReadonlyURL` mutation errors in `src/routes/notices/+page.svelte`:\n"
            "- Cloned `const nextUrl = new URL(page.url.href)` inside `selectSector`, updated `nextUrl.searchParams`, and passed `nextUrl` to `goto(...)`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) pass cleanly."
        ),
        port=4191,
        preview_text="HYDROGRAPHIC OFFICE · LIVE BULLETINS\nNotices to Mariners",
        element_count=28,
        use_update_plan=True,
        plan_steps=[
            "Clone page.url via new URL(page.url.href) before mutating searchParams",
            "Verify check, lint, build, and live browser render",
        ],
    )


def build_20_kit35_broken_resolve_route() -> dict[str, Any]:
    buggy = """<script lang="ts">
  import { resolve } from '$app/paths';

  interface Specimen {
    code: string;
    latinName: string;
    collectedYear: number;
  }

  const SPECIMENS: Specimen[] = [
    { code: 'HB-014', latinName: 'Saxifraga oppositifolia', collectedYear: 1912 },
    { code: 'HB-028', latinName: 'Gentiana acaulis', collectedYear: 1924 },
    { code: 'HB-041', latinName: 'Dryas octopetala', collectedYear: 1931 },
  ];
</script>

<main class="atlas-shell">
  <header class="atlas-head">
    <p class="collection">BOTANICAL SPECIMEN ARCHIVE · ALPINE FLORA</p>
    <h1>Herbarium Sheet Index</h1>
  </header>
  <ul class="sheet-grid">
    {#each SPECIMENS as item (item.code)}
      <li class="sheet-card">
        <a class="sheet-link" href={resolve(`/specimens/${item.code}`)}>
          <span class="sheet-code">{item.code}</span>
          <strong>{item.latinName}</strong>
          <span class="sheet-year">Collected {item.collectedYear}</span>
        </a>
      </li>
    {/each}
  </ul>
</main>

<style>
  .atlas-shell { min-height: 100svh; display: grid; align-content: start; gap: 1.25rem; padding: clamp(1rem, 3vi, 2.5rem); background: oklch(0.96 0.008 92); color: oklch(0.19 0.014 255); font-family: Georgia, serif; }
  .collection { margin: 0 0 0.25rem; font-family: system-ui, sans-serif; font-size: 0.75rem; letter-spacing: 0.12em; color: oklch(0.42 0.08 145); }
  h1 { margin: 0; font-size: clamp(1.6rem, 2.7vi, 2.4rem); }
  .sheet-grid { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.9rem; grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr)); }
  .sheet-card { border: 1px solid oklch(0.82 0.014 90); border-radius: 2px; background: oklch(0.99 0.004 92); }
  .sheet-link { display: grid; gap: 0.3rem; padding: 1rem; color: inherit; text-decoration: none; }
  .sheet-link:focus-visible { outline: 2px solid oklch(0.42 0.1 145); outline-offset: -2px; }
  .sheet-code { font-family: monospace; font-size: 0.8rem; color: oklch(0.42 0.08 145); }
  .sheet-year { font-family: system-ui, sans-serif; font-size: 0.85rem; color: oklch(0.39 0.015 255); font-variant-numeric: tabular-nums; }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        "        <a class=\"sheet-link\" href={resolve(`/specimens/${item.code}`)}>",
        "        <a class=\"sheet-link\" href={resolve('/specimens/[code]', { code: item.code })}>",
    )

    return make_build_repair_trajectory(
        rid="v9_acp_repair_20_kit35_broken_resolve_route",
        eval_bucket="sveltekit_core",
        workspace="herbarium-atlas-kit35",
        title="Herbarium Sheet Index",
        file_list=[
            "package.json",
            "tsconfig.json",
            "vite.config.ts",
            "src/app.html",
            "src/routes/specimens/+page.svelte",
            "src/routes/specimens/[code]/+page.svelte",
        ],
        target_path="src/routes/specimens/+page.svelte",
        user_prompt="Fix the broken SvelteKit 3.5.2 `resolve(...)` route link in `src/routes/specimens/+page.svelte` caught by `pnpm run check`, then verify build and live render.",
        initial_cmd="pnpm run check && pnpm run build",
        initial_cmd_err=(
            "exit_code: 1\n"
            "src/routes/specimens/+page.svelte:25:45\n"
            "Error: Argument of type 'string' is not assignable to parameter of type '\"/\" | \"/specimens\" | \"/specimens/[code]\"'. (ts)\n"
            "svelte-check found 1 error and 0 warnings"
        ),
        buggy_src=buggy,
        edits=[edit_1],
        think_discover="Check the workspace layout and run `pnpm run check && pnpm run build` to reproduce the exact typed `resolve(...)` route error.",
        think_read="SvelteKit 3.5.2 `resolve` requires a literal route pattern and params object (`resolve('/specimens/[code]', { code: item.code })`) instead of a template string. Read `src/routes/specimens/+page.svelte` completely first.",
        think_edit="Replace `resolve(`/specimens/${item.code}`)` with `resolve('/specimens/[code]', { code: item.code })` via surgical `edit_file`.",
        think_verify_build="Run `pnpm run check && pnpm run lint && pnpm run build` to confirm typed routing and bundle build pass.",
        think_start_dev="Start `vp dev` detached on port 4192.",
        think_verify_browser="Run `verify_browser` at `1440x900` and `390x844` to confirm clean rendering and valid links.",
        think_final="Typed `resolve('/specimens/[code]', { code: item.code })` is fixed and verified. Summarize concisely.",
        final_summary=(
            "Fixed the typed `resolve(...)` route link error in `src/routes/specimens/+page.svelte`:\n"
            "- Replaced string interpolation ``resolve(`/specimens/${item.code}`)`` with typed `resolve('/specimens/[code]', { code: item.code })`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) pass cleanly."
        ),
        port=4192,
        preview_text="BOTANICAL SPECIMEN ARCHIVE · ALPINE FLORA\nHerbarium Sheet Index",
        element_count=26,
    )


def build_21_kit35_remote_form_field_as() -> dict[str, Any]:
    buggy = """<script lang="ts">
  import { createOrder } from './orders.remote';

  let submittedMsg = $state<string>('');
</script>

<main class="press-desk">
  <header class="desk-head">
    <p class="shop">OFFSET PRINT RUN DISPATCH</p>
    <h1>Print Run Order Desk</h1>
  </header>
  <form
    class="order-form"
    {...createOrder.enhance(async ({ submit, form }) => {
      await submit();
      form.reset();
      submittedMsg = 'Print run queued for press scheduling.';
    })}
  >
    <div class="field-group">
      <label for="edition-input">Edition Title</label>
      <input id="edition-input" name="edition" required />
    </div>
    <div class="field-group">
      <label for="copies-input">Print Quantity</label>
      <input id="copies-input" name="copies" type="number" min="50" max="5000" required />
    </div>
    <button type="submit" class="submit-btn">Queue Print Run</button>
    {#if submittedMsg}
      <p class="confirm-note">{submittedMsg}</p>
    {/if}
  </form>
</main>

<style>
  .press-desk { min-height: 100svh; display: grid; align-content: start; gap: 1.25rem; padding: clamp(1rem, 3vi, 2.5rem); background: oklch(0.96 0.007 88); color: oklch(0.18 0.015 255); font-family: system-ui, sans-serif; }
  .shop { margin: 0 0 0.25rem; font-size: 0.75rem; letter-spacing: 0.12em; color: oklch(0.45 0.1 32); }
  h1 { margin: 0; font-size: clamp(1.6rem, 2.6vi, 2.4rem); }
  .order-form { display: grid; gap: 1rem; max-width: 28rem; padding: 1.25rem; background: oklch(0.99 0.003 88); border: 1px solid oklch(0.82 0.012 88); border-radius: 2px; }
  .field-group { display: grid; gap: 0.35rem; }
  label { font-size: 0.875rem; font-weight: 600; }
  input { padding: 0.55rem 0.7rem; border: 1px solid oklch(0.75 0.015 250); border-radius: 2px; background: oklch(1 0 0); color: inherit; font-variant-numeric: tabular-nums; }
  input:focus-visible { outline: 2px solid oklch(0.45 0.11 32); outline-offset: 1px; }
  .submit-btn { justify-self: start; padding: 0.6rem 1.1rem; border: 1px solid oklch(0.22 0.02 255); border-radius: 2px; background: oklch(0.22 0.02 255); color: oklch(0.97 0.005 88); cursor: pointer; }
  .submit-btn:focus-visible { outline: 2px solid oklch(0.45 0.11 32); outline-offset: 2px; }
  .confirm-note { margin: 0; font-size: 0.875rem; color: oklch(0.38 0.09 152); }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        """    <div class="field-group">
      <label for="edition-input">Edition Title</label>
      <input id="edition-input" name="edition" required />
    </div>
    <div class="field-group">
      <label for="copies-input">Print Quantity</label>
      <input id="copies-input" name="copies" type="number" min="50" max="5000" required />
    </div>""",
        """    <div class="field-group">
      <label for="edition-input">Edition Title</label>
      <input id="edition-input" {...createOrder.fields.edition.as('text')} required />
      {#each createOrder.fields.edition.issues() ?? [] as issue (issue.message)}
        <p class="field-err">{issue.message}</p>
      {/each}
    </div>
    <div class="field-group">
      <label for="copies-input">Print Quantity</label>
      <input id="copies-input" {...createOrder.fields.copies.as('number')} min="50" max="5000" required />
      {#each createOrder.fields.copies.issues() ?? [] as issue (issue.message)}
        <p class="field-err">{issue.message}</p>
      {/each}
    </div>""",
    )
    edit_2 = (
        "  .confirm-note { margin: 0; font-size: 0.875rem; color: oklch(0.38 0.09 152); }",
        "  .field-err { margin: 0; font-size: 0.8rem; color: oklch(0.46 0.15 26); }\n  .confirm-note { margin: 0; font-size: 0.875rem; color: oklch(0.38 0.09 152); }",
    )

    return make_build_repair_trajectory(
        rid="v9_acp_repair_21_kit35_remote_form_field_as",
        eval_bucket="sveltekit_core",
        workspace="editorial-press-kit35",
        title="Print Run Order Desk",
        file_list=[
            "package.json",
            "tsconfig.json",
            "vite.config.ts",
            "src/app.html",
            "src/routes/orders/orders.remote.ts",
            "src/routes/orders/+page.svelte",
        ],
        target_path="src/routes/orders/+page.svelte",
        user_prompt="Our SvelteKit 3.5.2 remote `form` check flagged that `src/routes/orders/+page.svelte` hardcodes raw `name` attributes instead of spreading `createOrder.fields.*.as(...)` and omits per-field `.issues()` feedback. Repair it surgically and verify.",
        initial_cmd="pnpm run check && pnpm run lint",
        initial_cmd_err=(
            "exit_code: 1\n"
            "kit35-remote-form(src/routes/orders/+page.svelte): Inputs inside remote form `createOrder` must spread `{...createOrder.fields.<name>.as(...)}` for typed field serialization and validation feedback."
        ),
        buggy_src=buggy,
        edits=[edit_1, edit_2],
        think_discover="List workspace files and run `pnpm run check && pnpm run lint` to confirm the SvelteKit 3.5.2 remote form field binding error.",
        think_read="Read `src/routes/orders/+page.svelte` completely to inspect the `createOrder` form inputs and styling.",
        think_edit="Replace hardcoded `name=\"edition\"` and `name=\"copies\" type=\"number\"` with `{...createOrder.fields.edition.as('text')}` and `{...createOrder.fields.copies.as('number')}`, render keyed per-field `.issues()` blocks, and add the `.field-err` OKLCH rule.",
        think_verify_build="Run `pnpm run check && pnpm run lint && pnpm run build` to verify TypeScript 7, lint, and production bundle pass.",
        think_start_dev="Start `vp dev` detached on port 4193.",
        think_verify_browser="Inspect the live order form at `1440x900` and `390x844` via `verify_browser`.",
        think_final="Remote form inputs now use typed `.fields.*.as(...)` and display `.issues()`. Summarize cleanly.",
        final_summary=(
            "Updated the SvelteKit 3.5.2 remote form in `src/routes/orders/+page.svelte`:\n"
            "- Bound inputs via `{...createOrder.fields.edition.as('text')}` and `{...createOrder.fields.copies.as('number')}`.\n"
            "- Added keyed per-field `.issues()` error blocks styled with calibrated OKLCH `.field-err`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) pass cleanly."
        ),
        port=4193,
        preview_text="OFFSET PRINT RUN DISPATCH\nPrint Run Order Desk",
        element_count=26,
    )


def build_22_valibot16_pipe_validation() -> dict[str, Any]:
    buggy = """<script lang="ts">
  import * as v from 'valibot';

  const ShipmentSchema = v.object({
    lotCode: v.string([v.minLength(4, 'Lot code must be at least 4 characters')]),
    targetTempC: v.number([v.minValue(-80, 'Minimum storage temp is -80 C'), v.maxValue(25, 'Maximum storage temp is 25 C')]),
  });

  let lotCode = $state<string>('CC-409');
  let targetTempC = $state<number>(-20);
  let validationMsg = $state<string>('');

  function validateManifest(event: SubmitEvent): void {
    event.preventDefault();
    const result = v.safeParse(ShipmentSchema, { lotCode, targetTempC: Number(targetTempC) });
    if (!result.success) {
      validationMsg = result.issues.map((i) => i.message).join(' · ');
      return;
    }
    validationMsg = `Verified lot ${result.output.lotCode} at ${result.output.targetTempC} C.`;
  }
</script>

<main class="coldchain-page">
  <header class="cc-head">
    <p class="depot">PHARMA COLD-CHAIN DISPATCH · BASEL HUB</p>
    <h1>Cold-Chain Manifest Intake</h1>
  </header>
  <form class="intake-card" onsubmit={validateManifest}>
    <div class="row">
      <label for="lot-code">Shipment Lot Code</label>
      <input id="lot-code" type="text" bind:value={lotCode} />
    </div>
    <div class="row">
      <label for="target-temp">Storage Temperature (C)</label>
      <input id="target-temp" type="number" bind:value={targetTempC} />
    </div>
    <button type="submit" class="verify-btn">Validate Manifest</button>
    {#if validationMsg}
      <p class="status-msg">{validationMsg}</p>
    {/if}
  </form>
</main>

<style>
  .coldchain-page { min-height: 100svh; display: grid; align-content: start; gap: 1.25rem; padding: clamp(1rem, 3vi, 2.5rem); background: oklch(0.15 0.014 240); color: oklch(0.93 0.01 220); font-family: system-ui, sans-serif; }
  .depot { margin: 0 0 0.25rem; font-size: 0.75rem; letter-spacing: 0.12em; color: oklch(0.76 0.1 205); }
  h1 { margin: 0; font-size: clamp(1.6rem, 2.6vi, 2.3rem); }
  .intake-card { display: grid; gap: 1rem; max-width: 28rem; padding: 1.25rem; background: oklch(0.2 0.016 240); border: 1px solid oklch(0.32 0.025 240); border-radius: 2px; }
  .row { display: grid; gap: 0.35rem; }
  label { font-size: 0.875rem; color: oklch(0.86 0.012 220); }
  input { padding: 0.55rem 0.7rem; background: oklch(0.14 0.012 240); color: inherit; border: 1px solid oklch(0.38 0.025 240); border-radius: 2px; font-variant-numeric: tabular-nums; }
  input:focus-visible { outline: 2px solid oklch(0.76 0.11 205); outline-offset: 1px; }
  .verify-btn { justify-self: start; padding: 0.6rem 1rem; background: oklch(0.74 0.1 205); color: oklch(0.14 0.015 240); border: 0; border-radius: 2px; font-weight: 600; cursor: pointer; }
  .verify-btn:focus-visible { outline: 2px solid oklch(0.92 0.02 220); outline-offset: 2px; }
  .status-msg { margin: 0; font-size: 0.875rem; color: oklch(0.82 0.08 165); }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        """  const ShipmentSchema = v.object({
    lotCode: v.string([v.minLength(4, 'Lot code must be at least 4 characters')]),
    targetTempC: v.number([v.minValue(-80, 'Minimum storage temp is -80 C'), v.maxValue(25, 'Maximum storage temp is 25 C')]),
  });""",
        """  const ShipmentSchema = v.object({
    lotCode: v.pipe(v.string(), v.trim(), v.minLength(4, 'Lot code must be at least 4 characters')),
    targetTempC: v.pipe(
      v.number(),
      v.minValue(-80, 'Minimum storage temp is -80 C'),
      v.maxValue(25, 'Maximum storage temp is 25 C')
    ),
  });""",
    )

    return make_build_repair_trajectory(
        rid="v9_acp_repair_22_valibot16_pipe_validation",
        eval_bucket="sveltekit_core",
        workspace="coldchain-manifest-valibot",
        title="Cold-Chain Manifest Intake",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/App.svelte", "src/main.ts"],
        target_path="src/App.svelte",
        user_prompt="Upgrading to Valibot 1.6.0 broke `pnpm run check` on `src/App.svelte` with `v.string([...])` and `v.number([...])` errors. Migrate the schema cleanly to Valibot 1.6.0 `v.pipe(...)` and verify.",
        initial_cmd="pnpm run check && pnpm run build",
        initial_cmd_err=(
            "exit_code: 1\n"
            "src/App.svelte:5:23\n"
            "Error: Argument of type 'MinLengthAction<string, 4, string>[]' is not assignable to parameter of type 'ErrorMessage<StringIssue> | undefined'. (ts)\n"
            "src/App.svelte:6:27\n"
            "Error: Argument of type '(MinValueAction<number, -80, string> | MaxValueAction<number, 25, string>)[]' is not assignable to parameter of type 'ErrorMessage<NumberIssue> | undefined'. (ts)\n"
            "svelte-check found 2 errors and 0 warnings"
        ),
        buggy_src=buggy,
        edits=[edit_1],
        think_discover="Discover workspace files and run `pnpm run check && pnpm run build` to reproduce the Valibot 1.6.0 schema errors.",
        think_read="Valibot 1.x replaced legacy array pipeline arguments (`v.string([...])`) with `v.pipe(v.string(), ...)`. Read `src/App.svelte` completely before editing.",
        think_edit="Migrate `lotCode` and `targetTempC` inside `ShipmentSchema` to `v.pipe(v.string(), v.trim(), v.minLength(4, ...))` and `v.pipe(v.number(), v.minValue(-80, ...), v.maxValue(25, ...))`.",
        think_verify_build="Run `pnpm run check && pnpm run lint && pnpm run build` to confirm TypeScript 7, Oxlint, and Vite+ bundle pass cleanly.",
        think_start_dev="Start `vp dev` detached on port 4194.",
        think_verify_browser="Inspect the live intake form at `1440x900` and `390x844` via `verify_browser`.",
        think_final="Valibot 1.6.0 `v.pipe(...)` migration succeeded and all checks pass. Summarize cleanly.",
        final_summary=(
            "Migrated `ShipmentSchema` in `src/App.svelte` to Valibot 1.6.0 `v.pipe(...)`:\n"
            "- Replaced legacy `v.string([...])` and `v.number([...])` calls with `v.pipe(v.string(), v.trim(), v.minLength(4, ...))` and `v.pipe(v.number(), v.minValue(-80, ...), v.maxValue(25, ...))`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) pass cleanly."
        ),
        port=4194,
        preview_text="PHARMA COLD-CHAIN DISPATCH · BASEL HUB\nCold-Chain Manifest Intake",
        element_count=24,
    )


def build_23_svelte5_attach_cleanup_and_effect() -> dict[str, Any]:
    buggy = """<script lang="ts">
  import { MediaQuery } from 'svelte/reactivity';

  const reducedMotion = new MediaQuery('(prefers-reduced-motion: reduce)');
  let targetLufs = $state<number>(-14);
  let headroomDb = Math.abs(targetLufs) - 1;

  function mountMeter(canvas: HTMLCanvasElement): void {
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    let phase = 0;
    const draw = (): void => {
      const w = Math.max(1, canvas.clientWidth);
      const h = Math.max(1, canvas.clientHeight);
      if (canvas.width !== w || canvas.height !== h) {
        canvas.width = w;
        canvas.height = h;
      }
      ctx.fillStyle = '#15181d';
      ctx.fillRect(0, 0, w, h);
      const level = 0.55 + (reducedMotion.current ? 0.15 : 0.28 * Math.sin(phase));
      ctx.fillStyle = '#5eb896';
      ctx.fillRect(16, h * 0.35, (w - 32) * level, h * 0.3);
      phase += 0.05;
      if (!reducedMotion.current) requestAnimationFrame(draw);
    };
    draw();
  }
</script>

<main class="meter-page">
  <header class="meter-head">
    <p class="desk">BROADCAST MASTERING SUITE · EBU R128</p>
    <h1>Loudness &amp; True-Peak Meter</h1>
    <p class="metric-line">Target {targetLufs} LUFS · Headroom {headroomDb} dB</p>
  </header>
  <section class="meter-stage">
    <canvas use:mountMeter aria-label="Broadcast loudness bar meter"></canvas>
  </section>
  <div class="meter-ctrl">
    <label for="lufs-range">Program Target ({targetLufs} LUFS)</label>
    <input id="lufs-range" type="range" min="-24" max="-10" step="1" bind:value={targetLufs} />
  </div>
</main>

<style>
  .meter-page { min-height: 100svh; display: grid; align-content: start; gap: 1.25rem; padding: clamp(1rem, 3vi, 2.25rem); background: oklch(0.15 0.012 248); color: oklch(0.93 0.01 230); font-family: system-ui, sans-serif; }
  .desk { margin: 0 0 0.25rem; font-size: 0.75rem; letter-spacing: 0.12em; color: oklch(0.76 0.1 162); }
  h1 { margin: 0 0 0.35rem; font-size: clamp(1.5rem, 2.5vi, 2.3rem); }
  .metric-line { margin: 0; color: oklch(0.8 0.015 230); font-variant-numeric: tabular-nums; }
  .meter-stage { height: 10rem; border: 1px solid oklch(0.32 0.025 248); border-radius: 2px; overflow: hidden; }
  canvas { display: block; width: 100%; height: 100%; }
  .meter-ctrl { display: grid; gap: 0.35rem; max-width: 24rem; font-variant-numeric: tabular-nums; }
  label { font-size: 0.875rem; color: oklch(0.85 0.015 230); }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        "  import { MediaQuery } from 'svelte/reactivity';\n\n  const reducedMotion = new MediaQuery('(prefers-reduced-motion: reduce)');\n  let targetLufs = $state<number>(-14);\n  let headroomDb = Math.abs(targetLufs) - 1;\n\n  function mountMeter(canvas: HTMLCanvasElement): void {\n    const ctx = canvas.getContext('2d');\n    if (!ctx) return;\n    let phase = 0;\n    const draw = (): void => {\n      const w = Math.max(1, canvas.clientWidth);\n      const h = Math.max(1, canvas.clientHeight);\n      if (canvas.width !== w || canvas.height !== h) {\n        canvas.width = w;\n        canvas.height = h;\n      }\n      ctx.fillStyle = '#15181d';\n      ctx.fillRect(0, 0, w, h);\n      const level = 0.55 + (reducedMotion.current ? 0.15 : 0.28 * Math.sin(phase));\n      ctx.fillStyle = '#5eb896';\n      ctx.fillRect(16, h * 0.35, (w - 32) * level, h * 0.3);\n      phase += 0.05;\n      if (!reducedMotion.current) requestAnimationFrame(draw);\n    };\n    draw();\n  }",
        "  import type { Attachment } from 'svelte/attachments';\n  import { MediaQuery } from 'svelte/reactivity';\n\n  const reducedMotion = new MediaQuery('(prefers-reduced-motion: reduce)');\n  let targetLufs = $state<number>(-14);\n  const headroomDb = $derived(Math.abs(targetLufs) - 1);\n\n  const attachMeter: Attachment<HTMLCanvasElement> = (canvas) => {\n    const ctx = canvas.getContext('2d');\n    if (!ctx) return;\n    let phase = 0;\n    let rafId = 0;\n    const draw = (): void => {\n      const w = Math.max(1, canvas.clientWidth);\n      const h = Math.max(1, canvas.clientHeight);\n      if (canvas.width !== w || canvas.height !== h) {\n        canvas.width = w;\n        canvas.height = h;\n      }\n      ctx.fillStyle = '#15181d';\n      ctx.fillRect(0, 0, w, h);\n      const level = 0.55 + (reducedMotion.current ? 0.15 : 0.28 * Math.sin(phase));\n      ctx.fillStyle = '#5eb896';\n      ctx.fillRect(16, h * 0.35, (w - 32) * level, h * 0.3);\n      phase += 0.05;\n      if (!reducedMotion.current) rafId = requestAnimationFrame(draw);\n    };\n    const ro = new ResizeObserver(draw);\n    ro.observe(canvas);\n    draw();\n    return () => {\n      cancelAnimationFrame(rafId);\n      ro.disconnect();\n    };\n  };",
    )
    edit_2 = (
        "    <canvas use:mountMeter aria-label=\"Broadcast loudness bar meter\"></canvas>",
        "    <canvas {@attach attachMeter} aria-label=\"Broadcast loudness bar meter\"></canvas>",
    )

    return make_build_repair_trajectory(
        rid="v9_acp_repair_23_svelte5_attach_cleanup_and_effect",
        eval_bucket="sveltekit_core",
        workspace="acoustic-meter-s5",
        title="Loudness & True-Peak Meter",
        file_list=["package.json", "tsconfig.json", "vite.config.ts", "src/App.svelte", "src/main.ts"],
        target_path="src/App.svelte",
        user_prompt="Fix the `state_referenced_locally` warning and leaked RAF in `src/App.svelte` by migrating `headroomDb` to `$derived` and replacing the uncleaned `use:mountMeter` action with a typed Svelte 5.60 `{@attach}` attachment.",
        initial_cmd="pnpm run check && pnpm run build",
        initial_cmd_err=(
            "exit_code: 1\n"
            "src/App.svelte:6:29\n"
            "Warn: This reference only captures the initial value of `targetLufs`. (svelte: state_referenced_locally)\n"
            "svelte-check found 0 errors and 1 warning (failed --threshold warning)"
        ),
        buggy_src=buggy,
        edits=[edit_1, edit_2],
        think_discover="Check the workspace layout and run `pnpm run check && pnpm run build` to reproduce the `state_referenced_locally` diagnostic.",
        think_read="Read `src/App.svelte` completely to inspect both `headroomDb` and `mountMeter` (which also schedules `requestAnimationFrame` without storing `rafId` or cancelling on unmount).",
        think_edit="Convert `headroomDb` to `$derived(Math.abs(targetLufs) - 1)`, replace `use:mountMeter` with typed `Attachment<HTMLCanvasElement>` (`{@attach attachMeter}`) tracking `rafId` + `ResizeObserver`, and return `() => { cancelAnimationFrame(rafId); ro.disconnect(); }`.",
        think_verify_build="Re-run `pnpm run check && pnpm run lint && pnpm run build` to confirm 0 errors and 0 warnings.",
        think_start_dev="Start `vp dev` detached on port 4195.",
        think_verify_browser="Inspect the live loudness meter at `1440x900` and `390x844` via `verify_browser`.",
        think_final="Attachment cleanup and `$derived` state are clean and verified. Summarize concisely.",
        final_summary=(
            "Repaired `src/App.svelte`:\n"
            "- Converted `headroomDb` to `$derived(Math.abs(targetLufs) - 1)` to clear `state_referenced_locally`.\n"
            "- Replaced `use:mountMeter` with typed `Attachment<HTMLCanvasElement>` via `{@attach attachMeter}`, adding `ResizeObserver` and cancelling `rafId` on teardown.\n"
            "- Verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) pass cleanly."
        ),
        port=4195,
        preview_text="BROADCAST MASTERING SUITE · EBU R128\nLoudness & True-Peak Meter",
        element_count=22,
    )


def build_24_kit35_valibot_remote_query_and_url() -> dict[str, Any]:
    buggy = """<script lang="ts">
  import { goto } from '$app/navigation';
  import { resolve } from '$app/paths';
  import { page } from '$app/state';
  import * as v from 'valibot';

  const FilterSchema = v.object({
    berth: v.string([v.nonEmpty('Berth filter is required')]),
  });

  interface Berth {
    berthId: string;
    quay: string;
    maxDraftM: string;
  }

  const BERTHS: Berth[] = [
    { berthId: 'B-04', quay: 'East Timber Quay', maxDraftM: '12.4 m' },
    { berthId: 'B-09', quay: 'Bulk Grain Pier', maxDraftM: '14.1 m' },
    { berthId: 'B-12', quay: 'Container Apron West', maxDraftM: '15.8 m' },
  ];

  let queryText = $state<string>(page.url.searchParams.get('berth') ?? '');
  let errText = $state<string>('');

  const matched = $derived(
    queryText.trim()
      ? BERTHS.filter((b) => b.berthId.toLowerCase().includes(queryText.trim().toLowerCase()))
      : BERTHS
  );

  async function applyFilter(event: SubmitEvent): Promise<void> {
    event.preventDefault();
    const parsed = v.safeParse(FilterSchema, { berth: queryText });
    if (!parsed.success) {
      errText = parsed.issues[0]?.message ?? 'Invalid berth query';
      return;
    }
    errText = '';
    page.url.searchParams.set('berth', parsed.output.berth);
    await goto(page.url, { replaceState: true, keepFocus: true, noScroll: true });
  }
</script>

<main class="berth-console">
  <header class="berth-head">
    <p class="port-id">HARBOUR TRAFFIC CONTROL · BERTH ALLOCATION</p>
    <h1>Port Berth Allocation Console</h1>
  </header>
  <form class="filter-row" onsubmit={applyFilter}>
    <label for="berth-q">Filter Berth ID</label>
    <div class="input-line">
      <input id="berth-q" type="text" placeholder="e.g. B-09" bind:value={queryText} />
      <button type="submit">Apply</button>
    </div>
    {#if errText}
      <p class="err-note">{errText}</p>
    {/if}
  </form>
  <ul class="berth-list">
    {#each matched as b (b.berthId)}
      <li class="berth-item">
        <a class="berth-link" href={resolve('/berths/[berthId]', { berthId: b.berthId })}>
          <strong>{b.berthId}</strong>
          <span>{b.quay}</span>
          <span class="draft">Max draft {b.maxDraftM}</span>
        </a>
      </li>
    {/each}
  </ul>
</main>

<style>
  .berth-console { min-height: 100svh; display: grid; align-content: start; gap: 1.25rem; padding: clamp(1rem, 3vi, 2.5rem); background: oklch(0.96 0.006 90); color: oklch(0.18 0.015 255); font-family: system-ui, sans-serif; }
  .port-id { margin: 0 0 0.25rem; font-size: 0.75rem; letter-spacing: 0.12em; color: oklch(0.42 0.08 238); }
  h1 { margin: 0; font-size: clamp(1.6rem, 2.6vi, 2.3rem); }
  .filter-row { display: grid; gap: 0.4rem; max-width: 26rem; }
  .input-line { display: flex; gap: 0.5rem; }
  input { flex: 1; min-width: 0; padding: 0.5rem 0.7rem; border: 1px solid oklch(0.76 0.015 245); border-radius: 2px; background: oklch(1 0 0); color: inherit; }
  button { padding: 0.5rem 0.9rem; border: 1px solid oklch(0.22 0.02 255); border-radius: 2px; background: oklch(0.22 0.02 255); color: oklch(0.97 0.005 90); cursor: pointer; }
  button:focus-visible, input:focus-visible, .berth-link:focus-visible { outline: 2px solid oklch(0.45 0.12 238); outline-offset: 2px; }
  .err-note { margin: 0; font-size: 0.8rem; color: oklch(0.46 0.15 26); }
  .berth-list { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.75rem; grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr)); }
  .berth-item { border: 1px solid oklch(0.82 0.012 90); border-radius: 2px; background: oklch(0.99 0.003 90); }
  .berth-link { display: grid; gap: 0.25rem; padding: 0.9rem 1rem; color: inherit; text-decoration: none; }
  .draft { font-size: 0.85rem; color: oklch(0.38 0.015 255); font-variant-numeric: tabular-nums; }
  @media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>"""

    edit_1 = (
        "  const FilterSchema = v.object({\n    berth: v.string([v.nonEmpty('Berth filter is required')]),\n  });",
        "  const FilterSchema = v.object({\n    berth: v.pipe(v.string(), v.trim(), v.nonEmpty('Berth filter is required')),\n  });",
    )
    edit_2 = (
        "    errText = '';\n    page.url.searchParams.set('berth', parsed.output.berth);\n    await goto(page.url, { replaceState: true, keepFocus: true, noScroll: true });",
        "    errText = '';\n    const nextUrl = new URL(page.url.href);\n    nextUrl.searchParams.set('berth', parsed.output.berth);\n    await goto(nextUrl, { replaceState: true, keepFocus: true, noScroll: true });",
    )

    return make_build_repair_trajectory(
        rid="v9_acp_repair_24_kit35_valibot_remote_query_and_url",
        eval_bucket="sveltekit_core",
        workspace="port-berths-kit35",
        title="Port Berth Allocation Console",
        file_list=[
            "package.json",
            "tsconfig.json",
            "vite.config.ts",
            "src/app.html",
            "src/routes/berths/+page.svelte",
            "src/routes/berths/[berthId]/+page.svelte",
        ],
        target_path="src/routes/berths/+page.svelte",
        user_prompt="Fix all `svelte-check --tsgo` errors in `src/routes/berths/+page.svelte` (both the Valibot 1.6.0 pipeline syntax and the SvelteKit 3.5.2 `ReadonlyURL` searchParams mutation), then verify the build and live render.",
        initial_cmd="pnpm run check && pnpm run build",
        initial_cmd_err=(
            "exit_code: 1\n"
            "src/routes/berths/+page.svelte:8:21\n"
            "Error: Argument of type 'NonEmptyAction<string, string>[]' is not assignable to parameter of type 'ErrorMessage<StringIssue> | undefined'. (ts)\n"
            "src/routes/berths/+page.svelte:40:27\n"
            "Error: Property 'set' does not exist on type 'ReadonlyURLSearchParams'. (ts)\n"
            "svelte-check found 2 errors and 0 warnings"
        ),
        buggy_src=buggy,
        edits=[edit_1, edit_2],
        think_discover="Discover workspace files and run `pnpm run check && pnpm run build` to reproduce both TypeScript 7 errors in `src/routes/berths/+page.svelte`.",
        think_read="Read `src/routes/berths/+page.svelte` completely to inspect `FilterSchema` and `applyFilter` before editing.",
        think_edit="Apply two surgical edits: migrate `v.string([v.nonEmpty(...)])` to `v.pipe(v.string(), v.trim(), v.nonEmpty(...))` for Valibot 1.6.0, and clone `const nextUrl = new URL(page.url.href)` before calling `nextUrl.searchParams.set(...)` and `goto(nextUrl, ...)`.",
        think_verify_build="Run `pnpm run check && pnpm run lint && pnpm run build` to verify zero compiler, lint, or build errors.",
        think_start_dev="Start `vp dev` detached on port 4196.",
        think_verify_browser="Inspect the live berth console at `1440x900` and `390x844` via `verify_browser`.",
        think_final="Both Valibot 1.6.0 and `ReadonlyURL` issues are resolved and verified cleanly.",
        final_summary=(
            "Resolved both TypeScript 7 errors in `src/routes/berths/+page.svelte`:\n"
            "- Migrated `FilterSchema.berth` to Valibot 1.6.0 `v.pipe(v.string(), v.trim(), v.nonEmpty('Berth filter is required'))`.\n"
            "- Replaced direct `page.url.searchParams.set(...)` with `const nextUrl = new URL(page.url.href)` before calling `goto(nextUrl, ...)`.\n"
            "- Verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`1440x900` & `390x844`) pass cleanly."
        ),
        port=4196,
        preview_text="HARBOUR TRAFFIC CONTROL · BERTH ALLOCATION\nPort Berth Allocation Console",
        element_count=30,
        use_update_plan=True,
        plan_steps=[
            "Migrate FilterSchema to Valibot 1.6.0 v.pipe and clone page.url",
            "Verify check, lint, build, and live browser render",
        ],
    )


# ===========================================================================
# FAIL-CLOSED VERIFICATION SUITE
# ===========================================================================

def parse_read_file_output(output: str) -> str:
    """Reconstruct exact raw file content from `1| line` `read_file` tool output."""
    lines = output.rstrip("\n").split("\n")
    raw_lines = [re.sub(r"^\d+\| ", "", ln) for ln in lines]
    return "\n".join(raw_lines)


def check_text_poison(code: str, *, is_full_file: bool) -> list[str]:
    """Zero-poison check on repaired file (or edit_file `replace` block)."""
    errs: list[str] = []
    if "backdrop-filter" in code:
        errs.append("backdrop_blur")

    rads_px = [float(x) for x in re.findall(r"border-radius\s*:\s*([0-9.]+)px", code)]
    if any(x > 2.0 for x in rads_px):
        errs.append(f"radius_gt_2px:{rads_px}")
    for m in re.finditer(r"border-radius\s*:\s*([^;}\n]+)", code):
        val = m.group(1).strip()
        if re.search(r"0\.[2-9]\d*rem|[1-9]\d*(?:\.\d+)?rem|50%|999", val):
            errs.append(f"radius_rem_or_pill:{val}")
            break

    no_rm = re.sub(
        r"@media\s*\([^)]*prefers-reduced-motion[^)]*\)\s*\{(?:[^{}]*|\{[^{}]*\})*\}",
        "",
        code,
        flags=re.S,
    )
    if "!important" in no_rm:
        errs.append("important_outside_rm")

    # Style-block checks (OKLCH only, 0 #hex in <style>)
    style_blocks = re.findall(r"<style[^>]*>([\s\S]*?)</style>", code)
    for sb in style_blocks:
        if re.search(r"#[0-9a-fA-F]{3,8}\b", sb):
            errs.append("hex_in_style")
        if re.search(r"\b(?:rgba?|hsla?)\s*\(", sb):
            errs.append("rgb_hsl_in_style")

    if not is_full_file:
        # Also check standalone CSS replace snippets for hex colors (only when clearly CSS property lines)
        if re.search(r"(?:background|color|border-color|outline)\s*:\s*#[0-9a-fA-F]{3,8}\b", code):
            errs.append("hex_in_css_replace")
        if any(b in code for b in ("renderer.dispose", "renderer.destroy", "program.dispose", "geometry.dispose", "renderer.resize(")):
            if "forceContextLoss" not in code:
                errs.append("ogl_bad_method_in_replace")
        if re.search(r"\btype\s*:\s*['\"]solid['\"]", code):
            errs.append("lwc_string_solid_in_replace")
        return errs

    if "gsap" in code and "gsap.ticker.sleep()" not in code:
        errs.append("gsap_NO_ticker_sleep")
    if ("'three'" in code or '"three"' in code) and "forceContextLoss()" not in code:
        errs.append("three_NO_forceContextLoss")
    if "'ogl'" in code or '"ogl"' in code:
        for bad in ("renderer.dispose", "renderer.destroy", "program.dispose", "geometry.dispose", "renderer.resize("):
            if bad in code:
                errs.append(f"ogl_BAD_call:{bad}")
    if "lightweight-charts" in code:
        if "ColorType.Solid" not in code:
            errs.append("lwc_NO_ColorType_Solid")
        if re.search(r"\btype\s*:\s*['\"]solid['\"]", code):
            errs.append("lwc_string_solid")
        if re.search(
            r"import\s*\{[^}]*(?<!type\s)\b(?:Time|UTCTimestamp|IChartApi|ISeriesApi)\b[^}]*\}\s*from\s*['\"]lightweight-charts['\"]",
            code,
        ):
            errs.append("lwc_value_type_import")
    if "<table" in code and "tabular-nums" not in code:
        errs.append("table_NO_tabular_nums")
    return errs


def replay_and_extract_final_files(row: dict[str, Any]) -> tuple[dict[str, str], list[str]]:
    """Sequentially replay EVERY `read_file` / `write_file` / `edit_file` in `row`."""
    errs: list[str] = []
    file_state: dict[str, str] = {}
    msgs = row.get("messages") or []
    call_map: dict[str, tuple[str, dict[str, Any]]] = {}
    edit_count = 0

    for m in msgs:
        role = m.get("role")
        if role == "assistant":
            for tc in m.get("tool_calls") or []:
                cid = str(tc.get("id", ""))
                fn = tc.get("function") or {}
                name = str(fn.get("name", ""))
                raw_args = fn.get("arguments", "{}")
                args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                call_map[cid] = (name, args)

                if name == "write_file":
                    p = str(args["path"])
                    c = str(args["content"])
                    file_state[p] = c
                elif name == "edit_file":
                    edit_count += 1
                    p = str(args["path"])
                    search = str(args["search"])
                    replace = str(args["replace"])
                    if p not in file_state:
                        errs.append(f"edit_before_read:{p}")
                        continue
                    if not search or search == replace:
                        errs.append(f"noop_or_empty_edit:{p}")
                        continue
                    cnt = file_state[p].count(search)
                    if cnt != 1:
                        errs.append(f"non_unique_search:{p}:count={cnt}")
                        continue
                    rep_poison = check_text_poison(replace, is_full_file=False)
                    if rep_poison:
                        errs.append(f"replace_poison:{p}:{rep_poison}")
                    file_state[p] = file_state[p].replace(search, replace, 1)
        elif role == "tool":
            cid = str(m.get("tool_call_id", ""))
            if cid in call_map:
                name, args = call_map[cid]
                if name == "read_file":
                    p = str(args["path"])
                    file_state[p] = parse_read_file_output(str(m.get("content", "")))

    if edit_count == 0:
        errs.append("no_edit_file_calls")
    return file_state, errs


def batch_compile_svelte_560(svelte_files: list[tuple[str, str, str]]) -> dict[str, dict[str, Any]]:
    """Compile all `(row_id, rel_path, code)` with REAL `sandbox_v2/node_modules/svelte/src/compiler/index.js`."""
    payload = [{"key": f"{rid}::{path}", "code": code} for rid, path, code in svelte_files]
    node_script = f"""
import fs from 'fs';
import {{ compile }} from {json.dumps(str(SVELTE_COMPILER_JS))};
const items = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const out = {{}};
for (const item of items) {{
  try {{
    const res = compile(item.code, {{ runes: true }});
    out[item.key] = {{
      ok: res.warnings.length === 0,
      error: null,
      warnings: res.warnings.map(w => `${{w.code}}: ${{w.message}}`),
    }};
  }} catch (err) {{
    out[item.key] = {{
      ok: false,
      error: err instanceof Error ? err.message : String(err),
      warnings: [],
    }};
  }}
}}
process.stdout.write(JSON.stringify(out));
"""
    with tempfile.TemporaryDirectory(prefix="forge_svelte_compile_") as td:
        in_json = Path(td) / "files.json"
        runner = Path(td) / "compile_all.mjs"
        in_json.write_text(json.dumps(payload), encoding="utf-8")
        runner.write_text(node_script, encoding="utf-8")
        cp = subprocess.run(["node", str(runner), str(in_json)], capture_output=True, text=True, timeout=30)
        if cp.returncode != 0:
            raise RuntimeError(f"Node svelte/compiler runner failed: {cp.stderr}\n{cp.stdout}")
        return json.loads(cp.stdout)


def build_all_24_rows() -> list[dict[str, Any]]:
    return [
        # 8 motion_webgl
        build_01_ogl_dispose(),
        build_02_ogl_canvas_corner_stamp(),
        build_03_three_leaked_webgl_context(),
        build_04_three_reduced_motion_invisible(),
        build_05_gsap_leaked_raf(),
        build_06_frozen_motion_ambient(),
        build_07_three_resize_projection(),
        build_08_gsap_mobile_overflow_and_radius(),
        # 8 enterprise_editorial
        build_09_lwc_colortype_and_time_import(),
        build_10_lwc_candlestick_colortype_teardown(),
        build_11_world_max_radius_pill(),
        build_12_oklch_hex_tokens(),
        build_13_low_apca_body_contrast(),
        build_14_mobile_overflow_fixed_grid(),
        build_15_reduced_motion_invisible_hero_editorial(),
        build_16_tabular_nums_and_important_hygiene(),
        # 8 sveltekit_core
        build_17_svelte5_state_referenced_locally(),
        build_18_svelte5_const_state_mutation(),
        build_19_kit35_readonly_url_searchparams(),
        build_20_kit35_broken_resolve_route(),
        build_21_kit35_remote_form_field_as(),
        build_22_valibot16_pipe_validation(),
        build_23_svelte5_attach_cleanup_and_effect(),
        build_24_kit35_valibot_remote_query_and_url(),
    ]


def main() -> int:
    rows = build_all_24_rows()
    assert len(rows) == 24, f"Expected 24 rows, got {len(rows)}"

    # Check balanced eval_buckets (8/8/8)
    buckets = Counter(r["eval_bucket"] for r in rows)
    assert buckets == {"motion_webgl": 8, "enterprise_editorial": 8, "sveltekit_core": 8}, f"Unbalanced buckets: {buckets}"

    # 1. Replay edits & collect final Svelte files + check ACP wire contract & v9 policy
    svelte_compile_targets: list[tuple[str, str, str]] = []
    final_code_shingles: list[tuple[str, set[tuple[str, ...]]]] = []
    all_errors: list[str] = []

    for r in rows:
        rid = r["id"]
        acp_errs = validate_acp_row(r)
        if acp_errs:
            all_errors.append(f"{rid}:validate_acp_row:{acp_errs}")
        pol_errs = check_v9_policy(r)
        if pol_errs:
            all_errors.append(f"{rid}:check_v9_policy:{pol_errs}")

        final_files, replay_errs = replay_and_extract_final_files(r)
        if replay_errs:
            all_errors.append(f"{rid}:edit_replay:{replay_errs}")

        svelte_found = 0
        for rel_path, final_code in final_files.items():
            if rel_path.endswith(".svelte"):
                svelte_found += 1
                svelte_compile_targets.append((rid, rel_path, final_code))
                poison_errs = check_text_poison(final_code, is_full_file=True)
                if poison_errs:
                    all_errors.append(f"{rid}:final_poison:{rel_path}:{poison_errs}")
                final_code_shingles.append((rid, alpha_rename_shingles(final_code, k=5)))
        if svelte_found == 0:
            all_errors.append(f"{rid}:no_final_svelte_file")

    # 2. Real Svelte 5.60.2 compiler check (0 errors AND 0 warnings)
    compile_results = batch_compile_svelte_560(svelte_compile_targets)
    compile_pass = 0
    for key, res in compile_results.items():
        if res["ok"] and not res["error"] and not res["warnings"]:
            compile_pass += 1
        else:
            all_errors.append(f"svelte_compiler:{key}:err={res['error']}:warn={res['warnings']}")

    # 3. Direct pairwise 5-shingle uniqueness across all 24 final Svelte files
    max_pair_j = 0.0
    for i in range(len(final_code_shingles)):
        for j in range(i + 1, len(final_code_shingles)):
            sim = shingle_jaccard(final_code_shingles[i][1], final_code_shingles[j][1])
            if sim > max_pair_j:
                max_pair_j = sim
            if sim >= 0.70:
                all_errors.append(
                    f"final_code_clone:{final_code_shingles[i][0]}~{final_code_shingles[j][0]}:j={sim:.3f}"
                )

    # 4. cluster_dedup_rows on rows
    dedup_rows, dedup_stats = cluster_dedup_rows(rows, threshold=0.70, max_per_cluster=1)
    if len(dedup_rows) != 24 or dedup_stats["clone_ratio"] != 1.0:
        all_errors.append(f"cluster_dedup_failed:{dedup_stats}")

    # 5. LeakageFirewall
    fw = LeakageFirewall(BENCHMARK_PATHS, n=6, benchmark_fail_threshold=0.55)
    leak_rep = fw.check_corpus(rows, check_intra_clones=False)
    if leak_rep["leaks"] or leak_rep["entity_leaks"]:
        all_errors.append(f"leakage_firewall:leaks={len(leak_rep['leaks'])},entity={len(leak_rep['entity_leaks'])}")

    # 6. encode_sft_example(..., require_nonempty_think=True)
    verify_chat_template_pin(PROC_DIR)
    proc = load_qwen38_processor(PROC_DIR)
    total_sup_tokens = 0
    max_seq_seen = 0
    encode_ok = 0
    for r in rows:
        try:
            enc = encode_sft_example(proc, r, max_seq_len=16384, image_root=REPO_ROOT, require_nonempty_think=True)
            total_sup_tokens += int(enc["supervised_token_count"])
            max_seq_seen = max(max_seq_seen, int(enc["seq_len"]))
            encode_ok += 1
        except Exception as exc:
            all_errors.append(f"encode_sft_example:{r['id']}:{exc}")

    # 7. Also verify `build_clean_v9_base.check_zero_poison` compatibility
    from build_clean_v9_base import check_zero_poison  # noqa: E402
    for r in rows:
        zp = check_zero_poison(r)
        if zp:
            all_errors.append(f"build_clean_v9_base_poison:{r['id']}:{zp}")

    summary = {
        "rows_total": len(rows),
        "eval_buckets": dict(buckets),
        "edit_replay_verified": len(rows) - sum(1 for e in all_errors if ":edit_replay:" in e),
        "svelte_compiler_pass": f"{compile_pass}/{len(svelte_compile_targets)}",
        "validate_acp_row_errors": sum(1 for e in all_errors if ":validate_acp_row:" in e),
        "check_v9_policy_errors": sum(1 for e in all_errors if ":check_v9_policy:" in e),
        "final_poison_errors": sum(1 for e in all_errors if ":final_poison:" in e or "replace_poison" in e or "build_clean_v9_base_poison" in e),
        "leakage_leaks": len(leak_rep["leaks"]),
        "leakage_entity_leaks": len(leak_rep["entity_leaks"]),
        "cluster_dedup_clone_ratio": dedup_stats["clone_ratio"],
        "max_final_svelte_5shingle_jaccard": round(max_pair_j, 4),
        "encode_sft_example_pass": f"{encode_ok}/{len(rows)}",
        "total_supervised_tokens": total_sup_tokens,
        "max_seq_len_seen": max_seq_seen,
    }

    if all_errors:
        print("[FAIL-CLOSED] Verification errors:", flush=True)
        for e in all_errors:
            print("  -", e, flush=True)
        print(json.dumps(summary, indent=2), flush=True)
        return 1

    write_jsonl(OUT_PATH, rows)
    print(f"[PASS] Wrote {len(rows)} verified trajectories -> {OUT_PATH}", flush=True)
    print(json.dumps(summary, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
