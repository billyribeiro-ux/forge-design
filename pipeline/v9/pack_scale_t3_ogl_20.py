#!/usr/bin/env python3
"""Author & 100% live-verify 20 diverse T3 OGL WebGL2 Custom GLSL Shader Svelte 5.60 / TS7 / OKLCH apps.

Writes `/Users/billyribeiro/forge-design-27b/data/release_v9/staging/pack_scale_t3_ogl_20.jsonl`.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

REPO_ROOT = Path("/Users/billyribeiro/forge-design-27b")
STAGING_DIR = REPO_ROOT / "data" / "release_v9" / "staging"
OUT_PATH = STAGING_DIR / "pack_scale_t3_ogl_20.jsonl"
TRAIN_CLEAN_PATH = REPO_ROOT / "data" / "release_v9" / "train_v9_nuclear_clean.jsonl"
BENCHMARK_PATHS = [
    REPO_ROOT / "evals" / "canary_10.jsonl",
    REPO_ROOT / "evals" / "arena_briefs_20.jsonl",
    REPO_ROOT / "evals" / "arena_enterprise_20.jsonl",
    REPO_ROOT / "evals" / "motion_filmstrip_bench_20.jsonl",
]

for _p in (
    str(REPO_ROOT / "pipeline" / "v9"),
    str(REPO_ROOT / "evals"),
    str(REPO_ROOT / "verifiers"),
    str(REPO_ROOT / "trainer"),
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from common import (  # noqa: E402
    check_v9_policy,
    extract_files_from_row,
    row_code_signature,
    shingle_jaccard,
    write_jsonl,
)
from design_promotion_gate_v2 import (  # noqa: E402
    load_sakae_policy_lock,
    scan_outputs_against_sakae_lock,
)
from leakage_firewall import LeakageFirewall  # noqa: E402
from pack_scale_t3_ogl_20_part1 import build_part1_rows  # noqa: E402
from pack_scale_t3_ogl_20_part2 import build_part2_rows  # noqa: E402
from run_promotion_suite import SYSTEM_PROMPT  # noqa: E402
from visual_kinematics_verifier import verify_candidate  # noqa: E402

HEX_IN_STYLE_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b")
STYLE_RE = re.compile(r"<style\b[^>]*>(.*?)</style>", re.S | re.I)


def _audit_ogl_ts7_contract(rid: str, code: str) -> list[str]:
    errs: list[str] = []
    if "renderer.canvas" in code:
        errs.append(f"{rid}: uses forbidden renderer.canvas")
    if "gl.canvas" not in code:
        errs.append(f"{rid}: missing gl.canvas")
    if ".stage :global(canvas)" not in code:
        errs.append(f"{rid}: missing .stage :global(canvas)")
    if re.search(r"\.stage\s+canvas\b", code):
        errs.append(f"{rid}: uses forbidden unused .stage canvas selector")
    if "const host = hostEl" not in code:
        errs.append(f"{rid}: missing const host = hostEl capture")
    for req in ("cancelAnimationFrame", "ro.disconnect()", "WEBGL_lose_context", "gl.canvas.remove()"):
        if req not in code:
            errs.append(f"{rid}: missing teardown token {req}")
    for blk in STYLE_RE.findall(code):
        hits = HEX_IN_STYLE_RE.findall(blk)
        if hits:
            errs.append(f"{rid}: hex color in <style>: {hits[:3]}")
    return errs


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.is_file():
        return rows
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _verify_worker(job: tuple[str, str, dict[str, str]]) -> dict[str, Any]:
    rid, world, files = job
    res = verify_candidate(files, aesthetic_world=world, motion_tier="T3")
    rt = res.get("runtime") or {}
    sc = res.get("static_checks") or {}
    hy = res.get("hygiene") or {}
    return {
        "id": rid,
        "world": world,
        "passed": bool(res.get("passed")),
        "failure_reasons": list(res.get("failure_reasons") or []),
        "hygiene_violations": list(hy.get("violations") or []),
        "svelte_check_ok": bool((sc.get("svelte_check") or {}).get("ok")),
        "oxlint_ok": bool((sc.get("oxlint") or {}).get("ok")),
        "vite_build_ok": bool((sc.get("vite_build") or {}).get("ok")),
        "static_errors": {k: v.get("output", "")[-350:] for k, v in sc.items() if not v.get("ok")},
        "h1_body_ratio": rt.get("h1_body_ratio"),
        "apca_body": rt.get("apca_lc_body"),
        "apca_h1": rt.get("apca_lc_h1"),
        "delta_time": float(rt.get("delta_time") or 0.0),
        "delta_pointer": float(rt.get("delta_pointer") or 0.0),
        "reduced_motion_delta": float(rt.get("reduced_motion_delta") or 0.0),
        "desktop_overflow": int(rt.get("desktop_overflow_px") or 0),
        "mobile_overflow": int(rt.get("mobile_overflow_px") or 0),
        "min_canvas_host_coverage": float(rt.get("min_canvas_host_coverage") or 0.0),
        "min_canvas_non_blank": float(rt.get("min_canvas_non_blank") or 0.0),
        "leaked_rafs": int(rt.get("leaked_rafs_after_unmount") or 0),
        "leaked_webgl": int(rt.get("leaked_webgl_contexts") or 0),
        "page_errors": list(rt.get("page_errors") or []),
        "console_errors": list(rt.get("console_errors") or []),
        "webgl_errors": list(rt.get("webgl_errors") or []),
    }


def main() -> int:
    t0 = time.perf_counter()
    entries = build_part1_rows(SYSTEM_PROMPT) + build_part2_rows(SYSTEM_PROMPT)
    rows = [r for _, r in entries]
    print(f"[pack_scale_t3_ogl_20] Authored {len(entries)} T3 OGL WebGL2 apps", flush=True)

    # 1. Policy, OGL+TS7 contract, and SAKAE_LOCK scan
    sakae_lock = load_sakae_policy_lock()
    for world, r in entries:
        rid = r["id"]
        p_errs = check_v9_policy(r)
        if p_errs:
            print(f"POLICY FAIL {rid}: {p_errs}", flush=True)
            return 1
        files = extract_files_from_row(r)
        code = files.get("src/App.svelte", "")
        c_errs = _audit_ogl_ts7_contract(rid, code)
        if c_errs:
            print(f"CONTRACT FAIL {rid}: {c_errs}", flush=True)
            return 1
        asst_content = r["messages"][-1]["content"]
        s_hits = scan_outputs_against_sakae_lock([asst_content], sakae_lock)
        if s_hits:
            print(f"SAKAE_LOCK FAIL {rid}: {s_hits}", flush=True)
            return 1
    print(f"[pack_scale_t3_ogl_20] Policy + OGL/TS7 contract + SAKAE_LOCK: {len(entries)}/{len(entries)} PASS (0 violations)", flush=True)

    # 2. LeakageFirewall against all 4 benchmarks
    fw = LeakageFirewall(BENCHMARK_PATHS)
    leak_rep = fw.check_corpus(rows, check_intra_clones=True)
    print(
        f"[pack_scale_t3_ogl_20] LeakageFirewall (4 benchmarks, {leak_rep['benchmark_entries_loaded']} entries): "
        f"passed={leak_rep['passed']} leaks={len(leak_rep['leaks'])} "
        f"entity_leaks={len(leak_rep['entity_leaks'])} intra_clones={len(leak_rep['clones'])}",
        flush=True,
    )
    if not leak_rep["passed"]:
        print("LEAKAGE DETAIL:", json.dumps(leak_rep, indent=2), flush=True)
        return 1

    # 3. Jaccard < 0.70 across all 20 apps AND against train_v9_nuclear_clean.jsonl
    sigs = [(r["id"], row_code_signature(r)) for r in rows]
    max_pair = (0.0, "", "")
    for i in range(len(sigs)):
        for j in range(i + 1, len(sigs)):
            sim = shingle_jaccard(sigs[i][1], sigs[j][1])
            if sim > max_pair[0]:
                max_pair = (sim, sigs[i][0], sigs[j][0])
    print(
        f"[pack_scale_t3_ogl_20] Pairwise 5-shingle Jaccard: max={max_pair[0]:.4f} ({max_pair[1]} vs {max_pair[2]})",
        flush=True,
    )
    if max_pair[0] >= 0.70:
        print("PAIRWISE JACCARD >= 0.70 FAIL!", flush=True)
        return 1

    train_rows = _load_jsonl(TRAIN_CLEAN_PATH)
    max_vs_train = (0.0, "", "")
    for tr in train_rows:
        tsig = row_code_signature(tr)
        if not tsig:
            continue
        tid = str(tr.get("id", ""))
        for rid, s in sigs:
            sim = shingle_jaccard(s, tsig)
            if sim > max_vs_train[0]:
                max_vs_train = (sim, rid, tid)
    print(
        f"[pack_scale_t3_ogl_20] Cross-train Jaccard vs {len(train_rows)} rows in train_v9_nuclear_clean.jsonl: "
        f"max={max_vs_train[0]:.4f} ({max_vs_train[1]} vs {max_vs_train[2]})",
        flush=True,
    )
    if max_vs_train[0] >= 0.70:
        print("CROSS-TRAIN JACCARD >= 0.70 FAIL!", flush=True)
        return 1

    # 4. 100% LIVE Playwright visual_kinematics_verifier.verify_candidate
    only_ids: set[str] | None = None
    if len(sys.argv) > 2 and sys.argv[1] == "--verify-ids":
        only_ids = set(sys.argv[2].split(","))
    jobs = [
        (r["id"], world, extract_files_from_row(r))
        for world, r in entries
        if only_ids is None or r["id"] in only_ids
    ]
    print(f"[pack_scale_t3_ogl_20] Running LIVE Playwright verify_candidate (T3) on {len(jobs)} apps (2 threads)...", flush=True)
    results_by_id: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        futs = [pool.submit(_verify_worker, j) for j in jobs]
        for fut in as_completed(futs):
            rec = fut.result()
            results_by_id[rec["id"]] = rec
            apca_b = rec["apca_body"]
            apca_s = f"{apca_b:.1f}" if isinstance(apca_b, (int, float)) else "None"
            h1_r = rec["h1_body_ratio"]
            h1_s = f"{h1_r:.2f}" if isinstance(h1_r, (int, float)) else "None"
            extra_ok = (
                rec["passed"]
                and rec["svelte_check_ok"]
                and rec["oxlint_ok"]
                and rec["vite_build_ok"]
                and rec["leaked_rafs"] == 0
                and rec["leaked_webgl"] == 0
                and not rec["page_errors"]
                and not rec["hygiene_violations"]
                and isinstance(apca_b, (int, float)) and apca_b >= 65.0
                and isinstance(h1_r, (int, float)) and h1_r >= 2.6
                and rec["reduced_motion_delta"] <= 0.025
            )
            rec["strict_pass"] = extra_ok
            print(
                f"  [{'PASS' if extra_ok else 'FAIL'}] {rec['id']} ({rec['world']}) "
                f"h1/b={h1_s} apca_b={apca_s} dt={rec['delta_time']:.4f} dp={rec['delta_pointer']:.4f} "
                f"rm={rec['reduced_motion_delta']:.4f} cov={rec['min_canvas_host_coverage']:.2f} "
                f"nb={rec['min_canvas_non_blank']:.3f} raf={rec['leaked_rafs']} gl={rec['leaked_webgl']} "
                f"ovf={rec['desktop_overflow']}/{rec['mobile_overflow']} {rec['failure_reasons']}",
                flush=True,
            )
            if not extra_ok:
                if rec["hygiene_violations"]:
                    print("    HYGIENE:", rec["hygiene_violations"], flush=True)
                if rec["static_errors"]:
                    print("    STATIC:", rec["static_errors"], flush=True)
                if rec["page_errors"]:
                    print("    PAGE_ERR:", rec["page_errors"], flush=True)
                if rec["webgl_errors"]:
                    print("    WEBGL_ERR:", rec["webgl_errors"], flush=True)

    passed_checked = [rid for rid, rec in results_by_id.items() if rec["strict_pass"]]
    failed_ids = [rid for rid, rec in results_by_id.items() if not rec["strict_pass"]]
    print(
        f"[pack_scale_t3_ogl_20] LIVE SUMMARY: {len(passed_checked)}/{len(jobs)} STRICT PASS in {time.perf_counter() - t0:.1f}s",
        flush=True,
    )
    if failed_ids:
        print(f"[pack_scale_t3_ogl_20] FAILED IDS ({len(failed_ids)}): {failed_ids}", flush=True)
        return 1

    write_jsonl(OUT_PATH, rows)
    sha256 = hashlib.sha256(OUT_PATH.read_bytes()).hexdigest()
    print(f"[pack_scale_t3_ogl_20] WROTE {len(rows)} PASS rows -> {OUT_PATH}", flush=True)
    print(f"[pack_scale_t3_ogl_20] SHA-256: {sha256}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
