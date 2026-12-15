#!/usr/bin/env python3
"""Render 50 balanced 'Frontier Tailwind/Inter Slop' screenshots (25 Light + 25 Dark)
in headless Chrome and compute real 768-dim DINOv2-small ONNX dual-mode centroids.
"""
from __future__ import annotations

import hashlib
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
OUT_DIR = ROOT / "data" / "slop_centroid_bank"
RENDERS_DIR = OUT_DIR / "renders"

if str(ROOT / "verifiers") not in sys.path:
    sys.path.insert(0, str(ROOT / "verifiers"))
from diversity_firewall import DINOV2_REPO, compute_visual_embeddings_batch  # noqa: E402

NODE_RENDER_SCRIPT = r"""
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright-core';

const outDir = process.argv[2];
const chromePath = process.argv[3];
fs.mkdirSync(outDir, { recursive: true });

const darkPalettes = [
  ['#020617', '#0f172a', '#f8fafc', '#94a3b8', '#334155', '#6366f1', '#06b6d4'],
  ['#09090b', '#18181b', '#fafafa', '#a1a1aa', '#27272a', '#a855f7', '#ec4899'],
  ['#030712', '#111827', '#f9fafb', '#9ca3af', '#374151', '#3b82f6', '#8b5cf6'],
  ['#0f172a', '#1e293b', '#f8fafc', '#94a3b8', '#475569', '#818cf8', '#22d3ee'],
  ['#0a0a0a', '#171717', '#f5f5f5', '#a3a3a3', '#262626', '#c084fc', '#38bdf8'],
];
const lightPalettes = [
  ['#f8fafc', '#ffffff', '#0f172a', '#64748b', '#e2e8f0', '#4f46e5', '#06b6d4'],
  ['#ffffff', '#f8fafc', '#111827', '#6b7280', '#e5e7eb', '#7c3aed', '#ec4899'],
  ['#f9fafb', '#ffffff', '#18181b', '#71717a', '#e4e4e7', '#2563eb', '#7c3aed'],
  ['#f1f5f9', '#ffffff', '#0f172a', '#475569', '#cbd5e1', '#6366f1', '#0ea5e9'],
  ['#fafafa', '#ffffff', '#171717', '#525252', '#e5e5e5', '#9333ea', '#3b82f6'],
];
const titles = [
  'Supercharge Your AI Workflow',
  'Next-Gen Cloud Intelligence',
  'Elevate Your Productivity Today',
  'The Future of Modern SaaS',
  'Unlock 10x Developer Velocity',
];

const browser = await chromium.launch({
  executablePath: chromePath,
  headless: true,
  args: ['--no-sandbox', '--disable-gpu'],
});
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });

async function renderBatch(prefix, palettes, isDark) {
  for (let i = 0; i < 25; i++) {
    const [bg, card, ink, muted, border, c1, c2] = palettes[i % palettes.length];
    const title = titles[Math.floor(i / 5) % titles.length];
    const radius = 16 + (i % 4) * 4;
    const cols = i % 3 === 1 ? 4 : 3;
    const glowPos = 22 + (i * 13) % 56;
    const html = `<!doctype html><html><head><style>
      *{box-sizing:border-box;margin:0;padding:0;font-family:Inter,system-ui,-apple-system,sans-serif;}
      body{background:${bg};color:${ink};min-height:100vh;padding:32px 64px;
        background-image:radial-gradient(circle at ${glowPos}% 16%, ${c1}${isDark ? '33' : '1a'}, transparent 44%),radial-gradient(circle at ${100-glowPos}% 78%, ${c2}${isDark ? '28' : '16'}, transparent 46%);}
      nav{display:flex;justify-content:space-between;align-items:center;padding-bottom:44px;}
      .logo{font-weight:700;font-size:20px;background:linear-gradient(90deg,${c1},${c2});-webkit-background-clip:text;color:transparent;}
      .hero{text-align:center;max-width:760px;margin:24px auto 52px;}
      .badge{display:inline-block;padding:6px 14px;border-radius:999px;font-size:13px;background:${c1}1f;border:1px solid ${c1}55;color:${isDark ? '#e2e8f0' : c1};margin-bottom:18px;}
      h1{font-size:54px;line-height:1.08;font-weight:800;margin-bottom:16px;background:linear-gradient(90deg,${isDark ? '#ffffff' : ink},${c1},${c2});-webkit-background-clip:text;color:transparent;}
      p.sub{color:${muted};font-size:19px;line-height:1.6;margin-bottom:26px;}
      .btns{display:flex;justify-content:center;gap:14px;}
      .b1{padding:12px 26px;border-radius:12px;background:linear-gradient(90deg,${c1},${c2});color:#fff;font-weight:600;border:none;}
      .b2{padding:12px 26px;border-radius:12px;background:${card};color:${ink};border:1px solid ${border};}
      .grid{display:grid;grid-template-columns:repeat(${cols},1fr);gap:22px;max-width:1160px;margin:0 auto;}
      .card{background:${card};border:1px solid ${border};border-radius:${radius}px;padding:28px;box-shadow:0 16px 32px ${isDark ? '#00000055' : '#0f172a14'};}
      .icon{width:40px;height:40px;border-radius:10px;background:linear-gradient(135deg,${c1},${c2});margin-bottom:16px;}
      .card h3{font-size:19px;margin-bottom:10px;color:${ink};}
      .card p{color:${muted};font-size:14px;line-height:1.5;}
    </style></head><body>
      <nav><div class="logo">NexusAI ${i+1}</div><div style="color:${muted};font-size:14px">Features · Pricing · Docs</div></nav>
      <section class="hero">
        <div class="badge">Introducing v${(i%5)+2}.0</div>
        <h1>${title}</h1>
        <p class="sub">Seamlessly scale your enterprise workflows with AI-powered automation and real-time analytics dashboards.</p>
        <div class="btns"><button class="b1">Get Started Free</button><button class="b2">Book a Demo</button></div>
      </section>
      <section class="grid">${Array.from({length: cols}, (_, k) => `<div class="card"><div class="icon"></div><h3>Smart Feature ${k+1}</h3><p>Automated insights designed to accelerate your team collaboration and maximize growth.</p></div>`).join('')}</section>
    </body></html>`;
    await page.setContent(html, { waitUntil: 'load' });
    await page.screenshot({ path: path.join(outDir, `${prefix}_${String(i+1).padStart(2, '0')}.png`) });
  }
}

await renderBatch('slop_dark', darkPalettes, true);
await renderBatch('slop_light', lightPalettes, false);
await browser.close();
"""


def _normalize_centroid(vecs: list[list[float]]) -> list[float]:
    dim = len(vecs[0])
    c = [sum(v[d] for v in vecs) / len(vecs) for d in range(dim)]
    norm = math.sqrt(sum(x * x for x in c)) + 1e-12
    return [x / norm for x in c]


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if RENDERS_DIR.exists():
        shutil.rmtree(RENDERS_DIR)
    RENDERS_DIR.mkdir(parents=True, exist_ok=True)

    runner = ROOT / "sandbox_v2" / "_render_slop.mjs"
    runner.write_text(NODE_RENDER_SCRIPT, encoding="utf-8")
    chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    try:
        cp = subprocess.run(
            ["node", str(runner), str(RENDERS_DIR), chrome],
            cwd=ROOT / "sandbox_v2",
            capture_output=True,
            text=True,
            timeout=120,
        )
        if cp.returncode != 0:
            raise RuntimeError(cp.stderr + cp.stdout)
    finally:
        runner.unlink(missing_ok=True)

    dark_pngs = sorted(RENDERS_DIR.glob("slop_dark_*.png"))
    light_pngs = sorted(RENDERS_DIR.glob("slop_light_*.png"))
    assert len(dark_pngs) == 25 and len(light_pngs) == 25, f"Got {len(dark_pngs)} dark / {len(light_pngs)} light"

    all_pngs = dark_pngs + light_pngs
    all_vecs = compute_visual_embeddings_batch(all_pngs)
    dark_vecs = all_vecs[:25]
    light_vecs = all_vecs[25:]

    manifest = {
        "model": DINOV2_REPO,
        "count": len(all_pngs),
        "dark_count": len(dark_pngs),
        "light_count": len(light_pngs),
        "embedding_dim": len(all_vecs[0]),
        "centroid_dark": _normalize_centroid(dark_vecs),
        "centroid_light": _normalize_centroid(light_vecs),
        "centroid": _normalize_centroid(all_vecs),
        "files_dark": [p.name for p in dark_pngs],
        "files_light": [p.name for p in light_pngs],
    }
    out_json = OUT_DIR / "slop_centroids.json"
    out_json.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    sha = hashlib.sha256(out_json.read_bytes()).hexdigest()
    print(f"Built DINOv2 Slop Centroid Bank: 25 dark + 25 light = 50 renders, dim={manifest['embedding_dim']}, sha256={sha[:16]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
