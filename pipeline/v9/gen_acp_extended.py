#!/usr/bin/env python3
"""Net-New Generator F: Extended Canonical `forge-acp` Agentic Trajectories grounded in verified
`stage1_salvaged` + `salvaged_wave1_lanes` + `netnew_t0_enterprise` + `netnew_sveltekit35_comb` projects.

Adds genuinely unique Plan-mode (`propose_plan`), Existing-Project Continuation (`read_file` ->
surgical `edit_file`), Multi-Turn `verify_browser` Self-Repair, and Ambiguous-Spec Escalation
trajectories (zero full-file rewrites -> zero code-clone inflation!).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    CODE_TOOLS,
    DATA_V9_DIR,
    PLAN_TOOLS,
    build_forge_acp_system_prompt,
    check_v9_policy,
    extract_files_from_row,
    make_tool_call,
    read_jsonl,
    validate_acp_row,
    write_jsonl,
)
from gen_acp_agentic import (  # noqa: E402
    FORBIDDEN_NAME_TOKENS,
    _numbered_excerpt,
    build_continuation_row,
    build_escalation_row,
    build_plan_mode_row,
    build_verify_browser_self_repair_or_css_audit_row,
)

STAGING_DIR = DATA_V9_DIR / "staging"


def collect_verified_projects() -> list[dict[str, Any]]:
    projects: list[dict[str, Any]] = []
    seen: set[str] = set()
    existing_acp = read_jsonl(STAGING_DIR / "netnew_acp_agentic.jsonl")
    used_ids = {str(r.get("id", "")) for r in existing_acp}

    pool_paths = [
        DATA_V9_DIR / "stage1_salvaged.jsonl",
        STAGING_DIR / "salvaged_wave1_lanes.jsonl",
        STAGING_DIR / "netnew_t0_enterprise.jsonl",
        STAGING_DIR / "netnew_sveltekit35_comb.jsonl",
        STAGING_DIR / "netnew_motion_webgl.jsonl",
    ]
    for pp in pool_paths:
        if not pp.is_file():
            continue
        for r in read_jsonl(pp):
            rid = str(r.get("id", ""))
            slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", rid).strip("_")[:48]
            if not slug or slug in seen or any(t in slug.lower() for t in FORBIDDEN_NAME_TOKENS):
                continue
            files = extract_files_from_row(r)
            sv_files = [p for p in sorted(files) if p.endswith(".svelte")]
            if not sv_files:
                continue
            app_path = sv_files[0]
            src = files[app_path]
            if len(src) < 280 or any(t in src.lower() for t in FORBIDDEN_NAME_TOKENS):
                continue
            h1_m = re.search(r"<h1[^>]*>(.*?)</h1>", src, re.S)
            title = re.sub(r"<[^>]+>", "", h1_m.group(1)).strip() if h1_m else slug.replace("_", " ").title()
            title = re.sub(r"\s+", " ", title)[:48] or slug
            if any(t in title.lower() for t in FORBIDDEN_NAME_TOKENS):
                continue
            seen.add(slug)
            projects.append({
                "slug": f"ext_{slug}",
                "title": title,
                "app_path": app_path,
                "app_src": src,
                "file_list": ["package.json", "tsconfig.json", "vite.config.ts"] + sorted(files.keys())[:10],
                "is_kit": any(p.startswith("src/routes/") for p in files),
                "eval_bucket": str(r.get("eval_bucket", "sveltekit_core")),
            })
    return [p for p in projects if f"v9_acp_plan_{p['slug']}_0" not in used_ids]


def main() -> int:
    projects = collect_verified_projects()
    print(f"[gen_acp_ext] Loaded {len(projects)} distinct verified codebases for extended ACP loops", flush=True)

    rows: list[dict[str, Any]] = []
    counts = {"plan": 0, "cont": 0, "vbfix": 0, "escalate": 0}

    for idx, proj in enumerate(projects):
        # Plan mode (~120 more -> ~250 total = ~10% of 2,400!)
        if counts["plan"] < 120:
            r = build_plan_mode_row(proj, idx + 1)
            if r:
                r["source"] = "v9_netnew_acp_plan_ext"
                r["eval_bucket"] = "sveltekit_core" if idx % 2 == 0 else "enterprise_editorial"
                rows.append(r)
                counts["plan"] += 1
        # Continuations (~130 more)
        if counts["cont"] < 130:
            r = build_continuation_row(proj, idx + 2)
            if r:
                r["source"] = "v9_netnew_acp_continuation_ext"
                r["eval_bucket"] = proj["eval_bucket"] if proj["eval_bucket"] in {"enterprise_editorial", "motion_webgl", "sveltekit_core"} else "sveltekit_core"
                rows.append(r)
                counts["cont"] += 1
        # verify_browser / css_seo_engine self-repairs (~110 more)
        if counts["vbfix"] < 110:
            r = build_verify_browser_self_repair_or_css_audit_row(proj, idx + 3)
            if r:
                r["source"] = "v9_netnew_acp_self_repair_ext"
                r["eval_bucket"] = "motion_webgl" if proj["eval_bucket"] == "motion_webgl" else "enterprise_editorial"
                rows.append(r)
                counts["vbfix"] += 1
        # Ambiguous-spec escalations (~55 more)
        if counts["escalate"] < 55 and idx % 4 == 0:
            r = build_escalation_row(proj, idx + 1)
            if r:
                r["source"] = "v9_netnew_acp_escalation_ext"
                r["eval_bucket"] = "sveltekit_core"
                rows.append(r)
                counts["escalate"] += 1

    out_path = STAGING_DIR / "netnew_acp_extended.jsonl"
    write_jsonl(out_path, rows)
    receipt = {"projects_scanned": len(projects), "counts": counts, "total": len(rows), "output_path": str(out_path)}
    (STAGING_DIR / "netnew_acp_ext_receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print("[GEN_ACP_EXT_COMPLETE]", json.dumps(receipt, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
