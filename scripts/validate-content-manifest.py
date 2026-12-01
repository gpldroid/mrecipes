#!/usr/bin/env python3
"""Validate public HTML inventory, approved route contract, and current Git blobs."""
from __future__ import annotations
import json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROUTE_MAP = ROOT / "migration/phase-2-route-map.json"
MANIFEST = ROOT / "migration/content-manifest.json"

def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

def git_blob(path: str) -> str:
    return subprocess.run(["git", "hash-object", "--", path], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()

def main() -> None:
    route_map, manifest = load(ROUTE_MAP), load(MANIFEST)
    public_routes = [r for r in route_map["routes"]
                     if not r["sourcePath"].startswith(("hugo-site/", "."))]
    expected = {r["sourcePath"]: r for r in public_routes}
    actual = {p["path"]: p for p in manifest["pages"]}
    errors = []
    if len(expected) != len(public_routes):
        errors.append("route map contains duplicate public source paths")
    if len(actual) != len(manifest["pages"]):
        errors.append("content manifest contains duplicate page paths")
    if set(actual) != set(expected):
        errors.append(f"manifest path mismatch: missing={sorted(set(expected)-set(actual))[:10]}, extra={sorted(set(actual)-set(expected))[:10]}")
    for path, route in expected.items():
        page = actual.get(path)
        if page is None: continue
        for field, source_field in (("publicPath","publicPath"),("locale","locale"),
            ("type","contentType"),("sizeBytes","bytes"),("blobSha","gitBlobSha"),
            ("targetHugoPermalink","targetHugoPermalink")):
            if page.get(field) != route.get(source_field):
                errors.append(f"{path}: {field} differs from approved route map")
        if route.get("publicPath") != route.get("targetHugoPermalink"):
            errors.append(f"{path}: public permalink differs from migration contract")
        source = ROOT / path
        if not source.is_file():
            errors.append(f"{path}: source file missing"); continue
        if source.stat().st_size != route.get("bytes"):
            errors.append(f"{path}: byte size differs from route map")
        if git_blob(path) != route.get("gitBlobSha"):
            errors.append(f"{path}: Git blob differs from approved route map; run update-content-inventory.py --write --reason ...")
    if manifest.get("summary", {}).get("publicHtmlFiles") != len(expected):
        errors.append("manifest summary publicHtmlFiles does not match route inventory")
    recipe_count = sum(r["contentType"] == "recipe-detail" for r in public_routes)
    if manifest.get("summary", {}).get("recipeDetailRoutes") != recipe_count:
        errors.append(f"manifest recipeDetailRoutes should be {recipe_count}")
    if errors: raise SystemExit("\n".join(errors))
    print(f"Content inventory verified: {len(expected)} public routes, {recipe_count} recipe routes; paths, metadata and Git blobs match.")

if __name__ == "__main__": main()
