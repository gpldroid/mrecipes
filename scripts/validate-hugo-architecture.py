#!/usr/bin/env python3
"""Enforce the single, shared Hugo production layout architecture."""
from __future__ import annotations
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
LAYOUTS = ROOT / "hugo-site" / "layouts"
EXPECTED = {
    "native-home": "home",
    "native-recipe": "recipe",
    "native-recipe-index": "recipe-index",
    "native-video": "video",
    "native-static": "static",
    "native-document": "document",
    "native-not-found": "not-found",
    "native-recipe-template": "recipe-template",
}

def main() -> int:
    errors = []
    renderer = LAYOUTS / "partials/site/render-document.html"
    if not renderer.is_file():
        errors.append("Missing shared site/render-document.html partial")
        renderer_text = ""
    else:
        renderer_text = renderer.read_text(encoding="utf-8")
    for token, label in [
        ('partial "site/header.html"', "Hugo header partial"),
        ('partial "site/footer.html"', "Hugo footer partial"),
        ('partial "site/design-assets.html"', "unified design assets partial"),
    ]:
        if token not in renderer_text:
            errors.append(f"Shared renderer does not include {label}")
    if 'partial "recipes/structured-data.html"' not in renderer_text:
        errors.append("Shared renderer does not expose the normalized Recipe structured-data partial")

    home = LAYOUTS / "index.html"
    if not home.is_file() or 'partial "site/render-document.html"' not in home.read_text(encoding="utf-8"):
        errors.append("Homepage must delegate to the same shared Hugo document renderer")

    for layout, label in EXPECTED.items():
        path = LAYOUTS / "_default" / f"{layout}.html"
        if not path.is_file():
            errors.append(f"Missing dedicated production layout: {path.relative_to(ROOT)}")
            continue
        content = path.read_text(encoding="utf-8")
        if 'partial "site/render-document.html"' not in content:
            errors.append(f"{layout} bypasses the shared Hugo document renderer")
        if layout == "native-recipe" and 'partial "recipes/data.html"' not in content:
            errors.append("Recipe layout does not load the normalized Hugo recipe data model")
        if layout == "native-video" and "video-recipes-schema.html" not in content:
            errors.append("Video layout does not load native ItemList structured data")
    for partial in ("home-editorial.html", "video-content.html", "video-recipes.html", "video-search.html", "video-recipes-schema.html"):
        if not (LAYOUTS / "partials" / "site" / partial).is_file():
            errors.append(f"Missing native Hugo page partial: site/{partial}")

    header = LAYOUTS / "partials/site/header.html"
    footer = LAYOUTS / "partials/site/footer.html"
    if not header.is_file() or not footer.is_file():
        errors.append("Localized shared Hugo header/footer partials are incomplete")

    report_path = ROOT / "hugo-site" / ".migration-report.json"
    if report_path.is_file():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        pages = report.get("pages", [])
        if len(pages) != 281:
            errors.append(f"Expected 281 managed routes in migration report, found {len(pages)}")
        counts = {}
        for page in pages:
            layout = page.get("native_layout", "")
            counts[layout] = counts.get(layout, 0) + 1
            if layout not in EXPECTED:
                errors.append(f"{page.get('url')}: unsupported or missing native layout {layout!r}")
        if report.get("native_layout_page_count") != len(pages):
            errors.append("Not every managed route is assigned a dedicated native Hugo layout")
        print("Native Hugo layout distribution: " + ", ".join(f"{key}={value}" for key, value in sorted(counts.items())))
    elif "--self-test" not in sys.argv:
        errors.append("Migration report missing; run migrate_html_to_hugo.py before architecture validation")

    if errors:
        print("\n".join("ERROR: " + error for error in errors))
        return 1
    print("Hugo architecture validated: one shared renderer, eight dedicated page layouts, shared localized shell, and 281 managed routes.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
