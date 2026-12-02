#!/usr/bin/env python3
"""Give every local stylesheet a content-derived URL so browsers/CDNs cannot reuse stale CSS."""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {".git", "hugo-site", "node_modules", "public", "hugo-preview"}
LINK_RE = re.compile(r'(<link\\b[^>]*?\\bhref\\s*=\\s*)(["\'])([^"\']+)(\\2)', re.I)


def versioned_href(href: str) -> str:
    parsed = urlsplit(href)
    path = parsed.path
    if not path.lower().endswith(".css") or path.startswith(("http://", "https://", "//")):
        return href
    asset = (ROOT / path.lstrip("/")).resolve()
    if ROOT not in asset.parents or not asset.is_file():
        return href
    digest = hashlib.sha256(asset.read_bytes()).hexdigest()[:16]
    return f"{path}?v={digest}"


def rewrite_file(path: Path) -> int:
    original = path.read_text(encoding="utf-8")
    changed = 0

    def replace(match: re.Match[str]) -> str:
        nonlocal changed
        updated = versioned_href(match.group(3))
        if updated != match.group(3):
            changed += 1
        return match.group(1) + match.group(2) + updated + match.group(2)

    revised = LINK_RE.sub(replace, original)
    if revised != original:
        path.write_text(revised, encoding="utf-8")
    return changed


def self_test() -> None:
    sample = '<link rel="stylesheet" href="/assets/css/main.css?v=old">'
    expected = versioned_href("/assets/css/main.css")
    assert expected.startswith("/assets/css/main.css?v=")
    assert LINK_RE.sub(lambda m: m.group(1) + m.group(2) + versioned_href(m.group(3)) + m.group(2), sample).find(expected) >= 0
    print("CSS content-versioning self-test passed.")


def main() -> None:
    if "--self-test" in sys.argv:
        self_test()
        return
    html_files = [
        p for p in ROOT.rglob("*.html")
        if not any(part in EXCLUDED for part in p.relative_to(ROOT).parts)
    ]
    partial = ROOT / "hugo-site/layouts/partials/site/design-assets.html"
    targets = html_files + ([partial] if partial.is_file() else [])
    total = sum(rewrite_file(path) for path in targets)
    print(f"Applied content-derived cache versions to {total} local CSS links across {len(targets)} HTML/template files.")


if __name__ == "__main__":
    main()
