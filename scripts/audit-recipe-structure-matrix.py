#!/usr/bin/env python3
"""Inventory structural variants across every localized recipe source page.

Read-only: produces a deterministic matrix and representative route candidates.
It does not modify source HTML, recipe JSON, or public URLs.
"""
from __future__ import annotations

import ast
import json
import re
import unicodedata
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ROUTE_MAP = ROOT / "migration" / "phase-2-route-map.json"
OUTPUT = ROOT / "hugo-site" / ".recipe-structure-matrix.json"
LOCALES = ("en", "ar", "fr", "es", "ru")
STANDARD_RECIPE_KEYS = {"recipeingredient", "recipeinstructions", "recipecategory", "recipecuisine", "recipeyield"}
MARKDOWN_ARTICLE_TAGS = {"article", "div", "section", "span", "code", "figure", "figcaption", "picture", "source", "img", "h2", "h3", "p", "ul", "ol", "li", "a", "strong", "b", "em", "i", "br"}


def norm(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    return " ".join(value.casefold().split())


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


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_jsonld = False
        self.jsonld_parts: list[str] = []
        self.jsonld: list[Any] = []
        self.tags: Counter[str] = Counter()
        self.headings: list[str] = []
        self.heading: list[str] | None = None
        self.text_parts: list[str] = []
        self.in_faq = False
        self.custom_elements: set[str] = set()
        self.iframe_sources: list[str] = []
        self.video_sources: list[str] = []
        self.image_count = 0
        self.image_missing_alt = 0
        self.table_count = 0
        self.form_count = 0
        self.details_count = 0
        self.locale = ""
        self.direction = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "html":
            self.locale = a.get("lang", "")
            self.direction = a.get("dir", "")
        if tag == "script" and (a.get("type") or "").lower() == "application/ld+json":
            self.in_jsonld = True
            self.jsonld_parts = []
        self.tags[tag] += 1
        if "-" in tag and not tag.startswith("!--"):
            self.custom_elements.add(tag)
        if tag == "h2" or tag == "h3":
            self.heading = []
        if tag == "iframe":
            self.iframe_sources.append(a.get("src") or "")
        if tag == "video":
            self.video_sources.append(a.get("src") or "")
        if tag == "img":
            self.image_count += 1
            if not (a.get("alt") or "").strip():
                self.image_missing_alt += 1
        if tag == "table":
            self.table_count += 1
        if tag == "form":
            self.form_count += 1
        if tag == "details":
            self.details_count += 1

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self.in_jsonld:
            self.in_jsonld = False
            payload = "".join(self.jsonld_parts).strip()
            if payload:
                try:
                    self.jsonld.append(json.loads(payload))
                except json.JSONDecodeError:
                    self.jsonld.append({"_parse_error": True})
        if tag in {"h2", "h3"} and self.heading is not None:
            value = " ".join("".join(self.heading).split())
            if value:
                self.headings.append(value)
            self.heading = None

    def handle_data(self, data: str) -> None:
        if self.in_jsonld:
            self.jsonld_parts.append(data)
        if self.heading is not None:
            self.heading.append(data)


def arabic_fallback_slugs() -> set[str]:
    source = ROOT / "hugo-site/static/assets/js/ar-recipes.js"
    if not source.is_file():
        return set()
    match = re.search(r"const\s+R\s*=\s*\[(.*?)\n\];\s*const\s+recipes", source.read_text(encoding="utf-8"), re.S)
    if not match:
        return set()
    slugs = set()
    for line in match.group(1).splitlines():
        line = line.strip().rstrip(",")
        if line:
            row = ast.literal_eval(line)
            if isinstance(row, list) and len(row) == 6:
                slugs.add(str(row[0]))
    return slugs


AR_FALLBACK_SLUGS = arabic_fallback_slugs()


def inspect(route: dict[str, Any]) -> dict[str, Any]:
    source = ROOT / route["sourcePath"]
    if not source.is_file():
        return {
            "locale": route.get("locale", "en"),
            "sourcePath": route["sourcePath"],
            "publicPath": route.get("publicPath", ""),
            "features": ["missing-source"],
            "status": "missing",
        }
    raw_html = source.read_text(encoding="utf-8")
    parser = PageParser()
    parser.feed(raw_html)
    article_match = re.search(r"<article\b[^>]*>(.*?)</article\s*>", raw_html, re.I | re.S)
    if not article_match:
        article_match = re.search(
            r"""<div\b(?=[^>]*\bclass\s*=\s*(['"])[^'"]*\bcontent-page\b[^'"]*\1)[^>]*>(.*?)</div\s*>""",
            raw_html, re.I | re.S,
        )
        if article_match:
            article_body = article_match.group(2)
        else:
            article_body = ""
    else:
        article_body = article_match.group(1)
    article_tags = sorted({tag.lower() for tag in re.findall(r"</?([a-zA-Z][\w:-]*)\b", article_body)})
    markdown_unsupported_tags = sorted(set(article_tags) - MARKDOWN_ARTICLE_TAGS)
    recipe = next((found for doc in parser.jsonld if (found := find_recipe(doc))), None)
    features: list[str] = []
    if parser.iframe_sources or parser.video_sources or (recipe and recipe.get("video")):
        features.append("video-embed")
    if parser.table_count:
        features.append("html-table")
    if any("faq" in norm(h) or "frequently asked" in norm(h) or "أسئلة شائعة" in h for h in parser.headings):
        features.append("faq-section")
    if parser.custom_elements:
        features.append("custom-elements")
    if parser.form_count:
        features.append("form")
    if parser.details_count:
        features.append("details-summary")
    slug = Path(route.get("sourcePath", "")).stem
    if recipe is None:
        features.append("arabic-js-fallback" if route.get("locale") == "ar" and slug in AR_FALLBACK_SLUGS else "missing-recipe-jsonld")
    else:
        has_fallback = route.get("locale") == "ar" and slug in AR_FALLBACK_SLUGS
        if not recipe.get("recipeIngredient"):
            features.append("arabic-js-supplement" if has_fallback else "missing-schema-ingredients")
        if not recipe.get("recipeInstructions"):
            features.append("arabic-js-supplement" if has_fallback else "missing-schema-instructions")
        if recipe.get("video"):
            features.append("schema-video")
        if recipe.get("nutrition"):
            features.append("nutrition")
        if recipe.get("aggregateRating"):
            features.append("aggregate-rating")
        if isinstance(recipe.get("image"), list) and len(recipe["image"]) > 1:
            features.append("multiple-schema-images")
        keys = set(recipe)
        if any(k.lower().startswith("recipe") and k.lower() not in STANDARD_RECIPE_KEYS for k in keys):
            features.append("alternate-recipe-properties")
    if parser.image_missing_alt:
        features.append("missing-image-alt")
    nested_article_count = max(0, parser.tags.get("article", 0) - 1)
    if nested_article_count:
        features.append("nested-article-markup")
    if not features:
        features.append("standard-recipe")
    return {
        "locale": route.get("locale") or "en",
        "sourcePath": route["sourcePath"],
        "publicPath": route.get("publicPath", ""),
        "title": recipe.get("name", "") if recipe else "",
        "features": sorted(set(features)),
        "headings": parser.headings,
        "tagCounts": dict(parser.tags),
        "customElements": sorted(parser.custom_elements),
        "iframeSources": parser.iframe_sources,
        "videoSources": parser.video_sources,
        "imageCount": parser.image_count,
        "missingImageAlt": parser.image_missing_alt,
        "tableCount": parser.table_count,
        "formCount": parser.form_count,
        "hasRecipeJsonLd": recipe is not None,
        "recipeJsonLdKeys": sorted(recipe.keys()) if recipe else [],
        "status": "pass",
        "markdownArticleTags": article_tags,
        "markdownUnsupportedTags": markdown_unsupported_tags,
        "markdownCandidate": bool(article_match) and bool(article_body.strip()) and not markdown_unsupported_tags and parser.tags.get("article", 0) <= 1,
    }


def main() -> int:
    route_map = json.loads(ROUTE_MAP.read_text(encoding="utf-8"))
    routes = [
        route for route in route_map.get("routes", [])
        if route.get("contentType") == "recipe-detail"
    ]
    rows = [inspect(route) for route in routes]
    counts: Counter[str] = Counter()
    by_feature: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        counts.update(row["features"])
        for feature in row["features"]:
            by_feature[feature].append(row)
    representatives = {
        feature: [
            {key: row.get(key) for key in ("locale", "sourcePath", "publicPath", "title", "features")}
            for row in sorted(items, key=lambda item: (item["locale"] != "en", item["sourcePath"]))[:5]
        ]
        for feature, items in sorted(by_feature.items())
        if feature not in {"standard-recipe"}
    }
    blocked_tag_counts: Counter[str] = Counter(
        tag for row in rows if not row.get("markdownCandidate")
        for tag in row.get("markdownUnsupportedTags", [])
    )
    blocked_examples = [
        {
            "locale": row["locale"],
            "sourcePath": row["sourcePath"],
            "unsupportedTags": row.get("markdownUnsupportedTags", []),
        }
        for row in rows if not row.get("markdownCandidate")
    ][:20]
    report = {
        "recipeRouteCount": len(routes),
        "inspectedCount": len(rows),
        "missingSourceCount": sum(row["status"] == "missing" for row in rows),
        "featureCounts": dict(sorted(counts.items())),
        "markdownCandidateCount": sum(bool(row.get("markdownCandidate")) for row in rows),
        "markdownBlockedCount": sum(not row.get("markdownCandidate", False) for row in rows),
        "markdownBlockedTagCounts": dict(sorted(blocked_tag_counts.items())),
        "markdownBlockedExamples": blocked_examples,
        "representativeCandidates": representatives,
        "routes": rows,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "recipeRouteCount": report["recipeRouteCount"],
        "inspectedCount": report["inspectedCount"],
        "missingSourceCount": report["missingSourceCount"],
        "featureCounts": report["featureCounts"],
        "markdownCandidateCount": report["markdownCandidateCount"],
        "markdownBlockedCount": report["markdownBlockedCount"],
        "markdownBlockedTagCounts": report["markdownBlockedTagCounts"],
        "markdownBlockedExamples": report["markdownBlockedExamples"],
        "representativeCandidates": report["representativeCandidates"],
    }, ensure_ascii=False, indent=2))
    if len(routes) != 241 or len(rows) != len(routes) or report["missingSourceCount"]:
        raise SystemExit("Recipe structural matrix incomplete; refusing to proceed")
    print(f"Recipe structural matrix passed; report written to {OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
