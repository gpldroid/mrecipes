#!/usr/bin/env python3
"""Verify unique recipe hero photography and shared images across all locales."""
from __future__ import annotations

import argparse
import posixpath
import sys
import urllib.parse
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCALES = {"ar", "fr", "es", "ru"}


class FirstMainImage(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.main_depth = 0
        self.image = ""

    def handle_starttag(self, tag: str, attrs) -> None:
        values = {key.lower(): (value or "") for key, value in attrs}
        if tag.lower() == "main":
            self.main_depth += 1
        elif tag.lower() == "img" and self.main_depth and not self.image:
            self.image = values.get("src", "").strip()

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "main" and self.main_depth:
            self.main_depth -= 1


def recipe_route(path: Path) -> tuple[str, str] | None:
    rel = path.relative_to(ROOT)
    parts = rel.parts
    if len(parts) == 2 and parts[0] == "recipes" and path.suffix.lower() == ".html":
        if path.stem not in {"index", "recipe-template"}:
            return "en", path.stem
    if len(parts) == 3 and parts[0] in LOCALES and parts[1] == "article" and path.suffix.lower() == ".html":
        return parts[0], path.stem
    return None


def normalize_image(src: str, page: Path) -> str:
    parsed = urllib.parse.urlsplit(src)
    if parsed.scheme or parsed.netloc:
        return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}{parsed.path}"
    path = urllib.parse.unquote(parsed.path)
    if path.startswith("/"):
        normalized = posixpath.normpath(path)
    else:
        rel_parent = page.parent.relative_to(ROOT).as_posix()
        normalized = posixpath.normpath("/" + posixpath.join(rel_parent, path))
    return normalized


def audit(records: list[tuple[str, str, str]]) -> list[str]:
    errors: list[str] = []
    by_slug: dict[str, dict[str, str]] = defaultdict(dict)
    by_image: dict[str, set[str]] = defaultdict(set)
    for locale, slug, image in records:
        if not image:
            errors.append(f"{locale}/{slug}: missing hero image inside main")
            continue
        by_slug[slug][locale] = image
        by_image[image].add(slug)

    for slug, locale_images in sorted(by_slug.items()):
        unique = set(locale_images.values())
        if len(unique) > 1:
            details = ", ".join(f"{locale}={image}" for locale, image in sorted(locale_images.items()))
            errors.append(f"{slug}: locale images differ ({details})")

    for image, slugs in sorted(by_image.items()):
        if len(slugs) > 1:
            errors.append(f"same hero image used by different recipes {sorted(slugs)}: {image}")
    return errors


def self_test() -> None:
    assert normalize_image("https://images.unsplash.com/photo-1?auto=format&w=1200", ROOT / "recipes/a.html") == "https://images.unsplash.com/photo-1"
    assert normalize_image("../assets/a.webp?v=1", ROOT / "recipes/a.html") == "/assets/a.webp"
    assert not audit([("en", "a", "/assets/a.webp"), ("ar", "a", "/assets/a.webp")])
    assert audit([("en", "a", "/assets/a.webp"), ("fr", "b", "/assets/a.webp")])
    assert audit([("en", "a", "/assets/a.webp"), ("ar", "a", "/assets/b.webp")])
    parser = FirstMainImage()
    parser.feed('<header><img src="logo.svg"></header><main><figure><img src="/hero.webp"></figure></main>')
    assert parser.image == "/hero.webp"
    print("Recipe image uniqueness validator self-test passed.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0

    routes = []
    for page in sorted(ROOT.rglob("*.html")):
        if any(part in {".git", "hugo-site", "node_modules"} for part in page.parts):
            continue
        route = recipe_route(page)
        if route is None:
            continue
        image_parser = FirstMainImage()
        image_parser.feed(page.read_text(encoding="utf-8"))
        routes.append((route[0], route[1], normalize_image(image_parser.image, page) if image_parser.image else ""))

    errors = audit(routes)
    recipe_count = len({slug for _, slug, _ in routes})
    if errors:
        print(f"Recipe image audit FAILED: {len(errors)} issue(s) across {len(routes)} routes / {recipe_count} recipe slugs.")
        for error in errors[:100]:
            print("ERROR: " + error)
        return 1
    unique_images = len({image for _, _, image in routes if image})
    print(f"Recipe image audit passed: {len(routes)} locale routes, {recipe_count} recipe slugs, {unique_images} distinct hero images; one shared image per recipe across available locales.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
