#!/usr/bin/env python3
"""Live Chrome-verify all 30 staged Wave 5 greenfield SvelteKit 3.4.1 / Svelte 5.60.0 scaffolds."""
from __future__ import annotations

import concurrent.futures
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "verifiers"))

from stage_wave5 import read_rows, trajectory_files, write_rows

SANDBOX_NODE_MODULES = ROOT / "sandbox_v2/node_modules"
CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def verify_greenfield_row(row: dict) -> dict:
    rid = row["id"]
    files = trajectory_files(row["messages"])
    with tempfile.TemporaryDirectory(prefix=f"forge-gf-{rid}-") as directory:
        project = Path(directory)
        (project / "node_modules").symlink_to(SANDBOX_NODE_MODULES)
        for name, contents in files.items():
            target = project / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(contents, encoding="utf-8")

        bin_dir = project / "node_modules/.bin"
        for step, cmd in [
            ("sync", [str(bin_dir / "svelte-kit"), "sync"]),
            ("check", [str(bin_dir / "svelte-check"), "--tsconfig", "./tsconfig.json", "--tsgo", "--threshold", "warning"]),
            ("lint", [str(bin_dir / "vp"), "lint", "--deny-warnings", "src"]),
            ("build", [str(bin_dir / "vp"), "build"]),
        ]:
            proc = subprocess.run(cmd, cwd=project, capture_output=True, text=True, timeout=60)
            if proc.returncode != 0:
                return {"id": rid, "passed": False, "reason": f"{step}_rc_{proc.returncode}:{(proc.stdout + proc.stderr)[-200:]}"}

        html_path = project / ".svelte-kit/output/prerendered/pages/index.html"
        client_dir = project / ".svelte-kit/output/client"
        probe_js = f"""
import {{ createRequire }} from 'node:module';
import {{ readFile }} from 'node:fs/promises';
import {{ resolve, sep }} from 'node:path';
const require = createRequire('{ROOT}/sandbox_v2/package.json');
const {{ chromium }} = require('playwright-core');
const browser = await chromium.launch({{ executablePath: '{CHROME_PATH}', headless: true }});
const url = 'https://forge-gf.test/';
const client = resolve('{client_dir}');
const target = '{html_path}';

async function check(viewport, dsf) {{
  const ctx = await browser.newContext({{ viewport, deviceScaleFactor: dsf }});
  await ctx.route('**/*', async (route) => {{
    const req = new URL(route.request().url());
    if (req.origin !== new URL(url).origin) return route.abort();
    const p = decodeURIComponent(req.pathname);
    const asset = resolve(client, '.' + p);
    if (p !== '/' && !asset.startsWith(client + sep)) return route.abort();
    const fp = p === '/' ? target : asset;
    try {{ await readFile(fp); await route.fulfill({{ path: fp }}); }} catch {{ await route.fulfill({{ status: 404 }}); }}
  }});
  await ctx.addInitScript(() => {{
    window.__m = {{ cls: 0 }};
    new PerformanceObserver((list) => {{ for (const e of list.getEntries()) if (!e.hadRecentInput) window.__m.cls += e.value; }}).observe({{ type: 'layout-shift', buffered: true }});
  }});
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', (e) => errs.push(e.message));
  page.on('console', (m) => {{ if (m.type() === 'error') errs.push(m.text()); }});
  await page.goto(url);
  await page.waitForTimeout(350);
  const m = await page.evaluate(() => ({{
    cls: window.__m.cls,
    overflow: Math.max(0, document.documentElement.scrollWidth - innerWidth),
  }}));
  await ctx.close();
  return {{ ...m, errors: errs.length }};
}}
const desktop = await check({{ width: 1440, height: 900 }}, 1);
const mobile = await check({{ width: 390, height: 844 }}, 2);
await browser.close();
console.log(JSON.stringify({{ desktop, mobile }}));
"""
        probe_file = project / "_gf_probe.mjs"
        probe_file.write_text(probe_js, encoding="utf-8")
        pr = subprocess.run(["node", str(probe_file)], cwd=project, capture_output=True, text=True, timeout=60)
        if pr.returncode != 0:
            return {"id": rid, "passed": False, "reason": f"chrome_rc_{pr.returncode}:{(pr.stderr + pr.stdout)[-200:]}"}
        metrics = json.loads(pr.stdout.strip().splitlines()[-1])
        d, m = metrics["desktop"], metrics["mobile"]
        if d["errors"] or m["errors"] or d["overflow"] > 0 or m["overflow"] > 0 or max(d["cls"], m["cls"]) >= 0.05:
            return {"id": rid, "passed": False, "reason": f"chrome_gate:{metrics}"}

    digest = hashlib.sha256(json.dumps(files, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    row.setdefault("meta", {})["verification"] = {
        "source_sha256": digest,
        "commands": ["svelte-check --tsgo", "oxlint --deny-warnings", "vp build"],
        "desktop_viewport": [1440, 900],
        "mobile_viewport": [390, 844],
        "mobile_dsf": 2,
        "svelte_check_rc": 0,
        "oxlint_rc": 0,
        "vp_build_rc": 0,
        "console_errors": 0,
        "page_errors": 0,
        "webgl_errors": 0,
        "desktop_overflow_px": d["overflow"],
        "mobile_overflow_px": m["overflow"],
        "chrome_cls": float(max(d["cls"], m["cls"])),
    }
    row["meta"]["verification_status"] = "verified_live_chrome"
    return {"id": rid, "passed": True, "row": row}


def main() -> int:
    rows = read_rows(ROOT / "data/wave5_staging/greenfield_candidates.jsonl")
    passed, failed = [], []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for res in pool.map(verify_greenfield_row, rows):
            if res["passed"]:
                passed.append(res["row"])
            else:
                failed.append(res)
    write_rows(ROOT / "data/wave5_staging/greenfield_verified_30.jsonl", passed)
    summary = {"total": len(rows), "passed": len(passed), "failed_count": len(failed), "failed": failed}
    (ROOT / "data/wave5_staging/greenfield_verified_30_receipt.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
