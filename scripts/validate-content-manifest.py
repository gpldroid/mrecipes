#!/usr/bin/env python3
"""Validate the canonical public HTML inventory against the route contract and Git blobs."""
from __future__ import annotations
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROUTE_MAP = ROOT / "migration" / "phase-2-route-map.json"
MANIFEST = ROOT / "migration" / "content-manifest.json"

def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

def git_blob(path: str) -> str:
    result = subprocess.run(
        ["git", "hash-object", "--", path], cwd=ROOT, check=True,
        capture_output=True, text=True,
    )
    return result.stdout.strip()

def main() -> None:
    route_map = load(ROUTE_MAP)
    manifest = load(MANIFEST)
    public_routes = [
        route for route in route_map["routes"]
        if not route["sourcePath"].startswith("hugo-site/")
        and not route["sourcePath"].startswith(".")
    ]
    expected = {
        route["sourcePath"]: route for route in public_routes
    }
    actual = {page["path"]: page for page in manifest["pages"]}
    errors = []
    if len(expected) != 282:
        errors.append(f"route map public HTML inventory expected 282, found {len(expected)}")
    if set(actual) != set(expected):
        errors.append(
            f"manifest path mismatch: missing={sorted(set(expected)-set(actual))[:10]}, "
            f"extra={sorted(set(actual)-set(expected))[:10]}"
        )
    for path, route in expected.items():
        page = actual.get(path)
        if not page:
            continue
        for field, source_field in (
            ("publicPath", "publicPath"), ("locale", "locale"),
            ("type", "contentType"), ("sizeBytes", "bytes"),
            ("blobSha", "gitBlobSha"),
            ("targetHugoPermalink", "targetHugoPermalink"),
        ):
            if page.get(field) != route.get(source_field):
                errors.append(f"{path}: {field} differs from approved route map")
        source = ROOT / path
        if not source.is_file():
            errors.append(f"{path}: source file missing")
            continue
        current_blob = git_blob(path)
        if current_blob != route["gitBlobSha"]:
            errors.append(f"{path}: Git blob differs from phase-2 route baseline")
    if manifest.get("summary", {}).get("publicHtmlFiles") != len(expected):
        errors.append("manifest summary publicHtmlFiles does not match route inventory")
    recipe_count = sum(1 for route in public_routes if route["contentType"] == "recipe-detail")
    if recipe_count != 241 or manifest.get("summary", {}).get("recipeDetailRoutes") != recipe_count:
        errors.append(f"recipe route inventory expected 241, found {recipe_count}")
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Content manifest verified: {len(expected)} public HTML routes, {recipe_count} recipe routes; all Git blob hashes match.")

if __name__ == "__main__":
    main()
