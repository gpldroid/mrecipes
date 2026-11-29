#!/usr/bin/env python3
"""Migrate the preserved MRecipes HTML snapshot into Hugo content.

The original HTML body is kept byte-for-byte. Recipe data is read first from
Schema.org JSON-LD and, for Arabic routes, supplemented from the existing
ar-recipes.js source data used by the live pages.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
CONTENT = ROOT / "generated-content"
REPORT = ROOT / ".migration-report.json"
VERIFICATION = {"googledd5a51d8de510678.html"}
LOCALES = {"en", "ar", "fr", "es", "ru"}
RECIPE_FIELDS = (
    "name", "description", "image", "author", "datePublished", "dateModified",
    "prepTime", "cookTime", "totalTime", "recipeYield", "recipeCategory",
    "recipeCuisine", "keywords", "recipeIngredient", "recipeInstructions",
    "nutrition", "aggregateRating", "video", "inLanguage",
)
ARABIC_IMAGE_OVERRIDES = {
    "avocado-toast": "assets/images/recipehub/avocado-toast.webp",
    "beef-vegetable-stir-fry": "assets/images/recipehub/beef-vegetable-stir-fry.webp",
    "chicken-curry-rice": "assets/images/recipehub/chicken-curry-rice.jpg",
}


class Metadata(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = ""
        self.title_parts = []
        self.description = ""
        self.canonical = ""
        self.og_image = ""
        self.in_title = False
        self.in_jsonld = False
        self.jsonld_parts = []
        self.jsonld_documents = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.lang = attrs.get("lang", "")
        elif tag == "title":
            self.in_title = True
        elif tag == "meta":
            name = (attrs.get("name") or "").lower()
            prop = (attrs.get("property") or "").lower()
            if name == "description":
                self.description = (attrs.get("content") or "").strip()
            elif prop == "og:image":
                self.og_image = (attrs.get("content") or "").strip()
        elif tag == "link" and "canonical" in (attrs.get("rel") or "").lower().split():
            self.canonical = (attrs.get("href") or "").strip()
        elif tag == "script" and (attrs.get("type") or "").lower() == "application/ld+json":
            self.in_jsonld = True
            self.jsonld_parts = []

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        elif tag == "script" and self.in_jsonld:
            self.in_jsonld = False
            payload = "".join(self.jsonld_parts).strip()
            if payload:
                try:
                    self.jsonld_documents.append(json.loads(payload))
                except json.JSONDecodeError:
                    self.jsonld_documents.append({"_parse_error": True})

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)
        if self.in_jsonld:
            self.jsonld_parts.append(data)


def find_recipe(value):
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


def recipe_payload(documents):
    for document in documents:
        found = find_recipe(document)
        if found:
            return {key: found[key] for key in RECIPE_FIELDS if key in found}
    return None


def load_arabic_recipe_data():
    """Read the exact data array consumed by the existing Arabic page renderer."""
    source = STATIC / "assets/js/ar-recipes.js"
    if not source.is_file():
        return {}
    js = source.read_text(encoding="utf-8")
    match = re.search(r"const\s+R\s*=\s*\[(.*?)\n\];\s*const\s+recipes", js, re.S)
    if not match:
        raise SystemExit("Could not locate the Arabic recipe data array in ar-recipes.js")
    records = {}
    for line in match.group(1).splitlines():
        line = line.strip().rstrip(",")
        if not line:
            continue
        try:
            row = ast.literal_eval(line)
        except (SyntaxError, ValueError) as exc:
            raise SystemExit(f"Could not parse an Arabic recipe data row: {exc}")
        if not isinstance(row, list) or len(row) != 6:
            raise SystemExit("Unexpected row shape in ar-recipes.js; refusing partial extraction")
        slug, title, category, description, ingredients, instructions = row
        if not slug or not title or not ingredients or not instructions:
            raise SystemExit(f"Incomplete Arabic recipe source row: {slug}")
        image_path = ARABIC_IMAGE_OVERRIDES.get(slug, f"assets/images/recipes/{slug}.webp")
        image = None
        if (STATIC / image_path).is_file():
            image = "https://mrecipes.online/" + image_path
        records[slug] = {
            "name": title,
            "description": description,
            "recipeCategory": category,
            "recipeIngredient": ingredients,
            "recipeInstructions": [
                {"@type": "HowToStep", "position": index + 1, "text": step}
                for index, step in enumerate(instructions)
            ],
            "author": {"@type": "Person", "name": "Imad Limrani"},
            "inLanguage": "ar",
            **({"image": [image]} if image else {}),
        }
    return records


def merge_missing(primary, fallback):
    merged = dict(primary or {})
    filled = []
    for key, value in fallback.items():
        if not merged.get(key):
            merged[key] = value
            filled.append(key)
    return merged or None, filled


def is_recipe_route(rel):
    if rel.startswith("recipes/"):
        return rel not in {"recipes/index.html", "recipes/recipe-template.html"}
    return any(rel.startswith(f"{language}/article/") for language in LOCALES - {"en"})


def yaml_quote(value):
    return json.dumps(value, ensure_ascii=False)


if not STATIC.is_dir():
    raise SystemExit("Missing preserved Hugo static snapshot.")
CONTENT.mkdir(parents=True, exist_ok=True)
REPORT.parent.mkdir(parents=True, exist_ok=True)
arabic_data = load_arabic_recipe_data()
pages, skipped, recipe_pages, recipe_warnings = [], [], [], []

for source in sorted(STATIC.rglob("*.html")):
    rel = source.relative_to(STATIC).as_posix()
    if source.name in VERIFICATION:
        skipped.append({"path": rel, "reason": "Google verification file remains byte-exact static content"})
        continue

    raw = source.read_text(encoding="utf-8")
    parser = Metadata()
    parser.feed(raw)
    title = " ".join("".join(parser.title_parts).split())
    locale = parser.lang or (rel.split("/", 1)[0] if "/" in rel else "en")
    if locale not in LOCALES:
        locale = "en"

    route = "/" + rel
    if rel == "index.html":
        route = "/"
    elif rel.endswith("/index.html"):
        route = "/" + rel[:-len("index.html")]

    is_recipe = is_recipe_route(rel)
    recipe = recipe_payload(parser.jsonld_documents) if is_recipe else None
    recipe_source = "schema-jsonld" if recipe is not None else None
    fallback_fields = []
    if is_recipe and locale == "ar":
        fallback = arabic_data.get(Path(rel).stem)
        if fallback:
            recipe, fallback_fields = merge_missing(recipe, fallback)
            recipe_source = (
                "schema-jsonld+ar-recipes.js" if recipe_source and fallback_fields
                else "schema-jsonld" if recipe_source
                else "ar-recipes.js"
            )

    if is_recipe:
        record = {
            "source": rel,
            "language": locale,
            "url": route,
            "recipe_source": recipe_source,
            "fallback_fields": fallback_fields,
        }
        if recipe is None:
            record["issue"] = "No usable Recipe data found in source HTML or Arabic recipe data"
            record["missing_required_fields"] = ["name", "recipeIngredient", "recipeInstructions"]
            recipe_warnings.append(record)
        else:
            ingredients = recipe.get("recipeIngredient", [])
            instructions = recipe.get("recipeInstructions", [])
            missing = [field for field in ("name", "recipeIngredient", "recipeInstructions") if not recipe.get(field)]
            record.update({
                "name": recipe.get("name", ""),
                "ingredient_count": len(ingredients) if isinstance(ingredients, list) else 0,
                "instruction_count": len(instructions) if isinstance(instructions, list) else 0,
                "missing_required_fields": missing,
            })
            if missing:
                record["issue"] = "Required Recipe fields missing"
                recipe_warnings.append(record)
        recipe_pages.append(record)

    target = CONTENT / (rel + ".md")
    target.parent.mkdir(parents=True, exist_ok=True)
    front_matter = (
        "---\n"
        f"title: {yaml_quote(title)}\n"
        f"description: {yaml_quote(parser.description)}\n"
        f"language: {yaml_quote(locale)}\n"
        f"url: {yaml_quote(route)}\n"
        f"canonical: {yaml_quote(parser.canonical)}\n"
        f"og_image: {yaml_quote(parser.og_image)}\n"
        f"recipe_source: {yaml_quote(recipe_source or '')}\n"
        f"recipe: {json.dumps(recipe, ensure_ascii=False) if recipe is not None else 'null'}\n"
        'layout: "raw-document"\n'
        'outputs: ["HTML"]\n'
        "build:\n"
        '  render: "always"\n'
        "---\n"
    )
    target.write_text(front_matter + raw, encoding="utf-8", newline="")
    pages.append({
        "source": rel,
        "content": target.relative_to(ROOT).as_posix(),
        "url": route,
        "language": locale,
        "title": title,
        "source_sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
        "has_recipe_data": recipe is not None,
    })
    # Remove only in the temporary CI checkout; the committed snapshot is untouched.
    source.unlink()

if len(pages) < 270:
    raise SystemExit(f"Expected at least 270 HTML pages; found {len(pages)}")
recipe_count = sum(1 for page in pages if page["has_recipe_data"])
recipe_route_count = sum(1 for page in pages if is_recipe_route(page["source"]))
schema_count = sum(1 for item in recipe_pages if item["recipe_source"] in {"schema-jsonld", "schema-jsonld+ar-recipes.js"})
fallback_count = sum(1 for item in recipe_pages if item["recipe_source"] in {"ar-recipes.js", "schema-jsonld+ar-recipes.js"})
if len(recipe_pages) != recipe_route_count:
    raise SystemExit(f"Recipe audit inventory mismatch: {len(recipe_pages)} records for {recipe_route_count} routes")

report = {
    "format": 3,
    "mode": "Schema.org Recipe data supplemented from the existing Arabic renderer data; original HTML bodies byte-preserved",
    "page_count": len(pages),
    "recipe_route_count": recipe_route_count,
    "recipe_count": recipe_count,
    "schema_recipe_count": schema_count,
    "arabic_js_fallback_count": fallback_count,
    "arabic_js_source_records": len(arabic_data),
    "recipe_warnings": recipe_warnings,
    "skipped": skipped,
    "recipes": recipe_pages,
    "pages": pages,
}
REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(
    f"Prepared {len(pages)} Hugo pages; normalized {recipe_count}/{recipe_route_count} "
    f"recipe routes ({schema_count} Schema.org records, {fallback_count} Arabic JS supplements)."
)
if recipe_warnings:
    print(f"Recipe data warnings: {len(recipe_warnings)} (see .migration-report.json)")
