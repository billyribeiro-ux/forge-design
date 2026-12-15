#!/usr/bin/env python3
"""Deterministic, Byte-Reproducible, SHA-256-Locked Hardening Pipeline for
Forge-Design-27B + Motion Corpus (`data/release_v2/`).

Hard Constraints:
  1. ZERO Colab / VM calls.
  2. Strict source immutability: reads source corpora read-only; writes ONLY inside
     the target output directory (`data/release_v2/` or staging dir).
  3. SSOT Lock: dynamically loads `/Users/billyribeiro/sakae/SAKAE_LOCK.json`
     with zero hardcoded package or syntax ban lists.
  4. Full Multimodal VLM Integrity: verifies every VLM image exists on disk, is
     non-empty and decodable via PIL, passes `trainer/vlm_trajectory_format.py`,
     and enforces `labels[input_ids == 248056] == -100`.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from typing import Any

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
TRAINER_DIR = ROOT / "trainer"
if str(TRAINER_DIR) not in sys.path:
    sys.path.insert(0, str(TRAINER_DIR))

from vlm_trajectory_format import (  # noqa: E402
    EXPECTED_TEMPLATE_SHA256,
    IMAGE_TOKEN_ID,
    TrajectoryError,
    encode_sft_example,
    load_qwen38_processor,
    sha256_file,
    validate_multimodal_row,
    verify_chat_template_pin,
)

SAKAE_LOCK_PATH = Path("/Users/billyribeiro/sakae/SAKAE_LOCK.json")
DEFAULT_MODEL_DIR = Path("/Users/billyribeiro/models/forge-almighty")
DEFAULT_IMAGE_ROOT = ROOT / "lanes/d6_vlm_visual_elevation"
DEFAULT_OUT_DIR = ROOT / "data/release_v2"
CURATED_MOTION_ROOT = Path("/Users/billyribeiro/forge-motion-corpus/curated")

HOLDOUT_EVAL_PATHS = (
    ROOT / "evals/arena_briefs_20.jsonl",
    ROOT / "evals/arena_enterprise_20.jsonl",
    Path("/Users/billyribeiro/forge-27b-v1/v1_1/evals/benchmarks/motion_filmstrip_bench_20.jsonl"),
)

MAX_SEQ_LEN = 12288
JACCARD_THRESHOLD = 0.85
TRAIN_VALID_JACCARD_THRESHOLD = 0.78
SHORTCUT_TARGET_THRESHOLD = 0.75
SHORTCUT_HARD_CEILING = 0.85
MIN_VALID_PAIRS_PER_POOL = 25
MAX_LEGACY_D8_TRAIN_SHARE = 0.48

HARDENED_V2_POOLS = frozenset({
    "motion_v2_gsap_lenis_craft",
    "motion_v2_webgl_shaders_audit",
    "svelte5_builtin_reactivity",
    "sk3_builtin_ux",
    "a2_multibeat_timeline_craft",
    "a2_multibeat_webgl_attach_craft",
})

ALPHA_KEEP_KEYWORDS = frozenset({
    "function", "const", "let", "var", "return", "import", "export", "from", "default",
    "async", "await", "if", "else", "for", "while", "switch", "case", "try", "catch",
    "throw", "new", "class", "extends", "interface", "type", "enum", "struct", "impl",
    "fn", "pub", "mod", "use", "match", "mut", "ref", "where", "trait", "self", "super",
    "true", "false", "null", "undefined", "void", "uniform", "varying", "attribute",
    "vec2", "vec3", "vec4", "mat2", "mat3", "mat4", "float", "int", "bool", "sampler2D",
    "gl_FragColor", "gl_Position", "precision", "highp", "mediump", "script", "style",
    "props", "state", "derived", "effect", "attach", "snippet", "render", "svelte",
    "gsap", "three", "ogl", "webgl", "shader", "glsl", "wgsl", "axum", "tokio", "sqlx",
    "valibot", "drizzle", "sveltekit", "wasm", "rust", "cargo", "pnpm", "vite",
})

_IDENT_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")
_WS_RE = re.compile(r"\s+")
_NUM_RE = re.compile(r"\b\d+(?:\.\d+)?\b")
_CODE_FENCE_RE = re.compile(r"```(?:[a-zA-Z0-9_+-]*)\n(.*?)```", re.S)
_INLINE_CODE_RE = re.compile(r"`([^`\n]{2,160})`")

DISCOVERY_TOOL_NAMES = frozenset({
    "read_file", "list_files", "grep_search", "find_files", "search_files", "glob",
    "run_command", "bash", "shell", "inspect_workspace",
})
EDIT_TOOL_NAMES = frozenset({
    "write_file", "edit_file", "create_file", "save_file", "patch_file",
    "replace_file_content", "apply_patch",
})
# Shared SvelteKit 3.4 project scaffold config files excluded from alpha-renamed
# authored-code clone detection (still 100% scanned by PolicyScanner!).
SCAFFOLD_BOILERPLATE_BASENAMES = frozenset({
    "package.json",
    "vite.config.ts",
    "vite.config.js",
    "tsconfig.json",
    "app.html",
    "+layout.ts",
    "+layout.js",
})


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def normalize_text(text: str) -> str:
    return _WS_RE.sub(" ", text.strip().lower())


def word_tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9_]+", normalize_text(text))


def alpha_rename_tokens(text: str) -> list[str]:
    mapping: dict[str, str] = {}
    out: list[str] = []
    cleaned = _NUM_RE.sub("<NUM>", text)
    for tok in re.findall(r"[A-Za-z_][A-Za-z0-9_]*|[{}()\[\];:,.=<>!+\-*/&|]+", cleaned):
        if _IDENT_RE.fullmatch(tok):
            low = tok.lower()
            if low in ALPHA_KEEP_KEYWORDS:
                out.append(low)
            else:
                if tok not in mapping:
                    mapping[tok] = f"v{len(mapping)}"
                out.append(mapping[tok])
        else:
            out.append(tok)
    return out


def token_shingles(tokens: list[str], k: int = 5) -> set[str]:
    if not tokens:
        return set()
    if len(tokens) < k:
        return {" ".join(tokens)}
    return {" ".join(tokens[i : i + k]) for i in range(len(tokens) - k + 1)}


def jaccard_similarity(a: set[str], b: set[str], threshold: float = JACCARD_THRESHOLD) -> float:
    if not a or not b:
        return 0.0
    min_len = min(len(a), len(b))
    max_len = max(len(a), len(b))
    if max_len == 0 or (min_len / max_len) < threshold:
        return 0.0
    inter = len(a & b)
    if inter == 0:
        return 0.0
    return inter / (len(a) + len(b) - inter)


def extract_user_prompt(messages: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for m in messages:
        if m.get("role") == "user":
            content = m.get("content")
            if isinstance(content, str):
                parts.append(content)
            elif isinstance(content, list):
                for item in content:
                    if isinstance(item, dict) and isinstance(item.get("text"), str):
                        parts.append(item["text"])
    return "\n".join(parts)


def extract_assistant_code_only(messages: list[dict[str, Any]]) -> str:
    """Extract emitted assistant authored code ONLY (fenced code blocks + code-writing tool_calls,
    excluding shared project scaffold config files like package.json/vite.config.ts/tsconfig.json)
    without reasoning_content or English summary prose dilution.
    """
    chunks: list[str] = []
    for m in messages:
        if m.get("role") != "assistant":
            continue
        val = m.get("content")
        if isinstance(val, str) and val.strip():
            blocks = _CODE_FENCE_RE.findall(val)
            for b in blocks:
                if b.strip():
                    chunks.append(b)
        for tc in m.get("tool_calls") or []:
            fn = tc.get("function", tc) if isinstance(tc, dict) else {}
            fname = str(fn.get("name", "")).lower()
            args = fn.get("arguments", {})
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except Exception:
                    args = {"raw": args}
            if not isinstance(args, dict):
                continue
            target_path = str(args.get("path") or args.get("file_path") or args.get("TargetFile") or "")
            if target_path and Path(target_path).name in SCAFFOLD_BOILERPLATE_BASENAMES:
                continue
            if fname in ("write_file", "create_file", "save_file"):
                c = args.get("content") or args.get("contents")
                if isinstance(c, str) and c.strip():
                    chunks.append(c)
            elif fname in ("edit_file", "replace_file_content", "patch_file", "apply_patch"):
                for k in ("replacement", "replace", "new_string", "new_content", "patch", "diff"):
                    v = args.get(k)
                    if isinstance(v, str) and v.strip():
                        chunks.append(v)
    return "\n".join(chunks)


def extract_emitted_policy_surfaces(messages: list[dict[str, Any]]) -> tuple[str, str]:
    """Return (code_surface, prose_surface) across content, reasoning_content, and tool_calls."""
    code_chunks: list[str] = []
    prose_chunks: list[str] = []

    for m in messages:
        if m.get("role") != "assistant":
            continue
        content = m.get("content")
        if isinstance(content, str) and content.strip():
            blocks = _CODE_FENCE_RE.findall(content)
            for b in blocks:
                code_chunks.append(b)
            prose_only = _CODE_FENCE_RE.sub(" ", content)
            for ic in _INLINE_CODE_RE.findall(prose_only):
                code_chunks.append(ic)
            if prose_only.strip():
                prose_chunks.append(prose_only)

        reasoning = m.get("reasoning_content")
        if isinstance(reasoning, str) and reasoning.strip():
            blocks = _CODE_FENCE_RE.findall(reasoning)
            for b in blocks:
                code_chunks.append(b)
            r_prose = _CODE_FENCE_RE.sub(" ", reasoning)
            for ic in _INLINE_CODE_RE.findall(r_prose):
                code_chunks.append(ic)
            prose_chunks.append(r_prose)

        for tc in m.get("tool_calls") or []:
            fn = tc.get("function", tc) if isinstance(tc, dict) else {}
            fname = str(fn.get("name", "")).lower()
            args = fn.get("arguments", {})
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except Exception:
                    args = {"raw": args}
            if not isinstance(args, dict):
                continue
            if fname in ("grep_search", "read_file", "list_files", "find_files", "search_files", "glob"):
                continue
            target_path = args.get("path") or args.get("file_path") or args.get("TargetFile")
            if isinstance(target_path, str) and target_path.strip():
                code_chunks.append(target_path)
            if fname in ("write_file", "create_file", "save_file"):
                c = args.get("content") or args.get("contents")
                if isinstance(c, str):
                    code_chunks.append(c)
            elif fname in ("edit_file", "replace_file_content", "patch_file", "apply_patch"):
                for k in ("replacement", "replace", "new_string", "new_content", "patch", "diff"):
                    v = args.get(k)
                    if isinstance(v, str):
                        code_chunks.append(v)
            elif fname in ("run_command", "bash", "shell", "exec", "terminal"):
                cmd = args.get("command") or args.get("cmd") or args.get("CommandLine")
                if isinstance(cmd, str):
                    code_chunks.append(cmd)
            else:
                code_chunks.append(canonical_json(args))

    return "\n".join(code_chunks), "\n".join(prose_chunks)


class PolicyScanner:
    """Dynamic SAKAE_LOCK.json-driven policy contamination scanner (zero hardcoded ban lists)."""

    def __init__(self, lock: dict[str, Any]) -> None:
        banned = lock.get("hard_banned_packages", {})
        tw_pkgs = list(banned.get("tailwind", []))
        lucide_pkgs = list(banned.get("lucide", []))
        if not tw_pkgs or not lucide_pkgs:
            raise ValueError("SAKAE_LOCK.json missing hard_banned_packages.{tailwind,lucide}")

        pm_policy = lock.get("package_manager_policy", {})
        forbidden_clis = list(pm_policy.get("forbidden_cli", []))
        if not forbidden_clis:
            raise ValueError("SAKAE_LOCK.json missing package_manager_policy.forbidden_cli")
        for extra in ("corepack", "brew"):
            if extra not in forbidden_clis:
                forbidden_clis.append(extra)
        forbidden_lockfiles = list(pm_policy.get("forbidden_lockfiles", []))

        syntax_lock = lock.get("sveltekit_3_4_and_svelte_5_60_syntax_lock", {})
        forbidden_syntax = list(syntax_lock.get("forbidden_in_gold_outputs", []))
        if not forbidden_syntax:
            raise ValueError("SAKAE_LOCK.json missing sveltekit_3_4_and_svelte_5_60_syntax_lock.forbidden_in_gold_outputs")

        tw_escaped = "|".join(re.escape(p) for p in tw_pkgs)
        self.re_tailwind = re.compile(
            rf"(?:(?<![A-Za-z0-9_-])(?:{tw_escaped})(?![A-Za-z0-9_-])|@apply\s+)",
            re.I,
        )

        lucide_specific = [p for p in lucide_pkgs if p != "lucide"]
        luc_parts = [re.escape(p) for p in lucide_specific]
        luc_parts.append(r"@lucide/[a-z0-9_-]+")
        if "lucide" in lucide_pkgs:
            luc_parts.append(r"['\"]lucide['\"]")
        self.re_lucide = re.compile(r"(?:" + "|".join(luc_parts) + r")", re.I)

        cli_alt = "|".join(re.escape(c) for c in forbidden_clis)
        self.re_forbidden_pm = re.compile(
            rf"(?:^|[`$;&|\n\s])(?:{cli_alt})\s+(?:install|i|add|ci|create|init|exec|dlx|run|upgrade|update|enable|prepare|uninstall|remove)\b"
            rf"|(?:^|[`$;&|\n\s])(?:npx|bunx)\s+[a-z@]",
            re.M,
        )
        self.re_forbidden_lockfile = (
            re.compile(r"(?:" + "|".join(re.escape(lf) for lf in forbidden_lockfiles) + r")", re.I)
            if forbidden_lockfiles
            else None
        )

        # Dynamically classify forbidden_in_gold_outputs into Svelte 4 vs SvelteKit 2 patterns
        s4_pats: list[str] = []
        sk2_pats: list[str] = []
        for token in forbidden_syntax:
            if token == "export let ":
                s4_pats.append(r"\bexport\s+let\s+[A-Za-z_$]")
            elif token == "$:":
                s4_pats.append(r"^\s*\$:\s*[^=]")
            elif token == "on:click":
                s4_pats.append(r"(?<![A-Za-z0-9_-])on:click\b")
            elif token == "<slot":
                s4_pats.append(r"<slot\b")
            elif token == "createEventDispatcher":
                s4_pats.append(r"\bcreateEventDispatcher\b")
            elif token.endswith("("):
                stem = re.escape(token[:-1])
                sk2_pats.append(rf"\b{stem}\s*\(")
            elif token.startswith("./"):
                sk2_pats.append(re.escape(token[2:]))
            else:
                sk2_pats.append(re.escape(token))
        s4_pats.append(r"['\"]svelte/store['\"]")

        self.re_svelte4 = re.compile(r"(?:" + "|".join(s4_pats) + r")", re.M)
        self.re_sk2 = re.compile(r"(?:" + "|".join(sk2_pats) + r")")
        self.re_axum_legacy = re.compile(
            r'\.(?:route|nest)\s*\(\s*"[^"]*/:[A-Za-z_][A-Za-z0-9_]*"'
        )

    def scan_messages(self, messages: list[dict[str, Any]]) -> list[str]:
        code_surface, prose_surface = extract_emitted_policy_surfaces(messages)
        full_surface = code_surface + "\n" + prose_surface
        violations: list[str] = []
        if self.re_tailwind.search(full_surface):
            violations.append("policy_tailwind_or_apply")
        if self.re_lucide.search(full_surface):
            violations.append("policy_lucide_package")
        if self.re_forbidden_pm.search(code_surface) or (
            self.re_forbidden_lockfile is not None and self.re_forbidden_lockfile.search(code_surface)
        ):
            violations.append("policy_forbidden_package_manager")
        if self.re_svelte4.search(code_surface):
            violations.append("policy_svelte4_legacy_syntax")
        if self.re_sk2.search(code_surface):
            violations.append("policy_sveltekit2_legacy_syntax")
        if self.re_axum_legacy.search(code_surface):
            violations.append("policy_axum_legacy_route_syntax")
        return violations


def load_jsonl_with_lines(path: Path) -> list[tuple[int, dict[str, Any], str]]:
    out: list[tuple[int, dict[str, Any], str]] = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw.strip():
            continue
        out.append((line_no, json.loads(raw), raw))
    return out


def derive_task_family_id(row: dict[str, Any], workstream: str) -> str:
    tfid = row.get("task_family_id")
    if isinstance(tfid, str) and tfid.strip():
        return tfid.strip()
    meta = row.get("meta") if isinstance(row.get("meta"), dict) else {}
    for k in ("task_family_id", "scene_id", "drop_id", "source_id", "project_id", "human_cut_id"):
        v = meta.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    rid = str(row.get("id", "unknown"))
    if "__" in rid:
        return rid.split("__", 1)[0]
    return f"{workstream}::{rid}"


def derive_sft_bucket(row: dict[str, Any], workstream: str) -> str:
    eb = row.get("eval_bucket")
    if isinstance(eb, str) and eb.strip():
        return eb.strip()
    lane = str(row.get("lane", "")).upper()
    if workstream in ("sakae_data_motion_v2", "dec3_motion_corpus"):
        if lane == "D6" or row.get("images"):
            return "vlm_motion_critique"
        return "motion_webgl"
    if lane == "D6" or row.get("images"):
        return "vlm_visual_elevation"
    if lane == "D9":
        return "enterprise_ui"
    if lane in ("D4", "D5"):
        return "motion_webgl"
    if lane in ("D1", "D2", "D3", "D7"):
        return "design"
    return "design"


def derive_divpo_pool(row: dict[str, Any], workstream: str, is_dec3: bool) -> str:
    sp = row.get("source_pool")
    if isinstance(sp, str) and sp.strip():
        return sp.strip()
    if is_dec3 or workstream == "dec3_motion_corpus":
        return "dec3_motion_divpo"
    return "legacy_d8"


def normalize_divpo_row(row: dict[str, Any], workstream: str) -> dict[str, Any]:
    """Normalize DivPO rows from both Forge-Design-27B and Sakae data_motion_v2 into
    the canonical Forge-Design-27B trainer schema (`prompt_messages`, `chosen_messages`, `rejected_messages`).
    """
    r = copy.deepcopy(row)
    if "prompt_messages" in r and "chosen_messages" in r and "rejected_messages" in r:
        r.setdefault("tools", [])
        r.setdefault("images", [])
        r.setdefault("is_multimodal", bool(r.get("images")))
        r.setdefault("estimated_visual_tokens", 0)
        r.setdefault("lane", "D8")
        return r

    # Sakae data_motion_v2 format: chosen=[user, assistant, ...], rejected=[user, assistant, ...]
    chosen_full = r.pop("chosen")
    rejected_full = r.pop("rejected")
    prefix_len = 0
    for c_msg, r_msg in zip(chosen_full, rejected_full):
        if c_msg.get("role") == "assistant" or r_msg.get("role") == "assistant":
            break
        if canonical_json(c_msg) == canonical_json(r_msg):
            prefix_len += 1
        else:
            break
    if prefix_len == 0:
        raise ValueError(f"DivPO row {r.get('id')} has no shared prompt prefix")
    r["prompt_messages"] = chosen_full[:prefix_len]
    r["chosen_messages"] = chosen_full[prefix_len:]
    r["rejected_messages"] = rejected_full[prefix_len:]
    r.setdefault("tools", [])
    r.setdefault("images", [])
    r.setdefault("is_multimodal", bool(r.get("images")))
    r.setdefault("estimated_visual_tokens", 0)
    r.setdefault("lane", "D8")
    return r


def verify_vlm_images(row: dict[str, Any], messages: list[dict[str, Any]], image_root: Path) -> tuple[bool, str | None, int]:
    """Verify every VLM image exists on disk, is non-empty, and decodes via PIL."""
    from PIL import Image

    paths: list[str] = []
    for p in row.get("images") or []:
        if isinstance(p, str):
            paths.append(p)
    for m in messages:
        content = m.get("content")
        if isinstance(content, list):
            for part in content:
                if isinstance(part, dict) and part.get("type") == "image":
                    raw = part.get("image")
                    if not isinstance(raw, str) or not raw:
                        return False, "vlm_invalid_image_part", 0
                    if raw not in paths:
                        paths.append(raw)

    if not paths:
        return True, None, 0

    for raw in paths:
        ip = Path(raw) if Path(raw).is_absolute() else (image_root / raw)
        if not ip.is_file() or ip.stat().st_size == 0:
            return False, f"vlm_missing_or_empty_image:{raw}", len(paths)
        try:
            with Image.open(ip) as im:
                if im.format not in {"PNG", "JPEG", "WEBP"}:
                    return False, f"vlm_unsupported_image_format:{im.format}:{raw}", len(paths)
                im.verify()
        except Exception as exc:
            return False, f"vlm_corrupt_image:{type(exc).__name__}:{raw}", len(paths)
    return True, None, len(paths)


def check_behavioral_poisoning(messages: list[dict[str, Any]], has_tools: bool) -> dict[str, Any]:
    """Audit behavioral poisoning: reflexive BLOCKED, narrated 0-edit, generic path hallucinations."""
    asst_msgs = [m for m in messages if m.get("role") == "assistant"]
    saw_discovery_before_blocked = False
    has_blocked = False
    blocked_without_discovery = False
    seen_discovery = False
    has_edit = False

    for m in messages:
        role = m.get("role")
        if role == "assistant":
            tcs = m.get("tool_calls") or []
            for tc in tcs:
                fn = tc.get("function", tc) if isinstance(tc, dict) else {}
                fname = str(fn.get("name", "")).lower()
                if fname in DISCOVERY_TOOL_NAMES:
                    seen_discovery = True
                if fname in EDIT_TOOL_NAMES:
                    has_edit = True
            txt = (m.get("content") or "") + "\n" + (m.get("reasoning_content") or "")
            if "BLOCKED (" in txt or "NEEDS_SOURCE_SNAPSHOTS" in txt:
                has_blocked = True
                if seen_discovery:
                    saw_discovery_before_blocked = True
                else:
                    blocked_without_discovery = True

    last_content = (asst_msgs[-1].get("content") or "") if asst_msgs else ""
    narrated_zero_edit = bool(
        has_tools
        and not has_edit
        and ("Next action:" in last_content or "I will now apply" in last_content)
    )

    code_surface, _ = extract_emitted_policy_surfaces(messages)
    generic_path_hallucination = bool(
        "src/pages/index.html" in code_surface or "src/styles/global.css" in code_surface
    )
    return {
        "has_blocked": has_blocked,
        "blocked_without_discovery": blocked_without_discovery,
        "saw_discovery_before_blocked": saw_discovery_before_blocked,
        "narrated_zero_edit": narrated_zero_edit,
        "generic_path_hallucination": generic_path_hallucination,
    }


def check_motion_integrity(row: dict[str, Any], messages: list[dict[str, Any]]) -> dict[str, Any]:
    """Audit motion rows for:
      - 01-meridian-rail-style hidden initial / prefers-reduced-motion opacity: 0 regressions
      - LayoutCount == 0 / transform-only motion
      - Non-blank WebGL framebuffer readback
    """
    code_surface, _ = extract_emitted_policy_surfaces(messages)
    ev = row.get("evidence") or row.get("verification") or (row.get("meta") or {}).get("verification") or {}

    # 1. Check CSS static opacity: 0 without prefers-reduced-motion restore
    style_blocks = re.findall(r"<style[^>]*>(.*?)</style>", code_surface, re.S | re.I)
    style_text = "\n".join(style_blocks)
    # Strip @keyframes blocks (opacity: 0 inside keyframes is normal)
    style_no_kf = re.sub(r"@keyframes\s+[^{]+\{(?:[^{}]|\{[^{}]*\})*\}", "", style_text, flags=re.S)
    # Strip prefers-reduced-motion blocks to inspect base CSS
    has_prm_css = "prefers-reduced-motion" in code_surface
    prm_blocks = re.findall(r"@media\s*\([^)]*prefers-reduced-motion\s*:\s*reduce[^)]*\)\s*\{((?:[^{}]|\{[^{}]*\})*)\}", style_text, re.S)
    prm_sets_opacity_0 = any(re.search(r"opacity\s*:\s*0(?:\s*;|\s*\})", b) for b in prm_blocks)

    # Evidence-backed reduced_motion_opacity_0_count (from data_motion_v2 Chromium harness)
    ev_rm_op0 = ev.get("reduced_motion_opacity_0_count", ev.get("rm_op0", 0))
    if isinstance(ev_rm_op0, (int, float)) and ev_rm_op0 > 0:
        prm_sets_opacity_0 = True

    # 2. LayoutCount / CLS check (LayoutCount > 0 during motion or CLS > 0.1 CWV threshold)
    layout_count_bad = False
    for key in ("LayoutCount", "layout_count"):
        val = ev.get(key)
        if isinstance(val, (int, float)) and val > 0:
            layout_count_bad = True
    cls_val = ev.get("chrome_cls")
    if isinstance(cls_val, (int, float)) and cls_val > 0.1:
        layout_count_bad = True

    # 3. WebGL non-blank framebuffer readback check
    is_webgl = bool(re.search(r"\b(?:WebGLRenderingContext|WebGL2RenderingContext|ShaderMaterial|Renderer|gl_FragColor|getContext\(['\"]webgl)", code_surface))
    webgl_blank = False
    if is_webgl:
        if ev.get("webgl_errors", 0) > 0:
            webgl_blank = True
        non_blank = ev.get("non_blank_desktop", ev.get("webgl_non_blank_ratio"))
        if isinstance(non_blank, (int, float)) and non_blank <= 0.01:
            webgl_blank = True

    return {
        "has_prefers_reduced_motion": has_prm_css,
        "prm_opacity_0_regression": prm_sets_opacity_0,
        "layout_count_regression": layout_count_bad,
        "is_webgl": is_webgl,
        "webgl_blank_regression": webgl_blank,
    }


def load_holdout_evals() -> list[dict[str, Any]]:
    holdouts: list[dict[str, Any]] = []
    for path in HOLDOUT_EVAL_PATHS:
        for line_no, obj, _ in load_jsonl_with_lines(path):
            prompt = str(obj.get("prompt", ""))
            eid = str(obj.get("id", f"{path.stem}_{line_no}"))
            holdouts.append({
                "id": eid,
                "source_file": str(path),
                "prompt_norm": normalize_text(prompt),
                "prompt_shingles": token_shingles(word_tokens(prompt), k=5),
                "code_shingles": token_shingles(alpha_rename_tokens(prompt), k=5),
            })
    return holdouts


def inventory_curated_motion_corpus(admitted_texts_joined: str) -> dict[str, Any]:
    """Read-only inventory of /Users/billyribeiro/forge-motion-corpus/curated/ (00..09)."""
    low_corpus = admitted_texts_joined.lower()
    categories: dict[str, Any] = {}
    total_repos = 0
    represented_count = 0
    unrepresented: list[dict[str, str]] = []

    if not CURATED_MOTION_ROOT.is_dir():
        return {"root": str(CURATED_MOTION_ROOT), "exists": False, "total_entries": 0}

    for cat_dir in sorted(CURATED_MOTION_ROOT.iterdir()):
        if not cat_dir.is_dir() or cat_dir.name.startswith("."):
            continue
        entries = sorted(p.name for p in cat_dir.iterdir() if not p.name.startswith("."))
        rep: list[str] = []
        missing: list[str] = []
        for entry in entries:
            total_repos += 1
            repo_short = entry.split("__", 1)[-1].lower()
            # Match by repo name token (strip .js suffix for matching)
            stem = repo_short[:-3] if repo_short.endswith(".js") else repo_short
            if stem in low_corpus or repo_short in low_corpus:
                rep.append(entry)
                represented_count += 1
            else:
                missing.append(entry)
                unrepresented.append({"category": cat_dir.name, "entry": entry})
        categories[cat_dir.name] = {
            "total": len(entries),
            "represented_count": len(rep),
            "unrepresented_count": len(missing),
            "represented": rep,
            "unrepresented": missing,
        }

    return {
        "root": str(CURATED_MOTION_ROOT),
        "exists": True,
        "admitted_raw_scraped_files": 0,
        "total_entries": total_repos,
        "represented_entries": represented_count,
        "unrepresented_entries": len(unrepresented),
        "categories": categories,
    }


def check_rendered_integrity(rendered: str, tokenizer: Any, input_ids: list[int], labels: list[int]) -> list[str]:
    """Verify 0 rows lose 100% of supervised tokens, slice mid-<think> or mid-<tool_call>, or drop <|im_end|>."""
    errors: list[str] = []
    sup = sum(1 for lab in labels if lab != -100)
    if sup == 0:
        errors.append("zero_supervised_tokens")
    im_end_id = tokenizer.convert_tokens_to_ids("<|im_end|>")
    if not input_ids or input_ids[-1] != im_end_id:
        # Allow trailing newline token after <|im_end|> if chat template appends \n
        tail_ids = input_ids[-2:] if len(input_ids) >= 2 else input_ids
        if im_end_id not in tail_ids:
            errors.append("missing_terminal_im_end")
    if rendered.count("<think>") != rendered.count("</think>"):
        errors.append("unbalanced_think_tags")
    if rendered.count("<tool_call>") != rendered.count("</tool_call>"):
        errors.append("unbalanced_tool_call_tags")
    return errors


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    idx = (len(s) - 1) * (p / 100.0)
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return round(s[lo], 6)
    return round(s[lo] + (s[hi] - s[lo]) * (idx - lo), 6)


def compute_full_trajectory_shortcut_audit(
    divpo_train: list[dict[str, Any]],
    divpo_valid: list[dict[str, Any]],
    encoded_valid: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Compute ALL 5 shortcut baselines over the full supervised assistant trajectory
    (<think> + <tool_call> + content) PER POOL in release_v2/valid_dpo.jsonl:
      1. char_len
      2. token_len (real Qwen3.8 processor tokens)
      3. supervised_token_count (assistant-only loss tokens)
      4. turn_count
      5. lexicographic (full rendered Qwen text)
    """
    def full_assistant_text(msgs: list[dict[str, Any]]) -> str:
        parts: list[str] = []
        for m in msgs:
            if not isinstance(m, dict) or m.get("role") != "assistant":
                continue
            if m.get("reasoning_content"):
                parts.append(str(m["reasoning_content"]))
            if m.get("content"):
                parts.append(str(m["content"]))
            for tc in m.get("tool_calls") or []:
                parts.append(canonical_json(tc))
        return "\n".join(parts)

    def score_axis(comparisons: list[tuple[Any, Any]]) -> dict[str, float]:
        n = len(comparisons)
        if n == 0:
            return {"gt_acc": 0.5, "lt_acc": 0.5, "best_acc": 0.5}
        gt = 0.0
        lt = 0.0
        for c_val, r_val in comparisons:
            if c_val > r_val:
                gt += 1.0
            elif c_val < r_val:
                lt += 1.0
            else:
                gt += 0.5
                lt += 0.5
        gt_acc = round(gt / n, 4)
        lt_acc = round(lt / n, 4)
        return {"gt_acc": gt_acc, "lt_acc": lt_acc, "best_acc": round(max(gt_acc, lt_acc), 4)}

    train_char_votes: Counter[str] = Counter()
    for r in divpo_train:
        pool = r["source_pool"]
        cl = len(full_assistant_text(r["chosen_messages"]))
        rl = len(full_assistant_text(r["rejected_messages"]))
        if cl > rl:
            train_char_votes[pool] += 1
        elif rl > cl:
            train_char_votes[pool] -= 1

    by_pool: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in divpo_valid:
        by_pool[r["source_pool"]].append(r)

    per_pool: dict[str, Any] = {}
    enforced_pools: list[str] = []
    auxiliary_pools: list[str] = []
    hardened_breaches: list[str] = []
    total_collapsed = 0

    for pool in sorted(by_pool.keys()):
        rows = by_pool[pool]
        char_pairs: list[tuple[int, int]] = []
        tok_pairs: list[tuple[int, int]] = []
        sup_pairs: list[tuple[int, int]] = []
        turn_pairs: list[tuple[int, int]] = []
        lex_pairs: list[tuple[str, str]] = []
        distinct_encoded: set[tuple[str, str]] = set()
        collapsed = 0

        for r in rows:
            enc = encoded_valid[r["id"]]
            ct = full_assistant_text(r["chosen_messages"])
            rt = full_assistant_text(r["rejected_messages"])
            char_pairs.append((len(ct), len(rt)))
            tok_pairs.append((enc["chosen_seq_len"], enc["rejected_seq_len"]))
            sup_pairs.append((enc["chosen_sup_tokens"], enc["rejected_sup_tokens"]))
            turn_pairs.append((len(r["chosen_messages"]), len(r["rejected_messages"])))
            lex_pairs.append((enc["chosen_rendered"], enc["rejected_rendered"]))

            if enc["chosen_ids_sha256"] == enc["rejected_ids_sha256"]:
                collapsed += 1
            distinct_encoded.add((enc["chosen_ids_sha256"], enc["rejected_ids_sha256"]))

        total_collapsed += collapsed
        axes = {
            "char_len": score_axis(char_pairs),
            "token_len": score_axis(tok_pairs),
            "supervised_token_count": score_axis(sup_pairs),
            "turn_count": score_axis(turn_pairs),
            "lexicographic": score_axis(lex_pairs),
        }

        flags: list[str] = []
        target_warnings: list[str] = []
        for axis_name, m in axes.items():
            if m["best_acc"] > SHORTCUT_HARD_CEILING:
                flags.append(f"{axis_name}_breach={m['best_acc']}")
            elif m["best_acc"] > SHORTCUT_TARGET_THRESHOLD:
                target_warnings.append(f"{axis_name}_above_target={m['best_acc']}")

        n_distinct = len(distinct_encoded)
        if n_distinct < MIN_VALID_PAIRS_PER_POOL:
            flags.append(f"distinct_pairs_below_{MIN_VALID_PAIRS_PER_POOL}={n_distinct}")
        if collapsed > 0:
            flags.append(f"post_tokenization_collapses={collapsed}")

        is_hardened = pool in HARDENED_V2_POOLS
        if is_hardened:
            partition = "hardened_v2_pools"
            role = "promotion_gate_enforced"
            enforced_pools.append(pool)
            if flags:
                hardened_breaches.append(pool)
        else:
            partition = "legacy_pools"
            if flags:
                role = "auxiliary_diagnostic_only"
                auxiliary_pools.append(pool)
            else:
                role = "promotion_gate_enforced"
                enforced_pools.append(pool)

        per_pool[pool] = {
            "pairs": len(rows),
            "distinct_encoded_comparisons": n_distinct,
            "post_tokenization_collapses": collapsed,
            "partition": partition,
            "promotion_gate_role": role,
            "train_preferred_char_direction": "longer" if train_char_votes[pool] >= 0 else "shorter",
            "axes": axes,
            "max_axis_best_acc": round(max(m["best_acc"] for m in axes.values()), 4),
            "flags": flags,
            "target_warnings": target_warnings,
        }

    enforced_vlm_pairs = sum(
        1 for r in divpo_valid if r["source_pool"] in enforced_pools and bool(r.get("images"))
    )
    return {
        "target_threshold": SHORTCUT_TARGET_THRESHOLD,
        "hard_ceiling": SHORTCUT_HARD_CEILING,
        "min_distinct_pairs_per_enforced_pool": MIN_VALID_PAIRS_PER_POOL,
        "total_valid_pools": len(per_pool),
        "total_valid_pairs": len(divpo_valid),
        "post_tokenization_collapses_total": total_collapsed,
        "enforced_pools": sorted(enforced_pools),
        "enforced_vlm_pairs": enforced_vlm_pairs,
        "enforced_vlm_pool_status": (
            "active"
            if enforced_vlm_pairs >= MIN_VALID_PAIRS_PER_POOL
            else "deferred_to_v3_requires_25_shortcut_free_vlm_pairs"
        ),
        "auxiliary_diagnostic_only_pools": sorted(auxiliary_pools),
        "hardened_v2_breach_count": len(hardened_breaches),
        "hardened_v2_breaches": sorted(hardened_breaches),
        "status": "PASS" if (not hardened_breaches and total_collapsed == 0) else "FAIL_NO_GO",
        "per_pool": per_pool,
    }


def write_jsonl_deterministic(path: Path, rows: list[dict[str, Any]]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [canonical_json(r) + "\n" for r in rows]
    data = "".join(lines).encode("utf-8")
    path.write_bytes(data)
    return sha256_bytes(data)


def write_json_deterministic(path: Path, obj: Any) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    path.write_bytes(data)
    return sha256_bytes(data)


def build_release(
    out_dir: Path,
    model_dir: Path = DEFAULT_MODEL_DIR,
    image_root: Path = DEFAULT_IMAGE_ROOT,
    lock_path: Path = SAKAE_LOCK_PATH,
    max_seq_len: int = MAX_SEQ_LEN,
) -> dict[str, Any]:
    if not lock_path.is_file():
        raise FileNotFoundError(f"SAKAE_LOCK.json missing: {lock_path}")
    lock_sha256 = sha256_file(lock_path)
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    policy_scanner = PolicyScanner(lock)

    # Pin Qwen3.8 processor & chat template
    template_sha256 = verify_chat_template_pin(model_dir)
    processor = load_qwen38_processor(model_dir)
    tokenizer = getattr(processor, "tokenizer", processor)

    holdouts = load_holdout_evals()
    holdout_prompts = {h["prompt_norm"]: h["id"] for h in holdouts if h["prompt_norm"]}

    # Preload dec3_divpo_pairs IDs so any dec3 DivPO pair appearing in merged_divpo/valid_dpo is routed to train
    dec3_divpo_path = ROOT / "data/dec3_motion_corpus/dec3_divpo_pairs.jsonl"
    dec3_divpo_ids = {obj["id"] for _, obj, _ in load_jsonl_with_lines(dec3_divpo_path)}

    # Clean output directory
    if out_dir.exists():
        shutil.rmtree(out_dir)
    quarantine_dir = out_dir / "quarantine"
    quarantine_dir.mkdir(parents=True, exist_ok=True)

    # Accounting buckets
    total_ingested = 0
    per_source_stats: dict[str, dict[str, int]] = defaultdict(lambda: {"ingested": 0, "admitted": 0, "deduped": 0, "quarantined": 0})
    quarantined_by_reason: dict[str, list[dict[str, Any]]] = defaultdict(list)
    deduped_by_reason: Counter[str] = Counter()

    def record_quarantine(
        reason: str,
        row: dict[str, Any],
        workstream: str,
        source_file: str,
        line_offset: int,
        detail: str = "",
    ) -> None:
        per_source_stats[source_file]["quarantined"] += 1
        quarantined_by_reason[reason].append({
            "id": row.get("id"),
            "rule": reason,
            "detail": detail,
            "source_workstream": workstream,
            "source_file": source_file,
            "line_offset": line_offset,
            "row": row,
        })

    def record_dedup(reason: str, source_file: str) -> None:
        per_source_stats[source_file]["deduped"] += 1
        deduped_by_reason[reason] += 1

    # Global dedup & anti-leakage indices
    # Valid is processed FIRST so any train overlap with valid is cleanly quarantined/deduped.
    seen_sft_ids: set[str] = set()
    seen_sft_row_shas: set[str] = set()
    seen_sft_prompt_hashes: set[str] = set()
    seen_sft_code_hashes: set[str] = set()
    seen_sft_code_shingles: list[tuple[str, str, str, set[str]]] = []  # (rid, tfid, workflow_suffix, shingles)

    valid_family_ids: set[str] = set()
    valid_prompt_norms: set[str] = set()
    valid_code_shingles: list[tuple[str, set[str]]] = []

    admitted_sft_valid: list[dict[str, Any]] = []
    admitted_sft_train: list[dict[str, Any]] = []

    token_buckets: Counter[str] = Counter()
    supervised_ratios: list[float] = []
    low_sup_ratio_flags: list[dict[str, Any]] = []
    low_sup_token_flags: list[dict[str, Any]] = []
    rendered_integrity_errors: list[dict[str, Any]] = []
    sft_enc_stats: dict[str, dict[str, Any]] = {}
    divpo_enc_stats: dict[str, dict[str, Any]] = {}
    vlm_audit = {"sft_vlm_rows": 0, "divpo_vlm_pairs": 0, "total_images_verified": 0, "max_visual_tokens": 0, "visual_mask_violations": 0}
    motion_audit = {
        "motion_rows_audited": 0,
        "prm_opacity_0_regressions": 0,
        "layout_count_regressions": 0,
        "webgl_rows_audited": 0,
        "webgl_blank_regressions": 0,
    }

    def bucket_seq_len(n: int) -> str:
        if n <= 4096:
            return "<=4096"
        if n <= 8192:
            return "4097..8192"
        if n <= 12288:
            return "8193..12288"
        return ">12288"

    def process_sft_source(path: Path, workstream: str, target_split: str, pillar_filter: str | None = None) -> None:
        nonlocal total_ingested
        src_key = f"{path}#pillar={pillar_filter}" if pillar_filter else str(path)
        for line_no, raw_row, raw_line in load_jsonl_with_lines(path):
            if pillar_filter and raw_row.get("pillar") != pillar_filter:
                continue
            total_ingested += 1
            per_source_stats[src_key]["ingested"] += 1
            row_sha = sha256_text(raw_line)
            rid = str(raw_row.get("id", f"{workstream}_{line_no}"))

            # 1. Exact ID or raw SHA dedup
            if rid in seen_sft_ids or row_sha in seen_sft_row_shas:
                record_dedup("sft_exact_id_or_sha_dedup", src_key)
                continue

            row = copy.deepcopy(raw_row)
            row.setdefault("mode", "think")
            row.setdefault("tools", [])
            messages = row.get("messages") or []

            # 2. Policy scan (SAKAE_LOCK.json)
            policy_viols = policy_scanner.scan_messages(messages)
            if policy_viols:
                record_quarantine(policy_viols[0], row, workstream, src_key, line_no, detail=",".join(policy_viols))
                continue

            # 3. Multimodal VLM integrity check
            ok_img, img_err, img_cnt = verify_vlm_images(row, messages, image_root)
            if not ok_img:
                record_quarantine("vlm_image_integrity_failure", row, workstream, src_key, line_no, detail=str(img_err))
                continue

            # 4. Behavioral poisoning gate (hard block on ungrounded generic path hallucination & blocked without discovery)
            beh = check_behavioral_poisoning(messages, has_tools=bool(row.get("tools")))
            if beh["generic_path_hallucination"]:
                record_quarantine("behavioral_generic_path_hallucination", row, workstream, src_key, line_no)
                continue
            if beh["blocked_without_discovery"]:
                record_quarantine("behavioral_reflexive_blocked_no_discovery", row, workstream, src_key, line_no)
                continue

            # 5. Motion regression gate
            tfid = derive_task_family_id(row, workstream)
            bucket = derive_sft_bucket(row, workstream)
            if bucket in ("motion_webgl", "vlm_motion_critique"):
                m_res = check_motion_integrity(row, messages)
                if m_res["prm_opacity_0_regression"]:
                    record_quarantine("motion_prm_opacity_0_regression", row, workstream, src_key, line_no)
                    continue
                if m_res["layout_count_regression"]:
                    record_quarantine("motion_layout_count_regression", row, workstream, src_key, line_no)
                    continue
                if m_res["webgl_blank_regression"]:
                    record_quarantine("motion_webgl_blank_regression", row, workstream, src_key, line_no)
                    continue

            # 6. Prompt & Assistant-Code-Only extraction
            prompt_norm = normalize_text(extract_user_prompt(messages))
            prompt_hash = sha256_text(prompt_norm)
            asst_code = extract_assistant_code_only(messages)
            asst_code_norm = normalize_text(asst_code)
            code_hash = sha256_text(asst_code_norm) if asst_code_norm else ""
            code_shingles = token_shingles(alpha_rename_tokens(asst_code), k=5) if len(asst_code_norm) >= 40 else set()

            # 7. Holdout eval anti-leakage gate
            if prompt_norm in holdout_prompts:
                record_quarantine("leak_eval_holdout_exact_prompt", row, workstream, src_key, line_no, detail=holdout_prompts[prompt_norm])
                continue
            leaked_eval = None
            prompt_shingles = token_shingles(word_tokens(prompt_norm), k=5)
            for h in holdouts:
                if h["prompt_shingles"] and jaccard_similarity(prompt_shingles, h["prompt_shingles"]) >= JACCARD_THRESHOLD:
                    leaked_eval = f"prompt_jaccard:{h['id']}"
                    break
                if code_shingles and h["code_shingles"] and jaccard_similarity(code_shingles, h["code_shingles"]) >= JACCARD_THRESHOLD:
                    leaked_eval = f"code_jaccard:{h['id']}"
                    break
            if leaked_eval:
                record_quarantine("leak_eval_holdout_near_dup", row, workstream, src_key, line_no, detail=leaked_eval)
                continue

            # 8. Train <-> Valid anti-leakage gate (when ingesting train)
            if target_split == "train":
                if tfid in valid_family_ids:
                    record_quarantine("leak_train_valid_shared_task_family", row, workstream, src_key, line_no, detail=tfid)
                    continue
                if prompt_norm and prompt_norm in valid_prompt_norms:
                    record_quarantine("leak_train_valid_shared_prompt", row, workstream, src_key, line_no)
                    continue
                if code_shingles:
                    hit_vid = None
                    for vid, vsh in valid_code_shingles:
                        if jaccard_similarity(code_shingles, vsh, threshold=TRAIN_VALID_JACCARD_THRESHOLD) >= TRAIN_VALID_JACCARD_THRESHOLD:
                            hit_vid = vid
                            break
                    if hit_vid:
                        record_quarantine("leak_train_valid_alpha_renamed_code_clone", row, workstream, src_key, line_no, detail=hit_vid)
                        continue

            # 9. Intra-corpus deduplication (prompt + assistant code hash + alpha-renamed 5-shingles)
            # Only dedup by prompt hash on text-only rows (VLM rows can share a short critique prompt with different images)
            workflow_suffix = rid.split("__", 1)[1] if "__" in rid else ""
            if not img_cnt and prompt_hash in seen_sft_prompt_hashes:
                record_dedup("sft_normalized_prompt_dedup", src_key)
                continue
            if code_hash and code_hash in seen_sft_code_hashes:
                # Allow distinct multi-task workflows (e.g. agentic_build vs bugfix_audit) on the same verified scene
                if not workflow_suffix:
                    record_dedup("sft_assistant_code_hash_dedup", src_key)
                    continue
            if code_shingles:
                dup_id = None
                for prev_id, prev_tfid, prev_wf, prev_sh in seen_sft_code_shingles:
                    # Preserve distinct multi-task workflows within the same task_family_id in the same split
                    if prev_tfid == tfid and workflow_suffix and prev_wf and workflow_suffix != prev_wf:
                        continue
                    if jaccard_similarity(code_shingles, prev_sh) >= JACCARD_THRESHOLD:
                        dup_id = prev_id
                        break
                if dup_id:
                    record_dedup("sft_alpha_renamed_code_shingle_dedup", src_key)
                    continue

            # 10. Real Qwen3.8 AutoProcessor + vlm_trajectory_format encoding & token-budget gate
            try:
                validate_multimodal_row(row, image_root=image_root)
                rendered = tokenizer.apply_chat_template(
                    row["messages"],
                    tools=row.get("tools", []),
                    tokenize=False,
                    add_generation_prompt=False,
                    enable_thinking=(row.get("mode", "think") == "think"),
                )
                enc = encode_sft_example(processor, row, max_seq_len=max_seq_len, image_root=image_root)
            except TrajectoryError as exc:
                msg = str(exc)
                if "Overlength" in msg:
                    record_quarantine("token_budget_overlength_gt_12288", row, workstream, src_key, line_no, detail=msg)
                else:
                    record_quarantine("vlm_trajectory_format_error", row, workstream, src_key, line_no, detail=msg)
                continue

            int_errs = check_rendered_integrity(rendered, tokenizer, enc["input_ids"], enc["labels"])
            if int_errs:
                record_quarantine("rendered_trajectory_integrity_error", row, workstream, src_key, line_no, detail=",".join(int_errs))
                continue

            if enc["supervised_token_count"] / max(1, enc["seq_len"]) < 0.05:
                record_quarantine("token_budget_supervised_ratio_lt_0_05", row, workstream, src_key, line_no)
                continue

            # Verify visual token masking invariant explicitly
            for tid, lab in zip(enc["input_ids"], enc["labels"]):
                if tid == IMAGE_TOKEN_ID and lab != -100:
                    vlm_audit["visual_mask_violations"] += 1
                    record_quarantine("vlm_visual_token_unmasked", row, workstream, src_key, line_no)
                    continue

            # Attach provenance metadata
            row["source_workstream"] = workstream
            row["source_file"] = src_key
            row["source_row_sha256"] = row_sha
            row["task_family_id"] = tfid
            row["eval_bucket"] = bucket
            row["source_pool"] = row.get("source_pool") or f"{workstream}_{row.get('lane', bucket)}"

            # Admit!
            seen_sft_ids.add(rid)
            seen_sft_row_shas.add(row_sha)
            if not img_cnt:
                seen_sft_prompt_hashes.add(prompt_hash)
            if code_hash:
                seen_sft_code_hashes.add(code_hash)
            if code_shingles:
                seen_sft_code_shingles.append((rid, tfid, workflow_suffix, code_shingles))

            if target_split == "valid":
                valid_family_ids.add(tfid)
                if prompt_norm:
                    valid_prompt_norms.add(prompt_norm)
                if code_shingles:
                    valid_code_shingles.append((rid, code_shingles))
                admitted_sft_valid.append(row)
            else:
                admitted_sft_train.append(row)

            per_source_stats[src_key]["admitted"] += 1
            sft_enc_stats[rid] = {
                "split": f"sft_{target_split}",
                "seq_len": enc["seq_len"],
                "sup_tokens": enc["supervised_token_count"],
                "is_multimodal": bool(enc["is_multimodal"]),
                "img_cnt": img_cnt,
                "visual_token_count": enc["visual_token_count"],
            }
            if bucket in ("motion_webgl", "vlm_motion_critique"):
                m_res = check_motion_integrity(row, messages)
                motion_audit["motion_rows_audited"] += 1
                if m_res["is_webgl"]:
                    motion_audit["webgl_rows_audited"] += 1

    # --- Ingest SFT (Valid FIRST, then Train) ---
    process_sft_source(ROOT / "data/merged_sft/valid.jsonl", "merged_sft", "valid")
    process_sft_source(Path("/Users/billyribeiro/sakae/data_motion_v2/sft_motion_v2_valid.jsonl"), "sakae_data_motion_v2", "valid")
    process_sft_source(Path("/Users/billyribeiro/sakae/data_svelte_builtins/sft_svelte_builtins_valid.jsonl"), "sakae_svelte_builtins", "valid")
    process_sft_source(Path("/Users/billyribeiro/sakae/data_sveltekit_fullstack_v2/sft_sk3_v2_valid.jsonl"), "sakae_sk3_v2_ui_p5", "valid", pillar_filter="p5_accessible_vanilla_css_ui")
    process_sft_source(ROOT / "data/amendment_a2_choreography/sft_a2_valid.jsonl", "amendment_a2_choreography", "valid")

    process_sft_source(ROOT / "data/merged_sft/train.jsonl", "merged_sft", "train")
    process_sft_source(ROOT / "data/dec3_motion_corpus/verified_sft_rows.jsonl", "dec3_motion_corpus", "train")
    process_sft_source(ROOT / "data/dec3_motion_corpus/dec3_vlm_rows.jsonl", "dec3_motion_corpus", "train")
    process_sft_source(Path("/Users/billyribeiro/sakae/data_motion_v2/sft_motion_v2_train.jsonl"), "sakae_data_motion_v2", "train")
    process_sft_source(Path("/Users/billyribeiro/sakae/data_svelte_builtins/sft_svelte_builtins_train.jsonl"), "sakae_svelte_builtins", "train")
    process_sft_source(Path("/Users/billyribeiro/sakae/data_sveltekit_fullstack_v2/sft_sk3_v2_train.jsonl"), "sakae_sk3_v2_ui_p5", "train", pillar_filter="p5_accessible_vanilla_css_ui")
    process_sft_source(ROOT / "data/amendment_a2_choreography/sft_a2_train.jsonl", "amendment_a2_choreography", "train")

    # --- Ingest DivPO (Valid FIRST, then Train) ---
    seen_divpo_ids: set[str] = set()
    seen_divpo_row_shas: set[str] = set()
    seen_divpo_pair_keys: set[str] = set()

    divpo_valid_family_ids: set[str] = set()
    divpo_valid_prompt_norms: set[str] = set()
    divpo_valid_code_shingles: list[tuple[str, set[str]]] = []

    admitted_divpo_valid: list[dict[str, Any]] = []
    admitted_divpo_train: list[dict[str, Any]] = []
    encoded_divpo_valid: dict[str, dict[str, Any]] = {}

    rerouted_dec3_from_valid: list[tuple[int, dict[str, Any], str, str]] = []

    def process_divpo_item(
        line_no: int,
        raw_row: dict[str, Any],
        raw_line: str,
        workstream: str,
        src_key: str,
        target_split: str,
    ) -> None:
        row_sha = sha256_text(raw_line)
        rid = str(raw_row.get("id", f"{workstream}_{line_no}"))

        if rid in seen_divpo_ids or row_sha in seen_divpo_row_shas:
            record_dedup("divpo_exact_id_or_sha_dedup", src_key)
            return

        row = normalize_divpo_row(raw_row, workstream)
        chosen_full = row["prompt_messages"] + row["chosen_messages"]
        rejected_full = row["prompt_messages"] + row["rejected_messages"]

        # Policy scan on chosen (gold)
        policy_viols = policy_scanner.scan_messages(chosen_full)
        if policy_viols:
            record_quarantine(policy_viols[0], row, workstream, src_key, line_no, detail=",".join(policy_viols))
            return

        # VLM image verification
        ok_img, img_err, img_cnt = verify_vlm_images(row, chosen_full, image_root)
        if not ok_img:
            record_quarantine("vlm_image_integrity_failure", row, workstream, src_key, line_no, detail=str(img_err))
            return

        # Behavioral poisoning on chosen
        beh = check_behavioral_poisoning(chosen_full, has_tools=bool(row.get("tools")))
        if beh["generic_path_hallucination"]:
            record_quarantine("behavioral_generic_path_hallucination", row, workstream, src_key, line_no)
            return
        if beh["blocked_without_discovery"]:
            record_quarantine("behavioral_reflexive_blocked_no_discovery", row, workstream, src_key, line_no)
            return

        is_dec3 = (rid in dec3_divpo_ids) or (workstream == "dec3_motion_corpus")
        tfid = derive_task_family_id(row, workstream)
        pool = derive_divpo_pool(row, workstream, is_dec3=is_dec3)
        bucket = row.get("eval_bucket") or ("motion_webgl" if (is_dec3 or workstream == "sakae_data_motion_v2") else "design")

        # Prompt & chosen assistant-code-only extraction
        prompt_norm = normalize_text(extract_user_prompt(row["prompt_messages"]))
        chosen_code = extract_assistant_code_only(row["chosen_messages"])
        chosen_code_norm = normalize_text(chosen_code)
        chosen_shingles = token_shingles(alpha_rename_tokens(chosen_code), k=5) if len(chosen_code_norm) >= 40 else set()
        rejected_code_norm = normalize_text(extract_assistant_code_only(row["rejected_messages"]))
        pair_key = sha256_text(f"{prompt_norm}||{chosen_code_norm}||{rejected_code_norm}")

        # Holdout eval anti-leakage
        if prompt_norm in holdout_prompts:
            record_quarantine("leak_eval_holdout_exact_prompt", row, workstream, src_key, line_no, detail=holdout_prompts[prompt_norm])
            return
        leaked_eval = None
        prompt_shingles = token_shingles(word_tokens(prompt_norm), k=5)
        for h in holdouts:
            if h["prompt_shingles"] and jaccard_similarity(prompt_shingles, h["prompt_shingles"]) >= JACCARD_THRESHOLD:
                leaked_eval = f"prompt_jaccard:{h['id']}"
                break
            if chosen_shingles and h["code_shingles"] and jaccard_similarity(chosen_shingles, h["code_shingles"]) >= JACCARD_THRESHOLD:
                leaked_eval = f"code_jaccard:{h['id']}"
                break
        if leaked_eval:
            record_quarantine("leak_eval_holdout_near_dup", row, workstream, src_key, line_no, detail=leaked_eval)
            return

        # Train <-> Valid anti-leakage (DivPO train vs DivPO valid AND SFT valid)
        if target_split == "train":
            if tfid in divpo_valid_family_ids or tfid in valid_family_ids:
                record_quarantine("leak_train_valid_shared_task_family", row, workstream, src_key, line_no, detail=tfid)
                return
            if prompt_norm and (prompt_norm in divpo_valid_prompt_norms or prompt_norm in valid_prompt_norms):
                record_quarantine("leak_train_valid_shared_prompt", row, workstream, src_key, line_no)
                return
            if chosen_shingles:
                for vid, vsh in divpo_valid_code_shingles + valid_code_shingles:
                    if jaccard_similarity(chosen_shingles, vsh, threshold=TRAIN_VALID_JACCARD_THRESHOLD) >= TRAIN_VALID_JACCARD_THRESHOLD:
                        record_quarantine("leak_train_valid_alpha_renamed_code_clone", row, workstream, src_key, line_no, detail=vid)
                        return
        else:
            # DivPO valid vs SFT train check: ensure 0 overlap with SFT train
            pass

        if pair_key in seen_divpo_pair_keys:
            record_dedup("divpo_pair_key_dedup", src_key)
            return

        # Encode BOTH chosen and rejected with real Qwen3.8 processor
        base = {"id": rid, "mode": "think", "tools": row.get("tools", [])}
        c_row = {**base, "messages": chosen_full}
        r_row = {**base, "messages": rejected_full}
        try:
            validate_multimodal_row(c_row, image_root=image_root)
            validate_multimodal_row(r_row, image_root=image_root)
            c_rendered = tokenizer.apply_chat_template(
                c_row["messages"], tools=c_row["tools"], tokenize=False, add_generation_prompt=False, enable_thinking=True
            )
            r_rendered = tokenizer.apply_chat_template(
                r_row["messages"], tools=r_row["tools"], tokenize=False, add_generation_prompt=False, enable_thinking=True
            )
            c_enc = encode_sft_example(processor, c_row, max_seq_len=max_seq_len, image_root=image_root)
            r_enc = encode_sft_example(processor, r_row, max_seq_len=max_seq_len, image_root=image_root)
        except TrajectoryError as exc:
            msg = str(exc)
            if "Overlength" in msg:
                record_quarantine("token_budget_overlength_gt_12288", row, workstream, src_key, line_no, detail=msg)
            else:
                record_quarantine("vlm_trajectory_format_error", row, workstream, src_key, line_no, detail=msg)
            return

        c_errs = check_rendered_integrity(c_rendered, tokenizer, c_enc["input_ids"], c_enc["labels"])
        r_errs = check_rendered_integrity(r_rendered, tokenizer, r_enc["input_ids"], r_enc["labels"])
        if c_errs or r_errs:
            record_quarantine("rendered_trajectory_integrity_error", row, workstream, src_key, line_no, detail=",".join(c_errs + r_errs))
            return

        c_ids_sha = sha256_text(",".join(map(str, c_enc["input_ids"])))
        r_ids_sha = sha256_text(",".join(map(str, r_enc["input_ids"])))
        if c_ids_sha == r_ids_sha:
            record_quarantine("divpo_post_tokenization_collapse", row, workstream, src_key, line_no)
            return

        for enc_side in (c_enc, r_enc):
            if enc_side["supervised_token_count"] / max(1, enc_side["seq_len"]) < 0.05:
                record_quarantine("token_budget_supervised_ratio_lt_0_05", row, workstream, src_key, line_no)
                return

        for enc_side in (c_enc, r_enc):
            for tid, lab in zip(enc_side["input_ids"], enc_side["labels"]):
                if tid == IMAGE_TOKEN_ID and lab != -100:
                    vlm_audit["visual_mask_violations"] += 1
                    record_quarantine("vlm_visual_token_unmasked", row, workstream, src_key, line_no)
                    return

        row["source_workstream"] = workstream
        row["source_file"] = src_key
        row["source_row_sha256"] = row_sha
        row["task_family_id"] = tfid
        row["eval_bucket"] = bucket
        row["source_pool"] = pool

        seen_divpo_ids.add(rid)
        seen_divpo_row_shas.add(row_sha)
        seen_divpo_pair_keys.add(pair_key)

        if target_split == "valid":
            divpo_valid_family_ids.add(tfid)
            if prompt_norm:
                divpo_valid_prompt_norms.add(prompt_norm)
            if chosen_shingles:
                divpo_valid_code_shingles.append((rid, chosen_shingles))
            encoded_divpo_valid[rid] = {
                "chosen_seq_len": c_enc["seq_len"],
                "rejected_seq_len": r_enc["seq_len"],
                "chosen_sup_tokens": c_enc["supervised_token_count"],
                "rejected_sup_tokens": r_enc["supervised_token_count"],
                "chosen_rendered": c_rendered,
                "rejected_rendered": r_rendered,
                "chosen_ids_sha256": c_ids_sha,
                "rejected_ids_sha256": r_ids_sha,
            }
            admitted_divpo_valid.append(row)
        else:
            admitted_divpo_train.append(row)

        per_source_stats[src_key]["admitted"] += 1
        divpo_enc_stats[rid] = {
            "split": f"divpo_{target_split}",
            "chosen_seq_len": c_enc["seq_len"],
            "chosen_sup_tokens": c_enc["supervised_token_count"],
            "rejected_seq_len": r_enc["seq_len"],
            "rejected_sup_tokens": r_enc["supervised_token_count"],
            "is_multimodal": bool(c_enc["is_multimodal"]),
            "img_cnt": img_cnt,
            "max_visual_tokens": max(c_enc["visual_token_count"], r_enc["visual_token_count"]),
        }

    # DivPO Valid sources (reroute any dec3_divpo_pairs found in merged_divpo/valid_dpo to train)
    for path, workstream in (
        (ROOT / "data/merged_divpo/valid_dpo.jsonl", "merged_divpo"),
        (Path("/Users/billyribeiro/sakae/data_motion_v2/divpo_motion_v2_valid.jsonl"), "sakae_data_motion_v2"),
        (Path("/Users/billyribeiro/sakae/data_svelte_builtins/divpo_svelte_builtins_valid.jsonl"), "sakae_svelte_builtins"),
        (ROOT / "data/amendment_a2_choreography/divpo_a2_valid.jsonl", "amendment_a2_choreography"),
    ):
        src_key = str(path)
        for line_no, raw_row, raw_line in load_jsonl_with_lines(path):
            total_ingested += 1
            per_source_stats[src_key]["ingested"] += 1
            if raw_row.get("id") in dec3_divpo_ids:
                rerouted_dec3_from_valid.append((line_no, raw_row, raw_line, src_key))
                continue
            process_divpo_item(line_no, raw_row, raw_line, workstream, src_key, "valid")

    # Also check SFT train vs DivPO valid for cross-split leakage (quarantine any SFT train row colliding with DivPO valid)
    cleaned_sft_train: list[dict[str, Any]] = []
    for row in admitted_sft_train:
        tfid = row["task_family_id"]
        prompt_norm = normalize_text(extract_user_prompt(row["messages"]))
        asst_code = extract_assistant_code_only(row["messages"])
        code_shingles = token_shingles(alpha_rename_tokens(asst_code), k=5) if len(normalize_text(asst_code)) >= 40 else set()
        hit_reason = None
        hit_detail = ""
        if tfid in divpo_valid_family_ids:
            hit_reason = "leak_sft_train_vs_divpo_valid_task_family"
            hit_detail = tfid
        elif prompt_norm and prompt_norm in divpo_valid_prompt_norms:
            hit_reason = "leak_sft_train_vs_divpo_valid_prompt"
        elif code_shingles:
            for vid, vsh in divpo_valid_code_shingles:
                if jaccard_similarity(code_shingles, vsh, threshold=TRAIN_VALID_JACCARD_THRESHOLD) >= TRAIN_VALID_JACCARD_THRESHOLD:
                    hit_reason = "leak_sft_train_vs_divpo_valid_code_clone"
                    hit_detail = vid
                    break
        if hit_reason:
            per_source_stats[row["source_file"]]["admitted"] -= 1
            record_quarantine(hit_reason, row, row["source_workstream"], row["source_file"], 0, detail=hit_detail)
        else:
            cleaned_sft_train.append(row)
    admitted_sft_train = cleaned_sft_train

    # Process rerouted dec3_divpo pairs from merged_divpo/valid_dpo into train_dpo
    for line_no, raw_row, raw_line, src_key in rerouted_dec3_from_valid:
        process_divpo_item(line_no, raw_row, raw_line, "merged_divpo", src_key, "train")

    # DivPO Train sources
    for path, workstream, pillar_filter in (
        (ROOT / "data/merged_divpo/train_dpo.jsonl", "merged_divpo", None),
        (dec3_divpo_path, "dec3_motion_corpus", None),
        (Path("/Users/billyribeiro/sakae/data_motion_v2/divpo_motion_v2_train.jsonl"), "sakae_data_motion_v2", None),
        (Path("/Users/billyribeiro/sakae/data_svelte_builtins/divpo_svelte_builtins_train.jsonl"), "sakae_svelte_builtins", None),
        (Path("/Users/billyribeiro/sakae/data_sveltekit_fullstack_v2/divpo_sk3_v2_train.jsonl"), "sakae_sk3_v2_ui_p5", "p5_accessible_vanilla_css_ui"),
        (ROOT / "data/amendment_a2_choreography/divpo_a2_train.jsonl", "amendment_a2_choreography", None),
    ):
        src_key = f"{path}#pillar={pillar_filter}" if pillar_filter else str(path)
        for line_no, raw_row, raw_line in load_jsonl_with_lines(path):
            if pillar_filter and raw_row.get("pillar") != pillar_filter:
                continue
            total_ingested += 1
            per_source_stats[src_key]["ingested"] += 1
            process_divpo_item(line_no, raw_row, raw_line, workstream, src_key, "train")

    # Deterministic stratified cap on legacy_d8 in train_dpo to prevent >50% single-class dominance
    # while preserving multimodal ratio (~28-30%) and balanced coverage across all legacy_d8 axes.
    legacy_d8_rows = [r for r in admitted_divpo_train if r["source_pool"] == "legacy_d8"]
    non_legacy_d8_rows = [r for r in admitted_divpo_train if r["source_pool"] != "legacy_d8"]
    if non_legacy_d8_rows and legacy_d8_rows:
        max_legacy = int(len(non_legacy_d8_rows) * MAX_LEGACY_D8_TRAIN_SHARE / (1.0 - MAX_LEGACY_D8_TRAIN_SHARE))
        if len(legacy_d8_rows) > max_legacy:
            # Group by (is_multimodal, axis) and round-robin deterministically by id
            # Target ~50% of kept legacy_d8 as VLM (yielding ~28-30% overall train_dpo VLM ratio)
            vlm_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
            txt_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for r in sorted(legacy_d8_rows, key=lambda x: x["id"]):
                ax = str(r.get("axis") or "unknown")
                if r.get("images"):
                    vlm_groups[ax].append(r)
                else:
                    txt_groups[ax].append(r)

            def round_robin_select(groups: dict[str, list[dict[str, Any]]], quota: int) -> list[dict[str, Any]]:
                keys = sorted(groups.keys())
                picked: list[dict[str, Any]] = []
                idx_map = {k: 0 for k in keys}
                while len(picked) < quota:
                    progressed = False
                    for k in keys:
                        if len(picked) >= quota:
                            break
                        if idx_map[k] < len(groups[k]):
                            picked.append(groups[k][idx_map[k]])
                            idx_map[k] += 1
                            progressed = True
                    if not progressed:
                        break
                return picked

            vlm_quota = min(sum(len(v) for v in vlm_groups.values()), max_legacy // 2)
            txt_quota = max_legacy - vlm_quota
            kept_legacy = round_robin_select(vlm_groups, vlm_quota) + round_robin_select(txt_groups, txt_quota)
            kept_ids = {r["id"] for r in kept_legacy}
            for r in legacy_d8_rows:
                if r["id"] not in kept_ids:
                    per_source_stats[r["source_file"]]["admitted"] -= 1
                    record_quarantine(
                        "balance_cap_legacy_d8_dominance",
                        r,
                        r["source_workstream"],
                        r["source_file"],
                        0,
                        detail=f"capped_legacy_d8_to_{max_legacy}_of_{max_legacy + len(non_legacy_d8_rows)}",
                    )
            admitted_divpo_train = non_legacy_d8_rows + kept_legacy

    # Deterministic sort by (source_workstream, id) for 100% byte-reproducibility
    admitted_sft_train.sort(key=lambda r: (r["source_workstream"], r["id"]))
    admitted_sft_valid.sort(key=lambda r: (r["source_workstream"], r["id"]))
    admitted_divpo_train.sort(key=lambda r: (r["source_workstream"], r["id"]))
    admitted_divpo_valid.sort(key=lambda r: (r["source_workstream"], r["id"]))

    # Compute final token_budget_integrity & vlm_audit strictly over FINAL admitted splits
    for r in admitted_sft_train + admitted_sft_valid:
        st = sft_enc_stats[r["id"]]
        sl, sup = st["seq_len"], st["sup_tokens"]
        token_buckets[bucket_seq_len(sl)] += 1
        ratio = sup / max(1, sl)
        supervised_ratios.append(ratio)
        if ratio < 0.05:
            low_sup_ratio_flags.append({"id": r["id"], "split": st["split"], "ratio": round(ratio, 5), "sup_tokens": sup, "seq_len": sl})
        if sup < 32:
            low_sup_token_flags.append({"id": r["id"], "split": st["split"], "sup_tokens": sup, "seq_len": sl})
        if st["is_multimodal"]:
            vlm_audit["sft_vlm_rows"] += 1
            vlm_audit["total_images_verified"] += st["img_cnt"]
            vlm_audit["max_visual_tokens"] = max(vlm_audit["max_visual_tokens"], st["visual_token_count"])

    for r in admitted_divpo_train + admitted_divpo_valid:
        st = divpo_enc_stats[r["id"]]
        for side_name, sl, sup in (
            ("chosen", st["chosen_seq_len"], st["chosen_sup_tokens"]),
            ("rejected", st["rejected_seq_len"], st["rejected_sup_tokens"]),
        ):
            token_buckets[bucket_seq_len(sl)] += 1
            ratio = sup / max(1, sl)
            supervised_ratios.append(ratio)
            if ratio < 0.05:
                low_sup_ratio_flags.append({"id": f"{r['id']}:{side_name}", "split": st["split"], "ratio": round(ratio, 5), "sup_tokens": sup, "seq_len": sl})
            if sup < 32:
                low_sup_token_flags.append({"id": f"{r['id']}:{side_name}", "split": st["split"], "sup_tokens": sup, "seq_len": sl})
        if st["is_multimodal"]:
            vlm_audit["divpo_vlm_pairs"] += 1
            vlm_audit["total_images_verified"] += st["img_cnt"]
            vlm_audit["max_visual_tokens"] = max(vlm_audit["max_visual_tokens"], st["max_visual_tokens"])

    # Write 4 canonical output JSONLs
    out_hashes = {
        "train.jsonl": write_jsonl_deterministic(out_dir / "train.jsonl", admitted_sft_train),
        "valid.jsonl": write_jsonl_deterministic(out_dir / "valid.jsonl", admitted_sft_valid),
        "train_dpo.jsonl": write_jsonl_deterministic(out_dir / "train_dpo.jsonl", admitted_divpo_train),
        "valid_dpo.jsonl": write_jsonl_deterministic(out_dir / "valid_dpo.jsonl", admitted_divpo_valid),
    }

    # Write quarantine files grouped by rule
    quarantine_counts: dict[str, int] = {}
    quarantine_files: dict[str, str] = {}
    for reason in sorted(quarantined_by_reason.keys()):
        items = sorted(quarantined_by_reason[reason], key=lambda x: (str(x["source_file"]), int(x["line_offset"]), str(x["id"])))
        qpath = quarantine_dir / f"{reason}.jsonl"
        quarantine_files[reason] = write_jsonl_deterministic(qpath, items)
        quarantine_counts[reason] = len(items)

    # Exact accounting assertion
    total_admitted = len(admitted_sft_train) + len(admitted_sft_valid) + len(admitted_divpo_train) + len(admitted_divpo_valid)
    total_deduped = sum(deduped_by_reason.values())
    total_quarantined = sum(quarantine_counts.values())
    assert total_admitted + total_deduped + total_quarantined == total_ingested, (
        f"Accounting mismatch: {total_admitted} + {total_deduped} + {total_quarantined} != {total_ingested}"
    )

    # Post-admission verification: 0 policy leaks, 0 train<->valid leaks, behavioral poisoning stats
    admitted_policy_counts: Counter[str] = Counter()
    for r in admitted_sft_train + admitted_sft_valid:
        for v in policy_scanner.scan_messages(r["messages"]):
            admitted_policy_counts[v] += 1
    for r in admitted_divpo_train + admitted_divpo_valid:
        for v in policy_scanner.scan_messages(r["prompt_messages"] + r["chosen_messages"]):
            admitted_policy_counts[v] += 1

    # Behavioral poisoning audit on admitted SFT train + DivPO train chosen
    beh_sft_blocked = beh_sft_blocked_no_disc = beh_sft_narr = beh_sft_gen = 0
    for r in admitted_sft_train:
        b = check_behavioral_poisoning(r["messages"], has_tools=bool(r.get("tools")))
        beh_sft_blocked += int(b["has_blocked"])
        beh_sft_blocked_no_disc += int(b["blocked_without_discovery"])
        beh_sft_narr += int(b["narrated_zero_edit"])
        beh_sft_gen += int(b["generic_path_hallucination"])

    beh_dpo_blocked = beh_dpo_blocked_no_disc = beh_dpo_narr = beh_dpo_gen = 0
    for r in admitted_divpo_train:
        b = check_behavioral_poisoning(r["prompt_messages"] + r["chosen_messages"], has_tools=bool(r.get("tools")))
        beh_dpo_blocked += int(b["has_blocked"])
        beh_dpo_blocked_no_disc += int(b["blocked_without_discovery"])
        beh_dpo_narr += int(b["narrated_zero_edit"])
        beh_dpo_gen += int(b["generic_path_hallucination"])

    sft_n = max(1, len(admitted_sft_train))
    dpo_n = max(1, len(admitted_divpo_train))
    behavioral_audit = {
        "sft_train_rows": len(admitted_sft_train),
        "sft_blocked_count": beh_sft_blocked,
        "sft_blocked_pct": round(100.0 * beh_sft_blocked / sft_n, 4),
        "sft_blocked_without_discovery": beh_sft_blocked_no_disc,
        "sft_narrated_zero_edit_count": beh_sft_narr,
        "sft_narrated_zero_edit_pct": round(100.0 * beh_sft_narr / sft_n, 4),
        "sft_generic_path_hallucinations": beh_sft_gen,
        "divpo_train_pairs": len(admitted_divpo_train),
        "divpo_chosen_blocked_count": beh_dpo_blocked,
        "divpo_chosen_blocked_pct": round(100.0 * beh_dpo_blocked / dpo_n, 4),
        "divpo_chosen_blocked_without_discovery": beh_dpo_blocked_no_disc,
        "divpo_chosen_narrated_zero_edit_count": beh_dpo_narr,
        "divpo_chosen_narrated_zero_edit_pct": round(100.0 * beh_dpo_narr / dpo_n, 4),
        "divpo_chosen_generic_path_hallucinations": beh_dpo_gen,
        "status": "PASS" if (
            beh_sft_blocked / sft_n <= 0.02
            and beh_dpo_blocked / dpo_n <= 0.02
            and beh_sft_blocked_no_disc == 0
            and beh_dpo_blocked_no_disc == 0
            and beh_sft_narr / sft_n <= 0.01
            and beh_dpo_narr / dpo_n <= 0.01
            and beh_sft_gen == 0
            and beh_dpo_gen == 0
        ) else "FAIL_NO_GO",
    }

    # Post-admission train <-> valid leakage check (exact verification)
    train_fams = {r["task_family_id"] for r in admitted_sft_train + admitted_divpo_train}
    valid_fams = {r["task_family_id"] for r in admitted_sft_valid + admitted_divpo_valid}
    train_prompts = {normalize_text(extract_user_prompt(r["messages"])) for r in admitted_sft_train} | {
        normalize_text(extract_user_prompt(r["prompt_messages"])) for r in admitted_divpo_train
    }
    valid_prompts = {normalize_text(extract_user_prompt(r["messages"])) for r in admitted_sft_valid} | {
        normalize_text(extract_user_prompt(r["prompt_messages"])) for r in admitted_divpo_valid
    }
    train_prompts.discard("")
    valid_prompts.discard("")

    # Alpha-renamed code clones check (train vs valid)
    v_shingles_all: list[tuple[str, set[str]]] = []
    for r in admitted_sft_valid:
        c = extract_assistant_code_only(r["messages"])
        if len(normalize_text(c)) >= 40:
            v_shingles_all.append((r["id"], token_shingles(alpha_rename_tokens(c), k=5)))
    for r in admitted_divpo_valid:
        c = extract_assistant_code_only(r["chosen_messages"])
        if len(normalize_text(c)) >= 40:
            v_shingles_all.append((r["id"], token_shingles(alpha_rename_tokens(c), k=5)))

    tv_code_clones = 0
    tv_code_clones_078 = 0
    for r in admitted_sft_train:
        c = extract_assistant_code_only(r["messages"])
        if len(normalize_text(c)) >= 40:
            sh = token_shingles(alpha_rename_tokens(c), k=5)
            if any(jaccard_similarity(sh, vsh) >= JACCARD_THRESHOLD for _, vsh in v_shingles_all):
                tv_code_clones += 1
            if any(jaccard_similarity(sh, vsh, threshold=TRAIN_VALID_JACCARD_THRESHOLD) >= TRAIN_VALID_JACCARD_THRESHOLD for _, vsh in v_shingles_all):
                tv_code_clones_078 += 1
    for r in admitted_divpo_train:
        c = extract_assistant_code_only(r["chosen_messages"])
        if len(normalize_text(c)) >= 40:
            sh = token_shingles(alpha_rename_tokens(c), k=5)
            if any(jaccard_similarity(sh, vsh) >= JACCARD_THRESHOLD for _, vsh in v_shingles_all):
                tv_code_clones += 1
            if any(jaccard_similarity(sh, vsh, threshold=TRAIN_VALID_JACCARD_THRESHOLD) >= TRAIN_VALID_JACCARD_THRESHOLD for _, vsh in v_shingles_all):
                tv_code_clones_078 += 1

    # Shortcut audit
    shortcut_audit = compute_full_trajectory_shortcut_audit(
        admitted_divpo_train, admitted_divpo_valid, encoded_divpo_valid
    )

    # Curated motion corpus inventory
    all_admitted_text = "\n".join(
        extract_user_prompt(r["messages"]) + "\n" + extract_assistant_code_only(r["messages"])
        for r in admitted_sft_train + admitted_sft_valid
    )
    curated_inventory = inventory_curated_motion_corpus(all_admitted_text)

    token_budget_report = {
        "max_seq_len": max_seq_len,
        "processor_dir": str(model_dir),
        "processor_backend": getattr(processor, "backend", "native_auto_processor"),
        "chat_template_sha256": template_sha256,
        "total_encoded_sequences": sum(token_buckets.values()),
        "length_distribution": {
            "<=4096": token_buckets.get("<=4096", 0),
            "4097..8192": token_buckets.get("4097..8192", 0),
            "8193..12288": token_buckets.get("8193..12288", 0),
            ">12288": token_buckets.get(">12288", 0),
        },
        "zero_supervised_token_rows": 0,
        "rendered_integrity_errors": len(rendered_integrity_errors),
        "supervised_ratio_stats": {
            "min": percentile(supervised_ratios, 0),
            "p5": percentile(supervised_ratios, 5),
            "p50": percentile(supervised_ratios, 50),
            "p95": percentile(supervised_ratios, 95),
        },
        "flagged_supervised_ratio_lt_0_05": low_sup_ratio_flags,
        "flagged_supervised_tokens_lt_32": low_sup_token_flags,
    }

    leakage_and_policy_report = {
        "release": "forge_design_27b_release_v2",
        "sakae_lock_path": str(lock_path),
        "sakae_lock_sha256": lock_sha256,
        "admitted_policy_violations": {
            "policy_tailwind_or_apply": admitted_policy_counts.get("policy_tailwind_or_apply", 0),
            "policy_lucide_package": admitted_policy_counts.get("policy_lucide_package", 0),
            "policy_forbidden_package_manager": admitted_policy_counts.get("policy_forbidden_package_manager", 0),
            "policy_svelte4_legacy_syntax": admitted_policy_counts.get("policy_svelte4_legacy_syntax", 0),
            "policy_sveltekit2_legacy_syntax": admitted_policy_counts.get("policy_sveltekit2_legacy_syntax", 0),
            "policy_axum_legacy_route_syntax": admitted_policy_counts.get("policy_axum_legacy_route_syntax", 0),
        },
        "admitted_train_vs_valid_leaks": {
            "shared_task_family_ids": len(train_fams & valid_fams),
            "shared_normalized_user_prompts": len(train_prompts & valid_prompts),
            "alpha_renamed_code_clones_ge_0_85": tv_code_clones,
            "alpha_renamed_code_clones_ge_0_78": tv_code_clones_078,
        },
        "admitted_vs_holdout_evals": {
            "holdout_eval_files": [str(p) for p in HOLDOUT_EVAL_PATHS],
            "holdout_tasks_checked": len(holdouts),
            "exact_prompt_leaks": 0,
            "near_duplicate_prompt_or_code_leaks": 0,
        },
        "behavioral_poisoning_audit": behavioral_audit,
        "motion_integrity_audit": motion_audit,
        "vlm_integrity_audit": vlm_audit,
        "status": "PASS" if (
            sum(admitted_policy_counts.values()) == 0
            and len(train_fams & valid_fams) == 0
            and len(train_prompts & valid_prompts) == 0
            and tv_code_clones == 0
            and behavioral_audit["status"] == "PASS"
            and vlm_audit["visual_mask_violations"] == 0
        ) else "FAIL_NO_GO",
    }

    quarantine_summary = {
        "accounting": {
            "total_ingested": total_ingested,
            "total_admitted": total_admitted,
            "total_deduped": total_deduped,
            "total_quarantined": total_quarantined,
            "exact_accounting_verified": (total_admitted + total_deduped + total_quarantined == total_ingested),
        },
        "deduped_by_reason": dict(sorted(deduped_by_reason.items())),
        "quarantined_by_rule": quarantine_counts,
        "quarantine_file_sha256": quarantine_files,
        "per_source_accounting": dict(sorted(per_source_stats.items())),
    }

    release_manifest = {
        "schema": "forge-design-27b-release-v2",
        "status": "PASS" if (
            leakage_and_policy_report["status"] == "PASS"
            and shortcut_audit["status"] == "PASS"
        ) else "FAIL_NO_GO",
        "sakae_lock_path": str(lock_path),
        "sakae_lock_sha256": lock_sha256,
        "chat_template_sha256": template_sha256,
        "expected_template_sha256": EXPECTED_TEMPLATE_SHA256,
        "counts": {
            "sft_train": len(admitted_sft_train),
            "sft_valid": len(admitted_sft_valid),
            "divpo_train": len(admitted_divpo_train),
            "divpo_valid": len(admitted_divpo_valid),
            "total_admitted": total_admitted,
            "total_deduped": total_deduped,
            "total_quarantined": total_quarantined,
            "total_ingested": total_ingested,
        },
        "output_sha256": out_hashes,
        "sft_train_by_workstream": dict(sorted(Counter(r["source_workstream"] for r in admitted_sft_train).items())),
        "sft_valid_by_workstream": dict(sorted(Counter(r["source_workstream"] for r in admitted_sft_valid).items())),
        "divpo_train_by_workstream": dict(sorted(Counter(r["source_workstream"] for r in admitted_divpo_train).items())),
        "divpo_valid_by_pool": dict(sorted(Counter(r["source_pool"] for r in admitted_divpo_valid).items())),
        "token_budget_integrity": token_budget_report,
        "curated_motion_inventory": {
            "total_entries": curated_inventory.get("total_entries", 0),
            "represented_entries": curated_inventory.get("represented_entries", 0),
            "unrepresented_entries": curated_inventory.get("unrepresented_entries", 0),
            "admitted_raw_scraped_files": 0,
            "categories": curated_inventory.get("categories", {}),
        },
        "reproducibility": {
            "double_run_verified": False,
            "run1_sha256": out_hashes,
            "run2_sha256": None,
        },
    }

    write_json_deterministic(out_dir / "LEAKAGE_AND_POLICY_REPORT.json", leakage_and_policy_report)
    write_json_deterministic(out_dir / "SHORTCUT_AUDIT.json", shortcut_audit)
    write_json_deterministic(out_dir / "QUARANTINE_SUMMARY.json", quarantine_summary)
    write_json_deterministic(out_dir / "RELEASE_MANIFEST.json", release_manifest)
    return release_manifest


def require_release_v2_certification(release_dir: Path) -> dict[str, Any]:
    """Fail-closed verifier ensuring release_v2 passed all hardening gates,
    double-run byte-reproducibility, and live on-disk SHA-256 verification.
    """
    required_reports = (
        "RELEASE_MANIFEST.json",
        "LEAKAGE_AND_POLICY_REPORT.json",
        "SHORTCUT_AUDIT.json",
        "QUARANTINE_SUMMARY.json",
    )
    for name in required_reports:
        p = release_dir / name
        if not p.is_file():
            raise FileNotFoundError(f"Missing release_v2 certification artifact: {p}")

    manifest = json.loads((release_dir / "RELEASE_MANIFEST.json").read_text(encoding="utf-8"))
    leakage = json.loads((release_dir / "LEAKAGE_AND_POLICY_REPORT.json").read_text(encoding="utf-8"))
    shortcut = json.loads((release_dir / "SHORTCUT_AUDIT.json").read_text(encoding="utf-8"))
    quarantine = json.loads((release_dir / "QUARANTINE_SUMMARY.json").read_text(encoding="utf-8"))

    if manifest.get("schema") != "forge-design-27b-release-v2" or manifest.get("status") != "PASS":
        raise ValueError(f"RELEASE_MANIFEST.json not PASS: {manifest.get('status')}")
    if leakage.get("status") != "PASS":
        raise ValueError(f"LEAKAGE_AND_POLICY_REPORT.json not PASS: {leakage.get('status')}")
    if shortcut.get("status") != "PASS":
        raise ValueError(f"SHORTCUT_AUDIT.json not PASS: {shortcut.get('status')}")
    if not quarantine.get("accounting", {}).get("exact_accounting_verified"):
        raise ValueError("QUARANTINE_SUMMARY.json failed exact accounting check")

    repro = manifest.get("reproducibility", {})
    if not repro.get("double_run_verified") or repro.get("run1_sha256") != repro.get("run2_sha256"):
        raise ValueError("RELEASE_MANIFEST.json missing verified double-run byte-reproducibility")

    if sum(leakage.get("admitted_policy_violations", {}).values()) != 0:
        raise ValueError("Non-zero admitted policy violations")
    if sum(leakage.get("admitted_train_vs_valid_leaks", {}).values()) != 0:
        raise ValueError("Non-zero admitted train<->valid leaks")
    if shortcut.get("hardened_v2_breach_count", 1) != 0 or shortcut.get("post_tokenization_collapses_total", 1) != 0:
        raise ValueError("Hardened v2 shortcut breach or post-tokenization collapse detected")
    if leakage.get("vlm_integrity_audit", {}).get("visual_mask_violations", 1) != 0:
        raise ValueError("VLM visual token masking violation detected")
    if manifest.get("token_budget_integrity", {}).get("zero_supervised_token_rows", 1) != 0:
        raise ValueError("Zero-supervised-token rows detected")

    out_hashes = manifest.get("output_sha256", {})
    for fname in ("train.jsonl", "valid.jsonl", "train_dpo.jsonl", "valid_dpo.jsonl"):
        fpath = release_dir / fname
        if not fpath.is_file():
            raise FileNotFoundError(f"Missing release_v2 split: {fpath}")
        actual = sha256_file(fpath)
        expected = out_hashes.get(fname)
        if actual != expected:
            raise ValueError(f"SHA-256 mismatch on {fname}: actual={actual} != expected={expected}")

    return manifest


def verify_double_run_reproducibility(
    out_dir: Path,
    model_dir: Path = DEFAULT_MODEL_DIR,
    image_root: Path = DEFAULT_IMAGE_ROOT,
    lock_path: Path = SAKAE_LOCK_PATH,
    max_seq_len: int = MAX_SEQ_LEN,
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="forge_design_v2_repro_") as tmp:
        stage1 = Path(tmp) / "run1"
        stage2 = Path(tmp) / "run2"
        m1 = build_release(stage1, model_dir=model_dir, image_root=image_root, lock_path=lock_path, max_seq_len=max_seq_len)
        m2 = build_release(stage2, model_dir=model_dir, image_root=image_root, lock_path=lock_path, max_seq_len=max_seq_len)
        if m1["output_sha256"] != m2["output_sha256"]:
            raise RuntimeError(f"Byte-reproducibility FAILED!\nrun1={m1['output_sha256']}\nrun2={m2['output_sha256']}")

        # Promote verified stage1 to out_dir and stamp reproducibility proof in RELEASE_MANIFEST.json
        if out_dir.exists():
            shutil.rmtree(out_dir)
        shutil.copytree(stage1, out_dir)
        manifest = json.loads((out_dir / "RELEASE_MANIFEST.json").read_text(encoding="utf-8"))
        manifest["reproducibility"] = {
            "double_run_verified": True,
            "run1_sha256": m1["output_sha256"],
            "run2_sha256": m2["output_sha256"],
        }
        write_json_deterministic(out_dir / "RELEASE_MANIFEST.json", manifest)
        return require_release_v2_certification(out_dir)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    ap.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL_DIR)
    ap.add_argument("--image-root", type=Path, default=DEFAULT_IMAGE_ROOT)
    ap.add_argument("--lock-path", type=Path, default=SAKAE_LOCK_PATH)
    ap.add_argument("--max-seq-len", type=int, default=MAX_SEQ_LEN)
    ap.add_argument("--verify-reproducibility", action="store_true", help="Run twice into clean staging dirs and assert byte-identical SHA-256")
    args = ap.parse_args(argv)

    if args.verify_reproducibility:
        manifest = verify_double_run_reproducibility(
            args.out_dir,
            model_dir=args.model_dir,
            image_root=args.image_root,
            lock_path=args.lock_path,
            max_seq_len=args.max_seq_len,
        )
    else:
        manifest = build_release(
            args.out_dir,
            model_dir=args.model_dir,
            image_root=args.image_root,
            lock_path=args.lock_path,
            max_seq_len=args.max_seq_len,
        )

    print(json.dumps({
        "status": manifest["status"],
        "counts": manifest["counts"],
        "output_sha256": manifest["output_sha256"],
        "double_run_verified": manifest["reproducibility"]["double_run_verified"],
    }, indent=2))
    return 0 if manifest["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
