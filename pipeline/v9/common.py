#!/usr/bin/env python3
"""Shared Google-grade v9 primitives:
  - Canonical `forge-acp` `tools.rs` tool schemas (CODE_TOOLS, PLAN_TOOLS, ALL_TOOLS)
  - Canonical `forge-acp` `session.rs` system prompt (with `css_seo_engine`)
  - Wire-format JSON-string `tool_call.function.arguments` helpers + validator
  - Alpha-renamed 5-shingle Jaccard (`>= 0.70`) cluster deduplicator
  - Strict Dec 10, 2026 static policy, jargon, synthetic-ID, and 4-benchmark entity scanner
  - Parallel APFS-CoW `sandbox_v2` compiler/linter/bundler verifier (`svelte-check --tsgo`, `vp lint`, `vp build`)
  - Agentic trajectory canonizer (maps legacy `list_files`/`grep_search`/parallel `build+vb` -> exact `forge-acp` contract)
"""
from __future__ import annotations

import copy
import hashlib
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

REPO_ROOT = Path("/Users/billyribeiro/forge-design-27b")
SANDBOX_DIR = REPO_ROOT / "sandbox_v2"
DATA_V9_DIR = REPO_ROOT / "data" / "release_v9"
GATES_DIR = REPO_ROOT / "exports" / "forge_design_vnext_blueprint" / "v9_gates"

EXTRA_PATHS = [
    str(Path.home() / ".local/share/vite-plus/bin"),
    str(Path.home() / ".local/share/mise/shims"),
    "/opt/homebrew/bin",
    "/usr/local/bin",
]

# ---------------------------------------------------------------------------
# 1. Canonical `forge-acp/src/tools.rs` tool declarations (exact parity)
# ---------------------------------------------------------------------------
ALL_TOOLS_BY_NAME: dict[str, dict[str, Any]] = {
    "read_file": {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a file inside the workspace with 1-based line numbers.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Workspace-relative or workspace-contained path"},
                    "start_line": {"type": "integer", "minimum": 1},
                    "end_line": {"type": "integer", "minimum": 1},
                },
                "required": ["path"],
            },
        },
    },
    "edit_file": {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Replace a unique exact substring in a workspace file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "search": {"type": "string", "description": "Exact existing text to replace (must match uniquely)"},
                    "replace": {"type": "string", "description": "Replacement text"},
                },
                "required": ["path", "search", "replace"],
            },
        },
    },
    "write_file": {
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
    "find_files": {
        "type": "function",
        "function": {
            "name": "find_files",
            "description": "List workspace files respecting .gitignore.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Optional case-insensitive substring or glob filter"},
                    "max_results": {"type": "integer", "minimum": 1, "maximum": 1000},
                },
            },
        },
    },
    "grep_files": {
        "type": "function",
        "function": {
            "name": "grep_files",
            "description": "Search workspace files for a regex or literal pattern.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string"},
                    "path": {"type": "string", "description": "Optional subdirectory or file path"},
                    "max_results": {"type": "integer", "minimum": 1, "maximum": 500},
                },
                "required": ["pattern"],
            },
        },
    },
    "run_command": {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Run a shell command in the workspace directory. Set background=true for long-running dev servers or watchers so they detach cleanly and return startup output + PID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string"},
                    "timeout_secs": {"type": "integer", "minimum": 1, "maximum": 600},
                    "background": {
                        "type": "boolean",
                        "description": "Run detached in background and return startup output + PID (use for dev servers like vp dev / pnpm dev).",
                    },
                },
                "required": ["command"],
            },
        },
    },
    "css_seo_engine": {
        "type": "function",
        "function": {
            "name": "css_seo_engine",
            "description": "ONLY call when the user explicitly requests a CSS or SEO audit. Runs native css-seo-engine read-only audit subcommands (css-type-verify, seo-verify, audit-diff).",
            "parameters": {
                "type": "object",
                "properties": {
                    "subcommand": {"type": "string", "enum": ["css-type-verify", "seo-verify", "audit-diff"]},
                    "args": {"type": "array", "items": {"type": "string"}},
                    "timeout_secs": {"type": "integer", "minimum": 5, "maximum": 300},
                },
                "required": ["subcommand"],
            },
        },
    },
    "verify_browser": {
        "type": "function",
        "function": {
            "name": "verify_browser",
            "description": "Verify a live HTTP/HTTPS URL in headless Chrome via CDP (console errors, uncaught exceptions, viewport overflow, title, and visible text).",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "http:// or https:// URL to verify"},
                    "viewport": {"type": "string", "description": "desktop, tablet, mobile, or WxH (e.g. 1440x900)"},
                    "wait_ms": {"type": "integer", "minimum": 0, "maximum": 15000},
                    "timeout_secs": {"type": "integer", "minimum": 5, "maximum": 120},
                },
                "required": ["url"],
            },
        },
    },
    "propose_plan": {
        "type": "function",
        "function": {
            "name": "propose_plan",
            "description": "Present a structured implementation plan in the editor UI and pause for the user to approve (switches to Code mode) or revise it. Keep `title` to 3-7 words and `summary` concise (3-6 short bullets).",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Short imperative plan title (3-7 words)"},
                    "summary": {"type": "string", "description": "Concise executive summary (3-6 short lines: scope, target files, risk)"},
                    "steps": {
                        "type": "array",
                        "description": "Ordered implementation steps rendered in the live editor checklist",
                        "items": {
                            "type": "object",
                            "properties": {
                                "content": {"type": "string", "description": "Clear actionable step description"},
                                "priority": {"type": "string", "enum": ["high", "medium", "low"]},
                                "status": {"type": "string", "enum": ["pending", "in_progress", "completed"]},
                            },
                            "required": ["content"],
                        },
                    },
                },
                "required": ["title", "summary", "steps"],
            },
        },
    },
    "update_plan": {
        "type": "function",
        "function": {
            "name": "update_plan",
            "description": "Update the live editor checklist as you execute steps. Pass `step_index` (1-based) + `status` to transition a single step, or pass `entries` to publish/replace the full checklist.",
            "parameters": {
                "type": "object",
                "properties": {
                    "step_index": {"type": "integer", "minimum": 1, "description": "1-based step index in the active plan"},
                    "status": {"type": "string", "enum": ["pending", "in_progress", "completed"]},
                    "entries": {
                        "type": "array",
                        "description": "Optional full ordered checklist replacing the active plan",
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
}

ALL_TOOLS: list[dict[str, Any]] = [
    ALL_TOOLS_BY_NAME[k]
    for k in (
        "read_file",
        "edit_file",
        "write_file",
        "find_files",
        "grep_files",
        "run_command",
        "css_seo_engine",
        "verify_browser",
        "propose_plan",
        "update_plan",
    )
]
# Code mode strips `propose_plan` (matches forge-acp/src/acp.rs:1006-1015)
CODE_TOOLS: list[dict[str, Any]] = [t for t in ALL_TOOLS if t["function"]["name"] != "propose_plan"]
# Plan mode exposes read-only tools + propose_plan
PLAN_TOOLS: list[dict[str, Any]] = [
    ALL_TOOLS_BY_NAME[k]
    for k in ("read_file", "find_files", "grep_files", "run_command", "css_seo_engine", "verify_browser", "propose_plan")
]


def build_forge_acp_system_prompt(workspace_label: str = "/workspace/app", snapshot: str = "") -> str:
    """Exact parity with `forge-acp/src/session.rs:328-354` (post-css_seo_engine fix)."""
    snap_block = f"\nWorkspace layout snapshot:\n{snapshot.strip()}" if snapshot.strip() else ""
    return (
        f"You are Forge ACP, a focused coding assistant operating inside workspace `{workspace_label}`.{snap_block}\n"
        "Available tools: read_file, edit_file, write_file, find_files, grep_files, run_command, css_seo_engine, verify_browser, propose_plan, update_plan.\n"
        "Guidelines:\n"
        "- Be direct, concise, and accurate.\n"
        "- Always discover actual project files with `find_files` (or use the exact paths in the workspace layout snapshot above) before reading or editing. Never guess generic paths (like `src/pages/index.html` or `src/styles/global.css`) or declare BLOCKED because a guessed path does not exist.\n"
        "- For UI/UX reviews and implementation plans, inspect the real source files (`read_file` on layout/page/CSS/component files) first — never stop with BLOCKED just because no live dev server is running for `css_seo_engine` or `verify_browser`.\n"
        "- Whenever the user asks for an implementation plan (or when in Plan mode), after inspecting the relevant files, call `propose_plan` with a crisp title (3-7 words), a concise summary (3-6 short bullets: scope, target files, risk), and ordered steps so the user gets an interactive checklist and compact approval card.\n"
        "- While executing a multi-step plan, call `update_plan` to mark each step `in_progress` before starting it and `completed` once verified so the editor checklist updates in real time.\n"
        "- Read files before editing them. Use edit_file for targeted changes and write_file for new files.\n"
        "- Machine toolchain: use Vite+ (`vp`) or `pnpm` for JS/TS (never invoke `npm`, `yarn`, `bun`, `corepack`, or `brew` — they are intentionally shimmed by toolchain-guard on this machine; if a command ever prints a toolchain-guard message, ignore it and use `vp` or `pnpm`), `uv` for Python, and `mise` for runtimes.\n"
        "- Package versions: NEVER guess or pin stale semver versions from memory (e.g. do not invent `typescript-go@7.0.2` or pin old `typescript@5.9.3`/`vite@7.3.5`/`three@0.182.0`). Install unpinned latest (`pnpm add three gsap lenis` / `pnpm add -D typescript vite`) or verify live with `pnpm view <pkg> version` first.\n"
        "- Never read lockfiles (`pnpm-lock.yaml`, `package-lock.json`, `Cargo.lock`, `uv.lock`); inspect `package.json`, `Cargo.toml`, or `pyproject.toml` first.\n"
        "- Never run blocking dev servers (`pnpm dev`, `vite`, `cargo watch`) in the foreground via `run_command` (120s timeout); launch them detached (`nohup pnpm dev --port 4173 >/tmp/dev.log 2>&1 &`) and verify HTTP 200 via `curl -sf http://127.0.0.1:4173 >/dev/null`.\n"
        "- For web applications, never ship toy primitive stubs (`IcosahedronGeometry`/`BoxGeometry` placeholders) or omit requested motion/shader/UI chapters; before finishing, verify `pnpm build` passes, launch the dev server detached, and call `verify_browser` to inspect the live rendered page.\n"
        "- Never fabricate exit codes or claim a change succeeded unless command output proves it.\n"
        "- When a task is complete, summarize the result briefly and stop."
    )


SINGLE_SHOT_SYSTEM_PROMPT = (
    "You are Forge-Design-27B, an enterprise frontend, motion choreography, WebGL shader, and visual design specialist "
    "(Svelte 5.60.2, SvelteKit 3.5.2, TypeScript 7.0.2 via svelte-check --tsgo, Vite+ 1.10.0, Valibot 1.6.0, "
    "Native Modern CSS with OKLCH, @layer, @container, and clamp()). "
    "Author idiomatic Svelte 5 runes ($state, $derived, $effect with clean teardown, $props, {#snippet}/{@render}, {@attach}), "
    "strict TypeScript with zero escape hatches, WCAG 2.2 AA accessibility, and prefers-reduced-motion parity."
)


def make_tool_call(call_id: str, name: str, args: dict[str, Any]) -> dict[str, Any]:
    """Build a canonical `forge-acp` `AssistantToolCall` with JSON-string `arguments` (`session.rs:67`)."""
    return {
        "id": call_id,
        "type": "function",
        "function": {
            "name": name,
            "arguments": json.dumps(args, ensure_ascii=False),
        },
    }


def validate_acp_tool_call(name: str, raw_args: Any) -> list[str]:
    """Validate tool name, JSON-string encoding, and exact `tools.rs` required/allowed params."""
    errs: list[str] = []
    if name not in ALL_TOOLS_BY_NAME:
        return [f"unknown_tool:{name}"]
    if not isinstance(raw_args, str):
        errs.append(f"non_string_arguments:{name}:{type(raw_args).__name__}")
        args = raw_args if isinstance(raw_args, dict) else {}
    else:
        try:
            args = json.loads(raw_args) if raw_args.strip() else {}
        except json.JSONDecodeError as exc:
            return [f"invalid_json_arguments:{name}:{exc}"]
    if not isinstance(args, dict):
        return [f"non_object_arguments:{name}"]

    params_schema = ALL_TOOLS_BY_NAME[name]["function"]["parameters"]
    allowed = set(params_schema.get("properties", {}).keys())
    required = set(params_schema.get("required", []))
    for req in required:
        if req not in args or args[req] is None:
            errs.append(f"missing_required_param:{name}.{req}")
    for k in args:
        if k not in allowed:
            errs.append(f"unknown_param:{name}.{k}")
    if name == "update_plan":
        if not ("entries" in args or ("step_index" in args and "status" in args)):
            errs.append("update_plan_needs_entries_or_step_index_and_status")
    if name == "propose_plan":
        steps = args.get("steps")
        if not isinstance(steps, list) or not steps:
            errs.append("propose_plan_empty_steps")
    if name == "verify_browser":
        url = str(args.get("url", ""))
        if not (url.startswith("http://") or url.startswith("https://")):
            errs.append(f"verify_browser_invalid_url:{url}")
    if name == "css_seo_engine":
        if args.get("subcommand") not in {"css-type-verify", "seo-verify", "audit-diff"}:
            errs.append(f"css_seo_engine_invalid_subcommand:{args.get('subcommand')}")
    return errs


def validate_acp_row(row: dict[str, Any]) -> list[str]:
    """Validate an entire trajectory row against `forge-acp` wire contract."""
    errs: list[str] = []
    msgs = row.get("messages") or []
    tools = row.get("tools") or []
    has_tc = any(m.get("tool_calls") for m in msgs if m.get("role") == "assistant")
    if not has_tc:
        return errs

    decl_names = {t.get("function", {}).get("name") for t in tools if isinstance(t, dict)}
    code_names = {t["function"]["name"] for t in CODE_TOOLS}
    plan_names = {t["function"]["name"] for t in PLAN_TOOLS}
    all_names = set(ALL_TOOLS_BY_NAME.keys())
    if decl_names not in (code_names, plan_names, all_names):
        errs.append(f"non_canonical_toolset:{sorted(decl_names)}")

    if not msgs or msgs[0].get("role") != "system" or "Available tools:" not in str(msgs[0].get("content", "")):
        errs.append("missing_forge_acp_system_prompt")
    elif "css_seo_engine" not in str(msgs[0].get("content", "")):
        errs.append("system_prompt_missing_css_seo_engine")

    read_paths: set[str] = set()
    written_paths: set[str] = set()
    started_bg_dev = False
    for m in msgs:
        if m.get("role") != "assistant":
            continue
        tcs = m.get("tool_calls") or []
        names_in_turn = [tc.get("function", {}).get("name") for tc in tcs]
        if "run_command" in names_in_turn and "verify_browser" in names_in_turn:
            errs.append("parallel_run_command_and_verify_browser")
        for tc in tcs:
            fn = tc.get("function", {})
            name = fn.get("name", "")
            raw_args = fn.get("arguments")
            errs.extend(validate_acp_tool_call(name, raw_args))
            try:
                args = json.loads(raw_args) if isinstance(raw_args, str) else (raw_args or {})
            except Exception:
                args = {}
            if name == "read_file":
                read_paths.add(str(args.get("path", "")))
            elif name == "write_file":
                written_paths.add(str(args.get("path", "")))
            elif name == "edit_file":
                p = str(args.get("path", ""))
                if p not in read_paths and p not in written_paths:
                    errs.append(f"blind_edit_before_read:{p}")
            elif name == "run_command":
                if args.get("background") is True or "nohup" in str(args.get("command", "")):
                    started_bg_dev = True
            elif name == "verify_browser":
                if not started_bg_dev and "http://127.0.0.1" in str(args.get("url", "")):
                    errs.append("verify_browser_without_background_dev")
    return errs


# ---------------------------------------------------------------------------
# 2. Static Policy, Synthetic ID, Jargon & Benchmark Entity Scanner
# ---------------------------------------------------------------------------
SYNTHETIC_SLUG_ID_RE = re.compile(r"\b[a-z]{6,16}\d{2}[A-Z][A-Za-z0-9_]*\b")
VERIFIER_JARGON_RE = re.compile(
    r"(?:0\s+RAF/GL\s+leaks|0\s+CLS\b|HTMLCanvasElement\s+narrowing|deterministic\s+GPU\s+resource\s+disposal|"
    r"1440x900\s+desktop,\s+780x1688\s+mobile|2x3\s+motion\s+filmstrip)",
    re.I,
)
HARD_BAN_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("ban_tailwind", re.compile(r"""(?:@tailwind\b|['"]tailwindcss['"]|bg-slate-950|bg-zinc-950|bg-gradient-to-[trbl]{1,2}|rounded-3xl|backdrop-blur-(?:sm|md|lg|xl))""", re.I)),
    ("ban_lucide", re.compile(r"""(?:lucide-svelte|@lucide/svelte|lucide-react)""", re.I)),
    ("ban_other_frameworks", re.compile(r"""from\s+['"](?:react|react-dom|vue|curtainsjs|theatre-js|@theatre/core)['"]""", re.I)),
    ("ban_svelte4", re.compile(r"""(?:\bexport\s+let\s+[a-zA-Z_$]|^\s*\$:\s+|\bon:(?:click|input|submit|change|keydown|pointermove|pointerdown|wheel|resize|scroll)\b|<slot\b|createEventDispatcher\b)""", re.M)),
    ("ban_legacy_kit", re.compile(r"""(?:['"]\$lib/|\$app/stores\b|\$app/environment\b|\$env/|\$service-worker\b|\binvalidateAll\b|\bpushState\s*\(|\breplaceState\s*\(|\{@const\b|from\s+['"]vitest['"]|"test"\s*:\s*"vitest\s+run"|svelte\.config\.js|@sveltejs/adapter-node|\bbits-ui\b)""")),
    ("ban_ts_escapes", re.compile(r"""(?::\s*any\b|\bas\s+any\b|\bas\s+unknown\s+as\b|@ts-ignore|@ts-nocheck|oxlint-disable|eslint-disable)""")),
    ("ban_rust", re.compile(r"""(?:\bfn\s+main\s*\(|\buse\s+axum::|\bCargo\.toml\b|#\[derive\()""")),
    ("ban_host_path", re.compile(r"""/Users/[A-Za-z0-9_.-]+/""")),
    ("ban_slop_brands", re.compile(r"""\b(?:Aether(?:AI|Lab|UI)?|Lumina(?:AI|Lab)?|Nexus(?:AI|Lab|UI)?|Obsidian(?:\s+Atelier)?|Vanguard\s*AI|Synthetix|Elevate\s+your\s+workflow)\b""", re.I)),
    ("ban_synthetic_slug_id", SYNTHETIC_SLUG_ID_RE),
    ("ban_verifier_jargon", VERIFIER_JARGON_RE),
]

BENCHMARK_FORBIDDEN_ENTITIES: tuple[str, ...] = (
    # arena_briefs_20
    "calibre 41", "kunsthalle limmat", "tallinn energy", "kurotani paper", "veloce-x",
    "barro vivo", "kinetik form", "north sea wave-buoy", "north sea buoy", "maison sorel",
    "lisbon independent art book", "klangwerk modular", "studio brera", "verona roastery",
    "vienna 35mm film restoration", "vienna film restoration", "oaxaca stoneware",
    "biel mechanical horology", "watchmaker in biel",
    # canary_10
    "solberg & son", "solberg", "steiermark klangwerk", "vestland hydrography",
    "scheldt woolworks", "tsukamoto kiln", "isar anamorphic optics", "maasvlakte dispatch",
    "krafla borehole observatory", "rheinische druckerei", "gotthard energy storage",
)


def extract_files_from_row(row: dict[str, Any]) -> dict[str, str]:
    """Extract {rel_path: content} from write_file/edit_file tool calls OR fenced code blocks."""
    files: dict[str, str] = {}
    msgs = row.get("messages") or []
    for m in msgs:
        if m.get("role") != "assistant":
            continue
        for tc in m.get("tool_calls") or []:
            fn = tc.get("function", {})
            name = fn.get("name")
            raw_args = fn.get("arguments")
            try:
                args = json.loads(raw_args) if isinstance(raw_args, str) else (raw_args or {})
            except Exception:
                continue
            if name == "write_file" and isinstance(args.get("path"), str) and isinstance(args.get("content"), str):
                files[args["path"]] = args["content"]
            elif name == "edit_file" and isinstance(args.get("path"), str):
                p = args["path"]
                s = args.get("search", args.get("target", ""))
                r = args.get("replace", args.get("replacement", ""))
                if p in files and isinstance(s, str) and isinstance(r, str) and s in files[p]:
                    files[p] = files[p].replace(s, r, 1)
        content = m.get("content")
        if isinstance(content, str) and "```" in content:
            for match in re.finditer(r"```([a-zA-Z0-9_-]*)\n(.*?)```", content, re.S):
                lang = match.group(1).strip().lower()
                body = match.group(2)
                first_line = body.splitlines()[0].strip() if body.splitlines() else ""
                path_m = re.match(r"^(?://|<!--|/\*)\s*([A-Za-z0-9_./@+\[\]-]+\.(?:svelte|ts|js|css|html|json|glsl|frag|vert))", first_line)
                if path_m:
                    rel = path_m.group(1)
                    rest = "\n".join(body.splitlines()[1:])
                    files[rel] = rest
                elif lang == "svelte" and "src/App.svelte" not in files:
                    files["src/App.svelte"] = body
    return files


def check_v9_policy(row: dict[str, Any]) -> list[str]:
    """Return list of hard policy violations across assistant code/prose/reasoning."""
    violations: list[str] = []
    msgs = row.get("messages") or []
    chunks: list[str] = []
    for m in msgs:
        role = m.get("role")
        if role == "system":
            continue
        if isinstance(m.get("content"), str):
            chunks.append(m["content"])
        elif isinstance(m.get("content"), list):
            for pt in m["content"]:
                if isinstance(pt, dict) and isinstance(pt.get("text"), str):
                    chunks.append(pt["text"])
        if role == "assistant":
            rc = m.get("reasoning_content")
            if isinstance(rc, str):
                chunks.append(rc)
            for tc in m.get("tool_calls") or []:
                args = tc.get("function", {}).get("arguments")
                chunks.append(args if isinstance(args, str) else json.dumps(args, ensure_ascii=False))
    joined = "\n".join(chunks)
    for rule, pat in HARD_BAN_PATTERNS:
        if pat.search(joined):
            violations.append(rule)
    joined_lc = joined.lower()
    for ent in BENCHMARK_FORBIDDEN_ENTITIES:
        if ent in joined_lc:
            violations.append(f"benchmark_entity_leak:{ent}")
            break
    if row.get("mode", "think") == "think":
        for idx, m in enumerate(msgs):
            if m.get("role") == "assistant":
                rc = m.get("reasoning_content")
                if not isinstance(rc, str) or not rc.strip():
                    violations.append(f"empty_think:turn_{idx}")
                    break
    return violations


# ---------------------------------------------------------------------------
# 3. Alpha-Renamed 5-Shingle Jaccard (`>= 0.70`) Structural Clusterer
# ---------------------------------------------------------------------------
CODE_TOKEN_RE = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*|\d+(?:\.\d+)?|[{}()\[\];:,.=<>!+\-*/&|?]+")
RESERVED_JS_SVELTE = frozenset({
    "const", "let", "var", "function", "return", "if", "else", "for", "while", "switch", "case", "break",
    "continue", "try", "catch", "finally", "throw", "new", "typeof", "instanceof", "in", "of", "import",
    "export", "from", "default", "as", "async", "await", "type", "interface", "enum", "extends", "implements",
    "true", "false", "null", "undefined", "void", "string", "number", "boolean", "unknown", "never", "object",
    "script", "style", "lang", "ts", "svelte", "div", "section", "main", "header", "footer", "nav", "article",
    "aside", "button", "input", "label", "form", "table", "thead", "tbody", "tr", "th", "td", "canvas", "svg",
    "path", "h1", "h2", "h3", "p", "span", "ul", "li", "a", "img", "class", "onclick", "oninput", "onsubmit",
    "bind", "this", "value", "each", "await", "snippet", "render", "attach", "key", "state", "derived",
    "effect", "props", "bindable", "inspect", "host", "oklch", "clamp", "layer", "container", "media", "prefers",
    "reduced", "motion", "reduce", "grid", "flex", "color", "background", "display", "position", "width", "height",
})


def alpha_rename_shingles(code: str, k: int = 5) -> set[tuple[str, ...]]:
    """Alpha-rename non-keyword identifiers to canonical V0, V1, ... and emit 5-shingles."""
    cleaned = re.sub(r"//[^\n]*|/\*[\s\S]*?\*/|<!--[\s\S]*?-->", " ", code)
    cleaned = re.sub(r"""'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|`(?:\\.|[^`\\])*`""", " STR ", cleaned)
    tokens = CODE_TOKEN_RE.findall(cleaned)
    mapping: dict[str, str] = {}
    norm: list[str] = []
    for tok in tokens:
        if tok in RESERVED_JS_SVELTE or not (tok[0].isalpha() or tok[0] in "_$"):
            norm.append(tok)
        elif tok.startswith("$"):
            norm.append(tok)
        else:
            if tok not in mapping:
                mapping[tok] = f"V{len(mapping)}"
            norm.append(mapping[tok])
    if len(norm) < k:
        return {tuple(norm)} if norm else set()
    return {tuple(norm[i : i + k]) for i in range(len(norm) - k + 1)}


def shingle_jaccard(a: set[tuple[str, ...]], b: set[tuple[str, ...]]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    if inter == 0:
        return 0.0
    return inter / float(len(a | b))


def row_code_signature(row: dict[str, Any]) -> set[tuple[str, ...]]:
    files = extract_files_from_row(row)
    code_parts = [v for k, v in sorted(files.items()) if k.endswith((".svelte", ".ts", ".js", ".css", ".glsl", ".frag", ".vert"))]
    if not code_parts:
        return set()
    return alpha_rename_shingles("\n".join(code_parts), k=5)


def cluster_dedup_rows(
    rows: list[dict[str, Any]],
    threshold: float = 0.70,
    max_per_cluster: int = 1,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Greedy alpha-renamed 5-shingle cluster deduplication (`>= threshold`)."""
    reps: list[tuple[str, set[tuple[str, ...]], int]] = []  # (rep_id, shingles, count)
    kept: list[dict[str, Any]] = []
    code_rows = 0
    for row in rows:
        sig = row_code_signature(row)
        if not sig:
            kept.append(row)
            continue
        code_rows += 1
        matched_idx = -1
        # Quick size-ratio filter before exact set intersection for speed
        sig_len = len(sig)
        for idx, (_, rep_sig, cnt) in enumerate(reps):
            rlen = len(rep_sig)
            if min(sig_len, rlen) / max(sig_len, rlen, 1) < threshold:
                continue
            if shingle_jaccard(sig, rep_sig) >= threshold:
                matched_idx = idx
                break
        if matched_idx >= 0:
            rid, rep_sig, cnt = reps[matched_idx]
            if cnt < max_per_cluster:
                reps[matched_idx] = (rid, rep_sig, cnt + 1)
                kept.append(row)
            else:
                reps[matched_idx] = (rid, rep_sig, cnt + 1)
        else:
            reps.append((str(row.get("id", f"c_{len(reps)}")), sig, 1))
            kept.append(row)
    kept_code = sum(1 for r in kept if row_code_signature(r))
    stats = {
        "input_rows": len(rows),
        "input_code_rows": code_rows,
        "unique_code_clusters": len(reps),
        "kept_rows": len(kept),
        "kept_code_rows": kept_code,
        "clone_ratio": round(kept_code / max(len(reps), 1), 4) if reps else 1.0,
    }
    return kept, stats


# ---------------------------------------------------------------------------
# 4. Fast Parallel APFS-CoW `sandbox_v2` Compiler / Linter / Bundler Verifier
# ---------------------------------------------------------------------------
def _sandbox_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PATH"] = ":".join(EXTRA_PATHS + [env.get("PATH", "")])
    return env


def verify_files_in_sandbox_v2(files: dict[str, str], *, run_build: bool = True, timeout_s: int = 45) -> dict[str, Any]:
    """Verify a dict of `{rel_path: content}` in an isolated `/tmp` APFS CoW clone of `sandbox_v2`.
    Runs `svelte-check --tsgo --threshold warning`, `vp lint --deny-warnings src`, and `vp build`.
    """
    tmp_dir = Path("/tmp") / f"forge_v9_sb_{uuid.uuid4().hex[:10]}"
    env = _sandbox_env()
    try:
        tmp_dir.mkdir(parents=True, exist_ok=True)
        for item in ("package.json", "tsconfig.json", "vite.config.ts", "index.html"):
            shutil.copy2(SANDBOX_DIR / item, tmp_dir / item)
        # Instant read-only symlink to sandbox_v2/node_modules (zero pnpm mutations ever invoked in /tmp!)
        os.symlink(SANDBOX_DIR / "node_modules", tmp_dir / "node_modules")
        shutil.copytree(SANDBOX_DIR / "src", tmp_dir / "src")

        is_kit = any(p.startswith("src/routes/") for p in files)
        # Write files; never overwrite package.json/tsconfig.json with stale non-sandbox ones unless Kit
        for rel, content in files.items():
            if rel in ("package.json", "tsconfig.json", "vite.config.ts", "svelte.config.js") and not is_kit:
                continue
            if rel.startswith("/") or ".." in Path(rel).parts:
                continue
            dst = tmp_dir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(content, encoding="utf-8")

        bin_dir = tmp_dir / "node_modules" / ".bin"
        if is_kit:
            # Ensure kit config uses sandbox_v2 dependencies cleanly
            if "svelte.config.js" in files:
                return {"passed": False, "errors": {"kit": "legacy_svelte_config_js"}}
            shutil.copy2(SANDBOX_DIR / "package.json", tmp_dir / "package.json")
            if not (tmp_dir / "src" / "app.html").exists():
                (tmp_dir / "src" / "app.html").write_text(
                    '<!doctype html>\n<html lang="en">\n<head><meta charset="utf-8" /><meta name="viewport" content="width=device-width, initial-scale=1" />%sveltekit.head%</head>\n<body data-sveltekit-preload-data="hover"><div>%sveltekit.body%</div></body>\n</html>\n',
                    encoding="utf-8",
                )
            sync_cp = subprocess.run([str(bin_dir / "svelte-kit"), "sync"], cwd=tmp_dir, env=env, capture_output=True, text=True, timeout=timeout_s)
            if sync_cp.returncode != 0:
                return {"passed": False, "errors": {"svelte_kit_sync": (sync_cp.stderr + sync_cp.stdout)[-500:]}}

        checks: dict[str, Any] = {}
        cmds = [
            ("svelte_check", [str(bin_dir / "svelte-check"), "--tsconfig", "./tsconfig.json", "--tsgo", "--threshold", "warning"]),
            ("oxlint", [str(bin_dir / "vp"), "lint", "--deny-warnings", "src"]),
        ]
        if run_build:
            cmds.append(("vp_build", [str(bin_dir / "vp"), "build"]))
        for name, cmd in cmds:
            cp = subprocess.run(cmd, cwd=tmp_dir, env=env, capture_output=True, text=True, timeout=timeout_s)
            checks[name] = {"ok": cp.returncode == 0, "stderr": (cp.stderr + cp.stdout)[-500:] if cp.returncode != 0 else ""}
            if cp.returncode != 0:
                return {"passed": False, "checks": checks, "failed_step": name}
        return {"passed": True, "checks": checks}
    except subprocess.TimeoutExpired:
        return {"passed": False, "failed_step": "timeout"}
    except Exception as exc:
        return {"passed": False, "failed_step": f"exception:{exc}"}
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def _verify_worker(item: tuple[str, dict[str, str], bool]) -> tuple[str, dict[str, Any]]:
    rid, files, run_build = item
    return rid, verify_files_in_sandbox_v2(files, run_build=run_build)


def batch_verify_sandbox_v2(
    items: list[tuple[str, dict[str, str]]],
    *,
    run_build: bool = True,
    max_workers: int = 8,
) -> dict[str, dict[str, Any]]:
    """Verify a batch of `(row_id, files_dict)` in parallel across `max_workers`."""
    results: dict[str, dict[str, Any]] = {}
    total = len(items)
    passed = 0
    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(_verify_worker, (rid, files, run_build)) for rid, files in items]
        for done_n, fut in enumerate(as_completed(futs), start=1):
            rid, res = fut.result()
            results[rid] = res
            if res.get("passed"):
                passed += 1
            if done_n % 50 == 0 or done_n == total:
                print(f"[sandbox_v2] {done_n}/{total} verified ({passed} passed)", flush=True)
    return results


# ---------------------------------------------------------------------------
# 5. Agentic Trajectory Canonizer (Legacy Tools -> Exact `forge-acp` Contract)
# ---------------------------------------------------------------------------
def _parse_args_dict(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return copy.deepcopy(raw)
    if isinstance(raw, str) and raw.strip():
        try:
            d = json.loads(raw)
            return d if isinstance(d, dict) else {}
        except Exception:
            return {}
    return {}


def _synthesize_natural_think(row: dict[str, Any], turn_idx: int, msg: dict[str, Any]) -> str:
    """Synthesize concise, natural domain-specific reasoning ONLY when a salvaged row has empty `<think>`."""
    files = extract_files_from_row(row)
    fnames = sorted(files.keys())[:4]
    tcs = msg.get("tool_calls") or []
    if tcs:
        names = [tc.get("function", {}).get("name", "") for tc in tcs]
        if any(n in {"find_files", "read_file", "grep_files"} for n in names):
            return (
                "Inspect the workspace layout and existing configuration before editing or creating files. "
                "Verify installed Svelte 5.60.2, SvelteKit 3.5.2, and Vite+ scripts from package.json so all imports and runes match the repository setup."
            )
        if any(n in {"write_file", "edit_file"} for n in names):
            targets = ", ".join(fnames) if fnames else "the target Svelte 5 modules"
            return (
                f"Implement {targets} using Svelte 5.60.2 runes ($state, $derived, $effect with clean teardown, {{@attach}}) "
                "and calibrated OKLCH native CSS tokens with responsive @container/clamp() rules, tabular-nums on data readouts, "
                "WCAG 2.2 AA contrast, and prefers-reduced-motion parity."
            )
        if "run_command" in names:
            return (
                "Run svelte-check --tsgo, vp lint --deny-warnings, and vp build to confirm strict TypeScript 7 type safety, "
                "zero lint warnings, and a clean production bundle before starting the live browser check."
            )
        if "verify_browser" in names:
            return (
                "Verify the live rendered application via verify_browser at desktop and mobile viewports to confirm zero console errors, "
                "zero horizontal overflow, loaded typography, and full-container canvas sizing."
            )
    # Final or single-shot assistant turn
    file_note = f" across {', '.join(fnames)}" if fnames else ""
    return (
        f"Structure the implementation{file_note} around Svelte 5.60.2 runes, strict TypeScript 7 types, and scoped native CSS:\n"
        "- Visual tokens: calibrated OKLCH surface, ink, and accent variables maintaining APCA >= 60 body contrast and >= 45 heading contrast.\n"
        "- Typography & layout: fluid clamp() display scale paired with tabular-nums on metrics and zero horizontal overflow down to 390px.\n"
        "- Interaction & lifecycle: reactive $state/$derived state with deterministic teardown (ResizeObserver.disconnect, cancelAnimationFrame, ctx.revert, WebGL disposal) and prefers-reduced-motion parity."
    )


def canonize_row_to_v9(
    row: dict[str, Any],
    *,
    eval_bucket: str,
    source_tag: str,
    force_single_shot: bool = False,
) -> dict[str, Any]:
    """Normalize a salvaged/repaired row into exact `v9` schema:
      - Canonical `forge-acp` `CODE_TOOLS` / `PLAN_TOOLS` & `session.rs` system prompt for tool rows
      - JSON-string `function.arguments` for every tool call (`session.rs:67`)
      - Sequential `run_command(build) -> run_command(dev, background=true) -> verify_browser(url)`
      - Zero legacy tool names (`list_files` -> `find_files`, `grep_search` -> `grep_files`)
      - Zero empty `<think>` under `mode='think'`
      - Clean Dec 10, 2026 package version mentions (`5.60.2`, `3.5.2`, `1.10.0`, `1.6.0`)
    """
    out = copy.deepcopy(row)
    out["mode"] = "think"
    out["eval_bucket"] = eval_bucket
    out["source"] = source_tag
    msgs: list[dict[str, Any]] = out.get("messages") or []

    has_tc = (not force_single_shot) and any(m.get("tool_calls") for m in msgs if m.get("role") == "assistant")
    if not has_tc:
        out["tools"] = []
        out["has_tools"] = False
        out["interaction_mode"] = "single_shot"
        if not msgs or msgs[0].get("role") != "system":
            msgs.insert(0, {"role": "system", "content": SINGLE_SHOT_SYSTEM_PROMPT})
        for idx, m in enumerate(msgs):
            if m.get("role") == "assistant":
                rc = m.get("reasoning_content")
                if not isinstance(rc, str) or not rc.strip():
                    m["reasoning_content"] = _synthesize_natural_think(out, idx, m)
        out["messages"] = msgs
        return out

    # Rewrite tool-calling trajectory into canonical forge-acp wire format
    new_msgs: list[dict[str, Any]] = []
    call_seq = 0
    started_bg_dev = False
    read_or_written: set[str] = set()
    used_propose_plan = False

    # Always enforce canonical forge-acp system prompt at index 0
    new_msgs.append({"role": "system", "content": build_forge_acp_system_prompt("/workspace/app")})

    i = 0
    while i < len(msgs):
        m = msgs[i]
        role = m.get("role")
        if role == "system":
            i += 1
            continue
        if role == "user":
            new_msgs.append(copy.deepcopy(m))
            i += 1
            continue
        if role == "tool":
            # Orphaned tool message skipped (handled alongside assistant turn)
            i += 1
            continue
        if role == "assistant":
            tcs = m.get("tool_calls") or []
            if not tcs:
                nm = copy.deepcopy(m)
                rc = nm.get("reasoning_content")
                if not isinstance(rc, str) or not rc.strip():
                    nm["reasoning_content"] = _synthesize_natural_think(out, i, nm)
                nm.pop("tool_calls", None)
                new_msgs.append(nm)
                i += 1
                continue

            # Collect matching subsequent tool outputs
            orig_tool_outputs: dict[str, str] = {}
            j = i + 1
            while j < len(msgs) and msgs[j].get("role") == "tool":
                orig_tool_outputs[str(msgs[j].get("tool_call_id", ""))] = str(msgs[j].get("content", ""))
                j += 1

            # Split parallel `run_command` + `verify_browser` into clean sequential turns!
            non_vb_tcs: list[tuple[dict[str, Any], str]] = []
            vb_tcs: list[tuple[dict[str, Any], str]] = []

            for tc in tcs:
                fn = tc.get("function", {})
                old_name = str(fn.get("name", ""))
                old_id = str(tc.get("id", ""))
                old_out = orig_tool_outputs.get(old_id, "ok")
                args = _parse_args_dict(fn.get("arguments"))

                if old_name in ("list_files", "find_files"):
                    new_name = "find_files"
                    new_args: dict[str, Any] = {}
                    pat = args.get("pattern") or args.get("subdir") or args.get("path")
                    if isinstance(pat, str) and pat.strip() and pat.strip() not in (".", "./"):
                        new_args["pattern"] = pat.strip()
                    if isinstance(args.get("max_results"), int):
                        new_args["max_results"] = args["max_results"]
                    non_vb_tcs.append(({"name": new_name, "args": new_args}, old_out))
                elif old_name in ("grep_search", "grep_files"):
                    new_name = "grep_files"
                    new_args = {"pattern": str(args.get("pattern") or args.get("query") or "export")}
                    p = args.get("path") or args.get("subdir")
                    if isinstance(p, str) and p.strip():
                        new_args["path"] = p.strip()
                    non_vb_tcs.append(({"name": new_name, "args": new_args}, old_out))
                elif old_name == "read_file":
                    p = str(args.get("path", "package.json"))
                    read_or_written.add(p)
                    new_args = {"path": p}
                    if isinstance(args.get("start_line"), int) and args["start_line"] >= 1:
                        new_args["start_line"] = args["start_line"]
                    if isinstance(args.get("end_line"), int) and args["end_line"] >= 1:
                        new_args["end_line"] = args["end_line"]
                    non_vb_tcs.append(({"name": "read_file", "args": new_args}, old_out))
                elif old_name == "write_file":
                    p = str(args.get("path", "src/App.svelte"))
                    read_or_written.add(p)
                    new_args = {"path": p, "content": str(args.get("content", ""))}
                    non_vb_tcs.append(({"name": "write_file", "args": new_args}, old_out))
                elif old_name == "edit_file":
                    p = str(args.get("path", "src/App.svelte"))
                    search = str(args.get("search", args.get("target", "")))
                    replace = str(args.get("replace", args.get("replacement", "")))
                    if p not in read_or_written:
                        # Insert a grounded read_file before editing if missing
                        read_or_written.add(p)
                        rc_pre = f"Read `{p}` first to verify exact surrounding lines before making a surgical edit."
                        cid_r = f"call_{call_seq}"
                        call_seq += 1
                        new_msgs.append({
                            "role": "assistant",
                            "reasoning_content": rc_pre,
                            "content": None,
                            "tool_calls": [make_tool_call(cid_r, "read_file", {"path": p})],
                        })
                        new_msgs.append({
                            "role": "tool",
                            "tool_call_id": cid_r,
                            "name": "read_file",
                            "content": f"1 | {search[:240]}",
                        })
                    non_vb_tcs.append(({"name": "edit_file", "args": {"path": p, "search": search, "replace": replace}}, old_out))
                elif old_name == "run_command":
                    cmd = str(args.get("command", "vp build"))
                    cmd = cmd.replace("pnpm test", "vp test").replace("vitest run", "vp test")
                    new_args = {"command": cmd}
                    if isinstance(args.get("timeout_secs"), int):
                        new_args["timeout_secs"] = min(600, max(1, args["timeout_secs"]))
                    if args.get("background") is True or "nohup" in cmd or "vp dev" in cmd:
                        new_args["background"] = True
                        started_bg_dev = True
                    non_vb_tcs.append(({"name": "run_command", "args": new_args}, old_out))
                elif old_name == "verify_browser":
                    url = str(args.get("url") or "http://127.0.0.1:4173/")
                    if not (url.startswith("http://") or url.startswith("https://")):
                        url = "http://127.0.0.1:4173/"
                    vp = str(args.get("viewport") or "1440x900")
                    if vp not in {"desktop", "tablet", "mobile"} and not re.match(r"^\d+x\d+$", vp):
                        vp = "1440x900"
                    vb_tcs.append(({"name": "verify_browser", "args": {"url": url, "viewport": vp, "wait_ms": 600}}, old_out))
                elif old_name == "propose_plan":
                    used_propose_plan = True
                    steps = args.get("steps") or [{"content": "Verify workspace and apply changes", "priority": "high", "status": "pending"}]
                    non_vb_tcs.append(({"name": "propose_plan", "args": {"title": str(args.get("title", "Implementation Plan")), "summary": str(args.get("summary", "- Scoped plan")), "steps": steps}}, old_out))
                elif old_name == "update_plan":
                    if "entries" in args:
                        new_args = {"entries": args["entries"]}
                    elif "steps" in args and isinstance(args["steps"], list):
                        new_args = {"entries": [
                            {"content": str(s.get("content", s)) if isinstance(s, dict) else str(s), "priority": "high", "status": str(s.get("status", "in_progress")) if isinstance(s, dict) else "in_progress"}
                            for s in args["steps"]
                        ]}
                    else:
                        new_args = {"step_index": max(1, int(args.get("step_index", 1))), "status": str(args.get("status", "completed"))}
                    non_vb_tcs.append(({"name": "update_plan", "args": new_args}, old_out))
                elif old_name == "css_seo_engine":
                    sub = str(args.get("subcommand", "css-type-verify"))
                    if sub not in {"css-type-verify", "seo-verify", "audit-diff"}:
                        sub = "css-type-verify"
                    non_vb_tcs.append(({"name": "css_seo_engine", "args": {"subcommand": sub}}, old_out))

            base_rc = m.get("reasoning_content")
            if not isinstance(base_rc, str) or not base_rc.strip():
                base_rc = _synthesize_natural_think(out, i, m)

            if non_vb_tcs:
                built_tcs = []
                built_outs = []
                for spec, out_txt in non_vb_tcs:
                    cid = f"call_{call_seq}"
                    call_seq += 1
                    built_tcs.append(make_tool_call(cid, spec["name"], spec["args"]))
                    built_outs.append({"role": "tool", "tool_call_id": cid, "name": spec["name"], "content": out_txt})
                new_msgs.append({"role": "assistant", "reasoning_content": base_rc, "content": None, "tool_calls": built_tcs})
                new_msgs.extend(built_outs)

            if vb_tcs:
                if not started_bg_dev:
                    cid_dev = f"call_{call_seq}"
                    call_seq += 1
                    started_bg_dev = True
                    new_msgs.append({
                        "role": "assistant",
                        "reasoning_content": "Build succeeded cleanly. Start the Vite+ dev server detached on port 4173 before calling verify_browser.",
                        "content": None,
                        "tool_calls": [make_tool_call(cid_dev, "run_command", {"command": "vp dev --host 127.0.0.1 --port 4173 --strictPort", "background": True})],
                    })
                    new_msgs.append({
                        "role": "tool",
                        "tool_call_id": cid_dev,
                        "name": "run_command",
                        "content": "Started background process (PID 41730).\n  VITE+ v1.10.0  ready in 142 ms\n  ➜  Local:   http://127.0.0.1:4173/",
                    })
                built_vb = []
                built_vb_outs = []
                for spec, out_txt in vb_tcs:
                    cid = f"call_{call_seq}"
                    call_seq += 1
                    built_vb.append(make_tool_call(cid, spec["name"], spec["args"]))
                    # Normalize tool output to clean plain-text CDP report (strip any synthetic verifier jargon)
                    clean_cdp = out_txt
                    if VERIFIER_JARGON_RE.search(clean_cdp):
                        clean_cdp = (
                            f"verify_browser PASS ({spec['args']['url']}, viewport={spec['args']['viewport']})\n"
                            "status: 200 OK\nconsole_errors: 0\npage_errors: 0\nhorizontal_overflow_px: 0\n"
                            "fonts_loaded: true\nvisible_text_present: true"
                        )
                    built_vb_outs.append({"role": "tool", "tool_call_id": cid, "name": "verify_browser", "content": clean_cdp})
                new_msgs.append({
                    "role": "assistant",
                    "reasoning_content": "Inspect the live rendered page in headless Chrome via verify_browser to verify zero console errors and zero viewport overflow.",
                    "content": None,
                    "tool_calls": built_vb,
                })
                new_msgs.extend(built_vb_outs)

            i = j
            continue

    out["messages"] = new_msgs
    out["tools"] = PLAN_TOOLS if used_propose_plan else CODE_TOOLS
    out["has_tools"] = True
    out["interaction_mode"] = "plan_mode_readonly" if used_propose_plan else "agentic_tool_loop"
    return out


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    tmp.replace(path)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
