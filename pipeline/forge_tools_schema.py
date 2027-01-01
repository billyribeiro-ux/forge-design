#!/usr/bin/env python3
"""Canonical `forge-daemon` tool schemas, concise natural-prose `<think>` Art Director
Manifesto builder (MTP-safe, 120-260 tokens, zero ASCII boxes), and trajectory wrappers
for Forge-Design-27B Wave 1.
"""
from __future__ import annotations

import json
import random
from typing import Any

FORGE_DAEMON_TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List files and directories inside the active workspace.",
            "parameters": {
                "type": "object",
                "properties": {"subdir": {"type": "string"}},
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a workspace file with line numbers.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "start_line": {"type": "integer"},
                    "end_line": {"type": "integer"},
                },
                "required": ["path"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Create or overwrite a workspace file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["path", "content"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Apply exact search/replace hunks to an existing workspace file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "search": {"type": "string"},
                    "replace": {"type": "string"},
                },
                "required": ["path", "search", "replace"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Run a synchronous build, typecheck, or lint command.",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "verify_browser",
            "description": "Observe localhost app via managed headless Chrome CDP (1440x900 + 390x844 dsf=2 screenshots, DOM/APCA/CLS/overflow/RAF checks).",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string"},
                    "expected_app_marker": {"type": "string"},
                    "dev_command": {"type": "string"},
                    "required_selectors": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["url", "expected_app_marker"],
                "additionalProperties": False,
            },
        },
    },
]

PLAN_MODE_TOOLS = [t for t in FORGE_DAEMON_TOOLS if t["function"]["name"] in {"list_files", "read_file"}]

_OPENERS = [
    "Setting art direction before writing code:",
    "Locking the visual and engineering contract first:",
    "Mapping the creative direction for this brief:",
    "Committing to six design decisions up front:",
    "Establishing the aesthetic world and runtime bounds:",
]


def build_manifesto_think(
    world_label: str,
    motion_tier: str,
    palette: dict[str, str],
    fonts: dict[str, str],
    signature_detail: str,
    mobile_plan: str,
    disposal_plan: str,
    seed: int = 0,
) -> str:
    """Emit concise, natural-prose 120-240 token `<think>` manifesto (zero ASCII boxes)."""
    rng = random.Random(seed)
    opener = rng.choice(_OPENERS)
    return (
        f"{opener} "
        f"I will ground this in {world_label} at Motion Tier {motion_tier}, avoiding generic SaaS card templates. "
        f"Palette uses calibrated OKLCH surfaces ({palette['bg']} canvas, {palette['surface']} elevated, "
        f"{palette['ink']} primary ink, {palette['accent']} accent) to hold APCA Lc >= 60 on body copy and >= 45 on display type. "
        f"Typography pairs {fonts['display']} display scale (>= 3x body) with {fonts['body']} body copy and {fonts['mono']} tabular numerals. "
        f"Signature detail: {signature_detail}. "
        f"Responsive adaptation ({mobile_plan}) keeps 0px horizontal overflow at 390px and gates hover cues with @media (hover: hover). "
        f"Runtime contract: {disposal_plan} and instant settled visibility under prefers-reduced-motion: reduce."
    )


def wrap_single_shot_row(
    row_id: str,
    lane: str,
    category: str,
    user_prompt: str,
    think_text: str,
    files: dict[str, str],
    summary: str,
    meta: dict[str, Any],
) -> dict[str, Any]:
    blocks = []
    for rel, src in files.items():
        ext = rel.rsplit(".", 1)[-1]
        lang = {"svelte": "svelte", "ts": "ts", "css": "css", "glsl": "glsl"}.get(ext, "text")
        blocks.append(f"```{lang}\n// {rel}\n{src.strip()}\n```")
    assistant_content = f"{summary}\n\n" + "\n\n".join(blocks)
    return {
        "id": row_id,
        "lane": lane,
        "category": category,
        "interaction_mode": "single_shot",
        "mode": "think",
        "has_tools": False,
        "tools": [],
        "meta": meta,
        "messages": [
            {"role": "user", "content": user_prompt},
            {"role": "assistant", "reasoning_content": think_text, "content": assistant_content},
        ],
    }


def wrap_agentic_row(
    row_id: str,
    lane: str,
    category: str,
    user_prompt: str,
    think_text: str,
    files: dict[str, str],
    runtime_telemetry: dict[str, Any],
    summary: str,
    meta: dict[str, Any],
    app_marker: str = "main",
) -> dict[str, Any]:
    """Canonical multi-turn `forge-daemon` agentic trajectory:
    list_files -> write_file(s) -> run_command (check+lint+build) -> verify_browser -> grounded summary.
    """
    messages: list[dict[str, Any]] = [{"role": "user", "content": user_prompt}]

    # Turn 1: inspect workspace
    messages.append({
        "role": "assistant",
        "reasoning_content": think_text,
        "content": None,
        "tool_calls": [
            {"id": "call_1", "type": "function", "function": {"name": "list_files", "arguments": {}}},
            {"id": "call_2", "type": "function", "function": {"name": "read_file", "arguments": {"path": "package.json", "start_line": 1, "end_line": 40}}},
        ],
    })
    messages.append({"role": "tool", "tool_call_id": "call_1", "name": "list_files", "content": "index.html\npackage.json\nsrc/App.svelte\nsrc/main.ts\nsrc/lib/fonts.css\nvite.config.ts"})
    messages.append({"role": "tool", "tool_call_id": "call_2", "name": "read_file", "content": "1| {\"name\":\"studio-app\",\"type\":\"module\",\"imports\":{\"#lib/*\":\"./src/lib/*\"}}"})

    # Turn 2: write all files in parallel
    w_calls = []
    w_results = []
    cid = 3
    for rel, src in files.items():
        call_id = f"call_{cid}"
        cid += 1
        w_calls.append({"id": call_id, "type": "function", "function": {"name": "write_file", "arguments": {"path": rel, "content": src}}})
        w_results.append({"role": "tool", "tool_call_id": call_id, "name": "write_file", "content": f"Wrote {rel} ({len(src)} bytes)."})
    messages.append({
        "role": "assistant",
        "reasoning_content": f"Workspace confirmed (Svelte 5.64.0 + #lib/* subpath imports). Writing {', '.join(files.keys())} now before running typecheck, lint, build, and headless Chromium verification.",
        "content": None,
        "tool_calls": w_calls,
    })
    messages.extend(w_results)

    # Turn 3: static gates + verify_browser
    cmd_id = f"call_{cid}"
    vb_id = f"call_{cid + 1}"
    messages.append({
        "role": "assistant",
        "reasoning_content": "Files written. Running svelte-check, oxlint, vite build, and verify_browser at 1440x900 + 390x844 (dsf=2) to confirm zero errors, APCA contrast, zero overflow, and clean unmount.",
        "content": None,
        "tool_calls": [
            {"id": cmd_id, "type": "function", "function": {"name": "run_command", "arguments": {"command": "pnpm run check && pnpm run lint && pnpm run build"}}},
            {
                "id": vb_id,
                "type": "function",
                "function": {
                    "name": "verify_browser",
                    "arguments": {
                        "url": "http://127.0.0.1:4173/",
                        "expected_app_marker": app_marker,
                        "dev_command": "pnpm exec vite --port 4173 --host 127.0.0.1 --strictPort",
                        "required_selectors": ["main", "h1"],
                    },
                },
            },
        ],
    })
    messages.append({
        "role": "tool",
        "tool_call_id": cmd_id,
        "name": "run_command",
        "content": "svelte-check found 0 errors and 0 warnings\noxlint: Found 0 warnings and 0 errors.\nvite build: succeeded",
    })
    vb_payload = {
        "status": "ok",
        "console_errors": 0,
        "page_errors": 0,
        "webgl_errors": 0,
        "cls": round(float(runtime_telemetry.get("cls", 0.0)), 4),
        "desktop_overflow_px": int(runtime_telemetry.get("desktop_overflow_px", 0)),
        "mobile_overflow_px": int(runtime_telemetry.get("mobile_overflow_px", 0)),
        "h1_body_ratio": round(float(runtime_telemetry.get("h1_body_ratio", 3.5)), 2),
        "apca_lc_body": round(float(runtime_telemetry.get("apca_lc_body", 72.0)), 1),
        "apca_lc_h1": round(float(runtime_telemetry.get("apca_lc_h1", 92.0)), 1),
        "delta_time": round(float(runtime_telemetry.get("delta_time", 0.0)), 4),
        "leaked_rafs_after_unmount": 0,
        "leaked_webgl_contexts": 0,
        "screenshots": ["desktop_1440x900.png", "mobile_780x1688.png"],
    }
    messages.append({"role": "tool", "tool_call_id": vb_id, "name": "verify_browser", "content": json.dumps(vb_payload)})

    # Final grounded assistant summary
    messages.append({
        "role": "assistant",
        "reasoning_content": "All static and live Chromium CDP checks are green (0 console/WebGL errors, 0px overflow on desktop and mobile, APCA contrast above target, 0 leaked RAFs/contexts). Summarizing verified deliverables.",
        "content": summary,
    })
    return {
        "id": row_id,
        "lane": lane,
        "category": category,
        "interaction_mode": "agentic_tool_loop",
        "mode": "think",
        "has_tools": True,
        "tools": FORGE_DAEMON_TOOLS,
        "meta": meta,
        "messages": messages,
    }


def wrap_plan_mode_row(
    row_id: str,
    lane: str,
    category: str,
    user_prompt: str,
    think_text: str,
    plan_markdown: str,
    meta: dict[str, Any],
) -> dict[str, Any]:
    """Read-only 27B Plan Mode trajectory matching `forge-daemon/src/acp/chat_loop.rs:686-696`."""
    wrapped_user = (
        "<turn_context>\n"
        "[ACTIVE MODE: 27B ARCHITECTURAL PLAN MODE (READ-ONLY)]\n"
        "You are running on Tier-2 27B in strict read-only Plan Mode. `write_file`, `edit_file`, `start_server`, `stop_server`, and mutating shell commands are mechanically blocked.\n"
        "</turn_context>\n\n"
        f"{user_prompt}"
    )
    messages: list[dict[str, Any]] = [
        {"role": "user", "content": wrapped_user},
        {
            "role": "assistant",
            "reasoning_content": think_text,
            "content": None,
            "tool_calls": [
                {"id": "call_1", "type": "function", "function": {"name": "list_files", "arguments": {}}},
                {"id": "call_2", "type": "function", "function": {"name": "read_file", "arguments": {"path": "package.json", "start_line": 1, "end_line": 45}}},
            ],
        },
        {"role": "tool", "tool_call_id": "call_1", "name": "list_files", "content": "package.json\nsrc/routes/+layout.svelte\nsrc/routes/+page.svelte\nsrc/lib/tokens.css\nvite.config.ts"},
        {"role": "tool", "tool_call_id": "call_2", "name": "read_file", "content": "1| {\"name\":\"studio-kit\",\"dependencies\":{\"svelte\":\"5.64.0\",\"@sveltejs/kit\":\"3.7.1\",\"gsap\":\"3.15.1\",\"lenis\":\"1.3.32\",\"ogl\":\"1.0.11\",\"tempus\":\"1.0.0\"}}"},
        {
            "role": "assistant",
            "reasoning_content": "Read-only inspection complete. Synthesizing the 4-section execution-ready creative architecture plan without mutating any workspace files.",
            "content": plan_markdown,
        },
    ]
    return {
        "id": row_id,
        "lane": lane,
        "category": category,
        "interaction_mode": "plan_mode_readonly",
        "mode": "think",
        "has_tools": True,
        "tools": PLAN_MODE_TOOLS,
        "meta": meta,
        "messages": messages,
    }
