#!/usr/bin/env python3
"""Zero-BF16-Disk-Temp LoRA -> 6-bit MLX Quad-Stack Exporter for Forge-Design-27B.

Fuses all 400 validated LM-only LoRA matrices directly in-memory onto the pinned
Qwen/Qwen3.8-27B BF16 weights during `mlx_vlm.convert.fetch_from_hub`, avoiding
the 54 GB temporary BF16 disk staging directory while preserving 100% bit-exact
Quad-Stack export (2209 keys, 333 frozen vision, 29 unquantized MTP, exact
chat_template.jinja SHA-256).
"""
from __future__ import annotations

import argparse
import gc
import json
import math
import os
import shutil
import time
from pathlib import Path
from typing import Any

from fuse_and_export_quadstack import (
    DEFAULT_BASE_SNAPSHOT,
    EXPECTED_CT_SHA,
    load_and_validate_adapter,
    sha256_file,
)


def _map_hf_key_to_mlx_key(hf_key: str) -> str:
    # HF Qwen3.5/3.8 keys: model.language_model.layers.X... -> MLX: language_model.model.layers.X...
    if hf_key.startswith("model.language_model."):
        return "language_model.model." + hf_key[len("model.language_model."):]
    return hf_key


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base", type=Path, default=DEFAULT_BASE_SNAPSHOT)
    ap.add_argument("--adapter", type=Path, required=True)
    ap.add_argument("--soup-adapters", type=Path, nargs="*", default=[])
    ap.add_argument("--soup-weights", type=float, nargs="*", default=[])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--bits", type=int, default=6, choices=(4, 6, 8))
    ap.add_argument("--group-size", type=int, default=64)
    ap.add_argument("--skip-kl-parity", action="store_true", help="Skip post-quantization BF16 vs MLX6 KL parity check")
    ap.add_argument("--max-kl-divergence", type=float, default=0.15, help="Fail-closed KL(BF16 || MLX6) ceiling")
    args = ap.parse_args()

    if not args.base.is_dir():
        raise FileNotFoundError(f"Base snapshot not found: {args.base}")

    import mlx.core as mx
    import mlx.utils as mlx_utils
    import mlx_vlm.convert as mlx_conv
    from omlx.patches.mlx_vlm_mtp import (
        apply_mlx_vlm_mtp_patch,
        apply_mlx_vlm_mtp_runtime_patch,
        set_mtp_attach_enabled,
    )

    t_start = time.perf_counter()
    mx.set_cache_limit(2 * 1024**3)

    all_adapter_dirs = [args.adapter, *args.soup_adapters]
    if args.soup_weights:
        assert len(args.soup_weights) == len(all_adapter_dirs), "soup-weights length must match total adapters"
        w_sum = sum(args.soup_weights)
        soup_weights = [w / w_sum for w in args.soup_weights]
    else:
        soup_weights = [1.0 / len(all_adapter_dirs)] * len(all_adapter_dirs)

    loaded_adapters = []
    soup_metas = []
    for adir, sw in zip(all_adapter_dirs, soup_weights):
        apairs, ascale, ameta = load_and_validate_adapter(adir)
        print(f"[ADAPTER] Validated {ameta['num_lora_matrices']} LoRA matrices from {adir.name} (scale={ascale}, weight={sw:.4f}, visual=0, mtp=0)", flush=True)
        mlx_map = {_map_hf_key_to_mlx_key(k): (k, v) for k, v in apairs.items()}
        apairs.clear()
        loaded_adapters.append((mlx_map, ascale, sw))
        soup_metas.append({**ameta, "soup_weight": round(sw, 6)})

    adapter_meta = soup_metas[0] if len(soup_metas) == 1 else {"soup": True, "components": soup_metas}
    all_mlx_keys = sorted(set().union(*(m.keys() for m, _, _ in loaded_adapters)))
    expected_fused = len(all_mlx_keys)

    set_mtp_attach_enabled(True)
    ok_s = apply_mlx_vlm_mtp_patch()
    ok_r = apply_mlx_vlm_mtp_runtime_patch("qwen3_5")
    print(f"[PATCH] apply_mlx_vlm_mtp_patch={ok_s}, runtime_patch={ok_r}", flush=True)
    assert ok_s and ok_r, "Failed to apply oMLX mlx_vlm MTP patches"

    fuse_stats: dict[str, Any] = {}
    kl_probe_prompts = [
        "<|im_start|>user\nBuild a Svelte 5 editorial hero with OKLCH color tokens and clean GSAP $effect teardown.<|im_end|>\n<|im_start|>assistant\n<think>\n",
        "<|im_start|>user\nCreate a WebGL2 OGL shader canvas with ResizeObserver and cancelAnimationFrame cleanup.<|im_end|>\n<|im_start|>assistant\n<think>\n",
    ]
    bf16_probe_logprobs: list[Any] = []
    orig_fetch = mlx_conv.fetch_from_hub

    def fused_fetch_from_hub(model_path, lazy=True, trust_remote_code=True):
        model, config, processor = orig_fetch(model_path, lazy=lazy, trust_remote_code=trust_remote_code)
        t_f = time.perf_counter()
        flat_params = dict(mlx_utils.tree_flatten(model.parameters()))
        fused_count = 0
        sum_delta_sq = 0.0
        sum_base_sq = 0.0
        max_rel_frob = 0.0
        max_rel_frob_key = ""

        # Replace each weight in-place immediately so we NEVER hold two 50 GB copies in RAM (avoids macOS swap spikes)
        for mlx_k in all_mlx_keys:
            assert mlx_k in flat_params, f"MLX param key missing: {mlx_k}"
            w = flat_params.pop(mlx_k)
            w_f32 = w.astype(mx.float32)
            delta = None
            hf_k = mlx_k
            for mlx_map, ascale, sw in loaded_adapters:
                if mlx_k not in mlx_map:
                    continue
                hf_k, (a_np, b_np) = mlx_map.pop(mlx_k)
                a_mx = mx.array(a_np, dtype=mx.float32)
                b_mx = mx.array(b_np, dtype=mx.float32)
                d_part = (b_mx @ a_mx) * (ascale * sw)
                delta = d_part if delta is None else (delta + d_part)
                del a_mx, b_mx, d_part, a_np, b_np
            assert delta is not None
            base_sq = float(mx.sum(w_f32 * w_f32).item())
            delta_sq = float(mx.sum(delta * delta).item())
            rel_frob = math.sqrt(delta_sq / max(base_sq, 1e-12))
            sum_base_sq += base_sq
            sum_delta_sq += delta_sq
            if rel_frob > max_rel_frob:
                max_rel_frob = rel_frob
                max_rel_frob_key = hf_k
            w_fused = (w_f32 + delta).astype(mx.bfloat16)
            mx.eval(w_fused)
            model.load_weights([(mlx_k, w_fused)], strict=False)
            del w, w_f32, delta, w_fused
            fused_count += 1
            if fused_count % 32 == 0:
                gc.collect()
                mx.clear_cache()

        assert fused_count == expected_fused, f"Expected {expected_fused} fused, got {fused_count}"
        flat_params.clear()
        del flat_params
        gc.collect()
        mx.clear_cache()
        global_frob = math.sqrt(sum_delta_sq / max(sum_base_sq, 1e-12))
        fuse_stats.update({
            "fused_matrices": fused_count,
            "global_frobenius_rel_drift": round(global_frob, 6),
            "max_layer_frobenius_rel_drift": round(max_rel_frob, 6),
            "max_layer_frobenius_key": max_rel_frob_key,
            "fuse_elapsed_s": round(time.perf_counter() - t_f, 2),
        })
        print(f"[FUSE_MEM] Done: {json.dumps(fuse_stats)}", flush=True)
        if not args.skip_kl_parity:
            tok = getattr(processor, "tokenizer", processor)
            lm = getattr(model, "language_model", model)
            for ptxt in kl_probe_prompts:
                ids = mx.array([tok.encode(ptxt, add_special_tokens=False)], dtype=mx.int32)
                out = lm(ids)
                logits = out.logits if hasattr(out, "logits") else out
                last_logits = logits[0, -1, :].astype(mx.float32)
                lse = mx.logsumexp(last_logits)
                lp = last_logits - lse
                mx.eval(lp)
                bf16_probe_logprobs.append(lp)
                del ids, out, logits, last_logits
            mx.clear_cache()
        return model, config, processor

    mlx_staging = args.out.parent / f".{args.out.name}.mlx_staging.{os.getpid()}"
    if mlx_staging.exists():
        shutil.rmtree(mlx_staging)

    def quant_predicate(path: str, module) -> bool | dict:
        if path.startswith("vision_tower"):
            return False
        if path.endswith("mtp.fc"):
            return False
        if not hasattr(module, "to_quantized"):
            return False
        return True

    mlx_conv.fetch_from_hub = fused_fetch_from_hub
    try:
        t_conv = time.perf_counter()
        mlx_conv.convert(
            hf_path=str(args.base),
            mlx_path=str(mlx_staging),
            quantize=True,
            q_group_size=args.group_size,
            q_bits=args.bits,
            quant_predicate=quant_predicate,
        )
        conv_elapsed = round(time.perf_counter() - t_conv, 2)

        for fname in ("chat_template.jinja", "preprocessor_config.json", "video_preprocessor_config.json", "generation_config.json"):
            src_f = args.base / fname
            dst_f = mlx_staging / fname
            if src_f.is_file() and not dst_f.exists():
                shutil.copy2(src_f, dst_f)

        ct_sha = sha256_file(mlx_staging / "chat_template.jinja")
        assert ct_sha == EXPECTED_CT_SHA, f"chat_template.jinja SHA mismatch: {ct_sha}"

        idx_path = mlx_staging / "model.safetensors.index.json"
        wmap = json.loads(idx_path.read_text(encoding="utf-8"))["weight_map"]
        keys = list(wmap.keys())
        vis_keys = [k for k in keys if k.startswith("vision_tower.")]
        mtp_keys = [k for k in keys if ".mtp." in k or k.startswith("mtp.")]
        mtp_fc_scales = [k for k in keys if k.endswith("mtp.fc.scales")]
        cfg = json.loads((mlx_staging / "config.json").read_text(encoding="utf-8"))
        mtp_cfg = (cfg.get("text_config") or {}).get("mtp_num_hidden_layers", 0)

        print(
            f"[AUDIT] total_keys={len(keys)} | vision_keys={len(vis_keys)} | mtp_keys={len(mtp_keys)} "
            f"| mtp_fc_quantized={bool(mtp_fc_scales)} | mtp_num_hidden_layers={mtp_cfg}",
            flush=True,
        )
        assert len(vis_keys) == 333, f"Expected 333 vision_tower keys, got {len(vis_keys)}"
        assert len(mtp_keys) == 29, f"Expected 29 MTP weights, got {len(mtp_keys)}"
        assert not mtp_fc_scales, "mtp.fc must remain unquantized BF16"
        assert mtp_cfg == 1, f"Expected mtp_num_hidden_layers=1, got {mtp_cfg}"

        kl_parity: dict[str, Any] = {"skipped": bool(args.skip_kl_parity)}
        if not args.skip_kl_parity and bf16_probe_logprobs:
            from mlx_vlm.utils import load as mlx_vlm_load

            q_model, q_proc = mlx_vlm_load(str(mlx_staging), trust_remote_code=True)
            q_tok = getattr(q_proc, "tokenizer", q_proc)
            q_lm = getattr(q_model, "language_model", q_model)
            kls: list[float] = []
            top1_matches = 0
            for ptxt, lp_bf16 in zip(kl_probe_prompts, bf16_probe_logprobs):
                ids = mx.array([q_tok.encode(ptxt, add_special_tokens=False)], dtype=mx.int32)
                out = q_lm(ids)
                logits = out.logits if hasattr(out, "logits") else out
                last_logits = logits[0, -1, :].astype(mx.float32)
                lp_q = last_logits - mx.logsumexp(last_logits)
                p_bf16 = mx.exp(lp_bf16)
                kl_val = float(mx.sum(p_bf16 * (lp_bf16 - lp_q)).item())
                top1_same = int(mx.argmax(lp_bf16).item()) == int(mx.argmax(lp_q).item())
                kls.append(max(0.0, kl_val))
                if top1_same:
                    top1_matches += 1
                del ids, out, logits, last_logits, lp_q, p_bf16
            del q_model, q_proc, q_lm
            gc.collect()
            mx.clear_cache()
            mean_kl = round(sum(kls) / max(len(kls), 1), 6)
            max_kl = round(max(kls), 6)
            kl_parity = {
                "skipped": False,
                "probes": len(kls),
                "mean_kl": mean_kl,
                "max_kl": max_kl,
                "top1_agreement": round(top1_matches / max(len(kls), 1), 4),
                "max_kl_ceiling": args.max_kl_divergence,
                "passed": max_kl <= args.max_kl_divergence,
            }
            print(f"[KL_PARITY] {json.dumps(kl_parity)}", flush=True)
            assert kl_parity["passed"], f"MLX6_KL_PARITY_FAILED: max_kl={max_kl} > {args.max_kl_divergence}"

        receipt = {
            "base_snapshot": str(args.base),
            "adapter": adapter_meta,
            "fusion": fuse_stats,
            "kl_parity": kl_parity,
            "out_dir": str(args.out),
            "bits": args.bits,
            "group_size": args.group_size,
            "total_keys": len(keys),
            "vision_tensors": len(vis_keys),
            "mtp_tensors": len(mtp_keys),
            "mtp_fc_unquantized": True,
            "mtp_num_hidden_layers": mtp_cfg,
            "chat_template_sha256": ct_sha,
            "convert_elapsed_s": conv_elapsed,
            "total_elapsed_s": round(time.perf_counter() - t_start, 2),
        }
        (mlx_staging / "MTP_VISION_EXPORT_RECEIPT.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")

        if args.out.exists():
            shutil.rmtree(args.out)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        mlx_staging.rename(args.out)
        print(f"[DONE] {json.dumps(receipt, indent=2)}", flush=True)
        return 0
    finally:
        mlx_conv.fetch_from_hub = orig_fetch
        if mlx_staging.exists():
            shutil.rmtree(mlx_staging, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
