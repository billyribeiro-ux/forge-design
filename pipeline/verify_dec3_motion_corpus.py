#!/usr/bin/env python3
"""Phase 4: Fail-closed live compile + headless Chrome filmstrip & leak + 768-dim DINOv2 diversity verifier
for ALL 49 Dec 3, 2026 motion & shader projects (10 GLM + 21 canon + 18 GLSL).
"""
from __future__ import annotations

import concurrent.futures
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "verifiers"))

from design_hygiene_gate import audit_files, stack_telemetry
from diversity_firewall import DiversityFirewall, compute_visual_embeddings_batch
from stage_wave5 import read_rows, trajectory_files, write_rows

SANDBOX_NM = ROOT / "sandbox_v2/node_modules"
CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PROBE_MJS = ROOT / "verifiers/dec3_motion_chrome_probe.mjs"
OMLX_PYTHON = "/Applications/oMLX.app/Contents/Resources/Python/cpython-3.11/bin/python3"
OMLX_SITE = "/Applications/oMLX.app/Contents/Resources/Python/framework-mlx-base/lib/python3.11/site-packages"
CAPTURES_ROOT = ROOT / "lanes/d6_vlm_visual_elevation/captures_dec3"

TEMP_LAYOUT_SVELTE = """<script lang="ts">
  import type { Snippet } from 'svelte';
  let { children }: { children: Snippet } = $props();
  let mounted = $state(true);
</script>

<button
  id="forge-unmount-btn"
  type="button"
  style="position:fixed;top:-9999px;left:-9999px;width:1px;height:1px;opacity:0;"
  onclick={() => { mounted = false; }}
>Unmount</button>

{#if mounted}
  {@render children()}
{/if}
"""


def stitch_contact_sheet(frame_paths: list[str], out_png: Path) -> None:
    """Stitch 6 frames into a crisp 1200x675 2x3 motion contact sheet PNG using oMLX PIL."""
    script = r"""
import json, sys
from PIL import Image
frames, out_path = json.loads(sys.stdin.read())
sheet = Image.new("RGB", (1200, 675), (16, 18, 24))
tw, th = 400, 337
for idx, fp in enumerate(frames[:6]):
    img = Image.open(fp).convert("RGB").resize((tw, th), Image.BICUBIC)
    col = idx % 3
    row = idx // 3
    sheet.paste(img, (col * tw, row * th))
sheet.save(out_path, format="PNG", optimize=True)
"""
    env = os.environ.copy()
    env["PYTHONPATH"] = OMLX_SITE + (":" + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    subprocess.run(
        [OMLX_PYTHON, "-B", "-c", script],
        input=json.dumps([frame_paths, str(out_png)]),
        text=True,
        capture_output=True,
        env=env,
        check=True,
        timeout=30,
    )


def verify_one_row(row: dict[str, Any]) -> dict[str, Any]:
    rid = row["id"]
    files = trajectory_files(row["messages"])
    digest = hashlib.sha256(json.dumps(files, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

    hygiene = audit_files(files, aesthetic_world=None, motion_tier=row.get("meta", {}).get("motion_tier", "T2"))
    telemetry = stack_telemetry(files)
    reasons: list[str] = []
    if not hygiene["passed"]:
        reasons.extend(f"hygiene:{v['rule']}" for v in hygiene["violations"])

    cap_dir = CAPTURES_ROOT / rid
    cap_dir.mkdir(parents=True, exist_ok=True)

    check_rc = lint_rc = build_rc = 1
    chrome: dict[str, Any] = {}

    with tempfile.TemporaryDirectory(prefix=f"forge-dec3-{rid}-") as tmp:
        proj = Path(tmp)
        (proj / "node_modules").symlink_to(SANDBOX_NM)
        for rel, content in files.items():
            p = proj / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")

        b = proj / "node_modules/.bin"
        r_sync = subprocess.run([str(b / "svelte-kit"), "sync"], cwd=proj, capture_output=True, text=True, timeout=45)
        r_chk = subprocess.run([str(b / "svelte-check"), "--tsconfig", "./tsconfig.json", "--tsgo", "--threshold", "warning"], cwd=proj, capture_output=True, text=True, timeout=60)
        r_lnt = subprocess.run([str(b / "vp"), "lint", "--deny-warnings", "src"], cwd=proj, capture_output=True, text=True, timeout=45)
        check_rc = r_chk.returncode
        lint_rc = r_lnt.returncode

        if r_sync.returncode != 0:
            reasons.append(f"sync_rc:{r_sync.returncode}")
        if check_rc != 0:
            reasons.append(f"svelte_check_rc:{check_rc}:{(r_chk.stdout + r_chk.stderr)[-220:]}")
        if lint_rc != 0:
            reasons.append(f"oxlint_rc:{lint_rc}:{(r_lnt.stdout + r_lnt.stderr)[-220:]}")

        # Inject temporary unmount harness layout ONLY for the Chrome verification build
        (proj / "src/routes/+layout.svelte").write_text(TEMP_LAYOUT_SVELTE, encoding="utf-8")
        r_bld = subprocess.run([str(b / "vp"), "build"], cwd=proj, capture_output=True, text=True, timeout=90)
        build_rc = r_bld.returncode
        if build_rc != 0:
            reasons.append(f"vp_build_rc:{build_rc}:{(r_bld.stdout + r_bld.stderr)[-220:]}")

        if build_rc == 0:
            r_chr = subprocess.run(
                ["node", str(PROBE_MJS), CHROME_PATH, str(proj / "build"), str(cap_dir)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=90,
            )
            if r_chr.returncode != 0:
                reasons.append(f"chrome_probe_rc:{r_chr.returncode}:{(r_chr.stderr + r_chr.stdout)[-250:]}")
            else:
                chrome = json.loads(r_chr.stdout)
                if chrome.get("console_errors"):
                    reasons.append(f"console_errors:{len(chrome['console_errors'])}:{chrome['console_errors'][0][:80]}")
                if chrome.get("page_errors"):
                    reasons.append(f"page_errors:{len(chrome['page_errors'])}:{chrome['page_errors'][0][:80]}")
                if chrome.get("webgl_errors"):
                    reasons.append(f"webgl_errors:{len(chrome['webgl_errors'])}:{chrome['webgl_errors'][0][:80]}")
                if chrome.get("desktop_overflow_px", 0) != 0:
                    reasons.append(f"desktop_overflow:{chrome['desktop_overflow_px']}")
                if chrome.get("mobile_overflow_px", 0) != 0:
                    reasons.append(f"mobile_overflow:{chrome['mobile_overflow_px']}")
                if chrome.get("chrome_cls", 1.0) >= 0.05:
                    reasons.append(f"cls:{chrome['chrome_cls']}")
                if chrome.get("leaked_rafs_after_unmount", 0) > 0:
                    reasons.append(f"leaked_rafs:{chrome['leaked_rafs_after_unmount']}")
                if chrome.get("leaked_webgl_contexts", 0) > 0:
                    reasons.append(f"leaked_webgl:{chrome['leaked_webgl_contexts']}")
                max_motion = max(
                    chrome.get("delta_time", 0.0),
                    chrome.get("delta_scroll", 0.0),
                    chrome.get("delta_pointer", 0.0),
                )
                if max_motion <= 0.0:
                    reasons.append("frozen_motion:all_deltas_zero")
                if chrome.get("reduced_motion_delta", 1.0) > 0.025:
                    reasons.append(f"reduced_motion_delta:{chrome['reduced_motion_delta']}")
                if chrome.get("non_blank_desktop", 0.0) < 0.02:
                    reasons.append(f"blank_desktop:{chrome.get('non_blank_desktop')}")

                # Stitch 2x3 contact sheet
                frames = chrome.get("artifacts", {}).get("frames", [])
                if len(frames) == 6:
                    sheet_path = cap_dir / "contact_sheet_2x3.png"
                    stitch_contact_sheet(frames, sheet_path)
                    chrome["artifacts"]["contact_sheet"] = str(sheet_path)
                    for fp in frames:
                        Path(fp).unlink(missing_ok=True)

    verification = {
        "source_sha256": digest,
        "commands": ["svelte-check --tsgo", "oxlint --deny-warnings", "vp build"],
        "desktop_viewport": [1440, 900],
        "mobile_viewport": [390, 844],
        "mobile_dsf": 2,
        "svelte_check_rc": check_rc,
        "oxlint_rc": lint_rc,
        "vp_build_rc": build_rc,
        "console_errors": len(chrome.get("console_errors", [])),
        "page_errors": len(chrome.get("page_errors", [])),
        "webgl_errors": len(chrome.get("webgl_errors", [])),
        "desktop_overflow_px": chrome.get("desktop_overflow_px", 0),
        "mobile_overflow_px": chrome.get("mobile_overflow_px", 0),
        "chrome_cls": chrome.get("chrome_cls", 0.0),
        "leaked_rafs_after_unmount": chrome.get("leaked_rafs_after_unmount", 0),
        "leaked_webgl_contexts": chrome.get("leaked_webgl_contexts", 0),
        "delta_time": chrome.get("delta_time", 0.0),
        "delta_scroll": chrome.get("delta_scroll", 0.0),
        "delta_pointer": chrome.get("delta_pointer", 0.0),
        "reduced_motion_delta": chrome.get("reduced_motion_delta", 0.0),
        "non_blank_desktop": chrome.get("non_blank_desktop", 0.0),
    }

    return {
        "id": rid,
        "row": row,
        "passed_runtime": len(reasons) == 0,
        "reasons": reasons,
        "telemetry": telemetry,
        "verification": verification,
        "desktop_png": str(cap_dir / "desktop_1440x900.png"),
        "mobile_png": str(cap_dir / "mobile_780x1688.png"),
        "contact_sheet_png": str(cap_dir / "contact_sheet_2x3.png"),
    }


def main() -> int:
    CAPTURES_ROOT.mkdir(parents=True, exist_ok=True)
    candidates: list[dict[str, Any]] = []
    for name in ("glm_scenes_candidates.jsonl", "canon_studies_candidates.jsonl", "glsl_studies_candidates.jsonl"):
        p = ROOT / "data/dec3_motion_corpus" / name
        if p.is_file():
            candidates.extend(read_rows(p))

    print(f"Verifying {len(candidates)} Dec 3, 2026 motion & shader projects...", flush=True)
    results: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for res in ex.map(verify_one_row, candidates):
            results.append(res)
            tag = "PASS" if res["passed_runtime"] else f"FAIL({','.join(res['reasons'][:2])})"
            v = res["verification"]
            print(
                f"  [{tag}] {res['id']} | dt={v['delta_time']:.4f} ds={v['delta_scroll']:.4f} dp={v['delta_pointer']:.4f} "
                f"rm={v['reduced_motion_delta']:.4f} cls={v['chrome_cls']:.4f} raf={v['leaked_rafs_after_unmount']} gl={v['leaked_webgl_contexts']}",
                flush=True,
            )

    # 768-dim DINOv2 diversity gate on all runtime-passing renders
    passing_runtime = [r for r in results if r["passed_runtime"] and Path(r["desktop_png"]).is_file()]
    firewall = DiversityFirewall(
        max_intra_cosine=0.88,
        max_slop_cosine=0.84,
        slop_centroid_path=ROOT / "data/slop_centroid_bank/slop_centroids.json",
    )
    vecs = compute_visual_embeddings_batch([Path(r["desktop_png"]) for r in passing_runtime])

    verified_rows: list[dict[str, Any]] = []
    quarantined: list[dict[str, Any]] = []
    report_records: list[dict[str, Any]] = []

    vec_by_id = {r["id"]: v for r, v in zip(passing_runtime, vecs)}
    for res in results:
        rid = res["id"]
        row = res["row"]
        div_info: dict[str, Any] = {}
        if res["passed_runtime"] and rid in vec_by_id:
            div_info = firewall.evaluate_vector(rid, vec_by_id[rid], register_if_ok=True)
            if not div_info["passed"]:
                res["reasons"].extend(div_info["failure_reasons"])
                res["passed_runtime"] = False

        rec = {
            "id": rid,
            "lane": row["lane"],
            "corpus": row.get("meta", {}).get("corpus"),
            "passed": res["passed_runtime"],
            "reasons": res["reasons"],
            "verification": res["verification"],
            "dinov2": div_info,
            "artifacts": {
                "desktop": str(Path(res["desktop_png"]).relative_to(ROOT)) if Path(res["desktop_png"]).is_file() else None,
                "mobile": str(Path(res["mobile_png"]).relative_to(ROOT)) if Path(res["mobile_png"]).is_file() else None,
                "contact_sheet": str(Path(res["contact_sheet_png"]).relative_to(ROOT)) if Path(res["contact_sheet_png"]).is_file() else None,
            },
        }
        report_records.append(rec)

        if res["passed_runtime"]:
            row.setdefault("meta", {})["verification"] = res["verification"]
            row["meta"]["verification_status"] = "verified_live_chrome_dec3"
            row["meta"]["dinov2"] = {
                "slop_sim": div_info.get("slop_centroid_similarity"),
                "intra_sim": div_info.get("max_intra_cosine"),
            }
            row["meta"]["contact_sheet"] = f"captures_dec3/{rid}/contact_sheet_2x3.png"
            row["meta"]["desktop_png"] = f"captures_dec3/{rid}/desktop_1440x900.png"
            row["meta"]["mobile_png"] = f"captures_dec3/{rid}/mobile_780x1688.png"
            verified_rows.append(row)
        else:
            quarantined.append(rec)

    verified_path = ROOT / "data/dec3_motion_corpus/verified_sft_rows.jsonl"
    verified_sha = write_rows(verified_path, verified_rows)
    report_path = ROOT / "data/dec3_motion_corpus/VERIFICATION_REPORT.json"
    report = {
        "total_candidates": len(results),
        "verified_count": len(verified_rows),
        "quarantined_count": len(quarantined),
        "cross_prompt_diversity": firewall.cross_prompt_diversity(),
        "verified_sha256": verified_sha,
        "records": report_records,
    }
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "total_candidates": len(results),
        "verified_count": len(verified_rows),
        "quarantined_count": len(quarantined),
        "cross_prompt_diversity": firewall.cross_prompt_diversity(),
        "quarantined_ids": [(q["id"], q["reasons"]) for q in quarantined],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
