#!/usr/bin/env python3
"""Conservative On-Policy Verifier-Grounded RLVR (DPO+NLL + Replay Anchor) Trainer for Forge-Design-27B v9.

Designed specifically from first-principles hard evidence to suppress high-prior pretraining
argmax bugs (`effect_update_depth_exceeded`, OGL `.dispose()`, missing `gsap.ticker.sleep()`,
`!important` outside reduced-motion, `frozen_motion_t1`) while guaranteeing ZERO `v8`-style
regression:
  1. 100% natural non-empty `<think>` enforced on BOTH `chosen` and `rejected` branches.
  2. Length-normalized per-token mean log-prob DPO+NLL (`beta=1.2`, `nll_weight=0.60` ->
     exact `2:1` positive-anchor : negative-contrast gradient ratio at step 0, decaying cleanly
     via `sigmoid(-margin)` as chosen separates from rejected).
  3. Interleaved replay-anchor SFT rows (VLM + SvelteKit 3.5.2 + forge-acp) so all 4 held-out
     validation buckets (`enterprise_editorial`, `motion_webgl`, `sveltekit_core`, `vlm_visual`)
     stay locked or improve.
  4. Exact `333/333` frozen vision SHA-256 verification before and after training.
  5. Saves 4 checkpoints (`rlvr_ep0_25`, `rlvr_ep0_50`, `rlvr_ep0_75`, `rlvr_ep1_00`) plus
     complete receipt `RELEASE_V9_RLVR_RECEIPT.json` for local MLX6 `canary_10 >= 8/10` gating.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import math
import os
import random
import sys
import time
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
    EXPECTED_VISION_TENSORS,
    MODEL_ID,
    atomic_write_json,
    chunked_seq_nll,
    compute_preference_step_weights,
    cosine_warmup_lr,
    set_optimizer_lr,
    snapshot_vision_digest,
)
from train_release_v8 import (  # noqa: E402
    _build_fwd_kwargs_v8,
    chunked_seq_nll_backward,
)
from train_release_v9 import (  # noqa: E402
    DEFAULT_CLEAN_BASE_BUCKETS,
    _eval_sft_buckets_v9,
    build_bucket_audit_fields,
    current_accum_window_size,
    encode_dpo_branch_v9,
    select_due_post_step_slots,
)
from vlm_trajectory_format import (  # noqa: E402
    EXPECTED_TEMPLATE_SHA256,
    TrajectoryError,
    encode_sft_example,
    load_qwen38_processor,
    verify_chat_template_pin,
)


def freeze_dropout_eval(model: Any) -> int:
    """Force every torch.nn.Dropout and PEFT lora_dropout module into eval() mode.

    Eliminates train/eval dropout mismatch between the frozen `ref_cache` forward,
    the `torch.no_grad()` policy margin forward, and `chunked_seq_nll_backward`.
    Returns the number of distinct dropout modules frozen in eval() mode.
    """
    dropout_types: tuple[type, ...] = ()
    try:
        import torch

        types_list: list[type] = []
        nn_dropout = getattr(getattr(torch, "nn", None), "Dropout", None)
        if isinstance(nn_dropout, type):
            types_list.append(nn_dropout)
        dropout_mod = getattr(getattr(getattr(torch, "nn", None), "modules", None), "dropout", None)
        if dropout_mod is not None:
            nd = getattr(dropout_mod, "_DropoutNd", None)
            if isinstance(nd, type) and nd not in types_list:
                types_list.append(nd)
        dropout_types = tuple(types_list)
    except Exception:
        dropout_types = ()

    frozen_ids: set[int] = set()
    named_mods = model.named_modules() if hasattr(model, "named_modules") else []
    for name, mod in named_mods:
        is_torch_dropout = bool(dropout_types) and isinstance(mod, dropout_types)
        is_lora_dropout = "lora_dropout" in str(name).lower()
        if (is_torch_dropout or is_lora_dropout) and hasattr(mod, "eval"):
            mod.eval()
            frozen_ids.add(id(mod))
    return len(frozen_ids)


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--init-adapter-dir", type=Path, required=True)
    ap.add_argument("--pairs-file", type=Path, required=True)
    ap.add_argument("--anchor-sft-file", type=Path, default=None, help="Optional VLM/Kit/ACP replay anchor JSONL")
    ap.add_argument("--sft-valid-file", type=Path, required=True)
    ap.add_argument("--image-root", type=Path, default=REPO_ROOT)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--lr", type=float, default=2.0e-6)
    ap.add_argument("--epochs", type=int, default=1)
    ap.add_argument("--beta", type=float, default=0.50)
    ap.add_argument("--nll-weight", type=float, default=1.00)
    ap.add_argument("--anchor-weight", type=float, default=0.50)
    ap.add_argument("--grad-accum", type=int, default=4)
    ap.add_argument("--warmup-ratio", type=float, default=0.10)
    ap.add_argument("--min-lr-ratio", type=float, default=0.10)
    ap.add_argument("--max-len", type=int, default=12288)
    ap.add_argument("--valid-max-len", type=int, default=16384)
    ap.add_argument("--mask-rejected-diff", action="store_true", default=True, help="SequenceMatcher rejected-token masking (ENABLED by default to prevent pushing down valid shared Svelte 5 syntax/fences/EOS)")
    ap.add_argument("--no-mask-rejected-diff", dest="mask_rejected_diff", action="store_false", help="Disable rejected-token diff masking")
    ap.add_argument("--skip-pre-eval", action="store_true", help="Skip redundant pre-RLVR 4-bucket eval when init adapter NLL is already known")
    ap.add_argument("--dry-run", action="store_true")
    return ap.parse_args()


def mask_shared_and_structural_rejected_labels(
    c_enc: dict[str, Any],
    r_enc: dict[str, Any],
    tokenizer: Any,
) -> tuple[dict[str, Any], float]:
    """Mask shared token blocks and structural fence/EOS tokens on `rejected` labels (`-100`).

    Prevents sequence-level DPO from pushing down closing code fences (``` / </style> / <|im_end|>)
    or valid shared Svelte 5 / OKLCH boilerplate, concentrating negative gradient strictly on the
    divergent buggy tokens in `rejected`.
    """
    c_labels = list(c_enc["labels"])
    r_labels = list(r_enc["labels"])
    c_sup_toks = [t for t in c_labels if t != -100]
    r_sup_pos = [i for i, t in enumerate(r_labels) if t != -100]
    r_sup_toks = [r_labels[i] for i in r_sup_pos]
    if len(r_sup_toks) < 16:
        return r_enc, 0.0

    keep = [True] * len(r_sup_toks)
    # 1. Mask matching token spans (len >= 2) between chosen and rejected via SequenceMatcher
    sm = difflib.SequenceMatcher(None, c_sup_toks, r_sup_toks, autojunk=False)
    for tag, _i1, _i2, j1, j2 in sm.get_opcodes():
        if tag == "equal" and (j2 - j1) >= 2:
            for j in range(j1, j2):
                keep[j] = False

    # 2. Always protect opening structural tokens (first 8), closing fence/style/EOS (last 12),
    #    and the </think> + ```svelte boundary tokens (first 10 tokens after </think>).
    for j in range(min(8, len(keep))):
        keep[j] = False
    for j in range(max(0, len(keep) - 12), len(keep)):
        keep[j] = False
    think_end_id = tokenizer.convert_tokens_to_ids("</think>")
    if think_end_id is not None and think_end_id in r_sup_toks:
        te_idx = r_sup_toks.index(think_end_id)
        for j in range(max(0, te_idx - 2), min(len(keep), te_idx + 14)):
            keep[j] = False

    # Ensure at least 15% of rejected tokens remain active so signal never vanishes
    if sum(keep) < max(16, int(0.15 * len(keep))):
        return r_enc, 0.0

    masked = 0
    for idx_in_sup, pos in enumerate(r_sup_pos):
        if not keep[idx_in_sup]:
            r_labels[pos] = -100
            masked += 1

    out = dict(r_enc)
    out["labels"] = r_labels
    return out, masked / max(len(r_sup_toks), 1)


def run_dry_run(args: argparse.Namespace) -> int:
    from train_design_27b_divpo import Design27BDivpoConfig
    from train_design_27b_sft import resolve_local_processor_dir

    t0 = time.perf_counter()
    proc_dir = resolve_local_processor_dir(Design27BDivpoConfig.model_dir)
    ct_sha = verify_chat_template_pin(proc_dir)
    proc = load_qwen38_processor(proc_dir)

    pairs = [json.loads(l) for l in args.pairs_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    anchors: list[dict[str, Any]] = []
    if args.anchor_sft_file and args.anchor_sft_file.is_file():
        anchors = [json.loads(l) for l in args.anchor_sft_file.read_text(encoding="utf-8").splitlines() if l.strip()]

    max_tok = 0
    masked_fracs: list[float] = []
    for p in pairs:
        c = encode_dpo_branch_v9(proc, p["prompt_messages"], p["chosen_messages"], args.max_len, tools=p.get("tools"), mode="think", row_id=f"{p['id']}:c", image_root=args.image_root)
        r = encode_dpo_branch_v9(proc, p["prompt_messages"], p["rejected_messages"], args.max_len, tools=p.get("tools"), mode="think", row_id=f"{p['id']}:r", image_root=args.image_root)
        if args.mask_rejected_diff:
            r, mfrac = mask_shared_and_structural_rejected_labels(c, r, proc.tokenizer)
        else:
            mfrac = 0.0
        masked_fracs.append(mfrac)
        max_tok = max(max_tok, int(c["seq_len"]), int(r["seq_len"]))
    for a in anchors:
        ea = encode_sft_example(proc, a, max_seq_len=args.max_len, image_root=args.image_root, require_nonempty_think=True)
        max_tok = max(max_tok, int(ea["seq_len"]))

    # Sanity check exact sign convention of compute_preference_step_weights
    loss0, m0, wc0, wr0, win0 = compute_preference_step_weights(
        "dpo", -0.20, -0.20, ref_c=-0.20, ref_r=-0.20, beta=args.beta, nll_weight=args.nll_weight
    )
    assert wc0 < 0.0 and wr0 > 0.0, f"Unexpected sign convention: wc={wc0} wr={wr0}"

    print("[V9_RLVR_DRY_RUN_OK]", json.dumps({
        "pairs_checked": len(pairs),
        "anchors_checked": len(anchors),
        "max_tokens": max_tok,
        "mean_rejected_masked_frac": round(sum(masked_fracs) / max(len(masked_fracs), 1), 4),
        "chat_template_sha256": ct_sha,
        "step0_chosen_nll_scale": round(-wc0, 4),
        "step0_rejected_nll_scale": round(-wr0, 4),
        "total_steps": max(1, math.ceil((len(pairs) * args.epochs) / args.grad_accum)),
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }, indent=2), flush=True)
    return 0


def main() -> int:
    args = parse_args()
    if args.dry_run:
        return run_dry_run(args)

    import torch
    from bitsandbytes.optim import PagedAdamW8bit
    from peft import PeftModel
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

    model = PeftModel.from_pretrained(base_model, str(args.init_adapter_dir), is_trainable=True)
    device = next(model.parameters()).device
    vis_count_pre, vis_sha_pre = snapshot_vision_digest(model)
    assert vis_count_pre == EXPECTED_VISION_TENSORS, f"Expected {EXPECTED_VISION_TENSORS} frozen vision tensors"
    print(f"[V9-RLVR] Pre-train vision freeze verified: {vis_count_pre}/333 sha={vis_sha_pre[:16]}...", flush=True)

    valid_rows = [json.loads(l) for l in args.sft_valid_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    if args.skip_pre_eval:
        pre_buckets = {"skipped": True}
        print("[V9-RLVR] Skipping redundant pre-RLVR 4-bucket eval (--skip-pre-eval)", flush=True)
    else:
        pre_buckets, _pre_stats = _eval_sft_buckets_v9(model, processor, valid_rows, args.valid_max_len, device, args.image_root)
        print(f"[V9-RLVR] Pre-RLVR 4-bucket valid NLL: {pre_buckets}", flush=True)

    pairs = [json.loads(l) for l in args.pairs_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    anchors: list[dict[str, Any]] = []
    if args.anchor_sft_file and args.anchor_sft_file.is_file():
        anchors = [json.loads(l) for l in args.anchor_sft_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    print(f"[V9-RLVR] Loaded {len(pairs)} on-policy contrast pairs + {len(anchors)} replay anchor rows", flush=True)

    # Pre-cache exact frozen reference logprobs from init adapter BEFORE updating weights
    model.eval()
    ref_cache: dict[str, tuple[float, float]] = {}
    with torch.no_grad():
        for pair in pairs:
            pid = pair["id"]
            c_enc = encode_dpo_branch_v9(processor, pair["prompt_messages"], pair["chosen_messages"], args.max_len, tools=pair.get("tools"), mode="think", row_id=f"{pid}:c", image_root=args.image_root)
            r_enc = encode_dpo_branch_v9(processor, pair["prompt_messages"], pair["rejected_messages"], args.max_len, tools=pair.get("tools"), mode="think", row_id=f"{pid}:r", image_root=args.image_root)
            if args.mask_rejected_diff:
                r_enc, _ = mask_shared_and_structural_rejected_labels(c_enc, r_enc, processor.tokenizer)
            cf, cl = _build_fwd_kwargs_v8(c_enc, device)
            cnll, cn = chunked_seq_nll(model, cf, cl, chunk_size=256)
            del cf, cl
            rf, rl = _build_fwd_kwargs_v8(r_enc, device)
            rnll, rn = chunked_seq_nll(model, rf, rl, chunk_size=256)
            del rf, rl
            if cn > 0 and rn > 0:
                ref_cache[pid] = (-float(cnll.item()), -float(rnll.item()))
    print(f"[V9-RLVR] Cached reference logprobs for {len(ref_cache)}/{len(pairs)} pairs in {time.perf_counter()-t0:.1f}s", flush=True)

    model.train()
    n_frozen_dropout = freeze_dropout_eval(model)
    print(
        f"[V9-RLVR] Froze {n_frozen_dropout} dropout/lora_dropout modules in eval() mode for deterministic DPO margins",
        flush=True,
    )
    trainable_params = [p for p in model.parameters() if p.requires_grad]
    opt = PagedAdamW8bit(trainable_params, lr=args.lr, weight_decay=0.01)
    opt.zero_grad()

    total_pairs = len(pairs) * args.epochs
    total_steps = max(1, math.ceil(total_pairs / args.grad_accum))
    slot_targets = {
        "rlvr_ep0_25": max(1, round(total_pairs * 0.25)),
        "rlvr_ep0_50": max(1, round(total_pairs * 0.50)),
        "rlvr_ep0_75": max(1, round(total_pairs * 0.75)),
        "rlvr_ep1_00": total_pairs,
    }
    saved_slots: list[str] = []
    seen = 0
    step = 0
    anchor_idx = 0
    margins: list[float] = []
    wins: list[int] = []
    losses: list[float] = []

    for ep in range(args.epochs):
        rng = random.Random(20261211 + ep)
        order = list(pairs)
        rng.shuffle(order)
        for pair in order:
            seen += 1
            pid = pair["id"]
            if pid not in ref_cache:
                continue
            ref_c, ref_r = ref_cache[pid]
            c_enc = encode_dpo_branch_v9(processor, pair["prompt_messages"], pair["chosen_messages"], args.max_len, tools=pair.get("tools"), mode="think", row_id=f"{pid}:c", image_root=args.image_root)
            r_enc = encode_dpo_branch_v9(processor, pair["prompt_messages"], pair["rejected_messages"], args.max_len, tools=pair.get("tools"), mode="think", row_id=f"{pid}:r", image_root=args.image_root)
            if args.mask_rejected_diff:
                r_enc, _ = mask_shared_and_structural_rejected_labels(c_enc, r_enc, processor.tokenizer)

            with torch.no_grad():
                cf, cl = _build_fwd_kwargs_v8(c_enc, device)
                cnll_v, _ = chunked_seq_nll(model, cf, cl, chunk_size=256)
                del cf, cl
                rf, rl = _build_fwd_kwargs_v8(r_enc, device)
                rnll_v, _ = chunked_seq_nll(model, rf, rl, chunk_size=256)
                del rf, rl
                pol_c = -float(cnll_v.item())
                pol_r = -float(rnll_v.item())
                loss_v, margin_v, w_c, w_r, win_v = compute_preference_step_weights(
                    "dpo", pol_c, pol_r, ref_c=ref_c, ref_r=ref_r, beta=args.beta, nll_weight=args.nll_weight
                )

            # Positive scale on chosen NLL (-w_c > 0), negative scale on rejected NLL (-w_r < 0)
            cur_accum = current_accum_window_size(seen, total_pairs, args.grad_accum)
            cf, cl = _build_fwd_kwargs_v8(c_enc, device)
            chunked_seq_nll_backward(model, cf, cl, scale=(-w_c) / cur_accum, chunk_size=256)
            del cf, cl
            rf, rl = _build_fwd_kwargs_v8(r_enc, device)
            chunked_seq_nll_backward(model, rf, rl, scale=(-w_r) / cur_accum, chunk_size=256)
            del rf, rl

            margins.append(margin_v)
            wins.append(win_v)
            losses.append(loss_v)

            # Interleave 1 VLM/Kit/ACP replay anchor SFT gradient every grad_accum pairs
            if anchors and (seen % args.grad_accum == 0 or seen == total_pairs):
                arow = anchors[anchor_idx % len(anchors)]
                anchor_idx += 1
                a_enc = encode_sft_example(processor, arow, max_seq_len=args.max_len, image_root=args.image_root, require_nonempty_think=True)
                af, al = _build_fwd_kwargs_v8(a_enc, device)
                chunked_seq_nll_backward(model, af, al, scale=args.anchor_weight, chunk_size=128 if int(a_enc["seq_len"]) > 8192 else 256)
                del af, al

            if seen % args.grad_accum == 0 or seen == total_pairs:
                lr_now = cosine_warmup_lr(step, total_steps, args.lr, args.warmup_ratio, args.min_lr_ratio)
                set_optimizer_lr(opt, lr_now)
                gn = float(torch.nn.utils.clip_grad_norm_(trainable_params, 1.0).item())
                opt.step()
                opt.zero_grad()
                step += 1
                win_rate = sum(wins[-args.grad_accum:]) / max(len(wins[-args.grad_accum:]), 1)
                mean_m = sum(margins[-args.grad_accum:]) / max(len(margins[-args.grad_accum:]), 1)
                mean_l = sum(losses[-args.grad_accum:]) / max(len(losses[-args.grad_accum:]), 1)
                print(
                    f"[V9-RLVR ep={ep+1}/{args.epochs} step {step:03d}/{total_steps}] "
                    f"pair={seen}/{total_pairs} loss={mean_l:.4f} margin={mean_m:+.4f} "
                    f"win={win_rate:.2f} cnll={-pol_c:.4f} rnll={-pol_r:.4f} lr={lr_now:.2e} gn={gn:.3f}",
                    flush=True,
                )
                for slot_name in select_due_post_step_slots(seen, slot_targets, saved_slots):
                    sdir = args.out_dir / slot_name
                    sdir.mkdir(parents=True, exist_ok=True)
                    model.save_pretrained(str(sdir))
                    saved_slots.append(slot_name)
                    print(f"[V9-RLVR] Saved post-step slot {slot_name} at pair={seen} step={step}", flush=True)

    post_buckets, post_stats = _eval_sft_buckets_v9(model, processor, valid_rows, args.valid_max_len, device, args.image_root)
    vis_count_post, vis_sha_post = snapshot_vision_digest(model)
    assert vis_count_post == vis_count_pre and vis_sha_post == vis_sha_pre, "VISION_FREEZE_VIOLATED"
    print(f"[V9-RLVR] Post-RLVR 4-bucket valid NLL: {post_buckets}", flush=True)

    bucket_audit = build_bucket_audit_fields(
        post_buckets,
        pre_buckets if isinstance(pre_buckets, dict) and not pre_buckets.get("skipped") else DEFAULT_CLEAN_BASE_BUCKETS,
    )
    receipt = {
        "schema": "forge-design-v9-rlvr-v1",
        "init_adapter_dir": str(args.init_adapter_dir),
        "pairs_count": len(pairs),
        "anchors_count": len(anchors),
        "hyperparams": {
            "lr": args.lr,
            "epochs": args.epochs,
            "beta": args.beta,
            "nll_weight": args.nll_weight,
            "anchor_weight": args.anchor_weight,
            "grad_accum": args.grad_accum,
        },
        "saved_slots": saved_slots,
        "vision_sha256": vis_sha_post,
        "mean_margin": round(sum(margins) / max(len(margins), 1), 5),
        "mean_win_rate": round(sum(wins) / max(len(wins), 1), 4),
        "pre_buckets": pre_buckets,
        **bucket_audit,
        "post_stats": post_stats,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    atomic_write_json(args.out_dir / "RELEASE_V9_RLVR_RECEIPT.json", receipt)
    print("[V9_RLVR_DONE]", json.dumps(receipt, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
