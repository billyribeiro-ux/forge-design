#!/usr/bin/env python3
"""Harvest Round-2 On-Policy RLVR Pairs directly from `v9_rlvr_ep1_00` (5/10 canary checkpoint).

Samples `v9_rlvr_ep1_00` on targeted zero-leakage prompts across the 4 remaining failure
archetypes (OGL WebGL2, RAF SVG/Canvas, T1 Editorial, Lightweight-Charts v5), verifies every
rollout live via `verify_candidate`, and merges fresh Round-2 on-policy failure pairs with
non-overlapping Round-1 pairs (capped at 64 total, 0 empty <think>, 0 leakage, tight ratios)
into `/Users/billyribeiro/forge-design-27b/data/release_v9/train_rlvr_pairs_r2.jsonl`.
"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import time
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path("/Users/billyribeiro/forge-design-27b")
STAGING_DIR = REPO_ROOT / "data" / "release_v9" / "staging"
R1_PATH = REPO_ROOT / "data" / "release_v9" / "train_rlvr_pairs.jsonl"
OUT_PATH = REPO_ROOT / "data" / "release_v9" / "train_rlvr_pairs_r2.jsonl"
RECEIPT_PATH = REPO_ROOT / "exports" / "release_v9_run" / "V9_RLVR_PAIRS_R2_RECEIPT.json"
PROC_DIR = Path("/Users/billyribeiro/.cache/huggingface/hub/models--Qwen--Qwen3.8-27B/snapshots/37561816e66b5b9153b1b64c10968c18c1e6f4a0")
BENCHMARK_PATHS = [
    REPO_ROOT / "evals" / "canary_10.jsonl",
    REPO_ROOT / "evals" / "arena_briefs_20.jsonl",
    REPO_ROOT / "evals" / "arena_enterprise_20.jsonl",
]

for _p in (str(REPO_ROOT / "pipeline" / "v9"), str(REPO_ROOT / "evals"), str(REPO_ROOT / "verifiers"), str(REPO_ROOT / "trainer")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from common import read_jsonl, write_jsonl  # noqa: E402
from design_promotion_gate_v2 import load_sakae_policy_lock, scan_outputs_against_sakae_lock  # noqa: E402
from harvest_onpolicy_rlvr_pairs import infer_world  # noqa: E402
from leakage_firewall import LeakageFirewall  # noqa: E402
from run_promotion_suite import extract_files  # noqa: E402
from train_release_v9 import encode_dpo_branch_v9  # noqa: E402
from visual_kinematics_verifier import verify_candidate  # noqa: E402
from vlm_trajectory_format import load_qwen38_processor, verify_chat_template_pin  # noqa: E402


def call_omlx_r2(prompt_msgs: list[dict[str, Any]], temperature: float = 0.65) -> tuple[str, str, str]:
    payload = {
        "model": "v9_rlvr_ep1_00",
        "messages": prompt_msgs,
        "max_tokens": 4096,
        "temperature": temperature,
        "top_p": 0.95,
        "min_p": 0.0,
    }
    req = urllib.request.Request(
        "http://127.0.0.1:18099/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=240) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    choice = data["choices"][0]
    msg = choice["message"]
    return str(msg.get("reasoning_content") or msg.get("reasoning") or "").strip(), str(msg.get("content") or ""), str(choice.get("finish_reason") or "")


def main() -> int:
    t0 = time.perf_counter()
    verify_chat_template_pin(PROC_DIR)
    proc = load_qwen38_processor(PROC_DIR)
    sakae_lock = load_sakae_policy_lock()

    # Target the 4 remaining failure archetypes (OGL WebGL2, RAF SVG/Canvas, T1 Editorial, LWC v5)
    target_rows: list[dict[str, Any]] = []
    for fn in ("pack_ogl_strict_ts7.jsonl", "pack_raf_editorial_ts7.jsonl", "pack_lwc_ts7.jsonl", "rest_em_onpolicy_pass.jsonl"):
        for r in read_jsonl(STAGING_DIR / fn):
            rid = str(r["id"])
            if any(k in rid for k in ("ogl", "raf", "lwc", "lc_", "t1_", "ceram", "pottery", "herbarium", "spillway", "pendulum", "synth", "tide", "lissajous", "interferometer")):
                target_rows.append(r)

    target_rows = target_rows[:30]
    print(f"[RLVR-R2] Sampling v9_rlvr_ep1_00 on {len(target_rows)} targeted zero-leakage prompts...", flush=True)

    r2_pairs: list[dict[str, Any]] = []
    reason_hist: Counter[str] = Counter()
    r2_pass = 0
    for idx, row in enumerate(target_rows, 1):
        rid = str(row["id"])
        tier = str(row.get("motion_tier", "T2"))
        world = infer_world(row)
        msgs = row["messages"]
        prompt_msgs = [m for m in msgs if m.get("role") in ("system", "user")]
        chosen_msgs = [m for m in msgs if m.get("role") == "assistant"]
        if len(chosen_msgs) != 1 or not str(chosen_msgs[0].get("reasoning_content") or "").strip():
            continue

        try:
            rc, content, finish = call_omlx_r2(prompt_msgs, temperature=0.65)
        except Exception as exc:
            print(f"[{idx:02d}/{len(target_rows)}] {rid} ERR={exc}", flush=True)
            continue
        if finish != "stop" or not rc or not content.strip():
            continue

        files = extract_files(content)
        sakae_hits = scan_outputs_against_sakae_lock([content], sakae_lock)
        if "src/App.svelte" not in files:
            ok = False
            reasons = ["missing_src_app_svelte"]
        else:
            with tempfile.TemporaryDirectory(prefix=f"rlvr2_{rid}_") as td:
                vr = verify_candidate(files, aesthetic_world=world, motion_tier=tier, save_artifacts_dir=td)
            ok = bool(vr.get("passed")) and not sakae_hits
            reasons = list(vr.get("failure_reasons") or []) + sakae_hits

        if ok:
            r2_pass += 1
            print(f"[{idx:02d}/{len(target_rows)}] {rid} ({tier}) -> R2_PASS ({r2_pass} passes)", flush=True)
            continue

        rej_msgs = [{"role": "assistant", "reasoning_content": rc, "content": content.strip()}]
        try:
            c_enc = encode_dpo_branch_v9(proc, prompt_msgs, chosen_msgs, 12288, mode="think", row_id=f"{rid}:c")
            r_enc = encode_dpo_branch_v9(proc, prompt_msgs, rej_msgs, 12288, mode="think", row_id=f"{rid}:r")
        except Exception:
            continue
        c_sup = int(c_enc["supervised_token_count"])
        r_sup = int(r_enc["supervised_token_count"])
        ratio = r_sup / max(c_sup, 1)
        if not (0.60 <= ratio <= 1.65):
            continue

        for r_str in reasons:
            reason_hist[r_str.split(":")[0]] += 1
        r2_pairs.append({
            "id": f"v9_rlvr2_{rid}",
            "source": "v9_onpolicy_rlvr_r2",
            "eval_bucket": str(row.get("eval_bucket", "motion_webgl")),
            "motion_tier": tier,
            "aesthetic_world": world,
            "mode": "think",
            "tools": [],
            "prompt_messages": prompt_msgs,
            "chosen_messages": chosen_msgs,
            "rejected_messages": rej_msgs,
            "rejected_failure_reasons": reasons[:6],
            "chosen_sup_tokens": c_sup,
            "rejected_sup_tokens": r_sup,
            "length_ratio": round(ratio, 3),
        })
        print(f"[{idx:02d}/{len(target_rows)}] {rid} ({tier}) -> R2_PAIR #{len(r2_pairs):02d} ratio={ratio:.2f} rej={reasons[:3]}", flush=True)

    # Merge fresh Round-2 on-policy pairs with non-overlapping Round-1 pairs up to 64 total
    r2_base_ids = {p["id"].replace("v9_rlvr2_", "") for p in r2_pairs}
    r1_pairs = read_jsonl(R1_PATH)
    merged = list(r2_pairs)
    for p in r1_pairs:
        base_id = p["id"].replace("v9_rlvr_", "")
        if base_id not in r2_base_ids:
            merged.append(p)
        if len(merged) >= 64:
            break

    fw = LeakageFirewall(BENCHMARK_PATHS, n=6, benchmark_fail_threshold=0.55)
    leak = fw.check_corpus([{"id": p["id"], "messages": p["prompt_messages"] + p["chosen_messages"]} for p in merged], check_intra_clones=False)
    assert len(leak["leaks"]) == 0 and len(leak["entity_leaks"]) == 0, f"Leakage: {leak}"

    write_jsonl(OUT_PATH, merged)
    sha = hashlib.sha256(OUT_PATH.read_bytes()).hexdigest()
    receipt = {
        "schema": "forge-design-v9-rlvr-pairs-r2-v1",
        "pairs_path": str(OUT_PATH),
        "pairs_sha256": sha,
        "r2_prompts_tested": len(target_rows),
        "r2_onpolicy_pass_rate": round(r2_pass / max(len(target_rows), 1), 3),
        "r2_fresh_pairs": len(r2_pairs),
        "r1_carried_pairs": len(merged) - len(r2_pairs),
        "total_merged_pairs": len(merged),
        "r2_rejected_histogram": dict(reason_hist.most_common(15)),
        "leakage_clean": True,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    RECEIPT_PATH.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print("\n[V9_RLVR_R2_HARVEST_DONE]", json.dumps(receipt, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
