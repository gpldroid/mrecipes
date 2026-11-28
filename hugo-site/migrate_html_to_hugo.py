#!/usr/bin/env python3
"""Migrate the preserved MRecipes HTML snapshot into Hugo content.

Page bodies remain byte-preserved. Recipe JSON-LD is additionally extracted into
structured Hugo front matter so the next migration step can use real recipe data
without rewriting or losing the original document.
"""
from __future__ import annotations

import hashlib
import json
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
    "nutrition", "aggregateRating", "video",
)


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
        elif tag == "link" and (attrs.get("rel") or "").lower() == "canonical":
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


def yaml_quote(value):
    return json.dumps(value, ensure_ascii=False)


if not STATIC.is_dir():
    raise SystemExit("Missing preserved Hugo static snapshot.")
CONTENT.mkdir(parents=True, exist_ok=True)
REPORT.parent.mkdir(parents=True, exist_ok=True)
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

    is_recipe_route = rel.startswith("recipes/") or any(
        rel.startswith(f"{language}/article/") for language in LOCALES - {"en"}
    )
    recipe = recipe_payload(parser.jsonld_documents) if is_recipe_route else None
    if is_recipe_route:
        record = {"source": rel, "language": locale, "url": route}
        if recipe is None:
            recipe_warnings.append({**record, "issue": "Recipe JSON-LD not found or invalid"})
        else:
            required = ("name", "recipeIngredient", "recipeInstructions")
            missing = [field for field in required if not recipe.get(field)]
            record.update({
                "name": recipe.get("name", ""),
                "ingredient_count": len(recipe.get("recipeIngredient", [])) if isinstance(recipe.get("recipeIngredient"), list) else 0,
                "instruction_count": len(recipe.get("recipeInstructions", [])) if isinstance(recipe.get("recipeInstructions"), list) else 0,
                "missing_required_fields": missing,
            })
            if missing:
                recipe_warnings.append({**record, "issue": "Required Recipe fields missing"})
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
recipe_route_count = sum(1 for page in pages if (
    page["source"].startswith("recipes/") or any(
        page["source"].startswith(f"{language}/article/") for language in LOCALES - {"en"}
    )
))
if recipe_count == 0 or recipe_count != len(recipe_pages):
    raise SystemExit(f"Recipe JSON-LD extraction failed: {recipe_count} extracted from {recipe_route_count} recipe routes")

report = {
    "format": 2,
    "mode": "Hugo content with structured Recipe JSON-LD front matter and byte-preserved HTML bodies",
    "page_count": len(pages),
    "recipe_route_count": recipe_route_count,
    "recipe_count": recipe_count,
    "recipe_warnings": recipe_warnings,
    "skipped": skipped,
    "recipes": recipe_pages,
    "pages": pages,
}
REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Prepared {len(pages)} Hugo pages; extracted structured Recipe data for {recipe_count}/{recipe_route_count} recipe routes.")
if recipe_warnings:
    print(f"Recipe data warnings: {len(recipe_warnings)} (see .migration-report.json)")
