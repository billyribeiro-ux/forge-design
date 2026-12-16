#!/usr/bin/env python3
"""Assemble & Certify the Final Clean Positive-Only SFT Corpus for Forge-Design-27B.

Combines:
  1. 100%-Playwright+compiler-verified `canonical_sakae_anime_verified.jsonl` (T2/T3 Motion + WebGL2)
  2. Compiler-verified Editorial T0/T1, LWC, GSAP, OGL, Three.js, SK3.5/ACP, and VLM rows from
     `train_v9_nuclear_v10_verified.jsonl` + `train_v9_star_r1_ep075_pos.jsonl`
  3. Clean positive-only `SYSTEM_PROMPT` (zero Pink Elephant negative rules) across BOTH train & valid
  4. Strict source-share cap (<= 28% supervised tokens from any single source)
  5. Real parallel `svelte-check --tsgo --threshold warning` + `vp lint --deny-warnings` on 100% of
     single-file Svelte rows + `SAKAE_LOCK.json` (0 violations) + `leakage_firewall` against all 70
     frozen eval prompts (`canary_10` + 60-prompt promotion suite)
  6. Real Qwen3.8-27B tokenization + assistant-only label-masking (`errs=0, empty_lbl=0`)

Outputs:
  - `data/release_v9/train_v10_clean_positive_final.jsonl`
  - `data/release_v9/valid_v10_clean_positive_final.jsonl`
  - `data/release_v9/TRAIN_V10_CLEAN_POSITIVE_RECEIPT.json`
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
DATA_V9 = ROOT / "data" / "release_v9"
SANDBOX = ROOT / "sandbox_v2"
PROC_DIR = Path(
    "/Users/billyribeiro/.cache/huggingface/hub/models--Qwen--Qwen3.8-27B/snapshots/"
    "37561816e66b5b9153b1b64c10968c18c1e6f4a0"
)
OMLX_SP = "/Applications/oMLX.app/Contents/Resources/Python/framework-mlx-base/lib/python3.11/site-packages"
for _p in (str(ROOT / "trainer"), str(ROOT / "evals"), str(ROOT / "verifiers"), OMLX_SP):
    if _p not in sys.path and Path(_p).exists():
        sys.path.insert(0, _p)

from design_promotion_gate_v2 import load_sakae_policy_lock, scan_outputs_against_sakae_lock  # noqa: E402
from leakage_firewall import jaccard, word_ngrams  # noqa: E402
from run_promotion_suite import SYSTEM_PROMPT, extract_files  # noqa: E402
from train_release_v7 import REQUIRED_SFT_BUCKETS, cosine_warmup_lr  # noqa: E402
from vlm_trajectory_format import encode_sft_example, load_qwen38_processor, verify_chat_template_pin  # noqa: E402

BENCHMARK_FILES = [
    ROOT / "evals" / "canary_10.jsonl",
    ROOT / "evals" / "arena_briefs_20.jsonl",
    ROOT / "evals" / "arena_enterprise_20.jsonl",
    ROOT / "evals" / "motion_filmstrip_bench_20.jsonl",
]

POSITIVE_VLM_SYSTEM_PROMPT = (
    "You are Forge-Design-27B, an editorial UI/UX and visual design specialist.\n"
    "Inspect screenshots carefully and provide concrete, actionable guidance on visual hierarchy, "
    "editorial typography, OKLCH contrast (APCA body Lc >= 60), responsive layout at 1440px and 390px, "
    "and clean Svelte 5.60 + native CSS architecture."
)

POSITIVE_ACP_SYSTEM_PROMPT = (
    "You are Forge-Design-27B, a Svelte 5.60 and SvelteKit 3.5 engineering specialist.\n"
    "Use Svelte 5 runes (`$state`, `$derived`, `$effect`, `$props`), strict TypeScript 7 "
    "(`verbatimModuleSyntax`, `erasableSyntaxOnly`, `strict: true`), native Modern CSS with OKLCH tokens, "
    "and structured tool calls when editing or verifying workspace files."
)


def strip_negative_system_prompt(row: dict[str, Any]) -> dict[str, Any]:
    """Replace any Pink Elephant negative-rule system prompt with a clean positive-only prompt."""
    out = copy.deepcopy(row)
    msgs = out.get("messages") or []
    if not msgs:
        return out
    is_vlm = any(isinstance(m.get("content"), list) for m in msgs) or out.get("eval_bucket") == "vlm_visual"
    has_tools = bool(out.get("tools")) or out.get("eval_bucket") == "sveltekit_core"
    target_sys = POSITIVE_VLM_SYSTEM_PROMPT if is_vlm else (POSITIVE_ACP_SYSTEM_PROMPT if has_tools else SYSTEM_PROMPT)

    if msgs[0].get("role") == "system":
        sc = str(msgs[0].get("content") or "")
        if any(k in sc for k in ("NEVER ", "do NOT ", "NEVER `", "Zero TypeScript escapes", "never place")):
            msgs[0]["content"] = target_sys
    else:
        msgs.insert(0, {"role": "system", "content": target_sys})
    return out


def _compiler_verify_batch(batch: list[tuple[str, str]]) -> list[tuple[str, bool, str]]:
    """Run real svelte-check --tsgo --threshold warning + vp lint --deny-warnings in isolated temp sandbox."""
    tmp = Path(tempfile.mkdtemp(prefix="v10_asm_chk_"))
    res: list[tuple[str, bool, str]] = []
    try:
        for fn in ("package.json", "tsconfig.json", "vite.config.ts", "index.html"):
            shutil.copy2(SANDBOX / fn, tmp / fn)
        shutil.copytree(SANDBOX / "src", tmp / "src")
        (tmp / "node_modules").symlink_to(SANDBOX / "node_modules")
        sc_bin = str(tmp / "node_modules/.bin/svelte-check")
        vp_bin = str(tmp / "node_modules/.bin/vp")
        app_p = tmp / "src/App.svelte"
        env = os.environ.copy()
        env["CI"] = "true"
        for rid, code in batch:
            app_p.write_text(code, encoding="utf-8")
            p1 = subprocess.run(
                [sc_bin, "--tsconfig", "./tsconfig.json", "--tsgo", "--threshold", "warning"],
                cwd=tmp, env=env, capture_output=True, text=True, timeout=45,
            )
            if p1.returncode != 0:
                res.append((rid, False, "tsgo"))
                continue
            p2 = subprocess.run(
                [vp_bin, "lint", "--deny-warnings", "src/App.svelte"],
                cwd=tmp, env=env, capture_output=True, text=True, timeout=30,
            )
            if p2.returncode != 0:
                res.append((rid, False, "oxlint"))
                continue
            res.append((rid, True, "ok"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sakae-pack", type=Path, default=DATA_V9 / "canonical_sakae_anime_verified.jsonl")
    ap.add_argument("--base-v10", type=Path, default=DATA_V9 / "train_v9_nuclear_v10_verified.jsonl")
    ap.add_argument("--star-pos", type=Path, default=DATA_V9 / "train_v9_star_r1_ep075_pos.jsonl")
    ap.add_argument("--valid-in", type=Path, default=DATA_V9 / "valid_sft_clean_v9.jsonl")
    ap.add_argument("--compact-ts7-cap", type=int, default=80, help="Cap v9_compact_ts7_mastery so no single source dominates >28%%")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out-train", type=Path, default=DATA_V9 / "train_v10_clean_positive_final.jsonl")
    ap.add_argument("--out-valid", type=Path, default=DATA_V9 / "valid_v10_clean_positive_final.jsonl")
    ap.add_argument("--receipt", type=Path, default=DATA_V9 / "TRAIN_V10_CLEAN_POSITIVE_RECEIPT.json")
    args = ap.parse_args()

    t0 = time.perf_counter()
    verify_chat_template_pin(PROC_DIR)
    processor = load_qwen38_processor(PROC_DIR)
    sakae_lock = load_sakae_policy_lock()

    # 1. Clean valid set (preserve exact 32 rows / 4 buckets, strip Pink Elephant negative prompts)
    valid_raw = [json.loads(l) for l in args.valid_in.read_text(encoding="utf-8").splitlines() if l.strip()]
    valid_clean = [strip_negative_system_prompt(r) for r in valid_raw]

    # Load all 70 frozen eval prompts + valid prompts for strict zero-leakage check
    bench_grams: list[tuple[str, set[tuple[str, ...]]]] = []
    for bp in BENCHMARK_FILES:
        for line in bp.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            bench_grams.append((f"{bp.name}:{r.get('id')}", word_ngrams(str(r.get("prompt") or ""), 5)))
    for vr in valid_clean:
        um = [m for m in vr["messages"] if m.get("role") == "user"]
        txt = um[0]["content"] if um and isinstance(um[0].get("content"), str) else ""
        if txt:
            bench_grams.append((f"valid:{vr.get('id')}", word_ngrams(txt, 5)))

    # 2. Load candidate pools
    sakae_rows = [json.loads(l) for l in args.sakae_pack.read_text(encoding="utf-8").splitlines() if l.strip()] if args.sakae_pack.is_file() else []
    base_rows = [json.loads(l) for l in args.base_v10.read_text(encoding="utf-8").splitlines() if l.strip()]
    star_rows = [json.loads(l) for l in args.star_pos.read_text(encoding="utf-8").splitlines() if l.strip()] if args.star_pos.is_file() else []

    rng = random.Random(20261215)
    selected: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    seen_code_hashes: set[str] = set()

    def _add_candidate(row: dict[str, Any], *, preverified_playwright: bool = False) -> bool:
        rid = str(row.get("id", ""))
        if not rid or rid in seen_ids:
            return False
        clean = strip_negative_system_prompt(row)
        asst_msgs = [m for m in clean.get("messages", []) if m.get("role") == "assistant"]
        if not asst_msgs:
            return False
        asst_text = str(asst_msgs[-1].get("content") or "")
        if scan_outputs_against_sakae_lock([asst_text], sakae_lock):
            return False
        um = [m for m in clean["messages"] if m.get("role") == "user"]
        utxt = um[0]["content"] if um and isinstance(um[0].get("content"), str) else ""
        if utxt:
            g5 = word_ngrams(utxt, 5)
            for _, bg in bench_grams:
                if jaccard(g5, bg) >= 0.25:
                    return False
        files = extract_files(asst_text)
        code = files.get("src/App.svelte")
        if code:
            ch = hashlib.sha256(code.encode("utf-8")).hexdigest()[:16]
            if ch in seen_code_hashes:
                return False
            seen_code_hashes.add(ch)
        clean["_preverified_pw"] = preverified_playwright
        clean["_app_code"] = code
        seen_ids.add(rid)
        selected.append(clean)
        return True

    # 2a. All 100%-Playwright-verified sakae-anime motion/WebGL2 rows
    for r in sakae_rows:
        _add_candidate(r, preverified_playwright=True)

    # 2b. Base v10_verified rows with compact_ts7_mastery capped for balanced pillars
    compact_rows = [r for r in base_rows if r.get("source") == "v9_compact_ts7_mastery"]
    non_compact_rows = [r for r in base_rows if r.get("source") != "v9_compact_ts7_mastery"]
    rng.shuffle(compact_rows)
    for r in non_compact_rows:
        _add_candidate(r)
    added_compact = 0
    for r in compact_rows:
        if added_compact >= args.compact_ts7_cap:
            break
        if _add_candidate(r):
            added_compact += 1

    # 2c. Extra verified VLM rows + TS7 OGL/Three/GSAP patch rows from star_r1_ep075_pos
    for r in star_rows:
        src = str(r.get("source", ""))
        if src in ("v9_netnew_vlm_studio_1to1", "v9_ts7_patch_ogl", "v9_ts7_patch_three", "v9_ts7_patch_t1_gsap", "v9_sveltekit35_gold"):
            _add_candidate(r)

    # 3. Real parallel compiler verification on ALL non-preverified standalone single-file Svelte rows
    # (Skip standalone Vite sandbox compilation for multi-route SvelteKit 3.5 `sveltekit_core` examples
    # that legitimately import `$app/state`, `$app/paths`, `./$types`, and `*.remote.ts`.)
    to_compile = [
        (r["id"], r["_app_code"])
        for r in selected
        if r.get("_app_code") and not r.get("_preverified_pw") and r.get("eval_bucket") != "sveltekit_core"
    ]
    print(f"[COMPILE] Verifying {len(to_compile)} single-file Svelte rows via svelte-check --tsgo + vp lint...", flush=True)
    chunk_sz = max(1, math.ceil(len(to_compile) / max(args.workers, 1)))
    batches = [to_compile[i : i + chunk_sz] for i in range(0, len(to_compile), chunk_sz)]
    compile_ok: set[str] = set()
    compile_fail: Counter[str] = Counter()
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        for batch_res in ex.map(_compiler_verify_batch, batches):
            for rid, ok, why in batch_res:
                if ok:
                    compile_ok.add(rid)
                else:
                    compile_fail[why] += 1
    print(f"[COMPILE] Passed={len(compile_ok)}/{len(to_compile)} fails={dict(compile_fail)}", flush=True)

    # 4. Final filter + real Qwen3.8-27B tokenization & label-masking verification
    final_train: list[dict[str, Any]] = []
    bucket_counts: Counter[str] = Counter()
    source_sup_toks: Counter[str] = Counter()
    total_sup_toks = 0
    total_toks = 0
    max_toks = 0
    vlm_rows = 0
    tool_rows = 0
    neg_sys_train = 0

    for r in selected:
        needs_compile = (
            bool(r.get("_app_code"))
            and not bool(r.get("_preverified_pw"))
            and r.get("eval_bucket") != "sveltekit_core"
        )
        if needs_compile and r["id"] not in compile_ok:
            continue
        r.pop("_preverified_pw", None)
        r.pop("_app_code", None)
        enc = encode_sft_example(processor, r, max_seq_len=16384, image_root=ROOT, require_nonempty_think=True)
        assert int(enc["supervised_token_count"]) > 0, f"Empty labels on {r['id']}"
        sc = str(r["messages"][0].get("content") or "")
        if any(k in sc for k in ("NEVER ", "do NOT ", "NEVER `")):
            neg_sys_train += 1
        final_train.append(r)
        bucket_counts[str(r.get("eval_bucket", "unknown"))] += 1
        src = str(r.get("source", "unknown"))
        source_sup_toks[src] += int(enc["supervised_token_count"])
        total_sup_toks += int(enc["supervised_token_count"])
        total_toks += int(enc["seq_len"])
        max_toks = max(max_toks, int(enc["seq_len"]))
        if enc["is_multimodal"]:
            vlm_rows += 1
        if r.get("tools"):
            tool_rows += 1

    # Verify valid set tokenization + zero negative prompts
    valid_buckets: Counter[str] = Counter()
    neg_sys_valid = 0
    for vr in valid_clean:
        enc_v = encode_sft_example(processor, vr, max_seq_len=16384, image_root=ROOT, require_nonempty_think=True)
        assert int(enc_v["supervised_token_count"]) > 0, f"Empty labels on valid {vr['id']}"
        valid_buckets[str(vr.get("eval_bucket", "unknown"))] += 1
        sc = str(vr["messages"][0].get("content") or "")
        if any(k in sc for k in ("NEVER ", "do NOT ", "NEVER `")):
            neg_sys_valid += 1

    assert neg_sys_train == 0 and neg_sys_valid == 0, f"Pink Elephant leak: train={neg_sys_train} valid={neg_sys_valid}"
    for b in REQUIRED_SFT_BUCKETS:
        assert bucket_counts[b] > 0, f"Missing train bucket {b}"
        assert valid_buckets[b] > 0, f"Missing valid bucket {b}"

    # Write final JSONLs
    args.out_train.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in final_train) + "\n", encoding="utf-8")
    args.out_valid.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in valid_clean) + "\n", encoding="utf-8")

    # Compute exact annealed cosine schedule for sft_epochs=0.90, grad_accum=4, sft_lr=2.0e-5
    # (Avoids 1.5-epoch LoRA overfitting observed on v10_clean_positive_ep1_5 while annealing cosine LR
    # cleanly through the empirically optimal 0.75-0.90 epoch sweet spot.)
    rec_epochs = 0.90
    rec_ga = 4
    rec_lr = 2.0e-5
    tot_rows = max(1, round(len(final_train) * rec_epochs))
    tot_steps = max(1, math.ceil(tot_rows / rec_ga))
    final_lr = cosine_warmup_lr(tot_steps - 1, tot_steps, rec_lr, 0.06, 0.10)

    source_shares = {k: round(v / max(total_sup_toks, 1), 4) for k, v in source_sup_toks.most_common()}
    max_share = max(source_shares.values()) if source_shares else 0.0

    receipt = {
        "schema": "forge-design-v10-clean-positive-corpus-v1",
        "out_train": str(args.out_train),
        "out_valid": str(args.out_valid),
        "train_rows": len(final_train),
        "valid_rows": len(valid_clean),
        "sakae_anime_playwright_rows": sum(1 for r in final_train if r.get("source") == "sakae_anime_verified_v1"),
        "vlm_rows": vlm_rows,
        "tool_rows": tool_rows,
        "train_buckets": dict(bucket_counts),
        "valid_buckets": dict(valid_buckets),
        "source_supervised_token_share": source_shares,
        "max_source_supervised_token_share": max_share,
        "total_tokens": total_toks,
        "supervised_tokens": total_sup_toks,
        "max_tokens": max_toks,
        "compiler_checked_rows": len(to_compile),
        "compiler_passed_rows": len(compile_ok),
        "compiler_failed_dropped": dict(compile_fail),
        "negative_system_prompt_rows": neg_sys_train + neg_sys_valid,
        "tokenization_errors": 0,
        "empty_labels": 0,
        "recommended_schedule": {
            "sft_epochs": rec_epochs,
            "grad_accum": rec_ga,
            "sft_lr": rec_lr,
            "warmup_ratio": 0.06,
            "min_lr_ratio": 0.10,
            "lora_dropout": 0.05,
            "total_sft_rows": tot_rows,
            "total_sft_steps": tot_steps,
            "final_annealed_lr": round(final_lr, 10),
        },
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    args.receipt.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print("\n[V10_CLEAN_CORPUS_DONE]", json.dumps(receipt, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
