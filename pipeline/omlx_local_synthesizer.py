#!/usr/bin/env python3
"""Local 0-CU Neural Creative Synthesizer using `oMLX` (`forge-27b-v1-6bit` @ localhost:8000).

Generates genuinely unique, non-templated Svelte 5.59 + Native Modern OKLCH CSS +
GSAP 3.15 / Lenis / Tempus / OGL / Three.js / D3 / Lightweight Charts v5 / Rough.js /
Bespoke SVG compositions conditioned on the 6-Axis Anti-Collapse Seed Matrix.
"""
from __future__ import annotations

import concurrent.futures
import json
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

OMLX_URL = "http://127.0.0.1:8000/v1/chat/completions"
OMLX_MODEL = "forge-27b-v1-6bit"
SVELTE_BLOCK_RE = re.compile(r"```(?:svelte|html)?\s*\n(.*?)```", re.S)


def _font_css(name: str) -> str:
    if name in {"Instrument Serif", "Cormorant Garamond"}:
        return f"'{name}', serif"
    if "Mono" in name:
        return f"'{name} Variable', monospace"
    return f"'{name} Variable', sans-serif"


def build_synthesis_prompt(brief: dict[str, Any]) -> tuple[str, str]:
    pal = brief["palette"]
    fonts = brief["fonts"]
    disp = _font_css(fonts["display"])
    body = _font_css(fonts["body"])
    mono = _font_css(fonts["mono"])
    tier = brief["motion_tier"]
    max_r = brief["world_policy"]["max_radius_rem"]
    blur_rule = (
        "Calibrated backdrop-filter blur is allowed if APCA contrast stays >= 60."
        if brief["world_policy"]["allow_blur"]
        else "FORBIDDEN: do NOT use backdrop-filter or -webkit-backdrop-filter blur anywhere."
    )
    motion_rule = (
        "Motion Tier T0 (Architectural Calm): zero decorative animations or WebGL; crisp static layout."
        if tier == "T0"
        else (
            f"Motion Tier {tier}: include real, smooth entrance or interactive motion (GSAP 3.15 `gsap.context()` with `ctx.revert(); gsap.ticker.sleep();` OR OGL/Three.js with `Tempus.play()/Tempus.pause()` / `renderer.forceContextLoss(); renderer.dispose();` / `gl.getExtension('WEBGL_lose_context')?.loseContext()`). "
            "MUST honor `window.matchMedia('(prefers-reduced-motion: reduce)').matches` by rendering all elements immediately at `opacity: 1` (never leave hero at `opacity: 0`)."
        )
    )
    user_brief = (
        f"Design and build a complete, original Svelte 5.59 + Native Modern OKLCH CSS single-file component (`src/App.svelte`) "
        f"for **{brief['domain_name']}** ({brief['domain_description']}).\n"
        f"- Aesthetic World: **{brief['aesthetic_label']}** (`{brief['mode']}` mode)\n"
        f"- Layout Topology: **{brief['layout_name']}** (NEVER use generic centered-hero + 3 symmetric rounded cards)\n"
        f"- OKLCH Tokens: `--bg: {pal['bg']}`, `--surface: {pal['surface']}`, `--ink: {pal['ink']}`, `--accent: {pal['accent']}` (body `<p>` contrast MUST be APCA Lc >= 60, `<h1>` >= 45)\n"
        f"- Bundled Local Fonts (EXACT names): `h1` uses `{disp}` (>= 3x body size), `body` uses `{body}`, data/code uses `{mono}`\n"
        f"- World Constraints: `border-radius <= {max_r}rem`. {blur_rule}\n"
        f"- {motion_rule}\n"
        f"- Strict Bans: ZERO Tailwind classes, ZERO Lucide, ZERO Svelte 4 (`export let`, `$:`, `on:click`, `<slot>`), ZERO `$lib/`, ZERO `any`, ZERO `Obsidian`/`Aether`/`Lumina`/`Nexus`, ZERO horizontal overflow at `390px` mobile.\n"
        f"- Include rich bespoke inline SVG art/diagrams or real canvas/chart (`d3`, `lightweight-charts`, `ogl`, `three`, `roughjs`) so the page looks like a real Awwwards studio piece, never a wireframe.\n"
        f"- Do NOT use `<p>` for small accent eyebrow labels (use `<div>` or `<span>` for eyebrows, and `<p>` for high-contrast body prose).\n"
        f"- Output ONLY one ```svelte ... ``` code block containing valid TypeScript `<script lang=\"ts\">` + markup + `<style>`."
    )
    sys_msg = (
        "You are a Principal Creative Technologist writing verified Svelte 5.59 + TypeScript 6 strict + Native Modern OKLCH CSS. "
        "Output ONLY a single clean ```svelte code block with zero surrounding commentary. "
        "Every `<script lang=\"ts\">` must pass `svelte-check --threshold warning` and `oxlint --deny-warnings` cleanly."
    )
    return sys_msg, user_brief


def generate_one_omlx(brief: dict[str, Any], temperature: float = 0.72, timeout: int = 90) -> tuple[str, dict[str, str] | None]:
    sys_msg, user_prompt = build_synthesis_prompt(brief)
    payload = {
        "model": OMLX_MODEL,
        "messages": [
            {"role": "system", "content": sys_msg},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
        "max_tokens": 3600,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    req = urllib.request.Request(
        OMLX_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["choices"][0]["message"].get("content") or ""
        m = SVELTE_BLOCK_RE.search(text)
        code = m.group(1).strip() if m else (text.strip() if "<script" in text and "<style" in text else "")
        if not code:
            return user_prompt, None
        return user_prompt, {"src/App.svelte": code}
    except Exception:
        return user_prompt, None


def generate_batch_omlx(briefs: list[dict[str, Any]], concurrency: int = 4) -> list[tuple[dict[str, Any], str, dict[str, str] | None]]:
    out: list[tuple[dict[str, Any], str, dict[str, str] | None]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as ex:
        futs = [(b, ex.submit(generate_one_omlx, b)) for b in briefs]
        for b, fut in futs:
            prompt, files = fut.result()
            out.append((b, prompt, files))
    return out


if __name__ == "__main__":
    import shutil, time
    ROOT = Path("/Users/billyribeiro/forge-design-27b")
    sys.path.insert(0, str(ROOT / "config"))
    sys.path.insert(0, str(ROOT / "verifiers"))
    sys.path.insert(0, str(ROOT / "pipeline"))
    from seed_matrix_generator import generate_briefs
    from fast_batch_verifier import verify_batch_warm
    from diversity_firewall import DiversityFirewall, compute_visual_embeddings_batch

    briefs = generate_briefs(8, seed=7777, lane="D1")
    t0 = time.perf_counter()
    gen = generate_batch_omlx(briefs, concurrency=4)
    t_gen = time.perf_counter() - t0
    print(f"oMLX generated {sum(1 for _, _, f in gen if f)}/8 candidates in {t_gen:.1f}s")

    save_dir = Path("/tmp/omlx_pilot_8")
    if save_dir.exists(): shutil.rmtree(save_dir)
    save_dir.mkdir(parents=True)
    jobs = []
    for i, (b, _, files) in enumerate(gen):
        if files:
            jobs.append({"id": f"o_{i:02d}", "files": files, "world": b["aesthetic_world"], "tier": b["motion_tier"], "save_desktop_png": str(save_dir / f"o_{i:02d}.png")})
    res = verify_batch_warm(jobs, workers=4)
    ok_ids = []
    for j in jobs:
        r = res[j["id"]]
        print(" ", j["id"], j["world"], j["tier"], "ok=", r["passed"], "reasons=", r["reasons"])
        if r["passed"]:
            ok_ids.append(j["id"])
    if ok_ids:
        fw = DiversityFirewall(max_intra_cosine=0.88, max_slop_cosine=0.84, slop_centroid_path=ROOT / "data/slop_centroid_bank/slop_centroids.json")
        vecs = compute_visual_embeddings_batch([save_dir / f"{jid}.png" for jid in ok_ids])
        kept = 0
        for jid, v in zip(ok_ids, vecs):
            d = fw.evaluate_vector(jid, v)
            if d["passed"]: kept += 1
            print("   DINOv2", jid, "pass=", d["passed"], "intra=", d["max_intra_cosine"], "slop=", d["slop_centroid_similarity"])
        print(f"DINOv2 kept: {kept}/{len(ok_ids)}, cross_diversity={fw.cross_prompt_diversity()}")
    shutil.rmtree(save_dir, ignore_errors=True)
