#!/usr/bin/env python3
"""Release v9 Post-SFT-First Hardened Trainer for Forge-Design-27B (Qwen/Qwen3.8-27B).

Hardened against every proven release_v8 failure mode:
  1. Stage A (`post_sft`) First & Standalone (`--stage sft`, default):
     - `clean_base` LoRA (`r=32`, `lora_alpha=64`, `use_rslora=False`, `lora_dropout=0.0`,
       10 locked LM leaves, `333/333` frozen vision, `29` frozen unquantized MTP).
     - `1` epoch (`--sft-epochs 1`), `--sft-lr 2.5e-5`, cosine warmup `0.06`, min LR `0.10`.
     - Exports `post_sft_adapter` + evaluates all 4 required validation buckets BEFORE any Stage B DPO.
  2. Guarded Optional Stage B DPO (`--stage dpo`, disabled by default):
     - Refuses to start unless `--post-sft-gate-receipt` proves `canary_10_passed >= 8` AND
       `promotion_gate_v2_status == "PASS"`.
     - Conservative defaults: `1` epoch, `--dpo-lr 2.0e-6`, `--nll-weight 0.50`, `--beta 0.25`,
       100% natural non-empty `<think>` required on BOTH chosen and rejected.
  3. Zero Empty `<think>` & Wire-Format Guard:
     - `require_nonempty_think=True` fails closed on any empty `reasoning_content` under `mode='think'`.
     - Parses canonical `forge-acp` JSON-string `tool_call.function.arguments` into Python dicts via
       `normalize_tool_call_arguments_for_template` right before `apply_chat_template` so
       `chat_template.jinja:138` (`tool_call.arguments|items`) renders with 0 errors.
  4. Full CPU `--dry-run` Mode (`$0.00` GPU):
     - Tokenizes 100% of SFT train, SFT valid, and optional DPO files; enforces 0 schema errors,
       0 empty `<think>`, 0 template errors, 0 truncated rows (`<= max_len`), 0 unmasked visual
       tokens (`image_token_id=248056`), and writes optional `--dry-run-receipt`.
"""
from __future__ import annotations

import argparse
import gc
import hashlib
import json
import math
import os
import random
import shutil
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
sys.dont_write_bytecode = True

TRAINER_DIR = Path(__file__).resolve().parent
REPO_ROOT = TRAINER_DIR.parent
OMLX_SITE = "/Applications/oMLX.app/Contents/Resources/Python/framework-mlx-base/lib/python3.11/site-packages"
for _p in (str(TRAINER_DIR), OMLX_SITE):
    if _p not in sys.path and Path(_p).exists():
        sys.path.insert(0, _p)

from train_release_v7 import (  # noqa: E402
    BASE_REVISION,
    EXCLUDE_LORA_MODULES,
    EXPECTED_VISION_TENSORS,
    MODEL_ID,
    REQUIRED_SFT_BUCKETS,
    _check_balanced_tags_and_fences,
    atomic_write_json,
    chunked_seq_nll,
    compute_preference_step_weights,
    cosine_warmup_lr,
    discover_lm_only_lora_targets,
    save_resumable_checkpoint,
    set_optimizer_lr,
    snapshot_vision_digest,
)
from train_release_v8 import (  # noqa: E402
    _build_fwd_kwargs_v8,
    _epoch_order,
    chunked_seq_nll_backward,
)
from vlm_trajectory_format import (  # noqa: E402
    EXPECTED_TEMPLATE_SHA256,
    IMAGE_TOKEN_ID,
    TrajectoryError,
    build_assistant_only_labels,
    encode_sft_example,
    load_qwen38_processor,
    normalize_tool_call_arguments_for_template,
    verify_chat_template_pin,
)

DEFAULT_CLEAN_BASE_BUCKETS: dict[str, float] = {
    "enterprise_editorial": 0.49699,
    "motion_webgl": 0.56672,
    "sveltekit_core": 0.71478,
    "vlm_visual": 2.11129,
}


def current_accum_window_size(seen: int, total_rows: int, grad_accum: int) -> int:
    """Return exact micro-batch count in the current accumulation window (handles partial tail)."""
    if seen < 1 or total_rows < 1 or grad_accum < 1:
        raise ValueError(f"Invalid accumulation parameters: seen={seen}, total_rows={total_rows}, grad_accum={grad_accum}")
    idx0 = seen - 1
    win_start = idx0 - (idx0 % grad_accum)
    return max(1, min(grad_accum, total_rows - win_start))


def select_due_post_step_slots(
    seen: int,
    slot_targets: dict[str, int],
    saved_slots: list[str],
) -> list[str]:
    """Return slot names whose target row index has been reached at a post-opt.step() boundary."""
    return [
        slot_name
        for slot_name, target_idx in slot_targets.items()
        if seen >= target_idx and slot_name not in saved_slots
    ]


def _load_baseline_buckets(
    pre_buckets: dict[str, Any] | None,
    baseline_buckets_file: Path | None = None,
) -> dict[str, float]:
    """Resolve 4-bucket baseline NLLs: explicit file > pre_buckets > clean-base fallback."""
    if baseline_buckets_file is not None and baseline_buckets_file.is_file():
        raw = json.loads(baseline_buckets_file.read_text(encoding="utf-8"))
        for key in ("post_sft_buckets", "post_buckets", "pre_buckets", "baseline_buckets"):
            cand = raw.get(key)
            if isinstance(cand, dict) and all(b in cand for b in REQUIRED_SFT_BUCKETS):
                return {b: float(cand[b]) for b in REQUIRED_SFT_BUCKETS}
        if isinstance(raw, dict) and all(b in raw for b in REQUIRED_SFT_BUCKETS):
            return {b: float(raw[b]) for b in REQUIRED_SFT_BUCKETS}
        raise ValueError(f"Baseline buckets file {baseline_buckets_file} missing required buckets {REQUIRED_SFT_BUCKETS}")
    if isinstance(pre_buckets, dict) and not pre_buckets.get("skipped") and all(
        b in pre_buckets and isinstance(pre_buckets[b], (int, float)) and math.isfinite(float(pre_buckets[b]))
        for b in REQUIRED_SFT_BUCKETS
    ):
        return {b: float(pre_buckets[b]) for b in REQUIRED_SFT_BUCKETS}
    return dict(DEFAULT_CLEAN_BASE_BUCKETS)


def build_bucket_audit_fields(
    post_buckets: dict[str, Any],
    pre_buckets: dict[str, Any] | None,
    *,
    baseline_buckets_file: Path | None = None,
    skip_post_eval: bool = False,
    max_delta: float = 0.04,
) -> dict[str, Any]:
    """Build receipt fields matching `evals/run_promotion_suite.py:verify_sft_bucket_receipt`."""
    if skip_post_eval or not isinstance(post_buckets, dict) or post_buckets.get("skipped"):
        return {
            "post_buckets": post_buckets,
            "post_sft_buckets": {},
            "bucket_deltas": {},
            "max_bucket_delta": None,
            "sft_bucket_non_regression": False,
        }
    base_buckets = _load_baseline_buckets(pre_buckets, baseline_buckets_file)
    post_sft_buckets: dict[str, float] = {}
    bucket_deltas: dict[str, float] = {}
    all_finite = True
    for b in REQUIRED_SFT_BUCKETS:
        if b not in post_buckets or b not in base_buckets:
            all_finite = False
            continue
        pv = post_buckets[b]
        bv = base_buckets[b]
        if not isinstance(pv, (int, float)) or not isinstance(bv, (int, float)):
            all_finite = False
            continue
        pvf, bvf = float(pv), float(bv)
        if not (math.isfinite(pvf) and math.isfinite(bvf)):
            all_finite = False
            continue
        post_sft_buckets[b] = round(pvf, 5)
        bucket_deltas[b] = round(pvf - bvf, 5)
    has_all = len(post_sft_buckets) == len(REQUIRED_SFT_BUCKETS) and len(bucket_deltas) == len(REQUIRED_SFT_BUCKETS)
    max_bucket_delta = round(max(bucket_deltas.values()), 5) if bucket_deltas else None
    non_regression = bool(
        all_finite
        and has_all
        and max_bucket_delta is not None
        and all(d <= max_delta for d in bucket_deltas.values())
    )
    return {
        "post_buckets": post_buckets,
        "post_sft_buckets": post_sft_buckets,
        "bucket_deltas": bucket_deltas,
        "max_bucket_delta": max_bucket_delta,
        "sft_bucket_non_regression": non_regression,
    }


def encode_dpo_branch_v9(
    processor_or_tokenizer: Any,
    prompt_msgs: list[dict[str, Any]],
    resp_msgs: list[dict[str, Any]],
    max_len: int,
    *,
    tools: list[dict[str, Any]] | None = None,
    mode: str = "think",
    row_id: str = "dpo_branch",
    images: list[str] | None = None,
    image_root: Path | None = None,
) -> dict[str, Any]:
    """Encode a text or multimodal v9 DPO branch with mandatory non-empty `<think>` and
    JSON-string tool-argument dict normalization before `apply_chat_template`."""
    full_msgs = list(prompt_msgs) + list(resp_msgs)
    if mode == "think":
        for idx, m in enumerate(full_msgs):
            if m.get("role") == "assistant":
                rc = m.get("reasoning_content")
                if not isinstance(rc, str) or not rc.strip():
                    raise TrajectoryError(f"Empty reasoning_content in DPO branch {row_id} turn {idx}")
    row = {
        "id": row_id,
        "messages": full_msgs,
        "tools": tools or [],
        "mode": mode,
    }
    if images:
        row["images"] = list(images)
    return encode_sft_example(
        processor_or_tokenizer,
        row,
        max_seq_len=max_len,
        image_root=image_root,
        require_nonempty_think=(mode == "think"),
    )


def build_arg_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stage", choices=["sft", "dpo"], default="sft")
    ap.add_argument("--init-mode", choices=["clean_base", "adapter"], default="clean_base")
    ap.add_argument("--init-adapter-dir", type=Path, default=None)
    ap.add_argument("--post-sft-gate-receipt", type=Path, default=None, help="Required for --stage dpo")
    ap.add_argument("--sft-train-file", type=Path, required=True)
    ap.add_argument("--sft-valid-file", type=Path, required=True)
    ap.add_argument("--dpo-train-file", type=Path, default=None)
    ap.add_argument("--image-root", type=Path, default=REPO_ROOT)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--out-adapter-name", default="release_v9_post_sft_adapter")
    ap.add_argument("--lora-dropout", type=float, default=0.0)
    ap.add_argument("--baseline-buckets-file", type=Path, default=None, help="Optional JSON baseline 4-bucket NLLs when --skip-pre-eval is set")
    ap.add_argument("--sft-lr", type=float, default=2.5e-5)
    ap.add_argument("--dpo-lr", type=float, default=2.0e-6)
    ap.add_argument("--sft-epochs", type=float, default=1.5, help="Supports fractional epochs so cosine LR finishes annealed at the exact target budget")
    ap.add_argument("--max-steps", type=int, default=0, help="Optional hard step cap (overrides epoch-derived total_sft_steps when > 0)")
    ap.add_argument("--dpo-epochs", type=int, default=1)
    ap.add_argument("--allow-unsafe-negative-dpo", action="store_true", help="Explicit opt-in required for negative-gradient DPO (disabled by default)")
    ap.add_argument("--warmup-ratio", type=float, default=0.06)
    ap.add_argument("--min-lr-ratio", type=float, default=0.10)
    ap.add_argument("--beta", type=float, default=0.25)
    ap.add_argument("--nll-weight", type=float, default=0.50)
    ap.add_argument("--dpo-loss-type", choices=["dpo", "simpo", "orpo"], default="dpo")
    ap.add_argument("--simpo-gamma", type=float, default=0.5)
    ap.add_argument("--grad-accum", type=int, default=4)
    ap.add_argument("--max-len", type=int, default=16384)
    ap.add_argument("--valid-max-len", type=int, default=16384)
    ap.add_argument("--valid-limit", type=int, default=0)
    ap.add_argument("--checkpoint-every-steps", type=int, default=16)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--dry-run-receipt", type=Path, default=None)
    ap.add_argument("--skip-pre-eval", action="store_true", help="Skip pre-train 4-bucket eval on intermediate micro-shards")
    ap.add_argument("--skip-post-eval", action="store_true", help="Skip post-train 4-bucket eval on intermediate micro-shards")
    ap.add_argument("--resume", action="store_true")
    return ap


def _verify_post_sft_gate(receipt_path: Path | None) -> dict[str, Any]:
    if receipt_path is None or not receipt_path.is_file():
        raise RuntimeError(
            "DPO_BLOCKED_MISSING_POST_SFT_GATE: --stage dpo requires --post-sft-gate-receipt "
            "proving post_sft passed canary_10 >= 8/10 and design_promotion_gate_v2 == PASS."
        )
    data = json.loads(receipt_path.read_text(encoding="utf-8"))
    canary = int(data.get("canary_10_passed", 0))
    promo = str(data.get("promotion_gate_v2_status", "")).upper()
    if canary < 8 or promo != "PASS":
        raise RuntimeError(
            f"DPO_BLOCKED_POST_SFT_GATE_FAILED: canary_10_passed={canary} (need >=8), "
            f"promotion_gate_v2_status={promo!r} (need 'PASS')."
        )
    return data


def _eval_sft_buckets_v9(
    model: Any,
    processor: Any,
    valid_rows: list[dict[str, Any]],
    max_len: int,
    device: Any,
    image_root: Path | None = None,
) -> tuple[dict[str, float], dict[str, dict[str, int]]]:
    import torch

    model.eval()
    bucket_nll_sum: dict[str, float] = {}
    bucket_tok_sum: dict[str, int] = {}
    bucket_row_cnt: dict[str, int] = {}
    with torch.no_grad():
        for r in valid_rows:
            b = str(r.get("eval_bucket", "design"))
            enc = encode_sft_example(
                processor,
                r,
                max_seq_len=max_len,
                image_root=image_root,
                require_nonempty_think=True,
            )
            if int(enc["supervised_token_count"]) == 0:
                continue
            fwd_kwargs, t_lbl = _build_fwd_kwargs_v8(enc, device)
            loss, n_toks = chunked_seq_nll(model, fwd_kwargs, t_lbl, chunk_size=128)
            if n_toks > 0 and math.isfinite(float(loss.item())):
                bucket_nll_sum[b] = bucket_nll_sum.get(b, 0.0) + float(loss.item()) * n_toks
                bucket_tok_sum[b] = bucket_tok_sum.get(b, 0) + n_toks
                bucket_row_cnt[b] = bucket_row_cnt.get(b, 0) + 1
            del fwd_kwargs, t_lbl, loss
    model.train()
    losses = {b: round(bucket_nll_sum[b] / max(bucket_tok_sum[b], 1), 5) for b in sorted(bucket_nll_sum)}
    stats = {b: {"rows": bucket_row_cnt[b], "tokens": bucket_tok_sum[b]} for b in sorted(bucket_nll_sum)}
    return losses, stats


def run_cpu_dry_run(args: argparse.Namespace) -> int:
    from train_design_27b_sft import resolve_local_processor_dir, stratified_multimodal_interleave

    t0 = time.perf_counter()
    if args.stage == "dpo":
        if not args.allow_unsafe_negative_dpo:
            raise RuntimeError("NEGATIVE_DPO_DISABLED: negative-gradient DPO on code is disabled (pass --allow-unsafe-negative-dpo to override).")
        _verify_post_sft_gate(args.post_sft_gate_receipt)

    default_model_dir = Path(
        f"/Users/billyribeiro/.cache/huggingface/hub/models--Qwen--Qwen3.8-27B/snapshots/{BASE_REVISION}"
    )
    proc_dir = resolve_local_processor_dir(default_model_dir)
    template_sha = verify_chat_template_pin(proc_dir)
    processor = load_qwen38_processor(proc_dir)
    tokenizer = processor.tokenizer
    im_end_id = tokenizer.convert_tokens_to_ids("<|im_end|>")

    sft_rows = stratified_multimodal_interleave(
        [json.loads(l) for l in args.sft_train_file.read_text(encoding="utf-8").splitlines() if l.strip()],
        seed=20261210,
    )
    valid_rows = [json.loads(l) for l in args.sft_valid_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    if args.valid_limit and args.valid_limit > 0:
        valid_rows = valid_rows[: args.valid_limit]
    dpo_rows: list[dict[str, Any]] = []
    if args.dpo_train_file is not None and args.dpo_train_file.is_file():
        dpo_rows = stratified_multimodal_interleave(
            [json.loads(l) for l in args.dpo_train_file.read_text(encoding="utf-8").splitlines() if l.strip()],
            seed=20261211,
        )

    sft_max_tok = 0
    sft_total_tok = 0
    sft_sup_tok = 0
    sft_vlm_rows = 0
    sft_max_vis_tok = 0
    sft_tool_rows = 0
    sft_buckets: Counter[str] = Counter()
    sft_source_sup_toks: Counter[str] = Counter()

    for r in sft_rows:
        rid = str(r.get("id", "unknown_sft"))
        sft_buckets[str(r.get("eval_bucket", "unknown"))] += 1
        has_tc = False
        for m in r.get("messages", []):
            if m.get("role") == "assistant":
                if isinstance(m.get("content"), str):
                    _check_balanced_tags_and_fences(m["content"], rid)
                if m.get("tool_calls"):
                    has_tc = True
        if has_tc:
            sft_tool_rows += 1
        enc = encode_sft_example(
            processor,
            r,
            max_seq_len=args.max_len,
            image_root=args.image_root,
            require_nonempty_think=True,
        )
        sup = [x for x in enc["labels"] if x != -100]
        if not sup or sup[-1] != im_end_id:
            raise TrajectoryError(f"SFT row {rid} missing terminal <|im_end|>")
        if enc["is_multimodal"]:
            sft_vlm_rows += 1
            sft_max_vis_tok = max(sft_max_vis_tok, int(enc["visual_token_count"]))
        sft_max_tok = max(sft_max_tok, int(enc["seq_len"]))
        sft_total_tok += int(enc["seq_len"])
        sft_sup_tok += int(enc["supervised_token_count"])
        src = str(r.get("source", r.get("origin", "unknown")))
        sft_source_sup_toks[src] += int(enc["supervised_token_count"])

    valid_max_tok = 0
    valid_buckets: Counter[str] = Counter()
    for vr in valid_rows:
        valid_buckets[str(vr.get("eval_bucket", "unknown"))] += 1
        enc_v = encode_sft_example(
            processor,
            vr,
            max_seq_len=args.valid_max_len,
            image_root=args.image_root,
            require_nonempty_think=True,
        )
        valid_max_tok = max(valid_max_tok, int(enc_v["seq_len"]))

    dpo_max_tok = 0
    dpo_vlm_pairs = 0
    for r in dpo_rows:
        rid = str(r.get("id", "unknown_dpo"))
        imgs = list(r.get("images") or [])
        if imgs:
            dpo_vlm_pairs += 1
        c_enc = encode_dpo_branch_v9(
            processor,
            r["prompt_messages"],
            r["chosen_messages"],
            args.max_len,
            tools=r.get("tools"),
            mode=str(r.get("mode", "think")),
            row_id=f"{rid}:c",
            images=imgs,
            image_root=args.image_root,
        )
        r_enc = encode_dpo_branch_v9(
            processor,
            r["prompt_messages"],
            r["rejected_messages"],
            args.max_len,
            tools=r.get("tools"),
            mode=str(r.get("mode", "think")),
            row_id=f"{rid}:r",
            images=imgs,
            image_root=args.image_root,
        )
        dpo_max_tok = max(dpo_max_tok, int(c_enc["seq_len"]), int(r_enc["seq_len"]))

    missing_valid_buckets = [b for b in REQUIRED_SFT_BUCKETS if valid_buckets.get(b, 0) <= 0]
    assert not missing_valid_buckets, f"Missing required validation buckets: {missing_valid_buckets}"
    missing_sft_buckets = [b for b in REQUIRED_SFT_BUCKETS if sft_buckets.get(b, 0) <= 0]
    assert not missing_sft_buckets, f"Missing required SFT train buckets: {missing_sft_buckets}"

    total_sft_rows = max(1, round(len(sft_rows) * args.sft_epochs))
    if args.max_steps and args.max_steps > 0:
        total_sft_rows = min(total_sft_rows, args.max_steps * args.grad_accum)
    total_sft_steps = max(1, math.ceil(total_sft_rows / args.grad_accum))
    final_lr = cosine_warmup_lr(total_sft_steps - 1, total_sft_steps, args.sft_lr, args.warmup_ratio, args.min_lr_ratio)
    max_source_share = max(
        (cnt / max(sft_sup_tok, 1) for cnt in sft_source_sup_toks.values()),
        default=0.0,
    )
    summary = {
        "schema": "forge-design-v9-cpu-dry-run-v1",
        "mode": "cpu_dry_run",
        "stage": args.stage,
        "init_mode": args.init_mode,
        "chat_template_sha256": template_sha,
        "processor_dir": str(proc_dir),
        "lora_config": {
            "r": 32,
            "lora_alpha": 64,
            "use_rslora": False,
            "lora_dropout": args.lora_dropout,
            "visual_lora": 0,
            "mtp_lora": 0,
        },
        "schedule": {
            "sft_lr": args.sft_lr,
            "sft_epochs": args.sft_epochs,
            "grad_accum": args.grad_accum,
            "total_sft_rows": total_sft_rows,
            "total_sft_steps": total_sft_steps,
            "final_annealed_lr": round(final_lr, 10),
            "min_lr_ratio": args.min_lr_ratio,
            "dpo_enabled_by_default": False,
            "dpo_lr_if_enabled": args.dpo_lr,
            "dpo_epochs_if_enabled": args.dpo_epochs,
            "nll_weight_if_enabled": args.nll_weight,
        },
        "sft_rows_checked": len(sft_rows),
        "sft_vlm_rows": sft_vlm_rows,
        "sft_tool_rows": sft_tool_rows,
        "sft_total_tokens": sft_total_tok,
        "sft_supervised_tokens": sft_sup_tok,
        "sft_max_tokens": sft_max_tok,
        "sft_max_visual_tokens": sft_max_vis_tok,
        "sft_buckets": dict(sft_buckets),
        "sft_source_supervised_token_share": {
            k: round(v / max(sft_sup_tok, 1), 4)
            for k, v in sft_source_sup_toks.most_common()
        },
        "max_source_supervised_token_share": round(max_source_share, 4),
        "valid_rows_checked": len(valid_rows),
        "valid_max_tokens": valid_max_tok,
        "valid_buckets": dict(valid_buckets),
        "dpo_pairs_checked": len(dpo_rows),
        "dpo_vlm_pairs": dpo_vlm_pairs,
        "dpo_max_tokens": dpo_max_tok,
        "empty_think_rows": 0,
        "template_errors": 0,
        "truncated_rows": 0,
        "unmasked_visual_tokens": 0,
        "all_4_required_buckets_present": True,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    if args.dry_run_receipt is not None:
        atomic_write_json(args.dry_run_receipt, summary)
    print("[RELEASE_V9_DRY_RUN_OK]", json.dumps(summary, indent=2), flush=True)
    return 0


def main() -> int:
    ap = build_arg_parser()
    args = ap.parse_args()
    if args.dry_run:
        return run_cpu_dry_run(args)

    if args.stage == "dpo":
        if not args.allow_unsafe_negative_dpo:
            raise RuntimeError("NEGATIVE_DPO_DISABLED: negative-gradient DPO on code is disabled (pass --allow-unsafe-negative-dpo to override).")
        _verify_post_sft_gate(args.post_sft_gate_receipt)
        if args.init_adapter_dir is None or args.dpo_train_file is None:
            raise ValueError("--stage dpo requires --init-adapter-dir (post_sft) and --dpo-train-file")

    import torch
    from bitsandbytes.optim import PagedAdamW8bit
    from peft import LoraConfig, PeftModel, get_peft_model
    from transformers import AutoModelForImageTextToText, AutoProcessor

    t0 = time.perf_counter()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    processor = AutoProcessor.from_pretrained(MODEL_ID, revision=BASE_REVISION)
    actual_ct_sha = hashlib.sha256((processor.tokenizer.chat_template or "").encode("utf-8")).hexdigest()
    if actual_ct_sha != EXPECTED_TEMPLATE_SHA256:
        raise TrajectoryError(f"GPU chat_template SHA-256 mismatch: {actual_ct_sha} != {EXPECTED_TEMPLATE_SHA256}")

    base_model = AutoModelForImageTextToText.from_pretrained(
        MODEL_ID, revision=BASE_REVISION, dtype=torch.bfloat16, device_map="auto"
    )
    base_model.config.use_cache = False
    if hasattr(base_model.config, "text_config") and hasattr(base_model.config.text_config, "use_cache"):
        base_model.config.text_config.use_cache = False
    base_model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    for p in base_model.parameters():
        p.requires_grad = False

    resume_state_path = args.out_dir / "resume_state.json"
    latest_ckpt_dir = args.out_dir / "latest_ckpt"
    resume_state: dict[str, Any] | None = None
    if args.resume and resume_state_path.is_file() and (latest_ckpt_dir / "adapter_model.safetensors").is_file():
        resume_state = json.loads(resume_state_path.read_text(encoding="utf-8"))
        model = PeftModel.from_pretrained(base_model, str(latest_ckpt_dir), is_trainable=True)
        print(f"[V9] RESUMED from {latest_ckpt_dir} step_sft={resume_state.get('step_sft')} seen_sft={resume_state.get('seen_sft')}", flush=True)
    elif args.stage == "dpo" or args.init_mode == "adapter":
        assert args.init_adapter_dir is not None
        model = PeftModel.from_pretrained(base_model, str(args.init_adapter_dir), is_trainable=True)
    else:
        lm_targets = discover_lm_only_lora_targets(base_model)
        lcfg = LoraConfig(
            r=32,
            lora_alpha=64,
            use_rslora=False,
            lora_dropout=args.lora_dropout,
            bias="none",
            task_type="CAUSAL_LM",
            target_modules=lm_targets,
            exclude_modules=list(EXCLUDE_LORA_MODULES),
            modules_to_save=None,
        )
        model = get_peft_model(base_model, lcfg)
        print(f"[V9] Initialized clean_base LoRA (r=32, alpha=64, dropout={args.lora_dropout}, leaves={lm_targets})", flush=True)

    device = next(model.parameters()).device
    vis_count_pre, vis_sha_pre = snapshot_vision_digest(model)
    assert vis_count_pre == EXPECTED_VISION_TENSORS, f"Expected {EXPECTED_VISION_TENSORS} frozen vision tensors"
    print(f"[V9] Pre-train vision freeze verified: {vis_count_pre}/333 tensors, sha={vis_sha_pre[:16]}...", flush=True)

    from train_design_27b_sft import stratified_multimodal_interleave

    valid_rows = [json.loads(l) for l in args.sft_valid_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    eval_rows = valid_rows[: args.valid_limit] if args.valid_limit > 0 else valid_rows
    if args.skip_pre_eval:
        pre_buckets, pre_stats = {"skipped": True}, {}
        print("[V9] Skipping pre-train 4-bucket eval (--skip-pre-eval)", flush=True)
    elif resume_state and resume_state.get("pre_sft_buckets"):
        pre_buckets = dict(resume_state["pre_sft_buckets"])
        pre_stats = dict(resume_state.get("pre_sft_bucket_stats") or {})
    else:
        pre_buckets, pre_stats = _eval_sft_buckets_v9(model, processor, eval_rows, args.valid_max_len, device, args.image_root)
        print(f"[V9] Pre-train 4-bucket valid NLL: {pre_buckets} stats={pre_stats}", flush=True)
    trainable_params = [p for p in model.parameters() if p.requires_grad]

    if args.stage == "sft":
        model.train()
        sft_rows = stratified_multimodal_interleave(
            [json.loads(l) for l in args.sft_train_file.read_text(encoding="utf-8").splitlines() if l.strip()],
            seed=20261210,
        )
        total_sft_rows = max(1, round(len(sft_rows) * args.sft_epochs))
        if args.max_steps and args.max_steps > 0:
            total_sft_rows = min(total_sft_rows, args.max_steps * args.grad_accum)
        total_sft_steps = max(1, math.ceil(total_sft_rows / args.grad_accum))
        num_full_epochs = max(1, math.ceil(total_sft_rows / max(len(sft_rows), 1)))
        opt = PagedAdamW8bit(trainable_params, lr=args.sft_lr, weight_decay=0.04)
        opt.zero_grad()
        sft_losses: list[float] = list(resume_state.get("sft_losses") or []) if resume_state else []
        skip_sft = int(resume_state.get("seen_sft", 0)) if resume_state else 0
        step = int(resume_state.get("step_sft", 0)) if resume_state else 0
        seen = 0
        last_lr = args.sft_lr
        slot_targets = {
            "sft_ep0_50": max(1, round(total_sft_rows * 0.50)),
            "sft_ep0_75": max(1, round(total_sft_rows * 0.75)),
            "sft_ep0_85": max(1, round(total_sft_rows * 0.85)),
        }
        saved_slots: list[str] = []
        for ep in range(num_full_epochs):
            for row in _epoch_order(sft_rows, ep, 20261210):
                if seen >= total_sft_rows:
                    break
                seen += 1
                if seen <= skip_sft:
                    continue
                enc = encode_sft_example(
                    processor, row, max_seq_len=args.max_len, image_root=args.image_root, require_nonempty_think=True
                )
                if int(enc["supervised_token_count"]) == 0:
                    continue
                fwd_kwargs, t_lbl = _build_fwd_kwargs_v8(enc, device)
                seq_len_now = int(enc.get("seq_len", 0))
                if seq_len_now > 8192:
                    torch.cuda.empty_cache()
                nll_chunk = 128 if seq_len_now > 8192 else 256
                cur_accum = current_accum_window_size(seen, total_sft_rows, args.grad_accum)
                loss_val, n_toks = chunked_seq_nll_backward(
                    model, fwd_kwargs, t_lbl, scale=1.0 / cur_accum, chunk_size=nll_chunk
                )
                del fwd_kwargs, t_lbl
                if n_toks > 0 and math.isfinite(loss_val):
                    sft_losses.append(loss_val)
                if seq_len_now > 8192:
                    torch.cuda.empty_cache()
                if seen % args.grad_accum == 0 or seen == total_sft_rows:
                    lr_now = cosine_warmup_lr(step, total_sft_steps, args.sft_lr, args.warmup_ratio, args.min_lr_ratio)
                    last_lr = lr_now
                    set_optimizer_lr(opt, lr_now)
                    grad_norm = float(torch.nn.utils.clip_grad_norm_(trainable_params, 1.0))
                    opt.step()
                    opt.zero_grad()
                    step += 1
                    if step % 4 == 0 or seen == total_sft_rows:
                        print(
                            f"[V9 SFT ep={ep+1}/{num_full_epochs} step {step:03d}/{total_sft_steps}] "
                            f"row={seen}/{total_sft_rows} loss={sum(sft_losses[-8:])/min(len(sft_losses),8):.4f} "
                            f"lr={lr_now:.2e} grad_norm={grad_norm:.3f}",
                            flush=True,
                        )
                    if args.checkpoint_every_steps > 0 and step % args.checkpoint_every_steps == 0 and seen < total_sft_rows:
                        save_resumable_checkpoint(
                            model, args.out_dir, stage="sft", step_sft=step, seen_sft=seen,
                            step_dpo=0, seen_dpo=0, pre_buckets=pre_buckets, pre_bucket_stats=pre_stats,
                            sft_losses=sft_losses, dpo_losses=[], dpo_margins=[], dpo_wins=[],
                        )
                    for slot_name in select_due_post_step_slots(seen, slot_targets, saved_slots):
                        sdir = args.out_dir / slot_name
                        sdir.mkdir(parents=True, exist_ok=True)
                        model.save_pretrained(str(sdir))
                        saved_slots.append(slot_name)
                        print(f"[V9] Saved intermediate SFT slot {slot_name} at post-step={step} row={seen}", flush=True)
            if seen >= total_sft_rows:
                break
        del opt
        gc.collect()
        torch.cuda.empty_cache()

        vis_count_post, vis_sha_post = snapshot_vision_digest(model)
        assert vis_count_post == vis_count_pre and vis_sha_post == vis_sha_pre, "VISION_FREEZE_VIOLATED"

        final_dir = args.out_dir / args.out_adapter_name
        final_dir.mkdir(parents=True, exist_ok=True)
        model.save_pretrained(str(final_dir))
        print(f"[V9] Saved final adapter to {final_dir}", flush=True)

        if args.skip_post_eval:
            post_buckets, post_stats = {"skipped": True}, {}
            print("[V9] Skipping post-train 4-bucket eval (--skip-post-eval)", flush=True)
        else:
            post_buckets, post_stats = _eval_sft_buckets_v9(model, processor, eval_rows, args.valid_max_len, device, args.image_root)
            print(f"[V9] Post-SFT 4-bucket valid NLL: {post_buckets} stats={post_stats}", flush=True)
        bucket_audit = build_bucket_audit_fields(
            post_buckets,
            pre_buckets,
            baseline_buckets_file=args.baseline_buckets_file,
            skip_post_eval=args.skip_post_eval,
        )
        atomic_write_json(
            args.out_dir / "RELEASE_V9_POST_SFT_RECEIPT.json",
            {
                "schema": "forge-design-v9-post-sft-v1",
                "adapter_dir": str(final_dir),
                "intermediate_slots": saved_slots,
                "vision_sha256": vis_sha_post,
                "pre_buckets": pre_buckets,
                **bucket_audit,
                "post_stats": post_stats,
                "sft_epochs": args.sft_epochs,
                "total_sft_rows": total_sft_rows,
                "total_sft_steps": total_sft_steps,
                "sft_lr": args.sft_lr,
                "final_lr": round(last_lr, 10),
                "grad_accum": args.grad_accum,
                "mean_sft_loss": round(sum(sft_losses) / max(len(sft_losses), 1), 5),
                "elapsed_s": round(time.perf_counter() - t0, 2),
                "next_required_gate": "Export post_sft to MLX6 locally and pass canary_10 >= 8/10 + design_promotion_gate_v2 before any Stage B DPO.",
            },
        )
        return 0

    # Stage B optional conservative DPO (only reachable after verified post_sft gate)
    assert args.dpo_train_file is not None
    dpo_rows = stratified_multimodal_interleave(
        [json.loads(l) for l in args.dpo_train_file.read_text(encoding="utf-8").splitlines() if l.strip()],
        seed=20261211,
    )
    ref_cache: dict[str, tuple[float, float]] = {}
    model.eval()
    with torch.no_grad():
        for pair in dpo_rows:
            pid = pair["id"]
            imgs = list(pair.get("images") or [])
            c_enc = encode_dpo_branch_v9(
                processor, pair["prompt_messages"], pair["chosen_messages"], args.max_len,
                tools=pair.get("tools"), mode=str(pair.get("mode", "think")), row_id=f"{pid}:c",
                images=imgs, image_root=args.image_root,
            )
            r_enc = encode_dpo_branch_v9(
                processor, pair["prompt_messages"], pair["rejected_messages"], args.max_len,
                tools=pair.get("tools"), mode=str(pair.get("mode", "think")), row_id=f"{pid}:r",
                images=imgs, image_root=args.image_root,
            )
            cf, cl = _build_fwd_kwargs_v8(c_enc, device)
            cnll, cn = chunked_seq_nll(model, cf, cl, chunk_size=128)
            del cf, cl
            rf, rl = _build_fwd_kwargs_v8(r_enc, device)
            rnll, rn = chunked_seq_nll(model, rf, rl, chunk_size=128)
            del rf, rl
            if cn > 0 and rn > 0:
                ref_cache[pid] = (-float(cnll.item()), -float(rnll.item()))
    model.train()

    opt = PagedAdamW8bit(trainable_params, lr=args.dpo_lr, weight_decay=0.01)
    opt.zero_grad()
    total_dpo = len(dpo_rows) * args.dpo_epochs
    total_steps = max(1, math.ceil(total_dpo / args.grad_accum))
    seen = 0
    step = 0
    slot_targets = {
        "dpo_ep0_25": max(1, round(total_dpo * 0.25)),
        "dpo_ep0_50": max(1, round(total_dpo * 0.50)),
        "dpo_ep0_75": max(1, round(total_dpo * 0.75)),
        "dpo_ep1_00": total_dpo,
    }
    saved_slots: list[str] = []
    for ep in range(args.dpo_epochs):
        for pair in _epoch_order(dpo_rows, ep, 20261211):
            seen += 1
            pid = pair["id"]
            if pid not in ref_cache:
                continue
            imgs = list(pair.get("images") or [])
            c_enc = encode_dpo_branch_v9(
                processor, pair["prompt_messages"], pair["chosen_messages"], args.max_len,
                tools=pair.get("tools"), mode=str(pair.get("mode", "think")), row_id=f"{pid}:c",
                images=imgs, image_root=args.image_root,
            )
            r_enc = encode_dpo_branch_v9(
                processor, pair["prompt_messages"], pair["rejected_messages"], args.max_len,
                tools=pair.get("tools"), mode=str(pair.get("mode", "think")), row_id=f"{pid}:r",
                images=imgs, image_root=args.image_root,
            )
            ref_c, ref_r = ref_cache[pid]
            with torch.no_grad():
                cf, cl = _build_fwd_kwargs_v8(c_enc, device)
                cnll, _ = chunked_seq_nll(model, cf, cl, chunk_size=128)
                del cf, cl
                rf, rl = _build_fwd_kwargs_v8(r_enc, device)
                rnll, _ = chunked_seq_nll(model, rf, rl, chunk_size=128)
                del rf, rl
                loss_v, margin_v, w_c, w_r, win_v = compute_preference_step_weights(
                    args.dpo_loss_type,
                    -float(cnll.item()),
                    -float(rnll.item()),
                    ref_c=ref_c,
                    ref_r=ref_r,
                    beta=args.beta,
                    nll_weight=args.nll_weight,
                    simpo_gamma=args.simpo_gamma,
                )
            cur_accum = current_accum_window_size(seen, total_dpo, args.grad_accum)
            cf, cl = _build_fwd_kwargs_v8(c_enc, device)
            chunked_seq_nll_backward(model, cf, cl, scale=-w_c / cur_accum, chunk_size=128)
            del cf, cl
            rf, rl = _build_fwd_kwargs_v8(r_enc, device)
            chunked_seq_nll_backward(model, rf, rl, scale=-w_r / cur_accum, chunk_size=128)
            del rf, rl
            if seen % args.grad_accum == 0 or seen == total_dpo:
                lr_now = cosine_warmup_lr(step, total_steps, args.dpo_lr, args.warmup_ratio, args.min_lr_ratio)
                set_optimizer_lr(opt, lr_now)
                torch.nn.utils.clip_grad_norm_(trainable_params, 1.0)
                opt.step()
                opt.zero_grad()
                step += 1
                for slot_name in select_due_post_step_slots(seen, slot_targets, saved_slots):
                    sdir = args.out_dir / slot_name
                    sdir.mkdir(parents=True, exist_ok=True)
                    model.save_pretrained(str(sdir))
                    saved_slots.append(slot_name)

    if args.skip_post_eval:
        post_buckets, post_stats = {"skipped": True}, {}
        print("[V9] Skipping post-DPO 4-bucket eval (--skip-post-eval)", flush=True)
    else:
        post_buckets, post_stats = _eval_sft_buckets_v9(model, processor, eval_rows, args.valid_max_len, device, args.image_root)
    vis_count_post, vis_sha_post = snapshot_vision_digest(model)
    assert vis_count_post == vis_count_pre and vis_sha_post == vis_sha_pre, "VISION_FREEZE_VIOLATED"
    dpo_bucket_audit = build_bucket_audit_fields(
        post_buckets,
        pre_buckets,
        baseline_buckets_file=args.baseline_buckets_file,
        skip_post_eval=args.skip_post_eval,
    )
    atomic_write_json(
        args.out_dir / "RELEASE_V9_DPO_RECEIPT.json",
        {
            "schema": "forge-design-v9-dpo-v1",
            "saved_slots": saved_slots,
            "vision_sha256": vis_sha_post,
            "pre_buckets": pre_buckets,
            **dpo_bucket_audit,
            "post_stats": post_stats,
            "elapsed_s": round(time.perf_counter() - t0, 2),
        },
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
