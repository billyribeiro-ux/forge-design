#!/usr/bin/env python3
"""Deliverable 1: Exhaustive Forensic Audit of `release_v6_run` Failures & `release_v3` Replay Pool.

Produces:
  1. `data/release_v7/forensic_v6_failure_audit.json`
     Complete classification of 100% of static & runtime failures across all 60 prompts
     in `exports/release_v6_run/promotion_eval_ep1_00_patched/per_prompt_results.jsonl`.
  2. `data/release_v7/v3_replay_compiler_audit.json`
     Exact `sandbox_v2` static gate (`svelte-check --tsgo --tsconfig ./tsconfig.json --threshold warning`,
     `vp lint --deny-warnings src`, `vp build`) + `SAKAE_LOCK.json` scanner across 100% of rows
     (`1,457` rows) in `data/release_v3/train.jsonl`, with a strict `keep` vs `purge` decision
     for every row.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
SANDBOX_DIR = ROOT / "sandbox_v2"
OUT_DIR = ROOT / "data" / "release_v7"
V3_TRAIN_PATH = ROOT / "data" / "release_v3" / "train.jsonl"
V6_RESULTS_PATH = ROOT / "exports" / "release_v6_run" / "promotion_eval_ep1_00_patched" / "per_prompt_results.jsonl"
V6_RECEIPT_PATH = ROOT / "exports" / "release_v6_run" / "promotion_eval_ep1_00_patched" / "suite_receipt.json"
IMAGE_ROOT = ROOT / "lanes" / "d6_vlm_visual_elevation"

for p in (str(ROOT / "evals"), str(ROOT / "verifiers")):
    if p not in sys.path:
        sys.path.insert(0, p)

from design_promotion_gate_v2 import load_sakae_policy_lock, scan_outputs_against_sakae_lock  # noqa: E402
from design_hygiene_gate import audit_files  # noqa: E402
from run_promotion_suite import extract_files  # noqa: E402

EXTRA_PATHS = [
    str(Path.home() / ".local/share/vite-plus/bin"),
    str(Path.home() / ".local/share/mise/shims"),
    "/opt/homebrew/bin",
    "/usr/local/bin",
]

FENCE_RE = re.compile(r"```([a-zA-Z0-9_-]*)(?:[^\n]*)\n(.*?)```", re.S)
ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def _strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text or "")


def _extract_sc_diagnostics(raw_text: str) -> list[str]:
    clean = _strip_ansi(raw_text)
    out: list[str] = []
    for raw_ln in clean.splitlines():
        ln = raw_ln.strip()
        if not ln:
            continue
        if ln.startswith(("Error:", "Warn:")) or "https://svelte.dev/e/" in ln:
            norm = re.sub(r"src/App\.svelte:\d+:\d+", "src/App.svelte:L:C", ln)
            norm = re.sub(r"'[^']{1,48}'", "'<id>'", norm)
            norm = re.sub(r'"[^"]{1,48}"', '"<id>"', norm)
            out.append(norm[:160])
    return out


def _extract_lint_diagnostics(raw_text: str) -> list[str]:
    clean = _strip_ansi(raw_text)
    out: list[str] = []
    for raw_ln in clean.splitlines():
        ln = raw_ln.strip()
        if not ln or ln.startswith(("Found ", "Finished in ", "note:", "Svelte config found")):
            continue
        if ln.startswith(("× ", "! ", "⚠ ")) or "eslint(" in ln or "typescript(" in ln or "oxlint(" in ln:
            norm = re.sub(r"`[^`]{1,40}`", "`<id>`", ln)
            norm = re.sub(r"'[^']{1,40}'", "'<id>'", norm)
            out.append(norm[:160])
    return out


def _build_env() -> dict[str, str]:
    env = os.environ.copy()
    path_parts = [p for p in EXTRA_PATHS if Path(p).exists()] + [env.get("PATH", "")]
    env["PATH"] = ":".join(path_parts)
    env["CI"] = "1"
    return env


def audit_v6_failures() -> dict[str, Any]:
    rows = [json.loads(line) for line in V6_RESULTS_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    receipt = json.loads(V6_RECEIPT_PATH.read_text(encoding="utf-8"))

    by_bench: dict[str, dict[str, Any]] = {}
    reason_counts: Counter[str] = Counter()
    normalized_reason_counts: Counter[str] = Counter()
    sakae_counts: Counter[str] = Counter()
    per_prompt: list[dict[str, Any]] = []

    for r in rows:
        bench = str(r.get("bench") or "unknown")
        bstat = by_bench.setdefault(bench, {"total": 0, "passed": 0, "failed": 0, "reasons": Counter()})
        bstat["total"] += 1
        passed = bool(r.get("verify_passed")) and not (r.get("sakae_violations") or {})
        if passed:
            bstat["passed"] += 1
        else:
            bstat["failed"] += 1

        reasons = list(r.get("failure_reasons") or [])
        for reason in reasons:
            reason_counts[reason] += 1
            bstat["reasons"][reason] += 1
            # Normalize parameterized failure reasons like leaked_rafs:1, low_apca_body:56.3
            norm = reason.split(":", 1)[0]
            if "Times" in reason or "font" in reason.lower():
                norm = "font_fallback_or_unloaded"
            normalized_reason_counts[norm] += 1

        sv = r.get("sakae_violations")
        if isinstance(sv, dict):
            for k, v in sv.items():
                if isinstance(v, list):
                    sakae_counts[k] += len(v)
                elif isinstance(v, int):
                    sakae_counts[k] += v
        elif isinstance(sv, list):
            for item in sv:
                sakae_counts[str(item)] += 1

        per_prompt.append({
            "bench": bench,
            "id": r.get("id"),
            "tier": r.get("tier"),
            "world": r.get("world"),
            "verify_passed": bool(r.get("verify_passed")),
            "sakae_violations": sv,
            "failure_reasons": reasons,
            "finish_reason": r.get("finish_reason"),
            "completion_tokens": r.get("completion_tokens"),
        })

    for bstat in by_bench.values():
        bstat["reasons"] = dict(bstat["reasons"].most_common())

    # GAP-3: Replay svelte-check --tsgo --threshold warning & vp lint on the failing v6 sample_outputs
    # to itemize the exact top 10 compiler & linter error/warning messages.
    sample_outputs = list(receipt.get("sample_outputs") or [])
    v6_jobs: list[tuple[int, str, dict[str, str]]] = []
    for idx, r in enumerate(rows):
        reasons = list(r.get("failure_reasons") or [])
        if any(x in ("static_svelte_check_failed", "static_oxlint_failed", "static_vite_build_failed") for x in reasons):
            if idx < len(sample_outputs):
                ef = extract_files(sample_outputs[idx])
                if "src/App.svelte" in ef:
                    v6_jobs.append((idx, str(r.get("id") or f"v6_{idx}"), ef))

    sc_msg_counts: Counter[str] = Counter()
    lint_msg_counts: Counter[str] = Counter()
    per_prompt_errors: dict[str, dict[str, Any]] = {}
    if v6_jobs:
        workers = 8
        chunk_size = max(1, (len(v6_jobs) + workers - 1) // workers)
        batches = [v6_jobs[i : i + chunk_size] for i in range(0, len(v6_jobs), chunk_size)]
        with ProcessPoolExecutor(max_workers=min(workers, len(batches))) as ex:
            for fut in as_completed([ex.submit(_compile_batch_worker, b) for b in batches]):
                for res in fut.result():
                    pid = res["id"]
                    sc_lines = _extract_sc_diagnostics(res.get("sc_err") or "")
                    lint_lines = _extract_lint_diagnostics(res.get("lint_err") or "")
                    for norm_ln in sc_lines[:10]:
                        sc_msg_counts[norm_ln] += 1
                    for norm_ln in lint_lines[:10]:
                        lint_msg_counts[norm_ln] += 1
                    per_prompt_errors[pid] = {
                        "svelte_check_ok": res["svelte_check_ok"],
                        "vp_lint_ok": res["vp_lint_ok"],
                        "vp_build_ok": res["vp_build_ok"],
                        "sc_sample": sc_lines[:5],
                        "lint_sample": lint_lines[:5],
                    }

    return {
        "schema": "forge-design-v7-forensic-v6-audit-v1",
        "source_results": str(V6_RESULTS_PATH),
        "total_prompts": len(rows),
        "total_passed": sum(1 for r in rows if r.get("verify_passed")),
        "total_failed": sum(1 for r in rows if not r.get("verify_passed")),
        "suite_metrics": {
            "vlm_visual_fidelity_score": (receipt.get("metrics") or {}).get("vlm_visual_fidelity_score", receipt.get("vlm_visual_fidelity_score")),
            "slop_centroid_cosine": (receipt.get("metrics") or {}).get("slop_centroid_cosine", receipt.get("slop_centroid_cosine")),
            "legacy_sk2_svelte4_violations": (receipt.get("metrics") or {}).get("legacy_sk2_svelte4_violations", receipt.get("legacy_sk2_svelte4_violations")),
            "tailwind_violations": (receipt.get("metrics") or {}).get("tailwind_violations", receipt.get("tailwind_violations")),
            "lucide_violations": (receipt.get("metrics") or {}).get("lucide_violations", receipt.get("lucide_violations")),
            "leaked_rafs_after_unmount": (receipt.get("metrics") or {}).get("leaked_rafs_after_unmount", receipt.get("leaked_rafs_after_unmount")),
        },
        "by_benchmark": by_bench,
        "failure_reason_counts_exact": dict(reason_counts.most_common()),
        "failure_reason_counts_normalized": dict(normalized_reason_counts.most_common()),
        "sakae_violation_counts": dict(sakae_counts.most_common()),
        "top_10_svelte_check_errors": [{"message": m, "count": c} for m, c in sc_msg_counts.most_common(10)],
        "top_10_oxlint_errors": [{"message": m, "count": c} for m, c in lint_msg_counts.most_common(10)],
        "v6_static_replayed_count": len(v6_jobs),
        "per_prompt_compiler_diagnostics": per_prompt_errors,
        "per_prompt": per_prompt,
    }


def extract_row_code_and_text(row: dict[str, Any]) -> tuple[dict[str, str], str]:
    """Extract all code files (from tool_calls or fenced blocks) and concatenated assistant text."""
    files: dict[str, str] = {}
    asst_chunks: list[str] = []
    for m in row.get("messages") or []:
        if m.get("role") != "assistant":
            continue
        content = m.get("content")
        if isinstance(content, str) and content.strip():
            asst_chunks.append(content)
            for m_blk in FENCE_RE.finditer(content):
                lang = (m_blk.group(1) or "").lower()
                body = m_blk.group(2)
                if lang == "svelte" or ("<script" in body and ("<style" in body or "<main" in body or "<div" in body or "<section" in body)):
                    if "// src/routes/" in body or "// package.json" in body:
                        files.setdefault("src/routes/+page.svelte", body.strip() + "\n")
                    else:
                        files.setdefault("src/App.svelte", body.strip() + "\n")
                elif lang in ("ts", "typescript", "js", "javascript", "css") and len(body.strip()) >= 40:
                    ext = "css" if lang == "css" else "ts"
                    files.setdefault(f"snippet_{len(files)}.{ext}", body.strip() + "\n")
                elif "// package.json" in body or "// src/" in body or "<script" in body:
                    files.setdefault(f"multi_scaffold_{len(files)}.svelte", body.strip() + "\n")
        for tc in (m.get("tool_calls") or []):
            fn = tc.get("function") or {}
            name = fn.get("name")
            args = fn.get("arguments")
            if isinstance(args, str):
                asst_chunks.append(args)
                try:
                    args = json.loads(args)
                except Exception:
                    args = {}
            elif isinstance(args, dict):
                asst_chunks.append(json.dumps(args))
            if name in ("write_file", "create_file", "edit_file") and isinstance(args, dict):
                p = args.get("path") or args.get("file_path")
                c = args.get("content") or args.get("replacement")
                if p and isinstance(c, str) and p.endswith((".svelte", ".ts", ".css", ".js")):
                    files[str(p).lstrip("./")] = c.strip() + "\n"
    return files, "\n".join(asst_chunks)


def _resolve_image_exists(img_path: str) -> bool:
    p = Path(img_path)
    if p.is_file():
        return True
    if (ROOT / img_path).is_file():
        return True
    if (IMAGE_ROOT / img_path).is_file():
        return True
    return False


def _compile_batch_worker(batch: list[tuple[int, str, dict[str, str]]]) -> list[dict[str, Any]]:
    """Run exact sandbox_v2 static gate (`svelte-check --tsgo --threshold warning`, `vp lint`, `vp build`)
    on a batch of single-file `src/App.svelte` candidates using one APFS CoW sandbox clone per worker."""
    env = _build_env()
    tmp_root = Path(tempfile.mkdtemp(prefix="v7_v3audit_"))
    work_dir = tmp_root / "sandbox"
    results: list[dict[str, Any]] = []
    try:
        # APFS copy-on-write clone of sandbox_v2
        cp_res = subprocess.run(["cp", "-cR", str(SANDBOX_DIR), str(work_dir)], capture_output=True, text=True)
        if cp_res.returncode != 0:
            shutil.copytree(SANDBOX_DIR, work_dir)
        orig_app = (work_dir / "src" / "App.svelte").read_text(encoding="utf-8") if (work_dir / "src" / "App.svelte").exists() else ""
        orig_css = (work_dir / "src" / "app.css").read_text(encoding="utf-8") if (work_dir / "src" / "app.css").exists() else None

        sc_bin = str(work_dir / "node_modules" / ".bin" / "svelte-check")
        for idx, row_id, files in batch:
            app_path = work_dir / "src" / "App.svelte"
            css_path = work_dir / "src" / "app.css"
            app_path.write_text(files["src/App.svelte"], encoding="utf-8")
            if "src/app.css" in files:
                css_path.write_text(files["src/app.css"], encoding="utf-8")
            elif orig_css is not None:
                css_path.write_text(orig_css, encoding="utf-8")

            sc_ok = False
            lint_ok = False
            build_ok = False
            sc_err = ""
            lint_err = ""
            build_err = ""

            p_sc = subprocess.run(
                [sc_bin, "--tsgo", "--tsconfig", "./tsconfig.json", "--threshold", "warning"],
                cwd=str(work_dir),
                env=env,
                capture_output=True,
                text=True,
                timeout=60,
            )
            sc_ok = p_sc.returncode == 0
            if not sc_ok:
                sc_err = _strip_ansi((p_sc.stdout or "") + "\n" + (p_sc.stderr or "")).strip()[:4000]

            p_lint = subprocess.run(
                ["vp", "lint", "--deny-warnings", "src"],
                cwd=str(work_dir),
                env=env,
                capture_output=True,
                text=True,
                timeout=60,
            )
            lint_ok = p_lint.returncode == 0
            if not lint_ok:
                lint_err = _strip_ansi((p_lint.stdout or "") + "\n" + (p_lint.stderr or "")).strip()[:4000]

            p_build = subprocess.run(
                ["vp", "build"],
                cwd=str(work_dir),
                env=env,
                capture_output=True,
                text=True,
                timeout=60,
            )
            build_ok = p_build.returncode == 0
            if not build_ok:
                build_err = _strip_ansi((p_build.stdout or "") + "\n" + (p_build.stderr or "")).strip()[:2000]

            results.append({
                "idx": idx,
                "id": row_id,
                "svelte_check_ok": sc_ok,
                "vp_lint_ok": lint_ok,
                "vp_build_ok": build_ok,
                "static_all_ok": sc_ok and lint_ok and build_ok,
                "sc_err": sc_err,
                "lint_err": lint_err,
                "build_err": build_err,
            })

            # Restore clean state
            app_path.write_text(orig_app, encoding="utf-8")
            if orig_css is not None:
                css_path.write_text(orig_css, encoding="utf-8")
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)
    return results


def audit_v3_replay_pool(workers: int = 8) -> dict[str, Any]:
    t0 = time.perf_counter()
    sakae_lock = load_sakae_policy_lock()
    rows = [json.loads(line) for line in V3_TRAIN_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]

    row_meta: list[dict[str, Any]] = []
    compile_jobs: list[tuple[int, str, dict[str, str]]] = []

    for idx, row in enumerate(rows):
        row_id = str(row.get("id") or f"v3_row_{idx}")
        bucket = str(row.get("eval_bucket") or "unknown")
        images = list(row.get("images") or [])
        missing_images = [img for img in images if not _resolve_image_exists(str(img))]
        files, asst_text = extract_row_code_and_text(row)
        svelte_files = [k for k in files if k.endswith(".svelte")]

        # SAKAE_LOCK scan on assistant output
        sakae_hits = scan_outputs_against_sakae_lock([asst_text], sakae_lock)
        sakae_fail = len(sakae_hits) > 0

        # Hygiene gate on extracted code files
        hygiene_fail = False
        hygiene_reasons: list[str] = []
        if files:
            h_res = audit_files(files)
            if not h_res.get("passed", True):
                hygiene_fail = True
                hygiene_reasons = list(h_res.get("reasons") or h_res.get("violations") or ["hygiene_failed"])[:5]

        if not files:
            kind = "no_code"
        elif "src/App.svelte" in files and len(svelte_files) == 1 and all(k in ("src/App.svelte", "src/app.css") for k in files):
            kind = "single_file_app"
            compile_jobs.append((idx, row_id, files))
        elif svelte_files:
            kind = "multi_file_or_kit"
        else:
            kind = "css_or_ts_only"

        row_meta.append({
            "idx": idx,
            "id": row_id,
            "eval_bucket": bucket,
            "lane": row.get("lane"),
            "kind": kind,
            "n_files": len(files),
            "n_images": len(images),
            "missing_images": missing_images,
            "sakae_fail": sakae_fail,
            "sakae_violations": sakae_hits[:5],
            "hygiene_fail": hygiene_fail,
            "hygiene_reasons": hygiene_reasons,
        })

    print(f"[v3-audit] Total rows={len(rows)}, single-file compiler jobs={len(compile_jobs)} across {workers} workers...", flush=True)

    compile_map: dict[int, dict[str, Any]] = {}
    if compile_jobs:
        chunk_size = max(1, (len(compile_jobs) + workers - 1) // workers)
        batches = [compile_jobs[i : i + chunk_size] for i in range(0, len(compile_jobs), chunk_size)]
        with ProcessPoolExecutor(max_workers=min(workers, len(batches))) as ex:
            futs = [ex.submit(_compile_batch_worker, b) for b in batches]
            for fut in as_completed(futs):
                for res in fut.result():
                    compile_map[res["idx"]] = res

    # Finalize keep/purge decisions
    # HARD RULE:
    #   - Any row with missing images -> PURGE
    #   - Any row failing SAKAE_LOCK -> PURGE
    #   - Any single_file_app row failing svelte-check/vp-lint/vp-build OR hygiene -> PURGE
    #   - Any multi_file_or_kit or css_or_ts_only row -> PURGE if unverified code (cannot prove sandbox_v2 compilation!)
    #     Wait: non-code rows (pure VLM critique / read-only analysis) that pass SAKAE_LOCK & have all images on disk -> KEEP!
    verdict_counts: Counter[str] = Counter()
    purge_reasons: Counter[str] = Counter()
    bucket_kept: Counter[str] = Counter()
    bucket_purged: Counter[str] = Counter()
    single_file_stats = Counter()

    per_row_out: list[dict[str, Any]] = []
    for meta in row_meta:
        idx = meta["idx"]
        kind = meta["kind"]
        reasons: list[str] = []

        if meta["missing_images"]:
            reasons.append("missing_images")
        if meta["sakae_fail"]:
            reasons.append("sakae_lock_violation")
        if meta["hygiene_fail"]:
            reasons.append("design_hygiene_violation")

        comp = compile_map.get(idx)
        if kind == "single_file_app":
            assert comp is not None
            single_file_stats["total"] += 1
            if not comp["svelte_check_ok"]:
                reasons.append("static_svelte_check_failed")
                single_file_stats["svelte_check_failed"] += 1
            if not comp["vp_lint_ok"]:
                reasons.append("static_vp_lint_failed")
                single_file_stats["vp_lint_failed"] += 1
            if not comp["vp_build_ok"]:
                reasons.append("static_vp_build_failed")
                single_file_stats["vp_build_failed"] += 1
            if comp["static_all_ok"] and not reasons:
                single_file_stats["all_passed"] += 1
        elif kind in ("multi_file_or_kit", "css_or_ts_only"):
            # Uncompiled multi-file / partial snippet code from v3 is NOT sandbox_v2 compiler-verified
            reasons.append("uncompiled_multifile_or_snippet_v3_code")

        decision = "keep" if not reasons else "purge"
        verdict_counts[decision] += 1
        if decision == "keep":
            bucket_kept[meta["eval_bucket"]] += 1
        else:
            bucket_purged[meta["eval_bucket"]] += 1
            for r in reasons:
                purge_reasons[r] += 1

        rec = {
            **meta,
            "decision": decision,
            "purge_reasons": reasons,
        }
        if comp is not None:
            rec["compiler"] = {
                "svelte_check_ok": comp["svelte_check_ok"],
                "vp_lint_ok": comp["vp_lint_ok"],
                "vp_build_ok": comp["vp_build_ok"],
                "sc_err": comp["sc_err"][:240],
                "lint_err": comp["lint_err"][:240],
                "build_err": comp["build_err"][:240],
            }
        per_row_out.append(rec)

    elapsed_s = round(time.perf_counter() - t0, 2)
    return {
        "schema": "forge-design-v7-v3-replay-compiler-audit-v1",
        "source_train_jsonl": str(V3_TRAIN_PATH),
        "total_rows": len(rows),
        "elapsed_s": elapsed_s,
        "verdict_counts": dict(verdict_counts),
        "purge_rate_pct": round(100.0 * verdict_counts["purge"] / max(1, len(rows)), 2),
        "single_file_compiler_stats": dict(single_file_stats),
        "single_file_poison_rate_pct": round(
            100.0 * (single_file_stats["total"] - single_file_stats["all_passed"]) / max(1, single_file_stats["total"]),
            2,
        ),
        "bucket_kept": dict(bucket_kept),
        "bucket_purged": dict(bucket_purged),
        "purge_reason_counts": dict(purge_reasons.most_common()),
        "kept_ids": [r["id"] for r in per_row_out if r["decision"] == "keep"],
        "per_row": per_row_out,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    v6_only = "--v6-only" in sys.argv
    v6_audit = audit_v6_failures()
    v6_out = OUT_DIR / "forensic_v6_failure_audit.json"
    v6_out.write_text(json.dumps(v6_audit, indent=2) + "\n", encoding="utf-8")
    print(
        f"[v6-audit] Wrote {v6_out} ({v6_audit['total_passed']}/{v6_audit['total_prompts']} passed, "
        f"replayed={v6_audit['v6_static_replayed_count']}, "
        f"top_sc={len(v6_audit['top_10_svelte_check_errors'])}, top_lint={len(v6_audit['top_10_oxlint_errors'])})",
        flush=True,
    )
    if v6_only:
        return

    v3_audit = audit_v3_replay_pool(workers=8)
    v3_out = OUT_DIR / "v3_replay_compiler_audit.json"
    v3_out.write_text(json.dumps(v3_audit, indent=2) + "\n", encoding="utf-8")
    print(
        f"[v3-audit] Wrote {v3_out} | kept={v3_audit['verdict_counts'].get('keep', 0)}/{v3_audit['total_rows']} "
        f"| purged={v3_audit['verdict_counts'].get('purge', 0)}/{v3_audit['total_rows']} "
        f"({v3_audit['purge_rate_pct']}%) | single-file pass={v3_audit['single_file_compiler_stats'].get('all_passed', 0)}/{v3_audit['single_file_compiler_stats'].get('total', 0)} "
        f"in {v3_audit['elapsed_s']}s",
        flush=True,
    )


if __name__ == "__main__":
    main()
