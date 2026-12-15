#!/usr/bin/env python3
"""Phase 6: Unified Dec 3, 2026 Merge + Corpus-Wide Version Sweep + Re-Stamp source_sha256.

Merges all verified Dec 3, 2026 motion & shader SFT rows (40), 2x3 motion contact-sheet VLM rows (20),
and Motion/Shader DivPO pairs (40) into data/merged_sft/ ([1450, 1600]) and data/merged_divpo/ ([560, 600]),
replacing lower-diversity synthetic prose/legacy rows so every slot is maximum craft.
Sweeps ALL stale version pins across ALL merged_sft rows and ALL merged_divpo chosen_messages,
re-stamps source_sha256, and verifies 0 stale pins remain.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "verifiers"))

from stage_wave5 import read_rows, trajectory_files, write_rows

STALE_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"Svelte\s+5\.59(?:\.\d+)?"), "Svelte 5.60.0"),
    (re.compile(r"\b5\.59\.\d+\b"), "5.60.0"),
    (re.compile(r"\b5\.59\b"), "5.60.0"),
    (re.compile(r"\b7\.3\.[12]\b"), "7.3.3"),
    (re.compile(r'"vite-plus"\s*:\s*"1\.8\.0"'), '"vite-plus": "1.9.0"'),
    (re.compile(r"vite-plus@1\.8\.0"), "vite-plus@1.9.0"),
    (re.compile(r"Vite\+\s*1\.8\.0"), "Vite+ 1.9.0"),
    (re.compile(r"\b1\.8\.0\b"), "1.9.0"),
    (re.compile(r"\b4\.7\.8\b"), "4.7.9"),
    (re.compile(r"\b1\.95\.0\b"), "1.96.0"),
    (re.compile(r"\b3\.0\.10\b"), "3.4.1"),
    (re.compile(r"\b1\.3\.27\b"), "1.3.30"),
    (re.compile(r"\b0\.180\.0\b"), "0.187.0"),
    (re.compile(r"npm:@voidzero-dev/vite-plus-core@8\.3\.8001"), "npm:@voidzero-dev/vite-plus-core@8.4.1"),
    (re.compile(r"npm:@voidzero-dev/vite-plus-core@8\.4\.0"), "npm:@voidzero-dev/vite-plus-core@8.4.1"),
    (re.compile(r"\b8\.4\.0\b"), "8.4.1"),
    (re.compile(r"\b1\.65\.1\b"), "1.65.2"),
    (re.compile(r",?\s*zero\s+`?svelte\.config\.js`?"), ""),
    (re.compile(r"\(zero\s+`?svelte\.config\.js`?\)"), "(single-file Vite config)"),
    (re.compile(r"svelte\.config\.js"), "vite.config.ts"),
    (re.compile(r"/Users/billyribeiro/forge-motion-corpus/(?:kimi|neon)/inbox_studio_drops/"), "artifacts/studio_drops/"),
    (re.compile(r"/Users/billyribeiro/[^\s\"'\\]+"), "artifacts/local_ref"),
    (re.compile(r"http://127\.0\.0\.1:\d+/node_modules/\.pnpm/@sveltejs\+vite-plugin-svelte@7\.3\.1[^\"'\s\\]*"), "http://127.0.0.1:4173/node_modules/@sveltejs/vite-plugin-svelte/dist/runtime.js"),
    (re.compile(r"5\.60\.0\.1"), "5.60.0"),
    (re.compile(r"\n?#v2-harness-unmount\s*\{\s*z-index\s*:\s*2147483647\s*!important\s*;?\s*\}"), ""),
]

AUDIT_STALE_REGEX = re.compile(
    r"(?:Svelte\s+5\.59|\b5\.59(?:\.\d+)?\b|\b7\.3\.[12]\b|\"vite-plus\"\s*:\s*\"1\.8\.0\"|\b4\.7\.8\b|\b1\.95\.0\b|\b3\.0\.10\b|\b1\.3\.27\b|\b0\.180\.0\b|\b8\.4\.0\b|\b1\.65\.1\b)"
)


def sweep_text(text: str) -> str:
    out = text
    for pat, repl in STALE_PATTERNS:
        out = pat.sub(repl, out)
    return out


def sweep_obj(obj: Any) -> Any:
    if isinstance(obj, str):
        return sweep_text(obj)
    if isinstance(obj, list):
        return [sweep_obj(x) for x in obj]
    if isinstance(obj, dict):
        return {k: sweep_obj(v) for k, v in obj.items()}
    return obj


def stamp_digest(row: dict[str, Any]) -> None:
    ver = row.get("meta", {}).get("verification")
    if ver:
        files = trajectory_files(row["messages"])
        ver["source_sha256"] = hashlib.sha256(
            json.dumps(files, sort_keys=True, ensure_ascii=False).encode()
        ).hexdigest()


def main() -> int:
    sft_dir = ROOT / "data/merged_sft"
    dpo_dir = ROOT / "data/merged_divpo"

    # Load current certified Wave 10 SFT & DivPO
    cur_sft = read_rows(sft_dir / "train.jsonl") + read_rows(sft_dir / "valid.jsonl")
    cur_dpo = read_rows(dpo_dir / "train_dpo.jsonl") + read_rows(dpo_dir / "valid_dpo.jsonl")

    # Load newly verified Dec 3 motion & shader SFT, VLM, and DivPO
    dec3_sft = read_rows(ROOT / "data/dec3_motion_corpus/verified_sft_rows.jsonl")
    dec3_vlm = read_rows(ROOT / "data/dec3_motion_corpus/dec3_vlm_rows.jsonl")
    dec3_dpo = read_rows(ROOT / "data/dec3_motion_corpus/dec3_divpo_pairs.jsonl")

    dec3_sft_ids = {r["id"] for r in dec3_sft} | {r["id"] for r in dec3_vlm}
    dec3_dpo_ids = {p["id"] for p in dec3_dpo}

    # Remove any prior dec3 rows if re-running idempotently
    base_sft = [r for r in cur_sft if r["id"] not in dec3_sft_ids and not r["id"].startswith(("dec3_", "d6_dec3_"))]
    base_dpo = [p for p in cur_dpo if p["id"] not in dec3_dpo_ids and not p["id"].startswith("d8_dec3_")]

    # Merge SFT: keep total at 1,560 (inside [1450, 1600]) by dropping lowest-priority non-renderable prose rows if needed
    new_sft_additions = dec3_sft + dec3_vlm  # 40 + 20 = 60 rows
    target_sft = 1560
    need_drop = max(0, len(base_sft) + len(new_sft_additions) - target_sft)

    # Identify replaceable prose-only rows (never drop studio_drop, D9, D6, D7, ts_studio_module, studio_glsl_kernel, or verified editorial)
    kept_sft: list[dict[str, Any]] = []
    dropped_prose = 0
    for r in base_sft:
        files = trajectory_files(r["messages"])
        is_prose = (
            not any(n.endswith((".svelte", ".html")) for n in files)
            and r.get("lane") not in ("D6", "D7", "D9")
            and r.get("category") not in ("studio_drop", "ts_studio_module", "studio_glsl_kernel")
            and not r.get("images")
        )
        if is_prose and dropped_prose < need_drop:
            dropped_prose += 1
            continue
        kept_sft.append(r)

    merged_sft = kept_sft + new_sft_additions

    # Corpus-wide Dec 3, 2026 version sweep on ALL SFT rows + re-stamp source_sha256
    swept_sft: list[dict[str, Any]] = []
    for r in merged_sft:
        r2 = sweep_obj(r)
        stamp_digest(r2)
        swept_sft.append(r2)

    rng = random.Random(20261203)
    rng.shuffle(swept_sft)
    n_valid_sft = max(120, int(round(len(swept_sft) * 0.09)))
    sft_valid = swept_sft[:n_valid_sft]
    sft_train = swept_sft[n_valid_sft:]

    train_sft_sha = write_rows(sft_dir / "train.jsonl", sft_train)
    valid_sft_sha = write_rows(sft_dir / "valid.jsonl", sft_valid)

    sft_manifest = json.loads((sft_dir / "SFT_MERGE_MANIFEST.json").read_text())
    sft_manifest.update(
        total_rows=len(swept_sft),
        train_rows=len(sft_train),
        valid_rows=len(sft_valid),
        train_sha256=train_sft_sha,
        valid_sha256=valid_sft_sha,
        dec3_motion_sft_added=len(dec3_sft),
        dec3_motion_vlm_added=len(dec3_vlm),
    )
    (sft_dir / "SFT_MERGE_MANIFEST.json").write_text(json.dumps(sft_manifest, indent=2) + "\n", encoding="utf-8")

    # Merge DivPO: target 580 (inside [560, 600]) by replacing 40 legacy non-multimodal Wave 3 pairs
    # while preserving ALL human_cut_id, ALL register_discipline, ALL keyboard/mobile enterprise pairs, and ALL multimodal pairs!
    target_dpo = 580
    need_drop_dpo = max(0, len(base_dpo) + len(dec3_dpo) - target_dpo)
    kept_dpo: list[dict[str, Any]] = []
    dropped_dpo = 0
    for p in base_dpo:
        meta = p.get("meta", {})
        protected = (
            bool(p.get("images"))
            or bool(meta.get("human_cut_id"))
            or p.get("axis") in ("register_discipline", "enterprise_keyboard_mobile_a11y", "live_failure_inoculation")
            or bool(meta.get("chosen_verification", {}).get("keyboard_interaction_passed"))
            or meta.get("chosen_verification", {}).get("mobile_viewport") == [390, 844]
        )
        if not protected and dropped_dpo < need_drop_dpo:
            dropped_dpo += 1
            continue
        kept_dpo.append(p)

    merged_dpo = kept_dpo + dec3_dpo

    # Corpus-wide Dec 3, 2026 version sweep on ALL DivPO chosen_messages & prompt_messages (NEVER sanitize rejected_messages!)
    swept_dpo: list[dict[str, Any]] = []
    for p in merged_dpo:
        p["prompt_messages"] = sweep_obj(p.get("prompt_messages", []))
        p["chosen_messages"] = sweep_obj(p.get("chosen_messages", []))
        swept_dpo.append(p)

    rng_dpo = random.Random(20261203)
    rng_dpo.shuffle(swept_dpo)
    n_valid_dpo = max(50, int(round(len(swept_dpo) * 0.10)))
    dpo_valid = swept_dpo[:n_valid_dpo]
    dpo_train = swept_dpo[n_valid_dpo:]

    train_dpo_sha = write_rows(dpo_dir / "train_dpo.jsonl", dpo_train)
    valid_dpo_sha = write_rows(dpo_dir / "valid_dpo.jsonl", dpo_valid)

    dpo_manifest = json.loads((dpo_dir / "DIVPO_MERGE_MANIFEST.json").read_text())
    dpo_manifest.update(
        total_pairs=len(swept_dpo),
        train_pairs=len(dpo_train),
        valid_pairs=len(dpo_valid),
        multimodal_pairs=sum(1 for p in swept_dpo if p.get("images")),
        train_dpo_sha256=train_dpo_sha,
        valid_dpo_sha256=valid_dpo_sha,
        dec3_motion_divpo_added=len(dec3_dpo),
    )
    (dpo_dir / "DIVPO_MERGE_MANIFEST.json").write_text(json.dumps(dpo_manifest, indent=2) + "\n", encoding="utf-8")

    # Audit 0 stale version pins across ALL merged_sft and ALL merged_divpo chosen_messages
    sft_stale = sum(1 for r in swept_sft if AUDIT_STALE_REGEX.search(json.dumps(r["messages"], ensure_ascii=False)))
    dpo_stale = sum(1 for p in swept_dpo if AUDIT_STALE_REGEX.search(json.dumps(p["chosen_messages"], ensure_ascii=False)))

    print(json.dumps({
        "merged_sft_total": len(swept_sft),
        "merged_sft_train": len(sft_train),
        "merged_sft_valid": len(sft_valid),
        "dropped_prose_sft": dropped_prose,
        "dec3_sft_added": len(dec3_sft),
        "dec3_vlm_added": len(dec3_vlm),
        "merged_divpo_total": len(swept_dpo),
        "merged_divpo_train": len(dpo_train),
        "merged_divpo_valid": len(dpo_valid),
        "dropped_legacy_dpo": dropped_dpo,
        "dec3_divpo_added": len(dec3_dpo),
        "stale_pin_hits_sft": sft_stale,
        "stale_pin_hits_divpo_chosen": dpo_stale,
        "sha256": {
            "data/merged_sft/train.jsonl": train_sft_sha,
            "data/merged_sft/valid.jsonl": valid_sft_sha,
            "data/merged_divpo/train_dpo.jsonl": train_dpo_sha,
            "data/merged_divpo/valid_dpo.jsonl": valid_dpo_sha,
        },
    }, indent=2))
    return 0 if (sft_stale == 0 and dpo_stale == 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())
