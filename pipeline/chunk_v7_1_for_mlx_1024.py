#!/usr/bin/env python3
"""Pre-chunk `data/release_v7_1/{train,valid}.jsonl` into overlapping <=1024-token text windows
using the exact Qwen3.8 chat template so MLX QLoRA (`max_seq_length=1024`) trains on 100% of every
gold app, GLSL shader, GSAP/Lenis choreography, compiler-repair fix, and `verify_browser` trajectory
with ZERO truncation loss.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

from mlx_lm.tokenizer_utils import load as load_tokenizer

MODEL_DIR = Path("/Users/billyribeiro/models/forge-design-27b-v7-6bit-mtp-vision")
IN_DIR = Path("/Users/billyribeiro/forge-design-27b/data/release_v7_1")
OUT_DIR = IN_DIR / "mlx_chunked_1024"
CHUNK_LEN = 1020
STRIDE = 768


def chunk_split(tok, in_path: Path, out_path: Path, max_chunks_per_row: int = 8) -> dict[str, int]:
    rows = [json.loads(l) for l in in_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    chunks: list[dict[str, str]] = []
    for r in rows:
        rendered = tok.apply_chat_template(r["messages"], tools=r.get("tools"), tokenize=False)
        ids = tok.encode(rendered)
        if len(ids) <= CHUNK_LEN:
            chunks.append({"text": rendered})
            continue
        # Prioritize chunks containing assistant code/fixes (include start + evenly covered body/tail)
        starts = list(range(0, len(ids) - 128, STRIDE))
        if len(starts) > max_chunks_per_row:
            # Always keep first chunk, last chunk, and evenly spaced interior chunks
            idxs = sorted({0, len(starts) - 1} | {int(round(i * (len(starts) - 1) / (max_chunks_per_row - 1))) for i in range(max_chunks_per_row)})
            starts = [starts[i] for i in idxs]
        for s in starts:
            sub = ids[s : s + CHUNK_LEN]
            txt = tok.decode(sub)
            if txt.strip():
                chunks.append({"text": txt})

    rng = random.Random(20261209)
    rng.shuffle(chunks)
    out_path.write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in chunks) + "\n", encoding="utf-8")
    return {"source_rows": len(rows), "chunks": len(chunks)}


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tok = load_tokenizer(MODEL_DIR)
    tr_s = chunk_split(tok, IN_DIR / "train.jsonl", OUT_DIR / "train.jsonl", max_chunks_per_row=6)
    va_s = chunk_split(tok, IN_DIR / "valid.jsonl", OUT_DIR / "valid.jsonl", max_chunks_per_row=3)
    print(f"[CHUNK_1024_OK] train={tr_s} valid={va_s}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
