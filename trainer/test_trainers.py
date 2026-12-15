#!/usr/bin/env python3
"""Wave 4 Hardened CPU Unit Suite, Live SFT/DivPO --dry-run & Fail-Closed Negative Probes (0 CU, Strictly Local)."""
from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
TRAINER_DIR = ROOT / "trainer"
OMLX_PYTHON = "/Applications/oMLX.app/Contents/Resources/Python/cpython-3.11/bin/python3"
OMLX_SITE = "/Applications/oMLX.app/Contents/Resources/Python/framework-mlx-base/lib/python3.11/site-packages"

if str(TRAINER_DIR) not in sys.path:
    sys.path.insert(0, str(TRAINER_DIR))
if OMLX_SITE not in sys.path and Path(OMLX_SITE).is_dir():
    sys.path.insert(0, OMLX_SITE)

from train_design_27b_sft import (  # noqa: E402
    EXPECTED_VISION_TENSORS,
    GAMMA_SWEEP_GRID,
    GIB,
    SFT_ANCHOR_MANIFEST_NAME,
    Design27BSftConfig,
    assert_adapter_config_invariants,
    assert_peak_vram_within_ceiling,
    assert_vision_frozen_and_lora_clean,
    export_sft_anchor_manifest,
    load_policy_leak_rules,
    preserve_canonical_sft_anchor,
    resolve_local_processor_dir,
    scan_assistant_policy_leaks,
    select_best_sft_anchor,
    stratified_multimodal_interleave,
    task_prefix_key,
    verify_sft_anchor_manifest,
)
from train_design_27b_divpo import (  # noqa: E402
    DEFAULT_DIVPO_BETA,
    DEFAULT_DIVPO_LR,
    DEFAULT_DIVPO_MIN_LR,
    DEFAULT_DIVPO_NLL_WEIGHT,
    QUARTER_EPOCH_SLOTS,
    SFT_EVAL_BUCKETS,
    Design27BDivpoConfig,
    assert_no_unisolated_diagnostic_pools,
    divpo_cosine_lr,
    eval_sft_buckets,
    load_diagnostic_only_pools,
    preference_summary,
    quarter_epoch_schedule,
    sft_bucket_non_regression_gate,
    validate_ref_lp_cache,
)
from divpo_shortcut_audit import audit_divpo_shortcuts  # noqa: E402
from gamma_sweep import compute_weight_drift, run_gamma_sweep  # noqa: E402
from vlm_trajectory_format import sha256_file  # noqa: E402


class _MockParam:
    def __init__(self, requires_grad: bool, n: int = 16):
        self.requires_grad = requires_grad
        self._n = n

    def numel(self) -> int:
        return self._n


class _MockModel:
    def __init__(self, n_vision: int = 333, unfreeze_one: bool = False, add_vis_lora: bool = False):
        self._params: list[tuple[str, _MockParam]] = []
        for i in range(n_vision):
            rg = unfreeze_one and (i == 0)
            self._params.append((f"model.visual.vision_tower.blocks.{i}.weight", _MockParam(rg)))
        if add_vis_lora:
            self._params.append(("model.visual.vision_tower.blocks.0.lora_A.weight", _MockParam(False)))
        self._params.append(("model.language_model.layers.0.self_attn.q_proj.lora_A.weight", _MockParam(True, 32768)))

    def named_parameters(self):
        return iter(self._params)


def _run_omlx_py(args: list[str]) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = OMLX_SITE + (":" + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run([OMLX_PYTHON, "-B"] + args, capture_output=True, text=True, env=env, timeout=180)


class ForgeDesign27BTrainersTest(unittest.TestCase):
    SFT_SCRIPT = str(TRAINER_DIR / "train_design_27b_sft.py")
    DIVPO_SCRIPT = str(TRAINER_DIR / "train_design_27b_divpo.py")

    def test_zero_svelte_options_strict_across_merged_splits(self) -> None:
        for rel in (
            "data/release_v3/train.jsonl",
            "data/release_v3/valid.jsonl",
            "data/release_v3/train_dpo.jsonl",
            "data/release_v3/valid_dpo.jsonl",
        ):
            txt = (ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("<svelte:options strict={true}", txt)
            self.assertNotIn("svelte:options strict=", txt)

    def test_vision_freeze_and_lora_clean_333_tensors(self) -> None:
        ok = assert_vision_frozen_and_lora_clean(_MockModel(333, False, False))
        self.assertEqual(ok["frozen_vision_tensors"], EXPECTED_VISION_TENSORS)
        self.assertEqual(ok["visual_lora_tensors"], 0)
        for bad_cfg in ((332, False, False), (333, True, False), (333, False, True)):
            with self.assertRaises(RuntimeError):
                assert_vision_frozen_and_lora_clean(_MockModel(*bad_cfg))

    def test_peak_vram_ceiling_76_gib(self) -> None:
        self.assertLessEqual(assert_peak_vram_within_ceiling(75 * GIB), 76.0)
        with self.assertRaises(RuntimeError):
            assert_peak_vram_within_ceiling(76 * GIB + 1)

    def test_sft_dry_run_cpu(self) -> None:
        cp = _run_omlx_py([self.SFT_SCRIPT, "--dry-run"])
        self.assertEqual(cp.returncode, 0, cp.stderr + cp.stdout)
        rep = json.loads(cp.stdout)
        self.assertEqual(rep["status"], "PASSED")
        self.assertFalse(rep["use_rslora"])
        self.assertTrue(rep["visual_frozen"])
        self.assertEqual(rep["expected_vision_tensors"], 333)
        self.assertEqual(rep["chunk_size"], 1024)
        self.assertEqual(rep["optimizer"], "paged_adamw_8bit")
        self.assertTrue(any(s["is_multimodal"] and s["visual_tokens"] > 0 and s["pixel_values_shape"] for s in rep["samples_verified"]))

    def test_divpo_dry_run_cpu_wave4_defaults(self) -> None:
        cp = _run_omlx_py([self.DIVPO_SCRIPT, "--dry-run"])
        self.assertEqual(cp.returncode, 0, cp.stderr + cp.stdout)
        rep = json.loads(cp.stdout)
        self.assertEqual(rep["status"], "PASSED")
        self.assertAlmostEqual(rep["lr"], DEFAULT_DIVPO_LR, places=12)
        self.assertAlmostEqual(rep["lr"], 1.0e-6, places=12)
        self.assertAlmostEqual(rep["beta"], DEFAULT_DIVPO_BETA, places=12)
        self.assertAlmostEqual(rep["nll_weight"], DEFAULT_DIVPO_NLL_WEIGHT, places=12)
        self.assertTrue(rep["length_norm"])
        self.assertFalse(rep["use_rslora"])
        self.assertTrue(rep["visual_frozen"])
        self.assertEqual(rep["quarter_epoch_checkpoints"], list(QUARTER_EPOCH_SLOTS))
        self.assertEqual(rep["gamma_sweep_grid"], list(GAMMA_SWEEP_GRID))
        self.assertTrue(any(s["is_multimodal"] and s["visual_tokens"] > 0 for s in rep["samples_verified"]))

    def test_divpo_hyperparam_and_invariant_fail_closed_probes(self) -> None:
        probes = {
            "sft_rslora": [self.SFT_SCRIPT, "--dry-run", "--use-rslora"],
            "sft_unfreeze_visual": [self.SFT_SCRIPT, "--dry-run", "--unfreeze-visual"],
            "divpo_rslora": [self.DIVPO_SCRIPT, "--dry-run", "--use-rslora"],
            "divpo_unfreeze_visual": [self.DIVPO_SCRIPT, "--dry-run", "--unfreeze-visual"],
            "divpo_legacy_lr_8e6": [self.DIVPO_SCRIPT, "--dry-run", "--lr", "8e-6"],
            "divpo_lr_too_low": [self.DIVPO_SCRIPT, "--dry-run", "--lr", "5e-7"],
            "divpo_beta_2_5": [self.DIVPO_SCRIPT, "--dry-run", "--beta", "2.5"],
            "divpo_beta_0_8": [self.DIVPO_SCRIPT, "--dry-run", "--beta", "0.8"],
            "divpo_nll_0_10": [self.DIVPO_SCRIPT, "--dry-run", "--nll-weight", "0.10"],
            "divpo_nll_0_50": [self.DIVPO_SCRIPT, "--dry-run", "--nll-weight", "0.50"],
            "divpo_no_length_norm": [self.DIVPO_SCRIPT, "--dry-run", "--no-length-norm"],
        }
        for name, cmd in probes.items():
            cp = _run_omlx_py(cmd)
            self.assertEqual(cp.returncode, 1, f"Negative probe {name} unexpectedly returned rc={cp.returncode}")

    def test_diagnostic_only_pools_isolation(self) -> None:
        with tempfile.TemporaryDirectory(prefix="w4_diag_") as td:
            audit_path = Path(td) / "SHORTCUT_AUDIT.json"
            audit_path.write_text(
                json.dumps({"promotion_gate_config": {"auxiliary_diagnostic_only_pools": ["shortcut_legacy"]}}),
                encoding="utf-8",
            )
            parsed = load_diagnostic_only_pools(audit_path)
            self.assertEqual(parsed, ("shortcut_legacy",))

        rows = [
            {"id": "c1", "source_pool": "clean_pool"},
            {"id": "c2", "source_pool": "clean_pool"},
            {"id": "s1", "source_pool": "shortcut_legacy"},
            {"id": "s2", "source_pool": "shortcut_legacy"},
        ]
        refs = {
            "c1": (-1.0, -1.2),
            "c2": (-1.1, -1.0),
            "s1": (-1.0, -1.5),
            "s2": (-1.0, -1.5),
        }
        # Candidate wins 2/2 on clean_pool (beating ref 1/2), loses 0/2 on shortcut_legacy (regressing from ref 2/2)
        cand_scores = {
            "c1": (-0.8, -1.3),
            "c2": (-0.9, -1.2),
            "s1": (-2.0, -1.0),
            "s2": (-2.0, -1.0),
        }
        summary = preference_summary(
            rows,
            refs,
            1.2,
            lambda r: cand_scores[r["id"]],
            diagnostic_only_pools=("shortcut_legacy",),
        )
        self.assertTrue(summary["pool_gate_passed"])
        self.assertAlmostEqual(summary["accuracy"], 1.0, places=6)
        self.assertAlmostEqual(summary["all_pools_accuracy"], 0.5, places=6)
        self.assertGreater(summary["margin"], 0.0)
        self.assertEqual(summary["pool_changes"]["clean_pool"]["promotion_gate_role"], "promotion_gate_enforced")
        self.assertEqual(summary["pool_changes"]["shortcut_legacy"]["promotion_gate_role"], "auxiliary_diagnostic_only")
        self.assertFalse(summary["pool_changes"]["shortcut_legacy"]["passes_gate"])

        # Excluding all pools must fail closed
        with self.assertRaises(ValueError):
            preference_summary(
                rows,
                refs,
                1.2,
                lambda r: cand_scores[r["id"]],
                diagnostic_only_pools=("clean_pool", "shortcut_legacy"),
            )

    def test_quarter_epoch_naming_and_canonical_sft_anchor_manifest(self) -> None:
        sched = quarter_epoch_schedule(64)
        self.assertEqual([slot for slot, _ in sched], ["ep0_25", "ep0_50", "ep0_75", "ep1_00"])
        self.assertEqual([step for _, step in sched], [16, 32, 48, 64])

        with tempfile.TemporaryDirectory(prefix="w4_anchor_") as td:
            src = Path(td) / "sft_out"
            dst = Path(td) / "sft_anchor"
            src.mkdir()
            (src / "adapter_config.json").write_text(json.dumps({"r": 32, "lora_alpha": 64}), encoding="utf-8")
            (src / "adapter_model.safetensors").write_bytes(b"synthetic-lora-weights-v1")
            manifest = preserve_canonical_sft_anchor(src, dst)
            self.assertEqual(manifest["gamma_sweep_grid"], [0.40, 0.55, 0.70, 0.85, 1.00])
            self.assertTrue((dst / SFT_ANCHOR_MANIFEST_NAME).is_file())
            verified = verify_sft_anchor_manifest(dst)
            self.assertEqual(verified["anchor_digest_sha256"], manifest["anchor_digest_sha256"])

            # Tampering weight file must fail closed
            (dst / "adapter_model.safetensors").write_bytes(b"corrupted-lora-weights")
            with self.assertRaises(ValueError):
                verify_sft_anchor_manifest(dst)

    def test_sft_bucket_non_regression_gate(self) -> None:
        rows = [
            {"id": "r1", "lane": "D1"},
            {"id": "r2", "lane": "D3"},
            {"id": "r3", "lane": "D6"},
            {"id": "r4", "lane": "D9"},
        ]
        anchor = eval_sft_buckets(rows, lambda r: (1.00, 100))
        self.assertEqual(set(anchor["by_bucket"].keys()), set(SFT_EVAL_BUCKETS))
        ok_cur = eval_sft_buckets(rows, lambda r: (1.03, 100))
        self.assertTrue(sft_bucket_non_regression_gate(ok_cur, anchor, 0.04)["passed"])

        bad_cur = eval_sft_buckets(rows, lambda r: (1.08 if r["lane"] == "D3" else 1.01, 100))
        gate = sft_bucket_non_regression_gate(bad_cur, anchor, 0.04)
        self.assertFalse(gate["passed"])
        self.assertEqual(gate["regressed_buckets"][0]["bucket"], "motion_webgl")

    def test_check_data_fail_closed_negative_injections(self) -> None:
        # 1. Positive ref_lp cache value fails closed
        with self.assertRaises(ValueError):
            validate_ref_lp_cache({"ref_lp": {"p1": [0.05, -1.2]}})
        self.assertEqual(validate_ref_lp_cache({"ref_lp": {"p1": [-0.5, -1.2]}})["positive_values"], 0)

        # 2. Policy leak detection loaded from SAKAE_LOCK.json
        rules = load_policy_leak_rules()
        leaky_row = {"messages": [{"role": "assistant", "content": "import { X } from 'lucide-svelte';"}]}
        self.assertTrue(scan_assistant_policy_leaks(leaky_row, rules))

        with tempfile.TemporaryDirectory(prefix="w4_chk_") as td:
            tmp = Path(td)

            # 3. Corrupt SFT & DivPO manifest SHA-256 fail closed
            bad_sft_m = tmp / "SFT_TAMPERED.json"
            m1 = json.loads((ROOT / "data/release_v3/RELEASE_MANIFEST.json").read_text(encoding="utf-8"))
            m1["train_sha256"] = "0" * 64
            bad_sft_m.write_text(json.dumps(m1), encoding="utf-8")
            cp_sft_t = _run_omlx_py([self.SFT_SCRIPT, "--check-data", "--manifest-file", str(bad_sft_m)])
            self.assertEqual(cp_sft_t.returncode, 1)

            bad_dpo_m = tmp / "DIVPO_TAMPERED.json"
            m2 = json.loads((ROOT / "data/release_v3/RELEASE_MANIFEST.json").read_text(encoding="utf-8"))
            m2["train_dpo_sha256"] = "f" * 64
            bad_dpo_m.write_text(json.dumps(m2), encoding="utf-8")
            cp_dpo_t = _run_omlx_py([self.DIVPO_SCRIPT, "--check-data", "--manifest-file", str(bad_dpo_m)])
            self.assertEqual(cp_dpo_t.returncode, 1)

            # 4. Missing VLM image in SFT --check-data fails closed
            sft_valid_lines = (ROOT / "data/release_v3/valid.jsonl").read_text(encoding="utf-8").splitlines()
            vlm_row = next(json.loads(l) for l in sft_valid_lines if l.strip() and json.loads(l).get("images"))
            bad_vlm = copy.deepcopy(vlm_row)
            for msg in bad_vlm["messages"]:
                if isinstance(msg.get("content"), list):
                    for part in msg["content"]:
                        if isinstance(part, dict) and part.get("type") == "image":
                            part["image"] = "/tmp/definitely_missing_vlm_image_404.png"
            sft_tr = tmp / "sft_tr.jsonl"
            sft_va = tmp / "sft_va.jsonl"
            sft_tr.write_text(json.dumps(bad_vlm) + "\n", encoding="utf-8")
            sft_va.write_text(json.dumps(vlm_row) + "\n", encoding="utf-8")
            sft_m = tmp / "sft_m.json"
            sft_m.write_text(
                json.dumps({"train_rows": 1, "valid_rows": 1, "train_sha256": sha256_file(sft_tr), "valid_sha256": sha256_file(sft_va)}),
                encoding="utf-8",
            )
            cp_missing_img = _run_omlx_py([
                self.SFT_SCRIPT, "--check-data",
                "--train-file", str(sft_tr),
                "--valid-file", str(sft_va),
                "--manifest-file", str(sft_m),
            ])
            self.assertEqual(cp_missing_img.returncode, 1)
            self.assertIn("Missing image file", cp_missing_img.stderr)

            # 5. < 25 distinct encoded pairs in enforced DivPO pool fails closed
            dpo_valid_lines = [
                l for l in (ROOT / "data/release_v3/valid_dpo.jsonl").read_text(encoding="utf-8").splitlines()
                if l.strip() and json.loads(l).get("promotion_gate_role") != "auxiliary_diagnostic_only"
            ]
            small_valid = tmp / "small_valid_dpo.jsonl"
            small_valid.write_text("\n".join(dpo_valid_lines[:24]) + "\n", encoding="utf-8")
            small_dpo_m = tmp / "small_dpo_manifest.json"
            small_dpo_m.write_text(
                json.dumps({
                    "train_pairs": m2["train_pairs"],
                    "valid_pairs": 24,
                    "train_dpo_sha256": sha256_file(ROOT / "data/release_v3/train_dpo.jsonl"),
                    "valid_dpo_sha256": sha256_file(small_valid),
                }),
                encoding="utf-8",
            )
            cp_small_pool = _run_omlx_py([
                self.DIVPO_SCRIPT, "--check-data",
                "--valid-file", str(small_valid),
                "--manifest-file", str(small_dpo_m),
            ])
            self.assertEqual(cp_small_pool.returncode, 1)
            self.assertIn("minimum 25", cp_small_pool.stderr)

            # 6. Positive ref_lp cache via CLI --ref-lp-cache fails closed
            bad_cache = tmp / "bad_ref_lp.json"
            bad_cache.write_text(json.dumps({"ref_lp": {"pair_0": [0.123, -0.5]}}), encoding="utf-8")
            cp_pos_ref = _run_omlx_py([
                self.DIVPO_SCRIPT, "--check-data",
                "--ref-lp-cache", str(bad_cache),
            ])
            self.assertEqual(cp_pos_ref.returncode, 1)
            self.assertIn("Positive ref_lp", cp_pos_ref.stderr)

    def test_stratified_interleaving_cosine_lr_and_best_anchor(self) -> None:
        rows = [{"id": f"tx_{i}", "images": []} for i in range(80)] + [{"id": f"mm_{i}", "images": ["x.png"]} for i in range(20)]
        interleaved = stratified_multimodal_interleave(rows, seed=20261130)
        self.assertEqual(len(interleaved), 100)
        self.assertEqual({r["id"] for r in interleaved}, {r["id"] for r in rows})
        # Every 10-row window must contain exactly 2 multimodal rows (uniform stratified!)
        for start in range(0, 100, 10):
            mm_in_win = sum(1 for r in interleaved[start:start + 10] if r["images"])
            self.assertEqual(mm_in_win, 2)

        # Cosine LR starts at 1.0e-6 and decays monotonically to 3.0e-7
        lrs = [divpo_cosine_lr(i, 64, DEFAULT_DIVPO_LR, DEFAULT_DIVPO_MIN_LR) for i in range(64)]
        self.assertAlmostEqual(lrs[0], 1.0e-6, places=12)
        self.assertAlmostEqual(lrs[-1], 3.0e-7, places=12)
        self.assertTrue(all(lrs[i] >= lrs[i + 1] for i in range(len(lrs) - 1)))

        # Best SFT anchor selection
        self.assertTrue(select_best_sft_anchor(1.20, None, True))
        self.assertTrue(select_best_sft_anchor(1.15, 1.20, True))
        self.assertFalse(select_best_sft_anchor(1.25, 1.20, True))
        self.assertFalse(select_best_sft_anchor(1.10, 1.20, False))

        # Task prefix key catches identical prompt prefix under renamed IDs
        enc_a = {"id": "a", "input_ids": [1, 2, 3, 4, 5], "labels": [-100, -100, -100, 4, 5]}
        enc_b = {"id": "b", "input_ids": [1, 2, 3, 9, 8], "labels": [-100, -100, -100, 9, 8]}
        enc_c = {"id": "c", "input_ids": [1, 2, 9, 4, 5], "labels": [-100, -100, -100, 4, 5]}
        self.assertEqual(task_prefix_key(enc_a), task_prefix_key(enc_b))
        self.assertNotEqual(task_prefix_key(enc_a), task_prefix_key(enc_c))

    def test_divpo_shortcut_audit_and_gamma_sweep_0cu(self) -> None:
        import numpy as np
        from safetensors.numpy import save_file

        # 1. Run shortcut audit on real DivPO splits and feed into DivPO --dry-run
        audit = audit_divpo_shortcuts()
        self.assertEqual(audit["schema"], "forge-design-27b-shortcut-audit-v1")
        self.assertIn("D8", audit["promotion_gate_config"]["enforced_pools"])
        self.assertEqual(audit["overall"]["train"]["pairs"], 514)
        self.assertEqual(audit["overall"]["valid"]["pairs"], 57)

        # 2. Run 0-CU gamma sweep on synthetic safetensors + verify drift bounds & visual-key guard
        with tempfile.TemporaryDirectory(prefix="w4_gamma_") as td:
            tmp = Path(td)
            anchor_dir = tmp / "sft_anchor"
            divpo_dir = tmp / "ep0_50"
            out_dir = tmp / "sweep_out"
            anchor_dir.mkdir()
            divpo_dir.mkdir()

            rng = np.random.default_rng(42)
            w_a = rng.normal(0.0, 0.1, size=(16, 16)).astype(np.float32)
            delta = rng.normal(0.0, 0.001, size=(16, 16)).astype(np.float32)
            w_b = w_a + delta
            key = "base_model.model.language_model.layers.0.self_attn.q_proj.lora_A.weight"

            save_file({key: w_a}, str(anchor_dir / "adapter_model.safetensors"))
            (anchor_dir / "adapter_config.json").write_text(json.dumps({"r": 32, "lora_alpha": 64}), encoding="utf-8")
            save_file({key: w_b}, str(divpo_dir / "adapter_model.safetensors"))

            sweep = run_gamma_sweep(anchor_dir, divpo_dir, out_dir, strict_drift_gate=True)
            self.assertEqual(sorted(sweep["gammas"].keys()), ["0.40", "0.55", "0.70", "0.85", "1.00"])
            for g_str, info in sweep["gammas"].items():
                self.assertEqual(info["drift"]["visual_lora_tensors"], 0)
                self.assertTrue(info["within_spectral_ceiling"])
                verify_sft_anchor_manifest(Path(info["path"]))

            # Visual LoRA key injection must fail closed
            with self.assertRaises(RuntimeError):
                compute_weight_drift(
                    {"model.visual.vision_tower.blocks.0.lora_A.weight": w_a},
                    {"model.visual.vision_tower.blocks.0.lora_A.weight": w_b},
                )

    def test_redteam_p0_p1_p2_regressions(self) -> None:
        import types
        import train_design_27b_divpo as divpo_mod
        import train_design_27b_sft as sft_mod
        from vlm_trajectory_format import load_qwen38_processor

        # P0-1: DivPO & SFT run_preflight_only() both execute cleanly and emit preflight.json (no NameError)
        proc = load_qwen38_processor(resolve_local_processor_dir(Design27BDivpoConfig.model_dir))

        class _FakeTensor:
            def __init__(self, val: float = -1.0):
                self._val = float(val)
                self.device = "cuda:0"
            def item(self) -> float: return self._val
            def backward(self) -> None: pass
            def __rmul__(self, other: float): return _FakeTensor(other * self._val)
            def __mul__(self, other: float): return _FakeTensor(self._val * other)

        class _FakeCtx:
            def __enter__(self): return self
            def __exit__(self, *a): return False

        class _FakeParam:
            def __init__(self, rg: bool):
                self.requires_grad = rg
                self.device = "cuda:0"
            def numel(self) -> int: return 16

        class _FakeCudaModel:
            def __init__(self, add_mtp_lora: bool = False, unfreeze_mtp: bool = False):
                self._p = [(f"model.visual.vision_tower.blocks.{i}.weight", _FakeParam(False)) for i in range(333)]
                self._p.append(("model.mtp.fc.weight", _FakeParam(unfreeze_mtp)))
                if add_mtp_lora:
                    self._p.append(("model.mtp.layers.0.q_proj.lora_A.weight", _FakeParam(False)))
                self._p.append(("model.language_model.layers.0.self_attn.q_proj.lora_A.weight", _FakeParam(True)))
            def named_parameters(self): return iter(self._p)
            def parameters(self): return (p for _, p in self._p)
            def eval(self): pass
            def train(self): pass
            def get_output_embeddings(self): return None
            def __call__(self, **kw): return types.SimpleNamespace(hidden_states=[_FakeTensor(1.0)])

        # P1-2: MTP freeze & MTP LoRA guard
        ok_mtp = assert_vision_frozen_and_lora_clean(_FakeCudaModel(False, False))
        self.assertEqual(ok_mtp["mtp_lora_tensors"], 0)
        with self.assertRaises(RuntimeError):
            assert_vision_frozen_and_lora_clean(_FakeCudaModel(add_mtp_lora=True))
        with self.assertRaises(RuntimeError):
            assert_vision_frozen_and_lora_clean(_FakeCudaModel(unfreeze_mtp=True))

        # P0-1 live mock-CUDA run_preflight_only for both DivPO and SFT
        fake_torch = types.ModuleType("torch")
        fake_torch.long = "long"
        fake_torch.bfloat16 = "bfloat16"
        fake_torch.tensor = lambda *a, **kw: _FakeTensor()
        fake_torch.enable_grad = lambda: _FakeCtx()
        fake_torch.no_grad = lambda: _FakeCtx()
        fake_torch.cuda = types.SimpleNamespace(
            reset_peak_memory_stats=lambda d: None,
            max_memory_allocated=lambda d: 52 * GIB,
            max_memory_reserved=lambda d: 58 * GIB,
        )
        fake_torch.nn = types.SimpleNamespace(
            utils=types.SimpleNamespace(clip_grad_norm_=lambda params, max_norm: _FakeTensor(0.5))
        )
        fake_bnb = types.ModuleType("bitsandbytes")
        fake_bnb_opt = types.ModuleType("bitsandbytes.optim")
        class _FakeOpt:
            def __init__(self, params, **kw): pass
            def zero_grad(self, set_to_none=True): pass
            def step(self): pass
        fake_bnb_opt.PagedAdamW8bit = _FakeOpt

        orig_torch = sys.modules.get("torch")
        orig_bnb = sys.modules.get("bitsandbytes")
        orig_bnb_opt = sys.modules.get("bitsandbytes.optim")
        orig_divpo_load = divpo_mod._load_divpo_cuda_model
        orig_divpo_logp = divpo_mod.chunked_sequence_logp
        orig_sft_load = sft_mod._load_sft_cuda_model
        orig_sft_ce = sft_mod.chunked_lm_head_cross_entropy
        try:
            sys.modules["torch"] = fake_torch
            sys.modules["bitsandbytes"] = fake_bnb
            sys.modules["bitsandbytes.optim"] = fake_bnb_opt
            divpo_mod._load_divpo_cuda_model = lambda c: (proc, _FakeCudaModel(), {"frozen_vision_tensors": 333, "visual_lora_tensors": 0, "mtp_lora_tensors": 0, "trainable_lm_params": 16})
            divpo_mod.chunked_sequence_logp = lambda *a, **kw: _FakeTensor(-1.2)
            sft_mod._load_sft_cuda_model = lambda c: (proc, _FakeCudaModel(), {"frozen_vision_tensors": 333, "visual_lora_tensors": 0, "mtp_lora_tensors": 0, "trainable_lm_params": 16})
            sft_mod.chunked_lm_head_cross_entropy = lambda *a, **kw: _FakeTensor(1.2)
            with tempfile.TemporaryDirectory(prefix="w4_pf_") as td:
                dp_out = Path(td) / "divpo"
                cfg_d = Design27BDivpoConfig(out_dir=dp_out, preflight_only=True)
                rec_d = divpo_mod.run_preflight_only(cfg_d, cfg_d.validate())
                self.assertEqual(rec_d["status"], "PASSED")
                self.assertAlmostEqual(rec_d["final_step_lr"], DEFAULT_DIVPO_MIN_LR, places=12)
                self.assertTrue((dp_out / "preflight.json").is_file())

                sf_out = Path(td) / "sft"
                cfg_s = Design27BSftConfig(out_dir=sf_out, preflight_only=True)
                rec_s = sft_mod.run_preflight_only(cfg_s, cfg_s.validate())
                self.assertEqual(rec_s["status"], "PASSED")
                self.assertTrue((sf_out / "preflight.json").is_file())
        finally:
            if orig_torch is None: sys.modules.pop("torch", None)
            else: sys.modules["torch"] = orig_torch
            if orig_bnb is None: sys.modules.pop("bitsandbytes", None)
            else: sys.modules["bitsandbytes"] = orig_bnb
            if orig_bnb_opt is None: sys.modules.pop("bitsandbytes.optim", None)
            else: sys.modules["bitsandbytes.optim"] = orig_bnb_opt
            divpo_mod._load_divpo_cuda_model = orig_divpo_load
            divpo_mod.chunked_sequence_logp = orig_divpo_logp
            sft_mod._load_sft_cuda_model = orig_sft_load
            sft_mod.chunked_lm_head_cross_entropy = orig_sft_ce

        # P0-2: Unisolated auxiliary_diagnostic_only pool (>= 25 pairs) & median_ratio > 1.50 fail closed
        tagged_aux = [{"id": f"a{i}", "source_pool": "aux_big", "promotion_gate_role": "auxiliary_diagnostic_only"} for i in range(26)]
        with self.assertRaises(ValueError):
            assert_no_unisolated_diagnostic_pools(tagged_aux, split_name="valid", diagnostic_only_pools=())
        assert_no_unisolated_diagnostic_pools(tagged_aux, split_name="valid", diagnostic_only_pools=("aux_big",))

        ratio_aux = [{
            "id": f"r{i}",
            "source_pool": "shortcut_len",
            "chosen_messages": [{"role": "assistant", "content": "x" * 500}],
            "rejected_messages": [{"role": "assistant", "content": "y" * 100}],
        } for i in range(26)]
        with self.assertRaises(ValueError):
            assert_no_unisolated_diagnostic_pools(ratio_aux, split_name="valid", diagnostic_only_pools=())
        assert_no_unisolated_diagnostic_pools(ratio_aux, split_name="valid", diagnostic_only_pools=("shortcut_len",))

        # P1-1 & P2-1 & P2-2: adapter_config invariants, non-adapter exclusion, lora_dropout==0.0
        with self.assertRaises(ValueError):
            Design27BSftConfig(lora_dropout=0.05).validate()
        with tempfile.TemporaryDirectory(prefix="w4_cfg_") as td:
            ad = Path(td)
            (ad / "adapter_model.safetensors").write_bytes(b"ok")
            (ad / "latest_resume_state.pt").write_bytes(b"huge-resume-state")
            (ad / "adapter_config.json").write_text(json.dumps({
                "r": 32, "lora_alpha": 64, "use_rslora": False, "lora_dropout": 0.0,
                "modules_to_save": None, "target_modules": ["q_proj", "v_proj"],
            }), encoding="utf-8")
            assert_adapter_config_invariants(ad)
            m = export_sft_anchor_manifest(ad)
            self.assertNotIn("latest_resume_state.pt", m["files_sha256"])
            for bad_patch in ({"use_rslora": True}, {"r": 16}, {"lora_dropout": 0.1}, {"modules_to_save": ["lm_head"]}, {"target_modules": ["vision_proj"]}):
                bad_cfg = {"r": 32, "lora_alpha": 64, "use_rslora": False, "lora_dropout": 0.0, "modules_to_save": None, "target_modules": ["q_proj"]}
                bad_cfg.update(bad_patch)
                (ad / "adapter_config.json").write_text(json.dumps(bad_cfg), encoding="utf-8")
                with self.assertRaises(ValueError):
                    assert_adapter_config_invariants(ad)

    def test_surgical_patch_hardening_invariants(self) -> None:
        import types
        import train_surgical_patch as sp_mod
        from vlm_trajectory_format import TrajectoryError, encode_sft_example, load_qwen38_processor

        # 1. CLI defaults match surgical_patch_v5 hardened contract
        parser = sp_mod.build_arg_parser()
        args = parser.parse_args([
            "--init-adapter-dir", "/tmp/init",
            "--sft-train-file", "/tmp/sft.jsonl",
            "--dpo-train-file", "/tmp/dpo.jsonl",
            "--sft-valid-file", "/tmp/valid.jsonl",
            "--out-dir", "/tmp/out",
        ])
        self.assertEqual(args.max_len, 8192)
        self.assertEqual(args.valid_max_len, 16384)
        self.assertEqual(args.image_root, sp_mod.REPO_ROOT / "lanes" / "d6_vlm_visual_elevation")
        self.assertEqual(args.valid_limit, 0)
        self.assertAlmostEqual(args.sft_lr, 1.0e-5, places=12)
        self.assertAlmostEqual(args.dpo_lr, 2.0e-6, places=12)
        self.assertAlmostEqual(args.nll_weight, 0.25, places=12)
        self.assertEqual(
            sp_mod.REQUIRED_SFT_BUCKETS,
            ("enterprise_editorial", "motion_webgl", "sveltekit_core", "vlm_visual"),
        )

        # 2. Real Qwen3.8 processor parity, zero-truncation fail-closed, and terminal <|im_end|>
        proc = load_qwen38_processor(resolve_local_processor_dir(Design27BDivpoConfig.model_dir))
        tok = proc.tokenizer
        im_end_id = tok.convert_tokens_to_ids("<|im_end|>")
        prompt_msgs = [
            {"role": "system", "content": "You are a Svelte 5 engineer."},
            {"role": "user", "content": "Emit a minimal counter component."},
        ]
        resp_msgs = [{"role": "assistant", "content": "<script lang=\"ts\">\nlet n = $state(0);\n</script>\n<button onclick={() => n++}>{n}</button>"}]
        sft_row = {"id": "sp_unit_1", "messages": prompt_msgs + resp_msgs}

        enc_sft = sp_mod.encode_sft_row(proc, sft_row, max_len=8192)
        enc_ref = encode_sft_example(proc, sft_row, max_seq_len=8192)
        self.assertEqual(enc_sft["input_ids"], enc_ref["input_ids"])
        self.assertEqual(enc_sft["labels"], enc_ref["labels"])

        dpo_ids, dpo_lbl = sp_mod.encode_dpo_branch(tok, prompt_msgs, resp_msgs, max_len=8192)
        self.assertEqual(dpo_ids[-1], im_end_id)
        self.assertEqual(dpo_lbl[-1], im_end_id)
        # Supervised token stream must be identical to encode_sft_example (chat_template.jinja parity)
        self.assertEqual(
            [x for x in dpo_lbl if x != -100],
            [x for x in enc_ref["labels"] if x != -100],
        )

        # Overlength SFT and DPO branches must fail closed (never silently slice [:max_len])
        with self.assertRaises(TrajectoryError):
            sp_mod.encode_sft_row(proc, sft_row, max_len=len(enc_sft["input_ids"]) - 1)
        with self.assertRaises(TrajectoryError):
            sp_mod.encode_dpo_branch(tok, prompt_msgs, resp_msgs, max_len=len(dpo_ids) - 1)

        # Missing terminal <|im_end|> must fail closed
        class _BrokenImEndTokenizer:
            def apply_chat_template(self, msgs, **kw):
                return "<|im_start|>user\nhi<|im_end|>\n<|im_start|>assistant\ntruncated_mid_token"
            def __call__(self, text, add_special_tokens=False):
                return {"input_ids": [1, 2, 3, 4, 5]}
            def convert_tokens_to_ids(self, token):
                return {"<|im_start|>": 1, "<|im_end|>": 99}.get(token, -1)
            def encode(self, text, add_special_tokens=False):
                return [2]

        with self.assertRaises(TrajectoryError):
            sp_mod.encode_dpo_branch(_BrokenImEndTokenizer(), prompt_msgs, resp_msgs, max_len=8192)

        # 3. All 4 SFT validation buckets including multimodal vlm_visual verified end-to-end
        valid_lines = [json.loads(l) for l in (ROOT / "data/release_v3/valid.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        one_per_bucket: list[dict[str, Any]] = []
        for b in sp_mod.REQUIRED_SFT_BUCKETS:
            row = next(r for r in valid_lines if r.get("eval_bucket") == b)
            one_per_bucket.append(row)
        self.assertTrue(any(r.get("is_multimodal") or r.get("images") for r in one_per_bucket))

        class _NoGrad:
            def __enter__(self): return self
            def __exit__(self, *a): return False

        class _Scalar:
            def __init__(self, v: float): self._v = v
            def item(self) -> float: return self._v

        class _FakeModel:
            def eval(self): pass
            def train(self): pass

        fake_torch = types.ModuleType("torch")
        fake_torch.no_grad = lambda: _NoGrad()
        orig_torch = sys.modules.get("torch")
        orig_build = sp_mod._build_fwd_kwargs
        orig_nll = sp_mod.chunked_seq_nll
        try:
            sys.modules["torch"] = fake_torch
            sp_mod._build_fwd_kwargs = lambda enc, dev: ({"input_ids": enc["input_ids"]}, enc["labels"])
            sp_mod.chunked_seq_nll = lambda m, kw, lbl: (_Scalar(1.25), sum(1 for x in lbl if x != -100))
            losses, stats = sp_mod.eval_sft_buckets(
                _FakeModel(),
                proc,
                one_per_bucket,
                max_len=args.valid_max_len,
                device="cpu",
                image_root=args.image_root,
            )
            self.assertEqual(set(losses.keys()), set(sp_mod.REQUIRED_SFT_BUCKETS))
            self.assertIn("vlm_visual", stats)
            self.assertGreater(stats["vlm_visual"]["tokens"], 0)
        finally:
            if orig_torch is None: sys.modules.pop("torch", None)
            else: sys.modules["torch"] = orig_torch
            sp_mod._build_fwd_kwargs = orig_build
            sp_mod.chunked_seq_nll = orig_nll

        # 4. Repo-root-relative image path (zero `..` parent traversal) resolves cleanly
        slop_img_dir = ROOT / "data" / "slop_centroid_bank" / "renders"
        sample_png = next(slop_img_dir.glob("*.png"), None)
        if sample_png is not None:
            rel_repo_path = str(sample_png.relative_to(ROOT))
            self.assertNotIn("..", rel_repo_path)
            mm_row = {
                "id": "sp_unit_mm_rel",
                "messages": [
                    {"role": "user", "content": [{"type": "image", "image": rel_repo_path}, {"type": "text", "text": "Critique layout."}]},
                    {"role": "assistant", "content": "Replace the 3-column card grid with an asymmetric rail."},
                ],
            }
            enc_mm = sp_mod.encode_sft_row(proc, mm_row, max_len=8192, image_root=args.image_root)
            self.assertTrue(enc_mm["is_multimodal"])
            self.assertGreater(enc_mm["visual_token_count"], 0)
            # Also resolves cleanly with image_root=None and with legacy `../../` prefix under a custom image_root
            enc_mm_none = sp_mod.encode_sft_row(proc, mm_row, max_len=8192, image_root=None)
            self.assertEqual(enc_mm_none["visual_token_count"], enc_mm["visual_token_count"])
            legacy_mm_row = {
                "id": "sp_unit_mm_legacy_rel",
                "messages": [
                    {"role": "user", "content": [{"type": "image", "image": f"../../{rel_repo_path}"}, {"type": "text", "text": "Critique layout."}]},
                    {"role": "assistant", "content": "Replace the 3-column card grid with an asymmetric rail."},
                ],
            }
            enc_mm_legacy = sp_mod.encode_sft_row(proc, legacy_mm_row, max_len=8192, image_root=Path("/tmp"))
            self.assertEqual(enc_mm_legacy["visual_token_count"], enc_mm["visual_token_count"])
            # Missing image must still fail closed
            missing_mm_row = {
                "id": "sp_unit_mm_missing",
                "messages": [
                    {"role": "user", "content": [{"type": "image", "image": "../../data/slop_centroid_bank/renders/does_not_exist.png"}, {"type": "text", "text": "Critique."}]},
                    {"role": "assistant", "content": "Missing."},
                ],
            }
            with self.assertRaises(TrajectoryError):
                sp_mod.encode_sft_row(proc, missing_mm_row, max_len=8192, image_root=Path("/tmp"))

    def test_v9_p0_3_receipt_schema_parity(self) -> None:
        evals_dir = str(ROOT / "evals")
        if evals_dir not in sys.path:
            sys.path.insert(0, evals_dir)
        from run_promotion_suite import verify_sft_bucket_receipt
        import train_release_v9 as v9_mod

        # CLI defaults include --baseline-buckets-file=None and --lora-dropout=0.0
        parser = v9_mod.build_arg_parser()
        args = parser.parse_args([
            "--sft-train-file", "/tmp/sft.jsonl",
            "--sft-valid-file", "/tmp/valid.jsonl",
            "--out-dir", "/tmp/out",
        ])
        self.assertIsNone(args.baseline_buckets_file)
        self.assertEqual(args.lora_dropout, 0.0)

        with tempfile.TemporaryDirectory(prefix="v9_p0_3_") as td:
            tmp = Path(td)

            # 1. Passing 4-bucket post_sft with --skip-pre-eval (uses clean-base fallback)
            post_ok = {
                "enterprise_editorial": 0.48000,
                "motion_webgl": 0.57000,
                "sveltekit_core": 0.72000,
                "vlm_visual": 2.10000,
            }
            audit_ok = v9_mod.build_bucket_audit_fields(post_ok, {"skipped": True})
            self.assertTrue(audit_ok["sft_bucket_non_regression"])
            self.assertEqual(audit_ok["post_buckets"], post_ok)
            self.assertEqual(set(audit_ok["post_sft_buckets"].keys()), set(v9_mod.REQUIRED_SFT_BUCKETS))
            self.assertAlmostEqual(
                audit_ok["bucket_deltas"]["enterprise_editorial"],
                round(0.48000 - v9_mod.DEFAULT_CLEAN_BASE_BUCKETS["enterprise_editorial"], 5),
                places=5,
            )
            self.assertAlmostEqual(
                audit_ok["max_bucket_delta"],
                max(audit_ok["bucket_deltas"].values()),
                places=5,
            )
            r_ok = tmp / "ok_receipt.json"
            r_ok.write_text(json.dumps(audit_ok), encoding="utf-8")
            passed, details = verify_sft_bucket_receipt(r_ok)
            self.assertTrue(passed, details)

            # 2. Explicit --baseline-buckets-file overrides clean-base fallback
            base_file = tmp / "baseline.json"
            base_file.write_text(json.dumps({
                "enterprise_editorial": 0.40000,
                "motion_webgl": 0.56672,
                "sveltekit_core": 0.71478,
                "vlm_visual": 2.11129,
            }), encoding="utf-8")
            audit_reg = v9_mod.build_bucket_audit_fields(
                post_ok, {"skipped": True}, baseline_buckets_file=base_file
            )
            self.assertFalse(audit_reg["sft_bucket_non_regression"])
            self.assertAlmostEqual(audit_reg["bucket_deltas"]["enterprise_editorial"], 0.08, places=5)
            r_reg = tmp / "reg_receipt.json"
            r_reg.write_text(json.dumps(audit_reg), encoding="utf-8")
            passed_reg, _ = verify_sft_bucket_receipt(r_reg)
            self.assertFalse(passed_reg)

            # 3. --skip-post-eval MUST fail closed (sft_bucket_non_regression=False)
            audit_skip = v9_mod.build_bucket_audit_fields(
                {"skipped": True}, {"skipped": True}, skip_post_eval=True
            )
            self.assertFalse(audit_skip["sft_bucket_non_regression"])
            self.assertEqual(audit_skip["post_sft_buckets"], {})
            self.assertEqual(audit_skip["bucket_deltas"], {})
            self.assertIsNone(audit_skip["max_bucket_delta"])
            r_skip = tmp / "skip_receipt.json"
            r_skip.write_text(json.dumps(audit_skip), encoding="utf-8")
            passed_skip, _ = verify_sft_bucket_receipt(r_skip)
            self.assertFalse(passed_skip)

    def test_v9_p0_4_dpo_weight_call_signature(self) -> None:
        import ast
        import train_release_v9 as v9_mod

        # 1. Exact 5-tuple call signature works for all supported dpo_loss_type values
        for loss_type in ("dpo", "simpo", "orpo"):
            loss_v, margin_v, w_c, w_r, win_v = v9_mod.compute_preference_step_weights(
                loss_type,
                -0.30,
                -0.50,
                ref_c=-0.35,
                ref_r=-0.45,
                beta=0.25,
                nll_weight=0.50,
                simpo_gamma=0.5,
            )
            self.assertIsInstance(loss_v, float)
            self.assertIsInstance(margin_v, float)
            self.assertLess(w_c, 0.0)
            self.assertGreater(w_r, 0.0)
            self.assertIn(win_v, (0, 1))

        # 2. Verify train_release_v9.py AST call site passes args.dpo_loss_type first, ref_c/ref_r as kwargs, and unpacks 5 values
        src = (TRAINER_DIR / "train_release_v9.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        matched_calls = 0
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
                fn = node.value.func
                if isinstance(fn, ast.Name) and fn.id == "compute_preference_step_weights":
                    matched_calls += 1
                    self.assertEqual(len(node.targets), 1)
                    self.assertIsInstance(node.targets[0], ast.Tuple)
                    self.assertEqual(len(node.targets[0].elts), 5)
                    self.assertGreaterEqual(len(node.value.args), 3)
                    kw_names = {kw.arg for kw in node.value.keywords}
                    self.assertIn("ref_c", kw_names)
                    self.assertIn("ref_r", kw_names)
                    self.assertNotIn("loss_type", kw_names)
        self.assertEqual(matched_calls, 1)

    def test_v9_p0_5_freeze_dropout_eval(self) -> None:
        import types
        import train_v9_rlvr as rlvr_mod

        class _FakeDropout:
            def __init__(self) -> None:
                self.training = True

            def eval(self) -> None:
                self.training = False

        class _FakeLoraDropout:
            def __init__(self) -> None:
                self.training = True

            def eval(self) -> None:
                self.training = False

        class _FakeLinear:
            def __init__(self) -> None:
                self.training = True

            def eval(self) -> None:
                self.training = False

        d1 = _FakeDropout()
        d2 = _FakeLoraDropout()
        lin = _FakeLinear()

        class _FakeModel:
            def named_modules(self):
                return [
                    ("model.layers.0.attn.dropout", d1),
                    ("model.layers.0.q_proj.lora_dropout.default", d2),
                    ("model.layers.0.q_proj.base_layer", lin),
                ]

        fake_torch = types.ModuleType("torch")
        fake_torch.nn = types.SimpleNamespace(
            Dropout=_FakeDropout,
            modules=types.SimpleNamespace(dropout=types.SimpleNamespace(_DropoutNd=_FakeDropout)),
        )
        orig_torch = sys.modules.get("torch")
        try:
            sys.modules["torch"] = fake_torch
            n_frozen = rlvr_mod.freeze_dropout_eval(_FakeModel())
        finally:
            if orig_torch is None:
                sys.modules.pop("torch", None)
            else:
                sys.modules["torch"] = orig_torch

        self.assertEqual(n_frozen, 2)
        self.assertFalse(d1.training)
        self.assertFalse(d2.training)
        self.assertTrue(lin.training)

    def test_v9_p1_2_grad_accum_tail_scaling_and_post_step_slots(self) -> None:
        import train_release_v9 as v9_mod

        # 1. Partial tail micro-batch scaling: 10 rows with grad_accum=4 -> windows [4, 4, 2]
        scales_10 = [1.0 / v9_mod.current_accum_window_size(s, 10, 4) for s in range(1, 11)]
        self.assertAlmostEqual(sum(scales_10[0:4]), 1.0, places=12)
        self.assertAlmostEqual(sum(scales_10[4:8]), 1.0, places=12)
        self.assertAlmostEqual(sum(scales_10[8:10]), 1.0, places=12)
        self.assertEqual(v9_mod.current_accum_window_size(9, 10, 4), 2)
        self.assertEqual(v9_mod.current_accum_window_size(10, 10, 4), 2)

        # Exact multiple: 8 rows with grad_accum=4 -> all windows size 4
        self.assertEqual([v9_mod.current_accum_window_size(s, 8, 4) for s in range(1, 9)], [4] * 8)
        # Shorter than grad_accum: 3 rows with grad_accum=8 -> window size 3
        self.assertEqual([v9_mod.current_accum_window_size(s, 3, 8) for s in range(1, 4)], [3, 3, 3])

        # 2. Slot targets fire ONLY at exact post-opt.step() boundaries (never mid-accumulation)
        total_rows = 100
        grad_accum = 8
        slot_targets = {
            "sft_ep0_50": max(1, round(total_rows * 0.50)),  # 50 (not divisible by 8)
            "sft_ep0_75": max(1, round(total_rows * 0.75)),  # 75 (not divisible by 8)
        }
        saved_slots: list[str] = []
        saved_at_row: dict[str, int] = {}
        for seen in range(1, total_rows + 1):
            if seen % grad_accum == 0 or seen == total_rows:
                for slot_name in v9_mod.select_due_post_step_slots(seen, slot_targets, saved_slots):
                    saved_slots.append(slot_name)
                    saved_at_row[slot_name] = seen
        self.assertEqual(saved_at_row, {"sft_ep0_50": 56, "sft_ep0_75": 80})
        for r in saved_at_row.values():
            self.assertTrue(r % grad_accum == 0 or r == total_rows)


if __name__ == "__main__":
    unittest.main(verbosity=2)
