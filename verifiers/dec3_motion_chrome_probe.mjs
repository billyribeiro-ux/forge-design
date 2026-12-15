import { createRequire } from 'node:module';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { resolve, sep, join } from 'node:path';
import { inflateSync } from 'node:zlib';

const require = createRequire(new URL('../sandbox_v2/package.json', import.meta.url));
const { chromium } = require('playwright-core');

const [chromePath, buildDir, outDir] = process.argv.slice(2);
if (!chromePath || !buildDir || !outDir) {
  console.error('Usage: node dec3_motion_chrome_probe.mjs <chromePath> <buildDir> <outDir>');
  process.exit(2);
}

await mkdir(outDir, { recursive: true });

function decodePngRgba(buf) {
  let pos = 8;
  let width = 0;
  let height = 0;
  let bitDepth = 8;
  let colorType = 6;
  const idats = [];
  while (pos < buf.length) {
    const len = buf.readUInt32BE(pos);
    const type = buf.toString('ascii', pos + 4, pos + 8);
    const data = buf.subarray(pos + 8, pos + 8 + len);
    if (type === 'IHDR') {
      width = data.readUInt32BE(0);
      height = data.readUInt32BE(4);
      bitDepth = data[8];
      colorType = data[9];
    } else if (type === 'IDAT') {
      idats.push(data);
    } else if (type === 'IEND') {
      break;
    }
    pos += 12 + len;
  }
  const raw = inflateSync(Buffer.concat(idats));
  const bpp = colorType === 6 ? 4 : colorType === 2 ? 3 : 4;
  const stride = width * bpp;
  const out = new Uint8Array(width * height * 4);
  const prev = new Uint8Array(stride);
  const curr = new Uint8Array(stride);
  let offset = 0;
  for (let y = 0; y < height; y++) {
    const filter = raw[offset++];
    for (let i = 0; i < stride; i++) {
      const x = raw[offset++];
      const a = i >= bpp ? curr[i - bpp] : 0;
      const b = prev[i];
      const c = i >= bpp ? prev[i - bpp] : 0;
      let val = x;
      if (filter === 1) val = (x + a) & 255;
      else if (filter === 2) val = (x + b) & 255;
      else if (filter === 3) val = (x + ((a + b) >> 1)) & 255;
      else if (filter === 4) {
        const p = a + b - c;
        const pa = Math.abs(p - a);
        const pb = Math.abs(p - b);
        const pc = Math.abs(p - c);
        const pr = pa <= pb && pa <= pc ? a : pb <= pc ? b : c;
        val = (x + pr) & 255;
      }
      curr[i] = val;
    }
    for (let x = 0; x < width; x++) {
      const di = (y * width + x) * 4;
      const si = x * bpp;
      out[di] = curr[si];
      out[di + 1] = curr[si + 1];
      out[di + 2] = curr[si + 2];
      out[di + 3] = bpp === 4 ? curr[si + 3] : 255;
    }
    prev.set(curr);
  }
  return { width, height, bitDepth, rgba: out };
}

function diffRatio(a, b) {
  if (!a || !b || a.width !== b.width || a.height !== b.height) return 1;
  const n = a.width * a.height;
  let changed = 0;
  for (let i = 0; i < n; i++) {
    const k = i * 4;
    const d = Math.abs(a.rgba[k] - b.rgba[k]) + Math.abs(a.rgba[k + 1] - b.rgba[k + 1]) + Math.abs(a.rgba[k + 2] - b.rgba[k + 2]);
    if (d > 14) changed++;
  }
  return Number((changed / n).toFixed(5));
}

function nonBlankRatio(img) {
  const n = img.width * img.height;
  const r0 = img.rgba[0], g0 = img.rgba[1], b0 = img.rgba[2];
  let diff = 0;
  for (let i = 0; i < n; i++) {
    const k = i * 4;
    if (Math.abs(img.rgba[k] - r0) + Math.abs(img.rgba[k + 1] - g0) + Math.abs(img.rgba[k + 2] - b0) > 18) diff++;
  }
  return Number((diff / n).toFixed(5));
}

const originUrl = 'https://forge-dec3.test/';
const rootResolved = resolve(buildDir);

async function attachRoutes(context) {
  await context.route('**/*', async (route) => {
    const reqUrl = new URL(route.request().url());
    if (reqUrl.origin !== new URL(originUrl).origin) {
      return route.abort();
    }
    let pathname = decodeURIComponent(reqUrl.pathname);
    if (pathname === '/' || pathname === '') pathname = '/index.html';
    const target = resolve(rootResolved, '.' + pathname);
    if (!target.startsWith(rootResolved + sep) && target !== rootResolved) {
      return route.abort();
    }
    try {
      await readFile(target);
      await route.fulfill({ path: target });
    } catch {
      await route.fulfill({ status: 404, body: 'Not found' });
    }
  });
}

const browser = await chromium.launch({
  executablePath: chromePath,
  headless: true,
  args: ['--enable-webgl', '--ignore-gpu-blocklist', '--use-gl=angle'],
});

const out = {
  console_errors: [],
  page_errors: [],
  webgl_errors: [],
  chrome_cls: 0,
  desktop_overflow_px: 0,
  mobile_overflow_px: 0,
  delta_time: 0,
  delta_scroll: 0,
  delta_pointer: 0,
  reduced_motion_delta: 0,
  reduced_motion_h1_opacity: 1,
  reduced_motion_body_opacity: 1,
  leaked_rafs_after_unmount: 0,
  leaked_webgl_contexts: 0,
  non_blank_desktop: 0,
  canvas_count: 0,
  artifacts: {},
};

try {
  // 1. Desktop 1440x900 motion + leak + CLS probe
  const deskCtx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  await attachRoutes(deskCtx);
  await deskCtx.addInitScript(() => {
    window.__FORGE_CLS__ = 0;
    window.__FORGE_RAF_ACTIVE__ = new Set();
    window.__FORGE_WEBGL_CTXS__ = [];
    window.__FORGE_WEBGL_ERRORS__ = [];

    new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) {
        if (!entry.hadRecentInput) window.__FORGE_CLS__ += entry.value;
      }
    }).observe({ type: 'layout-shift', buffered: true });

    const origRaf = window.requestAnimationFrame.bind(window);
    const origCancel = window.cancelAnimationFrame.bind(window);
    window.requestAnimationFrame = (cb) => {
      const id = origRaf((ts) => {
        window.__FORGE_RAF_ACTIVE__.delete(id);
        cb(ts);
      });
      window.__FORGE_RAF_ACTIVE__.add(id);
      return id;
    };
    window.cancelAnimationFrame = (id) => {
      window.__FORGE_RAF_ACTIVE__.delete(id);
      return origCancel(id);
    };

    const origGetCtx = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (type, ...args) {
      const ctx = origGetCtx.call(this, type, ...args);
      if (ctx && (type === 'webgl2' || type === 'webgl' || type === 'experimental-webgl')) {
        if (!window.__FORGE_WEBGL_CTXS__.includes(ctx)) {
          window.__FORGE_WEBGL_CTXS__.push(ctx);
        }
        const origCompile = ctx.compileShader.bind(ctx);
        ctx.compileShader = (shader) => {
          origCompile(shader);
          if (!ctx.getShaderParameter(shader, ctx.COMPILE_STATUS)) {
            window.__FORGE_WEBGL_ERRORS__.push(ctx.getShaderInfoLog(shader) || 'compileShader failed');
          }
        };
        const origLink = ctx.linkProgram.bind(ctx);
        ctx.linkProgram = (prog) => {
          origLink(prog);
          if (!ctx.getProgramParameter(prog, ctx.LINK_STATUS)) {
            window.__FORGE_WEBGL_ERRORS__.push(ctx.getProgramInfoLog(prog) || 'linkProgram failed');
          }
        };
      }
      return ctx;
    };
  });

  const page = await deskCtx.newPage();
  page.on('pageerror', (err) => out.page_errors.push(err.message));
  page.on('console', (msg) => {
    if (msg.type() === 'error') {
      const txt = msg.text();
      out.console_errors.push(txt);
      if (/webgl|glsl|shader/i.test(txt)) out.webgl_errors.push(txt);
    }
  });

  await page.goto(originUrl, { waitUntil: 'domcontentloaded', timeout: 25000 });
  await page.waitForTimeout(120);
  const f0Buf = await page.screenshot({ type: 'png' });
  const f0 = decodePngRgba(f0Buf);
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(350);
  const f1Buf = await page.screenshot({ type: 'png' });
  const f1 = decodePngRgba(f1Buf);
  await page.waitForTimeout(450);
  const f2Buf = await page.screenshot({ type: 'png' });
  const f2 = decodePngRgba(f2Buf);

  // Save canonical desktop render
  const deskPath = join(outDir, 'desktop_1440x900.png');
  await writeFile(deskPath, f2Buf);
  out.artifacts.desktop = deskPath;
  out.non_blank_desktop = nonBlankRatio(f2);

  // Scroll probe
  const scrollH = await page.evaluate(() => Math.max(0, document.documentElement.scrollHeight - window.innerHeight));
  await page.evaluate((y) => window.scrollTo(0, y), Math.floor(scrollH * 0.45));
  await page.waitForTimeout(260);
  const f3Buf = await page.screenshot({ type: 'png' });
  const f3 = decodePngRgba(f3Buf);

  await page.evaluate((y) => window.scrollTo(0, y), Math.floor(scrollH * 0.85));
  await page.waitForTimeout(260);
  const f4Buf = await page.screenshot({ type: 'png' });
  const f4 = decodePngRgba(f4Buf);

  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(180);

  // Pointer + interactive click probe
  const prePtr = decodePngRgba(await page.screenshot({ type: 'png' }));
  await page.mouse.move(260, 260);
  await page.mouse.move(740, 440, { steps: 10 });
  await page.mouse.move(1120, 320, { steps: 10 });
  const btn = page.locator('button:not(#forge-unmount-btn)').first();
  if (await btn.count() > 0) {
    try { await btn.click({ timeout: 800 }); } catch {}
  }
  await page.waitForTimeout(280);
  const f5Buf = await page.screenshot({ type: 'png' });
  const f5 = decodePngRgba(f5Buf);

  // Save raw 6 frames for 2x3 contact sheet
  const framePaths = [];
  const bufs = [f0Buf, f1Buf, f2Buf, f3Buf, f4Buf, f5Buf];
  for (let i = 0; i < bufs.length; i++) {
    const fp = join(outDir, `frame_${i}.png`);
    await writeFile(fp, bufs[i]);
    framePaths.push(fp);
  }
  out.artifacts.frames = framePaths;

  out.delta_time = Math.max(diffRatio(f0, f1), diffRatio(f0, f2), diffRatio(f1, f2));
  out.delta_scroll = Math.max(diffRatio(f2, f3), diffRatio(f2, f4));
  out.delta_pointer = diffRatio(prePtr, f5);

  const deskMetrics = await page.evaluate(() => ({
    cls: Number((window.__FORGE_CLS__ || 0).toFixed(5)),
    overflow: Math.max(0, document.documentElement.scrollWidth - window.innerWidth),
    webglErrors: window.__FORGE_WEBGL_ERRORS__ || [],
    canvasCount: document.querySelectorAll('canvas').length,
  }));
  out.chrome_cls = deskMetrics.cls;
  out.desktop_overflow_px = deskMetrics.overflow;
  out.canvas_count = deskMetrics.canvasCount;
  for (const e of deskMetrics.webglErrors) out.webgl_errors.push(e);

  // Unmount leak check
  const unmountBtn = page.locator('#forge-unmount-btn');
  if (await unmountBtn.count() > 0) {
    await unmountBtn.evaluate((b) => b.click());
    await page.waitForTimeout(700);
    const leak = await page.evaluate(() => {
      const leakedWebgl = (window.__FORGE_WEBGL_CTXS__ || []).filter((c) => !c.isContextLost()).length;
      return {
        leakedRafs: window.__FORGE_RAF_ACTIVE__ ? window.__FORGE_RAF_ACTIVE__.size : 0,
        leakedWebgl,
      };
    });
    out.leaked_rafs_after_unmount = leak.leakedRafs;
    out.leaked_webgl_contexts = leak.leakedWebgl;
  }
  await deskCtx.close();

  // 2. Mobile 390x844 dsf=2
  const mobCtx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
  await attachRoutes(mobCtx);
  const mobPage = await mobCtx.newPage();
  mobPage.on('pageerror', (err) => out.page_errors.push(`mobile: ${err.message}`));
  await mobPage.goto(originUrl, { waitUntil: 'domcontentloaded', timeout: 25000 });
  await mobPage.evaluate(() => document.fonts.ready);
  await mobPage.waitForTimeout(350);
  out.mobile_overflow_px = await mobPage.evaluate(() => Math.max(0, document.documentElement.scrollWidth - window.innerWidth));
  const mobPath = join(outDir, 'mobile_780x1688.png');
  await mobPage.screenshot({ path: mobPath });
  out.artifacts.mobile = mobPath;
  await mobCtx.close();

  // 3. Reduced motion settle check
  const rmCtx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1, reducedMotion: 'reduce' });
  await attachRoutes(rmCtx);
  const rmPage = await rmCtx.newPage();
  await rmPage.goto(originUrl, { waitUntil: 'domcontentloaded', timeout: 25000 });
  await rmPage.evaluate(() => document.fonts.ready);
  await rmPage.waitForTimeout(550);
  const rm0 = decodePngRgba(await rmPage.screenshot({ type: 'png' }));
  await rmPage.waitForTimeout(650);
  const rm1 = decodePngRgba(await rmPage.screenshot({ type: 'png' }));
  out.reduced_motion_delta = diffRatio(rm0, rm1);
  const rmVis = await rmPage.evaluate(() => {
    const h1 = document.querySelector('h1');
    return {
      h1Op: h1 ? Number(getComputedStyle(h1).opacity) : 1,
      bodyOp: Number(getComputedStyle(document.body).opacity),
    };
  });
  out.reduced_motion_h1_opacity = rmVis.h1Op;
  out.reduced_motion_body_opacity = rmVis.bodyOp;
  await rmCtx.close();

  console.log(JSON.stringify(out, null, 2));
} finally {
  await browser.close();
}
