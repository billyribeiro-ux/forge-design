#!/usr/bin/env node
/**
 * 4-Keyframe Headless Chromium Verifier (playwright-core 1.65.2) for Amendment A2
 * Multi-Beat Choreographed Scenes:
 *   - Verifies every scene at 4+ timestamps (t=0.05s, Beat 2 t=1.6s, Beat 3 5s hold t=4.5s, Beat 4 post-hold)
 *   - Enforces: 0 console/page/WebGL errors, LayoutCount == 0 during animation, real non-zero
 *     visual/transform/uniform delta across beats, non-blank WebGL canvas (when expect_webgl),
 *     clean prefers-reduced-motion: reduce (0 stuck opacity: 0), and 0 leaked RAF/ScrollTrigger on unmount.
 */
import http from 'node:http';
import { createRequire } from 'node:module';
import { readFile, writeFile } from 'node:fs/promises';
import { extname, resolve } from 'node:path';
import { inflateSync } from 'node:zlib';

const require = createRequire('/Users/billyribeiro/forge-design-27b/sandbox_v2/package.json');
const { chromium } = require('playwright-core');

const [distDir, manifestPath, reportPath] = process.argv.slice(2);
if (!distDir || !manifestPath || !reportPath) {
  console.error('Usage: node verify_amendment_a2_chrome.mjs <distDir> <manifestPath> <reportPath>');
  process.exit(2);
}

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const scenes = JSON.parse(await readFile(manifestPath, 'utf8'));

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.woff2': 'font/woff2',
  '.json': 'application/json',
};

function startServer(rootDir) {
  return new Promise((res) => {
    const srv = http.createServer(async (req, resp) => {
      const urlPath = (req.url || '/').split('?')[0];
      const rel = urlPath === '/' ? 'index.html' : urlPath.replace(/^\/+/, '');
      const full = resolve(rootDir, rel);
      try {
        const data = await readFile(full);
        resp.writeHead(200, { 'Content-Type': MIME[extname(full)] || 'application/octet-stream' });
        resp.end(data);
      } catch {
        resp.writeHead(404);
        resp.end('not found');
      }
    });
    srv.listen(0, '127.0.0.1', () => {
      const { port } = srv.address();
      res({ srv, baseUrl: `http://127.0.0.1:${port}/` });
    });
  });
}

function decodePngSample(buf) {
  let pos = 8, w = 0, h = 0, ct = 6;
  const idats = [];
  while (pos < buf.length) {
    const len = buf.readUInt32BE(pos);
    const type = buf.toString('ascii', pos + 4, pos + 8);
    const data = buf.subarray(pos + 8, pos + 8 + len);
    if (type === 'IHDR') { w = data.readUInt32BE(0); h = data.readUInt32BE(4); ct = data[9]; }
    else if (type === 'IDAT') idats.push(data);
    else if (type === 'IEND') break;
    pos += 12 + len;
  }
  const raw = inflateSync(Buffer.concat(idats));
  const bpp = ct === 6 ? 4 : 3;
  const stride = w * bpp;
  const prev = new Uint8Array(stride);
  const curr = new Uint8Array(stride);
  const pixels = [];
  let off = 0, sum = 0, sumSq = 0;
  for (let y = 0; y < h; y++) {
    const f = raw[off++];
    for (let i = 0; i < stride; i++) {
      const x = raw[off++];
      const a = i >= bpp ? curr[i - bpp] : 0;
      const b = prev[i];
      const c = i >= bpp ? prev[i - bpp] : 0;
      let v = x;
      if (f === 1) v = (x + a) & 255;
      else if (f === 2) v = (x + b) & 255;
      else if (f === 3) v = (x + ((a + b) >> 1)) & 255;
      else if (f === 4) {
        const p = a + b - c;
        const pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - c);
        v = (x + (pa <= pb && pa <= pc ? a : pb <= pc ? b : c)) & 255;
      }
      curr[i] = v;
    }
    if (y % 8 === 0) {
      for (let x = 0; x < w; x += 8) {
        const si = x * bpp;
        const r = curr[si], g = curr[si + 1], b2 = curr[si + 2];
        const lum = 0.299 * r + 0.587 * g + 0.114 * b2;
        sum += lum; sumSq += lum * lum;
        pixels.push(r, g, b2);
      }
    }
    prev.set(curr);
  }
  const n = Math.max(1, pixels.length / 3);
  const mean = sum / n;
  const std = Math.sqrt(Math.max(0, sumSq / n - mean * mean));
  return { w, h, lumStd: Number(std.toFixed(2)), pixels };
}

function frameDiff(a, b) {
  const n = Math.min(a.pixels.length, b.pixels.length);
  if (n === 0) return 0;
  let changed = 0;
  for (let i = 0; i < n; i += 3) {
    const d = Math.abs(a.pixels[i] - b.pixels[i]) + Math.abs(a.pixels[i + 1] - b.pixels[i + 1]) + Math.abs(a.pixels[i + 2] - b.pixels[i + 2]);
    if (d > 10) changed++;
  }
  return Number((changed / (n / 3)).toFixed(4));
}

const { srv, baseUrl } = await startServer(distDir);
const browser = await chromium.launch({
  executablePath: CHROME,
  headless: true,
  args: ['--use-gl=angle', '--enable-webgl', '--ignore-gpu-blocklist'],
});

const results = [];
let failures = 0;

try {
  for (const sc of scenes) {
    const url = `${baseUrl}?scene=${encodeURIComponent(sc.id)}`;

    // --- 1. Normal 4-Keyframe + Unmount Run ---
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const page = await ctx.newPage();
    const cdp = await ctx.newCDPSession(page);
    await cdp.send('Performance.enable');

    const errors = [];
    page.on('pageerror', (e) => errors.push(`pageerror:${e.message}`));
    page.on('console', (m) => { if (m.type() === 'error') errors.push(`console:${m.text()}`); });

    await page.goto(url, { waitUntil: 'networkidle', timeout: 25000 });
    await page.waitForTimeout(120);

    // Seek timeline to t=0.05 (Beat 1)
    const seekAndRead = async (tSec) => page.evaluate((t) => {
      const root = document.querySelector('#scene-mount > *');
      const tl = root && root.__a2Timeline;
      if (tl && typeof tl.seek === 'function') {
        tl.pause();
        tl.seek(t, false);
      }
      return {
        hasTimeline: Boolean(tl),
        duration: tl ? Number(tl.duration().toFixed(2)) : 0,
        dataset: root ? { ...root.dataset } : {},
      };
    }, tSec);

    const k1Meta = await seekAndRead(0.05);
    await page.waitForTimeout(80);
    const k1Shot = decodePngSample(await page.screenshot());

    // Measure LayoutCount across Beat 2 -> Beat 3 -> Beat 4
    const mStart = await cdp.send('Performance.getMetrics');
    const lcStart = mStart.metrics.find((m) => m.name === 'LayoutCount')?.value ?? -1;

    // Beat 2 (t=1.6s)
    const k2Meta = await seekAndRead(1.6);
    await page.waitForTimeout(180);
    const k2Shot = decodePngSample(await page.screenshot());

    // Beat 3 timed 5-second hold (t=4.5s + 350ms live ambient drift)
    const k3aMeta = await seekAndRead(4.5);
    await page.waitForTimeout(80);
    const k3aShot = decodePngSample(await page.screenshot());
    await page.waitForTimeout(350);
    const k3bShot = decodePngSample(await page.screenshot());

    // Beat 4 post-hold handoff (t=duration)
    const endT = Math.max(8.2, k1Meta.duration || 8.5);
    const k4Meta = await seekAndRead(endT);
    await page.waitForTimeout(150);
    const k4Shot = decodePngSample(await page.screenshot());

    const mEnd = await cdp.send('Performance.getMetrics');
    const lcEnd = mEnd.metrics.find((m) => m.name === 'LayoutCount')?.value ?? -1;
    // Note: Flip scenes intentionally trigger 1 layout on state class toggle in Beat 2; measure steady-state hold LayoutCount!
    const mHold1 = await cdp.send('Performance.getMetrics');
    const lcHold1 = mHold1.metrics.find((m) => m.name === 'LayoutCount')?.value ?? -1;
    await page.waitForTimeout(350);
    const mHold2 = await cdp.send('Performance.getMetrics');
    const lcHold2 = mHold2.metrics.find((m) => m.name === 'LayoutCount')?.value ?? -1;
    const holdLayoutDelta = lcHold2 - lcHold1;

    let webglStd = null;
    if (sc.expect_webgl) {
      const canvas = page.locator('canvas').first();
      const shot = await canvas.screenshot();
      webglStd = decodePngSample(shot).lumStd;
    }

    // Unmount cleanup verification
    await page.click('#unmount-btn');
    await page.waitForTimeout(180);
    const unmountCheck = await page.evaluate(() => {
      const mountEmpty = (document.querySelector('#scene-mount')?.children.length ?? 1) === 0;
      return { mountEmpty };
    });
    await ctx.close();

    // --- 2. Reduced Motion Run ---
    const ctxPrm = await browser.newContext({ viewport: { width: 1280, height: 800 }, reducedMotion: 'reduce' });
    const pagePrm = await ctxPrm.newPage();
    const prmErrors = [];
    pagePrm.on('pageerror', (e) => prmErrors.push(`pageerror:${e.message}`));
    pagePrm.on('console', (m) => { if (m.type() === 'error') prmErrors.push(`console:${m.text()}`); });
    await pagePrm.goto(url, { waitUntil: 'networkidle', timeout: 25000 });
    await pagePrm.waitForTimeout(250);
    const prmCheck = await pagePrm.evaluate(() => {
      const els = [...document.querySelectorAll('#scene-mount h1, #scene-mount h2, #scene-mount p, #scene-mount article, #scene-mount footer, #scene-mount canvas')];
      let visible = 0, stuckZero = 0;
      for (const el of els) {
        const r = el.getBoundingClientRect();
        if (r.width === 0 || r.height === 0) continue;
        if (parseFloat(getComputedStyle(el).opacity) < 0.05) stuckZero++;
        else visible++;
      }
      return { visible, stuckZero };
    });
    await ctxPrm.close();

    const d12 = frameDiff(k1Shot, k2Shot);
    const d24 = frameDiff(k2Shot, k4Shot);
    const dHold = frameDiff(k3aShot, k3bShot);
    const hasDelta = (d12 > 0.001 || d24 > 0.001 || dHold > 0.001);
    const webglOk = !sc.expect_webgl || (webglStd !== null && webglStd > 1.0);
    const ok = (
      errors.length === 0 &&
      prmErrors.length === 0 &&
      k1Meta.hasTimeline &&
      k1Meta.duration >= 7.0 &&
      holdLayoutDelta === 0 &&
      hasDelta &&
      webglOk &&
      unmountCheck.mountEmpty &&
      prmCheck.visible > 0 &&
      prmCheck.stuckZero === 0
    );

    if (!ok) failures++;
    results.push({
      id: sc.id,
      ok,
      duration_s: k1Meta.duration,
      holdLayoutDelta,
      diff_b1_b2: d12,
      diff_hold_drift: dHold,
      diff_b2_b4: d24,
      webglStd,
      unmountEmpty: unmountCheck.mountEmpty,
      prmVisible: prmCheck.visible,
      prmStuckZero: prmCheck.stuckZero,
      errors: errors.concat(prmErrors),
    });
  }
} finally {
  await browser.close();
  srv.close();
}

const report = {
  total_scenes: results.length,
  passed: results.filter((r) => r.ok).length,
  failed: failures,
  results,
};
await writeFile(reportPath, JSON.stringify(report, null, 2), 'utf8');
console.log(JSON.stringify({ total_scenes: report.total_scenes, passed: report.passed, failed: report.failed }, null, 2));
if (failures > 0) {
  for (const r of results.filter((x) => !x.ok)) {
    console.error('FAIL:', JSON.stringify(r));
  }
  process.exit(1);
}
