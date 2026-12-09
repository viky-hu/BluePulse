// Focused visual interaction checks. Run against a local dev/production server; mock=1 only.
import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
const { chromium } = await import(pathToFileURL(process.env.PULSE_PLAYWRIGHT_MODULE ?? 'C:/Users/Admin/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright/index.mjs').href);
const origin = process.env.PULSE_TEST_ORIGIN ?? 'http://localhost:3000';
const output = 'test-results/report-tech-text';
await mkdir(output, { recursive: true });
const browser = await chromium.launch({ headless: true });
const errors = [], checks = [];
const pass = name => { checks.push(name); console.log(`PASS ${name}`); };
try {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  page.on('pageerror', error => errors.push(error.message));
  await page.goto(`${origin}/?mock=1&intro=1`);
  await page.locator('[data-phase="complete"]').waitFor({ timeout: 45000 });
  await page.screenshot({ path: `${output}/desktop-stable.png` });
  await page.locator('[data-tech-state="active"]').waitFor({ timeout: 3000 });
  pass('effect activates after intro settles');
  await page.screenshot({ path: `${output}/desktop-active.png` });
  const geometry = await page.evaluate(() => [...document.querySelectorAll('[data-tech-glyph]')].map(group => {
    const fill = group.querySelector('[data-tech-fill]'), outline = group.querySelector('[data-tech-outline]');
    const bounds = node => { const r = node.getBBox(); return [r.x, r.y, r.width, r.height]; };
    return { same: fill.getAttribute('href') === outline.getAttribute('href'), fill: bounds(fill), outline: bounds(outline) };
  }));
  assert.equal(await page.locator('[data-report-measure]').textContent(), 'Police Pulse');
  assert.deepEqual(await page.locator('[data-report-subtitle-line]').allTextContents(), ['基于大模型智能筛选', '持续推送警务科技最新资讯']);
  assert.equal(await page.locator('[data-intro-brand]').isVisible(), true);
  assert.equal(geometry.length, 11);
  for (const glyph of geometry) { assert.equal(glyph.same, true); assert.deepEqual(glyph.fill, glyph.outline); }
  pass('all eleven solid/outline SVG pairs share exact geometry');
  const originalAlignment = await page.evaluate(() => {
    const original = document.querySelector('[data-report-measure]');
    const source = [...document.querySelectorAll('[data-tech-definitions] > text')];
    return source.map(node => {
      const index = Number(node.id.split('-').at(-1));
      const originalPoint = original.getStartPositionOfChar(index), point = node.getStartPositionOfChar(0);
      return { index, dx: point.x - originalPoint.x, top: node.getBBox().y - original.getBBox().y, height: node.getBBox().height - original.getBBox().height };
    });
  });
  assert.equal(originalAlignment.length, 11);
  for (const glyph of originalAlignment) for (const key of ['dx', 'top', 'height']) assert.ok(Math.abs(glyph[key]) < .05, JSON.stringify(glyph));
  pass('all SVG glyph origins and baseline boxes match the original whole title');
  const hit = page.locator('[data-tech-hit]');
  const box = await hit.boundingBox();
  await page.mouse.move(box.x + box.width * .45, box.y + box.height / 2);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * .45, box.y - 50, { steps: 8 });
  await page.screenshot({ path: `${output}/desktop-drag.png` });
  assert.ok(await page.locator('[data-tech-glyph]').evaluateAll(nodes => nodes.some(node => Math.abs(Number(node.dataset.offsetY)) > 15)));
  pass('SVG letter follows drag outside its original split clip');
  await page.waitForTimeout(120);
  const heldBefore = await page.evaluate(() => ({ size: Number(document.querySelector('[data-report-measure]').getAttribute('font-size')), glyphs: [...document.querySelectorAll('[data-tech-glyph]')].map(g => Number(g.dataset.offsetY)) }));
  await page.setViewportSize({ width: 1100, height: 760 });
  await page.waitForTimeout(200);
  const heldAfter = await page.evaluate(() => ({ size: Number(document.querySelector('[data-report-measure]').getAttribute('font-size')), glyphs: [...document.querySelectorAll('[data-tech-glyph]')].map(g => Number(g.dataset.offsetY)) }));
  heldBefore.glyphs.forEach((offset, i) => assert.ok(Math.abs(heldAfter.glyphs[i] - offset * heldAfter.size / heldBefore.size) < 3));
  await page.mouse.up();
  assert.equal(await page.locator('[data-tech-state="active"]').count(), 1);
  pass('resize while holding a letter preserves its normalized drag offset');
  await page.getByRole('button', { name: '继续浏览' }).click();
  await page.waitForTimeout(80);
  assert.equal(await page.locator('[data-tech-state="exiting"]').count(), 1);
  const duringExit = await page.locator('[data-tech-layer]').getAttribute('data-frame');
  await page.waitForTimeout(55);
  assert.notEqual(await page.locator('[data-tech-layer]').getAttribute('data-frame'), duringExit);
  await page.locator('[data-entry="stable"]').waitFor({ timeout: 10000 });
  assert.equal(await page.locator('[data-tech-layer]').count(), 0);
  pass('effect keeps moving during fade and unmounts on home');
  await context.close();

  const early = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const earlyPage = await early.newPage(); earlyPage.on('pageerror', error => errors.push(error.message));
  await earlyPage.goto(`${origin}/?mock=1&intro=1`);
  await earlyPage.locator('[data-phase="complete"]').waitFor({ timeout: 45000 });
  await earlyPage.getByRole('button', { name: '继续浏览' }).click();
  await earlyPage.locator('[data-entry="stable"]').waitFor({ timeout: 10000 });
  await earlyPage.waitForTimeout(600);
  assert.equal(await earlyPage.locator('[data-tech-layer]').count(), 0);
  pass('exit during the half-second delay cancels pending activation');
  await early.close();

  for (const reduced of [false, true]) {
    const mobile = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, reducedMotion: reduced ? 'reduce' : 'no-preference' });
    const p = await mobile.newPage(); p.on('pageerror', error => errors.push(error.message));
    await p.goto(`${origin}/?mock=1&intro=1`);
    await p.locator('[data-phase="complete"]').waitFor({ timeout: 45000 });
    if (!reduced) {
      await p.locator('[data-tech-state="active"]').waitFor();
      await p.locator('[data-tech-hit]').tap();
    } else {
      assert.equal(await p.locator('[data-tech-state="active"]').count(), 0);
    }
    await p.screenshot({ path: `${output}/mobile${reduced ? '-reduced' : ''}.png` });
    await p.getByRole('button', { name: '继续浏览' }).click();
    await p.locator('[data-entry="stable"]').waitFor({ timeout: 10000 });
    pass(reduced ? 'reduced motion stays static and exits' : 'mobile replay supports touch and exits');
    await mobile.close();
  }
  assert.deepEqual(errors, []);
  await writeFile(`${output}/results.json`, JSON.stringify({ checks, errors, geometry, originalAlignment }, null, 2));
} finally { await browser.close(); }
