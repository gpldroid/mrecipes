#!/usr/bin/env python3
"""Read-only five-locale recipe canary preflight.

Checks that the visible ingredient and instruction lists match Recipe JSON-LD
before any recipe editorial body is converted to Markdown or Hugo components.
"""
from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ROUTE_MAP = ROOT / "migration" / "phase-2-route-map.json"
LOCALES = ("en", "ar", "fr", "es", "ru")
SLUG = "apple-cinnamon-crumble-bars"
EXPECTED_HEADINGS = {
    "en": ("Ingredients", "Step-by-step instructions"),
    "ar": ("المكونات", "طريقة التحضير"),
    "fr": ("Ingrédients", "Instructions étape par étape"),
    "es": ("Ingredientes", "Instrucciones paso a paso"),
    "ru": ("Ингредиенты", "Пошаговое приготовление"),
}
COMPLEX_TAGS = {"iframe", "video", "audio", "form", "canvas", "svg", "script", "style", "template", "object", "embed"}


def clean(value: str) -> str:
    return " ".join(unicodedata.normalize("NFC", value).split())


def find_recipe(value: Any) -> dict[str, Any] | None:
    if isinstance(value, list):
        for item in value:
            found = find_recipe(item)
            if found:
                return found
    elif isinstance(value, dict):
        types = value.get("@type", [])
        if isinstance(types, str):
            types = [types]
        if "Recipe" in types:
            return value
        if "@graph" in value:
            return find_recipe(value["@graph"])
    return None


class RecipeCanaryParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_article = False
        self.article_depth = 0
        self.in_jsonld = False
        self.jsonld_parts: list[str] = []
        self.jsonld_documents: list[Any] = []
        self.lang = ""
        self.direction = ""
        self.canonical = ""
        self.og_image = ""
        self.image_sources: list[str] = []
        self.headings: list[str] = []
        self.heading_parts: list[str] | None = None
        self.current_section: str | None = None
        self.list_kind: str | None = None
        self.in_item = False
        self.item_parts: list[str] = []
        self.ingredients: list[str] = []
        self.instructions: list[str] = []
        self.complex: Counter[str] = Counter()
        self.paragraph_count = 0
        self.link_count = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "html":
            self.lang, self.direction = a.get("lang", ""), a.get("dir", "")
        if tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonical = a.get("href") or ""
        if tag == "meta":
            if (a.get("property") or "").lower() == "og:image":
                self.og_image = a.get("content") or ""
        if tag == "script" and (a.get("type") or "").lower() == "application/ld+json":
            self.in_jsonld = True
            self.jsonld_parts = []
        if tag == "article" and "content-page" in (a.get("class") or "").split():
            self.in_article = True
            self.article_depth = 1
            return
        if self.in_article:
            if tag == "article":
                self.article_depth += 1
            if tag in COMPLEX_TAGS:
                self.complex[tag] += 1
            if tag == "h2":
                self.heading_parts = []
            elif tag == "p":
                self.paragraph_count += 1
            elif tag == "a":
                self.link_count += 1
            elif tag == "img":
                self.image_sources.append(a.get("src") or "")
            elif tag in {"ul", "ol"} and self.current_section in {"ingredients", "instructions"}:
                self.list_kind = self.current_section
            elif tag == "li" and self.list_kind:
                self.in_item = True
                self.item_parts = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self.in_jsonld:
            self.in_jsonld = False
            payload = "".join(self.jsonld_parts).strip()
            if payload:
                try:
                    self.jsonld_documents.append(json.loads(payload))
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Malformed JSON-LD: {exc}") from exc
        if self.in_article:
            if tag == "h2" and self.heading_parts is not None:
                heading = clean("".join(self.heading_parts))
                self.headings.append(heading)
                key = heading.casefold()
                expected = EXPECTED_HEADINGS.get(self.lang, ())
                if key == expected[0].casefold():
                    self.current_section = "ingredients"
                elif key == expected[1].casefold():
                    self.current_section = "instructions"
                else:
                    self.current_section = None
                self.heading_parts = None
            elif tag == "li" and self.in_item:
                value = clean("".join(self.item_parts))
                if value and self.list_kind == "ingredients":
                    self.ingredients.append(value)
                elif value and self.list_kind == "instructions":
                    self.instructions.append(value)
                self.in_item = False
            elif tag in {"ul", "ol"}:
                self.list_kind = None
            elif tag == "article":
                self.article_depth -= 1
                if self.article_depth == 0:
                    self.in_article = False

    def handle_data(self, data: str) -> None:
        if self.in_jsonld:
            self.jsonld_parts.append(data)
        if self.in_article and self.heading_parts is not None:
            self.heading_parts.append(data)
        if self.in_article and self.in_item:
            self.item_parts.append(data)


def validate_locale(route: dict[str, Any], locale: str) -> dict[str, Any]:
    source = ROOT / route["sourcePath"]
    if not source.is_file():
        raise ValueError(f"{locale}: source file missing: {route['sourcePath']}")
    raw = source.read_text(encoding="utf-8")
    parser = RecipeCanaryParser()
    parser.feed(raw)
    recipe = next((found for doc in parser.jsonld_documents if (found := find_recipe(doc))), None)
    if not recipe:
        raise ValueError(f"{locale}: Recipe JSON-LD not found")
    ingredients = [clean(item) for item in recipe.get("recipeIngredient", []) if isinstance(item, str)]
    instructions_raw = recipe.get("recipeInstructions", [])
    instructions = [
        clean(item if isinstance(item, str) else item.get("text") or item.get("name") or "")
        for item in instructions_raw
    ]
    instructions = [item for item in instructions if item]
    expected = EXPECTED_HEADINGS[locale]
    if parser.lang != locale:
        raise ValueError(f"{locale}: html lang is {parser.lang!r}")
    if (locale == "ar" and parser.direction != "rtl") or (locale != "ar" and parser.direction != "ltr"):
        raise ValueError(f"{locale}: incorrect text direction {parser.direction!r}")
    if not parser.canonical or route["publicPath"] not in parser.canonical:
        raise ValueError(f"{locale}: canonical URL does not preserve {route['publicPath']}")
    if not parser.og_image or not parser.image_sources:
        raise ValueError(f"{locale}: recipe image / social image missing")
    if len(parser.headings) < 5 or any(label not in parser.headings for label in expected):
        raise ValueError(f"{locale}: expected recipe section headings not found: {parser.headings}")
    if parser.complex:
        raise ValueError(f"{locale}: complex HTML needs a dedicated island/partial: {dict(parser.complex)}")
    if not ingredients or not instructions:
        raise ValueError(f"{locale}: structured recipe fields are incomplete")
    if parser.ingredients != ingredients:
        raise ValueError(
            f"{locale}: visible ingredient list differs from JSON-LD "
            f"(visible={len(parser.ingredients)}, schema={len(ingredients)})"
        )
    if parser.instructions != instructions:
        raise ValueError(
            f"{locale}: visible instruction list differs from JSON-LD "
            f"(visible={len(parser.instructions)}, schema={len(instructions)})"
        )
    return {
        "locale": locale,
        "sourcePath": route["sourcePath"],
        "publicPath": route["publicPath"],
        "title": recipe.get("name", ""),
        "ingredientCount": len(ingredients),
        "instructionCount": len(instructions),
        "editorialHeadingCount": len(parser.headings),
        "editorialParagraphCount": parser.paragraph_count,
        "editorialLinkCount": parser.link_count,
        "imageCount": len(parser.image_sources),
        "complexElements": dict(parser.complex),
        "canonical": parser.canonical,
        "direction": parser.direction,
        "status": "pass",
    }


def main() -> int:
    route_map = json.loads(ROUTE_MAP.read_text(encoding="utf-8"))
    recipes = {
        (route.get("locale") or "en", Path(route.get("sourcePath", "")).stem): route
        for route in route_map.get("routes", [])
        if route.get("contentType") == "recipe-detail"
    }
    results = []
    for locale in LOCALES:
        route = recipes.get((locale, SLUG))
        if not route:
            raise SystemExit(f"Missing route-map entry for {locale}/{SLUG}")
        try:
            results.append(validate_locale(route, locale))
        except Exception as exc:
            raise SystemExit(f"Recipe canary preflight failed: {exc}") from exc
    print(json.dumps({"canary": SLUG, "localeCount": len(results), "results": results}, ensure_ascii=False, indent=2))
    print("Five-language recipe canary preflight passed; no source files were modified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
