#!/usr/bin/env python3
"""Migrate the preserved MRecipes HTML snapshot into Hugo content.

Source HTML bodies remain byte-faithful by default. The first strictly
allowlisted Markdown canary is /pages/about.html; recipe data is read first
from Schema.org JSON-LD and, for Arabic routes, supplemented from the existing
ar-recipes.js source data used by the live pages.
"""
from __future__ import annotations

import ast
import hashlib
import html as html_lib
import json
import re
import shutil
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
CONTENT = ROOT / "generated-content"
DATA = ROOT / "generated-data" / "recipes"
REPORT = ROOT / ".migration-report.json"
VERIFICATION = {"googledd5a51d8de510678.html"}
LOCALES = {"en", "ar", "fr", "es", "ru"}
RECIPE_MARKDOWN_CANARIES = {
    f"{locale}/article/apple-cinnamon-crumble-bars.html" if locale != "en"
    else "recipes/apple-cinnamon-crumble-bars.html"
    for locale in LOCALES
} | {
    "recipes/chocolate-chip-cookies.html",
    "recipes/classic-pancakes.html",
    "recipes/overnight-oats.html",
    "recipes/garlic-butter-pasta.html",
    "fr/article/chocolate-chip-cookies.html",
}
EDITORIAL_MARKDOWN_CANARIES = {
    f"{locale}/pages/{slug}.html" if locale != "en" else f"pages/{slug}.html"
    for locale in LOCALES
    for slug in ("about", "disclaimer", "privacy-policy", "terms")
}
EDITORIAL_MARKDOWN_CANARIES.add("ar/pages/contact.html")
# The structural matrix is generated immediately before this script in CI.
# Promote every recipe article whose body uses only the converter's tested semantic tags.
MARKDOWN_MATRIX = ROOT / ".recipe-structure-matrix.json"
if MARKDOWN_MATRIX.is_file():
    matrix = json.loads(MARKDOWN_MATRIX.read_text(encoding="utf-8"))
    RECIPE_MARKDOWN_CANARIES.update(
        row["sourcePath"] for row in matrix.get("routes", [])
        if row.get("markdownCandidate") and row.get("sourcePath")
    )
# These two localized pages intentionally lack Recipe JSON-LD. Their visible
# ingredient and instruction lists are the authoritative recovery source.
HTML_ONLY_RECIPE_RECOVERY = {
    "es/article/creamy-garlic-parmesan-chicken.html",
    "ru/article/creamy-garlic-parmesan-chicken.html",
}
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


class ArticleCounter(HTMLParser):
    def __init__(self):
        super().__init__()
        self.count = 0

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "article":
            self.count += 1


def recipe_markdown_is_safe(raw):
    parser = ArticleCounter()
    parser.feed(raw)
    return parser.count <= 1


class Metadata(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = ""
        self.title_parts = []
        self.description = ""
        self.canonical = ""
        self.og_image = ""
        self.in_title = False
        self.in_h1 = False
        self.h1_parts = []
        self.in_jsonld = False
        self.jsonld_parts = []
        self.jsonld_documents = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.lang = attrs.get("lang", "")
        elif tag == "title":
            self.in_title = True
        elif tag == "h1":
            self.in_h1 = True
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
        elif tag == "h1":
            self.in_h1 = False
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
        if self.in_h1:
            self.h1_parts.append(data)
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
            return {key: value for key, value in found.items() if key in RECIPE_FIELDS or key.startswith("recipe")}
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


def normalize_key_text(value):
    value = unicodedata.normalize("NFKD", value)
    value = "".join(char for char in value if not unicodedata.combining(char))
    return re.sub(r"[\s_:-]+", "", value).lower()


def normalize_localized_recipe_keys(recipe):
    """Map translated, non-standard Recipe property names to Schema.org keys."""
    if not recipe:
        return [], recipe
    normalized = []
    instruction_aliases = {
        "preparacion", "preparation", "instructions", "instruction",
        "directions", "method", "приготовление", "طريقةالتحضير",
        "التعليمات", "طريقةالاعداد",
    }
    ingredient_aliases = {"ingredients", "ingredientes", "ingrédients", "ингредиенты", "المكونات", "المقادير"}
    cleaned = dict(recipe)
    for key, value in list(recipe.items()):
        if not key.startswith("recipe") or key in {"recipeInstructions", "recipeIngredient"}:
            continue
        suffix = normalize_key_text(key[len("recipe"):])
        target = None
        if suffix in instruction_aliases:
            target = "recipeInstructions"
        elif suffix in ingredient_aliases:
            target = "recipeIngredient"
        if target and not cleaned.get(target) and value:
            cleaned[target] = value
            normalized.append(key)
            cleaned.pop(key, None)
    return normalized, cleaned


class VisibleRecipeSections(HTMLParser):
    """Read ingredient and method lists from the visible article body."""
    INGREDIENT_HEADINGS = {
        "ingredients", "ingredient", "ingredientes", "ingredienti",
        "ингредиенты", "المكونات", "المقادير",
    }
    INSTRUCTION_HEADINGS = {
        "instructions", "instruction", "stepbystepinstructions",
        "preparation", "preparacion", "method", "directions",
        "приготовление", "инструкция", "طريقةالتحضير",
        "التعليمات", "طريقةالاعداد",
    }

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_heading = False
        self.heading_parts = []
        self.section = None
        self.list_tag = None
        self.in_item = False
        self.item_parts = []
        self.ingredients = []
        self.instructions = []

    def handle_starttag(self, tag, attrs):
        if tag == "h2":
            self.in_heading = True
            self.heading_parts = []
        elif tag in {"ul", "ol"} and self.section in {"ingredients", "instructions"}:
            self.list_tag = tag
        elif tag == "li" and self.list_tag:
            self.in_item = True
            self.item_parts = []

    def handle_endtag(self, tag):
        if tag == "h2":
            heading = normalize_key_text("".join(self.heading_parts))
            if heading in self.INGREDIENT_HEADINGS:
                self.section = "ingredients"
            elif heading in self.INSTRUCTION_HEADINGS:
                self.section = "instructions"
            else:
                self.section = None
            self.in_heading = False
        elif tag == "li" and self.in_item:
            value = " ".join("".join(self.item_parts).split())
            if value and self.section == "ingredients":
                self.ingredients.append(value)
            elif value and self.section == "instructions":
                self.instructions.append(value)
            self.in_item = False
        elif tag in {"ul", "ol"}:
            self.list_tag = None

    def handle_data(self, data):
        if self.in_heading:
            self.heading_parts.append(data)
        if self.in_item:
            self.item_parts.append(data)


def html_recipe_payload(raw, parser):
    sections = VisibleRecipeSections()
    sections.feed(raw)
    payload = {}
    if sections.ingredients:
        payload["recipeIngredient"] = sections.ingredients
    if sections.instructions:
        payload["recipeInstructions"] = [
            {"@type": "HowToStep", "position": index + 1, "text": step}
            for index, step in enumerate(sections.instructions)
        ]
    heading = " ".join("".join(parser.h1_parts).split())
    if heading:
        payload["name"] = heading
    elif parser.title_parts:
        page_title = " ".join("".join(parser.title_parts).split())
        payload["name"] = re.sub(r"\s*[|—-]\s*MRecipes.*$", "", page_title).strip()
    if parser.description:
        payload["description"] = parser.description
    if parser.og_image:
        payload["image"] = [parser.og_image]
    return payload


def is_recipe_route(rel):
    if rel.startswith("recipes/"):
        return rel not in {"recipes/index.html", "recipes/recipe-template.html"}
    return any(rel.startswith(f"{language}/article/") for language in LOCALES - {"en"})


def normalize_recipe_record(recipe, locale, slug, route, canonical, source, fallback_fields, normalized_keys):
    """Create the stable Hugo data contract without inventing absent values."""
    record = {
        key: recipe[key]
        for key in RECIPE_FIELDS
        if key in recipe and recipe[key] not in (None, "", [])
    }
    ingredients = record.get("recipeIngredient", [])
    if isinstance(ingredients, str):
        ingredients = [ingredients]
    record["recipeIngredient"] = [item for item in ingredients if isinstance(item, str) and item.strip()]

    steps = record.get("recipeInstructions", [])
    if isinstance(steps, (str, dict)):
        steps = [steps]
    normalized_steps = []
    for index, step in enumerate(steps):
        if isinstance(step, str):
            text = step.strip()
            if text:
                normalized_steps.append({"@type": "HowToStep", "position": index + 1, "text": text})
        elif isinstance(step, dict):
            text = step.get("text") or step.get("name")
            if isinstance(text, str) and text.strip():
                normalized_steps.append({
                    **step,
                    "@type": step.get("@type", "HowToStep"),
                    "position": step.get("position", index + 1),
                    "text": text.strip(),
                })
    record["recipeInstructions"] = normalized_steps

    image = record.get("image")
    if isinstance(image, str):
        record["image"] = [image]
    elif isinstance(image, dict):
        record["image"] = [image]
    elif isinstance(image, list):
        record["image"] = image

    record.setdefault("inLanguage", locale)
    record.update({
        "slug": slug,
        "locale": locale,
        "url": route,
        "canonical": canonical,
        "provenance": {
            "primary": source,
            "fallbackFields": fallback_fields,
            "normalizedJsonLdKeys": normalized_keys,
        },
    })
    return record


def yaml_quote(value):
    return json.dumps(value, ensure_ascii=False)


def simple_inline_markdown(fragment):
    """Convert the deliberately small inline HTML subset used by the about-page canary."""
    def link(match):
        attrs, label = match.group(1), match.group(2)
        href = re.search(r"""\bhref\s*=\s*(['"])(.*?)\1""", attrs, re.I | re.S)
        text = re.sub(r"<[^>]+>", "", label)
        text = html_lib.unescape(text).strip()
        return f"[{text}]({href.group(2)})" if href else text

    value = re.sub(r"<a\b([^>]*)>(.*?)</a\s*>", link, fragment, flags=re.I | re.S)
    value = re.sub(r"<code\b[^>]*>(.*?)</code\s*>", lambda m: chr(96) + html_lib.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() + chr(96), value, flags=re.I | re.S)
    value = re.sub(r"<(strong|b)\b[^>]*>(.*?)</\1\s*>", r"**\2**", value, flags=re.I | re.S)
    value = re.sub(r"<(em|i)\b[^>]*>(.*?)</\1\s*>", r"*\2*", value, flags=re.I | re.S)
    value = re.sub(r"<br\s*/?>", "\n", value, flags=re.I)
    value = re.sub(r"<[^>]+>", "", value)
    return html_lib.unescape(value).strip()


def convert_simple_editorial_fragment(fragment):
    """Convert safe semantic blocks to Markdown; reject anything not in the canary allowlist."""
    tags = {tag.lower() for tag in re.findall(r"</?([a-zA-Z][\w:-]*)\b", fragment)}
    allowed = {"h2", "h3", "p", "a", "strong", "b", "em", "i", "br"}
    unsupported = sorted(tags - allowed)
    if unsupported:
        raise SystemExit(f"Refusing Markdown conversion; unsupported editorial tags: {unsupported}")

    phrases = []
    for match in re.finditer(r"<(h2|h3|p)\b[^>]*>(.*?)</\1\s*>", fragment, re.I | re.S):
        phrase = re.sub(r"<[^>]+>", "", match.group(2))
        phrase = " ".join(html_lib.unescape(phrase).split())
        if phrase:
            phrases.append(phrase)

    value = re.sub(
        r"<h2\b[^>]*>(.*?)</h2\s*>",
        lambda m: "\n\n## " + simple_inline_markdown(m.group(1)) + "\n\n",
        fragment, flags=re.I | re.S
    )
    value = re.sub(
        r"<h3\b[^>]*>(.*?)</h3\s*>",
        lambda m: "\n\n### " + simple_inline_markdown(m.group(1)) + "\n\n",
        value, flags=re.I | re.S
    )
    value = re.sub(
        r"<p\b[^>]*>(.*?)</p\s*>",
        lambda m: "\n\n" + simple_inline_markdown(m.group(1)) + "\n\n",
        value, flags=re.I | re.S
    )
    value = re.sub(r"<[^>]+>", "", value)
    value = html_lib.unescape(value)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in value.splitlines()]
    markdown = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip() + "\n"
    return markdown, phrases


def convert_about_page_body(body):
    """Convert a low-risk localized information/legal page content container to Markdown."""
    pattern = re.compile(
        r"""<div\b(?=[^>]*\bclass\s*=\s*(['"])[^'"]*\bcontent-page\b[^'"]*\1)[^>]*>(.*?)</div\s*>""",
        re.I | re.S,
    )
    match = pattern.search(body)
    if not match:
        raise SystemExit("About-page Markdown canary: .content-page container not found")
    markdown, phrases = convert_simple_editorial_fragment(match.group(2))
    return body[:match.start()], markdown, body[match.end():], phrases


def replace_recipe_grid_with_marker(body):
    """Replace the complete server-rendered recipe grid container with a Hugo insertion marker."""
    openings = list(re.finditer(r"<div\b(?=[^>]*\bdata-supabase-recipes\b)[^>]*>", body, re.I | re.S))
    if len(openings) != 1:
        raise SystemExit(f"Recipe index migration expected one data-supabase-recipes grid, found {len(openings)}")
    opening = openings[0]
    depth = 1
    token_pattern = re.compile(r"</?div\b[^>]*>", re.I | re.S)
    for token in token_pattern.finditer(body, opening.end()):
        tag = token.group(0)
        if tag.startswith("</"):
            depth -= 1
        elif not tag.rstrip().endswith("/>"):
            depth += 1
        if depth == 0:
            end = token.end()
            return body[:opening.start()] + "<!-- HUGO-RECIPE-GRID -->" + body[end:]
    raise SystemExit("Recipe index migration could not find the closing grid container")


def convert_recipe_article_to_markdown(raw):
    """Convert the article fragment while preserving its surrounding page hero and main shell."""
    article_pattern = re.compile(r"<article\b[^>]*>(.*?)</article\s*>", re.I | re.S)
    match = article_pattern.search(raw)
    if match:
        fragment = match.group(1)
    else:
        container = re.search(
            r"""<div\b(?=[^>]*\bclass\s*=\s*(['"])[^'"]*\bcontent-page\b[^'"]*\1)[^>]*>(.*?)</div\s*>""",
            raw, re.I | re.S,
        )
        if not container or not container.group(2).strip():
            raise SystemExit("Recipe Markdown conversion: non-empty .content-page container not found")
        match = container
        fragment = container.group(2)
    tags = {tag.lower() for tag in re.findall(r"</?([a-zA-Z][\w:-]*)\b", fragment)}
    allowed = {"div", "section", "span", "code", "figure", "figcaption", "picture", "source", "img", "h2", "h3", "p", "ul", "ol", "li", "a", "strong", "b", "em", "i", "br"}
    unsupported = sorted(tags - allowed)
    if unsupported:
        raise SystemExit(f"Refusing recipe Markdown conversion; unsupported article tags: {unsupported}")

    phrases = []
    for block in re.finditer(r"<(h2|h3|p|li)\b[^>]*>(.*?)</\1\s*>", fragment, re.I | re.S):
        phrase = re.sub(r"<[^>]+>", "", block.group(2))
        phrase = " ".join(html_lib.unescape(phrase).split())
        if phrase:
            phrases.append(phrase)

    def image_block(image_match):
        figure = image_match.group(1)
        img = re.search(r"<img\b([^>]*)>", figure, re.I | re.S)
        if not img:
            raise SystemExit("Recipe Markdown canary: figure without an image")
        src = re.search(r"""\bsrc\s*=\s*(['"])(.*?)\1""", img.group(1), re.I | re.S)
        alt = re.search(r"""\balt\s*=\s*(['"])(.*?)\1""", img.group(1), re.I | re.S)
        if not src:
            raise SystemExit("Recipe Markdown canary: image without src")
        image_url = html_lib.unescape(src.group(2)).strip()
        image_alt = html_lib.unescape(alt.group(2)).strip() if alt else ""
        caption_match = re.search(r"<figcaption\b[^>]*>(.*?)</figcaption\s*>", figure, re.I | re.S)
        caption = simple_inline_markdown(caption_match.group(1)) if caption_match else ""
        caption_md = f"\n\n*{caption}*" if caption else ""
        return f"\n\n![{image_alt}]({image_url}){caption_md}\n\n"

    value = re.sub(r"<figure\b[^>]*>(.*?)</figure\s*>", image_block, fragment, flags=re.I | re.S)

    def list_block(list_match):
        tag, inner = list_match.group(1).lower(), list_match.group(2)
        items = re.findall(r"<li\b[^>]*>(.*?)</li\s*>", inner, re.I | re.S)
        residue = re.sub(r"<li\b[^>]*>.*?</li\s*>", "", inner, flags=re.I | re.S)
        if not items or re.sub(r"</?(?:ul|ol)\b[^>]*>", "", residue, flags=re.I | re.S).strip():
            raise SystemExit("Recipe Markdown canary: malformed or unsupported list structure")
        rendered = []
        for index, item in enumerate(items, 1):
            text = simple_inline_markdown(item)
            rendered.append(f"{index}. {text}" if tag == "ol" else f"- {text}")
        return "\n\n" + "\n".join(rendered) + "\n\n"

    value = re.sub(r"<(ul|ol)\b[^>]*>(.*?)</\1\s*>", list_block, value, flags=re.I | re.S)
    value = re.sub(
        r"<h2\b[^>]*>(.*?)</h2\s*>",
        lambda m: "\n\n## " + simple_inline_markdown(m.group(1)) + "\n\n",
        value, flags=re.I | re.S
    )
    value = re.sub(
        r"<h3\b[^>]*>(.*?)</h3\s*>",
        lambda m: "\n\n### " + simple_inline_markdown(m.group(1)) + "\n\n",
        value, flags=re.I | re.S
    )
    value = re.sub(
        r"<p\b[^>]*>(.*?)</p\s*>",
        lambda m: "\n\n" + simple_inline_markdown(m.group(1)) + "\n\n",
        value, flags=re.I | re.S
    )
    value = re.sub(r"<br\s*/?>", "\n", value, flags=re.I)
    value = re.sub(r"</?(?:div|section|span)\b[^>]*>", "", value, flags=re.I)
    leftovers = sorted({tag.lower() for tag in re.findall(r"</?([a-zA-Z][\w:-]*)\b", value)})
    if leftovers:
        raise SystemExit(f"Recipe Markdown conversion left unsupported markup: {leftovers}")
    value = html_lib.unescape(value)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in value.splitlines()]
    markdown = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip() + "\n"
    return raw[:match.start()], markdown, raw[match.end():], phrases


def test_recipe_editorial_converter():
    fixture = (
        '<article class="container content-page">'
        '<figure><picture><source srcset="/cake-480.webp 480w, /cake-1200.webp 1200w" type="image/webp"><img src="/cake.webp" alt="Apple cake"></picture><figcaption>Fresh <strong>apple</strong> cake</figcaption></figure>'
        '<p>Intro with <strong>care</strong>.</p><h2>Ingredients</h2>'
        '<p>Measure first.</p><ul><li>2 apples</li></ul>'
        '<h2>Method</h2><ol><li>Mix and bake.</li></ol>'
        '<p>Read <a href="/tips.html">tips</a>.</p></article>'
    )
    prefix, markdown, suffix, phrases = convert_recipe_article_to_markdown(fixture)
    assert prefix == "" and suffix == "", (prefix, suffix)
    assert "![Apple cake](/cake.webp)" in markdown, markdown
    assert "*Fresh **apple** cake*" in markdown, markdown
    assert "**care**" in markdown, markdown
    assert "- 2 apples" in markdown, markdown
    assert "1. Mix and bake." in markdown, markdown
    assert "[tips](/tips.html)" in markdown, markdown
    assert "Measure first." in phrases and "Mix and bake." in phrases, phrases
    try:
        convert_recipe_article_to_markdown(
            '<article class="content-page"><p>Video</p><iframe src="/x"></iframe></article>'
        )
    except SystemExit:
        pass
    else:
        raise AssertionError("Recipe converter must reject unsupported embedded HTML")


def test_simple_editorial_converter():
    fixture = (
        '<section><div class="container content-page">'
        '<h2>Our approach</h2><p>Use <strong>clear</strong> steps and visit '
        '<a href="/pages/contact.html">Contact</a>.</p></div></section>'
    )
    prefix, markdown, suffix, phrases = convert_about_page_body(fixture)
    assert prefix == '<section>', prefix
    assert suffix == '</section>', suffix
    assert "## Our approach" in markdown, markdown
    assert "**clear**" in markdown, markdown
    assert "[Contact](/pages/contact.html)" in markdown, markdown
    assert phrases == ["Our approach", "Use clear steps and visit Contact."], phrases
    try:
        convert_simple_editorial_fragment("<p>Safe</p><iframe></iframe>")
    except SystemExit:
        pass
    else:
        raise AssertionError("Unsupported interactive HTML must be rejected")
    print("Native Hugo Markdown canary self-test passed.")


test_simple_editorial_converter()

if not STATIC.is_dir():
    raise SystemExit("Missing preserved Hugo static snapshot.")
CONTENT.mkdir(parents=True, exist_ok=True)
if DATA.exists():
    shutil.rmtree(DATA)
DATA.mkdir(parents=True, exist_ok=True)
REPORT.parent.mkdir(parents=True, exist_ok=True)
arabic_data = load_arabic_recipe_data()
pages, skipped, recipe_pages, recipe_warnings = [], [], [], []
video_recipe_cards = []

for source in sorted(STATIC.rglob("*.html")):
    rel = source.relative_to(STATIC).as_posix()
    if source.name in VERIFICATION:
        skipped.append({"path": rel, "reason": "Google verification file remains byte-exact static content"})
        continue

    raw = source.read_text(encoding="utf-8")
    parser = Metadata()
    parser.feed(raw)
    title = " ".join("".join(parser.title_parts).split())
    path_locale = rel.split("/", 1)[0] if "/" in rel else "en"
    locale = path_locale if path_locale in LOCALES - {"en"} else parser.lang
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
    normalized_jsonld_keys = []
    if is_recipe and recipe is not None:
        normalized_jsonld_keys, recipe = normalize_localized_recipe_keys(recipe)
    if is_recipe and locale == "ar":
        fallback = arabic_data.get(Path(rel).stem)
        if fallback:
            recipe, filled = merge_missing(recipe, fallback)
            fallback_fields.extend(filled)
            recipe_source = (
                "schema-jsonld+ar-recipes.js" if recipe_source and filled
                else "schema-jsonld" if recipe_source
                else "ar-recipes.js"
            )
    if is_recipe:
        visible_fallback = html_recipe_payload(raw, parser)
        recipe, filled = merge_missing(recipe, visible_fallback)
        fallback_fields.extend(filled)
        if filled:
            recipe_source = (
                (recipe_source + "+html") if recipe_source
                else "html-content"
            )
        if rel in HTML_ONLY_RECIPE_RECOVERY:
            required_visible = {"recipeIngredient", "recipeInstructions"}
            if not required_visible.issubset(visible_fallback):
                raise SystemExit(
                    f"HTML-only recovery source is incomplete for {rel}: "
                    f"found {sorted(visible_fallback)}"
                )
            # Validate the final merged record. Structured data may already
            # provide one or both fields, so they need not be redundantly copied
            # from the visible HTML fallback.
            if not recipe or any(not recipe.get(field) for field in required_visible):
                raise SystemExit(
                    f"Recipe recovery did not produce both required fields for {rel}: "
                    f"{sorted(field for field in required_visible if not (recipe or {}).get(field))}"
                )

    recipe_key = None
    if is_recipe:
        record = {
            "source": rel,
            "language": locale,
            "url": route,
            "recipe_source": recipe_source,
            "fallback_fields": fallback_fields,
            "normalized_jsonld_keys": normalized_jsonld_keys,
        }
        if recipe is None:
            record["issue"] = "No usable Recipe data found in source HTML or available renderer data"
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
            else:
                slug = Path(rel).stem
                recipe_key = f"{locale}/{slug}"
                normalized = normalize_recipe_record(
                    recipe, locale, slug, route, parser.canonical,
                    recipe_source, fallback_fields, normalized_jsonld_keys
                )
                if rel in RECIPE_MARKDOWN_CANARIES and recipe_markdown_is_safe(raw):
                    _, editorial_markdown, _, editorial_phrases = convert_recipe_article_to_markdown(raw)
                    normalized["editorialMarkdown"] = editorial_markdown
                    normalized["editorialMarkdownSha256"] = hashlib.sha256(
                        editorial_markdown.encode("utf-8")
                    ).hexdigest()
                    normalized["editorialMarkdownExpectedPhrases"] = editorial_phrases
                    record["editorial_markdown_sha256"] = normalized["editorialMarkdownSha256"]
                    record["editorial_markdown_phrase_count"] = len(editorial_phrases)
                elif rel in RECIPE_MARKDOWN_CANARIES:
                    record["editorial_markdown_skipped_reason"] = "nested article markup is preserved as HTML"
                data_file = DATA / locale / f"{slug}.json"
                data_file.parent.mkdir(parents=True, exist_ok=True)
                data_file.write_text(json.dumps(normalized, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                record["data_file"] = data_file.relative_to(ROOT).as_posix()
        recipe_pages.append(record)

    target = CONTENT / ("_index.md" if route == "/" else rel + ".md")
    target.parent.mkdir(parents=True, exist_ok=True)
    native_recipe = bool(recipe_key)
    layout = "raw-document"
    content_body = raw
    native_fields = ""
    page_evidence = {}
    recipe_body_from_data = False
    recipe_index_from_data = False
    recipe_home_grid_from_data = False
    contact_form_from_data = False
    home_hero_from_data = False
    home_editorial_from_data = False
    home_editorial_source_sha256 = ""
    video_content_from_data = False
    video_page_kind = ""
    html_open = re.search(r"<html\b[^>]*>", raw, re.I)
    head_match = re.search(r"<head\b[^>]*>(.*?)</head\s*>", raw, re.I | re.S)
    head_open = re.search(r"<head\b[^>]*>", raw, re.I)
    body_match = re.search(r"<body\b[^>]*>(.*?)</body\s*>", raw, re.I | re.S)
    body_open = re.search(r"<body\b[^>]*>", raw, re.I)
    if html_open and head_match and head_open and body_match and body_open:
        head_html = head_match.group(1)
        if native_recipe:
            # Recipe JSON-LD is emitted from the normalized Hugo data model below.
            head_html = re.sub(
                r"""<script\b[^>]*type=["']application/ld\+json["'][^>]*>.*?</script\s*>""",
                "",
                head_html,
                flags=re.I | re.S,
            )
        content_body = body_match.group(1)
        if native_recipe and re.search(r'<div class="container content-page">\s*</div>', content_body, re.I):
            recipe_body_from_data = True
            content_body = re.sub(
                r"""<script\b[^>]*src=["'][^"']*ar-recipes\.js(?:\?[^"']*)?["'][^>]*>\s*</script\s*>""",
                "",
                content_body,
                flags=re.I | re.S,
            )
        if native_recipe:
            layout, page_type = "native-recipe", "recipe"
        elif route in ("/", "/ar/", "/fr/", "/es/", "/ru/"):
            layout, page_type = "native-home", "home"
        elif route == "/recipes/" or re.fullmatch(r"/(?:(?:ar|fr|es|ru)/)?recipes\.html", route):
            layout, page_type = "native-recipe-index", "recipe-index"
        elif route == "/404.html":
            layout, page_type = "native-not-found", "not-found"
        elif route == "/recipes/recipe-template.html":
            layout, page_type = "native-recipe-template", "recipe-template"
        elif route in ("/video-recipes.html", "/video-search.html"):
            layout, page_type = "native-video", "video"
        elif re.match(r"^/(?:pages/|(?:ar|fr|es|ru)/pages/)", route):
            layout, page_type = "native-static", "static"
        else:
            layout, page_type = "native-document", "document"
        html_language = parser.lang if parser.lang in LOCALES else locale
        if page_type == "video":
            video_content_from_data = True
            video_page_kind = "recipes" if route == "/video-recipes.html" else "search"
            main_source = re.search(r"<main\b[^>]*>.*?</main\s*>", content_body, re.I | re.S)
            if not main_source:
                raise SystemExit(f"Expected one main landmark for native video page {route}")
            if route == "/video-recipes.html":
                card_html = re.findall(r"<article\b(?=[^>]*\bdata-video-card)[^>]*>.*?</article\s*>", main_source.group(0), re.I | re.S)
                if len(card_html) != 48:
                    raise SystemExit(f"Expected 48 video recipe cards, found {len(card_html)}")
                for position, card in enumerate(card_html, start=1):
                    opening = re.match(r"<article\b[^>]*>", card, re.I | re.S).group(0)
                    title_match = re.search(r"<h2>\s*<a\b[^>]*href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>\s*</h2>", card, re.I | re.S)
                    credit_match = re.search(r'<p class="video-credit">(.*?)</p>', card, re.I | re.S)
                    meta_match = re.search(r'<div class="recipe-meta">\s*<span>(.*?)</span>\s*<span>(.*?)</span>', card, re.I | re.S)
                    watch_match = re.search(r'<span class="video-watch-link[^\"]*">(.*?)</span>', card, re.I | re.S)
                    embed_match = re.search(r'/embed/([A-Za-z0-9_-]{11})', card)
                    iframe_title_match = re.search(r"""<iframe\b[^>]*title=["']([^"']*)["']""", card, re.I | re.S)
                    if not title_match or not credit_match or not meta_match or not watch_match:
                        raise SystemExit(f"Incomplete video recipe card at position {position}")
                    video_recipe_cards.append({
                        "position": position,
                        "title": html_lib.unescape(re.sub(r"<[^>]+>", "", title_match.group(2))).strip(),
                        "recipe_url": html_lib.unescape(title_match.group(1)).strip(),
                        "credit": html_lib.unescape(re.sub(r"<[^>]+>", "", credit_match.group(1))).strip(),
                        "meta_label": html_lib.unescape(re.sub(r"<[^>]+>", "", meta_match.group(1))).strip(),
                        "meta_status": html_lib.unescape(re.sub(r"<[^>]+>", "", meta_match.group(2))).strip(),
                        "watch_label": html_lib.unescape(re.sub(r"<[^>]+>", "", watch_match.group(1))).strip(),
                        "embed_id": embed_match.group(1) if embed_match else "",
                        "iframe_title": html_lib.unescape(iframe_title_match.group(1)).strip() if iframe_title_match else "",
                        "hidden": bool(re.search(r"\bhidden(?:\s|>)", opening, re.I)),
                    })
                head_html = re.sub(
                    r"""<script\b[^>]*type=["']application/ld\+json["'][^>]*>.*?</script\s*>""",
                    '', head_html, flags=re.I | re.S
                )
            content_body = content_body[:main_source.start()] + "<!-- HUGO-VIDEO-CONTENT -->" + content_body[main_source.end():]
            content_body = re.sub(r'<script\b(?![^>]*\bsrc=)[^>]*>.*?</script\s*>', '', content_body, flags=re.I | re.S)
            content_body = re.sub(r"""<script\b[^>]*src=["'][^"']*youtube-config\.js(?:\?[^"']*)?["'][^>]*>\s*</script\s*>""", "", content_body, flags=re.I | re.S)
        if page_type in {"recipe-index", "home"}:
            content_body = replace_recipe_grid_with_marker(content_body)
            recipe_index_from_data = page_type == "recipe-index"
            recipe_home_grid_from_data = page_type == "home"
            if page_type == "home":
                hero_sections = list(re.finditer(
                    r"""<section\b(?=[^>]*\bclass=["'][^"']*\b(?:hero|page-hero)\b[^"']*["'])[^>]*>.*?</section\s*>""",
                    content_body, re.I | re.S
                ))
                if len(hero_sections) != 1:
                    raise SystemExit(f"Expected one homepage hero section in {route}, found {len(hero_sections)}")
                hero = hero_sections[0]
                content_body = content_body[:hero.start()] + "<!-- HUGO-HOME-HERO -->" + content_body[hero.end():]
                home_hero_from_data = True
                if html_language == "en":
                    newsletter = re.search(
                        r"""<div\b[^>]*\bclass=["'][^"']*\bnewsletter\b[^"']*["'][^>]*>""",
                        content_body, re.I | re.S
                    )
                    if not newsletter:
                        raise SystemExit(f"Expected homepage newsletter section in {route}")
                    section_start = content_body.rfind("<section", 0, newsletter.start())
                    section_close = re.search(r"</section\s*>", content_body[newsletter.end():], re.I)
                    if section_start < 0 or not section_close:
                        raise SystemExit(f"Could not isolate homepage newsletter section in {route}")
                    section_end = newsletter.end() + section_close.end()
                    editorial_source = content_body[section_start:section_end]
                    home_editorial_source_sha256 = hashlib.sha256(editorial_source.encode("utf-8")).hexdigest()
                    content_body = content_body[:section_start] + "<!-- HUGO-HOME-EDITORIAL -->" + content_body[section_end:]
                else:
                    editorial_sections = list(re.finditer(
                        r"""<section\b[^>]*>.*?data-latest-slider.*?</section\s*>""",
                        content_body, re.I | re.S
                    ))
                    if len(editorial_sections) != 1:
                        raise SystemExit(f"Expected one homepage editorial section in {route}, found {len(editorial_sections)}")
                    editorial = editorial_sections[0]
                    home_editorial_source_sha256 = hashlib.sha256(editorial.group(0).encode("utf-8")).hexdigest()
                    content_body = content_body[:editorial.start()] + "<!-- HUGO-HOME-EDITORIAL -->" + content_body[editorial.end():]
                home_editorial_from_data = True
            if html_language == "ar":
                content_body = re.sub(
                    r"""<script\b[^>]*src=["'][^"']*ar-recipes\.js(?:\?[^"']*)?["'][^>]*>\s*</script\s*>""",
                    "",
                    content_body,
                    flags=re.I | re.S,
                )
            if html_language in {"fr", "es", "ru"}:
                content_body = re.sub(
                    r"""<script\b[^>]*src=["'][^"']*localized-home\.js(?:\?[^"']*)?["'][^>]*>\s*</script\s*>""",
                    "",
                    content_body,
                    flags=re.I | re.S,
                )
        if route in {"/pages/contact.html", "/fr/pages/contact.html", "/es/pages/contact.html", "/ru/pages/contact.html"}:
            contact_forms = list(re.finditer(
                r"""<form\b(?=[^>]*\bdata-contact-form)[^>]*>.*?</form\s*>""",
                content_body, re.I | re.S
            ))
            if len(contact_forms) != 1:
                raise SystemExit(f"Expected exactly one contact form in {route}, found {len(contact_forms)}")
            contact_form = contact_forms[0]
            content_body = content_body[:contact_form.start()] + "<!-- HUGO-CONTACT-FORM -->" + content_body[contact_form.end():]
            contact_form_from_data = True
        direction = "rtl" if html_language == "ar" else "ltr"
        html_open_tag = html_open.group(0)
        lang_pattern = re.compile(r"""\blang=["'][^"']*["']""", re.I)
        dir_pattern = re.compile(r"""\bdir=["'][^"']*["']""", re.I)
        if lang_pattern.search(html_open_tag):
            html_open_tag = lang_pattern.sub(f'lang="{html_language}"', html_open_tag, count=1)
        else:
            html_open_tag = html_open_tag[:-1] + f' lang="{html_language}">'
        if dir_pattern.search(html_open_tag):
            html_open_tag = dir_pattern.sub(f'dir="{direction}"', html_open_tag, count=1)
        else:
            html_open_tag = html_open_tag[:-1] + f' dir="{direction}">'
        native_fields = (
            f"direction: {yaml_quote(direction)}\n"
            f"page_type: {yaml_quote(page_type)}\n"
            f"recipe_body_from_data: {str(recipe_body_from_data).lower()}\n"
            f"recipe_index_from_data: {str(recipe_index_from_data).lower()}\n"
            f"recipe_home_grid_from_data: {str(recipe_home_grid_from_data).lower()}\n"
            f"contact_form_from_data: {str(contact_form_from_data).lower()}\n"
            f"home_hero_from_data: {str(home_hero_from_data).lower()}\n"
            f"home_editorial_from_data: {str(home_editorial_from_data).lower()}\n"
            f"video_content_from_data: {str(video_content_from_data).lower()}\n"
            f"video_page_kind: {yaml_quote(video_page_kind)}\n"
            f"html_open_html: {yaml_quote(html_open_tag)}\n"
            f"head_open_html: {yaml_quote(head_open.group(0))}\n"
            f"head_html: {yaml_quote(head_html)}\n"
            f"body_open_html: {yaml_quote(body_open.group(0))}\n"
        )
        main_match = re.search(r"<main\b[^>]*>.*?</main\s*>", content_body, re.I | re.S)
        has_generated_body = any((
            recipe_body_from_data,
            recipe_index_from_data,
            recipe_home_grid_from_data,
            contact_form_from_data,
            home_hero_from_data,
            home_editorial_from_data,
            video_content_from_data,
            layout in {"native-not-found", "native-recipe-template"},
        ))
        page_evidence = {
            "native_layout": layout,
            "page_type": page_type,
            "recipe_body_from_data": recipe_body_from_data,
            "recipe_index_from_data": recipe_index_from_data,
            "recipe_home_grid_from_data": recipe_home_grid_from_data,
            "contact_form_from_data": contact_form_from_data,
            "home_hero_from_data": home_hero_from_data,
            "home_editorial_from_data": home_editorial_from_data,
            "home_editorial_source_sha256": home_editorial_source_sha256,
            "video_content_from_data": video_content_from_data,
            "video_page_kind": video_page_kind,
            "video_card_count": len(video_recipe_cards) if route == "/video-recipes.html" else 0,
            "main_sha256": hashlib.sha256(main_match.group(0).encode("utf-8")).hexdigest() if main_match and not has_generated_body else "",
            "body_sha256": hashlib.sha256(content_body.encode("utf-8")).hexdigest() if not has_generated_body else "",
            "canonical": parser.canonical,
        }
        if recipe_index_from_data:
            grid_marker = "<!-- HUGO-RECIPE-GRID -->"
            if not main_match or grid_marker not in main_match.group(0):
                raise SystemExit(f"Recipe grid marker missing from main landmark: {route}")
            main_html = main_match.group(0)
            marker_position = main_html.index(grid_marker)
            grid_prefix = main_html[:marker_position]
            if home_hero_from_data:
                grid_prefix = re.sub(r"\s*<!-- HUGO-HOME-HERO -->\s*", "<!-- HUGO-HOME-HERO -->", grid_prefix, count=1)
            page_evidence["grid_prefix_sha256"] = hashlib.sha256(grid_prefix.encode("utf-8")).hexdigest()
            page_evidence["grid_suffix_sha256"] = hashlib.sha256(main_html[marker_position + len(grid_marker):].encode("utf-8")).hexdigest()
    body_format = "html"
    markdown_prefix = ""
    markdown_suffix = ""
    markdown_expected_phrases = []
    if rel in EDITORIAL_MARKDOWN_CANARIES:
        markdown_prefix, content_body, markdown_suffix, markdown_expected_phrases = convert_about_page_body(content_body)
        body_format = "markdown"
        page_evidence.update({
            "main_sha256": "",
            "body_sha256": "",
            "body_format": body_format,
            "markdown_expected_phrases": markdown_expected_phrases,
            "markdown_sha256": hashlib.sha256(content_body.encode("utf-8")).hexdigest(),
        })
    elif native_recipe and rel in RECIPE_MARKDOWN_CANARIES and recipe_markdown_is_safe(content_body):
        markdown_prefix, content_body, markdown_suffix, markdown_expected_phrases = convert_recipe_article_to_markdown(content_body)
        body_format = "markdown"
        page_evidence.update({
            "body_sha256": "",
            "body_format": body_format,
            "markdown_expected_phrases": markdown_expected_phrases,
            "markdown_sha256": hashlib.sha256(content_body.encode("utf-8")).hexdigest(),
        })
    elif native_recipe and rel in RECIPE_MARKDOWN_CANARIES:
        page_evidence["markdown_skipped_reason"] = "nested article markup is preserved as HTML"
    front_matter = (
        "---\n"
        f"title: {yaml_quote(title)}\n"
        f"description: {yaml_quote(parser.description)}\n"
        f"language: {yaml_quote(locale)}\n"
        f"url: {yaml_quote(route)}\n"
        f"canonical: {yaml_quote(parser.canonical)}\n"
        f"og_image: {yaml_quote(parser.og_image)}\n"
        f"recipe_source: {yaml_quote(recipe_source or '')}\n"
        f"recipe_key: {yaml_quote(recipe_key or '')}\n"
        f"body_format: {yaml_quote(body_format)}\n"
        f"markdown_prefix_html: {yaml_quote(markdown_prefix)}\n"
        f"markdown_suffix_html: {yaml_quote(markdown_suffix)}\n"
        f"{native_fields}"
        f"layout: {yaml_quote(layout)}\n"
        'outputs: ["HTML"]\n'
        "build:\n"
        '  render: "always"\n'
        "---\n"
    )
    target.write_text(front_matter + content_body, encoding="utf-8", newline="")
    pages.append({
        "source": rel,
        "content": target.relative_to(ROOT).as_posix(),
        "url": route,
        "language": locale,
        "title": title,
        "source_sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
        "has_recipe_data": recipe is not None and not any(not page for page in [recipe.get("name"), recipe.get("recipeIngredient"), recipe.get("recipeInstructions")]),
        "recipe_key": recipe_key,
        **page_evidence,
    })
    # Remove only in the temporary CI checkout; the committed snapshot is untouched.
    source.unlink()

# The source snapshot has no approved landing pages for these five editorial
# sections. Hugo otherwise synthesizes incomplete section index documents at
# /pages/ and /<locale>/pages/, outside the frozen route inventory. Suppress
# only those synthetic indexes; keep the dedicated native recipe preview
# section enabled for its CI-only review routes.
for section in ("pages", "ar/pages", "fr/pages", "es/pages", "ru/pages"):
    section_dir = CONTENT / section
    if section_dir.is_dir():
        section_index = section_dir / "_index.md"
        section_index.write_text(
            "---\nbuild:\n  render: \"never\"\n  list: \"never\"\n---\n",
            encoding="utf-8",
        )

if len(video_recipe_cards) != 48:
    raise SystemExit(f"Expected 48 normalized video recipe cards; found {len(video_recipe_cards)}")
video_data_file = ROOT / "generated-data" / "video_recipes.json"
video_data_file.parent.mkdir(parents=True, exist_ok=True)
video_data_file.write_text(json.dumps(video_recipe_cards, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

if len(pages) < 270:
    raise SystemExit(f"Expected at least 270 HTML pages; found {len(pages)}")
recipe_count = sum(1 for page in pages if page["has_recipe_data"])
recipe_route_count = sum(1 for page in pages if is_recipe_route(page["source"]))
schema_count = sum(1 for item in recipe_pages if "schema-jsonld" in (item["recipe_source"] or ""))
fallback_count = sum(1 for item in recipe_pages if "ar-recipes.js" in (item["recipe_source"] or ""))
if len(recipe_pages) != recipe_route_count:
    raise SystemExit(f"Recipe audit inventory mismatch: {len(recipe_pages)} records for {recipe_route_count} routes")

preview_root = CONTENT / "__native_preview"
preview_root.mkdir(parents=True, exist_ok=True)
index_front_matter = (
    "---\n"
    'title: "Native Hugo recipe preview"\n'
    'type: "native-recipe-preview"\n'
    'layout: "list"\n'
    'url: "/__hugo-native/"\n'
    'outputs: ["HTML"]\n'
    "build:\n"
    '  render: "always"\n'
    "---\n"
)
(preview_root / "_index.md").write_text(index_front_matter, encoding="utf-8")
native_preview_entries = []
for item in recipe_pages:
    if item.get("missing_required_fields") or not item.get("data_file"):
        continue
    locale = item["language"]
    slug = Path(item["source"]).stem
    preview_route = f"/__hugo-native/{locale}/{slug}/"
    target = preview_root / locale / f"{slug}.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    page_front_matter = (
        "---\n"
        f"title: {yaml_quote(item.get('name', slug))}\n"
        f"description: {yaml_quote('Non-production native Hugo rendering preview')}\n"
        f"language: {yaml_quote(locale)}\n"
        f"url: {yaml_quote(preview_route)}\n"
        f"original_url: {yaml_quote(item['url'])}\n"
        f"recipe_key: {yaml_quote(locale + '/' + slug)}\n"
        'type: "native-recipe-preview"\n'
        'layout: "single"\n'
        'outputs: ["HTML"]\n'
        "build:\n"
        '  render: "always"\n'
        "---\n"
    )
    target.write_text(page_front_matter, encoding="utf-8")
    native_preview_entries.append({
        "locale": locale, "slug": slug, "url": preview_route,
        "original_url": item["url"], "data_file": item["data_file"],
    })

report = {
    "format": 3,
    "mode": "Native Hugo page surfaces: normalized recipe data, Markdown editorial bodies, data-driven homepage editorial sections, and native video page partials; only approved interactive embeds remain in dedicated templates.",
    "page_count": len(pages),
    "native_layout_page_count": sum(1 for page in pages if page.get("native_layout")),
    "recipe_route_count": recipe_route_count,
    "recipe_count": recipe_count,
    "schema_recipe_count": schema_count,
    "arabic_js_fallback_count": fallback_count,
    "arabic_js_source_records": len(arabic_data),
    "data_file_count": sum(1 for _ in DATA.rglob("*.json")),
    "native_preview_count": len(native_preview_entries),
    "recipe_markdown_body_count": sum(1 for item in recipe_pages if item.get("editorial_markdown_sha256")),
    "recipe_data_body_count": sum(1 for page in pages if page.get("recipe_body_from_data")),
    "recipe_index_count": sum(1 for page in pages if page.get("recipe_index_from_data")),
    "recipe_home_grid_count": sum(1 for page in pages if page.get("recipe_home_grid_from_data")),
    "home_editorial_count": sum(1 for page in pages if page.get("home_editorial_from_data")),
    "video_content_count": sum(1 for page in pages if page.get("video_content_from_data")),
    "video_recipe_card_count": len(video_recipe_cards),
    "native_preview_entries": native_preview_entries,
    "normalized_jsonld_key_count": sum(len(item["normalized_jsonld_keys"]) for item in recipe_pages),
    "html_fallback_route_count": sum(1 for item in recipe_pages if item["recipe_source"] and "html" in item["recipe_source"]),
    "recipe_warnings": recipe_warnings,
    "skipped": skipped,
    "recipes": recipe_pages,
    "pages": pages,
}
REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(
    f"Prepared {len(pages)} Hugo pages; normalized {recipe_count}/{recipe_route_count} "
    f"recipe routes ({schema_count} Schema.org records, {fallback_count} Arabic JS supplements); "
    f"recipe bodies: {report['recipe_markdown_body_count']} Markdown + "
    f"{report['recipe_data_body_count']} native data partials."
)
if recipe_warnings:
    print(f"Recipe data warnings: {len(recipe_warnings)} (see .migration-report.json)")
