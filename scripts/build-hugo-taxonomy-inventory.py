#!/usr/bin/env python3
"""Build a source-faithful cuisine/category inventory from normalized recipe records."""
from __future__ import annotations
import json
from collections import defaultdict
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from seo_locale_policy import compute_locale_status_map

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "hugo-site" / "generated-data" / "recipes"
OUTPUT = ROOT / "hugo-site" / "generated-data" / "taxonomy-inventory.json"

def values(value):
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]

def main():
    files = sorted(DATA.glob("*/*.json"))
    locale_status = compute_locale_status_map(ROOT)
    english_recipes = [
        path for path in (ROOT / "recipes").glob("*.html")
        if path.name not in {"index.html", "recipe-template.html"}
    ]
    expected_records = len(english_recipes) + sum(status == "translated" for status in locale_status.values())
    if len(files) != expected_records:
        raise SystemExit(
            f"Expected {expected_records} indexable normalized recipe records "
            f"(English plus fully translated locales), found {len(files)}."
        )
    inventory = {
        "schemaVersion": 1,
        "generatedFrom": "hugo-site/generated-data/recipes/**/*.json",
        "policy": "Only explicit recipeCategory and recipeCuisine source values are included; no labels or classifications are inferred.",
        "recipeRecordCount": len(files),
        "taxonomies": {},
    }
    for field, taxonomy_name in (("recipeCategory", "categories"), ("recipeCuisine", "cuisines")):
        grouped = defaultdict(list)
        for path in files:
            record = json.loads(path.read_text(encoding="utf-8"))
            locale = record.get("locale", path.parent.name)
            slug = record.get("slug", path.stem)
            for value in values(record.get(field)):
                grouped[value].append({"locale": locale, "slug": slug, "url": record.get("url", "")})
        inventory["taxonomies"][taxonomy_name] = [
            {"value": value, "recipeCount": len(refs), "recipes": sorted(refs, key=lambda x: (x["locale"], x["slug"]))}
            for value, refs in sorted(grouped.items(), key=lambda item: item[0].casefold())
        ]
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"Taxonomy inventory built from {len(files)} records: "
        f"{len(inventory['taxonomies']['categories'])} categories, "
        f"{len(inventory['taxonomies']['cuisines'])} cuisines."
    )

if __name__ == "__main__":
    main()
