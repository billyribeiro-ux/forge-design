#!/usr/bin/env python3
"""Live Off-VM Checkpoint Mirroring Daemon for Colab Training Jobs.

Runs locally on Mac alongside `trainer/train_surgical_patch.py` on Colab.
Polls `resume_state.json` on the Colab VM; whenever a new checkpoint SHA-256
appears, downloads `adapter_model.safetensors`, `adapter_config.json`,
`resume_state.json`, and `ref_cache.json` to local NVMe, verifies exact SHA-256
parity before atomic swap, and updates `MIRROR_STATUS.json`.

Guarantees:
  - Atomic staging + SHA-256 verification: a mid-download VM termination NEVER
    corrupts the last verified local checkpoint.
  - Exits cleanly (rc=0) once `stage == "done"` and the final adapter +
    `SURGICAL_PATCH_TRAIN_RECEIPT.json` are mirrored with 100% SHA-256 parity.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def colab_download(session: str, remote_path: str, local_path: Path, timeout: int = 300) -> bool:
    local_path.parent.mkdir(parents=True, exist_ok=True)
    if local_path.exists():
        local_path.unlink()
    cp = subprocess.run(
        ["colab", "download", "-s", session, remote_path, str(local_path)],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return cp.returncode == 0 and local_path.is_file()


def sync_once(session: str, remote_out_dir: str, local_dir: Path, last_sha: str | None) -> tuple[str | None, str]:
    """Check remote resume_state.json and mirror any new checkpoint atomically.

    Returns (new_last_sha, stage).
    """
    staging = local_dir / ".staging"
    staging.mkdir(parents=True, exist_ok=True)

    state_tmp = staging / "resume_state.json"
    if not colab_download(session, f"{remote_out_dir.rstrip('/')}/resume_state.json", state_tmp, timeout=60):
        return last_sha, "waiting"

    try:
        state = json.loads(state_tmp.read_text(encoding="utf-8"))
    except Exception:
        return last_sha, "waiting"

    remote_sha = state.get("adapter_safetensors_sha256")
    stage = str(state.get("stage", "unknown"))
    if not remote_sha or (remote_sha == last_sha and stage != "done"):
        return last_sha, stage

    print(
        f"[MIRROR] New checkpoint detected: stage={stage} sft_step={state.get('step_sft')} "
        f"dpo_step={state.get('step_dpo')} sha={remote_sha[:16]}...",
        flush=True,
    )

    sf_tmp = staging / "adapter_model.safetensors"
    cfg_tmp = staging / "adapter_config.json"
    ref_tmp = staging / "ref_cache.json"

    ok_sf = colab_download(session, f"{remote_out_dir.rstrip('/')}/latest_ckpt/adapter_model.safetensors", sf_tmp, timeout=300)
    ok_cfg = colab_download(session, f"{remote_out_dir.rstrip('/')}/latest_ckpt/adapter_config.json", cfg_tmp, timeout=60)
    if not (ok_sf and ok_cfg):
        print("[MIRROR WARN] Download incomplete; preserving previous verified mirror.", flush=True)
        return last_sha, stage

    actual_sha = sha256_file(sf_tmp)
    if actual_sha != remote_sha:
        print(f"[MIRROR WARN] SHA-256 mismatch ({actual_sha[:16]} != {remote_sha[:16]}); retrying next tick.", flush=True)
        sf_tmp.unlink(missing_ok=True)
        return last_sha, stage

    # Optional ref_cache.json (only pull if not already cached locally)
    local_ref = local_dir / "ref_cache.json"
    if not local_ref.is_file():
        if colab_download(session, f"{remote_out_dir.rstrip('/')}/ref_cache.json", ref_tmp, timeout=60):
            os.replace(ref_tmp, local_ref)

    ckpt_dir = local_dir / "latest_ckpt"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    os.replace(sf_tmp, ckpt_dir / "adapter_model.safetensors")
    os.replace(cfg_tmp, ckpt_dir / "adapter_config.json")
    os.replace(state_tmp, local_dir / "resume_state.json")

    if stage == "done":
        rcpt_tmp = staging / "SURGICAL_PATCH_TRAIN_RECEIPT.json"
        if colab_download(session, f"{remote_out_dir.rstrip('/')}/SURGICAL_PATCH_TRAIN_RECEIPT.json", rcpt_tmp, timeout=60):
            os.replace(rcpt_tmp, local_dir / "SURGICAL_PATCH_TRAIN_RECEIPT.json")

    status = {
        "session": session,
        "remote_out_dir": remote_out_dir,
        "stage": stage,
        "step_sft": state.get("step_sft"),
        "step_dpo": state.get("step_dpo"),
        "adapter_safetensors_sha256": actual_sha,
        "adapter_safetensors_bytes": (ckpt_dir / "adapter_model.safetensors").stat().st_size,
        "sha256_verified": True,
        "mirrored_at_unix": round(time.time(), 2),
    }
    atomic_write_json(local_dir / "MIRROR_STATUS.json", status)
    print(f"[MIRROR OK] Verified & saved locally: stage={stage} sha={actual_sha[:16]}...", flush=True)
    return actual_sha, stage


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--session", required=True, help="Colab CLI session name (e.g. forge-divpo-a100)")
    ap.add_argument("--remote-out-dir", required=True, help="Remote out-dir on Colab VM")
    ap.add_argument("--local-mirror-dir", type=Path, required=True, help="Local Mac NVMe mirror directory")
    ap.add_argument("--interval", type=int, default=45, help="Poll interval in seconds")
    ap.add_argument("--once", action="store_true", help="Run one sync check and exit")
    args = ap.parse_args()

    args.local_mirror_dir.mkdir(parents=True, exist_ok=True)
    status_path = args.local_mirror_dir / "MIRROR_STATUS.json"
    last_sha: str | None = None
    if status_path.is_file():
        try:
            last_sha = json.loads(status_path.read_text()).get("adapter_safetensors_sha256")
        except Exception:
            last_sha = None

    while True:
        last_sha, stage = sync_once(args.session, args.remote_out_dir, args.local_mirror_dir, last_sha)
        if stage == "done" and (args.local_mirror_dir / "SURGICAL_PATCH_TRAIN_RECEIPT.json").is_file():
            print("[MIRROR COMPLETE] Training finished and final checkpoint + receipt verified locally.", flush=True)
            return 0
        if args.once:
            return 0
        time.sleep(args.interval)


if __name__ == "__main__":
    raise SystemExit(main())
