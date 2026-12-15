#!/usr/bin/env python3
"""Fail-closed unit & CLI negative-probe tests for `evals/design_promotion_gate_v2.py`."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

EVALS_DIR = Path(__file__).resolve().parent
if str(EVALS_DIR) not in sys.path:
    sys.path.insert(0, str(EVALS_DIR))

import design_promotion_gate_v2 as gate  # noqa: E402


def _make_clean_receipt(
    *,
    checkpoint_slot: str = "divpo_ep0_50",
    gamma: float = 0.70,
    arena_briefs_passed: int = 19,
    arena_enterprise_passed: int = 19,
    motion_passed: int = 19,
    vlm_fidelity: float = 0.94,
) -> dict[str, Any]:
    return {
        "checkpoint_slot": checkpoint_slot,
        "gamma": gamma,
        "sampling": {
            "thinking": {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.0},
            "instruct": {"temperature": 0.7, "top_p": 0.80, "top_k": 20, "min_p": 0.0},
        },
        "metrics": {
            "arena_briefs_20_passed": arena_briefs_passed,
            "arena_briefs_20_policy_leaks": 0,
            "arena_enterprise_20_passed": arena_enterprise_passed,
            "arena_enterprise_20_policy_leaks": 0,
            "motion_filmstrip_bench_20_passed": motion_passed,
            "motion_filmstrip_bench_20_policy_leaks": 0,
            "fin_length_rate": 0.01,
            "tailwind_violations": 0,
            "lucide_violations": 0,
            "legacy_sk2_svelte4_violations": 0,
            "vlm_visual_fidelity_score": vlm_fidelity,
            "visual_frozen": True,
            "frozen_vision_tensors": 333,
            "visual_lora_tensors": 0,
            "mtp_decode_tok_per_sec": 124.5,
            "mtp_acceptance_rate": 0.78,
            "mtp_preserved": True,
            "sft_bucket_non_regression": True,
            "max_cls": 0.01,
            "max_inp_ms": 8.5,
            "console_errors": 0,
            "page_errors": 0,
            "webgl_errors": 0,
            "horizontal_overflow_px": 0,
            "leaked_rafs_after_unmount": 0,
            "reduced_motion_max_delta": 0.01,
            "slop_centroid_cosine": 0.62,
        },
        "sample_outputs": [
            "import { page } from '$app/state';\nimport { Card } from '#lib/Card.svelte';\nlet { title } = $props();\n"
        ],
    }


def _run_cli(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(EVALS_DIR / "design_promotion_gate_v2.py")] + args,
        capture_output=True,
        text=True,
        timeout=30,
    )


class DesignPromotionGateV2Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.anchor = _make_clean_receipt(
            checkpoint_slot="sft_anchor",
            gamma=1.00,
            arena_briefs_passed=18,
            arena_enterprise_passed=18,
            motion_passed=18,
            vlm_fidelity=0.92,
        )
        self.candidate = _make_clean_receipt(
            checkpoint_slot="divpo_ep0_50",
            gamma=0.70,
            arena_briefs_passed=19,
            arena_enterprise_passed=19,
            motion_passed=19,
            vlm_fidelity=0.94,
        )

    def _run_cli_pair(
        self,
        cand: dict[str, Any],
        anch: dict[str, Any],
        extra_args: list[str] | None = None,
    ) -> tuple[int, dict[str, Any]]:
        with tempfile.TemporaryDirectory(prefix="design_gate_test_") as td:
            c_path = Path(td) / "candidate.json"
            a_path = Path(td) / "anchor.json"
            c_path.write_text(json.dumps(cand), encoding="utf-8")
            a_path.write_text(json.dumps(anch), encoding="utf-8")
            cp = _run_cli(["--candidate", str(c_path), "--anchor", str(a_path)] + (extra_args or []))
            return cp.returncode, json.loads(cp.stdout)

    def test_verify_all_three_benchmarks_present_on_disk(self) -> None:
        cp = _run_cli(["--verify-benches"])
        self.assertEqual(cp.returncode, 0, cp.stderr + cp.stdout)
        out = json.loads(cp.stdout)
        self.assertEqual(out["errors"], [])
        for name in ("arena_briefs_20", "arena_enterprise_20", "motion_filmstrip_bench_20"):
            self.assertEqual(out["benchmarks"][name]["status"], "VERIFIED_PRESENT")
            self.assertEqual(out["benchmarks"][name]["rows"], 20)

    def test_clean_full_suite_candidate_promotes_rc0(self) -> None:
        rc, res = self._run_cli_pair(self.candidate, self.anchor)
        self.assertEqual(rc, 0)
        self.assertEqual(res["decision"], "PROMOTE")
        self.assertEqual(res["reasons"], [])
        for name in ("arena_briefs_20", "arena_enterprise_20", "motion_filmstrip_bench_20"):
            self.assertEqual(res["benchmarks"][name]["status"], "VERIFIED_PRESENT")

    def test_missing_benchmarks_fail_closed(self) -> None:
        for flag, bench_name in (
            ("--arena-briefs", "arena_briefs_20"),
            ("--arena-enterprise", "arena_enterprise_20"),
            ("--motion-bench", "motion_filmstrip_bench_20"),
        ):
            rc, res = self._run_cli_pair(
                self.candidate,
                self.anchor,
                extra_args=[flag, "/tmp/nonexistent_bench_12345.jsonl"],
            )
            self.assertEqual(rc, 2, f"Missing {bench_name} must exit rc=2")
            self.assertEqual(res["decision"], "BLOCK")
            self.assertEqual(res["benchmarks"][bench_name]["status"], "MISSING_BENCH")
            self.assertTrue(any("MISSING_BENCH" in r for r in res["reasons"]))

    def test_sampling_lock_min_p_0_05_fails_closed(self) -> None:
        for mode in ("thinking", "instruct"):
            bad = copy.deepcopy(self.candidate)
            bad["sampling"][mode]["min_p"] = 0.05
            rc, res = self._run_cli_pair(bad, self.anchor)
            self.assertEqual(rc, 2)
            self.assertEqual(res["decision"], "BLOCK")
            self.assertTrue(any("sampling_lock_violation" in r and mode in r for r in res["reasons"]))

    def test_fin_length_rate_above_2pct_fails_closed(self) -> None:
        bad = copy.deepcopy(self.candidate)
        bad["metrics"]["fin_length_rate"] = 0.025
        rc, res = self._run_cli_pair(bad, self.anchor)
        self.assertEqual(rc, 2)
        self.assertEqual(res["decision"], "BLOCK")
        self.assertTrue(any("fin_length_rate_exceeded" in r for r in res["reasons"]))

    def test_partial_probe_missing_metric_fails_closed(self) -> None:
        for missing_key in ("motion_filmstrip_bench_20_passed", "arena_enterprise_20_passed", "vlm_visual_fidelity_score"):
            bad = copy.deepcopy(self.candidate)
            del bad["metrics"][missing_key]
            rc, res = self._run_cli_pair(bad, self.anchor)
            self.assertEqual(rc, 2)
            self.assertEqual(res["decision"], "BLOCK")
            self.assertTrue(any("partial_probe_forbidden" in r and missing_key in r for r in res["reasons"]))

    def test_legacy_sk2_tailwind_lucide_svelte4_leaks_fail_closed(self) -> None:
        leaks = [
            ("legacy_sk2_svelte4_violation", "import { page } from '$app/stores';"),
            ("legacy_sk2_svelte4_violation", "import Button from '$lib/Button.svelte';"),
            ("legacy_sk2_svelte4_violation", "export let count = 0;"),
            ("legacy_sk2_svelte4_violation", "<button on:click={go}>Go</button>"),
            ("tailwind_violation", "@import 'tailwindcss';"),
            ("lucide_violation", "import { ArrowRight } from 'lucide-svelte';"),
        ]
        for expected_tag, payload in leaks:
            bad = copy.deepcopy(self.candidate)
            bad["sample_outputs"] = [payload]
            rc, res = self._run_cli_pair(bad, self.anchor)
            self.assertEqual(rc, 2, f"Leak {payload!r} must fail closed")
            self.assertEqual(res["decision"], "BLOCK")
            self.assertTrue(any(expected_tag in r for r in res["reasons"]), res["reasons"])

    def test_visual_freeze_breach_fails_closed(self) -> None:
        breaches = [
            {"visual_frozen": False},
            {"frozen_vision_tensors": 332},
            {"visual_lora_tensors": 1},
            {"visual_lora_tensors": False},
        ]
        for patch in breaches:
            bad = copy.deepcopy(self.candidate)
            bad["metrics"].update(patch)
            rc, res = self._run_cli_pair(bad, self.anchor)
            self.assertEqual(rc, 2, f"Visual freeze breach {patch} must exit rc=2")
            self.assertEqual(res["decision"], "BLOCK")
            self.assertTrue(any("visual_freeze_breach" in r for r in res["reasons"]))

    def test_vlm_visual_fidelity_regression_fails_closed(self) -> None:
        bad = copy.deepcopy(self.candidate)
        bad["metrics"]["vlm_visual_fidelity_score"] = 0.89
        rc, res = self._run_cli_pair(bad, self.anchor)
        self.assertEqual(rc, 2)
        self.assertEqual(res["decision"], "BLOCK")
        self.assertTrue(any("vlm_visual_fidelity_regressed" in r for r in res["reasons"]))

    def test_mtp_decode_and_sft_bucket_regression_fail_closed(self) -> None:
        for patch, tag in (
            ({"mtp_decode_tok_per_sec": 65.0}, "mtp_decode_speed_below_floor"),
            ({"mtp_acceptance_rate": 0.65}, "mtp_acceptance_below_floor"),
            ({"mtp_preserved": False}, "mtp_contract_breach"),
            ({"sft_bucket_non_regression": False}, "sft_bucket_non_regression_failed"),
        ):
            bad = copy.deepcopy(self.candidate)
            bad["metrics"].update(patch)
            rc, res = self._run_cli_pair(bad, self.anchor)
            self.assertEqual(rc, 2)
            self.assertEqual(res["decision"], "BLOCK")
            self.assertTrue(any(tag in r for r in res["reasons"]), res["reasons"])

    def test_invalid_checkpoint_slot_and_gamma_fail_closed(self) -> None:
        bad_ckpt = copy.deepcopy(self.candidate)
        bad_ckpt["checkpoint_slot"] = "divpo_ep2_00"
        rc1, res1 = self._run_cli_pair(bad_ckpt, self.anchor)
        self.assertEqual(rc1, 2)
        self.assertTrue(any("invalid_checkpoint_slot" in r for r in res1["reasons"]))

        bad_gamma = copy.deepcopy(self.candidate)
        bad_gamma["gamma"] = 0.33
        rc2, res2 = self._run_cli_pair(bad_gamma, self.anchor)
        self.assertEqual(rc2, 2)
        self.assertTrue(any("invalid_gamma" in r for r in res2["reasons"]))

    def test_visual_kinematics_gates_fail_closed(self) -> None:
        violations = [
            {"max_cls": 0.08},
            {"max_inp_ms": 24.0},
            {"console_errors": 1},
            {"page_errors": 1},
            {"webgl_errors": 1},
            {"horizontal_overflow_px": 12},
            {"leaked_rafs_after_unmount": 2},
            {"reduced_motion_max_delta": 0.05},
            {"slop_centroid_cosine": 0.91},
        ]
        for patch in violations:
            bad = copy.deepcopy(self.candidate)
            bad["metrics"].update(patch)
            rc, res = self._run_cli_pair(bad, self.anchor)
            self.assertEqual(rc, 2, f"Kinematics violation {patch} must exit rc=2")
            self.assertEqual(res["decision"], "BLOCK")
            self.assertTrue(any("kinematics_gate_exceeded" in r for r in res["reasons"]), res["reasons"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
