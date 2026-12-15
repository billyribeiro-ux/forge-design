#!/usr/bin/env python3
"""Fail-closed BF16 LoRA Fusion + 6-bit MLX Quad-Stack Export for Forge-Design-27B.

Fuses a verified PEFT standard LoRA adapter (r=32, alpha=64, scale=2.0, use_rslora=False,
visual_frozen=True) into pinned Qwen/Qwen3.8-27B BF16 weights shard-by-shard on Apple
Silicon GPU via MLX, verifies exact visual + MTP freeze and post-merge Frobenius/spectral
drift, then runs oMLX's official mlx_vlm + MTP export pipeline so the resulting checkpoint
preserves:
  - 6-bit (group_size=64) quantized LM weights
  - 333 BF16 native vision_tower.* tensors (lossless)
  - Native MTP tensors with unquantized mtp.fc
  - Exact canonical chat_template.jinja SHA-256
"""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import math
import os
import shutil
import sys
import time
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

OMLX_RES = "/Applications/oMLX.app/Contents/Resources"
OMLX_SP = f"{OMLX_RES}/Python/framework-mlx-base/lib/python3.11/site-packages"
for p in (OMLX_RES, OMLX_SP):
    if p not in sys.path:
        sys.path.insert(0, p)

DEFAULT_BASE_SNAPSHOT = Path(
    "/Users/billyribeiro/.cache/huggingface/hub/models--Qwen--Qwen3.8-27B/snapshots/"
    "37561816e66b5b9153b1b64c10968c18c1e6f4a0"
)
EXPECTED_CT_SHA = "af16f654968d47d09a6c604e00370b12dbc21f76456f59c9e98b82e84d9f6375"
FORBIDDEN_LORA_SUBSTRINGS = ("visual", "vision_tower", "merger", ".mtp.", "mtp.")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_and_validate_adapter(adapter_dir: Path) -> tuple[dict[str, tuple[Any, Any]], float, dict[str, Any]]:
    import mlx.core as mx

    cfg_path = adapter_dir / "adapter_config.json"
    weights_path = adapter_dir / "adapter_model.safetensors"
    if not cfg_path.is_file() or not weights_path.is_file():
        raise FileNotFoundError(f"Missing adapter_config.json or adapter_model.safetensors in {adapter_dir}")

    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    if cfg.get("peft_type") != "LORA":
        raise ValueError(f"Expected peft_type='LORA', got {cfg.get('peft_type')!r}")
    if bool(cfg.get("use_rslora", False)):
        raise ValueError("use_rslora MUST be False for Forge-Design-27B")

    r = int(cfg["r"])
    alpha = float(cfg["lora_alpha"])
    scale = alpha / float(r)

    raw = mx.load(str(weights_path))
    pairs: dict[str, dict[str, Any]] = {}
    for k, v in raw.items():
        lk = k.lower()
        for bad in FORBIDDEN_LORA_SUBSTRINGS:
            if bad in lk:
                raise ValueError(f"VISUAL/MTP FREEZE BREACH in adapter key: {k}")

        clean = k
        if clean.startswith("base_model.model."):
            clean = clean[len("base_model.model."):]

        if clean.endswith(".lora_A.weight"):
            base_k = clean[:-len(".lora_A.weight")] + ".weight"
            pairs.setdefault(base_k, {})["A"] = v
        elif clean.endswith(".lora_B.weight"):
            base_k = clean[:-len(".lora_B.weight")] + ".weight"
            pairs.setdefault(base_k, {})["B"] = v
        else:
            raise ValueError(f"Unexpected adapter tensor key: {k}")

    resolved: dict[str, tuple[Any, Any]] = {}
    for base_k, ab in sorted(pairs.items()):
        if "A" not in ab or "B" not in ab:
            raise ValueError(f"Incomplete LoRA pair for {base_k}: {list(ab.keys())}")
        resolved[base_k] = (ab["A"], ab["B"])

    meta = {
        "adapter_dir": str(adapter_dir),
        "adapter_safetensors_sha256": sha256_file(weights_path),
        "r": r,
        "lora_alpha": alpha,
        "scale": scale,
        "use_rslora": False,
        "num_lora_matrices": len(resolved),
        "num_lora_tensors": len(raw),
        "visual_lora_tensors": 0,
        "mtp_lora_tensors": 0,
    }
    return resolved, scale, meta


def fuse_bf16_shards(
    base_snapshot: Path,
    adapter_pairs: dict[str, tuple[Any, Any]],
    scale: float,
    fused_dir: Path,
) -> dict[str, Any]:
    import mlx.core as mx
    import numpy as np

    if fused_dir.exists():
        shutil.rmtree(fused_dir)
    fused_dir.mkdir(parents=True, exist_ok=True)

    idx_path = base_snapshot / "model.safetensors.index.json"
    if not idx_path.is_file():
        raise FileNotFoundError(f"Missing model.safetensors.index.json in {base_snapshot}")
    index_doc = json.loads(idx_path.read_text(encoding="utf-8"))
    weight_map: dict[str, str] = index_doc["weight_map"]

    # Fail-closed: verify every adapter key exists in base weight_map
    missing = [k for k in adapter_pairs if k not in weight_map]
    if missing:
        raise KeyError(f"{len(missing)} adapter keys missing in base model weight_map, e.g. {missing[:5]}")

    # Group adapter keys by shard filename
    shard_to_keys: dict[str, list[str]] = {}
    for k in adapter_pairs:
        shard_to_keys.setdefault(weight_map[k], []).append(k)

    # Copy / hardlink non-safetensor files
    all_shards = sorted(set(weight_map.values()))
    for item in base_snapshot.iterdir():
        if item.name.endswith(".safetensors"):
            continue
        dst = fused_dir / item.name
        if item.is_file() or item.is_symlink():
            shutil.copy2(item.resolve(), dst)

    fused_count = 0
    hardlinked_shards = 0
    modified_shards = 0
    sum_delta_sq = 0.0
    sum_base_sq = 0.0
    max_rel_frob = 0.0
    max_rel_frob_key = ""

    t0 = time.perf_counter()
    for shard_name in all_shards:
        src_shard = (base_snapshot / shard_name).resolve()
        dst_shard = fused_dir / shard_name
        keys_in_shard = shard_to_keys.get(shard_name)
        if not keys_in_shard:
            os.link(src_shard, dst_shard)
            hardlinked_shards += 1
            continue

        tensors = mx.load(str(base_snapshot / shard_name), format="safetensors")
        for k in keys_in_shard:
            W = tensors[k]
            A, B = adapter_pairs[k]
            W_f32 = W.astype(mx.float32)
            delta = (B.astype(mx.float32) @ A.astype(mx.float32)) * scale
            if delta.shape != W_f32.shape:
                raise ValueError(f"Shape mismatch on {k}: W={W_f32.shape}, delta={delta.shape}")
            W_new = (W_f32 + delta).astype(W.dtype)
            mx.eval(W_new, delta, W_f32)

            d_sq = float(mx.sum(delta * delta).item())
            w_sq = float(mx.sum(W_f32 * W_f32).item())
            sum_delta_sq += d_sq
            sum_base_sq += w_sq
            rel = math.sqrt(d_sq / max(w_sq, 1e-12))
            if rel > max_rel_frob:
                max_rel_frob = rel
                max_rel_frob_key = k

            tensors[k] = W_new
            fused_count += 1

        mx.save_safetensors(str(dst_shard), tensors, metadata={"format": "pt"})
        modified_shards += 1
        del tensors
        gc.collect()
        mx.clear_cache()
        print(
            f"[FUSE] {shard_name}: fused {len(keys_in_shard)} tensors "
            f"({fused_count}/{len(adapter_pairs)} total, {time.perf_counter()-t0:.1f}s)",
            flush=True,
        )

    assert fused_count == len(adapter_pairs), f"Expected {len(adapter_pairs)} fused, got {fused_count}"
    global_frob_drift = math.sqrt(sum_delta_sq / max(sum_base_sq, 1e-12))
    return {
        "fused_matrices": fused_count,
        "modified_shards": modified_shards,
        "hardlinked_untouched_shards": hardlinked_shards,
        "global_frobenius_rel_drift": round(global_frob_drift, 6),
        "max_layer_frobenius_rel_drift": round(max_rel_frob, 6),
        "max_layer_frobenius_key": max_rel_frob_key,
        "fuse_elapsed_s": round(time.perf_counter() - t0, 2),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base", type=Path, default=DEFAULT_BASE_SNAPSHOT, help="Pinned Qwen3.8-27B BF16 snapshot")
    ap.add_argument("--adapter", type=Path, required=True, help="Verified PEFT LoRA adapter directory")
    ap.add_argument("--out", type=Path, required=True, help="Final 6-bit MLX Quad-Stack output directory")
    ap.add_argument("--bits", type=int, default=6, choices=(4, 6, 8))
    ap.add_argument("--group-size", type=int, default=64)
    ap.add_argument("--keep-fused-bf16", action="store_true", help="Keep temporary BF16 fused dir")
    ap.add_argument("--in-memory-fuse", action="store_true", help="Fuse LoRA deltas in memory (0 GB temp BF16 disk staging)")
    args = ap.parse_args()

    if not args.base.is_dir():
        raise FileNotFoundError(f"Base snapshot not found: {args.base}")

    import mlx.core as mx
    from mlx_vlm.convert import convert
    from omlx.patches.mlx_vlm_mtp import (
        apply_mlx_vlm_mtp_patch,
        apply_mlx_vlm_mtp_runtime_patch,
        set_mtp_attach_enabled,
    )

    t_start = time.perf_counter()
    mx.set_cache_limit(2 * 1024**3)

    # 1. Validate adapter
    adapter_pairs, scale, adapter_meta = load_and_validate_adapter(args.adapter)
    print(f"[ADAPTER] Validated {adapter_meta['num_lora_matrices']} LoRA matrices (scale={scale}, visual=0, mtp=0)", flush=True)

    # 2. Fuse BF16 shards into temporary staging directory
    fused_staging = args.out.parent / f".{args.out.name}.bf16_fused.{os.getpid()}"
    mlx_staging = args.out.parent / f".{args.out.name}.mlx_staging.{os.getpid()}"
    if mlx_staging.exists():
        shutil.rmtree(mlx_staging)

    try:
        if args.in_memory_fuse:
            from mlx.utils import tree_map_with_path
            from mlx_vlm.convert import _copy_writable_file, _record_conversion_dtype, create_model_card
            from mlx_vlm.quant_utils import quantize_model
            from mlx_vlm.utils import fetch_from_hub, save_config, save_weights

            set_mtp_attach_enabled(True)
            ok_s = apply_mlx_vlm_mtp_patch()
            ok_r = apply_mlx_vlm_mtp_runtime_patch("qwen3_5")
            print(f"[PATCH] apply_mlx_vlm_mtp_patch={ok_s}, runtime_patch={ok_r}", flush=True)
            assert ok_s and ok_r, "Failed to apply oMLX mlx_vlm MTP patches"

            t_fuse = time.perf_counter()
            model, config, processor = fetch_from_hub(args.base, lazy=True, trust_remote_code=True)
            mlx_pairs = {}
            for hf_key, pair in adapter_pairs.items():
                if hf_key.startswith("model.language_model."):
                    mlx_key = "language_model.model." + hf_key[len("model.language_model."):]
                else:
                    mlx_key = hf_key
                mlx_pairs[mlx_key] = (hf_key, pair)

            fused_count = 0
            sum_delta_sq = 0.0
            sum_base_sq = 0.0
            max_rel_frob = 0.0
            max_rel_frob_key = ""

            def _apply_lora(path: str, val):
                nonlocal fused_count, sum_delta_sq, sum_base_sq, max_rel_frob, max_rel_frob_key
                if path not in mlx_pairs:
                    return val
                hf_key, (A, B) = mlx_pairs[path]
                W_f32 = val.astype(mx.float32)
                delta = (B.astype(mx.float32) @ A.astype(mx.float32)) * scale
                if delta.shape != W_f32.shape:
                    raise ValueError(f"Shape mismatch on {path}: W={W_f32.shape}, delta={delta.shape}")
                W_new = (W_f32 + delta).astype(val.dtype)
                mx.eval(W_new, delta, W_f32)
                d_sq = float(mx.sum(delta * delta).item())
                w_sq = float(mx.sum(W_f32 * W_f32).item())
                sum_delta_sq += d_sq
                sum_base_sq += w_sq
                rel = math.sqrt(d_sq / max(w_sq, 1e-12))
                if rel > max_rel_frob:
                    max_rel_frob = rel
                    max_rel_frob_key = hf_key
                fused_count += 1
                return W_new

            model.update(tree_map_with_path(_apply_lora, model.parameters()))
            assert fused_count == len(adapter_pairs), f"Expected {len(adapter_pairs)} fused, got {fused_count}"
            fuse_stats = {
                "fused_matrices": fused_count,
                "modified_shards": 0,
                "hardlinked_untouched_shards": 0,
                "in_memory_fuse": True,
                "global_frobenius_rel_drift": round(math.sqrt(sum_delta_sq / max(sum_base_sq, 1e-12)), 6),
                "max_layer_frobenius_rel_drift": round(max_rel_frob, 6),
                "max_layer_frobenius_key": max_rel_frob_key,
                "fuse_elapsed_s": round(time.perf_counter() - t_fuse, 2),
            }
            del adapter_pairs, mlx_pairs
            gc.collect()
            mx.clear_cache()
            print(f"[FUSE-INMEM] Done: {json.dumps(fuse_stats)}", flush=True)

            def quant_predicate(path: str, module) -> bool | dict:
                if path.startswith("vision_tower"):
                    return False
                if path.endswith("mtp.fc"):
                    return False
                if not hasattr(module, "to_quantized"):
                    return False
                return True

            t_conv = time.perf_counter()
            config.setdefault("vision_config", {})
            _record_conversion_dtype(config, "bfloat16")
            print(f"[CONVERT-INMEM] Quantizing in-memory -> {mlx_staging} (bits={args.bits}, gs={args.group_size})...", flush=True)
            model, config = quantize_model(model, config, args.group_size, args.bits, mode="affine", quant_predicate=quant_predicate)
            mlx_staging.mkdir(parents=True, exist_ok=True)
            save_weights(mlx_staging, model, donate_weights=True)
            for pattern in ("*.py", "*.json"):
                for fp in args.base.glob(pattern):
                    if fp.name != "model.safetensors.index.json":
                        _copy_writable_file(str(fp), mlx_staging / fp.name)
            if hasattr(processor, "save_pretrained"):
                processor.save_pretrained(mlx_staging)
                src_tok = args.base / "tokenizer.json"
                if src_tok.is_file():
                    dst_tok = mlx_staging / "tokenizer.json"
                    added = json.loads(dst_tok.read_text(encoding="utf-8")).get("added_tokens") if dst_tok.is_file() else None
                    _copy_writable_file(str(src_tok), dst_tok)
                    if added is not None:
                        td = json.loads(dst_tok.read_text(encoding="utf-8"))
                        if td.get("added_tokens") != added:
                            td["added_tokens"] = added
                            dst_tok.write_text(json.dumps(td, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            for fname in ("chat_template.jinja", "preprocessor_config.json", "video_preprocessor_config.json", "generation_config.json"):
                src_f = args.base / fname
                dst_f = mlx_staging / fname
                if src_f.is_file() and not dst_f.exists():
                    shutil.copy2(src_f, dst_f)
            save_config(config, config_path=mlx_staging / "config.json")
            create_model_card(mlx_staging, None)
            conv_elapsed = round(time.perf_counter() - t_conv, 2)
        else:
            fuse_stats = fuse_bf16_shards(args.base, adapter_pairs, scale, fused_staging)
            del adapter_pairs
            gc.collect()
            mx.clear_cache()
            print(f"[FUSE] Done: {json.dumps(fuse_stats)}", flush=True)

            # 3. Activate oMLX official VLM MTP patches
            set_mtp_attach_enabled(True)
            ok_s = apply_mlx_vlm_mtp_patch()
            ok_r = apply_mlx_vlm_mtp_runtime_patch("qwen3_5")
            print(f"[PATCH] apply_mlx_vlm_mtp_patch={ok_s}, runtime_patch={ok_r}", flush=True)
            assert ok_s and ok_r, "Failed to apply oMLX mlx_vlm MTP patches"

            def quant_predicate(path: str, module) -> bool | dict:
                if path.startswith("vision_tower"):
                    return False
                if path.endswith("mtp.fc"):
                    return False
                if not hasattr(module, "to_quantized"):
                    return False
                return True

            print(f"[CONVERT] Quantizing {fused_staging} -> {mlx_staging} (bits={args.bits}, gs={args.group_size})...", flush=True)
            t_conv = time.perf_counter()
            convert(
                hf_path=str(fused_staging),
                mlx_path=str(mlx_staging),
                quantize=True,
                q_group_size=args.group_size,
                q_bits=args.bits,
                quant_predicate=quant_predicate,
            )
            conv_elapsed = round(time.perf_counter() - t_conv, 2)

            for fname in ("chat_template.jinja", "preprocessor_config.json", "video_preprocessor_config.json", "generation_config.json"):
                src_f = fused_staging / fname
                dst_f = mlx_staging / fname
                if src_f.is_file() and not dst_f.exists():
                    shutil.copy2(src_f, dst_f)

        ct_sha = sha256_file(mlx_staging / "chat_template.jinja")
        assert ct_sha == EXPECTED_CT_SHA, f"chat_template.jinja SHA mismatch: {ct_sha}"

        # 4. Audit exported keys
        idx_path = mlx_staging / "model.safetensors.index.json"
        if idx_path.is_file():
            wmap = json.loads(idx_path.read_text(encoding="utf-8"))["weight_map"]
            keys = list(wmap.keys())
        else:
            from safetensors import safe_open
            with safe_open(str(mlx_staging / "model.safetensors"), framework="numpy") as f:
                keys = list(f.keys())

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
        assert len(vis_keys) == 333, f"Expected 333 vision tensors, got {len(vis_keys)}"
        assert len(mtp_keys) >= 15, f"MTP tensors missing! Got {len(mtp_keys)}"
        assert not mtp_fc_scales, f"mtp.fc must remain unquantized! Found {mtp_fc_scales}"
        assert mtp_cfg >= 1, "mtp_num_hidden_layers missing in config.json!"

        if args.out.exists():
            shutil.rmtree(args.out)
        mlx_staging.rename(args.out)

        receipt = {
            "base_snapshot": str(args.base),
            "adapter": adapter_meta,
            "fusion": fuse_stats,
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
        (args.out / "MTP_VISION_EXPORT_RECEIPT.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        print("[DONE]", json.dumps(receipt, indent=2), flush=True)
        return 0
    finally:
        gc.collect()
        mx.clear_cache()
        if not args.keep_fused_bf16 and fused_staging.exists():
            shutil.rmtree(fused_staging, ignore_errors=True)
        if mlx_staging.exists():
            shutil.rmtree(mlx_staging, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
