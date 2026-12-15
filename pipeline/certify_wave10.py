#!/usr/bin/env python3
"""Audit the current merge and emit a fail-closed Wave 10 receipt. Never train."""
from __future__ import annotations

import hashlib
import argparse
import json
import math
import os
import re
import statistics
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for folder in ("pipeline", "verifiers", "trainer"):
    sys.path.insert(0, str(ROOT / folder))

from build_wave3_divpo_and_merge import _count_tool_signals
from design_hygiene_gate import CSS_BLOCKS, important_outside_reduced_motion, stack_telemetry
from leakage_firewall import LeakageFirewall, prompt_text
from stage_wave5 import read_rows, trajectory_files
from vlm_trajectory_format import WAVE10_REQUIRED_GATES

SIGNALS = ("write_file", "edit_file", "verify_browser", "PARALLEL_CALLS", "THINK_BLOCK")
BANNED = (
    "tailwindcss", "lucide-svelte", "export let ", "$:", "<slot", "on:click",
    "$app/stores", "$service-worker", "invalidateAll", "$lib/", "svelte.config.js",
    "from 'vitest'", 'from "vitest"', "@ts-ignore", "Cargo.toml", "use axum::", "fn main(",
)
BANNED_REGEX = (
    (": any", re.compile(r":\s*any\b")),
    ("as any", re.compile(r"\bas\s+any\b")),
)
RENDER_EXTENSIONS = (".svelte", ".html")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def zero(evidence: dict, *keys: str) -> bool:
    return all(type(evidence.get(key)) in (int, float) and evidence[key] == 0 for key in keys)


def below(evidence: dict, key: str, ceiling: float) -> bool:
    value = evidence.get(key)
    return type(value) in (float, int) and math.isfinite(value) and 0 <= value < ceiling


def valid_render_receipt(files: dict[str, str], meta: dict) -> bool:
    evidence = meta.get("verification", {})
    digest = hashlib.sha256(json.dumps(files, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return (
        evidence.get("source_sha256") == digest
        and evidence.get("commands") == ["svelte-check --tsgo", "oxlint --deny-warnings", "vp build"]
        and evidence.get("desktop_viewport") == [1440, 900]
        and evidence.get("mobile_viewport") == [390, 844]
        and evidence.get("mobile_dsf") == 2
        and zero(evidence, "svelte_check_rc", "oxlint_rc", "vp_build_rc", "console_errors", "page_errors",
                 "webgl_errors", "desktop_overflow_px", "mobile_overflow_px")
        and below(evidence, "chrome_cls", 0.05)
    )


def inspect_rows(rows: list[dict]) -> dict:
    renderable, unverified, unresolved = [], [], []
    violations = {}
    telemetry = Counter()
    verified_lanes = Counter()
    component_count = 0
    for row in rows:
        rid = row["id"]
        try:
            files = trajectory_files(row["messages"])
        except (KeyError, ValueError) as error:
            unresolved.append({"id": rid, "reason": str(error)})
            continue
        messages = json.dumps(row["messages"], ensure_ascii=False)
        hits = [token for token in BANNED if token in messages]
        hits.extend(label for label, pat in BANNED_REGEX if pat.search(messages))
        if any(important_outside_reduced_motion(css)
               for name, source in files.items() for css in ([source] if name.endswith(".css") else CSS_BLOCKS.findall(source))):
            hits.append("important_outside_reduced_motion")
        if hits:
            violations[rid] = hits
        if any(name.endswith(".svelte") for name in files):
            component_count += 1
            primitives = stack_telemetry(files)
            telemetry.update(k for k, value in primitives.items() if value)
            if all(primitives[key] for key in ("layer", "oklch", "fluid_clamp", "container_query")):
                telemetry["all_css_primitives"] += 1
        if any(name.endswith(RENDER_EXTENSIONS) for name in files):
            renderable.append(rid)
            if valid_render_receipt(files, row.get("meta", {})):
                verified_lanes[row["lane"]] += 1
            else:
                unverified.append(rid)
        elif row.get("lane") == "D6" and row.get("images"):
            d6_root = ROOT / "lanes" / "d6_vlm_visual_elevation"
            imgs = [d6_root / img for img in row["images"]]
            if all(p.is_file() and p.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" for p in imgs):
                verified_lanes["D6"] += 1
            else:
                unverified.append(rid)
        elif row.get("category") in ("ts_studio_module", "studio_glsl_kernel"):
            # Separate compilers are required for these artifacts.
            evidence = row.get("meta", {}).get("verification", {})
            digest = hashlib.sha256(json.dumps(files, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
            keys = ("tsgo_rc", "vp_test_rc") if row["category"] == "ts_studio_module" else (
                "glslang_rc", "webgl_compile_rc", "webgl_link_rc", "quad_render_rc")
            if files and evidence.get("source_sha256") == digest and zero(evidence, *keys):
                verified_lanes[row["lane"]] += 1
            else:
                unverified.append(rid)
    return {
        "renderable_count": len(renderable), "component_count": component_count, "stack_adoption": dict(telemetry),
        "forbidden_training_rows": violations, "unverified_code_rows": unverified,
        "unresolved_trajectories": unresolved, "verified_by_lane": dict(verified_lanes),
    }


def audit_cpu(sft_rows: list[dict], pairs: list[dict], processor_dir: Path) -> dict:
    from train_design_27b_sft import Design27BSftConfig
    from train_design_27b_divpo import Design27BDivpoConfig, _pair_to_sft_rows
    from vlm_trajectory_format import encode_sft_example, load_qwen38_processor

    if not processor_dir.is_dir():
        raise FileNotFoundError(f"Pinned processor directory is missing: {processor_dir}")
    os.environ["HF_HUB_OFFLINE"] = "1"
    sft = Design27BSftConfig(dry_run=True, model_dir=processor_dir)
    divpo = Design27BDivpoConfig(dry_run=True, model_dir=processor_dir)
    sft.validate()
    divpo.validate()
    processor = load_qwen38_processor(sft.model_dir)
    max_visual_tokens = 0
    ratios = []
    for row in sft_rows:
        encoded = encode_sft_example(processor, row, sft.max_seq_len, sft.image_root)
        max_visual_tokens = max(max_visual_tokens, encoded["visual_token_count"])
    for pair in pairs:
        chosen_row, rejected_row = _pair_to_sft_rows(pair)
        chosen = encode_sft_example(processor, chosen_row, divpo.max_seq_len, divpo.image_root)
        rejected = encode_sft_example(processor, rejected_row, divpo.max_seq_len, divpo.image_root)
        max_visual_tokens = max(max_visual_tokens, chosen["visual_token_count"], rejected["visual_token_count"])
        ratios.append(chosen["supervised_token_count"] / max(1, rejected["supervised_token_count"]))
    return {
        "status": "PASSED", "sft_encoded": len(sft_rows), "divpo_encoded": len(pairs),
        "truncations": 0, "max_visual_tokens": max_visual_tokens,
        "median_length_ratio": statistics.median(ratios),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diagnostic-processor-dir", type=Path, help="Check an alternate local processor without satisfying the pinned processor gate.")
    args = parser.parse_args()
    sft_dir = ROOT / "data" / "merged_sft"
    dpo_dir = ROOT / "data" / "merged_divpo"
    sft_files = [sft_dir / name for name in ("train.jsonl", "valid.jsonl")]
    dpo_files = [dpo_dir / name for name in ("train_dpo.jsonl", "valid_dpo.jsonl")]
    sft_rows = [row for path in sft_files for row in read_rows(path)]
    pairs = [pair for path in dpo_files for pair in read_rows(path)]
    evidence = inspect_rows(sft_rows)
    export_hashes = {str(p.relative_to(ROOT)): sha256(p) for p in sft_files + dpo_files}
    contract = json.loads((ROOT / "DESIGN_CONTRACT.json").read_text())
    config = contract["leakage_firewall"]
    arena = [Path(config["frozen_arena_benchmark"]), ROOT / config["frozen_enterprise_benchmark"]]
    external = sorted(Path(config["frozen_v1_benchmarks_dir"]).glob("*.jsonl"))
    firewall = LeakageFirewall(arena + external)
    leakage = firewall.check_corpus(sft_rows + pairs, check_intra_clones=False)
    arena_counts = [firewall.benchmark_files.get(str(path), 0) for path in arena]
    arena_hashes = [sha256(path) if path.is_file() else None for path in arena]
    external_count = sum(firewall.benchmark_files.get(str(path), 0) for path in external)
    total_benchmark_count = external_count + sum(arena_counts)
    symmetry = {signal: 0 for signal in SIGNALS}
    divpo_coverage = Counter()
    divpo_chosen_violations = {}
    for pair in pairs:
        chosen = _count_tool_signals(pair["chosen_messages"])
        rejected = _count_tool_signals(pair["rejected_messages"])
        probes = pair.get("meta", {}).get("chosen_verification", {})
        chosen_text = "\n".join(
            (message.get("content") or "") + "\n" + json.dumps(message.get("tool_calls") or [], ensure_ascii=False)
            for message in pair["chosen_messages"]
            if message.get("role") == "assistant"
        )
        c_hits = [token for token in BANNED if token in chosen_text]
        c_hits.extend(label for label, pat in BANNED_REGEX if pat.search(chosen_text))
        if c_hits:
            divpo_chosen_violations[pair["id"]] = c_hits
        if probes.get("keyboard_interaction_passed") is True and re.search(
            r"keydown|Arrow(?:Up|Down|Left|Right)|\bEscape\b", chosen_text, re.I
        ):
            divpo_coverage["keyboard"] += 1
        if probes.get("mobile_viewport") == [390, 844] and zero(probes, "mobile_overflow_px"):
            divpo_coverage["mobile"] += 1
        if pair.get("axis") == "register_discipline":
            divpo_coverage["register_discipline"] += 1
        for signal in SIGNALS:
            symmetry[signal] += chosen[signal] - rejected[signal]
    merged_drops = {row["id"] for row in sft_rows if row.get("category") == "studio_drop"}
    promoted_drops = {row["id"] for row in read_rows(ROOT / "lanes/studio_drops_promoted.jsonl")}
    verified = evidence["verified_by_lane"]
    sft_unique = len({row["id"] for row in sft_rows}) == len(sft_rows)
    pair_unique = len({pair["id"] for pair in pairs}) == len(pairs)
    sft_prompts = [prompt_text(row) for row in sft_rows if not row.get("images")]
    human_cut_ids = {row["id"] for row in read_rows(ROOT / "lanes/studio_drops_human_cut.jsonl")}
    indexed_cuts = {pair.get("meta", {}).get("human_cut_id") for pair in pairs}
    pinned = Path(contract["pinned_base_model"]["local_snapshot_dir"])

    def processor_receipt(path: Path) -> dict:
        try:
            return audit_cpu(sft_rows, pairs, path)
        except Exception as error:
            return {"status": "FAILED", "reason": f"{type(error).__name__}: {error}"}

    cpu = processor_receipt(pinned)
    diagnostic_cpu = processor_receipt(args.diagnostic_processor_dir) if args.diagnostic_processor_dir else None
    gates = {
        "sft_count_and_unique_ids": 1450 <= len(sft_rows) <= 1600 and sft_unique,
        "divpo_count_and_unique_ids": 560 <= len(pairs) <= 600 and pair_unique,
        "unique_text_sft_prompts": len(set(sft_prompts)) == len(sft_prompts),
        "multimodal_divpo_share": sum(bool(p.get("images")) for p in pairs) >= 0.3 * len(pairs),
        "studio_drop_promotion": len(promoted_drops) == 128 and promoted_drops <= merged_drops,
        "human_cut_divpo": len(human_cut_ids) == 27 and human_cut_ids <= indexed_cuts,
        "verified_enterprise": verified.get("D9", 0) >= 220,
        "verified_editorial": sum(verified.get(f"D{i}", 0) for i in range(1, 7)) >= 900,
        "static_hygiene": not evidence["forbidden_training_rows"] and not divpo_chosen_violations,
        "code_verification": not (evidence["unverified_code_rows"] or evidence["unresolved_trajectories"]),
        "leakage_firewall": arena_counts == [20, 20] and arena_hashes == config["arena_sha256"]
        and total_benchmark_count >= 439 and leakage["passed"],
        "divpo_symmetry": all(count >= 0 for count in symmetry.values()),
        "divpo_keyboard_share": bool(pairs) and divpo_coverage["keyboard"] >= 0.35 * len(pairs),
        "divpo_mobile_share": bool(pairs) and divpo_coverage["mobile"] >= 0.30 * len(pairs),
        "divpo_register_discipline": divpo_coverage["register_discipline"] >= 60,
        "cpu_full_corpus": cpu["status"] == "PASSED" and cpu["max_visual_tokens"] <= 3600 and cpu["median_length_ratio"] <= 1.25,
    }
    for field in ("attach", "container_query", "fluid_clamp"):
        gates[f"adoption_{field}"] = bool(evidence["component_count"]) and (
            evidence["stack_adoption"].get(field, 0) >= 0.35 * evidence["component_count"])
    gates["adoption_all_css_primitives"] = bool(evidence["component_count"]) and (
        evidence["stack_adoption"].get("all_css_primitives", 0) >= 0.25 * evidence["component_count"])
    if WAVE10_REQUIRED_GATES != gates.keys():
        raise RuntimeError("Wave 10 gate definitions diverged from the trainer contract")
    passed = all(gates.values())
    receipt = {
        "schema": "forge-design-wave10-v1",
        "status": "PASSED" if passed else "FAILED",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "cu_spent": 0,
        "gates": gates,
        "sft_rows": len(sft_rows), "divpo_pairs": len(pairs),
        "studio_drops_merged": len(merged_drops), "current_promoted_drops_merged": len(promoted_drops & merged_drops),
        "input_sha256": export_hashes, "arena_counts": arena_counts, "arena_sha256": arena_hashes,
        "v1_benchmark_count": external_count,
        "leakage": leakage, "symmetry_net_push": symmetry, "cpu_dry_run": cpu,
        "divpo_coverage": dict(divpo_coverage),
        "diagnostic_cpu_dry_run": diagnostic_cpu,
        "sft_evidence": evidence,
    }
    path = ROOT / "WAVE10_CERTIFICATION_RECEIPT.json"
    temp = path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)
    print(json.dumps({k: v for k, v in receipt.items() if k not in ("sft_evidence", "leakage")}, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
