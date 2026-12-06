#!/usr/bin/env python3
"""Classify localized recipe routes by actual translated content, not locale prefix."""
from __future__ import annotations

import argparse
import json
import re
from difflib import SequenceMatcher
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
import xml.etree.ElementTree as ET

LOCALES = {"ar", "fr", "es", "ru"}
DUPLICATE_SIMILARITY = 0.90
MIN_RECIPE_TEXT = 500
MIN_RECIPE_HEADINGS = 2
MIN_SCHEMA_TEXT = 250


class MainContent(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.main_depth = 0
        self.ignored_depth = 0
        self.h2_count = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        if tag == "main":
            self.main_depth += 1
            return
        if not self.main_depth:
            return
        if tag in {"script", "style", "noscript"}:
            self.ignored_depth += 1
        elif not self.ignored_depth and tag == "h2":
            self.h2_count += 1

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if not self.main_depth:
            return
        if tag in {"script", "style", "noscript"} and self.ignored_depth:
            self.ignored_depth -= 1
        elif tag == "main":
            self.main_depth -= 1

    def handle_data(self, data: str) -> None:
        if self.main_depth and not self.ignored_depth:
            self.parts.append(data)

    @property
    def text(self) -> str:
        return " ".join(" ".join(self.parts).split())


def normalized_text(value: str) -> str:
    value = unescape(value).casefold()
    return " ".join(re.sub(r"[^\w]+", " ", value, flags=re.UNICODE).split())


def content_profile(path: Path) -> tuple[str, int, bool]:
    if not path.is_file():
        return "", 0, False
    raw = path.read_text(encoding="utf-8")
    parser = MainContent()
    parser.feed(raw)
    parser.close()
    text = normalized_text(parser.text)
    has_recipe_schema = bool(re.search(
        r"""<script\b[^>]*type=["']application/ld\+json["'][^>]*>.*?["']@type["']\s*:\s*["']Recipe["']""",
        raw,
        re.I | re.S,
    ))
    return text, parser.h2_count, has_recipe_schema


def locale_recipe_status(page: Path, root: Path) -> str:
    """Return translated, duplicate, stub, or not-localized for a recipe route."""
    try:
        relative = page.resolve().relative_to(root.resolve())
    except (OSError, ValueError):
        return "not-localized"
    parts = relative.parts
    if len(parts) != 3 or parts[0] not in LOCALES or parts[1] != "article" or not parts[2].endswith(".html"):
        return "not-localized"

    slug = parts[2]
    localized_text, h2_count, has_recipe_schema = content_profile(page)
    complete = (has_recipe_schema and (h2_count >= 1 or len(localized_text) >= MIN_SCHEMA_TEXT)) or (len(localized_text) >= MIN_RECIPE_TEXT and h2_count >= MIN_RECIPE_HEADINGS)
    if not complete:
        return "stub"

    english_text, _, _ = content_profile(root / "recipes" / slug)
    if english_text:
        if localized_text == english_text:
            return "duplicate"
        matcher = SequenceMatcher(None, localized_text, english_text, autojunk=True)
        if matcher.quick_ratio() >= DUPLICATE_SIMILARITY and matcher.ratio() >= DUPLICATE_SIMILARITY:
            return "duplicate"
    return "translated"


def compute_locale_status_map(root: Path) -> dict[str, str]:
    """Classify content and hold new translations out of indexing until editorial approval."""
    indexed_paths: set[str] = set()
    sitemap = root / "sitemap.xml"
    if sitemap.is_file():
        try:
            tree = ET.parse(sitemap)
            indexed_paths = {
                urlparse(node.text.strip()).path
                for node in tree.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")
                if node.text and node.text.strip()
            }
        except (OSError, ET.ParseError):
            indexed_paths = set()

    approval_file = root / "migration" / "translation-review-approvals.json"
    approved_paths: set[str] = set()
    if approval_file.is_file():
        try:
            payload = json.loads(approval_file.read_text(encoding="utf-8"))
            approved_paths = set(payload.get("approved_paths", []))
        except (OSError, ValueError, TypeError):
            approved_paths = set()

    statuses: dict[str, str] = {}
    for locale in sorted(LOCALES):
        article_dir = root / locale / "article"
        if not article_dir.is_dir():
            continue
        for page in sorted(article_dir.glob("*.html")):
            public_path = "/" + page.relative_to(root).as_posix()
            status = locale_recipe_status(page, root)
            if status == "translated" and public_path not in indexed_paths and public_path not in approved_paths:
                status = "pending"
            statuses[public_path] = status
    return statuses


def load_locale_status_map(root: Path) -> dict[str, str]:
    status_file = root / ".seo-locale-status.json"
    if status_file.is_file():
        try:
            payload = json.loads(status_file.read_text(encoding="utf-8"))
            if isinstance(payload, dict) and all(value in {"translated", "duplicate", "stub", "pending"} for value in payload.values()):
                return {str(key): str(value) for key, value in payload.items()}
        except (OSError, ValueError, TypeError):
            pass
    return compute_locale_status_map(root)


def status_for_path(path: str, root: Path, statuses: dict[str, str] | None = None) -> str:
    public_path = "/" + path.lstrip("/")
    if statuses is not None and public_path in statuses:
        return statuses[public_path]
    return locale_recipe_status(root / public_path.lstrip("/"), root)


def is_untranslated_duplicate(page: Path, root: Path, statuses: dict[str, str] | None = None) -> bool:
    """True for incomplete localized stubs or locale pages substantially copied from EN."""
    public_path = "/" + page.resolve().relative_to(root.resolve()).as_posix()
    status = statuses.get(public_path) if statuses is not None else None
    return (status or locale_recipe_status(page, root)) in {"stub", "duplicate"}


def is_english_duplicate(page: Path, root: Path, statuses: dict[str, str] | None = None) -> bool:
    """True only when the localized page is complete but substantially English-identical."""
    public_path = "/" + page.resolve().relative_to(root.resolve()).as_posix()
    status = statuses.get(public_path) if statuses is not None else None
    return (status or locale_recipe_status(page, root)) == "duplicate"

def self_test() -> None:
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "recipes").mkdir()
        for locale in ("ar", "fr", "es", "ru"):
            (root / locale / "article").mkdir(parents=True)

        english_text = " ".join(["A complete English recipe with ingredients, preparation, cooking instructions and serving tips."] * 12)
        english = f'<main><h1>Recipe</h1><h2>Ingredients</h2><h2>Method</h2><p>{english_text}</p></main><script type="application/ld+json">{{"@type":"Recipe"}}</script>'
        (root / "recipes" / "blueberry-muffins.html").write_text(english, encoding="utf-8")
        (root / "fr" / "article" / "blueberry-muffins.html").write_text(english, encoding="utf-8")
        assert is_untranslated_duplicate(root / "fr" / "article" / "blueberry-muffins.html", root)
        assert is_english_duplicate(root / "fr" / "article" / "blueberry-muffins.html", root)
        (root / "ar" / "article" / "blueberry-muffins.html").write_text(english, encoding="utf-8")
        assert is_untranslated_duplicate(root / "ar" / "article" / "blueberry-muffins.html", root)

        french_text = " ".join(["Une recette française complète avec ingrédients, préparation, cuisson et conseils de service."] * 12)
        french = f'<main><h1>Recette</h1><h2>Ingrédients</h2><h2>Préparation</h2><p>{french_text}</p></main><script type="application/ld+json">{{"@type":"Recipe"}}</script>'
        (root / "fr" / "article" / "translated.html").write_text(french, encoding="utf-8")
        (root / "recipes" / "translated.html").write_text(english, encoding="utf-8")
        assert not is_untranslated_duplicate(root / "fr" / "article" / "translated.html", root)
        assert not is_english_duplicate(root / "fr" / "article" / "translated.html", root)

        (root / "sitemap.xml").write_text(
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            '<url><loc>https://mrecipes.online/recipes/translated.html</loc></url></urlset>',
            encoding="utf-8",
        )
        statuses = compute_locale_status_map(root)
        assert statuses["/fr/article/translated.html"] == "pending"
        approvals = root / "migration" / "translation-review-approvals.json"
        approvals.parent.mkdir(parents=True, exist_ok=True)
        approvals.write_text(json.dumps({"approved_paths": ["/fr/article/translated.html"]}), encoding="utf-8")
        statuses = compute_locale_status_map(root)
        assert statuses["/fr/article/translated.html"] == "translated"

        stub = '<main><h1>وصفة عربية</h1><p>اكتشف الوصفة بالعربية مع المقادير والخطوات والنصائح.</p></main>'
        (root / "ar" / "article" / "stub.html").write_text(stub, encoding="utf-8")
        assert is_untranslated_duplicate(root / "ar" / "article" / "stub.html", root)

    print("Locale-aware SEO policy self-test passed: translated pages index; stubs and English duplicates are excluded.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    print("Use this module through the Hugo SEO builder and metadata validators.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
