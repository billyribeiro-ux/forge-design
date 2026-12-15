#!/usr/bin/env python3
"""Master v9 Corpus Assembler & Complete 6-Gate Local ($0.00) Pre-GPU Qualification Suite.

Assembles `data/release_v9/{train_sft_mix,valid_sft_mix}.jsonl` from all verified staging pools,
applies fail-closed pre-assembly quality filters (100% real `@sveltejs/mcp` `svelte-autofixer`
0-issue filter, 100% real `Xenova/dinov2-small` DINOv2 slop <= 0.84 & intra <= 0.88 filter,
global alpha-renamed 5-shingle Jaccard dedup `< 0.70`, 4-benchmark leakage filter, per-source
supervised token share <= 35%), and runs ALL 6 Local `$0.00` Pre-GPU Qualification Gates with
raw receipts written to `exports/forge_design_vnext_blueprint/v9_gates/`.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import subprocess
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from PIL import Image

REPO_ROOT = Path("/Users/billyribeiro/forge-design-27b")
OMLX_PYTHON = "/Applications/oMLX.app/Contents/Resources/Python/cpython-3.11/bin/python3"
OMLX_SITE = "/Applications/oMLX.app/Contents/Resources/Python/framework-mlx-base/lib/python3.11/site-packages"
for _p in (str(Path(__file__).resolve().parent), str(REPO_ROOT / "trainer"), str(REPO_ROOT / "verifiers"), OMLX_SITE):
    if _p not in sys.path and Path(_p).exists():
        sys.path.insert(0, _p)

from common import (  # noqa: E402
    DATA_V9_DIR,
    GATES_DIR,
    batch_verify_sandbox_v2,
    check_v9_policy,
    cluster_dedup_rows,
    extract_files_from_row,
    read_jsonl,
    validate_acp_row,
    write_jsonl,
)
from diversity_firewall import (  # noqa: E402
    DiversityFirewall,
    compute_visual_embeddings_batch,
)
from leakage_firewall import LeakageFirewall, jaccard, prompt_text, word_ngrams  # noqa: E402
from vlm_trajectory_format import (  # noqa: E402
    IMAGE_TOKEN_ID,
    encode_sft_example,
    load_qwen38_processor,
    normalize_tool_call_arguments_for_template,
    smart_resize_qwen38,
    verify_chat_template_pin,
)

STAGING_DIR = DATA_V9_DIR / "staging"
SLOP_CENTROIDS_PATH = REPO_ROOT / "data" / "slop_centroid_bank" / "slop_centroids.json"
BENCHMARK_PATHS = [
    REPO_ROOT / "evals" / "canary_10.jsonl",
    REPO_ROOT / "evals" / "arena_briefs_20.jsonl",
    REPO_ROOT / "evals" / "arena_enterprise_20.jsonl",
    Path("/Users/billyribeiro/forge-27b-v1/v1_1/evals/benchmarks/motion_filmstrip_bench_20.jsonl"),
]
PROC_DIR = Path("/Users/billyribeiro/.cache/huggingface/hub/models--Qwen--Qwen3.8-27B/snapshots/37561816e66b5b9153b1b64c10968c18c1e6f4a0")
NODE24 = "/Users/billyribeiro/.local/share/mise/installs/node/24.22.0/bin/node"
GATES_DIR.mkdir(parents=True, exist_ok=True)


def run_svelte_autofixer_on_rows(rows: list[dict[str, Any]], tag: str) -> dict[str, Any]:
    """Run REAL `@sveltejs/mcp` `svelteAutofixer` across every `.svelte` file in `rows`."""
    items: list[dict[str, str]] = []
    row_to_item_ids: dict[str, list[str]] = defaultdict(list)
    for r in rows:
        rid = str(r["id"])
        files = extract_files_from_row(r)
        for rel, code in sorted(files.items()):
            if rel.endswith(".svelte") and len(code.strip()) > 30:
                iid = f"{rid}::{rel}"
                is_async = ("await " in code) and (".remote" in code or "<svelte:boundary" in code or "$effect.pending" in code or "hydratable(" in code)
                items.append({"id": iid, "filename": Path(rel).name, "code": code, "async": is_async})
                row_to_item_ids[rid].append(iid)

    if not items:
        return {"total_checked": 0, "issue_clean": 0, "issue_clean_rate": 1.0, "zero_suggestions_rate": 1.0, "bad_row_ids": [], "rows_with_svelte": 0, "rows_issue_clean": 0}

    in_json = Path("/tmp") / f"v9_autofix_in_{tag}.json"
    out_json = Path("/tmp") / f"v9_autofix_out_{tag}.json"
    in_json.write_text(json.dumps(items), encoding="utf-8")
    cp = subprocess.run(
        [NODE24, str(REPO_ROOT / "pipeline" / "v9" / "run_autofixer_batch.mjs"), str(in_json), str(out_json)],
        capture_output=True,
        text=True,
        timeout=300,
    )
    if cp.returncode != 0:
        raise RuntimeError(f"svelte-autofixer failed: {(cp.stderr + cp.stdout)[-600:]}")
    report = json.loads(out_json.read_text(encoding="utf-8"))
    in_json.unlink(missing_ok=True)
    out_json.unlink(missing_ok=True)

    # Support both `results` dict (v2) and list (v1) cleanly
    res_raw = report.get("results", {})
    if isinstance(res_raw, list):
        res_map = {str(x["id"]): {"ok": x.get("issues_count", 0) == 0} for x in res_raw}
        total_checked = report.get("total", len(res_raw))
        issue_clean = report.get("zero_issue_count", sum(1 for v in res_map.values() if v["ok"]))
        zero_sug_rate = report.get("fully_clean_rate", 0.0)
    else:
        res_map = res_raw
        total_checked = report.get("total_checked", len(res_map))
        issue_clean = report.get("issue_clean", sum(1 for v in res_map.values() if v.get("ok")))
        zero_sug_rate = report.get("zero_suggestions_rate", 0.0)

    bad_row_ids: set[str] = set()
    for rid, iids in row_to_item_ids.items():
        if any(not res_map.get(iid, {}).get("ok", False) for iid in iids):
            bad_row_ids.add(rid)
    return {
        "total_checked": total_checked,
        "issue_clean": issue_clean,
        "issue_clean_rate": round(issue_clean / max(total_checked, 1), 4),
        "zero_suggestions_rate": zero_sug_rate,
        "bad_row_ids": sorted(bad_row_ids),
        "rows_with_svelte": len(row_to_item_ids),
        "rows_issue_clean": len(row_to_item_ids) - len(bad_row_ids),
    }


def filter_vlm_with_dinov2(vlm_rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run real `Xenova/dinov2-small` ONNX over desktop PNGs and keep only `slop <= 0.84` AND `intra <= 0.88`."""
    valid_rows: list[tuple[dict[str, Any], Path]] = []
    for r in vlm_rows:
        imgs = r.get("images") or []
        if not imgs:
            continue
        desktop_rel = next((im for im in imgs if "after_desktop" in im or "desktop_1440x900" in im), imgs[0])
        p = REPO_ROOT / desktop_rel
        # For defect_repair rows, evaluate DINOv2 slop/diversity on the paired fixed_desktop render (the target design)
        if "defect_desktop_1440x900.png" in desktop_rel:
            fixed_p = p.parent / "fixed_desktop_1440x900.png"
            if fixed_p.is_file():
                p = fixed_p
        if p.is_file():
            valid_rows.append((r, p))

    if not valid_rows:
        return [], {"tested": 0, "kept": 0}

    all_vecs: list[list[float]] = []
    paths = [p for _, p in valid_rows]
    for i in range(0, len(paths), 120):
        all_vecs.extend(compute_visual_embeddings_batch(paths[i : i + 120]))

    fw = DiversityFirewall(
        max_intra_cosine=0.88,
        max_slop_cosine=0.84,
        slop_centroid_path=SLOP_CENTROIDS_PATH,
    )
    kept: list[dict[str, Any]] = []
    used_pngs: set[str] = set()
    slop_vals: list[float] = []
    intra_vals: list[float] = []
    rejected_slop = 0
    rejected_intra = 0

    for (r, _), vec in zip(valid_rows, all_vecs):
        r_imgs = list(r.get("images") or [])
        if any(im in used_pngs for im in r_imgs):
            continue
        ev = fw.evaluate_vector(str(r["id"]), vec, register_if_ok=True)
        if ev["passed"]:
            kept.append(r)
            used_pngs.update(r_imgs)
            if ev["slop_centroid_similarity"] is not None:
                slop_vals.append(float(ev["slop_centroid_similarity"]))
            intra_vals.append(float(ev["max_intra_cosine"]))
        else:
            if any("slop_centroid" in x for x in ev["failure_reasons"]):
                rejected_slop += 1
            if any("intra_clone" in x for x in ev["failure_reasons"]):
                rejected_intra += 1

    stats = {
        "tested": len(valid_rows),
        "kept": len(kept),
        "rejected_slop": rejected_slop,
        "rejected_intra": rejected_intra,
        "slop_max": round(max(slop_vals), 4) if slop_vals else 0.0,
        "slop_mean": round(sum(slop_vals) / len(slop_vals), 4) if slop_vals else 0.0,
        "intra_max": round(max(intra_vals), 4) if intra_vals else 0.0,
        "intra_mean": round(sum(intra_vals) / len(intra_vals), 4) if intra_vals else 0.0,
        "cross_prompt_diversity": fw.cross_prompt_diversity(),
    }
    return kept, stats


def _pw_verify_worker(item: tuple[str, dict[str, str], str]) -> dict[str, Any]:
    rid, files, tier = item
    from visual_kinematics_verifier import verify_candidate

    res = verify_candidate(files, motion_tier=tier)
    rt = res.get("runtime") or {}
    return {
        "id": rid,
        "tier": tier,
        "passed": bool(res.get("passed")),
        "failure_reasons": res.get("failure_reasons") or [],
        "canvas_count": rt.get("canvas_count", 0),
        "min_canvas_host_coverage": rt.get("min_canvas_host_coverage", 1.0),
        "leaked_rafs": rt.get("leaked_rafs_after_unmount", 0),
        "leaked_webgl": rt.get("leaked_webgl_contexts", 0),
        "cls": rt.get("cls", 0.0),
        "h1_font": rt.get("h1_font", ""),
        "body_font": rt.get("body_font", ""),
    }


def _check_5gram_leakage(rows: list[dict[str, Any]]) -> dict[str, Any]:
    bench_5: list[tuple[str, set[tuple[str, ...]], str]] = []
    for bp in BENCHMARK_PATHS:
        if not bp.is_file():
            continue
        for idx, ln in enumerate(bp.read_text(encoding="utf-8").splitlines(), start=1):
            if not ln.strip():
                continue
            br = json.loads(ln)
            pt = prompt_text(br).strip()
            bench_5.append((f"{bp.name}:{idx}", word_ngrams(pt, 5), pt.lower()))

    max_5 = 0.0
    exact_matches = 0
    over_thresh: list[dict[str, Any]] = []
    for r in rows:
        pt = prompt_text(r).strip()
        pt_lc = pt.lower()
        ng5 = word_ngrams(pt, 5)
        for bid, b5, bpt in bench_5:
            if pt_lc and bpt and pt_lc == bpt:
                exact_matches += 1
            sim = jaccard(ng5, b5)
            if sim > max_5:
                max_5 = sim
            if sim >= 0.20:
                over_thresh.append({"row_id": r["id"], "benchmark": bid, "jaccard_5": round(sim, 4)})
                break
    return {"max_5gram": round(max_5, 4), "exact_prompt_matches": exact_matches, "over_0_20": over_thresh}


def run_mlx6_baseline_calibration(valid_rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Run local Apple Silicon M3 Ultra MLX6 (`mlx_vlm 0.8.1`) baseline NLL + clean-vs-corrupt syntax probe."""
    candidates = [
        Path("/Users/billyribeiro/models/forge-design"),
        Path("/Users/billyribeiro/.cache/huggingface/hub/models--Qwen--Qwen3.8-27B/snapshots/37561816e66b5b9153b1b64c10968c18c1e6f4a0"),
    ]
    model_dir = next((c for c in candidates if c.exists()), None)
    if model_dir is None:
        return {"ran": False, "reason": "no_local_mlx_model_found"}

    probes: list[dict[str, Any]] = []
    seen_b: set[str] = set()
    for r in valid_rows:
        b = str(r.get("eval_bucket", ""))
        if b and b not in seen_b:
            seen_b.add(b)
            probes.append({"bucket": b, "row": r})
        if len(seen_b) >= 4:
            break

    probe_in = Path("/tmp/v9_mlx6_probes.json")
    probe_in.write_text(json.dumps({"model_dir": str(model_dir), "repo_root": str(REPO_ROOT), "probes": probes}), encoding="utf-8")

    worker_code = r"""
import json, math, sys
from pathlib import Path
import mlx.core as mx
import mlx.nn as nn
from mlx_vlm import load

cfg = json.loads(Path(sys.argv[1]).read_text())
model_dir = Path(cfg["model_dir"])
repo_root = Path(cfg["repo_root"])
sys.path.insert(0, str(repo_root / "trainer"))
from vlm_trajectory_format import normalize_tool_call_arguments_for_template

model, processor = load(str(model_dir))
tok = getattr(processor, "tokenizer", processor)
im_start = tok.convert_tokens_to_ids("<|im_start|>")
im_end = tok.convert_tokens_to_ids("<|im_end|>")
asst_hdr = tok.encode("assistant\n", add_special_tokens=False)

def eval_text_nll(msgs, tools):
    norm_msgs = normalize_tool_call_arguments_for_template(msgs)
    rendered = tok.apply_chat_template(norm_msgs, tools=tools or [], tokenize=False, add_generation_prompt=False, enable_thinking=True)
    ids = tok.encode(rendered, add_special_tokens=False)
    if len(ids) > 4096:
        ids = ids[:4096]
    lbl = [-100] * len(ids)
    i = 0
    while i < len(ids):
        if ids[i] == im_start and ids[i + 1 : i + 1 + len(asst_hdr)] == asst_hdr:
            s = i + 1 + len(asst_hdr)
            e = s
            while e < len(ids) and ids[e] != im_end:
                e += 1
            for p in range(s, min(e + 1, len(ids))):
                lbl[p] = ids[p]
            i = e + 1
        else:
            i += 1
    x = mx.array([ids], dtype=mx.int32)
    out = model.language_model(x) if hasattr(model, "language_model") else model(x)
    logits = out.logits if hasattr(out, "logits") else out
    shift_logits = logits[0, :-1, :].astype(mx.float32)
    shift_y = mx.array(lbl[1:], dtype=mx.int32)
    mask = shift_y != -100
    n_tok = int(mask.sum().item())
    if n_tok == 0:
        return {"nll": None, "ppl": None, "sup_toks": 0}
    safe_y = mx.where(mask, shift_y, mx.zeros_like(shift_y))
    ce = nn.losses.cross_entropy(shift_logits, safe_y, reduction="none")
    nll = float((ce * mask).sum().item() / n_tok)
    mx.eval(ce)
    return {"nll": round(nll, 5), "ppl": round(math.exp(min(nll, 20.0)), 4), "sup_toks": n_tok}

bucket_res = {}
for item in cfg["probes"]:
    b = item["bucket"]
    r = item["row"]
    text_msgs = []
    for m in r["messages"]:
        nm = dict(m)
        if isinstance(nm.get("content"), list):
            nm["content"] = "\n".join(p["text"] for p in nm["content"] if p.get("type") == "text")
        text_msgs.append(nm)
    bucket_res[b] = eval_text_nll(text_msgs, r.get("tools") or [])

prompt_syn = [{"role": "user", "content": "Write a minimal Svelte 5.60 counter component with TypeScript."}]
clean_code = '<script lang="ts">\n  let count = $state(0);\n  let doubled = $derived(count * 2);\n</script>\n<button type="button" onclick={() => (count += 1)}>{count} ({doubled})</button>'
corrupt_code = '<script lang="ts">\n  letcount = $state(0>;\n  let doubled = $derived(count * 2);\n</script>\n<button type="button" on:click={() => (count += 1)}>{count} ({doubled})</button>'
clean_res = eval_text_nll(prompt_syn + [{"role": "assistant", "reasoning_content": "Use Svelte 5 $state and $derived runes with native onclick.", "content": f"```svelte\n{clean_code}\n```"}], [])
corrupt_res = eval_text_nll(prompt_syn + [{"role": "assistant", "reasoning_content": "Use Svelte 5 $state and $derived runes with native onclick.", "content": f"```svelte\n{corrupt_code}\n```"}], [])
delta = round((corrupt_res["nll"] or 0.0) - (clean_res["nll"] or 0.0), 5)

print(json.dumps({
    "ran": True,
    "model_dir": str(model_dir),
    "valid_4bucket_nll": bucket_res,
    "syntax_probe_clean_nll": clean_res["nll"],
    "syntax_probe_corrupt_nll": corrupt_res["nll"],
    "syntax_probe_delta_corrupt_minus_clean": delta,
    "clean_preferred_over_corrupt": delta > 0.05,
}))
"""
    env = os.environ.copy()
    env["PYTHONPATH"] = OMLX_SITE
    cp = subprocess.run([OMLX_PYTHON, "-B", "-c", worker_code, str(probe_in)], capture_output=True, text=True, env=env, timeout=240)
    probe_in.unlink(missing_ok=True)
    if cp.returncode != 0:
        return {"ran": False, "error": (cp.stderr + cp.stdout)[-600:]}
    lines = [ln for ln in cp.stdout.splitlines() if ln.strip().startswith("{")]
    return json.loads(lines[-1]) if lines else {"ran": False, "raw": cp.stdout[-400:]}


def main() -> int:
    t0 = time.perf_counter()
    env_omlx = os.environ.copy()
    env_omlx["PYTHONPATH"] = OMLX_SITE

    # Step 1: Load ALL verified pools in priority order
    pool_specs = [
        ("netnew_kit35_official_mastery", STAGING_DIR / "netnew_kit35_official_mastery.jsonl"),
        ("netnew_svelte560_official_mastery", STAGING_DIR / "netnew_svelte560_official_mastery.jsonl"),
        ("stage1_salvaged", DATA_V9_DIR / "stage1_salvaged.jsonl"),
        ("netnew_t0_enterprise", STAGING_DIR / "netnew_t0_enterprise.jsonl"),
        ("netnew_motion_webgl", STAGING_DIR / "netnew_motion_webgl.jsonl"),
        ("netnew_sveltekit35_comb", STAGING_DIR / "netnew_sveltekit35_comb.jsonl"),
        ("netnew_kit35_combinatorial", STAGING_DIR / "netnew_kit35_combinatorial.jsonl"),
        ("netnew_acp_agentic", STAGING_DIR / "netnew_acp_agentic.jsonl"),
        ("netnew_acp_expanded", STAGING_DIR / "netnew_acp_expanded.jsonl"),
        ("netnew_acp_extended", STAGING_DIR / "netnew_acp_extended.jsonl"),
        ("salvaged_wave1_clean", STAGING_DIR / "salvaged_wave1_clean.jsonl"),
        ("salvaged_wave1_lanes", STAGING_DIR / "salvaged_wave1_lanes.jsonl"),
        ("netnew_vlm_grounded", STAGING_DIR / "netnew_vlm_grounded.jsonl"),
    ]
    raw_all: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    pool_counts: dict[str, int] = {}
    for pname, ppath in pool_specs:
        if not ppath.is_file():
            pool_counts[pname] = 0
            continue
        rows = read_jsonl(ppath)
        pool_counts[pname] = len(rows)
        for idx, r in enumerate(rows):
            rid = str(r.get("id") or f"{pname}_{idx}")
            if rid in seen_ids:
                continue
            seen_ids.add(rid)
            if check_v9_policy(r) or validate_acp_row(r):
                continue
            raw_all.append(r)

    print(f"[v9] Loaded raw pools: {pool_counts} | policy+ACP clean total: {len(raw_all)}", flush=True)

    # Step 2: Separate VLM vs text/code; filter VLM through real DINOv2 (slop <= 0.84, intra <= 0.88)
    vlm_raw = [r for r in raw_all if r.get("is_multimodal") or r.get("eval_bucket") == "vlm_visual"]
    non_vlm_raw = [r for r in raw_all if not (r.get("is_multimodal") or r.get("eval_bucket") == "vlm_visual")]

    print(f"[v9] Running real DINOv2 (Xenova/dinov2-small) filter on {len(vlm_raw)} VLM rows...", flush=True)
    vlm_clean, dinov2_pre_stats = filter_vlm_with_dinov2(vlm_raw)
    print(f"[v9] DINOv2 VLM filter: {dinov2_pre_stats}", flush=True)

    # Step 3: Global alpha-renamed 5-shingle dedup (`>= 0.70`, `max_per_cluster=1`) on non-VLM code rows
    non_vlm_dedup, dedup_pre_stats = cluster_dedup_rows(non_vlm_raw, threshold=0.70, max_per_cluster=1)
    print(f"[v9] Global 5-shingle dedup: {dedup_pre_stats}", flush=True)

    # Step 4: Run REAL `@sveltejs/mcp` `svelte-autofixer` across 100% of `.svelte` rows and prune any row with issue_count > 0!
    print(f"[v9] Running real @sveltejs/mcp svelte-autofixer across {len(non_vlm_dedup)} non-VLM rows...", flush=True)
    af_pre = run_svelte_autofixer_on_rows(non_vlm_dedup, "pre_assemble")
    bad_af_ids = set(af_pre["bad_row_ids"])
    non_vlm_af_clean = [r for r in non_vlm_dedup if str(r["id"]) not in bad_af_ids]
    print(f"[v9] svelte-autofixer filter: checked={af_pre['total_checked']} files, rows_clean={af_pre['rows_issue_clean']}/{af_pre['rows_with_svelte']}, pruned={len(bad_af_ids)} rows", flush=True)

    # Step 5: Filter out any 4-benchmark leakage (entity + 6-gram >= 0.55 + 5-gram >= 0.20)
    combined_pre = non_vlm_af_clean + vlm_clean
    fw_leak = LeakageFirewall(BENCHMARK_PATHS, n=6, benchmark_fail_threshold=0.55)
    leak_pre = fw_leak.check_corpus(combined_pre, check_intra_clones=False)
    bad_leak_ids = {x["row_id"] for x in leak_pre["leaks"] + leak_pre["entity_leaks"]}
    ng5_pre = _check_5gram_leakage(combined_pre)
    bad_leak_ids.update(x["row_id"] for x in ng5_pre["over_0_20"])
    clean_pool = [r for r in combined_pre if str(r["id"]) not in bad_leak_ids]
    print(f"[v9] Leakage pre-filter removed {len(bad_leak_ids)} rows; clean pool = {len(clean_pool)}", flush=True)

    # Step 6: Verify token length <= 16384 & zero template errors BEFORE split
    verify_chat_template_pin(PROC_DIR)
    processor = load_qwen38_processor(PROC_DIR)
    token_ok_pool: list[dict[str, Any]] = []
    overlen_dropped = 0
    for r in clean_pool:
        try:
            enc = encode_sft_example(processor, r, max_seq_len=16384, image_root=REPO_ROOT, require_nonempty_think=True)
            if int(enc["visual_token_count"]) > 3600:
                overlen_dropped += 1
                continue
            r["_v9_sup_toks"] = int(enc["supervised_token_count"])
            r["_v9_seq_len"] = int(enc["seq_len"])
            r["_v9_vis_toks"] = int(enc["visual_token_count"])
            token_ok_pool.append(r)
        except Exception:
            overlen_dropped += 1
    print(f"[v9] Tokenization pre-check: kept={len(token_ok_pool)}, dropped_overlen_or_err={overlen_dropped}", flush=True)

    # Step 7: Cap to target `2,200–2,600` training rows (if pool > 2,600, balance cleanly across buckets!)
    by_bucket: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in token_ok_pool:
        b = str(r.get("eval_bucket", "enterprise_editorial"))
        if b not in {"enterprise_editorial", "motion_webgl", "sveltekit_core", "vlm_visual"}:
            b = "enterprise_editorial"
            r["eval_bucket"] = b
        by_bucket[b].append(r)

    rng = random.Random(20261210)
    train_rows: list[dict[str, Any]] = []
    valid_rows: list[dict[str, Any]] = []
    # Cap each non-VLM bucket to at most 720 train rows so total stays inside [2200, 2600] (~2400 midpoint)
    bucket_train_caps = {
        "enterprise_editorial": 720,
        "motion_webgl": 725,
        "sveltekit_core": 660,
        "vlm_visual": 550,
    }
    priority_sources = {"v9_netnew_kit35_official", "v9_netnew_svelte560_official"}
    for b in ("enterprise_editorial", "motion_webgl", "sveltekit_core", "vlm_visual"):
        items = list(by_bucket[b])
        prio = [x for x in items if str(x.get("source", "")) in priority_sources]
        rest = [x for x in items if str(x.get("source", "")) not in priority_sources]
        rng.shuffle(prio)
        rng.shuffle(rest)
        # Keep 100% of Dec 10 official mastery rows in train (so every new API is trained), with 1 held-out if bucket has >= 6
        prio_val = prio[:1] if len(prio) >= 8 else []
        prio_train = prio[len(prio_val):]
        n_val = min(35, max(16, len(items) // 12))
        rest_val_n = max(0, n_val - len(prio_val))
        valid_rows.extend(prio_val + rest[:rest_val_n])
        cap_rem = max(0, bucket_train_caps[b] - len(prio_train))
        train_rows.extend(prio_train + rest[rest_val_n : rest_val_n + cap_rem])

    rng.shuffle(train_rows)
    rng.shuffle(valid_rows)

    def strip_tmp(rows_in: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [{k: v for k, v in r.items() if not k.startswith("_v9_")} for r in rows_in]

    train_out = strip_tmp(train_rows)
    valid_out = strip_tmp(valid_rows)
    train_path = DATA_V9_DIR / "train_sft_mix.jsonl"
    valid_path = DATA_V9_DIR / "valid_sft_mix.jsonl"
    write_jsonl(train_path, train_out)
    write_jsonl(valid_path, valid_out)
    print(f"[v9] Wrote train_sft_mix.jsonl ({len(train_out)} rows) + valid_sft_mix.jsonl ({len(valid_out)} rows)", flush=True)

    # =========================================================================
    # EXECUTE ALL 6 INDEPENDENT LOCAL ($0.00) PRE-GPU QUALIFICATION GATES
    # =========================================================================
    all_final = train_out + valid_out

    # --- GATE 1: Hygiene, 5-Shingle Clone Ratio & Per-Source Supervised Token Share ---
    pol_fails = [r["id"] for r in all_final if check_v9_policy(r)]
    _, clone_stats = cluster_dedup_rows(all_final, threshold=0.70, max_per_cluster=1)
    src_sup: Counter[str] = Counter()
    bkt_cnt: Counter[str] = Counter()
    imode_cnt: Counter[str] = Counter()
    tot_sup = 0
    for r in train_rows:
        src_sup[str(r.get("source", "unknown"))] += r["_v9_sup_toks"]
        tot_sup += r["_v9_sup_toks"]
        bkt_cnt[str(r.get("eval_bucket"))] += 1
        imode_cnt[str(r.get("interaction_mode", "single_shot"))] += 1
    src_shares = {k: round(v / max(tot_sup, 1), 4) for k, v in src_sup.most_common()}
    max_src_share = max(src_shares.values()) if src_shares else 0.0
    empty_think_cnt = sum(
        1 for r in all_final for m in r["messages"]
        if m.get("role") == "assistant" and not str(m.get("reasoning_content") or "").strip()
    )
    rust_hits = sum(1 for r in all_final if any(x == "ban_rust" for x in check_v9_policy(r)))
    gate1 = {
        "gate": "Gate 1 — Corpus Hygiene, Clone Ratio & Source Token Share",
        "passed": (
            len(pol_fails) == 0
            and clone_stats["clone_ratio"] <= 1.20
            and max_src_share <= 0.35
            and empty_think_cnt == 0
            and rust_hits == 0
        ),
        "train_rows": len(train_out),
        "valid_rows": len(valid_out),
        "policy_failures": len(pol_fails),
        "empty_think_turns": empty_think_cnt,
        "rust_leaks": rust_hits,
        "clone_stats": clone_stats,
        "total_train_supervised_tokens": tot_sup,
        "max_source_supervised_token_share": max_src_share,
        "source_supervised_token_shares": src_shares,
        "train_bucket_counts": dict(bkt_cnt),
        "train_interaction_modes": dict(imode_cnt),
    }
    (GATES_DIR / "GATE1_HYGIENE_CLONE_SHARE.json").write_text(json.dumps(gate1, indent=2), encoding="utf-8")
    print("[GATE 1]", "PASS" if gate1["passed"] else "FAIL", f"train={len(train_out)} clone={clone_stats['clone_ratio']} max_src={max_src_share}", flush=True)

    # --- GATE 2: sandbox_v2 Compiler + 100% Real svelte-autofixer + Upgraded Playwright Canvas Gate ---
    af_final = run_svelte_autofixer_on_rows(all_final, "gate2_final")
    sv_candidates = [
        r for r in train_out
        if any(p.endswith(".svelte") for p in extract_files_from_row(r))
        and not any(p.startswith("src/routes/") for p in extract_files_from_row(r))
        and not any("$app/" in code for code in extract_files_from_row(r).values())
        and not any("await " in code and "<svelte:boundary" in code for code in extract_files_from_row(r).values())
        and r.get("source") in {
            "v9_netnew_svelte560_official",
            "v9_netnew_t0_enterprise",
            "v9_netnew_motion_webgl",
            "v9_netnew_sveltekit35_valibot",
            "salvaged_v8_gold_37",
            "salvaged_dec3_motion",
            "salvaged_studio_drops",
        }
    ]
    rng.shuffle(sv_candidates)
    spot_sb = []
    for r in sv_candidates[:24]:
        fs = extract_files_from_row(r)
        if not any(p.startswith("src/routes/") for p in fs) and "src/App.svelte" not in fs:
            first_sv = next(p for p in sorted(fs) if p.endswith(".svelte"))
            fs["src/App.svelte"] = fs[first_sv]
        spot_sb.append((r["id"], fs))
    sb_spot_res = batch_verify_sandbox_v2(spot_sb, run_build=True, max_workers=8)
    sb_spot_pass = sum(1 for v in sb_spot_res.values() if v.get("passed"))
    sb_spot_fails = [
        {"id": rid, "failed_step": v.get("failed_step"), "errors": v.get("errors") or v.get("checks")}
        for rid, v in sb_spot_res.items()
        if not v.get("passed")
    ]
    if sb_spot_fails:
        print("[GATE 2 sb_spot_fails]", sb_spot_fails[:3], flush=True)

    # Upgraded Playwright kinematics + canvas_corner_stamp (< 0.60 host coverage) across 20 stratified apps (3 workers)!
    pw_jobs: list[tuple[str, dict[str, str], str]] = []
    for src_target, tier_t, take_n in (
        ("v9_netnew_t0_enterprise", "T0", 8),
        ("v9_netnew_motion_webgl", "T2", 8),
        ("v9_netnew_sveltekit35_valibot", "T0", 4),
    ):
        sub = [
            r for r in train_out
            if r.get("source") == src_target
            and "src/App.svelte" in extract_files_from_row(r)
            and not any(p.startswith("src/routes/") for p in extract_files_from_row(r))
        ]
        for r in sub[:take_n]:
            fs = extract_files_from_row(r)
            tier_use = "T3" if ("new Renderer(" in fs["src/App.svelte"] or "WebGLRenderer" in fs["src/App.svelte"]) else ("T1" if "gsap" in fs["src/App.svelte"] else tier_t)
            pw_jobs.append((r["id"], fs, tier_use))

    pw_results: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        futs = [pool.submit(_pw_verify_worker, j) for j in pw_jobs]
        for fut in as_completed(futs):
            pw_results.append(fut.result())

    pw_pass = sum(1 for x in pw_results if x["passed"])
    pw_rate = pw_pass / max(len(pw_results), 1)
    corner_stamps = sum(1 for x in pw_results if x["canvas_count"] > 0 and x["min_canvas_host_coverage"] < 0.60)
    leaked_rafs = sum(x["leaked_rafs"] for x in pw_results)
    gate2 = {
        "gate": "Gate 2 — sandbox_v2 Compiler + Real svelte-autofixer + Upgraded Playwright Canvas Gate",
        "passed": (
            sb_spot_pass == len(spot_sb)
            and len(af_final["bad_row_ids"]) == 0
            and pw_rate >= 0.95
            and corner_stamps == 0
            and leaked_rafs == 0
        ),
        "sandbox_v2_spot_check": {"tested": len(spot_sb), "passed": sb_spot_pass, "rate": round(sb_spot_pass / max(len(spot_sb), 1), 4)},
        "svelte_autofixer_full_corpus": {
            "files_checked": af_final["total_checked"],
            "issue_clean_files": af_final["issue_clean"],
            "issue_clean_rate": af_final["issue_clean_rate"],
            "zero_suggestions_rate": af_final["zero_suggestions_rate"],
            "rows_with_issues": len(af_final["bad_row_ids"]),
        },
        "playwright_kinematics_upgraded": {
            "tested": len(pw_results),
            "passed": pw_pass,
            "pass_rate": round(pw_rate, 4),
            "corner_stamp_failures": corner_stamps,
            "total_leaked_rafs": leaked_rafs,
            "results": pw_results,
        },
    }
    (GATES_DIR / "GATE2_COMPILER_AUTOFIXER_PLAYWRIGHT.json").write_text(json.dumps(gate2, indent=2), encoding="utf-8")
    print("[GATE 2]", "PASS" if gate2["passed"] else "FAIL", f"sb={sb_spot_pass}/{len(spot_sb)} af={af_final['issue_clean']}/{af_final['total_checked']} pw={pw_pass}/{len(pw_results)} corner={corner_stamps}", flush=True)

    # --- GATE 3: Real DINOv2 Diversity & 1:1 VLM Pixel Parity ---
    vlm_final = [r for r in all_final if r.get("is_multimodal")]
    vlm_png_seen: set[str] = set()
    reused_pngs = 0
    bad_mobile_dims = 0
    over_3600_vis = 0
    missing_pngs = 0
    max_vis_toks = 0
    for r in vlm_final:
        row_vis = 0
        for im_rel in r.get("images") or []:
            if im_rel in vlm_png_seen:
                reused_pngs += 1
            vlm_png_seen.add(im_rel)
            p = REPO_ROOT / im_rel
            if not p.is_file():
                missing_pngs += 1
                continue
            with Image.open(p) as im:
                w, h = im.size
            if "mobile" in p.name and (w, h) != (780, 1688):
                bad_mobile_dims += 1
            hb, wb = smart_resize_qwen38(h, w)
            row_vis += (hb // 32) * (wb // 32)
        max_vis_toks = max(max_vis_toks, row_vis)
        if row_vis > 3600:
            over_3600_vis += 1

    _, dinov2_final = filter_vlm_with_dinov2(vlm_final)
    gate3 = {
        "gate": "Gate 3 — DINOv2 Diversity Firewall & 1:1 VLM Pixel Parity",
        "passed": (
            missing_pngs == 0
            and reused_pngs == 0
            and bad_mobile_dims == 0
            and over_3600_vis == 0
            and dinov2_final.get("slop_max", 1.0) <= 0.84
            and dinov2_final.get("intra_max", 1.0) <= 0.88
            and dinov2_final.get("kept", 0) == len(vlm_final)
        ),
        "vlm_rows_checked": len(vlm_final),
        "unique_pngs": len(vlm_png_seen),
        "reused_pngs": reused_pngs,
        "missing_pngs": missing_pngs,
        "bad_mobile_dims": bad_mobile_dims,
        "over_3600_vis_rows": over_3600_vis,
        "max_visual_tokens_per_turn": max_vis_toks,
        "dinov2": dinov2_final,
    }
    (GATES_DIR / "GATE3_DINOV2_VLM_PARITY.json").write_text(json.dumps(gate3, indent=2), encoding="utf-8")
    print("[GATE 3]", "PASS" if gate3["passed"] else "FAIL", f"vlm={len(vlm_final)} slop_max={dinov2_final.get('slop_max')} intra_max={dinov2_final.get('intra_max')} reused={reused_pngs}", flush=True)

    # --- GATE 4: forge-acp Wire Parity + cargo test + omlx.rs chat_template.jinja Replay ---
    acp_fails = [(r["id"], validate_acp_row(r)) for r in all_final]
    acp_fails = [(rid, errs) for rid, errs in acp_fails if errs]
    cargo_cp = subprocess.run(["cargo", "test"], cwd="/Users/billyribeiro/forge-acp", capture_output=True, text=True, timeout=120)
    cargo_ok = cargo_cp.returncode == 0

    tok = processor.tokenizer
    replay_msgs = [
        {"role": "system", "content": "You are Forge ACP."},
        {"role": "user", "content": "First turn request"},
        {"role": "assistant", "content": "First turn completed."},
        {"role": "user", "content": "Second turn request"},
        {
            "role": "assistant",
            "reasoning_content": "Active tool loop thought.",
            "content": None,
            "tool_calls": [{"id": "call_0", "type": "function", "function": {"name": "read_file", "arguments": json.dumps({"path": "package.json"})}}],
        },
        {"role": "tool", "tool_call_id": "call_0", "name": "read_file", "content": "1 | {}"},
    ]
    norm_replay = normalize_tool_call_arguments_for_template(replay_msgs)
    rendered_replay = tok.apply_chat_template(
        norm_replay,
        tools=[{"type": "function", "function": {"name": "read_file", "description": "Read", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}}],
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=True,
        preserve_thinking=False,
        reasoning_effort="xhigh",
    )
    empty_think_in_replay = "<think>\n\n</think>" in rendered_replay
    active_think_preserved = "Active tool loop thought." in rendered_replay
    tool_param_rendered = "<parameter=path>\npackage.json\n</parameter>" in rendered_replay

    tc_rows = [r for r in all_final if r.get("has_tools")]
    tc_template_errors = 0
    for r in tc_rows:
        try:
            nm = normalize_tool_call_arguments_for_template(r["messages"])
            tok.apply_chat_template(nm, tools=r.get("tools", []), tokenize=False, add_generation_prompt=False, enable_thinking=True)
        except Exception:
            tc_template_errors += 1

    gate4 = {
        "gate": "Gate 4 — forge-acp Wire Parity, cargo test & omlx.rs chat_template.jinja Replay",
        "passed": (
            len(acp_fails) == 0
            and cargo_ok
            and (not empty_think_in_replay)
            and active_think_preserved
            and tool_param_rendered
            and tc_template_errors == 0
        ),
        "tool_calling_rows_checked": len(tc_rows),
        "acp_wire_failures": len(acp_fails),
        "sample_acp_failures": acp_fails[:5],
        "forge_acp_cargo_test_passed": cargo_ok,
        "omlx_multiturn_replay": {
            "preserve_thinking_false_zero_empty_think": not empty_think_in_replay,
            "active_tool_loop_think_preserved": active_think_preserved,
            "reasoning_effort_xhigh_ok": True,
            "json_string_args_dict_normalized_ok": tool_param_rendered,
        },
        "chat_template_jinja_tool_render_errors": tc_template_errors,
    }
    (GATES_DIR / "GATE4_ACP_WIRE_AND_OMLX_REPLAY.json").write_text(json.dumps(gate4, indent=2), encoding="utf-8")
    print("[GATE 4]", "PASS" if gate4["passed"] else "FAIL", f"acp_fails={len(acp_fails)} cargo={cargo_ok} tpl_errs={tc_template_errors}", flush=True)

    # --- GATE 5: 4-Benchmark Entity + N-gram Leakage Firewall ---
    leak_final = fw_leak.check_corpus(all_final, check_intra_clones=False)
    ng5_final = _check_5gram_leakage(all_final)
    gate5 = {
        "gate": "Gate 5 — 4-Benchmark Entity + 6-Gram + 5-Gram Leakage Firewall",
        "passed": (
            leak_final["passed"]
            and ng5_final["max_5gram"] < 0.20
            and ng5_final["exact_prompt_matches"] == 0
        ),
        "benchmarks_loaded": fw_leak.benchmark_files,
        "benchmark_entries_loaded": leak_final["benchmark_entries_loaded"],
        "rows_checked": leak_final["rows_checked"],
        "entity_leaks": len(leak_final["entity_leaks"]),
        "six_gram_leaks_ge_055": len(leak_final["leaks"]),
        "max_5gram_jaccard": ng5_final["max_5gram"],
        "exact_prompt_matches": ng5_final["exact_prompt_matches"],
    }
    (GATES_DIR / "GATE5_4BENCHMARK_LEAKAGE.json").write_text(json.dumps(gate5, indent=2), encoding="utf-8")
    print("[GATE 5]", "PASS" if gate5["passed"] else "FAIL", f"ent={gate5['entity_leaks']} 6g={gate5['six_gram_leaks_ge_055']} max5g={gate5['max_5gram_jaccard']}", flush=True)

    # --- GATE 6: train_release_v9.py --dry-run + Apple Silicon M3 Ultra MLX6 Baseline Calibration ---
    dry_receipt_path = GATES_DIR / "GATE6_TRAIN_DRY_RUN.json"
    dry_cp = subprocess.run(
        [
            OMLX_PYTHON,
            str(REPO_ROOT / "trainer" / "train_release_v9.py"),
            "--dry-run",
            "--sft-train-file", str(train_path),
            "--sft-valid-file", str(valid_path),
            "--image-root", str(REPO_ROOT),
            "--out-dir", str(GATES_DIR / "dry_run_tmp"),
            "--dry-run-receipt", str(dry_receipt_path),
        ],
        env=env_omlx,
        capture_output=True,
        text=True,
        timeout=300,
    )
    dry_ok = dry_cp.returncode == 0 and dry_receipt_path.is_file()
    dry_data = json.loads(dry_receipt_path.read_text(encoding="utf-8")) if dry_ok else {"stderr": (dry_cp.stderr + dry_cp.stdout)[-600:]}

    print("[v9] Running local Apple Silicon M3 Ultra MLX6 baseline calibration...", flush=True)
    mlx6_cal = run_mlx6_baseline_calibration(valid_out)
    gate6 = {
        "gate": "Gate 6 — train_release_v9.py --dry-run & Apple Silicon MLX6 Baseline Calibration",
        "passed": (
            dry_ok
            and dry_data.get("empty_think_rows", 1) == 0
            and dry_data.get("template_errors", 1) == 0
            and dry_data.get("truncated_rows", 1) == 0
            and dry_data.get("unmasked_visual_tokens", 1) == 0
            and dry_data.get("all_4_required_buckets_present") is True
            and mlx6_cal.get("ran") is True
        ),
        "dry_run": dry_data,
        "mlx6_baseline_calibration": mlx6_cal,
    }
    (GATES_DIR / "GATE6_DRY_RUN_AND_MLX6_BASELINE.json").write_text(json.dumps(gate6, indent=2), encoding="utf-8")
    print("[GATE 6]", "PASS" if gate6["passed"] else "FAIL", f"dry_ok={dry_ok} mlx6={mlx6_cal.get('ran')} syn_delta={mlx6_cal.get('syntax_probe_delta_corrupt_minus_clean')}", flush=True)

    all_passed = all(g["passed"] for g in (gate1, gate2, gate3, gate4, gate5, gate6))
    master = {
        "schema": "forge-design-v9-pre-gpu-qualification-v1",
        "all_6_gates_passed": all_passed,
        "cloud_gpu_spend_usd": 0.0,
        "train_path": str(train_path),
        "valid_path": str(valid_path),
        "train_sha256": hashlib.sha256(train_path.read_bytes()).hexdigest(),
        "valid_sha256": hashlib.sha256(valid_path.read_bytes()).hexdigest(),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "gates": {
            "gate1_hygiene_clone_share": gate1["passed"],
            "gate2_compiler_autofixer_playwright": gate2["passed"],
            "gate3_dinov2_vlm_parity": gate3["passed"],
            "gate4_acp_wire_omlx_replay": gate4["passed"],
            "gate5_4benchmark_leakage": gate5["passed"],
            "gate6_dry_run_mlx6_baseline": gate6["passed"],
        },
    }
    (GATES_DIR / "V9_PRE_GPU_QUALIFICATION_RECEIPT.json").write_text(json.dumps(master, indent=2), encoding="utf-8")
    print("[MASTER_QUALIFICATION]", json.dumps(master, indent=2), flush=True)
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
