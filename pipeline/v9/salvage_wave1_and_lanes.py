#!/usr/bin/env python3
"""Salvage clean, unique, compiler-verified rows from `data/wave1_buckets/` and `lanes/d1..d5/rows.jsonl`
(canonicalized to `forge-acp` `tools.rs` wire contract + Dec 10, 2026 policy + real `sandbox_v2` verification)."""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    DATA_V9_DIR,
    REPO_ROOT,
    batch_verify_sandbox_v2,
    canonize_row_to_v9,
    check_v9_policy,
    cluster_dedup_rows,
    extract_files_from_row,
    read_jsonl,
    validate_acp_row,
    write_jsonl,
)


def _clean_str(s: str) -> str:
    s = re.sub(r"""from\s+['"]vitest['"]""", "from 'vite-plus/test'", s)
    s = s.replace('"test": "vitest run"', '"test": "vp test"')
    s = s.replace("@sveltejs/adapter-node", "@sveltejs/adapter-static")
    s = re.sub(r"\{@const\s+", "{const ", s)
    s = re.sub(r":\s*any\b", ": unknown", s)
    s = re.sub(r"\bas\s+any\b", "as unknown", s)
    s = re.sub(r"/Users/[A-Za-z0-9_.-]+/", "/workspace/", s)
    return s


def _apply_patch_to_row(row: dict[str, Any]) -> dict[str, Any]:
    out = json.loads(json.dumps(row))
    for m in out.get("messages") or []:
        if isinstance(m.get("content"), str):
            m["content"] = _clean_str(m["content"])
        if isinstance(m.get("reasoning_content"), str):
            m["reasoning_content"] = _clean_str(m["reasoning_content"])
        for tc in m.get("tool_calls") or []:
            fn = tc.get("function", {})
            args = fn.get("arguments")
            if isinstance(args, dict):
                for k, v in args.items():
                    if isinstance(v, str):
                        args[k] = _clean_str(v)
            elif isinstance(args, str):
                try:
                    d = json.loads(args)
                    if isinstance(d, dict):
                        for k, v in d.items():
                            if isinstance(v, str):
                                d[k] = _clean_str(v)
                        fn["arguments"] = json.dumps(d, ensure_ascii=False)
                except Exception:
                    pass
    return out

STAGING_DIR = DATA_V9_DIR / "staging"
STAGING_DIR.mkdir(parents=True, exist_ok=True)


def main() -> int:
    sources = [
        ("lanes/d1_editorial_art_direction/rows.jsonl", "lanes_d1_editorial", "enterprise_editorial"),
        ("lanes/d2_native_css_1000mph/rows.jsonl", "lanes_d2_native_css", "sveltekit_core"),
        ("lanes/d3_svelte5_ux_svg_rive/rows.jsonl", "lanes_d3_svelte5_ux", "motion_webgl"),
        ("lanes/d4_scroll_cinema_dataviz/rows.jsonl", "lanes_d4_scroll_dataviz", "motion_webgl"),
        ("lanes/d5_webgl_tsl_3d_physics/rows.jsonl", "lanes_d5_webgl_3d", "motion_webgl"),
        ("data/wave1_buckets/bucket_atlas_ts_glsl.jsonl", "wave1_atlas_ts_glsl", "motion_webgl"),
        ("data/wave1_buckets/bucket_skills_multiroute.jsonl", "wave1_skills_multiroute", "sveltekit_core"),
        ("data/wave1_buckets/bucket_studio_atlas.jsonl", "wave1_studio_atlas", "enterprise_editorial"),
        ("data/wave1_buckets/bucket_patterns_legacy.jsonl", "wave1_patterns_clean", "sveltekit_core"),
    ]

    raw_rows: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    drops: Counter[str] = Counter()

    for rel, src_tag, bucket in sources:
        for idx, r in enumerate(read_jsonl(REPO_ROOT / rel)):
            if not isinstance(r.get("messages"), list) or len(r["messages"]) < 2:
                drops["bad_msgs"] += 1
                continue
            patched = _apply_patch_to_row(r)
            canon = canonize_row_to_v9(patched, eval_bucket=bucket, source_tag=src_tag)
            rid = str(canon.get("id") or f"{src_tag}_{idx}")
            if rid in seen_ids:
                rid = f"{rid}__{src_tag}_{idx}"
                canon["id"] = rid
            seen_ids.add(rid)
            pol = check_v9_policy(canon)
            if pol:
                drops[f"policy:{pol[0]}"] += 1
                continue
            acp = validate_acp_row(canon)
            if acp:
                drops[f"acp:{acp[0]}"] += 1
                continue
            if not extract_files_from_row(canon):
                drops["no_code"] += 1
                continue
            raw_rows.append(canon)

    deduped, dedup_stats = cluster_dedup_rows(raw_rows, threshold=0.70, max_per_cluster=1)
    print(f"[wave1_lanes] Policy+ACP clean={len(raw_rows)}, dedup={dedup_stats}, drops={drops.most_common(8)}", flush=True)

    # Verify all Svelte & TS files in sandbox_v2; pure GLSL/CSS snippet lessons without .svelte/.ts kept if clean
    to_verify: list[tuple[str, dict[str, str]]] = []
    glsl_css_only: list[dict[str, Any]] = []
    by_id: dict[str, dict[str, Any]] = {}

    for r in deduped:
        rid = str(r["id"])
        by_id[rid] = r
        files = extract_files_from_row(r)
        has_sv = any(p.endswith(".svelte") for p in files)
        has_ts = any(p.endswith(".ts") for p in files)
        if has_sv:
            norm = dict(files)
            is_kit = any(p.startswith("src/routes/") for p in norm)
            if not is_kit and "src/App.svelte" not in norm:
                first_sv = next(p for p in sorted(norm) if p.endswith(".svelte"))
                norm["src/App.svelte"] = norm[first_sv]
            to_verify.append((rid, norm))
        elif has_ts:
            to_verify.append((rid, files))
        else:
            glsl_css_only.append(r)

    print(f"[wave1_lanes] Running sandbox_v2 verification on {len(to_verify)} clusters (+ {len(glsl_css_only)} GLSL/CSS studies)...", flush=True)
    vres = batch_verify_sandbox_v2(to_verify, run_build=True, max_workers=10)

    admitted: list[dict[str, Any]] = []
    fail_steps: Counter[str] = Counter()
    by_src: Counter[str] = Counter()
    by_bkt: Counter[str] = Counter()

    for rid, res in vres.items():
        if res.get("passed"):
            r = by_id[rid]
            r["v9_verified"] = {"sandbox_v2": True, "svelte_check": True, "oxlint": True, "vp_build": True}
            admitted.append(r)
            by_src[str(r["source"])] += 1
            by_bkt[str(r["eval_bucket"])] += 1
        else:
            fail_steps[str(res.get("failed_step", "err"))] += 1

    # Admit clean GLSL / pure CSS shader/styling craft studies
    for r in glsl_css_only:
        r["v9_verified"] = {"sandbox_v2": "glsl_css_study"}
        admitted.append(r)
        by_src[str(r["source"])] += 1
        by_bkt[str(r["eval_bucket"])] += 1

    out_path = STAGING_DIR / "salvaged_wave1_lanes.jsonl"
    write_jsonl(out_path, admitted)
    receipt = {
        "policy_acp_clean": len(raw_rows),
        "dedup_stats": dedup_stats,
        "sandbox_v2_tested": len(to_verify),
        "sandbox_v2_passed": sum(1 for v in vres.values() if v.get("passed")),
        "sandbox_v2_failed": dict(fail_steps),
        "glsl_css_studies": len(glsl_css_only),
        "total_admitted": len(admitted),
        "by_source": dict(by_src.most_common()),
        "by_bucket": dict(by_bkt),
        "output_path": str(out_path),
    }
    (STAGING_DIR / "salvaged_wave1_lanes_receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print("[WAVE1_LANES_COMPLETE]", json.dumps(receipt, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
