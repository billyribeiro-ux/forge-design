#!/usr/bin/env python3
"""Unit tests for Forge-Design-27B Release v2 hardening pipeline."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest

PIPELINE_DIR = Path(__file__).resolve().parent
if str(PIPELINE_DIR) not in sys.path:
    sys.path.insert(0, str(PIPELINE_DIR))

from build_design_release_v2 import (  # noqa: E402
    SAKAE_LOCK_PATH,
    PolicyScanner,
    alpha_rename_tokens,
    check_behavioral_poisoning,
    check_motion_integrity,
    compute_full_trajectory_shortcut_audit,
    extract_assistant_code_only,
    jaccard_similarity,
    normalize_divpo_row,
    require_release_v2_certification,
    sha256_file,
    token_shingles,
)


class TestBuildDesignReleaseV2(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.lock = json.loads(SAKAE_LOCK_PATH.read_text(encoding="utf-8"))
        cls.scanner = PolicyScanner(cls.lock)

    def test_policy_scanner_dynamic_lock_enforcement(self) -> None:
        # Clean Svelte 5.60 + SvelteKit 3.4 + vanilla CSS + phosphor-svelte + pnpm/vp
        clean_msgs = [{
            "role": "assistant",
            "reasoning_content": "Using vanilla CSS with OKLCH and Svelte 5 runes.",
            "content": "```svelte\n<script lang=\"ts\">\nimport { ArrowRight } from 'phosphor-svelte';\nlet { title } = $props();\nlet count = $state(0);\n</script>\n<button onclick={() => count++}>{title}</button>\n```",
            "tool_calls": [{
                "id": "call_1",
                "type": "function",
                "function": {"name": "run_command", "arguments": json.dumps({"command": "pnpm exec svelte-check --tsgo && vp build"})},
            }],
        }]
        self.assertEqual(self.scanner.scan_messages(clean_msgs), [])

        # Tailwind + @apply
        tw_msgs = [{"role": "assistant", "content": "```css\n.btn { @apply px-4 py-2; }\n```"}]
        self.assertIn("policy_tailwind_or_apply", self.scanner.scan_messages(tw_msgs))

        tw_merge = [{"role": "assistant", "content": "```ts\nimport { twMerge } from 'tailwind-merge';\n```"}]
        self.assertIn("policy_tailwind_or_apply", self.scanner.scan_messages(tw_merge))

        # Lucide
        luc_msgs = [{"role": "assistant", "content": "```ts\nimport { Search } from 'lucide-svelte';\n```"}]
        self.assertIn("policy_lucide_package", self.scanner.scan_messages(luc_msgs))

        # Forbidden CLI (npm / corepack / brew)
        cli_msgs = [{"role": "assistant", "content": "```bash\nnpm install gsap\n```"}]
        self.assertIn("policy_forbidden_package_manager", self.scanner.scan_messages(cli_msgs))

        # Svelte 4 (export let, svelte/store)
        s4_msgs = [{"role": "assistant", "content": "```svelte\n<script>\nexport let name = 'a';\nimport { writable } from 'svelte/store';\n</script>\n```"}]
        self.assertIn("policy_svelte4_legacy_syntax", self.scanner.scan_messages(s4_msgs))

        # SvelteKit 2 (.svelte-kit/tsconfig.json, pushState, $lib/)
        sk2_msgs = [{"role": "assistant", "content": "```json\n{\"extends\": \"./.svelte-kit/tsconfig.json\"}\n```"}]
        self.assertIn("policy_sveltekit2_legacy_syntax", self.scanner.scan_messages(sk2_msgs))

        sk2_push = [{"role": "assistant", "content": "```ts\npushState('/foo', {});\n```"}]
        self.assertIn("policy_sveltekit2_legacy_syntax", self.scanner.scan_messages(sk2_push))

        # Axum legacy /:id
        axum_msgs = [{"role": "assistant", "content": "```rust\nRouter::new().route(\"/items/:id\", get(handler))\n```"}]
        self.assertIn("policy_axum_legacy_route_syntax", self.scanner.scan_messages(axum_msgs))

        # Hardened P2-2: tool-call target path (svelte.config.js / package-lock.json) + inline backtick SK2 in prose
        tc_path_sk2 = [{
            "role": "assistant",
            "tool_calls": [{
                "id": "call_sk2",
                "type": "function",
                "function": {"name": "write_file", "arguments": json.dumps({"path": "svelte.config.js", "content": "export default {};"})},
            }],
        }]
        self.assertIn("policy_sveltekit2_legacy_syntax", self.scanner.scan_messages(tc_path_sk2))

        tc_path_lock = [{
            "role": "assistant",
            "tool_calls": [{
                "id": "call_lock",
                "type": "function",
                "function": {"name": "write_file", "arguments": json.dumps({"path": "package-lock.json", "content": "{}"})},
            }],
        }]
        self.assertIn("policy_forbidden_package_manager", self.scanner.scan_messages(tc_path_lock))

        inline_prose_sk2 = [{"role": "assistant", "content": "Import `page` from `$app/stores` to read the URL."}]
        self.assertIn("policy_sveltekit2_legacy_syntax", self.scanner.scan_messages(inline_prose_sk2))

    def test_assistant_code_only_strips_reasoning_dilution(self) -> None:
        code_a = "```ts\nexport function renderWave(canvas, speed) { const ctx = canvas.getContext('2d'); return ctx.fillRect(0, 0, speed, 100); }\n```"
        code_b = "```ts\nexport function drawPulse(el, rate) { const context = el.getContext('2d'); return context.fillRect(0, 0, rate, 100); }\n```"
        m1 = [{"role": "assistant", "reasoning_content": "Long unique essay " * 80, "content": "Summary A.\n" + code_a}]
        m2 = [{"role": "assistant", "reasoning_content": "Completely different thought " * 80, "content": "Summary B.\n" + code_b}]
        s1 = token_shingles(alpha_rename_tokens(extract_assistant_code_only(m1)), k=5)
        s2 = token_shingles(alpha_rename_tokens(extract_assistant_code_only(m2)), k=5)
        self.assertGreaterEqual(jaccard_similarity(s1, s2), 0.85)

    def test_behavioral_poisoning_detection(self) -> None:
        # Reflexive BLOCKED without discovery
        m_blocked = [{"role": "assistant", "content": "BLOCKED (missing context)"}]
        res = check_behavioral_poisoning(m_blocked, has_tools=True)
        self.assertTrue(res["has_blocked"])
        self.assertTrue(res["blocked_without_discovery"])

        # Narrated zero-edit
        m_narr = [{"role": "assistant", "content": "Next action: I will now apply the patch."}]
        res2 = check_behavioral_poisoning(m_narr, has_tools=True)
        self.assertTrue(res2["narrated_zero_edit"])

        # Generic path hallucination
        m_gen = [{"role": "assistant", "content": "```ts\n// src/styles/global.css\n```"}]
        res3 = check_behavioral_poisoning(m_gen, has_tools=False)
        self.assertTrue(res3["generic_path_hallucination"])

    def test_motion_integrity_checks(self) -> None:
        bad_prm = [{
            "role": "assistant",
            "content": "```svelte\n<style>@media (prefers-reduced-motion: reduce) { .hero { opacity: 0; } }</style>\n```",
        }]
        res = check_motion_integrity({}, bad_prm)
        self.assertTrue(res["prm_opacity_0_regression"])

        bad_layout = check_motion_integrity({"evidence": {"LayoutCount": 3}}, [{"role": "assistant", "content": "ok"}])
        self.assertTrue(bad_layout["layout_count_regression"])

    def test_divpo_normalization_and_shortcut_audit(self) -> None:
        sakae_row = {
            "id": "pair_1",
            "source_pool": "motion_v2_gsap_lenis_craft",
            "chosen": [{"role": "user", "content": "Build"}, {"role": "assistant", "content": "AAA"}],
            "rejected": [{"role": "user", "content": "Build"}, {"role": "assistant", "content": "BBB"}],
        }
        norm = normalize_divpo_row(sakae_row, "sakae_data_motion_v2")
        self.assertEqual(len(norm["prompt_messages"]), 1)
        self.assertEqual(norm["chosen_messages"][0]["content"], "AAA")
        self.assertEqual(norm["rejected_messages"][0]["content"], "BBB")

        # Verify legacy pool with < 25 pairs or > 0.85 shortcut is flagged auxiliary_diagnostic_only
        divpo_valid = []
        encoded_valid = {}
        for i in range(10):
            pid = f"leg_{i}"
            divpo_valid.append({
                "id": pid,
                "source_pool": "legacy_d8",
                "chosen_messages": [{"role": "assistant", "content": "x" * 200}],
                "rejected_messages": [{"role": "assistant", "content": "x" * 20}],
            })
            encoded_valid[pid] = {
                "chosen_seq_len": 100,
                "rejected_seq_len": 20,
                "chosen_sup_tokens": 80,
                "rejected_sup_tokens": 10,
                "chosen_rendered": f"z_{i}",
                "rejected_rendered": f"a_{i}",
                "chosen_ids_sha256": f"c_{i}",
                "rejected_ids_sha256": f"r_{i}",
            }
        audit = compute_full_trajectory_shortcut_audit([], divpo_valid, encoded_valid)
        self.assertEqual(audit["per_pool"]["legacy_d8"]["promotion_gate_role"], "auxiliary_diagnostic_only")
        self.assertIn("legacy_d8", audit["auxiliary_diagnostic_only_pools"])
        self.assertEqual(audit["status"], "PASS")

    def test_scaffold_boilerplate_excluded_from_shingling_but_scanned_for_policy(self) -> None:
        msgs = [{
            "role": "assistant",
            "tool_calls": [
                {"id": "c1", "type": "function", "function": {"name": "write_file", "arguments": json.dumps({"path": "tsconfig.json", "content": '{"extends": "./.svelte-kit/tsconfig.json"}'})}},
                {"id": "c2", "type": "function", "function": {"name": "write_file", "arguments": json.dumps({"path": "src/routes/+page.svelte", "content": "<script>let x = $state(1);</script><main>{x}</main>"})}},
            ],
        }]
        # PolicyScanner MUST still catch tsconfig.json violation
        self.assertIn("policy_sveltekit2_legacy_syntax", self.scanner.scan_messages(msgs))
        # extract_assistant_code_only excludes tsconfig.json boilerplate, keeping only +page.svelte
        code_only = extract_assistant_code_only(msgs)
        self.assertNotIn(".svelte-kit", code_only)
        self.assertIn("$state(1)", code_only)

    def test_require_release_v2_certification_detects_tampering(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            hashes = {}
            for fn in ("train.jsonl", "valid.jsonl", "train_dpo.jsonl", "valid_dpo.jsonl"):
                p = d / fn
                p.write_text('{"id":"x"}\n', encoding="utf-8")
                hashes[fn] = sha256_file(p)
            (d / "RELEASE_MANIFEST.json").write_text(json.dumps({
                "schema": "forge-design-27b-release-v2",
                "status": "PASS",
                "output_sha256": hashes,
                "reproducibility": {"double_run_verified": True, "run1_sha256": hashes, "run2_sha256": hashes},
                "token_budget_integrity": {"zero_supervised_token_rows": 0},
            }), encoding="utf-8")
            (d / "LEAKAGE_AND_POLICY_REPORT.json").write_text(json.dumps({
                "status": "PASS",
                "admitted_policy_violations": {"policy_tailwind_or_apply": 0},
                "admitted_train_vs_valid_leaks": {"shared_task_family_ids": 0},
                "vlm_integrity_audit": {"visual_mask_violations": 0},
            }), encoding="utf-8")
            (d / "SHORTCUT_AUDIT.json").write_text(json.dumps({
                "status": "PASS",
                "hardened_v2_breach_count": 0,
                "post_tokenization_collapses_total": 0,
            }), encoding="utf-8")
            (d / "QUARANTINE_SUMMARY.json").write_text(json.dumps({
                "accounting": {"exact_accounting_verified": True},
            }), encoding="utf-8")

            # Clean release passes
            res = require_release_v2_certification(d)
            self.assertEqual(res["status"], "PASS")

            # Tampering train.jsonl fails closed
            (d / "train.jsonl").write_text('{"id":"tampered"}\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                require_release_v2_certification(d)


if __name__ == "__main__":
    unittest.main()
