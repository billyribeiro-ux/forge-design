#!/usr/bin/env bash
# Turnkey, resumable Colab A100-80GB / H100-80GB Stage A (post_sft) launch script for Forge-Design-27B release_v9.
# Usage on Colab GPU VM:
#   bash scripts/launch_release_v9_colab.sh [OUT_DIR]
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="${1:-${REPO_ROOT}/exports/release_v9_run}"

export PYTHONDONTWRITEBYTECODE=1
export PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True"
export TOKENIZERS_PARALLELISM="false"
unset HF_HUB_OFFLINE

echo "[v9-launch] Repo: ${REPO_ROOT}"
echo "[v9-launch] Output dir: ${OUT_DIR}"
mkdir -p "${OUT_DIR}"

# 1. Verify required dataset & trainer files
for req in \
  "${REPO_ROOT}/data/release_v9/train_sft_mix.jsonl" \
  "${REPO_ROOT}/data/release_v9/valid_sft_mix.jsonl" \
  "${REPO_ROOT}/trainer/train_release_v9.py" \
  "${REPO_ROOT}/trainer/vlm_trajectory_format.py"; do
  if [[ ! -f "${req}" ]]; then
    echo "[v9-launch] FATAL: Missing required file: ${req}" >&2
    exit 1
  fi
done

# 2. Pre-flight verify 100% of referenced VLM PNGs exist on disk before loading 27B weights
python3 - "${REPO_ROOT}" <<'PY'
import json, sys
from pathlib import Path

root = Path(sys.argv[1])
checked = 0
missing = []
for rel in ("data/release_v9/train_sft_mix.jsonl", "data/release_v9/valid_sft_mix.jsonl"):
    for line in (root / rel).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        imgs = set(str(x) for x in (r.get("images") or []))
        for m in r.get("messages") or []:
            c = m.get("content")
            if isinstance(c, list):
                for pt in c:
                    if isinstance(pt, dict) and pt.get("type") == "image" and pt.get("image"):
                        imgs.add(str(pt["image"]))
        for im in sorted(imgs):
            checked += 1
            if not (root / im).is_file():
                missing.append((rel, r.get("id"), im))
if missing:
    print(f"[v9-launch] FATAL: {len(missing)}/{checked} VLM images missing: {missing[:5]}", file=sys.stderr)
    sys.exit(1)
print(f"[v9-launch] Pre-flight image check OK ({checked}/{checked} VLM PNGs present on disk)")
PY

# 3. Verify GPU VRAM >= 75 GiB (A100-80GB / H100-80GB)
python3 - <<'PY'
import sys, torch
if not torch.cuda.is_available():
    print("[v9-launch] FATAL: CUDA GPU not available", file=sys.stderr)
    sys.exit(1)
vram_gib = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
print(f"[v9-launch] GPU={torch.cuda.get_device_name(0)} VRAM={vram_gib:.1f} GiB BF16={torch.cuda.is_bf16_supported()}")
if vram_gib < 75.0:
    print(f"[v9-launch] FATAL: Need >= 75 GiB VRAM (A100-80GB), got {vram_gib:.1f} GiB", file=sys.stderr)
    sys.exit(1)
PY

# 4. Launch Stage A (post_sft) ONLY — 1 epoch, clean_base, sft_lr=2.5e-5, lora_dropout=0.05, resumable
python3 -u "${REPO_ROOT}/trainer/train_release_v9.py" \
  --stage sft \
  --init-mode clean_base \
  --sft-train-file "${REPO_ROOT}/data/release_v9/train_sft_mix.jsonl" \
  --sft-valid-file "${REPO_ROOT}/data/release_v9/valid_sft_mix.jsonl" \
  --image-root "${REPO_ROOT}" \
  --out-dir "${OUT_DIR}" \
  --out-adapter-name release_v9_post_sft_adapter \
  --lora-dropout 0.05 \
  --sft-lr 2.5e-5 \
  --sft-epochs 1 \
  --grad-accum 8 \
  --max-len 16384 \
  --valid-max-len 16384 \
  --checkpoint-every-steps 16 \
  --resume \
  2>&1 | tee -a "${OUT_DIR}/train.log"
