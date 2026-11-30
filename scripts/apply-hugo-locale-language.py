#!/usr/bin/env python3
"""Apply truthful content-language attributes to Hugo's final HTML artifact."""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from seo_locale_policy import load_locale_status_map


def set_html_language(html: str, language: str, direction: str) -> str:
    def update(match: re.Match[str]) -> str:
        tag = match.group(0)
        if re.search(r'\blang=["\'][^"\']*["\']', tag, re.I):
            tag = re.sub(r'\blang=["\'][^"\']*["\']', f'lang="{language}"', tag, count=1, flags=re.I)
        else:
            tag = tag[:-1] + f' lang="{language}">'
        if re.search(r'\bdir=["\'][^"\']*["\']', tag, re.I):
            tag = re.sub(r'\bdir=["\'][^"\']*["\']', f'dir="{direction}"', tag, count=1, flags=re.I)
        else:
            tag = tag[:-1] + f' dir="{direction}">'
        return tag

    return re.sub(r'<html\b[^>]*>', update, html, count=1, flags=re.I)


def self_test() -> None:
    source = '<!doctype html><html lang="fr" dir="ltr"><head></head><body></body></html>'
    expected = '<!doctype html><html lang="en" dir="ltr"><head></head><body></body></html>'
    assert set_html_language(source, "en", "ltr") == expected
    print("Hugo locale-language patch self-test passed.")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--site-dir", default="public")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0

    root = Path(__file__).resolve().parents[1]
    output_root = (root / args.site_dir).resolve()
    statuses = load_locale_status_map(root)
    updated = 0
    errors: list[str] = []
    for public_path, status in sorted(statuses.items()):
        if status != "duplicate":
            continue
        target = output_root / public_path.lstrip("/")
        if not target.is_file():
            errors.append(f"{public_path}: Hugo output is missing for a confirmed English duplicate")
            continue
        html = target.read_text(encoding="utf-8")
        revised = set_html_language(html, "en", "ltr")
        if revised != html:
            target.write_text(revised, encoding="utf-8")
            updated += 1
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Applied truthful English language attributes to {updated} Hugo duplicate page(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
