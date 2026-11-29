#!/usr/bin/env python3
"""Validate every native Hugo recipe card points to a real native preview page."""
from __future__ import annotations

import argparse
import json
import sys
from html.parser import HTMLParser
from pathlib import Path


class RecipeCards(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cards: list[list[str]] = []
        self.current: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "article" and "recipe-card" in (attributes.get("class") or "").split():
            if self.current is not None:
                raise ValueError("Nested recipe-card article encountered")
            self.current = []
        elif tag == "a" and self.current is not None:
            href = attributes.get("href")
            if href:
                self.current.append(href)

    def handle_endtag(self, tag: str) -> None:
        if tag == "article" and self.current is not None:
            self.cards.append(self.current)
            self.current = None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--site-dir", type=Path, required=True)
    parser.add_argument(
        "--report",
        type=Path,
        default=Path("hugo-site/.migration-report.json"),
    )
    args = parser.parse_args()
    site_dir = args.site_dir.resolve()
    report_path = args.report
    if not report_path.is_absolute():
        report_path = Path.cwd() / report_path
    if not site_dir.is_dir():
        raise SystemExit(f"Site output directory does not exist: {site_dir}")
    if not report_path.is_file():
        raise SystemExit(f"Hugo migration report does not exist: {report_path}")

    report = json.loads(report_path.read_text(encoding="utf-8"))
    entries = report.get("native_preview_entries")
    if not isinstance(entries, list) or not entries:
        raise SystemExit("Migration report contains no native preview entries")

    index_path = site_dir / "__hugo-native" / "index.html"
    if not index_path.is_file():
        raise SystemExit(f"Native Hugo preview index missing: {index_path}")

    index = RecipeCards()
    index.feed(index_path.read_text(encoding="utf-8"))
    expected = {
        f"/__hugo-native/{item['locale']}/{item['slug']}/"
        for item in entries
    }
    failures: list[str] = []
    if len(index.cards) != len(entries):
        failures.append(
            f"Index card count mismatch: {len(index.cards)} != {len(entries)}"
        )

    seen: set[str] = set()
    for number, links in enumerate(index.cards, start=1):
        if len(links) != 2:
            failures.append(f"Card {number} should have two links, found {len(links)}")
            continue
        if links[0] != links[1]:
            failures.append(f"Card {number} image/title links differ: {links}")
        destination = links[0]
        if destination not in expected:
            failures.append(f"Card {number} links outside native preview: {destination}")
            continue
        seen.add(destination)
        target = site_dir / destination.lstrip("/") / "index.html"
        if not target.is_file():
            failures.append(f"Card destination does not exist: {destination}")

    missing = expected - seen
    if missing:
        failures.extend(f"Missing native preview card: {url}" for url in sorted(missing))

    if failures:
        print("\\n".join(f"ERROR: {failure}" for failure in failures), file=sys.stderr)
        return 1

    print(
        f"Native Hugo preview links passed: {len(index.cards)} cards point to "
        "their matching generated native recipe pages."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
