#!/usr/bin/env python3
"""High-throughput Warm Persistent Worker Pool for Wave 1 Chromium Verification.

Each worker allocates ONE ephemeral `/tmp/forge_design_w1_worker_<id>/` via APFS
copy-on-write (`cp -cR` of `sandbox_v2/node_modules`, zero mutation to `sandbox_v2`),
keeps ONE warm Vite dev server + ONE warm headless Chrome instance open across all
assigned candidates, and runs the 100% identical hardened Wave 0 gates:
  - `design_hygiene_gate` (world-parameterized)
  - Direct `./node_modules/.bin/svelte-check`, `oxlint`, `vite build`
  - Warm Chrome dual-viewport (`1440x900` + `390x844` dsf=2 `780x1688`), 6-frame
    kinematics + strobe check, Canvas2D `oklch()` APCA (`>=60`/`>=45`), `document.fonts`,
    WebGL/GLSL instrumentation + leak check, `prefers-reduced-motion` opacity parity,
    and `#v2-harness-unmount` 0 leaked RAFs check.
Cleans up all `/tmp/forge_design_w1_worker_*` directories unconditionally in `finally:`.
"""
from __future__ import annotations

import concurrent.futures
import json
import os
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

sys.dont_write_bytecode = True

ROOT = Path("/Users/billyribeiro/forge-design-27b")
SANDBOX_DIR = ROOT / "sandbox_v2"
sys.path.insert(0, str(ROOT / "verifiers"))

from design_hygiene_gate import audit_files  # noqa: E402
from visual_kinematics_verifier import (  # noqa: E402
    BANNED_PRIMARY_FONTS,
    EXTRA_PATHS,
    _find_chrome,
    _primary_font_name,
    verify_candidate,
)

# Persistent Node worker that accepts JSON lines on stdin and returns JSON lines on stdout
WARM_NODE_WORKER_MJS = r"""
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import zlib from 'node:zlib';
import { chromium } from 'playwright-core';

const chromePath = process.argv[2];

function decodePngRgba(buf) {
  let pos = 8, width = 0, height = 0, colorType = 0;
  const idat = [];
  while (pos < buf.length) {
    const len = buf.readUInt32BE(pos);
    const type = buf.toString('ascii', pos + 4, pos + 8);
    const ds = pos + 8;
    if (type === 'IHDR') { width = buf.readUInt32BE(ds); height = buf.readUInt32BE(ds + 4); colorType = buf[ds + 9]; }
    else if (type === 'IDAT') idat.push(buf.subarray(ds, ds + len));
    else if (type === 'IEND') break;
    pos = ds + len + 4;
  }
  const bpp = colorType === 6 ? 4 : 3;
  const raw = zlib.inflateSync(Buffer.concat(idat));
  const stride = width * bpp;
  const out = new Uint8Array(width * height * 4);
  const prev = new Uint8Array(stride);
  const curr = new Uint8Array(stride);
  const paeth = (a, b, c) => {
    const p = a + b - c;
    const pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - c);
    return pa <= pb && pa <= pc ? a : pb <= pc ? b : c;
  };
  for (let y = 0; y < height; y++) {
    const rs = y * (stride + 1);
    const f = raw[rs];
    for (let x = 0; x < stride; x++) {
      const v = raw[rs + 1 + x];
      const l = x >= bpp ? curr[x - bpp] : 0;
      const u = prev[x];
      const ul = x >= bpp ? prev[x - bpp] : 0;
      let r = v;
      if (f === 1) r = (v + l) & 255;
      else if (f === 2) r = (v + u) & 255;
      else if (f === 3) r = (v + ((l + u) >> 1)) & 255;
      else if (f === 4) r = (v + paeth(l, u, ul)) & 255;
      curr[x] = r;
    }
    const base = y * width * 4;
    if (bpp === 4) out.set(curr, base);
    else {
      for (let x = 0; x < width; x++) {
        out[base + x * 4] = curr[x * 3]; out[base + x * 4 + 1] = curr[x * 3 + 1];
        out[base + x * 4 + 2] = curr[x * 3 + 2]; out[base + x * 4 + 3] = 255;
      }
    }
    prev.set(curr);
  }
  return { width, height, rgba: out };
}

function diffRatio(a, b) {
  const n = a.width * a.height;
  if (!n || a.width !== b.width || a.height !== b.height) return 0;
  let ch = 0;
  for (let i = 0; i < n * 4; i += 4) {
    if (Math.abs(a.rgba[i] - b.rgba[i]) + Math.abs(a.rgba[i + 1] - b.rgba[i + 1]) + Math.abs(a.rgba[i + 2] - b.rgba[i + 2]) > 12) ch++;
  }
  return ch / n;
}
function meanLum(img) {
  const n = img.width * img.height;
  let sum = 0;
  for (let i = 0; i < n * 4; i += 16) sum += 0.299 * img.rgba[i] + 0.587 * img.rgba[i + 1] + 0.114 * img.rgba[i + 2];
  return sum / (n / 4);
}
function nonBlankRatio(img) {
  const n = img.width * img.height;
  const px = img.rgba;
  const r0 = px[0], g0 = px[1], b0 = px[2];
  let nonBg = 0;
  for (let i = 0; i < n * 4; i += 4) {
    if (Math.abs(px[i] - r0) + Math.abs(px[i + 1] - g0) + Math.abs(px[i + 2] - b0) > 15) nonBg++;
  }
  return nonBg / n;
}
function rectNonBlankRatio(img, rect) {
  const x0 = Math.max(0, Math.floor(rect.x)), y0 = Math.max(0, Math.floor(rect.y));
  const x1 = Math.min(img.width - 1, Math.floor(rect.x + rect.w)), y1 = Math.min(img.height - 1, Math.floor(rect.y + rect.h));
  if (x1 <= x0 || y1 <= y0) return 0;
  const i0 = (y0 * img.width + x0) * 4;
  const r0 = img.rgba[i0], g0 = img.rgba[i0 + 1], b0 = img.rgba[i0 + 2];
  let total = 0, diff = 0;
  for (let y = y0; y <= y1; y += 2) for (let x = x0; x <= x1; x += 2) {
    const i = (y * img.width + x) * 4;
    if (Math.abs(img.rgba[i] - r0) + Math.abs(img.rgba[i + 1] - g0) + Math.abs(img.rgba[i + 2] - b0) > 10) diff++;
    total++;
  }
  return total ? diff / total : 0;
}
function srgbToY(r, g, b) {
  return 0.2126729 * Math.pow(r / 255, 2.4) + 0.7151522 * Math.pow(g / 255, 2.4) + 0.0721750 * Math.pow(b / 255, 2.4);
}
function apcaLc(txtRgb, bgRgb) {
  let yTxt = srgbToY(txtRgb[0], txtRgb[1], txtRgb[2]), yBg = srgbToY(bgRgb[0], bgRgb[1], bgRgb[2]);
  if (yTxt < 0.022) yTxt += Math.pow(0.022 - yTxt, 1.414);
  if (yBg < 0.022) yBg += Math.pow(0.022 - yBg, 1.414);
  if (Math.abs(yBg - yTxt) < 0.0005) return 0;
  if (yBg > yTxt) {
    const sapc = (Math.pow(yBg, 0.56) - Math.pow(yTxt, 0.57)) * 1.14;
    return sapc < 0.1 ? 0 : (sapc - 0.027) * 100;
  }
  const sapc = (Math.pow(yBg, 0.65) - Math.pow(yTxt, 0.62)) * 1.14;
  return sapc > -0.1 ? 0 : Math.abs((sapc + 0.027) * 100);
}
function sampleBgMedian(img, rect) {
  const rs = [], gs = [], bs = [];
  const x0 = Math.max(0, Math.floor(rect.x)), y0 = Math.max(0, Math.floor(rect.y));
  const x1 = Math.min(img.width - 1, Math.floor(rect.x + rect.w)), y1 = Math.min(img.height - 1, Math.floor(rect.y + rect.h));
  const sx = Math.max(1, Math.floor((x1 - x0) / 10));
  for (let x = x0; x <= x1; x += sx) {
    for (const y of [Math.max(0, y0 - 2), Math.min(img.height - 1, y1 + 2)]) {
      const i = (y * img.width + x) * 4;
      rs.push(img.rgba[i]); gs.push(img.rgba[i + 1]); bs.push(img.rgba[i + 2]);
    }
  }
  if (!rs.length) return [img.rgba[0], img.rgba[1], img.rgba[2]];
  rs.sort((a, b) => a - b); gs.sort((a, b) => a - b); bs.sort((a, b) => a - b);
  const m = Math.floor(rs.length / 2);
  return [rs[m], gs[m], bs[m]];
}

const browser = await chromium.launch({
  executablePath: chromePath,
  headless: true,
  args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'],
});

async function verifyEnterprise(page, probes) {
  const results = {};
  const body = page.locator('body');
  results.focus = await body.evaluate(() => !!document.activeElement);
  const visited = new Set();
  for (let i = 0; i < 8; i++) {
    await page.keyboard.press('Tab');
    const focus = await body.evaluate(() => {
      const el = document.activeElement;
      if (!el || el === document.body) return null;
      const style = getComputedStyle(el);
      const options = [...document.querySelectorAll('button, a, input, select, textarea, [tabindex], summary')];
      return {
        index: options.indexOf(el),
        visible: el.matches(':focus-visible') && (
          (style.outlineStyle !== 'none' && Number.parseFloat(style.outlineWidth) > 0) || style.boxShadow !== 'none'
        )
      };
    });
    if (!focus) continue;
    visited.add(focus.index);
    results.focus &&= focus.visible;
  }
  results.focus &&= visited.size > 1;
  if (probes.palette) {
    const trigger = page.locator(probes.palette.trigger);
    const dialog = page.locator(probes.palette.dialog);
    await trigger.focus({ timeout: 3000 });
    await page.keyboard.press('ControlOrMeta+k');
    await dialog.waitFor({ state: 'visible', timeout: 3000 });
    await page.keyboard.press('Escape');
    await dialog.waitFor({ state: 'hidden', timeout: 3000 });
    results.palette = await trigger.evaluate((node) => node === document.activeElement);
  }
  if (probes.sort) {
    const header = page.locator(probes.sort.header);
    const before = await header.getAttribute('aria-sort');
    await header.locator('button').click({ timeout: 3000 });
    const after = await header.getAttribute('aria-sort');
    results.sort = before !== after && ['ascending', 'descending'].includes(after);
  }
  if (probes.invalidForm) {
    const invalid = page.locator(probes.invalidForm.field);
    const before = await invalid.getAttribute('aria-invalid');
    await page.locator(probes.invalidForm.submit).click({ timeout: 3000 });
    await page.waitForFunction((selector) => document.querySelector(selector)?.getAttribute('aria-invalid') === 'true',
      probes.invalidForm.field, { timeout: 3000 });
    results.invalidForm = before !== 'true';
  }
  if (probes.splitter) {
    const separator = page.locator(probes.splitter);
    const before = Number(await separator.getAttribute('aria-valuenow'));
    const box = await separator.boundingBox();
    if (!box) {
      results.splitter = false;
    } else {
      const x = box.x + box.width / 2;
      const y = box.y + box.height / 2;
      await page.mouse.move(x, y);
      await page.mouse.down();
      await page.mouse.move(x - 48, y, { steps: 6 });
      await page.mouse.up();
      const after = Number(await separator.getAttribute('aria-valuenow'));
      results.splitter = Number.isFinite(before) && Number.isFinite(after) && after !== before;
    }
  }
  await page.mouse.move(720, 450);
  await page.mouse.wheel(0, 125);
  await page.waitForFunction(() => window.__forgeEnterprise.wheelSeen, null, { timeout: 3000 });
  return {
    interactive_probes: results,
    ...await page.evaluate(() => ({
      webgl_contexts_created: window.__forgeEnterprise.gl,
      scroll_jacking: window.__forgeEnterprise.wheelPrevented,
      inp_ms: window.__forgeEnterprise.timings.length ? Math.max(...window.__forgeEnterprise.timings) : null,
    })),
  };
}

async function runJob(cfg) {
  const out = {
    console_errors: [], page_errors: [], webgl_errors: [], cls: 0,
    desktop_overflow_px: 0, mobile_overflow_px: 0, non_blank_desktop: 0, non_blank_mobile: 0,
    h1_body_ratio: 0, h1_font: '', body_font: '', h1_font_loaded: false, body_font_loaded: false,
    apca_lc_h1: 0, apca_lc_body: 0, canvas_count: 0, min_canvas_non_blank: 1.0,
    strobe_flicker_detected: false, delta_time: 0, delta_pointer: 0,
    reduced_motion_delta: 0, reduced_motion_non_blank: 0, reduced_motion_h1_opacity: 1, reduced_motion_body_opacity: 1,
    leaked_rafs_after_unmount: 0, leaked_webgl_contexts: 0,
  };
  const enterprise = cfg.design_register === 'T0_ENTERPRISE';
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: enterprise ? 2 : 1 });
  function collectPageErrors(page) {
    page.on('console', (m) => {
      const t = m.text();
      if (m.type() === 'error') out.console_errors.push(t);
      if (/webgl|glsl|shader/i.test(t) && /error|fail|invalid/i.test(t)) out.webgl_errors.push(t);
    });
    page.on('pageerror', (e) => out.page_errors.push(String(e)));
  }
  try {
    const page = await ctx.newPage();
    collectPageErrors(page);
    await page.addInitScript(() => {
      window.__CLS__ = 0;
      try { new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__CLS__ += e.value; }).observe({ type: 'layout-shift', buffered: true }); } catch {}
    });
    if (enterprise) {
      await page.addInitScript(() => {
        const metrics = { timings: [], wheelSeen: false, wheelPrevented: false, gl: 0 };
        window.__forgeEnterprise = metrics;
        for (const type of ['first-input', 'event']) {
          if (!PerformanceObserver.supportedEntryTypes.includes(type)) continue;
          new PerformanceObserver((entries) => {
            for (const entry of entries.getEntries()) {
              if (type === 'first-input' || entry.interactionId) metrics.timings.push(entry.duration);
            }
          }).observe({ type, buffered: true, ...(type === 'event' ? { durationThreshold: 16 } : {}) });
        }
        const getContext = HTMLCanvasElement.prototype.getContext;
        HTMLCanvasElement.prototype.getContext = function (type, ...args) {
          const result = getContext.call(this, type, ...args);
          if (result && ['webgl', 'webgl2', 'experimental-webgl'].includes(type)) metrics.gl++;
          return result;
        };
        window.addEventListener('wheel', (event) => {
          setTimeout(() => {
            metrics.wheelSeen = true;
            metrics.wheelPrevented ||= event.defaultPrevented;
          });
        }, { capture: true, passive: true });
      });
    }

    const response = await page.goto(cfg.url, { waitUntil: 'domcontentloaded', timeout: 20000 });
    if (!response?.ok()) throw new Error('Desktop document failed to load');
    await page.waitForTimeout(35);
    const f0 = decodePngRgba(await page.screenshot({ type: 'png', scale: 'css' }));
    await page.waitForLoadState('networkidle');
    await page.evaluate(() => document.fonts.ready);

    const rapid = [f0];
    for (let k = 0; k < 4; k++) {
      await page.waitForTimeout(85);
      rapid.push(decodePngRgba(await page.screenshot({ type: 'png', scale: 'css' })));
    }
    await page.waitForTimeout(320);
    const f3Buf = await page.screenshot({ type: 'png', scale: 'css' });
    const f3 = decodePngRgba(f3Buf);
    rapid.push(f3);

    const rDeltas = [];
    const lums = rapid.map(meanLum);
    for (let i = 1; i < rapid.length; i++) rDeltas.push(diffRatio(rapid[i - 1], rapid[i]));
    let signRev = 0, prevD = 0;
    for (let i = 1; i < lums.length; i++) {
      const dl = lums[i] - lums[i - 1];
      if (Math.abs(dl) > 10.0) { if (prevD !== 0 && Math.sign(dl) !== Math.sign(prevD)) signRev++; prevD = dl; }
    }
    if (signRev >= 2) out.strobe_flicker_detected = true;

    const preP = f3;
    await page.mouse.move(320, 280);
    await page.mouse.move(960, 420, { steps: 6 });
    await page.waitForTimeout(100);
    const postP = decodePngRgba(await page.screenshot({ type: 'png', scale: 'css' }));

    out.non_blank_desktop = nonBlankRatio(f3);
    out.delta_time = Math.max(...rDeltas, diffRatio(f0, f3));
    out.delta_pointer = diffRatio(preP, postP);
    out.filmstrip_max_delta = Math.max(...rDeltas);

    const dm = await page.evaluate(() => {
      const c = document.createElement('canvas'); c.width = 1; c.height = 1;
      const g2 = c.getContext('2d');
      const parseRgb = (s) => {
        if (g2) { g2.clearRect(0, 0, 1, 1); g2.fillStyle = '#000'; g2.fillStyle = s; g2.fillRect(0, 0, 1, 1); const d = g2.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2]]; }
        return [20, 20, 20];
      };
      const isLoaded = (fs) => {
        const prim = (fs || '').split(',')[0].trim().replace(/^["']|["']$/g, '').toLowerCase();
        for (const ff of document.fonts) if (ff.family.replace(/^["']|["']$/g, '').toLowerCase() === prim && ff.status === 'loaded') return true;
        return false;
      };
      const h1 = document.querySelector('h1');
      const bodyEl = document.querySelector('p') || document.body;
      const h1Cs = h1 ? getComputedStyle(h1) : null;
      const bCs = getComputedStyle(bodyEl);
      const h1R = h1 ? h1.getBoundingClientRect() : null;
      const bR = bodyEl.getBoundingClientRect();
      const canvases = [];
      for (const cv of document.querySelectorAll('canvas')) {
        const r = cv.getBoundingClientRect();
        if (r.width >= 32 && r.height >= 32) canvases.push({ x: r.left, y: r.top, w: r.width, h: r.height });
      }
      return {
        cls: window.__CLS__ || 0,
        ov: Math.max(0, document.documentElement.scrollWidth - window.innerWidth),
        h1px: h1Cs ? parseFloat(h1Cs.fontSize) : 0, bpx: parseFloat(bCs.fontSize) || 16,
        h1f: h1Cs ? h1Cs.fontFamily : '', bf: bCs.fontFamily || '',
        h1fl: h1Cs ? isLoaded(h1Cs.fontFamily) : false, bfl: isLoaded(bCs.fontFamily),
        h1rgb: h1Cs ? parseRgb(h1Cs.color) : [20, 20, 20], brgb: parseRgb(bCs.color),
        h1r: h1R ? { x: h1R.left, y: h1R.top, w: h1R.width, h: h1R.height } : null,
        br: { x: bR.left, y: bR.top, w: bR.width, h: bR.height },
        canvases,
        glErrs: window.__FORGE_V2_WEBGL_ERRORS__ || [],
      };
    });

    out.cls = dm.cls; out.desktop_overflow_px = dm.ov;
    out.h1_body_ratio = dm.bpx > 0 ? dm.h1px / dm.bpx : 0;
    out.h1_font = dm.h1f; out.body_font = dm.bf;
    out.h1_font_loaded = dm.h1fl; out.body_font_loaded = dm.bfl;
    out.canvas_count = dm.canvases.length;
    for (const e of dm.glErrs) out.webgl_errors.push(e);
    if (dm.canvases.length > 0) out.min_canvas_non_blank = Math.min(...dm.canvases.map((r) => rectNonBlankRatio(f3, r)));
    if (dm.h1r) out.apca_lc_h1 = apcaLc(dm.h1rgb, sampleBgMedian(f3, dm.h1r));
    out.apca_lc_body = apcaLc(dm.brgb, sampleBgMedian(f3, dm.br));

    if (enterprise) Object.assign(out, { design_register: cfg.design_register }, await verifyEnterprise(page, cfg.enterprise_probes ?? {}));
    await page.locator('#v2-harness-unmount').evaluate((button) => button.click());
    await page.waitForTimeout(180);
    const leaks = await page.evaluate(() => {
      const s = window.__FORGE_V2_RAF_ACTIVE_SET__;
      let glL = 0;
      for (const m of (window.__FORGE_V2_WEBGL_CTX_META__ || [])) if (!m.lost && (m.programs.size > 0 || m.buffers.size > 0)) glL++;
      return { r: s ? s.size : 0, g: glL };
    });
    out.leaked_rafs_after_unmount = leaks.r;
    out.leaked_webgl_contexts = leaks.g;

    const mCtx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
    const mPage = await mCtx.newPage();
    collectPageErrors(mPage);
    const mobileResponse = await mPage.goto(cfg.url, { waitUntil: 'networkidle', timeout: 20000 });
    if (!mobileResponse?.ok()) throw new Error('Mobile document failed to load');
    await mPage.evaluate(() => document.fonts.ready);
    await mPage.waitForTimeout(180);
    out.mobile_overflow_px = await mPage.evaluate(() => Math.max(0, document.documentElement.scrollWidth - window.innerWidth));
    await mCtx.close();

    const rmCtx = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce' });
    const rmPage = await rmCtx.newPage();
    collectPageErrors(rmPage);
    const reducedResponse = await rmPage.goto(cfg.url, { waitUntil: 'networkidle', timeout: 20000 });
    if (!reducedResponse?.ok()) throw new Error('Reduced-motion document failed to load');
    await rmPage.evaluate(() => document.fonts.ready);
    const rm0 = decodePngRgba(await rmPage.screenshot({ type: 'png' }));
    await rmPage.waitForTimeout(250);
    const rm1 = decodePngRgba(await rmPage.screenshot({ type: 'png' }));
    out.reduced_motion_delta = diffRatio(rm0, rm1);
    out.reduced_motion_non_blank = nonBlankRatio(rm1);
    const rmV = await rmPage.evaluate(() => {
      const h1 = document.querySelector('h1'); const p = document.querySelector('p') || document.body;
      return { h: h1 ? parseFloat(getComputedStyle(h1).opacity) : 1, b: parseFloat(getComputedStyle(p).opacity) };
    });
    out.reduced_motion_h1_opacity = rmV.h; out.reduced_motion_body_opacity = rmV.b;
    await rmCtx.close();

    if (cfg.save_desktop_png) {
      fs.mkdirSync(path.dirname(cfg.save_desktop_png), { recursive: true });
      fs.writeFileSync(cfg.save_desktop_png, f3Buf);
    }
  } finally {
    await ctx.close();
  }
  return out;
}

const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
for await (const line of rl) {
  if (!line.trim()) continue;
  const req = JSON.parse(line);
  if (req.cmd === 'quit') break;
  try {
    const res = await runJob(req);
    process.stdout.write(JSON.stringify({ ok: true, runtime: res }) + '\n');
  } catch (err) {
    process.stdout.write(JSON.stringify({ ok: false, error: String(err) }) + '\n');
  }
}
await browser.close();
"""


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _env_with_paths() -> dict[str, str]:
    env = os.environ.copy()
    env["PATH"] = ":".join(EXTRA_PATHS + [env.get("PATH", "")])
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _evaluate_runtime(hygiene: dict[str, Any], runtime: dict[str, Any], motion_tier: str) -> list[str]:
    reasons: list[str] = []
    if not hygiene["passed"]:
        reasons.append(f"hygiene:{len(hygiene['violations'])}")
    if runtime["console_errors"]:
        reasons.append("console_errors")
    if runtime["page_errors"]:
        reasons.append("page_errors")
    if runtime["webgl_errors"]:
        reasons.append("webgl_errors")
    if runtime["cls"] >= 0.05:
        reasons.append(f"cls:{runtime['cls']:.4f}")
    if runtime["desktop_overflow_px"] > 0:
        reasons.append(f"desktop_overflow:{runtime['desktop_overflow_px']}")
    if runtime["mobile_overflow_px"] > 0:
        reasons.append(f"mobile_overflow:{runtime['mobile_overflow_px']}")
    if runtime["leaked_rafs_after_unmount"] > 0:
        reasons.append(f"leaked_rafs:{runtime['leaked_rafs_after_unmount']}")
    if runtime["leaked_webgl_contexts"] > 0:
        reasons.append(f"leaked_webgl:{runtime['leaked_webgl_contexts']}")
    if runtime["non_blank_desktop"] < 0.02:
        reasons.append("blank_desktop")
    if runtime["canvas_count"] > 0 and runtime["min_canvas_non_blank"] < 0.005:
        reasons.append("blank_canvas")
    register = runtime.get("design_register")
    min_ratio = 1.6 if register == "T0_ENTERPRISE" or motion_tier == "T0" else 2.4
    h1_ratio = float(runtime.get("h1_body_ratio") or 0.0)
    apca_b = float(runtime.get("apca_lc_body") or 0.0)
    apca_h = float(runtime.get("apca_lc_h1") or 0.0)
    if h1_ratio < min_ratio:
        reasons.append(f"h1_ratio:{h1_ratio:.2f}")
    if apca_b < 60.0:
        reasons.append(f"apca_body:{apca_b:.1f}")
    if apca_h < 45.0:
        reasons.append(f"apca_h1:{apca_h:.1f}")
    h1_fam = _primary_font_name(runtime["h1_font"])
    body_fam = _primary_font_name(runtime["body_font"])
    if h1_fam in BANNED_PRIMARY_FONTS or not runtime["h1_font_loaded"]:
        reasons.append(f"h1_font:{h1_fam}")
    if body_fam in BANNED_PRIMARY_FONTS or not runtime["body_font_loaded"]:
        reasons.append(f"body_font:{body_fam}")
    if register == "T0_ENTERPRISE":
        if runtime.get("webgl_contexts_created") != 0:
            reasons.append("enterprise_webgl_or_missing_probe")
        if runtime.get("scroll_jacking") is not False:
            reasons.append("enterprise_scroll_jacking_or_missing_probe")
        if type(runtime.get("inp_ms")) not in (float, int) or not 0 <= runtime["inp_ms"] < 16:
            reasons.append("enterprise_inp_or_missing_probe")
        probes = runtime.get("interactive_probes", {})
        if probes.get("focus") is not True or any(value is not True for value in probes.values()):
            reasons.append("enterprise_interactive_probe_failed")
        if runtime["reduced_motion_h1_opacity"] != 1 or runtime["reduced_motion_body_opacity"] != 1:
            reasons.append("enterprise_reduced_motion_opacity")
    elif motion_tier in {"T1", "T2", "T3"} and max(runtime["delta_time"], runtime["delta_pointer"]) < 0.003:
        reasons.append(f"frozen_{motion_tier.lower()}")
    if runtime["strobe_flicker_detected"]:
        reasons.append("strobe_flicker")
    if runtime["reduced_motion_delta"] > 0.025:
        reasons.append("rm_not_settled")
    if runtime["reduced_motion_non_blank"] < 0.02 or runtime["reduced_motion_h1_opacity"] < 0.9 or runtime["reduced_motion_body_opacity"] < 0.9:
        reasons.append("rm_invisible_hero")
    return reasons


ROUTER_MAIN_TS = r"""import './lib/fonts.css';
import { mount, unmount, type Component } from 'svelte';

const mods = import.meta.glob('./candidates/*.svelte') as Record<string, () => Promise<{ default: Component }>>;

async function boot() {
  const target = document.getElementById('app');
  if (!target) throw new Error('Missing #app');
  const params = new URLSearchParams(window.location.search);
  const name = params.get('c') || '';
  const loader = mods[`./candidates/${name}.svelte`];
  if (!loader) throw new Error(`Unknown candidate: ${name}`);
  const mod = await loader();
  const app = mount(mod.default, { target });
  const btn = document.getElementById('v2-harness-unmount');
  if (btn) {
    btn.addEventListener('click', () => {
      void unmount(app);
    }, { once: true });
  }
}

void boot();
"""


def _worker_loop(worker_id: int, jobs: list[dict[str, Any]], chunk_size: int = 24) -> list[dict[str, Any]]:
    tmp_dir = Path("/tmp") / f"forge_design_w1_worker_{worker_id}_{uuid.uuid4().hex[:6]}"
    env = _env_with_paths()
    vite_proc: subprocess.Popen[str] | None = None
    node_proc: subprocess.Popen[str] | None = None
    results: list[dict[str, Any]] = []
    try:
        tmp_dir.mkdir(parents=True, exist_ok=True)
        for item in ("package.json", "tsconfig.json", "vite.config.ts", "index.html"):
            shutil.copy2(SANDBOX_DIR / item, tmp_dir / item)
        subprocess.run(["cp", "-cR", str(SANDBOX_DIR / "node_modules"), str(tmp_dir / "node_modules")], check=True, capture_output=True)
        if (SANDBOX_DIR / "public").exists():
            os.symlink(SANDBOX_DIR / "public", tmp_dir / "public")
        shutil.copytree(SANDBOX_DIR / "src", tmp_dir / "src")
        (tmp_dir / "src" / "main.ts").write_text(ROUTER_MAIN_TS, encoding="utf-8")
        cand_dir = tmp_dir / "src" / "candidates"
        cand_dir.mkdir(parents=True, exist_ok=True)
        bin_dir = tmp_dir / "node_modules" / ".bin"

        port = _free_port()
        base_url = f"http://127.0.0.1:{port}/"
        vite_proc = subprocess.Popen(
            [str(bin_dir / "vp"), "dev", "--port", str(port), "--host", "127.0.0.1", "--strictPort"],
            cwd=tmp_dir, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
        )
        deadline = time.time() + 15.0
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(base_url, timeout=0.8) as resp:
                    if resp.status == 200:
                        break
            except Exception:
                time.sleep(0.1)

        worker_js = tmp_dir / "_warm_worker.mjs"
        worker_js.write_text(WARM_NODE_WORKER_MJS, encoding="utf-8")
        node_proc = subprocess.Popen(
            ["node", str(worker_js), _find_chrome()],
            cwd=tmp_dir, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        assert node_proc.stdin and node_proc.stdout

        for start in range(0, len(jobs), chunk_size):
            chunk = jobs[start:start + chunk_size]
            # Clean previous chunk candidates
            for old in cand_dir.glob("*.svelte"):
                old.unlink()

            staged: list[tuple[str, dict[str, Any], dict[str, Any]]] = []
            for local_i, job in enumerate(chunk):
                files = job["files"]
                hygiene = audit_files(files, aesthetic_world=job["world"], motion_tier=job["tier"])
                if not hygiene["passed"]:
                    results.append({"id": job["id"], "passed": False, "reasons": [f"hygiene:{hygiene['violations'][0]['rule']}"], "runtime": None})
                    continue
                cname = f"c_{start + local_i:05d}"
                (cand_dir / f"{cname}.svelte").write_text(files["src/App.svelte"], encoding="utf-8")
                staged.append((cname, job, hygiene))

            if not staged:
                continue

            # Batched static check across the entire chunk (with surgical culprit isolation!)
            sc = subprocess.run([str(bin_dir / "svelte-check"), "--tsconfig", "./tsconfig.json", "--tsgo", "--threshold", "warning"], cwd=tmp_dir, env=env, capture_output=True, text=True, timeout=60)
            ox = subprocess.run([str(bin_dir / "vp"), "lint", "--deny-warnings", "src"], cwd=tmp_dir, env=env, capture_output=True, text=True, timeout=30)
            vb = subprocess.run([str(bin_dir / "vp"), "build"], cwd=tmp_dir, env=env, capture_output=True, text=True, timeout=60)
            bad_names: set[str] = set()
            if sc.returncode != 0 or ox.returncode != 0 or vb.returncode != 0:
                combined_err = (sc.stdout + sc.stderr + ox.stdout + ox.stderr + vb.stdout + vb.stderr)
                for cname, _, _ in staged:
                    if f"{cname}.svelte" in combined_err:
                        bad_names.add(cname)
                # If culprit files were identified, delete ONLY those and re-check the remaining clean files
                if bad_names:
                    for bn in bad_names:
                        (cand_dir / f"{bn}.svelte").unlink(missing_ok=True)
                    remaining = [(c, j, h) for c, j, h in staged if c not in bad_names]
                    if remaining:
                        sc2 = subprocess.run([str(bin_dir / "svelte-check"), "--tsconfig", "./tsconfig.json", "--tsgo", "--threshold", "warning"], cwd=tmp_dir, env=env, capture_output=True, text=True, timeout=60)
                        ox2 = subprocess.run([str(bin_dir / "vp"), "lint", "--deny-warnings", "src"], cwd=tmp_dir, env=env, capture_output=True, text=True, timeout=30)
                        vb2 = subprocess.run([str(bin_dir / "vp"), "build"], cwd=tmp_dir, env=env, capture_output=True, text=True, timeout=60)
                        if sc2.returncode != 0 or ox2.returncode != 0 or vb2.returncode != 0:
                            # A failing recheck invalidates the entire surviving batch.
                            # A diagnostic attached to one source can hide later failures.
                            bad_names.update(c for c, _, _ in remaining)
                else:
                    # Binary-isolate culprits only if unattributed error occurred
                    for cname, _, _ in staged:
                        bad_names.add(cname)

            for cname, job, hygiene in staged:
                if cname in bad_names:
                    results.append({"id": job["id"], "passed": False, "reasons": ["static_check_failed"], "runtime": None})
                    continue
                req = {
                    "url": f"{base_url}?c={cname}",
                    "save_desktop_png": job.get("save_desktop_png"),
                    "design_register": job.get("design_register"),
                    "enterprise_probes": job.get("enterprise_probes"),
                }
                node_proc.stdin.write(json.dumps(req) + "\n")
                node_proc.stdin.flush()
                resp_line = node_proc.stdout.readline()
                if not resp_line:
                    results.append({"id": job["id"], "passed": False, "reasons": ["node_worker_eof"], "runtime": None})
                    continue
                resp = json.loads(resp_line)
                if not resp.get("ok"):
                    results.append({"id": job["id"], "passed": False, "reasons": [f"runner:{resp.get('error', '')[:80]}"], "runtime": None})
                    continue
                rt = resp["runtime"]
                reasons = _evaluate_runtime(hygiene, rt, job["tier"])
                results.append({"id": job["id"], "passed": len(reasons) == 0, "reasons": reasons, "runtime": rt})

        try:
            node_proc.stdin.write(json.dumps({"cmd": "quit"}) + "\n")
            node_proc.stdin.flush()
            node_proc.wait(timeout=5)
        except Exception:
            pass
    finally:
        if node_proc is not None:
            try:
                node_proc.kill()
            except Exception:
                pass
        if vite_proc is not None:
            try:
                os.killpg(os.getpgid(vite_proc.pid), signal.SIGKILL)
            except Exception:
                pass
        shutil.rmtree(tmp_dir, ignore_errors=True)
    return results


def _verify_compound_job(job: dict[str, Any]) -> dict[str, Any]:
    files = job["files"]
    if "package.json" in files or any(path.startswith("src/routes/") for path in files):
        return {"id": job["id"], "passed": False, "runtime": None,
                "reasons": ["full_project_verifier_required"]}
    if "src/App.svelte" not in files or job.get("design_register") == "T0_ENTERPRISE":
        return {"id": job["id"], "passed": False, "runtime": None,
                "reasons": ["compound_register_verifier_required"]}
    result = verify_candidate(files, aesthetic_world=job["world"], motion_tier=job["tier"])
    return {"id": job["id"], "passed": result["passed"], "runtime": result.get("runtime"),
            "reasons": result.get("failure_reasons", []), "static_checks": result.get("static_checks")}


def verify_batch_warm(jobs: list[dict[str, Any]], workers: int = 8) -> dict[str, dict[str, Any]]:
    """Warm single components and preserve the file graph of compound candidates."""
    if not jobs:
        return {}
    single = [job for job in jobs if set(job["files"]) == {"src/App.svelte"}]
    compound = [job for job in jobs if set(job["files"]) != {"src/App.svelte"}]
    n_workers = min(workers, len(single))
    shards: list[list[dict[str, Any]]] = [[] for _ in range(n_workers)]
    for i, j in enumerate(single):
        shards[i % n_workers].append(j)
    out: dict[str, dict[str, Any]] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        warm = [ex.submit(_worker_loop, wid, shard) for wid, shard in enumerate(shards)]
        for result in ex.map(_verify_compound_job, compound):
            out[result["id"]] = result
        for future in concurrent.futures.as_completed(warm):
            for result in future.result():
                out[result["id"]] = result
    return out
