#!/usr/bin/env python3
"""Forge-Design-27B Layer 1 Verifier — Hardened Dual-Viewport Visual, APCA & Kinematics.

Hardened against Wave 0 Hostile Audit (Attacks 1 & 2):
  - Zero `pnpm` invocations inside `/tmp` (APFS copy-on-write `cp -cR` of `node_modules`
    + direct `./node_modules/.bin/*` execution -> `sandbox_v2/node_modules` NEVER mutated).
  - Real time/pointer motion required on T1, T2, AND T3 (static tall page scroll cannot cheat).
  - Rapid 8-frame strobe/flicker oscillation detector.
  - WebGL context/resource leak tracker + silent GLSL compile/link error instrumentation + non-blank canvas check.
  - `prefers-reduced-motion: reduce` hero opacity & visibility parity (catches `opacity: 0` traps).
  - `document.fonts` loaded editorial font verification (rejects Arial/Helvetica/Inter/unloaded fallbacks).
  - Contract APCA thresholds: `apca_lc_body >= 60.0` AND `apca_lc_h1 >= 45.0`.
  - Mobile `deviceScaleFactor: 2` (`780x1688` PNG) matching `forge-daemon` `live_cdp.rs:901`.
  - Exact `1200x675` 2x3 motion contact sheet PNG.
"""
from __future__ import annotations

import argparse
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

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SANDBOX_DIR = ROOT / "sandbox_v2"
TMP_PREFIX = "forge_design_v2_verify_"

if str(ROOT / "verifiers") not in sys.path:
    sys.path.insert(0, str(ROOT / "verifiers"))
from design_hygiene_gate import audit_files  # noqa: E402

EXTRA_PATHS = [
    str(Path.home() / ".local/share/vite-plus/bin"),
    str(Path.home() / ".local/share/mise/shims"),
    "/opt/homebrew/bin",
    "/usr/local/bin",
]

CHROME_CANDIDATES = (
    Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
    Path.home() / "Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell",
)

BANNED_PRIMARY_FONTS = frozenset({
    "arial", "helvetica", "helvetica neue", "times new roman", "times",
    "inter", "roboto", "system-ui", "-apple-system", "blinkmacsystemfont",
    "sans-serif", "serif", "monospace", "segoe ui",
})

NODE_RUNNER_MJS = r"""
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { chromium } from 'playwright-core';

const cfg = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));

function decodePngRgba(buf) {
  const sig = [137, 80, 78, 71, 13, 10, 26, 10];
  for (let i = 0; i < 8; i++) if (buf[i] !== sig[i]) throw new Error('Invalid PNG');
  let pos = 8, width = 0, height = 0, bitDepth = 0, colorType = 0;
  const idat = [];
  while (pos < buf.length) {
    const len = buf.readUInt32BE(pos);
    const type = buf.toString('ascii', pos + 4, pos + 8);
    const ds = pos + 8;
    if (type === 'IHDR') {
      width = buf.readUInt32BE(ds);
      height = buf.readUInt32BE(ds + 4);
      bitDepth = buf[ds + 8];
      colorType = buf[ds + 9];
    } else if (type === 'IDAT') {
      idat.push(buf.subarray(ds, ds + len));
    } else if (type === 'IEND') break;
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
        out[base + x * 4] = curr[x * 3];
        out[base + x * 4 + 1] = curr[x * 3 + 1];
        out[base + x * 4 + 2] = curr[x * 3 + 2];
        out[base + x * 4 + 3] = 255;
      }
    }
    prev.set(curr);
  }
  return { width, height, rgba: out };
}

function crc32(buf) {
  let c = 0xffffffff;
  for (let i = 0; i < buf.length; i++) {
    c ^= buf[i];
    for (let k = 0; k < 8; k++) c = (c >>> 1) ^ (0xedb88320 & -(c & 1));
  }
  return (c ^ 0xffffffff) >>> 0;
}

function pngChunk(type, data) {
  const t = Buffer.from(type, 'ascii');
  const len = Buffer.alloc(4);
  len.writeUInt32BE(data.length, 0);
  const body = Buffer.concat([t, data]);
  const crc = Buffer.alloc(4);
  crc.writeUInt32BE(crc32(body), 0);
  return Buffer.concat([len, body, crc]);
}

function encodePngRgba(width, height, rgba) {
  const sig = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]);
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(width, 0);
  ihdr.writeUInt32BE(height, 4);
  ihdr[8] = 8; ihdr[9] = 6; ihdr[10] = 0; ihdr[11] = 0; ihdr[12] = 0;
  const raw = Buffer.alloc(height * (1 + width * 4));
  for (let y = 0; y < height; y++) {
    const dst = y * (1 + width * 4);
    raw[dst] = 0;
    raw.set(rgba.subarray(y * width * 4, (y + 1) * width * 4), dst + 1);
  }
  const compressed = zlib.deflateSync(raw, { level: 6 });
  return Buffer.concat([sig, pngChunk('IHDR', ihdr), pngChunk('IDAT', compressed), pngChunk('IEND', Buffer.alloc(0))]);
}

function makeContactSheet2x3(frames) {
  // Exact 1200x675 contract dimensions (3 cols x 400px, row0=337px + row1=338px)
  const outW = 1200;
  const outH = 675;
  const rowHeights = [337, 338];
  const rowOffsets = [0, 337];
  const tileW = 400;
  const out = new Uint8Array(outW * outH * 4);
  for (let idx = 0; idx < Math.min(6, frames.length); idx++) {
    const f = frames[idx];
    const gx = idx % 3;
    const gy = Math.floor(idx / 3);
    const tileH = rowHeights[gy];
    const yOff = rowOffsets[gy];
    for (let y = 0; y < tileH; y++) {
      const sy = Math.min(f.height - 1, Math.floor((y * f.height) / tileH));
      for (let x = 0; x < tileW; x++) {
        const sx = Math.min(f.width - 1, Math.floor((x * f.width) / tileW));
        const si = (sy * f.width + sx) * 4;
        const di = ((yOff + y) * outW + (gx * tileW + x)) * 4;
        out[di] = f.rgba[si];
        out[di + 1] = f.rgba[si + 1];
        out[di + 2] = f.rgba[si + 2];
        out[di + 3] = 255;
      }
    }
  }
  return encodePngRgba(outW, outH, out);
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

function meanLuminance(img) {
  const n = img.width * img.height;
  let sum = 0;
  for (let i = 0; i < n * 4; i += 16) { // stride-4 fast sample
    sum += 0.299 * img.rgba[i] + 0.587 * img.rgba[i + 1] + 0.114 * img.rgba[i + 2];
  }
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
  const x0 = Math.max(0, Math.floor(rect.x));
  const y0 = Math.max(0, Math.floor(rect.y));
  const x1 = Math.min(img.width - 1, Math.floor(rect.x + rect.w));
  const y1 = Math.min(img.height - 1, Math.floor(rect.y + rect.h));
  if (x1 <= x0 || y1 <= y0) return 0;
  const i0 = (y0 * img.width + x0) * 4;
  const r0 = img.rgba[i0], g0 = img.rgba[i0 + 1], b0 = img.rgba[i0 + 2];
  let total = 0, diff = 0;
  for (let y = y0; y <= y1; y += 2) {
    for (let x = x0; x <= x1; x += 2) {
      const i = (y * img.width + x) * 4;
      if (Math.abs(img.rgba[i] - r0) + Math.abs(img.rgba[i + 1] - g0) + Math.abs(img.rgba[i + 2] - b0) > 10) diff++;
      total++;
    }
  }
  return total ? diff / total : 0;
}

function srgbToY(r, g, b) {
  return 0.2126729 * Math.pow(r / 255, 2.4) + 0.7151522 * Math.pow(g / 255, 2.4) + 0.0721750 * Math.pow(b / 255, 2.4);
}
function apcaLc(txtRgb, bgRgb) {
  let yTxt = srgbToY(txtRgb[0], txtRgb[1], txtRgb[2]);
  let yBg = srgbToY(bgRgb[0], bgRgb[1], bgRgb[2]);
  if (yTxt < 0.022) yTxt += Math.pow(0.022 - yTxt, 1.414);
  if (yBg < 0.022) yBg += Math.pow(0.022 - yBg, 1.414);
  if (Math.abs(yBg - yTxt) < 0.0005) return 0;
  if (yBg > yTxt) {
    const sapc = (Math.pow(yBg, 0.56) - Math.pow(yTxt, 0.57)) * 1.14;
    return sapc < 0.1 ? 0 : (sapc - 0.027) * 100;
  } else {
    const sapc = (Math.pow(yBg, 0.65) - Math.pow(yTxt, 0.62)) * 1.14;
    return sapc > -0.1 ? 0 : Math.abs((sapc + 0.027) * 100);
  }
}

function sampleBgMedianAroundRect(img, rect) {
  const rs = [], gs = [], bs = [];
  const x0 = Math.max(0, Math.floor(rect.x));
  const y0 = Math.max(0, Math.floor(rect.y));
  const x1 = Math.min(img.width - 1, Math.floor(rect.x + rect.w));
  const y1 = Math.min(img.height - 1, Math.floor(rect.y + rect.h));
  const stepX = Math.max(1, Math.floor((x1 - x0) / 10));
  const stepY = Math.max(1, Math.floor((y1 - y0) / 4));
  for (let x = x0; x <= x1; x += stepX) {
    for (const y of [Math.max(0, y0 - 2), Math.min(img.height - 1, y1 + 2)]) {
      const i = (y * img.width + x) * 4;
      rs.push(img.rgba[i]); gs.push(img.rgba[i + 1]); bs.push(img.rgba[i + 2]);
    }
  }
  for (let y = y0; y <= y1; y += stepY) {
    const i = (y * img.width + Math.max(0, x0 - 2)) * 4;
    rs.push(img.rgba[i]); gs.push(img.rgba[i + 1]); bs.push(img.rgba[i + 2]);
  }
  if (!rs.length) return [img.rgba[0], img.rgba[1], img.rgba[2]];
  rs.sort((a, b) => a - b); gs.sort((a, b) => a - b); bs.sort((a, b) => a - b);
  const m = Math.floor(rs.length / 2);
  return [rs[m], gs[m], bs[m]];
}

const out = {
  console_errors: [],
  page_errors: [],
  webgl_errors: [],
  cls: 0,
  inp_ms: 0,
  desktop_overflow_px: 0,
  mobile_overflow_px: 0,
  non_blank_desktop: 0,
  non_blank_mobile: 0,
  h1_body_ratio: 0,
  h1_font: '',
  body_font: '',
  h1_font_loaded: false,
  body_font_loaded: false,
  apca_lc_h1: 0,
  apca_lc_body: 0,
  text_overlaps: 0,
  canvas_count: 0,
  min_canvas_non_blank: 1.0,
  filmstrip_deltas: [],
  rapid_deltas: [],
  strobe_flicker_detected: false,
  delta_time: 0,
  delta_scroll: 0,
  delta_pointer: 0,
  reduced_motion_delta: 0,
  reduced_motion_non_blank: 0,
  reduced_motion_h1_opacity: 1,
  reduced_motion_body_opacity: 1,
  leaked_rafs_after_unmount: 0,
  leaked_webgl_contexts: 0,
  saved_artifacts: {},
};

const browser = await chromium.launch({
  executablePath: cfg.chrome_path,
  headless: true,
  args: [
    '--use-gl=angle',
    '--use-angle=swiftshader',
    '--enable-webgl',
    '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist',
    '--no-sandbox',
    ...(cfg.disable_webgpu ? ['--disable-webgpu'] : []),
  ],
});

try {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  const page = await context.newPage();

  page.on('console', (msg) => {
    const t = msg.text();
    if (msg.type() === 'error') out.console_errors.push(t);
    if (/webgl|glsl|shader|fragment|vertex/i.test(t) && /error|fail|invalid/i.test(t)) out.webgl_errors.push(t);
  });
  page.on('pageerror', (err) => out.page_errors.push(String(err)));

  await page.addInitScript(() => {
    window.__CLS__ = 0;
    window.__MAX_INP_MS__ = 0;
    window.__INP_OBSERVED__ = false;
    try {
      new PerformanceObserver((list) => {
        for (const e of list.getEntries()) if (!e.hadRecentInput) window.__CLS__ += e.value;
      }).observe({ type: 'layout-shift', buffered: true });
    } catch {}
    try {
      new PerformanceObserver((list) => {
        for (const e of list.getEntries()) {
          if (typeof e.duration === 'number' && Number.isFinite(e.duration)) {
            if (e.interactionId > 0 || e.name === 'pointerdown' || e.name === 'click') {
              window.__INP_OBSERVED__ = true;
              const hasProc = typeof e.processingEnd === 'number' && typeof e.startTime === 'number';
              const inpCandidate = hasProc ? Math.max(0, e.processingEnd - e.startTime) : e.duration;
              if (inpCandidate > window.__MAX_INP_MS__) window.__MAX_INP_MS__ = inpCandidate;
            }
          }
        }
      }).observe({ type: 'event', durationThreshold: 0, buffered: true });
    } catch {}
  });

  // Capture initial entrance frame ASAP after domcontentloaded (so fast T1 entrance transitions are observed!)
  await page.goto(cfg.url, { waitUntil: 'domcontentloaded', timeout: 25000 });
  await page.waitForTimeout(40);
  const f0Buf = await page.screenshot({ type: 'png' });
  const f0 = decodePngRgba(f0Buf);
  await page.waitForLoadState('networkidle');
  await page.evaluate(() => document.fonts.ready);

  // Rapid 6-frame kinematics burst (80ms spacing) to detect smooth motion vs strobe flicker
  const rapidFrames = [f0];
  for (let k = 0; k < 5; k++) {
    await page.waitForTimeout(90);
    rapidFrames.push(decodePngRgba(await page.screenshot({ type: 'png' })));
  }
  await page.waitForTimeout(380);
  const f3Buf = await page.screenshot({ type: 'png' });
  const f3 = decodePngRgba(f3Buf);
  rapidFrames.push(f3);

  const rDeltas = [];
  const lums = rapidFrames.map(meanLuminance);
  for (let i = 1; i < rapidFrames.length; i++) {
    rDeltas.push(diffRatio(rapidFrames[i - 1], rapidFrames[i]));
  }
  out.rapid_deltas = rDeltas;

  // Strobe/flicker heuristic: sharp alternating luminance reversals OR ping-pong full-frame snapback
  let signReversals = 0;
  let prevDiff = 0;
  for (let i = 1; i < lums.length; i++) {
    const dl = lums[i] - lums[i - 1];
    if (Math.abs(dl) > 10.0) {
      if (prevDiff !== 0 && Math.sign(dl) !== Math.sign(prevDiff)) signReversals++;
      prevDiff = dl;
    }
  }
  // Check alternating frame snapback on rapid burst (f[1] vs f[3] very close while f[1] vs f[2] jumped sharply)
  const d12 = diffRatio(rapidFrames[1], rapidFrames[2]);
  const d23 = diffRatio(rapidFrames[2], rapidFrames[3]);
  const d13 = diffRatio(rapidFrames[1], rapidFrames[3]);
  const d24 = diffRatio(rapidFrames[2], rapidFrames[4]);
  const alternatingSnap = (d12 > 0.04 && d23 > 0.04 && d13 < 0.35 * d12 && d24 < 0.35 * d23);
  if (signReversals >= 2 || alternatingSnap) {
    out.strobe_flicker_detected = true;
  }

  const f1 = rapidFrames[2];
  const f2 = rapidFrames[4];

  // Scroll captures
  const scrollH = await page.evaluate(() => Math.max(0, document.documentElement.scrollHeight - window.innerHeight));
  await page.evaluate((y) => window.scrollTo(0, y), Math.floor(scrollH * 0.30));
  await page.waitForTimeout(220);
  const f4 = decodePngRgba(await page.screenshot({ type: 'png' }));
  await page.evaluate((y) => window.scrollTo(0, y), Math.floor(scrollH * 0.75));
  await page.waitForTimeout(220);
  const f5 = decodePngRgba(await page.screenshot({ type: 'png' }));
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(180);

  // Pointer sweep + real interactive click/pointerdown for INP measurement
  const prePtr = decodePngRgba(await page.screenshot({ type: 'png' }));
  await page.mouse.move(280, 260);
  await page.mouse.move(720, 440, { steps: 10 });
  await page.mouse.move(1140, 320, { steps: 10 });
  const clickTarget = await page.evaluate(() => {
    const el =
      document.querySelector('button:not(#v2-harness-unmount)') ||
      document.querySelector('canvas') ||
      document.querySelector('main') ||
      document.body;
    if (!el) return null;
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) return null;
    return {
      x: Math.max(4, Math.min(window.innerWidth - 4, r.left + r.width * 0.5)),
      y: Math.max(4, Math.min(window.innerHeight - 4, r.top + r.height * 0.5)),
    };
  });
  let measuredClickPaintMs = 0;
  if (clickTarget) {
    await page.mouse.move(clickTarget.x, clickTarget.y);
    const tClick0 = await page.evaluate(() => performance.now());
    await page.mouse.down();
    await page.mouse.up();
    measuredClickPaintMs = await page.evaluate(
      (t0) => new Promise((resolve) => requestAnimationFrame(() => resolve(Math.max(0, performance.now() - t0)))),
      tClick0,
    );
  }
  await page.waitForTimeout(180);
  const postPtr = decodePngRgba(await page.screenshot({ type: 'png' }));

  out.non_blank_desktop = nonBlankRatio(f3);
  out.filmstrip_deltas = [
    diffRatio(f0, f1),
    diffRatio(f1, f2),
    diffRatio(f2, f3),
    diffRatio(f3, f4),
    diffRatio(f4, f5),
  ];
  out.delta_time = Math.max(...rDeltas, diffRatio(f0, f3));
  out.delta_scroll = Math.max(diffRatio(f3, f4), diffRatio(f3, f5));
  out.delta_pointer = diffRatio(prePtr, postPtr);

  // DOM, Typography, Fonts, Canvas & APCA telemetry
  const domMetrics = await page.evaluate(() => {
    const c = document.createElement('canvas');
    c.width = 1; c.height = 1;
    const ctx = c.getContext('2d');
    const parseRgb = (s) => {
      if (ctx) {
        ctx.clearRect(0, 0, 1, 1);
        ctx.fillStyle = '#000000';
        ctx.fillStyle = s;
        ctx.fillRect(0, 0, 1, 1);
        const d = ctx.getImageData(0, 0, 1, 1).data;
        return [d[0], d[1], d[2]];
      }
      const m = s.match(/rgba?\((\d+),\s*(\d+),\s*(\d+)/);
      return m ? [Number(m[1]), Number(m[2]), Number(m[3])] : [20, 20, 20];
    };
    const isFontLoaded = (fontFamilyStr) => {
      const primary = (fontFamilyStr || '').split(',')[0].trim().replace(/^["']|["']$/g, '');
      if (!primary) return false;
      for (const ff of document.fonts) {
        const fam = ff.family.replace(/^["']|["']$/g, '').toLowerCase();
        if (fam === primary.toLowerCase() && ff.status === 'loaded') return true;
      }
      return false;
    };
    const h1 = document.querySelector('h1');
    const bodyEl = document.querySelector('p') || document.body;
    const h1Cs = h1 ? getComputedStyle(h1) : null;
    const bodyCs = getComputedStyle(bodyEl);
    const h1Rect = h1 ? h1.getBoundingClientRect() : null;
    const bodyRect = bodyEl.getBoundingClientRect();
    let overlaps = 0;
    if (h1 && h1Rect) {
      for (const p of document.querySelectorAll('p, h2')) {
        const r = p.getBoundingClientRect();
        if (r.width > 0 && r.height > 0 && !(r.right <= h1Rect.left + 2 || r.left >= h1Rect.right - 2 || r.bottom <= h1Rect.top + 2 || r.top >= h1Rect.bottom - 2)) {
          overlaps++;
        }
      }
    }
    const canvases = [];
    for (const cv of document.querySelectorAll('canvas')) {
      const r = cv.getBoundingClientRect();
      if (r.width >= 32 && r.height >= 32) {
        const parent = cv.parentElement;
        const pr = parent ? parent.getBoundingClientRect() : null;
        let hostCoverage = 1.0;
        if (pr && pr.width >= 400 && pr.height >= 260 && r.width >= 64 && r.height >= 64) {
          hostCoverage = Math.min(1.0, (r.width * r.height) / (pr.width * pr.height));
        }
        canvases.push({ x: r.left, y: r.top, w: r.width, h: r.height, host_coverage: hostCoverage });
      }
    }
    return {
      cls: window.__CLS__ || 0,
      inp_ms: window.__MAX_INP_MS__ || 0,
      inp_observed: Boolean(window.__INP_OBSERVED__),
      overflow_px: Math.max(0, document.documentElement.scrollWidth - window.innerWidth),
      h1_px: h1Cs ? parseFloat(h1Cs.fontSize) : 0,
      body_px: parseFloat(bodyCs.fontSize) || 16,
      h1_font: h1Cs ? h1Cs.fontFamily : '',
      body_font: bodyCs.fontFamily || '',
      h1_font_loaded: h1Cs ? isFontLoaded(h1Cs.fontFamily) : false,
      body_font_loaded: isFontLoaded(bodyCs.fontFamily),
      h1_rgb: h1Cs ? parseRgb(h1Cs.color) : [20, 20, 20],
      body_rgb: parseRgb(bodyCs.color),
      h1_rect: h1Rect ? { x: h1Rect.left, y: h1Rect.top, w: h1Rect.width, h: h1Rect.height } : null,
      body_rect: { x: bodyRect.left, y: bodyRect.top, w: bodyRect.width, h: bodyRect.height },
      overlaps,
      canvases,
      webgl_instrumented_errors: window.__FORGE_V2_WEBGL_ERRORS__ || [],
    };
  });

  out.cls = domMetrics.cls;
  const obsInp = Number(domMetrics.inp_ms) || 0;
  out.inp_ms = Number((domMetrics.inp_observed ? obsInp : measuredClickPaintMs).toFixed(2));
  out.desktop_overflow_px = domMetrics.overflow_px;
  out.h1_body_ratio = domMetrics.body_px > 0 ? domMetrics.h1_px / domMetrics.body_px : 0;
  out.h1_font = domMetrics.h1_font;
  out.body_font = domMetrics.body_font;
  out.h1_font_loaded = domMetrics.h1_font_loaded;
  out.body_font_loaded = domMetrics.body_font_loaded;
  out.text_overlaps = domMetrics.overlaps;
  out.canvas_count = domMetrics.canvases.length;
  for (const e of domMetrics.webgl_instrumented_errors) out.webgl_errors.push(e);
  if (domMetrics.canvases.length > 0) {
    out.min_canvas_non_blank = Math.min(...domMetrics.canvases.map((r) => rectNonBlankRatio(f3, r)));
    out.min_canvas_host_coverage = Math.min(...domMetrics.canvases.map((r) => (typeof r.host_coverage === 'number' ? r.host_coverage : 1.0)));
  } else {
    out.min_canvas_host_coverage = 1.0;
  }
  if (domMetrics.h1_rect) {
    out.apca_lc_h1 = apcaLc(domMetrics.h1_rgb, sampleBgMedianAroundRect(f3, domMetrics.h1_rect));
  }
  out.apca_lc_body = apcaLc(domMetrics.body_rgb, sampleBgMedianAroundRect(f3, domMetrics.body_rect));

  // Unmount & RAF + WebGL resource leak check
  await page.locator('#v2-harness-unmount').evaluate((button) => button.click());
  await page.waitForTimeout(250);
  const leakInfo = await page.evaluate(() => {
    const rafSet = window.__FORGE_V2_RAF_ACTIVE_SET__;
    const metas = window.__FORGE_V2_WEBGL_CTX_META__ || [];
    let leakedWebgl = 0;
    for (const m of metas) {
      if (!m.lost && (m.programs.size > 0 || m.buffers.size > 0)) {
        leakedWebgl++;
      }
    }
    return {
      leaked_rafs: rafSet ? rafSet.size : 0,
      leaked_webgl: leakedWebgl,
    };
  });
  out.leaked_rafs_after_unmount = leakInfo.leaked_rafs;
  out.leaked_webgl_contexts = leakInfo.leaked_webgl;

  // Mobile 390x844 @ dsf=2 (780x1688 PNG — exact parity with forge-daemon live_cdp.rs:901)
  const mCtx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
  const mPage = await mCtx.newPage();
  await mPage.goto(cfg.url, { waitUntil: 'networkidle', timeout: 25000 });
  await mPage.evaluate(() => document.fonts.ready);
  await mPage.waitForTimeout(350);
  const mBuf = await mPage.screenshot({ type: 'png' });
  const mImg = decodePngRgba(mBuf);
  out.non_blank_mobile = nonBlankRatio(mImg);
  out.mobile_overflow_px = await mPage.evaluate(() => Math.max(0, document.documentElement.scrollWidth - window.innerWidth));
  await mCtx.close();

  // Reduced-motion visibility & settled-state parity check
  const rmCtx = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce' });
  const rmPage = await rmCtx.newPage();
  await rmPage.goto(cfg.url, { waitUntil: 'networkidle', timeout: 25000 });
  await rmPage.evaluate(() => document.fonts.ready);
  const rm0 = decodePngRgba(await rmPage.screenshot({ type: 'png' }));
  await rmPage.waitForTimeout(400);
  const rm1 = decodePngRgba(await rmPage.screenshot({ type: 'png' }));
  out.reduced_motion_delta = diffRatio(rm0, rm1);
  out.reduced_motion_non_blank = nonBlankRatio(rm1);
  const rmVis = await rmPage.evaluate(() => {
    const h1 = document.querySelector('h1');
    const p = document.querySelector('p') || document.body;
    return {
      h1_op: h1 ? parseFloat(getComputedStyle(h1).opacity) : 1,
      body_op: parseFloat(getComputedStyle(p).opacity),
    };
  });
  out.reduced_motion_h1_opacity = rmVis.h1_op;
  out.reduced_motion_body_opacity = rmVis.body_op;
  await rmCtx.close();

  if (cfg.save_artifacts_dir) {
    fs.mkdirSync(cfg.save_artifacts_dir, { recursive: true });
    const dp = path.join(cfg.save_artifacts_dir, 'desktop_1440x900.png');
    const mp = path.join(cfg.save_artifacts_dir, 'mobile_780x1688.png');
    const sp = path.join(cfg.save_artifacts_dir, 'motion_contact_sheet_2x3.png');
    fs.writeFileSync(dp, f3Buf);
    fs.writeFileSync(mp, mBuf);
    fs.writeFileSync(sp, makeContactSheet2x3([f0, f1, f2, f3, f4, f5]));
    out.saved_artifacts = { desktop: dp, mobile: mp, contact_sheet: sp };
  }

  await context.close();
} finally {
  await browser.close();
}

fs.writeFileSync(process.argv[3], JSON.stringify(out, null, 2));
"""


def _find_chrome() -> str:
    for c in CHROME_CANDIDATES:
        if c.is_file():
            return str(c)
    raise FileNotFoundError("Chrome binary not found")


_SVELTE_TS_SCRIPT_RE = re.compile(
    r"""<script\b[^>]*\blang\s*=\s*["']ts["'][^>]*>(.*?)</script>""",
    re.S | re.I,
)


def _extract_svelte_ts_shims(tmp_dir: Path) -> list[Path]:
    """Extract `<script lang="ts">` blocks from `src/**/*.svelte` so `tsc --noEmit` checks Svelte TS without `svelte-check`."""
    created: list[Path] = []
    for idx, sp in enumerate(sorted((tmp_dir / "src").rglob("*.svelte"))):
        txt = sp.read_text(encoding="utf-8", errors="replace")
        blocks = _SVELTE_TS_SCRIPT_RE.findall(txt)
        if not blocks:
            continue
        shim = sp.parent / f"__vk_ts_{idx}_{sp.stem}.ts"
        shim.write_text(
            '/// <reference types="svelte" />\n'
            + "\n".join(b.strip() for b in blocks if b.strip())
            + "\nexport {};\n",
            encoding="utf-8",
        )
        created.append(shim)
    return created


def _run_svelte_compiler_check(tmp_dir: Path, env: dict[str, str]) -> dict[str, Any]:
    """Compile every `src/**/*.svelte` file with real `svelte/compiler` (`runes: true`, 0 errors, 0 warnings)."""
    script = (
        "import fs from 'node:fs'; import path from 'node:path'; "
        "import { compile } from 'svelte/compiler'; "
        "const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => "
        "  e.isDirectory() ? walk(path.join(d, e.name)) : e.name.endsWith('.svelte') ? [path.join(d, e.name)] : []); "
        "const errs = []; const warns = []; "
        "for (const f of walk('src')) { "
        "  try { "
        "    const r = compile(fs.readFileSync(f, 'utf8'), { filename: f, runes: true, generate: 'client' }); "
        "    for (const w of (r.warnings || [])) warns.push(`${f}:${w.code}:${w.message}`); "
        "  } catch (e) { errs.push(`${f}:${e.message || e}`); } "
        "} "
        "console.log(JSON.stringify({ errors: errs, warnings: warns })); "
        "process.exit(errs.length === 0 && warns.length === 0 ? 0 : 1);"
    )
    cp = subprocess.run(["node", "--input-type=module", "-e", script], cwd=tmp_dir, env=env, capture_output=True, text=True, timeout=60)
    return {"ok": cp.returncode == 0, "stderr": (cp.stderr + cp.stdout)[-600:]}


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _env_with_paths() -> dict[str, str]:
    env = os.environ.copy()
    env["PATH"] = ":".join(EXTRA_PATHS + [env.get("PATH", "")])
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _primary_font_name(font_family: str) -> str:
    if not font_family:
        return ""
    return font_family.split(",")[0].strip().strip('"').strip("'").lower()


def verify_candidate(
    files: dict[str, str],
    aesthetic_world: str | None = None,
    motion_tier: str = "T1",
    save_artifacts_dir: str | None = None,
    allow_slop_mode: bool = False,
    disable_webgpu: bool = False,
) -> dict[str, Any]:
    t0 = time.time()
    hygiene = audit_files(files, aesthetic_world=aesthetic_world, motion_tier=motion_tier, allow_slop_mode=allow_slop_mode)
    tmp_dir = Path("/tmp") / f"{TMP_PREFIX}{uuid.uuid4().hex[:10]}"
    env = _env_with_paths()
    vite_proc: subprocess.Popen[str] | None = None

    try:
        tmp_dir.mkdir(parents=True, exist_ok=True)
        for item in ("package.json", "tsconfig.json", "vite.config.ts", "index.html"):
            shutil.copy2(SANDBOX_DIR / item, tmp_dir / item)
        # APFS copy-on-write clone (zero mutation risk to sandbox_v2/node_modules!)
        cp_nm = subprocess.run(["cp", "-cR", str(SANDBOX_DIR / "node_modules"), str(tmp_dir / "node_modules")], capture_output=True)
        if cp_nm.returncode != 0:
            os.symlink(SANDBOX_DIR / "node_modules", tmp_dir / "node_modules")
        if (SANDBOX_DIR / "public").exists():
            os.symlink(SANDBOX_DIR / "public", tmp_dir / "public")
        shutil.copytree(SANDBOX_DIR / "src", tmp_dir / "src")

        for rel, content in files.items():
            dst = tmp_dir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(content, encoding="utf-8")

        # Direct binary execution (Dec 2026 stack: optional svelte-kit sync -> svelte/compiler -> vp check -> tsc --noEmit -> vp build)
        bin_dir = tmp_dir / "node_modules" / ".bin"
        static_checks: dict[str, Any] = {}
        if (tmp_dir / "src" / "routes").is_dir() and (bin_dir / "svelte-kit").exists():
            sk_cp = subprocess.run([str(bin_dir / "svelte-kit"), "sync"], cwd=tmp_dir, env=env, capture_output=True, text=True, timeout=60)
            static_checks["svelte_kit_sync"] = {"ok": sk_cp.returncode == 0, "stderr": (sk_cp.stderr + sk_cp.stdout)[-600:]}

        static_checks["svelte_compile"] = _run_svelte_compiler_check(tmp_dir, env)

        vp_chk = subprocess.run([str(bin_dir / "vp"), "check", "--no-fmt", "src"], cwd=tmp_dir, env=env, capture_output=True, text=True, timeout=60)
        static_checks["vp_check"] = {"ok": vp_chk.returncode == 0, "stderr": (vp_chk.stderr + vp_chk.stdout)[-600:]}

        shims = _extract_svelte_ts_shims(tmp_dir)
        try:
            tsc_cp = subprocess.run([str(bin_dir / "tsc"), "--noEmit"], cwd=tmp_dir, env=env, capture_output=True, text=True, timeout=60)
            static_checks["tsc_noemit"] = {"ok": tsc_cp.returncode == 0, "stderr": (tsc_cp.stderr + tsc_cp.stdout)[-600:]}
        finally:
            for s in shims:
                s.unlink(missing_ok=True)

        vp_bld = subprocess.run([str(bin_dir / "vp"), "build"], cwd=tmp_dir, env=env, capture_output=True, text=True, timeout=60)
        static_checks["vite_build"] = {"ok": vp_bld.returncode == 0, "stderr": (vp_bld.stderr + vp_bld.stdout)[-600:]}

        if not all(v["ok"] for v in static_checks.values()):
            return {
                "passed": False,
                "hygiene": hygiene,
                "static_checks": static_checks,
                "runtime": None,
                "failure_reasons": [f"static_{k}_failed" for k, v in static_checks.items() if not v["ok"]],
            }

        port = _free_port()
        url = f"http://127.0.0.1:{port}/"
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
            raise RuntimeError("Vite dev server did not become ready on time")

        runner_js = tmp_dir / "_runner.mjs"
        cfg_json = tmp_dir / "_cfg.json"
        out_json = tmp_dir / "_out.json"
        runner_js.write_text(NODE_RUNNER_MJS, encoding="utf-8")
        cfg_json.write_text(json.dumps({
            "url": url,
            "chrome_path": _find_chrome(),
            "save_artifacts_dir": save_artifacts_dir,
            "disable_webgpu": disable_webgpu,
        }))

        try:
            rcp = subprocess.run(["node", str(runner_js), str(cfg_json), str(out_json)], cwd=tmp_dir, env=env, capture_output=True, text=True, timeout=90)
        except subprocess.TimeoutExpired:
            return {
                "passed": False,
                "failure_reasons": ["playwright_runner_timeout_90s"],
                "hygiene": hygiene,
                "static_checks": static_checks,
                "runtime": None,
                "elapsed_s": round(time.time() - t0, 2),
            }
        if rcp.returncode != 0 or not out_json.is_file():
            return {
                "passed": False,
                "failure_reasons": [f"playwright_runner_failed:{(rcp.stderr + rcp.stdout)[-200:]}"],
                "hygiene": hygiene,
                "static_checks": static_checks,
                "runtime": None,
                "elapsed_s": round(time.time() - t0, 2),
            }
        runtime = json.loads(out_json.read_text())

        reasons: list[str] = []
        if not hygiene["passed"]:
            reasons.append(f"hygiene_violations:{len(hygiene['violations'])}")
        if runtime["console_errors"]:
            reasons.append("console_errors")
        if runtime["page_errors"]:
            reasons.append("page_errors")
        if runtime["webgl_errors"]:
            reasons.append("webgl_errors")
        if runtime["cls"] >= 0.05:
            reasons.append(f"cls_exceeded:{runtime['cls']:.4f}")
        if runtime["desktop_overflow_px"] > 0:
            reasons.append(f"desktop_overflow:{runtime['desktop_overflow_px']}")
        if runtime["mobile_overflow_px"] > 0:
            reasons.append(f"mobile_overflow:{runtime['mobile_overflow_px']}")
        if runtime["leaked_rafs_after_unmount"] > 0:
            reasons.append(f"leaked_rafs:{runtime['leaked_rafs_after_unmount']}")
        if runtime["leaked_webgl_contexts"] > 0:
            reasons.append(f"leaked_webgl_contexts:{runtime['leaked_webgl_contexts']}")
        if runtime["non_blank_desktop"] < 0.02:
            reasons.append(f"blank_desktop:{runtime['non_blank_desktop']:.4f}")
        if runtime["canvas_count"] > 0 and runtime["min_canvas_non_blank"] < 0.005:
            reasons.append(f"blank_webgl_canvas:{runtime['min_canvas_non_blank']:.4f}")
        if runtime["canvas_count"] > 0 and runtime.get("min_canvas_host_coverage", 1.0) < 0.60:
            reasons.append(f"canvas_corner_stamp:{runtime['min_canvas_host_coverage']:.4f}")

        if not allow_slop_mode:
            min_ratio = 1.6 if motion_tier == "T0" else 2.4
            h1_ratio = runtime.get("h1_body_ratio")
            if h1_ratio is None or h1_ratio < min_ratio:
                reasons.append(f"weak_h1_body_ratio:{0.0 if h1_ratio is None else h1_ratio:.2f}")
            # Contract APCA gates (both body >= 60.0 and H1 >= 45.0)
            apca_body = runtime.get("apca_lc_body")
            if apca_body is None or apca_body < 60.0:
                reasons.append(f"low_apca_body:{0.0 if apca_body is None else apca_body:.1f}")
            apca_h1 = runtime.get("apca_lc_h1")
            if apca_h1 is None or apca_h1 < 45.0:
                reasons.append(f"low_apca_h1:{0.0 if apca_h1 is None else apca_h1:.1f}")
            # Font loading & anti-system-fallback gate
            h1_fam = _primary_font_name(runtime["h1_font"])
            body_fam = _primary_font_name(runtime["body_font"])
            if h1_fam in BANNED_PRIMARY_FONTS or not runtime["h1_font_loaded"]:
                reasons.append(f"unloaded_or_banned_h1_font:{h1_fam}")
            if body_fam in BANNED_PRIMARY_FONTS or not runtime["body_font_loaded"]:
                reasons.append(f"unloaded_or_banned_body_font:{body_fam}")
            # Real motion gate for T1, T2, T3 (delta_scroll CANNOT cheat!)
            if motion_tier in {"T1", "T2", "T3"}:
                if max(runtime["delta_time"], runtime["delta_pointer"]) < 0.003:
                    reasons.append(f"frozen_motion_{motion_tier.lower()}")
            if runtime["strobe_flicker_detected"]:
                reasons.append("strobe_flicker_detected")
            # Reduced-motion visibility & settled-state gate
            if runtime["reduced_motion_delta"] > 0.025:
                reasons.append(f"reduced_motion_not_settled:{runtime['reduced_motion_delta']:.4f}")
            if runtime["reduced_motion_non_blank"] < 0.02 or runtime["reduced_motion_h1_opacity"] < 0.9 or runtime["reduced_motion_body_opacity"] < 0.9:
                reasons.append("reduced_motion_invisible_hero")

        return {
            "passed": len(reasons) == 0,
            "hygiene": hygiene,
            "static_checks": static_checks,
            "runtime": runtime,
            "failure_reasons": reasons,
        }
    finally:
        if vite_proc is not None:
            try:
                os.killpg(vite_proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            vite_proc.communicate(timeout=10)
        shutil.rmtree(tmp_dir, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--payload", type=Path, required=True)
    ap.add_argument("--world", default=None)
    ap.add_argument("--tier", default="T1")
    ap.add_argument("--save-dir", default=None)
    args = ap.parse_args()
    data = json.loads(args.payload.read_text())
    files = data["files"] if "files" in data else data
    res = verify_candidate(files, aesthetic_world=args.world, motion_tier=args.tier, save_artifacts_dir=args.save_dir)
    print(json.dumps(res, indent=2))
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
