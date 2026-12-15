#!/usr/bin/env python3
"""Forge-Design-27B Layer 2 — Real Neural DINOv2-Small Diversity Firewall & Dual-Mode Slop Gate.

Uses genuine `Xenova/dinov2-small` (ViT-S/14 ONNX, 768-dim L2-normalized CLS+mean-patch
embedding) via local ONNX Runtime on Apple Silicon (0 CU).

Enforces BOTH:
  1. Intra-corpus visual uniqueness (`max_intra_cosine <= 0.88`)
  2. Dual-mode Light & Dark Frontier Slop Centroid rejection (`slop_sim <= max_slop_cosine`)
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

OMLX_PYTHON = "/Applications/oMLX.app/Contents/Resources/Python/cpython-3.11/bin/python3"
OMLX_SITE = "/Applications/oMLX.app/Contents/Resources/Python/framework-mlx-base/lib/python3.11/site-packages"
DINOV2_REPO = "Xenova/dinov2-small"
DINOV2_FILE = "onnx/model_quantized.onnx"
EMBEDDING_DIM = 768

_DINOV2_WORKER = r"""
import json, sys
import numpy as np
from PIL import Image
import onnxruntime as ort
from huggingface_hub import hf_hub_download

paths = json.loads(sys.stdin.read())
model_path = hf_hub_download("Xenova/dinov2-small", "onnx/model_quantized.onnx")
sess = ort.InferenceSession(model_path, providers=["CPUExecutionProvider"])
in_name = sess.get_inputs()[0].name

mean = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(3, 1, 1)
std = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(3, 1, 1)

out_vecs = []
for p in paths:
    img = Image.open(p).convert("RGB").resize((224, 224), Image.BICUBIC)
    arr = np.asarray(img, dtype=np.float32).transpose(2, 0, 1) / 255.0
    arr = ((arr - mean) / std)[None, ...]
    hidden = sess.run(None, {in_name: arr})[0][0]  # [257, 384]
    cls_tok = hidden[0]
    patch_mean = hidden[1:].mean(axis=0)
    vec = np.concatenate([cls_tok, patch_mean], axis=0).astype(np.float32)
    vec = vec / (np.linalg.norm(vec) + 1e-12)
    out_vecs.append(vec.tolist())

print(json.dumps(out_vecs))
"""


def compute_visual_embeddings_batch(png_paths: list[Path]) -> list[list[float]]:
    """Compute real 768-dim DINOv2-small CLS+patch L2-normalized embeddings for a batch of PNGs."""
    if not png_paths:
        return []
    env = os.environ.copy()
    env["PYTHONPATH"] = OMLX_SITE + (":" + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    cp = subprocess.run(
        [OMLX_PYTHON, "-B", "-c", _DINOV2_WORKER],
        input=json.dumps([str(p) for p in png_paths]),
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
    )
    if cp.returncode != 0:
        raise RuntimeError(f"DINOv2 ONNX embedder failed: {(cp.stderr + cp.stdout)[-800:]}")
    return json.loads(cp.stdout)


def compute_visual_embedding(png_path: Path) -> list[float]:
    return compute_visual_embeddings_batch([png_path])[0]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


class DiversityFirewall:
    def __init__(
        self,
        max_intra_cosine: float = 0.88,
        max_slop_cosine: float = 0.84,
        slop_centroid_path: Path | None = None,
    ):
        self.max_intra_cosine = max_intra_cosine
        self.max_slop_cosine = max_slop_cosine
        self.accepted: list[tuple[str, list[float]]] = []
        self.centroid_dark: list[float] | None = None
        self.centroid_light: list[float] | None = None
        self.centroid_global: list[float] | None = None
        if slop_centroid_path and slop_centroid_path.is_file():
            data = json.loads(slop_centroid_path.read_text())
            self.centroid_dark = data.get("centroid_dark")
            self.centroid_light = data.get("centroid_light")
            self.centroid_global = data.get("centroid")

    def _slop_similarity(self, vec: list[float]) -> dict[str, float | None]:
        s_dark = cosine_similarity(vec, self.centroid_dark) if self.centroid_dark else None
        s_light = cosine_similarity(vec, self.centroid_light) if self.centroid_light else None
        candidates = [s for s in (s_dark, s_light) if s is not None]
        if not candidates and self.centroid_global is not None:
            candidates = [cosine_similarity(vec, self.centroid_global)]
        s_max = max(candidates) if candidates else None
        return {
            "slop_sim_max": round(s_max, 4) if s_max is not None else None,
            "slop_sim_dark": round(s_dark, 4) if s_dark is not None else None,
            "slop_sim_light": round(s_light, 4) if s_light is not None else None,
        }

    def evaluate_vector(self, item_id: str, vec: list[float], register_if_ok: bool = True) -> dict[str, Any]:
        max_sim = 0.0
        nearest_id = None
        for other_id, other_vec in self.accepted:
            sim = cosine_similarity(vec, other_vec)
            if sim > max_sim:
                max_sim = sim
                nearest_id = other_id
        slop = self._slop_similarity(vec)
        slop_max = slop["slop_sim_max"]
        intra_ok = max_sim <= self.max_intra_cosine
        slop_ok = True if slop_max is None else (slop_max <= self.max_slop_cosine)
        passed = intra_ok and slop_ok
        if passed and register_if_ok:
            self.accepted.append((item_id, vec))
        reasons: list[str] = []
        if not intra_ok:
            reasons.append(f"intra_clone_detected:{max_sim:.4f}>{self.max_intra_cosine}")
        if not slop_ok:
            reasons.append(f"slop_centroid_rejected:{slop_max:.4f}>{self.max_slop_cosine}")
        return {
            "passed": passed,
            "model": DINOV2_REPO,
            "embedding_dim": len(vec),
            "max_intra_cosine": round(max_sim, 4),
            "nearest_id": nearest_id,
            "slop_centroid_similarity": slop_max,
            "slop_sim_dark": slop["slop_sim_dark"],
            "slop_sim_light": slop["slop_sim_light"],
            "failure_reasons": reasons,
        }

    def evaluate(self, item_id: str, png_path: Path, register_if_ok: bool = True) -> dict[str, Any]:
        vec = compute_visual_embedding(png_path)
        return self.evaluate_vector(item_id, vec, register_if_ok=register_if_ok)

    def cross_prompt_diversity(self) -> float:
        if len(self.accepted) < 2:
            return 1.0
        dists = []
        for i in range(len(self.accepted)):
            for j in range(i + 1, len(self.accepted)):
                dists.append(1.0 - cosine_similarity(self.accepted[i][1], self.accepted[j][1]))
        return round(sum(dists) / len(dists), 4)
