#!/usr/bin/env python3
"""Expanded structural canaries for FAQ markup and non-standard recipe data sources."""
from __future__ import annotations

import ast
import json
import re
import unicodedata
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ROUTE_MAP = ROOT / "migration/phase-2-route-map.json"
AR_JS = ROOT / "hugo-site/static/assets/js/ar-recipes.js"
LOCALES = ("en", "ar", "fr", "es", "ru")
FAQ_SLUG = "avocado-toast"
FAQ_HEADINGS = {
    "en": ("Ingredients", "Instructions", "Frequently asked questions"),
    "ar": ("المكونات", "طريقة التحضير", "الأسئلة الشائعة"),
    "fr": ("Ingrédients", "Préparation", "Questions fréquentes"),
    "es": ("Ingredientes", "Preparación", "Preguntas frecuentes"),
    "ru": ("Ингредиенты", "Приготовление", "Частые вопросы"),
}


def norm(value: str) -> str:
    value = unicodedata.normalize("NFKC", value)
    return " ".join(value.casefold().split())


def key_norm(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    return re.sub(r"[\s_:-]+", "", value).casefold()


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


class ContentParser(HTMLParser):
    INGREDIENTS = {"ingredients", "ingredient", "المكونات", "المقادير", "ingrédients", "ingredientes", "ингредиенты"}
    INSTRUCTIONS = {"instructions", "instruction", "طريقة التحضير", "التعليمات", "préparation", "preparación", "приготовление"}
    FAQ = {"frequently asked questions", "الأسئلة الشائعة", "questions fréquentes", "preguntas frecuentes", "частые вопросы"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.locale = ""
        self.direction = ""
        self.canonical = ""
        self.og_image = ""
        self.in_json = False
        self.json_parts: list[str] = []
        self.json_docs: list[Any] = []
        self.root_tag: str | None = None
        self.root_depth = 0
        self.heading: list[str] | None = None
        self.headings: list[str] = []
        self.section: str | None = None
        self.list_kind: str | None = None
        self.item: list[str] | None = None
        self.ingredients: list[str] = []
        self.instructions: list[str] = []
        self.faq_found = False
        self.images: list[str] = []
        self.complex: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "html":
            self.locale, self.direction = a.get("lang", ""), a.get("dir", "")
        if tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonical = a.get("href") or ""
        if tag == "meta":
            if (a.get("property") or "").lower() == "og:image":
                self.og_image = a.get("content") or ""
        if tag == "script" and (a.get("type") or "").lower() == "application/ld+json":
            self.in_json = True
            self.json_parts = []
        if self.root_tag is None and tag in {"article", "div"} and "content-page" in (a.get("class") or "").split():
            self.root_tag, self.root_depth = tag, 1
            return
        if self.root_tag:
            if tag == self.root_tag:
                self.root_depth += 1
            if tag in {"iframe", "video", "audio", "form", "canvas", "svg", "object", "embed"}:
                self.complex.append(tag)
            if tag in {"h2", "h3"}:
                self.heading = []
            elif tag == "img":
                self.images.append(a.get("src") or "")
            elif tag in {"ul", "ol"} and self.section in {"ingredients", "instructions"}:
                self.list_kind = self.section
            elif tag == "li" and self.list_kind:
                self.item = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self.in_json:
            self.in_json = False
            raw = "".join(self.json_parts).strip()
            if raw:
                try:
                    self.json_docs.append(json.loads(raw))
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Invalid JSON-LD: {exc}") from exc
        if self.root_tag:
            if tag in {"h2", "h3"} and self.heading is not None:
                heading = " ".join("".join(self.heading).split())
                self.headings.append(heading)
                key = norm(heading)
                if key in {norm(x) for x in self.INGREDIENTS}:
                    self.section = "ingredients"
                elif key in {norm(x) for x in self.INSTRUCTIONS}:
                    self.section = "instructions"
                else:
                    self.section = None
                if key in {norm(x) for x in self.FAQ}:
                    self.faq_found = True
                self.heading = None
            elif tag == "li" and self.item is not None:
                value = " ".join("".join(self.item).split())
                if value and self.list_kind == "ingredients":
                    self.ingredients.append(value)
                elif value and self.list_kind == "instructions":
                    self.instructions.append(value)
                self.item = None
            elif tag in {"ul", "ol"}:
                self.list_kind = None
            if tag == self.root_tag:
                self.root_depth -= 1
                if self.root_depth == 0:
                    self.root_tag = None

    def handle_data(self, data: str) -> None:
        if self.in_json:
            self.json_parts.append(data)
        if self.heading is not None:
            self.heading.append(data)
        if self.item is not None:
            self.item.append(data)


def recipe_data(parser: ContentParser) -> tuple[dict[str, Any] | None, list[str]]:
    recipe = next((r for doc in parser.json_docs if (r := find_recipe(doc))), None)
    aliases: list[str] = []
    if recipe:
        recipe = dict(recipe)
        for key, value in list(recipe.items()):
            normalized = key_norm(key)
            if normalized in {"recipetريقةالتحضير", "recipeطريقةالتحضير", "recipeالتعليمات"} and not recipe.get("recipeInstructions"):
                recipe["recipeInstructions"] = value
                aliases.append(key)
            elif normalized in {"recipeالمكونات", "recipeالمقادير"} and not recipe.get("recipeIngredient"):
                recipe["recipeIngredient"] = value
                aliases.append(key)
    return recipe, aliases


def normalize_steps(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    output = []
    for item in value:
        if isinstance(item, str):
            text = item
        elif isinstance(item, dict):
            text = item.get("text") or item.get("name") or ""
        else:
            text = ""
        if text:
            output.append(" ".join(str(text).split()))
    return output


def validate_faq_canary(routes: dict[tuple[str, str], dict[str, Any]], locale: str) -> dict[str, Any]:
    route = routes.get((locale, FAQ_SLUG))
    if not route:
        raise ValueError(f"Missing route for {locale}/{FAQ_SLUG}")
    raw = (ROOT / route["sourcePath"]).read_text(encoding="utf-8")
    parser = ContentParser()
    parser.feed(raw)
    recipe, aliases = recipe_data(parser)
    if not recipe:
        raise ValueError(f"{locale}: FAQ canary has no Recipe JSON-LD")
    if parser.locale != locale:
        raise ValueError(f"{locale}: html lang mismatch: {parser.locale}")
    if locale == "ar" and parser.direction != "rtl":
        raise ValueError(f"{locale}: Arabic page must declare RTL direction: {parser.direction}")
    if locale != "ar" and parser.direction not in {"", "ltr"}:
        raise ValueError(f"{locale}: unexpected non-Arabic direction: {parser.direction}")
    if not parser.canonical or route["publicPath"] not in parser.canonical:
        raise ValueError(f"{locale}: canonical path mismatch")
    expected = FAQ_HEADINGS[locale]
    if any(not any(norm(x) == norm(h) for x in parser.headings) for h in expected):
        raise ValueError(f"{locale}: expected FAQ/recipe headings missing: {parser.headings}")
    if not parser.faq_found:
        raise ValueError(f"{locale}: FAQ section not detected")
    ingredients = normalize_steps(recipe.get("recipeIngredient"))
    instructions = normalize_steps(recipe.get("recipeInstructions"))
    if parser.ingredients != ingredients:
        raise ValueError(f"{locale}: ingredient list differs (visible {len(parser.ingredients)} / schema {len(ingredients)})")
    if parser.instructions != instructions:
        raise ValueError(f"{locale}: instruction list differs (visible {len(parser.instructions)} / schema {len(instructions)})")
    if parser.complex:
        raise ValueError(f"{locale}: unsupported interactive content: {parser.complex}")
    if not parser.og_image or not parser.images:
        raise ValueError(f"{locale}: image or social image missing")
    return {
        "locale": locale, "sourcePath": route["sourcePath"], "publicPath": route["publicPath"],
        "title": recipe.get("name", ""), "faqDetected": parser.faq_found,
        "ingredientCount": len(ingredients), "instructionCount": len(instructions),
        "headings": len(parser.headings), "images": len(parser.images), "schemaAliases": aliases,
        "status": "pass",
    }


def parse_ar_fallbacks() -> dict[str, dict[str, Any]]:
    if not AR_JS.is_file():
        raise ValueError(f"Arabic fallback source missing: {AR_JS}")
    source = AR_JS.read_text(encoding="utf-8")
    match = re.search(r"const\s+R\s*=\s*\[(.*?)\n\];\s*const\s+recipes", source, re.S)
    if not match:
        raise ValueError("Could not locate Arabic recipe fallback array")
    records = {}
    for line in match.group(1).splitlines():
        line = line.strip().rstrip(",")
        if not line:
            continue
        row = ast.literal_eval(line)
        if not isinstance(row, list) or len(row) != 6:
            raise ValueError("Unexpected Arabic fallback row shape")
        slug, title, category, description, ingredients, instructions = row
        records[slug] = {"title": title, "ingredients": ingredients, "instructions": instructions}
    return records


def main() -> int:
    route_map = json.loads(ROUTE_MAP.read_text(encoding="utf-8"))
    routes = {
        (route.get("locale") or "en", Path(route.get("sourcePath", "")).stem): route
        for route in route_map.get("routes", []) if route.get("contentType") == "recipe-detail"
    }
    faq_results = [validate_faq_canary(routes, locale) for locale in LOCALES]
    alternate_route = routes.get(("ar", "beef-vegetable-stir-fry"))
    if not alternate_route:
        raise ValueError("Arabic alternate-schema canary route missing")
    alternate_raw = (ROOT / alternate_route["sourcePath"]).read_text(encoding="utf-8")
    alternate_parser = ContentParser()
    alternate_parser.feed(alternate_raw)
    alternate_recipe, aliases = recipe_data(alternate_parser)
    if not alternate_recipe or "recipeInstructions" not in alternate_recipe or not aliases:
        raise ValueError("Arabic alternate-schema canary did not normalize the localized instruction property")
    if len(normalize_steps(alternate_recipe.get("recipeIngredient"))) != len(alternate_parser.ingredients):
        raise ValueError("Arabic alternate-schema ingredient count mismatch")
    if len(normalize_steps(alternate_recipe.get("recipeInstructions"))) != len(alternate_parser.instructions):
        raise ValueError("Arabic alternate-schema instruction count mismatch")
    fallbacks = parse_ar_fallbacks()
    fallback = fallbacks.get("blueberry-muffins")
    if not fallback or not fallback["ingredients"] or not fallback["instructions"]:
        raise ValueError("Arabic JS fallback canary is missing ingredients/instructions")
    print(json.dumps({
        "faqCanary": FAQ_SLUG, "faqLocaleCount": len(faq_results), "faqResults": faq_results,
        "alternateSchemaCanary": {
            "locale": "ar", "sourcePath": alternate_route["sourcePath"],
            "normalizedAliases": aliases, "ingredientCount": len(alternate_parser.ingredients),
            "instructionCount": len(alternate_parser.instructions), "status": "pass",
        },
        "arabicJsFallbackCanary": {
            "slug": "blueberry-muffins", "ingredientCount": len(fallback["ingredients"]),
            "instructionCount": len(fallback["instructions"]), "status": "pass",
        },
    }, ensure_ascii=False, indent=2))
    print("Expanded FAQ, alternate Schema.org, and Arabic JS fallback canaries passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
