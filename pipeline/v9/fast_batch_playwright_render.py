#!/usr/bin/env python3
"""Ultra-Fast Single-Browser Playwright Render Factory for `v9` 1:1 Grounded VLM Pool.

Uses ONE symlinked `/tmp` Vite+ dev server + ONE persistent Chromium browser instance to render
`~180` diverse verified apps (`T0_ENTERPRISE`, `SvelteKit 3.5.2`, `Motion/WebGL`) plus `~50` REAL
visual-defect-vs-fixed pairs (`320x240` OGL corner-stamp, low-APCA ink, `390px` mobile overflow,
collapsed heading) at exact contract dimensions (`1440x900 dsf=1` + `780x1688 dsf=2`) in ~60-90s!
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
from common import DATA_V9_DIR, EXTRA_PATHS, REPO_ROOT, SANDBOX_DIR, extract_files_from_row, read_jsonl  # noqa: E402

STAGING_DIR = DATA_V9_DIR / "staging"
RENDERS_DIR = DATA_V9_DIR / "renders"
RENDERS_DIR.mkdir(parents=True, exist_ok=True)

CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

BATCH_RENDER_MJS = r"""
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright-core';

const cfg = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const browser = await chromium.launch({
  executablePath: cfg.chrome_path,
  headless: true,
  args: ['--no-sandbox', '--disable-dev-shm-usage', '--use-gl=angle', '--use-angle=swiftshader'],
});

const deskCtx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
const mobCtx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
const dPage = await deskCtx.newPage();
const mPage = await mobCtx.newPage();

let okCount = 0;
let failCount = 0;

for (const job of cfg.jobs) {
  try {
    // Write files into live Vite workspace
    const libDir = path.join(cfg.work_dir, 'src', 'lib');
    fs.rmSync(libDir, { recursive: true, force: true });
    fs.mkdirSync(libDir, { recursive: true });
    for (const [rel, content] of Object.entries(job.files)) {
      const dst = path.join(cfg.work_dir, rel);
      fs.mkdirSync(path.dirname(dst), { recursive: true });
      fs.writeFileSync(dst, content, 'utf8');
    }

    fs.mkdirSync(job.out_dir, { recursive: true });
    // Navigate fresh to force full Svelte mount + font load
    await dPage.goto(`${cfg.url}?job=${encodeURIComponent(job.id)}&t=${Date.now()}`, { waitUntil: 'networkidle', timeout: 15000 });
    await dPage.evaluate(() => document.fonts.ready);
    await dPage.waitForTimeout(job.wait_ms || 350);
    await dPage.screenshot({ path: path.join(job.out_dir, job.desktop_name || 'desktop_1440x900.png'), type: 'png' });

    if (job.mobile_name) {
      await mPage.goto(`${cfg.url}?job=${encodeURIComponent(job.id)}_m&t=${Date.now()}`, { waitUntil: 'networkidle', timeout: 15000 });
      await mPage.evaluate(() => document.fonts.ready);
      await mPage.waitForTimeout(250);
      await mPage.screenshot({ path: path.join(job.out_dir, job.mobile_name), type: 'png' });
    }
    okCount++;
    if (okCount % 25 === 0) {
      console.log(`[fast_render] ${okCount}/${cfg.jobs.length} rendered`);
    }
  } catch (err) {
    failCount++;
  }
}

await deskCtx.close();
await mobCtx.close();
await browser.close();
console.log(JSON.stringify({ ok: okCount, failed: failCount, total: cfg.jobs.length }));
"""


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _make_defect_spec(files: dict[str, str], brand: str, kind_idx: int) -> tuple[dict[str, str], dict[str, Any]] | None:
    src = files.get("src/App.svelte", "")
    if not src:
        return None
    # OGL corner stamp defect if OGL canvas present!
    ogl_target = "renderer?.setSize(w, h);\n      canvas.style.width = '100%';\n      canvas.style.height = '100%';"
    if ogl_target in src:
        broken = "renderer?.setSize(320, 240);"
        def_files = dict(files)
        def_files["src/App.svelte"] = src.replace(ogl_target, broken, 1)
        lines = def_files["src/App.svelte"].splitlines()
        snip = "\n".join(f"{i + 1} | {ln}" for i, ln in enumerate(lines) if "setSize" in ln or "syncSize" in ln or "ResizeObserver" in ln)[:600]
        return def_files, {
            "kind": "defect_repair",
            "brand": brand,
            "target_file": "src/App.svelte",
            "defect_summary": "WebGL2 OGL canvas collapses into a small 320x240 top-left corner stamp over an empty host container because `renderer?.setSize(320, 240)` overrides CSS width/height.",
            "fix_summary": "Synced `renderer?.setSize(w, h)` to host `clientWidth`/`clientHeight` inside `ResizeObserver` and set `canvas.style.width = '100%'; canvas.style.height = '100%'`.",
            "edit_search": broken,
            "edit_replace": ogl_target,
            "file_snippet": snip,
        }

    k = kind_idx % 3
    if k == 0 and "--ink:" in src:
        m = re.search(r"(--ink:\s*oklch\([^)]+\);)", src)
        if m:
            good = m.group(1)
            bad = "--ink: oklch(0.62 0.010 240);"
            def_files = dict(files)
            def_files["src/App.svelte"] = src.replace(good, bad, 1)
            lines = def_files["src/App.svelte"].splitlines()
            snip = "\n".join(f"{i + 1} | {ln}" for i, ln in enumerate(lines) if "--" in ln or "tokens" in ln)[:600]
            return def_files, {
                "kind": "defect_repair",
                "brand": brand,
                "target_file": "src/App.svelte",
                "defect_summary": "Primary foreground ink uses washed-out `--ink: oklch(0.62 0.010 240)`, failing APCA readability contrast against the background.",
                "fix_summary": f"Restored calibrated high-contrast `{good}` in `@layer tokens`.",
                "edit_search": bad,
                "edit_replace": good,
                "file_snippet": snip,
            }
    if k == 1 and "padding: clamp(" in src:
        m = re.search(r"(padding:\s*clamp\([^)]+\);)", src)
        if m:
            good = m.group(1)
            bad = f"{good}\n      min-width: 580px;"
            def_files = dict(files)
            def_files["src/App.svelte"] = src.replace(good, bad, 1)
            lines = def_files["src/App.svelte"].splitlines()
            snip = "\n".join(f"{i + 1} | {ln}" for i, ln in enumerate(lines) if "padding" in ln or "min-width" in ln)[:600]
            return def_files, {
                "kind": "defect_repair",
                "brand": brand,
                "target_file": "src/App.svelte",
                "defect_summary": "Hardcoded `min-width: 580px;` on the main container causes horizontal overflow and clipping on the 390px mobile viewport.",
                "fix_summary": "Removed the hardcoded `min-width: 580px;` so the layout adapts fluidly to 390px mobile screens.",
                "edit_search": bad,
                "edit_replace": good,
                "file_snippet": snip,
            }
    m = re.search(r"(font-size:\s*clamp\([^;]+;)", src)
    if m:
        good = m.group(1)
        bad = "font-size: 0.92rem;"
        def_files = dict(files)
        def_files["src/App.svelte"] = src.replace(good, bad, 1)
        lines = def_files["src/App.svelte"].splitlines()
        snip = "\n".join(f"{i + 1} | {ln}" for i, ln in enumerate(lines) if "h1" in ln or "font-size" in ln)[:600]
        return def_files, {
            "kind": "defect_repair",
            "brand": brand,
            "target_file": "src/App.svelte",
            "defect_summary": "The primary `<h1>` is collapsed to `font-size: 0.92rem;`, erasing display hierarchy above the fold.",
            "fix_summary": f"Restored fluid display scale `{good}` for clear heading-to-body separation.",
            "edit_search": bad,
            "edit_replace": good,
            "file_snippet": snip,
        }
    return None


def main() -> int:
    t0 = time.perf_counter()
    t0_rows = read_jsonl(STAGING_DIR / "netnew_t0_enterprise.jsonl")
    kit_rows = read_jsonl(STAGING_DIR / "netnew_kit35_combinatorial.jsonl")
    mot_rows = read_jsonl(STAGING_DIR / "netnew_motion_webgl.jsonl")

    jobs: list[dict[str, Any]] = []
    metas_to_write: list[tuple[Path, dict[str, Any]]] = []

    # 1. Clean T0 Enterprise + Kit35 diverse renders (140 apps!)
    for r in (t0_rows[:80] + kit_rows[:60]):
        rid = str(r["id"])
        out_dir = RENDERS_DIR / rid
        files = extract_files_from_row(r)
        if "src/App.svelte" not in files:
            continue
        h1_m = re.search(r"<h1[^>]*>(.*?)</h1>", files["src/App.svelte"], re.S)
        brand = re.sub(r"<[^>]+>", "", h1_m.group(1)).strip() if h1_m else rid
        metas_to_write.append((out_dir / "vlm_meta.json", {"kind": "t0_audit", "id": rid, "brand": brand, "topology": str(r.get("source", "enterprise"))}))
        if (out_dir / "desktop_1440x900.png").is_file() and (out_dir / "mobile_780x1688.png").is_file():
            continue
        jobs.append({
            "id": rid,
            "files": files,
            "out_dir": str(out_dir),
            "desktop_name": "desktop_1440x900.png",
            "mobile_name": "mobile_780x1688.png",
            "wait_ms": 300,
        })

    # 2. Real Visual-Defect-vs-Fixed pairs (from motion OGL + T0 + Kit35 -> 55 pairs!)
    defect_pool = mot_rows[:12] + t0_rows[80:110] + kit_rows[60:80]
    for idx, r in enumerate(defect_pool):
        rid = str(r["id"])
        out_dir = RENDERS_DIR / f"defect_{rid}"
        files = extract_files_from_row(r)
        if "src/App.svelte" not in files:
            continue
        h1_m = re.search(r"<h1[^>]*>(.*?)</h1>", files["src/App.svelte"], re.S)
        brand = re.sub(r"<[^>]+>", "", h1_m.group(1)).strip() if h1_m else rid
        spec = _make_defect_spec(files, brand, idx)
        if not spec:
            continue
        def_files, meta = spec
        metas_to_write.append((out_dir / "vlm_meta.json", meta))
        if (out_dir / "defect_desktop_1440x900.png").is_file() and (out_dir / "fixed_desktop_1440x900.png").is_file():
            continue
        jobs.append({
            "id": f"def_{rid}",
            "files": def_files,
            "out_dir": str(out_dir),
            "desktop_name": "defect_desktop_1440x900.png",
            "mobile_name": "defect_mobile_780x1688.png",
            "wait_ms": 300,
        })
        jobs.append({
            "id": f"fix_{rid}",
            "files": files,
            "out_dir": str(out_dir),
            "desktop_name": "fixed_desktop_1440x900.png",
            "mobile_name": None,
            "wait_ms": 300,
        })

    print(f"[fast_render] Queued {len(jobs)} fast Playwright capture jobs...", flush=True)
    if not jobs:
        print("[fast_render] Nothing new to render.")
        return 0

    work_dir = Path("/tmp") / f"forge_v9_fastrender_{uuid.uuid4().hex[:8]}"
    vite_proc: subprocess.Popen[str] | None = None
    env = os.environ.copy()
    env["PATH"] = ":".join(EXTRA_PATHS + [env.get("PATH", "")])
    try:
        work_dir.mkdir(parents=True, exist_ok=True)
        for item in ("package.json", "tsconfig.json", "vite.config.ts", "index.html"):
            shutil.copy2(SANDBOX_DIR / item, work_dir / item)
        os.symlink(SANDBOX_DIR / "node_modules", work_dir / "node_modules")
        shutil.copytree(SANDBOX_DIR / "src", work_dir / "src")

        port = _free_port()
        url = f"http://127.0.0.1:{port}/"
        bin_dir = work_dir / "node_modules" / ".bin"
        vite_proc = subprocess.Popen(
            [str(bin_dir / "vp"), "dev", "--port", str(port), "--host", "127.0.0.1", "--strictPort"],
            cwd=work_dir,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        deadline = time.time() + 15.0
        ready = False
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(url, timeout=1.0) as resp:
                    if resp.status == 200:
                        ready = True
                        break
            except Exception:
                time.sleep(0.15)
        if not ready:
            raise RuntimeError("Vite+ dev server failed to start")

        runner_js = work_dir / "_batch_render.mjs"
        cfg_json = work_dir / "_batch_cfg.json"
        runner_js.write_text(BATCH_RENDER_MJS, encoding="utf-8")
        cfg_json.write_text(json.dumps({
            "url": url,
            "chrome_path": CHROME_PATH,
            "work_dir": str(work_dir),
            "jobs": jobs,
        }), encoding="utf-8")

        cp = subprocess.run(["node", str(runner_js), str(cfg_json)], cwd=work_dir, env=env, text=True, timeout=600)
        if cp.returncode != 0:
            raise RuntimeError(f"Batch renderer failed rc={cp.returncode}")

        written = 0
        for meta_p, meta_obj in metas_to_write:
            if meta_p.parent.is_dir():
                meta_p.write_text(json.dumps(meta_obj, indent=2), encoding="utf-8")
                written += 1
        print(f"[FAST_RENDER_DONE] wrote {written} vlm_meta manifests in {round(time.perf_counter() - t0, 1)}s", flush=True)
        return 0
    finally:
        if vite_proc is not None:
            try:
                os.killpg(os.getpgid(vite_proc.pid), signal.SIGKILL)
            except Exception:
                pass
        shutil.rmtree(work_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
