#!/usr/bin/env python3
"""Browser smoke/regression checks for the Hugo-built MRecipes public artifact."""
from __future__ import annotations

import json
import os
import re
import sys
from playwright.sync_api import sync_playwright

BASE_URL = os.environ.get("MRECIPES_TEST_URL", "http://127.0.0.1:8765").rstrip("/")
ROUTES = [
    ("/", "en", "ltr", "home"),
    ("/ar/", "ar", "rtl", "home"),
    ("/fr/", "fr", "ltr", "home"),
    ("/es/", "es", "ltr", "home"),
    ("/ru/", "ru", "ltr", "home"),
    ("/recipes/apple-cinnamon-crumble-bars.html", "en", "ltr", "recipe"),
    ("/ar/article/apple-cinnamon-crumble-bars.html", "ar", "rtl", "recipe"),
    ("/fr/article/apple-cinnamon-crumble-bars.html", "fr", "ltr", "recipe"),
    ("/es/article/apple-cinnamon-crumble-bars.html", "es", "ltr", "recipe"),
    ("/ru/article/apple-cinnamon-crumble-bars.html", "ru", "ltr", "recipe"),
    ("/recipes.html", "en", "ltr", "index"),
    ("/ar/recipes.html", "ar", "rtl", "index"),
    ("/pages/about.html", "en", "ltr", "information"),
    ("/ar/pages/about.html", "ar", "rtl", "information"),
    ("/video-recipes.html", "en", "ltr", "video"),
    ("/video-search.html", "en", "ltr", "video"),
]

def fail(message: str) -> None:
    raise AssertionError(message)

def main() -> int:
    failures: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        page_errors: list[str] = []
        local_failures: list[str] = []
        page.on("pageerror", lambda error: page_errors.append(str(error)))
        page.on("requestfailed", lambda request: local_failures.append(f"{request.url} ({request.failure})")
                if request.url.startswith(BASE_URL) else None)

        for path, locale, direction, kind in ROUTES:
            try:
                response = page.goto(BASE_URL + path, wait_until="domcontentloaded", timeout=30000)
                if response is None or response.status != 200:
                    fail(f"{path}: HTTP status {None if response is None else response.status}")
                page.wait_for_selector("[data-site-header] .header-inner", timeout=12000)
                page.wait_for_selector("[data-site-footer] .site-footer", timeout=12000)
                html = page.locator("html")
                if html.get_attribute("lang") != locale:
                    fail(f"{path}: wrong html lang {html.get_attribute('lang')!r}")
                if html.get_attribute("dir") != direction:
                    fail(f"{path}: wrong html dir {html.get_attribute('dir')!r}")
                if page.locator("main h1").count() < 1:
                    debug = page.evaluate("""() => ({
                      baseURI: document.baseURI,
                      baseTag: document.querySelector('base')?.outerHTML || null,
                      mainCount: document.querySelectorAll('main').length,
                      mainText: document.querySelector('main')?.innerText?.slice(0, 240) || null,
                      html: document.documentElement.outerHTML.slice(0, 900)
                    })""")
                    print(f"DEBUG {path}: {json.dumps(debug, ensure_ascii=False)}")
                    fail(f"{path}: missing main heading")
                if kind == "recipe":
                    schema = page.locator('script[type="application/ld+json"]').all_text_contents()
                    recipes = []
                    for raw in schema:
                        try:
                            value = json.loads(raw)
                        except json.JSONDecodeError:
                            continue
                        if isinstance(value, dict) and value.get("@type") == "Recipe":
                            recipes.append(value)
                    if not recipes:
                        fail(f"{path}: missing Recipe JSON-LD")
                if kind == "video" and not page.locator("main").is_visible():
                    fail(f"{path}: video main content is not visible")
            except Exception as exc:
                failures.append(str(exc))

        # Exercise responsive navigation and the consent preference lifecycle.
        try:
            page.set_viewport_size({"width": 390, "height": 844})
            page.goto(BASE_URL + "/", wait_until="domcontentloaded")
            page.wait_for_selector("[data-site-header] .header-inner")
            toggle = page.locator(".menu-toggle")
            toggle.click()
            if "is-open" not in (page.locator(".primary-nav").get_attribute("class") or ""):
                fail("mobile navigation did not open")
            toggle.click()
            if "is-open" in (page.locator(".primary-nav").get_attribute("class") or ""):
                fail("mobile navigation did not close")

            page.evaluate("localStorage.clear()")
            page.reload(wait_until="domcontentloaded")
            reject = page.locator("[data-cookie-reject]")
            reject.wait_for(state="visible", timeout=12000)
            reject.click()
            page.locator("[data-open-cookie-preferences]").click()
            page.locator("[data-cookie-panel]").wait_for(state="visible", timeout=8000)
        except Exception as exc:
            failures.append(f"interaction regression: {exc}")

        if page_errors:
            failures.extend(f"browser page error: {item}" for item in page_errors)
        if local_failures:
            failures.extend(f"same-origin request failed: {item}" for item in sorted(set(local_failures)))

        browser.close()

    if failures:
        print("\n".join("FAIL: " + item for item in failures))
        return 1
    print(f"Browser smoke tests passed: {len(ROUTES)} public routes, five locales, native recipe JSON-LD, responsive navigation, and consent preferences.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
