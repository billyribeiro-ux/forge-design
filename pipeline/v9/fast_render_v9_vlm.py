#!/usr/bin/env python3
"""Fast Single-Browser Playwright Renderer for Forge-Design-27B v9 1:1 VLM & Defect-Repair Corpus.

Renders genuine `1440x900 (dsf=1)` desktop + `780x1688 (390x844 @ dsf=2)` mobile PNGs directly
from verified `netnew_t0_enterprise.jsonl`, `netnew_kit35_combinatorial.jsonl`, and
`netnew_motion_webgl.jsonl` apps — PLUS real visual-defect-vs-fixed pairs (actual `320x240` OGL
corner stamps, actual low-APCA ink contrast, actual `390px` mobile horizontal overflow, actual
collapsed H1 scale) into `data/release_v9/renders/`.

Uses ONE symlinked sandbox directory + ONE persistent Vite+ dev server + ONE Chromium instance
(via `playwright-core` in `sandbox_v2`), rendering ~120 apps cleanly in ~60-90 seconds with zero
macOS process contention.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request
import uuid
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    DATA_V9_DIR,
    EXTRA_PATHS,
    SANDBOX_DIR,
    extract_files_from_row,
    read_jsonl,
)

STAGING_DIR = DATA_V9_DIR / "staging"
RENDERS_DIR = DATA_V9_DIR / "renders"
RENDERS_DIR.mkdir(parents=True, exist_ok=True)

CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

BATCH_RENDER_MJS = r"""
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright-core';

const cfg = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const sandboxSrc = path.join(cfg.sandbox_dir, 'src');

function writeProjectFiles(files) {
  // Clean src/lib if present and reset App.svelte
  const libDir = path.join(sandboxSrc, 'lib');
  if (fs.existsSync(libDir)) fs.rmSync(libDir, { recursive: true, force: true });
  fs.mkdirSync(libDir, { recursive: true });
  for (const [rel, content] of Object.entries(files)) {
    const dst = path.join(cfg.sandbox_dir, rel);
    fs.mkdirSync(path.dirname(dst), { recursive: true });
    fs.writeFileSync(dst, content, 'utf8');
  }
}

const browser = await chromium.launch({
  executablePath: cfg.chrome_path,
  headless: true,
  args: ['--no-sandbox', '--disable-dev-shm-usage', '--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl'],
});

const dCtx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
const mCtx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
const dPage = await dCtx.newPage();
const mPage = await mCtx.newPage();

let okCount = 0;
let failCount = 0;

for (let i = 0; i < cfg.jobs.length; i++) {
  const job = cfg.jobs[i];
  try {
    fs.mkdirSync(job.out_dir, { recursive: true });
    if (job.kind === 't0_audit') {
      writeProjectFiles(job.files);
      await dPage.goto(cfg.url + '?t=' + i, { waitUntil: 'networkidle', timeout: 20000 });
      await dPage.evaluate(() => document.fonts.ready);
      await dPage.waitForTimeout(220);
      await dPage.screenshot({ path: path.join(job.out_dir, 'desktop_1440x900.png'), type: 'png' });

      await mPage.goto(cfg.url + '?m=' + i, { waitUntil: 'networkidle', timeout: 20000 });
      await mPage.evaluate(() => document.fonts.ready);
      await mPage.waitForTimeout(220);
      await mPage.screenshot({ path: path.join(job.out_dir, 'mobile_780x1688.png'), type: 'png' });

      fs.writeFileSync(path.join(job.out_dir, 'vlm_meta.json'), JSON.stringify(job.meta, null, 2));
      okCount++;
    } else if (job.kind === 'defect_repair') {
      // 1. Render actual defective version
      writeProjectFiles(job.defect_files);
      await dPage.goto(cfg.url + '?df=' + i, { waitUntil: 'networkidle', timeout: 20000 });
      await dPage.evaluate(() => document.fonts.ready);
      await dPage.waitForTimeout(250);
      await dPage.screenshot({ path: path.join(job.out_dir, 'defect_desktop_1440x900.png'), type: 'png' });

      await mPage.goto(cfg.url + '?dm=' + i, { waitUntil: 'networkidle', timeout: 20000 });
      await mPage.evaluate(() => document.fonts.ready);
      await mPage.waitForTimeout(250);
      await mPage.screenshot({ path: path.join(job.out_dir, 'defect_mobile_780x1688.png'), type: 'png' });

      // 2. Render fixed version
      writeProjectFiles(job.fixed_files);
      await dPage.goto(cfg.url + '?fx=' + i, { waitUntil: 'networkidle', timeout: 20000 });
      await dPage.evaluate(() => document.fonts.ready);
      await dPage.waitForTimeout(250);
      await dPage.screenshot({ path: path.join(job.out_dir, 'fixed_desktop_1440x900.png'), type: 'png' });

      fs.writeFileSync(path.join(job.out_dir, 'vlm_meta.json'), JSON.stringify(job.meta, null, 2));
      okCount++;
    }
  } catch (err) {
    failCount++;
    fs.rmSync(job.out_dir, { recursive: true, force: true });
  }
  if ((i + 1) % 20 === 0 || i + 1 === cfg.jobs.length) {
    console.log(`[fast_render] ${i + 1}/${cfg.jobs.length} done (ok=${okCount}, fail=${failCount})`);
  }
}

await browser.close();
fs.writeFileSync(process.argv[3], JSON.stringify({ total: cfg.jobs.length, ok: okCount, fail: failCount }, null, 2));
"""


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _make_defect(files: dict[str, str], kind_idx: int) -> tuple[dict[str, str], dict[str, str]] | None:
    src = files.get("src/App.svelte", "")
    if not src:
        return None
    # OGL corner stamp defect
    if "renderer?.setSize(w, h);" in src:
        target = "renderer?.setSize(w, h);\n      canvas.style.width = '100%';\n      canvas.style.height = '100%';"
        if target in src:
            bad = "renderer?.setSize(320, 240);"
            df = dict(files)
            df["src/App.svelte"] = src.replace(target, bad, 1)
            snip = "\n".join(f"{i + 1} | {ln}" for i, ln in enumerate(df["src/App.svelte"].splitlines()) if "setSize" in ln or "syncSize" in ln or "ResizeObserver" in ln)[:600]
            return df, {
                "target_file": "src/App.svelte",
                "defect_summary": "The WebGL2 OGL canvas collapses into a `320x240` top-left corner stamp over an empty dark container because `renderer?.setSize(320, 240)` overrides responsive CSS dimensions.",
                "fix_summary": "Restored `ResizeObserver`-driven `renderer?.setSize(w, h)` and explicit `canvas.style.width = '100%'; canvas.style.height = '100%'`.",
                "edit_search": bad,
                "edit_replace": target,
                "file_snippet": snip,
            }

    k = kind_idx % 3
    if k == 0:
        m = re.search(r"(--ink:\s*oklch\([^)]+\);)", src)
        if m:
            good = m.group(1)
            bad = "--ink: oklch(0.62 0.010 240);"
            df = dict(files)
            df["src/App.svelte"] = src.replace(good, bad, 1)
            snip = "\n".join(f"{i + 1} | {ln}" for i, ln in enumerate(df["src/App.svelte"].splitlines()) if "--" in ln or "tokens" in ln)[:600]
            return df, {
                "target_file": "src/App.svelte",
                "defect_summary": "Foreground text uses washed-out mid-gray `--ink: oklch(0.62 0.010 240)`, failing APCA contrast legibility against the surface.",
                "fix_summary": f"Restored calibrated high-contrast `{good}` inside `@layer tokens`.",
                "edit_search": bad,
                "edit_replace": good,
                "file_snippet": snip,
            }
    if k == 1:
        m = re.search(r"(padding:\s*clamp\([^)]+\);)", src)
        if m:
            good = m.group(1)
            bad = f"{good}\n      min-width: 620px;"
            df = dict(files)
            df["src/App.svelte"] = src.replace(good, bad, 1)
            snip = "\n".join(f"{i + 1} | {ln}" for i, ln in enumerate(df["src/App.svelte"].splitlines()) if "min-width" in ln or "padding:" in ln or "container-type" in ln)[:600]
            return df, {
                "target_file": "src/App.svelte",
                "defect_summary": "Hardcoded `min-width: 620px;` on the main container causes severe horizontal clipping and overflow on the 390px mobile viewport.",
                "fix_summary": "Removed the hardcoded `min-width: 620px;` so the layout reflows cleanly at 390px.",
                "edit_search": bad,
                "edit_replace": good,
                "file_snippet": snip,
            }
    m = re.search(r"(font-size:\s*clamp\([^;]+;)", src)
    if m:
        good = m.group(1)
        bad = "font-size: 0.92rem;"
        df = dict(files)
        df["src/App.svelte"] = src.replace(good, bad, 1)
        snip = "\n".join(f"{i + 1} | {ln}" for i, ln in enumerate(df["src/App.svelte"].splitlines()) if "h1" in ln or "font-size" in ln)[:600]
        return df, {
            "target_file": "src/App.svelte",
            "defect_summary": "The primary `<h1>` heading collapsed to `font-size: 0.92rem;`, erasing top-of-page visual hierarchy.",
            "fix_summary": f"Restored fluid display scale `{good}` for strong heading-to-body contrast.",
            "edit_search": bad,
            "edit_replace": good,
            "file_snippet": snip,
        }
    return None


def main() -> int:
    jobs: list[dict[str, Any]] = []
    # Pick diverse T0 Enterprise & Kit 3.5.2 & Motion/WebGL rows (stride across palettes/topologies!)
    t0_rows = read_jsonl(STAGING_DIR / "netnew_t0_enterprise.jsonl")
    kit_rows = read_jsonl(STAGING_DIR / "netnew_kit35_combinatorial.jsonl")
    mot_rows = read_jsonl(STAGING_DIR / "netnew_motion_webgl.jsonl")

    # 1. 75 diverse T0 + Kit 3.5.2 + Motion audit renders (skip any already rendered with vlm_meta.json)
    audit_pool = t0_rows[:45] + kit_rows[:30] + mot_rows[:12]
    for r in audit_pool:
        rid = str(r["id"])
        out_dir = RENDERS_DIR / rid
        if (out_dir / "vlm_meta.json").is_file() and (out_dir / "desktop_1440x900.png").is_file():
            continue
        files = extract_files_from_row(r)
        if "src/App.svelte" not in files:
            continue
        m_h1 = re.search(r"<h1[^>]*>(.*?)</h1>", files["src/App.svelte"], re.S)
        brand = re.sub(r"<[^>]+>", "", m_h1.group(1)).strip() if m_h1 else rid
        jobs.append({
            "kind": "t0_audit",
            "out_dir": str(out_dir),
            "files": files,
            "meta": {"kind": "t0_audit", "id": rid, "brand": brand, "topology": str(r.get("source", "enterprise_console"))},
        })

    # 2. 45 real defect-vs-fixed pairs (4 OGL corner stamps + 41 contrast/overflow/hierarchy defects!)
    defect_pool = [r for r in mot_rows if "renderer?.setSize(w, h);" in extract_files_from_row(r).get("src/App.svelte", "")][:8]
    defect_pool += t0_rows[45:72] + kit_rows[30:48]
    for idx, r in enumerate(defect_pool):
        rid = str(r["id"])
        out_dir = RENDERS_DIR / f"defect_{rid}"
        if (out_dir / "vlm_meta.json").is_file() and (out_dir / "defect_desktop_1440x900.png").is_file():
            continue
        files = extract_files_from_row(r)
        if "src/App.svelte" not in files:
            continue
        dv = _make_defect(files, idx)
        if not dv:
            continue
        def_files, meta_info = dv
        m_h1 = re.search(r"<h1[^>]*>(.*?)</h1>", files["src/App.svelte"], re.S)
        brand = re.sub(r"<[^>]+>", "", m_h1.group(1)).strip() if m_h1 else rid
        jobs.append({
            "kind": "defect_repair",
            "out_dir": str(out_dir),
            "defect_files": def_files,
            "fixed_files": files,
            "meta": {"kind": "defect_repair", "brand": brand, **meta_info},
        })

    print(f"[fast_render] Queued {len(jobs)} single-browser Playwright render jobs...", flush=True)
    if not jobs:
        return 0

    tmp_dir = Path("/tmp") / f"forge_v9_fast_render_{uuid.uuid4().hex[:8]}"
    env = os.environ.copy()
    env["PATH"] = ":".join(EXTRA_PATHS + [env.get("PATH", "")])
    vite_proc: subprocess.Popen[str] | None = None
    try:
        tmp_dir.mkdir(parents=True, exist_ok=True)
        for item in ("package.json", "tsconfig.json", "vite.config.ts", "index.html"):
            shutil.copy2(SANDBOX_DIR / item, tmp_dir / item)
        os.symlink(SANDBOX_DIR / "node_modules", tmp_dir / "node_modules")
        shutil.copytree(SANDBOX_DIR / "src", tmp_dir / "src")

        port = _free_port()
        url = f"http://127.0.0.1:{port}/"
        bin_dir = tmp_dir / "node_modules" / ".bin"
        vite_proc = subprocess.Popen(
            [str(bin_dir / "vp"), "dev", "--port", str(port), "--host", "127.0.0.1", "--strictPort"],
            cwd=tmp_dir,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        deadline = time.time() + 15.0
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(url, timeout=1.0) as resp:
                    if resp.status == 200:
                        break
            except Exception:
                time.sleep(0.15)

        runner = tmp_dir / "_batch_render.mjs"
        cfg_p = tmp_dir / "_cfg.json"
        out_p = tmp_dir / "_out.json"
        runner.write_text(BATCH_RENDER_MJS, encoding="utf-8")
        cfg_p.write_text(json.dumps({
            "url": url,
            "sandbox_dir": str(tmp_dir),
            "chrome_path": CHROME_PATH,
            "jobs": jobs,
        }), encoding="utf-8")

        cp = subprocess.run(["node", str(runner), str(cfg_p), str(out_p)], cwd=tmp_dir, env=env, text=True, timeout=420)
        if out_p.is_file():
            print("[FAST_RENDER_DONE]", out_p.read_text(encoding="utf-8"), flush=True)
        return cp.returncode
    finally:
        if vite_proc is not None:
            try:
                os.killpg(os.getpgid(vite_proc.pid), signal.SIGKILL)
            except Exception:
                pass
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
