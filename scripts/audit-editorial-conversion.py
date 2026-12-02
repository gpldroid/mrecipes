#!/usr/bin/env python3
"""Audit editorial HTML structures before converting page bodies to native Hugo content.

This command is intentionally read-only: it inventories content structures and
conversion hazards without rewriting public pages or the preserved HTML source.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ROUTE_MAP = ROOT / "migration" / "phase-2-route-map.json"
DEFAULT_OUTPUT = ROOT / "hugo-site" / ".editorial-conversion-audit.json"
VERIFICATION_FILES = {"googledd5a51d8de510678.html"}
LOCALES = {"en", "ar", "fr", "es", "ru"}

RECIPE_HEADINGS = {
    "en": {"ingredients", "ingredient", "instructions", "instruction", "method", "directions", "tips", "frequently asked questions", "storage"},
    "ar": {"المكونات", "المقادير", "طريقة التحضير", "التعليمات", "نصائح", "الأسئلة الشائعة", "الحفظ"},
    "fr": {"ingrédients", "instructions", "préparation", "conseils", "questions fréquentes", "conservation"},
    "es": {"ingredientes", "instrucciones", "preparación", "consejos", "preguntas frecuentes", "conservación"},
    "ru": {"ингредиенты", "приготовление", "инструкция", "советы", "часто задаваемые вопросы", "хранение"},
}
COMPLEX_TAGS = {"iframe", "video", "audio", "form", "canvas", "svg", "script", "style", "template", "object", "embed"}
SEMANTIC_TAGS = {"h1", "h2", "h3", "h4", "p", "ul", "ol", "li", "a", "img", "figure", "figcaption", "blockquote", "hr", "br", "strong", "b", "em", "i", "code", "pre", "table", "thead", "tbody", "tr", "th", "td"}


class EditorialParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_main = False
        self.main_depth = 0
        self.tags: Counter[str] = Counter()
        self.complex: Counter[str] = Counter()
        self.headings: list[str] = []
        self.heading_parts: list[str] | None = None
        self.images = 0
        self.images_missing_alt = 0
        self.links = 0
        self.external_links = 0
        self.forms = 0
        self.embeds = 0
        self.custom_elements: Counter[str] = Counter()
        self.inline_style_count = 0
        self.data_attribute_count = 0
        self.tables = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "main":
            self.in_main = True
            self.main_depth += 1
        if not self.in_main:
            return
        self.tags[tag] += 1
        if tag in COMPLEX_TAGS:
            self.complex[tag] += 1
        if "-" in tag:
            self.custom_elements[tag] += 1
        if tag == "h2":
            self.heading_parts = []
        if tag == "img":
            self.images += 1
            if not (attrs_dict.get("alt") or "").strip():
                self.images_missing_alt += 1
        if tag == "a":
            self.links += 1
            href = attrs_dict.get("href") or ""
            if href.startswith(("http://", "https://", "//")):
                self.external_links += 1
        if tag == "form":
            self.forms += 1
        if tag in {"iframe", "video", "audio", "object", "embed"}:
            self.embeds += 1
        if tag == "table":
            self.tables += 1
        if attrs_dict.get("style"):
            self.inline_style_count += 1
        self.data_attribute_count += sum(1 for key, _ in attrs if key.startswith("data-"))

    def handle_endtag(self, tag: str) -> None:
        if self.in_main and tag == "h2" and self.heading_parts is not None:
            heading = " ".join("".join(self.heading_parts).split())
            if heading:
                self.headings.append(heading)
            self.heading_parts = None
        if tag == "main" and self.main_depth:
            self.main_depth -= 1
            if self.main_depth == 0:
                self.in_main = False

    def handle_data(self, data: str) -> None:
        if self.in_main and self.heading_parts is not None:
            self.heading_parts.append(data)


def locale_for(route: dict[str, Any]) -> str:
    locale = route.get("locale", "en")
    return locale if locale in LOCALES else "en"


def audit_page(route: dict[str, Any]) -> dict[str, Any]:
    relative = route["sourcePath"]
    path = ROOT / relative
    if not path.is_file():
        raise ValueError(f"Missing source HTML: {relative}")
    raw = path.read_text(encoding="utf-8")
    parser = EditorialParser()
    parser.feed(raw)
    locale = locale_for(route)
    normalized_headings = {heading.casefold().strip() for heading in parser.headings}
    known_recipe_sections = sorted(normalized_headings & RECIPE_HEADINGS[locale])
    unknown_tags = sorted(tag for tag in parser.tags if tag not in SEMANTIC_TAGS and tag not in {"main", "div", "section", "article", "header", "footer", "nav", "span", "time", "details", "summary"})
    complex_count = sum(parser.complex.values())
    # A page is only a low-risk conversion candidate when its main body has no
    # executable, embedded, form, canvas, or SVG behavior to preserve specially.
    low_risk = complex_count == 0 and not parser.custom_elements and parser.forms == 0
    return {
        "sourcePath": relative,
        "publicPath": route["publicPath"],
        "locale": locale,
        "contentType": route.get("contentType", ""),
        "sourceSha256": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
        "mainFound": parser.tags.get("main", 0) > 0,
        "tagCounts": dict(sorted(parser.tags.items())),
        "headings": parser.headings,
        "recognizedRecipeSections": known_recipe_sections,
        "imageCount": parser.images,
        "imagesMissingAlt": parser.images_missing_alt,
        "linkCount": parser.links,
        "externalLinkCount": parser.external_links,
        "tableCount": parser.tables,
        "complexElements": dict(sorted(parser.complex.items())),
        "embedCount": parser.embeds,
        "formCount": parser.forms,
        "customElements": dict(sorted(parser.custom_elements.items())),
        "inlineStyleCount": parser.inline_style_count,
        "dataAttributeCount": parser.data_attribute_count,
        "unclassifiedTags": unknown_tags,
        "lowRiskMarkdownCandidate": low_risk,
    }


def summarize(pages: list[dict[str, Any]]) -> dict[str, Any]:
    locales = Counter(page["locale"] for page in pages)
    types = Counter(page["contentType"] for page in pages)
    complex = Counter()
    for page in pages:
        complex.update(page["complexElements"])
    non_recipe_candidates = [
        page for page in pages
        if page["contentType"] != "recipe-detail" and page["lowRiskMarkdownCandidate"]
    ]
    non_recipe_candidate_tags: Counter[str] = Counter()
    for page in non_recipe_candidates:
        non_recipe_candidate_tags.update(page["tagCounts"])
    return {
        "pageCount": len(pages),
        "localeCounts": dict(sorted(locales.items())),
        "contentTypeCounts": dict(sorted(types.items())),
        "lowRiskMarkdownCandidates": sum(page["lowRiskMarkdownCandidate"] for page in pages),
        "pagesWithEmbeds": sum(page["embedCount"] > 0 for page in pages),
        "pagesWithForms": sum(page["formCount"] > 0 for page in pages),
        "pagesWithInlineStyles": sum(page["inlineStyleCount"] > 0 for page in pages),
        "imagesMissingAlt": sum(page["imagesMissingAlt"] for page in pages),
        "complexElementCounts": dict(sorted(complex.items())),
        "nonRecipeMarkdownCandidateCount": len(non_recipe_candidates),
        "nonRecipeMarkdownCandidateRoutes": [page["sourcePath"] for page in non_recipe_candidates],
        "nonRecipeCandidateTagCounts": dict(sorted(non_recipe_candidate_tags.items())),
    }


def self_test() -> None:
    parser = EditorialParser()
    parser.feed(
        '<main><h2>Ingredients</h2><ul><li>Flour</li></ul>'
        '<p><img src="/x.jpg" alt=""></p><iframe src="https://example.test"></iframe>'
        '<a href="https://example.test">Source</a></main>'
    )
    assert parser.headings == ["Ingredients"], parser.headings
    assert parser.images == 1 and parser.images_missing_alt == 1
    assert parser.embeds == 1 and parser.complex["iframe"] == 1
    assert parser.external_links == 1
    assert summarize([{
        "locale": "en", "contentType": "recipe-detail",
        "lowRiskMarkdownCandidate": False, "embedCount": 1, "formCount": 0,
        "inlineStyleCount": 0, "imagesMissingAlt": 1, "complexElements": {"iframe": 1},
    }])["complexElementCounts"] == {"iframe": 1}
    print("Editorial conversion audit self-test passed.")


def main() -> int:
    argument_parser = argparse.ArgumentParser()
    argument_parser.add_argument("--self-test", action="store_true")
    argument_parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = argument_parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    if not ROUTE_MAP.is_file():
        raise SystemExit(f"Route map not found: {ROUTE_MAP}")
    route_map = json.loads(ROUTE_MAP.read_text(encoding="utf-8"))
    routes = [
        route for route in route_map.get("routes", [])
        if not route.get("sourcePath", "").startswith(("hugo-site/", "."))
        and route.get("sourcePath") not in VERIFICATION_FILES
    ]
    pages = [audit_page(route) for route in routes]
    report = {
        "schemaVersion": 1,
        "mode": "read-only editorial structure audit; no source or generated page content rewritten",
        "summary": summarize(pages),
        "pages": pages,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    print(f"Editorial conversion audit written to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
