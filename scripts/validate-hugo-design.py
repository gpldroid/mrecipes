#!/usr/bin/env python3
"""Inject and verify the shared Hugo design stylesheet in the final Pages artifact."""
from __future__ import annotations
import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import posixpath

ASSET = "/assets/css/hugo-redesign.css"
GOLD_ASSET = "/assets/css/dark-gold.css"

class Stylesheets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.matches = []
        self.gold_matches = []
    def handle_starttag(self, tag, attrs):
        if tag.lower() != "link":
            return
        values = dict(attrs)
        rel = {part.lower() for part in values.get("rel", "").split()}
        href = urlsplit(values.get("href", "")).path
        if "stylesheet" in rel and (href == ASSET or href == ASSET.lstrip("/") or href.endswith(ASSET)):
            self.matches.append(values.get("href", ""))
        if "stylesheet" in rel and (href == GOLD_ASSET or href == GOLD_ASSET.lstrip("/") or href.endswith(GOLD_ASSET)):
            self.gold_matches.append(values.get("href", ""))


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
    for href, expected in [(ASSET, 1), ("/mrecipes"+ASSET, 1), (ASSET.lstrip("/"), 1), ("/assets/other.css", 0)]:
        parser = Stylesheets()
        parser.feed(f'<html><head><link rel="stylesheet" href="{href}?v=test"></head></html>')
        assert len(parser.matches) == expected
    gold = Stylesheets()
    gold.feed("<html><head><link rel=\"stylesheet\" href=\"" + GOLD_ASSET + "?v=test\"></head></html>")
    assert len(gold.gold_matches) == 1
    shell = SharedShell()
    shell.feed('<div data-site-header><header class="site-header"></header></div><div data-site-footer><footer class="site-footer"></footer></div>')
    assert (shell.header_roots, shell.footer_roots, shell.headers, shell.footers) == (1, 1, 1, 1)
    print("Hugo design validator self-test passed.")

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
        if len(parser.matches) > 1:
            raise SystemExit(f"{route}: duplicate unified design stylesheets before injection")
        if len(parser.matches) == 1:
            continue
        rel_asset = posixpath.relpath(ASSET.lstrip("/"), posixpath.dirname(route.lstrip("/")) or ".")
        tag = f'<link rel="stylesheet" href="{rel_asset}?v=20261129-2">'
        if re.search(r"</head\s*>", html, re.IGNORECASE):
            html, count = re.subn(r"</head\s*>", tag + "</head>", html, count=1, flags=re.IGNORECASE)
        else:
            raise SystemExit(f"{route}: cannot inject design stylesheet; closing head tag is missing")
        target.write_text(html, encoding="utf-8")
        changed += 1
    print(f"Injected unified Hugo design stylesheet into {changed}/{len(pages)} final routes.")
    return changed

def validate(site: Path, pages: list[dict]) -> int:
    errors = []
    css_path = site / ASSET.lstrip("/")
    if not css_path.is_file():
        errors.append(f"Missing design stylesheet: {css_path}")
        css = ""
    else:
        css = css_path.read_text(encoding="utf-8")
    required_css = [
        "--mr-ink:", "--mr-paper:", "--mr-green:", "--mr-paprika:",
        ".hero-panel", ".recipe-card", ".content-page", ".site-footer",
        ".mobile-tab-bar", ".recipe-article-layout", "@media(max-width:760px)",
        "@media(max-width:430px)", "html[dir=rtl]", "prefers-reduced-motion",
        "html[data-theme=dark]",
    ]
    for token in required_css:
        if token not in css:
            errors.append(f"Design stylesheet is missing required system rule: {token}")
    gold_css_path = site / GOLD_ASSET.lstrip("/")
    if not gold_css_path.is_file():
        errors.append(f"Missing Dark & Gold stylesheet: {gold_css_path}")
        gold_css = ""
    else:
        gold_css = gold_css_path.read_text(encoding="utf-8")
    required_gold_css = [
        ".recipe-card:focus-within",
        ".recipe-card .recipe-image:after",
        ".recipe-content h3",
        ".related-recipes-grid",
        ".related-recipe-card",
        ".related-posts__grid",
        ".related-post-card",
    ]
    for token in required_gold_css:
        if token not in gold_css:
            errors.append(f"Dark & Gold stylesheet is missing recipe-card rule: {token}")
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
        if len(parser.matches) != 1:
            errors.append(f"{route}: expected exactly one unified design stylesheet, found {len(parser.matches)}")
        if len(parser.gold_matches) != 1:
            errors.append(f"{route}: expected exactly one Dark & Gold stylesheet, found {len(parser.gold_matches)}")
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
    print(f"Unified Hugo design verified: stylesheet present exactly once on {checked}/{len(pages)} managed routes.")
    return 0

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site-dir", type=Path, default=Path("public"))
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--inject", action="store_true", help="Inject the shared stylesheet into final Hugo output before verification.")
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
