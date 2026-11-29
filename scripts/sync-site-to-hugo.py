#!/usr/bin/env python3
"""Refresh Hugo's public-file snapshot from the site files prepared by Pages CI.

Only the public website surface is copied. Repository documentation, scripts,
Supabase schema, Git metadata, and Hugo's own source tree are never published.
This runs in CI after SEO/verification/image preparation and before Hugo builds.
"""
from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "hugo-site" / "static"
PUBLIC_DIRS = ("ar", "assets", "es", "fr", "i18n", "pages", "recipes", "ru")
PUBLIC_FILES = (
    "404.html",
    "CNAME",
    "ads.txt",
    "googledd5a51d8de510678.html",
    "index.html",
    "recipes.html",
    "robots.txt",
    "sitemap.xml",
    "video-recipes.html",
    "video-search.html",
)


def main() -> None:
    DEST.mkdir(parents=True, exist_ok=True)
    for child in list(DEST.iterdir()):
        if child.is_dir() and not child.is_symlink():
            shutil.rmtree(child)
        else:
            child.unlink()

    copied = 0
    for name in PUBLIC_DIRS:
        source = ROOT / name
        if not source.is_dir():
            raise SystemExit(f"Required public directory is missing: {name}")
        shutil.copytree(source, DEST / name)
        copied += sum(1 for item in (DEST / name).rglob("*") if item.is_file())

    for name in PUBLIC_FILES:
        source = ROOT / name
        if not source.is_file():
            if name == "googledd5a51d8de510678.html":
                continue
            raise SystemExit(f"Required public file is missing: {name}")
        shutil.copy2(source, DEST / name)
        copied += 1

    html_count = sum(1 for item in DEST.rglob("*.html") if item.is_file())
    if html_count < 280:
        raise SystemExit(f"Public HTML inventory unexpectedly small: {html_count}")
    print(f"Synced {copied} public files ({html_count} HTML documents) into Hugo static/.")


if __name__ == "__main__":
    main()
