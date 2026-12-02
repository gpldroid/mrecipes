#!/usr/bin/env python3
"""Give local stylesheets content-derived URLs without damaging URL parameters."""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {".git", "hugo-site", "node_modules", "public", "hugo-preview"}
LINK_RE = re.compile(r'(<link\\b[^>]*?\\bhref\\s*=\\s*)(["\\'])([^"\\']+)(\\2)', re.I)


def versioned_href(href: str) -> str:
    parsed = urlsplit(href)
    # Only rewrite same-site paths. urlsplit stores protocol-relative hosts in netloc.
    if parsed.scheme or parsed.netloc or not parsed.path.lower().endswith(".css"):
        return href

    asset = (ROOT / unquote(parsed.path).lstrip("/")).resolve()
    if ROOT not in asset.parents or not asset.is_file():
        return href

    digest = hashlib.sha256(asset.read_bytes()).hexdigest()[:16]
    query = [(key, value) for key, value in parse_qsl(parsed.query, keep_blank_values=True) if key != "v"]
    query.append(("v", digest))
    return urlunsplit(("", "", parsed.path, urlencode(query), parsed.fragment))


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
    css = ROOT / "assets/css/main.css"
    if not css.is_file():
        raise AssertionError(f"Expected stylesheet missing: {css}")
    digest = hashlib.sha256(css.read_bytes()).hexdigest()[:16]
    base = "/assets/css/main.css"
    expected = f"{base}?v={digest}"
    assert versioned_href(base) == expected
    assert versioned_href(base + "?theme=dark#top") == f"{base}?theme=dark&v={digest}#top"
    assert versioned_href(base + "?v=old&theme=dark") == f"{base}?theme=dark&v={digest}"
    assert versioned_href("https://cdn.example.test/main.css") == "https://cdn.example.test/main.css"
    assert versioned_href("//cdn.example.test/main.css") == "//cdn.example.test/main.css"
    assert versioned_href("/assets/css/not-present.css") == "/assets/css/not-present.css"
    sample = '<link rel="stylesheet" href="/assets/css/main.css?v=old">'
    rewritten = LINK_RE.sub(
        lambda match: match.group(1) + match.group(2) + versioned_href(match.group(3)) + match.group(2),
        sample,
    )
    assert expected in rewritten
    print("CSS content-versioning self-test passed (hashes, query strings, fragments, external URLs, missing files).")


def main() -> None:
    if "--self-test" in sys.argv:
        self_test()
        return
    html_files = [
        path for path in ROOT.rglob("*.html")
        if not any(part in EXCLUDED for part in path.relative_to(ROOT).parts)
    ]
    partial = ROOT / "hugo-site/layouts/partials/site/design-assets.html"
    targets = html_files + ([partial] if partial.is_file() else [])
    total = sum(rewrite_file(path) for path in targets)
    print(f"Applied content-derived cache versions to {total} local CSS links across {len(targets)} HTML/template files.")


if __name__ == "__main__":
    main()
