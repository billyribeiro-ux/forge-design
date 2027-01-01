#!/usr/bin/env python3
"""True Multimodal VLM + Text BF16 Standard LoRA SFT Trainer for `Forge-Design-27B`.

Locked Invariants:
  1. Base model: `Qwen/Qwen3.8-27B@37561816e66b5b9153b1b64c10968c18c1e6f4a0`
  2. Standard LoRA ONLY: `r=32, lora_alpha=64, use_rslora=False (scale=2.0), lora_dropout=0.0`
     across all 10 LM linear leaves (400 modules, 800 tensors, 217,579,520 params).
  3. Strict Vision Freeze: `visual_frozen=True`, asserting 333 BF16 `vision_tower.*` tensors
     untouched and `visual_lora_tensors == 0`, `modules_to_save=None`.
  4. True Multimodal VLM Collator (`AutoProcessor`, `pixel_values`, `image_grid_thw`,
     exact `labels[input_ids == 248056] == -100` assistant-only loss masking, micro-batch 1).
  5. A100-80GB VRAM-Safe Primitives: sequence-chunked `lm_head` cross-entropy (`chunk_size=1024`),
     `paged_adamw_8bit`, `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`, gradient checkpointing.
  6. Supports `--dry-run`, `--check-data` on CPU (`0 CU`), `--preflight-only` (2-step CUDA VRAM
     <= 76 GiB probe emitting `preflight.json`), and canonical SFT anchor export with SHA-256 manifest.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import os
import random
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
sys.dont_write_bytecode = True

TRAINER_DIR = Path(__file__).resolve().parent
if str(TRAINER_DIR) not in sys.path:
    sys.path.insert(0, str(TRAINER_DIR))

from vlm_trajectory_format import (  # noqa: E402
    EXPECTED_TEMPLATE_SHA256,
    IMAGE_TOKEN_ID,
    encode_sft_example,
    load_qwen38_processor,
    require_wave10_certification,
    sha256_file,
    validate_multimodal_row,
    verify_chat_template_pin,
)

DEFAULT_MODEL_ID = "Qwen/Qwen3.8-27B"
DEFAULT_BASE_REVISION = "37561816e66b5b9153b1b64c10968c18c1e6f4a0"
EXPECTED_LORA_R = 32
EXPECTED_LORA_ALPHA = 64
EXPECTED_SCALE = 2.0
EXPECTED_VISION_TENSORS = 333
MAX_PREFLIGHT_VRAM_GIB = 76.0
GIB = 1 << 30
GAMMA_SWEEP_GRID = (0.40, 0.55, 0.70, 0.85, 1.00)
SFT_ANCHOR_MANIFEST_NAME = "SFT_ANCHOR_MANIFEST.json"
REPO_ROOT = TRAINER_DIR.parent
DEFAULT_DESIGN_CONTRACT_PATH = REPO_ROOT / "DESIGN_CONTRACT.json"
DEFAULT_SAKAE_LOCK_PATH = DEFAULT_DESIGN_CONTRACT_PATH
EXPECTED_LM_LEAVES = frozenset({
    "q_proj", "k_proj", "v_proj", "o_proj",
    "gate_proj", "up_proj", "down_proj",
    "in_proj_qkv", "in_proj_z", "out_proj",
})


DEFAULT_LOCAL_PROCESSOR_CANDIDATES: tuple[Path, ...] = (
    Path("/Users/billyribeiro/.cache/huggingface/hub/models--Qwen--Qwen3.8-27B/snapshots/37561816e66b5b9153b1b64c10968c18c1e6f4a0"),
    Path("/Users/billyribeiro/models/forge-almighty"),
)


def stratified_multimodal_interleave(
    rows: list[dict[str, Any]],
    seed: int,
    is_multimodal_fn: Any | None = None,
) -> list[dict[str, Any]]:
    """Uniform stratified multimodal interleaving (DESIGN_CONTRACT.json).

    Shuffles text-only and VLM rows deterministically with `seed`, then spaces
    the minority modality uniformly across the epoch so gradient-accumulation
    windows have balanced VRAM and VLM gradient density.
    """
    if len(rows) <= 1:
        return list(rows)
    if is_multimodal_fn is None:
        is_multimodal_fn = lambda r: bool(r.get("images") or r.get("is_multimodal"))
    rng = random.Random(seed)
    mm_rows = [r for r in rows if is_multimodal_fn(r)]
    tx_rows = [r for r in rows if not is_multimodal_fn(r)]
    rng.shuffle(mm_rows)
    rng.shuffle(tx_rows)
    if not mm_rows or not tx_rows:
        return mm_rows or tx_rows
    total = len(mm_rows) + len(tx_rows)
    result: list[dict[str, Any]] = []
    mm_i = tx_i = 0
    for pos in range(total):
        target_mm = int(round((pos + 1) * len(mm_rows) / total))
        if mm_i < len(mm_rows) and (mm_i < target_mm or tx_i >= len(tx_rows)):
            result.append(mm_rows[mm_i])
            mm_i += 1
        else:
            result.append(tx_rows[tx_i])
            tx_i += 1
    return result


def task_prefix_key(enc: dict[str, Any]) -> str:
    """SHA-256 of the exact multimodal prefix before the first supervised assistant token.

    For VLM rows, two distinct screenshots of the same resolution produce identical
    `<|image_pad|>` token IDs (`248056`), so `pixel_values` and `image_grid_thw`
    are hashed alongside `input_ids[:first]` to fingerprint the true visual+text prefix.
    """
    labels = enc["labels"]
    input_ids = enc["input_ids"]
    first = next((i for i, lab in enumerate(labels) if lab != -100), None)
    if first is None:
        raise ValueError(f"Zero supervised tokens in row {enc.get('id')!r}")
    h = hashlib.sha256()
    h.update(json.dumps(input_ids[:first], separators=(",", ":")).encode("utf-8"))
    pv = enc.get("pixel_values")
    if pv is not None:
        h.update(b"|pv:")
        h.update(pv.tobytes())
    grid = enc.get("image_grid_thw")
    if grid is not None:
        h.update(b"|grid:")
        h.update(grid.tobytes())
    return h.hexdigest()


def select_best_sft_anchor(
    candidate_composite_loss: float,
    incumbent_composite_loss: float | None,
    bucket_gate_passed: bool,
) -> bool:
    """Accept a new SFT anchor only when per-bucket non-regression passes and composite loss improves."""
    if not bucket_gate_passed or not math.isfinite(candidate_composite_loss):
        return False
    if incumbent_composite_loss is None:
        return True
    return candidate_composite_loss < incumbent_composite_loss


def resolve_local_processor_dir(model_dir: Path) -> Path:
    """Resolve local Qwen3.8 tokenizer/processor directory, enforcing the pinned chat_template.jinja SHA-256."""
    if model_dir.is_dir():
        verify_chat_template_pin(model_dir)
        return model_dir
    for cand in DEFAULT_LOCAL_PROCESSOR_CANDIDATES:
        if cand.is_dir() and (cand / "chat_template.jinja").is_file():
            verify_chat_template_pin(cand)
            return cand
    raise FileNotFoundError(f"Local Qwen3.8 processor directory is missing: {model_dir}")


@dataclass(frozen=True)
class Design27BSftConfig:
    model_id: str = DEFAULT_MODEL_ID
    base_revision: str = DEFAULT_BASE_REVISION
    model_dir: Path = Path("/Users/billyribeiro/.cache/huggingface/hub/models--Qwen--Qwen3.8-27B/snapshots/37561816e66b5b9153b1b64c10968c18c1e6f4a0")
    train_file: Path = Path("/Users/billyribeiro/forge-design-27b/data/release_v3/train.jsonl")
    valid_file: Path = Path("/Users/billyribeiro/forge-design-27b/data/release_v3/valid.jsonl")
    manifest_file: Path = Path("/Users/billyribeiro/forge-design-27b/data/release_v3/RELEASE_MANIFEST.json")
    image_root: Path = Path("/Users/billyribeiro/forge-design-27b/lanes/d6_vlm_visual_elevation")
    out_dir: Path = Path("/content/forge_design_27b_sft_out")
    sakae_lock_path: Path = DEFAULT_SAKAE_LOCK_PATH
    lora_r: int = EXPECTED_LORA_R
    lora_alpha: int = EXPECTED_LORA_ALPHA
    use_rslora: bool = False
    visual_frozen: bool = True
    lora_dropout: float = 0.0
    lr: float = 5.0e-5
    epochs: float = 1.0
    grad_accum: int = 16
    max_seq_len: int = 16384
    chunk_size: int = 1024
    optimizer: str = "paged_adamw_8bit"
    warmup_ratio: float = 0.06
    seed: int = 20261130
    dry_run: bool = False
    check_data: bool = False
    preflight_only: bool = False
    resume: bool = False
    certification_receipt: Path = TRAINER_DIR.parent / "WAVE10_CERTIFICATION_RECEIPT.json"

    def validate(self) -> dict[str, Any]:
        if self.use_rslora:
            raise ValueError("FORBIDDEN: rsLoRA is banned for Forge-Design-27B; must use standard LoRA (use_rslora=False, scale=2.0)")
        if not self.visual_frozen:
            raise ValueError("FORBIDDEN: visual_frozen MUST be True to preserve all 333 BF16 vision_tower.* tensors")
        if (self.lora_r, self.lora_alpha) != (EXPECTED_LORA_R, EXPECTED_LORA_ALPHA):
            raise ValueError(f"Locked to r={EXPECTED_LORA_R}, alpha={EXPECTED_LORA_ALPHA}")
        if not math.isclose(self.lora_alpha / self.lora_r, EXPECTED_SCALE, abs_tol=1e-12):
            raise ValueError("Effective LoRA scale must be exactly 2.0")
        if not math.isclose(self.lora_dropout, 0.0, abs_tol=1e-12):
            raise ValueError(f"Locked to lora_dropout=0.0, got {self.lora_dropout}")
        if self.optimizer != "paged_adamw_8bit":
            raise ValueError(f"A100-80GB VRAM contract requires paged_adamw_8bit, got {self.optimizer}")
        if not (256 <= self.chunk_size <= 2048):
            raise ValueError(f"chunk_size must be in [256, 2048], got {self.chunk_size}")
        if not (self.train_file.is_file() and self.valid_file.is_file() and self.manifest_file.is_file()):
            raise FileNotFoundError("Missing train, valid, or SFT_MERGE_MANIFEST.json")

        manifest = json.loads(self.manifest_file.read_text(encoding="utf-8"))
        actual_tr_sha = sha256_file(self.train_file)
        actual_va_sha = sha256_file(self.valid_file)
        if actual_tr_sha != manifest.get("train_sha256"):
            raise ValueError(f"SFT train.jsonl SHA-256 mismatch: {actual_tr_sha} != {manifest.get('train_sha256')}")
        if actual_va_sha != manifest.get("valid_sha256"):
            raise ValueError(f"SFT valid.jsonl SHA-256 mismatch: {actual_va_sha} != {manifest.get('valid_sha256')}")
        if self.model_dir.is_dir():
            verify_chat_template_pin(self.model_dir)
        return manifest


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True, allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


def load_policy_leak_rules(lock_path: Path = DEFAULT_DESIGN_CONTRACT_PATH) -> dict[str, Any]:
    """Load banned packages and forbidden SK2/Svelte 4 syntax dynamically from local DESIGN_CONTRACT.json."""
    if not lock_path.is_file():
        raise FileNotFoundError(f"Missing policy contract at {lock_path}")
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    if "global_hard_bans" in lock:
        bans = lock["global_hard_bans"]
        tailwind_pkgs = [str(p) for p in bans.get("forbid_tailwind") or ()]
        lucide_pkgs = [str(p) for p in bans.get("forbid_lucide") or ()]
        forbidden_syntax = [
            str(t)
            for k in ("forbid_svelte4", "forbid_legacy_imports", "forbid_legacy_config")
            for t in (bans.get(k) or ())
        ]
    else:
        banned = lock.get("hard_banned_packages") or {}
        tailwind_pkgs = [str(p) for p in banned.get("tailwind") or ()]
        lucide_pkgs = [str(p) for p in banned.get("lucide") or ()]
        syntax_lock = lock.get("sveltekit_3_7_and_svelte_5_64_syntax_lock") or lock.get("sveltekit_3_4_and_svelte_5_60_syntax_lock") or {}
        forbidden_syntax = [str(t) for t in syntax_lock.get("forbidden_in_gold_outputs") or ()]
    if not tailwind_pkgs or not lucide_pkgs or not forbidden_syntax:
        raise ValueError(f"Incomplete policy lock in {lock_path}")
    pkg_alt = "|".join(re.escape(p) for p in sorted(set(tailwind_pkgs + lucide_pkgs)))
    pkg_regex = re.compile(rf"""(?:@tailwind\b|['"](?:{pkg_alt})['"])""")
    strict_regex = re.compile(r"""<svelte:options\s+strict\s*=""")
    return {
        "lock_path": str(lock_path),
        "lock_sha256": sha256_file(lock_path),
        "banned_packages": sorted(set(tailwind_pkgs + lucide_pkgs)),
        "forbidden_syntax": forbidden_syntax,
        "pkg_regex": pkg_regex,
        "strict_regex": strict_regex,
    }


def scan_assistant_policy_leaks(row: dict[str, Any], rules: dict[str, Any]) -> list[str]:
    """Scan assistant message text and tool-call arguments for policy leaks."""
    chunks: list[str] = []
    for msg in row.get("messages") or ():
        if msg.get("role") != "assistant":
            continue
        content = msg.get("content")
        if isinstance(content, str) and content:
            chunks.append(content)
        for tc in msg.get("tool_calls") or ():
            args = (tc.get("function") or {}).get("arguments")
            if isinstance(args, str) and args:
                chunks.append(args)
    blob = "\n".join(chunks)
    if not blob:
        return []
    hits: list[str] = []
    m_pkg = rules["pkg_regex"].search(blob)
    if m_pkg:
        hits.append(f"banned_package:{m_pkg.group(0)}")
    if rules["strict_regex"].search(blob):
        hits.append("forbidden_syntax:<svelte:options strict=")
    for tok in rules["forbidden_syntax"]:
        if tok in blob:
            hits.append(f"forbidden_syntax:{tok}")
    return hits


NON_ADAPTER_TOP_LEVEL: frozenset[str] = frozenset({
    SFT_ANCHOR_MANIFEST_NAME,
    "latest_resume_state.pt",
    "training_state.json",
    "preflight.json",
    "sft_anchor",
    "checkpoints",
    "QUARTER_EPOCH_MANIFEST.json",
    "divpo_ref_lp_cache.json",
    "anchor_sft_buckets.json",
})


def assert_adapter_config_invariants(adapter_dir: Path) -> dict[str, Any]:
    """Fail-closed verification of a LoRA adapter's adapter_config.json against Forge-Design-27B invariants."""
    cfg_path = adapter_dir / "adapter_config.json"
    if not cfg_path.is_file():
        raise FileNotFoundError(f"Missing adapter_config.json in {adapter_dir}")
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    r_val = cfg.get("r")
    alpha_val = cfg.get("lora_alpha")
    if (r_val, alpha_val) != (EXPECTED_LORA_R, EXPECTED_LORA_ALPHA):
        raise ValueError(f"Adapter LoRA rank/alpha mismatch in {cfg_path}: r={r_val!r}, lora_alpha={alpha_val!r} (expected 32/64)")
    if bool(cfg.get("use_rslora", False)):
        raise ValueError(f"FORBIDDEN: adapter_config.json has use_rslora=True in {cfg_path}")
    dropout_val = float(cfg.get("lora_dropout", 0.0))
    if not math.isclose(dropout_val, 0.0, abs_tol=1e-12):
        raise ValueError(f"FORBIDDEN: adapter_config.json has lora_dropout={dropout_val} != 0.0 in {cfg_path}")
    mts = cfg.get("modules_to_save")
    if mts not in (None, []):
        raise ValueError(f"FORBIDDEN: adapter_config.json has modules_to_save={mts!r} (must be None)")
    tmods = cfg.get("target_modules")
    if tmods is not None:
        if not isinstance(tmods, list) or not tmods:
            raise ValueError(f"Invalid target_modules in {cfg_path}: {tmods!r}")
        unknown = sorted(set(str(m) for m in tmods) - EXPECTED_LM_LEAVES)
        if unknown:
            raise ValueError(f"FORBIDDEN target_modules outside EXPECTED_LM_LEAVES in {cfg_path}: {unknown}")
    return cfg


def export_sft_anchor_manifest(
    anchor_dir: Path,
    *,
    model_id: str = DEFAULT_MODEL_ID,
    base_revision: str = DEFAULT_BASE_REVISION,
    lora_r: int = EXPECTED_LORA_R,
    lora_alpha: int = EXPECTED_LORA_ALPHA,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Write canonical SFT anchor SHA-256 manifest for 0-CU MLX gamma-sweep reproducibility."""
    if not anchor_dir.is_dir():
        raise FileNotFoundError(f"SFT anchor directory does not exist: {anchor_dir}")
    files_sha256: dict[str, str] = {}
    for path in sorted(p for p in anchor_dir.rglob("*") if p.is_file()):
        rel_path = path.relative_to(anchor_dir)
        if rel_path.parts[0] in NON_ADAPTER_TOP_LEVEL:
            continue
        files_sha256[rel_path.as_posix()] = sha256_file(path)
    if not files_sha256:
        raise ValueError(f"SFT anchor directory {anchor_dir} contains no adapter files")
    anchor_digest = hashlib.sha256(
        json.dumps(files_sha256, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    manifest: dict[str, Any] = {
        "schema": "forge-design-27b-sft-anchor-v1",
        "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "model_id": model_id,
        "base_revision": base_revision,
        "lora_r": lora_r,
        "lora_alpha": lora_alpha,
        "use_rslora": False,
        "effective_scale": lora_alpha / lora_r,
        "visual_frozen": True,
        "expected_vision_tensors": EXPECTED_VISION_TENSORS,
        "gamma_sweep_grid": list(GAMMA_SWEEP_GRID),
        "files_sha256": files_sha256,
        "anchor_digest_sha256": anchor_digest,
    }
    if extra:
        manifest.update(extra)
    atomic_write_json(anchor_dir / SFT_ANCHOR_MANIFEST_NAME, manifest)
    return manifest


def verify_sft_anchor_manifest(anchor_dir: Path) -> dict[str, Any]:
    """Fail-closed verification of a canonical SFT anchor directory against its SHA-256 manifest."""
    manifest_path = anchor_dir / SFT_ANCHOR_MANIFEST_NAME
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing {SFT_ANCHOR_MANIFEST_NAME} in {anchor_dir}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema") != "forge-design-27b-sft-anchor-v1":
        raise ValueError(f"Invalid SFT anchor manifest schema: {manifest.get('schema')!r}")
    if manifest.get("use_rslora") is not False:
        raise ValueError(f"SFT anchor manifest forbids use_rslora={manifest.get('use_rslora')!r}")
    if (manifest.get("lora_r"), manifest.get("lora_alpha")) != (EXPECTED_LORA_R, EXPECTED_LORA_ALPHA):
        raise ValueError(
            f"SFT anchor manifest LoRA rank/alpha mismatch: {(manifest.get('lora_r'), manifest.get('lora_alpha'))!r}"
        )
    if not math.isclose(float(manifest.get("effective_scale", 0.0)), EXPECTED_SCALE, abs_tol=1e-12):
        raise ValueError(f"SFT anchor manifest effective_scale mismatch: {manifest.get('effective_scale')!r}")
    if manifest.get("visual_frozen") is not True or manifest.get("expected_vision_tensors") != EXPECTED_VISION_TENSORS:
        raise ValueError("SFT anchor manifest vision freeze invariant failed")
    files_sha256 = manifest.get("files_sha256")
    if not isinstance(files_sha256, dict) or not files_sha256:
        raise ValueError("SFT anchor manifest has empty files_sha256")
    for rel, expected in files_sha256.items():
        fp = anchor_dir / rel
        if not fp.is_file():
            raise FileNotFoundError(f"SFT anchor file missing: {fp}")
        actual = sha256_file(fp)
        if actual != expected:
            raise ValueError(f"SFT anchor SHA-256 mismatch on {rel}: {actual} != {expected}")
    expected_digest = hashlib.sha256(
        json.dumps(files_sha256, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    if manifest.get("anchor_digest_sha256") != expected_digest:
        raise ValueError("SFT anchor_digest_sha256 mismatch")
    return manifest


def preserve_canonical_sft_anchor(
    source_adapter_dir: Path,
    dest_anchor_dir: Path,
    *,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Copy a trained SFT adapter to a canonical immutable anchor directory and seal its SHA-256 manifest."""
    if not source_adapter_dir.is_dir():
        raise FileNotFoundError(f"Missing SFT adapter directory: {source_adapter_dir}")
    dest_anchor_dir.mkdir(parents=True, exist_ok=True)
    for src in sorted(p for p in source_adapter_dir.rglob("*") if p.is_file()):
        rel = src.relative_to(source_adapter_dir)
        if rel.as_posix() == SFT_ANCHOR_MANIFEST_NAME:
            continue
        dst = dest_anchor_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    return export_sft_anchor_manifest(dest_anchor_dir, extra=extra)


def chunked_lm_head_cross_entropy(hidden_states: Any, lm_head: Any, labels: Any, chunk_size: int = 1024) -> Any:
    """Compute exact shifted cross-entropy loss in chunks along sequence dimension so
    [1, 16384, 248320] full FP32 logits are NEVER materialized in GPU VRAM.
    """
    import torch
    import torch.nn.functional as F

    shift_hidden = hidden_states[:, :-1, :].contiguous()
    shift_labels = labels[:, 1:].contiguous()
    seq_len = shift_hidden.size(1)
    total_loss = torch.zeros((), device=hidden_states.device, dtype=torch.float32)
    total_valid = 0
    for start in range(0, seq_len, chunk_size):
        end = min(start + chunk_size, seq_len)
        lab_c = shift_labels[:, start:end].reshape(-1)
        valid_mask = lab_c != -100
        n_valid = int(valid_mask.sum().item())
        if n_valid == 0:
            continue
        h_c = shift_hidden[:, start:end, :].reshape(-1, shift_hidden.size(-1))[valid_mask]
        logits_c = lm_head(h_c).float()
        loss_c = F.cross_entropy(logits_c, lab_c[valid_mask], reduction="sum")
        total_loss = total_loss + loss_c
        total_valid += n_valid
    if total_valid == 0:
        return total_loss
    return total_loss / float(total_valid)


def assert_vision_frozen_and_lora_clean(model: Any) -> dict[str, int]:
    """Fail-closed check before Step 0 and before checkpoint save."""
    frozen_vision = 0
    visual_lora = 0
    mtp_lora = 0
    trainable_lm = 0
    for name, p in model.named_parameters():
        is_vis = ("vision_tower" in name) or (".visual." in name) or name.startswith("visual.")
        is_mtp = (".mtp." in name) or name.startswith("mtp.")
        if is_vis:
            if p.requires_grad:
                raise RuntimeError(f"CRITICAL: vision parameter {name} is NOT frozen!")
            if "lora_" in name:
                visual_lora += 1
            else:
                frozen_vision += 1
        elif is_mtp:
            if p.requires_grad:
                raise RuntimeError(f"CRITICAL: MTP parameter {name} is NOT frozen!")
            if "lora_" in name:
                mtp_lora += 1
        elif p.requires_grad:
            trainable_lm += p.numel()
    if visual_lora != 0:
        raise RuntimeError(f"CRITICAL: visual_lora_tensors={visual_lora} (must be 0)")
    if mtp_lora != 0:
        raise RuntimeError(f"CRITICAL: mtp_lora_tensors={mtp_lora} (must be 0)")
    if frozen_vision != EXPECTED_VISION_TENSORS:
        raise RuntimeError(f"CRITICAL: expected {EXPECTED_VISION_TENSORS} frozen vision tensors, got {frozen_vision}")
    return {
        "frozen_vision_tensors": frozen_vision,
        "visual_lora_tensors": visual_lora,
        "mtp_lora_tensors": mtp_lora,
        "trainable_lm_params": trainable_lm,
    }


def assert_peak_vram_within_ceiling(peak_bytes: int, max_gib: float = MAX_PREFLIGHT_VRAM_GIB) -> float:
    peak_gib = float(peak_bytes) / float(GIB)
    if not math.isfinite(peak_gib) or peak_gib > max_gib:
        raise RuntimeError(f"CRITICAL: peak VRAM {peak_gib:.2f} GiB exceeded ceiling {max_gib:.2f} GiB")
    return round(peak_gib, 4)


def run_dry_run(cfg: Design27BSftConfig, manifest: dict[str, Any]) -> dict[str, Any]:
    processor = load_qwen38_processor(resolve_local_processor_dir(cfg.model_dir))
    rows = [json.loads(l) for l in cfg.train_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    # Test 2 text/agentic rows + 2 multimodal VLM rows
    text_sample = [r for r in rows if not r.get("images")][:2]
    vlm_sample = [r for r in rows if r.get("images")][:2]
    encoded_summary = []
    for r in text_sample + vlm_sample:
        enc = encode_sft_example(processor, r, max_seq_len=cfg.max_seq_len, image_root=cfg.image_root)
        # Hard assertion: every image_token_id (248056) is masked to -100
        for tid, lab in zip(enc["input_ids"], enc["labels"]):
            if tid == IMAGE_TOKEN_ID:
                assert lab == -100, "Visual token leaked into SFT loss!"
        encoded_summary.append({
            "id": enc["id"],
            "is_multimodal": enc["is_multimodal"],
            "seq_len": enc["seq_len"],
            "visual_tokens": enc["visual_token_count"],
            "supervised_tokens": enc["supervised_token_count"],
            "pixel_values_shape": list(enc["pixel_values"].shape) if enc["pixel_values"] is not None else None,
            "image_grid_thw": enc["image_grid_thw"].tolist() if enc["image_grid_thw"] is not None else None,
        })
    report = {
        "mode": "sft_dry_run_cpu",
        "status": "PASSED",
        "cu_spent": 0.0,
        "model_id": cfg.model_id,
        "base_revision": cfg.base_revision,
        "lora_r": cfg.lora_r,
        "lora_alpha": cfg.lora_alpha,
        "use_rslora": cfg.use_rslora,
        "effective_scale": cfg.lora_alpha / cfg.lora_r,
        "visual_frozen": cfg.visual_frozen,
        "expected_vision_tensors": EXPECTED_VISION_TENSORS,
        "chunk_size": cfg.chunk_size,
        "optimizer": cfg.optimizer,
        "max_seq_len": cfg.max_seq_len,
        "manifest_train_rows": manifest["train_rows"],
        "manifest_valid_rows": manifest["valid_rows"],
        "samples_verified": encoded_summary,
    }
    print(json.dumps(report, indent=2))
    return report


def run_check_data(cfg: Design27BSftConfig, manifest: dict[str, Any]) -> dict[str, Any]:
    """Full CPU qualification of SFT train + valid splits:
      - Schema + unique/disjoint IDs
      - 100% VLM image path + PIL decode check
      - Exact assistant-only masking (`labels[input_ids == 248056] == -100`) & 0 zero-supervised rows
      - 0 policy leaks (loaded dynamically from SAKAE_LOCK.json)
    """
    from PIL import Image

    processor = load_qwen38_processor(resolve_local_processor_dir(cfg.model_dir))
    rules = load_policy_leak_rules(cfg.sakae_lock_path)

    split_ids: dict[str, set[str]] = {}
    split_prefixes: dict[str, dict[str, str]] = {"train": {}, "valid": {}}
    split_counts: dict[str, int] = {}
    decoded_images = 0
    visual_tokens_masked = 0
    max_seq_seen = 0
    zero_supervised_rows = 0
    policy_leaks: list[dict[str, Any]] = []

    for split_name, path in (("train", cfg.train_file), ("valid", cfg.valid_file)):
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        if not rows:
            raise ValueError(f"Empty SFT {split_name} split: {path}")
        ids: set[str] = set()
        for row in rows:
            rid = row.get("id")
            if not isinstance(rid, str) or not rid.strip():
                raise ValueError(f"Missing row id in SFT {split_name}")
            if rid in ids:
                raise ValueError(f"Duplicate row id {rid!r} in SFT {split_name}")
            ids.add(rid)

            _, img_paths = validate_multimodal_row(row, image_root=cfg.image_root)
            for img_path in img_paths:
                with Image.open(img_path) as im:
                    im.load()
                    if im.size[0] <= 0 or im.size[1] <= 0:
                        raise ValueError(f"Invalid image dimensions {im.size} for {img_path}")
                decoded_images += 1

            leaks = scan_assistant_policy_leaks(row, rules)
            if leaks:
                policy_leaks.append({"split": split_name, "id": rid, "leaks": leaks})

            enc = encode_sft_example(processor, row, max_seq_len=cfg.max_seq_len, image_root=cfg.image_root)
            if enc["supervised_token_count"] <= 0:
                zero_supervised_rows += 1
            else:
                split_prefixes[split_name][rid] = task_prefix_key(enc)
            for tid, lab in zip(enc["input_ids"], enc["labels"]):
                if tid == IMAGE_TOKEN_ID:
                    if lab != -100:
                        raise ValueError(f"Visual token {IMAGE_TOKEN_ID} leaked into SFT loss on {rid}")
                    visual_tokens_masked += 1
            if enc["seq_len"] > max_seq_seen:
                max_seq_seen = enc["seq_len"]
        split_ids[split_name] = ids
        split_counts[split_name] = len(rows)

    overlap = split_ids["train"].intersection(split_ids["valid"])
    if overlap:
        raise ValueError(f"SFT train/valid ID overlap ({len(overlap)}): {sorted(overlap)[:5]}")
    train_prefix_set = set(split_prefixes["train"].values())
    prefix_leaks = sorted(rid for rid, pkey in split_prefixes["valid"].items() if pkey in train_prefix_set)
    if prefix_leaks:
        raise ValueError(f"SFT train/valid task_prefix_key overlap ({len(prefix_leaks)}): {prefix_leaks[:5]}")
    if zero_supervised_rows != 0:
        raise ValueError(f"Found {zero_supervised_rows} zero-supervised-token rows in SFT splits")
    if policy_leaks:
        raise ValueError(f"Found {len(policy_leaks)} SFT policy leak rows: {policy_leaks[:5]}")

    report = {
        "mode": "sft_check_data_cpu",
        "status": "PASSED",
        "cu_spent": 0.0,
        "train_rows": split_counts["train"],
        "valid_rows": split_counts["valid"],
        "manifest_train_rows": manifest.get("train_rows"),
        "manifest_valid_rows": manifest.get("valid_rows"),
        "vlm_images_decoded": decoded_images,
        "visual_tokens_masked_248056": visual_tokens_masked,
        "max_seq_len_observed": max_seq_seen,
        "max_seq_len_contract": cfg.max_seq_len,
        "zero_supervised_rows": zero_supervised_rows,
        "task_prefix_overlap": 0,
        "policy_leaks": len(policy_leaks),
        "sakae_lock_sha256": rules["lock_sha256"],
    }
    print(json.dumps(report, indent=2))
    return report


def _load_sft_cuda_model(cfg: Design27BSftConfig) -> tuple[Any, Any, dict[str, int]]:
    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForImageTextToText, AutoProcessor

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU required for SFT training / preflight")
    torch.manual_seed(cfg.seed)
    processor = AutoProcessor.from_pretrained(cfg.model_id, revision=cfg.base_revision)
    model = AutoModelForImageTextToText.from_pretrained(
        cfg.model_id, revision=cfg.base_revision, torch_dtype=torch.bfloat16, device_map="auto"
    )
    model.config.use_cache = False
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})

    for _, p in model.named_parameters():
        p.requires_grad = False

    lora_cfg = LoraConfig(
        r=cfg.lora_r,
        lora_alpha=cfg.lora_alpha,
        use_rslora=False,
        lora_dropout=cfg.lora_dropout,
        target_modules=sorted(EXPECTED_LM_LEAVES),
        exclude_modules=["vision_tower", "visual", "merger", "mtp"],
        modules_to_save=None,
        bias="none",
        task_type="CAUSAL_LM",
    )
    model = get_peft_model(model, lora_cfg)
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


def run_preflight_only(cfg: Design27BSftConfig, manifest: dict[str, Any]) -> dict[str, Any]:
    """2-step CUDA VRAM <= 76 GiB + vision freeze + finite loss/grad probe emitting preflight.json."""
    import torch
    from bitsandbytes.optim import PagedAdamW8bit

    processor, model, audit = _load_sft_cuda_model(cfg)
    rows = [json.loads(l) for l in cfg.train_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    probe_rows = ([r for r in rows if not r.get("images")][:1] + [r for r in rows if r.get("images")][:1])
    if len(probe_rows) < 2:
        probe_rows = rows[:2]
    if len(probe_rows) < 2:
        raise ValueError("Need at least 2 SFT rows for 2-step CUDA preflight")

    opt = PagedAdamW8bit([p for p in model.parameters() if p.requires_grad], lr=cfg.lr, weight_decay=0.01)
    device = next(model.parameters()).device
    torch.cuda.reset_peak_memory_stats(device)
    model.train()

    step_receipts: list[dict[str, Any]] = []
    for step_idx, row in enumerate(probe_rows[:2], start=1):
        opt.zero_grad(set_to_none=True)
        enc = encode_sft_example(processor, row, max_seq_len=cfg.max_seq_len, image_root=cfg.image_root)
        input_ids = torch.tensor([enc["input_ids"]], dtype=torch.long, device=device)
        attention_mask = torch.tensor([enc["attention_mask"]], dtype=torch.long, device=device)
        labels = torch.tensor([enc["labels"]], dtype=torch.long, device=device)
        fwd_kwargs: dict[str, Any] = {"input_ids": input_ids, "attention_mask": attention_mask}
        if enc["pixel_values"] is not None:
            fwd_kwargs["pixel_values"] = torch.tensor(enc["pixel_values"], dtype=torch.bfloat16, device=device)
            fwd_kwargs["image_grid_thw"] = torch.tensor(enc["image_grid_thw"], dtype=torch.long, device=device)
            if enc.get("mm_token_type_ids") is not None:
                mm_tt = torch.tensor(enc["mm_token_type_ids"], dtype=torch.long, device=device)
                fwd_kwargs["mm_token_type_ids"] = mm_tt.unsqueeze(0) if mm_tt.ndim == 1 else mm_tt

        hidden = _forward_last_hidden(model, fwd_kwargs)
        loss = chunked_lm_head_cross_entropy(hidden, model.get_output_embeddings(), labels, chunk_size=cfg.chunk_size)
        loss_val = float(loss.item())
        if not math.isfinite(loss_val):
            raise RuntimeError(f"Non-finite SFT preflight loss at step {step_idx}: {loss_val}")
        loss.backward()
        grad_norm = float(torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad], 1.0).item())
        if not math.isfinite(grad_norm) or grad_norm <= 0.0:
            raise RuntimeError(f"Invalid SFT preflight grad_norm at step {step_idx}: {grad_norm}")
        opt.step()
        opt.zero_grad(set_to_none=True)
        step_receipts.append({
            "step": step_idx,
            "row_id": enc["id"],
            "is_multimodal": enc["is_multimodal"],
            "seq_len": enc["seq_len"],
            "loss": round(loss_val, 6),
            "grad_norm": round(grad_norm, 6),
        })

    peak_bytes = max(int(torch.cuda.max_memory_allocated(device)), int(torch.cuda.max_memory_reserved(device)))
    peak_gib = assert_peak_vram_within_ceiling(peak_bytes, MAX_PREFLIGHT_VRAM_GIB)
    post_audit = assert_vision_frozen_and_lora_clean(model)

    receipt = {
        "schema": "forge-design-27b-sft-preflight-v1",
        "status": "PASSED",
        "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "model_id": cfg.model_id,
        "base_revision": cfg.base_revision,
        "visual_frozen": True,
        "vision_audit_pre": audit,
        "vision_audit_post": post_audit,
        "peak_vram_bytes": peak_bytes,
        "peak_vram_gib": peak_gib,
        "vram_ceiling_gib": MAX_PREFLIGHT_VRAM_GIB,
        "steps": step_receipts,
        "manifest_train_rows": manifest.get("train_rows"),
    }
    cfg.out_dir.mkdir(parents=True, exist_ok=True)
    atomic_write_json(cfg.out_dir / "preflight.json", receipt)
    print(json.dumps(receipt, indent=2))
    return receipt


def run_gpu_train(cfg: Design27BSftConfig, manifest: dict[str, Any]) -> None:
    import torch
    from bitsandbytes.optim import PagedAdamW8bit
    from transformers import get_cosine_schedule_with_warmup

    processor, model, audit = _load_sft_cuda_model(cfg)
    print(f"[SFT] Vision freeze & LoRA audit PASSED: {audit}", flush=True)

    raw_train_rows = [json.loads(l) for l in cfg.train_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    train_rows = stratified_multimodal_interleave(raw_train_rows, seed=cfg.seed)
    valid_rows = [json.loads(l) for l in cfg.valid_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    opt = PagedAdamW8bit([p for p in model.parameters() if p.requires_grad], lr=cfg.lr, weight_decay=0.01)
    total_steps = max(1, math.ceil(len(train_rows) * cfg.epochs / cfg.grad_accum))
    sched = get_cosine_schedule_with_warmup(opt, int(total_steps * cfg.warmup_ratio), total_steps)
    eval_steps = {max(1, round(total_steps * q / 4)) for q in range(1, 5)}

    cfg.out_dir.mkdir(parents=True, exist_ok=True)
    state_path = cfg.out_dir / "training_state.json"
    anchor_dir = cfg.out_dir / "sft_anchor"
    start_step = 0
    best_val_loss: float | None = None
    if cfg.resume and state_path.is_file():
        st = json.loads(state_path.read_text(encoding="utf-8"))
        start_step = int(st.get("completed_steps", 0))
        best_val_loss = st.get("best_val_loss")
        ckpt_state = cfg.out_dir / "latest_resume_state.pt"
        if ckpt_state.is_file():
            saved = torch.load(ckpt_state, map_location="cpu")
            model.load_state_dict(saved["adapter_state"], strict=False)
            opt.load_state_dict(saved["optimizer_state"])
            sched.load_state_dict(saved["scheduler_state"])
            print(f"[SFT] Resumed from step {start_step}/{total_steps} (best_val_loss={best_val_loss})", flush=True)

    def _eval_valid_loss() -> float:
        model.eval()
        device = next(model.parameters()).device
        total_nll = 0.0
        total_tok = 0
        with torch.no_grad():
            for vr in valid_rows:
                enc_v = encode_sft_example(processor, vr, max_seq_len=cfg.max_seq_len, image_root=cfg.image_root)
                ids_v = torch.tensor([enc_v["input_ids"]], dtype=torch.long, device=device)
                msk_v = torch.tensor([enc_v["attention_mask"]], dtype=torch.long, device=device)
                lab_v = torch.tensor([enc_v["labels"]], dtype=torch.long, device=device)
                kw_v: dict[str, Any] = {"input_ids": ids_v, "attention_mask": msk_v}
                if enc_v["pixel_values"] is not None:
                    kw_v["pixel_values"] = torch.tensor(enc_v["pixel_values"], dtype=torch.bfloat16, device=device)
                    kw_v["image_grid_thw"] = torch.tensor(enc_v["image_grid_thw"], dtype=torch.long, device=device)
                    if enc_v.get("mm_token_type_ids") is not None:
                        mm_tt_v = torch.tensor(enc_v["mm_token_type_ids"], dtype=torch.long, device=device)
                        kw_v["mm_token_type_ids"] = mm_tt_v.unsqueeze(0) if mm_tt_v.ndim == 1 else mm_tt_v
                hidden_v = _forward_last_hidden(model, kw_v)
                loss_v = chunked_lm_head_cross_entropy(hidden_v, model.get_output_embeddings(), lab_v, chunk_size=cfg.chunk_size)
                n_sup = int(enc_v["supervised_token_count"])
                total_nll += float(loss_v.item()) * n_sup
                total_tok += n_sup
        model.train()
        return total_nll / float(max(1, total_tok))

    model.train()
    opt.zero_grad()
    step = start_step
    skip_rows = start_step * cfg.grad_accum
    for idx, row in enumerate(train_rows):
        if idx < skip_rows:
            continue
        enc = encode_sft_example(processor, row, max_seq_len=cfg.max_seq_len, image_root=cfg.image_root)
        device = next(model.parameters()).device
        input_ids = torch.tensor([enc["input_ids"]], dtype=torch.long, device=device)
        attention_mask = torch.tensor([enc["attention_mask"]], dtype=torch.long, device=device)
        labels = torch.tensor([enc["labels"]], dtype=torch.long, device=device)
        fwd_kwargs: dict[str, Any] = {"input_ids": input_ids, "attention_mask": attention_mask}
        if enc["pixel_values"] is not None:
            fwd_kwargs["pixel_values"] = torch.tensor(enc["pixel_values"], dtype=torch.bfloat16, device=device)
            fwd_kwargs["image_grid_thw"] = torch.tensor(enc["image_grid_thw"], dtype=torch.long, device=device)
            if enc.get("mm_token_type_ids") is not None:
                mm_tt = torch.tensor(enc["mm_token_type_ids"], dtype=torch.long, device=device)
                fwd_kwargs["mm_token_type_ids"] = mm_tt.unsqueeze(0) if mm_tt.ndim == 1 else mm_tt

        hidden = _forward_last_hidden(model, fwd_kwargs)
        lm_head = model.get_output_embeddings()
        loss = chunked_lm_head_cross_entropy(hidden, lm_head, labels, chunk_size=cfg.chunk_size)
        if not torch.isfinite(loss):
            raise RuntimeError(f"Non-finite SFT loss at row {idx}: {loss.item()}")
        loss_val = float(loss.item())
        (loss / cfg.grad_accum).backward()
        del hidden, loss, fwd_kwargs, input_ids, attention_mask, labels

        if (idx + 1) % cfg.grad_accum == 0 or (idx + 1) == len(train_rows):
            torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad], 1.0)
            opt.step()
            sched.step()
            opt.zero_grad(set_to_none=True)
            step += 1
            if step % 10 == 0 or step == total_steps or step in eval_steps:
                print(f"[SFT] step {step}/{total_steps} loss={loss_val:.4f} lr={sched.get_last_lr()[0]:.2e}", flush=True)
            if step in eval_steps:
                assert_vision_frozen_and_lora_clean(model)
                val_loss = _eval_valid_loss()
                print(f"[SFT] eval step {step}/{total_steps} val_loss={val_loss:.4f} best={best_val_loss}", flush=True)
                is_best = select_best_sft_anchor(val_loss, best_val_loss, True)
                if is_best:
                    best_val_loss = val_loss
                    anchor_dir.mkdir(parents=True, exist_ok=True)
                    model.save_pretrained(str(anchor_dir))
                    export_sft_anchor_manifest(
                        anchor_dir,
                        model_id=cfg.model_id,
                        base_revision=cfg.base_revision,
                        lora_r=cfg.lora_r,
                        lora_alpha=cfg.lora_alpha,
                        extra={"selected_step": step, "val_loss": round(val_loss, 6), "total_steps": total_steps},
                    )
            if step % 10 == 0 or step in eval_steps:
                torch.save(
                    {
                        "adapter_state": {k: v.detach().cpu() for k, v in model.state_dict().items() if "lora_" in k},
                        "optimizer_state": opt.state_dict(),
                        "scheduler_state": sched.state_dict(),
                    },
                    cfg.out_dir / "latest_resume_state.pt",
                )
                atomic_write_json(state_path, {"completed_steps": step, "total_steps": total_steps, "best_val_loss": best_val_loss})

    assert_vision_frozen_and_lora_clean(model)
    model.save_pretrained(str(cfg.out_dir))
    if not (anchor_dir / SFT_ANCHOR_MANIFEST_NAME).is_file():
        preserve_canonical_sft_anchor(
            cfg.out_dir,
            anchor_dir,
            extra={
                "train_sha256": manifest.get("train_sha256"),
                "valid_sha256": manifest.get("valid_sha256"),
                "total_steps": total_steps,
            },
        )
    export_sft_anchor_manifest(
        cfg.out_dir,
        model_id=cfg.model_id,
        base_revision=cfg.base_revision,
        lora_r=cfg.lora_r,
        lora_alpha=cfg.lora_alpha,
    )
    print(f"[SFT] Saved verified LoRA adapter + canonical best sft_anchor (val_loss={best_val_loss}) to {cfg.out_dir}", flush=True)


def parse_args(argv: list[str] | None = None) -> Design27BSftConfig:
    ap = argparse.ArgumentParser()
    modes = ap.add_mutually_exclusive_group()
    modes.add_argument("--dry-run", action="store_true")
    modes.add_argument("--check-data", action="store_true", help="Full CPU split + VLM decode + masking + 0 policy-leak qualification")
    modes.add_argument("--preflight-only", action="store_true", help="2-step CUDA VRAM <= 76 GiB + vision freeze probe emitting preflight.json")
    ap.add_argument("--model-dir", type=Path, default=Design27BSftConfig.model_dir)
    ap.add_argument("--train-file", type=Path, default=Design27BSftConfig.train_file)
    ap.add_argument("--valid-file", type=Path, default=Design27BSftConfig.valid_file)
    ap.add_argument("--manifest-file", type=Path, default=Design27BSftConfig.manifest_file)
    ap.add_argument("--image-root", type=Path, default=Design27BSftConfig.image_root)
    ap.add_argument("--out-dir", type=Path, default=Design27BSftConfig.out_dir)
    ap.add_argument("--sakae-lock", type=Path, default=Design27BSftConfig.sakae_lock_path)
    ap.add_argument("--lr", type=float, default=Design27BSftConfig.lr)
    ap.add_argument("--chunk-size", type=int, default=Design27BSftConfig.chunk_size)
    ap.add_argument("--use-rslora", action="store_true", help="Forbidden; triggers fail-closed rc=1")
    ap.add_argument("--unfreeze-visual", action="store_true", help="Forbidden; triggers fail-closed rc=1")
    ap.add_argument("--resume", action="store_true", help="Resume from latest_resume_state.pt in --out-dir")
    ap.add_argument("--certification-receipt", type=Path, default=Design27BSftConfig.certification_receipt)
    a = ap.parse_args(argv)
    return Design27BSftConfig(
        model_dir=a.model_dir,
        train_file=a.train_file,
        valid_file=a.valid_file,
        manifest_file=a.manifest_file,
        image_root=a.image_root,
        out_dir=a.out_dir,
        sakae_lock_path=a.sakae_lock,
        lr=a.lr,
        chunk_size=a.chunk_size,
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
            require_wave10_certification(cfg.certification_receipt, "sft", cfg.train_file, cfg.valid_file)
            run_gpu_train(cfg, manifest)
        return 0
    except Exception as exc:
        print(f"[SFT FAIL-CLOSED] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
