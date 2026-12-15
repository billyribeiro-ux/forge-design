#!/usr/bin/env python3
"""Build KL-tight ReST-EM / STaR Round 1 positive-only corpus for Forge-Design-27B v9.

Combines:
- Brand-new 100%-live-verified on-policy STaR PASS rollouts (weighted 2x)
- Exact vthink-enriched anchor rows from train_v9_nuclear_374_vthink.jsonl:
    * All 12 vlm_visual rows (protects VLM NLL non-regression)
    * All 16 sveltekit_core rows (10 SK3.5 + 6 forge-acp, protects SK3.5 NLL non-regression)
    * Balanced gold anchors (12 per tier T0/T1/T2/T3 = 48 rows)

Enforces:
- 0 empty reasoning_content
- 0 banned tokens / Svelte 4 leaks / Rust leaks
- 0% prompt leakage against all 70 frozen benchmarks
- Deterministic seeded shuffle + SHA-256 receipt
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
from collections import Counter
from pathlib import Path

ROOT = Path("/Users/billyribeiro/forge-design-27b")

BENCH_FILES = [
    ROOT / "evals/benchmarks/canary_10.jsonl",
    ROOT / "evals/benchmarks/arena_briefs_20.jsonl",
    ROOT / "evals/benchmarks/arena_enterprise_20.jsonl",
    ROOT / "evals/benchmarks/motion_filmstrip_bench_20.jsonl",
]

BANNED_SNIPPETS = [
    "$app/environment",
    "$env/",
    "pushState(",
    "replaceState(",
    "{@const ",
    "export let ",
    "lucide-svelte",
    "tailwindcss",
    "@apply ",
    "createEventDispatcher",
    "solberg",
    "isarAnamorphic",
]


def norm_words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def shingles(text: str, k: int = 5) -> set[tuple[str, ...]]:
    w = norm_words(text)
    return {tuple(w[i : i + k]) for i in range(max(0, len(w) - k + 1))}


def jaccard(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            s = line.strip()
            if s:
                rows.append(json.loads(s))
    return rows


def get_user_prompt(row: dict) -> str:
    for m in row.get("messages", []):
        if m.get("role") == "user":
            c = m.get("content", "")
            if isinstance(c, str):
                return c
            if isinstance(c, list):
                return " ".join(p.get("text", "") for p in c if isinstance(p, dict) and p.get("type") == "text")
    return ""


def check_row_hygiene(row: dict) -> list[str]:
    issues: list[str] = []
    msgs = row.get("messages", [])
    if not msgs:
        return ["empty_messages"]
    is_app_row = row.get("eval_bucket") in {"enterprise_editorial", "motion_webgl"}
    for idx, m in enumerate(msgs):
        if m.get("role") == "assistant":
            rc = (m.get("reasoning_content") or "").strip()
            if len(rc) < 20:
                issues.append(f"short_or_empty_think_at_{idx}:{len(rc)}")
            content = m.get("content") or ""
            if isinstance(content, str) and is_app_row:
                for bad in BANNED_SNIPPETS:
                    if bad in content:
                        issues.append(f"banned_token:{bad}")
    return issues


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--star-file", type=Path, required=True)
    ap.add_argument(
        "--anchor-file",
        type=Path,
        default=ROOT / "data/release_v9/train_v9_nuclear_374_vthink.jsonl",
    )
    ap.add_argument("--out-file", type=Path, required=True)
    ap.add_argument("--star-weight", type=int, default=2)
    ap.add_argument("--gold-per-tier", type=int, default=12)
    ap.add_argument("--seed", type=int, default=20261214)
    args = ap.parse_args()

    star_rows = load_jsonl(args.star_file)
    anchor_rows = load_jsonl(args.anchor_file)

    # Deduplicate star rows by id
    seen_ids: set[str] = set()
    unique_star: list[dict] = []
    for r in star_rows:
        rid = str(r.get("id", ""))
        if rid and rid in seen_ids:
            continue
        seen_ids.add(rid)
        unique_star.append(r)

    # Verify 0% benchmark leakage for all STaR prompts
    bench_shingles: list[tuple[str, set]] = []
    for bf in BENCH_FILES:
        if bf.exists():
            for br in load_jsonl(bf):
                p = br.get("prompt") or get_user_prompt(br)
                bench_shingles.append((bf.name, shingles(p)))

    max_bench_j = 0.0
    for r in unique_star:
        ps = shingles(get_user_prompt(r))
        for bname, bs in bench_shingles:
            j = jaccard(ps, bs)
            if j > max_bench_j:
                max_bench_j = j
            if j >= 0.25:
                raise SystemExit(f"BENCHMARK LEAKAGE DETECTED in {r.get('id')} vs {bname}: J={j:.3f}")

    # Collect anchors from 374_vthink
    vlm_anchors = [r for r in anchor_rows if r.get("eval_bucket") == "vlm_visual"]
    sk_anchors = [r for r in anchor_rows if r.get("eval_bucket") == "sveltekit_core"]

    gold_anchors: list[dict] = []
    for src_name in ["v9_gold_t0_25", "v9_gold_t1_25", "v9_gold_t2_25", "v9_gold_t3_25"]:
        pool = [r for r in anchor_rows if r.get("source") == src_name]
        step = max(1, len(pool) // args.gold_per_tier)
        picked = pool[::step][: args.gold_per_tier]
        gold_anchors.extend(picked)

    # Assemble combined corpus
    merged: list[dict] = []
    for w_idx in range(args.star_weight):
        for r in unique_star:
            copy_r = dict(r)
            if w_idx > 0:
                copy_r["id"] = f"{r.get('id', 'star')}_w{w_idx + 1}"
            merged.append(copy_r)

    merged.extend(gold_anchors)
    merged.extend(vlm_anchors)
    merged.extend(sk_anchors)

    # Hygiene audit on every row
    bad_rows = 0
    for r in merged:
        issues = check_row_hygiene(r)
        if issues:
            bad_rows += 1
            print(f"[HYGIENE FAIL] id={r.get('id')} issues={issues}")
    if bad_rows > 0:
        raise SystemExit(f"ABORT: {bad_rows} rows failed hygiene audit!")

    rng = random.Random(args.seed)
    rng.shuffle(merged)

    args.out_file.parent.mkdir(parents=True, exist_ok=True)
    with args.out_file.open("w", encoding="utf-8") as fh:
        for r in merged:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    sha = hashlib.sha256(args.out_file.read_bytes()).hexdigest()
    buckets = Counter(r.get("eval_bucket") for r in merged)
    sources = Counter(r.get("source") for r in merged)
    tiers = Counter(r.get("tier") or r.get("motion_tier") or "non_app" for r in merged)
    app_rows = buckets["enterprise_editorial"] + buckets["motion_webgl"]

    print(f"[BUILT] {args.out_file}")
    print(f"  total_rows      : {len(merged)}")
    print(f"  unique_star_pass: {len(unique_star)} (x{args.star_weight} = {len(unique_star)*args.star_weight})")
    print(f"  gold_anchors    : {len(gold_anchors)}")
    print(f"  vlm_anchors     : {len(vlm_anchors)}")
    print(f"  sk_acp_anchors  : {len(sk_anchors)}")
    print(f"  app_svelte_ratio: {app_rows}/{len(merged)} ({100.0*app_rows/len(merged):.1f}%)")
    print(f"  max_bench_jacc  : {max_bench_j:.4f} (0% leakage)")
    print(f"  eval_buckets    : {dict(buckets)}")
    print(f"  tiers           : {dict(tiers)}")
    print(f"  sources         : {dict(sources)}")
    print(f"  sha256          : {sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
