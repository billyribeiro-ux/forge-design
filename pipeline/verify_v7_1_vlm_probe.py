#!/usr/bin/env python3
"""Live RGB Screenshot VLM Probe for `forge-design-27b-v7_1-6bit-mtp-vision`."""
from __future__ import annotations

import argparse
import base64
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
sys.path.insert(0, str(ROOT / "evals"))
from run_promotion_suite import call_omlx  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8124/v1")
    ap.add_argument("--model", default="forge-design-27b-v7_1-6bit-mtp-vision")
    ap.add_argument("--max-images", type=int, default=3)
    ap.add_argument("--out", type=Path, default=ROOT / "exports" / "release_v7_1_run" / "vlm_probe_v7_1.json")
    args = ap.parse_args()

    imgs = sorted((ROOT / "data").rglob("*.png"))[: args.max_images]
    assert imgs, "No PNG screenshots found under data/"

    results = []
    for img_path in imgs:
        b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                    {
                        "type": "text",
                        "text": (
                            "Inspect this UI screenshot. Identify concrete visual hierarchy, typography, "
                            "contrast/OKLCH palette, and layout spacing observations in 3 concise bullets."
                        ),
                    },
                ],
            }
        ]
        resp = call_omlx(args.base_url, args.model, messages, max_tokens=768, timeout=180)
        txt = (resp["choices"][0]["message"].get("content") or "").strip()
        low = txt.lower()
        hits = sum(
            1
            for kw_group in (
                ("hierarchy", "heading", "h1", "focal", "scale", "title"),
                ("font", "typography", "type", "serif", "sans", "mono", "weight"),
                ("contrast", "color", "palette", "oklch", "legib", "dark", "light"),
                ("spacing", "grid", "align", "margin", "padding", "layout", "overflow"),
            )
            if any(k in low for k in kw_group)
        )
        score = round(hits / 4.0, 4)
        results.append({
            "image": str(img_path),
            "score": score,
            "elapsed_s": resp.get("_client_elapsed_s"),
            "response_preview": txt[:360],
        })
        print(f"[VLM-PROBE] {img_path.name}: score={score} ({resp.get('_client_elapsed_s')}s)", flush=True)

    mean_score = round(sum(r["score"] for r in results) / len(results), 4)
    passed = mean_score >= 0.75 and all(len(r["response_preview"]) > 40 for r in results)
    doc = {
        "schema": "forge-design-v7_1-vlm-probe-v1",
        "model": args.model,
        "base_url": args.base_url,
        "images_tested": len(results),
        "mean_score": mean_score,
        "passed": passed,
        "results": results,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    print(f"[VLM-PROBE-DONE] mean_score={mean_score} passed={passed}", flush=True)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
