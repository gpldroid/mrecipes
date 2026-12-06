#!/usr/bin/env python3
"""Browser smoke/regression checks for the Hugo-built MRecipes public artifact."""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from seo_locale_policy import load_locale_status_map
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
STATUS_MAP = load_locale_status_map(ROOT)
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
    ("/fr/article/blueberry-muffins.html", "fr", "ltr", "recipe"),
    ("/fr/article/chicken-fried-rice.html", "en", "ltr", "duplicate"),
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
        browser = p.chromium.launch(args=["--host-resolver-rules=MAP gpldroid.github.io 127.0.0.1"])
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        page.set_viewport_size({"width": 1440, "height": 960})
        page_errors: list[str] = []
        local_failures: list[str] = []
        page.on("pageerror", lambda error: page_errors.append(str(error)))
        def record_request_failure(request):
            if not request.url.startswith(BASE_URL):
                return
            failure = request.failure or "unknown"
            # A new route navigation may abort requests that were still pending on the previous page.
            if "ERR_ABORTED" not in failure:
                local_failures.append(f"{request.url} ({failure})")
        page.on("requestfailed", record_request_failure)

        for path, locale, direction, kind in ROUTES:
            try:
                response = page.goto(BASE_URL + path, wait_until="load", timeout=30000)
                if response is None or response.status != 200:
                    fail(f"{path}: HTTP status {None if response is None else response.status}")
                if kind == "home" and path in {"/fr/", "/es/", "/ru/"}:
                    # Hugo now renders localized recipe cards directly from normalized
                    # data; the retired localized-home.js imagesReady flag is obsolete.
                    page.wait_for_function(
                        "() => { const grid = document.querySelector('.recipe-grid[data-supabase-recipes]'); return grid && grid.querySelectorAll('[data-recipe-card]').length > 0; }",
                        timeout=12000,
                    )
                page.wait_for_selector("[data-site-header] .header-inner", timeout=12000)
                page.wait_for_selector("[data-site-footer] .site-footer", timeout=12000)
                if page.locator("[data-site-footer] .footer-social a").count() != 3:
                    fail(f"{path}: expected three accessible social sharing links")
                if page.locator("[data-theme-toggle]").count() != 0:
                    fail(f"{path}: obsolete theme toggle should not appear in the fixed Dark & Gold theme")
                structure_links = page.locator('link[rel="stylesheet"][href*="hugo-page-system.css"]')
                gold_links = page.locator('link[rel="stylesheet"][href*="mrecipes-gold-wave.css"]')
                legacy_links = page.locator('link[rel="stylesheet"][href*="hugo-redesign.css"], link[rel="stylesheet"][href*="mrecipes-modern.css"], link[rel="stylesheet"][href*="dark-gold.css"]')
                if structure_links.count() != 1 or gold_links.count() != 1 or legacy_links.count() != 0:
                    fail(f"{path}: expected one Hugo structure sheet, one Gold Wave sheet, and no legacy theme sheets; found {structure_links.count()}/{gold_links.count()}/{legacy_links.count()}")
                design_statuses = page.evaluate("""async () => {
                    const urls = [
                        "/assets/css/hugo-page-system.css",
                        "/assets/css/mrecipes-gold-wave.css"
                    ];
                    const responses = await Promise.all(urls.map(url => fetch(url, { cache: "no-store" })));
                    return responses.map(response => response.status);
                }""")
                if design_statuses != [200, 200]:
                    fail(f"{path}: Hugo design stylesheet failed: HTTP statuses={design_statuses}")
                design_tokens = page.evaluate("""() => ({
                    gold: getComputedStyle(document.documentElement).getPropertyValue('--mr-gold').trim(),
                    black: getComputedStyle(document.documentElement).getPropertyValue('--mr-black').trim()
                })""")
                if design_tokens["gold"] != "#d8ad3e" or design_tokens["black"] != "#101010":
                    fail(f"{path}: Gold Wave design tokens are not active: {design_tokens}")
                if kind == "home" and path == "/":
                    page.wait_for_selector(".hero-panel", state="visible")
                    hero_image = page.locator(".hero-plate").evaluate("(node) => getComputedStyle(node).backgroundImage")
                    if "chicken-dinner-plate.webp" not in hero_image:
                        fail(f"{path}: local food hero photograph is not active: {hero_image}")
                    columns = page.locator(".recipe-grid").evaluate("(node) => getComputedStyle(node).gridTemplateColumns.split(' ').length")
                    if columns != 3:
                        viewport_width = page.evaluate("window.innerWidth")
                        grid_tracks = page.locator(".recipe-grid").evaluate("node => getComputedStyle(node).gridTemplateColumns")
                        fail(f"{path}: desktop recipe grid should have three columns, found {columns}; viewport={viewport_width}; tracks={grid_tracks}")
                    footer_surface = page.locator(".site-footer").evaluate("""(node) => {
                        const style = getComputedStyle(node);
                        return {
                            background: style.backgroundColor,
                            backdropFilter: style.backdropFilter || style.webkitBackdropFilter,
                            borderTopColor: style.borderTopColor
                        };
                    }""")
                    if not footer_surface["background"] or footer_surface["background"] == "rgba(0, 0, 0, 0)":
                        fail(f"{path}: Gold Wave footer surface is missing: {footer_surface}")
                    if not footer_surface["borderTopColor"]:
                        fail(f"{path}: Gold Wave footer separator is missing: {footer_surface}")
                expected_page_type = {"home": "home", "recipe": "recipe", "duplicate": "recipe", "index": "recipe-index", "information": "static", "video": "video"}[kind]
                actual_page_type = page.locator("body").get_attribute("data-page-type")
                if actual_page_type != expected_page_type:
                    fail(f"{path}: expected Hugo page type {expected_page_type!r}, found {actual_page_type!r}")
                html = page.locator("html")
                locale_status = STATUS_MAP.get(path)
                is_noindex_locale_route = locale_status in {"stub", "duplicate", "pending"}
                actual_lang = html.get_attribute("lang")
                actual_dir = html.get_attribute("dir")
                if locale_status == "duplicate":
                    if actual_lang != "en" or actual_dir != "ltr":
                        fail(f"{path}: English duplicate must declare lang=en and dir=ltr; found {actual_lang!r}/{actual_dir!r}")
                elif locale_status == "stub":
                    if actual_lang not in {locale, "en"}:
                        fail(f"{path}: incomplete stub has unexpected html lang {actual_lang!r}")
                    expected_stub_dir = "rtl" if actual_lang == "ar" else "ltr"
                    if actual_dir != expected_stub_dir:
                        fail(f"{path}: incomplete stub has incorrect direction {actual_dir!r}")
                elif locale_status == "pending":
                    if actual_lang != locale or actual_dir != direction:
                        fail(f"{path}: pending translation must retain its localized lang/direction; found {actual_lang!r}/{actual_dir!r}")
                else:
                    if actual_lang != locale:
                        fail(f"{path}: wrong html lang {actual_lang!r}; expected {locale!r}")
                    if actual_dir != direction:
                        fail(f"{path}: wrong html dir {actual_dir!r}; expected {direction!r}")
                heading = page.locator("h1").first
                if heading.count() < 1 or not heading.inner_text().strip():
                    fail(f"{path}: missing page heading")
                base_uri = page.evaluate("document.baseURI")
                if base_uri != BASE_URL + "/":
                    fail(f"{path}: incorrect base URI {base_uri!r}")

                title = page.title().strip()
                description = page.locator('meta[name="description"]').get_attribute("content") or ""
                if not title:
                    fail(f"{path}: missing SEO title")
                if not 50 <= len(description.strip()) <= 160:
                    fail(f"{path}: meta description length outside 50-160 characters")
                canonical = page.locator('link[rel="canonical"]').get_attribute("href") or ""
                if not canonical.startswith("https://mrecipes.online/"):
                    fail(f"{path}: missing or incorrect production canonical {canonical!r}")
                alternates = page.locator('link[rel="alternate"][hreflang]')
                if is_noindex_locale_route:
                    robots = (page.locator('meta[name="robots"]').get_attribute("content") or "").casefold()
                    expected_canonical = (
                        "https://mrecipes.online/recipes/" + path.rsplit("/", 1)[-1]
                        if locale_status == "duplicate"
                        else "https://mrecipes.online" + path
                    )
                    if "noindex" not in robots or "follow" not in robots:
                        fail(f"{path}: localized stub/duplicate/pending route must remain noindex,follow")
                    if canonical != expected_canonical:
                        fail(f"{path}: noindex locale canonical is incorrect: {canonical!r}")
                    if alternates.count() != 0:
                        fail(f"{path}: noindex route should not advertise hreflang alternates")
                else:
                    expected_canonical = "https://mrecipes.online" + path
                    if canonical != expected_canonical:
                        fail(f"{path}: translated page must be self-canonical: {canonical!r}")
                    if alternates.count() < 1:
                        fail(f"{path}: missing hreflang alternates")
                    for href in alternates.evaluate_all("(nodes) => nodes.map(node => node.href)"):
                        if not href.startswith("https://mrecipes.online/"):
                            fail(f"{path}: hreflang points outside production domain: {href}")

                image_data = page.locator("main img").evaluate_all(
                    "(nodes) => nodes.map(node => ({src: node.getAttribute('src'), alt: node.getAttribute('alt')}))"
                )
                if (kind == "home" or (kind == "recipe" and locale_status not in {"stub", "duplicate"})) and not image_data:
                    fail(f"{path}: expected editorial image missing")
                for index, image in enumerate(image_data):
                    if image["src"] is None:
                        fail(f"{path}: image {index} has no src")
                    if image["alt"] is None:
                        fail(f"{path}: image {index} has no alt attribute")

                if path == "/fr/article/blueberry-muffins.html":
                    related_grid = page.locator(".related-recipes-grid")
                    related_cards = page.locator(".related-recipes .related-recipe-card")
                    if related_grid.count() != 1 or related_cards.count() < 1:
                        fail(f"{path}: related recipe links were not rendered as image cards")
                    if related_grid.evaluate("(node) => getComputedStyle(node).display") != "grid":
                        fail(f"{path}: related recipe cards are not displayed in a responsive grid")
                    related_image = related_cards.first.locator("img")
                    if not related_image.get_attribute("src") or not related_image.get_attribute("alt"):
                        fail(f"{path}: related recipe card image is missing src or localized alt text")

                if kind == "recipe" and not is_noindex_locale_route:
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
                    recipe = recipes[0]
                    visible = " ".join(page.locator("main").inner_text().split()).casefold()
                    visible_heading = " ".join(heading.inner_text().split()).casefold()
                    if " ".join(str(recipe.get("name", "")).split()).casefold() != visible_heading:
                        fail(f"{path}: Recipe JSON-LD name does not match visible H1")
                    ingredients = recipe.get("recipeIngredient") or []
                    instructions = recipe.get("recipeInstructions") or []
                    if not ingredients or not instructions:
                        fail(f"{path}: Recipe JSON-LD is missing ingredients or instructions")
                    first_ingredient = " ".join(str(ingredients[0]).split()).casefold()
                    first_instruction = instructions[0].get("text", "") if isinstance(instructions[0], dict) else str(instructions[0])
                    first_instruction = " ".join(str(first_instruction).split()).casefold()
                    if first_ingredient and first_ingredient not in visible:
                        fail(f"{path}: first structured ingredient is absent from visible recipe body")
                    if first_instruction and first_instruction not in visible:
                        fail(f"{path}: first structured instruction is absent from visible recipe body")
                if kind == "video" and not page.locator("main").is_visible():
                    fail(f"{path}: video main content is not visible")
            except Exception as exc:
                failures.append(f"{path}: {exc}")

        # Exercise the layout at phone, tablet, laptop, and desktop widths.
        try:
            page.goto(BASE_URL + "/", wait_until="domcontentloaded")
            page.wait_for_selector(".recipe-grid")
            for width, expected_columns in ((320, 1), (390, 1), (768, 2), (1024, 2), (1440, 3)):
                page.set_viewport_size({"width": width, "height": 900})
                layout = page.evaluate("""() => ({
                    viewport: window.innerWidth,
                    document: document.documentElement.scrollWidth,
                    body: document.body.scrollWidth,
                    columns: getComputedStyle(document.querySelector('.recipe-grid')).gridTemplateColumns.split(' ').length
                })""")
                if max(layout["document"], layout["body"]) > width + 1:
                    fail(f"horizontal overflow at {width}px: {layout}")
                if layout["columns"] != expected_columns:
                    fail(f"recipe grid at {width}px should have {expected_columns} columns: {layout}")
            page.set_viewport_size({"width": 390, "height": 844})
            page.goto(BASE_URL + "/ar/", wait_until="domcontentloaded")
            rtl_layout = page.evaluate("""() => ({
                direction: document.documentElement.dir,
                viewport: window.innerWidth,
                document: document.documentElement.scrollWidth,
                body: document.body.scrollWidth
            })""")
            if rtl_layout["direction"] != "rtl":
                fail(f"Arabic homepage direction should be RTL: {rtl_layout}")
            if max(rtl_layout["document"], rtl_layout["body"]) > 391:
                fail(f"Arabic mobile homepage overflows horizontally: {rtl_layout}")
        except Exception as exc:
            failures.append(f"responsive layout regression: {exc}")

        # Exercise the desktop recipe and language dropdown states.
        try:
            page.set_viewport_size({"width": 1440, "height": 960})
            page.goto(BASE_URL + "/", wait_until="domcontentloaded")
            page.wait_for_function(
                "() => document.querySelector('[data-site-header]')?.dataset.initialized === 'true'",
                timeout=12000,
            )
            page.locator(".recipes-trigger").click()
            if not page.locator(".recipes-mega-menu").is_visible():
                fail("desktop recipe mega-menu did not open")
            page.locator(".recipes-trigger").click()
            page.locator(".language-trigger").click()
            page.wait_for_function(
                "() => document.querySelector('.language-menu')?.classList.contains('is-open') === true",
                timeout=3000,
            )
            # The shared menu animates opacity/visibility; wait for the CSS
            # transition to finish instead of sampling its first frame.
            page.wait_for_function(
                "() => { const options = document.querySelector('.language-options'); return options && getComputedStyle(options).visibility === 'visible' && Number(getComputedStyle(options).opacity) >= 0.99; }",
                timeout=2000,
            )
            if not page.locator(".language-options").is_visible():
                state = page.evaluate("""() => {
                    const menu = document.querySelector('.language-menu');
                    const trigger = document.querySelector('.language-trigger');
                    const options = document.querySelector('.language-options');
                    const style = options ? getComputedStyle(options) : null;
                    return {
                        menuClass: menu?.className,
                        expanded: trigger?.getAttribute('aria-expanded'),
                        display: style?.display,
                        visibility: style?.visibility,
                        parentClass: menu?.parentElement?.className,
                        menuContainsOptions: menu?.contains(options),
                        optionsParentClass: options?.parentElement?.className,
                        optionsInlineStyle: options?.getAttribute('style'),
                        triggerHandled: trigger?.dataset.languageMenuHandled,
                    };
                }""")
                fail("desktop language menu did not become visible: " + str(state))
            page.mouse.click(1430, 500)
            page.wait_for_function(
                "() => !document.querySelector('.language-menu')?.classList.contains('is-open')",
                timeout=3000,
            )
            page.wait_for_function(
                "() => { const options = document.querySelector('.language-options'); return options && getComputedStyle(options).visibility === 'hidden' && Number(getComputedStyle(options).opacity) <= 0.01; }",
                timeout=2000,
            )
            if page.locator(".language-options").is_visible():
                fail("desktop language menu did not close after outside click")
        except Exception as exc:
            failures.append(f"desktop dropdown regression: {exc}")

        # Exercise responsive navigation and the consent preference lifecycle.
        try:
            page.set_viewport_size({"width": 390, "height": 844})
            page.goto(BASE_URL + "/", wait_until="domcontentloaded")
            page.wait_for_selector("[data-site-header] .header-inner")
            if not page.locator(".mobile-tab-bar").is_visible():
                fail("mobile bottom navigation is not visible at 390px")
            mobile_columns = page.locator(".recipe-grid").evaluate("(node) => getComputedStyle(node).gridTemplateColumns.split(' ').length")
            if mobile_columns != 1:
                fail(f"mobile recipe grid should have one column at 390px, found {mobile_columns}")
            toggle = page.locator(".menu-toggle")
            toggle.click()
            if "is-open" not in (page.locator(".primary-nav").get_attribute("class") or ""):
                fail("mobile navigation did not open")
            page.locator(".recipes-trigger").click()
            if not page.locator(".recipes-mega-menu").is_visible():
                fail("mobile recipe mega-menu did not open")
            page.locator(".recipes-trigger").click()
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
