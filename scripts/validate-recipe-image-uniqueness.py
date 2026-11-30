#!/usr/bin/env python3
"""Synchronize recipe hero images across locales and reject cross-recipe duplicates."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import posixpath
import re
import urllib.parse
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGE_ROOT = ROOT / "assets" / "images" / "recipes"
LOCALES = {"ar", "fr", "es", "ru"}


class FirstMainImage(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.main_depth = 0
        self.image = ""
        self.in_h1 = False
        self.heading_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        values = {key.lower(): (value or "") for key, value in attrs}
        if tag.lower() == "main":
            self.main_depth += 1
        elif tag.lower() == "h1":
            self.in_h1 = True
            self.heading_parts = []
        elif tag.lower() == "img" and self.main_depth and not self.image:
            self.image = values.get("src", "").strip()

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "main" and self.main_depth:
            self.main_depth -= 1
        elif tag.lower() == "h1":
            self.in_h1 = False

    def handle_data(self, data: str) -> None:
        if self.in_h1:
            self.heading_parts.append(data)

    @property
    def heading(self) -> str:
        return " ".join("".join(self.heading_parts).split())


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
        return posixpath.normpath(path)
    rel_parent = page.parent.relative_to(ROOT).as_posix()
    return posixpath.normpath("/" + posixpath.join(rel_parent, path))


def read_main_image(page: Path) -> tuple[str, str]:
    parser = FirstMainImage()
    parser.feed(page.read_text(encoding="utf-8"))
    return parser.image, parser.heading


def replace_main_image(raw: str, src: str, alt: str) -> str:
    main = re.search(r"<main\b[^>]*>", raw, re.I)
    if not main:
        raise SystemExit("Cannot synchronize recipe image: main element is missing")
    image = re.search(r"<img\b[^>]*>", raw[main.end():], re.I | re.S)
    if image:
        start = main.end() + image.start()
        end = main.end() + image.end()
        tag = raw[start:end]
        src_attr = re.compile(r"""\bsrc\s*=\s*(["']).*?\1""", re.I | re.S)
        if src_attr.search(tag):
            tag = src_attr.sub('src="' + html.escape(src, quote=True) + '"', tag, count=1)
        else:
            tag = tag[:-1] + ' src="' + html.escape(src, quote=True) + '">'
        return raw[:start] + tag + raw[end:]

    figure = (
        '<figure class="recipe-image"><img '
        f'src="{html.escape(src, quote=True)}" '
        f'alt="{html.escape(alt, quote=True)}" '
        'width="1200" height="525" loading="eager" decoding="async" '
        'fetchpriority="high"></figure>'
    )
    pattern = r"""(<div\b[^>]*class=["'][^"']*\bcontent-page\b[^"']*["'][^>]*>)\s*</div>"""
    updated, count = re.subn(pattern, lambda match: match.group(1) + figure + "</div>", raw, count=1, flags=re.I)
    if count != 1:
        raise SystemExit("Cannot insert shared recipe image: empty content-page container not found")
    return updated


def set_meta_image(raw: str, attr: str, key: str, url: str) -> str:
    pattern = re.compile(
        rf"""<meta\b(?=[^>]*\b{attr}\s*=\s*["']{re.escape(key)}["'])[^>]*>""",
        re.I | re.S,
    )
    def replace_tag(match):
        tag = match.group(0)
        content = re.compile(r"""\bcontent\s*=\s*(["']).*?\1""", re.I | re.S)
        value = 'content="' + html.escape(url, quote=True) + '"'
        return content.sub(value, tag, count=1) if content.search(tag) else tag[:-1] + " " + value + ">"
    if pattern.search(raw):
        return pattern.sub(replace_tag, raw, count=1)
    tag = f'<meta {attr}="{key}" content="{html.escape(url, quote=True)}">'
    return re.sub(r"</head\s*>", tag + "</head>", raw, count=1, flags=re.I)


def set_recipe_jsonld_image(raw: str, url: str) -> str:
    pattern = re.compile(
        r"""(<script\b[^>]*type=["']application/ld\+json["'][^>]*>)(.*?)(</script\s*>)""",
        re.I | re.S,
    )
    def replace_script(match):
        try:
            data = json.loads(match.group(2))
        except json.JSONDecodeError:
            return match.group(0)
        changed = False
        def walk(value):
            nonlocal changed
            if isinstance(value, list):
                for item in value:
                    walk(item)
            elif isinstance(value, dict):
                types = value.get("@type", [])
                if isinstance(types, str):
                    types = [types]
                if "Recipe" in types:
                    value["image"] = [url]
                    changed = True
                for child in value.values():
                    if isinstance(child, (dict, list)):
                        walk(child)
        walk(data)
        if not changed:
            return match.group(0)
        return match.group(1) + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + match.group(3)
    return pattern.sub(replace_script, raw)


def synchronize_images(pages: list[Path]) -> int:
    groups: dict[str, list[Path]] = defaultdict(list)
    for page in pages:
        route = recipe_route(page)
        if route:
            groups[route[1]].append(page)

    changed = 0
    for slug, localized_pages in sorted(groups.items()):
        local_asset = ROOT / "assets" / "images" / "recipes" / f"{slug}.webp"
        english = ROOT / "recipes" / f"{slug}.html"
        canonical_src = f"/assets/images/recipes/{slug}.webp" if local_asset.is_file() else ""
        if not canonical_src and english.is_file():
            canonical_src, _ = read_main_image(english)
        if not canonical_src:
            for candidate in localized_pages:
                canonical_src, _ = read_main_image(candidate)
                if canonical_src:
                    break
        if not canonical_src:
            continue
        absolute = canonical_src if canonical_src.startswith(("https://", "http://")) else "https://mrecipes.online" + canonical_src

        for page in localized_pages:
            current, heading = read_main_image(page)
            raw = page.read_text(encoding="utf-8")
            if not current or normalize_image(current, page) != normalize_image(canonical_src, page):
                raw = replace_main_image(raw, canonical_src, heading or slug.replace("-", " "))
                changed += 1
            before = raw
            raw = set_meta_image(raw, "property", "og:image", absolute)
            raw = set_meta_image(raw, "name", "twitter:image", absolute)
            raw = set_recipe_jsonld_image(raw, absolute)
            if raw != before and not current:
                changed += 0
            page.write_text(raw, encoding="utf-8")
    return changed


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


def duplicate_slug_groups(by_hash: dict[str, list[str]]) -> list[list[str]]:
    return [sorted(slugs) for slugs in by_hash.values() if len(set(slugs)) > 1]


def audit_image_asset_hashes() -> list[str]:
    errors: list[str] = []
    source_images = [
        path for path in sorted(IMAGE_ROOT.glob("*.webp"))
        if not re.search(r"-\d{3,4}$", path.stem)
    ]
    if not source_images:
        errors.append("no canonical recipe source photos found")
    source_hashes: dict[str, list[str]] = defaultdict(list)
    for source in source_images:
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        source_hashes[digest].append(source.stem)
    for slugs in duplicate_slug_groups(source_hashes):
        errors.append(f"duplicate canonical recipe photo bytes used by different recipes: {slugs}")

    for extension in ("webp", "avif"):
        for width in (480, 768, 1200):
            variant_hashes: dict[str, list[str]] = defaultdict(list)
            for source in source_images:
                variant = IMAGE_ROOT / f"{source.stem}-{width}.{extension}"
                if not variant.is_file():
                    errors.append(f"missing responsive recipe image variant: {variant.relative_to(ROOT).as_posix()}")
                    continue
                digest = hashlib.sha256(variant.read_bytes()).hexdigest()
                variant_hashes[digest].append(source.stem)
            for slugs in duplicate_slug_groups(variant_hashes):
                errors.append(
                    f"duplicate {width}px {extension.upper()} recipe image bytes across different recipes: {slugs}"
                )
    return errors


def self_test() -> None:
    assert normalize_image("https://images.unsplash.com/photo-1?auto=format&w=1200", ROOT / "recipes/a.html") == "https://images.unsplash.com/photo-1"
    assert normalize_image("../assets/a.webp?v=1", ROOT / "recipes/a.html") == "/assets/a.webp"
    assert not audit([("en", "a", "/assets/a.webp"), ("ar", "a", "/assets/a.webp")])
    assert audit([("en", "a", "/assets/a.webp"), ("fr", "b", "/assets/a.webp")])
    assert audit([("en", "a", "/assets/a.webp"), ("ar", "a", "/assets/b.webp")])
    parser = FirstMainImage()
    parser.feed('<header><img src="logo.svg"></header><main><figure><img src="/hero.webp"></figure><h1>Recipe title</h1></main>')
    assert parser.image == "/hero.webp" and parser.heading == "Recipe title"
    assert duplicate_slug_groups({"same": ["recipe-a", "recipe-b"], "unique": ["recipe-c"]}) == [["recipe-a", "recipe-b"]]
    print("Recipe image uniqueness validator self-test passed.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--check-derivatives", action="store_true", help="audit canonical and responsive image bytes only, without modifying page HTML")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0

    if args.check_derivatives:
        errors = audit_image_asset_hashes()
        source_count = sum(
            1 for path in IMAGE_ROOT.glob("*.webp")
            if not re.search(r"-\d{3,4}$", path.stem)
        )
        if errors:
            print(f"Recipe image asset audit FAILED: {len(errors)} issue(s) across {source_count} canonical source photos.")
            for error in errors[:100]:
                print("ERROR: " + error)
            return 1
        print(
            f"Recipe image asset audit passed: {source_count} canonical source photos and "
            f"{source_count * 6} unique responsive WebP/AVIF variants."
        )
        return 0

    pages = [
        page for page in sorted(ROOT.rglob("*.html"))
        if recipe_route(page) is not None
        and not any(part in {".git", "hugo-site", "node_modules"} for part in page.parts)
    ]
    changed = synchronize_images(pages)
    if changed:
        print(f"Synchronized hero images on {changed} recipe locale route(s).")

    routes = []
    for page in pages:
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
