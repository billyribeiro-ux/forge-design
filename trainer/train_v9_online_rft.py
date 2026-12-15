#!/usr/bin/env python3
"""Online Compiler-in-the-Loop Positive-Only Verified RFT Trainer for Forge-Design-27B v9.

Zero negative gradients (strictly positive-only reinforcement on 100%-verified on-policy
rollouts) + exact per-token KL tether to frozen `sft_ref` + interleaved VLM/SK3.5/ACP replay
anchors + real Linux `sandbox_v2` `svelte-check --tsgo` & `vp lint --deny-warnings src`
verification inside every training step.

Never pushes down failed-rollout tokens (eliminates the offline DPO syntax-corruption mode).
"""
from __future__ import annotations

import argparse
import concurrent.futures
import gc
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import Any

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
sys.dont_write_bytecode = True

TRAINER_DIR = Path(__file__).resolve().parent
REPO_ROOT = TRAINER_DIR.parent
OMLX_SITE = "/Applications/oMLX.app/Contents/Resources/Python/framework-mlx-base/lib/python3.11/site-packages"
for _p in (str(TRAINER_DIR), str(REPO_ROOT / "evals"), str(REPO_ROOT / "verifiers"), OMLX_SITE):
    if _p not in sys.path and Path(_p).exists():
        sys.path.insert(0, _p)

import design_hygiene_gate  # noqa: E402
if not design_hygiene_gate.WORLDS_PATH.exists():
    design_hygiene_gate.WORLDS_PATH = REPO_ROOT / "config" / "aesthetic_worlds_30.json"
from design_hygiene_gate import audit_files  # noqa: E402
from design_promotion_gate_v2 import load_sakae_policy_lock, scan_outputs_against_sakae_lock  # noqa: E402
from leakage_firewall import jaccard, word_ngrams  # noqa: E402
from run_promotion_suite import SYSTEM_PROMPT, extract_files  # noqa: E402
from train_release_v7 import (  # noqa: E402
    BASE_REVISION,
    EXPECTED_VISION_TENSORS,
    MODEL_ID,
    atomic_write_json,
    snapshot_vision_digest,
)
from train_release_v8 import (  # noqa: E402
    _build_fwd_kwargs_v8,
    chunked_seq_nll_backward,
)
from train_release_v9 import (  # noqa: E402
    _eval_sft_buckets_v9,
    build_bucket_audit_fields,
)
from train_v9_rlvr import freeze_dropout_eval  # noqa: E402
from vlm_trajectory_format import (  # noqa: E402
    EXPECTED_TEMPLATE_SHA256,
    encode_sft_example,
)

BENCHMARK_FILES = [
    REPO_ROOT / "evals" / "canary_10.jsonl",
    REPO_ROOT / "evals" / "arena_briefs_20.jsonl",
    REPO_ROOT / "evals" / "arena_enterprise_20.jsonl",
    REPO_ROOT / "evals" / "motion_filmstrip_bench_20.jsonl",
]


def parse_think_and_content(text: str) -> tuple[str, str]:
    s = text.strip()
    if "</think>" in s:
        pre, post = s.split("</think>", 1)
        if "<think>" in pre:
            pre = pre.split("<think>", 1)[1]
        return pre.strip(), post.strip()
    return "", s


def static_motion_and_teardown_check(code: str, tier: str) -> list[str]:
    reasons: list[str] = []
    if "requestAnimationFrame" in code and "cancelAnimationFrame" not in code:
        reasons.append("missing_cancelAnimationFrame")
    if "gsap.context" in code and ".revert(" not in code:
        reasons.append("missing_gsap_context_revert")
    is_webgl = any(k in code for k in ("from 'ogl'", 'from "ogl"', "from 'three'", 'from "three"'))
    if is_webgl or "<canvas" in code:
        if is_webgl and "setSize(" not in code:
            reasons.append("missing_webgl_setSize")
        has_full_sizing = any(
            tok in code for tok in ("100%", "inset: 0", "inset:0", "100vw", "100vh", "100svh", "100dvh")
        )
        if not has_full_sizing:
            reasons.append("missing_canvas_full_container_sizing")
    if tier in ("T1", "T2", "T3"):
        has_motion = any(
            tok in code
            for tok in (
                "requestAnimationFrame",
                "repeat: -1",
                "repeat:-1",
                "gsap.ticker",
                "onpointermove",
                "pointermove",
                "addEventListener('pointer",
                'addEventListener("pointer',
                "@keyframes",
            )
        )
        if not has_motion:
            reasons.append(f"missing_continuous_motion_{tier.lower()}")
    return reasons


def verify_rollout_compiler(
    *,
    raw_text: str,
    tier: str,
    sandbox_dir: Path,
    sakae_lock: dict[str, Any],
) -> dict[str, Any]:
    rc_txt, content = parse_think_and_content(raw_text)
    res: dict[str, Any] = {
        "passed": False,
        "tsgo_ok": False,
        "oxlint_ok": False,
        "reasoning_content": rc_txt,
        "content": content,
        "reasons": [],
    }
    if len(rc_txt) < 50:
        res["reasons"].append(f"short_or_empty_think:{len(rc_txt)}")
        return res
    sakae_hits = scan_outputs_against_sakae_lock([content], sakae_lock)
    if sakae_hits:
        res["reasons"].extend(sakae_hits)
        return res
    files = extract_files(content)
    if "src/App.svelte" not in files or len(files) != 1:
        res["reasons"].append("missing_or_multi_src_app_svelte")
        return res
    code = files["src/App.svelte"]

    hygiene = audit_files(files, motion_tier=tier)
    if not hygiene.get("passed"):
        res["reasons"].append(f"hygiene_violations:{len(hygiene.get('violations') or [])}")
        return res

    static_guard_errs = static_motion_and_teardown_check(code, tier)
    if static_guard_errs:
        res["reasons"].extend(static_guard_errs)
        return res

    with tempfile.TemporaryDirectory(prefix="rft_v9_") as td:
        tdp = Path(td)
        for item in ("package.json", "tsconfig.json", "vite.config.ts", "index.html"):
            shutil.copy2(sandbox_dir / item, tdp / item)
        os.symlink(sandbox_dir / "node_modules", tdp / "node_modules")
        if (sandbox_dir / "public").exists():
            os.symlink(sandbox_dir / "public", tdp / "public")
        shutil.copytree(sandbox_dir / "src", tdp / "src")
        (tdp / "src" / "App.svelte").write_text(code, encoding="utf-8")

        bin_dir = tdp / "node_modules" / ".bin"
        env = os.environ.copy()
        env["CI"] = "true"
        env["PATH"] = f"/usr/local/bin:{env.get('PATH', '/usr/bin:/bin')}"
        try:
            sc = subprocess.run(
                [str(bin_dir / "svelte-check"), "--tsconfig", "./tsconfig.json", "--tsgo", "--threshold", "warning"],
                cwd=str(tdp),
                env=env,
                capture_output=True,
                text=True,
                timeout=60,
            )
            res["tsgo_ok"] = sc.returncode == 0
            if sc.returncode != 0:
                res["reasons"].append("static_svelte_check_failed")
                res["tsgo_stderr"] = (sc.stderr + sc.stdout)[-400:]
        except subprocess.TimeoutExpired:
            res["reasons"].append("static_svelte_check_timeout")

        try:
            ol = subprocess.run(
                [str(bin_dir / "vp"), "lint", "--deny-warnings", "src"],
                cwd=str(tdp),
                env=env,
                capture_output=True,
                text=True,
                timeout=60,
            )
            res["oxlint_ok"] = ol.returncode == 0
            if ol.returncode != 0:
                res["reasons"].append("static_oxlint_failed")
                res["oxlint_stderr"] = (ol.stderr + ol.stdout)[-400:]
        except subprocess.TimeoutExpired:
            res["reasons"].append("static_oxlint_timeout")

    res["passed"] = res["tsgo_ok"] and res["oxlint_ok"] and len(res["reasons"]) == 0
    return res


def check_prompt_pool_leakage(prompts: list[dict[str, Any]]) -> dict[str, Any]:
    bench_texts: list[tuple[str, str]] = []
    for bp in BENCHMARK_FILES:
        if bp.exists():
            for line in bp.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                r = json.loads(line)
                txt = str(r.get("prompt") or r.get("brief") or "")
                bench_texts.append((f"{bp.name}:{r.get('id')}", txt))

    max_j5 = 0.0
    hits: list[dict[str, Any]] = []
    for p in prompts:
        pt = str(p["prompt"])
        g5 = word_ngrams(pt, 5)
        for bid, bt in bench_texts:
            j5 = jaccard(g5, word_ngrams(bt, 5))
            if j5 > max_j5:
                max_j5 = j5
            if j5 >= 0.65:
                hits.append({"prompt_id": p["id"], "bench_id": bid, "jaccard": round(j5, 4)})
    return {
        "prompt_count": len(prompts),
        "benchmarks_checked": len(bench_texts),
        "max_5gram_jaccard": round(max_j5, 4),
        "leakage_hits": hits,
        "passed": len(hits) == 0,
    }


def save_single_adapter_clean(model: Any, adapter_name: str, out_dir: Path) -> None:
    """Save ONLY `adapter_name` directly at `out_dir/adapter_model.safetensors` + `adapter_config.json`."""
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="save_adp_") as td:
        model.save_pretrained(td, selected_adapters=[adapter_name])
        sub = Path(td) / adapter_name
        src_dir = sub if sub.is_dir() else Path(td)
        for fn in ("adapter_config.json", "adapter_model.safetensors", "README.md"):
            fp = src_dir / fn
            if fp.exists():
                shutil.copy2(fp, out_dir / fn)


def compute_ref_token_logps(model: Any, fwd_kwargs: dict[str, Any], labels: Any, chunk_size: int = 256) -> Any:
    """Compute per-token log-probabilities under frozen `sft_ref` with chunked lm_head."""
    import torch
    import torch.nn.functional as F

    backbone = model.base_model.model.model
    lm_head = model.base_model.model.lm_head
    with torch.no_grad():
        out = backbone(**{**fwd_kwargs, "use_cache": False, "return_dict": True})
        h = out.last_hidden_state[0, :-1, :]  # [T-1, D]
        tgt = labels[0, 1:]  # [T-1]
        mask = tgt != -100
        idx = torch.nonzero(mask, as_tuple=False).squeeze(-1)
        ref_lps = torch.empty(idx.numel(), device=h.device, dtype=torch.float32)
        for start in range(0, idx.numel(), chunk_size):
            sl = idx[start : start + chunk_size]
            logits = lm_head(h[sl]).float()
            lps = F.log_softmax(logits, dim=-1)
            ref_lps[start : start + sl.numel()] = lps.gather(-1, tgt[sl].unsqueeze(-1)).squeeze(-1)
            del logits, lps
        del out, h
    return ref_lps


def chunked_positive_rft_kl_backward(
    model: Any,
    fwd_kwargs: dict[str, Any],
    labels: Any,
    ref_lps: Any,
    *,
    beta_kl: float,
    weight: float,
    chunk_size: int = 256,
) -> tuple[float, float, int]:
    """Positive-only verified RFT + non-negative Schulman k3 KL tether backward.

    loss = weight * ( -pol_lp.mean() + beta_kl * k3_kl.mean() )
    where k3_kl = exp(ref_lp - pol_lp) - (ref_lp - pol_lp) - 1 >= 0.
    Computes lm_head chunk-by-chunk to keep peak VRAM low.
    """
    import torch
    import torch.nn.functional as F

    backbone = model.base_model.model.model
    lm_head = model.base_model.model.lm_head

    out = backbone(**{**fwd_kwargs, "use_cache": False, "return_dict": True})
    h_full = out.last_hidden_state  # [1, T, D], requires_grad=True
    h_shift = h_full[0, :-1, :]
    tgt = labels[0, 1:]
    mask = tgt != -100
    idx = torch.nonzero(mask, as_tuple=False).squeeze(-1)
    n_toks = int(idx.numel())
    if n_toks == 0:
        return 0.0, 0.0, 0

    grad_h = torch.zeros_like(h_full)
    total_nll = 0.0
    total_kl = 0.0
    inv_n = float(weight) / float(n_toks)

    for start in range(0, n_toks, chunk_size):
        sl = idx[start : start + chunk_size]
        h_chunk = h_shift[sl].detach().requires_grad_(True)
        logits = lm_head(h_chunk).float()
        lps = F.log_softmax(logits, dim=-1)
        pol_lp = lps.gather(-1, tgt[sl].unsqueeze(-1)).squeeze(-1)
        ref_chunk = ref_lps[start : start + sl.numel()]
        log_ratio = (ref_chunk - pol_lp).clamp(-8.0, 8.0)
        kl_k3 = (torch.exp(log_ratio) - log_ratio - 1.0).clamp(min=0.0)
        chunk_loss = (-pol_lp + beta_kl * kl_k3).sum() * inv_n
        g_chunk = torch.autograd.grad(chunk_loss, h_chunk, retain_graph=False)[0]
        grad_h[0, sl, :] = g_chunk.to(grad_h.dtype)
        total_nll += float((-pol_lp).sum().item())
        total_kl += float(kl_k3.sum().item())
        del h_chunk, logits, lps, pol_lp, kl_k3, chunk_loss, g_chunk

    h_full.backward(grad_h)
    del grad_h, out, h_full
    return total_nll / n_toks, total_kl / n_toks, n_toks


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--init-adapter-dir", type=Path, required=True)
    ap.add_argument("--prompts-file", type=Path, required=True)
    ap.add_argument("--anchor-sft-file", type=Path, required=True)
    ap.add_argument("--sft-valid-file", type=Path, required=True)
    ap.add_argument("--sandbox-dir", type=Path, default=REPO_ROOT / "sandbox_v2")
    ap.add_argument("--sakae-lock", type=Path, default=REPO_ROOT / "config" / "SAKAE_LOCK.json")
    ap.add_argument("--image-root", type=Path, default=REPO_ROOT)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--steps", type=int, default=60)
    ap.add_argument("--group-size", type=int, default=4)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--top-p", type=float, default=0.95)
    ap.add_argument("--max-new-tokens", type=int, default=4096)
    ap.add_argument("--max-len", type=int, default=12288)
    ap.add_argument("--valid-max-len", type=int, default=16384)
    ap.add_argument("--lr", type=float, default=2.0e-6)
    ap.add_argument("--beta-kl", type=float, default=0.06)
    ap.add_argument("--weight-decay", type=float, default=0.01)
    ap.add_argument("--anchor-every", type=int, default=4)
    ap.add_argument("--anchor-weight", type=float, default=0.25)
    ap.add_argument("--seed", type=int, default=20261215)
    ap.add_argument("--dry-run", action="store_true")
    return ap.parse_args()


def run_dry_run(args: argparse.Namespace) -> int:
    t0 = time.perf_counter()
    prompts = [json.loads(l) for l in args.prompts_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    anchors = [json.loads(l) for l in args.anchor_sft_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    leak = check_prompt_pool_leakage(prompts)
    assert leak["passed"], f"PROMPT_LEAKAGE_DETECTED: {leak}"
    assert len(prompts) >= 120, f"Need >= 120 unseen prompts, got {len(prompts)}"

    sakae_path = args.sakae_lock if args.sakae_lock.exists() else Path("/Users/billyribeiro/sakae/SAKAE_LOCK.json")
    sakae_lock = load_sakae_policy_lock(sakae_path)

    # Probe 1: known-good Svelte 5 component must PASS tsgo + vp lint
    good_raw = (
        "<think>\nVerify strict Svelte 5.60 + TS 7 runes, OKLCH contrast, and clean cancelAnimationFrame teardown.\n</think>\n"
        "```svelte\n<!-- src/App.svelte -->\n"
        "<script lang=\"ts\">\n"
        "  import { MediaQuery } from 'svelte/reactivity';\n"
        "  const reduced = new MediaQuery('(prefers-reduced-motion: reduce)');\n"
        "  let count = $state(0);\n"
        "  let phase = $state(0);\n"
        "  $effect(() => {\n"
        "    if (reduced.current) return;\n"
        "    let raf = 0;\n"
        "    const tick = (t: number): void => {\n"
        "      phase = (t * 0.001) % 1;\n"
        "      raf = requestAnimationFrame(tick);\n"
        "    };\n"
        "    raf = requestAnimationFrame(tick);\n"
        "    return () => cancelAnimationFrame(raf);\n"
        "  });\n"
        "</script>\n"
        "<main class=\"page\"><h1>Probe</h1><p>Phase {phase.toFixed(2)}</p><button type=\"button\" onclick={() => (count += 1)}>Count {count}</button></main>\n"
        "<style>.page { min-height: 100svh; background: oklch(0.97 0.01 80); color: oklch(0.18 0.02 260); }</style>\n"
        "```"
    )
    good_res = verify_rollout_compiler(raw_text=good_raw, tier="T1", sandbox_dir=args.sandbox_dir, sakae_lock=sakae_lock)

    # Probe 2: intentionally broken TS7 const-assign must FAIL tsgo
    bad_raw = good_raw.replace("let count = $state(0);", "const count = $state(0);")
    bad_res = verify_rollout_compiler(raw_text=bad_raw, tier="T1", sandbox_dir=args.sandbox_dir, sakae_lock=sakae_lock)

    assert good_res["passed"] and good_res["tsgo_ok"] and good_res["oxlint_ok"], f"GOOD_PROBE_FAILED: {good_res}"
    assert not bad_res["passed"] and not bad_res["tsgo_ok"], f"BAD_PROBE_DID_NOT_FAIL: {bad_res}"

    summary = {
        "schema": "forge-design-v9-online-rft-dry-run-v1",
        "prompts_checked": len(prompts),
        "tier_counts": dict(Counter(p.get("tier") for p in prompts)),
        "anchors_checked": len(anchors),
        "leakage_check": leak,
        "sandbox_good_probe_passed": good_res["passed"],
        "sandbox_bad_probe_rejected": not bad_res["passed"],
        "steps": args.steps,
        "group_size": args.group_size,
        "beta_kl": args.beta_kl,
        "lr": args.lr,
        "negative_gradient_weight": 0.0,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    print("[V9_ONLINE_RFT_DRY_RUN_OK]", json.dumps(summary, indent=2), flush=True)
    return 0


def main() -> int:
    args = parse_args()
    if args.dry_run:
        return run_dry_run(args)

    import torch
    from bitsandbytes.optim import PagedAdamW8bit
    from peft import PeftModel
    from transformers import AutoModelForImageTextToText, AutoProcessor

    t0 = time.perf_counter()
    torch.manual_seed(args.seed)
    torch.cuda.manual_seed_all(args.seed)

    prompts = [json.loads(l) for l in args.prompts_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    anchors = [json.loads(l) for l in args.anchor_sft_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    valid_rows = [json.loads(l) for l in args.sft_valid_file.read_text(encoding="utf-8").splitlines() if l.strip()]

    leak = check_prompt_pool_leakage(prompts)
    assert leak["passed"], f"PROMPT_LEAKAGE_DETECTED: {leak}"

    sakae_path = args.sakae_lock if args.sakae_lock.exists() else Path("/Users/billyribeiro/sakae/SAKAE_LOCK.json")
    sakae_lock = load_sakae_policy_lock(sakae_path)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    processor = AutoProcessor.from_pretrained(MODEL_ID, revision=BASE_REVISION)
    actual_ct_sha = hashlib.sha256((processor.tokenizer.chat_template or "").encode("utf-8")).hexdigest()
    assert actual_ct_sha == EXPECTED_TEMPLATE_SHA256, f"chat_template SHA mismatch: {actual_ct_sha} != {EXPECTED_TEMPLATE_SHA256}"
    tok = processor.tokenizer
    tok.padding_side = "left"
    if tok.pad_token_id is None:
        tok.pad_token_id = tok.eos_token_id

    base = AutoModelForImageTextToText.from_pretrained(
        MODEL_ID,
        revision=BASE_REVISION,
        dtype=torch.bfloat16,
        device_map="cuda:0",
    )
    model = PeftModel.from_pretrained(base, str(args.init_adapter_dir), adapter_name="policy", is_trainable=True)
    model.load_adapter(str(args.init_adapter_dir), adapter_name="sft_ref", is_trainable=False)
    model.set_adapter("policy")

    # Enforce strict freeze on sft_ref, visual encoder, and MTP
    for name, p in model.named_parameters():
        if "sft_ref" in name or "visual" in name or "mtp" in name:
            p.requires_grad_(False)

    vis_count_pre, vis_sha_pre = snapshot_vision_digest(model)
    assert vis_count_pre == EXPECTED_VISION_TENSORS, f"Expected {EXPECTED_VISION_TENSORS} vision tensors, got {vis_count_pre}"
    print(f"[ONLINE-RFT] Vision freeze verified pre-train: {vis_count_pre}/{EXPECTED_VISION_TENSORS} sha={vis_sha_pre[:16]}...", flush=True)

    freeze_dropout_eval(model)
    device = next(model.parameters()).device

    # Pre-RFT 4-bucket validation NLL
    model.set_adapter("policy")
    model.eval()
    pre_buckets, pre_stats = _eval_sft_buckets_v9(
        model, processor, valid_rows, max_len=args.valid_max_len, device=device, image_root=args.image_root
    )
    print(f"[ONLINE-RFT] Pre-RFT 4-bucket valid NLL: {pre_buckets}", flush=True)

    trainable_params = [p for n, p in model.named_parameters() if p.requires_grad and "policy" in n]
    assert len(trainable_params) > 0, "No trainable policy parameters!"
    opt = PagedAdamW8bit(trainable_params, lr=args.lr, weight_decay=args.weight_decay)
    opt.zero_grad()

    step_logs: list[dict[str, Any]] = []
    saved_slots: list[str] = []
    anchor_idx = 0
    total_rollouts = 0
    total_passed = 0
    total_tsgo_pass = 0
    total_oxlint_pass = 0
    skipped_steps = 0

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.group_size) as pool:
        for step in range(1, args.steps + 1):
            ts = time.perf_counter()
            p_item = prompts[(step - 1) % len(prompts)]
            pid = str(p_item["id"])
            tier = str(p_item["tier"])
            sys_txt = str(p_item.get("system") or SYSTEM_PROMPT)
            user_txt = str(p_item["prompt"])

            # 1. Generate group_size=4 live on-policy rollouts from `policy`
            model.set_adapter("policy")
            model.eval()
            if hasattr(model, "gradient_checkpointing_disable"):
                model.gradient_checkpointing_disable()

            rendered = tok.apply_chat_template(
                [{"role": "system", "content": sys_txt}, {"role": "user", "content": user_txt}],
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=True,
            )
            enc_gen = tok([rendered] * args.group_size, return_tensors="pt", padding=True).to(device)
            in_len = enc_gen["input_ids"].shape[1]
            with torch.inference_mode():
                out_ids = model.generate(
                    **enc_gen,
                    max_new_tokens=args.max_new_tokens,
                    do_sample=True,
                    temperature=args.temperature,
                    top_p=args.top_p,
                    pad_token_id=tok.pad_token_id,
                    eos_token_id=tok.eos_token_id,
                    use_cache=True,
                )
            gen_texts: list[str] = []
            for seq in out_ids[:, in_len:]:
                seq_list = seq.tolist()
                while seq_list and seq_list[-1] == tok.pad_token_id:
                    seq_list.pop()
                gen_texts.append(tok.decode(seq_list, skip_special_tokens=True))
            del enc_gen, out_ids
            torch.cuda.empty_cache()

            # 2. Parallel compiler + lint + hygiene + motion-guard verification on Colab VM
            futs = [
                pool.submit(
                    verify_rollout_compiler,
                    raw_text=txt,
                    tier=tier,
                    sandbox_dir=args.sandbox_dir,
                    sakae_lock=sakae_lock,
                )
                for txt in gen_texts
            ]
            ver_results = [f.result() for f in futs]
            passing = [v for v in ver_results if v["passed"]]
            n_pass = len(passing)
            tsgo_pass = sum(1 for v in ver_results if v["tsgo_ok"])
            oxlint_pass = sum(1 for v in ver_results if v["oxlint_ok"])
            total_rollouts += args.group_size
            total_passed += n_pass
            total_tsgo_pass += tsgo_pass
            total_oxlint_pass += oxlint_pass

            mean_kl = 0.0
            mean_nll = 0.0
            grad_norm = 0.0
            did_update = False

            # 3. STRICT 0% NEGATIVE GRADIENTS — update ONLY on passing rollouts + KL tether
            if n_pass > 0:
                weight = 1.0 / float(n_pass)
                kl_vals: list[float] = []
                nll_vals: list[float] = []
                opt.zero_grad()

                for v in passing:
                    row_pos = {
                        "id": f"online_rft_s{step}_{pid}",
                        "images": [],
                        "messages": [
                            {"role": "system", "content": sys_txt},
                            {"role": "user", "content": user_txt},
                            {
                                "role": "assistant",
                                "reasoning_content": v["reasoning_content"],
                                "content": v["content"],
                            },
                        ],
                    }
                    enc = encode_sft_example(
                        processor, row_pos, max_seq_len=args.max_len, image_root=args.image_root, require_nonempty_think=True
                    )
                    if int(enc["supervised_token_count"]) == 0:
                        continue
                    fwd_kwargs, t_lbl = _build_fwd_kwargs_v8(enc, device)

                    # Frozen reference log-probs
                    model.set_adapter("sft_ref")
                    model.eval()
                    ref_lps = compute_ref_token_logps(model, fwd_kwargs, t_lbl, chunk_size=256)

                    # Trainable policy positive-only RFT + KL tether
                    model.set_adapter("policy")
                    model.train()
                    freeze_dropout_eval(model)
                    if hasattr(model, "gradient_checkpointing_enable"):
                        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})

                    nll_v, kl_v, n_t = chunked_positive_rft_kl_backward(
                        model,
                        fwd_kwargs,
                        t_lbl,
                        ref_lps,
                        beta_kl=args.beta_kl,
                        weight=weight,
                        chunk_size=256,
                    )
                    if n_t > 0:
                        nll_vals.append(nll_v)
                        kl_vals.append(kl_v)
                    del fwd_kwargs, t_lbl, ref_lps
                    torch.cuda.empty_cache()

                # Interleave 1 VLM/SK3.5/ACP replay anchor every `anchor_every` steps
                if args.anchor_every > 0 and step % args.anchor_every == 0 and anchors:
                    anc = anchors[anchor_idx % len(anchors)]
                    anchor_idx += 1
                    enc_a = encode_sft_example(
                        processor, anc, max_seq_len=args.max_len, image_root=args.image_root, require_nonempty_think=True
                    )
                    if int(enc_a["supervised_token_count"]) > 0:
                        fwd_a, lbl_a = _build_fwd_kwargs_v8(enc_a, device)
                        model.set_adapter("policy")
                        model.train()
                        freeze_dropout_eval(model)
                        if hasattr(model, "gradient_checkpointing_enable"):
                            model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
                        chunked_seq_nll_backward(model, fwd_a, lbl_a, scale=args.anchor_weight, chunk_size=256)
                        del fwd_a, lbl_a
                        torch.cuda.empty_cache()

                if nll_vals:
                    grad_norm = float(torch.nn.utils.clip_grad_norm_(trainable_params, 1.0))
                    opt.step()
                    opt.zero_grad()
                    did_update = True
                    mean_nll = sum(nll_vals) / len(nll_vals)
                    mean_kl = sum(kl_vals) / len(kl_vals)
            else:
                skipped_steps += 1
                # Still run anchor replay on schedule if desired, or skip completely
                if args.anchor_every > 0 and step % args.anchor_every == 0 and anchors:
                    anc = anchors[anchor_idx % len(anchors)]
                    anchor_idx += 1
                    enc_a = encode_sft_example(
                        processor, anc, max_seq_len=args.max_len, image_root=args.image_root, require_nonempty_think=True
                    )
                    if int(enc_a["supervised_token_count"]) > 0:
                        fwd_a, lbl_a = _build_fwd_kwargs_v8(enc_a, device)
                        model.set_adapter("policy")
                        model.train()
                        freeze_dropout_eval(model)
                        if hasattr(model, "gradient_checkpointing_enable"):
                            model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
                        opt.zero_grad()
                        chunked_seq_nll_backward(model, fwd_a, lbl_a, scale=args.anchor_weight, chunk_size=256)
                        grad_norm = float(torch.nn.utils.clip_grad_norm_(trainable_params, 1.0))
                        opt.step()
                        opt.zero_grad()
                        del fwd_a, lbl_a
                        torch.cuda.empty_cache()

            dt = time.perf_counter() - ts
            rec_step = {
                "step": step,
                "prompt_id": pid,
                "tier": tier,
                "pass_rate_4": round(n_pass / float(args.group_size), 4),
                "n_passing": n_pass,
                "tsgo_pass_count": tsgo_pass,
                "oxlint_pass_count": oxlint_pass,
                "mean_nll": round(mean_nll, 5),
                "mean_kl": round(mean_kl, 6),
                "grad_norm": round(grad_norm, 4),
                "updated": did_update,
                "elapsed_s": round(dt, 1),
            }
            step_logs.append(rec_step)
            print(
                f"[ONLINE-RFT step {step:02d}/{args.steps}] {pid} ({tier}) "
                f"pass={n_pass}/{args.group_size} tsgo={tsgo_pass}/4 lint={oxlint_pass}/4 "
                f"nll={mean_nll:.4f} kl={mean_kl:.5f} gn={grad_norm:.3f} dt={dt:.1f}s",
                flush=True,
            )

            if step in (20, 40, 60) or step == args.steps:
                slot = f"rft_step{step}"
                if slot not in saved_slots:
                    model.set_adapter("policy")
                    save_single_adapter_clean(model, "policy", args.out_dir / slot)
                    saved_slots.append(slot)
                    print(f"[ONLINE-RFT] Saved checkpoint {args.out_dir / slot}", flush=True)

    del opt
    gc.collect()
    torch.cuda.empty_cache()

    vis_count_post, vis_sha_post = snapshot_vision_digest(model)
    assert vis_count_post == vis_count_pre and vis_sha_post == vis_sha_pre, "VISION_FREEZE_VIOLATED"

    model.set_adapter("policy")
    model.eval()
    post_buckets, post_stats = _eval_sft_buckets_v9(
        model, processor, valid_rows, max_len=args.valid_max_len, device=device, image_root=args.image_root
    )
    print(f"[ONLINE-RFT] Post-RFT 4-bucket valid NLL: {post_buckets}", flush=True)

    receipt = {
        "schema": "forge-design-v9-online-rft-v1",
        "init_adapter_dir": str(args.init_adapter_dir),
        "prompts_file": str(args.prompts_file),
        "anchor_sft_file": str(args.anchor_sft_file),
        "leakage_check": leak,
        "hyperparams": {
            "steps": args.steps,
            "group_size": args.group_size,
            "temperature": args.temperature,
            "top_p": args.top_p,
            "max_new_tokens": args.max_new_tokens,
            "lr": args.lr,
            "beta_kl": args.beta_kl,
            "weight_decay": args.weight_decay,
            "anchor_every": args.anchor_every,
            "anchor_weight": args.anchor_weight,
            "negative_gradient_weight": 0.0,
        },
        "saved_slots": saved_slots,
        "vision_sha256": vis_sha_post,
        "total_rollouts": total_rollouts,
        "total_passed": total_passed,
        "overall_pass_rate": round(total_passed / max(total_rollouts, 1), 4),
        "total_tsgo_pass": total_tsgo_pass,
        "total_oxlint_pass": total_oxlint_pass,
        "skipped_steps": skipped_steps,
        **build_bucket_audit_fields(post_buckets, pre_buckets),
        "post_stats": post_stats,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "steps": step_logs,
    }
    atomic_write_json(args.out_dir / "RELEASE_V9_ONLINE_RFT_RECEIPT.json", receipt)
    print("[V9_ONLINE_RFT_DONE]", json.dumps({k: v for k, v in receipt.items() if k != "steps"}, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
