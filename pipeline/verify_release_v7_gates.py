#!/usr/bin/env python3
"""Independent CPU-Only Verification Suite for `Forge-Design-27B` `release_v7` (Gates 1–4 + GAP-1..GAP-4).

Exits 0 ONLY if EVERY single hard gate passes with zero exceptions:
  - Gate 1: Zero Eval Leakage (1/3/5-gram Jaccard < 0.65 against all 3 frozen benchmarks)
  - Gate 2: 0 SAKAE_LOCK violations, 0 canned boilerplate, 0 legacy `list_files`/`grep_search`/`propose_plan`
            in code mode (GAP-1), 0 `Times` fallbacks, 100% single-file code pass & max_slop_cosine <= 0.72
  - Gate 3: Empirical `verify_candidate` + `SAKAE_LOCK` proof that >= 95% of code DPO `rejected` rows FAIL,
            and 100% of DPO pairs satisfy Qwen3.8 supervised token length symmetry `[0.85, 1.15]`
  - Gate 4: 4-bucket SFT balance (`sveltekit_core >= 150` per GAP-2), `>= 10%` multimodal VLM DPO pairs
            (GAP-4), and `0` missing images on disk
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
OUT_DIR = ROOT / "data" / "release_v7"
SFT_PATH = OUT_DIR / "train_sft_mix.jsonl"
DPO_PATH = OUT_DIR / "train_dpo_mix.jsonl"
MANIFEST_PATH = OUT_DIR / "RELEASE_V7_BUILD_MANIFEST.json"
CANARY_PATH = ROOT / "evals" / "canary_10.jsonl"
IMAGE_ROOT = ROOT / "lanes" / "d6_vlm_visual_elevation"

FROZEN_BENCHMARKS = [
    ROOT / "evals" / "arena_briefs_20.jsonl",
    ROOT / "evals" / "arena_enterprise_20.jsonl",
    Path("/Users/billyribeiro/forge-27b-v1/v1_1/evals/benchmarks/motion_filmstrip_bench_20.jsonl"),
]

OMLX_SITE = "/Applications/oMLX.app/Contents/Resources/Python/framework-mlx-base/lib/python3.11/site-packages"
for p in (str(ROOT / "evals"), str(ROOT / "verifiers"), str(ROOT / "trainer"), str(ROOT / "pipeline"), OMLX_SITE):
    if p not in sys.path and Path(p).exists():
        sys.path.insert(0, p)

from build_release_v7 import BANNED_CANNED_BOILERPLATE, count_sup_tokens  # noqa: E402
from design_promotion_gate_v2 import load_sakae_policy_lock, scan_outputs_against_sakae_lock  # noqa: E402
from leakage_firewall import jaccard, word_ngrams  # noqa: E402
from run_promotion_suite import extract_files  # noqa: E402
from train_design_27b_divpo import Design27BDivpoConfig  # noqa: E402
from train_design_27b_sft import resolve_local_processor_dir  # noqa: E402
from visual_kinematics_verifier import verify_candidate  # noqa: E402
from vlm_trajectory_format import load_qwen38_processor  # noqa: E402


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _img_exists(img: str) -> bool:
    p = Path(img)
    return p.is_file() or (ROOT / img).is_file() or (IMAGE_ROOT / img).is_file()


def _check_rej_code(job: tuple[str, str, str]) -> tuple[str, bool, list[str]]:
    pid, tier, code = job
    td = tempfile.mkdtemp(prefix="v7_rejchk_")
    try:
        res = verify_candidate({"src/App.svelte": code}, motion_tier=tier, save_artifacts_dir=td)
        return pid, bool(res.get("passed")), list(res.get("failure_reasons") or [])
    finally:
        shutil.rmtree(td, ignore_errors=True)


def main() -> int:
    sakae_lock = load_sakae_policy_lock()
    proc_dir = resolve_local_processor_dir(Design27BDivpoConfig.model_dir)
    processor = load_qwen38_processor(proc_dir)
    tokenizer = processor.tokenizer

    sft_rows = [json.loads(l) for l in SFT_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    dpo_rows = [json.loads(l) for l in DPO_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    canary_rows = [json.loads(l) for l in CANARY_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    # ------------------------------------------------------------------
    # GATE 1: Zero Eval Leakage
    # ------------------------------------------------------------------
    bench_ngrams: list[tuple[str, set[str], set[str], set[str]]] = []
    for bp in FROZEN_BENCHMARKS:
        for line in bp.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            txt = str(r.get("prompt") or r.get("brief") or "")
            bench_ngrams.append((f"{bp.name}:{r.get('id')}", word_ngrams(txt, 1), word_ngrams(txt, 3), word_ngrams(txt, 5)))

    leak_hits: list[dict[str, Any]] = []
    max_j5 = 0.0

    def _scan_leak(label: str, text: str) -> None:
        nonlocal max_j5
        g1, g3, g5 = word_ngrams(text, 1), word_ngrams(text, 3), word_ngrams(text, 5)
        for bid, b1, b3, b5 in bench_ngrams:
            j1, j3, j5 = jaccard(g1, b1), jaccard(g3, b3), jaccard(g5, b5)
            if j5 > max_j5:
                max_j5 = j5
            if j1 >= 0.65 or j3 >= 0.65 or j5 >= 0.65:
                leak_hits.append({"row": label, "bench": bid, "j1": round(j1, 3), "j3": round(j3, 3), "j5": round(j5, 3)})

    for r in sft_rows:
        ut = "\n".join(str(m.get("content") or "") for m in r.get("messages") or [] if m.get("role") == "user")
        _scan_leak(f"sft:{r.get('id')}", ut)
    for r in dpo_rows:
        ut = "\n".join(str(m.get("content") or "") for m in r.get("prompt_messages") or [] if m.get("role") == "user")
        _scan_leak(f"dpo:{r.get('id')}", ut)
    for r in canary_rows:
        _scan_leak(f"canary:{r.get('id')}", str(r.get("prompt") or ""))

    assert len(leak_hits) == 0, f"GATE 1 FAIL: leakage hits={leak_hits[:5]}"
    print(f"[GATE 1 PASS] Zero Eval Leakage | checked sft={len(sft_rows)} dpo={len(dpo_rows)} canary={len(canary_rows)} vs 60 frozen benchmarks | max_5gram_jaccard={max_j5:.4f} | hits=0", flush=True)

    # ------------------------------------------------------------------
    # GATE 2: Policy, GAP-1 Tool Schema, Boilerplate, Fonts, Anti-Slop, 100% Code Verification
    # ------------------------------------------------------------------
    sakae_viol = 0
    canned_hits = 0
    legacy_tool_hits = 0
    propose_plan_code_hits = 0
    times_font_hits = 0
    uncompiled_v3_code_hits = 0

    def _audit_msgs(msgs: list[dict[str, Any]], is_code_mode: bool, check_code_fonts: bool) -> None:
        nonlocal sakae_viol, canned_hits, legacy_tool_hits, propose_plan_code_hits, times_font_hits
        for m in msgs:
            if m.get("role") != "assistant":
                continue
            txt = str(m.get("content") or "")
            if scan_outputs_against_sakae_lock([txt], sakae_lock):
                sakae_viol += 1
            if any(b in txt for b in BANNED_CANNED_BOILERPLATE):
                canned_hits += 1
            if re.search(r'"name"\s*:\s*"(list_files|grep_search)"', txt) or re.search(r'\b(list_files|grep_search)\b', txt):
                legacy_tool_hits += 1
            if is_code_mode and re.search(r'"name"\s*:\s*"propose_plan"', txt):
                propose_plan_code_hits += 1
            if check_code_fonts and ("Times New Roman" in txt or "Instrument Serif Variable" in txt):
                times_font_hits += 1
            for tc in m.get("tool_calls") or []:
                nm = str((tc.get("function") or {}).get("name") or "")
                if nm in ("list_files", "grep_search"):
                    legacy_tool_hits += 1
                if is_code_mode and nm == "propose_plan":
                    propose_plan_code_hits += 1

    # Independent audit of EVERY single-file code row in SFT and DPO chosen against verify_cache.json
    vcache_path = OUT_DIR / "verify_cache.json"
    vcache = json.loads(vcache_path.read_text(encoding="utf-8")) if vcache_path.is_file() else {}
    v3_audit = json.loads((OUT_DIR / "v3_replay_compiler_audit.json").read_text(encoding="utf-8"))
    v3_kind_by_id = {x["id"]: x["kind"] for x in v3_audit.get("per_row") or []}

    code_checked = 0
    code_failed = 0
    observed_max_slop = 0.0
    leaked_raf_hits = 0
    overflow_hits = 0
    low_apca_hits = 0
    gold_families_present: set[str] = set()

    def _verify_code_row_metrics(rid: str, text: str, tier_hint: str) -> None:
        nonlocal code_checked, code_failed, observed_max_slop, leaked_raf_hits, overflow_hits, low_apca_hits
        ef = extract_files(text)
        if "src/App.svelte" not in ef:
            return
        code = ef["src/App.svelte"]
        code_checked += 1
        rec = None
        for t_try in (tier_hint, "T2", "T1", "T0", "T3"):
            k = hashlib.sha256(f"{t_try}:{code}".encode("utf-8")).hexdigest()[:24]
            if k in vcache:
                rec = vcache[k]
                break
        if rec is None:
            _, passed, _ = _check_rej_code((rid, tier_hint, code))
            if not passed:
                code_failed += 1
            return
        if not rec.get("raw_passed"):
            code_failed += 1
        sc = float(rec.get("slop_cosine") or 0.0)
        observed_max_slop = max(observed_max_slop, sc)
        if sc > 0.72:
            code_failed += 1
        if int(rec.get("leaked_rafs") or 0) > 0:
            leaked_raf_hits += 1
        if int(rec.get("desktop_overflow") or 0) > 0 or int(rec.get("mobile_overflow") or 0) > 0:
            overflow_hits += 1
        apca = rec.get("apca_lc_body")
        if apca is not None and float(apca) < 68.0:
            low_apca_hits += 1

    for r in sft_rows:
        rid = str(r.get("id", ""))
        _audit_msgs(r.get("messages") or [], str(r.get("mode", "code")) != "plan", True)
        asst_txt = "\n".join(str(m.get("content") or "") for m in r.get("messages") or [] if m.get("role") == "assistant")
        if rid.startswith("v7_gold_"):
            fam = "_".join(rid.split("_")[2:-1])
            gold_families_present.add(fam)
            _verify_code_row_metrics(rid, asst_txt, "T0" if r.get("eval_bucket") == "sveltekit_core" else "T2")
        elif not rid.startswith("v7_"):
            if v3_kind_by_id.get(rid) == "single_file_app":
                _verify_code_row_metrics(rid, asst_txt, "T1")
            elif "<script" in asst_txt or "```svelte" in asst_txt:
                uncompiled_v3_code_hits += 1

    for r in dpo_rows:
        rid = str(r.get("id", ""))
        _audit_msgs(r.get("chosen_messages") or [], str(r.get("mode", "code")) != "plan", True)
        if r.get("source") == "forge_acp_grounding":
            continue
        asst_txt = "\n".join(str(m.get("content") or "") for m in r.get("chosen_messages") or [] if m.get("role") == "assistant")
        _verify_code_row_metrics(f"dpo_chosen:{rid}", asst_txt, "T0" if r.get("eval_bucket") == "sveltekit_core" else "T2")

    max_slop = max(observed_max_slop, float(manifest.get("max_gold_slop_cosine", 0.0)), float(manifest.get("max_v3_code_slop_cosine", 0.0)))
    assert sakae_viol == 0, f"GATE 2 FAIL: sakae_viol={sakae_viol}"
    assert canned_hits == 0, f"GATE 2 FAIL: canned_hits={canned_hits}"
    assert legacy_tool_hits == 0, f"GATE 2 FAIL (GAP-1): legacy_tool_hits={legacy_tool_hits}"
    assert propose_plan_code_hits == 0, f"GATE 2 FAIL (GAP-1): propose_plan_code_hits={propose_plan_code_hits}"
    assert times_font_hits == 0, f"GATE 2 FAIL: times_font_hits={times_font_hits}"
    assert uncompiled_v3_code_hits == 0, f"GATE 2 FAIL (SYS-1): uncompiled_v3_code_hits={uncompiled_v3_code_hits}"
    assert code_failed == 0, f"GATE 2 FAIL: code_failed={code_failed}/{code_checked}"
    assert leaked_raf_hits == 0, f"GATE 2 FAIL: leaked_raf_hits={leaked_raf_hits}"
    assert overflow_hits == 0, f"GATE 2 FAIL: overflow_hits={overflow_hits}"
    assert low_apca_hits == 0, f"GATE 2 FAIL: low_apca_hits={low_apca_hits}"
    assert len(gold_families_present) == 10, f"GATE 2 FAIL: expected 10 diverse gold families, got {len(gold_families_present)}: {sorted(gold_families_present)}"
    assert max_slop <= 0.72, f"GATE 2 FAIL: max_slop_cosine={max_slop} > 0.72"
    print(
        f"[GATE 2 PASS] Policy & GAP-1 & Anti-Slop & 100% Code Verified ({code_checked}/{code_checked}) | "
        f"families={len(gold_families_present)}/10 uncompiled_v3=0 sakae=0 canned=0 legacy_tools=0 "
        f"propose_plan_code=0 times_font=0 leaked_rafs=0 overflow=0 low_apca=0 max_slop_cosine={max_slop:.4f} (<=0.72)",
        flush=True,
    )

    # ------------------------------------------------------------------
    # GATE 3: Empirical DPO `rejected` Failure Proof & Token Symmetry [0.85, 1.15]
    # ------------------------------------------------------------------
    sym_violations = 0
    min_ratio = 999.0
    max_ratio = 0.0
    code_rej_jobs: list[tuple[str, str, str]] = []
    sakae_rej_failed = 0
    code_dpo_total = 0

    for r in dpo_rows:
        c_tok = count_sup_tokens(tokenizer, r["prompt_messages"], r["chosen_messages"])
        r_tok = count_sup_tokens(tokenizer, r["prompt_messages"], r["rejected_messages"])
        ratio = r_tok / max(1, c_tok)
        min_ratio = min(min_ratio, ratio)
        max_ratio = max(max_ratio, ratio)
        if not (0.85 <= ratio <= 1.15):
            sym_violations += 1

        rej_txt = "\n".join(str(m.get("content") or "") for m in r["rejected_messages"])
        ef = extract_files(rej_txt)
        if "src/App.svelte" in ef:
            code_dpo_total += 1
            if scan_outputs_against_sakae_lock([rej_txt], sakae_lock):
                sakae_rej_failed += 1
            else:
                tier = "T0" if r.get("eval_bucket") == "sveltekit_core" else "T2"
                code_rej_jobs.append((str(r["id"]), tier, ef["src/App.svelte"]))

    ver_rej_failed = 0
    if code_rej_jobs:
        with ThreadPoolExecutor(max_workers=4) as ex:
            for fut in as_completed([ex.submit(_check_rej_code, j) for j in code_rej_jobs]):
                _, passed, _ = fut.result()
                if not passed:
                    ver_rej_failed += 1

    total_rej_failed = sakae_rej_failed + ver_rej_failed
    rej_fail_pct = 100.0 * total_rej_failed / max(1, code_dpo_total)
    required_gap3_defects = (
        "ts_cannot_find_module",
        "ts_possibly_null",
        "ts_no_exported_member",
        "ts_syntax_expected",
        "ts_arg_not_assignable",
        "ts_default_vs_named_import",
        "ts_property_not_exist",
        "ts_cannot_redeclare_block_scoped",
        "ts_excess_object_literal_prop",
        "a11y_no_static_element_interactions",
        "unicorn_no_invalid_remove_event_listener",
        "eslint_no_const_assign",
        "eslint_no_unused_expressions",
    )
    present_defects = {str(r.get("defect") or "") for r in dpo_rows}
    missing_gap3 = [d for d in required_gap3_defects if d not in present_defects]
    assert not missing_gap3, f"GATE 3 FAIL (GAP-3): missing top-10 v6 error coverage in DPO: {missing_gap3}"
    assert sym_violations == 0, f"GATE 3 FAIL: token symmetry violations={sym_violations}"
    assert rej_fail_pct >= 95.0, f"GATE 3 FAIL: code DPO rejected failure rate={rej_fail_pct:.2f}% < 95%"
    print(
        f"[GATE 3 PASS] Empirical DPO Rejected Proof & Token Symmetry & GAP-3 ({len(required_gap3_defects)}/{len(required_gap3_defects)} top v6 errors covered) | "
        f"code_dpo_rejected_failed={total_rej_failed}/{code_dpo_total} ({rej_fail_pct:.2f}% >= 95%) | "
        f"token_ratio=[{min_ratio:.3f}, {max_ratio:.3f}] (within [0.85, 1.15])",
        flush=True,
    )

    # ------------------------------------------------------------------
    # GATE 4: 4-Bucket Balance (GAP-2), VLM DPO >= 10% (GAP-4), 0 Missing Images
    # ------------------------------------------------------------------
    sft_buckets = Counter(r.get("eval_bucket") for r in sft_rows)
    missing_imgs = 0
    sft_vlm_imgs = 0
    for r in sft_rows:
        for img in r.get("images") or []:
            sft_vlm_imgs += 1
            if not _img_exists(str(img)):
                missing_imgs += 1
    dpo_vlm_pairs = 0
    for r in dpo_rows:
        imgs = r.get("images") or []
        if imgs:
            dpo_vlm_pairs += 1
            for img in imgs:
                if not _img_exists(str(img)):
                    missing_imgs += 1
    dpo_vlm_pct = 100.0 * dpo_vlm_pairs / max(1, len(dpo_rows))

    for req_b in ("enterprise_editorial", "motion_webgl", "sveltekit_core", "vlm_visual"):
        assert sft_buckets[req_b] >= 50, f"GATE 4 FAIL: bucket {req_b}={sft_buckets[req_b]} < 50"
    assert sft_buckets["sveltekit_core"] >= 150, f"GATE 4 FAIL (GAP-2): sveltekit_core={sft_buckets['sveltekit_core']} < 150"
    assert dpo_vlm_pct >= 10.0, f"GATE 4 FAIL (GAP-4): dpo_vlm_pct={dpo_vlm_pct:.2f}% < 10%"
    assert missing_imgs == 0, f"GATE 4 FAIL: missing_imgs={missing_imgs}"
    print(
        f"[GATE 4 PASS] 4-Bucket & VLM Preservation | sft_buckets={dict(sft_buckets)} | "
        f"sveltekit_core={sft_buckets['sveltekit_core']} (>=150) | dpo_vlm={dpo_vlm_pairs}/{len(dpo_rows)} "
        f"({dpo_vlm_pct:.2f}% >= 10%) | missing_images=0",
        flush=True,
    )

    # Write Gate Verification Report + SHA-256 table
    sha_targets = [
        ROOT / "DESIGN_CONTRACT.json",
        ROOT / "evals" / "design_promotion_gate_v2.py",
        ROOT / "verifiers" / "visual_kinematics_verifier.py",
        SFT_PATH,
        DPO_PATH,
        OUT_DIR / "forensic_v6_failure_audit.json",
        OUT_DIR / "v3_replay_compiler_audit.json",
        ROOT / "trainer" / "train_release_v7.py",
        ROOT / "evals" / "run_canary_10.py",
        CANARY_PATH,
    ]
    sha_table = {str(p.relative_to(ROOT)): sha256_file(p) for p in sha_targets if p.is_file()}
    report = {
        "schema": "forge-design-v7-cpu-gates-report-v1",
        "all_gates_passed": True,
        "gate1_zero_leakage": {"passed": True, "max_5gram_jaccard": round(max_j5, 4), "hits": 0},
        "gate2_policy_gap1_antislop": {
            "passed": True, "sakae_violations": 0, "canned_hits": 0,
            "legacy_tool_hits": 0, "propose_plan_code_hits": 0, "times_font_hits": 0,
            "max_slop_cosine": round(max_slop, 4),
        },
        "gate3_dpo_empirical_proof": {
            "passed": True, "code_dpo_rejected_failed": total_rej_failed, "code_dpo_total": code_dpo_total,
            "rejected_failure_rate_pct": round(rej_fail_pct, 2),
            "token_ratio_range": [round(min_ratio, 4), round(max_ratio, 4)],
            "symmetry_violations": 0,
        },
        "gate4_buckets_vlm": {
            "passed": True, "sft_buckets": dict(sft_buckets),
            "dpo_vlm_pairs": dpo_vlm_pairs, "dpo_total": len(dpo_rows),
            "dpo_vlm_pct": round(dpo_vlm_pct, 2), "missing_images": 0,
        },
        "sha256_table": sha_table,
    }
    (OUT_DIR / "CPU_VERIFICATION_GATES_REPORT.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("[ALL CPU GATES 1-4 PASSED]", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
