#!/usr/bin/env python3
"""Provider-Agnostic Frontier Teacher API Synthesizer for Forge-Design-27B (Wave 1 Phase 1B).

Supports:
  - Anthropic (`ANTHROPIC_API_KEY`, e.g. claude-sonnet-4-5 / claude-opus-4-5)
  - Gemini (`GEMINI_API_KEY` or `GOOGLE_API_KEY`, e.g. gemini-2.5-pro / gemini-2.5-flash)
  - OpenAI / OpenRouter (`OPENAI_API_KEY` or `OPENROUTER_API_KEY`)

Features:
  - Grounded in the 6-Axis Anti-Collapse Seed Matrix (30 worlds, 18 topologies, 24 disjoint domains)
  - Optional 1-turn verifier-guided repair loop (feeds exact svelte-check/APCA/overflow feedback)
  - Enforces 100% live Chromium `fast_batch_verifier` + 768-dim DINOv2 `DiversityFirewall` + `LeakageFirewall`
  - Records exact `teacher_provider` + `teacher_model` into lane reports so Wave 6 Blind Elo Jury
    strictly excludes the synthesis teacher's model family (zero self-grading bias).
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import hashlib
import json
import os
import re
import shutil
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
sys.path.insert(0, str(ROOT / "config"))
sys.path.insert(0, str(ROOT / "verifiers"))
sys.path.insert(0, str(ROOT / "pipeline"))

from seed_matrix_generator import generate_briefs  # noqa: E402
from omlx_local_synthesizer import build_synthesis_prompt  # noqa: E402
from fast_batch_verifier import verify_batch_warm  # noqa: E402
from diversity_firewall import DiversityFirewall, compute_visual_embeddings_batch  # noqa: E402
from forge_tools_schema import build_manifesto_think, wrap_agentic_row, wrap_single_shot_row  # noqa: E402
from run_wave1 import LANE_DIR_MAP, _build_leakage_firewall  # noqa: E402

SVELTE_BLOCK_RE = re.compile(r"```(?:svelte|html)?\s*\n(.*?)```", re.S)


def _call_teacher_api(
    provider: str,
    model: str,
    sys_msg: str,
    messages: list[dict[str, str]],
    temperature: float = 0.78,
    max_tokens: int = 4096,
    timeout: int = 120,
) -> str:
    if provider == "anthropic":
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise RuntimeError("Missing ANTHROPIC_API_KEY")
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=json.dumps({
                "model": model,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "system": sys_msg,
                "messages": messages,
            }).encode("utf-8"),
            headers={
                "x-api-key": key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read().decode("utf-8"))
        return "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text")

    if provider == "gemini":
        key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not key:
            raise RuntimeError("Missing GEMINI_API_KEY / GOOGLE_API_KEY")
        contents = [
            {"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
            for m in messages
        ]
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        req = urllib.request.Request(
            url,
            data=json.dumps({
                "systemInstruction": {"parts": [{"text": sys_msg}]},
                "contents": contents,
                "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
            }).encode("utf-8"),
            headers={"content-type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read().decode("utf-8"))
        cands = d.get("candidates", [])
        if not cands:
            return ""
        return "".join(p.get("text", "") for p in cands[0].get("content", {}).get("parts", []))

    if provider in {"openai", "openrouter"}:
        key = os.environ.get("OPENROUTER_API_KEY") if provider == "openrouter" else os.environ.get("OPENAI_API_KEY")
        if not key:
            raise RuntimeError(f"Missing API key for {provider}")
        base = "https://openrouter.ai/api/v1/chat/completions" if provider == "openrouter" else "https://api.openai.com/v1/chat/completions"
        req = urllib.request.Request(
            base,
            data=json.dumps({
                "model": model,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "messages": [{"role": "system", "content": sys_msg}] + messages,
            }).encode("utf-8"),
            headers={"Authorization": f"Bearer {key}", "content-type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read().decode("utf-8"))
        return d["choices"][0]["message"].get("content") or ""

    raise ValueError(f"Unsupported provider: {provider}")


def _extract_svelte(text: str) -> str:
    m = SVELTE_BLOCK_RE.search(text)
    if m:
        return m.group(1).strip()
    if "<script" in text and "<style" in text:
        return text.strip()
    return ""


def synthesize_lane_with_teacher(
    lane: str,
    target_new: int,
    provider: str,
    model: str,
    api_concurrency: int = 12,
    chrome_workers: int = 6,
    seed_base: int = 20261129,
) -> dict[str, Any]:
    out_dir = ROOT / "lanes" / LANE_DIR_MAP[lane]
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "teacher_synthesized.jsonl"

    # Resume support: load any existing rows in teacher_synthesized.jsonl
    rows: list[dict[str, Any]] = []
    if out_path.is_file():
        for line in out_path.read_text().splitlines():
            if line.strip():
                rows.append(json.loads(line))

    leak_fw = _build_leakage_firewall()
    slop_path = ROOT / "data" / "slop_centroid_bank" / "slop_centroids.json"
    div_fw = DiversityFirewall(max_intra_cosine=0.88, max_slop_cosine=0.84, slop_centroid_path=slop_path)
    tmp_png_dir = Path("/tmp") / f"w1_teacher_pngs_{lane.lower()}"
    if tmp_png_dir.exists():
        shutil.rmtree(tmp_png_dir)
    tmp_png_dir.mkdir(parents=True, exist_ok=True)

    round_idx = 0
    t0 = time.perf_counter()
    try:
        while len(rows) < target_new and round_idx < 10:
            needed = target_new - len(rows)
            batch_n = min(max(needed + 12, int(needed * 1.25)), 120)
            briefs = generate_briefs(batch_n, seed=seed_base + round_idx * 4099, lane=lane)

            def _gen(b: dict[str, Any]) -> tuple[dict[str, Any], str, str, str]:
                sys_m, u_p = build_synthesis_prompt(b)
                try:
                    raw = _call_teacher_api(provider, model, sys_m, [{"role": "user", "content": u_p}])
                    return b, sys_m, u_p, _extract_svelte(raw)
                except Exception:
                    return b, sys_m, u_p, ""

            print(f"[{lane}/teacher] Round {round_idx}: requesting {batch_n} original designs from {provider}/{model} ({len(rows)}/{target_new} kept)...", flush=True)
            generated: list[tuple[dict[str, Any], str, str, str]] = []
            with concurrent.futures.ThreadPoolExecutor(max_workers=api_concurrency) as ex:
                for item in ex.map(_gen, briefs):
                    generated.append(item)

            jobs = []
            meta_by_id: dict[str, dict[str, Any]] = {}
            for i, (b, sys_m, u_p, code) in enumerate(generated):
                if not code:
                    continue
                jid = f"{lane.lower()}_t{round_idx}_{i:04d}"
                png_p = tmp_png_dir / f"{jid}.png"
                jobs.append({"id": jid, "files": {"src/App.svelte": code}, "world": b["aesthetic_world"], "tier": b["motion_tier"], "save_desktop_png": str(png_p)})
                meta_by_id[jid] = {"brief": b, "sys_m": sys_m, "prompt": u_p, "code": code, "png": png_p}

            res_map = verify_batch_warm(jobs, workers=chrome_workers)

            # 1-turn verifier-guided repair for failed candidates
            failed_ids = [jid for jid, r in res_map.items() if not r["passed"]]
            if failed_ids:
                def _repair(jid: str) -> tuple[str, str]:
                    m = meta_by_id[jid]
                    reasons = ", ".join(res_map[jid]["reasons"])
                    fix_msg = (
                        f"Your Svelte 5 component failed live Chromium/hygiene verification with: `{reasons}`. "
                        "Fix ALL listed issues cleanly while preserving the art direction, OKLCH palette, and bundled local fonts. "
                        "Output ONLY one corrected ```svelte ... ``` code block."
                    )
                    try:
                        raw = _call_teacher_api(
                            provider, model, m["sys_m"],
                            [{"role": "user", "content": m["prompt"]}, {"role": "assistant", "content": f"```svelte\n{m['code']}\n```"}, {"role": "user", "content": fix_msg}],
                            temperature=0.35,
                        )
                        return jid, _extract_svelte(raw)
                    except Exception:
                        return jid, ""

                repair_jobs = []
                with concurrent.futures.ThreadPoolExecutor(max_workers=api_concurrency) as ex:
                    for jid, fixed_code in ex.map(_repair, failed_ids):
                        if fixed_code:
                            meta_by_id[jid]["code"] = fixed_code
                            b = meta_by_id[jid]["brief"]
                            repair_jobs.append({"id": jid, "files": {"src/App.svelte": fixed_code}, "world": b["aesthetic_world"], "tier": b["motion_tier"], "save_desktop_png": str(meta_by_id[jid]["png"])})
                if repair_jobs:
                    rep_map = verify_batch_warm(repair_jobs, workers=chrome_workers)
                    res_map.update(rep_map)

            passed_ids = [jid for jid, r in res_map.items() if r["passed"] and meta_by_id[jid]["png"].is_file()]
            print(f"[{lane}/teacher] Round {round_idx}: Layer-1 Chromium passed {len(passed_ids)}/{len(jobs)}", flush=True)

            if passed_ids:
                vecs = compute_visual_embeddings_batch([meta_by_id[jid]["png"] for jid in passed_ids])
                new_rows: list[dict[str, Any]] = []
                for jid, vec in zip(passed_ids, vecs):
                    if len(rows) + len(new_rows) >= target_new:
                        break
                    dres = div_fw.evaluate_vector(jid, vec, register_if_ok=True)
                    if not dres["passed"]:
                        continue
                    m = meta_by_id[jid]
                    b = m["brief"]
                    think = build_manifesto_think(
                        world_label=b["aesthetic_label"],
                        motion_tier=b["motion_tier"],
                        palette=b["palette"],
                        fonts=b["fonts"],
                        signature_detail=f"{b['layout_name']} original studio composition",
                        mobile_plan="responsive 390px single-column stack with 0px overflow",
                        disposal_plan="Svelte 5 $effect cleanup with 0 leaked RAFs and WebGL contexts",
                        seed=hash(jid) & 0xFFFF,
                    )
                    row_meta = {
                        "source": "frontier_teacher",
                        "teacher_provider": provider,
                        "teacher_model": model,
                        "aesthetic_world": b["aesthetic_world"],
                        "mode": b["mode"],
                        "motion_tier": b["motion_tier"],
                        "layout_topology": b["layout_topology"],
                        "library_tier": b["library_tier"],
                        "dinov2_slop_sim": dres["slop_centroid_similarity"],
                        "dinov2_intra_sim": dres["max_intra_cosine"],
                    }
                    summary = f"Built and verified `{b['domain_name']}` ({b['aesthetic_label']}, Tier {b['motion_tier']}) in Svelte 5.59 + Native OKLCH CSS with 0 console/WebGL errors, APCA Lc >= 60, 0px overflow, and 0 leaked RAFs/contexts."
                    files = {"src/App.svelte": m["code"]}
                    wrapped = (
                        wrap_agentic_row(jid, lane, b["layout_topology"], m["prompt"], think, files, res_map[jid]["runtime"], summary, row_meta)
                        if (b["interaction_mode"] != "single_shot")
                        else wrap_single_shot_row(jid, lane, b["layout_topology"], m["prompt"], think, files, summary, row_meta)
                    )
                    if leak_fw.check_corpus([wrapped], check_intra_clones=False)["passed"]:
                        new_rows.append(wrapped)

                if new_rows:
                    with out_path.open("a", encoding="utf-8") as f:
                        for r in new_rows:
                            f.write(json.dumps(r, ensure_ascii=False) + "\n")
                    rows.extend(new_rows)
            round_idx += 1
    finally:
        shutil.rmtree(tmp_png_dir, ignore_errors=True)

    return {
        "lane": lane,
        "provider": provider,
        "model": model,
        "count": len(rows),
        "target": target_new,
        "elapsed_s": round(time.perf_counter() - t0, 1),
        "cross_diversity": div_fw.cross_prompt_diversity(),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", required=True, choices=("anthropic", "gemini", "openai", "openrouter"))
    ap.add_argument("--model", required=True)
    ap.add_argument("--lanes", default="D1:550,D2:420,D3:500,D4:340,D5:370,D7:120")
    ap.add_argument("--api-concurrency", type=int, default=12)
    ap.add_argument("--chrome-workers", type=int, default=6)
    args = ap.parse_args()

    reports = {}
    for idx, spec in enumerate(args.lanes.split(",")):
        lane, count_s = spec.strip().split(":")
        reports[lane] = synthesize_lane_with_teacher(
            lane=lane.upper(),
            target_new=int(count_s),
            provider=args.provider,
            model=args.model,
            api_concurrency=args.api_concurrency,
            chrome_workers=args.chrome_workers,
            seed_base=20261129 + idx * 90000,
        )
    print(json.dumps(reports, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
