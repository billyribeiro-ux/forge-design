import { createRequire } from 'node:module';
import { readFile } from 'node:fs/promises';
import { resolve, sep } from 'node:path';
import { strict as assert } from 'node:assert';

const require = createRequire(new URL('../sandbox_v2/package.json', import.meta.url));
const { chromium } = require('playwright-core');
const [chromePath, target, assets] = process.argv.slice(2);
assert(chromePath && target, 'Supply a Chrome path and a URL or a prerendered HTML path');
const url = assets ? 'https://forge-pilot.test/' : target;
const browser = await chromium.launch({ executablePath: chromePath, headless: true });

async function readViewport(viewport, deviceScaleFactor) {
  const context = await browser.newContext({ viewport, deviceScaleFactor, reducedMotion: 'reduce' });
  try {
    if (assets) {
      const client = resolve(assets);
      await context.route('**/*', async (route) => {
        const request = new URL(route.request().url());
        if (request.origin !== new URL(url).origin) return route.abort();
        const pathname = decodeURIComponent(request.pathname);
        const asset = resolve(client, '.' + pathname);
        if (pathname !== '/' && !asset.startsWith(client + sep)) return route.abort();
        try {
          const path = pathname === '/' ? target : asset;
          await readFile(path);
          await route.fulfill({ path });
        } catch {
          await route.fulfill({ status: 404, body: 'Missing build artifact' });
        }
      });
    }
    await context.addInitScript(() => {
      window.forgePilot = { cls: 0, webgl: 0 };
      new PerformanceObserver((entries) => {
        for (const entry of entries.getEntries()) {
          if (!entry.hadRecentInput) window.forgePilot.cls += entry.value;
        }
      }).observe({ type: 'layout-shift', buffered: true });
      const getContext = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function (type, ...args) {
        const result = getContext.call(this, type, ...args);
        if (result && ['webgl', 'webgl2', 'experimental-webgl'].includes(type)) window.forgePilot.webgl += 1;
        return result;
      };
    });
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', (error) => errors.push(error.message));
    page.on('console', (message) => {
      if (message.type() === 'error') errors.push(message.text());
    });
    page.on('response', (response) => {
      if (response.status() >= 400) errors.push(response.status() + ' ' + response.url());
    });
    assert((await page.goto(url))?.ok(), 'Document did not load');
    await page.locator('h1').waitFor();
    await page.evaluate(() => document.fonts.ready);
    const paletteButton = page.getByRole('button', { name: /find an action/i });
    await paletteButton.focus();
    await page.keyboard.press(process.platform === 'darwin' ? 'Meta+k' : 'Control+k');
    const palette = page.getByRole('dialog', { name: 'Find an action' });
    await palette.waitFor({ state: 'visible' });
    assert(await palette.getByRole('textbox', { name: 'Search actions' }).evaluate((el) => el === document.activeElement));
    await page.keyboard.press('Escape');
    await palette.waitFor({ state: 'hidden' });
    await page.waitForFunction(() => document.activeElement?.textContent?.includes('Find an action'));
    const focusStops = new Set();
    for (let i = 0; i < 8; i += 1) {
      await page.keyboard.press('Tab');
      const focus = await page.evaluate(() => {
        const el = document.activeElement;
        if (el === document.body) return null;
        const style = getComputedStyle(el);
        const visible = el.matches(':focus-visible') && (
          (style.outlineStyle !== 'none' && parseFloat(style.outlineWidth) > 0) || style.boxShadow !== 'none'
        );
        return { visible, name: el.getAttribute('aria-label') ?? el.textContent ?? el.outerHTML };
      });
      if (focus) {
        assert(focus.visible, 'Keyboard focus is not visible');
        focusStops.add(focus.name);
      }
    }
    assert(focusStops.size >= 4, 'Keyboard navigation did not advance through the workspace');

    const sort = page.getByRole('columnheader', { name: /asset/i });
    assert.equal(await sort.getAttribute('aria-sort'), 'ascending');
    await sort.getByRole('button').click();
    assert.equal(await sort.getAttribute('aria-sort'), 'descending');
    const filter = page.getByRole('textbox', { name: 'Filter equipment' });
    await filter.fill('reserve');
    assert.equal(await page.getByRole('row').count(), 2);
    assert.equal(await page.getByRole('heading', { level: 3 }).textContent(), 'Reserve pump two');
    await filter.fill('');

    const splitter = page.getByRole('separator', { name: 'Inspection queue width' });
    if (viewport.width > 900) {
      await splitter.focus();
      const before = Number(await splitter.getAttribute('aria-valuenow'));
      await page.keyboard.press('ArrowLeft');
      assert.equal(Number(await splitter.getAttribute('aria-valuenow')), before - 2);
      const box = await splitter.boundingBox();
      assert(box);
      await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
      await page.mouse.down();
      await page.mouse.move(box.x - 65, box.y + box.height / 2, { steps: 5 });
      await page.mouse.up();
      const width = Number(await splitter.getAttribute('aria-valuenow'));
      assert(width < before - 2);
      await page.reload();
      await page.waitForFunction((saved) => document.querySelector('[role="separator"]')?.getAttribute('aria-valuenow') === String(saved), width);
    } else {
      assert.equal(await splitter.count(), 0);
    }
    const metrics = await page.evaluate(() => ({
      ...window.forgePilot,
      viewport: [innerWidth, innerHeight],
      overflow: document.documentElement.scrollWidth - innerWidth,
      dsf: devicePixelRatio,
      h1Opacity: Number(getComputedStyle(document.querySelector('h1')).opacity),
      bodyOpacity: Number(getComputedStyle(document.body).opacity),
    }));
    assert.equal(metrics.overflow, 0);
    assert.equal(metrics.webgl, 0);
    assert.equal(metrics.h1Opacity, 1);
    assert.equal(metrics.bodyOpacity, 1);
    assert(metrics.cls < 0.05);
    assert.deepEqual(errors, []);
    return { ...metrics, focusStops: focusStops.size, commandPalette: true, sort: true, filter: true, splitter: viewport.width > 900 };
  } finally {
    await context.close();
  }
}

try {
  const desktop = await readViewport({ width: 1440, height: 900 }, 1);
  const mobile = await readViewport({ width: 390, height: 844 }, 2);
  console.log(JSON.stringify({ desktop, mobile }, null, 2));
} finally {
  await browser.close();
}
