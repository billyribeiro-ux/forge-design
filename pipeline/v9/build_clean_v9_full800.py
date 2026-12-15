#!/usr/bin/env python3
"""Build & fail-closed verify the Full-Scale (~760-row, 1-Epoch, Zero-Overfit) Clean v9 Corpus
split into two preemption-proof 20-minute shards (Shard A + Shard B) + disjoint 32-row valid set.

Enforces 100% Google Principal Engineer fail-closed gates on every single row:
  - 0 legacy broken `v9_netnew_acp_continuation*` / `v9_netnew_acp_self_repair*` rows
  - 0 stale Svelte 5.59 rows
  - 0 Prettier CSS vertical bloat (keeps every single-shot app compact ~1,800-2,300 tokens -> 0 truncations)
  - 100% real `svelte@5.60.2` compiler (`0` errors, `0` warnings) + sequential `edit_file` replay
  - 0 poison (`#hex` in `<style>`, `border-radius > 2px`, `backdrop-filter`, bad OGL/Three/GSAP/LWC API)
  - 0 benchmark leakage (`canary_10`, `arena_briefs_20`, `arena_enterprise_20`)
  - 1.000x alpha-renamed unique code clusters
  - 0 empty `<think>`, 100% Qwen3.8 chat template + VLM PNG verification.
"""
from __future__ import annotations

import concurrent.futures
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path("/Users/billyribeiro/forge-design-27b")
DATA_V9_DIR = REPO_ROOT / "data" / "release_v9"
STAGING_DIR = DATA_V9_DIR / "staging"
SANDBOX_DIR = REPO_ROOT / "sandbox_v2"
MAX_BENCHMARK_5GRAM_JACCARD = 0.15

for _p in (str(REPO_ROOT / "pipeline" / "v9"), str(REPO_ROOT / "evals"), str(REPO_ROOT / "verifiers"), str(REPO_ROOT / "trainer")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from build_clean_v9_base import (  # noqa: E402
    BENCHMARK_PATHS,
    PROC_DIR,
    check_final_code_zero_poison,
    extract_and_replay_svelte_blocks,
    verify_all_svelte_blocks_with_real_compiler,
)
from common import (  # noqa: E402
    check_v9_policy,
    cluster_dedup_rows,
    extract_files_from_row,
    read_jsonl,
    validate_acp_row,
    write_jsonl,
)
from leakage_firewall import LeakageFirewall  # noqa: E402
from vlm_trajectory_format import encode_sft_example, load_qwen38_processor, verify_chat_template_pin  # noqa: E402


def _word_ngrams(text: str, n: int = 5) -> set[tuple[str, ...]]:
    toks = re.findall(r"[a-z0-9_]+", text.lower())
    if len(toks) < n:
        return set()
    return {tuple(toks[i : i + n]) for i in range(len(toks) - n + 1)}


def _row_user_text(row: dict[str, Any]) -> str:
    for m in row.get("messages", []):
        if m.get("role") == "user":
            c = m.get("content", "")
            if isinstance(c, str):
                return c
            if isinstance(c, list):
                return " ".join(str(pt.get("text", "")) for pt in c if isinstance(pt, dict))
    return ""


def _load_benchmark_5grams(benchmark_paths: list[Path]) -> list[tuple[str, str, set[tuple[str, ...]]]]:
    out: list[tuple[str, str, set[tuple[str, ...]]]] = []
    for bp in benchmark_paths:
        for r in read_jsonl(bp):
            txt = str(r.get("prompt") or r.get("brief") or "")
            if not txt:
                txt = _row_user_text(r)
            out.append((bp.name, str(r.get("id", "?")), _word_ngrams(txt, 5)))
    return out


def check_benchmark_5gram_jaccard(
    rows: list[dict[str, Any]],
    benchmark_paths: list[Path],
    *,
    threshold: float = MAX_BENCHMARK_5GRAM_JACCARD,
) -> tuple[float, list[tuple[str, float, str, str]]]:
    """Fail-closed 5-gram Jaccard anti-leakage gate against all eval benchmarks."""
    bench_ngs = _load_benchmark_5grams(benchmark_paths)
    max_j = 0.0
    leaks: list[tuple[str, float, str, str]] = []
    for r in rows:
        ng = _word_ngrams(_row_user_text(r), 5)
        if not ng:
            continue
        best_j = 0.0
        best_b = ("", "")
        for bfile, bid, bng in bench_ngs:
            if not bng:
                continue
            j = len(ng & bng) / len(ng | bng)
            if j > best_j:
                best_j = j
                best_b = (bfile, bid)
        if best_j > max_j:
            max_j = best_j
        if best_j >= threshold:
            leaks.append((str(r["id"]), round(best_j, 4), best_b[0], best_b[1]))
    return round(max_j, 4), leaks


def _extract_standalone_svelte_rows(rows: list[dict[str, Any]]) -> list[tuple[str, str]]:
    standalone: list[tuple[str, str]] = []
    for r in rows:
        mode = r.get("interaction_mode")
        if mode not in (None, "single_shot"):
            continue
        files = extract_files_from_row(r)
        svelte_files = {k: v for k, v in files.items() if k.endswith(".svelte")}
        is_kit = any(
            ("$app/" in v or "./$types" in v or ".remote" in v or "#lib/" in v or "$env/" in v)
            for v in svelte_files.values()
        ) or any(k.startswith("src/routes/") or k.endswith(".remote.ts") for k in files)
        if len(svelte_files) == 1 and not is_kit:
            standalone.append((str(r["id"]), next(iter(svelte_files.values()))))
    return standalone


def verify_standalone_tsgo_and_lint(
    rows: list[dict[str, Any]],
    *,
    max_workers: int = 6,
) -> dict[str, Any]:
    """Run real `svelte-check --tsgo --threshold warning` + `vp lint --deny-warnings src`
    on 100% of standalone single-shot `.svelte` rows in isolated temp copies of `sandbox_v2`.
    """
    standalone = _extract_standalone_svelte_rows(rows)
    if not standalone:
        return {"checked": 0, "passed": 0, "fails": []}

    def _run_chunk(chunk: list[tuple[str, str]]) -> tuple[int, list[dict[str, Any]]]:
        passed = 0
        fails: list[dict[str, Any]] = []
        env = os.environ.copy()
        env["PATH"] = (
            "/Users/billyribeiro/.vite-plus/bin:/Users/billyribeiro/.local/share/mise/installs/node/24.22.0/bin:"
            + env.get("PATH", "")
        )
        with tempfile.TemporaryDirectory(prefix="v9_tsgo_lint_") as td:
            sb = Path(td) / "sandbox_v2"
            sb.mkdir()
            for item in ("package.json", "tsconfig.json", "vite.config.ts", "index.html", "public"):
                src = SANDBOX_DIR / item
                if src.is_dir():
                    shutil.copytree(src, sb / item)
                elif src.is_file():
                    shutil.copy2(src, sb / item)
            os.symlink(SANDBOX_DIR / "node_modules", sb / "node_modules")
            shutil.copytree(SANDBOX_DIR / "src", sb / "src")
            sc_bin = str(sb / "node_modules" / ".bin" / "svelte-check")
            vp_bin = shutil.which("vp", path=env["PATH"]) or "/Users/billyribeiro/.vite-plus/bin/vp"

            for rid, code in chunk:
                (sb / "src" / "App.svelte").write_text(code, encoding="utf-8")
                p_sc = subprocess.run(
                    [sc_bin, "--tsgo", "--tsconfig", "./tsconfig.json", "--threshold", "warning"],
                    cwd=sb,
                    capture_output=True,
                    text=True,
                    env=env,
                )
                p_lint = subprocess.run(
                    [vp_bin, "lint", "--deny-warnings", "src"],
                    cwd=sb,
                    capture_output=True,
                    text=True,
                    env=env,
                )
                if p_sc.returncode != 0 or p_lint.returncode != 0:
                    fails.append(
                        {
                            "id": rid,
                            "svelte_check_rc": p_sc.returncode,
                            "svelte_check_out": (p_sc.stdout + "\n" + p_sc.stderr).strip()[:400],
                            "vp_lint_rc": p_lint.returncode,
                            "vp_lint_out": (p_lint.stdout + "\n" + p_lint.stderr).strip()[:400],
                        }
                    )
                else:
                    passed += 1
        return passed, fails

    n_workers = min(max_workers, len(standalone))
    chunks = [standalone[i::n_workers] for i in range(n_workers)]
    total_passed = 0
    all_fails: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=n_workers) as ex:
        for p_cnt, f_list in ex.map(_run_chunk, chunks):
            total_passed += p_cnt
            all_fails.extend(f_list)
    return {"checked": len(standalone), "passed": total_passed, "fails": all_fails}


def _filter_source_clean(rows: list[dict[str, Any]], *, skip_policy: bool = False) -> list[dict[str, Any]]:
    if not rows:
        return []
    blks, rerrs = extract_and_replay_svelte_blocks(rows)
    bad = {e.split(":")[0] for e in rerrs}
    if blks:
        cr = verify_all_svelte_blocks_with_real_compiler(blks)
        for f in cr["fails"]:
            bad.add(f["id"].split(":")[0])
        for w in cr["warns"]:
            bad.add(w["id"].split(":")[0])
        for b in blks:
            if check_final_code_zero_poison(b["code"], row_id=b["id"]):
                bad.add(b["id"].split(":")[0])
    out = []
    for r in rows:
        if r["id"] in bad:
            continue
        if not skip_policy and check_v9_policy(r):
            continue
        if validate_acp_row(r):
            continue
        out.append(r)
    return out


def main() -> int:
    t0 = time.perf_counter()
    verify_chat_template_pin(PROC_DIR)
    proc = load_qwen38_processor(PROC_DIR)
    rng = random.Random(20261212)

    # Keep the exact disjoint 32-row held-out valid set IDs locked!
    valid_path = DATA_V9_DIR / "valid_sft_clean_v9.jsonl"
    valid_rows = read_jsonl(valid_path)
    valid_ids = {str(r["id"]) for r in valid_rows}

    # 1. ALL 174 compact live-verified Pillar 1 TS7 apps (excluding valid IDs)
    p1_files = [
        "compact_ts7_mastery.jsonl", "pack_gsap_ts7.jsonl", "pack_lwc_ts7.jsonl",
        "pack_ogl_strict_ts7.jsonl", "pack_raf_editorial_ts7.jsonl", "pack_webgl_ts7.jsonl",
        "rest_em_onpolicy_pass.jsonl",
        "pack_gsap_editorial_v2.jsonl", "pack_ogl_webgl2_v2.jsonl", "pack_three_stage_v2.jsonl", "pack_lwc_raf_v2.jsonl",
        "pack_attach_motion_ts7.jsonl", "pack_implicit_t1_editorial.jsonl", "pack_implicit_t2_instruments.jsonl",
        "pack_dark_webgl_bulletproof.jsonl", "pack_lwc_gsap_bulletproof.jsonl",
    ]
    p1_rows: list[dict[str, Any]] = []
    for fn in p1_files:
        p1_rows.extend(r for r in read_jsonl(STAGING_DIR / fn) if str(r["id"]) not in valid_ids)
    p1_rows = _filter_source_clean(p1_rows)

    # 2. Compiler-verified ACP (24 handoff + 24 repair) + 28 official SvelteKit 3.5.2 gold
    p3_handoff = _filter_source_clean([r for r in read_jsonl(STAGING_DIR / "pack_acp_handoff_verified.jsonl") if str(r["id"]) not in valid_ids])
    p3_repair = _filter_source_clean([r for r in read_jsonl(STAGING_DIR / "pack_acp_repair_verified.jsonl") if str(r["id"]) not in valid_ids], skip_policy=True)
    p4_gold = _filter_source_clean([r for r in read_jsonl(STAGING_DIR / "pack_sveltekit35_gold.jsonl") if str(r["id"]) not in valid_ids])

    # 3. 100%-clean compiler+zero-poison verified rows from train_sft_mix.jsonl (NO legacy broken ACP, NO stale 5.59)
    full_v9 = [r for r in read_jsonl(DATA_V9_DIR / "train_sft_mix.jsonl") if str(r["id"]) not in valid_ids]
    extra_code_srcs = {
        "salvaged_studio_drops",
        "salvaged_inbox_studio_drops",
        "salvaged_dec3_motion",
        "salvaged_v8_gold_37",
        "v9_netnew_motion_webgl",
        "v9_netnew_t0_enterprise",
        "v9_netnew_sveltekit35_valibot",
        "lanes_d4_scroll_dataviz",
        "lanes_d5_webgl_3d",
        "v9_netnew_kit35_official",
        "v9_netnew_svelte560_official",
    }
    extra_code = _filter_source_clean([r for r in full_v9 if r.get("source") in extra_code_srcs])

    # Cap plan/escalation cleanly so Svelte/TS7/Motion/WebGL dominates supervised tokens!
    p3_plan = _filter_source_clean([r for r in full_v9 if r.get("source") in {"v9_netnew_acp_plan_mode", "v9_netnew_acp_plan_ext"} and r["id"] != "v9_acp_plan_05_st_gallen_type_3"])
    rng.shuffle(p3_plan)
    p3_plan = p3_plan[:40]
    p3_esc = _filter_source_clean([r for r in full_v9 if r.get("source") in {"v9_netnew_acp_escalation", "v9_netnew_acp_escalation_ext"}])
    rng.shuffle(p3_esc)
    p3_esc = p3_esc[:40]

    # VLM: use all 1:1 VLM rows whose PNGs exist on disk (preferring cached PNGs first!)
    vlm_pool = [
        r for r in full_v9
        if r.get("source") in {"v9_netnew_vlm_studio_1to1", "v9_netnew_vlm_dec3_1to1", "v9_netnew_vlm_t0_enterprise"}
    ]
    rng.shuffle(vlm_pool)
    p2_vlm = vlm_pool[:140]

    # Combine & deduplicate non-VLM code rows (1.000x unique clusters)
    non_vlm_raw = p1_rows + extra_code + p3_handoff + p3_repair + p3_plan + p3_esc + p4_gold
    seen: set[str] = set()
    non_vlm_uniq: list[dict[str, Any]] = []
    for r in non_vlm_raw:
        if r["id"] not in seen:
            seen.add(r["id"])
            non_vlm_uniq.append(r)
    non_vlm_dedup, dedup_stats = cluster_dedup_rows(non_vlm_uniq, threshold=0.70, max_per_cluster=1)
    train_rows = non_vlm_dedup + p2_vlm
    rng.shuffle(train_rows)

    # Final fail-closed gates across 100% of train_rows
    blks, rerrs = extract_and_replay_svelte_blocks(train_rows)
    assert not rerrs, f"REPLAY_ERRS: {rerrs[:5]}"
    cr = verify_all_svelte_blocks_with_real_compiler(blks)
    assert cr["fail_count"] == 0 and cr["warn_count"] == 0, f"COMPILER_FAIL: {cr['fails'][:3]} {cr['warns'][:3]}"
    poison = [b["id"] for b in blks if check_final_code_zero_poison(b["code"], row_id=b["id"])]
    assert not poison, f"POISON: {poison[:5]}"

    fw = LeakageFirewall(BENCHMARK_PATHS, n=6, benchmark_fail_threshold=0.55)
    lrep = fw.check_corpus(train_rows, check_intra_clones=False)
    assert len(lrep["leaks"]) == 0 and len(lrep["entity_leaks"]) == 0, f"LEAK: {lrep}"

    # Strict 5-gram Jaccard < 0.15 anti-leakage gate against canary_10 / arena_briefs_20 / arena_enterprise_20
    max_5gram_j, leaks_5gram = check_benchmark_5gram_jaccard(
        train_rows, BENCHMARK_PATHS, threshold=MAX_BENCHMARK_5GRAM_JACCARD
    )
    assert len(leaks_5gram) == 0 and max_5gram_j < MAX_BENCHMARK_5GRAM_JACCARD, (
        f"5GRAM_BENCHMARK_LEAK (max={max_5gram_j}): {leaks_5gram[:5]}"
    )

    # Real `svelte-check --tsgo --threshold warning` + `vp lint --deny-warnings src` gate on standalone apps
    tsgo_lint_rep = verify_standalone_tsgo_and_lint(train_rows)
    assert len(tsgo_lint_rep["fails"]) == 0, f"TSGO_LINT_FAIL: {tsgo_lint_rep['fails'][:5]}"

    sup_toks = 0
    vlm_imgs: set[str] = set()
    buckets: Counter[str] = Counter()
    srcs: Counter[str] = Counter()
    for r in train_rows + valid_rows:
        enc = encode_sft_example(proc, r, max_seq_len=16384, image_root=REPO_ROOT, require_nonempty_think=True)
        if str(r["id"]) not in valid_ids:
            sup_toks += int(enc["supervised_token_count"])
            buckets[str(r.get("eval_bucket"))] += 1
            srcs[str(r.get("source"))] += 1
        for m in r["messages"]:
            c = m.get("content")
            if isinstance(c, list):
                for pt in c:
                    if pt.get("type") == "image":
                        rel = str(pt["image"])
                        assert (REPO_ROOT / rel).is_file(), f"Missing PNG: {rel}"
                        vlm_imgs.add(rel)

    # Stratify into 2 balanced preemption-proof 20-min shards (Shard A & Shard B)
    by_b: dict[str, list[dict[str, Any]]] = {}
    for r in train_rows:
        by_b.setdefault(str(r.get("eval_bucket")), []).append(r)
    shard_a: list[dict[str, Any]] = []
    shard_b: list[dict[str, Any]] = []
    for b, brows in sorted(by_b.items()):
        mid = len(brows) // 2
        shard_a.extend(brows[:mid])
        shard_b.extend(brows[mid:])
    rng.shuffle(shard_a)
    rng.shuffle(shard_b)

    out_full = DATA_V9_DIR / "train_sft_clean_full800_v9.jsonl"
    out_a = DATA_V9_DIR / "train_sft_clean_full800_shardA.jsonl"
    out_b = DATA_V9_DIR / "train_sft_clean_full800_shardB.jsonl"
    write_jsonl(out_full, train_rows)
    write_jsonl(out_a, shard_a)
    write_jsonl(out_b, shard_b)
    Path("/tmp/v9_full800_vlm_pngs.txt").write_text("\n".join(sorted(vlm_imgs)) + "\n", encoding="utf-8")

    receipt = {
        "schema": "forge-design-v9-clean-full800-v1",
        "train_rows": len(train_rows),
        "shard_a_rows": len(shard_a),
        "shard_b_rows": len(shard_b),
        "steps_per_shard_ga8": (len(shard_a) + 7) // 8,
        "valid_rows": len(valid_rows),
        "total_supervised_tokens": sup_toks,
        "blocks_compiled": cr["total"],
        "compiler_errors": 0,
        "compiler_warnings": 0,
        "standalone_tsgo_lint_checked": tsgo_lint_rep["checked"],
        "standalone_tsgo_lint_passed": tsgo_lint_rep["passed"],
        "standalone_tsgo_lint_fails": len(tsgo_lint_rep["fails"]),
        "max_benchmark_5gram_jaccard": max_5gram_j,
        "edit_replay_errors": 0,
        "poison_rows": 0,
        "clone_stats": dedup_stats,
        "unique_vlm_pngs": len(vlm_imgs),
        "buckets": dict(buckets),
        "top_sources": dict(srcs.most_common(12)),
        "shard_a_sha256": hashlib.sha256(out_a.read_bytes()).hexdigest(),
        "shard_b_sha256": hashlib.sha256(out_b.read_bytes()).hexdigest(),
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    (REPO_ROOT / "exports" / "release_v9_run" / "V9_CLEAN_FULL800_RECEIPT.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print("[V9_CLEAN_FULL800_READY]", json.dumps(receipt, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
