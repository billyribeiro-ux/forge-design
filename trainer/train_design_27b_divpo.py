#!/usr/bin/env python3
"""Stage 2 True Multimodal + Text Taste DivPO Trainer for `Forge-Design-27B` (Wave 4 Hardened).

Locked Invariants (Wave 4 Physics + Forge-Design-27B VLM Invariants):
  1. Base model: `Qwen/Qwen3.8-27B@37561816e66b5b9153b1b64c10968c18c1e6f4a0`
  2. Standard LoRA `r=32, lora_alpha=64, use_rslora=False (scale=2.0)`, `visual_frozen=True`
     (asserting 333 BF16 `vision_tower.*` tensors strictly untouched, `visual_lora_tensors == 0`).
  3. Proven Wave 4 DivPO Hyperparameter Physics (fail-closed guards):
     - `lr = 1.0e-6` (`1.0e-6 <= lr <= 4.0e-6`)
     - `beta = 1.2` (`1.0 <= beta <= 2.0`)
     - `nll_weight = 0.35` (`0.30 <= nll_weight <= 0.40`)
     - `length_norm = True` (required — fail closed if False)
     - `max_seq_len = 12288`
  4. `--diagnostic-only-pools <SHORTCUT_AUDIT.json>` isolates auxiliary diagnostic pools from
     promotion gating while logging them transparently in `preference_summary()`.
  5. 4-Checkpoint Quarter-Epoch Export (`ep0_25`, `ep0_50`, `ep0_75`, `ep1_00`) + Canonical
     SFT Anchor Preservation (with SHA-256 manifest) supporting 0-CU local MLX gamma-sweep
     over `{0.40, 0.55, 0.70, 0.85, 1.00}`.
  6. Per-bucket SFT loss non-regression gate so DivPO cannot trade away SvelteKit 3.4 / motion
     code quality for preference margin.
  7. A100-80GB VRAM-Safe Primitives (`<= 76 GiB` preflight ceiling): precomputed reference
     logprobs, sequence-chunked `lm_head` logprobs (`chunk_size=1024`), sequential detached-pair
     chosen/rejected backward, `paged_adamw_8bit`.
  8. Supports `--dry-run`, `--check-data` on CPU (`0 CU`), and `--preflight-only` (2-step CUDA
     probe emitting `preflight.json`).
"""
from __future__ import annotations

import argparse
from collections import Counter
import datetime
import hashlib
import json
import math
import os
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
sys.dont_write_bytecode = True

TRAINER_DIR = Path(__file__).resolve().parent
if str(TRAINER_DIR) not in sys.path:
    sys.path.insert(0, str(TRAINER_DIR))

from vlm_trajectory_format import (  # noqa: E402
    IMAGE_TOKEN_ID,
    encode_sft_example,
    load_qwen38_processor,
    require_wave10_certification,
    sha256_file,
    validate_multimodal_row,
    verify_chat_template_pin,
)
from train_design_27b_sft import (  # noqa: E402
    DEFAULT_BASE_REVISION,
    DEFAULT_MODEL_ID,
    EXPECTED_LM_LEAVES,
    EXPECTED_LORA_ALPHA,
    EXPECTED_LORA_R,
    EXPECTED_SCALE,
    EXPECTED_VISION_TENSORS,
    GAMMA_SWEEP_GRID,
    MAX_PREFLIGHT_VRAM_GIB,
    assert_adapter_config_invariants,
    assert_peak_vram_within_ceiling,
    assert_vision_frozen_and_lora_clean,
    atomic_write_json,
    chunked_lm_head_cross_entropy,
    export_sft_anchor_manifest,
    preserve_canonical_sft_anchor,
    resolve_local_processor_dir,
    stratified_multimodal_interleave,
    task_prefix_key,
    verify_sft_anchor_manifest,
)

# Wave 4 Calibrated DivPO Guard Bounds
DEFAULT_DIVPO_LR = 1.0e-6
DEFAULT_DIVPO_MIN_LR = 3.0e-7
MIN_DIVPO_LR = 1.0e-6
MAX_DIVPO_LR = 4.0e-6

DEFAULT_DIVPO_BETA = 1.2
MIN_DIVPO_BETA = 1.0
MAX_DIVPO_BETA = 2.0

DEFAULT_DIVPO_NLL_WEIGHT = 0.35
MIN_DIVPO_NLL_WEIGHT = 0.30
MAX_DIVPO_NLL_WEIGHT = 0.40

MIN_ENFORCED_POOL_PAIRS = 25
MAX_ENFORCED_MEDIAN_CHAR_RATIO = 1.50
QUARTER_EPOCH_SLOTS: tuple[str, ...] = ("ep0_25", "ep0_50", "ep0_75", "ep1_00")
SFT_EVAL_BUCKETS: tuple[str, ...] = ("sveltekit_core", "motion_webgl", "vlm_visual", "enterprise_editorial")
LANE_TO_EVAL_BUCKET: dict[str, str] = {
    "D1": "sveltekit_core",
    "D2": "sveltekit_core",
    "D3": "motion_webgl",
    "D4": "motion_webgl",
    "D5": "motion_webgl",
    "D6": "vlm_visual",
    "D7": "enterprise_editorial",
    "D9": "enterprise_editorial",
}


def load_diagnostic_only_pools(raw: str | Path | None) -> tuple[str, ...]:
    """Parse --diagnostic-only-pools from either a SHORTCUT_AUDIT.json file or a comma-separated list."""
    if raw is None:
        return ()
    text = str(raw).strip()
    if not text:
        return ()
    p = Path(text)
    if text.endswith(".json"):
        if not p.is_file():
            raise FileNotFoundError(f"Diagnostic-only pools JSON not found: {p}")
        doc = json.loads(p.read_text(encoding="utf-8"))
        pgc = doc.get("promotion_gate_config") or {}
        if isinstance(pgc.get("auxiliary_diagnostic_only_pools"), list):
            pools = [str(x).strip() for x in pgc["auxiliary_diagnostic_only_pools"] if str(x).strip()]
        elif isinstance(doc.get("auxiliary_diagnostic_only_pools"), list):
            pools = [str(x).strip() for x in doc["auxiliary_diagnostic_only_pools"] if str(x).strip()]
        elif isinstance((doc.get("legacy_v1_pools") or {}).get("pools"), dict):
            pools = [str(k).strip() for k in doc["legacy_v1_pools"]["pools"].keys() if str(k).strip()]
        else:
            raise ValueError(f"Unrecognized SHORTCUT_AUDIT.json schema in {p}")
        return tuple(sorted(set(pools)))
    return tuple(sorted({tok.strip() for tok in text.split(",") if tok.strip()}))


def pool_of_pair(pair: dict[str, Any]) -> str:
    pool = pair.get("source_pool") or pair.get("pool") or pair.get("lane")
    if not isinstance(pool, str) or not pool.strip():
        raise ValueError(f"DivPO pair {pair.get('id')!r} missing valid source_pool/lane")
    return pool.strip()


def bucket_of_sft_row(row: dict[str, Any]) -> str:
    explicit = row.get("eval_bucket")
    if isinstance(explicit, str) and explicit in SFT_EVAL_BUCKETS:
        return explicit
    lane = row.get("lane")
    if isinstance(lane, str) and lane in LANE_TO_EVAL_BUCKET:
        return LANE_TO_EVAL_BUCKET[lane]
    raise ValueError(f"Unrecognized SFT eval_bucket/lane on row {row.get('id')!r}: eval_bucket={explicit!r}, lane={lane!r}")


def eval_sft_buckets(
    rows: list[dict[str, Any]],
    score_fn: Callable[[dict[str, Any]], tuple[float, int]],
) -> dict[str, Any]:
    """Compute token-weighted SFT loss per bucket and equal-weight composite_val_loss."""
    counts: Counter[str] = Counter()
    tokens: Counter[str] = Counter()
    loss_sum: Counter[str] = Counter()
    for row in rows:
        b = bucket_of_sft_row(row)
        loss, n_tok = score_fn(row)
        if not (type(loss) in (int, float) and math.isfinite(loss) and loss >= 0.0):
            raise ValueError(f"Invalid SFT loss {loss!r} for row {row.get('id')!r}")
        if not (type(n_tok) is int and n_tok > 0):
            raise ValueError(f"Invalid supervised token count {n_tok!r} for row {row.get('id')!r}")
        counts[b] += 1
        tokens[b] += n_tok
        loss_sum[b] += float(loss) * n_tok
    if set(counts.keys()) != set(SFT_EVAL_BUCKETS):
        missing = sorted(set(SFT_EVAL_BUCKETS) - set(counts.keys()))
        raise ValueError(f"Missing required SFT validation buckets: {missing}")
    by_bucket = {
        b: {
            "rows": int(counts[b]),
            "tokens": int(tokens[b]),
            "loss": float(loss_sum[b] / tokens[b]),
        }
        for b in SFT_EVAL_BUCKETS
    }
    return {
        "rows": int(sum(counts.values())),
        "by_bucket": by_bucket,
        "composite_val_loss": float(statistics.mean(by_bucket[b]["loss"] for b in SFT_EVAL_BUCKETS)),
    }


def sft_bucket_non_regression_gate(
    current: dict[str, Any],
    anchor: dict[str, Any],
    max_val_regression: float = 0.04,
) -> dict[str, Any]:
    """Per-bucket SFT loss non-regression gate preventing DivPO from trading away SvelteKit 3.4 / motion quality."""
    if not (type(max_val_regression) in (int, float) and math.isfinite(max_val_regression) and max_val_regression >= 0.0):
        raise ValueError(f"Invalid max_val_regression: {max_val_regression!r}")
    for label, report in (("current", current), ("anchor", anchor)):
        if not isinstance(report, dict) or not isinstance(report.get("by_bucket"), dict):
            raise ValueError(f"Invalid {label} SFT bucket report")
        if set(report["by_bucket"].keys()) != set(SFT_EVAL_BUCKETS):
            raise ValueError(f"Missing required SFT buckets in {label}: {sorted(set(SFT_EVAL_BUCKETS) - set(report['by_bucket'].keys()))}")
        for b in SFT_EVAL_BUCKETS:
            st = report["by_bucket"][b]
            if not (
                isinstance(st, dict)
                and type(st.get("rows")) is int and st["rows"] > 0
                and type(st.get("tokens")) is int and st["tokens"] >= st["rows"]
                and type(st.get("loss")) in (int, float) and math.isfinite(st["loss"]) and st["loss"] >= 0.0
            ):
                raise ValueError(f"Invalid SFT bucket stats in {label}.{b}: {st!r}")

    regressed: list[dict[str, Any]] = []
    deltas: dict[str, float] = {}
    for b in SFT_EVAL_BUCKETS:
        cur = current["by_bucket"][b]
        ref = anchor["by_bucket"][b]
        if (cur["rows"], cur["tokens"]) != (ref["rows"], ref["tokens"]):
            raise ValueError(f"SFT validation population mismatch in bucket {b}: {(cur['rows'], cur['tokens'])} != {(ref['rows'], ref['tokens'])}")
        delta = float(cur["loss"]) - float(ref["loss"])
        deltas[b] = round(delta, 6)
        if delta > max_val_regression:
            regressed.append({"bucket": b, "current_loss": cur["loss"], "anchor_loss": ref["loss"], "delta": round(delta, 6)})
    return {
        "passed": len(regressed) == 0,
        "max_val_regression": float(max_val_regression),
        "bucket_deltas": deltas,
        "regressed_buckets": regressed,
    }


def divpo_cosine_lr(step_index: int, total_steps: int, lr: float = DEFAULT_DIVPO_LR, min_lr: float = DEFAULT_DIVPO_MIN_LR) -> float:
    """Smooth cosine decay from `lr` (1.0e-6) down to `min_lr` (3.0e-7) over DivPO optimizer steps."""
    if step_index < 0 or total_steps < 1:
        raise ValueError(f"Invalid step_index={step_index} / total_steps={total_steps}")
    if not (math.isfinite(lr) and math.isfinite(min_lr) and 0.0 < min_lr <= lr):
        raise ValueError(f"Invalid cosine LR bounds: min_lr={min_lr}, lr={lr}")
    t = min(1.0, float(step_index) / float(max(1, total_steps - 1)))
    return float(min_lr + (lr - min_lr) * 0.5 * (1.0 + math.cos(math.pi * t)))


def quarter_epoch_schedule(total_steps: int) -> list[tuple[str, int]]:
    """Map the 4 quarter-epoch export slots (ep0_25, ep0_50, ep0_75, ep1_00) onto optimizer steps."""
    if not isinstance(total_steps, int) or total_steps < 1:
        raise ValueError(f"total_steps must be a positive integer, got {total_steps!r}")
    return [(slot, max(1, round(total_steps * q / 4))) for q, slot in enumerate(QUARTER_EPOCH_SLOTS, start=1)]


def validate_ref_lp_cache(cache_payload: dict[str, Any]) -> dict[str, int]:
    """Fail-closed check ensuring 0 positive or non-finite reference log-prob cache values."""
    if not isinstance(cache_payload, dict):
        raise ValueError("ref_lp cache payload must be a JSON object")
    sections = []
    if "ref_lp" in cache_payload or "valid_ref_lp" in cache_payload:
        for k in ("ref_lp", "valid_ref_lp"):
            if k in cache_payload:
                sections.append((k, cache_payload[k]))
    else:
        sections.append(("ref_lp", cache_payload))

    checked = 0
    for sec_name, mapping in sections:
        if not isinstance(mapping, dict):
            raise ValueError(f"ref_lp cache section {sec_name} must be a dict")
        for pair_id, vals in mapping.items():
            if not (isinstance(vals, (list, tuple)) and len(vals) == 2):
                raise ValueError(f"Invalid ref_lp entry for {pair_id!r} in {sec_name}: {vals!r}")
            for side, v in zip(("chosen", "rejected"), vals):
                if type(v) not in (int, float) or not math.isfinite(v):
                    raise ValueError(f"Non-finite ref_lp ({side}) for {pair_id!r}: {v!r}")
                if float(v) > 0.0:
                    raise ValueError(f"Positive ref_lp ({side}={v}) forbidden for {pair_id!r} in {sec_name}")
            checked += 1
    return {"checked_pairs": checked, "positive_values": 0}


def assert_no_unisolated_diagnostic_pools(
    pairs: list[dict[str, Any]],
    *,
    split_name: str,
    diagnostic_only_pools: tuple[str, ...] | list[str] | set[str] = (),
    max_enforced_median_ratio: float = MAX_ENFORCED_MEDIAN_CHAR_RATIO,
) -> None:
    """Fail closed if any pool not isolated via --diagnostic-only-pools is tagged
    `auxiliary_diagnostic_only` or exceeds the shortcut length-ratio bound."""
    diag_set = {str(p).strip() for p in (diagnostic_only_pools or ()) if str(p).strip()}
    ratios_by_pool: dict[str, list[float]] = {}
    for pair in pairs:
        pool = pool_of_pair(pair)
        if pool in diag_set:
            continue
        role = pair.get("promotion_gate_role")
        if role == "auxiliary_diagnostic_only":
            raise ValueError(
                f"Unisolated auxiliary_diagnostic_only pool {pool!r} in DivPO {split_name} "
                f"(pass --diagnostic-only-pools to isolate it from promotion gating)"
            )
        c_msgs = pair.get("chosen_messages")
        r_msgs = pair.get("rejected_messages")
        if isinstance(c_msgs, list) and isinstance(r_msgs, list):
            c_len = max(1, len(json.dumps(c_msgs, ensure_ascii=False)))
            r_len = max(1, len(json.dumps(r_msgs, ensure_ascii=False)))
            ratios_by_pool.setdefault(pool, []).append(c_len / float(r_len))
    for pool, ratios in sorted(ratios_by_pool.items()):
        med = float(statistics.median(ratios))
        n = len(ratios)
        gt = sum(1.0 for r in ratios if r > 1.0) + 0.5 * sum(1.0 for r in ratios if r == 1.0)
        gt_acc = gt / float(max(1, n))
        char_best_acc = max(gt_acc, 1.0 - gt_acc)
        if char_best_acc > 0.85 or (med > max_enforced_median_ratio and char_best_acc > 0.75):
            raise ValueError(
                f"Unisolated shortcut-biased pool {pool!r} in DivPO {split_name} "
                f"(median chosen/rejected char ratio {med:.4f}, char_len_best_acc {char_best_acc:.4f}; "
                f"isolate via --diagnostic-only-pools)"
            )


def preference_summary(
    rows: list[dict[str, Any]],
    refs: dict[str, tuple[float, float] | list[float]],
    beta: float,
    score_fn: Callable[[dict[str, Any]], tuple[float, float]],
    *,
    diagnostic_only_pools: tuple[str, ...] | list[str] | set[str] = (),
) -> dict[str, Any]:
    """Gate DivPO preference accuracy and margin strictly over enforced shortcut-clean pools
    while logging auxiliary_diagnostic_only pools transparently without contaminating the gate.
    """
    if not rows:
        raise ValueError("preference_summary requires non-empty rows")
    if not (type(beta) in (int, float) and math.isfinite(beta) and beta > 0.0):
        raise ValueError(f"Invalid preference beta: {beta!r}")

    diag_set = {str(p).strip() for p in (diagnostic_only_pools or ()) if str(p).strip()}
    counts: Counter[str] = Counter()
    seen_ids: set[str] = set()
    for row in rows:
        ident = row.get("id")
        if not isinstance(ident, str) or not ident.strip() or ident in seen_ids:
            raise ValueError(f"Invalid or duplicate pair id in preference_summary: {ident!r}")
        seen_ids.add(ident)
        counts[pool_of_pair(row)] += 1

    if not isinstance(refs, dict) or set(refs.keys()) != seen_ids:
        raise ValueError("Validation reference IDs must exactly match evaluation rows")

    enforced_pools = [p for p in sorted(counts) if p not in diag_set]
    if not enforced_pools:
        raise ValueError("diagnostic_only_pools cannot exclude every validation pool")
    assert_no_unisolated_diagnostic_pools(
        rows,
        split_name="preference_summary",
        diagnostic_only_pools=diag_set,
    )

    wins: Counter[str] = Counter()
    reference_wins: Counter[str] = Counter()
    changes: dict[str, dict[str, Any]] = {p: {"lost_ids": [], "gained_ids": []} for p in sorted(counts)}
    enforced_margins: list[float] = []
    all_margins: list[float] = []

    for row in rows:
        ident = row["id"]
        pool = pool_of_pair(row)
        cand = score_fn(row)
        ref = refs[ident]
        for label, pair in (("candidate", cand), ("reference", ref)):
            if not (isinstance(pair, (tuple, list)) and len(pair) == 2):
                raise ValueError(f"Invalid {label} logprobs for {ident!r}: {pair!r}")
            for v in pair:
                if type(v) not in (int, float) or not math.isfinite(v) or float(v) > 0.0:
                    raise ValueError(f"Invalid {label} logprob {v!r} for {ident!r} (must be finite and <= 0)")
        c, r = float(cand[0]), float(cand[1])
        rc, rr = float(ref[0]), float(ref[1])
        won = c > r
        ref_won = rc > rr
        wins[pool] += int(won)
        reference_wins[pool] += int(ref_won)
        if won != ref_won:
            changes[pool]["gained_ids" if won else "lost_ids"].append(ident)
        scaled_margin = float(beta * ((c - rc) - (r - rr)))
        if not math.isfinite(scaled_margin):
            raise ValueError(f"Non-finite scaled margin for {ident!r}")
        all_margins.append(scaled_margin)
        if pool not in diag_set:
            enforced_margins.append(scaled_margin)

    for pool, entry in changes.items():
        entry["gained_ids"].sort()
        entry["lost_ids"].sort()
        entry["wins"] = int(wins[pool])
        entry["total"] = int(counts[pool])
        entry["reference_wins"] = int(reference_wins[pool])
        entry["promotion_gate_role"] = "auxiliary_diagnostic_only" if pool in diag_set else "promotion_gate_enforced"
        entry["passes_gate"] = bool(wins[pool] > 0 and wins[pool] >= reference_wins[pool])

    enforced_wins = sum(wins[p] for p in enforced_pools)
    enforced_total = sum(counts[p] for p in enforced_pools)
    all_total = sum(counts.values())
    by_pool = {
        p: {
            "wins": int(wins[p]),
            "total": int(n),
            "accuracy": round(float(wins[p]) / float(n), 6),
            "promotion_gate_role": changes[p]["promotion_gate_role"],
        }
        for p, n in sorted(counts.items())
    }
    return {
        "accuracy": float(enforced_wins) / float(enforced_total),
        "margin": float(statistics.mean(enforced_margins)),
        "all_pools_accuracy": float(sum(wins.values())) / float(all_total),
        "all_pools_margin": float(statistics.mean(all_margins)),
        "enforced_pools": enforced_pools,
        "diagnostic_only_pools": sorted(p for p in counts if p in diag_set),
        "enforced_pool_count": len(enforced_pools),
        "diagnostic_only_pool_count": len(counts) - len(enforced_pools),
        "by_pool": by_pool,
        "pool_changes": changes,
        "pool_gate_passed": all(changes[p]["passes_gate"] for p in enforced_pools),
    }


@dataclass(frozen=True)
class Design27BDivpoConfig:
    model_id: str = DEFAULT_MODEL_ID
    base_revision: str = DEFAULT_BASE_REVISION
    model_dir: Path = Path("/Users/billyribeiro/.cache/huggingface/hub/models--Qwen--Qwen3.8-27B/snapshots/37561816e66b5b9153b1b64c10968c18c1e6f4a0")
    sft_adapter_dir: Path | None = None
    train_file: Path = Path("/Users/billyribeiro/forge-design-27b/data/release_v3/train_dpo.jsonl")
    valid_file: Path = Path("/Users/billyribeiro/forge-design-27b/data/release_v3/valid_dpo.jsonl")
    manifest_file: Path = Path("/Users/billyribeiro/forge-design-27b/data/release_v3/RELEASE_MANIFEST.json")
    symmetry_file: Path = Path("/Users/billyribeiro/forge-design-27b/data/release_v3/SYMMETRY_GATE_TABLE.json")
    sft_train_file: Path = Path("/Users/billyribeiro/forge-design-27b/data/release_v3/train.jsonl")
    sft_valid_file: Path = Path("/Users/billyribeiro/forge-design-27b/data/release_v3/valid.jsonl")
    sft_manifest_file: Path = Path("/Users/billyribeiro/forge-design-27b/data/release_v3/RELEASE_MANIFEST.json")
    image_root: Path = Path("/Users/billyribeiro/forge-design-27b/lanes/d6_vlm_visual_elevation")
    out_dir: Path = Path("/content/forge_design_27b_divpo_out")
    ref_lp_cache_file: Path | None = None
    lora_r: int = EXPECTED_LORA_R
    lora_alpha: int = EXPECTED_LORA_ALPHA
    use_rslora: bool = False
    visual_frozen: bool = True
    beta: float = DEFAULT_DIVPO_BETA
    nll_weight: float = DEFAULT_DIVPO_NLL_WEIGHT
    lr: float = DEFAULT_DIVPO_LR
    min_lr: float = DEFAULT_DIVPO_MIN_LR
    max_val_regression: float = 0.04
    epochs: float = 1.0
    grad_accum: int = 8
    max_seq_len: int = 12288
    chunk_size: int = 1024
    length_norm: bool = True
    sequential_detached_pair: bool = True
    optimizer: str = "paged_adamw_8bit"
    seed: int = 20261130
    diagnostic_only_pools: tuple[str, ...] = (
        "dec3_motion_divpo",
        "legacy_d8",
        "sk3_builtin_runtime",
        "sk3_v2_auth_ui_migration_verified",
        "svelte5_builtin_motion",
    )
    dry_run: bool = False
    check_data: bool = False
    preflight_only: bool = False
    resume: bool = False
    certification_receipt: Path = TRAINER_DIR.parent / "WAVE10_CERTIFICATION_RECEIPT.json"

    def validate(self) -> dict[str, Any]:
        if self.use_rslora:
            raise ValueError("FORBIDDEN: rsLoRA is banned for Forge-Design-27B DivPO (must use scale=2.0)")
        if not self.visual_frozen:
            raise ValueError("FORBIDDEN: visual_frozen MUST be True to preserve all 333 BF16 vision_tower.* tensors")
        if (self.lora_r, self.lora_alpha) != (EXPECTED_LORA_R, EXPECTED_LORA_ALPHA):
            raise ValueError(f"Locked to r={EXPECTED_LORA_R}, alpha={EXPECTED_LORA_ALPHA}")
        if not math.isclose(self.lora_alpha / self.lora_r, EXPECTED_SCALE, abs_tol=1e-12):
            raise ValueError("Effective LoRA scale must be exactly 2.0")
        if not (math.isfinite(self.lr) and MIN_DIVPO_LR <= self.lr <= MAX_DIVPO_LR):
            raise ValueError(f"DivPO lr out of Wave 4 safe range [{MIN_DIVPO_LR:.1e}, {MAX_DIVPO_LR:.1e}]: {self.lr}")
        if not (math.isfinite(self.min_lr) and 0.0 < self.min_lr <= self.lr):
            raise ValueError(f"DivPO min_lr must satisfy 0 < min_lr <= lr: min_lr={self.min_lr}, lr={self.lr}")
        if not (math.isfinite(self.beta) and MIN_DIVPO_BETA <= self.beta <= MAX_DIVPO_BETA):
            raise ValueError(f"DivPO beta out of Wave 4 safe range [{MIN_DIVPO_BETA}, {MAX_DIVPO_BETA}]: {self.beta}")
        if not (math.isfinite(self.nll_weight) and MIN_DIVPO_NLL_WEIGHT <= self.nll_weight <= MAX_DIVPO_NLL_WEIGHT):
            raise ValueError(f"DivPO nll_weight out of Wave 4 safe range [{MIN_DIVPO_NLL_WEIGHT}, {MAX_DIVPO_NLL_WEIGHT}]: {self.nll_weight}")
        if self.length_norm is not True:
            raise ValueError("FORBIDDEN: DivPO length_norm MUST be True (fail-closed Wave 4 guard)")
        if self.optimizer != "paged_adamw_8bit":
            raise ValueError(f"A100-80GB contract requires paged_adamw_8bit, got {self.optimizer}")
        if not self.sequential_detached_pair:
            raise ValueError("A100-80GB contract requires sequential_detached_pair=True")
        if not (self.train_file.is_file() and self.valid_file.is_file() and self.manifest_file.is_file()):
            raise FileNotFoundError("Missing train_dpo.jsonl, valid_dpo.jsonl, or DIVPO_MERGE_MANIFEST.json")

        manifest = json.loads(self.manifest_file.read_text(encoding="utf-8"))
        if sha256_file(self.train_file) != manifest.get("train_dpo_sha256"):
            raise ValueError("DivPO train_dpo.jsonl SHA-256 mismatch against DIVPO_MERGE_MANIFEST.json")
        if sha256_file(self.valid_file) != manifest.get("valid_dpo_sha256"):
            raise ValueError("DivPO valid_dpo.jsonl SHA-256 mismatch against DIVPO_MERGE_MANIFEST.json")
        if self.symmetry_file.is_file():
            sym = json.loads(self.symmetry_file.read_text(encoding="utf-8"))
            if not all(v.get("passed") for v in sym.values()):
                raise ValueError(f"SYMMETRY_GATE_TABLE.json failed: {sym}")
        if self.model_dir.is_dir():
            verify_chat_template_pin(self.model_dir)
        return manifest


def chunked_sequence_logp(hidden_states: Any, lm_head: Any, labels: Any, chunk_size: int = 1024, length_norm: bool = True) -> Any:
    """Compute exact length-normalized assistant log-probability in sequence chunks
    (never materializes [1, 12288, 248320] logits tensor in VRAM).
    """
    import torch
    import torch.nn.functional as F

    if not length_norm:
        raise ValueError("chunked_sequence_logp requires length_norm=True")

    shift_h = hidden_states[:, :-1, :].contiguous()
    shift_l = labels[:, 1:].contiguous()
    seq_len = shift_h.size(1)
    total_logp = torch.zeros((), device=hidden_states.device, dtype=torch.float32)
    total_valid = 0
    for start in range(0, seq_len, chunk_size):
        end = min(start + chunk_size, seq_len)
        lab_c = shift_l[:, start:end].reshape(-1)
        mask = lab_c != -100
        n_val = int(mask.sum().item())
        if n_val == 0:
            continue
        h_c = shift_h[:, start:end, :].reshape(-1, shift_h.size(-1))[mask]
        logits_c = lm_head(h_c).float()
        log_probs = F.log_softmax(logits_c, dim=-1)
        tok_lp = log_probs.gather(-1, lab_c[mask].unsqueeze(-1)).squeeze(-1).sum()
        total_logp = total_logp + tok_lp
        total_valid += n_val
    if total_valid == 0:
        return total_logp
    return total_logp / float(total_valid)


def _pair_to_sft_rows(pair: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    base = {"id": pair["id"], "mode": "think", "tools": pair.get("tools", [])}
    c_row = {**base, "messages": pair["prompt_messages"] + pair["chosen_messages"]}
    r_row = {**base, "messages": pair["prompt_messages"] + pair["rejected_messages"]}
    return c_row, r_row


def _encoded_pair_digest(c_enc: dict[str, Any], r_enc: dict[str, Any]) -> str:
    h = hashlib.sha256()
    h.update(json.dumps(c_enc["input_ids"]).encode("utf-8"))
    h.update(b"|")
    h.update(json.dumps(r_enc["input_ids"]).encode("utf-8"))
    return h.hexdigest()


def run_dry_run(cfg: Design27BDivpoConfig, manifest: dict[str, Any]) -> dict[str, Any]:
    processor = load_qwen38_processor(resolve_local_processor_dir(cfg.model_dir))
    pairs = [json.loads(l) for l in cfg.train_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    tx_sample = [p for p in pairs if not p.get("is_multimodal")][:2]
    mm_sample = [p for p in pairs if p.get("is_multimodal")][:2]
    checked = []
    for p in tx_sample + mm_sample:
        c_row, r_row = _pair_to_sft_rows(p)
        c_enc = encode_sft_example(processor, c_row, max_seq_len=cfg.max_seq_len, image_root=cfg.image_root)
        r_enc = encode_sft_example(processor, r_row, max_seq_len=cfg.max_seq_len, image_root=cfg.image_root)
        for enc in (c_enc, r_enc):
            for tid, lab in zip(enc["input_ids"], enc["labels"]):
                if tid == IMAGE_TOKEN_ID:
                    assert lab == -100, "Visual token leaked into DivPO loss!"
        checked.append({
            "id": p["id"],
            "pool": pool_of_pair(p),
            "is_multimodal": p["is_multimodal"],
            "chosen_len": c_enc["seq_len"],
            "rejected_len": r_enc["seq_len"],
            "visual_tokens": c_enc["visual_token_count"],
        })
    total_steps = max(1, math.ceil(len(pairs) / cfg.grad_accum))
    report = {
        "mode": "divpo_dry_run_cpu",
        "status": "PASSED",
        "cu_spent": 0.0,
        "model_id": cfg.model_id,
        "base_revision": cfg.base_revision,
        "lr": cfg.lr,
        "min_lr": cfg.min_lr,
        "final_step_lr": divpo_cosine_lr(total_steps - 1, total_steps, cfg.lr, cfg.min_lr),
        "beta": cfg.beta,
        "nll_weight": cfg.nll_weight,
        "length_norm": cfg.length_norm,
        "lora_r": cfg.lora_r,
        "lora_alpha": cfg.lora_alpha,
        "use_rslora": cfg.use_rslora,
        "visual_frozen": cfg.visual_frozen,
        "chunk_size": cfg.chunk_size,
        "sequential_detached_pair": cfg.sequential_detached_pair,
        "optimizer": cfg.optimizer,
        "max_seq_len": cfg.max_seq_len,
        "diagnostic_only_pools": list(cfg.diagnostic_only_pools),
        "quarter_epoch_checkpoints": [slot for slot, _ in quarter_epoch_schedule(total_steps)],
        "gamma_sweep_grid": list(GAMMA_SWEEP_GRID),
        "manifest_train_pairs": manifest["train_pairs"],
        "manifest_valid_pairs": manifest["valid_pairs"],
        "samples_verified": checked,
    }
    print(json.dumps(report, indent=2))
    return report


def run_check_data(cfg: Design27BDivpoConfig, manifest: dict[str, Any]) -> dict[str, Any]:
    """CPU qualification of SFT + DivPO splits:
      - Schema & manifest SHA-256 verification
      - >= 25 distinct encoded pairs per enforced pool
      - 100% VLM image path + PIL decode check
      - 0 zero-supervised-token rows + labels[248056] == -100
      - 0 positive ref_lp cache values (if cache provided or present)
    """
    from PIL import Image

    processor = load_qwen38_processor(resolve_local_processor_dir(cfg.model_dir))
    diag_set = set(cfg.diagnostic_only_pools)

    # 1. Qualify SFT validation (and train if manifest present) for per-bucket non-regression readiness
    if not (cfg.sft_train_file.is_file() and cfg.sft_valid_file.is_file() and cfg.sft_manifest_file.is_file()):
        raise FileNotFoundError("Missing SFT train, valid, or SFT_MERGE_MANIFEST.json for DivPO --check-data")
    sft_manifest = json.loads(cfg.sft_manifest_file.read_text(encoding="utf-8"))
    if sha256_file(cfg.sft_train_file) != sft_manifest.get("train_sha256"):
        raise ValueError("SFT train.jsonl SHA-256 mismatch in DivPO --check-data")
    if sha256_file(cfg.sft_valid_file) != sft_manifest.get("valid_sha256"):
        raise ValueError("SFT valid.jsonl SHA-256 mismatch in DivPO --check-data")

    decoded_images = 0
    zero_supervised_rows = 0
    visual_tokens_masked = 0

    sft_valid_rows = [json.loads(l) for l in cfg.sft_valid_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    sft_bucket_counts: Counter[str] = Counter()
    sft_valid_ids: set[str] = set()
    for row in sft_valid_rows:
        rid = row.get("id")
        if not isinstance(rid, str) or not rid.strip() or rid in sft_valid_ids:
            raise ValueError(f"Invalid or duplicate SFT valid id: {rid!r}")
        sft_valid_ids.add(rid)
        sft_bucket_counts[bucket_of_sft_row(row)] += 1
        _, img_paths = validate_multimodal_row(row, image_root=cfg.image_root)
        for p in img_paths:
            with Image.open(p) as im:
                im.load()
            decoded_images += 1
        enc = encode_sft_example(processor, row, max_seq_len=16384, image_root=cfg.image_root)
        if enc["supervised_token_count"] <= 0:
            zero_supervised_rows += 1
        for tid, lab in zip(enc["input_ids"], enc["labels"]):
            if tid == IMAGE_TOKEN_ID:
                if lab != -100:
                    raise ValueError(f"Visual token leaked into SFT valid loss on {rid}")
                visual_tokens_masked += 1
    if set(sft_bucket_counts.keys()) != set(SFT_EVAL_BUCKETS):
        raise ValueError(f"SFT valid missing required buckets: {sorted(set(SFT_EVAL_BUCKETS) - set(sft_bucket_counts.keys()))}")

    # 2. Qualify DivPO train & valid splits
    split_ids: dict[str, set[str]] = {}
    split_comp_digests: dict[str, set[str]] = {"train": set(), "valid": set()}
    pool_distinct: dict[str, dict[str, set[str]]] = {"train": {}, "valid": {}}
    split_counts: dict[str, int] = {}

    for split_name, path in (("train", cfg.train_file), ("valid", cfg.valid_file)):
        pairs = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
        if not pairs:
            raise ValueError(f"Empty DivPO {split_name} split: {path}")
        assert_no_unisolated_diagnostic_pools(
            pairs,
            split_name=split_name,
            diagnostic_only_pools=diag_set,
        )
        ids: set[str] = set()
        for pair in pairs:
            pid = pair.get("id")
            if not isinstance(pid, str) or not pid.strip() or pid in ids:
                raise ValueError(f"Invalid or duplicate DivPO {split_name} id: {pid!r}")
            ids.add(pid)
            pool = pool_of_pair(pair)
            c_row, r_row = _pair_to_sft_rows(pair)
            _, c_imgs = validate_multimodal_row(c_row, image_root=cfg.image_root)
            _, r_imgs = validate_multimodal_row(r_row, image_root=cfg.image_root)
            for p in c_imgs + r_imgs:
                with Image.open(p) as im:
                    im.load()
                decoded_images += 1
            c_enc = encode_sft_example(processor, c_row, max_seq_len=cfg.max_seq_len, image_root=cfg.image_root)
            r_enc = encode_sft_example(processor, r_row, max_seq_len=cfg.max_seq_len, image_root=cfg.image_root)
            for side, enc in (("chosen", c_enc), ("rejected", r_enc)):
                if enc["supervised_token_count"] <= 0:
                    zero_supervised_rows += 1
                for tid, lab in zip(enc["input_ids"], enc["labels"]):
                    if tid == IMAGE_TOKEN_ID:
                        if lab != -100:
                            raise ValueError(f"Visual token leaked into DivPO {split_name} {side} loss on {pid}")
                        visual_tokens_masked += 1
            cdig = _encoded_pair_digest(c_enc, r_enc)
            split_comp_digests[split_name].add(cdig)
            pool_distinct[split_name].setdefault(pool, set()).add(cdig)
        split_ids[split_name] = ids
        split_counts[split_name] = len(pairs)

    overlap = split_ids["train"].intersection(split_ids["valid"])
    if overlap:
        raise ValueError(f"DivPO train/valid ID overlap ({len(overlap)}): {sorted(overlap)[:5]}")
    comp_overlap = split_comp_digests["train"].intersection(split_comp_digests["valid"])
    if comp_overlap:
        raise ValueError(f"DivPO train/valid encoded comparison overlap ({len(comp_overlap)})")
    if zero_supervised_rows != 0:
        raise ValueError(f"Found {zero_supervised_rows} zero-supervised-token rows")

    # Enforce >= 25 distinct encoded pairs per enforced pool in both splits
    enforced_pool_report: dict[str, dict[str, int]] = {}
    for split_name in ("train", "valid"):
        enforced = {p: len(digests) for p, digests in sorted(pool_distinct[split_name].items()) if p not in diag_set}
        if not enforced:
            raise ValueError(f"diagnostic_only_pools excluded every pool in DivPO {split_name}")
        for p, n_dist in enforced.items():
            if n_dist < MIN_ENFORCED_POOL_PAIRS:
                raise ValueError(
                    f"Enforced DivPO {split_name} pool {p!r} has only {n_dist} distinct encoded pairs (minimum {MIN_ENFORCED_POOL_PAIRS})"
                )
        enforced_pool_report[split_name] = enforced

    # 3. Validate ref_lp cache (if explicitly supplied or present in out_dir)
    ref_cache_status: dict[str, Any] = {"checked_pairs": 0, "positive_values": 0, "source": None}
    cache_path = cfg.ref_lp_cache_file or (cfg.out_dir / "divpo_ref_lp_cache.json")
    if cfg.ref_lp_cache_file is not None and not cfg.ref_lp_cache_file.is_file():
        raise FileNotFoundError(f"Specified --ref-lp-cache does not exist: {cfg.ref_lp_cache_file}")
    if cache_path.is_file():
        res = validate_ref_lp_cache(json.loads(cache_path.read_text(encoding="utf-8")))
        ref_cache_status = {**res, "source": str(cache_path)}

    report = {
        "mode": "divpo_check_data_cpu",
        "status": "PASSED",
        "cu_spent": 0.0,
        "sft_valid_rows": len(sft_valid_rows),
        "sft_valid_buckets": dict(sorted(sft_bucket_counts.items())),
        "divpo_train_pairs": split_counts["train"],
        "divpo_valid_pairs": split_counts["valid"],
        "manifest_train_pairs": manifest.get("train_pairs"),
        "manifest_valid_pairs": manifest.get("valid_pairs"),
        "enforced_pool_distinct_pairs": enforced_pool_report,
        "diagnostic_only_pools": list(cfg.diagnostic_only_pools),
        "vlm_images_decoded": decoded_images,
        "visual_tokens_masked_248056": visual_tokens_masked,
        "zero_supervised_rows": zero_supervised_rows,
        "comparison_overlap": 0,
        "ref_lp_cache": ref_cache_status,
    }
    print(json.dumps(report, indent=2))
    return report


def _load_divpo_cuda_model(cfg: Design27BDivpoConfig) -> tuple[Any, Any, dict[str, int]]:
    import torch
    from peft import PeftModel
    from transformers import AutoModelForImageTextToText, AutoProcessor

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU required for DivPO training / preflight")
    if not (cfg.sft_adapter_dir and cfg.sft_adapter_dir.is_dir()):
        raise FileNotFoundError("Missing --sft-adapter-dir for Stage 2 DivPO")
    assert_adapter_config_invariants(cfg.sft_adapter_dir)

    torch.manual_seed(cfg.seed)
    processor = AutoProcessor.from_pretrained(cfg.model_id, revision=cfg.base_revision)
    base_model = AutoModelForImageTextToText.from_pretrained(
        cfg.model_id, revision=cfg.base_revision, torch_dtype=torch.bfloat16, device_map="auto"
    )
    base_model.config.use_cache = False
    base_model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    for p in base_model.parameters():
        p.requires_grad = False

    model = PeftModel.from_pretrained(base_model, str(cfg.sft_adapter_dir), is_trainable=True)
    audit = assert_vision_frozen_and_lora_clean(model)
    return processor, model, audit


def _forward_last_hidden(model: Any, fwd_kwargs: dict[str, Any]) -> Any:
    """Run the multimodal backbone without materializing full lm_head logits or all 64 intermediate hidden_states."""
    base = model.get_base_model() if hasattr(model, "get_base_model") else model
    backbone = getattr(base, "model", None)
    if backbone is not None and callable(backbone):
        out = backbone(**fwd_kwargs)
        if hasattr(out, "last_hidden_state") and out.last_hidden_state is not None:
            return out.last_hidden_state
    out = model(**fwd_kwargs, output_hidden_states=True)
    return out.hidden_states[-1]


def run_preflight_only(cfg: Design27BDivpoConfig, manifest: dict[str, Any]) -> dict[str, Any]:
    """2-step CUDA VRAM <= 76 GiB + visual_frozen=True + finite loss/grad probe emitting preflight.json."""
    import torch
    from bitsandbytes.optim import PagedAdamW8bit

    processor, model, audit = _load_divpo_cuda_model(cfg)
    pairs = [json.loads(l) for l in cfg.train_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    probe_pairs = ([p for p in pairs if not p.get("is_multimodal")][:1] + [p for p in pairs if p.get("is_multimodal")][:1])
    if len(probe_pairs) < 2:
        probe_pairs = pairs[:2]
    if len(probe_pairs) < 2:
        raise ValueError("Need at least 2 DivPO pairs for 2-step CUDA preflight")

    device = next(model.parameters()).device

    def _fwd_logp(enc: dict[str, Any], require_grad: bool) -> Any:
        input_ids = torch.tensor([enc["input_ids"]], dtype=torch.long, device=device)
        attention_mask = torch.tensor([enc["attention_mask"]], dtype=torch.long, device=device)
        labels = torch.tensor([enc["labels"]], dtype=torch.long, device=device)
        kw: dict[str, Any] = {"input_ids": input_ids, "attention_mask": attention_mask}
        if enc["pixel_values"] is not None:
            kw["pixel_values"] = torch.tensor(enc["pixel_values"], dtype=torch.bfloat16, device=device)
            kw["image_grid_thw"] = torch.tensor(enc["image_grid_thw"], dtype=torch.long, device=device)
            if enc.get("mm_token_type_ids") is not None:
                mm_tt = torch.tensor(enc["mm_token_type_ids"], dtype=torch.long, device=device)
                kw["mm_token_type_ids"] = mm_tt.unsqueeze(0) if mm_tt.ndim == 1 else mm_tt
        ctx = torch.enable_grad() if require_grad else torch.no_grad()
        with ctx:
            hidden = _forward_last_hidden(model, kw)
            return chunked_sequence_logp(hidden, model.get_output_embeddings(), labels, cfg.chunk_size, cfg.length_norm)

    opt = PagedAdamW8bit([p for p in model.parameters() if p.requires_grad], lr=cfg.lr, weight_decay=0.01)
    torch.cuda.reset_peak_memory_stats(device)
    step_receipts: list[dict[str, Any]] = []

    for step_idx, pair in enumerate(probe_pairs[:2], start=1):
        c_row, r_row = _pair_to_sft_rows(pair)
        c_enc = encode_sft_example(processor, c_row, cfg.max_seq_len, cfg.image_root)
        r_enc = encode_sft_example(processor, r_row, cfg.max_seq_len, cfg.image_root)
        model.eval()
        with torch.no_grad():
            ref_c = float(_fwd_logp(c_enc, False).item())
            ref_r = float(_fwd_logp(r_enc, False).item())
        validate_ref_lp_cache({pair["id"]: [ref_c, ref_r]})

        model.train()
        opt.zero_grad(set_to_none=True)
        margin = 0.0
        sig = 0.5
        w_chosen = -(cfg.beta * sig + cfg.nll_weight)
        w_rejected = cfg.beta * sig

        lp_c = _fwd_logp(c_enc, True)
        (w_chosen * lp_c).backward()
        lp_c_val = float(lp_c.item())
        del lp_c

        lp_r = _fwd_logp(r_enc, True)
        (w_rejected * lp_r).backward()
        lp_r_val = float(lp_r.item())
        del lp_r

        loss_proxy = -math.log(1.0 / (1.0 + math.exp(-cfg.beta * margin))) - cfg.nll_weight * lp_c_val
        if not math.isfinite(loss_proxy):
            raise RuntimeError(f"Non-finite DivPO preflight loss at step {step_idx}: {loss_proxy}")
        grad_norm = float(torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad], 1.0).item())
        if not math.isfinite(grad_norm) or grad_norm <= 0.0:
            raise RuntimeError(f"Invalid DivPO preflight grad_norm at step {step_idx}: {grad_norm}")
        opt.step()
        opt.zero_grad(set_to_none=True)
        step_receipts.append({
            "step": step_idx,
            "pair_id": pair["id"],
            "is_multimodal": bool(pair.get("is_multimodal")),
            "ref_c": round(ref_c, 6),
            "ref_r": round(ref_r, 6),
            "lp_c": round(lp_c_val, 6),
            "lp_r": round(lp_r_val, 6),
            "loss": round(loss_proxy, 6),
            "grad_norm": round(grad_norm, 6),
        })

    peak_bytes = max(int(torch.cuda.max_memory_allocated(device)), int(torch.cuda.max_memory_reserved(device)))
    peak_gib = assert_peak_vram_within_ceiling(peak_bytes, MAX_PREFLIGHT_VRAM_GIB)
    post_audit = assert_vision_frozen_and_lora_clean(model)
    total_steps = max(1, math.ceil(len(pairs) / cfg.grad_accum))

    receipt = {
        "schema": "forge-design-27b-divpo-preflight-v1",
        "status": "PASSED",
        "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "model_id": cfg.model_id,
        "base_revision": cfg.base_revision,
        "lr": cfg.lr,
        "min_lr": cfg.min_lr,
        "final_step_lr": divpo_cosine_lr(total_steps - 1, total_steps, cfg.lr, cfg.min_lr),
        "beta": cfg.beta,
        "nll_weight": cfg.nll_weight,
        "length_norm": cfg.length_norm,
        "visual_frozen": True,
        "vision_audit_pre": audit,
        "vision_audit_post": post_audit,
        "peak_vram_bytes": peak_bytes,
        "peak_vram_gib": peak_gib,
        "vram_ceiling_gib": MAX_PREFLIGHT_VRAM_GIB,
        "steps": step_receipts,
        "manifest_train_pairs": manifest.get("train_pairs"),
    }
    cfg.out_dir.mkdir(parents=True, exist_ok=True)
    atomic_write_json(cfg.out_dir / "preflight.json", receipt)
    print(json.dumps(receipt, indent=2))
    return receipt


def run_gpu_divpo(cfg: Design27BDivpoConfig, manifest: dict[str, Any]) -> None:
    import torch
    from bitsandbytes.optim import PagedAdamW8bit

    processor, model, _ = _load_divpo_cuda_model(cfg)
    cfg.out_dir.mkdir(parents=True, exist_ok=True)

    # Preserve canonical SFT anchor with SHA-256 manifest before any DivPO weight update
    assert cfg.sft_adapter_dir is not None
    anchor_dir = cfg.out_dir / "sft_anchor"
    anchor_manifest = preserve_canonical_sft_anchor(
        cfg.sft_adapter_dir,
        anchor_dir,
        extra={"source_sft_adapter_dir": str(cfg.sft_adapter_dir.resolve())},
    )
    verify_sft_anchor_manifest(anchor_dir)

    raw_pairs = [json.loads(l) for l in cfg.train_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    pairs = stratified_multimodal_interleave(raw_pairs, seed=cfg.seed, is_multimodal_fn=lambda p: bool(p.get("is_multimodal")))
    valid_pairs = [json.loads(l) for l in cfg.valid_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert_no_unisolated_diagnostic_pools(pairs, split_name="train", diagnostic_only_pools=cfg.diagnostic_only_pools)
    assert_no_unisolated_diagnostic_pools(valid_pairs, split_name="valid", diagnostic_only_pools=cfg.diagnostic_only_pools)
    sft_valid_rows = [json.loads(l) for l in cfg.sft_valid_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    device = next(model.parameters()).device

    def _fwd_logp(enc: dict[str, Any], require_grad: bool) -> Any:
        input_ids = torch.tensor([enc["input_ids"]], dtype=torch.long, device=device)
        attention_mask = torch.tensor([enc["attention_mask"]], dtype=torch.long, device=device)
        labels = torch.tensor([enc["labels"]], dtype=torch.long, device=device)
        kw: dict[str, Any] = {"input_ids": input_ids, "attention_mask": attention_mask}
        if enc["pixel_values"] is not None:
            kw["pixel_values"] = torch.tensor(enc["pixel_values"], dtype=torch.bfloat16, device=device)
            kw["image_grid_thw"] = torch.tensor(enc["image_grid_thw"], dtype=torch.long, device=device)
            if enc.get("mm_token_type_ids") is not None:
                mm_tt = torch.tensor(enc["mm_token_type_ids"], dtype=torch.long, device=device)
                kw["mm_token_type_ids"] = mm_tt.unsqueeze(0) if mm_tt.ndim == 1 else mm_tt
        ctx = torch.enable_grad() if require_grad else torch.no_grad()
        with ctx:
            hidden = _forward_last_hidden(model, kw)
            return chunked_sequence_logp(hidden, model.get_output_embeddings(), labels, cfg.chunk_size, cfg.length_norm)

    def _sft_row_loss(row: dict[str, Any]) -> tuple[float, int]:
        enc = encode_sft_example(processor, row, max_seq_len=16384, image_root=cfg.image_root)
        input_ids = torch.tensor([enc["input_ids"]], dtype=torch.long, device=device)
        attention_mask = torch.tensor([enc["attention_mask"]], dtype=torch.long, device=device)
        labels = torch.tensor([enc["labels"]], dtype=torch.long, device=device)
        kw: dict[str, Any] = {"input_ids": input_ids, "attention_mask": attention_mask}
        if enc["pixel_values"] is not None:
            kw["pixel_values"] = torch.tensor(enc["pixel_values"], dtype=torch.bfloat16, device=device)
            kw["image_grid_thw"] = torch.tensor(enc["image_grid_thw"], dtype=torch.long, device=device)
            if enc.get("mm_token_type_ids") is not None:
                mm_tt = torch.tensor(enc["mm_token_type_ids"], dtype=torch.long, device=device)
                kw["mm_token_type_ids"] = mm_tt.unsqueeze(0) if mm_tt.ndim == 1 else mm_tt
        with torch.no_grad():
            hidden = _forward_last_hidden(model, kw)
            loss = chunked_lm_head_cross_entropy(hidden, model.get_output_embeddings(), labels, chunk_size=cfg.chunk_size)
        return float(loss.item()), int(enc["supervised_token_count"])

    # Pass 1: Precompute or reuse verified reference logprobs & baseline SFT bucket losses on canonical SFT anchor
    model.eval()
    ref_cache_path = cfg.out_dir / "divpo_ref_lp_cache.json"
    anchor_sft_path = cfg.out_dir / "anchor_sft_buckets.json"
    if cfg.resume and ref_cache_path.is_file() and anchor_sft_path.is_file():
        ref_payload = json.loads(ref_cache_path.read_text(encoding="utf-8"))
        validate_ref_lp_cache(ref_payload)
        ref_cache_train = ref_payload["ref_lp"]
        ref_cache_valid = ref_payload["valid_ref_lp"]
        anchor_sft_buckets = json.loads(anchor_sft_path.read_text(encoding="utf-8"))
        print(f"[DivPO] Reused verified ref_lp cache ({len(ref_cache_train)} train, {len(ref_cache_valid)} valid) on resume.", flush=True)
    else:
        anchor_sft_buckets = eval_sft_buckets(sft_valid_rows, _sft_row_loss)
        atomic_write_json(anchor_sft_path, anchor_sft_buckets)

        ref_cache_train = {}
        for p in pairs:
            c_row, r_row = _pair_to_sft_rows(p)
            c_enc = encode_sft_example(processor, c_row, cfg.max_seq_len, cfg.image_root)
            r_enc = encode_sft_example(processor, r_row, cfg.max_seq_len, cfg.image_root)
            ref_cache_train[p["id"]] = [float(_fwd_logp(c_enc, False).item()), float(_fwd_logp(r_enc, False).item())]

        ref_cache_valid = {}
        for p in valid_pairs:
            c_row, r_row = _pair_to_sft_rows(p)
            c_enc = encode_sft_example(processor, c_row, cfg.max_seq_len, cfg.image_root)
            r_enc = encode_sft_example(processor, r_row, cfg.max_seq_len, cfg.image_root)
            ref_cache_valid[p["id"]] = [float(_fwd_logp(c_enc, False).item()), float(_fwd_logp(r_enc, False).item())]

        ref_payload = {"ref_lp": ref_cache_train, "valid_ref_lp": ref_cache_valid}
        validate_ref_lp_cache(ref_payload)
        atomic_write_json(ref_cache_path, ref_payload)
        print(f"[DivPO] Precomputed {len(ref_cache_train)} train + {len(ref_cache_valid)} valid reference logprob pairs cleanly.", flush=True)

    # Pass 2: Sequential detached-pair DivPO optimization with cosine LR decay + 4-checkpoint quarter-epoch export
    total_steps = max(1, math.ceil(len(pairs) / cfg.grad_accum))
    schedule = quarter_epoch_schedule(total_steps)
    step_to_slots: dict[int, list[str]] = {}
    for slot, target_step in schedule:
        step_to_slots.setdefault(target_step, []).append(slot)

    opt = PagedAdamW8bit([p for p in model.parameters() if p.requires_grad], lr=cfg.lr, weight_decay=0.01)
    state_path = cfg.out_dir / "training_state.json"
    start_step = 0
    exported_checkpoints: dict[str, Any] = {}
    if cfg.resume and state_path.is_file():
        st = json.loads(state_path.read_text(encoding="utf-8"))
        start_step = int(st.get("completed_steps", 0))
        exported_checkpoints = dict(st.get("exported_checkpoints") or {})
        ckpt_state = cfg.out_dir / "latest_resume_state.pt"
        if ckpt_state.is_file():
            saved = torch.load(ckpt_state, map_location="cpu")
            model.load_state_dict(saved["adapter_state"], strict=False)
            opt.load_state_dict(saved["optimizer_state"])
            print(f"[DivPO] Resumed from step {start_step}/{total_steps}", flush=True)

    model.train()
    opt.zero_grad()
    step = start_step
    skip_pairs = start_step * cfg.grad_accum

    for idx, pair in enumerate(pairs):
        if idx < skip_pairs:
            continue
        ref_c, ref_r = ref_cache_train[pair["id"]]
        c_row, r_row = _pair_to_sft_rows(pair)
        c_enc = encode_sft_example(processor, c_row, cfg.max_seq_len, cfg.image_root)
        r_enc = encode_sft_example(processor, r_row, cfg.max_seq_len, cfg.image_root)

        with torch.no_grad():
            pol_c_det = float(_fwd_logp(c_enc, False).item())
            pol_r_det = float(_fwd_logp(r_enc, False).item())
        margin = (pol_c_det - ref_c) - (pol_r_det - ref_r)
        sig = 1.0 / (1.0 + math.exp(max(-40.0, min(40.0, cfg.beta * margin))))
        w_chosen = -(cfg.beta * sig + cfg.nll_weight) / float(cfg.grad_accum)
        w_rejected = (cfg.beta * sig) / float(cfg.grad_accum)

        lp_c = _fwd_logp(c_enc, True)
        (w_chosen * lp_c).backward()
        del lp_c

        lp_r = _fwd_logp(r_enc, True)
        (w_rejected * lp_r).backward()
        del lp_r

        if (idx + 1) % cfg.grad_accum == 0 or (idx + 1) == len(pairs):
            cur_lr = divpo_cosine_lr(step, total_steps, cfg.lr, cfg.min_lr)
            for pg in opt.param_groups:
                pg["lr"] = cur_lr
            grad_norm = float(torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad], 1.0).item())
            if not math.isfinite(grad_norm):
                raise RuntimeError(f"Non-finite DivPO grad_norm at step {step + 1}: {grad_norm}")
            opt.step()
            opt.zero_grad()
            step += 1
            if step % 5 == 0 or step in step_to_slots:
                print(f"[DivPO] step {step}/{total_steps} lr={cur_lr:.2e} margin={margin:+.4f} grad_norm={grad_norm:.4f}", flush=True)

            if step in step_to_slots:
                assert_vision_frozen_and_lora_clean(model)
                model.eval()
                cur_sft_buckets = eval_sft_buckets(sft_valid_rows, _sft_row_loss)
                sft_gate = sft_bucket_non_regression_gate(cur_sft_buckets, anchor_sft_buckets, cfg.max_val_regression)

                def _score_valid_pair(vp: dict[str, Any]) -> tuple[float, float]:
                    vc, vr = _pair_to_sft_rows(vp)
                    ve_c = encode_sft_example(processor, vc, cfg.max_seq_len, cfg.image_root)
                    ve_r = encode_sft_example(processor, vr, cfg.max_seq_len, cfg.image_root)
                    return float(_fwd_logp(ve_c, False).item()), float(_fwd_logp(ve_r, False).item())

                pref = preference_summary(
                    valid_pairs,
                    ref_cache_valid,
                    cfg.beta,
                    _score_valid_pair,
                    diagnostic_only_pools=cfg.diagnostic_only_pools,
                )
                for slot in step_to_slots[step]:
                    ckpt_dir = cfg.out_dir / "checkpoints" / slot
                    ckpt_dir.mkdir(parents=True, exist_ok=True)
                    model.save_pretrained(str(ckpt_dir))
                    ckpt_manifest = export_sft_anchor_manifest(
                        ckpt_dir,
                        model_id=cfg.model_id,
                        base_revision=cfg.base_revision,
                        lora_r=cfg.lora_r,
                        lora_alpha=cfg.lora_alpha,
                        extra={"checkpoint_slot": slot, "step": step, "total_steps": total_steps},
                    )
                    exported_checkpoints[slot] = {
                        "path": str(ckpt_dir),
                        "step": step,
                        "lr": cur_lr,
                        "digest_sha256": ckpt_manifest["anchor_digest_sha256"],
                        "preference_summary": pref,
                        "sft_bucket_gate": sft_gate,
                        "passes_all_gates": bool(pref["pool_gate_passed"] and sft_gate["passed"]),
                    }
                torch.save(
                    {
                        "adapter_state": {k: v.detach().cpu() for k, v in model.state_dict().items() if "lora_" in k},
                        "optimizer_state": opt.state_dict(),
                    },
                    cfg.out_dir / "latest_resume_state.pt",
                )
                atomic_write_json(
                    state_path,
                    {"completed_steps": step, "total_steps": total_steps, "exported_checkpoints": exported_checkpoints},
                )
                model.train()

    assert_vision_frozen_and_lora_clean(model)
    model.save_pretrained(str(cfg.out_dir))
    atomic_write_json(
        cfg.out_dir / "QUARTER_EPOCH_MANIFEST.json",
        {
            "schema": "forge-design-27b-divpo-quarter-epoch-v1",
            "sft_anchor_dir": str(anchor_dir),
            "sft_anchor_digest_sha256": anchor_manifest["anchor_digest_sha256"],
            "gamma_sweep_grid": list(GAMMA_SWEEP_GRID),
            "anchor_sft_buckets": anchor_sft_buckets,
            "checkpoints": exported_checkpoints,
        },
    )
    print(f"[DivPO] Saved verified 4-checkpoint quarter-epoch adapters + canonical sft_anchor to {cfg.out_dir}", flush=True)


def parse_args(argv: list[str] | None = None) -> Design27BDivpoConfig:
    ap = argparse.ArgumentParser()
    modes = ap.add_mutually_exclusive_group()
    modes.add_argument("--dry-run", action="store_true")
    modes.add_argument("--check-data", action="store_true", help="CPU qualification of SFT + DivPO splits")
    modes.add_argument("--preflight-only", action="store_true", help="2-step CUDA VRAM <= 76 GiB + vision freeze probe emitting preflight.json")
    ap.add_argument("--model-dir", type=Path, default=Design27BDivpoConfig.model_dir)
    ap.add_argument("--sft-adapter-dir", type=Path, default=None)
    ap.add_argument("--train-file", type=Path, default=Design27BDivpoConfig.train_file)
    ap.add_argument("--valid-file", type=Path, default=Design27BDivpoConfig.valid_file)
    ap.add_argument("--manifest-file", type=Path, default=Design27BDivpoConfig.manifest_file)
    ap.add_argument("--symmetry-file", type=Path, default=Design27BDivpoConfig.symmetry_file)
    ap.add_argument("--sft-train-file", type=Path, default=Design27BDivpoConfig.sft_train_file)
    ap.add_argument("--sft-valid-file", type=Path, default=Design27BDivpoConfig.sft_valid_file)
    ap.add_argument("--sft-manifest-file", type=Path, default=Design27BDivpoConfig.sft_manifest_file)
    ap.add_argument("--image-root", type=Path, default=Design27BDivpoConfig.image_root)
    ap.add_argument("--out-dir", type=Path, default=Design27BDivpoConfig.out_dir)
    ap.add_argument("--ref-lp-cache", type=Path, default=None, help="Optional ref_lp cache JSON to audit in --check-data")
    ap.add_argument("--lr", type=float, default=Design27BDivpoConfig.lr)
    ap.add_argument("--min-lr", type=float, default=Design27BDivpoConfig.min_lr)
    ap.add_argument("--beta", type=float, default=Design27BDivpoConfig.beta)
    ap.add_argument("--nll-weight", type=float, default=Design27BDivpoConfig.nll_weight)
    ap.add_argument("--max-val-regression", type=float, default=Design27BDivpoConfig.max_val_regression)
    ap.add_argument("--no-length-norm", action="store_true", help="Forbidden; triggers fail-closed rc=1")
    ap.add_argument(
        "--diagnostic-only-pools",
        type=str,
        default="/Users/billyribeiro/forge-design-27b/data/release_v3/SHORTCUT_AUDIT.json",
        help="Path to SHORTCUT_AUDIT.json or comma-separated diagnostic-only pool names",
    )
    ap.add_argument("--use-rslora", action="store_true", help="Forbidden; triggers fail-closed rc=1")
    ap.add_argument("--unfreeze-visual", action="store_true", help="Forbidden; triggers fail-closed rc=1")
    ap.add_argument("--resume", action="store_true", help="Resume from latest_resume_state.pt + reuse verified ref_lp cache")
    ap.add_argument("--certification-receipt", type=Path, default=Design27BDivpoConfig.certification_receipt)
    a = ap.parse_args(argv)
    diag_pools = load_diagnostic_only_pools(a.diagnostic_only_pools)
    return Design27BDivpoConfig(
        model_dir=a.model_dir,
        sft_adapter_dir=a.sft_adapter_dir,
        train_file=a.train_file,
        valid_file=a.valid_file,
        manifest_file=a.manifest_file,
        symmetry_file=a.symmetry_file,
        sft_train_file=a.sft_train_file,
        sft_valid_file=a.sft_valid_file,
        sft_manifest_file=a.sft_manifest_file,
        image_root=a.image_root,
        out_dir=a.out_dir,
        ref_lp_cache_file=a.ref_lp_cache,
        lr=a.lr,
        min_lr=a.min_lr,
        beta=a.beta,
        nll_weight=a.nll_weight,
        max_val_regression=a.max_val_regression,
        length_norm=not a.no_length_norm,
        diagnostic_only_pools=diag_pools,
        use_rslora=a.use_rslora,
        visual_frozen=not a.unfreeze_visual,
        dry_run=a.dry_run,
        check_data=a.check_data,
        preflight_only=a.preflight_only,
        resume=a.resume,
        certification_receipt=a.certification_receipt,
    )


def main(argv: list[str] | None = None) -> int:
    try:
        cfg = parse_args(argv)
        manifest = cfg.validate()
        if cfg.dry_run:
            run_dry_run(cfg, manifest)
        elif cfg.check_data:
            run_check_data(cfg, manifest)
        elif cfg.preflight_only:
            run_preflight_only(cfg, manifest)
        else:
            require_wave10_certification(cfg.certification_receipt, "divpo", cfg.train_file, cfg.valid_file)
            run_gpu_divpo(cfg, manifest)
        return 0
    except Exception as exc:
        print(f"[DivPO FAIL-CLOSED] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
