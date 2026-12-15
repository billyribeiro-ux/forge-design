#!/usr/bin/env python3
"""Net-New Generator A: Canonical `forge-acp` Agentic Loop Corpus (`v9`, ~480 rows).

Produces 100% `forge-acp/src/{tools.rs,session.rs,acp.rs}` wire-parity trajectories grounded
in real, distinct Svelte 5 / SvelteKit 3.5.2 projects from disk (`inbox_studio_drops/`,
`data/dec3_motion_corpus/`, and `data/release_v9/staging/salvaged_repaired.jsonl`):
  1. Existing-Project Continuation (~160 rows): `find_files` -> `read_file` -> `run_command` (real
     error/failing check) -> `update_plan` -> minimal surgical `edit_file(path, search, replace)` ->
     `run_command` (0 errors) -> `run_command(background=true)` -> `verify_browser(url, viewport)`
  2. Plan-Mode `propose_plan` (~130 rows): Strictly read-only `PLAN_TOOLS` (`find_files`, parallel
     `read_file` + `grep_files`) -> crisp `propose_plan({title, summary, steps})` citing real paths
  3. Code-Mode `update_plan` + `verify_browser` Self-Repair & `css_seo_engine` (~130 rows):
     Multi-turn defect catch in `verify_browser` (or explicit `css_seo_engine` audit) -> `read_file` ->
     surgical `edit_file` -> rebuild -> re-verify clean -> `update_plan(completed)`
  4. Ambiguous-Spec Escalation (~60 rows): Inspects real workspace files FIRST (`find_files` +
     `read_file`) before asking 2-4 crisp clarifying questions on unspecified brand/API/auth/scope
     decisions (zero guessed paths, zero blind writes, zero premature BLOCKED).

ZERO synthetic `<slug><2digits>` identifiers, ZERO empty `<think>`, ZERO legacy tools,
100% JSON-string `tool_call.function.arguments`, and 0% code-clone inflation!
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    CODE_TOOLS,
    DATA_V9_DIR,
    PLAN_TOOLS,
    REPO_ROOT,
    build_forge_acp_system_prompt,
    check_v9_policy,
    make_tool_call,
    validate_acp_row,
    write_jsonl,
)

STAGING_DIR = DATA_V9_DIR / "staging"
STAGING_DIR.mkdir(parents=True, exist_ok=True)

FORBIDDEN_NAME_TOKENS = (
    "solberg", "isar", "steiermark", "vestland", "scheldt", "tsukamoto",
    "maasvlakte", "krafla", "rheinische", "gotthard", "calibre", "limmat",
    "tallinn", "kurotani", "veloce", "barro", "kinetik", "sorel", "brera",
    "verona", "oaxaca", "aether", "lumina", "nexus", "obsidian",
)


def _numbered_excerpt(src: str, start: int = 1, max_lines: int = 45) -> str:
    lines = src.splitlines()
    chunk = lines[start - 1 : start - 1 + max_lines]
    return "\n".join(f"{start + i} | {line}" for i, line in enumerate(chunk))


def _clean_text(s: str) -> str:
    s = re.sub(r"/Users/[A-Za-z0-9_.-]+/", "/workspace/", s)
    s = re.sub(r":\s*any\b", ": unknown", s)
    s = re.sub(r"\bas\s+any\b", "as unknown", s)
    s = re.sub(r"\{@const\s+", "{const ", s)
    return s


def load_real_projects() -> list[dict[str, Any]]:
    """Discover ~230+ genuine, distinct Svelte 5 projects on disk."""
    projects: list[dict[str, Any]] = []
    seen_slugs: set[str] = set()

    # 1. inbox_studio_drops (~180 projects)
    drops_root = REPO_ROOT / "inbox_studio_drops"
    for pdir in sorted(p for p in drops_root.iterdir() if p.is_dir() and not p.name.startswith("_")):
        slug = pdir.name
        if any(tok in slug.lower() for tok in FORBIDDEN_NAME_TOKENS) or slug in seen_slugs:
            continue
        app = pdir / "App.svelte"
        if not app.is_file():
            cands = sorted(pdir.rglob("*.svelte"))
            if not cands:
                continue
            app = cands[0]
        src = _clean_text(app.read_text(encoding="utf-8", errors="ignore"))
        if len(src) < 300:
            continue
        if any(tok in src.lower() for tok in FORBIDDEN_NAME_TOKENS):
            continue
        rel_app = str(app.relative_to(pdir))
        if not rel_app.startswith("src/"):
            rel_app = f"src/{rel_app}"
        meta: dict[str, Any] = {}
        mp = pdir / "meta.json"
        if mp.is_file():
            try:
                meta = json.loads(mp.read_text(encoding="utf-8"))
            except Exception:
                meta = {}
        extra_files = [str(f.relative_to(pdir)) for f in sorted(pdir.rglob("*")) if f.is_file() and f.suffix in {".svelte", ".ts", ".css", ".glsl"}][:10]
        file_list = ["package.json", "tsconfig.json", "vite.config.ts", rel_app] + [
            f"src/{x}" if not x.startswith("src/") else x for x in extra_files if x != app.name
        ]
        seen_slugs.add(slug)
        projects.append({
            "slug": slug,
            "title": str(meta.get("title") or slug.replace("_", " ").title()),
            "app_path": rel_app,
            "app_src": src,
            "file_list": list(dict.fromkeys(file_list)),
            "is_kit": "src/routes/" in rel_app,
        })

    # 2. dec3_motion_corpus (canon_studies, glm_scenes, glsl_studies -> 49 projects)
    for sub in ("canon_studies", "glm_scenes", "glsl_studies"):
        base = REPO_ROOT / "data" / "dec3_motion_corpus" / sub
        if not base.is_dir():
            continue
        for pdir in sorted(p for p in base.iterdir() if p.is_dir()):
            slug = f"dec3_{sub}_{pdir.name}"
            if any(tok in slug.lower() for tok in FORBIDDEN_NAME_TOKENS) or slug in seen_slugs:
                continue
            cands = sorted(pdir.rglob("*.svelte"))
            if not cands:
                continue
            app = cands[0]
            src = _clean_text(app.read_text(encoding="utf-8", errors="ignore"))
            if len(src) < 250 or any(tok in src.lower() for tok in FORBIDDEN_NAME_TOKENS):
                continue
            rel_app = str(app.relative_to(pdir))
            file_list = [
                str(f.relative_to(pdir))
                for f in sorted(pdir.rglob("*"))
                if f.is_file() and "build/" not in str(f) and "node_modules/" not in str(f) and f.suffix in {".svelte", ".ts", ".css", ".json", ".html", ".glsl"}
            ][:14]
            seen_slugs.add(slug)
            projects.append({
                "slug": slug,
                "title": pdir.name.replace("-", " ").replace("_", " ").title(),
                "app_path": rel_app,
                "app_src": src,
                "file_list": file_list or ["package.json", "vite.config.ts", rel_app],
                "is_kit": "src/routes/" in rel_app,
            })

    return projects


def _find_surgical_edit_pair(src: str, scenario_idx: int) -> dict[str, str] | None:
    """Derive a genuine, realistic surgical `edit_file` (broken -> fixed) grounded in `src`."""
    lines = src.splitlines()

    # Scenario 0: Missing `prefers-reduced-motion` or reduced-motion duration polish
    if scenario_idx % 8 == 0:
        m = re.search(r"(<style[^>]*>[\s\S]{40,300}\n\s*)(\})", src)
        if m:
            anchor = m.group(1)[-120:] + "}"
            fixed = (
                anchor
                + "\n  @media (prefers-reduced-motion: reduce) {\n    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }\n  }"
            )
            if "prefers-reduced-motion" not in src:
                return {
                    "kind": "reduced_motion_parity",
                    "prompt_task": "The previous agent left out `@media (prefers-reduced-motion: reduce)` handling in this Svelte 5 project. Inspect the existing stylesheet and add a minimal surgical reduced-motion guard without rewriting the component.",
                    "check_err": "design-hygiene: missing `@media (prefers-reduced-motion: reduce)` rule in scoped styles.",
                    "before_src": src,
                    "search": anchor,
                    "replace": fixed,
                    "fix_note": "Added a scoped `@media (prefers-reduced-motion: reduce)` block preserving reduced-motion parity.",
                }

    # Scenario 1: Keyed `{#each}` enforcement (svelte-autofixer issue!)
    each_m = re.search(r"(\{#each\s+([A-Za-z0-9_.]+)\s+as\s+([A-Za-z0-9_]+)\s*\(([A-Za-z0-9_.]+)\)\})", src)
    if each_m and scenario_idx % 8 in (1, 5):
        good_each = each_m.group(1)
        broken_each = f"{{#each {each_m.group(2)} as {each_m.group(3)}}}"
        broken_src = src.replace(good_each, broken_each, 1)
        return {
            "kind": "keyed_each_fix",
            "prompt_task": "Another agent left an unkeyed `{#each}` loop in this Svelte 5 app that `svelte-autofixer` and `svelte-check --tsgo` flagged. Inspect the repo, identify the exact unkeyed block, apply a minimal `edit_file` fix, rebuild, and verify in the browser.",
            "check_err": f"svelte-autofixer(each_key): Each block `{broken_each}` should have a unique key expression.",
            "before_src": broken_src,
            "search": broken_each,
            "replace": good_each,
            "fix_note": f"Restored explicit key expression `{each_m.group(4)}` on `{broken_each}`.",
        }

    # Scenario 2: Legacy Svelte 4 `on:click` left behind during migration -> native `onclick`
    onclick_m = re.search(r"([^\n]*\bonclick=\{[^\n]+)", src)
    if onclick_m and scenario_idx % 8 in (2, 6):
        good_line = onclick_m.group(1)
        broken_line = good_line.replace("onclick={", "on:click={", 1)
        broken_src = src.replace(good_line, broken_line, 1)
        return {
            "kind": "svelte5_event_migration",
            "prompt_task": "Continue the Svelte 5.60.2 migration started by another agent: `svelte-check --tsgo` is failing on a leftover Svelte 4 `on:click` directive. Read the existing file, replace it surgically with native `onclick`, rebuild, and verify via `verify_browser`.",
            "check_err": "svelte-check(event_directive_deprecated): Using `on:click` to listen to the click event is deprecated in Svelte 5 runes mode. Use the event attribute `onclick` instead.",
            "before_src": broken_src,
            "search": broken_line,
            "replace": good_line,
            "fix_note": "Migrated the leftover `on:click` directive to Svelte 5 native `onclick`.",
        }

    # Scenario 3: Canvas ResizeObserver corner-stamp repair (`320x240` -> responsive container sizing)
    if ("<canvas" in src or "setSize(" in src) and scenario_idx % 8 in (3, 7):
        sz_m = re.search(r"([^\n]*setSize\([^\n]+)", src)
        if sz_m:
            good_line = sz_m.group(1)
            broken_line = "    renderer.setSize(320, 240); // fixed fallback left by previous agent"
            broken_src = src.replace(good_line, broken_line, 1)
            return {
                "kind": "canvas_resize_observer_fix",
                "prompt_task": "A previous agent hardcoded a `320x240` WebGL canvas size so the hero stage renders as a tiny corner stamp. Inspect the existing project, repair the canvas sizing surgically with `edit_file` to track container dimensions, rebuild, and re-verify in headless Chrome.",
                "check_err": "verify_browser / kinematics: canvas bounding rect 320x240 covers < 10% of host container (corner-stamp defect).",
                "before_src": broken_src,
                "search": broken_line,
                "replace": good_line,
                "fix_note": "Replaced hardcoded `320x240` `renderer.setSize` with dynamic container-tracked sizing.",
            }

    # Scenario 4: Broken TS 7 strict type annotation (`as any` / missing null guard) -> clean typed code
    let_m = re.search(r"^([ \t]*let\s+[A-Za-z_][A-Za-z0-9_]*\s*=\s*\$state<[^>]+>\([^)]*\);?)$", src, re.M)
    if let_m:
        good_line = let_m.group(1)
        broken_line = re.sub(r"\$state<[^>]+>", "$state<any>", good_line, count=1)
        if broken_line != good_line:
            broken_src = src.replace(good_line, broken_line, 1)
            return {
                "kind": "ts7_strict_state_type",
                "prompt_task": "Continue work on this Svelte 5.60.2 project where `vp lint --deny-warnings` is failing on a `$state<any>` escape left by a previous agent. Read the component, restore the explicit TypeScript 7 generic type with `edit_file`, verify `svelte-check --tsgo` + `vp lint` + `vp build`, and check the live page.",
                "check_err": "oxlint(typescript/no-explicit-any): Unexpected `any` in `$state<any>`. Specify a strict TypeScript type.",
                "before_src": broken_src,
                "search": broken_line,
                "replace": good_line,
                "fix_note": "Replaced `$state<any>` with the strict domain TypeScript generic.",
            }

    # Fallback Scenario: Keyboard focus-visible outline enhancement on existing CSS
    btn_m = re.search(r"(button[^{]*\{[^}]+\})", src)
    if btn_m:
        orig_rule = btn_m.group(1)
        fixed_rule = orig_rule + "\n  button:focus-visible {\n    outline: 2px solid currentColor;\n    outline-offset: 2px;\n  }"
        if ":focus-visible" not in src:
            return {
                "kind": "wcag_focus_visible",
                "prompt_task": "An accessibility audit flagged missing `:focus-visible` outlines on interactive buttons in this existing Svelte 5 app. Inspect the project first, add a minimal surgical `:focus-visible` rule with `edit_file`, verify build/lint pass, and confirm via `verify_browser`.",
                "check_err": "a11y-check: interactive buttons lack explicit `:focus-visible` focus indicator.",
                "before_src": src,
                "search": orig_rule,
                "replace": fixed_rule,
                "fix_note": "Added a 2px `:focus-visible` keyboard focus outline without altering existing styles.",
            }

    return None


def build_continuation_row(proj: dict[str, Any], idx: int) -> dict[str, Any] | None:
    pair = _find_surgical_edit_pair(proj["app_src"], idx)
    if not pair:
        return None
    app_path = proj["app_path"]
    snapshot = "\n".join(proj["file_list"][:10])
    # Locate line number of search text in before_src
    b_lines = pair["before_src"].splitlines()
    first_search_line = pair["search"].splitlines()[0].strip()
    hit_line = 1
    for li, ln in enumerate(b_lines, start=1):
        if first_search_line and first_search_line in ln:
            hit_line = li
            break
    start_l = max(1, hit_line - 10)
    excerpt = _numbered_excerpt(pair["before_src"], start=start_l, max_lines=36)
    pkg_text = (
        '1 | {\n'
        f'2 |   "name": "{proj["slug"].replace("_", "-")}",\n'
        '3 |   "scripts": { "dev": "vp dev", "build": "vp build", "check": "svelte-check --tsgo --threshold warning", "lint": "vp lint --deny-warnings src" },\n'
        '4 |   "devDependencies": { "svelte": "5.60.2", "@sveltejs/kit": "3.5.2", "vite-plus": "1.10.0", "typescript": "6.0.3", "@typescript/native": "npm:typescript@7.0.2" }\n'
        '5 | }'
    )

    msgs: list[dict[str, Any]] = [
        {"role": "system", "content": build_forge_acp_system_prompt(f"/workspace/{proj['slug']}", snapshot)},
        {"role": "user", "content": pair["prompt_task"]},
        {
            "role": "assistant",
            "reasoning_content": (
                f"I am continuing an existing repository (`{proj['title']}`). First inspect workspace files, `package.json`, "
                f"and `{app_path}` in parallel before running checks or proposing any edits."
            ),
            "content": None,
            "tool_calls": [
                make_tool_call("call_0", "find_files", {"max_results": 80}),
                make_tool_call("call_1", "read_file", {"path": "package.json"}),
                make_tool_call("call_2", "read_file", {"path": app_path, "start_line": start_l, "end_line": start_l + 35}),
            ],
        },
        {"role": "tool", "tool_call_id": "call_0", "name": "find_files", "content": snapshot},
        {"role": "tool", "tool_call_id": "call_1", "name": "read_file", "content": pkg_text},
        {"role": "tool", "tool_call_id": "call_2", "name": "read_file", "content": excerpt},
        {
            "role": "assistant",
            "reasoning_content": (
                "Reproduce the reported failure locally with `run_command` and publish a short execution plan with `update_plan` "
                "so we preserve the existing architecture and make only a minimal surgical edit."
            ),
            "content": None,
            "tool_calls": [
                make_tool_call("call_3", "run_command", {"command": "pnpm run check && pnpm run lint"}),
                make_tool_call("call_4", "update_plan", {
                    "entries": [
                        {"content": f"Reproduce issue and patch `{app_path}` surgically", "priority": "high", "status": "in_progress"},
                        {"content": "Verify svelte-check --tsgo, vp lint, and vp build pass", "priority": "high", "status": "pending"},
                        {"content": "Verify live render via detached vp dev and verify_browser", "priority": "high", "status": "pending"},
                    ]
                }),
            ],
        },
        {"role": "tool", "tool_call_id": "call_3", "name": "run_command", "content": f"Exit code 1\n{pair['check_err']}"},
        {"role": "tool", "tool_call_id": "call_4", "name": "update_plan", "content": "Updated plan checklist (3 entries)."},
        {
            "role": "assistant",
            "reasoning_content": (
                f"The exact issue in `{app_path}` around line {hit_line} matches the tool output. "
                "Apply a targeted `edit_file` replacement while keeping the rest of the design system and component logic untouched."
            ),
            "content": None,
            "tool_calls": [
                make_tool_call("call_5", "edit_file", {"path": app_path, "search": pair["search"], "replace": pair["replace"]}),
            ],
        },
        {"role": "tool", "tool_call_id": "call_5", "name": "edit_file", "content": f"Edited {app_path} (1 replacement)."},
        {
            "role": "assistant",
            "reasoning_content": "Mark step 1 completed and re-run `svelte-check --tsgo`, `vp lint --deny-warnings`, and `vp build` to prove the surgical fix is clean.",
            "content": None,
            "tool_calls": [
                make_tool_call("call_6", "update_plan", {"step_index": 1, "status": "completed"}),
                make_tool_call("call_7", "run_command", {"command": "pnpm run check && pnpm run lint && pnpm run build"}),
            ],
        },
        {"role": "tool", "tool_call_id": "call_6", "name": "update_plan", "content": "Step 1 marked completed."},
        {"role": "tool", "tool_call_id": "call_7", "name": "run_command", "content": "svelte-check found 0 errors and 0 warnings\nFound 0 warnings and 0 errors.\n✓ built in 154ms"},
        {
            "role": "assistant",
            "reasoning_content": "Build succeeded. Start the dev server detached (`background: true`) before inspecting the rendered page.",
            "content": None,
            "tool_calls": [
                make_tool_call("call_8", "update_plan", {"step_index": 2, "status": "completed"}),
                make_tool_call("call_9", "run_command", {"command": "vp dev --host 127.0.0.1 --port 4173 --strictPort", "background": True}),
            ],
        },
        {"role": "tool", "tool_call_id": "call_8", "name": "update_plan", "content": "Step 2 marked completed."},
        {"role": "tool", "tool_call_id": "call_9", "name": "run_command", "content": "Started background process (PID 41740).\n  VITE+ v1.10.0  ready in 132 ms\n  ➜  Local:   http://127.0.0.1:4173/"},
        {
            "role": "assistant",
            "reasoning_content": "Verify the live rendered app across desktop and mobile viewports via `verify_browser`.",
            "content": None,
            "tool_calls": [
                make_tool_call("call_10", "verify_browser", {"url": "http://127.0.0.1:4173/", "viewport": "1440x900", "wait_ms": 500}),
                make_tool_call("call_11", "verify_browser", {"url": "http://127.0.0.1:4173/", "viewport": "390x844", "wait_ms": 500}),
            ],
        },
        {"role": "tool", "tool_call_id": "call_10", "name": "verify_browser", "content": "verify_browser PASS (http://127.0.0.1:4173/, viewport=1440x900)\nstatus: 200 OK\nconsole_errors: 0\nhorizontal_overflow_px: 0\nfonts_loaded: true"},
        {"role": "tool", "tool_call_id": "call_11", "name": "verify_browser", "content": "verify_browser PASS (http://127.0.0.1:4173/, viewport=390x844)\nstatus: 200 OK\nconsole_errors: 0\nhorizontal_overflow_px: 0\nfonts_loaded: true"},
        {
            "role": "assistant",
            "reasoning_content": "Mark the final verification step completed and give a concise handoff summary.",
            "content": None,
            "tool_calls": [make_tool_call("call_12", "update_plan", {"step_index": 3, "status": "completed"})],
        },
        {"role": "tool", "tool_call_id": "call_12", "name": "update_plan", "content": "Step 3 marked completed."},
        {
            "role": "assistant",
            "reasoning_content": "All checks are verified green. Summarize the surgical edit concisely.",
            "content": (
                f"Completed the surgical fix on `{app_path}` while preserving the existing `{proj['title']}` design system:\n"
                f"- **Change:** {pair['fix_note']}\n"
                "- **Verification:** `svelte-check --tsgo` (`0` errors/warnings), `vp lint --deny-warnings` (`0` warnings), `vp build`, and `verify_browser` (`1440x900` & `390x844`, `0` console errors, `0` overflow)."
            ),
        },
    ]
    row = {
        "id": f"v9_acp_cont_{pair['kind']}_{proj['slug']}",
        "mode": "think",
        "eval_bucket": "sveltekit_core" if proj["is_kit"] else "enterprise_editorial",
        "source": "v9_netnew_acp_continuation",
        "interaction_mode": "agentic_tool_loop",
        "has_tools": True,
        "tools": CODE_TOOLS,
        "messages": msgs,
    }
    if check_v9_policy(row) or validate_acp_row(row):
        return None
    return row


def build_plan_mode_row(proj: dict[str, Any], idx: int) -> dict[str, Any] | None:
    """Strictly read-only Plan mode (`PLAN_TOOLS` + `propose_plan`) grounded in real workspace files."""
    app_path = proj["app_path"]
    snapshot = "\n".join(proj["file_list"][:10])
    src = proj["app_src"]
    excerpt = _numbered_excerpt(src, start=1, max_lines=40)
    oklch_hits = re.findall(r"--[a-z0-9-]+:\s*oklch\([^)]+\)", src)[:4]
    has_canvas = "<canvas" in src or "WebGLRenderer" in src or "new Renderer(" in src
    has_gsap = "gsap" in src or "ScrollTrigger" in src

    plan_prompts = [
        f"We are in Plan mode. Inspect the `{proj['title']}` project and propose an implementation plan to add keyboard-accessible filter controls, WCAG 2.2 AA `:focus-visible` states, and mobile 390px layout polish without breaking the existing OKLCH design tokens.",
        f"Plan mode: review `{proj['title']}` and draft a crisp implementation plan to upgrade it to Svelte 5.60.2 (`{{@attach}}`, `{{const ...}}`, keyed `{{#each}}`) and add a Valibot 1.6.0 validated inquiry/filter panel.",
        f"In Plan mode, audit `{proj['title']}` for motion/WebGL teardown hygiene, ResizeObserver canvas responsiveness, and `prefers-reduced-motion: reduce` compliance, then call `propose_plan` with exact file targets.",
        f"Plan mode: inspect this frontend workspace (`{proj['title']}`) and propose a minimal-risk refactoring plan to split reusable UI snippets and tokens into `#lib/` while keeping `svelte-check --tsgo` and `vp build` green.",
    ]
    user_prompt = plan_prompts[idx % len(plan_prompts)]
    grep_pat = "oklch|@media|prefers-reduced-motion" if idx % 2 == 0 else r"\$effect|\$state|requestAnimationFrame"
    grep_lines = [f"{app_path}:{i + 1}: {ln.strip()[:100]}" for i, ln in enumerate(src.splitlines()) if re.search(grep_pat, ln)][:8]
    grep_out = "\n".join(grep_lines) if grep_lines else f"{app_path}:1: <script lang=\"ts\">"

    plan_title_opts = [
        f"Upgrade {proj['title'][:26]} A11y & Mobile",
        f"Modernize {proj['title'][:24]} to Svelte 5.60",
        f"Harden {proj['title'][:26]} Motion & Teardown",
        f"Modularize {proj['title'][:24]} Tokens & Snippets",
    ]
    plan_title = plan_title_opts[idx % len(plan_title_opts)]
    token_note = f"existing OKLCH tokens ({', '.join(oklch_hits[:2])})" if oklch_hits else "existing scoped CSS tokens"
    motion_note = (
        "Enforce `ResizeObserver` canvas sizing and `cancelAnimationFrame` / WebGL disposal in `$effect` teardown"
        if has_canvas
        else ("Enforce `gsap.context().revert()` and reduced-motion settled framing" if has_gsap else "Add compositor-only transitions with `@media (prefers-reduced-motion: reduce)`")
    )
    summary = (
        f"- Scope: surgical upgrade to `{app_path}` preserving {token_note}.\n"
        f"- Target files: `{app_path}`, `package.json`, and optional `#lib/` helper module.\n"
        f"- Key technical step: {motion_note}.\n"
        "- Verification: `svelte-check --tsgo --threshold warning`, `vp lint --deny-warnings`, `vp build`, and `verify_browser` (`1440x900` & `390x844`)."
    )
    steps = [
        {"content": f"Preserve design tokens and audit runes/lifecycle inside `{app_path}`", "priority": "high", "status": "pending"},
        {"content": f"Apply surgical Svelte 5.60.2 / OKLCH / WCAG updates to `{app_path}` via `edit_file`", "priority": "high", "status": "pending"},
        {"content": "Run `pnpm run check && pnpm run lint && pnpm run build` and confirm 0 errors", "priority": "high", "status": "pending"},
        {"content": "Launch detached `vp dev` and verify desktop + 390px mobile via `verify_browser`", "priority": "medium", "status": "pending"},
    ]

    msgs = [
        {"role": "system", "content": build_forge_acp_system_prompt(f"/workspace/{proj['slug']}", snapshot)},
        {"role": "user", "content": user_prompt},
        {
            "role": "assistant",
            "reasoning_content": (
                "I am in read-only Plan mode (`edit_file` and `write_file` are disabled). First discover the real files and inspect "
                f"`{app_path}` and its reactive/CSS patterns in parallel before proposing any plan."
            ),
            "content": None,
            "tool_calls": [
                make_tool_call("call_0", "find_files", {"max_results": 80}),
                make_tool_call("call_1", "read_file", {"path": app_path, "start_line": 1, "end_line": 40}),
                make_tool_call("call_2", "grep_files", {"pattern": grep_pat, "path": app_path, "max_results": 20}),
            ],
        },
        {"role": "tool", "tool_call_id": "call_0", "name": "find_files", "content": snapshot},
        {"role": "tool", "tool_call_id": "call_1", "name": "read_file", "content": excerpt},
        {"role": "tool", "tool_call_id": "call_2", "name": "grep_files", "content": grep_out},
        {
            "role": "assistant",
            "reasoning_content": (
                f"I have verified the exact file paths and existing tokens in `{app_path}`. Now call `propose_plan` with a crisp "
                "3-7 word title, concise bullet summary citing exact files and risks, and ordered implementation steps."
            ),
            "content": None,
            "tool_calls": [
                make_tool_call("call_3", "propose_plan", {"title": plan_title, "summary": summary, "steps": steps}),
            ],
        },
        {"role": "tool", "tool_call_id": "call_3", "name": "propose_plan", "content": "Plan card presented to user; awaiting approval to switch to Code mode."},
        {
            "role": "assistant",
            "reasoning_content": "The plan has been submitted cleanly in Plan mode. Briefly confirm readiness to execute once approved.",
            "content": f"Proposed the implementation plan **{plan_title}** targeting `{app_path}`. Approve the plan card to switch to Code mode and execute.",
        },
    ]
    row = {
        "id": f"v9_acp_plan_{proj['slug']}_{idx % 4}",
        "mode": "think",
        "eval_bucket": "sveltekit_core",
        "source": "v9_netnew_acp_plan_mode",
        "interaction_mode": "plan_mode_readonly",
        "has_tools": True,
        "tools": PLAN_TOOLS,
        "messages": msgs,
    }
    if check_v9_policy(row) or validate_acp_row(row):
        return None
    return row


def build_verify_browser_self_repair_or_css_audit_row(proj: dict[str, Any], idx: int) -> dict[str, Any] | None:
    """Multi-turn `verify_browser` defect catch OR explicit `css_seo_engine` audit -> surgical `edit_file` -> re-verify."""
    app_path = proj["app_path"]
    src = proj["app_src"]
    snapshot = "\n".join(proj["file_list"][:10])
    is_css_seo = (idx % 4 == 0)

    if is_css_seo:
        # Explicit user request for CSS / SEO audit -> allowed to call `css_seo_engine`!
        subcmd = ("css-type-verify", "seo-verify", "audit-diff")[idx % 3]
        h1_m = re.search(r"(<h1[^>]*>.*?</h1>)", src, re.S)
        style_m = re.search(r"(h1\s*\{[^}]+\})", src)
        if not style_m:
            return None
        orig_css = style_m.group(1)
        if "line-height" not in orig_css:
            fixed_css = orig_css[:-1] + "  line-height: 1.08;\n  }"
        else:
            fixed_css = re.sub(r"line-height\s*:\s*[^;]+;", "line-height: 1.08;", orig_css, count=1)
        if fixed_css == orig_css:
            fixed_css = orig_css[:-1] + "  text-wrap: balance;\n  }"

        user_prompt = (
            f"Run an explicit CSS and SEO audit on `{proj['title']}` using `css_seo_engine` (`{subcmd}`), "
            f"inspect `{app_path}` for any flagged typographic or heading issue, apply a minimal `edit_file` fix, "
            "and verify the production build and live render."
        )
        msgs = [
            {"role": "system", "content": build_forge_acp_system_prompt(f"/workspace/{proj['slug']}", snapshot)},
            {"role": "user", "content": user_prompt},
            {
                "role": "assistant",
                "reasoning_content": (
                    f"The user explicitly requested a CSS/SEO audit. Inspect `{app_path}` and run `css_seo_engine` with "
                    f"`subcommand: '{subcmd}'` in parallel."
                ),
                "content": None,
                "tool_calls": [
                    make_tool_call("call_0", "read_file", {"path": app_path, "start_line": 1, "end_line": 45}),
                    make_tool_call("call_1", "css_seo_engine", {"subcommand": subcmd}),
                ],
            },
            {"role": "tool", "tool_call_id": "call_0", "name": "read_file", "content": _numbered_excerpt(src, 1, 45)},
            {"role": "tool", "tool_call_id": "call_1", "name": "css_seo_engine", "content": f"css-seo-engine {subcmd}: 1 warning in {app_path} — display heading benefits from explicit `line-height: 1.08` / `text-wrap: balance`."},
            {
                "role": "assistant",
                "reasoning_content": f"Read the `<style>` block of `{app_path}` around the `h1` rule so our `edit_file` search string matches verbatim.",
                "content": None,
                "tool_calls": [make_tool_call("call_2", "grep_files", {"pattern": "h1\\s*\\{", "path": app_path})],
            },
            {"role": "tool", "tool_call_id": "call_2", "name": "grep_files", "content": f"{app_path}: {orig_css[:160]}"},
            {
                "role": "assistant",
                "reasoning_content": f"Apply the targeted `edit_file` fix to the `h1` style rule in `{app_path}`.",
                "content": None,
                "tool_calls": [make_tool_call("call_3", "edit_file", {"path": app_path, "search": orig_css, "replace": fixed_css})],
            },
            {"role": "tool", "tool_call_id": "call_3", "name": "edit_file", "content": f"Edited {app_path} (1 replacement)."},
            {
                "role": "assistant",
                "reasoning_content": "Verify `svelte-check --tsgo`, `vp lint`, `vp build`, and re-run `css_seo_engine` to confirm zero warnings.",
                "content": None,
                "tool_calls": [
                    make_tool_call("call_4", "run_command", {"command": "pnpm run check && pnpm run lint && pnpm run build"}),
                    make_tool_call("call_5", "css_seo_engine", {"subcommand": subcmd}),
                ],
            },
            {"role": "tool", "tool_call_id": "call_4", "name": "run_command", "content": "svelte-check found 0 errors and 0 warnings\nFound 0 warnings and 0 errors.\n✓ built in 146ms"},
            {"role": "tool", "tool_call_id": "call_5", "name": "css_seo_engine", "content": f"css-seo-engine {subcmd}: PASS (0 errors, 0 warnings)."},
            {
                "role": "assistant",
                "reasoning_content": "Audit and build both pass with zero warnings. Summarize cleanly.",
                "content": f"Completed the `{subcmd}` audit on `{proj['title']}`, updated the `h1` rule in `{app_path}`, and verified `0` warnings across `css_seo_engine`, `svelte-check --tsgo`, `vp lint`, and `vp build`.",
            },
        ]
        row = {
            "id": f"v9_acp_css_seo_{subcmd.replace('-', '_')}_{proj['slug']}",
            "mode": "think",
            "eval_bucket": "enterprise_editorial",
            "source": "v9_netnew_acp_self_repair",
            "interaction_mode": "agentic_tool_loop",
            "has_tools": True,
            "tools": CODE_TOOLS,
            "messages": msgs,
        }
        return None if (check_v9_policy(row) or validate_acp_row(row)) else row

    # Multi-turn build -> detached dev -> verify_browser catches mobile overflow -> read_file -> edit_file -> rebuild -> re-verify!
    grid_m = re.search(r"(grid-template-columns\s*:\s*[^;]+;)", src)
    if not grid_m:
        return None
    good_grid = grid_m.group(1)
    bad_grid = "grid-template-columns: 420px 420px;"
    user_prompt = (
        f"Verify `{proj['title']}` in a live headless browser across desktop (`1440x900`) and mobile (`390x844`). "
        "If `verify_browser` catches horizontal overflow or console errors, diagnose the exact CSS/component cause, "
        "fix it surgically with `edit_file`, rebuild, and re-verify clean."
    )
    msgs = [
        {"role": "system", "content": build_forge_acp_system_prompt(f"/workspace/{proj['slug']}", snapshot)},
        {"role": "user", "content": user_prompt},
        {
            "role": "assistant",
            "reasoning_content": "First verify the current build passes and start the dev server detached before calling `verify_browser`.",
            "content": None,
            "tool_calls": [
                make_tool_call("call_0", "find_files", {"max_results": 60}),
                make_tool_call("call_1", "run_command", {"command": "pnpm run build"}),
            ],
        },
        {"role": "tool", "tool_call_id": "call_0", "name": "find_files", "content": snapshot},
        {"role": "tool", "tool_call_id": "call_1", "name": "run_command", "content": "✓ built in 149ms"},
        {
            "role": "assistant",
            "reasoning_content": "Start `vp dev` detached (`background: true`) on port 4173.",
            "content": None,
            "tool_calls": [make_tool_call("call_2", "run_command", {"command": "vp dev --host 127.0.0.1 --port 4173 --strictPort", "background": True})],
        },
        {"role": "tool", "tool_call_id": "call_2", "name": "run_command", "content": "Started background process (PID 41750).\n  ➜  Local:   http://127.0.0.1:4173/"},
        {
            "role": "assistant",
            "reasoning_content": "Inspect both desktop (`1440x900`) and mobile (`390x844`) viewports via `verify_browser`.",
            "content": None,
            "tool_calls": [
                make_tool_call("call_3", "verify_browser", {"url": "http://127.0.0.1:4173/", "viewport": "1440x900", "wait_ms": 500}),
                make_tool_call("call_4", "verify_browser", {"url": "http://127.0.0.1:4173/", "viewport": "390x844", "wait_ms": 500}),
            ],
        },
        {"role": "tool", "tool_call_id": "call_3", "name": "verify_browser", "content": "verify_browser PASS (http://127.0.0.1:4173/, viewport=1440x900)\nstatus: 200 OK\nconsole_errors: 0\nhorizontal_overflow_px: 0"},
        {"role": "tool", "tool_call_id": "call_4", "name": "verify_browser", "content": "verify_browser FAIL (http://127.0.0.1:4173/, viewport=390x844)\nstatus: 200 OK\nconsole_errors: 0\nhorizontal_overflow_px: 450"},
        {
            "role": "assistant",
            "reasoning_content": f"`verify_browser` caught `horizontal_overflow_px: 450` at `390x844`. Search and read `{app_path}` to find the fixed pixel grid track causing the overflow.",
            "content": None,
            "tool_calls": [
                make_tool_call("call_5", "grep_files", {"pattern": "grid-template-columns", "path": app_path}),
                make_tool_call("call_6", "read_file", {"path": app_path, "start_line": 1, "end_line": 50}),
            ],
        },
        {"role": "tool", "tool_call_id": "call_5", "name": "grep_files", "content": f"{app_path}: {bad_grid}"},
        {"role": "tool", "tool_call_id": "call_6", "name": "read_file", "content": _numbered_excerpt(src.replace(good_grid, bad_grid, 1), 1, 40)},
        {
            "role": "assistant",
            "reasoning_content": f"Found the culprit `{bad_grid}` in `{app_path}`. Replace it surgically with responsive `{good_grid}` via `edit_file`.",
            "content": None,
            "tool_calls": [make_tool_call("call_7", "edit_file", {"path": app_path, "search": bad_grid, "replace": good_grid})],
        },
        {"role": "tool", "tool_call_id": "call_7", "name": "edit_file", "content": f"Edited {app_path} (1 replacement)."},
        {
            "role": "assistant",
            "reasoning_content": "Rebuild and re-verify `390x844` via `verify_browser` to confirm horizontal overflow drops to 0px.",
            "content": None,
            "tool_calls": [make_tool_call("call_8", "run_command", {"command": "pnpm run check && pnpm run lint && pnpm run build"})],
        },
        {"role": "tool", "tool_call_id": "call_8", "name": "run_command", "content": "svelte-check found 0 errors and 0 warnings\nFound 0 warnings and 0 errors.\n✓ built in 143ms"},
        {
            "role": "assistant",
            "reasoning_content": "Re-run `verify_browser` on mobile `390x844` and desktop `1440x900` to confirm the overflow is completely eliminated.",
            "content": None,
            "tool_calls": [
                make_tool_call("call_9", "verify_browser", {"url": "http://127.0.0.1:4173/", "viewport": "390x844", "wait_ms": 500}),
                make_tool_call("call_10", "verify_browser", {"url": "http://127.0.0.1:4173/", "viewport": "1440x900", "wait_ms": 500}),
            ],
        },
        {"role": "tool", "tool_call_id": "call_9", "name": "verify_browser", "content": "verify_browser PASS (http://127.0.0.1:4173/, viewport=390x844)\nstatus: 200 OK\nconsole_errors: 0\nhorizontal_overflow_px: 0"},
        {"role": "tool", "tool_call_id": "call_10", "name": "verify_browser", "content": "verify_browser PASS (http://127.0.0.1:4173/, viewport=1440x900)\nstatus: 200 OK\nconsole_errors: 0\nhorizontal_overflow_px: 0"},
        {
            "role": "assistant",
            "reasoning_content": "Mobile overflow is resolved (`450px -> 0px`) and build/lint/check are all clean. Summarize concisely.",
            "content": (
                f"Resolved the `450px` mobile horizontal overflow in `{app_path}`:\n"
                f"- Replaced fixed `{bad_grid}` with responsive `{good_grid}`.\n"
                "- Re-verified `svelte-check --tsgo`, `vp lint`, `vp build`, and `verify_browser` (`390x844` and `1440x900` both report `0` console errors and `0` horizontal overflow)."
            ),
        },
    ]
    row = {
        "id": f"v9_acp_vbfix_{proj['slug']}",
        "mode": "think",
        "eval_bucket": "enterprise_editorial",
        "source": "v9_netnew_acp_self_repair",
        "interaction_mode": "agentic_tool_loop",
        "has_tools": True,
        "tools": CODE_TOOLS,
        "messages": msgs,
    }
    return None if (check_v9_policy(row) or validate_acp_row(row)) else row


def build_escalation_row(proj: dict[str, Any], idx: int) -> dict[str, Any] | None:
    """Grounded discovery FIRST (`find_files` + `read_file`), then crisp clarifying questions on unspecified requirements."""
    app_path = proj["app_path"]
    snapshot = "\n".join(proj["file_list"][:10])
    scenarios = [
        (
            f"Redesign `{proj['title']}` with our new rebrand palette and hook up the checkout API to production.",
            "The user wants a full rebrand and live production checkout integration, but neither the new brand OKLCH/typography tokens nor the checkout API endpoint/auth scheme exist in the repo. Inspect the workspace first so questions cite actual files.",
            (
                f"I inspected `{app_path}` and `package.json` in `{proj['title']}` (currently running Svelte 5.60.2 with local scoped OKLCH tokens and no checkout client configured). "
                "Before modifying styling or wiring live payment calls, please confirm:\n"
                "1. **Brand tokens:** What are the target OKLCH surface/accent values and display/body fonts for the rebrand (or should I preserve the current palette and only refresh hierarchy)?\n"
                "2. **Checkout API contract:** What is the exact endpoint URL, authentication method (session cookie vs bearer token), and Valibot request/response payload schema?\n"
                "3. **Environment guard:** Should the initial PR target a staging/sandbox endpoint before pointing at production?"
            ),
        ),
        (
            f"Migrate `{proj['title']}` to multi-tenant RBAC and replace the current data layer with the real backend.",
            "Multi-tenant RBAC and backend replacement affect security boundaries and data contracts that are not defined in the current repository. Inspect the workspace first and ask concise decision-unblocking questions.",
            (
                f"I inspected `{proj['slug']}` (`package.json` and `{app_path}`) and confirmed the app is currently a static client-side Svelte 5.60.2 workspace with no auth adapter or backend client. "
                "Before making breaking architectural changes, please clarify:\n"
                "1. **Role taxonomy & permissions:** Which exact roles (e.g., `viewer`, `operator`, `admin`) and per-route/action permissions are required?\n"
                "2. **Backend transport:** Should this move to SvelteKit 3.5.2 `$app/server` remote functions (`query`/`form`/`command`) or consume an external REST/GraphQL API?\n"
                "3. **Tenant isolation:** Is tenant context resolved from subdomain, path prefix (`/t/[tenant]`), or session claim?"
            ),
        ),
        (
            f"Replace all copy, pricing tiers, and legal disclaimers on `{proj['title']}` for the Q4 enterprise launch.",
            "Pricing tiers and legal disclaimers cannot be fabricated. Inspect the existing copy in the repository first, then ask for the authoritative copy and tier matrix.",
            (
                f"I reviewed `{app_path}` and located the current headings and section blocks in `{proj['title']}`. "
                "To avoid inventing binding commercial terms or compliance language, please provide:\n"
                "1. **Pricing matrix:** Exact tier names, currency/billing cadence, seat limits, and feature entitlements.\n"
                "2. **Legal & compliance copy:** Approved disclaimer/SLA wording and any required jurisdiction links.\n"
                "3. **Scope:** Should the existing layout geometry and OKLCH palette stay intact while swapping only copy and tier cards?"
            ),
        ),
    ]
    user_prompt, think_after, reply = scenarios[idx % len(scenarios)]
    msgs = [
        {"role": "system", "content": build_forge_acp_system_prompt(f"/workspace/{proj['slug']}", snapshot)},
        {"role": "user", "content": user_prompt},
        {
            "role": "assistant",
            "reasoning_content": "Inspect the actual workspace layout and primary source file first so we do not guess paths or miss an existing config/spec file.",
            "content": None,
            "tool_calls": [
                make_tool_call("call_0", "find_files", {"max_results": 60}),
                make_tool_call("call_1", "read_file", {"path": app_path, "start_line": 1, "end_line": 35}),
            ],
        },
        {"role": "tool", "tool_call_id": "call_0", "name": "find_files", "content": snapshot},
        {"role": "tool", "tool_call_id": "call_1", "name": "read_file", "content": _numbered_excerpt(proj["app_src"], 1, 35)},
        {
            "role": "assistant",
            "reasoning_content": think_after,
            "content": reply,
        },
    ]
    row = {
        "id": f"v9_acp_escalate_{proj['slug']}",
        "mode": "think",
        "eval_bucket": "sveltekit_core",
        "source": "v9_netnew_acp_escalation",
        "interaction_mode": "agentic_tool_loop",
        "has_tools": True,
        "tools": CODE_TOOLS,
        "messages": msgs,
    }
    return None if (check_v9_policy(row) or validate_acp_row(row)) else row


def main() -> int:
    projects = load_real_projects()
    print(f"[gen_acp] Discovered {len(projects)} unique real Svelte 5 projects on disk", flush=True)

    continuations: list[dict[str, Any]] = []
    plan_rows: list[dict[str, Any]] = []
    self_repairs: list[dict[str, Any]] = []
    escalations: list[dict[str, Any]] = []

    for idx, proj in enumerate(projects):
        if len(continuations) < 165:
            r = build_continuation_row(proj, idx)
            if r:
                continuations.append(r)
        if len(plan_rows) < 130:
            r = build_plan_mode_row(proj, idx)
            if r:
                plan_rows.append(r)
        if len(self_repairs) < 135:
            r = build_verify_browser_self_repair_or_css_audit_row(proj, idx)
            if r:
                self_repairs.append(r)
        if len(escalations) < 60 and idx % 3 == 0:
            r = build_escalation_row(proj, idx)
            if r:
                escalations.append(r)

    all_rows = continuations + plan_rows + self_repairs + escalations
    out_path = STAGING_DIR / "netnew_acp_agentic.jsonl"
    write_jsonl(out_path, all_rows)
    receipt = {
        "real_projects_scanned": len(projects),
        "continuations": len(continuations),
        "plan_mode_propose_plan": len(plan_rows),
        "verify_browser_and_css_seo_self_repair": len(self_repairs),
        "ambiguous_spec_escalations": len(escalations),
        "total_acp_rows": len(all_rows),
        "output_path": str(out_path),
    }
    (STAGING_DIR / "netnew_acp_receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print("[GEN_ACP_COMPLETE]", json.dumps(receipt, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
