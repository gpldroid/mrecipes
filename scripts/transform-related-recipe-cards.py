#!/usr/bin/env python3
"""Convert inline related-recipe link lists into shared-image recipe cards.

The same canonical recipe photo is reused for a recipe's English and four translated
routes, while each related card keeps its page-localized title and destination URL.
"""
from __future__ import annotations

import argparse
import html
import json
import posixpath
import re
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
IMAGE_ROOT = ROOT / "assets" / "images" / "recipes"
SECTION_RE = re.compile(
    r"""(<section\b(?=[^>]*\bclass\s*=\s*["'][^"']*\brelated-recipes\b[^"']*["'])[^>]*>)(.*?)(</section\s*>)""",
    re.I | re.S,
)
UL_RE = re.compile(r"<ul\b[^>]*>.*?</ul\s*>", re.I | re.S)
LI_RE = re.compile(r"<li\b[^>]*>(.*?)</li\s*>", re.I | re.S)
A_RE = re.compile(r"<a\b([^>]*)>(.*?)</a\s*>", re.I | re.S)
HREF_RE = re.compile(r"""\bhref\s*=\s*(["'])(.*?)\1""", re.I | re.S)
TAG_RE = re.compile(r"<[^>]+>")


def recipe_slug(href: str) -> str | None:
    parsed = urlsplit(html.unescape(href.strip()))
    if parsed.scheme and parsed.scheme.lower() not in {"http", "https"}:
        return None
    if parsed.netloc and parsed.netloc.lower() not in {"mrecipes.online", "www.mrecipes.online"}:
        return None
    if not parsed.path.lower().endswith(".html"):
        return None
    normalized_path = posixpath.normpath("/" + unquote(parsed.path).lstrip("/"))
    parts = [part for part in normalized_path.split("/") if part]
    if len(parts) == 2 and parts[0] == "recipes":
        return Path(parts[-1]).stem
    if len(parts) == 3 and parts[0] in {"ar", "fr", "es", "ru"} and parts[1] == "article":
        return Path(parts[-1]).stem
    return None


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


class RecipeMetadata(HTMLParser):
    """Read the localized visible description and Recipe category from a page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.description = ""
        self.category = ""
        self._in_jsonld = False
        self._jsonld = ""

    def handle_starttag(self, tag: str, attrs) -> None:
        values = {key.lower(): (value or "") for key, value in attrs}
        if tag.lower() == "meta" and values.get("name", "").lower() == "description":
            self.description = values.get("content", "").strip()
        if tag.lower() == "script" and values.get("type", "").lower() == "application/ld+json":
            self._in_jsonld = True
            self._jsonld = ""

    def handle_data(self, data: str) -> None:
        if self._in_jsonld:
            self._jsonld += data

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "script" and self._in_jsonld:
            try:
                payload = json.loads(self._jsonld)
                candidates = payload if isinstance(payload, list) else [payload]
                for item in candidates:
                    if not isinstance(item, dict):
                        continue
                    if item.get("@type") == "Recipe":
                        category = item.get("recipeCategory", "")
                        if isinstance(category, list):
                            category = ", ".join(str(value) for value in category if value)
                        self.category = str(category).strip()
                        break
            except (json.JSONDecodeError, TypeError):
                pass
            self._in_jsonld = False


def resolve_metadata(slug: str, href: str, root: Path) -> dict[str, str] | None:
    href_path = unquote(urlsplit(html.unescape(href)).path)
    candidates = [root / href_path.lstrip("/"), root / "recipes" / f"{slug}.html"]
    for page in candidates:
        if not page.is_file():
            continue
        parser = RecipeMetadata()
        parser.feed(page.read_text(encoding="utf-8"))
        if parser.description and parser.category:
            return {"description": parser.description, "category": parser.category}
    return None


def resolve_image(slug: str, href: str, image_root: Path, root: Path) -> str | None:
    local_image = image_root / f"{slug}.webp"
    if local_image.is_file():
        return f"/assets/images/recipes/{slug}.webp"

    href_path = unquote(urlsplit(html.unescape(href)).path)
    candidates = [root / "recipes" / f"{slug}.html"]
    if href_path:
        candidates.append(root / href_path.lstrip("/"))
    for page in candidates:
        if not page.is_file():
            continue
        parser = FirstMainImage()
        parser.feed(page.read_text(encoding="utf-8"))
        src = parser.image
        if not src:
            continue
        parsed = urlsplit(src)
        if parsed.scheme or parsed.netloc:
            return src
        if parsed.path.startswith("/"):
            return parsed.path + (f"?{parsed.query}" if parsed.query else "") + (f"#{parsed.fragment}" if parsed.fragment else "")
        resolved = (page.parent / parsed.path).resolve()
        try:
            relative = resolved.relative_to(root.resolve()).as_posix()
        except ValueError:
            continue
        return "/" + relative + (f"?{parsed.query}" if parsed.query else "") + (f"#{parsed.fragment}" if parsed.fragment else "")
    return None


def extract_items(ul: str, image_root: Path, root: Path) -> list[dict[str, str]] | None:
    items: list[dict[str, str]] = []
    for li in LI_RE.finditer(ul):
        anchor = A_RE.search(li.group(1))
        if not anchor:
            return None
        href_match = HREF_RE.search(anchor.group(1))
        if not href_match:
            return None
        href = html.unescape(href_match.group(2).strip())
        title = html.unescape(TAG_RE.sub("", anchor.group(2))).strip()
        slug = recipe_slug(href)
        image = resolve_image(slug, href, image_root, root) if slug and title else None
        metadata = resolve_metadata(slug, href, root) if slug and title else None
        if not image or not metadata:
            return None
        items.append({"href": href, "title": title, "image": image, **metadata})
    return items or None


def render_cards(items: list[dict[str, str]]) -> str:
    cards = []
    for item in items:
        href = html.escape(item["href"], quote=True)
        title = html.escape(item["title"], quote=True)
        image = html.escape(item["image"], quote=True)
        category = html.escape(item["category"])
        description = html.escape(item["description"])
        cards.append(
            '<article class="recipe-card related-recipe-card" role="listitem">'
            f'<a class="recipe-image" href="{href}" aria-label="{title}">'
            f'<img src="{image}" alt="{title}" width="1200" height="900" '
            'loading="lazy" decoding="async"></a>'
            '<div class="recipe-content">'
            f'<p class="recipe-meta"><span>{category}</span></p>'
            f'<h3><a href="{href}">{title}</a></h3>'
            f'<p>{description}</p>'
            '</div></article>'
        )
    return '<div class="related-recipes-grid" role="list">' + "".join(cards) + "</div>"


def transform_html(raw: str, image_root: Path = IMAGE_ROOT, root: Path = ROOT) -> tuple[str, int, int, int]:
    sections_changed = 0
    cards_created = 0
    sections_skipped = 0

    def replace_section(match: re.Match[str]) -> str:
        nonlocal sections_changed, cards_created, sections_skipped
        opening, inner, closing = match.groups()
        if "related-recipes-grid" in inner:
            return match.group(0)
        ul_match = UL_RE.search(inner)
        if not ul_match:
            return match.group(0)
        items = extract_items(ul_match.group(0), image_root, root)
        if not items:
            sections_skipped += 1
            return match.group(0)
        cards = render_cards(items)
        sections_changed += 1
        cards_created += len(items)
        return opening + inner[:ul_match.start()] + cards + inner[ul_match.end():] + closing

    updated = SECTION_RE.sub(replace_section, raw)
    return updated, sections_changed, cards_created, sections_skipped


def self_test() -> None:
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as temp:
        image_root = Path(temp)
        (image_root / "moist-banana-bread.webp").write_bytes(b"image")
        (image_root.parent / "recipes").mkdir(parents=True)
        (image_root.parent / "recipes" / "moist-banana-bread.html").write_text(
            '<head><meta name="description" content="A soft banana loaf with ripe fruit and warm spice.">'
            '<script type="application/ld+json">{"@type":"Recipe","recipeCategory":"Baking"}</script></head>',
            encoding="utf-8",
        )
        sample = (
            '<section class="related-recipes" aria-labelledby="related-title">'
            '<h2 id="related-title">More recipes</h2><p>Try these next.</p>'
            '<ul><li><a href="/recipes/moist-banana-bread.html">Moist Banana Bread</a></li></ul>'
            '</section>'
        )
        updated, sections, cards, skipped = transform_html(sample, image_root)
        assert sections == 1 and cards == 1 and skipped == 0
        assert 'class="related-recipes-grid"' in updated
        assert 'src="/assets/images/recipes/moist-banana-bread.webp"' in updated
        assert 'Moist Banana Bread' in updated and "<ul>" not in updated
        assert '<p class="recipe-meta"><span>Baking</span></p>' in updated
        assert '<p>A soft banana loaf with ripe fruit and warm spice.</p>' in updated
        again, sections_again, cards_again, skipped_again = transform_html(updated, image_root)
        assert again == updated and sections_again == cards_again == skipped_again == 0

    with TemporaryDirectory() as temp:
        site_root = Path(temp) / "site"
        image_root = site_root / "assets" / "images" / "recipes"
        image_root.mkdir(parents=True)
        target = site_root / "recipes" / "chocolate-chip-cookies.html"
        target.parent.mkdir(parents=True)
        target.write_text(
            '<head><meta name="description" content="Chewy cookies filled with chocolate chips.">'
            '<script type="application/ld+json">{"@type":"Recipe","recipeCategory":"Dessert"}</script></head>'
            '<main><figure><img src="https://images.example.test/chocolate-chip-cookies.webp" alt=""></figure></main>',
            encoding="utf-8",
        )
        sample = (
            '<section class="related-recipes"><h2>More recipes</h2>'
            '<ul><li><a href="/recipes/chocolate-chip-cookies.html">Chocolate Chip Cookies</a></li></ul>'
            '</section>'
        )
        updated, sections, cards, skipped = transform_html(sample, image_root, site_root)
        assert sections == 1 and cards == 1 and skipped == 0
        assert 'src="https://images.example.test/chocolate-chip-cookies.webp"' in updated
        assert '<p class="recipe-meta"><span>Dessert</span></p>' in updated
        assert '<p>Chewy cookies filled with chocolate chips.</p>' in updated
    print("Related recipe card transformer self-test passed.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0

    pages = [
        page for page in sorted(ROOT.rglob("*.html"))
        if page.is_file()
        and not any(part in {".git", "hugo-site", "node_modules", "public", "dist", "vendor"} for part in page.parts)
    ]
    changed_pages = 0
    changed_sections = 0
    cards_created = 0
    skipped_sections = 0
    for page in pages:
        raw = page.read_text(encoding="utf-8")
        updated, sections, cards, skipped = transform_html(raw)
        if updated != raw:
            page.write_text(updated, encoding="utf-8")
            changed_pages += 1
        changed_sections += sections
        cards_created += cards
        skipped_sections += skipped

    print(
        f"Related recipe cards: transformed {changed_sections} section(s) across {changed_pages} page(s), "
        f"created {cards_created} card(s), skipped {skipped_sections} section(s) with unresolved recipe images."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
