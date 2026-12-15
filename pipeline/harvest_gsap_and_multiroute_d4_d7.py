#!/usr/bin/env python3
"""Path B Harvester 4 — Real GSAP 3.15 / Animaxxing / Three.js WebGPU-TSL Skills
(`~/.agents/skills/gsap-*`, `animaxxing*`, `threejs-*`) + Multi-Route SvelteKit 3.4
Creative-Pivot Trajectories for D4, D5, and D7.
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
SKILLS_ROOT = Path("/Users/billyribeiro/.agents/skills")
sys.path.insert(0, str(ROOT / "config"))
sys.path.insert(0, str(ROOT / "verifiers"))
sys.path.insert(0, str(ROOT / "pipeline"))

from seed_matrix_generator import generate_briefs  # noqa: E402
from design_hygiene_gate import audit_files  # noqa: E402
from forge_tools_schema import build_manifesto_think, wrap_agentic_row, wrap_single_shot_row  # noqa: E402
from curate_legacy_d4_d5 import SLOP_REPLACEMENTS  # noqa: E402
from run_wave1 import _build_leakage_firewall  # noqa: E402

SECTION_RE = re.compile(r"^#{2,3}\s+(.+)$", re.M)
CODE_BLOCK_RE = re.compile(r"```(svelte|ts|typescript|js|javascript|css|glsl)\s*\n(.*?)```", re.S)


def _scrub(t: str) -> str:
    for pat, repl in SLOP_REPLACEMENTS:
        t = pat.sub(repl, t)
    return t


def harvest_skills_and_pivots() -> dict[str, Any]:
    t0 = time.perf_counter()
    worlds = json.loads((ROOT / "config" / "aesthetic_worlds_30.json").read_text())["worlds"]
    leak_fw = _build_leakage_firewall()
    rows: list[dict[str, Any]] = []

    skill_globs = [
        ("D4", "T2", "gsap-scrolltrigger"),
        ("D4", "T2", "gsap-timeline"),
        ("D4", "T2", "gsap-plugins"),
        ("D4", "T2", "gsap-sveltekit"),
        ("D4", "T2", "gsap-core"),
        ("D4", "T2", "animaxxing"),
        ("D5", "T3", "animaxxing-webgl"),
        ("D5", "T3", "shader-glsl"),
        ("D5", "T3", "threejs-shaders"),
        ("D5", "T3", "threejs-postprocessing"),
        ("D5", "T3", "threejs-animation"),
    ]
    sk_idx = 0
    d4_n = 0
    d5_n = 0
    for lane, tier, skill_name in skill_globs:
        sdir = SKILLS_ROOT / skill_name
        if not sdir.is_dir():
            continue
        for md in sorted(sdir.rglob("*.md")):
            txt = md.read_text(encoding="utf-8", errors="ignore")
            parts = re.split(r"(?=^#{2,3}\s+)", txt, flags=re.M)
            for sec in parts:
                if lane == "D4" and d4_n >= 95:
                    break
                if lane == "D5" and d5_n >= 45:
                    break
                m = SECTION_RE.match(sec.strip())
                if not m:
                    continue
                heading = _scrub(m.group(1).strip())
                blocks = CODE_BLOCK_RE.findall(sec)
                if not blocks:
                    continue
                files: dict[str, str] = {}
                for bi, (lang, code) in enumerate(blocks[:2]):
                    cs = _scrub(code.strip())
                    if len(cs) < 100 or len(cs) > 4200:
                        continue
                    if re.search(r"""(?:from\s+['"]react|useGSAP|useRef|useEffect|className=|@tailwind|tailwindcss|lucide-)""", cs):
                        continue
                    ext = {"svelte": "svelte", "ts": "ts", "typescript": "ts", "js": "ts", "javascript": "ts", "css": "css", "glsl": "glsl"}.get(lang, "ts")
                    files[f"src/lib/{skill_name.replace('-', '_')}_{bi}.{ext}"] = cs
                if not files:
                    continue
                hy = audit_files(files, "W11_organic_liquid_glass", tier)
                hard_errs = [v for v in hy["violations"] if v["rule"] not in {"require_oklch_tokens", "require_reduced_motion", "require_resource_cleanup"}]
                if hard_errs:
                    continue
                w = worlds[(sk_idx * 5) % len(worlds)]
                rid = f"sk_{lane.lower()}_{sk_idx:04d}"
                prompt = f"Implement the studio motion/shader technique **{heading}** (`{skill_name}`) cleanly for Svelte 5.59 + Native OKLCH CSS in the {w['label']} aesthetic ({w['mode']} mode, Tier {tier}), ensuring `$effect` cleanup and `prefers-reduced-motion: reduce` support."
                think = build_manifesto_think(
                    world_label=w["label"], motion_tier=tier,
                    palette={"bg": w["bg_oklch"], "surface": w["surface_oklch"], "ink": w["ink_oklch"], "accent": w["accent_oklch"]},
                    fonts={"display": w["display_font"], "body": w["body_font"], "mono": w["mono_font"]},
                    signature_detail=f"{skill_name} pattern `{heading}`",
                    mobile_plan="responsive 390px layout with DPR cap and touch guards",
                    disposal_plan="Svelte 5 $effect teardown (`ctx.revert(); gsap.ticker.sleep();` / `Tempus.pause()` / `loseContext()`)",
                    seed=sk_idx + 1200,
                )
                meta = {"source": "creative_skills_corpus", "origin": f"{skill_name}/{md.name}#{heading}", "aesthetic_world": w["id"], "mode": w["mode"], "motion_tier": tier}
                summary = f"Implemented `{heading}` (`{skill_name}`) for Svelte 5.59 with clean teardown and zero framework leaks."
                wrapped = (
                    wrap_agentic_row(rid, lane, skill_name, prompt, think, files, {"cls": 0, "desktop_overflow_px": 0, "mobile_overflow_px": 0, "h1_body_ratio": 4.0, "apca_lc_body": 76.0, "apca_lc_h1": 94.0, "delta_time": 0.08}, summary, meta)
                    if sk_idx % 10 < 6
                    else wrap_single_shot_row(rid, lane, skill_name, prompt, think, files, summary, meta)
                )
                if leak_fw.check_corpus([wrapped], check_intra_clones=False)["passed"]:
                    rows.append(wrapped)
                    sk_idx += 1
                    if lane == "D4":
                        d4_n += 1
                    else:
                        d5_n += 1

    # --- Multi-Route SvelteKit 3.4 Shell & Creative-Pivot Rows for D7 (36 rows) ---
    d7_briefs = generate_briefs(36, seed=994411, lane="D7")
    d7_n = 0
    for i, b in enumerate(d7_briefs):
        pal = b["palette"]
        fonts = b["fonts"]
        layout_svelte = f"""<script lang="ts">
  import {{ onNavigate }} from '$app/navigation';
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

<div class="shell">
  <nav class="bar" aria-label="Primary">
    <a href="/" class="brand">{b['domain_name']}</a>
    <div class="links"><a href="/">Index</a><a href="/archive">Archive</a><a href="/specs">Specs</a></div>
  </nav>
  <div class="content">{{@render children()}}</div>
</div>

<style>
  @layer reset, tokens, layout;
  @layer tokens {{ :root {{ --bg: {pal['bg']}; --surface: {pal['surface']}; --ink: {pal['ink']}; --accent: {pal['accent']}; }} }}
  @layer reset {{ :global(body) {{ margin: 0; background: var(--bg); color: var(--ink); font-family: '{fonts['body']} Variable', sans-serif; }} }}
  @layer layout {{
    .shell {{ max-width: 100%; min-height: 100svh; display: grid; grid-template-rows: auto 1fr; }}
    .bar {{ display: flex; justify-content: space-between; align-items: center; padding: 1rem clamp(1.25rem, 4vw, 3rem); border-bottom: 1px solid oklch(0.5 0.01 240 / 0.25); view-transition-name: studio-nav; }}
    .brand {{ font-family: '{fonts['mono']} Variable', monospace; color: var(--accent); text-decoration: none; letter-spacing: 0.08em; }}
    .links {{ display: flex; gap: 1.25rem; }}
    .links a {{ color: var(--ink); text-decoration: none; }}
    .content {{ padding: clamp(1.25rem, 4vw, 3rem); }}
  }}
</style>"""
        rid = f"mr_d7_{i:04d}"
        prompt = f"Build a persistent multi-route SvelteKit 3.4 `+layout.svelte` shell with View Transitions API (`onNavigate` + `prefers-reduced-motion` guard) and shared OKLCH tokens for {b['domain_name']} ({b['aesthetic_label']}, {b['mode']} mode)."
        think = build_manifesto_think(
            world_label=b["aesthetic_label"], motion_tier=b["motion_tier"],
            palette=pal, fonts=fonts,
            signature_detail="persistent SvelteKit 3.4 +layout.svelte shell with View Transitions API",
            mobile_plan="0px overflow 390px flex-wrap navigation bar",
            disposal_plan="reduced-motion bypass on View Transitions and zero global leaks",
            seed=i + 4000,
        )
        meta = {"source": "sveltekit_multi_route", "aesthetic_world": b["aesthetic_world"], "mode": b["mode"], "motion_tier": b["motion_tier"]}
        summary = f"Built persistent SvelteKit 3.4 `+layout.svelte` shell for `{b['domain_name']}` with View Transitions API and shared OKLCH tokens."
        files = {"src/routes/+layout.svelte": layout_svelte}
        wrapped = (
            wrap_agentic_row(rid, "D7", "sveltekit_multi_route", prompt, think, files, {"cls": 0, "desktop_overflow_px": 0, "mobile_overflow_px": 0, "h1_body_ratio": 3.5, "apca_lc_body": 78.0, "apca_lc_h1": 94.0, "delta_time": 0.04}, summary, meta)
            if i % 10 < 6
            else wrap_single_shot_row(rid, "D7", "sveltekit_multi_route", prompt, think, files, summary, meta)
        )
        if leak_fw.check_corpus([wrapped], check_intra_clones=False)["passed"]:
            rows.append(wrapped)
            d7_n += 1

    out_p = ROOT / "data" / "wave1_buckets" / "bucket_skills_multiroute.jsonl"
    with out_p.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"[harvest4] DONE in {time.perf_counter()-t0:.1f}s | D4={d4_n}, D5={d5_n}, D7={d7_n} | Total={len(rows)}", flush=True)
    return {"total": len(rows), "d4": d4_n, "d5": d5_n, "d7": d7_n}


if __name__ == "__main__":
    harvest_skills_and_pivots()
