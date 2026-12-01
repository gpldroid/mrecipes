#!/usr/bin/env python3
"""Add safe accessibility labels and intrinsic dimensions to public image tags."""
from __future__ import annotations

import argparse
from html import escape
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
IMG_RE = re.compile(r"<img\\b[^>]*>", re.I | re.S)
ATTR_RE = re.compile(r"""([^\\s=/>]+)\\s*(?:=\\s*(?:"([^"]*)"|'([^']*)'|([^\\s>]+)))?""")

def attrs_for(tag: str) -> dict[str, str]:
    body = re.sub(r"^<img\\b|/?>$", "", tag.strip(), flags=re.I).strip()
    attrs = {}
    for match in ATTR_RE.finditer(body):
        attrs[match.group(1).lower()] = next((v for v in match.groups()[1:] if v is not None), "")
    return attrs

def set_attr(tag: str, name: str, value: str) -> str:
    pattern = re.compile(r"(\\s" + re.escape(name) + r"\\s*=\\s*)(?:"[^"]*"|'[^']*'|[^\\s>]+)", re.I)
    quoted = f'{name}="{escape(value, quote=True)}"'
    if pattern.search(tag):
        return pattern.sub(lambda match: match.group(1) + f'"{escape(value, quote=True)}"', tag, count=1)
    return tag[:-1].rstrip() + " " + quoted + ">"

def fallback_alt(attrs: dict[str, str], src: str) -> str:
    for key in ("title", "aria-label"):
        if attrs.get(key, "").strip():
            return attrs[key].strip()
    name = Path(unquote(urlsplit(src).path)).stem
    name = re.sub(r"-(?:card|featured|step)(?:-\\d+)?$", "", name, flags=re.I)
    return re.sub(r"\\s+", " ", name.replace("-", " ").replace("_", " ")).strip().capitalize()

def transform_tag(tag: str) -> str:
    attrs = attrs_for(tag)
    src = attrs.get("src", "").strip()
    if not src:
        return tag
    result = tag
    if "alt" not in attrs:
        result = set_attr(result, "alt", fallback_alt(attrs, src))
    role = "featured" if "recipe-image" in attrs.get("class", "") else "card"
    width, height = (1200, 675) if role == "featured" else (1200, 900)
    if "width" not in attrs:
        result = set_attr(result, "width", str(width))
    if "height" not in attrs:
        result = set_attr(result, "height", str(height))
    if "decoding" not in attrs:
        result = set_attr(result, "decoding", "async")
    if "loading" not in attrs:
        result = set_attr(result, "loading", "lazy")
    return result

def self_test() -> None:
    source = '<img src="/assets/images/recipes/lemon-cake.webp">'
    result = transform_tag(source)
    assert 'alt="Lemon cake"' in result
    assert 'width="1200"' in result and 'height="900"' in result
    assert 'loading="lazy"' in result and 'decoding="async"' in result
    decorative = transform_tag('<img src="/decorative.svg" alt="">')
    assert 'alt=""' in decorative
    assert 'width="1200"' in decorative
    print("Image accessibility self-test passed.")

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    changed = 0
    for page in sorted(args.root.rglob("*.html")):
        if any(part in {".git", "hugo-site", "node_modules"} for part in page.parts):
            continue
        raw = page.read_text(encoding="utf-8")
        updated = IMG_RE.sub(lambda match: transform_tag(match.group(0)), raw)
        if updated != raw:
            page.write_text(updated, encoding="utf-8")
            changed += 1
    print(f"Image accessibility pass updated {changed} HTML pages.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
