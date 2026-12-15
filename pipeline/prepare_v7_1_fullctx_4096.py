#!/usr/bin/env python3
"""Prepare balanced, FULL-CONTEXT (<=4096 tok), native-chat dataset for local MLX QLoRA.

Eliminates the prior attempt's 1024-token arbitrary text slicing + `mask_prompt=false` + 90%
multi-file dilution that caused `canary_10` to regress to `0/10`.

Every row in `data/release_v7_1/mlx_fullctx_4096/{train,valid}.jsonl`:
  - Is sourced 100% from certified `data/release_v7_1/{train,valid}.jsonl` (0 leakage, 0 SAKAE, 0 stubs)
  - Uses native chat format (`{"messages": [...], "tools": ...}`) for `mask_prompt: true`
  - Fits 100% UNTRUNCATED inside `<= 4096` tokens (0 truncated assistant responses)
  - Balances single-file verified `tsgo` gold + surgical repair (~60%) with restored `v3`
    multi-file award-winning + `verify_browser` + `v7` replay rows (~40%).
"""
from __future__ import annotations

import copy
import json
import random
import re
from pathlib import Path
from typing import Any

from mlx_lm.tokenizer_utils import load as load_tokenizer

MODEL_DIR = Path("/Users/billyribeiro/models/forge-design-27b-v7-6bit-mtp-vision")
IN_DIR = Path("/Users/billyribeiro/forge-design-27b/data/release_v7_1")
OUT_DIR = IN_DIR / "mlx_fullctx_4096"
MAX_TOKENS = 4096


def token_len(tok, r: dict[str, Any]) -> int:
    ids = tok.apply_chat_template(r["messages"], tools=r.get("tools"), return_dict=False)
    return len(ids)


def compact_repair_user_prompt(r: dict[str, Any], tok) -> dict[str, Any] | None:
    """If a verified compiler-repair row exceeds MAX_TOKENS only because the user prompt
    echoed the entire 3,500-token buggy file, keep the brief + verbatim compiler stderr +
    targeted buggy excerpt while preserving 100% of the verified zero-warning assistant output.
    """
    if token_len(tok, r) <= MAX_TOKENS:
        return r
    nr = copy.deepcopy(r)
    msgs = nr["messages"]
    if len(msgs) < 2 or msgs[-1]["role"] != "assistant":
        return None
    # Find user message containing the huge buggy code fence
    user_idx = len(msgs) - 2
    if msgs[user_idx]["role"] != "user" or not isinstance(msgs[user_idx].get("content"), str):
        return None
    u = msgs[user_idx]["content"]
    # Replace the first ```svelte ... ``` block in the user prompt with a compact excerpt (first 45 lines + last 20 lines)
    m = re.search(r"```svelte[^\n]*\n(.*?)```", u, re.S)
    if not m:
        return None
    lines = m.group(1).splitlines()
    for head, tail in ((30, 12), (18, 8), (10, 4)):
        if len(lines) <= head + tail + 5:
            excerpt = m.group(1)
        else:
            excerpt = "\n".join(lines[:head] + ["<!-- ... unchanged body omitted ... -->"] + lines[-tail:])
        nr["messages"][user_idx]["content"] = u[: m.start()] + f"```svelte\n{excerpt}\n```" + u[m.end() :]
        if token_len(tok, nr) <= MAX_TOKENS:
            return nr
    return None


def classify_row(r: dict[str, Any]) -> str:
    msgs = r["messages"]
    u = " ".join(str(m.get("content") or "") for m in msgs if m["role"] == "user")
    a = " ".join(str(m.get("content") or "") for m in msgs if m["role"] == "assistant")
    if r.get("tools"):
        return "multifile_acp"
    if "```svelte" in a and "src/App.svelte" in (u + a):
        if "svelte-check" in u or "stderr" in u or "Fix ALL" in u or len(msgs) > 3:
            return "single_repair"
        return "single_gold"
    return "replay_other"


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tok = load_tokenizer(MODEL_DIR)
    rng = random.Random(20261209)

    for split in ("train", "valid"):
        rows = [json.loads(l) for l in (IN_DIR / f"{split}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        buckets: dict[str, list[dict[str, Any]]] = {
            "single_gold": [],
            "single_repair": [],
            "multifile_acp": [],
            "replay_other": [],
        }
        dropped_over = 0
        for r in rows:
            cat = classify_row(r)
            if cat == "single_repair":
                cr = compact_repair_user_prompt(r, tok)
                if cr is not None:
                    buckets[cat].append(cr)
                else:
                    dropped_over += 1
            else:
                if token_len(tok, r) <= MAX_TOKENS:
                    buckets[cat].append(r)
                else:
                    dropped_over += 1

        if split == "train":
            # Balance ~60% single-file verified gold+repair, ~40% multi-file/ACP/replay
            single_pool = buckets["single_gold"] + buckets["single_repair"]
            other_pool = buckets["multifile_acp"] + buckets["replay_other"]
            # Upsample single_pool so it is ~60% of the training set
            target_single = int(round(len(other_pool) * 1.5))
            balanced_single: list[dict[str, Any]] = []
            while len(balanced_single) < target_single and single_pool:
                balanced_single.extend(single_pool)
            balanced_single = balanced_single[:target_single]
            final_rows = balanced_single + other_pool
            rng.shuffle(final_rows)
        else:
            # Validation: keep all fitting rows un-upsampled
            final_rows = (
                buckets["single_gold"]
                + buckets["single_repair"]
                + buckets["multifile_acp"]
                + buckets["replay_other"]
            )
            rng.shuffle(final_rows)

        # Verify every single output row tokenizes cleanly and has non-zero assistant tokens under mask_prompt=True
        verified_rows: list[dict[str, Any]] = []
        for r in final_rows:
            full_ids = tok.apply_chat_template(r["messages"], tools=r.get("tools"), return_dict=False)
            prompt_ids = tok.apply_chat_template(
                r["messages"][:-1],
                tools=r.get("tools"),
                add_generation_prompt=(r["messages"][-1].get("role") == "assistant"),
                return_dict=False,
            )
            if len(full_ids) <= MAX_TOKENS and len(full_ids) > len(prompt_ids) + 8:
                verified_rows.append(r)

        out_path = OUT_DIR / f"{split}.jsonl"
        out_path.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in verified_rows) + "\n",
            encoding="utf-8",
        )
        print(
            f"[FULLCTX_4096] {split}: raw_buckets={{k:len(v)}}="
            f"{ {k: len(v) for k, v in buckets.items()} } "
            f"dropped_over={dropped_over} final_verified={len(verified_rows)}",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
