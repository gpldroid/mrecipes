const assert = require("node:assert/strict");
const { spawn } = require("node:child_process");
const fs = require("node:fs");
const { chromium } = require("playwright");

const BASE = "http://127.0.0.1:4173";
const server = spawn("python3", ["-m", "http.server", "4173", "--directory", "hugo-preview"], {
  stdio: "ignore",
});
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

async function waitForServer() {
  for (let attempt = 0; attempt < 40; attempt += 1) {
    try {
      const response = await fetch(BASE);
      if (response.ok) return;
    } catch {}
    await sleep(250);
  }
  throw new Error("Hugo preview server did not start");
}

async function openPage(browser, path, viewport = { width: 390, height: 844 }) {
  const page = await browser.newPage({ viewport });
  const pageErrors = [];
  page.on("pageerror", error => pageErrors.push(error.stack || error.message));
  const response = await page.goto(BASE + path, { waitUntil: "domcontentloaded" });
  assert(response && response.ok(), path + ": HTTP response not successful");
  await page.locator("main").first().waitFor({ state: "attached" });
  const lang = await page.locator("html").getAttribute("lang");
  const dir = await page.locator("html").getAttribute("dir");
  const expectedLang = path.startsWith("/ar/") ? "ar" : path.startsWith("/fr/") ? "fr" : path.startsWith("/es/") ? "es" : path.startsWith("/ru/") ? "ru" : "en";
  assert.equal(lang, expectedLang, path + ": wrong html lang");
  assert.equal(dir, expectedLang === "ar" ? "rtl" : "ltr", path + ": wrong html dir");
  assert.equal(await page.locator("main h1").count(), 1, path + ": expected one main h1");
  return { page, pageErrors };
}

async function testGrid(browser, path, expectedCount, initialCount, pageSize, testSearch) {
  const { page, pageErrors } = await openPage(browser, path);
  const grid = page.locator("[data-supabase-recipes]").first();
  await grid.waitFor({ state: "attached" });
  await page.waitForFunction(() => {
    const grid = document.querySelector("[data-supabase-recipes]");
    return grid && grid.querySelectorAll("[data-recipe-card]").length > 0 && document.querySelector(".load-more-button");
  });
  const cards = grid.locator("[data-recipe-card]");
  assert.equal(await cards.count(), expectedCount, path + ": recipe card count");
  assert.equal(await grid.getAttribute("data-initial-count"), String(initialCount), path + ": initial card count");
  assert.equal(await grid.getAttribute("data-page-size"), String(pageSize), path + ": page size");
  let visible = await grid.locator("[data-recipe-card]:visible").count();
  assert.equal(visible, Math.min(initialCount, expectedCount), path + ": initial visible cards");
  if (visible < expectedCount) {
    await page.locator(".load-more-button").click();
    await page.waitForFunction(arg => {
      const grid = document.querySelector(arg.selector);
      return Array.from(grid.querySelectorAll("[data-recipe-card]")).filter(card => !card.hidden).length === arg.expected;
    }, { selector: "[data-supabase-recipes]", expected: Math.min(initialCount + pageSize, expectedCount) });
    visible = await grid.locator("[data-recipe-card]:visible").count();
    assert.equal(visible, Math.min(initialCount + pageSize, expectedCount), path + ": load-more behavior");
  }
  if (testSearch) {
    const input = page.locator("[data-recipe-search-input]").first();
    const form = page.locator("[data-recipe-search-form]").first();
    assert.equal(await input.count(), 1, path + ": recipe search input missing");
    const firstTitle = (await grid.locator("h3").first().innerText()).trim();
    await input.fill(firstTitle);
    await form.evaluate(element => element.requestSubmit());
    await page.waitForFunction(() => Array.from(document.querySelectorAll("[data-recipe-card]")).some(card => !card.hidden));
    const searchVisible = await grid.locator("[data-recipe-card]:visible").count();
    assert(searchVisible >= 1, path + ": search returned no matching card");
    assert(await page.locator("[data-search-status]").innerText(), path + ": search status missing");
  }
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  assert(overflow <= 2, path + ": mobile horizontal overflow " + overflow + "px");
  assert.deepEqual(pageErrors, [], path + ": browser runtime errors: " + pageErrors.join("; "));
  await page.close();
}

async function testContact(browser, path) {
  const { page, pageErrors } = await openPage(browser, path);
  const form = page.locator("[data-contact-form]");
  assert.equal(await form.count(), 1, path + ": contact form missing");
  assert.equal(await form.getAttribute("method"), "post", path + ": contact form method changed");
  assert.equal(await form.getAttribute("action"), "mailto:info@larache.xyz", path + ": contact form action changed");
  const valid = await form.evaluate(element => element.checkValidity());
  assert.equal(valid, false, path + ": required contact fields should block an empty submission");
  assert.deepEqual(pageErrors, [], path + ": browser runtime errors");
  await page.close();
}

async function testVideo(browser, path, expectedIframes) {
  const { page, pageErrors } = await openPage(browser, path);
  const form = page.locator("form").first();
  assert.equal(await form.count(), 1, path + ": video search form missing");
  const frames = page.locator("iframe");
  assert.equal(await frames.count(), expectedIframes, path + ": iframe inventory changed");
  for (let i = 0; i < expectedIframes; i += 1) {
    const frame = frames.nth(i);
    assert(await frame.getAttribute("src"), path + ": iframe " + i + " src missing");
    assert(await frame.getAttribute("title"), path + ": iframe " + i + " title missing");
  }
  assert.deepEqual(pageErrors, [], path + ": browser runtime errors");
  await page.close();
}

async function main() {
  await waitForServer();
  const browser = await chromium.launch({ headless: true });
  try {
    const routeMap = JSON.parse(fs.readFileSync("migration/phase-2-route-map.json", "utf8"));
    const locales = [
      { path: "/", locale: "en" },
      { path: "/ar/", locale: "ar" },
      { path: "/fr/", locale: "fr" },
      { path: "/es/", locale: "es" },
      { path: "/ru/", locale: "ru" },
    ].map(item => {
      const routeCount = routeMap.routes.filter(route => route.contentType === "recipe-detail" && route.locale === item.locale).length;
      const dataDir = "hugo-site/generated-data/recipes/" + item.locale;
      const dataCount = fs.readdirSync(dataDir).filter(name => name.endsWith(".json")).length;
      assert.equal(dataCount, routeCount, item.locale + ": normalized data count must match recipe route inventory");
      return { ...item, count: dataCount };
    });
    assert.equal(locales.reduce((sum, item) => sum + item.count, 0), 241, "all locale recipe data must total 241");
    for (const locale of locales) {
      await testGrid(browser, locale.path, locale.count, 3, 3, false);
    }
    const indexes = [
      { path: "/recipes/", locale: "en", search: false },
      { path: "/recipes.html", locale: "en", search: true },
      { path: "/ar/recipes.html", locale: "ar", search: true },
      { path: "/fr/recipes.html", locale: "fr", search: true },
      { path: "/es/recipes.html", locale: "es", search: true },
      { path: "/ru/recipes.html", locale: "ru", search: true },
    ].map(item => ({ ...item, count: locales.find(locale => locale.locale === item.locale).count }));
    for (const index of indexes) {
      await testGrid(browser, index.path, index.count, 8, 8, index.search);
    }
    for (const path of ["/pages/contact.html", "/fr/pages/contact.html", "/es/pages/contact.html", "/ru/pages/contact.html"]) {
      await testContact(browser, path);
    }
    await testVideo(browser, "/video-recipes.html", 23);
    await testVideo(browser, "/video-search.html", 0);
    for (const path of ["/recipes/apple-cinnamon-crumble-bars.html", "/ar/article/apple-cinnamon-crumble-bars.html", "/fr/article/apple-cinnamon-crumble-bars.html", "/es/article/apple-cinnamon-crumble-bars.html", "/ru/article/apple-cinnamon-crumble-bars.html"]) {
      const { page, pageErrors } = await openPage(browser, path);
      assert(await page.locator("main").innerText(), path + ": recipe body is empty");
      assert(await page.locator('script[type="application/ld+json"]').count(), path + ": Recipe JSON-LD missing");
      assert.deepEqual(pageErrors, [], path + ": browser runtime errors");
      await page.close();
    }
    const { page: notFoundPage, pageErrors: notFoundErrors } = await openPage(browser, "/404.html");
    assert.match(await notFoundPage.locator("main").innerText(), /not found|page not found|missing from the menu|isn't on the plate|غير موجود|introuvable|no encontrada|не найдена/i);
    assert.deepEqual(notFoundErrors, [], "/404.html: browser runtime errors");
    await notFoundPage.close();
    const { page: templatePage, pageErrors: templateErrors } = await openPage(browser, "/recipes/recipe-template.html");
    assert.match(await templatePage.locator("main").innerText(), /RECIPE TITLE/);
    assert.equal(await templatePage.locator('meta[name="robots"]').getAttribute("content"), "noindex,follow");
    assert.deepEqual(templateErrors, [], "/recipes/recipe-template.html: browser runtime errors");
    await templatePage.close();
    console.log("Playwright Hugo preview smoke passed: 5 homepages, 6 recipe indexes, 4 contact forms, 2 video pages, 5 recipe detail locales, 404, and editorial recipe template.");
  } finally {
    await browser.close();
    server.kill("SIGTERM");
  }
}

main().catch(error => {
  console.error(error);
  server.kill("SIGTERM");
  process.exitCode = 1;
});
