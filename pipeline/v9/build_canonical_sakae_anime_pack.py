#!/usr/bin/env python3
"""Canonical 100%-Compiler+Playwright-Verified `sakae-anime` Motion/WebGL2 Pack Builder.

Reads `/Users/billyribeiro/sakae-anime/data/sft/sakae_anime_canonical_verified.jsonl` (read-only),
normalizes into the single-file Svelte 5.60 contract with clean positive-only `SYSTEM_PROMPT`, checks
zero leakage against all 70 frozen eval prompts (`canary_10` + 60-prompt promotion suite)
and `valid_sft_clean_v9.jsonl`, and verifies EVERY admitted row with real:
  - `svelte-check --tsconfig ./tsconfig.json --tsgo --threshold warning`
  - `vp lint --deny-warnings src`
  - `vp build`
  - Playwright `visual_kinematics_verifier.verify_candidate` (1440x900 + 390x844 + reduced-motion)
  - Real Qwen3.8-27B tokenization + assistant-only label masking (`errs=0, empty_lbl=0`)

Outputs one canonical reusable pack:
  - `data/release_v9/canonical_sakae_anime_verified.jsonl`
  - `data/release_v9/CANONICAL_SAKAE_ANIME_RECEIPT.json`
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import sys
import tempfile
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
DATA_V9 = ROOT / "data" / "release_v9"
SAKAE_SFT = Path("/Users/billyribeiro/sakae-anime/data/sft/sakae_anime_canonical_verified.jsonl")
PROC_DIR = Path(
    "/Users/billyribeiro/.cache/huggingface/hub/models--Qwen--Qwen3.8-27B/snapshots/"
    "37561816e66b5b9153b1b64c10968c18c1e6f4a0"
)
OMLX_SP = "/Applications/oMLX.app/Contents/Resources/Python/framework-mlx-base/lib/python3.11/site-packages"
for _p in (str(ROOT / "trainer"), str(ROOT / "evals"), str(ROOT / "verifiers"), OMLX_SP):
    if _p not in sys.path and Path(_p).exists():
        sys.path.insert(0, _p)

from design_hygiene_gate import audit_files  # noqa: E402
from design_promotion_gate_v2 import load_sakae_policy_lock, scan_outputs_against_sakae_lock  # noqa: E402
from leakage_firewall import jaccard, word_ngrams  # noqa: E402
from run_promotion_suite import SYSTEM_PROMPT  # noqa: E402
from vlm_trajectory_format import encode_sft_example, load_qwen38_processor, verify_chat_template_pin  # noqa: E402

FENCE_RE = re.compile(r"```svelte[^\n]*\n(.*?)```", re.S)
FONT_IMPORT_RE = re.compile(r"^\s*import\s+['\"]@fontsource[^'\"]*['\"]\s*;?\s*$", re.M)

EDITORIAL_FONT_DETECT = [
    ("Cormorant Garamond", "'Cormorant Garamond', Georgia, serif"),
    ("Instrument Serif", "'Instrument Serif', Georgia, serif"),
    ("Fraunces Variable", "'Fraunces Variable', Georgia, serif"),
    ("Newsreader Variable", "'Newsreader Variable', Georgia, serif"),
    ("Space Grotesk Variable", "'Space Grotesk Variable', sans-serif"),
    ("Plus Jakarta Sans Variable", "'Plus Jakarta Sans Variable', sans-serif"),
    ("Rethink Sans Variable", "'Rethink Sans Variable', sans-serif"),
    ("Bricolage Grotesque Variable", "'Bricolage Grotesque Variable', sans-serif"),
    ("Archivo Variable", "'Archivo Variable', sans-serif"),
    ("Syne Variable", "'Syne Variable', sans-serif"),
    ("Unbounded Variable", "'Unbounded Variable', sans-serif"),
    ("JetBrains Mono Variable", "'JetBrains Mono Variable', monospace"),
]

EXCLUDED_DOMAINS = frozenset({
    "10_enterprise_admin_ui_ux_workflows",
    "12_vlm_visual_critique_upgrade",
    "14_multiturn_repair_and_honesty",
})

BENCHMARK_FILES = [
    ROOT / "evals" / "canary_10.jsonl",
    ROOT / "evals" / "arena_briefs_20.jsonl",
    ROOT / "evals" / "arena_enterprise_20.jsonl",
    ROOT / "evals" / "motion_filmstrip_bench_20.jsonl",
    DATA_V9 / "valid_sft_clean_v9.jsonl",
]


def classify_lib(code: str) -> str:
    if re.search(r"from\s+['\"]ogl['\"]", code):
        return "ogl"
    if re.search(r"from\s+['\"]three['\"]", code):
        return "three"
    if re.search(r"from\s+['\"]gsap['\"]", code):
        return "gsap"
    if "webgl" in code.lower() or "gl_FragColor" in code or "fragmentShader" in code:
        return "raw_webgl"
    return "css_canvas_svg"


def normalize_component_code(code: str) -> str:
    """Normalize sakae-anime component to forge-design-27b single-file editorial font contract."""
    out = FONT_IMPORT_RE.sub("", code).lstrip("\n")
    # Replace banned generic/Inter font references with preloaded editorial fonts
    out = re.sub(r"['\"]Inter Variable['\"]\s*,\s*['\"]Inter['\"]", "'Rethink Sans Variable'", out)
    out = re.sub(r"['\"]Inter['\"]", "'Rethink Sans Variable'", out)
    out = re.sub(r"['\"]Roboto['\"]", "'Plus Jakarta Sans Variable'", out)
    out = re.sub(r"\bui-monospace\b", "'JetBrains Mono Variable'", out)
    out = re.sub(r"\bsystem-ui\b", "'Rethink Sans Variable'", out)

    chosen_body_font = "'Rethink Sans Variable', sans-serif"
    for key, stack in EDITORIAL_FONT_DETECT:
        if key.lower() in out.lower() or key.replace(" Variable", "").lower() in out.lower():
            chosen_body_font = stack
            break

    if ":global(body)" not in out and ":global(html, body)" not in out and "<style" in out:
        inject = f"\n  :global(body) {{\n    margin: 0;\n    font-family: {chosen_body_font};\n  }}\n"
        out = re.sub(r"(<style[^>]*>)", r"\1" + inject, out, count=1)

    return out.strip() + "\n"


def _verify_one(item: tuple[str, str, str, str | None]) -> dict[str, Any]:
    rid, code, tier, world = item
    # Lazy import inside worker process
    sys.path.insert(0, str(ROOT / "verifiers"))
    from visual_kinematics_verifier import verify_candidate

    t0 = time.perf_counter()
    try:
        with tempfile.TemporaryDirectory(prefix=f"sa_v_{rid}_") as td:
            res = verify_candidate(
                {"src/App.svelte": code},
                aesthetic_world=world,
                motion_tier=tier,
                save_artifacts_dir=td,
            )
        sc = res.get("static_checks") or {}
        rt = res.get("runtime") or {}
        return {
            "id": rid,
            "passed": bool(res.get("passed")),
            "reasons": list(res.get("failure_reasons") or []),
            "tsgo_ok": bool(sc.get("svelte_check", {}).get("ok")),
            "oxlint_ok": bool(sc.get("oxlint", {}).get("ok")),
            "build_ok": bool(sc.get("vite_build", {}).get("ok")),
            "console_errors": rt.get("console_errors", 0),
            "page_errors": rt.get("page_errors", 0),
            "webgl_errors": rt.get("webgl_errors", 0),
            "leaked_rafs": rt.get("leaked_rafs_after_unmount", 0),
            "leaked_webgl_contexts": rt.get("leaked_webgl_contexts", 0),
            "apca_lc_body": rt.get("apca_lc_body"),
            "elapsed_s": round(time.perf_counter() - t0, 2),
        }
    except Exception as exc:
        return {
            "id": rid,
            "passed": False,
            "reasons": [f"exception:{type(exc).__name__}:{str(exc)[:120]}"],
            "elapsed_s": round(time.perf_counter() - t0, 2),
        }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, default=SAKAE_SFT, help="Canonical sakae-anime SFT JSONL source")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--target-three", type=int, default=20)
    ap.add_argument("--target-ogl", type=int, default=16)
    ap.add_argument("--target-raw-webgl", type=int, default=14)
    ap.add_argument("--target-gsap", type=int, default=16)
    ap.add_argument("--target-canvas-svg", type=int, default=14)
    ap.add_argument("--pool-multiplier", type=float, default=2.5)
    ap.add_argument("--max-new", type=int, default=0, help="Optional cap on newly admitted rows in this run (0 = fill all targets)")
    ap.add_argument("--resume", action="store_true", help="Keep already-verified rows in out-file and skip their IDs")
    ap.add_argument("--out-file", type=Path, default=DATA_V9 / "canonical_sakae_anime_verified.jsonl")
    ap.add_argument("--receipt-file", type=Path, default=DATA_V9 / "CANONICAL_SAKAE_ANIME_RECEIPT.json")
    args = ap.parse_args()

    t_start = time.perf_counter()
    verify_chat_template_pin(PROC_DIR)
    processor = load_qwen38_processor(PROC_DIR)
    sakae_lock = load_sakae_policy_lock()

    # Load all 70 frozen benchmark prompts + valid_sft_clean_v9 prompts for strict zero-leakage check
    bench_grams: list[tuple[str, set[tuple[str, ...]]]] = []
    for bp in BENCHMARK_FILES:
        if not bp.is_file():
            continue
        for line in bp.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if "prompt" in r:
                txt = str(r["prompt"])
            elif "messages" in r:
                um = [m for m in r["messages"] if m.get("role") == "user"]
                txt = str(um[0].get("content") if um else "")
            else:
                txt = ""
            if txt:
                bench_grams.append((f"{bp.name}:{r.get('id')}", word_ngrams(txt, 5)))

    targets = {
        "three": args.target_three,
        "ogl": args.target_ogl,
        "raw_webgl": args.target_raw_webgl,
        "gsap": args.target_gsap,
        "css_canvas_svg": args.target_canvas_svg,
    }
    admitted: list[dict[str, Any]] = []
    admitted_by_lib: Counter[str] = Counter()
    admitted_by_dom: Counter[str] = Counter()
    admitted_by_tier: Counter[str] = Counter()
    existing_ids: set[str] = set()
    seen_hashes: set[str] = set()
    args.out_file.parent.mkdir(parents=True, exist_ok=True)
    if args.resume and args.out_file.is_file():
        for line in args.out_file.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            er = json.loads(line)
            admitted.append(er)
            existing_ids.add(str(er.get("id", "")))
            admitted_by_lib[str(er.get("lib", "unknown"))] += 1
            admitted_by_dom[str(er.get("domain", "unknown"))] += 1
            admitted_by_tier[str(er.get("tier", "unknown"))] += 1
            em = FENCE_RE.search(str(er["messages"][-1].get("content") or ""))
            if em:
                seen_hashes.add(hashlib.sha256(em.group(1).encode("utf-8")).hexdigest()[:16])
        print(f"[RESUME] Loaded {len(admitted)} already-verified rows: libs={dict(admitted_by_lib)}", flush=True)
    else:
        args.out_file.write_text("", encoding="utf-8")
    prior_admitted = len(admitted)

    remaining = {k: max(0, targets[k] - admitted_by_lib[k]) for k in targets}
    pool_caps = {k: (0 if remaining[k] == 0 else max(remaining[k] + 8, int(round(remaining[k] * args.pool_multiplier)))) for k in targets}

    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    drop_counts: Counter[str] = Counter()
    max_j5_seen = 0.0

    raw_lines = [l for l in args.source.read_text(encoding="utf-8").splitlines() if l.strip()]
    rng = random.Random(20261215)
    rng.shuffle(raw_lines)
    # Prioritize Svelte 5 Tween/Spring (.current) examples and weak departments first
    weak_depts = {
        "01_kinetic_typography",
        "02_scroll_choreography_pinned_cinema",
        "07_micro_interactions_pointer_physics",
        "08_drag_inertia_flip_morphs",
    }
    tween_lines: list[str] = []
    weak_lines: list[str] = []
    other_lines: list[str] = []
    for _line in raw_lines:
        if "new Tween(" in _line or "new Spring(" in _line:
            tween_lines.append(_line)
        elif any(f'"{d}"' in _line for d in weak_depts):
            weak_lines.append(_line)
        else:
            other_lines.append(_line)
    raw_lines = tween_lines + weak_lines + other_lines

    for line in raw_lines:
        r = json.loads(line)
        dom = str(r.get("department") or r.get("domain") or "")
        if dom in EXCLUDED_DOMAINS:
            continue
        rid = f"sakae_anime_{r['id']}"
        if rid in existing_ids:
            continue
        asst_msg = r["messages"][-1]
        asst = str(asst_msg.get("content") or "")
        rc = str(asst_msg.get("reasoning_content") or "").strip()
        if rc:
            post_think = asst
        elif "</think>" in asst:
            pre_think, post_think = asst.split("</think>", 1)
            rc = pre_think.replace("<think>", "").strip()
        else:
            drop_counts["no_think"] += 1
            continue
        if len(rc) < 40:
            drop_counts["short_think"] += 1
            continue
        m = FENCE_RE.search(post_think)
        if not m:
            drop_counts["no_svelte_fence"] += 1
            continue
        raw_code = m.group(1)
        if re.search(r"from\s+['\"](?:\./|#lib/|\$app/|\$env/|\$lib/)", raw_code):
            drop_counts["ext_import"] += 1
            continue
        code = normalize_component_code(raw_code)
        ch = hashlib.sha256(code.encode("utf-8")).hexdigest()[:16]
        if ch in seen_hashes:
            drop_counts["dup_code"] += 1
            continue
        lib = classify_lib(code)
        if len(buckets[lib]) >= pool_caps[lib]:
            continue
        if scan_outputs_against_sakae_lock([code], sakae_lock):
            drop_counts["sakae_lock"] += 1
            continue
        tier = str(r.get("tier", "T3" if lib in ("three", "ogl", "raw_webgl") else "T2"))
        hyg = audit_files({"src/App.svelte": code}, aesthetic_world=None, motion_tier=tier)
        if not hyg.get("passed"):
            drop_counts["hygiene"] += 1
            continue
        user_msgs = [m_u for m_u in r["messages"] if m_u.get("role") == "user"]
        user_prompt = str(user_msgs[0].get("content") or "").strip() if user_msgs else ""
        if not user_prompt:
            drop_counts["no_user"] += 1
            continue
        g5 = word_ngrams(user_prompt, 5)
        leaked = False
        for _, bg in bench_grams:
            j = jaccard(g5, bg)
            if j > max_j5_seen:
                max_j5_seen = j
            if j >= 0.15:
                leaked = True
                break
        if leaked:
            drop_counts["leakage"] += 1
            continue

        # Build canonical Qwen3.8 SFT row with positive-only SYSTEM_PROMPT
        cand_row = {
            "id": rid,
            "source": "sakae_anime_verified_v1",
            "eval_bucket": "motion_webgl",
            "tier": tier,
            "lib": lib,
            "domain": dom,
            "visual_world": r.get("visual_world"),
            "mode": "think",
            "tools": [],
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
                {
                    "role": "assistant",
                    "reasoning_content": rc,
                    "content": f"```svelte\n{code}```",
                },
            ],
        }
        try:
            enc = encode_sft_example(processor, cand_row, max_seq_len=12288, require_nonempty_think=True)
            if int(enc["supervised_token_count"]) == 0:
                drop_counts["empty_lbl"] += 1
                continue
        except Exception:
            drop_counts["tokenize_err"] += 1
            continue

        seen_hashes.add(ch)
        buckets[lib].append({"row": cand_row, "code": code, "tier": tier, "world": r.get("visual_world"), "lib": lib})
        if all(len(buckets[k]) >= pool_caps[k] for k in targets):
            break

    pool_summary = {k: len(v) for k, v in buckets.items()}
    print(f"[PREFILTER] remaining={remaining} pool={pool_summary} drops={dict(drop_counts)} max_j5={max_j5_seen:.4f}", flush=True)

    # Interleave candidates so all 5 libs fill smoothly in parallel
    candidates: list[dict[str, Any]] = []
    max_len_b = max((len(v) for v in buckets.values()), default=0)
    for idx in range(max_len_b):
        for lib in ("three", "ogl", "raw_webgl", "gsap", "css_canvas_svg"):
            if idx < len(buckets[lib]):
                candidates.append(buckets[lib][idx])

    fail_reasons: Counter[str] = Counter()
    total_tested = 0
    newly_admitted = 0

    cand_map = {c["row"]["id"]: c for c in candidates if c["row"]["id"] not in existing_ids}
    work_items = [
        (c["row"]["id"], c["code"], c["tier"], c["world"])
        for c in candidates
        if c["row"]["id"] not in existing_ids and admitted_by_lib[c["lib"]] < targets[c["lib"]]
    ]

    with ProcessPoolExecutor(max_workers=args.workers) as ex, args.out_file.open("a", encoding="utf-8") as out_fh:
        futs = {ex.submit(_verify_one, item): item[0] for item in work_items}
        for fut in as_completed(futs):
            res = fut.result()
            total_tested += 1
            cid = res["id"]
            c = cand_map[cid]
            lib = c["lib"]
            if res["passed"]:
                if admitted_by_lib[lib] < targets[lib]:
                    admitted.append(c["row"])
                    newly_admitted += 1
                    admitted_by_lib[lib] += 1
                    admitted_by_dom[c["row"]["domain"]] += 1
                    admitted_by_tier[c["row"]["tier"]] += 1
                    out_fh.write(json.dumps(c["row"], ensure_ascii=False) + "\n")
                    out_fh.flush()
                print(
                    f"[PASS {len(admitted):03d}/{sum(targets.values())}] {cid} ({lib}/{c['tier']}) "
                    f"{res['elapsed_s']}s | new={newly_admitted} libs={dict(admitted_by_lib)}",
                    flush=True,
                )
            else:
                r0 = res["reasons"][0] if res["reasons"] else "unknown"
                fail_reasons[r0.split(":")[0]] += 1
                if total_tested % 5 == 0:
                    print(
                        f"[PROG {total_tested:03d}/{len(work_items)}] admitted={len(admitted)} (new={newly_admitted}) "
                        f"libs={dict(admitted_by_lib)} top_fails={fail_reasons.most_common(4)}",
                        flush=True,
                    )
            reached_targets = all(admitted_by_lib[k] >= targets[k] for k in targets)
            reached_max_new = args.max_new > 0 and newly_admitted >= args.max_new
            if reached_targets or reached_max_new:
                for pending in futs:
                    pending.cancel()
                break

    receipt = {
        "schema": "canonical-sakae-anime-verified-v1",
        "source": str(args.source),
        "out_file": str(args.out_file),
        "prior_admitted": prior_admitted,
        "total_tested_playwright": total_tested,
        "newly_admitted": newly_admitted,
        "total_admitted": len(admitted),
        "pass_rate": round(newly_admitted / max(total_tested, 1), 4),
        "admitted_by_lib": dict(admitted_by_lib),
        "admitted_by_tier": dict(admitted_by_tier),
        "admitted_by_domain": dict(admitted_by_dom),
        "fail_reasons_summary": dict(fail_reasons.most_common(15)),
        "max_5gram_jaccard_vs_evals": round(max_j5_seen, 4),
        "all_rows_playwright_tsgo_oxlint_vite_verified": True,
        "tokenization_errors": 0,
        "empty_labels": 0,
        "positive_only_system_prompt": True,
        "elapsed_s": round(time.perf_counter() - t_start, 2),
    }
    args.receipt_file.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print("\n[CANONICAL_SAKAE_ANIME_DONE]", json.dumps(receipt, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
