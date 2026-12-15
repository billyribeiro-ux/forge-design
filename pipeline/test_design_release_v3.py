#!/usr/bin/env python3
"""Fail-closed unit & integration tests for Forge-Design-27B Release v3 pipeline."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

PIPELINE_DIR = Path(__file__).resolve().parent
if str(PIPELINE_DIR) not in sys.path:
    sys.path.insert(0, str(PIPELINE_DIR))

from build_design_release_v3 import (  # noqa: E402
    ALL_ENFORCED_V3_POOLS,
    DEFAULT_ENTERPRISE_V1_DIR,
    DEFAULT_OUT_DIR,
    DESIGN_CONTRACT_PATH,
    SAKAE_LOCK_PATH,
    SFT_EVAL_BUCKETS,
    PolicyScannerV3,
    alpha_rename_tokens,
    canonical_sft_eval_bucket,
    compute_full_trajectory_shortcut_audit,
    extract_assistant_code_only,
    is_legacy_retired_divpo_row,
    is_legacy_retired_sft_row,
    jaccard_similarity,
    require_release_v3_certification,
    sha256_file,
    token_shingles,
    verify_enterprise_v1_prerequisite_gate,
)


class TestDesignReleaseV3(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.lock = json.loads(SAKAE_LOCK_PATH.read_text(encoding="utf-8"))
        cls.contract = json.loads(DESIGN_CONTRACT_PATH.read_text(encoding="utf-8"))
        cls.scanner = PolicyScannerV3(cls.lock, cls.contract)

    def test_prerequisite_gate_live_and_fail_closed(self) -> None:
        receipt = verify_enterprise_v1_prerequisite_gate(DEFAULT_ENTERPRISE_V1_DIR)
        self.assertEqual(receipt["status"], "PASS")
        self.assertEqual(receipt["verified_verdict"], "ADMIT")
        self.assertEqual(len(receipt["verified_files_sha256"]), 4)

        with tempfile.TemporaryDirectory(prefix="v3_prereq_") as td:
            d = Path(td)
            files_sha = {}
            for fn in ("sft_train.jsonl", "sft_valid.jsonl", "divpo_train.jsonl", "divpo_valid.jsonl"):
                p = d / fn
                p.write_text('{"id":"x"}\n', encoding="utf-8")
                files_sha[fn] = sha256_file(p)
            (d / "RELEASE_MANIFEST.json").write_text(json.dumps({"files_sha256": files_sha}), encoding="utf-8")

            # REJECT verdict fails closed
            (d / "RED_TEAM_AUDIT.md").write_text("## Final Binding Verdict\n**REJECT (BLOCKED)**\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                verify_enterprise_v1_prerequisite_gate(d)

            # ADMIT verdict passes
            (d / "RED_TEAM_AUDIT.md").write_text("## Final Binding Verdict\n**`ADMIT`**\n", encoding="utf-8")
            ok = verify_enterprise_v1_prerequisite_gate(d)
            self.assertEqual(ok["status"], "PASS")

            # Tampered JSONL fails closed
            (d / "sft_train.jsonl").write_text('{"id":"tampered"}\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                verify_enterprise_v1_prerequisite_gate(d)

    def test_policy_scanner_v3_dynamic_lock_and_contract(self) -> None:
        clean_msgs = [{
            "role": "assistant",
            "reasoning_content": "Using vanilla CSS with OKLCH, container queries, and Svelte 5 runes.",
            "content": (
                "```svelte\n<script lang=\"ts\">\n"
                "import { ArrowRight } from 'phosphor-svelte';\n"
                "let { title } = $props();\n"
                "let count = $state(0);\n"
                "</script>\n<button onclick={() => count++}>{title}</button>\n```"
            ),
            "tool_calls": [{
                "id": "call_1",
                "type": "function",
                "function": {"name": "run_command", "arguments": json.dumps({"command": "pnpm exec svelte-check --tsgo && vp build"})},
            }],
        }]
        self.assertEqual(self.scanner.scan_messages(clean_msgs), [])

        # Tailwind
        self.assertIn("policy_tailwind_or_apply", self.scanner.scan_messages([
            {"role": "assistant", "content": "```css\n.btn { @apply px-4; }\n```"}
        ]))
        # Lucide
        self.assertIn("policy_lucide_package", self.scanner.scan_messages([
            {"role": "assistant", "content": "```ts\nimport { Home } from 'lucide-svelte';\n```"}
        ]))
        # Svelte 4
        self.assertIn("policy_svelte4_legacy_syntax", self.scanner.scan_messages([
            {"role": "assistant", "content": "```svelte\n<script>export let x = 1;</script>\n```"}
        ]))
        # SvelteKit 2 + DESIGN_CONTRACT forbid_legacy_imports (vitest)
        self.assertIn("policy_sveltekit2_legacy_syntax", self.scanner.scan_messages([
            {"role": "assistant", "content": "```ts\nimport { page } from '$app/stores';\n```"}
        ]))
        self.assertIn("policy_sveltekit2_legacy_syntax", self.scanner.scan_messages([
            {"role": "assistant", "content": "```ts\nimport { describe, it } from \"vitest\";\n```"}
        ]))
        # Rust forbidden
        self.assertIn("policy_rust_forbidden", self.scanner.scan_messages([
            {"role": "assistant", "content": "```rust\nuse axum::Router;\nfn main() {}\n```"}
        ]))
        # Forbidden CLI
        self.assertIn("policy_forbidden_package_manager", self.scanner.scan_messages([
            {"role": "assistant", "content": "```bash\nnpm install chart.js\n```"}
        ]))
        # Host path leak
        self.assertIn("policy_host_path_leak", self.scanner.scan_messages([
            {"role": "assistant", "content": "```ts\nconst p = '/Users/billyribeiro/secret';\n```"}
        ]))

    def test_code_only_str_num_alpha_renaming_catches_salted_clones(self) -> None:
        code_a = "```ts\nexport function renderCard(title = 'Alpha', count = 12) { const el = document.querySelector('.a'); return el && count > 10; }\n```"
        code_b = "```ts\nexport function drawPanel(label = 'Beta', total = 99) { const node = document.querySelector('.b'); return node && total > 50; }\n```"
        m1 = [{"role": "assistant", "reasoning_content": "Unique essay one " * 60, "content": "Summary A.\n" + code_a}]
        m2 = [{"role": "assistant", "reasoning_content": "Unique essay two " * 60, "content": "Summary B.\n" + code_b}]
        s1 = token_shingles(alpha_rename_tokens(extract_assistant_code_only(m1)), k=5)
        s2 = token_shingles(alpha_rename_tokens(extract_assistant_code_only(m2)), k=5)
        self.assertGreaterEqual(jaccard_similarity(s1, s2), 0.85)

        # P0-1 regression: capitalized English brand word 'Precision' must not collide with GLSL 'precision'
        b1 = "```svelte\n<nav><a href=\"/\" class=\"brand\">Turin Industrial Furniture</a><div>{@render children()}</div></nav>\n```"
        b2 = "```svelte\n<nav><a href=\"/\" class=\"brand\">Kobe Precision Acoustics</a><div>{@render children()}</div></nav>\n```"
        sb1 = token_shingles(alpha_rename_tokens(extract_assistant_code_only([{"role": "assistant", "content": b1}])), k=5)
        sb2 = token_shingles(alpha_rename_tokens(extract_assistant_code_only([{"role": "assistant", "content": b2}])), k=5)
        self.assertEqual(jaccard_similarity(sb1, sb2), 1.0)

    def test_legacy_enterprise_retirement_predicates(self) -> None:
        self.assertTrue(is_legacy_retired_sft_row({"id": "d9_a_001", "lane": "D9"}))
        self.assertTrue(is_legacy_retired_sft_row({"id": "d9_custom", "lane": "D7"}))
        self.assertFalse(is_legacy_retired_sft_row({"id": "ent_sft_train_001", "lane": "D9_ENT_V1"}))
        self.assertFalse(is_legacy_retired_sft_row({"id": "d7_app_001", "lane": "D7"}))

        self.assertTrue(is_legacy_retired_divpo_row({"id": "d8_ent_kb_001", "lane": "D8"}))
        self.assertFalse(is_legacy_retired_divpo_row({"id": "d8_motion_001", "lane": "D8"}))
        self.assertFalse(is_legacy_retired_divpo_row({"id": "ent_divpo_train_001", "lane": "D8_ENT_V1"}))

    def test_canonical_sft_eval_bucket_mapping(self) -> None:
        self.assertEqual(canonical_sft_eval_bucket({"is_multimodal": True}, is_enterprise_v1=True), "vlm_visual")
        self.assertEqual(canonical_sft_eval_bucket({"is_multimodal": False}, is_enterprise_v1=True), "enterprise_editorial")
        self.assertEqual(canonical_sft_eval_bucket({"eval_bucket": "audit_bugfix", "lane": None}, is_enterprise_v1=False), "sveltekit_core")
        self.assertEqual(canonical_sft_eval_bucket({"eval_bucket": "motion_webgl", "lane": "D4"}, is_enterprise_v1=False), "motion_webgl")

    def test_shortcut_audit_isolates_legacy_and_fails_on_enforced_breach(self) -> None:
        # Enforced pool with 100% length bias MUST fail closed
        divpo_valid = []
        enc_valid = {}
        for i in range(28):
            pid = f"ent_{i}"
            divpo_valid.append({
                "id": pid,
                "source_pool": "ent_ui_multiroute_shell",
                "chosen_messages": [{"role": "assistant", "content": "x" * 200}],
                "rejected_messages": [{"role": "assistant", "content": "x" * 20}],
            })
            enc_valid[pid] = {
                "chosen_seq_len": 100,
                "rejected_seq_len": 20,
                "chosen_sup_tokens": 80,
                "rejected_sup_tokens": 10,
                "chosen_rendered": f"z_{i}",
                "rejected_rendered": f"a_{i}",
                "chosen_ids_sha256": f"c_{i}",
                "rejected_ids_sha256": f"r_{i}",
            }
        audit = compute_full_trajectory_shortcut_audit([], divpo_valid, enc_valid)
        self.assertEqual(audit["status"], "FAIL_NO_GO")
        self.assertIn("ent_ui_multiroute_shell", audit["enforced_breaches"])

    def test_live_release_v3_certification_and_invariants(self) -> None:
        cert = require_release_v3_certification(DEFAULT_OUT_DIR)
        self.assertEqual(cert["status"], "PASS")
        manifest = cert["manifest"]
        short = cert["shortcut_audit"]

        self.assertTrue(manifest["reproducibility"]["double_run_verified"])
        self.assertEqual(manifest["reproducibility"]["run1_sha256"], manifest["reproducibility"]["run2_sha256"])
        self.assertEqual(manifest["counts"]["retired_legacy_enterprise_rows"], 138)
        self.assertEqual(manifest["token_budget_integrity"]["length_distribution"][">12288"], 0)
        self.assertEqual(manifest["token_budget_integrity"]["zero_supervised_token_rows"], 0)

        # All 12 enforced pools present & passing
        self.assertEqual(set(short["enforced_pools"]), set(ALL_ENFORCED_V3_POOLS))
        self.assertEqual(short["enforced_breach_count"], 0)
        self.assertGreaterEqual(short["enforced_vlm_pairs"], 25)
        self.assertEqual(short["enforced_vlm_pool_status"], "active")
        self.assertIn("legacy_d8", short["auxiliary_diagnostic_only_pools"])

        # All 4 canonical SFT eval buckets present in valid.jsonl
        self.assertEqual(set(manifest["sft_valid_by_eval_bucket"].keys()), set(SFT_EVAL_BUCKETS))

        # Verify 0 legacy D9 / d8_ent_kb_* rows remain in admitted splits
        for fn in ("train.jsonl", "valid.jsonl"):
            for line in (DEFAULT_OUT_DIR / fn).read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                r = json.loads(line)
                self.assertFalse(is_legacy_retired_sft_row(r), f"Legacy D9 leaked into {fn}: {r.get('id')}")
        for fn in ("train_dpo.jsonl", "valid_dpo.jsonl"):
            for line in (DEFAULT_OUT_DIR / fn).read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                r = json.loads(line)
                self.assertFalse(is_legacy_retired_divpo_row(r), f"Legacy d8_ent_kb leaked into {fn}: {r.get('id')}")

        # Verify 0 4-way cross-split leaks reported in LEAKAGE_AND_POLICY_REPORT.json
        leak_rep = json.loads((DEFAULT_OUT_DIR / "LEAKAGE_AND_POLICY_REPORT.json").read_text(encoding="utf-8"))
        for k, v in leak_rep["admitted_train_vs_valid_leaks"].items():
            self.assertEqual(v, 0, f"Leak metric {k} != 0: {v}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
