#!/usr/bin/env python3
"""Read-only forensic stderr extractor for `forge-design-27b-v7-6bit-mtp-vision` on failing `canary_10` prompts.

DIAGNOSIS ONLY — canary prompts are NEVER added to any training dataset.
Captures full verbatim `svelte-check --tsgo --threshold warning`, `vp lint --deny-warnings src`,
and `vp build` stdout+stderr, plus Chromium runtime telemetry when static checks pass.
Writes ranked taxonomy to `exports/release_v7_run/v7_canary_stderr_taxonomy.json`.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from collections import Counter
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
SANDBOX_DIR = ROOT / "sandbox_v2"
CANARY_PATH = ROOT / "evals" / "canary_10.jsonl"
DEFAULT_FAILING_IDS = [
    "canary_01_oslo_horology",
    "canary_02_graz_modular_synth",
    "canary_03_bergen_bathymetry",
    "canary_05_mashiko_ceramics",
    "canary_06_munich_optics_stage",
    "canary_07_rotterdam_freight_ledger",
    "canary_08_reykjavik_geothermal_shader",
    "canary_09_basel_typography_scroll",
]

for p in (str(ROOT / "evals"), str(ROOT / "verifiers")):
    if p not in sys.path:
        sys.path.insert(0, p)

from run_promotion_suite import SYSTEM_PROMPT, call_omlx, extract_files  # noqa: E402
from visual_kinematics_verifier import EXTRA_PATHS, verify_candidate  # noqa: E402


def _env_with_paths() -> dict[str, str]:
    env = os.environ.copy()
    env["PATH"] = ":".join(EXTRA_PATHS + [env.get("PATH", "")])
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def run_full_static_checks(files: dict[str, str]) -> dict[str, Any]:
    tmp_dir = Path("/tmp") / f"forge_v7_audit_{uuid.uuid4().hex[:10]}"
    env = _env_with_paths()
    try:
        tmp_dir.mkdir(parents=True, exist_ok=True)
        for item in ("package.json", "tsconfig.json", "vite.config.ts", "index.html"):
            shutil.copy2(SANDBOX_DIR / item, tmp_dir / item)
        cp_nm = subprocess.run(
            ["cp", "-cR", str(SANDBOX_DIR / "node_modules"), str(tmp_dir / "node_modules")],
            capture_output=True,
        )
        if cp_nm.returncode != 0:
            os.symlink(SANDBOX_DIR / "node_modules", tmp_dir / "node_modules")
        if (SANDBOX_DIR / "public").exists():
            os.symlink(SANDBOX_DIR / "public", tmp_dir / "public")
        shutil.copytree(SANDBOX_DIR / "src", tmp_dir / "src")
        for rel, content in files.items():
            dst = tmp_dir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(content, encoding="utf-8")

        bin_dir = tmp_dir / "node_modules" / ".bin"
        out: dict[str, Any] = {}
        for name, cmd in (
            ("svelte_check", [str(bin_dir / "svelte-check"), "--tsconfig", "./tsconfig.json", "--tsgo", "--threshold", "warning"]),
            ("oxlint", [str(bin_dir / "vp"), "lint", "--deny-warnings", "src"]),
            ("vite_build", [str(bin_dir / "vp"), "build"]),
        ):
            cp = subprocess.run(cmd, cwd=tmp_dir, env=env, capture_output=True, text=True, timeout=60)
            out[name] = {
                "ok": cp.returncode == 0,
                "returncode": cp.returncode,
                "stdout": cp.stdout,
                "stderr": cp.stderr,
            }
        return out
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def parse_diagnostics(static_res: dict[str, Any]) -> list[dict[str, str]]:
    diags: list[dict[str, str]] = []

    # Parse svelte-check output lines
    sc_text = (static_res["svelte_check"]["stdout"] or "") + "\n" + (static_res["svelte_check"]["stderr"] or "")
    lines = sc_text.splitlines()
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith("Error:") or s.startswith("Warn:"):
            sev = "error" if s.startswith("Error:") else "warn"
            msg = s.split(":", 1)[1].strip()
            # Extract diagnostic code if present e.g. (ts) or (svelte) or a11y_... or TSxxxx
            code = "unknown"
            m_code = re.search(r"\b(TS\d{4,5}|a11y_[a-z0-9_]+|css_[a-z0-9_]+|state_referenced_locally|non_reactive_update|reactive_declaration_[a-z_]+|svelte_[a-z0-9_]+|element_invalid_self_closing_tag|attribute_[a-z0-9_]+|unused_[a-z0-9_]+)\b", msg)
            if m_code:
                code = m_code.group(1)
            else:
                # Check next/prev lines for code in parens or standard TS patterns
                if "is declared but its value is never read" in msg:
                    code = "ts_unused_local"
                elif "verbatimModuleSyntax" in msg or "must be imported using a type-only import" in msg:
                    code = "ts_verbatim_module_syntax"
                elif "is possibly 'null'" in msg or "is possibly 'undefined'" in msg:
                    code = "ts_possibly_null_or_undefined"
                elif "Cannot find module" in msg:
                    code = "ts_cannot_find_module"
                elif "Cannot find name" in msg:
                    code = "ts_cannot_find_name"
                elif "Property '" in msg and "' does not exist on type" in msg:
                    code = "ts_property_does_not_exist"
                elif "Type '" in msg and "' is not assignable to type" in msg:
                    code = "ts_type_not_assignable"
                elif "implicitly has an 'any' type" in msg:
                    code = "ts_implicit_any"
                elif "Unused CSS selector" in msg:
                    code = "svelte_css_unused_selector"
                elif "No overload matches this call" in msg:
                    code = "ts_no_overload_matches"
                elif "Expected " in msg and "arguments, but got" in msg:
                    code = "ts_wrong_arg_count"
                elif "This syntax is not allowed when 'erasableSyntaxOnly' is enabled" in msg:
                    code = "ts_erasable_syntax_only"
                elif "Object literal may only specify known properties" in msg:
                    code = "ts_excess_property"
                elif "is not assignable to parameter of type" in msg:
                    code = "ts_arg_not_assignable"
                elif "Cannot redeclare" in msg:
                    code = "ts_cannot_redeclare"
                elif "is missing the following properties" in msg:
                    code = "ts_missing_properties"
                elif "Module '" in msg and "' has no exported member" in msg:
                    code = "ts_no_exported_member"
                elif "has no default export" in msg or "can only be default-imported" in msg:
                    code = "ts_default_export_mismatch"
                elif "https://svelte.dev/e/" in msg:
                    m_url = re.search(r"https://svelte\.dev/e/([a-z0-9_]+)", msg)
                    if m_url:
                        code = f"svelte_{m_url.group(1)}"
            diags.append({"tool": "svelte_check", "severity": sev, "code": code, "message": msg[:300]})

    # Parse oxlint output
    ox_text = (static_res["oxlint"]["stdout"] or "") + "\n" + (static_res["oxlint"]["stderr"] or "")
    for line in ox_text.splitlines():
        m = re.search(r"([a-z0-9_-]+\([a-z0-9_-]+\)):", line)
        if m:
            diags.append({"tool": "oxlint", "severity": "error", "code": m.group(1), "message": line.strip()[:300]})

    # Parse vite_build output
    vb_text = (static_res["vite_build"]["stdout"] or "") + "\n" + (static_res["vite_build"]["stderr"] or "")
    if not static_res["vite_build"]["ok"]:
        err_lines = [l.strip() for l in vb_text.splitlines() if any(k in l for k in ("Error", "error", "Failed", "Could not resolve", "is not exported", "Unexpected"))]
        diags.append({
            "tool": "vite_build",
            "severity": "error",
            "code": "vite_build_error",
            "message": " | ".join(err_lines[:4])[:400] or vb_text[-300:],
        })

    return diags


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    ap.add_argument("--model", default="forge-design-27b-v7-6bit-mtp-vision")
    ap.add_argument("--out", type=Path, default=ROOT / "exports" / "release_v7_run" / "v7_canary_stderr_taxonomy.json")
    ap.add_argument("--all-10", action="store_true", help="Audit all 10 canary prompts instead of only the 8 failing ones")
    args = ap.parse_args()

    rows = [json.loads(l) for l in CANARY_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    target_rows = rows if args.all_10 else [r for r in rows if r["id"] in DEFAULT_FAILING_IDS]

    t0 = time.perf_counter()
    records: list[dict[str, Any]] = []
    code_counter: Counter[str] = Counter()
    tool_fail_counter: Counter[str] = Counter()
    motion_failure_details: list[dict[str, Any]] = []

    for idx, row in enumerate(target_rows, 1):
        cid = row["id"]
        tier = str(row.get("tier", "T2"))
        prompt = str(row["prompt"])
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ]
        print(f"[{idx}/{len(target_rows)}] Querying live v7 on {cid} ({tier})...", flush=True)
        resp = call_omlx(args.base_url, args.model, messages, max_tokens=4096, temperature=0.6, top_p=0.95)
        content = resp["choices"][0]["message"].get("content") or ""
        files = extract_files(content)

        if "src/App.svelte" not in files:
            records.append({
                "id": cid,
                "tier": tier,
                "elapsed_s": resp.get("_client_elapsed_s"),
                "missing_app_svelte": True,
                "static_checks": None,
                "diagnostics": [],
                "runtime_summary": None,
            })
            code_counter["missing_src_app_svelte"] += 1
            continue

        static_res = run_full_static_checks(files)
        diags = parse_diagnostics(static_res)
        for k in ("svelte_check", "oxlint", "vite_build"):
            if not static_res[k]["ok"]:
                tool_fail_counter[k] += 1
        for d in diags:
            code_counter[f"{d['tool']}:{d['code']}"] += 1

        runtime_summary = None
        if all(static_res[k]["ok"] for k in ("svelte_check", "oxlint", "vite_build")):
            v_res = verify_candidate(files, aesthetic_world=row.get("world"), motion_tier=tier)
            rt = v_res.get("runtime") or {}
            runtime_summary = {
                "passed": v_res.get("passed"),
                "failure_reasons": v_res.get("failure_reasons"),
                "delta_time": rt.get("delta_time"),
                "delta_pointer": rt.get("delta_pointer"),
                "delta_scroll": rt.get("delta_scroll"),
                "reduced_motion_delta": rt.get("reduced_motion_delta"),
                "reduced_motion_h1_opacity": rt.get("reduced_motion_h1_opacity"),
                "apca_lc_h1": rt.get("apca_lc_h1"),
                "apca_lc_body": rt.get("apca_lc_body"),
                "h1_body_ratio": rt.get("h1_body_ratio"),
                "console_errors": rt.get("console_errors"),
                "page_errors": rt.get("page_errors"),
                "webgl_errors": rt.get("webgl_errors"),
            }
            if not v_res.get("passed"):
                motion_failure_details.append({
                    "id": cid,
                    "tier": tier,
                    "failure_reasons": v_res.get("failure_reasons"),
                    "runtime": runtime_summary,
                })
                for fr in v_res.get("failure_reasons") or []:
                    code_counter[f"runtime:{fr}"] += 1

        print(
            f"   -> svelte_check={'OK' if static_res['svelte_check']['ok'] else 'FAIL'} "
            f"oxlint={'OK' if static_res['oxlint']['ok'] else 'FAIL'} "
            f"vite_build={'OK' if static_res['vite_build']['ok'] else 'FAIL'} "
            f"diags={len(diags)} runtime={runtime_summary.get('failure_reasons') if runtime_summary else 'skipped'}",
            flush=True,
        )
        records.append({
            "id": cid,
            "tier": tier,
            "elapsed_s": resp.get("_client_elapsed_s"),
            "app_svelte_lines": len(files["src/App.svelte"].splitlines()),
            "static_ok": {k: static_res[k]["ok"] for k in ("svelte_check", "oxlint", "vite_build")},
            "diagnostics": diags,
            "verbatim_static": {
                k: {
                    "ok": static_res[k]["ok"],
                    "stdout": static_res[k]["stdout"][:4000],
                    "stderr": static_res[k]["stderr"][:4000],
                }
                for k in ("svelte_check", "oxlint", "vite_build")
            },
            "runtime_summary": runtime_summary,
        })

    taxonomy = {
        "schema": "forge-design-v7-canary-stderr-taxonomy-v1",
        "model": args.model,
        "audited_count": len(target_rows),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "tool_failure_counts": dict(tool_fail_counter.most_common()),
        "ranked_error_codes": [
            {"code": k, "count": v} for k, v in code_counter.most_common()
        ],
        "motion_failure_details": motion_failure_details,
        "records": records,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(taxonomy, indent=2) + "\n", encoding="utf-8")
    print("\n=== RANKED TAXONOMY ===")
    for item in taxonomy["ranked_error_codes"]:
        print(f"  {item['count']:3d}x  {item['code']}")
    print(f"\nWrote {args.out} in {taxonomy['elapsed_s']}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
