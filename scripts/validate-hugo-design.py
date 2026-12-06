#!/usr/bin/env python3
"""Inject and verify the Hugo page structure and single Gold Wave visual system."""
from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

STRUCTURE_ASSET = "/assets/css/hugo-page-system.css"
GOLD_ASSET = "/assets/css/mrecipes-gold-wave.css"
LEGACY_ASSETS = (
    "/assets/css/hugo-redesign.css",
    "/assets/css/mrecipes-modern.css",
    "/assets/css/dark-gold.css",
)


def matches_asset(path: str, asset: str) -> bool:
    normalized = path.lstrip("/")
    target = asset.lstrip("/")
    return normalized == target or normalized.endswith("/" + target)


class Stylesheets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.structure_matches = []
        self.gold_matches = []
        self.legacy_matches = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "link":
            return
        values = dict(attrs)
        rel = {part.lower() for part in values.get("rel", "").split()}
        href = values.get("href", "")
        path = urlsplit(href).path
        if "stylesheet" not in rel:
            return
        if matches_asset(path, STRUCTURE_ASSET):
            self.structure_matches.append(href)
        if matches_asset(path, GOLD_ASSET):
            self.gold_matches.append(href)
        if any(matches_asset(path, asset) for asset in LEGACY_ASSETS):
            self.legacy_matches.append(href)


class SharedShell(HTMLParser):
    def __init__(self):
        super().__init__()
        self.header_roots = 0
        self.footer_roots = 0
        self.headers = 0
        self.footers = 0
        self.body_types = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        classes = set(values.get("class", "").split())
        if "data-site-header" in values:
            self.header_roots += 1
        if "data-site-footer" in values:
            self.footer_roots += 1
        if tag.lower() == "header" and "site-header" in classes:
            self.headers += 1
        if tag.lower() == "footer" and "site-footer" in classes:
            self.footers += 1
        if tag.lower() == "body":
            self.body_types.append(values.get("data-page-type", ""))


def output_path(site: Path, route: str) -> Path:
    target = site / route.lstrip("/")
    if route.endswith("/") or target.is_dir():
        target = target / "index.html"
    return target


def self_test() -> None:
    for href, expected in [
        (STRUCTURE_ASSET, 1),
        ("/mrecipes" + STRUCTURE_ASSET, 1),
        (STRUCTURE_ASSET.lstrip("/"), 1),
        ("/assets/other.css", 0),
    ]:
        parser = Stylesheets()
        parser.feed(f'<html><head><link rel="stylesheet" href="{href}?v=test"></head></html>')
        assert len(parser.structure_matches) == expected
    gold = Stylesheets()
    gold.feed(f'<link rel="stylesheet" href="{GOLD_ASSET}?v=test">')
    assert len(gold.gold_matches) == 1
    legacy = Stylesheets()
    legacy.feed('<link rel="stylesheet" href="/assets/css/dark-gold.css">')
    assert len(legacy.legacy_matches) == 1
    shell = SharedShell()
    shell.feed('<div data-site-header><header class="site-header"></header></div><div data-site-footer><footer class="site-footer"></footer></div>')
    assert (shell.header_roots, shell.footer_roots, shell.headers, shell.footers) == (1, 1, 1, 1)
    print("Hugo Gold Wave design validator self-test passed.")


def inject(site: Path, pages: list[dict]) -> int:
    changed = 0
    for page in pages:
        route = page.get("url", "")
        if not route:
            raise SystemExit("Migration report contains a page without a URL")
        target = output_path(site, route)
        if not target.is_file():
            raise SystemExit(f"{route}: Hugo output is missing")
        html = target.read_text(encoding="utf-8")
        parser = Stylesheets()
        parser.feed(html)
        if len(parser.structure_matches) > 1 or len(parser.gold_matches) > 1:
            raise SystemExit(f"{route}: duplicate Hugo design stylesheet before injection")
        tags = []
        if not parser.structure_matches:
            tags.append(f'<link rel="stylesheet" href="{STRUCTURE_ASSET}">')
        if not parser.gold_matches:
            tags.append(f'<link rel="stylesheet" href="{GOLD_ASSET}">')
        if tags:
            if not re.search(r"</head\s*>", html, re.IGNORECASE):
                raise SystemExit(f"{route}: cannot inject design stylesheets; closing head tag is missing")
            html = re.sub(r"</head\s*>", "".join(tags) + "</head>", html, count=1, flags=re.IGNORECASE)
            target.write_text(html, encoding="utf-8")
            changed += 1
    print(f"Injected Hugo structure and Gold Wave stylesheets into {changed}/{len(pages)} final routes.")
    return changed


def validate(site: Path, pages: list[dict]) -> int:
    errors = []
    structure_path = site / STRUCTURE_ASSET.lstrip("/")
    if not structure_path.is_file():
        errors.append(f"Missing Hugo page structure stylesheet: {structure_path}")
        structure_css = ""
    else:
        structure_css = structure_path.read_text(encoding="utf-8")
    required_structure_css = [
        "--mr-page-max", "--mr-reading-max", ".home-content-layout",
        ".recipe-grid", ".recipe-card", ".content-page", ".section",
        "@media (max-width: 640px)", "prefers-reduced-motion",
    ]
    for token in required_structure_css:
        if token not in structure_css:
            errors.append(f"Hugo page structure is missing required rule: {token}")

    gold_path = site / GOLD_ASSET.lstrip("/")
    if not gold_path.is_file():
        errors.append(f"Missing MRecipes Gold Wave stylesheet: {gold_path}")
        gold_css = ""
    else:
        gold_css = gold_path.read_text(encoding="utf-8")
    required_gold_css = [
        "--mr-black", "--mr-gold", ".hero-panel", ".site-header",
        ".recipe-card", ".recipe-article-layout", ".content-page",
        ".recipe-ingredients", ".related-recipes-grid", ".related-recipe-card",
        ".related-posts__grid", ".related-post-card", ".footer-social", ".category-grid",
        ".recipes-mega-menu", ".language-options", ".mobile-floating-tools",
        ".cookie-consent", ".brand-logo-footer",
        "@media(max-width:760px)", 'html[dir="rtl"]', "prefers-reduced-motion",
    ]
    for token in required_gold_css:
        if token not in gold_css:
            errors.append(f"Gold Wave stylesheet is missing required rule: {token}")

    checked = 0
    for page in pages:
        route = page.get("url", "")
        if not route:
            errors.append("Migration report contains a page without a URL")
            continue
        target = output_path(site, route)
        if not target.is_file():
            errors.append(f"{route}: Hugo output is missing")
            continue
        html = target.read_text(encoding="utf-8")
        parser = Stylesheets()
        parser.feed(html)
        if len(parser.structure_matches) != 1:
            errors.append(f"{route}: expected exactly one Hugo page structure stylesheet, found {len(parser.structure_matches)}")
        if len(parser.gold_matches) != 1:
            errors.append(f"{route}: expected exactly one Gold Wave stylesheet, found {len(parser.gold_matches)}")
        if parser.legacy_matches:
            errors.append(f"{route}: legacy competing theme stylesheet(s) remain: {parser.legacy_matches}")
        shell = SharedShell()
        shell.feed(html)
        if (shell.header_roots, shell.footer_roots, shell.headers, shell.footers) != (1, 1, 1, 1):
            errors.append(f"{route}: expected one Hugo-rendered header/footer shell; found roots={shell.header_roots}/{shell.footer_roots}, elements={shell.headers}/{shell.footers}")
        expected_type = page.get("page_type", "document")
        if shell.body_types != [expected_type]:
            errors.append(f"{route}: expected Hugo page type {expected_type!r}, found {shell.body_types}")
        checked += 1

    if errors:
        print("\n".join("ERROR: " + item for item in errors))
        return 1
    print(f"Hugo Gold Wave design verified: one structural stylesheet and one visual stylesheet on {checked}/{len(pages)} managed routes; no legacy theme layers.")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site-dir", type=Path, default=Path("public"))
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--inject", action="store_true", help="Inject the Hugo structure and Gold Wave stylesheets into final output before verification.")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        sys.exit(0)
    report_path = Path("hugo-site/.migration-report.json")
    if not report_path.is_file():
        raise SystemExit(f"Missing Hugo migration report: {report_path}")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    pages = report.get("pages", [])
    if len(pages) != 281:
        raise SystemExit(f"Expected 281 managed pages in migration report, found {len(pages)}")
    if args.inject:
        inject(args.site_dir, pages)
    sys.exit(validate(args.site_dir, pages))
