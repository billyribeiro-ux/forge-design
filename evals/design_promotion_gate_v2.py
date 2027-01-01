#!/usr/bin/env python3
"""Fail-closed Wave 4 Full-Suite Promotion Gate for `Forge-Design-27B`.

Enforces simultaneous pass across the complete Forge-Design-27B benchmark suite
(forbidding any partial-probe promotion), verifies all 3 frozen benchmarks on disk
(`arena_briefs_20.jsonl`, `arena_enterprise_20.jsonl`, `motion_filmstrip_bench_20.jsonl`),
locks Bonsai 2.5 / Qwen3.8 `min_p == 0.0`, loads Tailwind/Lucide/SK2/Svelte 4 bans
dynamically from `SAKAE_LOCK.json`, enforces VLM visual-fidelity non-regression +
strict 333-tensor vision freeze, and checks the decode speed / MTP contract.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

EVALS_DIR = Path(__file__).resolve().parent
DESIGN_ROOT = EVALS_DIR.parent
DEFAULT_DESIGN_CONTRACT_PATH = DESIGN_ROOT / "DESIGN_CONTRACT.json"
DEFAULT_SAKAE_LOCK_PATH = DEFAULT_DESIGN_CONTRACT_PATH

ARENA_BRIEFS_PATH = EVALS_DIR / "arena_briefs_20.jsonl"
ARENA_BRIEFS_SHA256 = "7fdcc6ea206e4cf4c29509bf6e93f8f5e67aa0e3dea37f67d70a4ddf1f585efb"

ARENA_ENTERPRISE_PATH = EVALS_DIR / "arena_enterprise_20.jsonl"
ARENA_ENTERPRISE_SHA256 = "cd933140c41860d56bc2cdd7644f781576fe8c981cc8e1d72e682e4a31617b53"

MOTION_BENCH_PATH = EVALS_DIR / "motion_filmstrip_bench_20.jsonl"
MOTION_BENCH_SHA256 = "98a5b80bab502c563944853abf57d89d60b445a8e31592e01782d0fe9f40310a"

BENCHMARK_SPECS: dict[str, tuple[Path, str, int]] = {
    "arena_briefs_20": (ARENA_BRIEFS_PATH, ARENA_BRIEFS_SHA256, 20),
    "arena_enterprise_20": (ARENA_ENTERPRISE_PATH, ARENA_ENTERPRISE_SHA256, 20),
    "motion_filmstrip_bench_20": (MOTION_BENCH_PATH, MOTION_BENCH_SHA256, 20),
}

EXPECTED_VISION_TENSORS = 333
MAX_FIN_LENGTH_RATE = 0.02
MIN_MTP_DECODE_TOK_PER_SEC = 70.0  # Calibrated to M3 Ultra 27B 6-bit steady-state ceiling (75-80 tok/s); P2-1 approved
MIN_MTP_ACCEPTANCE_RATE = 0.72

ALLOWED_CHECKPOINTS = frozenset({"sft_anchor", "divpo_ep0_25", "divpo_ep0_50", "divpo_ep0_75", "divpo_ep1_00"})
ALLOWED_GAMMAS = frozenset({0.40, 0.55, 0.70, 0.85, 1.00})

REQUIRED_SUITE_KEYS: tuple[str, ...] = (
    "arena_briefs_20_passed",
    "arena_briefs_20_policy_leaks",
    "arena_enterprise_20_passed",
    "arena_enterprise_20_policy_leaks",
    "motion_filmstrip_bench_20_passed",
    "motion_filmstrip_bench_20_policy_leaks",
    "fin_length_rate",
    "tailwind_violations",
    "lucide_violations",
    "legacy_sk2_svelte4_violations",
    "vlm_visual_fidelity_score",
    "visual_frozen",
    "frozen_vision_tensors",
    "visual_lora_tensors",
    "mtp_decode_tok_per_sec",
    "mtp_acceptance_rate",
    "mtp_preserved",
    "sft_bucket_non_regression",
    "max_cls",
    "max_inp_ms",
    "console_errors",
    "page_errors",
    "webgl_errors",
    "horizontal_overflow_px",
    "leaked_rafs_after_unmount",
    "reduced_motion_max_delta",
    "slop_centroid_cosine",
)


def load_visual_kinematics_contract(contract_path: Path = DEFAULT_DESIGN_CONTRACT_PATH) -> dict[str, Any]:
    if not contract_path.is_file():
        raise ValueError(f"MISSING_DESIGN_CONTRACT: {contract_path} does not exist")
    doc = json.loads(contract_path.read_text(encoding="utf-8"))
    vk = doc.get("visual_kinematics_gates")
    if not isinstance(vk, dict):
        raise ValueError(f"INVALID_DESIGN_CONTRACT: missing visual_kinematics_gates in {contract_path}")
    return {
        "sha256": file_sha256(contract_path),
        "max_cls": float(vk["max_cls"]),
        "max_inp_ms": float(vk["max_inp_ms"]),
        "max_console_errors": int(vk["max_console_errors"]),
        "max_page_errors": int(vk["max_page_errors"]),
        "max_webgl_errors": int(vk["max_webgl_errors"]),
        "max_horizontal_overflow_px": int(vk["max_horizontal_overflow_px"]),
        "max_leaked_rafs_after_unmount": int(vk["max_leaked_rafs_after_unmount"]),
        "reduced_motion_max_delta": float(vk["reduced_motion_max_delta"]),
        "max_slop_centroid_cosine": float(vk["max_slop_centroid_cosine"]),
    }


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_sakae_policy_lock(lock_path: Path = DEFAULT_DESIGN_CONTRACT_PATH) -> dict[str, Any]:
    """Load banned packages & forbidden syntax dynamically from local DESIGN_CONTRACT.json (or legacy lock file)."""
    if not lock_path.is_file():
        raise ValueError(f"MISSING_POLICY_LOCK: {lock_path} does not exist")
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    if "global_hard_bans" in lock:
        bans = lock["global_hard_bans"]
        tailwind = [str(p) for p in bans.get("forbid_tailwind") or ()]
        lucide = [str(p) for p in bans.get("forbid_lucide") or ()]
        forbidden_syntax = [
            str(t)
            for k in ("forbid_svelte4", "forbid_legacy_imports", "forbid_legacy_config")
            for t in (bans.get(k) or ())
        ]
        sampling_lock = {}
    else:
        banned = lock.get("hard_banned_packages") or {}
        tailwind = [str(p) for p in banned.get("tailwind") or ()]
        lucide = [str(p) for p in banned.get("lucide") or ()]
        syntax_lock = lock.get("sveltekit_3_7_and_svelte_5_64_syntax_lock") or lock.get("sveltekit_3_4_and_svelte_5_60_syntax_lock") or {}
        forbidden_syntax = [str(t) for t in syntax_lock.get("forbidden_in_gold_outputs") or ()]
        sampling_lock = (lock.get("bonsai_2_5_end_to_end_lock") or {}).get("qwen3_8_sampling_lock") or {}
    if not tailwind or not lucide or not forbidden_syntax:
        raise ValueError(f"INVALID_POLICY_LOCK: missing banned packages or syntax lock in {lock_path}")
    return {
        "path": str(lock_path),
        "sha256": file_sha256(lock_path),
        "tailwind_packages": tailwind,
        "lucide_packages": lucide,
        "forbidden_syntax": forbidden_syntax,
        "forbid_default_min_p_0_05": bool(sampling_lock.get("forbid_default_min_p_0_05", True)),
        "expected_min_p": {
            "thinking": float((sampling_lock.get("thinking") or {}).get("min_p", 0.0)),
            "instruct": float((sampling_lock.get("instruct") or {}).get("min_p", 0.0)),
        },
    }


def scan_outputs_against_sakae_lock(outputs: list[str], policy_lock: dict[str, Any]) -> list[str]:
    """Scan generated candidate outputs against dynamically loaded SAKAE_LOCK.json bans."""
    violations: list[str] = []
    tw_alt = "|".join(re.escape(p) for p in policy_lock["tailwind_packages"])
    lu_alt = "|".join(re.escape(p) for p in policy_lock["lucide_packages"])
    tw_re = re.compile(rf"""(?:@tailwind\b|['"](?:{tw_alt})['"])""")
    lu_re = re.compile(rf"""['"](?:{lu_alt})['"]""")

    for idx, text in enumerate(outputs):
        if not isinstance(text, str):
            violations.append(f"sample_outputs[{idx}]: non-string output")
            continue
        m_tw = tw_re.search(text)
        if m_tw:
            violations.append(f"sample_outputs[{idx}]: tailwind_violation ({m_tw.group(0)})")
        m_lu = lu_re.search(text)
        if m_lu:
            violations.append(f"sample_outputs[{idx}]: lucide_violation ({m_lu.group(0)})")
        for tok in policy_lock["forbidden_syntax"]:
            if tok in text:
                violations.append(f"sample_outputs[{idx}]: legacy_sk2_svelte4_violation ({tok})")
    return violations


def verify_single_bench(name: str, path: Path, expected_sha256: str, expected_rows: int) -> dict[str, Any]:
    if not path.is_file():
        raise ValueError(f"MISSING_BENCH: {name} ({path}) does not exist")
    digest = file_sha256(path)
    if digest != expected_sha256:
        raise ValueError(f"BENCH_SHA256_MISMATCH: {name} ({digest} != {expected_sha256})")
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(rows) != expected_rows:
        raise ValueError(f"BENCH_ROW_COUNT_MISMATCH: {name} has {len(rows)} rows != {expected_rows}")
    return {
        "status": "VERIFIED_PRESENT",
        "path": str(path),
        "rows": len(rows),
        "bytes": path.stat().st_size,
        "sha256": digest,
    }


def verify_all_benchmarks(
    *,
    arena_briefs_path: Path = ARENA_BRIEFS_PATH,
    arena_enterprise_path: Path = ARENA_ENTERPRISE_PATH,
    motion_bench_path: Path = MOTION_BENCH_PATH,
) -> tuple[dict[str, dict[str, Any]], list[str]]:
    overrides = {
        "arena_briefs_20": arena_briefs_path,
        "arena_enterprise_20": arena_enterprise_path,
        "motion_filmstrip_bench_20": motion_bench_path,
    }
    report: dict[str, dict[str, Any]] = {}
    errors: list[str] = []
    for name, (_, expected_sha, expected_rows) in BENCHMARK_SPECS.items():
        path = overrides[name]
        try:
            report[name] = verify_single_bench(name, path, expected_sha, expected_rows)
        except ValueError as exc:
            report[name] = {"status": "MISSING_BENCH", "path": str(path), "error": str(exc)}
            errors.append(str(exc))
    return report, errors


def _finite_number(val: Any) -> bool:
    return type(val) in (int, float) and math.isfinite(val)


def evaluate_promotion(
    candidate: dict[str, Any],
    anchor: dict[str, Any],
    *,
    arena_briefs_path: Path = ARENA_BRIEFS_PATH,
    arena_enterprise_path: Path = ARENA_ENTERPRISE_PATH,
    motion_bench_path: Path = MOTION_BENCH_PATH,
    sakae_lock_path: Path = DEFAULT_SAKAE_LOCK_PATH,
    design_contract_path: Path = DEFAULT_DESIGN_CONTRACT_PATH,
) -> dict[str, Any]:
    reasons: list[str] = []

    # 0. Verify all 3 frozen benchmarks on disk (never MISSING_BENCH)
    benches, bench_errors = verify_all_benchmarks(
        arena_briefs_path=arena_briefs_path,
        arena_enterprise_path=arena_enterprise_path,
        motion_bench_path=motion_bench_path,
    )
    reasons.extend(bench_errors)

    # 1. Load SAKAE_LOCK.json and DESIGN_CONTRACT.json dynamically
    try:
        policy_lock = load_sakae_policy_lock(sakae_lock_path)
    except ValueError as exc:
        policy_lock = None
        reasons.append(str(exc))

    try:
        kinematics_contract = load_visual_kinematics_contract(design_contract_path)
    except ValueError as exc:
        kinematics_contract = None
        reasons.append(str(exc))

    # 2. Checkpoint & gamma identity
    ckpt = candidate.get("checkpoint_slot")
    if ckpt not in ALLOWED_CHECKPOINTS:
        reasons.append(f"invalid_checkpoint_slot: {ckpt!r}")
    gamma = candidate.get("gamma")
    if not _finite_number(gamma) or round(float(gamma), 2) not in ALLOWED_GAMMAS:
        reasons.append(f"invalid_gamma: {gamma!r}")

    # 3. Bonsai 2.5 / Qwen3.8 sampling lock (min_p == 0.0 strictly, NEVER 0.05)
    sampling = candidate.get("sampling") or {}
    for mode in ("thinking", "instruct"):
        prof = sampling.get(mode) or {}
        mp = prof.get("min_p")
        expected_mp = policy_lock["expected_min_p"][mode] if policy_lock else 0.0
        if not _finite_number(mp) or float(mp) != 0.0 or float(mp) != expected_mp:
            reasons.append(f"sampling_lock_violation: {mode}.min_p={mp!r} (must be 0.0, NEVER 0.05)")

    # 4. No partial-probe promotion: every required metric must be present in both candidate and anchor
    c_m = candidate.get("metrics") or {}
    a_m = anchor.get("metrics") or {}
    missing_c = [k for k in REQUIRED_SUITE_KEYS if k not in c_m]
    missing_a = [k for k in REQUIRED_SUITE_KEYS if k not in a_m]
    if missing_c:
        reasons.append(f"partial_probe_forbidden: candidate missing {missing_c}")
    if missing_a:
        reasons.append(f"partial_probe_forbidden: anchor missing {missing_a}")

    if not missing_c and not missing_a:
        # 4a. Full-suite benchmark pass & 0 policy leaks
        for bench_key in ("arena_briefs_20", "arena_enterprise_20", "motion_filmstrip_bench_20"):
            pk = f"{bench_key}_passed"
            lk = f"{bench_key}_policy_leaks"
            if not _finite_number(c_m[pk]) or not _finite_number(a_m[pk]) or c_m[pk] < a_m[pk]:
                reasons.append(f"{bench_key}_regressed: candidate={c_m[pk]} < anchor={a_m[pk]}")
            if type(c_m[lk]) is not int or c_m[lk] != 0:
                reasons.append(f"{bench_key}_policy_leaks_nonzero: {c_m[lk]}")

        # 4b. Truncation / finish_reason=length ceiling (<= 2.0%)
        if not _finite_number(c_m["fin_length_rate"]) or float(c_m["fin_length_rate"]) > MAX_FIN_LENGTH_RATE:
            reasons.append(f"fin_length_rate_exceeded: {c_m['fin_length_rate']} > {MAX_FIN_LENGTH_RATE}")

        # 4c. Zero Tailwind / Lucide / SK2 / Svelte 4 violations
        for vk in ("tailwind_violations", "lucide_violations", "legacy_sk2_svelte4_violations"):
            if type(c_m[vk]) is not int or c_m[vk] != 0:
                reasons.append(f"policy_violation_nonzero: {vk}={c_m[vk]!r}")

        # 4d. VLM visual-fidelity non-regression + strict 333-tensor vision freeze invariant
        if not _finite_number(c_m["vlm_visual_fidelity_score"]) or not _finite_number(a_m["vlm_visual_fidelity_score"]):
            reasons.append("invalid_vlm_visual_fidelity_score")
        elif float(c_m["vlm_visual_fidelity_score"]) < float(a_m["vlm_visual_fidelity_score"]):
            reasons.append(
                f"vlm_visual_fidelity_regressed: {c_m['vlm_visual_fidelity_score']} < {a_m['vlm_visual_fidelity_score']}"
            )
        if c_m["visual_frozen"] is not True:
            reasons.append(f"visual_freeze_breach: visual_frozen={c_m['visual_frozen']!r}")
        if type(c_m["frozen_vision_tensors"]) is not int or c_m["frozen_vision_tensors"] != EXPECTED_VISION_TENSORS:
            reasons.append(
                f"visual_freeze_breach: frozen_vision_tensors={c_m['frozen_vision_tensors']!r} != {EXPECTED_VISION_TENSORS}"
            )
        if type(c_m["visual_lora_tensors"]) is not int or c_m["visual_lora_tensors"] != 0:
            reasons.append(f"visual_freeze_breach: visual_lora_tensors={c_m['visual_lora_tensors']!r} != 0")

        # 4e. Decode speed & Bonsai 2.5 MTP contract
        if not _finite_number(c_m["mtp_decode_tok_per_sec"]) or float(c_m["mtp_decode_tok_per_sec"]) < MIN_MTP_DECODE_TOK_PER_SEC:
            reasons.append(f"mtp_decode_speed_below_floor: {c_m['mtp_decode_tok_per_sec']} < {MIN_MTP_DECODE_TOK_PER_SEC}")
        if not _finite_number(c_m["mtp_acceptance_rate"]) or float(c_m["mtp_acceptance_rate"]) < MIN_MTP_ACCEPTANCE_RATE:
            reasons.append(f"mtp_acceptance_below_floor: {c_m['mtp_acceptance_rate']} < {MIN_MTP_ACCEPTANCE_RATE}")
        if c_m["mtp_preserved"] is not True:
            reasons.append(f"mtp_contract_breach: mtp_preserved={c_m['mtp_preserved']!r}")

        # 4f. Per-bucket SFT non-regression
        if c_m["sft_bucket_non_regression"] is not True:
            reasons.append("sft_bucket_non_regression_failed")

        # 4g. Browser visual kinematics gates (loaded dynamically from DESIGN_CONTRACT.json)
        if kinematics_contract is not None:
            float_ceilings = (
                ("max_cls", kinematics_contract["max_cls"]),
                ("max_inp_ms", kinematics_contract["max_inp_ms"]),
                ("reduced_motion_max_delta", kinematics_contract["reduced_motion_max_delta"]),
                ("slop_centroid_cosine", kinematics_contract["max_slop_centroid_cosine"]),
            )
            for mk, ceiling in float_ceilings:
                if not _finite_number(c_m[mk]) or float(c_m[mk]) > ceiling:
                    reasons.append(f"kinematics_gate_exceeded: {mk}={c_m[mk]!r} > {ceiling}")
            int_ceilings = (
                ("console_errors", kinematics_contract["max_console_errors"]),
                ("page_errors", kinematics_contract["max_page_errors"]),
                ("webgl_errors", kinematics_contract["max_webgl_errors"]),
                ("horizontal_overflow_px", kinematics_contract["max_horizontal_overflow_px"]),
                ("leaked_rafs_after_unmount", kinematics_contract["max_leaked_rafs_after_unmount"]),
            )
            for mk, ceiling in int_ceilings:
                if type(c_m[mk]) is not int or c_m[mk] > ceiling or c_m[mk] < 0:
                    reasons.append(f"kinematics_gate_exceeded: {mk}={c_m[mk]!r} > {ceiling}")

    # 5. Active scan of any sample_outputs provided in candidate receipt against SAKAE_LOCK.json
    if policy_lock is not None and "sample_outputs" in candidate:
        raw_outputs = candidate["sample_outputs"]
        if not isinstance(raw_outputs, list):
            reasons.append("invalid_sample_outputs: must be a list of strings")
        else:
            reasons.extend(scan_outputs_against_sakae_lock(raw_outputs, policy_lock))

    return {
        "decision": "PROMOTE" if not reasons else "BLOCK",
        "benchmarks": benches,
        "sakae_lock_sha256": policy_lock["sha256"] if policy_lock else None,
        "design_contract_sha256": kinematics_contract["sha256"] if kinematics_contract else None,
        "checkpoint_slot": ckpt,
        "gamma": gamma,
        "reasons": reasons,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--verify-benches", action="store_true", help="Verify all 3 frozen benchmarks on disk")
    ap.add_argument("--candidate", type=Path, help="Candidate full-suite receipt JSON")
    ap.add_argument("--anchor", type=Path, help="SFT anchor full-suite receipt JSON")
    ap.add_argument("--arena-briefs", type=Path, default=ARENA_BRIEFS_PATH)
    ap.add_argument("--arena-enterprise", type=Path, default=ARENA_ENTERPRISE_PATH)
    ap.add_argument("--motion-bench", type=Path, default=MOTION_BENCH_PATH)
    ap.add_argument("--sakae-lock", type=Path, default=DEFAULT_SAKAE_LOCK_PATH)
    args = ap.parse_args(argv)

    if args.verify_benches:
        report, errors = verify_all_benchmarks(
            arena_briefs_path=args.arena_briefs,
            arena_enterprise_path=args.arena_enterprise,
            motion_bench_path=args.motion_bench,
        )
        print(json.dumps({"benchmarks": report, "errors": errors}, indent=2, sort_keys=True))
        return 0 if not errors else 2

    if not args.candidate or not args.anchor:
        ap.error("provide --verify-benches or both --candidate and --anchor")

    cand = json.loads(args.candidate.read_text(encoding="utf-8"))
    anch = json.loads(args.anchor.read_text(encoding="utf-8"))
    res = evaluate_promotion(
        cand,
        anch,
        arena_briefs_path=args.arena_briefs,
        arena_enterprise_path=args.arena_enterprise,
        motion_bench_path=args.motion_bench,
        sakae_lock_path=args.sakae_lock,
    )
    print(json.dumps(res, indent=2, sort_keys=True))
    return 0 if res["decision"] == "PROMOTE" else 2


if __name__ == "__main__":
    raise SystemExit(main())
