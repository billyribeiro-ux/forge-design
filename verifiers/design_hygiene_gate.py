#!/usr/bin/env python3
"""World-parameterized anti-slop & stack hygiene gate for Forge-Design-27B.

Hardened against Wave 0 Hostile Audit (Attack 3):
  - Multi-token Tailwind utility clusters (flex, items-center, rounded-xl, bg-indigo-*, etc.)
  - Phantom `run_check` tool references
  - Standalone AI-slop brand names (`Obsidian`, `Aether`, `Lumina`, `Nexus`, etc.)
  - Both `px` AND `rem` border-radius enforcement + `-webkit-backdrop-filter` blur checks
  - Non-empty teardown verification (rejects dummy `return () => {}` cleanup stubs)
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
WORLDS_PATH = ROOT / "config" / "aesthetic_worlds_30.json"

GLOBAL_BAN_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    ("ban_tailwind_import", re.compile(r"""(?:@tailwind\b|['"]tailwindcss['"]|@import\s+['"]tailwindcss['"])""", re.I), "Tailwind CSS is banned; use Native Modern CSS"),
    ("ban_tailwind_slop_classes", re.compile(r"""\b(?:bg-slate-950|bg-zinc-950|bg-gradient-to-[trbl]{1,2}|rounded-3xl|backdrop-blur-(?:sm|md|lg|xl)|shadow-2xl|hover:scale-105)\b"""), "Tailwind utility slop classes are banned"),
    ("ban_lucide", re.compile(r"""(?:lucide-svelte|@lucide/svelte|lucide-react)""", re.I), "Lucide icon libraries are banned; author bespoke inline SVG"),
    ("ban_other_frameworks", re.compile(r"""from\s+['"](?:react|react-dom|vue|curtainsjs|theatre-js|@theatre/core)['"]""", re.I), "React, Vue, Curtains.js, and Theatre.js (AGPL) are banned"),
    ("ban_svelte4_export_let", re.compile(r"""\bexport\s+let\s+[a-zA-Z_$]"""), "Svelte 4 `export let` is banned; use Svelte 5 `$props()`"),
    ("ban_svelte4_reactive_label", re.compile(r"""^\s*\$:\s+""", re.M), "Svelte 4 `$:` is banned; use `$derived` or `$effect`"),
    ("ban_svelte4_on_directive", re.compile(r"""\bon:(?:click|input|submit|change|keydown|pointermove|pointerdown|wheel|resize|scroll)\b"""), "Svelte 4 `on:*` directives are banned; use `onclick`, `oninput`, etc."),
    ("ban_svelte4_slot", re.compile(r"""<slot\b|createEventDispatcher\b"""), "Svelte 4 `<slot>` / `createEventDispatcher` are banned; use snippets & callback props"),
    ("ban_legacy_dollar_lib", re.compile(r"""['"]\$lib/"""), "Legacy `$lib/` alias is banned; use `#lib/*`"),
    ("ban_legacy_sveltekit", re.compile(r"\$app/stores\b|\$app/environment\b|\$env/|\$service-worker\b|\binvalidateAll\b|\bpushState\s*\(|\breplaceState\s*\(|\{@const\b"), "Use Kit 3.7.1 & Svelte 5.64.0 module, navigation, and `{const}` APIs"),
    ("ban_legacy_vitest", re.compile(r"""from\s+['"]vitest['"]"""), "Import test helpers from `vite-plus/test`, not `vitest`"),
    ("ban_svelte_check", re.compile(r"""\bsvelte-check\b"""), "`svelte-check` is banned in Dec 2026 stack; use `vp check && pnpm exec tsc --noEmit`"),
    ("ban_plain_vite_import", re.compile(r"""from\s+['"]vite['"]"""), "Import Vite helpers from `vite-plus`, not `vite`"),
    ("ban_phantom_run_check", re.compile(r"""\brun_check\b"""), "Phantom `run_check` tool does not exist; use `diagnostics` or `run_command`"),
    ("ban_ts_escapes", re.compile(r"""(?::\s*any\b|\bas\s+any\b|\bas\s+unknown\s+as\b|@ts-ignore|@ts-nocheck|oxlint-disable|eslint-disable)"""), "TypeScript/linter escape hatches are banned"),
    ("ban_rust_leak", re.compile(r"""(?:\bfn\s+main\s*\(|\buse\s+axum::|#\[derive\()"""), "Rust code is banned in Forge-Design-27B (0% Rust)"),
    ("ban_host_path", re.compile(r"""/Users/[A-Za-z0-9_.-]+/"""), "Hardcoded host `/Users/...` paths are banned"),
    ("ban_slop_brands", re.compile(r"""\b(?:Aether(?:AI|Lab|UI)?|Lumina(?:AI|Lab)?|Nexus(?:AI|Lab|UI)?|Obsidian(?:\s+Atelier)?|Vanguard\s*AI|Synthetix|Elevate\s+your\s+workflow)\b""", re.I), "AI-slop placeholder brand names/copy are banned"),
    ("ban_neon_saas_gradient", re.compile(r"""(?:linear|radial|conic)-gradient\([^)]*(?:purple|violet|magenta|fuchsia|cyan|#a855f7|#ec4899|#06b6d4|#6366f1)""", re.I), "Generic purple/pink/cyan SaaS glow gradients are banned"),
]

CLASS_ATTR_RE = re.compile(r"""class\s*=\s*["']([^"']+)["']""")
TAILWIND_UTILITY_TOKEN_RE = re.compile(
    r"""^(?:flex|inline-flex|grid|inline-grid|items-(?:start|center|end|stretch)|justify-(?:start|center|end|between|around)|"""
    r"""rounded-(?:md|lg|xl|2xl|3xl|full)|"""
    r"""bg-(?:slate|zinc|gray|neutral|stone|indigo|purple|violet|fuchsia|pink|cyan|sky|blue|emerald|teal|rose|amber|red|green)-\d{2,3}(?:/\d+)?|"""
    r"""text-(?:slate|zinc|gray|neutral|indigo|purple|violet|cyan|blue|white|black)(?:-\d{2,3})?|"""
    r"""border-(?:slate|zinc|gray|indigo|purple|white)(?:-\d{2,3})?(?:/\d+)?|"""
    r"""grid-cols-\d+|col-span-\d+|space-[xy]-\d+|p[xytrbl]?-\d+|m[xytrbl]?-\d+|gap-\d+|w-full|h-full|min-h-screen|max-w-(?:sm|md|lg|xl|2xl|3xl|4xl|5xl|6xl|7xl)|font-(?:medium|semibold|bold|extrabold)|text-(?:xs|sm|base|lg|xl|2xl|3xl|4xl|5xl|6xl))$"""
)

MOTION_GPU_RE = re.compile(
    r"""(?:requestAnimationFrame|gsap\.|ScrollTrigger|new\s+Lenis|Tempus\.add|new\s+Renderer|new\s+THREE\.|WebGLRenderer|@threlte|PIXI\.|Application\(|new\s+Rive|RAPIER|@keyframes\b|animation\s*:)"""
)
ACTIVE_RESOURCE_RE = re.compile(
    r"""(?:requestAnimationFrame|gsap\.|new\s+Lenis|Tempus\.add|new\s+Renderer|WebGLRenderer|PIXI\.|new\s+Rive|RAPIER)"""
)
REAL_TEARDOWN_RE = re.compile(
    r"""(?:cancelAnimationFrame\s*\(|ctx\.revert\s*\(|\.revert\s*\(|\.kill\s*\(|\.dispose\s*\(|\.destroy\s*\(|\.remove\s*\(|\.free\s*\(|\.finalize\s*\(|loseContext\s*\(|Tempus\.pause\s*\(|unsubscribe\s*\(|\.disconnect\s*\(|\.close\s*\()"""
)
EMPTY_RETURN_CLEANUP_RE = re.compile(r"""return\s*\(\s*\)\s*=>\s*\{\s*(?://[^\n]*\n\s*|/\*[\s\S]*?\*/\s*)*\}""")


def _load_worlds() -> dict[str, dict[str, Any]]:
    data = json.loads(WORLDS_PATH.read_text())
    return {w["id"]: w for w in data["worlds"]}


CSS_BLOCKS = re.compile(r"<style\b[^>]*>(.*?)</style\s*>", re.I | re.S)
CSS_TOKENS = re.compile(r"""/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[{};]|!\s*important\b""", re.I)
REDUCED_MOTION = re.compile(r"@media\s*\(\s*prefers-reduced-motion\s*:\s*reduce\s*\)", re.I)


def important_outside_reduced_motion(css: str) -> list[int]:
    """Return offsets outside an unconditional reduced-motion media block."""
    stack: list[bool] = []
    start = 0
    offsets = []
    for match in CSS_TOKENS.finditer(css):
        token = match.group()
        if token == "{":
            header = re.sub(r"/\*[\s\S]*?\*/", "", css[start:match.start()]).strip()
            stack.append(any(stack) or bool(REDUCED_MOTION.fullmatch(header)))
            start = match.end()
        elif token == "}":
            if stack:
                stack.pop()
            start = match.end()
        elif token == ";":
            start = match.end()
        elif token.startswith("!") and not any(stack):
            offsets.append(match.start())
    return offsets


def stack_telemetry(files: dict[str, str]) -> dict[str, bool]:
    source = "\n".join(files.values())
    css = "\n".join(
        block for path, text in files.items()
        for block in ([text] if path.endswith(".css") else CSS_BLOCKS.findall(text))
    )
    return {
        "attach": bool(re.search(r"\{@attach\s", source)),
        "vite_config": "vite.config.ts" in files,
        "lib_subpaths": bool(re.search(r"""['"]#lib/""", source)),
        "layer": bool(re.search(r"@layer\b", css)),
        "oklch": bool(re.search(r"\boklch\(", css, re.I)),
        "fluid_clamp": bool(re.search(r"\bclamp\([^;{}]*[\d.]rem\s*\+\s*[\d.]+vi\b", css, re.I)),
        "container_query": bool(re.search(r"@container\b", css)),
    }


def audit_files(
    files: dict[str, str],
    aesthetic_world: str | None = None,
    motion_tier: str = "T1",
    allow_slop_mode: bool = False,
) -> dict[str, Any]:
    """Audit a map of {rel_path: source_text}. Returns {'passed': bool, 'violations': [...]}."""
    violations: list[dict[str, str]] = []
    if allow_slop_mode:
        return {"passed": True, "violations": [], "world_id": aesthetic_world, "motion_tier": motion_tier}

    worlds = _load_worlds()
    world_cfg = worlds.get(aesthetic_world or "", None)
    combined_source = "\n".join(files.values())

    for rel_path, src in files.items():
        if Path(rel_path).name in {"svelte.config.js", "svelte.config.ts", "svelte.config.mjs"}:
            violations.append({"file": rel_path, "rule": "ban_legacy_config", "severity": "error",
                               "detail": "Configure SvelteKit 3 inside vite.config.ts"})
        css_blocks = [src] if rel_path.endswith(".css") else CSS_BLOCKS.findall(src)
        if any(important_outside_reduced_motion(css) for css in css_blocks):
            violations.append({"file": rel_path, "rule": "ban_important_outside_reduced_motion",
                               "severity": "error", "detail": "Resolve specificity through the cascade"})
        if rel_path.endswith((".svg", ".json", ".md")):
            continue
        for rule, pattern, detail in GLOBAL_BAN_PATTERNS:
            if pattern.search(src):
                violations.append({"file": rel_path, "rule": rule, "severity": "error", "detail": detail})

        # Multi-token Tailwind utility cluster detection
        for m in CLASS_ATTR_RE.finditer(src):
            tokens = m.group(1).split()
            tw_hits = [t for t in tokens if TAILWIND_UTILITY_TOKEN_RE.match(t)]
            if len(tw_hits) >= 2:
                violations.append({
                    "file": rel_path,
                    "rule": "ban_tailwind_utility_cluster",
                    "severity": "error",
                    "detail": f"Tailwind utility class cluster detected: {' '.join(tw_hits[:5])}",
                })
                break

        if world_cfg is not None:
            if not world_cfg["allow_blur"] and re.search(r"""(?:-webkit-)?backdrop-filter\s*:\s*blur\(""", src, re.I):
                violations.append({
                    "file": rel_path,
                    "rule": "world_forbid_blur",
                    "severity": "error",
                    "detail": f"World `{world_cfg['id']}` forbids backdrop-filter blur",
                })
            max_r = float(world_cfg["max_radius_rem"])
            for m in re.finditer(r"""border-radius\s*:\s*([0-9]+(?:\.[0-9]+)?)(rem|px)""", src, re.I):
                raw_val = float(m.group(1))
                unit = m.group(2).lower()
                val_rem = raw_val if unit == "rem" else raw_val / 16.0
                if val_rem > max_r + 0.05 and not (max_r >= 1.0 and raw_val >= 999):
                    violations.append({
                        "file": rel_path,
                        "rule": "world_max_radius",
                        "severity": "error",
                        "detail": f"border-radius {raw_val}{unit} ({val_rem:.2f}rem) exceeds world `{world_cfg['id']}` cap ({max_r}rem)",
                    })

        if "<table" in src.lower() and not re.search(r"""font-variant-numeric\s*:\s*[^;]*tabular-nums""", src, re.I):
            violations.append({
                "file": rel_path,
                "rule": "require_tabular_nums_on_tables",
                "severity": "error",
                "detail": "HTML tables must declare `font-variant-numeric: tabular-nums`",
            })

    if "<style" in combined_source.lower() and "oklch(" not in combined_source.lower():
        violations.append({
            "file": "*",
            "rule": "require_oklch_tokens",
            "severity": "error",
            "detail": "Styles must define calibrated OKLCH color tokens",
        })

    if MOTION_GPU_RE.search(combined_source):
        if "prefers-reduced-motion" not in combined_source:
            violations.append({
                "file": "*",
                "rule": "require_reduced_motion",
                "severity": "error",
                "detail": "Motion/WebGL code must honor `prefers-reduced-motion: reduce`",
            })
        if ACTIVE_RESOURCE_RE.search(combined_source):
            if not REAL_TEARDOWN_RE.search(combined_source) or (
                EMPTY_RETURN_CLEANUP_RE.search(combined_source) and not REAL_TEARDOWN_RE.search(combined_source)
            ):
                violations.append({
                    "file": "*",
                    "rule": "require_resource_cleanup",
                    "severity": "error",
                    "detail": "RAF/GSAP/WebGL/Canvas/Physics code must execute real resource teardown on unmount (no empty stubs)",
                })

    return {
        "passed": len(violations) == 0,
        "violations": violations,
        "world_id": aesthetic_world,
        "motion_tier": motion_tier,
        "stack_telemetry": stack_telemetry(files),
    }


if __name__ == "__main__":
    sample = {"src/App.svelte": "<main><h1>Hi</h1></main><style>:root{--bg:oklch(0.98 0.01 90);}</style>"}
    print(json.dumps(audit_files(sample, "W01_kyoto_washi_sumi", "T0"), indent=2))
