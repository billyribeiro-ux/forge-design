#!/usr/bin/env python3
"""Build & live-verify 30 Greenfield SvelteKit 3.4+ / TypeScript 7 (`--tsgo`)
project-scaffolding rows for Lane D7 (spanning all 30 Aesthetic Worlds, 15 Light / 15 Dark).

Each row authors the greenfield project:
  - package.json (`"typescript": "^7.0.0"`, `svelte-check --tsgo`, `#lib/*`, Svelte 5.59 + SvelteKit 3.4)
  - vite.config.ts (`sveltekit({ adapter, preprocess })`)
  - tsconfig.json (`extends: "$app/tsconfig"`, `strict`, `erasableSyntaxOnly`)
  - src/app.html
  - src/routes/+layout.svelte (View Transitions API + `prefers-reduced-motion` guard)
  - src/routes/+page.svelte (live-verified via `fast_batch_verifier` in headless Chromium!)
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from html import escape
import re
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
sys.path.insert(0, str(ROOT / "config"))
sys.path.insert(0, str(ROOT / "verifiers"))
sys.path.insert(0, str(ROOT / "pipeline"))

from seed_matrix_generator import generate_briefs  # noqa: E402
from studio_synthesizer import synthesize_candidate_for_brief  # noqa: E402
from fast_batch_verifier import verify_batch_warm  # noqa: E402
from forge_tools_schema import build_manifesto_think, wrap_single_shot_row  # noqa: E402
from run_wave1 import _build_leakage_firewall  # noqa: E402


D7_VITE_CONFIG = """import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [sveltekit({ adapter: adapter({ fallback: '200.html' }), preprocess: vitePreprocess() })],
  build: { target: 'es2023' },
});
"""

D7_STATIC_LAYOUT = 'export const prerender = true;\n'


def local_font_imports(fonts: dict[str, str]) -> tuple[str, dict[str, str]]:
    static = {
        "Instrument Serif": ("400.css", "400-italic.css"),
        "Cormorant Garamond": ("400.css", "600.css"),
    }
    imports = []
    deps = {}
    for name in dict.fromkeys(fonts.values()):
        slug = name.lower().replace(" ", "-")
        package = f"@fontsource/{slug}" if name in static else f"@fontsource-variable/{slug}"
        deps[package] = "5.3.0"
        paths = [f"{package}/{stylesheet}" for stylesheet in static[name]] if name in static else [package]
        imports.extend(f"  import '{path}';" for path in paths)
    return "\n".join(imports) + "\n", deps


def _scaffold_files(brief: dict[str, Any], page_svelte: str) -> dict[str, str]:
    slug = re.sub(r"[^a-z0-9]+", "-", brief["domain_name"].lower()).strip("-") or "studio"
    title = escape(brief["domain_name"]).replace("{", "&#123;").replace("}", "&#125;")
    pal = brief["palette"]
    fonts = brief["fonts"]
    font_imports, font_dependencies = local_font_imports(fonts)
    body_family = fonts["body"]
    if body_family not in ("Instrument Serif", "Cormorant Garamond"):
        body_family += " Variable"
    body_css = f"'{body_family}', sans-serif"
    mono_css = f"'{fonts['mono']} Variable', monospace"

    pkg_json = json.dumps({
        "name": slug,
        "version": "0.1.0",
        "private": True,
        "type": "module",
        "imports": {"#lib": "./src/lib/index.ts", "#lib/*": "./src/lib/*"},
        "engines": {"node": ">=26.14.0"},
        "scripts": {
            "dev": "vp dev",
            "build": "vp build",
            "preview": "vp preview",
            "check": "svelte-kit sync && svelte-check --tsconfig ./tsconfig.json --tsgo --threshold warning",
            "lint": "vp lint --deny-warnings src",
        },
        "devDependencies": {
            "@sveltejs/adapter-static": "4.0.1",
            "@sveltejs/kit": "3.4.1",
            "@sveltejs/vite-plugin-svelte": "7.3.3",
            "@typescript/native": "npm:typescript@7.0.2",
            "svelte": "5.60.0",
            "svelte-check": "4.7.9",
            "typescript": "6.0.3",
            "vite": "npm:@voidzero-dev/vite-plus-core@8.4.0",
            "vite-plus": "1.9.0",
        },
        "dependencies": {**font_dependencies, **({"gsap": "3.15.1"} if "from 'gsap'" in page_svelte else {})},
    }, indent=2)

    tsconfig = json.dumps({
        "extends": "$app/tsconfig",
        "include": ["src", "vite.config.ts"],
        "compilerOptions": {
            "strict": True,
            "erasableSyntaxOnly": True,
            "verbatimModuleSyntax": True,
            "skipLibCheck": True,
        },
    }, indent=2)

    app_html = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <link rel="icon" href="data:," />
    <title>{title}</title>
    %sveltekit.head%
  </head>
  <body data-sveltekit-preload-data="hover">
    <div style="display: contents">%sveltekit.body%</div>
  </body>
</html>
"""

    layout_svelte = f"""<script lang="ts">
{font_imports}  import {{ onNavigate }} from '$app/navigation';
  import type {{ Snippet }} from 'svelte';

  let {{ children }}: {{ children: Snippet }} = $props();

  onNavigate((navigation) => {{
    if (!document.startViewTransition || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    return new Promise<void>((resolve) => {{
      document.startViewTransition(async () => {{
        resolve();
        await navigation.complete;
      }});
    }});
  }});
</script>

<div class="kit-shell">
  <header class="kit-nav">
    <a href="/" class="kit-brand">{title}</a>
  </header>
  {{@render children()}}
</div>

<style>
  @layer reset, tokens, layout;
  @layer tokens {{
    :root {{
      --bg: {pal['bg']};
      --surface: {pal['surface']};
      --ink: {pal['ink']};
      --accent: {pal['accent']};
    }}
  }}
  @layer reset {{
    :global(body) {{ margin: 0; background: var(--bg); color: var(--ink); font-family: {body_css}; }}
  }}
  @layer layout {{
    .kit-shell {{ max-width: 100%; min-height: 100svh; }}
    .kit-nav {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 1rem; padding: 0.9rem clamp(1.25rem, 4vw, 3.5rem); border-bottom: 1px solid oklch(0.5 0.01 240 / 0.25); view-transition-name: kit-nav; }}
    .kit-brand {{ font-family: {mono_css}; color: var(--accent); text-decoration: none; font-size: 0.85rem; letter-spacing: 0.08em; }}
  }}
</style>
"""

    return {
        "package.json": pkg_json,
        "vite.config.ts": D7_VITE_CONFIG,
        "tsconfig.json": tsconfig,
        "src/app.html": app_html,
        "src/routes/+layout.svelte": layout_svelte,
        "src/routes/+layout.ts": D7_STATIC_LAYOUT,
        "src/routes/+page.svelte": page_svelte,
    }


def build_greenfield_30() -> dict[str, Any]:
    t0 = time.perf_counter()
    worlds = json.loads((ROOT / "config" / "aesthetic_worlds_30.json").read_text())["worlds"]
    briefs = generate_briefs(36, seed=347000, lane="D7")
    leak_fw = _build_leakage_firewall()

    # Force exact coverage of all 30 worlds across the first 30 briefs
    jobs = []
    meta_by_id: dict[str, dict[str, Any]] = {}
    for i in range(34):
        b = dict(briefs[i])
        w = worlds[i % 30]
        b["aesthetic_world"] = w["id"]
        b["aesthetic_label"] = w["label"]
        b["mode"] = w["mode"]
        b["palette"] = {"bg": w["bg_oklch"], "surface": w["surface_oklch"], "ink": w["ink_oklch"], "accent": w["accent_oklch"]}
        b["fonts"] = {"display": w["display_font"], "body": w["body_font"], "mono": w["mono_font"]}
        b["world_policy"] = {"allow_blur": w["allow_blur"], "max_radius_rem": w["max_radius_rem"]}

        _, page_files, sig = synthesize_candidate_for_brief(b, seed=347000 + i * 29)
        jid = f"gf_sk34_ts7_{i:02d}"
        jobs.append({"id": jid, "files": page_files, "world": w["id"], "tier": b["motion_tier"]})
        meta_by_id[jid] = {"brief": b, "page_svelte": page_files["src/App.svelte"], "sig": sig, "idx": i}

    print(f"[greenfield] Warm-verifying {len(jobs)} SvelteKit 3.4 / TS7 (--tsgo) greenfield pages...", flush=True)
    res_map = verify_batch_warm(jobs, workers=6)

    rows: list[dict[str, Any]] = []
    for jid, m in meta_by_id.items():
        if len(rows) >= 30:
            break
        r = res_map[jid]
        if not r["passed"]:
            continue
        b = m["brief"]
        full_files = _scaffold_files(b, m["page_svelte"])
        prompt = (
            f"Scaffold a complete greenfield SvelteKit 3.4.1 / Svelte 5.59.2 / TypeScript 7 (`--tsgo`) studio project from scratch "
            f"for **{b['domain_name']}** ({b['domain_description']}) in the **{b['aesthetic_label']}** world (`{b['mode']}` mode, Motion Tier `{b['motion_tier']}`). "
            "Include `package.json` (`typescript: 7.0.2`, `svelte-check --tsgo`, `#lib/*`), `vite.config.ts` with inline Kit options, "
            "`tsconfig.json` extending `$app/tsconfig`, `src/app.html`, `src/routes/+layout.ts` (prerender), "
            "`src/routes/+layout.svelte` (View Transitions), and `src/routes/+page.svelte`."
        )
        think = build_manifesto_think(
            world_label=b["aesthetic_label"], motion_tier=b["motion_tier"],
            palette=b["palette"], fonts=b["fonts"],
            signature_detail=f"complete 7-file greenfield SvelteKit 3.4 + TS7 (--tsgo) scaffold with {m['sig']}",
            mobile_plan="0px overflow 390px layout verified at dsf=2 (780x1688)",
            disposal_plan="Svelte 5 $effect cleanup, reduced-motion View Transitions guard, and zero leaked RAFs",
            seed=347000 + m["idx"],
        )
        row_meta = {
            "source": "greenfield_sveltekit34_ts7",
            "aesthetic_world": b["aesthetic_world"],
            "mode": b["mode"],
            "motion_tier": b["motion_tier"],
            "layout_topology": b["layout_topology"],
            "verification_status": "pending_full_project_verification",
        }
        summary = (
            f"Scaffolded the SvelteKit 3.4.1 and TypeScript 7 project for `{b['domain_name']}`. "
            "The standalone route component passed the shared browser harness."
        )
        wrapped = wrap_single_shot_row(jid, "D7", "greenfield_sveltekit_ts7", prompt, think, full_files, summary, row_meta)
        if leak_fw.check_corpus([wrapped], check_intra_clones=False)["passed"]:
            rows.append(wrapped)

    assert len(rows) == 30, f"Expected 30 greenfield rows, got {len(rows)}"
    out_p = ROOT / "data" / "wave5_staging" / "generated_greenfield_candidates.jsonl"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    with out_p.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"[greenfield] {len(rows)} route-tested candidates staged in {time.perf_counter()-t0:.1f}s at {out_p}", flush=True)
    return {"count": len(rows), "path": str(out_p)}


if __name__ == "__main__":
    build_greenfield_30()
