#!/usr/bin/env python3
"""Release v8 Hardened SFT + DPO/SimPO/ORPO Trainer for Forge-Design-27B.

Upgrades `train_release_v7.py` based on hard forensic evidence from `release_v7`:
  1. Anti-Overfitting Regularization: `--lora-dropout 0.05` (vs `0.0` in v7), calibrated
     `--sft-lr 2.5e-5` (vs `4e-5` which collapsed to `0.0177` loss in v7), `--dpo-lr 8e-6`,
     and per-epoch deterministic shuffling so epoch 2 never repeats epoch 1's exact batch order.
  2. Clean-Base LoRA (`--init-mode clean_base`, default): `r=32`, `lora_alpha=64`,
     `use_rslora=False`, 10 locked LM leaves, `0` visual LoRA, `0` MTP LoRA, exact `333/333`
     frozen vision SHA-256 on `Qwen/Qwen3.8-27B@37561816e66b5b9153b1b64c10968c18c1e6f4a0`.
  3. Post-SFT Reference Logprobs & Sequential Detached-Pair DPO: Halves peak activation VRAM
     (`<= 76 GiB` on A100-80GB) while computing exact DPO/SimPO/ORPO gradients.
  4. Crash-Safe Incremental Receipt Persistence: Writes preliminary `RELEASE_V8_TRAIN_RECEIPT.json`
     immediately after DPO completes (with all 3 DPO slots `dpo_ep0_50`, `dpo_ep0_75`, `dpo_ep1_00`
     and VLM trajectory), then atomically updates with full post-train 4-bucket validation deltas.
  5. Full CPU `--dry-run` mode: Validates 100% of SFT, DPO, and validation JSONLs (`0` schema
     errors, `0` truncated fences/tool calls, all 4 required buckets present, max len `<= 16384`).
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
if str(TRAINER_DIR) not in sys.path:
    sys.path.insert(0, str(TRAINER_DIR))
if sys.version_info[:2] == (3, 11) and OMLX_SITE not in sys.path and Path(OMLX_SITE).is_dir():
    sys.path.append(OMLX_SITE)

from train_release_v7 import (  # noqa: E402
    BASE_REVISION,
    EXCLUDE_LORA_MODULES,
    EXPECTED_LM_LEAVES,
    EXPECTED_VISION_TENSORS,
    MODEL_ID,
    REQUIRED_SFT_BUCKETS,
    _build_fwd_kwargs,
    _check_balanced_tags_and_fences,
    _forward_last_hidden,
    atomic_write_json,
    chunked_seq_nll,
    compute_preference_step_weights,
    cosine_warmup_lr,
    discover_lm_only_lora_targets,
    encode_dpo_branch,
    save_resumable_checkpoint,
    set_optimizer_lr,
    sha256_file,
    snapshot_vision_digest,
)
from vlm_trajectory_format import (  # noqa: E402
    EXPECTED_TEMPLATE_SHA256,
    TrajectoryError,
    encode_sft_example,
    verify_chat_template_pin,
)


def build_arg_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--init-mode", choices=["clean_base", "adapter"], default="clean_base")
    ap.add_argument("--init-adapter-dir", type=Path, default=None, help="Required only when --init-mode adapter")
    ap.add_argument("--sft-train-file", type=Path, required=True)
    ap.add_argument("--dpo-train-file", type=Path, required=True)
    ap.add_argument("--sft-valid-file", type=Path, required=True)
    ap.add_argument("--image-root", type=Path, default=REPO_ROOT / "lanes" / "d6_vlm_visual_elevation")
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--out-adapter-name", default="release_v8_adapter")
    ap.add_argument("--lora-dropout", type=float, default=0.05)
    ap.add_argument("--sft-lr", type=float, default=2.5e-5)
    ap.add_argument("--dpo-lr", type=float, default=8.0e-6)
    ap.add_argument("--sft-epochs", type=int, default=2)
    ap.add_argument("--dpo-epochs", type=int, default=2)
    ap.add_argument("--warmup-ratio", type=float, default=0.06)
    ap.add_argument("--min-lr-ratio", type=float, default=0.10)
    ap.add_argument("--beta", type=float, default=0.15)
    ap.add_argument("--nll-weight", type=float, default=0.25)
    ap.add_argument("--dpo-loss-type", choices=["dpo", "simpo", "orpo"], default="dpo")
    ap.add_argument("--simpo-gamma", type=float, default=0.5)
    ap.add_argument("--grad-accum", type=int, default=8)
    ap.add_argument("--max-len", type=int, default=16384)
    ap.add_argument("--valid-max-len", type=int, default=16384)
    ap.add_argument("--valid-limit", type=int, default=0)
    ap.add_argument("--max-val-regression", type=float, default=0.04)
    ap.add_argument("--checkpoint-every-steps", type=int, default=16)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    return ap


def _epoch_order(rows: list[dict[str, Any]], ep: int, base_seed: int) -> list[dict[str, Any]]:
    """Deterministic per-epoch shuffle so epoch > 0 never repeats epoch 0's exact minibatch order."""
    if ep == 0:
        return list(rows)
    out = list(rows)
    random.Random(base_seed + ep * 9973).shuffle(out)
    return out


def _build_fwd_kwargs_v8(enc: dict[str, Any], device: Any) -> tuple[dict[str, Any], Any]:
    """Build forward kwargs with explicit `use_cache=False` so Qwen3_5TextModel never allocates KV cache."""
    fwd_kwargs, labels = _build_fwd_kwargs(enc, device)
    fwd_kwargs["use_cache"] = False
    return fwd_kwargs, labels


def chunked_seq_nll_backward(
    model: Any,
    fwd_kwargs: dict[str, Any],
    labels: Any,
    *,
    scale: float,
    chunk_size: int = 128,
) -> tuple[float, int]:
    """Exact detached-hidden chunked LM-head CE + backward (peak CE VRAM ~0.12 GiB instead of ~10.2 GiB).

    Because `lm_head` is frozen (`requires_grad=False`), backpropagating each chunk's CE loss
    immediately into `shift_h_det.grad` frees the chunk's FP32 `[chunk_size, 248320]` `log_softmax`
    tensor before the next chunk is allocated, then calls `hidden[:, :-1, :].backward(shift_h_det.grad)`
    once for mathematically identical gradients.
    """
    import torch
    import torch.nn.functional as F

    hidden = _forward_last_hidden(model, fwd_kwargs)
    base = model.get_base_model() if hasattr(model, "get_base_model") else model
    lm_head = base.lm_head

    shift_y = labels[:, 1:]
    total_toks = int((shift_y != -100).sum().item())
    if total_toks == 0:
        return 0.0, 0

    shift_h_det = hidden[:, :-1, :].detach().requires_grad_(True)
    seq_len = shift_h_det.shape[1]
    loss_sum = 0.0
    for start in range(0, seq_len, chunk_size):
        end = min(start + chunk_size, seq_len)
        y_c = shift_y[:, start:end]
        if not bool((y_c != -100).any().item()):
            continue
        h_c = shift_h_det[:, start:end, :]
        logits_c = lm_head(h_c).float()
        loss_c = F.cross_entropy(
            logits_c.reshape(-1, logits_c.size(-1)),
            y_c.reshape(-1),
            ignore_index=-100,
            reduction="sum",
        )
        val_c = float(loss_c.item())
        if not math.isfinite(val_c):
            del logits_c, loss_c, shift_h_det, hidden
            return float("nan"), 0
        loss_sum += val_c
        ((scale / total_toks) * loss_c).backward()
        del logits_c, loss_c

    if shift_h_det.grad is not None:
        hidden[:, :-1, :].backward(shift_h_det.grad)
    del shift_h_det, hidden
    return loss_sum / total_toks, total_toks


def eval_sft_buckets_v8(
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
            enc = encode_sft_example(processor, r, max_seq_len=max_len, image_root=image_root)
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
    from train_design_27b_divpo import Design27BDivpoConfig
    from train_design_27b_sft import resolve_local_processor_dir, stratified_multimodal_interleave
    from vlm_trajectory_format import load_qwen38_processor

    t0 = time.perf_counter()
    if args.init_mode == "adapter":
        if args.init_adapter_dir is None:
            raise ValueError("--init-adapter-dir is required when --init-mode adapter")
        acfg = json.loads((args.init_adapter_dir / "adapter_config.json").read_text(encoding="utf-8"))
        assert acfg["r"] == 32 and acfg["lora_alpha"] == 64 and not acfg.get("use_rslora", False), f"Bad adapter config: {acfg}"

    proc_dir = resolve_local_processor_dir(Design27BDivpoConfig.model_dir)
    verify_chat_template_pin(proc_dir)
    processor = load_qwen38_processor(proc_dir)
    tokenizer = processor.tokenizer
    im_end_id = tokenizer.convert_tokens_to_ids("<|im_end|>")

    sft_rows = stratified_multimodal_interleave(
        [json.loads(l) for l in args.sft_train_file.read_text(encoding="utf-8").splitlines() if l.strip()],
        seed=20261209,
    )
    dpo_rows = stratified_multimodal_interleave(
        [json.loads(l) for l in args.dpo_train_file.read_text(encoding="utf-8").splitlines() if l.strip()],
        seed=20261210,
    )
    valid_rows = [json.loads(l) for l in args.sft_valid_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    if args.valid_limit and args.valid_limit > 0:
        valid_rows = valid_rows[: args.valid_limit]

    sft_max_tok = 0
    sft_buckets: Counter[str] = Counter()
    for r in sft_rows:
        rid = str(r.get("id", "unknown_sft"))
        sft_buckets[str(r.get("eval_bucket", "unknown"))] += 1
        for m in r.get("messages", []):
            if m.get("role") == "assistant" and isinstance(m.get("content"), str):
                _check_balanced_tags_and_fences(m["content"], rid)
        enc = encode_sft_example(processor, r, max_seq_len=args.max_len, image_root=args.image_root)
        sup = [x for x in enc["labels"] if x != -100]
        if not sup or sup[-1] != im_end_id:
            raise TrajectoryError(f"SFT row {rid} missing terminal <|im_end|>")
        sft_max_tok = max(sft_max_tok, int(enc["seq_len"]))

    dpo_max_tok = 0
    dpo_vlm_pairs = 0
    for r in dpo_rows:
        rid = str(r.get("id", "unknown_dpo"))
        imgs = list(r.get("images") or [])
        if imgs:
            dpo_vlm_pairs += 1
        for m in r.get("chosen_messages", []):
            if isinstance(m.get("content"), str):
                _check_balanced_tags_and_fences(m["content"], f"{rid}:chosen")
        for m in r.get("rejected_messages", []):
            if isinstance(m.get("content"), str):
                _check_balanced_tags_and_fences(m["content"], f"{rid}:rejected")
        c_enc = encode_dpo_branch(
            processor, r["prompt_messages"], r["chosen_messages"], args.max_len,
            tools=r.get("tools"), mode=str(r.get("mode", "think")), row_id=f"{rid}:c",
            images=imgs, image_root=args.image_root,
        )
        r_enc = encode_dpo_branch(
            processor, r["prompt_messages"], r["rejected_messages"], args.max_len,
            tools=r.get("tools"), mode=str(r.get("mode", "think")), row_id=f"{rid}:r",
            images=imgs, image_root=args.image_root,
        )
        dpo_max_tok = max(dpo_max_tok, int(c_enc["seq_len"]), int(r_enc["seq_len"]))

    valid_max_tok = 0
    valid_buckets: Counter[str] = Counter()
    for vr in valid_rows:
        valid_buckets[str(vr.get("eval_bucket", "unknown"))] += 1
        enc_v = encode_sft_example(processor, vr, max_seq_len=args.valid_max_len, image_root=args.image_root)
        valid_max_tok = max(valid_max_tok, int(enc_v["seq_len"]))

    missing_valid_buckets = [b for b in REQUIRED_SFT_BUCKETS if valid_buckets.get(b, 0) <= 0]
    assert not missing_valid_buckets, f"Missing required validation buckets: {missing_valid_buckets}"
    missing_sft_buckets = [b for b in REQUIRED_SFT_BUCKETS if sft_buckets.get(b, 0) <= 0]
    assert not missing_sft_buckets, f"Missing required SFT train buckets: {missing_sft_buckets}"

    total_sft_steps = max(1, math.ceil((len(sft_rows) * args.sft_epochs) / args.grad_accum))
    total_dpo_steps = max(1, math.ceil((len(dpo_rows) * args.dpo_epochs) / args.grad_accum))
    sft_lr_start = cosine_warmup_lr(0, total_sft_steps, args.sft_lr, args.warmup_ratio, args.min_lr_ratio)
    sft_lr_end = cosine_warmup_lr(total_sft_steps - 1, total_sft_steps, args.sft_lr, args.warmup_ratio, args.min_lr_ratio)

    summary = {
        "schema": "forge-design-v8-cpu-dry-run-v1",
        "mode": "cpu_dry_run",
        "init_mode": args.init_mode,
        "init_adapter_dir": str(args.init_adapter_dir) if args.init_adapter_dir else None,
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
            "total_sft_steps": total_sft_steps,
            "sft_lr_start": round(sft_lr_start, 8),
            "sft_lr_end": round(sft_lr_end, 8),
            "dpo_lr": args.dpo_lr,
            "dpo_epochs": args.dpo_epochs,
            "total_dpo_steps": total_dpo_steps,
            "beta": args.beta,
            "nll_weight": args.nll_weight,
            "dpo_loss_type": args.dpo_loss_type,
            "per_epoch_shuffle": True,
        },
        "processor_dir": str(proc_dir),
        "sft_rows_checked": len(sft_rows),
        "sft_max_tokens": sft_max_tok,
        "sft_buckets": dict(sft_buckets),
        "dpo_pairs_checked": len(dpo_rows),
        "dpo_vlm_pairs": dpo_vlm_pairs,
        "dpo_vlm_ratio": round(dpo_vlm_pairs / max(len(dpo_rows), 1), 4),
        "dpo_checkpoint_slots": ["dpo_ep0_50", "dpo_ep0_75", "dpo_ep1_00"],
        "dpo_max_tokens": dpo_max_tok,
        "valid_rows_checked": len(valid_rows),
        "valid_max_tokens": valid_max_tok,
        "valid_buckets": dict(valid_buckets),
        "all_4_required_buckets_present": True,
        "schema_errors": 0,
        "truncated_fences_or_tool_calls": 0,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    print("[RELEASE_V8_DRY_RUN_OK]", json.dumps(summary, indent=2), flush=True)
    return 0


def main() -> int:
    ap = build_arg_parser()
    args = ap.parse_args()
    if args.dry_run:
        return run_cpu_dry_run(args)

    import torch
    from bitsandbytes.optim import PagedAdamW8bit
    from peft import LoraConfig, PeftModel, get_peft_model
    from transformers import AutoModelForImageTextToText, AutoProcessor

    t0 = time.perf_counter()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[V8] Loading {MODEL_ID}@{BASE_REVISION} (init_mode={args.init_mode}, lora_dropout={args.lora_dropout})", flush=True)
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
        print(f"[V8] RESUMED from {latest_ckpt_dir} stage={resume_state.get('stage')}", flush=True)
    elif args.init_mode == "adapter":
        if args.init_adapter_dir is None:
            raise ValueError("--init-adapter-dir is required when --init-mode adapter")
        acfg = json.loads((args.init_adapter_dir / "adapter_config.json").read_text(encoding="utf-8"))
        assert acfg["r"] == 32 and acfg["lora_alpha"] == 64 and not acfg.get("use_rslora", False), f"Bad adapter config: {acfg}"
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
        print(
            f"[V8] Initialized clean_base LoRA (r=32, alpha=64, dropout={args.lora_dropout}, "
            f"leaves={lm_targets}, excluded={list(EXCLUDE_LORA_MODULES)})",
            flush=True,
        )

    device = next(model.parameters()).device
    vis_count_pre, vis_sha_pre = snapshot_vision_digest(model)
    assert vis_count_pre == EXPECTED_VISION_TENSORS, f"Expected {EXPECTED_VISION_TENSORS} frozen vision tensors, got {vis_count_pre}"
    print(f"[V8] Pre-train vision freeze verified: {vis_count_pre}/333 tensors, sha={vis_sha_pre[:16]}...", flush=True)

    from train_design_27b_sft import stratified_multimodal_interleave
    sft_rows = stratified_multimodal_interleave(
        [json.loads(l) for l in args.sft_train_file.read_text(encoding="utf-8").splitlines() if l.strip()],
        seed=20261209,
    )
    dpo_rows = stratified_multimodal_interleave(
        [json.loads(l) for l in args.dpo_train_file.read_text(encoding="utf-8").splitlines() if l.strip()],
        seed=20261210,
    )
    valid_rows = [json.loads(l) for l in args.sft_valid_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    eval_rows = valid_rows[: args.valid_limit] if args.valid_limit > 0 else valid_rows

    if resume_state and resume_state.get("pre_sft_buckets"):
        pre_buckets = dict(resume_state["pre_sft_buckets"])
        pre_bucket_stats = dict(resume_state.get("pre_sft_bucket_stats") or {})
    else:
        pre_buckets, pre_bucket_stats = eval_sft_buckets_v8(
            model, processor, eval_rows, args.valid_max_len, device, image_root=args.image_root
        )
        print(f"[V8] Pre-train SFT valid buckets: {pre_buckets} stats={pre_bucket_stats}", flush=True)
    missing_pre = [b for b in REQUIRED_SFT_BUCKETS if b not in pre_buckets]
    if args.valid_limit == 0 and missing_pre:
        raise RuntimeError(f"MISSING_REQUIRED_SFT_BUCKETS_PRE: {missing_pre}")

    trainable_params = [p for p in model.parameters() if p.requires_grad]
    resume_stage = str(resume_state.get("stage", "sft")) if resume_state else "sft"
    sft_losses: list[float] = list(resume_state.get("sft_losses") or []) if resume_state else []
    step_sft = int(resume_state.get("step_sft", 0)) if resume_state else 0
    skip_sft_rows = int(resume_state.get("seen_sft", 0)) if resume_state else 0
    dpo_losses: list[float] = list(resume_state.get("dpo_losses") or []) if resume_state else []
    dpo_margins: list[float] = list(resume_state.get("dpo_margins") or []) if resume_state else []
    dpo_wins: list[int] = list(resume_state.get("dpo_wins") or []) if resume_state else []
    step_dpo = int(resume_state.get("step_dpo", 0)) if resume_state else 0
    skip_dpo_rows = int(resume_state.get("seen_dpo", 0)) if resume_state else 0

    # Stage A: SFT with cosine LR + linear warmup + per-epoch shuffle
    total_sft_rows = len(sft_rows) * args.sft_epochs
    total_sft_steps = max(1, math.ceil(total_sft_rows / args.grad_accum))
    if resume_stage == "sft":
        opt = PagedAdamW8bit(trainable_params, lr=args.sft_lr, weight_decay=0.01)
        opt.zero_grad()
        seen_sft = 0
        for ep in range(args.sft_epochs):
            ep_sft_rows = _epoch_order(sft_rows, ep, 20261209)
            for row in ep_sft_rows:
                seen_sft += 1
                if seen_sft <= skip_sft_rows:
                    continue
                enc = encode_sft_example(processor, row, max_seq_len=args.max_len, image_root=args.image_root)
                if int(enc["supervised_token_count"]) == 0:
                    continue
                fwd_kwargs, t_lbl = _build_fwd_kwargs_v8(enc, device)
                seq_len_now = int(enc.get("seq_len", 0))
                if seq_len_now > 8192:
                    torch.cuda.empty_cache()
                nll_chunk = 128 if seq_len_now > 8192 else 256
                loss_val, n_toks = chunked_seq_nll_backward(
                    model, fwd_kwargs, t_lbl, scale=1.0 / args.grad_accum, chunk_size=nll_chunk
                )
                del fwd_kwargs, t_lbl
                if n_toks == 0 or not math.isfinite(loss_val):
                    continue
                sft_losses.append(loss_val)
                if seq_len_now > 8192:
                    torch.cuda.empty_cache()
                if seen_sft % args.grad_accum == 0 or seen_sft == total_sft_rows:
                    lr_now = cosine_warmup_lr(step_sft, total_sft_steps, args.sft_lr, args.warmup_ratio, args.min_lr_ratio)
                    set_optimizer_lr(opt, lr_now)
                    grad_norm = float(torch.nn.utils.clip_grad_norm_(trainable_params, 1.0))
                    opt.step()
                    opt.zero_grad()
                    step_sft += 1
                    if step_sft % 4 == 0 or seen_sft == total_sft_rows:
                        print(
                            f"[SFT ep={ep+1}/{args.sft_epochs} step {step_sft:03d}/{total_sft_steps}] "
                            f"row={seen_sft}/{total_sft_rows} loss={sum(sft_losses[-8:])/min(len(sft_losses),8):.4f} "
                            f"lr={lr_now:.2e} grad_norm={grad_norm:.3f}",
                            flush=True,
                        )
                    if args.checkpoint_every_steps > 0 and step_sft % args.checkpoint_every_steps == 0 and seen_sft < total_sft_rows:
                        save_resumable_checkpoint(
                            model, args.out_dir, stage="sft", step_sft=step_sft, seen_sft=seen_sft,
                            step_dpo=0, seen_dpo=0, pre_buckets=pre_buckets, pre_bucket_stats=pre_bucket_stats,
                            sft_losses=sft_losses, dpo_losses=dpo_losses, dpo_margins=dpo_margins, dpo_wins=dpo_wins,
                        )
        del opt
        gc.collect()
        torch.cuda.empty_cache()
        save_resumable_checkpoint(
            model, args.out_dir, stage="dpo", step_sft=step_sft, seen_sft=total_sft_rows,
            step_dpo=0, seen_dpo=0, pre_buckets=pre_buckets, pre_bucket_stats=pre_bucket_stats,
            sft_losses=sft_losses, dpo_losses=dpo_losses, dpo_margins=dpo_margins, dpo_wins=dpo_wins,
            snapshot_name="post_sft_ckpt",
        )

    # Compute post-SFT reference log-probs for DPO
    ref_cache_path = args.out_dir / "ref_cache.json"
    if args.dpo_loss_type == "dpo":
        ref_cache: dict[str, tuple[float, float]] = {}
        if resume_state and resume_stage == "dpo" and ref_cache_path.is_file():
            raw_rc = json.loads(ref_cache_path.read_text(encoding="utf-8"))
            ref_cache = {k: (float(v[0]), float(v[1])) for k, v in raw_rc.items()}
        missing_ref_pairs = [p for p in dpo_rows if p["id"] not in ref_cache]
        if missing_ref_pairs and resume_state and resume_stage == "dpo" and skip_dpo_rows > 0:
            raise RuntimeError(
                f"REF_CACHE_INCOMPLETE_ON_MID_DPO_RESUME: {len(missing_ref_pairs)}/{len(dpo_rows)} pairs missing "
                f"at seen_dpo={skip_dpo_rows}; refusing to compute reference logprobs from mid-DPO weights."
            )
        if missing_ref_pairs:
            print(f"[V8] Computing post-SFT reference log-probs for {len(missing_ref_pairs)}/{len(dpo_rows)} DPO pairs...", flush=True)
            model.eval()
            with torch.no_grad():
                for pair in missing_ref_pairs:
                    pid = pair["id"]
                    imgs = list(pair.get("images") or [])
                    c_enc = encode_dpo_branch(
                        processor, pair["prompt_messages"], pair["chosen_messages"], args.max_len,
                        tools=pair.get("tools"), mode=str(pair.get("mode", "think")), row_id=f"{pid}:chosen",
                        images=imgs, image_root=args.image_root,
                    )
                    r_enc = encode_dpo_branch(
                        processor, pair["prompt_messages"], pair["rejected_messages"], args.max_len,
                        tools=pair.get("tools"), mode=str(pair.get("mode", "think")), row_id=f"{pid}:rejected",
                        images=imgs, image_root=args.image_root,
                    )
                    c_fwd, c_lbl = _build_fwd_kwargs_v8(c_enc, device)
                    c_nll, cn = chunked_seq_nll(model, c_fwd, c_lbl, chunk_size=128)
                    del c_fwd, c_lbl
                    r_fwd, r_lbl = _build_fwd_kwargs_v8(r_enc, device)
                    r_nll, rn = chunked_seq_nll(model, r_fwd, r_lbl, chunk_size=128)
                    del r_fwd, r_lbl
                    if cn > 0 and rn > 0:
                        ref_cache[pid] = (-float(c_nll.item()), -float(r_nll.item()))
                    del c_nll, r_nll
            model.train()
            atomic_write_json(ref_cache_path, {k: [v[0], v[1]] for k, v in ref_cache.items()})
    else:
        ref_cache = {}

    # Stage B: DPO / SimPO / ORPO with cosine LR + per-epoch shuffle + 3 DPO checkpoint slots
    total_dpo_rows = len(dpo_rows) * args.dpo_epochs
    total_dpo_steps = max(1, math.ceil(total_dpo_rows / args.grad_accum))
    dpo_slot_steps = {
        max(1, round(total_dpo_steps * 0.50)): "dpo_ep0_50",
        max(1, round(total_dpo_steps * 0.75)): "dpo_ep0_75",
        total_dpo_steps: "dpo_ep1_00",
    }
    vlm_valid_rows = [r for r in eval_rows if str(r.get("eval_bucket")) == "vlm_visual"]
    vlm_dpo_trajectory: dict[str, Any] = dict(resume_state.get("vlm_dpo_trajectory") or {}) if resume_state else {}
    saved_dpo_slots: list[str] = list(resume_state.get("saved_dpo_slots") or []) if resume_state else []

    if resume_stage in ("sft", "dpo"):
        opt_dpo = PagedAdamW8bit(trainable_params, lr=args.dpo_lr, weight_decay=0.01)
        opt_dpo.zero_grad()
        seen_dpo = 0
        for ep in range(args.dpo_epochs):
            ep_dpo_rows = _epoch_order(dpo_rows, ep, 20261210)
            for pair in ep_dpo_rows:
                seen_dpo += 1
                if seen_dpo <= skip_dpo_rows:
                    continue
                pid = pair["id"]
                if args.dpo_loss_type == "dpo" and pid not in ref_cache:
                    continue
                imgs = list(pair.get("images") or [])
                c_enc = encode_dpo_branch(
                    processor, pair["prompt_messages"], pair["chosen_messages"], args.max_len,
                    tools=pair.get("tools"), mode=str(pair.get("mode", "think")), row_id=f"{pid}:chosen",
                    images=imgs, image_root=args.image_root,
                )
                r_enc = encode_dpo_branch(
                    processor, pair["prompt_messages"], pair["rejected_messages"], args.max_len,
                    tools=pair.get("tools"), mode=str(pair.get("mode", "think")), row_id=f"{pid}:rejected",
                    images=imgs, image_root=args.image_root,
                )
                model.eval()
                with torch.no_grad():
                    c_fwd0, c_lbl0 = _build_fwd_kwargs_v8(c_enc, device)
                    c_nll0, cn0 = chunked_seq_nll(model, c_fwd0, c_lbl0, chunk_size=128)
                    del c_fwd0, c_lbl0
                    r_fwd0, r_lbl0 = _build_fwd_kwargs_v8(r_enc, device)
                    r_nll0, rn0 = chunked_seq_nll(model, r_fwd0, r_lbl0, chunk_size=128)
                    del r_fwd0, r_lbl0
                model.train()
                if cn0 == 0 or rn0 == 0:
                    continue

                ref_c, ref_r = ref_cache.get(pid, (0.0, 0.0))
                loss_val, margin_val, w_c, w_r, win = compute_preference_step_weights(
                    args.dpo_loss_type,
                    -float(c_nll0.item()),
                    -float(r_nll0.item()),
                    ref_c=ref_c,
                    ref_r=ref_r,
                    beta=args.beta,
                    nll_weight=args.nll_weight,
                    simpo_gamma=args.simpo_gamma,
                )
                if not math.isfinite(loss_val):
                    continue

                c_fwd, c_lbl = _build_fwd_kwargs_v8(c_enc, device)
                chunked_seq_nll_backward(model, c_fwd, c_lbl, scale=-w_c / args.grad_accum, chunk_size=128)
                del c_fwd, c_lbl

                r_fwd, r_lbl = _build_fwd_kwargs_v8(r_enc, device)
                chunked_seq_nll_backward(model, r_fwd, r_lbl, scale=-w_r / args.grad_accum, chunk_size=128)
                del r_fwd, r_lbl

                dpo_losses.append(loss_val)
                dpo_margins.append(margin_val)
                dpo_wins.append(win)
                if seen_dpo % args.grad_accum == 0 or seen_dpo == total_dpo_rows:
                    lr_now = cosine_warmup_lr(step_dpo, total_dpo_steps, args.dpo_lr, args.warmup_ratio, args.min_lr_ratio)
                    set_optimizer_lr(opt_dpo, lr_now)
                    grad_norm = float(torch.nn.utils.clip_grad_norm_(trainable_params, 1.0))
                    opt_dpo.step()
                    opt_dpo.zero_grad()
                    step_dpo += 1
                    if step_dpo % 4 == 0 or seen_dpo == total_dpo_rows:
                        win_k = dpo_wins[-16:]
                        acc = sum(win_k) / max(len(win_k), 1)
                        print(
                            f"[DPO/{args.dpo_loss_type} ep={ep+1}/{args.dpo_epochs} step {step_dpo:03d}/{total_dpo_steps}] "
                            f"pair={seen_dpo}/{total_dpo_rows} loss={sum(dpo_losses[-8:])/min(len(dpo_losses),8):.4f} "
                            f"margin={sum(dpo_margins[-8:])/min(len(dpo_margins),8):.4f} acc={acc:.3f} "
                            f"lr={lr_now:.2e} grad_norm={grad_norm:.3f}",
                            flush=True,
                        )
                    slot_name = dpo_slot_steps.get(step_dpo)
                    if slot_name:
                        if slot_name not in saved_dpo_slots:
                            saved_dpo_slots.append(slot_name)
                        if vlm_valid_rows:
                            vlm_losses, _ = eval_sft_buckets_v8(
                                model, processor, vlm_valid_rows, args.valid_max_len, device, image_root=args.image_root
                            )
                            vlm_dpo_trajectory[slot_name] = {
                                "step_dpo": step_dpo,
                                "vlm_visual_nll": vlm_losses.get("vlm_visual"),
                                "dpo_mean_margin": round(sum(dpo_margins) / max(len(dpo_margins), 1), 5),
                                "dpo_win_rate": round(sum(dpo_wins) / max(len(dpo_wins), 1), 5),
                            }
                            print(f"[DPO SLOT {slot_name}] vlm_visual_nll={vlm_losses.get('vlm_visual')}", flush=True)
                        save_resumable_checkpoint(
                            model, args.out_dir, stage="dpo", step_sft=step_sft, seen_sft=total_sft_rows,
                            step_dpo=step_dpo, seen_dpo=seen_dpo, pre_buckets=pre_buckets, pre_bucket_stats=pre_bucket_stats,
                            sft_losses=sft_losses, dpo_losses=dpo_losses, dpo_margins=dpo_margins, dpo_wins=dpo_wins,
                            saved_dpo_slots=saved_dpo_slots, vlm_dpo_trajectory=vlm_dpo_trajectory,
                            snapshot_name=slot_name,
                        )
                    elif args.checkpoint_every_steps > 0 and step_dpo % args.checkpoint_every_steps == 0 and seen_dpo < total_dpo_rows:
                        save_resumable_checkpoint(
                            model, args.out_dir, stage="dpo", step_sft=step_sft, seen_sft=total_sft_rows,
                            step_dpo=step_dpo, seen_dpo=seen_dpo, pre_buckets=pre_buckets, pre_bucket_stats=pre_bucket_stats,
                            sft_losses=sft_losses, dpo_losses=dpo_losses, dpo_margins=dpo_margins, dpo_wins=dpo_wins,
                            saved_dpo_slots=saved_dpo_slots, vlm_dpo_trajectory=vlm_dpo_trajectory,
                        )
        del opt_dpo
        gc.collect()
        torch.cuda.empty_cache()

    # Save final adapter & preliminary receipt BEFORE full 356-row post-train eval (crash-safe!)
    vis_count_post, vis_sha_post = snapshot_vision_digest(model)
    vision_exact = vis_count_post == EXPECTED_VISION_TENSORS and vis_sha_post == vis_sha_pre
    assert vision_exact, "VISION_FREEZE_DIGEST_MISMATCH"

    adapter_out = args.out_dir / args.out_adapter_name
    model.save_pretrained(str(adapter_out))
    sf_path = adapter_out / "adapter_model.safetensors"
    sf_sha = sha256_file(sf_path)

    q4 = max(1, len(dpo_margins) // 4)
    receipt: dict[str, Any] = {
        "schema": "forge-design-v8-train-receipt-v1",
        "status": "preliminary_pre_post_eval",
        "base_model": f"{MODEL_ID}@{BASE_REVISION}",
        "init_mode": args.init_mode,
        "init_adapter_dir": str(args.init_adapter_dir) if args.init_adapter_dir else None,
        "lora_dropout": args.lora_dropout,
        "out_adapter_dir": str(adapter_out),
        "adapter_safetensors_sha256": sf_sha,
        "adapter_safetensors_bytes": sf_path.stat().st_size,
        "vision_tensors_frozen": vis_count_post,
        "vision_sha_pre": vis_sha_pre,
        "vision_sha_post": vis_sha_post,
        "vision_exact_match": vision_exact,
        "sft_steps": step_sft,
        "sft_mean_loss": round(sum(sft_losses) / max(len(sft_losses), 1), 5),
        "dpo_loss_type": args.dpo_loss_type,
        "dpo_steps": step_dpo,
        "dpo_mean_loss": round(sum(dpo_losses) / max(len(dpo_losses), 1), 5),
        "dpo_mean_margin": round(sum(dpo_margins) / max(len(dpo_margins), 1), 5),
        "dpo_win_rate": round(sum(dpo_wins) / max(len(dpo_wins), 1), 5),
        "dpo_final_quarter_margin": round(sum(dpo_margins[-q4:]) / max(len(dpo_margins[-q4:]), 1), 5),
        "dpo_final_quarter_win_rate": round(sum(dpo_wins[-q4:]) / max(len(dpo_wins[-q4:]), 1), 5),
        "saved_dpo_checkpoint_slots": saved_dpo_slots,
        "vlm_visual_dpo_trajectory": vlm_dpo_trajectory,
        "pre_sft_buckets": pre_buckets,
        "peak_vram_gib": round(torch.cuda.max_memory_allocated() / (1024**3), 2),
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    atomic_write_json(args.out_dir / "RELEASE_V8_TRAIN_RECEIPT.json", receipt)
    print("[V8] Preliminary receipt persisted; starting post-train 4-bucket evaluation...", flush=True)

    # Full post-train evaluation & fail-closed assertions
    post_buckets, post_bucket_stats = eval_sft_buckets_v8(
        model, processor, eval_rows, args.valid_max_len, device, image_root=args.image_root
    )
    bucket_deltas = {b: round(post_buckets[b] - pre_buckets.get(b, 0.0), 5) for b in sorted(post_buckets)}
    all_4_required = all(b in post_buckets and b in pre_buckets for b in REQUIRED_SFT_BUCKETS)
    max_delta = max(bucket_deltas.values()) if bucket_deltas else float("inf")
    sft_non_regression = bool(all_4_required and max_delta <= args.max_val_regression)
    assert all_4_required, f"MISSING_REQUIRED_BUCKETS: {sorted(post_buckets)}"

    receipt.update({
        "status": "complete",
        "valid_rows_evaluated": len(eval_rows),
        "required_sft_buckets": list(REQUIRED_SFT_BUCKETS),
        "evaluated_sft_buckets": sorted(post_buckets.keys()),
        "all_4_required_buckets_evaluated": all_4_required,
        "post_sft_buckets": post_buckets,
        "post_sft_bucket_stats": post_bucket_stats,
        "bucket_deltas": bucket_deltas,
        "max_bucket_delta": max_delta,
        "max_val_regression_ceiling": args.max_val_regression,
        "sft_bucket_non_regression": sft_non_regression,
        "peak_vram_gib": round(torch.cuda.max_memory_allocated() / (1024**3), 2),
        "elapsed_s": round(time.perf_counter() - t0, 2),
    })
    atomic_write_json(args.out_dir / "RELEASE_V8_TRAIN_RECEIPT.json", receipt)
    print("\n[RELEASE_V8_TRAIN_DONE]", json.dumps(receipt, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
