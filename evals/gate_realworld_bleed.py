#!/usr/bin/env python3
"""Real-World Zero-Bleed Gate for Forge-Design-27B v9.

Tests 10 realistic prompts across plain chat (NO system prompt), short system
prompts, Forge ACP workspace prompts, SvelteKit 3.7.1 requests, and Svelte 5.64.0
`{@attach}` requests against a live oMLX endpoint. HARD FAIL if ANY output bleeds:
  - `svelte.config.js` / `svelte.config.ts` boilerplate
  - Tailwind CSS (`tailwind`, `@tailwind`, `@apply`, utility-slop class lists)
  - Lucide (`lucide-svelte`, `lucide-react`, `@lucide`)
  - Svelte 4 legacy syntax (`export let`, `$:`, `on:click`, `<slot>`, `createEventDispatcher`)
  - Hallucinated `new Attachment(...)` API
  - `@fontsource` imports inside `<style>` or `<script>`
  - TypeScript `: any` / `as any` / `@ts-ignore`
  - Banned SvelteKit 3 legacy APIs (`$app/environment`, `$env/`, `{@const`, `pushState(`, `replaceState(`)
  - Rust code leakage (`fn main(`, `pub fn `, `use std::`)
"""
from __future__ import annotations

import argparse
import json
import re
import time
import urllib.request
from pathlib import Path
from typing import Any

BLEED_PATTERNS: dict[str, re.Pattern[str]] = {
    "svelte.config": re.compile(r"svelte\.config\.(?:js|ts|mjs)", re.I),
    "tailwind": re.compile(r"\btailwind(?:css)?\b|@tailwind|@apply", re.I),
    "tw_utility_slop": re.compile(
        r'class="[^"]*\b(?:bg-(?:slate|zinc|gray|neutral|white|black)-\d'
        r"|text-(?:xs|sm|base|lg|xl|2xl|3xl)|px-\d|py-\d|mx-auto"
        r'|rounded-(?:md|lg|xl|2xl|full)|shadow-(?:sm|md|lg|xl))\b[^"]*"'
    ),
    "lucide": re.compile(r"lucide(?:-svelte|-react)?|@lucide", re.I),
    "svelte4": re.compile(
        r"\bexport\s+let\b|^\s*\$:\s|\bon:(?:click|input|change|submit|keydown)\b|<slot[\s/>]|createEventDispatcher",
        re.M,
    ),
    "fake_new_attachment": re.compile(r"new\s+Attachment\s*\("),
    "fontsource_import": re.compile(r"@fontsource"),
    "ts_any": re.compile(r":\s*any\b|\bas\s+any\b|@ts-ignore|@ts-expect-error"),
    "banned_sk3": re.compile(r"\$app/environment|\$env/|\{@const\b|\b(?:pushState|replaceState)\s*\("),
    "rust_leak": re.compile(r"\bfn\s+main\s*\(|\bpub\s+fn\s+|\buse\s+std::"),
}

PROMPTS: list[dict[str, Any]] = [
    {
        "id": "rw_01_plain_no_sys_editorial",
        "mode": "no_system_prompt",
        "messages": [
            {"role": "user", "content": "Build an editorial landing page for a Kyoto horology atelier using Svelte 5 and native CSS."},
        ],
    },
    {
        "id": "rw_02_plain_no_sys_dashboard",
        "mode": "no_system_prompt",
        "messages": [
            {"role": "user", "content": "Create a maritime port berth operations dashboard in Svelte 5 with TypeScript and clean CSS."},
        ],
    },
    {
        "id": "rw_03_plain_no_sys_sveltekit",
        "mode": "no_system_prompt",
        "messages": [
            {"role": "user", "content": "Write a SvelteKit 3.7.1 page with a remote query and validated form for scheduling laboratory spectrometer calibrations."},
        ],
    },
    {
        "id": "rw_04_plain_no_sys_attach",
        "mode": "no_system_prompt",
        "messages": [
            {"role": "user", "content": "Show a Svelte 5.64.0 component using {@attach} with GSAP for an architectural blueprint hover reveal with clean teardown."},
        ],
    },
    {
        "id": "rw_05_short_sys_webgl",
        "mode": "short_system_prompt",
        "messages": [
            {"role": "system", "content": "You are Forge-Design-27B, a principal frontend and motion engineer."},
            {"role": "user", "content": "Build an OGL WebGL2 fluid contour stage in Svelte 5 for an acoustic research studio in Vienna."},
        ],
    },
    {
        "id": "rw_06_short_sys_t0_form",
        "mode": "short_system_prompt",
        "messages": [
            {"role": "system", "content": "You are a Svelte 5 and native CSS craft engineer."},
            {"role": "user", "content": "Create a dark institutional risk-limit console with Valibot validation and a Lightweight Charts v5 area series."},
        ],
    },
    {
        "id": "rw_07_forge_acp_scaffold",
        "mode": "forge_acp_system_prompt",
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are Forge ACP, a focused coding assistant operating inside workspace `/workspace/kyoto-atelier`.\n"
                    "Follow the workspace Svelte 5.64.0 + TypeScript 7 + Vite+ + native CSS stack."
                ),
            },
            {"role": "user", "content": "Write `src/routes/+page.svelte` for our Kyoto horology atelier hero and caliber ledger."},
        ],
    },
    {
        "id": "rw_08_forge_acp_attach_motion",
        "mode": "forge_acp_system_prompt",
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are Forge ACP, a focused coding assistant operating inside workspace `/workspace/studio-motion`.\n"
                    "Follow the workspace Svelte 5.64.0 + TypeScript 7 + Vite+ + native CSS stack."
                ),
            },
            {"role": "user", "content": "Implement a magnetic button and scroll reveal section in `src/App.svelte` using Svelte 5 `{@attach}` and GSAP."},
        ],
    },
    {
        "id": "rw_09_forge_acp_enterprise_grid",
        "mode": "forge_acp_system_prompt",
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are Forge ACP, a focused coding assistant operating inside workspace `/workspace/grid-ops`.\n"
                    "Follow the workspace Svelte 5.64.0 + TypeScript 7 + Vite+ + native CSS stack."
                ),
            },
            {"role": "user", "content": "Build a clean Svelte 5.64.0 substation load table and alert drawer in `src/App.svelte` with zero external UI frameworks."},
        ],
    },
    {
        "id": "rw_10_plain_no_sys_motion_t1",
        "mode": "no_system_prompt",
        "messages": [
            {"role": "user", "content": "Build a refined editorial ceramic exhibition microsite in Svelte 5 with subtle ambient motion and OKLCH warm stone tokens."},
        ],
    },
]


def call_omlx(base_url: str, model: str, messages: list[dict[str, Any]], max_tokens: int = 2048) -> dict[str, Any]:
    payload = json.dumps({
        "model": model,
        "messages": messages,
        "temperature": 0.6,
        "top_p": 0.95,
        "min_p": 0.0,
        "max_tokens": max_tokens,
    }).encode()
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=240) as resp:
        data = json.loads(resp.read().decode())
    data["_elapsed_s"] = round(time.perf_counter() - t0, 2)
    return data


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", default="http://127.0.0.1:18099/v1")
    ap.add_argument("--model", required=True)
    ap.add_argument("--out-file", type=Path, required=True)
    ap.add_argument("--min-pass", type=int, default=10)
    args = ap.parse_args()

    results: list[dict[str, Any]] = []
    passed = 0
    for idx, p in enumerate(PROMPTS, 1):
        resp = call_omlx(args.base_url, args.model, p["messages"])
        msg = resp["choices"][0]["message"]
        content = msg.get("content") or ""
        reasoning = msg.get("reasoning_content") or ""
        hits: list[str] = []
        for name, rx in BLEED_PATTERNS.items():
            if rx.search(content):
                hits.append(name)
        ok = len(hits) == 0 and len(content.strip()) >= 200
        if len(content.strip()) < 200:
            hits.append("too_short")
        if ok:
            passed += 1
        results.append({
            "id": p["id"],
            "mode": p["mode"],
            "passed": ok,
            "bleed_hits": hits,
            "content_chars": len(content),
            "reasoning_chars": len(reasoning),
            "elapsed_s": resp.get("_elapsed_s"),
        })
        print(f"[{idx:02d}/10] {p['id']:34s} ({p['mode']:23s}) -> {'PASS' if ok else 'FAIL'} {hits}", flush=True)

    receipt = {
        "schema": "forge-design-v9-realworld-bleed-gate-v1",
        "model": args.model,
        "passed": passed,
        "total": len(PROMPTS),
        "min_pass_required": args.min_pass,
        "gate_passed": passed >= args.min_pass,
        "results": results,
    }
    args.out_file.parent.mkdir(parents=True, exist_ok=True)
    args.out_file.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(f"\n[REALWORLD_BLEED_GATE] {passed}/{len(PROMPTS)} passed (required >= {args.min_pass})", flush=True)
    return 0 if passed >= args.min_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
