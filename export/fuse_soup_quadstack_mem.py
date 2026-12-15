#!/usr/bin/env python3
"""Exact Full-Rank Weight-Space Model Soup -> 6-bit MLX Quad-Stack Exporter.

Computes W_fused = W_base + sum_i weight_i * (B_i @ A_i) * scale_i in float32
directly in-memory onto the pinned Qwen/Qwen3.8-27B BF16 weights (replacing each
weight in-place to avoid macOS swap spikes), preserving 100% bit-exact Quad-Stack
invariants (2209 keys, 333 frozen vision, 29 unquantized MTP, exact chat_template SHA).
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
    if hf_key.startswith("model.language_model."):
        return "language_model.model." + hf_key[len("model.language_model."):]
    return hf_key


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base", type=Path, default=DEFAULT_BASE_SNAPSHOT)
    ap.add_argument("--adapters", type=Path, nargs="+", required=True)
    ap.add_argument("--weights", type=float, nargs="+", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--bits", type=int, default=6, choices=(4, 6, 8))
    ap.add_argument("--group-size", type=int, default=64)
    args = ap.parse_args()

    assert len(args.adapters) == len(args.weights) and len(args.adapters) >= 2
    w_sum = sum(args.weights)
    norm_weights = [w / w_sum for w in args.weights]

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

    loaded = []
    adapter_metas = []
    for adir, w in zip(args.adapters, norm_weights):
        pairs, scale, meta = load_and_validate_adapter(adir)
        mlx_map = {_map_hf_key_to_mlx_key(k): (k, v) for k, v in pairs.items()}
        pairs.clear()
        loaded.append((mlx_map, scale, w))
        meta["soup_weight"] = round(w, 6)
        adapter_metas.append(meta)
        print(f"[SOUP] Loaded {adir.name}: {meta['num_lora_matrices']} matrices, w={w:.4f}, scale={scale}", flush=True)

    all_mlx_keys = sorted(set().union(*(m.keys() for m, _, _ in loaded)))
    expected_fused = len(all_mlx_keys)

    set_mtp_attach_enabled(True)
    assert apply_mlx_vlm_mtp_patch() and apply_mlx_vlm_mtp_runtime_patch("qwen3_5")

    fuse_stats: dict[str, Any] = {}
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

        for mlx_k in all_mlx_keys:
            assert mlx_k in flat_params, f"Missing MLX key: {mlx_k}"
            w_base = flat_params.pop(mlx_k)
            w_f32 = w_base.astype(mx.float32)
            delta_total = None
            hf_k_ref = mlx_k
            for mlx_map, scale, sw in loaded:
                if mlx_k not in mlx_map:
                    continue
                hf_k_ref, (a_np, b_np) = mlx_map.pop(mlx_k)
                a_mx = mx.array(a_np, dtype=mx.float32)
                b_mx = mx.array(b_np, dtype=mx.float32)
                d = (b_mx @ a_mx) * (scale * sw)
                delta_total = d if delta_total is None else (delta_total + d)
                del a_mx, b_mx, d, a_np, b_np
            assert delta_total is not None
            base_sq = float(mx.sum(w_f32 * w_f32).item())
            delta_sq = float(mx.sum(delta_total * delta_total).item())
            rel_frob = math.sqrt(delta_sq / max(base_sq, 1e-12))
            sum_base_sq += base_sq
            sum_delta_sq += delta_sq
            if rel_frob > max_rel_frob:
                max_rel_frob = rel_frob
                max_rel_frob_key = hf_k_ref
            w_fused = (w_f32 + delta_total).astype(mx.bfloat16)
            mx.eval(w_fused)
            model.load_weights([(mlx_k, w_fused)], strict=False)
            del w_base, w_f32, delta_total, w_fused
            fused_count += 1
            if fused_count % 32 == 0:
                gc.collect()
                mx.clear_cache()

        assert fused_count == expected_fused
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
        print(f"[SOUP_FUSE] Done: {json.dumps(fuse_stats)}", flush=True)
        return model, config, processor

    mlx_staging = args.out.parent / f".{args.out.name}.mlx_staging.{os.getpid()}"
    if mlx_staging.exists():
        shutil.rmtree(mlx_staging)

    def quant_predicate(path: str, module) -> bool | dict:
        if path.startswith("vision_tower") or path.endswith("mtp.fc"):
            return False
        return hasattr(module, "to_quantized")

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
        wm = json.loads(idx_path.read_text())["weight_map"]
        v_keys = [k for k in wm if k.startswith("vision_tower.")]
        m_keys = [k for k in wm if ".mtp." in k or k.startswith("mtp.")]
        mtp_fc_q = any(k.endswith("mtp.fc.scales") for k in wm)
        cfg_data = json.loads((mlx_staging / "config.json").read_text())
        mtp_layers = cfg_data.get("text_config", {}).get("mtp_num_hidden_layers", 0)
        print(f"[AUDIT] total_keys={len(wm)} | vision_keys={len(v_keys)} | mtp_keys={len(m_keys)} | mtp_fc_quantized={mtp_fc_q} | mtp_num_hidden_layers={mtp_layers}", flush=True)
        assert len(v_keys) == 333 and len(m_keys) == 29 and not mtp_fc_q and mtp_layers == 1

        receipt = {
            "schema": "forge-design-v9-soup-export-v1",
            "base_snapshot": str(args.base),
            "adapters": adapter_metas,
            "fusion": fuse_stats,
            "out_dir": str(args.out),
            "bits": args.bits,
            "group_size": args.group_size,
            "total_keys": len(wm),
            "vision_tensors": len(v_keys),
            "mtp_tensors": len(m_keys),
            "mtp_fc_unquantized": not mtp_fc_q,
            "mtp_num_hidden_layers": mtp_layers,
            "chat_template_sha256": ct_sha,
            "convert_elapsed_s": conv_elapsed,
            "total_elapsed_s": round(time.perf_counter() - t_start, 2),
        }
        (mlx_staging / "MTP_VISION_EXPORT_RECEIPT.json").write_text(json.dumps(receipt, indent=2) + "\n")
        if args.out.exists():
            shutil.rmtree(args.out)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(mlx_staging), str(args.out))
        print(f"[DONE] {json.dumps(receipt, indent=2)}", flush=True)
        return 0
    finally:
        mlx_conv.fetch_from_hub = orig_fetch
        if mlx_staging.exists():
            shutil.rmtree(mlx_staging, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
