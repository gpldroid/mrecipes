#!/usr/bin/env python3
"""Verify that Hugo's final public artifact preserves the prepared SEO head metadata."""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.parse
from html.parser import HTMLParser
from pathlib import Path
from seo_locale_policy import load_locale_status_map, status_for_path

DOMAIN = "https://mrecipes.online"
EXCLUDED_VERIFICATION = "googledd5a51d8de510678.html"


class HeadMetadata(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.html_lang = ""
        self.html_dir = ""
        self.in_title = False
        self.descriptions: list[str] = []
        self.robots: list[str] = []
        self.canonicals: list[str] = []
        self.hreflang: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        values = {key.lower(): (value or "") for key, value in attrs}
        if tag.lower() == "html":
            self.html_lang = values.get("lang", "").strip().lower()
            self.html_dir = values.get("dir", "").strip().lower()
        elif tag.lower() == "title":
            self.in_title = True
        elif tag.lower() == "meta":
            name = values.get("name", "").strip().lower()
            if name == "description":
                self.descriptions.append(values.get("content", "").strip())
            elif name == "robots":
                self.robots.append(values.get("content", "").strip().lower())
        elif tag.lower() == "link":
            rel = {part.lower() for part in values.get("rel", "").split()}
            if "canonical" in rel:
                self.canonicals.append(values.get("href", "").strip())
            if "alternate" in rel and values.get("hreflang") and values.get("href"):
                self.hreflang.append((values["hreflang"].strip().lower(), values["href"].strip()))

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self.in_title = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)

    @property
    def title(self) -> str:
        return " ".join(" ".join(self.title_parts).split())


def parse_html(path: Path) -> HeadMetadata:
    parser = HeadMetadata()
    parser.feed(path.read_text(encoding="utf-8"))
    parser.close()
    return parser


def validate_page(source: HeadMetadata, output: HeadMetadata, public_path: str, route_paths: set[str], source_path: Path | None = None, source_root: Path | None = None, status_map: dict[str, str] | None = None) -> list[str]:
    errors: list[str] = []
    if public_path == "/404.html":
        return errors
    if not source.title:
        errors.append("prepared source is missing title")
    if len(source.descriptions) != 1 or not 50 <= len(source.descriptions[0]) <= 160:
        errors.append(f"prepared source description count/length invalid: {len(source.descriptions)}")
    if len(source.robots) != 1:
        errors.append(f"prepared source robots count invalid: {len(source.robots)}")
    if len(source.canonicals) != 1:
        errors.append(f"prepared source canonical count invalid: {len(source.canonicals)}")

    canonical_path = ""
    if len(source.canonicals) == 1:
        canonical = urllib.parse.urlsplit(source.canonicals[0])
        canonical_path = canonical.path
        if (canonical.scheme != "https" or canonical.netloc.lower() != "mrecipes.online"
                or canonical.query or canonical.fragment or canonical.path not in route_paths):
            errors.append(f"prepared source canonical is invalid or unresolved: {source.canonicals[0]}")

    robots = {token.strip() for token in source.robots[0].split(",") if token.strip()} if len(source.robots) == 1 else set()
    excluded_from_index = bool(
        source_path
        and status_for_path(public_path, source_root or Path(".").resolve(), status_map)
        in {"stub", "duplicate", "pending"}
    )
    if source_path:
        locale_status = status_for_path(public_path, source_root or Path(".").resolve(), status_map)
        parts = Path(public_path.lstrip("/")).parts
        route_locale = parts[0] if parts and parts[0] in {"ar", "fr", "es", "ru"} else "en"
        if locale_status == "duplicate":
            if output.html_lang != "en" or output.html_dir != "ltr":
                errors.append(f"English duplicate language must be en/ltr; found {output.html_lang!r}/{output.html_dir!r}")
        elif locale_status in {"stub", "pending"}:
            allowed_langs = {route_locale, source.html_lang} - {""}
            if output.html_lang not in allowed_langs:
                errors.append(f"noindex {locale_status} language must be one of {sorted(allowed_langs)}; found {output.html_lang!r}")
            expected_dir = "rtl" if output.html_lang == "ar" else "ltr"
            if output.html_dir != expected_dir:
                errors.append(f"noindex {locale_status} direction must be {expected_dir!r}; found {output.html_dir!r}")
        elif output.html_lang != source.html_lang or output.html_dir != source.html_dir:
            errors.append(
                f"translated page language/direction changed: source={source.html_lang!r}/{source.html_dir!r}, "
                f"output={output.html_lang!r}/{output.html_dir!r}"
            )
    if excluded_from_index:
        slug = public_path.rsplit("/", 1)[-1]
        locale_status = status_for_path(public_path, source_root or Path(".").resolve(), status_map)
        expected = f"/recipes/{slug}" if locale_status == "duplicate" else public_path
        if "noindex" not in robots or "follow" not in robots:
            errors.append(f"prepared source {locale_status} recipe must be noindex,follow")
        if canonical_path != expected:
            errors.append(f"prepared source {locale_status} canonical should be {expected}, found {canonical_path}")
        if locale_status == "pending" and source.hreflang:
            errors.append("pending editorial-review page must omit hreflang alternates")
    elif "index" not in robots or "follow" not in robots or "noindex" in robots or "nofollow" in robots:
        errors.append("prepared source robots must allow index,follow")

    allowed = {"en", "ar", "fr", "es", "ru", "x-default"}
    seen: set[str] = set()
    for language, href in source.hreflang:
        if language not in allowed:
            errors.append(f"unsupported source hreflang: {language}")
        if language in seen:
            errors.append(f"duplicate source hreflang: {language}")
        seen.add(language)
        alternate = urllib.parse.urlsplit(href)
        if (alternate.scheme != "https" or alternate.netloc.lower() != "mrecipes.online"
                or alternate.query or alternate.fragment or alternate.path not in route_paths):
            errors.append(f"source hreflang {language} target is invalid/unresolved: {href}")

    fields = ("title", "descriptions", "robots", "canonicals", "hreflang")
    for field in fields:
        if getattr(source, field) != getattr(output, field):
            errors.append(f"Hugo output changed {field}: source={getattr(source, field)!r}; output={getattr(output, field)!r}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default="migration/content-manifest.json")
    parser.add_argument("--source-dir", default=".")
    parser.add_argument("--site-dir", default="public")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        html = """<!doctype html><html><head><title>Example page</title>
        <meta name="description" content="A valid description with enough characters to pass the SEO length validation.">
        <meta name="robots" content="index,follow"><link rel="canonical" href="https://mrecipes.online/">
        <link rel="alternate" hreflang="en" href="https://mrecipes.online/"></head><body></body></html>"""
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.html"
            path.write_text(html, encoding="utf-8")
            sample = parse_html(path)
            assert not validate_page(sample, sample, "/", {"/"})

            # Incomplete localized recipe stubs must follow the same noindex policy
            # as complete pages that duplicate the English source.
            stub_root = Path(directory) / "site"
            stub_page = stub_root / "ar" / "article" / "sample.html"
            stub_page.parent.mkdir(parents=True)
            stub_html = """<!doctype html><html lang="ar" dir="rtl"><head>
            <title>وصفة تجريبية</title>
            <meta name="description" content="وصفة عربية تجريبية تحتوي على وصف واضح ومعلومات كافية عن المكونات وطريقة التحضير.">
            <meta name="robots" content="noindex,follow">
            <link rel="canonical" href="https://mrecipes.online/recipes/sample.html">
            </head><body></body></html>"""
            stub_page.write_text(stub_html, encoding="utf-8")
            stub_meta = parse_html(stub_page)
            stub_errors = validate_page(
                stub_meta, stub_meta, "/ar/article/sample.html",
                {"/ar/article/sample.html", "/recipes/sample.html"},
                stub_page, stub_root, {"/ar/article/sample.html": "stub"},
            )
            assert not stub_errors, stub_errors

            pending_page = stub_root / "fr" / "article" / "pending.html"
            pending_page.parent.mkdir(parents=True)
            pending_html = """<!doctype html><html lang="fr" dir="ltr"><head>
            <title>Recette en attente de relecture</title>
            <meta name="description" content="Une recette française complète en attente de relecture éditoriale dans sa langue avant publication et indexation.">
            <meta name="robots" content="noindex,follow">
            <link rel="canonical" href="https://mrecipes.online/fr/article/pending.html">
            </head><body></body></html>"""
            pending_page.write_text(pending_html, encoding="utf-8")
            pending_meta = parse_html(pending_page)
            pending_errors = validate_page(
                pending_meta, pending_meta, "/fr/article/pending.html",
                {"/fr/article/pending.html"}, pending_page, stub_root,
                {"/fr/article/pending.html": "pending"},
            )
            assert not pending_errors, pending_errors
        print("Hugo head metadata validator self-test passed, including stubs and pending editorial-review pages.")
        return 0

    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    pages = manifest.get("pages", [])
    expected = manifest.get("summary", {}).get("hugoManagedHtmlPages")
    managed = [page for page in pages if page.get("path") != EXCLUDED_VERIFICATION]
    if len(managed) != expected:
        raise SystemExit(f"Manifest managed-route count mismatch: expected {expected}, found {len(managed)}")
    route_paths = {page["publicPath"] for page in managed}
    source_root, site_root = Path(args.source_dir), Path(args.site_dir)
    status_map = load_locale_status_map(source_root)
    errors: list[str] = []
    checked = 0
    for page in managed:
        source = source_root / page["path"]
        public_path = page["publicPath"]
        output = site_root / public_path.lstrip("/")
        if public_path.endswith("/"):
            output = output / "index.html"
        if not source.is_file():
            errors.append(f"{page['path']}: prepared source file missing")
            continue
        if not output.is_file():
            errors.append(f"{public_path}: Hugo output file missing")
            continue
        try:
            source_meta = parse_html(source)
            output_meta = parse_html(output)
        except (OSError, UnicodeDecodeError) as exc:
            errors.append(f"{public_path}: cannot parse HTML: {exc}")
            continue
        for error in validate_page(source_meta, output_meta, public_path, route_paths, source, source_root, status_map):
            errors.append(f"{public_path}: {error}")
        checked += 1
    if errors:
        print(f"Hugo head metadata parity failed: {len(errors)} issue(s) across {checked} routes.")
        for error in errors[:100]:
            print("ERROR: " + error)
        return 1
    print(f"Hugo head metadata parity passed: {checked}/{expected} managed routes preserve title, description, robots, canonical and hreflang metadata.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
