#!/usr/bin/env python3
"""True Multimodal + Text Trajectory Serializer & Offset-Mapped Assistant-Only Loss Masker
for `Forge-Design-27B` (`Qwen/Qwen3.8-27B`, `patch=16, merge=2 -> factor=32`,
`image_token_id=248056`, pinned `chat_template.jinja` SHA-256 `af16f654...`).

Guarantees:
  1. Single-render, single-tokenize exact alignment for BOTH text-only and 1/2/3-image VLM rows.
  2. Strict assistant-only supervision: system, user, tool outputs, AND every `<|image_pad|>`
     token (`input_ids == 248056`) + `<|vision_start|>` / `<|vision_end|>` are masked to `-100`.
  3. Zero truncation: any row exceeding `max_seq_len` raises `TrajectoryError`.
  4. Native Qwen3.8 `AutoProcessor` parity (`min_pixels=65536`, `max_pixels=16777216`).
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

IMAGE_TOKEN_ID = 248056
VISION_START_TOKEN = "<|vision_start|>"
VISION_END_TOKEN = "<|vision_end|>"
EXPECTED_TEMPLATE_SHA256 = "af16f654968d47d09a6c604e00370b12dbc21f76456f59c9e98b82e84d9f6375"
QWEN38_FACTOR = 32
PATCH_SIZE = 16
TEMPORAL_PATCH_SIZE = 2
MERGE_SIZE = 2
MIN_PIXELS = 65536
MAX_PIXELS = 16777216


def smart_resize_qwen38(
    height: int,
    width: int,
    factor: int = QWEN38_FACTOR,
    min_pixels: int = MIN_PIXELS,
    max_pixels: int = MAX_PIXELS,
) -> tuple[int, int]:
    """Exact Qwen3.8 `factor=32` (`patch=16, merge=2`) smart_resize."""
    h_bar = max(factor, round(height / factor) * factor)
    w_bar = max(factor, round(width / factor) * factor)
    if h_bar * w_bar > max_pixels:
        beta = math.sqrt((height * width) / max_pixels)
        h_bar = max(factor, math.floor(height / beta / factor) * factor)
        w_bar = max(factor, math.floor(width / beta / factor) * factor)
    elif h_bar * w_bar < min_pixels:
        beta = math.sqrt(min_pixels / (height * width))
        h_bar = math.ceil(height * beta / factor) * factor
        w_bar = math.ceil(width * beta / factor) * factor
    return int(h_bar), int(w_bar)


class CpuQwen38Processor:
    """Pure NumPy + PIL + AutoTokenizer fallback for CPU `--dry-run` when `torch`/`torchvision`
    is not installed locally (e.g., M3 Ultra oMLX Python). On Colab GPU, `AutoProcessor` is used.
    Produces exact Qwen3.8 `factor=32` `image_grid_thw`, `pixel_values`, and expanded `248056` IDs.
    """

    def __init__(self, model_dir: Path):
        from transformers import AutoTokenizer

        self.tokenizer = AutoTokenizer.from_pretrained(str(model_dir), trust_remote_code=False, local_files_only=True)
        self.backend = "cpu_numpy_qwen38_fallback"

    def __call__(
        self,
        text: list[str],
        images: list[Any] | None = None,
        return_tensors: str = "np",
        padding: bool = False,
    ) -> dict[str, Any]:
        import numpy as np
        from PIL import Image

        assert len(text) == 1, "CpuQwen38Processor supports micro-batch 1"
        rendered = text[0]
        grids: list[list[int]] = []
        patch_chunks: list[np.ndarray] = []
        vis_counts: list[int] = []

        if images:
            for img in images:
                w, h = img.size
                h_bar, w_bar = smart_resize_qwen38(h, w)
                resized = img.resize((w_bar, h_bar), Image.Resampling.BICUBIC)
                arr = np.asarray(resized, dtype=np.float32) / 255.0  # (H, W, 3)
                # Standard Qwen-VL normalization (mean=0.5, std=0.5)
                arr = (arr - 0.5) / 0.5
                grid_h = h_bar // PATCH_SIZE
                grid_w = w_bar // PATCH_SIZE
                grids.append([1, grid_h, grid_w])
                vis_counts.append((grid_h // MERGE_SIZE) * (grid_w // MERGE_SIZE))
                # Flatten patches to [grid_h * grid_w, 3 * temporal_patch_size * patch_size * patch_size]
                arr_t = np.repeat(arr[None, ...], TEMPORAL_PATCH_SIZE, axis=0)  # (2, H, W, 3)
                arr_c = np.transpose(arr_t, (0, 3, 1, 2))  # (2, 3, H, W)
                patches = arr_c.reshape(
                    TEMPORAL_PATCH_SIZE,
                    3,
                    grid_h,
                    PATCH_SIZE,
                    grid_w,
                    PATCH_SIZE,
                ).transpose(2, 4, 1, 0, 3, 5).reshape(grid_h * grid_w, 3 * TEMPORAL_PATCH_SIZE * PATCH_SIZE * PATCH_SIZE)
                patch_chunks.append(patches)

        # Expand each `<|image_pad|>` token ID (248056) to exact `(h_bar//32)*(w_bar//32)` tokens
        base_ids = self.tokenizer(rendered, add_special_tokens=False)["input_ids"]
        expanded: list[int] = []
        img_idx = 0
        for tid in base_ids:
            if tid == IMAGE_TOKEN_ID and img_idx < len(vis_counts):
                expanded.extend([IMAGE_TOKEN_ID] * vis_counts[img_idx])
                img_idx += 1
            else:
                expanded.append(tid)
        if images and img_idx != len(images):
            raise TrajectoryError(f"Image placeholder count ({img_idx}) != image list length ({len(images)})")

        out: dict[str, Any] = {
            "input_ids": np.asarray([expanded], dtype=np.int64),
            "attention_mask": np.ones((1, len(expanded)), dtype=np.int64),
        }
        if patch_chunks:
            out["pixel_values"] = np.concatenate(patch_chunks, axis=0)
            out["image_grid_thw"] = np.asarray(grids, dtype=np.int64)
        return out


def load_qwen38_processor(model_dir: Path) -> Any:
    """Load native `AutoProcessor` (used on Colab GPU); fall back to `CpuQwen38Processor`
    ONLY when local CPU dry-run environment lacks `torch`/`torchvision`.
    """
    if not model_dir.is_dir():
        raise FileNotFoundError(f"Local Qwen processor directory is missing: {model_dir}")
    from transformers import AutoProcessor

    try:
        return AutoProcessor.from_pretrained(str(model_dir), trust_remote_code=False, local_files_only=True)
    except (ImportError, ValueError) as exc:
        msg = str(exc).lower()
        if "pytorch" in msg or "torchvision" in msg or "torch" in msg:
            return CpuQwen38Processor(model_dir)
        raise


class TrajectoryError(ValueError):
    pass


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_chat_template_pin(model_dir: Path) -> str:
    ct = model_dir / "chat_template.jinja"
    if not ct.is_file():
        raise TrajectoryError(f"Missing chat_template.jinja in {model_dir}")
    actual = sha256_file(ct)
    if actual != EXPECTED_TEMPLATE_SHA256:
        raise TrajectoryError(f"chat_template.jinja SHA-256 mismatch: {actual} != {EXPECTED_TEMPLATE_SHA256}")
    return actual


def _extract_image_paths(messages: list[dict[str, Any]], image_root: Path | None) -> list[Path]:
    paths: list[Path] = []
    for m in messages:
        content = m.get("content")
        if isinstance(content, list):
            for part in content:
                if isinstance(part, dict) and part.get("type") == "image":
                    raw = part.get("image")
                    if not isinstance(raw, str) or not raw:
                        raise TrajectoryError("Image content part missing valid `image` path")
                    p = Path(raw)
                    if not p.is_absolute():
                        repo_root = Path(__file__).resolve().parent.parent
                        resolved: Path | None = None
                        if image_root is not None:
                            cand = (image_root / p).resolve()
                            if cand.is_file():
                                resolved = cand
                        if resolved is None:
                            repo_cand = (repo_root / p).resolve()
                            if repo_cand.is_file():
                                resolved = repo_cand
                        if resolved is None and p.parts and p.parts[0] == "..":
                            idx = 0
                            while idx < len(p.parts) and p.parts[idx] == "..":
                                idx += 1
                            if idx < len(p.parts):
                                stripped = Path(*p.parts[idx:])
                                stripped_cand = (repo_root / stripped).resolve()
                                if stripped_cand.is_relative_to(repo_root) and stripped_cand.is_file():
                                    resolved = stripped_cand
                        if resolved is not None:
                            p = resolved
                        elif image_root is not None:
                            p = image_root / p
                    if not p.is_file():
                        raise TrajectoryError(f"Missing image file on disk: {p}")
                    paths.append(p)
    return paths


WAVE10_REQUIRED_GATES = frozenset({
    "sft_count_and_unique_ids", "divpo_count_and_unique_ids", "unique_text_sft_prompts",
    "multimodal_divpo_share", "studio_drop_promotion", "human_cut_divpo", "verified_enterprise",
    "verified_editorial", "static_hygiene", "code_verification", "leakage_firewall",
    "divpo_symmetry", "cpu_full_corpus", "adoption_attach", "adoption_container_query",
    "adoption_fluid_clamp", "adoption_all_css_primitives", "divpo_keyboard_share",
    "divpo_mobile_share", "divpo_register_discipline",
})


def require_wave10_certification(receipt_file: Path, corpus: str, train_file: Path, valid_file: Path) -> None:
    if not receipt_file.is_file():
        raise FileNotFoundError(f"Certification receipt is missing: {receipt_file}")
    receipt = json.loads(receipt_file.read_text(encoding="utf-8"))
    names = {"sft": ("train.jsonl", "valid.jsonl"), "divpo": ("train_dpo.jsonl", "valid_dpo.jsonl")}
    schema = receipt.get("schema")
    if schema == "forge-design-27b-release-v3":
        if receipt.get("status") != "PASS":
            raise ValueError("Release v3 manifest status must be PASS before GPU training")
        audit_md = receipt_file.parent / "RED_TEAM_AUDIT.md"
        if not audit_md.is_file():
            raise FileNotFoundError(f"Release v3 RED_TEAM_AUDIT.md is missing: {audit_md}")
        audit_text = audit_md.read_text(encoding="utf-8")
        if "ADMIT" not in audit_text or "# **`REJECT" in audit_text:
            raise ValueError("Release v3 RED_TEAM_AUDIT.md must have an unambiguous ADMIT verdict")
        hashes = receipt.get("output_sha256", {})
        for name, path in zip(names[corpus], (train_file, valid_file), strict=True):
            if sha256_file(path) != hashes.get(name):
                raise ValueError(f"Release v3 certified a different {corpus} split: {name}")
        return
    gates = receipt.get("gates", {})
    if (schema != "forge-design-wave10-v1" or receipt.get("status") != "PASSED"
            or not isinstance(gates, dict) or not WAVE10_REQUIRED_GATES <= gates.keys()
            or any(value is not True for value in gates.values())):
        raise ValueError("Wave 10 certification must pass every gate before GPU training")
    hashes = receipt.get("input_sha256", {})
    for name, path in zip(names[corpus], (train_file, valid_file), strict=True):
        if sha256_file(path) != hashes.get(f"data/merged_{corpus}/{name}"):
            raise ValueError(f"Wave 10 certified a different {corpus} split: {name}")


def normalize_tool_call_arguments_for_template(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return a deep copy of `messages` where JSON-string `tool_call.function.arguments`
    (canonical `forge-acp` wire format `session.rs:67`) are parsed into Python `dict` objects
    so `Qwen/Qwen3.8-27B` `chat_template.jinja:138` (`tool_call.arguments|items`) renders with 0 errors.
    """
    out = copy.deepcopy(messages)
    for msg in out:
        for tc in msg.get("tool_calls") or []:
            fn = tc.get("function")
            if not isinstance(fn, dict):
                continue
            args = fn.get("arguments")
            if isinstance(args, str):
                stripped = args.strip()
                if not stripped:
                    fn["arguments"] = {}
                else:
                    try:
                        parsed = json.loads(stripped)
                    except json.JSONDecodeError as exc:
                        raise TrajectoryError(f"Invalid JSON string in tool_call arguments for {fn.get('name')}: {exc}") from exc
                    if not isinstance(parsed, dict):
                        raise TrajectoryError(f"Tool call arguments JSON must decode to object for {fn.get('name')}")
                    fn["arguments"] = parsed
            elif args is None:
                fn["arguments"] = {}
            elif not isinstance(args, dict):
                raise TrajectoryError(f"Unsupported tool_call arguments type for {fn.get('name')}: {type(args)}")
    return out


def validate_multimodal_row(
    row: dict[str, Any],
    image_root: Path | None = None,
    *,
    require_nonempty_think: bool = False,
) -> tuple[dict[str, Any], list[Path]]:
    mode = row.get("mode", "think")
    if mode not in {"think", "no_think"}:
        raise TrajectoryError(f"Invalid mode: {mode}")
    messages = row.get("messages")
    if not isinstance(messages, list) or len(messages) < 2:
        raise TrajectoryError("messages must contain at least user and assistant")
    if any(m in json.dumps(row, ensure_ascii=False) for m in ("<|im_start|>", "<|im_end|>", "<|endoftext|>")):
        raise TrajectoryError("Reserved conversation delimiter embedded in row")

    tools = row.get("tools", [])
    schemas: dict[str, Any] = {}
    for t in tools:
        fn = t.get("function", {})
        if t.get("type") != "function" or not fn.get("name"):
            raise TrajectoryError("Invalid tool schema")
        schemas[fn["name"]] = fn

    pending: list[tuple[str, str]] = []
    seen_user = seen_asst = False
    for idx, msg in enumerate(messages):
        role = msg.get("role")
        if role not in {"system", "user", "assistant", "tool"}:
            raise TrajectoryError(f"Unsupported role: {role}")
        if role == "system" and idx != 0:
            raise TrajectoryError("system must be index 0")
        content = msg.get("content")
        if content is None and role == "assistant" and msg.get("tool_calls"):
            pass
        elif isinstance(content, str):
            pass
        elif isinstance(content, list) and role == "user":
            for part in content:
                if not isinstance(part, dict) or part.get("type") not in {"image", "text"}:
                    raise TrajectoryError(f"Unsupported multimodal content part: {part}")
        else:
            raise TrajectoryError(f"Invalid content type for role {role}: {type(content)}")

        if pending and role != "tool":
            raise TrajectoryError("Pending tool call requires immediate tool result")
        if role == "tool":
            if not pending or (msg.get("tool_call_id"), msg.get("name")) != pending.pop(0):
                raise TrajectoryError("Unpaired or out-of-order tool result")
        elif role == "user":
            seen_user = True
        elif role == "assistant":
            if not seen_user:
                raise TrajectoryError("Assistant before user")
            seen_asst = True
            if require_nonempty_think and mode == "think":
                rc = msg.get("reasoning_content")
                if not isinstance(rc, str) or not rc.strip():
                    raise TrajectoryError(f"Empty reasoning_content on assistant turn {idx} under mode='think'")
            for tc in msg.get("tool_calls") or []:
                fn = tc.get("function", {})
                if fn.get("name") not in schemas:
                    raise TrajectoryError(f"Undeclared tool call: {fn.get('name')}")
                raw_args = fn.get("arguments")
                if isinstance(raw_args, str):
                    if raw_args.strip():
                        try:
                            parsed_args = json.loads(raw_args)
                        except json.JSONDecodeError as exc:
                            raise TrajectoryError(f"Malformed JSON arguments for {fn.get('name')}: {exc}") from exc
                        if not isinstance(parsed_args, dict):
                            raise TrajectoryError(f"Tool arguments must decode to JSON object for {fn.get('name')}")
                elif raw_args is not None and not isinstance(raw_args, dict):
                    raise TrajectoryError(f"Tool arguments must be dict or JSON string for {fn.get('name')}")
                pending.append((tc.get("id"), fn.get("name")))

    if pending:
        raise TrajectoryError("Unterminated tool calls")
    if not seen_user or not seen_asst or messages[-1]["role"] != "assistant":
        raise TrajectoryError("Trajectory must end with assistant turn")

    img_paths = _extract_image_paths(messages, image_root)
    return copy.deepcopy(row), img_paths


def build_assistant_only_labels(
    input_ids: list[int],
    tokenizer: Any,
    im_start_id: int | None = None,
    im_end_id: int | None = None,
) -> list[int]:
    """Build exact assistant-only loss mask directly over `input_ids` (handles arbitrary
    number of expanded `<|image_pad|>` tokens seamlessly with zero character-offset drift).
    """
    if im_start_id is None:
        im_start_id = tokenizer.convert_tokens_to_ids("<|im_start|>")
    if im_end_id is None:
        im_end_id = tokenizer.convert_tokens_to_ids("<|im_end|>")
    asst_hdr = tokenizer.encode("assistant\n", add_special_tokens=False)
    vis_start_id = tokenizer.convert_tokens_to_ids(VISION_START_TOKEN)
    vis_end_id = tokenizer.convert_tokens_to_ids(VISION_END_TOKEN)

    labels = [-100] * len(input_ids)
    n = len(input_ids)
    hdr_len = len(asst_hdr)
    i = 0
    found_asst = 0
    while i < n:
        if input_ids[i] == im_start_id and input_ids[i + 1:i + 1 + hdr_len] == asst_hdr:
            body_start = i + 1 + hdr_len
            end = body_start
            while end < n and input_ids[end] != im_end_id:
                end += 1
            if end >= n:
                raise TrajectoryError("Assistant turn missing terminal <|im_end|>")
            for pos in range(body_start, end + 1):
                labels[pos] = input_ids[pos]
            found_asst += 1
            i = end + 1
        else:
            i += 1

    if found_asst == 0 or not any(x != -100 for x in labels):
        raise TrajectoryError("No supervised assistant tokens found")

    # Hard fail-closed visual-token masking assertion (`image_token_id == 248056`)
    for tid, lab in zip(input_ids, labels):
        if tid in {IMAGE_TOKEN_ID, vis_start_id, vis_end_id} and lab != -100:
            raise TrajectoryError(f"CRITICAL: visual token {tid} was NOT masked to -100!")
    return labels


def encode_sft_example(
    processor: Any,
    row: dict[str, Any],
    max_seq_len: int,
    image_root: Path | None = None,
    *,
    require_nonempty_think: bool = False,
) -> dict[str, Any]:
    """Encode a text-only OR multimodal VLM SFT row with exact assistant-only labels."""
    from PIL import Image

    canonical, img_paths = validate_multimodal_row(
        row,
        image_root=image_root,
        require_nonempty_think=require_nonempty_think,
    )
    tokenizer = getattr(processor, "tokenizer", processor)
    template_messages = normalize_tool_call_arguments_for_template(canonical["messages"])
    rendered = tokenizer.apply_chat_template(
        template_messages,
        tools=canonical.get("tools", []),
        tokenize=False,
        add_generation_prompt=False,
        enable_thinking=(canonical.get("mode", "think") == "think"),
    )

    if img_paths:
        pil_imgs = [Image.open(p).convert("RGB") for p in img_paths]
        batch = processor(text=[rendered], images=pil_imgs, return_tensors="np", padding=False)
        input_ids = batch["input_ids"][0].tolist()
        pixel_values = batch.get("pixel_values")
        image_grid_thw = batch.get("image_grid_thw")
        mm_token_type_ids = batch.get("mm_token_type_ids")
    else:
        input_ids = tokenizer(rendered, add_special_tokens=False)["input_ids"]
        pixel_values = None
        image_grid_thw = None
        mm_token_type_ids = None

    if len(input_ids) > max_seq_len:
        raise TrajectoryError(f"Overlength row {canonical.get('id')}: {len(input_ids)} > {max_seq_len}; zero truncation allowed")

    labels = build_assistant_only_labels(input_ids, tokenizer)
    vis_count = sum(1 for tid in input_ids if tid == IMAGE_TOKEN_ID)
    sup_count = sum(1 for lab in labels if lab != -100)
    return {
        "id": canonical.get("id"),
        "input_ids": input_ids,
        "attention_mask": [1] * len(input_ids),
        "labels": labels,
        "pixel_values": pixel_values,
        "image_grid_thw": image_grid_thw,
        "mm_token_type_ids": mm_token_type_ids,
        "is_multimodal": bool(img_paths),
        "visual_token_count": vis_count,
        "supervised_token_count": sup_count,
        "seq_len": len(input_ids),
    }
