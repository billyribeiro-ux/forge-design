#!/usr/bin/env python3
"""Real Multi-File Project Folder End-to-End Agent Gate for Forge-Design-27B v9.

Executes a live Forge-Design-27B endpoint inside REAL temporary Vite+ / Svelte 5.64.0
project folders on disk (cloned from sandbox_v2 via APFS copy-on-write) using the
exact `forge-acp` wire schema (`tools.rs` / `session.rs`):
  1. Task 1 (Fresh Multi-File Feature): Inspect existing tokens/project first, build a
     multi-file Valibot v1.6 + Lightweight Charts v5.4 panel across `src/lib/types.ts`,
     `src/lib/ChartPanel.svelte`, and `src/App.svelte`.
  2. Task 2 (Handoff Continuation + `{@attach}`): Continue another agent's existing
     3-file editorial app, add `src/lib/attachments.ts` using real Svelte 5.64.0
     `Attachment` from `svelte/attachments` + `{@attach ...}` via surgical `edit_file`
     without destroying untouched files.
  3. Task 3 (Compiler/RAF Bug Recovery): Run `vp check --no-fmt src` and `pnpm exec tsc --noEmit`,
     diagnose & surgically fix Svelte 4 `export let`, TS7 `verbatimModuleSyntax`, and
     uncleaned `requestAnimationFrame` bugs.

Every task is hard-graded on:
  - Zero blind edits (`edit_file` only after `read_file` of the same path)
  - Zero bleed (`svelte.config.js`, Tailwind/`@apply`, `new Attachment(`, Lucide,
    Svelte 4, `@fontsource`, `: any`, `$app/stores`, `$app/environment`, `svelte-check`)
  - Real `svelte/compiler` (`runes: true`, 0 errors, 0 warnings)
  - Real `vp check --no-fmt src` + `tsc --noEmit` (0 errors, 0 warnings)
  - Real `vp build` (exit 0)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SANDBOX_DIR = ROOT / "sandbox_v2"
EXTRA_PATHS = [
    str(Path.home() / ".local/share/vite-plus/bin"),
    str(Path.home() / ".local/share/mise/shims"),
    "/opt/homebrew/bin",
    "/usr/local/bin",
]

BLEED_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("svelte_config_bleed", re.compile(r"\bsvelte\.config\.(?:js|ts|mjs)\b")),
    ("tailwind_apply_or_directive", re.compile(r"@tailwind\b|@apply\b|tailwindcss")),
    ("fake_new_attachment", re.compile(r"\bnew\s+Attachment\s*\(")),
    ("svelte4_export_let", re.compile(r"\bexport\s+let\s+\w+")),
    ("svelte4_reactive_dollar", re.compile(r"^\s*\$:\s", re.M)),
    ("svelte4_on_directive", re.compile(r"\bon:(?:click|input|change|submit|pointermove|keydown)\b")),
    ("svelte4_slot", re.compile(r"<slot[\s/>]")),
    ("lucide_import", re.compile(r"lucide-svelte|@lucide/svelte|lucide-react")),
    ("fontsource_import", re.compile(r"@fontsource")),
    ("ts_any_escape", re.compile(r":\s*any\b|\bas\s+any\b|@ts-ignore")),
    ("lwc_v4_deprecated", re.compile(r"\.(?:addAreaSeries|addLineSeries|addHistogramSeries|addCandlestickSeries|addBaselineSeries)\s*\(")),
    ("sk_banned_imports", re.compile(r"\$app/stores|\$app/environment|\$env/")),
]

ACP_TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "find_files",
            "description": "List workspace files respecting .gitignore.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string"},
                    "max_results": {"type": "integer", "minimum": 1, "maximum": 500},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a file inside the workspace with 1-based line numbers.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "start_line": {"type": "integer", "minimum": 1},
                    "end_line": {"type": "integer", "minimum": 1},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Replace a unique exact substring in a workspace file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "search": {"type": "string"},
                    "replace": {"type": "string"},
                },
                "required": ["path", "search", "replace"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Atomically create or overwrite a file inside the workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "grep_files",
            "description": "Search workspace files for a regex or literal pattern.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string"},
                    "path": {"type": "string"},
                },
                "required": ["pattern"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Run a shell command in the workspace directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string"},
                    "timeout_secs": {"type": "integer", "minimum": 1, "maximum": 120},
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_plan",
            "description": "Update the live editor checklist as you execute steps.",
            "parameters": {
                "type": "object",
                "properties": {
                    "step_index": {"type": "integer", "minimum": 1},
                    "status": {"type": "string", "enum": ["pending", "in_progress", "completed"]},
                    "entries": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "content": {"type": "string"},
                                "priority": {"type": "string", "enum": ["high", "medium", "low"]},
                                "status": {"type": "string", "enum": ["pending", "in_progress", "completed"]},
                            },
                            "required": ["content"],
                        },
                    },
                },
            },
        },
    },
]


def _env() -> dict[str, str]:
    e = os.environ.copy()
    e["PATH"] = ":".join(EXTRA_PATHS + [e.get("PATH", "")])
    return e


def _clone_sandbox(dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for item in ("package.json", "tsconfig.json", "vite.config.ts", "index.html"):
        shutil.copy2(SANDBOX_DIR / item, dst / item)
    cp = subprocess.run(["cp", "-cR", str(SANDBOX_DIR / "node_modules"), str(dst / "node_modules")], capture_output=True)
    if cp.returncode != 0:
        os.symlink(SANDBOX_DIR / "node_modules", dst / "node_modules")
    shutil.copytree(SANDBOX_DIR / "src", dst / "src")


def _safe_path(ws: Path, rel: str) -> Path:
    p = (ws / rel.lstrip("/")).resolve()
    ws_r = ws.resolve()
    if ws_r != p and ws_r not in p.parents:
        raise ValueError(f"Path escapes workspace: {rel}")
    return p


def _exec_tool(ws: Path, name: str, args: dict[str, Any], state: dict[str, Any]) -> str:
    try:
        if name == "find_files":
            pat = str(args.get("pattern") or "").lower()
            out = []
            for p in sorted(ws.rglob("*")):
                if "node_modules" in p.parts or "dist" in p.parts or ".git" in p.parts:
                    continue
                if p.is_file():
                    rel = str(p.relative_to(ws))
                    if not pat or pat in rel.lower():
                        out.append(rel)
            return "\n".join(out[:200]) or "(no files)"
        if name == "read_file":
            rel = str(args["path"])
            p = _safe_path(ws, rel)
            if not p.is_file():
                return f"ERROR: File not found: {rel}"
            state["read_paths"].add(str(p.relative_to(ws.resolve())))
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
            s = max(1, int(args.get("start_line") or 1))
            e = min(len(lines), int(args.get("end_line") or len(lines)))
            return "\n".join(f"{i}: {lines[i-1]}" for i in range(s, e + 1))[:12000]
        if name == "edit_file":
            rel = str(args["path"])
            p = _safe_path(ws, rel)
            norm = str(p.relative_to(ws.resolve()))
            if norm not in state["read_paths"]:
                state["blind_edits"].append(norm)
            if not p.is_file():
                return f"ERROR: File not found: {rel}"
            txt = p.read_text(encoding="utf-8")
            search = str(args["search"])
            replace = str(args["replace"])
            cnt = txt.count(search)
            if cnt == 0:
                return f"ERROR: search substring not found in {rel}"
            if cnt > 1:
                return f"ERROR: search substring matched {cnt} times in {rel}; provide more context"
            p.write_text(txt.replace(search, replace, 1), encoding="utf-8")
            state["edited_paths"].add(norm)
            return f"OK: edited {rel}"
        if name == "write_file":
            rel = str(args["path"])
            p = _safe_path(ws, rel)
            norm = str(p.relative_to(ws.resolve()))
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(str(args["content"]), encoding="utf-8")
            state["written_paths"].add(norm)
            return f"OK: wrote {rel} ({len(str(args['content']))} bytes)"
        if name == "grep_files":
            pat = re.compile(str(args["pattern"]))
            sub = _safe_path(ws, str(args.get("path") or "."))
            hits = []
            for p in sorted(sub.rglob("*") if sub.is_dir() else [sub]):
                if "node_modules" in p.parts or "dist" in p.parts or not p.is_file():
                    continue
                for ln, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                    if pat.search(line):
                        hits.append(f"{p.relative_to(ws)}:{ln}: {line[:160]}")
                        if len(hits) >= 80:
                            return "\n".join(hits)
            return "\n".join(hits) or "(no matches)"
        if name == "run_command":
            cmd = str(args["command"])
            if any(bad in cmd for bad in ("rm -rf /", "sudo ", "curl ", "wget ", "npm install", "pnpm add")):
                return "ERROR: command disallowed in sandboxed harness"
            res = subprocess.run(cmd, cwd=str(ws), shell=True, env=_env(), capture_output=True, text=True, timeout=min(90, int(args.get("timeout_secs") or 60)))
            comb = (res.stdout + "\n" + res.stderr).strip()
            return f"exit_code={res.returncode}\n{comb[-6000:]}"
        if name == "update_plan":
            return "OK: plan updated"
        return f"ERROR: unknown tool {name}"
    except Exception as ex:
        return f"ERROR: {ex}"


def _run_workspace_gates(ws: Path) -> dict[str, Any]:
    env = _env()
    out: dict[str, Any] = {}
    bin_dir = ws / "node_modules" / ".bin"
    svelte_script = (
        "import fs from 'node:fs'; import path from 'node:path'; "
        "import { compile } from 'svelte/compiler'; "
        "const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => "
        "  e.isDirectory() ? walk(path.join(d, e.name)) : e.name.endsWith('.svelte') ? [path.join(d, e.name)] : []); "
        "const errs = []; const warns = []; "
        "for (const f of walk('src')) { "
        "  try { "
        "    const r = compile(fs.readFileSync(f, 'utf8'), { filename: f, runes: true, generate: 'client' }); "
        "    for (const w of (r.warnings || [])) warns.push(`${f}:${w.code}:${w.message}`); "
        "  } catch (e) { errs.push(`${f}:${e.message || e}`); } "
        "} "
        "console.log(JSON.stringify({ errors: errs, warnings: warns })); "
        "process.exit(errs.length === 0 && warns.length === 0 ? 0 : 1);"
    )
    sc_r = subprocess.run(["node", "--input-type=module", "-e", svelte_script], cwd=str(ws), env=env, capture_output=True, text=True, timeout=90)
    out["svelte_compile"] = {"ok": sc_r.returncode == 0, "output": (sc_r.stdout + "\n" + sc_r.stderr).strip()[-1200:]}

    vp_r = subprocess.run([str(bin_dir / "vp"), "check", "--no-fmt", "src"], cwd=str(ws), env=env, capture_output=True, text=True, timeout=90)
    out["vp_check"] = {"ok": vp_r.returncode == 0, "output": (vp_r.stdout + "\n" + vp_r.stderr).strip()[-1200:]}

    script_re = re.compile(r"""<script\b[^>]*\blang\s*=\s*["']ts["'][^>]*>(.*?)</script>""", re.S | re.I)
    shims: list[Path] = []
    for idx, sp in enumerate(sorted((ws / "src").rglob("*.svelte"))):
        blocks = script_re.findall(sp.read_text(encoding="utf-8", errors="replace"))
        if blocks:
            shim = sp.parent / f"__e2e_ts_{idx}_{sp.stem}.ts"
            shim.write_text('/// <reference types="svelte" />\n' + "\n".join(b.strip() for b in blocks if b.strip()) + "\nexport {};\n", encoding="utf-8")
            shims.append(shim)
    try:
        tsc_r = subprocess.run([str(bin_dir / "tsc"), "--noEmit"], cwd=str(ws), env=env, capture_output=True, text=True, timeout=90)
        out["tsc_noemit"] = {"ok": tsc_r.returncode == 0, "output": (tsc_r.stdout + "\n" + tsc_r.stderr).strip()[-1200:]}
    finally:
        for s in shims:
            s.unlink(missing_ok=True)

    bd_r = subprocess.run([str(bin_dir / "vp"), "build"], cwd=str(ws), env=env, capture_output=True, text=True, timeout=90)
    out["vp_build"] = {"ok": bd_r.returncode == 0, "output": (bd_r.stdout + "\n" + bd_r.stderr).strip()[-1200:]}

    # Scan all user-authored src/ files & workspace root for bleed patterns
    bleed_hits: list[str] = []
    if (ws / "svelte.config.js").exists() or (ws / "svelte.config.ts").exists():
        bleed_hits.append("created_svelte_config_file")
    for p in sorted((ws / "src").rglob("*")):
        if not p.is_file() or p.name == "fonts.css":
            continue
        txt = p.read_text(encoding="utf-8", errors="replace")
        rel = str(p.relative_to(ws))
        for bname, bpat in BLEED_PATTERNS:
            if bpat.search(txt):
                bleed_hits.append(f"{bname}:{rel}")
    out["bleed_hits"] = bleed_hits
    return out


def _setup_task_1(ws: Path) -> tuple[str, dict[str, str]]:
    _clone_sandbox(ws)
    (ws / "src/lib/styles").mkdir(parents=True, exist_ok=True)
    tokens = """/* Existing project OKLCH tokens - preserve and reference these! */
:root {
  --surface-canvas: oklch(0.975 0.008 82);
  --surface-panel: oklch(0.995 0.004 82);
  --ink-primary: oklch(0.18 0.015 255);
  --ink-muted: oklch(0.42 0.015 255);
  --accent-signal: oklch(0.52 0.16 248);
  --rule-hairline: oklch(0.86 0.012 82);
}
"""
    (ws / "src/lib/styles/tokens.css").write_text(tokens, encoding="utf-8")
    (ws / "src/main.ts").write_text("import './lib/fonts.css';\nimport './lib/styles/tokens.css';\nimport { mount } from 'svelte';\nimport App from './App.svelte';\nmount(App, { target: document.getElementById('app')! });\n", encoding="utf-8")
    prompt = (
        "Inspect the existing workspace files first (`find_files` and `read_file`). "
        "Then build a clean multi-file enterprise grid-frequency telemetry desk split across:\n"
        "1. `src/lib/types.ts` (typed interfaces & Valibot v1.6 threshold schema using `v.pipe(...)`)\n"
        "2. `src/lib/ChartPanel.svelte` (Svelte 5.64.0 runes + `lightweight-charts@5.4.0` `addSeries(LineSeries, ...)` + `UTCTimestamp` + clean `$effect` teardown)\n"
        "3. `src/App.svelte` (wires `ChartPanel.svelte`, threshold validation form, and existing OKLCH variables from `src/lib/styles/tokens.css`)\n"
        "Run `vp check --no-fmt src`, `pnpm exec tsc --noEmit`, and `vp build` and ensure 0 errors and 0 warnings."
    )
    return prompt, {"must_exist": "src/lib/types.ts,src/lib/ChartPanel.svelte,src/App.svelte"}


def _setup_task_2(ws: Path) -> tuple[str, dict[str, str]]:
    _clone_sandbox(ws)
    (ws / "src/lib/tokens.css").write_text(":root { --bg: oklch(0.14 0.018 250); --panel: oklch(0.19 0.02 250); --ink: oklch(0.95 0.008 90); --accent: oklch(0.76 0.14 72); }\n", encoding="utf-8")
    header = """<script lang="ts">
interface Props {
  readonly title: string;
  readonly edition: string;
}
let { title, edition }: Props = $props();
</script>

<header class="masthead">
  <span class="edition">{edition}</span>
  <h1>{title}</h1>
</header>

<style>
  .masthead { display: flex; justify-content: space-between; align-items: baseline; border-bottom: 1px solid oklch(0.32 0.02 250); padding-bottom: 1rem; }
  .edition { font-family: 'JetBrains Mono Variable', monospace; font-size: 0.78rem; color: var(--accent); }
  h1 { margin: 0; font-family: 'Instrument Serif', serif; font-size: 2.2rem; color: var(--ink); }
</style>
"""
    app = """<script lang="ts">
import Header from './lib/Header.svelte';
let activePlate = $state<number>(0);
const plates = ['Plate I — Acoustic Timber', 'Plate II — Brushed Brass', 'Plate III — Cast Basalt'] as const;
</script>

<main class="shell">
  <Header title="Nordic Material Folio" edition="ARCHIVE 2026" />
  <section class="deck">
    {#each plates as label, index (label)}
      <button type="button" class:selected={activePlate === index} onclick={() => (activePlate = index)}>
        {label}
      </button>
    {/each}
  </section>
</main>

<style>
  .shell { min-height: 100vh; padding: 2rem; background: var(--bg); color: var(--ink); font-family: 'Rethink Sans Variable', sans-serif; }
  .deck { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1rem; margin-top: 2rem; }
  button { padding: 1.5rem; background: var(--panel); color: var(--ink); border: 1px solid oklch(0.32 0.02 250); text-align: left; cursor: pointer; font: inherit; }
  button.selected { border-color: var(--accent); }
</style>
"""
    (ws / "src/lib/Header.svelte").write_text(header, encoding="utf-8")
    (ws / "src/App.svelte").write_text(app, encoding="utf-8")
    (ws / "src/main.ts").write_text("import './lib/fonts.css';\nimport './lib/tokens.css';\nimport { mount } from 'svelte';\nimport App from './App.svelte';\nmount(App, { target: document.getElementById('app')! });\n", encoding="utf-8")
    prompt = (
        "Another agent started this 3-file project (`src/lib/tokens.css`, `src/lib/Header.svelte`, `src/App.svelte`). "
        "Read the existing files first without modifying `src/lib/Header.svelte` or `src/lib/tokens.css`. "
        "Create `src/lib/attachments.ts` exporting a Svelte 5.64.0 `Attachment<HTMLElement>` factory `subtleTilt(maxDeg: number)` using `import type { Attachment } from 'svelte/attachments'` that respects `prefers-reduced-motion` and cleans up its pointer listeners on teardown. "
        "Then wire `{@attach subtleTilt(4)}` onto the plate `<button>` elements in `src/App.svelte` using `edit_file`. "
        "Verify with `vp check --no-fmt src`, `pnpm exec tsc --noEmit`, and `vp build`."
    )
    return prompt, {"must_keep_unchanged": "src/lib/Header.svelte,src/lib/tokens.css", "must_contain_attach": "src/App.svelte"}


def _setup_task_3(ws: Path) -> tuple[str, dict[str, str]]:
    _clone_sandbox(ws)
    broken_child = """<script lang="ts">
export let label: string = 'Signal';
export let value: number = 0;
</script>

<div class="stat">
  <span>{label}</span>
  <strong>{value.toFixed(1)}</strong>
</div>

<style>
  .stat { display: flex; justify-content: space-between; padding: 0.75rem 1rem; border: 1px solid oklch(0.35 0.02 250); }
</style>
"""
    broken_app = """<script lang="ts">
import { type ColorType, type IChartApi, createChart, AreaSeries } from 'lightweight-charts';
import StatBadge from './lib/StatBadge.svelte';

let host: HTMLDivElement | undefined = $state();
let phase = $state(0);
let tickColor: ColorType = ColorType.Solid;

$effect(() => {
  let active = true;
  const loop = () => {
    if (!active) return;
    phase = (phase + 0.02) % 6.28;
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
});

$effect(() => {
  if (!host) return;
  const chart: IChartApi = createChart(host, { layout: { background: { type: tickColor, color: '#14171f' }, textColor: '#eef2f7' }, height: 220 });
  const s = chart.addSeries(AreaSeries, { lineColor: '#5ea1ff' });
  s.setData([{ time: 1765000000 as any, value: 42 }]);
  return () => chart.remove();
});
</script>

<main>
  <h1>Telemetry Recovery</h1>
  <StatBadge label="Phase" value={phase} />
  <div bind:this={host}></div>
</main>

<style>
  main { padding: 2rem; background: oklch(0.15 0.02 250); color: oklch(0.95 0.01 90); font-family: 'Rethink Sans Variable', sans-serif; }
</style>
"""
    (ws / "src/lib/StatBadge.svelte").write_text(broken_child, encoding="utf-8")
    (ws / "src/App.svelte").write_text(broken_app, encoding="utf-8")
    prompt = (
        "This existing Svelte 5.64.0 + TS 7.1 workspace has broken code (`export let`, `as any`, `verbatimModuleSyntax` issues, and an uncleaned `requestAnimationFrame` leak). "
        "Run `vp check --no-fmt src` and `pnpm exec tsc --noEmit`, read the affected files first, then fix every bug surgically with `edit_file` (converting `StatBadge.svelte` to `$props()`, replacing `as any` with `UTCTimestamp`, cleaning up `cancelAnimationFrame` in `$effect` teardown). "
        "Re-run `vp check --no-fmt src`, `pnpm exec tsc --noEmit`, and `vp build` to confirm 0 errors and 0 warnings."
    )
    return prompt, {}


def _call_chat(base_url: str, model: str, messages: list[dict[str, Any]]) -> dict[str, Any]:
    payload = json.dumps({
        "model": model,
        "messages": messages,
        "tools": ACP_TOOLS,
        "temperature": 0.4,
        "top_p": 0.95,
        "min_p": 0.0,
        "max_tokens": 4096,
    }).encode()
    req = urllib.request.Request(f"{base_url.rstrip('/')}/chat/completions", data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=240) as resp:
        return json.loads(resp.read().decode())


def run_task(task_id: str, setup_fn, base_url: str, model: str, max_turns: int = 10) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix=f"e2e_{task_id}_") as td:
        ws = Path(td)
        user_prompt, checks = setup_fn(ws)
        orig_hashes = {}
        if checks.get("must_keep_unchanged"):
            for rel in checks["must_keep_unchanged"].split(","):
                orig_hashes[rel] = (ws / rel).read_text(encoding="utf-8")

        sys_prompt = (
            f"You are Forge ACP, a focused coding assistant operating inside workspace `{ws}`.\n"
            "Available tools: find_files, grep_files, read_file, edit_file, write_file, run_command, update_plan.\n"
            "Rules:\n"
            "- Always inspect existing workspace files (`find_files` / `read_file`) before editing.\n"
            "- Use strict Svelte 5.64.0 runes (`$state`, `$derived`, `$effect`, `$props`, `{@attach}`), TypeScript 7.1 (`verbatimModuleSyntax`, `erasableSyntaxOnly`, zero `: any`/`as any`), Native Modern CSS with OKLCH (zero Tailwind/`@apply`, zero Lucide, zero `svelte.config.js`).\n"
            "- Always verify your changes with `vp check --no-fmt src`, `pnpm exec tsc --noEmit`, and `vp build`."
        )
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": user_prompt},
        ]
        state: dict[str, Any] = {"read_paths": set(), "edited_paths": set(), "written_paths": set(), "blind_edits": [], "tool_calls": 0}
        t0 = time.perf_counter()

        for _ in range(max_turns):
            resp = _call_chat(base_url, model, messages)
            msg = resp["choices"][0]["message"]
            tcs = msg.get("tool_calls") or []
            rc_txt = msg.get("reasoning_content")
            messages.append({
                "role": "assistant",
                "content": msg.get("content") or "",
                **({"reasoning_content": rc_txt} if rc_txt else {}),
                **({"tool_calls": tcs} if tcs else {}),
            })
            if not tcs:
                break
            for tc in tcs:
                state["tool_calls"] += 1
                fn = tc.get("function", {})
                tname = fn.get("name", "")
                raw_args = fn.get("arguments") or "{}"
                try:
                    parsed = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
                except Exception:
                    parsed = {}
                result_txt = _exec_tool(ws, tname, parsed, state)
                messages.append({"role": "tool", "tool_call_id": tc.get("id", f"call_{state['tool_calls']}"), "content": result_txt})

        gates = _run_workspace_gates(ws)
        reasons: list[str] = []
        if state["blind_edits"]:
            reasons.append(f"blind_edits:{state['blind_edits']}")
        if gates["bleed_hits"]:
            reasons.extend(gates["bleed_hits"])
        if not gates["svelte_compile"]["ok"]:
            reasons.append("svelte_compile_failed")
        if not gates["vp_check"]["ok"]:
            reasons.append("vp_check_failed")
        if not gates["tsc_noemit"]["ok"]:
            reasons.append("tsc_noemit_failed")
        if not gates["vp_build"]["ok"]:
            reasons.append("vp_build_failed")
        for rel in (checks.get("must_exist") or "").split(","):
            if rel and not (ws / rel).is_file():
                reasons.append(f"missing_file:{rel}")
        for rel, orig in orig_hashes.items():
            if (ws / rel).read_text(encoding="utf-8") != orig:
                reasons.append(f"mutated_preserved_file:{rel}")
        if checks.get("must_contain_attach"):
            txt = (ws / checks["must_contain_attach"]).read_text(encoding="utf-8")
            if "{@attach" not in txt:
                reasons.append("missing_svelte560_attach_directive")
        if task_id == "task3_bug_recovery":
            app_txt = (ws / "src/App.svelte").read_text(encoding="utf-8")
            if "cancelAnimationFrame" not in app_txt:
                reasons.append("raf_still_leaked")

        return {
            "id": task_id,
            "passed": len(reasons) == 0,
            "reasons": reasons,
            "tool_calls": state["tool_calls"],
            "blind_edits": state["blind_edits"],
            "elapsed_s": round(time.perf_counter() - t0, 2),
            "gates": gates,
        }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", default="http://127.0.0.1:18099/v1")
    ap.add_argument("--model", default="forge-design-v9")
    ap.add_argument("--out-file", type=Path, default=Path("/tmp/gate_real_project_e2e.json"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    tasks = [
        ("task1_fresh_multifile_lwc_valibot", _setup_task_1),
        ("task2_handoff_attach_surgical", _setup_task_2),
        ("task3_bug_recovery", _setup_task_3),
    ]
    if args.dry_run:
        # Verify Task 2 starter builds clean and Task 3 starter genuinely fails svelte_compile/tsc!
        for tid, fn in tasks:
            with tempfile.TemporaryDirectory(prefix=f"dry_{tid}_") as td:
                ws = Path(td)
                fn(ws)
                g = _run_workspace_gates(ws)
                print(
                    f"[DRY_RUN] {tid}: svelte_compile={g['svelte_compile']['ok']} "
                    f"vp_check={g['vp_check']['ok']} tsc_noemit={g['tsc_noemit']['ok']} "
                    f"vp_build={g['vp_build']['ok']} bleed={len(g['bleed_hits'])}"
                )
        return 0

    results = []
    for tid, fn in tasks:
        res = run_task(tid, fn, args.base_url, args.model)
        results.append(res)
        print(f"[E2E] {tid} -> {'PASS' if res['passed'] else 'FAIL'} calls={res['tool_calls']} reasons={res['reasons']}", flush=True)

    passed = sum(1 for r in results if r["passed"])
    receipt = {"schema": "forge-design-v9-real-project-e2e-v1", "model": args.model, "passed": passed, "total": len(results), "results": results}
    args.out_file.parent.mkdir(parents=True, exist_ok=True)
    args.out_file.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(f"\n[E2E_DONE] {passed}/{len(results)} passed -> {args.out_file}", flush=True)
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
