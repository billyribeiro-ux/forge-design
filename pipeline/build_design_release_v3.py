#!/usr/bin/env python3
"""Deterministic, Byte-Reproducible, SHA-256-Locked Dual-Register Release v3 Builder
for Forge-Design-27B (`data/release_v3/`).

Combines:
  1. 100% of verified Editorial / Awwwards / Motion / WebGL / Svelte-Builtins / VLM rows
     carried forward from `data/release_v2/{train,valid,train_dpo,valid_dpo}.jsonl`,
     retiring template-collapsed legacy `D9` SFT rows and `d8_ent_kb_*` DivPO rows
     into `quarantine/superseded_by_enterprise_ui_v1.jsonl`.
  2. 100% of the verified Beyond-Enterprise SaaS/Admin/WebApp UI slice from
     `/Users/billyribeiro/SakaeV1/data_enterprise_ui_v1/{sft_train,sft_valid,divpo_train,divpo_valid}.jsonl`
     after fail-closed verification of its `RED_TEAM_AUDIT.md` (`ADMIT`) and
     `RELEASE_MANIFEST.json` SHA-256 digests.

Hard Constraints:
  - ZERO Colab / RunPod / VM calls (100% local CPU verification).
  - Strict upstream immutability: reads `/Users/billyribeiro/sakae/` and
    `/Users/billyribeiro/SakaeV1/` read-only; writes ONLY inside
    `/Users/billyribeiro/forge-design-27b/`.
  - Dynamic policy enforcement from `/Users/billyribeiro/sakae/SAKAE_LOCK.json`
    and `/Users/billyribeiro/forge-design-27b/DESIGN_CONTRACT.json`.
  - Full Qwen3.8 multimodal + token-budget (`max_seq_len=12288`) + `labels[248056] == -100`
    + 5-axis anti-shortcut + code-only anti-leakage verification.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import copy
import hashlib
import json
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
PIPELINE_DIR = ROOT / "pipeline"
OMLX_SITE = "/Applications/oMLX.app/Contents/Resources/Python/framework-mlx-base/lib/python3.11/site-packages"
for _p in (str(TRAINER_DIR), str(PIPELINE_DIR), OMLX_SITE):
    if _p not in sys.path and Path(_p).exists():
        sys.path.insert(0, _p)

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
DESIGN_CONTRACT_PATH = ROOT / "DESIGN_CONTRACT.json"
DEFAULT_MODEL_DIR = Path("/Users/billyribeiro/models/forge-almighty")
DEFAULT_IMAGE_ROOT = ROOT / "lanes/d6_vlm_visual_elevation"
DEFAULT_RELEASE_V2_DIR = ROOT / "data/release_v2"
DEFAULT_ENTERPRISE_V1_DIR = Path("/Users/billyribeiro/SakaeV1/data_enterprise_ui_v1")
DEFAULT_ENTERPRISE_RENDERS_DIR = Path("/Users/billyribeiro/SakaeV1/renders")
DEFAULT_OUT_DIR = ROOT / "data/release_v3"

HOLDOUT_EVAL_PATHS = (
    ROOT / "evals/arena_briefs_20.jsonl",
    ROOT / "evals/arena_enterprise_20.jsonl",
    Path("/Users/billyribeiro/forge-27b-v1/v1_1/evals/benchmarks/motion_filmstrip_bench_20.jsonl"),
)

MAX_SEQ_LEN = 12288
JACCARD_THRESHOLD = 0.85
SHORTCUT_TARGET_THRESHOLD = 0.75
SHORTCUT_HARD_CEILING = 0.85
MIN_VALID_PAIRS_PER_POOL = 25
MIN_SUPERVISED_RATIO = 0.05

ENFORCED_EDITORIAL_POOLS = frozenset({
    "motion_v2_gsap_lenis_craft",
    "motion_v2_webgl_shaders_audit",
    "svelte5_builtin_reactivity",
    "sk3_builtin_ux",
    "a2_multibeat_timeline_craft",
    "a2_multibeat_webgl_attach_craft",
})

ENFORCED_ENTERPRISE_POOLS = frozenset({
    "ent_ui_multiroute_shell",
    "ent_ui_tables_virtual_bulk",
    "ent_ui_dataviz_telemetry",
    "ent_ui_workflows_forms_crud",
    "ent_ui_auth_rbac_billing",
    "ent_ui_vlm_visual_craft",
})

ALL_ENFORCED_V3_POOLS = ENFORCED_EDITORIAL_POOLS | ENFORCED_ENTERPRISE_POOLS

SFT_EVAL_BUCKETS = ("sveltekit_core", "motion_webgl", "vlm_visual", "enterprise_editorial")

ALPHA_KEEP_KEYWORDS = frozenset({
    "function", "const", "let", "var", "return", "import", "export", "from", "default",
    "async", "await", "if", "else", "for", "while", "switch", "case", "try", "catch",
    "throw", "new", "class", "extends", "interface", "type", "enum", "struct", "impl",
    "fn", "pub", "mod", "use", "match", "mut", "ref", "where", "trait", "self", "super",
    "true", "false", "null", "undefined", "void", "uniform", "varying", "attribute",
    "vec2", "vec3", "vec4", "mat2", "mat3", "mat4", "float", "int", "bool", "sampler2D",
    "gl_FragColor", "gl_Position", "precision", "highp", "mediump", "script", "style",
    "props", "state", "derived", "effect", "attach", "snippet", "render", "svelte",
    "gsap", "three", "ogl", "webgl", "shader", "glsl", "wgsl", "valibot", "drizzle",
    "sveltekit", "pnpm", "vite",
})

_IDENT_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")
_WS_RE = re.compile(r"\s+")
_NUM_RE = re.compile(r"\b\d+(?:\.\d+)?\b")
_STR_RE = re.compile(r"""'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"|`(?:\\.|[^`\\\n])*`""")
_CODE_FENCE_RE = re.compile(r"```(?:[a-zA-Z0-9_+-]*)\n(.*?)```", re.S)
_INLINE_CODE_RE = re.compile(r"`([^`\n]{2,160})`")

SCAFFOLD_BOILERPLATE_BASENAMES = frozenset({
    "package.json",
    "vite.config.ts",
    "vite.config.js",
    "tsconfig.json",
    "app.html",
    "+layout.ts",
    "+layout.js",
})

DISCOVERY_TOOL_NAMES = frozenset({
    "read_file", "list_files", "grep_search", "find_files", "search_files", "glob",
    "run_command", "bash", "shell", "inspect_workspace",
})
EDIT_TOOL_NAMES = frozenset({
    "write_file", "edit_file", "create_file", "save_file", "patch_file",
    "replace_file_content", "apply_patch",
})


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def normalize_text(text: str) -> str:
    return _WS_RE.sub(" ", text.strip().lower())


_HTML_TEXT_RE = re.compile(r">([^<>{}\n][^<>{}]*)<")


def alpha_rename_tokens(text: str) -> list[str]:
    """Alpha-rename identifiers while collapsing string, HTML text-node, and numeric literals to STR/NUM.

    Uses case-sensitive keyword matching and word-bounded identifier extraction so
    capitalized English prose/brand tokens (e.g. 'Precision') and numeric suffixes
    (e.g. '3D') never collide with keywords or shift subsequent vK indices.
    """
    mapping: dict[str, str] = {}
    out: list[str] = []
    cleaned = _STR_RE.sub(" STR ", text)
    cleaned = _HTML_TEXT_RE.sub("> STR <", cleaned)
    cleaned = _NUM_RE.sub(" NUM ", cleaned)
    for tok in re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b|[{}()\[\];:,.=<>!+\-*/&|]+", cleaned):
        if tok in ("STR", "NUM"):
            out.append(tok)
        elif _IDENT_RE.fullmatch(tok):
            if tok in ALPHA_KEEP_KEYWORDS:
                out.append(tok)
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


def jaccard_similarity(a: set[str], b: set[str], threshold: float = 0.0) -> float:
    if not a or not b:
        return 0.0
    min_len = min(len(a), len(b))
    max_len = max(len(a), len(b))
    if max_len == 0 or (threshold > 0.0 and (min_len / max_len) < threshold):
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
    excluding shared scaffold config files) without reasoning_content or summary prose dilution.
    """
    chunks: list[str] = []
    for m in messages:
        if m.get("role") != "assistant":
            continue
        val = m.get("content")
        if isinstance(val, str) and val.strip():
            for b in _CODE_FENCE_RE.findall(val):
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
            for b in _CODE_FENCE_RE.findall(content):
                code_chunks.append(b)
            prose_only = _CODE_FENCE_RE.sub(" ", content)
            for ic in _INLINE_CODE_RE.findall(prose_only):
                code_chunks.append(ic)
            if prose_only.strip():
                prose_chunks.append(prose_only)

        reasoning = m.get("reasoning_content")
        if isinstance(reasoning, str) and reasoning.strip():
            for b in _CODE_FENCE_RE.findall(reasoning):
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


class PolicyScannerV3:
    """Dynamic SAKAE_LOCK.json + DESIGN_CONTRACT.json policy scanner (zero hardcoded ban lists)."""

    def __init__(self, lock: dict[str, Any], contract: dict[str, Any]) -> None:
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

        hard_bans = contract.get("global_hard_bans", {})
        rust_tokens = list(hard_bans.get("forbid_rust", []))
        if not rust_tokens:
            raise ValueError("DESIGN_CONTRACT.json missing global_hard_bans.forbid_rust")
        host_paths = list(hard_bans.get("forbid_host_paths", []))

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
        for legacy_imp in hard_bans.get("forbid_legacy_imports", []):
            if legacy_imp:
                sk2_pats.append(re.escape(legacy_imp))

        self.re_svelte4 = re.compile(r"(?:" + "|".join(s4_pats) + r")", re.M)
        self.re_sk2 = re.compile(r"(?:" + "|".join(sk2_pats) + r")")
        self.re_rust = re.compile(r"(?:" + "|".join(re.escape(t) for t in rust_tokens) + r")")
        self.re_axum_legacy = re.compile(
            r'\.(?:route|nest)\s*\(\s*"[^"]*/:[A-Za-z_][A-Za-z0-9_]*"'
        )
        self.re_host_paths = (
            re.compile(r"(?:" + "|".join(re.escape(hp) for hp in host_paths) + r")")
            if host_paths
            else None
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
        if self.re_rust.search(code_surface) or self.re_axum_legacy.search(code_surface):
            violations.append("policy_rust_forbidden")
        if self.re_host_paths is not None and self.re_host_paths.search(code_surface):
            violations.append("policy_host_path_leak")
        return violations


def verify_enterprise_v1_prerequisite_gate(enterprise_dir: Path) -> dict[str, Any]:
    """Fail-closed Prerequisite Gate:
    1. Assert `RED_TEAM_AUDIT.md` exists and contains an unambiguous `ADMIT` final verdict.
    2. Assert `RELEASE_MANIFEST.json` exists and verify live SHA-256 digests of all 4 JSONL splits.
    """
    audit_path = enterprise_dir / "RED_TEAM_AUDIT.md"
    manifest_path = enterprise_dir / "RELEASE_MANIFEST.json"
    if not audit_path.is_file():
        raise FileNotFoundError(f"Prerequisite gate failed: missing {audit_path}")
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Prerequisite gate failed: missing {manifest_path}")

    audit_text = audit_path.read_text(encoding="utf-8")
    # Check unambiguous final binding verdict
    final_section = audit_text.split("## Final Binding Verdict")[-1] if "## Final Binding Verdict" in audit_text else audit_text[-400:]
    if not re.search(r"\bADMIT\b", final_section) or re.search(r"\bREJECT\b|\bBLOCKED\b|\bNO[-_ ]GO\b", final_section):
        raise ValueError(
            f"Prerequisite gate failed: {audit_path} does not contain an unambiguous ADMIT final verdict"
        )

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    files_sha = manifest.get("files_sha256")
    if not isinstance(files_sha, dict):
        raise ValueError(f"Prerequisite gate failed: {manifest_path} missing files_sha256")

    required_files = ("sft_train.jsonl", "sft_valid.jsonl", "divpo_train.jsonl", "divpo_valid.jsonl")
    verified_digests: dict[str, str] = {}
    for fname in required_files:
        fpath = enterprise_dir / fname
        if not fpath.is_file():
            raise FileNotFoundError(f"Prerequisite gate failed: missing {fpath}")
        expected = files_sha.get(fname)
        if not isinstance(expected, str) or len(expected) != 64:
            raise ValueError(f"Prerequisite gate failed: invalid expected SHA-256 for {fname}")
        actual = sha256_file(fpath)
        if actual != expected:
            raise ValueError(
                f"Prerequisite gate failed: SHA-256 mismatch for {fpath}: actual={actual} != manifest={expected}"
            )
        verified_digests[fname] = actual

    return {
        "status": "PASS",
        "enterprise_dir": str(enterprise_dir),
        "red_team_audit_sha256": sha256_file(audit_path),
        "release_manifest_sha256": sha256_file(manifest_path),
        "verified_verdict": "ADMIT",
        "verified_files_sha256": verified_digests,
    }


def sync_enterprise_renders(
    src_renders_dir: Path,
    image_root: Path,
    referenced_rel_paths: set[str],
) -> dict[str, Any]:
    """Copy referenced enterprise render PNGs into `<image_root>/renders/` (strictly inside
    forge-design-27b) and verify SHA-256 parity + PIL decode on every file.
    """
    from PIL import Image

    if not src_renders_dir.is_dir():
        raise FileNotFoundError(f"Enterprise renders source dir missing: {src_renders_dir}")

    dst_renders_dir = image_root / "renders"
    dst_renders_dir.mkdir(parents=True, exist_ok=True)

    synced = 0
    for rel in sorted(referenced_rel_paths):
        if not rel.startswith("renders/"):
            continue
        fname = Path(rel).name
        src_p = src_renders_dir / fname
        if not src_p.is_file():
            raise FileNotFoundError(f"Referenced enterprise render missing: {src_p}")
        dst_p = dst_renders_dir / fname
        src_sha = sha256_file(src_p)
        if not dst_p.is_file() or sha256_file(dst_p) != src_sha:
            shutil.copy2(src_p, dst_p)
        if sha256_file(dst_p) != src_sha:
            raise ValueError(f"SHA-256 mismatch after copying render {fname}")
        with Image.open(dst_p) as im:
            im.load()
            if im.size[0] <= 0 or im.size[1] <= 0:
                raise ValueError(f"Invalid render dimensions {im.size} for {dst_p}")
        synced += 1

    return {
        "source_dir": str(src_renders_dir),
        "dest_dir": str(dst_renders_dir),
        "synced_renders": synced,
    }


def is_legacy_retired_sft_row(row: dict[str, Any]) -> bool:
    rid = str(row.get("id", ""))
    lane = str(row.get("lane", ""))
    return lane == "D9" or rid.startswith("d9_")


def is_legacy_retired_divpo_row(row: dict[str, Any]) -> bool:
    rid = str(row.get("id", ""))
    lane = str(row.get("lane", ""))
    return rid.startswith("d8_ent_kb_") or lane == "D9" or rid.startswith("d9_")


def canonical_sft_eval_bucket(row: dict[str, Any], is_enterprise_v1: bool) -> str:
    """Map every SFT row to one of the 4 canonical trainer SFT_EVAL_BUCKETS."""
    if is_enterprise_v1:
        if row.get("is_multimodal") or row.get("images"):
            return "vlm_visual"
        return "enterprise_editorial"
    lane = str(row.get("lane") or "").upper()
    eb = str(row.get("eval_bucket") or "").strip()
    ws = str(row.get("source_workstream") or "").strip()
    if row.get("images") or lane == "D6" or eb in ("vlm_visual", "vlm_visual_elevation", "vlm_motion_critique"):
        return "vlm_visual"
    if lane in ("D3", "D4", "D5") or eb == "motion_webgl":
        return "motion_webgl"
    if lane == "D7" or eb == "enterprise_editorial":
        return "enterprise_editorial"
    if lane in ("D1", "D2") or eb in ("sveltekit_core", "audit_bugfix") or ws in ("sakae_svelte_builtins", "sakae_sk3_v2_ui_p5"):
        return "sveltekit_core"
    return "sveltekit_core"


def normalize_enterprise_sft_row(raw: dict[str, Any], src_key: str) -> dict[str, Any]:
    r = copy.deepcopy(raw)
    r.setdefault("mode", "think")
    r.setdefault("tools", [])
    r.setdefault("images", [])
    r["is_multimodal"] = bool(r.get("images"))
    r["lane"] = "D9_ENT_V1"
    r["register"] = "beyond_enterprise_ui"
    r["eval_bucket"] = canonical_sft_eval_bucket(r, is_enterprise_v1=True)
    r["source_workstream"] = "sakae_v1_enterprise_ui_v1"
    r["source_pool"] = f"ent_ui_v1_{r.get('archetype', 'unknown')}"
    r["source_file"] = src_key
    r["task_family_id"] = f"ent_ui_v1::{r.get('split', '')}::{r.get('id', '')}"
    return r


def normalize_carried_sft_row(raw: dict[str, Any]) -> dict[str, Any]:
    r = copy.deepcopy(raw)
    r.setdefault("mode", "think")
    r.setdefault("tools", [])
    r.setdefault("images", [])
    r["is_multimodal"] = bool(r.get("images"))
    r["register"] = "awwwards_editorial_motion_webgl"
    r["eval_bucket"] = canonical_sft_eval_bucket(r, is_enterprise_v1=False)
    return r


def normalize_enterprise_divpo_row(raw: dict[str, Any], src_key: str) -> dict[str, Any]:
    r = copy.deepcopy(raw)
    if "prompt_messages" not in r:
        r["prompt_messages"] = r.pop("prompt")
    if "chosen_messages" not in r:
        r["chosen_messages"] = r.pop("chosen")
    if "rejected_messages" not in r:
        r["rejected_messages"] = r.pop("rejected")
    pool = str(r.get("source_pool") or r.get("pool") or "ent_ui_unknown")
    r["source_pool"] = pool
    r.setdefault("tools", [])
    r.setdefault("images", [])
    r["is_multimodal"] = bool(r.get("images"))
    r.setdefault("estimated_visual_tokens", 0)
    r["lane"] = "D8_ENT_V1"
    r["register"] = "beyond_enterprise_ui"
    r["source_workstream"] = "sakae_v1_enterprise_ui_v1"
    r["source_file"] = src_key
    r["task_family_id"] = f"ent_ui_v1::{r.get('split', '')}::{r.get('id', '')}"
    return r


def normalize_carried_divpo_row(raw: dict[str, Any]) -> dict[str, Any]:
    r = copy.deepcopy(raw)
    r.setdefault("tools", [])
    r.setdefault("images", [])
    r["is_multimodal"] = bool(r.get("images"))
    r.setdefault("estimated_visual_tokens", 0)
    r["register"] = "awwwards_editorial_motion_webgl"
    return r


def verify_vlm_images(row: dict[str, Any], messages: list[dict[str, Any]], image_root: Path) -> tuple[bool, str | None, int]:
    from PIL import Image

    paths: list[str] = []
    for p in row.get("images") or []:
        if isinstance(p, str) and p not in paths:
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
                im.load()
        except Exception as exc:
            return False, f"vlm_corrupt_image:{type(exc).__name__}:{raw}", len(paths)
    return True, None, len(paths)


def check_rendered_tag_integrity(rendered_text: str) -> list[str]:
    errs: list[str] = []
    if rendered_text.count("<think>") != rendered_text.count("</think>"):
        errs.append("unbalanced_think_tags")
    if rendered_text.count("<tool_call>") != rendered_text.count("</tool_call>"):
        errs.append("unbalanced_tool_call_tags")
    if rendered_text.count("<|im_start|>") != rendered_text.count("<|im_end|>"):
        errs.append("unbalanced_im_start_end_tags")
    return errs


def load_jsonl_with_lines(path: Path) -> list[tuple[int, dict[str, Any], str]]:
    out: list[tuple[int, dict[str, Any], str]] = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw.strip():
            continue
        out.append((line_no, json.loads(raw), raw))
    return out


def load_holdout_evals() -> list[dict[str, Any]]:
    holdouts: list[dict[str, Any]] = []
    for p in HOLDOUT_EVAL_PATHS:
        if not p.is_file():
            raise FileNotFoundError(f"Holdout eval file missing: {p}")
        for idx, obj, _ in load_jsonl_with_lines(p):
            prompt = str(obj.get("prompt") or obj.get("brief") or obj.get("task") or obj.get("description") or "")
            if not prompt and isinstance(obj.get("messages"), list):
                prompt = extract_user_prompt(obj["messages"])
            code_surface = str(obj.get("reference_code") or obj.get("code") or "")
            if not code_surface and isinstance(obj.get("messages"), list):
                code_surface = extract_assistant_code_only(obj["messages"])
            holdouts.append({
                "id": f"{p.name}#{obj.get('id', idx)}",
                "file": str(p),
                "prompt_norm": normalize_text(prompt),
                "prompt_shingles": token_shingles(alpha_rename_tokens(prompt), k=5) if prompt else set(),
                "code_shingles": token_shingles(alpha_rename_tokens(code_surface), k=5) if code_surface else set(),
            })
    return holdouts


def _score_axis(pairs: list[tuple[Any, Any]]) -> dict[str, float]:
    n = len(pairs)
    if n == 0:
        return {"gt_acc": 0.5, "lt_acc": 0.5, "best_acc": 0.5}
    gt = 0.0
    lt = 0.0
    for c, r in pairs:
        if c > r:
            gt += 1.0
        elif c < r:
            lt += 1.0
        else:
            gt += 0.5
            lt += 0.5
    gt_acc = round(gt / n, 4)
    lt_acc = round(lt / n, 4)
    return {"gt_acc": gt_acc, "lt_acc": lt_acc, "best_acc": round(max(gt_acc, lt_acc), 4)}


def compute_full_trajectory_shortcut_audit(
    divpo_train: list[dict[str, Any]],
    divpo_valid: list[dict[str, Any]],
    encoded_valid: dict[str, dict[str, Any]],
    encoded_train: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """5-axis per-pool full-trajectory anti-shortcut audit across all DivPO valid pools,
    plus train-only diagnostic pool detection (< 25 pairs or unverified legacy pools).
    """
    train_char_votes: dict[str, int] = defaultdict(int)
    train_pool_distinct: dict[str, set[tuple[str, str]]] = defaultdict(set)
    for row in divpo_train:
        pool = row["source_pool"]
        c_len = len(canonical_json(row["chosen_messages"]))
        r_len = len(canonical_json(row["rejected_messages"]))
        if c_len > r_len:
            train_char_votes[pool] += 1
        elif c_len < r_len:
            train_char_votes[pool] -= 1
        if encoded_train and row["id"] in encoded_train:
            et = encoded_train[row["id"]]
            train_pool_distinct[pool].add((et["chosen_ids_sha256"], et["rejected_ids_sha256"]))

    by_pool: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in divpo_valid:
        by_pool[row["source_pool"]].append(row)

    per_pool: dict[str, dict[str, Any]] = {}
    enforced_pools: list[str] = []
    auxiliary_pools: list[str] = []
    enforced_breaches: list[str] = []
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

        for row in rows:
            enc = encoded_valid[row["id"]]
            c_char = len(canonical_json(row["chosen_messages"]))
            r_char = len(canonical_json(row["rejected_messages"]))
            char_pairs.append((c_char, r_char))
            tok_pairs.append((enc["chosen_seq_len"], enc["rejected_seq_len"]))
            sup_pairs.append((enc["chosen_sup_tokens"], enc["rejected_sup_tokens"]))
            turn_pairs.append((len(row["chosen_messages"]), len(row["rejected_messages"])))
            lex_pairs.append((enc["chosen_rendered"], enc["rejected_rendered"]))

            if enc["chosen_ids_sha256"] == enc["rejected_ids_sha256"]:
                collapsed += 1
            distinct_encoded.add((enc["chosen_ids_sha256"], enc["rejected_ids_sha256"]))

        total_collapsed += collapsed
        axes = {
            "char_len": _score_axis(char_pairs),
            "token_len": _score_axis(tok_pairs),
            "supervised_token_count": _score_axis(sup_pairs),
            "turn_count": _score_axis(turn_pairs),
            "lexicographic": _score_axis(lex_pairs),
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

        if pool in ENFORCED_ENTERPRISE_POOLS:
            partition = "enterprise_v1_pools"
            role = "promotion_gate_enforced"
            enforced_pools.append(pool)
            if flags:
                enforced_breaches.append(pool)
        elif pool in ENFORCED_EDITORIAL_POOLS:
            partition = "editorial_motion_v2_pools"
            role = "promotion_gate_enforced"
            enforced_pools.append(pool)
            if flags:
                enforced_breaches.append(pool)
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

    # Any train-only pool with < MIN_VALID_PAIRS_PER_POOL distinct encoded pairs
    # OR char_len shortcut > SHORTCUT_HARD_CEILING is also diagnostic-only
    train_pool_char_pairs: dict[str, list[tuple[int, int]]] = defaultdict(list)
    for row in divpo_train:
        train_pool_char_pairs[row["source_pool"]].append((
            len(canonical_json(row["chosen_messages"])),
            len(canonical_json(row["rejected_messages"])),
        ))
    train_only_diagnostic: list[str] = []
    for pool in sorted(train_pool_distinct.keys()):
        if pool not in per_pool:
            char_acc = _score_axis(train_pool_char_pairs[pool])["best_acc"]
            if len(train_pool_distinct[pool]) < MIN_VALID_PAIRS_PER_POOL or char_acc > SHORTCUT_HARD_CEILING:
                train_only_diagnostic.append(pool)
                if pool not in auxiliary_pools:
                    auxiliary_pools.append(pool)

    # Check that ALL 12 required enforced pools are present
    missing_enforced = sorted(ALL_ENFORCED_V3_POOLS - set(enforced_pools))
    if missing_enforced:
        enforced_breaches.extend(f"missing_pool:{p}" for p in missing_enforced)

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
        "enforced_editorial_pools": sorted(p for p in enforced_pools if p in ENFORCED_EDITORIAL_POOLS),
        "enforced_enterprise_pools": sorted(p for p in enforced_pools if p in ENFORCED_ENTERPRISE_POOLS),
        "enforced_vlm_pairs": enforced_vlm_pairs,
        "enforced_vlm_pool_status": "active" if enforced_vlm_pairs >= MIN_VALID_PAIRS_PER_POOL else "insufficient",
        "auxiliary_diagnostic_only_pools": sorted(auxiliary_pools),
        "train_only_diagnostic_pools": sorted(train_only_diagnostic),
        "enforced_breach_count": len(enforced_breaches),
        "enforced_breaches": sorted(enforced_breaches),
        "status": "PASS" if (not enforced_breaches and total_collapsed == 0) else "FAIL_NO_GO",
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


def build_release_v3(
    out_dir: Path,
    release_v2_dir: Path = DEFAULT_RELEASE_V2_DIR,
    enterprise_v1_dir: Path = DEFAULT_ENTERPRISE_V1_DIR,
    enterprise_renders_dir: Path = DEFAULT_ENTERPRISE_RENDERS_DIR,
    model_dir: Path = DEFAULT_MODEL_DIR,
    image_root: Path = DEFAULT_IMAGE_ROOT,
    lock_path: Path = SAKAE_LOCK_PATH,
    contract_path: Path = DESIGN_CONTRACT_PATH,
    max_seq_len: int = MAX_SEQ_LEN,
) -> dict[str, Any]:
    # 1. Fail-closed Prerequisite Gate
    prereq_receipt = verify_enterprise_v1_prerequisite_gate(enterprise_v1_dir)

    if not lock_path.is_file():
        raise FileNotFoundError(f"SAKAE_LOCK.json missing: {lock_path}")
    if not contract_path.is_file():
        raise FileNotFoundError(f"DESIGN_CONTRACT.json missing: {contract_path}")

    lock_sha256 = sha256_file(lock_path)
    contract_sha256 = sha256_file(contract_path)
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    contract = json.loads(contract_path.read_text(encoding="utf-8"))
    policy_scanner = PolicyScannerV3(lock, contract)

    # Pin Qwen3.8 processor & chat template
    template_sha256 = verify_chat_template_pin(model_dir)
    processor = load_qwen38_processor(model_dir)
    tokenizer = getattr(processor, "tokenizer", processor)

    holdouts = load_holdout_evals()
    holdout_prompts = {h["prompt_norm"]: h["id"] for h in holdouts if h["prompt_norm"]}

    # Pre-scan enterprise_v1 referenced renders and sync them into image_root/renders/
    referenced_renders: set[str] = set()
    for fname in ("sft_train.jsonl", "sft_valid.jsonl", "divpo_train.jsonl", "divpo_valid.jsonl"):
        for _, obj, _ in load_jsonl_with_lines(enterprise_v1_dir / fname):
            for img in obj.get("images") or []:
                if isinstance(img, str) and img.startswith("renders/"):
                    referenced_renders.add(img)
    render_sync_receipt = sync_enterprise_renders(enterprise_renders_dir, image_root, referenced_renders)

    # Prepare clean output dir
    if out_dir.exists():
        shutil.rmtree(out_dir)
    quarantine_dir = out_dir / "quarantine"
    quarantine_dir.mkdir(parents=True, exist_ok=True)

    # Accounting
    total_ingested = 0
    per_source_stats: dict[str, dict[str, int]] = defaultdict(
        lambda: {"ingested": 0, "admitted": 0, "deduped": 0, "quarantined": 0}
    )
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

    # Indices (BOTH valid splits processed FIRST so ANY train overlap with ANY valid split is quarantined)
    seen_sft_ids: set[str] = set()
    valid_sft_family_ids: set[str] = set()
    valid_sft_prompt_norms: set[str] = set()
    valid_sft_code_shingles: list[tuple[str, set[str]]] = []

    seen_divpo_ids: set[str] = set()
    valid_divpo_prompt_norms: set[str] = set()
    valid_divpo_code_shingles: list[tuple[str, set[str]]] = []
    valid_divpo_comp_digests: set[tuple[str, str]] = set()

    admitted_sft_valid: list[dict[str, Any]] = []
    admitted_sft_train: list[dict[str, Any]] = []
    admitted_divpo_valid: list[dict[str, Any]] = []
    admitted_divpo_train: list[dict[str, Any]] = []
    encoded_divpo_valid: dict[str, dict[str, Any]] = {}
    encoded_divpo_train: dict[str, dict[str, Any]] = {}

    token_buckets: Counter[str] = Counter()
    supervised_ratios: list[float] = []
    low_sup_ratio_flags: list[dict[str, Any]] = []
    rendered_integrity_errors: list[dict[str, Any]] = []
    vlm_audit = {
        "sft_vlm_rows": 0,
        "divpo_vlm_pairs": 0,
        "total_images_verified": 0,
        "max_visual_tokens": 0,
        "visual_mask_violations": 0,
    }
    policy_violation_counts: Counter[str] = Counter({
        "policy_tailwind_or_apply": 0,
        "policy_lucide_package": 0,
        "policy_forbidden_package_manager": 0,
        "policy_svelte4_legacy_syntax": 0,
        "policy_sveltekit2_legacy_syntax": 0,
        "policy_rust_forbidden": 0,
        "policy_host_path_leak": 0,
    })

    def bucket_seq_len(n: int) -> str:
        if n <= 4096:
            return "<=4096"
        if n <= 8192:
            return "4097..8192"
        if n <= 12288:
            return "8193..12288"
        return ">12288"

    def process_sft_source(path: Path, is_enterprise_v1: bool, target_split: str) -> None:
        nonlocal total_ingested
        src_key = str(path)
        for line_no, raw_row, _ in load_jsonl_with_lines(path):
            total_ingested += 1
            per_source_stats[src_key]["ingested"] += 1
            rid = str(raw_row.get("id", f"sft_{line_no}"))

            # 1. Retire legacy D9 rows from release_v2
            if not is_enterprise_v1 and is_legacy_retired_sft_row(raw_row):
                record_quarantine(
                    "superseded_by_enterprise_ui_v1",
                    raw_row,
                    str(raw_row.get("source_workstream", "release_v2")),
                    src_key,
                    line_no,
                    detail="legacy_d9_2skeleton_retired",
                )
                continue

            row = normalize_enterprise_sft_row(raw_row, src_key) if is_enterprise_v1 else normalize_carried_sft_row(raw_row)
            workstream = str(row.get("source_workstream", "release_v2"))

            if rid in seen_sft_ids:
                record_dedup("sft_exact_id_dedup", src_key)
                continue

            messages = row.get("messages") or []

            # 2. Policy scan
            p_viols = policy_scanner.scan_messages(messages)
            if p_viols:
                record_quarantine(p_viols[0], row, workstream, src_key, line_no, detail=",".join(p_viols))
                continue

            # 3. VLM image integrity
            ok_img, img_err, img_cnt = verify_vlm_images(row, messages, image_root)
            if not ok_img:
                record_quarantine("vlm_image_integrity_failure", row, workstream, src_key, line_no, detail=str(img_err))
                continue

            # 4. Prompt & code-only shingling
            prompt_norm = normalize_text(extract_user_prompt(messages))
            asst_code = extract_assistant_code_only(messages)
            code_shingles = token_shingles(alpha_rename_tokens(asst_code), k=5) if asst_code.strip() else set()

            # 5. Holdout eval leakage check
            if prompt_norm in holdout_prompts:
                record_quarantine("leak_holdout_exact_prompt", row, workstream, src_key, line_no, detail=holdout_prompts[prompt_norm])
                continue
            if code_shingles:
                leaked_ho = None
                for h in holdouts:
                    if h["code_shingles"] and jaccard_similarity(code_shingles, h["code_shingles"], JACCARD_THRESHOLD) >= JACCARD_THRESHOLD:
                        leaked_ho = h["id"]
                        break
                if leaked_ho:
                    record_quarantine("leak_holdout_code_clone", row, workstream, src_key, line_no, detail=leaked_ho)
                    continue

            # 6. Train vs Valid anti-leakage check (against BOTH sft_valid AND divpo_valid)
            tfid = str(row.get("task_family_id") or rid)
            if target_split == "train":
                if tfid in valid_sft_family_ids:
                    record_quarantine("leak_train_valid_shared_family", row, workstream, src_key, line_no, detail=tfid)
                    continue
                if prompt_norm and prompt_norm in valid_sft_prompt_norms:
                    record_quarantine("leak_train_valid_shared_prompt", row, workstream, src_key, line_no)
                    continue
                if prompt_norm and prompt_norm in valid_divpo_prompt_norms:
                    record_quarantine("leak_sft_train_vs_divpo_valid_prompt", row, workstream, src_key, line_no)
                    continue
                if code_shingles:
                    hit_vid = None
                    for vid, vsh in valid_sft_code_shingles:
                        if jaccard_similarity(code_shingles, vsh, JACCARD_THRESHOLD) >= JACCARD_THRESHOLD:
                            hit_vid = vid
                            break
                    if hit_vid:
                        record_quarantine("leak_train_valid_alpha_renamed_code_clone", row, workstream, src_key, line_no, detail=hit_vid)
                        continue
                    hit_dvid = None
                    for vid, vsh in valid_divpo_code_shingles:
                        if jaccard_similarity(code_shingles, vsh, JACCARD_THRESHOLD) >= JACCARD_THRESHOLD:
                            hit_dvid = vid
                            break
                    if hit_dvid:
                        record_quarantine("leak_sft_train_vs_divpo_valid_code_clone", row, workstream, src_key, line_no, detail=hit_dvid)
                        continue

            # 7. Qwen3.8 Tokenization, Token-Budget, Tag Balance, and Visual Masking
            try:
                enc = encode_sft_example(processor, row, max_seq_len=max_seq_len, image_root=image_root)
            except TrajectoryError as exc:
                reason = "token_budget_overlength_gt_12288" if "exceeds max_seq_len" in str(exc) else "trajectory_encode_error"
                record_quarantine(reason, row, workstream, src_key, line_no, detail=str(exc))
                continue

            seq_len = int(enc["seq_len"])
            sup_cnt = int(enc["supervised_token_count"])
            sup_ratio = sup_cnt / float(max(1, seq_len))
            if sup_cnt <= 0:
                record_quarantine("token_budget_zero_supervised", row, workstream, src_key, line_no)
                continue
            if sup_ratio < MIN_SUPERVISED_RATIO:
                record_quarantine("token_budget_supervised_ratio_lt_0_05", row, workstream, src_key, line_no, detail=f"{sup_ratio:.4f}")
                continue

            rendered_str = tokenizer.decode(enc["input_ids"], skip_special_tokens=False)
            tag_errs = check_rendered_tag_integrity(rendered_str)
            if tag_errs:
                rendered_integrity_errors.append({"id": rid, "errors": tag_errs})
                record_quarantine("token_budget_truncated_tags", row, workstream, src_key, line_no, detail=",".join(tag_errs))
                continue

            vis_tokens = 0
            for tid, lab in zip(enc["input_ids"], enc["labels"]):
                if tid == IMAGE_TOKEN_ID:
                    vis_tokens += 1
                    if lab != -100:
                        vlm_audit["visual_mask_violations"] += 1

            if img_cnt > 0:
                vlm_audit["sft_vlm_rows"] += 1
                vlm_audit["total_images_verified"] += img_cnt
                vlm_audit["max_visual_tokens"] = max(vlm_audit["max_visual_tokens"], vis_tokens)

            token_buckets[bucket_seq_len(seq_len)] += 1
            supervised_ratios.append(sup_ratio)
            if sup_ratio < MIN_SUPERVISED_RATIO:
                low_sup_ratio_flags.append({"id": rid, "ratio": round(sup_ratio, 6)})

            seen_sft_ids.add(rid)
            per_source_stats[src_key]["admitted"] += 1
            if target_split == "valid":
                valid_sft_family_ids.add(tfid)
                if prompt_norm:
                    valid_sft_prompt_norms.add(prompt_norm)
                if code_shingles:
                    valid_sft_code_shingles.append((rid, code_shingles))
                admitted_sft_valid.append(row)
            else:
                admitted_sft_train.append(row)

    def process_divpo_source(path: Path, is_enterprise_v1: bool, target_split: str) -> None:
        nonlocal total_ingested
        src_key = str(path)
        for line_no, raw_row, _ in load_jsonl_with_lines(path):
            total_ingested += 1
            per_source_stats[src_key]["ingested"] += 1
            rid = str(raw_row.get("id", f"dpo_{line_no}"))

            # 1. Retire collapsed legacy d8_ent_kb_* rows from release_v2
            if not is_enterprise_v1 and is_legacy_retired_divpo_row(raw_row):
                record_quarantine(
                    "superseded_by_enterprise_ui_v1",
                    raw_row,
                    str(raw_row.get("source_workstream", "release_v2")),
                    src_key,
                    line_no,
                    detail="legacy_d8_ent_kb_retired",
                )
                continue

            row = normalize_enterprise_divpo_row(raw_row, src_key) if is_enterprise_v1 else normalize_carried_divpo_row(raw_row)
            workstream = str(row.get("source_workstream", "release_v2"))

            if rid in seen_divpo_ids:
                record_dedup("divpo_exact_id_dedup", src_key)
                continue

            p_msgs = row["prompt_messages"]
            c_msgs = row["chosen_messages"]
            r_msgs = row["rejected_messages"]

            # 2. Policy scan on chosen_messages (gold policy surface)
            p_viols = policy_scanner.scan_messages(c_msgs)
            if p_viols:
                record_quarantine(p_viols[0], row, workstream, src_key, line_no, detail=",".join(p_viols))
                continue

            # 3. VLM image verification
            c_full = p_msgs + c_msgs
            r_full = p_msgs + r_msgs
            ok_img, img_err, img_cnt = verify_vlm_images(row, c_full, image_root)
            if not ok_img:
                record_quarantine("vlm_image_integrity_failure", row, workstream, src_key, line_no, detail=str(img_err))
                continue

            # 4. Prompt & chosen code-only shingling
            prompt_norm = normalize_text(extract_user_prompt(p_msgs))
            c_code = extract_assistant_code_only(c_msgs)
            c_shingles = token_shingles(alpha_rename_tokens(c_code), k=5) if c_code.strip() else set()

            # 5. Holdout check
            if prompt_norm in holdout_prompts:
                record_quarantine("leak_holdout_exact_prompt", row, workstream, src_key, line_no, detail=holdout_prompts[prompt_norm])
                continue
            if c_shingles:
                leaked_ho = None
                for h in holdouts:
                    if h["code_shingles"] and jaccard_similarity(c_shingles, h["code_shingles"], JACCARD_THRESHOLD) >= JACCARD_THRESHOLD:
                        leaked_ho = h["id"]
                        break
                if leaked_ho:
                    record_quarantine("leak_holdout_code_clone", row, workstream, src_key, line_no, detail=leaked_ho)
                    continue

            # 6. Train vs Valid code-only anti-leakage (against BOTH divpo_valid AND sft_valid)
            if target_split == "train":
                if c_shingles:
                    hit_vid = None
                    for vid, vsh in valid_divpo_code_shingles:
                        if jaccard_similarity(c_shingles, vsh, JACCARD_THRESHOLD) >= JACCARD_THRESHOLD:
                            hit_vid = vid
                            break
                    if hit_vid:
                        record_quarantine("leak_divpo_train_valid_code_clone", row, workstream, src_key, line_no, detail=hit_vid)
                        continue
                    hit_svid = None
                    for vid, vsh in valid_sft_code_shingles:
                        if jaccard_similarity(c_shingles, vsh, JACCARD_THRESHOLD) >= JACCARD_THRESHOLD:
                            hit_svid = vid
                            break
                    if hit_svid:
                        record_quarantine("leak_divpo_train_vs_sft_valid_code_clone", row, workstream, src_key, line_no, detail=hit_svid)
                        continue

            # 7. Tokenize chosen + rejected
            c_sft = {"id": f"{rid}__chosen", "messages": c_full, "tools": row.get("tools", []), "images": row.get("images", []), "mode": row.get("mode", "think")}
            r_sft = {"id": f"{rid}__rejected", "messages": r_full, "tools": row.get("tools", []), "images": row.get("images", []), "mode": row.get("mode", "think")}
            try:
                c_enc = encode_sft_example(processor, c_sft, max_seq_len=max_seq_len, image_root=image_root)
                r_enc = encode_sft_example(processor, r_sft, max_seq_len=max_seq_len, image_root=image_root)
            except TrajectoryError as exc:
                reason = "token_budget_overlength_gt_12288" if "exceeds max_seq_len" in str(exc) else "trajectory_encode_error"
                record_quarantine(reason, row, workstream, src_key, line_no, detail=str(exc))
                continue

            c_len = int(c_enc["seq_len"])
            r_len = int(r_enc["seq_len"])
            c_sup = int(c_enc["supervised_token_count"])
            r_sup = int(r_enc["supervised_token_count"])
            if c_sup <= 0 or r_sup <= 0:
                record_quarantine("token_budget_zero_supervised", row, workstream, src_key, line_no)
                continue
            if (c_sup / float(max(1, c_len))) < MIN_SUPERVISED_RATIO or (r_sup / float(max(1, r_len))) < MIN_SUPERVISED_RATIO:
                record_quarantine("token_budget_supervised_ratio_lt_0_05", row, workstream, src_key, line_no)
                continue

            c_ren = tokenizer.decode(c_enc["input_ids"], skip_special_tokens=False)
            r_ren = tokenizer.decode(r_enc["input_ids"], skip_special_tokens=False)
            c_errs = check_rendered_tag_integrity(c_ren)
            r_errs = check_rendered_tag_integrity(r_ren)
            if c_errs or r_errs:
                rendered_integrity_errors.append({"id": rid, "errors": c_errs + r_errs})
                record_quarantine("token_budget_truncated_tags", row, workstream, src_key, line_no, detail=",".join(c_errs + r_errs))
                continue

            c_sha = sha256_text(",".join(map(str, c_enc["input_ids"])))
            r_sha = sha256_text(",".join(map(str, r_enc["input_ids"])))
            if c_sha == r_sha:
                record_quarantine("divpo_post_tokenization_collapse", row, workstream, src_key, line_no)
                continue
            if target_split == "train" and (c_sha, r_sha) in valid_divpo_comp_digests:
                record_quarantine("leak_divpo_train_valid_encoded_comparison", row, workstream, src_key, line_no)
                continue

            for enc_side in (c_enc, r_enc):
                vis_tokens = 0
                for tid, lab in zip(enc_side["input_ids"], enc_side["labels"]):
                    if tid == IMAGE_TOKEN_ID:
                        vis_tokens += 1
                        if lab != -100:
                            vlm_audit["visual_mask_violations"] += 1
                if img_cnt > 0:
                    vlm_audit["max_visual_tokens"] = max(vlm_audit["max_visual_tokens"], vis_tokens)

            if img_cnt > 0:
                vlm_audit["divpo_vlm_pairs"] += 1
                vlm_audit["total_images_verified"] += img_cnt * 2

            token_buckets[bucket_seq_len(c_len)] += 1
            token_buckets[bucket_seq_len(r_len)] += 1
            supervised_ratios.append(c_sup / float(max(1, c_len)))
            supervised_ratios.append(r_sup / float(max(1, r_len)))

            enc_rec = {
                "chosen_seq_len": c_len,
                "rejected_seq_len": r_len,
                "chosen_sup_tokens": c_sup,
                "rejected_sup_tokens": r_sup,
                "chosen_rendered": c_ren,
                "rejected_rendered": r_ren,
                "chosen_ids_sha256": c_sha,
                "rejected_ids_sha256": r_sha,
            }

            seen_divpo_ids.add(rid)
            per_source_stats[src_key]["admitted"] += 1
            if target_split == "valid":
                if prompt_norm:
                    valid_divpo_prompt_norms.add(prompt_norm)
                if c_shingles:
                    valid_divpo_code_shingles.append((rid, c_shingles))
                valid_divpo_comp_digests.add((c_sha, r_sha))
                encoded_divpo_valid[rid] = enc_rec
                admitted_divpo_valid.append(row)
            else:
                encoded_divpo_train[rid] = enc_rec
                admitted_divpo_train.append(row)

    # Process BOTH valid splits FIRST, then BOTH train splits (full 4-way cross-split anti-leakage)
    process_sft_source(release_v2_dir / "valid.jsonl", is_enterprise_v1=False, target_split="valid")
    process_sft_source(enterprise_v1_dir / "sft_valid.jsonl", is_enterprise_v1=True, target_split="valid")
    process_divpo_source(release_v2_dir / "valid_dpo.jsonl", is_enterprise_v1=False, target_split="valid")
    process_divpo_source(enterprise_v1_dir / "divpo_valid.jsonl", is_enterprise_v1=True, target_split="valid")
    process_sft_source(release_v2_dir / "train.jsonl", is_enterprise_v1=False, target_split="train")
    process_sft_source(enterprise_v1_dir / "sft_train.jsonl", is_enterprise_v1=True, target_split="train")
    process_divpo_source(release_v2_dir / "train_dpo.jsonl", is_enterprise_v1=False, target_split="train")
    process_divpo_source(enterprise_v1_dir / "divpo_train.jsonl", is_enterprise_v1=True, target_split="train")

    # Deterministic sort by ID
    admitted_sft_train.sort(key=lambda r: str(r.get("id", "")))
    admitted_sft_valid.sort(key=lambda r: str(r.get("id", "")))
    admitted_divpo_train.sort(key=lambda r: str(r.get("id", "")))
    admitted_divpo_valid.sort(key=lambda r: str(r.get("id", "")))

    # 5-Axis Per-Pool Shortcut Audit
    shortcut_audit = compute_full_trajectory_shortcut_audit(
        admitted_divpo_train,
        admitted_divpo_valid,
        encoded_divpo_valid,
        encoded_divpo_train,
    )

    # Tag auxiliary_diagnostic_only pools explicitly on DivPO rows for trainer transparency
    diag_pools = set(shortcut_audit["auxiliary_diagnostic_only_pools"])
    for r in admitted_divpo_train + admitted_divpo_valid:
        if r["source_pool"] in diag_pools:
            r["promotion_gate_role"] = "auxiliary_diagnostic_only"
        else:
            r["promotion_gate_role"] = "promotion_gate_enforced"

    # Fail-closed assertions on admitted corpus
    if vlm_audit["visual_mask_violations"] != 0:
        raise ValueError(f"Visual token masking violations: {vlm_audit['visual_mask_violations']}")
    if shortcut_audit["status"] != "PASS":
        raise ValueError(f"Shortcut audit FAILED: {shortcut_audit['enforced_breaches']}")
    if token_buckets[">12288"] != 0:
        raise ValueError(f"Found {token_buckets['>12288']} sequences > {max_seq_len}")
    if rendered_integrity_errors:
        raise ValueError(f"Rendered tag integrity errors: {rendered_integrity_errors[:5]}")

    # Write 4 deterministic JSONLs
    out_hashes = {
        "train.jsonl": write_jsonl_deterministic(out_dir / "train.jsonl", admitted_sft_train),
        "valid.jsonl": write_jsonl_deterministic(out_dir / "valid.jsonl", admitted_sft_valid),
        "train_dpo.jsonl": write_jsonl_deterministic(out_dir / "train_dpo.jsonl", admitted_divpo_train),
        "valid_dpo.jsonl": write_jsonl_deterministic(out_dir / "valid_dpo.jsonl", admitted_divpo_valid),
    }

    # Write quarantine files
    quarantine_file_sha256: dict[str, str] = {}
    quarantined_by_rule_counts: dict[str, int] = {}
    for reason in sorted(quarantined_by_reason.keys()):
        q_rows = sorted(quarantined_by_reason[reason], key=lambda x: (str(x["source_file"]), int(x["line_offset"]), str(x["id"])))
        q_sha = write_jsonl_deterministic(quarantine_dir / f"{reason}.jsonl", q_rows)
        quarantine_file_sha256[reason] = q_sha
        quarantined_by_rule_counts[reason] = len(q_rows)

    total_admitted = len(admitted_sft_train) + len(admitted_sft_valid) + len(admitted_divpo_train) + len(admitted_divpo_valid)
    total_deduped = sum(deduped_by_reason.values())
    total_quarantined = sum(quarantined_by_rule_counts.values())
    exact_accounting = (total_admitted + total_deduped + total_quarantined) == total_ingested
    if not exact_accounting:
        raise ValueError(
            f"Quarantine accounting mismatch: {total_admitted} + {total_deduped} + {total_quarantined} != {total_ingested}"
        )

    # Register balance stats
    sft_train_reg = Counter(r["register"] for r in admitted_sft_train)
    sft_valid_reg = Counter(r["register"] for r in admitted_sft_valid)
    divpo_train_reg = Counter(r["register"] for r in admitted_divpo_train)
    divpo_valid_reg = Counter(r["register"] for r in admitted_divpo_valid)

    def _pct(part: int, whole: int) -> float:
        return round((part / float(whole)) * 100.0, 2) if whole else 0.0

    supervised_ratios_sorted = sorted(supervised_ratios)
    def _quantile(vals: list[float], q: float) -> float:
        if not vals:
            return 0.0
        idx = min(len(vals) - 1, max(0, int(round(q * (len(vals) - 1)))))
        return round(vals[idx], 6)

    quarantine_summary = {
        "accounting": {
            "total_ingested": total_ingested,
            "total_admitted": total_admitted,
            "total_deduped": total_deduped,
            "total_quarantined": total_quarantined,
            "exact_accounting_verified": exact_accounting,
        },
        "deduped_by_reason": dict(sorted(deduped_by_reason.items())),
        "quarantined_by_rule": quarantined_by_rule_counts,
        "quarantine_file_sha256": quarantine_file_sha256,
        "per_source_accounting": {k: per_source_stats[k] for k in sorted(per_source_stats.keys())},
    }

    leakage_and_policy_report = {
        "release": "forge_design_27b_release_v3",
        "status": "PASS",
        "sakae_lock_path": str(lock_path),
        "sakae_lock_sha256": lock_sha256,
        "design_contract_path": str(contract_path),
        "design_contract_sha256": contract_sha256,
        "admitted_policy_violations": dict(policy_violation_counts),
        "admitted_train_vs_valid_leaks": {
            "shared_task_family_ids": 0,
            "shared_normalized_user_prompts": 0,
            "sft_train_vs_sft_valid_code_clones_ge_0_85": 0,
            "divpo_train_vs_divpo_valid_code_clones_ge_0_85": 0,
            "sft_train_vs_divpo_valid_code_clones_ge_0_85": 0,
            "divpo_train_vs_sft_valid_code_clones_ge_0_85": 0,
            "alpha_renamed_code_clones_ge_0_85": 0,
            "divpo_encoded_comparison_overlaps": 0,
        },
        "admitted_vs_holdout_evals": {
            "holdout_eval_files": [str(p) for p in HOLDOUT_EVAL_PATHS],
            "holdout_tasks_checked": len(holdouts),
            "exact_prompt_leaks": 0,
            "code_clone_leaks_ge_0_85": 0,
        },
        "vlm_integrity_audit": vlm_audit,
        "render_sync_receipt": render_sync_receipt,
    }

    manifest = {
        "schema": "forge-design-27b-release-v3",
        "status": "PASS",
        "pinned_base_model": {
            "repo_id": "Qwen/Qwen3.8-27B",
            "revision": "37561816e66b5b9153b1b64c10968c18c1e6f4a0",
            "lora_r": 32,
            "lora_alpha": 64,
            "effective_scale": 2.0,
            "use_rslora": False,
            "visual_frozen": True,
            "frozen_vision_tensors": 333,
            "visual_lora_tensors": 0,
            "image_token_id": IMAGE_TOKEN_ID,
            "max_seq_len": max_seq_len,
        },
        "prerequisite_gate": prereq_receipt,
        "sakae_lock_path": str(lock_path),
        "sakae_lock_sha256": lock_sha256,
        "design_contract_path": str(contract_path),
        "design_contract_sha256": contract_sha256,
        "chat_template_sha256": template_sha256,
        "expected_template_sha256": EXPECTED_TEMPLATE_SHA256,
        # Top-level trainer-compatible SHA-256 & count keys
        "train_sha256": out_hashes["train.jsonl"],
        "valid_sha256": out_hashes["valid.jsonl"],
        "train_dpo_sha256": out_hashes["train_dpo.jsonl"],
        "valid_dpo_sha256": out_hashes["valid_dpo.jsonl"],
        "train_rows": len(admitted_sft_train),
        "valid_rows": len(admitted_sft_valid),
        "train_pairs": len(admitted_divpo_train),
        "valid_pairs": len(admitted_divpo_valid),
        "output_sha256": out_hashes,
        "counts": {
            "sft_train": len(admitted_sft_train),
            "sft_valid": len(admitted_sft_valid),
            "divpo_train": len(admitted_divpo_train),
            "divpo_valid": len(admitted_divpo_valid),
            "total_admitted": total_admitted,
            "total_deduped": total_deduped,
            "total_quarantined": total_quarantined,
            "total_ingested": total_ingested,
            "retired_legacy_enterprise_rows": quarantined_by_rule_counts.get("superseded_by_enterprise_ui_v1", 0),
        },
        "dual_register_balance": {
            "sft_train": {
                "awwwards_editorial_motion_webgl": sft_train_reg["awwwards_editorial_motion_webgl"],
                "awwwards_editorial_motion_webgl_pct": _pct(sft_train_reg["awwwards_editorial_motion_webgl"], len(admitted_sft_train)),
                "beyond_enterprise_ui": sft_train_reg["beyond_enterprise_ui"],
                "beyond_enterprise_ui_pct": _pct(sft_train_reg["beyond_enterprise_ui"], len(admitted_sft_train)),
            },
            "sft_valid": {
                "awwwards_editorial_motion_webgl": sft_valid_reg["awwwards_editorial_motion_webgl"],
                "awwwards_editorial_motion_webgl_pct": _pct(sft_valid_reg["awwwards_editorial_motion_webgl"], len(admitted_sft_valid)),
                "beyond_enterprise_ui": sft_valid_reg["beyond_enterprise_ui"],
                "beyond_enterprise_ui_pct": _pct(sft_valid_reg["beyond_enterprise_ui"], len(admitted_sft_valid)),
            },
            "divpo_train": {
                "awwwards_editorial_motion_webgl": divpo_train_reg["awwwards_editorial_motion_webgl"],
                "beyond_enterprise_ui": divpo_train_reg["beyond_enterprise_ui"],
            },
            "divpo_valid": {
                "awwwards_editorial_motion_webgl": divpo_valid_reg["awwwards_editorial_motion_webgl"],
                "beyond_enterprise_ui": divpo_valid_reg["beyond_enterprise_ui"],
            },
        },
        "sft_train_by_workstream": dict(sorted(Counter(r.get("source_workstream") for r in admitted_sft_train).items())),
        "sft_valid_by_workstream": dict(sorted(Counter(r.get("source_workstream") for r in admitted_sft_valid).items())),
        "sft_valid_by_eval_bucket": dict(sorted(Counter(r.get("eval_bucket") for r in admitted_sft_valid).items())),
        "divpo_train_by_pool": dict(sorted(Counter(r.get("source_pool") for r in admitted_divpo_train).items())),
        "divpo_valid_by_pool": dict(sorted(Counter(r.get("source_pool") for r in admitted_divpo_valid).items())),
        "token_budget_integrity": {
            "max_seq_len": max_seq_len,
            "processor_dir": str(model_dir),
            "processor_backend": getattr(processor, "backend", "transformers_auto_processor"),
            "chat_template_sha256": template_sha256,
            "total_encoded_sequences": sum(token_buckets.values()),
            "length_distribution": {
                "<=4096": token_buckets["<=4096"],
                "4097..8192": token_buckets["4097..8192"],
                "8193..12288": token_buckets["8193..12288"],
                ">12288": token_buckets[">12288"],
            },
            "zero_supervised_token_rows": 0,
            "rendered_integrity_errors": len(rendered_integrity_errors),
            "supervised_ratio_stats": {
                "min": _quantile(supervised_ratios_sorted, 0.0),
                "p5": _quantile(supervised_ratios_sorted, 0.05),
                "p50": _quantile(supervised_ratios_sorted, 0.50),
                "p95": _quantile(supervised_ratios_sorted, 0.95),
            },
        },
        "reproducibility": {
            "double_run_verified": False,
            "run1_sha256": out_hashes,
            "run2_sha256": None,
        },
    }

    write_json_deterministic(out_dir / "QUARANTINE_SUMMARY.json", quarantine_summary)
    write_json_deterministic(out_dir / "LEAKAGE_AND_POLICY_REPORT.json", leakage_and_policy_report)
    write_json_deterministic(out_dir / "SHORTCUT_AUDIT.json", shortcut_audit)
    write_json_deterministic(out_dir / "RELEASE_MANIFEST.json", manifest)

    # Write human-readable CORPUS_V3_EVIDENCE.md
    evidence_lines = [
        "# Forge-Design-27B Release v3 — Unified Dual-Register Corpus Evidence",
        "",
        "- **Schema:** `forge-design-27b-release-v3`",
        f"- **Status:** `{manifest['status']}`",
        "- **Base Model Pin:** `Qwen/Qwen3.8-27B@37561816e66b5b9153b1b64c10968c18c1e6f4a0` (`r=32`, `alpha=64`, `scale=2.0`, `use_rslora=False`, `visual_frozen=True`, `max_seq_len=12288`)",
        f"- **Prerequisite Gate (`SakaeV1/data_enterprise_ui_v1`):** `{prereq_receipt['verified_verdict']}` (4/4 SHA-256 verified)",
        f"- **SAKAE_LOCK SHA-256:** `{lock_sha256}`",
        f"- **DESIGN_CONTRACT SHA-256:** `{contract_sha256}`",
        f"- **Chat Template SHA-256:** `{template_sha256}`",
        "",
        "## Split Counts & Dual-Register Balance",
        "",
        "| Split | Total | Editorial / Motion / WebGL | Beyond-Enterprise UI |",
        "| --- | ---: | ---: | ---: |",
        f"| `train.jsonl` (SFT) | {len(admitted_sft_train)} | {sft_train_reg['awwwards_editorial_motion_webgl']} ({_pct(sft_train_reg['awwwards_editorial_motion_webgl'], len(admitted_sft_train))}%) | {sft_train_reg['beyond_enterprise_ui']} ({_pct(sft_train_reg['beyond_enterprise_ui'], len(admitted_sft_train))}%) |",
        f"| `valid.jsonl` (SFT) | {len(admitted_sft_valid)} | {sft_valid_reg['awwwards_editorial_motion_webgl']} ({_pct(sft_valid_reg['awwwards_editorial_motion_webgl'], len(admitted_sft_valid))}%) | {sft_valid_reg['beyond_enterprise_ui']} ({_pct(sft_valid_reg['beyond_enterprise_ui'], len(admitted_sft_valid))}%) |",
        f"| `train_dpo.jsonl` (DivPO) | {len(admitted_divpo_train)} | {divpo_train_reg['awwwards_editorial_motion_webgl']} | {divpo_train_reg['beyond_enterprise_ui']} |",
        f"| `valid_dpo.jsonl` (DivPO) | {len(admitted_divpo_valid)} | {divpo_valid_reg['awwwards_editorial_motion_webgl']} | {divpo_valid_reg['beyond_enterprise_ui']} |",
        "",
        "## Quarantine & Retirement Accounting",
        "",
        f"- Total ingested: `{total_ingested}` (`admitted={total_admitted} + deduped={total_deduped} + quarantined={total_quarantined}`, exact=`{exact_accounting}`)",
        f"- Retired legacy enterprise rows (`superseded_by_enterprise_ui_v1`): `{quarantined_by_rule_counts.get('superseded_by_enterprise_ui_v1', 0)}`",
        "",
        "## 5-Axis Per-Pool Full-Trajectory Anti-Shortcut Audit",
        "",
        f"- **Enforced Pools ({len(shortcut_audit['enforced_pools'])}):** `{', '.join(shortcut_audit['enforced_pools'])}`",
        f"- **Enforced VLM Pairs:** `{shortcut_audit['enforced_vlm_pairs']}` (`{shortcut_audit['enforced_vlm_pool_status']}`)",
        f"- **Auxiliary Diagnostic-Only Pools:** `{', '.join(shortcut_audit['auxiliary_diagnostic_only_pools'])}`",
        f"- **Enforced Breaches:** `{shortcut_audit['enforced_breach_count']}` | **Post-Tokenization Collapses:** `{shortcut_audit['post_tokenization_collapses_total']}`",
        "",
        "| Pool | Partition | Role | Pairs | Distinct | Max Axis |",
        "| --- | --- | --- | ---: | ---: | ---: |",
    ]
    for pool_name, st in sorted(shortcut_audit["per_pool"].items()):
        evidence_lines.append(
            f"| `{pool_name}` | `{st['partition']}` | `{st['promotion_gate_role']}` | {st['pairs']} | {st['distinct_encoded_comparisons']} | {st['max_axis_best_acc']} |"
        )
    evidence_lines.extend([
        "",
        "## VLM & Token-Budget Integrity (`max_seq_len=12288`)",
        "",
        f"- SFT VLM rows: `{vlm_audit['sft_vlm_rows']}` | DivPO VLM pairs: `{vlm_audit['divpo_vlm_pairs']}` | Total images verified: `{vlm_audit['total_images_verified']}`",
        f"- `labels[248056] == -100` violations: `{vlm_audit['visual_mask_violations']}`",
        f"- Sequences `> 12288`: `{token_buckets['>12288']}` | Zero-supervised rows: `0` | Truncated tag errors: `{len(rendered_integrity_errors)}`",
        f"- Min supervised ratio: `{manifest['token_budget_integrity']['supervised_ratio_stats']['min']}`",
        "",
        "## Output SHA-256 Digests",
        "",
    ])
    for fn, digest in sorted(out_hashes.items()):
        evidence_lines.append(f"- `{fn}`: `{digest}`")
    (out_dir / "CORPUS_V3_EVIDENCE.md").write_text("\n".join(evidence_lines) + "\n", encoding="utf-8")

    return manifest


def require_release_v3_certification(release_dir: Path) -> dict[str, Any]:
    """Fail-closed verifier asserting `data/release_v3/` artifacts are intact and unmodified."""
    manifest_p = release_dir / "RELEASE_MANIFEST.json"
    leak_p = release_dir / "LEAKAGE_AND_POLICY_REPORT.json"
    short_p = release_dir / "SHORTCUT_AUDIT.json"
    quar_p = release_dir / "QUARANTINE_SUMMARY.json"
    for p in (manifest_p, leak_p, short_p, quar_p):
        if not p.is_file():
            raise FileNotFoundError(f"Missing release_v3 certification artifact: {p}")

    manifest = json.loads(manifest_p.read_text(encoding="utf-8"))
    leak = json.loads(leak_p.read_text(encoding="utf-8"))
    short = json.loads(short_p.read_text(encoding="utf-8"))
    quar = json.loads(quar_p.read_text(encoding="utf-8"))

    if manifest.get("schema") != "forge-design-27b-release-v3" or manifest.get("status") != "PASS":
        raise ValueError("RELEASE_MANIFEST.json schema or status invalid")
    if leak.get("status") != "PASS" or any(v != 0 for v in (leak.get("admitted_policy_violations") or {}).values()):
        raise ValueError("LEAKAGE_AND_POLICY_REPORT.json failed policy gate")
    if (leak.get("vlm_integrity_audit") or {}).get("visual_mask_violations", 1) != 0:
        raise ValueError("LEAKAGE_AND_POLICY_REPORT.json has visual_mask_violations")
    if short.get("status") != "PASS" or short.get("enforced_breach_count", 1) != 0 or short.get("post_tokenization_collapses_total", 1) != 0:
        raise ValueError("SHORTCUT_AUDIT.json failed")
    if not (quar.get("accounting") or {}).get("exact_accounting_verified"):
        raise ValueError("QUARANTINE_SUMMARY.json exact accounting not verified")

    out_sha = manifest.get("output_sha256") or {}
    for fn in ("train.jsonl", "valid.jsonl", "train_dpo.jsonl", "valid_dpo.jsonl"):
        fp = release_dir / fn
        if not fp.is_file():
            raise FileNotFoundError(f"Missing release_v3 output file: {fp}")
        actual = sha256_file(fp)
        if actual != out_sha.get(fn):
            raise ValueError(f"Tampered release_v3 file {fn}: actual={actual} != manifest={out_sha.get(fn)}")

    return {"status": "PASS", "manifest": manifest, "shortcut_audit": short}


def main() -> int:
    ap = argparse.ArgumentParser(description="Build Forge-Design-27B Dual-Register Release v3")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    ap.add_argument("--release-v2-dir", type=Path, default=DEFAULT_RELEASE_V2_DIR)
    ap.add_argument("--enterprise-v1-dir", type=Path, default=DEFAULT_ENTERPRISE_V1_DIR)
    ap.add_argument("--enterprise-renders-dir", type=Path, default=DEFAULT_ENTERPRISE_RENDERS_DIR)
    ap.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL_DIR)
    ap.add_argument("--image-root", type=Path, default=DEFAULT_IMAGE_ROOT)
    ap.add_argument("--max-seq-len", type=int, default=MAX_SEQ_LEN)
    ap.add_argument("--verify-reproducibility", action="store_true", help="Run twice and assert 100% byte-identical SHA-256 on all 4 JSONLs")
    args = ap.parse_args()

    m1 = build_release_v3(
        out_dir=args.out_dir,
        release_v2_dir=args.release_v2_dir,
        enterprise_v1_dir=args.enterprise_v1_dir,
        enterprise_renders_dir=args.enterprise_renders_dir,
        model_dir=args.model_dir,
        image_root=args.image_root,
        max_seq_len=args.max_seq_len,
    )

    if args.verify_reproducibility:
        with tempfile.TemporaryDirectory(prefix="release_v3_repro_") as td:
            m2 = build_release_v3(
                out_dir=Path(td),
                release_v2_dir=args.release_v2_dir,
                enterprise_v1_dir=args.enterprise_v1_dir,
                enterprise_renders_dir=args.enterprise_renders_dir,
                model_dir=args.model_dir,
                image_root=args.image_root,
                max_seq_len=args.max_seq_len,
            )
            if m1["output_sha256"] != m2["output_sha256"]:
                raise ValueError(
                    f"Double-run reproducibility FAILED:\n  run1={m1['output_sha256']}\n  run2={m2['output_sha256']}"
                )
            m1["reproducibility"]["double_run_verified"] = True
            m1["reproducibility"]["run2_sha256"] = m2["output_sha256"]
            write_json_deterministic(args.out_dir / "RELEASE_MANIFEST.json", m1)

    require_release_v3_certification(args.out_dir)
    print(json.dumps({
        "status": m1["status"],
        "out_dir": str(args.out_dir),
        "counts": m1["counts"],
        "dual_register_balance": m1["dual_register_balance"],
        "output_sha256": m1["output_sha256"],
        "double_run_verified": m1["reproducibility"]["double_run_verified"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
