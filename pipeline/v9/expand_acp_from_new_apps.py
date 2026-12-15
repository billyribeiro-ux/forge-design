#!/usr/bin/env python3
"""Expand canonical `forge-acp` agentic trajectories (`propose_plan` Plan mode, Existing-Project
Continuations, `verify_browser`/`css_seo_engine` self-repairs, Ambiguous-Spec Escalations)
across our newly verified `stage1_salvaged`, `netnew_t0_enterprise`, `netnew_kit35_combinatorial`,
and `netnew_motion_webgl` workspaces so the assembled `v9` corpus hits:
  - Target corpus size: `2,200–2,600` (`~2,400` midpoint)
  - Balanced 4-bucket mix (`enterprise_editorial`, `motion_webgl`, `sveltekit_core`, `vlm_visual`)
  - Exact `DESIGN_CONTRACT.json` interaction mix (`~60%` Agentic Code / `~30%` Single-Shot / `~10%` Plan Mode)
  - Zero code-clone inflation (`<= 1.15x`) & `100%` canonical `forge-acp` wire parity.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    DATA_V9_DIR,
    check_v9_policy,
    extract_files_from_row,
    read_jsonl,
    validate_acp_row,
    write_jsonl,
)
from gen_acp_agentic import (  # noqa: E402
    build_continuation_row,
    build_escalation_row,
    build_plan_mode_row,
    build_verify_browser_self_repair_or_css_audit_row,
)

STAGING_DIR = DATA_V9_DIR / "staging"


def _row_to_project(r: dict[str, Any]) -> dict[str, Any] | None:
    files = extract_files_from_row(r)
    sv_paths = sorted(p for p in files if p.endswith(".svelte"))
    if not sv_paths:
        return None
    app_path = "src/App.svelte" if "src/App.svelte" in files else sv_paths[0]
    src = files[app_path]
    if len(src) < 300:
        return None
    rid = str(r.get("id", "proj"))
    return {
        "slug": rid,
        "title": rid.replace("v9_", "").replace("_", " ").title()[:42],
        "app_path": app_path,
        "app_src": src,
        "file_list": sorted(set(["package.json", "tsconfig.json", "vite.config.ts"] + list(files.keys())))[:12],
        "is_kit": any(p.startswith("src/routes/") for p in files) or r.get("eval_bucket") == "sveltekit_core",
        "orig_bucket": str(r.get("eval_bucket", "enterprise_editorial")),
    }


def main() -> int:
    source_files = [
        DATA_V9_DIR / "stage1_salvaged.jsonl",
        STAGING_DIR / "netnew_t0_enterprise.jsonl",
        STAGING_DIR / "netnew_kit35_combinatorial.jsonl",
        STAGING_DIR / "netnew_motion_webgl.jsonl",
    ]
    projects: list[dict[str, Any]] = []
    seen: set[str] = set()
    for sf in source_files:
        for r in read_jsonl(sf):
            p = _row_to_project(r)
            if p and p["slug"] not in seen:
                seen.add(p["slug"])
                projects.append(p)

    print(f"[expand_acp] Loaded {len(projects)} unique verified Svelte 5 workspaces", flush=True)

    out_rows: list[dict[str, Any]] = []
    counts: Counter[str] = Counter()

    for idx, proj in enumerate(projects):
        orig_bkt = proj["orig_bucket"]
        # Plan-mode propose_plan (~140 additional rows -> total Plan mode ~270 = ~11% of 2,400!)
        if counts["plan"] < 145:
            r = build_plan_mode_row(proj, idx + 1)
            if r:
                r["id"] = f"v9_exp_plan_{proj['slug']}"
                r["eval_bucket"] = orig_bkt if orig_bkt in {"enterprise_editorial", "motion_webgl", "sveltekit_core"} else "sveltekit_core"
                r["source"] = "v9_netnew_acp_plan_mode"
                out_rows.append(r)
                counts["plan"] += 1

        # Existing-project surgical continuation (~180 additional rows across motion_webgl, sveltekit_core, enterprise_editorial!)
        if counts["cont"] < 185:
            r = build_continuation_row(proj, idx + 2)
            if r:
                r["id"] = f"v9_exp_cont_{proj['slug']}"
                r["eval_bucket"] = orig_bkt if orig_bkt in {"enterprise_editorial", "motion_webgl", "sveltekit_core"} else "enterprise_editorial"
                r["source"] = "v9_netnew_acp_continuation"
                out_rows.append(r)
                counts["cont"] += 1

        # verify_browser self-repair & css_seo_engine (~130 additional rows)
        if counts["self_repair"] < 135:
            r = build_verify_browser_self_repair_or_css_audit_row(proj, idx + 3)
            if r:
                r["id"] = f"v9_exp_rep_{proj['slug']}"
                r["eval_bucket"] = orig_bkt if orig_bkt in {"enterprise_editorial", "motion_webgl", "sveltekit_core"} else "enterprise_editorial"
                r["source"] = "v9_netnew_acp_self_repair"
                out_rows.append(r)
                counts["self_repair"] += 1

        # Ambiguous-spec escalation (~45 additional rows -> ~105 total!)
        if counts["escalate"] < 45 and idx % 4 == 0:
            r = build_escalation_row(proj, idx + 1)
            if r:
                r["id"] = f"v9_exp_esc_{proj['slug']}"
                r["eval_bucket"] = orig_bkt if orig_bkt in {"enterprise_editorial", "motion_webgl", "sveltekit_core"} else "sveltekit_core"
                r["source"] = "v9_netnew_acp_escalation"
                out_rows.append(r)
                counts["escalate"] += 1

    # Strict validation sweep
    clean_rows = [r for r in out_rows if not check_v9_policy(r) and not validate_acp_row(r)]
    out_path = STAGING_DIR / "netnew_acp_expanded.jsonl"
    write_jsonl(out_path, clean_rows)
    bkt_counts = Counter(r["eval_bucket"] for r in clean_rows)
    receipt = {
        "workspaces_scanned": len(projects),
        "generated_by_kind": dict(counts),
        "clean_admitted": len(clean_rows),
        "by_bucket": dict(bkt_counts),
        "output_path": str(out_path),
    }
    (STAGING_DIR / "netnew_acp_expanded_receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print("[EXPAND_ACP_COMPLETE]", json.dumps(receipt, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
