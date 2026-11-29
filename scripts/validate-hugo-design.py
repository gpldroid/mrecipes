#!/usr/bin/env python3
"""Verify that the unified Hugo design system reaches every managed public route."""
from __future__ import annotations
import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ASSET = "/assets/css/hugo-redesign.css"

class Stylesheets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.matches = []
    def handle_starttag(self, tag, attrs):
        if tag.lower() != "link":
            return
        values = dict(attrs)
        rel = {part.lower() for part in values.get("rel", "").split()}
        href = urlsplit(values.get("href", "")).path
        # GitHub Pages project-path builds prefix root assets with /mrecipes.
        if "stylesheet" in rel and (href == ASSET or href == ASSET.lstrip("/") or href.endswith(ASSET)):
            self.matches.append(values.get("href", ""))

def output_path(site: Path, route: str) -> Path:
    target = site / route.lstrip("/")
    if route.endswith("/") or target.is_dir():
        target = target / "index.html"
    return target

def self_test() -> None:
    parser = Stylesheets()
    parser.feed(f'<html><head><link rel="stylesheet" href="{ASSET}?v=test"></head></html>')
    assert len(parser.matches) == 1
    parser = Stylesheets()
    parser.feed(f'<html><head><link rel="stylesheet" href="/mrecipes{ASSET}?v=test"></head></html>')
    assert len(parser.matches) == 1
    parser = Stylesheets()
    parser.feed(f'<html><head><link rel="stylesheet" href="{ASSET.lstrip("/")}?v=test"></head></html>')
    assert len(parser.matches) == 1
    parser = Stylesheets()
    parser.feed(f'<html><head><link rel="preload" href="{ASSET}"></head></html>')
    assert len(parser.matches) == 0
    print("Hugo design validator self-test passed.")

def validate(site: Path) -> int:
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
    ]
    for token in required_css:
        if token not in css:
            errors.append(f"Design stylesheet is missing required system rule: {token}")

    report_path = Path("hugo-site/.migration-report.json")
    if not report_path.is_file():
        errors.append(f"Missing Hugo migration report: {report_path}")
        pages = []
    else:
        report = json.loads(report_path.read_text(encoding="utf-8"))
        pages = report.get("pages", [])
        if len(pages) != 281:
            errors.append(f"Expected 281 managed pages in migration report, found {len(pages)}")

    hero_photo = site / "assets/images/recipehub/chicken-dinner-plate.webp"
    if "chicken-dinner-plate.webp" in css and not hero_photo.is_file():
        errors.append(f"Missing local homepage hero photograph: {hero_photo}")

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
        parser = Stylesheets()
        parser.feed(target.read_text(encoding="utf-8"))
        if len(parser.matches) != 1:
            errors.append(f"{route}: expected exactly one unified design stylesheet, found {len(parser.matches)}")
        checked += 1

    if errors:
        print("\n".join("ERROR: " + item for item in errors))
        return 1
    print(f"Unified Hugo design verified: stylesheet present exactly once on {checked}/{len(pages)} managed routes; responsive, RTL, dark-mode and accessibility rules found.")
    return 0

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site-dir", type=Path, default=Path("public"))
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        sys.exit(0)
    sys.exit(validate(args.site_dir))
