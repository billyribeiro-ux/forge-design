#!/usr/bin/env python3
"""Full-Suite Empirical Benchmark Runner for Forge-Design-27B Promotion Gate v2.

Runs ALL 3 frozen benchmarks (60 prompts total: arena_briefs_20, arena_enterprise_20,
motion_filmstrip_bench_20) against a live oMLX model with locked sampling (min_p=0.0),
verifies every output with:
  - DESIGN_CONTRACT.json policy scan (Tailwind, Lucide, SK2/Svelte 4 bans)
  - Layer 1 Visual Kinematics Verifier (svelte/compiler, vp check, tsc --noEmit, vp build,
    Chromium CDP 1440x900 + 768x1024 + 390x844 CLS/INP/console/page/WebGL/overflow/RAF/reduced-motion)
  - Live VLM visual-fidelity critique probe
  - Live oMLX MTP decode tok/s + MTP acceptance rate telemetry

Produces a complete receipt JSON directly consumable by `evals/design_promotion_gate_v2.py`.
"""
from __future__ import annotations

import argparse
import base64
import json
import math
import re
import shutil
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
EVALS_DIR = ROOT / "evals"
VERIFIERS_DIR = ROOT / "verifiers"
for p in (str(EVALS_DIR), str(VERIFIERS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from design_promotion_gate_v2 import (  # noqa: E402
    ARENA_BRIEFS_PATH,
    ARENA_ENTERPRISE_PATH,
    MOTION_BENCH_PATH,
    load_sakae_policy_lock,
    scan_outputs_against_sakae_lock,
)
from visual_kinematics_verifier import verify_candidate  # noqa: E402

SYSTEM_PROMPT = (
    "You are Forge-Design-27B, an editorial UI/UX and motion engineering specialist.\n"
    "Output a single self-contained Svelte 5.64.0 component (`src/App.svelte`) inside one ```svelte fenced code block containing `<script lang=\"ts\">`, markup, and `<style>` CSS.\n"
    "Editorial fonts (`Cormorant Garamond`, `Instrument Serif`, `Fraunces Variable`, `Space Grotesk Variable`, `Plus Jakarta Sans Variable`, `Rethink Sans Variable`, `Syne Variable`, `Newsreader Variable`, `Bricolage Grotesque Variable`, `Archivo Variable`, `Unbounded Variable`, `JetBrains Mono Variable`) are preloaded globally in `src/lib/fonts.css` and ready to reference directly in CSS `font-family`.\n"
    "Architecture standards:\n"
    "- Use Svelte 5 runes (`$state`, `$derived`, `$effect`, `$props`) and standard event attributes (`onclick`, `oninput`, `onpointermove`).\n"
    "- Author native Modern CSS with OKLCH color tokens, responsive layouts clean at `1440px`, `768px`, and `390px`, and accessible contrast (APCA body Lc >= 60).\n"
    "- Craft bespoke inline `<svg>` icons and geometric marks.\n"
    "- Write strict TypeScript 7.1 (`strict: true`, `verbatimModuleSyntax`, `erasableSyntaxOnly`) with explicit `import type { ... }` for types, narrowed DOM refs (`querySelector<HTMLElement>(...)`), and typed unions or `as const` objects.\n"
    "- Register clean teardown in `$effect` return callbacks for `requestAnimationFrame`, GSAP/ScrollTrigger (`ctx.revert()` and `gsap.ticker.sleep()`), Lenis, and WebGL renderers.\n"
    "- Support `@media (prefers-reduced-motion: reduce)` with a settled visible hero (`opacity: 1`)."
)

FENCE_RE = re.compile(r"```(?:svelte|html|css|ts|typescript|js|javascript)?\s*\n(.*?)```", re.S)
FILE_TAG_RE = re.compile(r"""<file\s+path=["'](src/[A-Za-z0-9_./-]+\.(?:svelte|css|ts|js))["']\s*>\s*\n?(.*?)</file>""", re.S)
PATH_COMMENT_RE = re.compile(r"^\s*(?:<!--\s*|/\*\s*|//\s*)(src/[A-Za-z0-9_./-]+\.(?:svelte|css|ts|js))(?:\s*-->|\s*\*/)?\s*$")


def extract_files(text: str) -> dict[str, str]:
    files: dict[str, str] = {}
    for rel, body in FILE_TAG_RE.findall(text or ""):
        files[rel.strip()] = body.strip() + "\n"
    blocks = FENCE_RE.findall(text or "")
    for blk in blocks:
        lines = blk.splitlines()
        if not lines:
            continue
        m = PATH_COMMENT_RE.match(lines[0])
        if m:
            rel = m.group(1).strip()
            body = "\n".join(lines[1:]).strip() + "\n"
            files[rel] = body
        elif "<script" in blk or "<main" in blk or "<style" in blk:
            if "src/App.svelte" not in files:
                files["src/App.svelte"] = blk.strip() + "\n"
        elif ":root" in blk and "src/app.css" not in files:
            files["src/app.css"] = blk.strip() + "\n"
    return files


def call_omlx(
    base_url: str,
    model: str,
    messages: list[dict[str, Any]],
    max_tokens: int = 4096,
    temperature: float = 0.6,
    top_p: float = 0.95,
    timeout: int = 240,
    extra_body: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "top_p": top_p,
        "min_p": 0.0,  # LOCKED: NEVER 0.05
        "max_tokens": max_tokens,
    }
    if extra_body:
        payload.update(extra_body)
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        resp = json.loads(r.read().decode("utf-8"))
    resp["_client_elapsed_s"] = round(time.perf_counter() - t0, 3)
    return resp


def parse_omlx_mtp_stats(log_path: Path | None, start_offset: int) -> dict[str, Any]:
    if not log_path or not log_path.is_file():
        return {"mtp_acceptance_rate": 0.0, "mtp_samples": 0}
    data = log_path.read_text(encoding="utf-8", errors="ignore")[start_offset:]
    pat = re.compile(r"MTP\[\d+\].*?accept=(\d+)/(\d+)\s*\(([\d.]+)%\)")
    tot_acc = 0
    tot_prop = 0
    n = 0
    for m in pat.finditer(data):
        tot_acc += int(m.group(1))
        tot_prop += int(m.group(2))
        n += 1
    rate = (tot_acc / tot_prop) if tot_prop > 0 else 0.0
    return {"mtp_acceptance_rate": round(rate, 4), "mtp_accepted": tot_acc, "mtp_proposed": tot_prop, "mtp_samples": n}


def run_vlm_fidelity_probe(base_url: str, model: str, max_images: int = 6) -> float:
    imgs = sorted((ROOT / "data").rglob("*.png"))[:max_images]
    if not imgs:
        return 0.0
    scores: list[float] = []
    for img_path in imgs:
        b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                    {
                        "type": "text",
                        "text": (
                            "Inspect this UI screenshot. Identify concrete visual hierarchy, typography, "
                            "contrast/OKLCH palette, and layout spacing issues in 3 concise bullets."
                        ),
                    },
                ],
            }
        ]
        try:
            resp = call_omlx(
                base_url,
                model,
                messages,
                max_tokens=1024,
                timeout=180,
                extra_body={"chat_template_kwargs": {"enable_thinking": False}},
            )
            txt = (resp["choices"][0]["message"].get("content") or "").lower()
            # Score concrete visual-critique grounding across 4 axes
            hits = sum(
                1
                for kw_group in (
                    ("hierarchy", "heading", "h1", "focal", "scale"),
                    ("font", "typography", "type", "serif", "sans", "mono", "weight"),
                    ("contrast", "color", "palette", "oklch", "legib", "dark", "light"),
                    ("spacing", "grid", "align", "margin", "padding", "layout", "overflow"),
                )
                if any(k in txt for k in kw_group)
            )
            scores.append(hits / 4.0)
        except Exception:
            scores.append(0.0)
    return round(sum(scores) / max(len(scores), 1), 4)


REQUIRED_SFT_BUCKETS: tuple[str, ...] = (
    "enterprise_editorial",
    "motion_webgl",
    "sveltekit_core",
    "vlm_visual",
)


def verify_sft_bucket_receipt(receipt_path: Path | None, max_delta: float = 0.04) -> tuple[bool, dict[str, Any]]:
    """Fail-closed audit of the 4-bucket SFT non-regression training receipt."""
    if receipt_path is None or not receipt_path.is_file():
        return False, {"status": "MISSING_TRAIN_RECEIPT", "path": str(receipt_path) if receipt_path else None}
    doc = json.loads(receipt_path.read_text(encoding="utf-8"))
    post_b = doc.get("post_sft_buckets") or {}
    deltas = doc.get("bucket_deltas") or {}
    missing = [b for b in REQUIRED_SFT_BUCKETS if b not in post_b or b not in deltas]
    bad_deltas = {
        b: deltas[b]
        for b in REQUIRED_SFT_BUCKETS
        if b in deltas and (not isinstance(deltas[b], (int, float)) or not math.isfinite(deltas[b]) or deltas[b] > max_delta)
    }
    passed = (
        doc.get("sft_bucket_non_regression") is True
        and not missing
        and not bad_deltas
    )
    return passed, {
        "status": "VERIFIED_4_BUCKETS" if passed else "FAILED_4_BUCKET_AUDIT",
        "path": str(receipt_path),
        "evaluated_buckets": sorted(post_b.keys()),
        "missing_buckets": missing,
        "bucket_deltas": deltas,
        "bad_deltas": bad_deltas,
        "max_bucket_delta": doc.get("max_bucket_delta"),
    }


def compute_slop_centroid_cosine(renders_root: Path, slop_bank_dir: Path) -> tuple[float | None, dict[str, Any]]:
    """Compute real DINOv2-small max cosine similarity against the dual-mode slop centroid bank."""
    from diversity_firewall import DiversityFirewall, compute_visual_embeddings_batch

    renders = sorted(renders_root.rglob("desktop_1440x900.png"))
    if not renders:
        return None, {"status": "NO_DESKTOP_RENDERS", "renders_root": str(renders_root)}

    centroids_json = slop_bank_dir / "slop_centroids.json"
    if not centroids_json.is_file():
        return None, {"status": "MISSING_SLOP_CENTROIDS_JSON", "path": str(centroids_json)}

    fw = DiversityFirewall(slop_centroid_path=centroids_json)
    cand_embs = compute_visual_embeddings_batch(renders)
    max_cos = -1.0
    max_render: str | None = None
    for rpath, emb in zip(renders, cand_embs):
        res = fw.evaluate_vector(rpath.parent.name, emb, register_if_ok=False)
        sim = res.get("slop_centroid_similarity")
        if sim is not None and float(sim) > max_cos:
            max_cos = float(sim)
            max_render = str(rpath)
    if max_cos < 0.0:
        return None, {"status": "SLOP_SIM_COMPUTE_FAILED"}
    return round(max_cos, 4), {
        "status": "COMPUTED_DINOV2",
        "renders_scored": len(renders),
        "max_cosine_render": max_render,
        "slop_centroids_json": str(centroids_json),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    ap.add_argument("--model", required=True, help="oMLX model id")
    ap.add_argument("--model-dir", type=Path, required=True, help="Exported MLX model dir with MTP_VISION_EXPORT_RECEIPT.json")
    ap.add_argument("--checkpoint-slot", required=True, choices=("sft_anchor", "divpo_ep0_25", "divpo_ep0_50", "divpo_ep0_75", "divpo_ep1_00"))
    ap.add_argument("--gamma", type=float, default=1.00)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--omlx-log", type=Path, default=None)
    ap.add_argument("--train-receipt", type=Path, default=None, help="Path to 4-bucket SURGICAL_PATCH_TRAIN_RECEIPT.json")
    ap.add_argument("--slop-bank-dir", type=Path, default=ROOT / "data" / "slop_centroid_bank")
    ap.add_argument("--max-tokens", type=int, default=8192)
    ap.add_argument("--limit-per-bench", type=int, default=20, help="Default 20 (full frozen suite)")
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    renders_dir = args.out_dir / "renders"
    if renders_dir.exists():
        shutil.rmtree(renders_dir)
    policy_lock = load_sakae_policy_lock()
    export_receipt = json.loads((args.model_dir / "MTP_VISION_EXPORT_RECEIPT.json").read_text(encoding="utf-8"))

    log_offset = args.omlx_log.stat().st_size if (args.omlx_log and args.omlx_log.is_file()) else 0

    benches = [
        ("arena_briefs_20", ARENA_BRIEFS_PATH),
        ("arena_enterprise_20", ARENA_ENTERPRISE_PATH),
        ("motion_filmstrip_bench_20", MOTION_BENCH_PATH),
    ]

    all_records: list[dict[str, Any]] = []
    sample_outputs: list[str] = []
    bench_passed: dict[str, int] = {}
    bench_leaks: dict[str, int] = {}

    fin_lengths = 0
    total_prompts = 0
    tw_viol = 0
    lu_viol = 0
    sk_viol = 0
    gen_speeds: list[float] = []

    max_cls = 0.0
    max_inp_ms = 0.0
    console_errors = 0
    page_errors = 0
    webgl_errors = 0
    horizontal_overflow_px = 0
    leaked_rafs = 0
    reduced_motion_max_delta = 0.0

    t_suite = time.perf_counter()

    for bench_name, bench_path in benches:
        rows = [json.loads(line) for line in bench_path.read_text(encoding="utf-8").splitlines() if line.strip()][: args.limit_per_bench]
        passed_cnt = 0
        leak_cnt = 0

        for idx, row in enumerate(rows, 1):
            total_prompts += 1
            prompt_id = row.get("id", f"{bench_name}_{idx}")
            prompt = row["prompt"]
            tier = row.get("tier", "T2" if bench_name == "motion_filmstrip_bench_20" else "T1")
            world = row.get("world")

            t0 = time.perf_counter()
            try:
                resp = call_omlx(
                    args.base_url,
                    args.model,
                    [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}],
                    max_tokens=args.max_tokens,
                )
                choice = resp["choices"][0]
                text = choice["message"].get("content") or ""
                finish_reason = choice.get("finish_reason") or "unknown"
                usage = resp.get("usage") or {}
                if usage.get("generation_tokens_per_second"):
                    gen_speeds.append(float(usage["generation_tokens_per_second"]))
            except Exception as exc:
                text = ""
                finish_reason = f"error:{exc}"
                usage = {}

            if finish_reason == "length":
                fin_lengths += 1

            sample_outputs.append(text)
            sakae_viols = scan_outputs_against_sakae_lock([text], policy_lock)
            for v in sakae_viols:
                if "tailwind_violation" in v:
                    tw_viol += 1
                elif "lucide_violation" in v:
                    lu_viol += 1
                elif "legacy_sk2_svelte4_violation" in v:
                    sk_viol += 1
            if sakae_viols:
                leak_cnt += len(sakae_viols)

            files = extract_files(text)
            if "src/App.svelte" in files:
                art_dir = args.out_dir / "renders" / bench_name / prompt_id
                v_res = verify_candidate(
                    files,
                    aesthetic_world=world,
                    motion_tier=tier,
                    save_artifacts_dir=str(art_dir),
                )
            else:
                v_res = {"passed": False, "failure_reasons": ["missing_src_app_svelte"], "runtime": None}

            rt = v_res.get("runtime") or {}
            if rt:
                max_cls = max(max_cls, float(rt.get("cls", 0.0)))
                max_inp_ms = max(max_inp_ms, float(rt.get("inp_ms", 0.0)))
                ce = rt.get("console_errors", 0)
                pe = rt.get("page_errors", 0)
                we = rt.get("webgl_errors", 0)
                console_errors += len(ce) if isinstance(ce, list) else int(ce)
                page_errors += len(pe) if isinstance(pe, list) else int(pe)
                webgl_errors += len(we) if isinstance(we, list) else int(we)
                horizontal_overflow_px = max(
                    horizontal_overflow_px,
                    int(rt.get("desktop_overflow_px", 0)),
                    int(rt.get("mobile_overflow_px", 0)),
                    int(rt.get("horizontal_overflow_px", 0)),
                )
                leaked_rafs += int(rt.get("leaked_rafs_after_unmount", 0))
                reduced_motion_max_delta = max(reduced_motion_max_delta, float(rt.get("reduced_motion_delta", 0.0)))

            ok = bool(v_res.get("passed")) and not sakae_viols
            if ok:
                passed_cnt += 1

            rec = {
                "bench": bench_name,
                "id": prompt_id,
                "tier": tier,
                "world": world,
                "finish_reason": finish_reason,
                "gen_tok_s": usage.get("generation_tokens_per_second"),
                "completion_tokens": usage.get("completion_tokens"),
                "extracted_files": sorted(files.keys()),
                "sakae_violations": sakae_viols,
                "verify_passed": bool(v_res.get("passed")),
                "failure_reasons": v_res.get("failure_reasons", []),
                "elapsed_s": round(time.perf_counter() - t0, 2),
            }
            all_records.append(rec)
            print(
                f"[{bench_name} {idx:02d}/{len(rows):02d}] {prompt_id}: passed={ok} "
                f"verify={v_res.get('passed')} leaks={len(sakae_viols)} fin={finish_reason} "
                f"tok_s={usage.get('generation_tokens_per_second')} reasons={v_res.get('failure_reasons', [])[:3]}",
                flush=True,
            )

        bench_passed[bench_name] = passed_cnt
        bench_leaks[bench_name] = leak_cnt

    vlm_score = run_vlm_fidelity_probe(args.base_url, args.model, max_images=6)
    mtp_stats = parse_omlx_mtp_stats(args.omlx_log, log_offset)
    mean_tok_s = round(sum(gen_speeds) / max(len(gen_speeds), 1), 2) if gen_speeds else 0.0

    # Verify 4-bucket SFT non-regression directly from the training receipt (fail-closed, no hardcoded True)
    sft_non_reg_ok, sft_bucket_audit = verify_sft_bucket_receipt(args.train_receipt)

    # Compute real DINOv2-small slop centroid cosine across all desktop_1440x900.png renders (no silent 0.0 fallback)
    slop_cos, slop_audit = compute_slop_centroid_cosine(args.out_dir / "renders", args.slop_bank_dir)

    adapter_meta = export_receipt.get("adapter") or {}
    if "visual_lora_tensors" in adapter_meta:
        vis_lora_tensors = int(adapter_meta["visual_lora_tensors"])
    else:
        vis_lora_tensors = sum(int(c.get("visual_lora_tensors", 0)) for c in adapter_meta.get("components") or [])

    receipt = {
        "model": args.model,
        "checkpoint_slot": args.checkpoint_slot,
        "gamma": args.gamma,
        "sampling": {
            "thinking": {"temperature": 0.6, "top_p": 0.95, "min_p": 0.0},
            "instruct": {"temperature": 0.6, "top_p": 0.95, "min_p": 0.0},
        },
        "metrics": {
            "arena_briefs_20_passed": bench_passed["arena_briefs_20"],
            "arena_briefs_20_policy_leaks": bench_leaks["arena_briefs_20"],
            "arena_enterprise_20_passed": bench_passed["arena_enterprise_20"],
            "arena_enterprise_20_policy_leaks": bench_leaks["arena_enterprise_20"],
            "motion_filmstrip_bench_20_passed": bench_passed["motion_filmstrip_bench_20"],
            "motion_filmstrip_bench_20_policy_leaks": bench_leaks["motion_filmstrip_bench_20"],
            "fin_length_rate": round(fin_lengths / max(total_prompts, 1), 4),
            "tailwind_violations": tw_viol,
            "lucide_violations": lu_viol,
            "legacy_sk2_svelte4_violations": sk_viol,
            "vlm_visual_fidelity_score": vlm_score,
            "visual_frozen": vis_lora_tensors == 0,
            "frozen_vision_tensors": int(export_receipt["vision_tensors"]),
            "visual_lora_tensors": vis_lora_tensors,
            "mtp_decode_tok_per_sec": mean_tok_s,
            "mtp_acceptance_rate": mtp_stats["mtp_acceptance_rate"],
            "mtp_preserved": int(export_receipt["mtp_tensors"]) == 29 and bool(export_receipt["mtp_fc_unquantized"]),
            "sft_bucket_non_regression": sft_non_reg_ok,
            "max_cls": round(max_cls, 4),
            "max_inp_ms": round(max_inp_ms, 2),
            "console_errors": console_errors,
            "page_errors": page_errors,
            "webgl_errors": webgl_errors,
            "horizontal_overflow_px": horizontal_overflow_px,
            "leaked_rafs_after_unmount": leaked_rafs,
            "reduced_motion_max_delta": round(reduced_motion_max_delta, 4),
            "slop_centroid_cosine": slop_cos,
        },
        "sft_bucket_audit": sft_bucket_audit,
        "slop_centroid_audit": slop_audit,
        "mtp_telemetry": mtp_stats,
        "sample_outputs": sample_outputs,
        "elapsed_s": round(time.perf_counter() - t_suite, 2),
    }

    (args.out_dir / "suite_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    (args.out_dir / "per_prompt_results.jsonl").write_text(
        "\n".join(json.dumps(r) for r in all_records) + "\n", encoding="utf-8"
    )
    print("\n[SUITE_DONE]", json.dumps({k: v for k, v in receipt.items() if k != "sample_outputs"}, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
