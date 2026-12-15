#!/usr/bin/env python3
"""Batched BF16 On-Policy STaR Rollout Generator on A100-80GB.

Loads Qwen/Qwen3.8-27B + PeftModel adapter (e.g., v10_verified_ep2_g4/sft_ep0_75),
merges LoRA weights in-place for zero inference overhead, and generates N rollouts
per unseen prompt at locked sampling (temp=0.6, top_p=0.95, min_p=0.0, max_new_tokens=4096)
in batches of --batch-size, flushing incrementally to --out-file.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForImageTextToText, AutoProcessor

BASE_MODEL_ID = "Qwen/Qwen3.8-27B"
BASE_REVISION = "37561816e66b5b9153b1b64c10968c18c1e6f4a0"


def parse_think_and_content(text: str) -> tuple[str, str]:
    s = text.strip()
    if "</think>" in s:
        pre, post = s.split("</think>", 1)
        if "<think>" in pre:
            pre = pre.split("<think>", 1)[1]
        return pre.strip(), post.strip()
    return "", s


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--adapter-dir", type=Path, required=True)
    ap.add_argument("--prompts-file", type=Path, required=True)
    ap.add_argument("--out-file", type=Path, required=True)
    ap.add_argument("--samples-per-prompt", type=int, default=2)
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--max-new-tokens", type=int, default=4096)
    ap.add_argument("--temperature", type=float, default=0.6)
    ap.add_argument("--top-p", type=float, default=0.95)
    ap.add_argument("--seed", type=int, default=20261215)
    args = ap.parse_args()

    torch.manual_seed(args.seed)
    torch.cuda.manual_seed_all(args.seed)

    prompts = [json.loads(l) for l in args.prompts_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    # Resume support: count already-generated (id, sample_idx)
    done_keys: set[tuple[str, int]] = set()
    if args.out_file.exists():
        for l in args.out_file.read_text(encoding="utf-8").splitlines():
            if l.strip():
                r = json.loads(l)
                done_keys.add((str(r["id"]), int(r["sample_idx"])))

    jobs: list[tuple[dict, int]] = []
    for s_idx in range(args.samples_per_prompt):
        for p in prompts:
            if (str(p["id"]), s_idx) not in done_keys:
                jobs.append((p, s_idx))

    print(f"[GEN_STAR] total_prompts={len(prompts)} samples={args.samples_per_prompt} remaining_jobs={len(jobs)} batch_size={args.batch_size}", flush=True)
    if not jobs:
        print("[GEN_STAR] Already complete!", flush=True)
        return 0

    t0 = time.perf_counter()
    processor = AutoProcessor.from_pretrained(BASE_MODEL_ID, revision=BASE_REVISION)
    tok = processor.tokenizer
    tok.padding_side = "left"
    if tok.pad_token_id is None:
        tok.pad_token_id = tok.eos_token_id

    base = AutoModelForImageTextToText.from_pretrained(
        BASE_MODEL_ID,
        revision=BASE_REVISION,
        dtype=torch.bfloat16,
        device_map="cuda:0",
    )
    model = PeftModel.from_pretrained(base, str(args.adapter_dir))
    model = model.merge_and_unload()
    model.eval()
    print(f"[GEN_STAR] Loaded & merged {args.adapter_dir} in {time.perf_counter()-t0:.1f}s", flush=True)

    args.out_file.parent.mkdir(parents=True, exist_ok=True)
    written = 0
    for start in range(0, len(jobs), args.batch_size):
        batch = jobs[start : start + args.batch_size]
        rendered: list[str] = []
        for p, _ in batch:
            msgs = [
                {"role": "system", "content": p["system"]},
                {"role": "user", "content": p["prompt"]},
            ]
            txt = tok.apply_chat_template(
                msgs,
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=True,
            )
            rendered.append(txt)

        enc = tok(rendered, return_tensors="pt", padding=True).to("cuda:0")
        in_len = enc["input_ids"].shape[1]
        tb = time.perf_counter()
        with torch.inference_mode():
            out_ids = model.generate(
                **enc,
                max_new_tokens=args.max_new_tokens,
                do_sample=True,
                temperature=args.temperature,
                top_p=args.top_p,
                pad_token_id=tok.pad_token_id,
                eos_token_id=tok.eos_token_id,
                use_cache=True,
            )
        dt = time.perf_counter() - tb
        gen_ids = out_ids[:, in_len:]
        total_new_toks = 0
        with args.out_file.open("a", encoding="utf-8") as fh:
            for (p, s_idx), seq in zip(batch, gen_ids):
                # Strip trailing pad tokens
                seq_list = seq.tolist()
                while seq_list and seq_list[-1] == tok.pad_token_id:
                    seq_list.pop()
                total_new_toks += len(seq_list)
                raw = tok.decode(seq_list, skip_special_tokens=True)
                rc_txt, content = parse_think_and_content(raw)
                rec = {
                    "id": p["id"],
                    "tier": p["tier"],
                    "sample_idx": s_idx,
                    "system": p["system"],
                    "prompt": p["prompt"],
                    "reasoning_content": rc_txt,
                    "content": content,
                    "gen_tokens": len(seq_list),
                }
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                written += 1
        tps = total_new_toks / max(dt, 0.01)
        print(
            f"[GEN_STAR batch {start//args.batch_size + 1}/{(len(jobs)+args.batch_size-1)//args.batch_size}] "
            f"done={written}/{len(jobs)} dt={dt:.1f}s agg_tps={tps:.1f} tok/s elapsed={time.perf_counter()-t0:.0f}s",
            flush=True,
        )
        del enc, out_ids, gen_ids
        torch.cuda.empty_cache()

    print(f"[GEN_STAR_DONE] written={written} elapsed={time.perf_counter()-t0:.1f}s -> {args.out_file}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
