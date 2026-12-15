#!/usr/bin/env bash
set -euo pipefail

export PYTHONDONTWRITEBYTECODE=1
export PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True"
export TOKENIZERS_PARALLELISM="false"
unset HF_HUB_OFFLINE

python3 -m pip install -q --upgrade \
  "transformers>=5.0.0" \
  "peft>=0.15.0" \
  "accelerate>=1.6.0" \
  "bitsandbytes>=0.45.0" \
  "qwen-vl-utils>=0.0.10" \
  "safetensors>=0.5.0" \
  "pillow>=10.0.0"

python3 -c "import importlib.util, torch, transformers, peft, accelerate, bitsandbytes, qwen_vl_utils, safetensors, PIL; from transformers import AutoModelForImageTextToText; vram = round(torch.cuda.get_device_properties(0).total_memory / (1024**3), 1) if torch.cuda.is_available() else 0; bf16 = torch.cuda.is_bf16_supported() if torch.cuda.is_available() else False; has_triton = importlib.util.find_spec('triton') is not None; has_kernels = importlib.util.find_spec('kernels') is not None; print('Colab env ready:', torch.__version__, 'transformers:', transformers.__version__, 'CUDA:', torch.cuda.is_available(), 'BF16:', bf16, 'triton:', has_triton, 'kernels:', has_kernels, 'GPU:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU', f'VRAM={vram}GiB')"
