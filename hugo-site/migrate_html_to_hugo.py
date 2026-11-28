#!/usr/bin/env python3
"""Prepare Hugo-managed page sources from the preserved MRecipes HTML snapshot.

The original files in static/ are immutable in Git. This script runs only in CI's
checkout, extracts page metadata into Hugo front matter, and moves each complete
HTML document into Hugo's generated-content tree. The raw-document layout emits
the original document unchanged, retaining all head metadata and page behavior.
"""
from __future__ import annotations

import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
CONTENT = ROOT / "generated-content"
REPORT = ROOT.parent / "hugo-preview" / "hugo-content-migration.json"
VERIFICATION = {"googledd5a51d8de510678.html"}
class Metadata(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lang = ""
        self.title = ""
        self.description = ""
        self.in_title = False
        self.title_parts = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.lang = attrs.get("lang", "")
        elif tag == "title":
            self.in_title = True
        elif tag == "meta" and (attrs.get("name") or "").lower() == "description":
            self.description = (attrs.get("content") or "").strip()
    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)

def yaml_quote(value: str) -> str:
    # JSON strings are valid YAML double-quoted scalars.
    return json.dumps(value, ensure_ascii=False)

if not STATIC.is_dir():
    raise SystemExit("Missing preserved Hugo static snapshot.")
CONTENT.mkdir(parents=True, exist_ok=True)
REPORT.parent.mkdir(parents=True, exist_ok=True)
pages = []
skipped = []
for source in sorted(STATIC.rglob("*.html")):
    rel = source.relative_to(STATIC).as_posix()
    if source.name in VERIFICATION:
        skipped.append({"path": rel, "reason": "Google verification file must remain byte-exact as a static file"})
        continue
    raw = source.read_text(encoding="utf-8")
    parser = Metadata()
    parser.feed(raw)
    title = " ".join("".join(parser.title_parts).split())
    locale = parser.lang or (rel.split("/", 1)[0] if "/" in rel else "en")
    if locale not in {"en", "ar", "fr", "es", "ru"}:
        locale = "en"
    # Preserve exact public route, including .html suffix and locale directory.
    route = "/" + rel
    if rel == "index.html":
        route = "/"
    elif rel.endswith("/index.html"):
        route = "/" + rel[:-len("index.html")]
    target = CONTENT / (rel + ".md")
    target.parent.mkdir(parents=True, exist_ok=True)
    front_matter = (
        "---\n"
        f"title: {yaml_quote(title)}\n"
        f"description: {yaml_quote(parser.description)}\n"
        f"language: {yaml_quote(locale)}\n"
        f"url: {yaml_quote(route)}\n"
        'layout: "raw-document"\n'
        'outputs: ["HTML"]\n'
        "build:\n"
        '  render: "always"\n'
        "---\n"
    )
    target.write_text(front_matter + raw, encoding="utf-8", newline="")
    pages.append({
        "source": rel,
        "content": target.relative_to(ROOT).as_posix(),
        "url": route,
        "language": locale,
        "title": title,
        "source_sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
    })
    # Remove only from the CI working tree so Hugo does not copy a duplicate
    # static file over the content-rendered page. Git retains the baseline file.
    source.unlink()

if len(pages) < 270:
    raise SystemExit(f"Expected at least 270 HTML pages to migrate; found {len(pages)}")
report = {
    "format": 1,
    "mode": "Hugo page content with byte-preserved raw HTML documents",
    "page_count": len(pages),
    "skipped": skipped,
    "pages": pages,
}
REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Prepared {len(pages)} Hugo-managed pages; skipped {len(skipped)} verification file(s).")
