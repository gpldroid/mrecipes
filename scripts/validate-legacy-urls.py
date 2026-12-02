#!/usr/bin/env python3
"""Validate that every legacy public URL remains served or has an explicit redirect."""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
ROUTE_MAP = ROOT / "migration" / "phase-2-route-map.json"
REDIRECTS = ROOT / "migration" / "redirects.json"


def fail(message: str) -> None:
    raise SystemExit(message)


def normalized_path(value: str) -> str:
    if not isinstance(value, str) or not value.startswith("/") or value.startswith("//"):
        fail(f"Invalid redirect path: {value!r}")
    parsed = urlsplit(value)
    if parsed.scheme or parsed.netloc or parsed.query or parsed.fragment:
        fail(f"Redirect paths must be local paths without query/fragment: {value!r}")
    if re.search(r"\\|(?:^|/)\\.\\.(?:/|$)", value):
        fail(f"Unsafe redirect path: {value!r}")
    return value


def main() -> None:
    route_map = json.loads(ROUTE_MAP.read_text(encoding="utf-8"))
    contract = json.loads(REDIRECTS.read_text(encoding="utf-8"))
    redirects = contract.get("redirects")
    if not isinstance(redirects, list):
        fail("migration/redirects.json must contain a redirects array")

    redirect_map: dict[str, str] = {}
    for item in redirects:
        if not isinstance(item, dict):
            fail(f"Invalid redirect record: {item!r}")
        source = normalized_path(item.get("from"))
        target = normalized_path(item.get("to"))
        if source == target:
            fail(f"Redundant self-redirect: {source}")
        if source in redirect_map:
            fail(f"Duplicate redirect source: {source}")
        redirect_map[source] = target

    # The route map also records the preserved Hugo static mirror. Validate only
    # the canonical root-site inventory, not duplicate mirror entries.
    routes = [
        route for route in route_map.get("routes", [])
        if not route.get("sourcePath", "").startswith(("hugo-site/", "."))
    ]
    legacy_paths: set[str] = set()
    for route in routes:
        old_path = normalized_path(route.get("publicPath"))
        new_path = normalized_path(route.get("targetHugoPermalink"))
        if old_path in legacy_paths:
            fail(f"Duplicate legacy public path in route map: {old_path}")
        legacy_paths.add(old_path)
        if old_path != new_path and redirect_map.get(old_path) != new_path:
            fail(f"Legacy URL has no matching explicit redirect: {old_path} -> {new_path}")
        if old_path == new_path and old_path in redirect_map:
            fail(f"Redirect source is already served at its legacy path: {old_path}")

    for source, target in redirect_map.items():
        if source in legacy_paths:
            fail(f"Redirect source conflicts with a preserved legacy route: {source}")
        seen = {source}
        current = target
        while current in redirect_map:
            if current in seen:
                fail(f"Redirect loop detected from {source}")
            seen.add(current)
            current = redirect_map[current]
        if current == source:
            fail(f"Redirect loop detected from {source}")

    if len(routes) != 282:
        fail(f"Expected 282 root public HTML routes (281 Hugo-managed plus one verification file), found {len(routes)}")

    changed = sum(
        1 for route in routes
        if route["publicPath"] != route["targetHugoPermalink"]
    )
    print(
        f"Legacy URL contract passed: {len(routes)} routes checked, "
        f"{len(redirect_map)} explicit redirects, {changed} changed legacy paths."
    )


if __name__ == "__main__":
    main()
