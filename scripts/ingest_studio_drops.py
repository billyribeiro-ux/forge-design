#!/usr/bin/env python3
"""1-Command Studio Drop Verifier, Visual Preview Gallery & SFT Corpus Promoter.

Scans `inbox_studio_drops/` inside this repository for any `.svelte`
file or multi-file drop folder, runs the full Dec 2026 verification gate:
  - `design_hygiene_gate` (world-parameterized)
  - `svelte/compiler`, `vp check`, `tsc --noEmit`, `vp build`
  - Live headless Chromium (`1440x900` desktop + `780x1688` mobile dsf=2 + `1200x675` 2x3 motion contact sheet)
  - APCA Lc (>=60 body / >=45 H1), loaded fonts, strobe check, 0 leaked RAFs/WebGL contexts, reduced-motion parity
  - Real 768-dim DINOv2-small `DiversityFirewall` (`<= 0.88` intra, `<= 0.84` slop)
  - `LeakageFirewall` (439 frozen benchmark entries + fail-closed Arena entity blocklist)

Emits `inbox_studio_drops/_gallery/index.html` + `INGEST_RECEIPT.json` and promotes
every passing drop into `lanes/studio_drops_promoted.jsonl` (idempotent by SHA-256).
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import html
import json
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
INBOX_DIR = ROOT / "inbox_studio_drops"
GALLERY_DIR = INBOX_DIR / "_gallery"
PROMOTED_JSONL = ROOT / "lanes" / "studio_drops_promoted.jsonl"

sys.path.insert(0, str(ROOT / "config"))
sys.path.insert(0, str(ROOT / "verifiers"))
sys.path.insert(0, str(ROOT / "pipeline"))

from visual_kinematics_verifier import verify_candidate  # noqa: E402
from diversity_firewall import DiversityFirewall  # noqa: E402
from forge_tools_schema import build_manifesto_think, wrap_agentic_row, wrap_single_shot_row  # noqa: E402
from run_wave1 import _build_leakage_firewall  # noqa: E402


def _discover_drops(inbox: Path) -> list[tuple[str, dict[str, str], dict[str, Any]]]:
    drops: list[tuple[str, dict[str, str], dict[str, Any]]] = []
    if not inbox.is_dir():
        return drops
    for entry in sorted(inbox.iterdir()):
        if entry.name.startswith(("_", ".")) or entry.name == "README.md":
            continue
        if entry.is_file() and entry.suffix == ".svelte":
            drop_id = entry.stem
            meta_p = entry.with_suffix(".meta.json")
            meta = json.loads(meta_p.read_text()) if meta_p.is_file() else {}
            drops.append((drop_id, {"src/App.svelte": entry.read_text(encoding="utf-8")}, meta))
        elif entry.is_dir():
            files: dict[str, str] = {}
            meta_p = entry / "meta.json"
            meta = json.loads(meta_p.read_text()) if meta_p.is_file() else {}
            for f in sorted(entry.rglob("*")):
                if not f.is_file() or f.name == "meta.json" or f.name.startswith("."):
                    continue
                if f.suffix not in {".svelte", ".ts", ".css", ".glsl", ".wgsl", ".svg", ".json"}:
                    continue
                rel = str(f.relative_to(entry))
                if rel == "App.svelte":
                    rel = "src/App.svelte"
                elif not rel.startswith("src/"):
                    rel = f"src/{rel}"
                files[rel] = f.read_text(encoding="utf-8")
            if "src/App.svelte" in files:
                drops.append((entry.name, files, meta))
    return drops


def _render_gallery_html(records: list[dict[str, Any]]) -> str:
    cards = []
    for r in records:
        badge_cls = "pass" if r["promoted"] else "fail"
        badge_txt = "PROMOTED" if r["promoted"] else "REJECTED"
        reasons = ", ".join(r.get("failure_reasons", [])) or "All Wave 0 + DINOv2 + Leakage gates passed"
        rt = r.get("runtime") or {}
        div = r.get("diversity") or {}
        did = html.escape(r["drop_id"])
        img_block = ""
        if r.get("has_images"):
            img_block = (
                f'<div class="imgs">'
                f'<figure><img src="{did}/desktop_1440x900.png" alt="Desktop 1440x900"><figcaption>Desktop 1440×900</figcaption></figure>'
                f'<figure><img src="{did}/mobile_780x1688.png" alt="Mobile 780x1688"><figcaption>Mobile 780×1688 (dsf=2)</figcaption></figure>'
                f'<figure><img src="{did}/motion_contact_sheet_2x3.png" alt="2x3 Motion Sheet"><figcaption>2×3 Motion Sheet (1200×675)</figcaption></figure>'
                f'</div>'
            )
        cards.append(
            f'<article class="card">'
            f'<header><h2>{did}</h2><span class="badge {badge_cls}">{badge_txt}</span></header>'
            f'<p class="meta">Lane: {html.escape(str(r["lane"]))} · World: {html.escape(str(r["world"]))} · Tier: {html.escape(str(r["tier"]))} · SHA: <code>{r["sha256"][:12]}</code></p>'
            f'<p class="metrics">H1/Body: {rt.get("h1_body_ratio", 0):.2f}× · APCA body/H1: {rt.get("apca_lc_body", 0):.1f}/{rt.get("apca_lc_h1", 0):.1f} · Δt: {rt.get("delta_time", 0):.4f} · RAF/GL leaks: {rt.get("leaked_rafs_after_unmount", 0)}/{rt.get("leaked_webgl_contexts", 0)} · DINOv2 intra/slop: {div.get("max_intra_cosine", "-")}/{div.get("slop_centroid_similarity", "-")}</p>'
            f'<p class="reason">{html.escape(reasons)}</p>'
            f'{img_block}</article>'
        )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Forge-Design-27B Studio Drops Gallery</title>
<style>
  body{{margin:0;padding:2rem;background:#111317;color:#eef1f6;font-family:system-ui,-apple-system,sans-serif;}}
  h1{{margin:0 0 .5rem;font-size:1.8rem;}} .sub{{color:#9aa3b2;margin:0 0 2rem;}}
  .card{{background:#191d24;border:1px solid #2a303c;border-radius:10px;padding:1.25rem;margin-bottom:1.5rem;}}
  .card header{{display:flex;justify-content:space-between;align-items:center;gap:1rem;}}
  .card h2{{margin:0;font-size:1.15rem;}}
  .badge{{padding:.25rem .65rem;border-radius:6px;font-size:.78rem;font-weight:700;}}
  .badge.pass{{background:#143d2b;color:#4be384;}} .badge.fail{{background:#42181d;color:#ff7b89;}}
  .meta,.metrics,.reason{{margin:.45rem 0;font-size:.88rem;color:#c3cad6;}}
  .imgs{{display:grid;grid-template-columns:2fr 1fr 2fr;gap:1rem;margin-top:1rem;}}
  figure{{margin:0;background:#0e1015;padding:.5rem;border-radius:6px;}}
  img{{width:100%;height:auto;display:block;border-radius:4px;}}
  figcaption{{margin-top:.4rem;font-size:.75rem;color:#9aa3b2;text-align:center;}}
</style></head><body>
<h1>Forge-Design-27B · Studio Drops Preview Gallery</h1>
<p class="sub">Generated {datetime.datetime.now(datetime.timezone.utc).isoformat()} · {sum(1 for r in records if r['promoted'])}/{len(records)} promoted</p>
{''.join(cards) if cards else '<p>No drops found in inbox_studio_drops/. Add a .svelte file or folder and re-run scripts/ingest_studio_drops.py.</p>'}
</body></html>"""


def ingest(inbox: Path = INBOX_DIR) -> dict[str, Any]:
    GALLERY_DIR.mkdir(parents=True, exist_ok=True)
    PROMOTED_JSONL.parent.mkdir(parents=True, exist_ok=True)
    worlds = {w["id"]: w for w in json.loads((ROOT / "config" / "aesthetic_worlds_30.json").read_text())["worlds"]}
    leak_fw = _build_leakage_firewall()
    slop_path = ROOT / "data" / "slop_centroid_bank" / "slop_centroids.json"
    div_fw = DiversityFirewall(max_intra_cosine=0.88, max_slop_cosine=0.84, slop_centroid_path=slop_path)

    # Preload any existing corpus vectors for global DINOv2 uniqueness
    vec_file = ROOT / "data" / "wave1_buckets" / "bucket_patterns_legacy_vecs.json"
    if vec_file.is_file():
        for it in json.loads(vec_file.read_text()).get("vectors", []):
            div_fw.accepted.append((it["id"], it["vec"]))

    existing_shas: set[str] = set()
    if PROMOTED_JSONL.is_file():
        for line in PROMOTED_JSONL.read_text().splitlines():
            if line.strip():
                s = json.loads(line).get("meta", {}).get("drop_sha256")
                if s:
                    existing_shas.add(s)

    cached_by_sha: dict[str, dict[str, Any]] = {}
    receipt_path = GALLERY_DIR / "INGEST_RECEIPT.json"
    if receipt_path.is_file():
        try:
            for rec in json.loads(receipt_path.read_text()).get("records", []):
                rsha = rec.get("sha256") or rec.get("drop_sha256")
                if rsha:
                    cached_by_sha[rsha] = rec
        except Exception:
            pass

    drops = _discover_drops(inbox)
    records: list[dict[str, Any]] = []
    promoted_new = 0

    for drop_id, files, meta in drops:
        drop_sha = hashlib.sha256(json.dumps(files, sort_keys=True).encode("utf-8")).hexdigest()
        world_id = str(meta.get("aesthetic_world", "W01_kyoto_washi_sumi"))
        tier = str(meta.get("motion_tier", "T1"))
        lane = str(meta.get("lane", "D1"))
        save_dir = GALLERY_DIR / drop_id
        desk_png = save_dir / "desktop_1440x900.png"

        if drop_sha in cached_by_sha and (desk_png.is_file() or not cached_by_sha[drop_sha].get("promoted")):
            cached = cached_by_sha[drop_sha]
            if cached.get("promoted") and desk_png.is_file():
                div_fw.evaluate(f"drop_{drop_id}", desk_png, register_if_ok=True)
            records.append(cached)
            continue

        try:
            res = verify_candidate(files, aesthetic_world=world_id, motion_tier=tier, save_artifacts_dir=str(save_dir))
        except Exception as exc:
            res = {"passed": False, "failure_reasons": [f"verifier_exception:{type(exc).__name__}:{str(exc)[:200]}"], "metrics": {}}
        reasons = list(res.get("failure_reasons", []))
        has_images = desk_png.is_file()
        div_res: dict[str, Any] = {}
        if res["passed"] and has_images:
            div_res = div_fw.evaluate(f"drop_{drop_id}", desk_png, register_if_ok=True)
            if not div_res["passed"]:
                reasons.extend(div_res["failure_reasons"])

        w = worlds.get(world_id, next(iter(worlds.values())))
        prompt = str(meta.get("prompt", f"Build a verified studio Svelte 5.64.0 + Native OKLCH CSS experience for `{drop_id}` in {w['label']} (Tier {tier})."))
        think = build_manifesto_think(
            world_label=w["label"],
            motion_tier=tier,
            palette={"bg": w["bg_oklch"], "surface": w["surface_oklch"], "ink": w["ink_oklch"], "accent": w["accent_oklch"]},
            fonts={"display": w["display_font"], "body": w["body_font"], "mono": w["mono_font"]},
            signature_detail=f"hand-curated studio drop `{drop_id}`",
            mobile_plan="responsive 390px layout verified at dsf=2 (780x1688)",
            disposal_plan="clean Svelte 5 $effect teardown with 0 leaked RAFs and WebGL contexts",
            seed=int(drop_sha[:8], 16),
        )
        row_meta = {
            "source": "inbox_studio_drop",
            "drop_id": drop_id,
            "drop_sha256": drop_sha,
            "aesthetic_world": world_id,
            "mode": w["mode"],
            "motion_tier": tier,
            "dinov2_slop_sim": div_res.get("slop_centroid_similarity"),
            "dinov2_intra_sim": div_res.get("max_intra_cosine"),
        }
        summary = f"Built and verified studio drop `{drop_id}` in Svelte 5.64.0 + Native OKLCH CSS with 0 errors, APCA Lc >= 60, 0px overflow, and 0 leaked RAFs/contexts."
        wrapped = (
            wrap_agentic_row(f"drop_{drop_id}_{drop_sha[:8]}", lane, "studio_drop", prompt, think, files, res.get("runtime") or {}, summary, row_meta)
            if meta.get("interaction_mode", "agentic_tool_loop") != "single_shot"
            else wrap_single_shot_row(f"drop_{drop_id}_{drop_sha[:8]}", lane, "studio_drop", prompt, think, files, summary, row_meta)
        )
        if not reasons:
            lres = leak_fw.check_corpus([wrapped], check_intra_clones=False)
            if not lres["passed"]:
                reasons.append("leakage_firewall_failed")

        promoted = len(reasons) == 0
        if promoted and drop_sha not in existing_shas:
            with PROMOTED_JSONL.open("a", encoding="utf-8") as f:
                f.write(json.dumps(wrapped, ensure_ascii=False) + "\n")
            existing_shas.add(drop_sha)
            promoted_new += 1

        records.append({
            "drop_id": drop_id,
            "sha256": drop_sha,
            "lane": lane,
            "world": world_id,
            "tier": tier,
            "promoted": promoted,
            "failure_reasons": reasons,
            "has_images": has_images,
            "runtime": res.get("runtime"),
            "diversity": div_res,
        })

    (GALLERY_DIR / "index.html").write_text(_render_gallery_html(records), encoding="utf-8")
    receipt = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "scanned": len(drops),
        "promoted_total_this_run": sum(1 for r in records if r["promoted"]),
        "promoted_newly_appended": promoted_new,
        "promoted_jsonl": str(PROMOTED_JSONL),
        "gallery_html": str(GALLERY_DIR / "index.html"),
        "records": records,
    }
    (GALLERY_DIR / "INGEST_RECEIPT.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(f"[ingest_studio_drops] Scanned {len(drops)} drops | Promoted {receipt['promoted_total_this_run']} ({promoted_new} new) | Gallery: {GALLERY_DIR / 'index.html'}")
    return receipt


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--inbox", type=Path, default=INBOX_DIR)
    args = ap.parse_args()
    ingest(args.inbox)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
