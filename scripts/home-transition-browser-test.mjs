// Run with node --experimental-strip-types. Set PULSE_PLAYWRIGHT_MODULE if Playwright is bundled outside the project.
// Uses an isolated production server, isolated browser contexts and a deterministic HTTP fixture; no ingestion/models.
import assert from "node:assert/strict";
import { createServer } from "node:http";
import { spawn } from "node:child_process";
import { mkdir, writeFile } from "node:fs/promises";
import { pathToFileURL } from "node:url";
import { MOCK_HOME_DATA, MOCK_HOME_FEATURED, MOCK_ARTICLE_DETAILS, MOCK_TAXONOMY, MOCK_SOURCES } from "../src/app/_lib/home-mock.ts";

const { chromium } = await import(process.env.PULSE_PLAYWRIGHT_MODULE ? pathToFileURL(process.env.PULSE_PLAYWRIGHT_MODULE).href : "playwright");
const port = Number(process.env.PULSE_TEST_PORT ?? 3100), apiPort = port + 1;
const origin = `http://127.0.0.1:${port}`;
const artifactDir = "test-results/pulse-sidebar";
const starredKey = "blue-pulse-starred-items-v1", enteredKey = "blue-pulse-entry-complete-v1";
const first = MOCK_HOME_DATA.articles[0];
const menuPages = [["/all", "全部动态"], ["/weekly", /警务科技周报/], ["/starred", "收藏"], ["/agent", "Agent 接入"], ["/about", /关注国内外警务科技进展/], ["/changelog", "更新日志"], ["/feedback", "说说你的想法"]];
const feedQueries = [];
let articleOnline = true, availabilityOnline = true, feedRequests = 0, detailRequests = 0;
const withdrawn = new Set();
function detail(article) { return { ...article, body_status: article.body_status ?? "full_text", translation_status: article.translation_status ?? "not_required", entities: article.entities ?? [], media: article.media ?? [] }; }
const api = createServer(async (request, response) => {
  const url = new URL(request.url, `http://127.0.0.1:${apiPort}`);
  response.setHeader("Content-Type", "application/json"); response.setHeader("Cache-Control", "public, max-age=60");
  let data;
  if (url.pathname === "/api/v1/taxonomy") data = MOCK_TAXONOMY;
  else if (url.pathname === "/api/v1/sources") data = MOCK_SOURCES;
  else if (url.pathname === "/api/v1/home/featured") data = MOCK_HOME_FEATURED;
  else if (url.pathname === "/api/v1/home/recently-collected") data = { items: MOCK_HOME_DATA.articles };
  else if (url.pathname === "/api/v1/articles/availability") {
    if (!availabilityOnline) response.statusCode = 503;
    data = { items: (url.searchParams.get("ids") ?? "").split(",").filter(Boolean).map(id => ({ id, available: !!MOCK_ARTICLE_DETAILS[id] && !withdrawn.has(id) })) };
  } else if (url.pathname === "/api/v1/articles") {
    feedRequests++;
    feedQueries.push(url.searchParams.toString());
    const q = url.searchParams.get("q") ?? "";
    if (q === "slow") await new Promise(resolve => setTimeout(resolve, 700));
    if (q === "fail") response.statusCode = 503;
    const paged = q === "pages", offset = url.searchParams.has("cursor") ? 4 : 0;
    data = { items: paged ? MOCK_HOME_DATA.articles.slice(offset, offset + 4) : q && !["slow", "fail"].includes(q) ? MOCK_HOME_DATA.articles.filter(a => a.title.includes(q)) : MOCK_HOME_DATA.articles, next_cursor: paged && !offset ? "page-2" : null, limit: 20 };
  } else if (url.pathname.startsWith("/api/v1/articles/")) {
    detailRequests++;
    const row = MOCK_ARTICLE_DETAILS[url.pathname.split("/").at(-1)];
    response.statusCode = !articleOnline ? 503 : row ? 200 : 404;
    data = row ? detail(row) : {};
  } else if (url.pathname === "/api/v1/entities") data = { items: [], next_cursor: null };
  else { response.statusCode = 404; data = {}; }
  response.end(JSON.stringify(data));
});
await new Promise(resolve => api.listen(apiPort, "127.0.0.1", resolve));
const server = spawn(process.execPath, ["node_modules/next/dist/bin/next", "start", "--hostname", "127.0.0.1", "--port", String(port)], { cwd: process.cwd(), env: { ...process.env, BLUEPULSE_API_URL: `http://127.0.0.1:${apiPort}` }, stdio: ["ignore", "pipe", "pipe"], windowsHide: true });
let serverLog = "";
server.stdout.on("data", chunk => { serverLog += chunk; }); server.stderr.on("data", chunk => { serverLog += chunk; });
let browser;
const checks = [], browserErrors = [];
const check = (name) => { checks.push(name); console.log(`PASS ${name}`); };
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
async function settled(page, pathname) {
  await page.waitForFunction(path => location.pathname === path && document.querySelector('[data-entry="stable"] [data-phase="idle"]') && document.querySelector('[data-home-view]')?.getAttribute("inert") === null, pathname, { timeout: 20000 });
  await page.locator('[data-p0-scroller][aria-busy="false"]').waitFor({ timeout: 20000 });
  await page.waitForFunction(() => ![...document.querySelectorAll('[data-p0-scroller] [role="status"]')].some(item => item.getClientRects().length && getComputedStyle(item).visibility !== "hidden" && item.textContent.includes("正在载入")), null, { timeout: 20000 }).catch(async error => {
    await page.screenshot({ path: `${artifactDir}/failure.png` });
    console.error(await page.locator('[data-p0-scroller]').innerText());
    throw error;
  });
}
async function menu(page, pathname) {
  if (await page.getByRole("button", { name: "打开菜单", exact: true }).isVisible()) await page.getByRole("button", { name: "打开菜单", exact: true }).click();
  if (pathname === "/") await page.locator('[data-home-sidebar]').getByRole("link", { name: "精选", exact: true }).click();
  else await page.locator(`aside a[href="${pathname}?mock=1"]`).click();
  await settled(page, pathname);
}
async function localPage(page, pathname) {
  await page.goto(`${origin}${pathname}?mock=1`);
  await settled(page, pathname);
}
async function geometry(page, width, height) {
  const x = width <= 768 ? 18 : Math.max(width * .23, width * .028 + Math.min(280, Math.max(220, width * .18)) + 16);
  const right = width <= 768 ? 18 : width * .03470588235;
  const y = width <= 768 ? Math.max(0, Math.max(44, Math.min(height * .18, Math.min(width, height) * .28)) - height * .068) : height * .04226315789;
  const expected = { x, y, width: width - x - right, height: height - y - height * (width <= 768 ? .055 : .065) };
  const bounds = await page.locator("[data-main-paper]").boundingBox();
  for (const [key, value] of Object.entries({ x: expected.x, y: expected.y, width: expected.width, height: expected.height })) assert.ok(Math.abs(bounds[key] - value) < 1, `${key}: ${bounds[key]} vs ${value}`);
  const frame = await page.locator("[data-p0-content]").boundingBox();
  for (const key of ["x", "y", "width", "height"]) assert.ok(Math.abs(bounds[key] - frame[key]) < .1);
  assert.equal(await page.evaluate(() => window.scrollY), 0);
}
try {
  for (let n = 0; n < 100; n++) { try { if ((await fetch(`${origin}/search?mock=1`)).ok) break; } catch {} if (n === 99) throw Error(serverLog); await pause(100); }
  browser = await chromium.launch({ headless: true });
  await mkdir(artifactDir, { recursive: true });
  for (const mode of (process.env.PULSE_TEST_MODES?.split(",").filter(Boolean) ?? ["desktop", "mobile", "reduced"])) {
    const width = mode === "mobile" ? 390 : 1360, height = mode === "mobile" ? 844 : 760;
    const context = await browser.newContext({ viewport: { width, height }, reducedMotion: mode === "reduced" ? "reduce" : "no-preference" });
    const page = await context.newPage(); page.on("pageerror", error => browserErrors.push(`${mode}: ${error.message}`));
    await page.goto(`${origin}/?mock=1`);
    await page.waitForSelector('[data-scroll-cue-shell] button:not(:disabled)', { timeout: 45000 });
    assert.equal(await page.evaluate(key => localStorage.getItem(key), `${enteredKey}:mock`), null);
    if (mode === "desktop") {
      await page.reload();
      await page.waitForSelector('[data-scroll-cue-shell] button:not(:disabled)', { timeout: 45000 });
      assert.equal(await page.evaluate(key => localStorage.getItem(key), `${enteredKey}:mock`), null);
      check("unfinished intro is not marked complete on refresh");
    }
    await page.locator('[data-scroll-cue-shell] button').click();
    if (mode !== "reduced") assert.equal(await page.evaluate(key => localStorage.getItem(key), `${enteredKey}:mock`), null);
    await settled(page, "/");
    assert.equal(await page.evaluate(key => localStorage.getItem(key), `${enteredKey}:mock`), "1");
    await geometry(page, width, height);
    const sidebar = page.locator('[data-home-sidebar]');
    assert.deepEqual(await sidebar.locator('nav h2').allTextContents(), ["内容", "更多"]);
    assert.deepEqual(await sidebar.locator('nav a').allTextContents(), ["精选", "全部动态", "AI周报", "收藏", "Agent 接入", "关于", "更新日志", "反馈"]);
    assert.equal(await sidebar.locator('a[href^="/history"]').count(), 0);
    assert.equal(await sidebar.locator('a[href^="/starred"]').count(), 1);
    if (mode === "mobile") {
      assert.equal(await page.locator('aside[aria-label="主菜单"]').isVisible(), false);
      await page.getByRole("button", { name: "打开菜单", exact: true }).click();
      assert.equal(await page.locator('aside[aria-label="主菜单"]').isVisible(), true);
      assert.equal(await sidebar.getAttribute("inert"), null);
      await sidebar.getByRole("link", { name: "反馈", exact: true }).scrollIntoViewIfNeeded();
      await sidebar.getByRole("link", { name: "反馈", exact: true }).focus();
      await page.keyboard.press("Escape");
      assert.equal(await sidebar.isVisible(), false);
      assert.equal(await sidebar.getAttribute("inert"), "");
      assert.equal(await page.getByRole("button", { name: "打开菜单", exact: true }).evaluate(el => el === document.activeElement), true);
      for (let i = 0; i < 8; i++) { await page.keyboard.press("Tab"); assert.equal(await page.evaluate(() => !!document.activeElement?.closest('[data-home-sidebar]')), false); }
      await page.getByRole("button", { name: "打开菜单", exact: true }).click();
      await sidebar.locator('nav').evaluate(el => { el.scrollTop = 0; });
      await page.screenshot({ path: `${artifactDir}/mobile-menu.png` });
      await page.getByRole("button", { name: "关闭菜单", exact: true }).first().click();
      assert.equal(await page.locator('aside[aria-label="主菜单"]').isVisible(), false);
    }
    assert.equal(await page.locator('[data-p0-scroller]').evaluate(el => el.scrollWidth <= el.clientWidth + 1), true);
    await page.screenshot({ path: `${artifactDir}/${mode}.png` }); check(`${mode}: intro completion, endpoint geometry and menu`);
    await page.addInitScript(() => {
      window.__introMounted = false;
      new MutationObserver(() => { if (document.querySelector('[data-scroll-cue-shell]') || document.documentElement.dataset.pulseEntry === "intro") window.__introMounted = true; }).observe(document, { childList: true, subtree: true, attributes: true, attributeFilter: ["data-pulse-entry"] });
    });
    await page.reload(); await settled(page, "/");
    assert.equal(await page.locator('[data-scroll-cue-shell]').count(), 0);
    assert.equal(await page.evaluate(() => window.__introMounted), false); check(`${mode}: revisit and refresh skip intro without transient intro mount`);
    if (mode === "mobile") await page.getByRole("button", { name: "打开菜单", exact: true }).click();
    const searchTop = (await sidebar.getByRole("link", { name: "搜索", exact: true }).boundingBox()).y;
    await sidebar.getByRole("link", { name: "反馈", exact: true }).scrollIntoViewIfNeeded();
    assert.equal((await sidebar.getByRole("link", { name: "搜索", exact: true }).boundingBox()).y, searchTop);
    assert.equal(await sidebar.evaluate(el => el.scrollWidth <= el.clientWidth + 1), true);
    await sidebar.locator('nav').evaluate(el => { el.scrollTop = 0; });
    if (mode === "mobile") await page.keyboard.press("Escape");
    check(`${mode}: approved groups, independent menu scroll and fixed search`);
    for (const [path, heading] of menuPages) {
      await menu(page, path);
      assert.equal(await page.getByRole("heading", { level: 1, name: heading, exact: true }).count(), 1);
      assert.equal(await sidebar.locator(`a[href="${path}?mock=1"]`).getAttribute("aria-current"), "page");
      assert.equal(await page.locator('[data-p0-scroller]').evaluate(el => el.scrollWidth <= el.clientWidth + 1), true);
    }
    check(`${mode}: all menu destinations reach real URLs and terminal content`);
    await menu(page, "/search");
    assert.equal(await sidebar.locator('a[href="/search?mock=1"]').getAttribute("aria-current"), "page");
    await page.getByRole("textbox", { name: "搜索关键词" }).fill("警务");
    await page.getByRole("button", { name: "搜索资讯", exact: true }).click();
    await page.waitForURL(url => url.pathname === "/search" && url.searchParams.get("q") === "警务");
    await settled(page, "/search");
    assert.equal(new URL(page.url()).searchParams.get("q"), "警务");
    await menu(page, "/all");
    await page.getByRole("combobox", { name: "主题分类", exact: true }).selectOption("policing");
    await page.waitForURL(url => url.pathname === "/all" && url.searchParams.get("topic") === "policing"); await settled(page, "/all");
    assert.equal(await sidebar.locator('a[href="/all?mock=1"]').getAttribute("aria-current"), "page");
    assert.ok(await page.locator('[data-card-key]').count());
    await page.screenshot({ path: `${artifactDir}/${mode}-classification-filter.png` }); check(`${mode}: search and article classification query filter`);
    if (mode === "desktop") {
      await page.evaluate(() => { window.__planes = document.querySelector('[data-main-scene]'); });
      await page.locator('aside a[href="/search?mock=1"]').click(); await pause(40);
      await page.locator('aside a[href="/all?mock=1"]').click(); await pause(40);
      await page.locator('aside a[href="/weekly?mock=1"]').click(); await settled(page, "/weekly");
      assert.equal(await page.evaluate(() => window.__planes === document.querySelector('[data-main-scene]')), true);
      check("desktop: rapid navigation queues latest destination and keeps shared scene");
      await menu(page, "/");
      await page.locator('[data-star-id]').first().click();
      const second = await context.newPage(); await second.goto(`${origin}/starred?mock=1`); await settled(second, "/starred");
      assert.equal(await second.locator('[data-card-key]').count(), 1);
      await second.getByRole("button", { name: "移除收藏", exact: true }).click();
      await page.waitForFunction(() => !document.querySelector('[data-star-id][aria-pressed="true"]'));
      await second.close(); check("desktop: favorites persist and update across tabs");
      const before = await page.evaluate(() => { const area = document.querySelector('[data-p0-scroller]'); area.scrollTop = 400; return area.scrollTop; });
      await pause(100);
      const savedBefore = await page.evaluate(() => Object.fromEntries(Object.entries(sessionStorage).filter(([key]) => key.includes("position:"))));
      await page.evaluate(() => { const area = document.querySelector('[data-p0-scroller]'); const top = area.getBoundingClientRect().top; const row = [...area.querySelectorAll('[data-card-key]')].find(item => item.getBoundingClientRect().top > top); row.querySelector('a').click(); });
      await page.waitForURL(/\/articles\//);
      await settled(page, new URL(page.url()).pathname);
      await page.waitForSelector('[data-reading-page] h1');
      assert.equal(await page.locator('[data-star-id]').count(), 1);
      const detailPath = new URL(page.url()).pathname;
      await page.locator('[data-star-id]').click();
      assert.equal(await page.locator('[data-star-id]').getAttribute("aria-pressed"), "true");
      await page.locator('[data-star-id]').click();
      assert.equal(await page.locator('[data-star-id]').getAttribute("aria-pressed"), "false");
      const sameBeforeBack = await page.evaluate(() => window.__planes === document.querySelector('[data-main-scene]'));
      await page.goBack(); await settled(page, "/"); await pause(150);
      const after = await page.locator('[data-p0-scroller]').evaluate(el => el.scrollTop);
      const savedAfter = await page.evaluate(() => Object.fromEntries(Object.entries(sessionStorage).filter(([key]) => key.includes("position:"))));
      const sameAfterBack = await page.evaluate(() => window.__planes === document.querySelector('[data-main-scene]'));
      assert.ok(before > 200 && Math.abs(before - after) < 2, `scroll ${before} -> ${after}; snapshots ${JSON.stringify({savedBefore,savedAfter,sameBeforeBack,sameAfterBack})}`); check("desktop: p0 return position and article read history");
      await page.goForward(); await settled(page, detailPath);
      await page.goBack(); await settled(page, "/");
      assert.ok(Math.abs(before - await page.locator('[data-p0-scroller]').evaluate(el => el.scrollTop)) < 2);
      assert.equal(await page.evaluate(() => window.__planes === document.querySelector('[data-main-scene]')), true);
      check("desktop: forward/back keep shared scene and restore p0 position; detail bookmark toggle");
      await localPage(page, "/history"); assert.ok(await page.locator('[data-card-key]').count());
      const [shared] = await Promise.all([context.waitForEvent("page"), page.locator('[data-card-key] a').first().click({ modifiers: ["Control"] })]);
      await shared.waitForLoadState(); await settled(shared, detailPath); assert.ok(await shared.locator('[data-reading-page] h1').count());
      await shared.close(); check("desktop: article link opens a stable shared page in a new tab");
    }
    await context.close();
  }
  const deep = await browser.newContext({ viewport: { width: 1360, height: 760 } });
  const page = await deep.newPage(); page.on("pageerror", error => browserErrors.push(`deep: ${error.message}`));
  await page.goto(`${origin}/search?mock=1`); await settled(page, "/search");
  assert.equal(await page.locator('[data-scroll-cue-shell]').count(), 0);
  await menu(page, "/"); assert.equal(await page.locator('[data-scroll-cue-shell]').count(), 0); check("fresh deep link then home remains stable");
  await page.goto(`${origin}/search`); await settled(page, "/search");
  const allMenuLink = page.locator('aside a[href="/all"]');
  const allPrefetchResponse = page.waitForResponse(response => {
    const url = new URL(response.url());
    return url.pathname === "/api/bluepulse/articles" && url.searchParams.get("period") === "30d";
  });
  await allMenuLink.hover(); await allPrefetchResponse;
  const prefetchedFeedRequests = feedRequests;
  const observeLoading = () => page.evaluate(() => {
    window.__pulseLoadingSeen = false;
    window.__pulseLoadingLog = [];
    const inspect = () => {
      for (const item of [...document.querySelectorAll('[role="status"]')]) {
        if (item.getClientRects().length && getComputedStyle(item).visibility !== "hidden" && item.textContent?.includes("正在载入")) {
          window.__pulseLoadingSeen = true;
          window.__pulseLoadingLog.push({ text: item.textContent, cls: item.className, phase: document.querySelector('[data-stage]')?.getAttribute('data-phase') ?? document.querySelector('[data-phase]')?.getAttribute('data-phase') });
        }
      }
    };
    new MutationObserver(inspect).observe(document.body, { childList: true, subtree: true, characterData: true });
    inspect();
  });
  await observeLoading(); await allMenuLink.click(); await settled(page, "/all");
  assert.equal(feedRequests, prefetchedFeedRequests, "navigation should consume the hover-prefetched feed");
  const prefetchLoading = await page.evaluate(() => ({ seen: window.__pulseLoadingSeen, log: window.__pulseLoadingLog }));
  assert.equal(prefetchLoading.seen, false, `a prefetched menu page should not show an intermediate loading state: ${JSON.stringify(prefetchLoading.log)}`);
  await page.getByRole("combobox", { name: "时间范围" }).selectOption("7d");
  await page.waitForURL(url => url.pathname === "/all" && url.searchParams.get("period") === "7d"); await settled(page, "/all");
  assert.equal(feedRequests, prefetchedFeedRequests + 1, "a query variant should load its own feed");
  await page.getByRole("combobox", { name: "时间范围" }).selectOption("30d");
  await page.waitForURL(url => url.pathname === "/all" && !url.searchParams.has("period")); await settled(page, "/all");
  assert.equal(feedRequests, prefetchedFeedRequests + 1, "returning to the original query should reuse its distinct fresh feed");
  const queryVariantFeedRequests = feedRequests;
  check("query parameters use independent feed cache entries");
  await page.locator('aside a[href="/all"]').click(); await settled(page, "/all");
  await observeLoading(); await allMenuLink.click(); await settled(page, "/all");
  assert.equal(feedRequests, queryVariantFeedRequests, "a fresh menu page revisit should reuse its feed");
  assert.equal(await page.evaluate(() => window.__pulseLoadingSeen), false, "a fresh menu page revisit should not show an intermediate loading state");
  const beforeManualRefresh = feedRequests;
  const refreshResponse = page.waitForResponse(response => {
    const url = new URL(response.url());
    return url.pathname === "/api/bluepulse/articles" && url.searchParams.get("period") === "30d";
  });
  await allMenuLink.click(); await refreshResponse; await settled(page, "/all");
  assert.ok(feedRequests > beforeManualRefresh, "same-page activation should force a fresh feed request");
  check("menu intent prefetch, 60-second page reuse, and manual refresh bypass");
  await page.goto(`${origin}/search?q=slow`);
  await page.locator('[data-navigation-progress][data-visible="true"]').waitFor();
  await settled(page, "/search"); assert.ok(await page.locator('[data-card-key]').count()); check("HTTP feed replaces loading state after delayed response");
  const requests = feedRequests; await page.reload(); await settled(page, "/search"); assert.ok(feedRequests > requests); check("active refresh requests fresh feed");
  await page.goto(`${origin}/search?q=fail`); await settled(page, "/search"); assert.ok(await page.getByRole("alert").count()); check("errors are terminal content states");
  const beforeRetry = feedRequests;
  const retryResponse = page.waitForResponse(response => {
    const url = new URL(response.url());
    return url.pathname === "/api/bluepulse/articles" && url.searchParams.get("q") === "fail";
  });
  await page.getByRole("button", { name: "重试", exact: true }).click(); await retryResponse; await settled(page, "/search");
  assert.ok(feedRequests > beforeRetry); check("failed feeds retry with a fresh request");
  await page.goto(`${origin}/search?q=pages`); await settled(page, "/search");
  await page.getByRole("link", { name: "下一页 →", exact: true }).click();
  await page.waitForURL(url => url.searchParams.get("cursor") === "page-2"); await settled(page, "/search");
  assert.equal(await page.locator('[data-card-key]').count(), 4);
  await page.getByRole("combobox", { name: "排列方式" }).selectOption("importance");
  await page.waitForURL(url => url.searchParams.get("sort") === "importance" && !url.searchParams.has("cursor")); await settled(page, "/search");
  await page.reload(); await settled(page, "/search");
  assert.equal(await page.getByRole("combobox", { name: "排列方式" }).inputValue(), "importance"); check("HTTP pagination and filters survive reload; changed filters clear cursor");
  await page.goto(`${origin}/search?q=NO_MATCH_7A89`); await settled(page, "/search");
  await page.getByText("没有匹配的资讯", { exact: true }).waitFor(); check("empty HTTP results are terminal content states");
  await page.getByRole("textbox", { name: "搜索关键词" }).fill("slow");
  await page.getByRole("button", { name: "搜索资讯", exact: true }).click();
  await page.waitForURL(url => url.searchParams.get("q") === "slow");
  await page.locator('[data-navigation-progress][data-visible="true"]').waitFor();
  await page.locator('aside a[href="/all"]').click();
  await page.locator('aside a[href="/weekly"]').click(); await settled(page, "/weekly");
  await pause(850); assert.equal(new URL(page.url()).pathname, "/weekly");
  await page.getByRole("heading", { level: 2, name: /周报服务尚未接入|周报暂时无法载入/ }).waitFor(); check("navigation while HTTP response is pending shows feedback and retains latest destination");
  await page.goto(`${origin}/all`); await settled(page, "/all");
  assert.equal(await page.getByRole("combobox", { name: "时间范围" }).inputValue(), "30d");
  assert.equal(new URLSearchParams(feedQueries.at(-1)).get("period"), "30d");
  await page.getByRole("textbox", { name: "搜索关键词" }).fill("pages");
  await page.getByRole("button", { name: "搜索资讯", exact: true }).click(); await settled(page, "/all");
  await page.getByRole("link", { name: "下一页 →", exact: true }).click();
  await page.waitForURL(url => url.pathname === "/all" && url.searchParams.get("cursor") === "page-2"); await settled(page, "/all");
  await page.getByRole("combobox", { name: "排列方式" }).selectOption("importance");
  await page.waitForURL(url => url.pathname === "/all" && url.searchParams.get("sort") === "importance" && !url.searchParams.has("cursor")); await settled(page, "/all");
  await page.reload(); await settled(page, "/all");
  assert.equal(await page.getByRole("combobox", { name: "排列方式" }).inputValue(), "importance");
  assert.equal(await page.getByRole("textbox", { name: "搜索关键词" }).inputValue(), "pages");
  check("all news uses existing HTTP contract, 30-day default, query filters and cursors");
  for (const [path, heading] of menuPages.filter(([path]) => path !== "/all" && path !== "/weekly")) {
    await page.goto(`${origin}${path}`); await settled(page, path); await page.reload(); await settled(page, path);
    assert.equal(await page.getByRole("heading", { level: 1, name: heading, exact: true }).count(), 1);
    assert.equal(await page.locator('[data-scroll-cue-shell]').count(), 0);
  }
  check("new section deep links and refresh open stable without intro");
  await page.goto(`${origin}/all`); await settled(page, "/all");
  await page.locator('aside a[href="/weekly"]').click(); await settled(page, "/weekly");
  await page.goBack(); await settled(page, "/all"); await page.goForward(); await settled(page, "/weekly");
  const [menuTab] = await Promise.all([deep.waitForEvent("page"), page.locator('aside a[href="/all"]').click({ modifiers: ["Control"] })]);
  await menuTab.waitForLoadState(); await settled(menuTab, "/all"); await menuTab.close();
  check("new menu URLs support back, forward and Control-click in a new tab");
  for (const path of ["/leaderboard", "/codex-reset", "/topics", "/topics/policing"]) {
    assert.equal((await fetch(`${origin}${path}`)).status, 404, `${path} must not remain as an unselected placeholder page`);
  }
  check("unselected AIHOT menu routes have been removed");
  await page.goto(`${origin}/about`); await settled(page, "/about");
  await page.getByRole("heading", { name: /青朗先锋实验小组/ }).waitFor();
  await page.locator('[data-p0-scroller]').getByRole("link", { name: "更新日志", exact: true }).click(); await settled(page, "/changelog");
  await page.getByRole("heading", { name: "不用注册，收藏与阅读记录留在当前浏览器", exact: true }).waitFor();
  check("about describes Pulse and changelog records actual delivered changes");
  await page.goto(`${origin}/articles?mock=1&period=all&sort=importance`); await settled(page, "/articles");
  assert.equal(await page.locator('aside a[href="/all?mock=1"]').getAttribute("aria-current"), "page");
  assert.ok(await page.getByRole("link", { name: /^阅读：/ }).count());
  assert.equal(new URL(page.url()).searchParams.get("sort"), "importance");
  await page.goto(`${origin}/entities?mock=1&type=organization`); await settled(page, "/entities");
  assert.equal(await page.getByRole("link", { name: "机构", exact: true }).getAttribute("aria-current"), "page"); check("legacy library and entity URLs render in shared p0");
  articleOnline = false;
  await page.goto(`${origin}/articles/${first.id}`); await settled(page, `/articles/${first.id}`);
  const detailCount = detailRequests; articleOnline = true;
  await page.getByRole("link", { name: "重新载入 ↗", exact: true }).click();
  await page.waitForSelector('[data-reading-page] h1'); await page.waitForFunction(title => document.querySelector('[data-reading-page] h1')?.textContent === title, first.title);
  assert.ok(detailRequests > detailCount); check("same-URL article retry refreshes server content");
  const snapshot = { id: first.id, title: first.title, summary: first.summary, sourceName: first.source.name, publishedAt: first.published_at, score: first.importance_score, savedAt: new Date().toISOString() };
  await page.evaluate(({ key, value }) => localStorage.setItem(key, JSON.stringify([value])), { key: starredKey, value: snapshot });
  withdrawn.add(first.id);
  await page.goto(`${origin}/starred`); await settled(page, "/starred");
  await page.getByText("这条内容已不再公开，收藏会保留直到你手动移除。", { exact: true }).waitFor(); assert.equal(await page.locator(`[data-card-key="${first.id}"] a`).count(), 0); check("withdrawn favorites retain snapshot without accessible link");
  availabilityOnline = false;
  await page.reload(); await settled(page, "/starred"); await page.getByText("暂时无法核对文章状态，已保留收藏；可稍后重新打开此页。", { exact: true }).waitFor();
  assert.equal(await page.locator(`[data-card-key="${first.id}"] a`).count(), 1); check("availability failure remains unknown instead of withdrawn");
  await deep.close();
  const damaged = await browser.newContext(); await damaged.addInitScript(key => localStorage.setItem(key, "{damaged"), `${starredKey}:mock`);
  const corrupt = await damaged.newPage(); await corrupt.goto(`${origin}/search?mock=1`); await settled(corrupt, "/search"); await corrupt.locator('[data-star-id]').first().click();
  assert.equal(await corrupt.evaluate(key => localStorage.getItem(key), `${starredKey}:mock`), "{damaged"); await corrupt.getByText("已保留无法读取的浏览器数据，变更仅在本次访问有效。", { exact: true }).waitFor(); check("damaged storage preserved with working memory favorites"); await damaged.close();
  const denied = await browser.newContext(); await denied.addInitScript(() => { Object.defineProperty(window, "localStorage", { get() { throw new DOMException("denied", "SecurityError"); } }); Object.defineProperty(window, "sessionStorage", { get() { throw new DOMException("denied", "SecurityError"); } }); });
  const restricted = await denied.newPage(); await restricted.goto(`${origin}/starred?mock=1`); await settled(restricted, "/starred");
  await menu(restricted, "/search"); await restricted.locator('[data-star-id]').first().click();
  await restricted.goBack(); await settled(restricted, "/starred"); assert.equal(await restricted.locator('[data-card-key]').count(), 1); await menu(restricted, "/"); assert.equal(await restricted.locator('[data-scroll-cue-shell]').count(), 0); check("restricted storage permits in-memory navigation and favorites"); await denied.close();
  assert.deepEqual(browserErrors, []);
  await writeFile(`${artifactDir}/verification.json`, JSON.stringify({ time: new Date().toISOString(), checks, browserErrors }, null, 2));
  console.log(`${checks.length} browser checks passed`);
} catch (error) {
  console.error(serverLog); console.error({ feedRequests, detailRequests, browserErrors }); throw error;
} finally { await browser?.close(); server.kill(); await new Promise(resolve => api.close(resolve)); }
