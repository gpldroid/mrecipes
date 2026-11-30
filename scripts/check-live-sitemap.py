#!/usr/bin/env python3
"""Crawl all live sitemap URLs and all Hugo-managed public routes.

Uses only the Python standard library. This is a bounded, read-only GET crawl:
- accepts only HTTPS URLs on the configured canonical host;
- rejects duplicate or off-host sitemap entries;
- follows normal redirects but requires the final URL to remain on that host;
- requires HTTP 200 and an HTML content type for every sitemap/managed route;
- uses a small worker pool and retries transient failures.
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from html.parser import HTMLParser
from pathlib import Path
from seo_locale_policy import is_untranslated_duplicate

ROOT = Path(__file__).resolve().parents[1]

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 MRecipesLiveAudit/1.0"
)
REQUIRED_HOME_PATHS = {"/", "/ar/", "/fr/", "/es/", "/ru/"}


def parse_sitemap(payload: bytes, base_url: str) -> list[str]:
    root = ET.fromstring(payload)
    if not root.tag.endswith("urlset"):
        raise ValueError(f"Expected sitemap urlset, received {root.tag!r}")
    base = urllib.parse.urlsplit(base_url)
    expected_netloc = base.netloc.lower()
    urls: list[str] = []
    for node in root.iter():
        if not node.tag.endswith("loc") or not (node.text or "").strip():
            continue
        value = (node.text or "").strip()
        parsed = urllib.parse.urlsplit(value)
        if parsed.scheme != "https" or parsed.netloc.lower() != expected_netloc:
            raise ValueError(f"Off-host or non-HTTPS sitemap URL: {value}")
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError(f"Unexpected credentials/query/fragment in sitemap URL: {value}")
        urls.append(value)
    if not urls:
        raise ValueError("Sitemap contains no URLs")
    if len(urls) != len(set(urls)):
        raise ValueError("Sitemap contains duplicate URLs")
    paths = {urllib.parse.urlsplit(url).path for url in urls}
    missing = sorted(REQUIRED_HOME_PATHS - paths)
    if missing:
        raise ValueError(f"Missing locale homepages in sitemap: {missing}")
    return urls


def parse_manifest_routes(
    payload: bytes,
    base_url: str,
    excluded_paths: set[str],
    sitemap_urls: list[str],
) -> list[str]:
    manifest = json.loads(payload)
    pages = manifest.get("pages")
    if not isinstance(pages, list):
        raise ValueError("Content manifest is missing its pages array")
    base = urllib.parse.urlsplit(base_url)
    routes: list[str] = []
    seen: set[str] = set()
    for page in pages:
        path = page.get("publicPath")
        if not isinstance(path, str) or not path.startswith("/"):
            raise ValueError(f"Invalid publicPath in content manifest: {path!r}")
        if path in excluded_paths:
            continue
        if path in seen:
            raise ValueError(f"Duplicate managed publicPath in content manifest: {path}")
        seen.add(path)
        routes.append(urllib.parse.urlunsplit(("https", base.netloc, path, "", "")))
    expected = manifest.get("summary", {}).get("hugoManagedHtmlPages")
    if expected is None or len(routes) != expected:
        raise ValueError(f"Managed route count mismatch: expected {expected}, found {len(routes)}")
    route_paths = {urllib.parse.urlsplit(url).path for url in routes}
    sitemap_paths = {urllib.parse.urlsplit(url).path for url in sitemap_urls}
    missing = sorted(sitemap_paths - route_paths)
    if missing:
        raise ValueError(f"Sitemap URLs absent from managed content manifest: {missing[:20]}")
    missing_exclusions = sorted(excluded_paths - seen - {
        page.get("publicPath") for page in pages if page.get("publicPath") in excluded_paths
    })
    if missing_exclusions:
        raise ValueError(f"Configured excluded paths not found in manifest: {missing_exclusions}")
    return routes


def load_sitemap(base_url: str, sitemap_file: str | None) -> bytes:
    if sitemap_file:
        return Path(sitemap_file).read_bytes()
    request = urllib.request.Request(
        base_url.rstrip("/") + "/sitemap.xml",
        headers={"User-Agent": USER_AGENT, "Accept": "application/xml,text/xml,*/*"},
    )
    with urllib.request.urlopen(request, timeout=25) as response:
        if response.status != 200:
            raise RuntimeError(f"Sitemap returned HTTP {response.status}")
        return response.read()


class SEOHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.in_title = False
        self.descriptions: list[str] = []
        self.robots: list[str] = []
        self.canonicals: list[str] = []
        self.hreflang: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key.lower(): (value or "") for key, value in attrs}
        if tag.lower() == "title":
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


def audit_live_html(html: str, url: str, expected_host: str, route_paths: set[str], duplicate_paths: set[str] | None = None) -> str | None:
    parser = SEOHTMLParser()
    parser.feed(html)
    parser.close()
    page_path = urllib.parse.urlsplit(url).path
    title = " ".join(" ".join(parser.title_parts).split())
    if not title:
        return "missing title"
    if page_path == "/404.html":
        return None
    if len(parser.descriptions) != 1 or not 50 <= len(parser.descriptions[0]) <= 160:
        return f"expected one 50-160 character meta description, found {len(parser.descriptions)}"
    if len(parser.robots) != 1:
        return f"expected one robots meta tag, found {len(parser.robots)}"
    if len(parser.canonicals) != 1:
        return f"expected one canonical link, found {len(parser.canonicals)}"

    canonical = urllib.parse.urlsplit(parser.canonicals[0])
    if (canonical.scheme != "https" or canonical.netloc.lower() != expected_host
            or canonical.query or canonical.fragment or canonical.path not in route_paths):
        return f"invalid or unresolved canonical URL: {parser.canonicals[0]}"

    robots = {token.strip() for token in parser.robots[0].split(",") if token.strip()}
    duplicate_locale_recipe = page_path in (duplicate_paths or set())
    if duplicate_locale_recipe:
        slug = page_path.rsplit("/", 1)[-1]
        expected_canonical = f"/recipes/{slug}"
        if "noindex" not in robots or "follow" not in robots:
            return "localized stub/duplicate recipe must be noindex,follow"
        if canonical.path != expected_canonical:
            return f"localized stub/duplicate canonical mismatch: expected {expected_canonical}, got {canonical.path}"
        if parser.hreflang:
            return "noindex localized stub/duplicate must not publish hreflang"
    elif "index" not in robots or "follow" not in robots or "noindex" in robots or "nofollow" in robots:
        return "robots policy must allow index,follow"
    elif canonical.path != page_path:
        return f"indexable page must be self-canonical: expected {page_path}, got {canonical.path}"

    allowed_languages = {"en", "ar", "fr", "es", "ru", "x-default"}
    seen_languages: set[str] = set()
    for language, href in parser.hreflang:
        if language not in allowed_languages:
            return f"unsupported hreflang value: {language}"
        if language in seen_languages:
            return f"duplicate hreflang value: {language}"
        seen_languages.add(language)
        alternate = urllib.parse.urlsplit(href)
        if (alternate.scheme != "https" or alternate.netloc.lower() != expected_host
                or alternate.query or alternate.fragment or alternate.path not in route_paths):
            return f"hreflang {language} points to an invalid/unresolved URL: {href}"
    return None


def check_url(url: str, expected_host: str, attempts: int = 3, seo_audit: bool = False, route_paths: set[str] | None = None, duplicate_paths: set[str] | None = None, cache_buster: str = "") -> tuple[str, str | None]:
    last_error = "unknown failure"
    for attempt in range(attempts):
        try:
            request_url = url
            if cache_buster:
                parsed = urllib.parse.urlsplit(url)
                query = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
                query.append(("__mrecipes_audit", cache_buster))
                request_url = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urllib.parse.urlencode(query), parsed.fragment))
            request = urllib.request.Request(
                request_url,
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "en-US,en;q=0.9",
                    "Cache-Control": "no-cache, no-store, max-age=0",
                    "Pragma": "no-cache",
                },
            )
            with urllib.request.urlopen(request, timeout=20) as response:
                status = response.status
                final = urllib.parse.urlsplit(response.geturl())
                content_type = response.headers.get_content_type().lower()
                body = response.read() if seo_audit else response.read(1024)
                sample = body.lstrip()[:1024].lower()
                final_url = response.geturl()
            if status != 200:
                raise RuntimeError(f"HTTP {status}")
            if final.scheme != "https" or final.netloc.lower() != expected_host:
                raise RuntimeError(f"redirected outside canonical host to {final_url}")
            if content_type not in {"text/html", "application/xhtml+xml"}:
                raise RuntimeError(f"unexpected Content-Type {content_type}")
            if b"<html" not in sample and b"<!doctype html" not in sample:
                raise RuntimeError("response does not begin with an HTML document")
            if seo_audit:
                audit_error = audit_live_html(body.decode("utf-8", errors="replace"), url, expected_host, route_paths or set(), duplicate_paths or set())
                if audit_error:
                    raise RuntimeError(f"SEO audit: {audit_error}")
            return url, None
        except (urllib.error.URLError, TimeoutError, OSError, RuntimeError) as exc:
            last_error = str(exc)
            if attempt + 1 < attempts:
                time.sleep(2 ** attempt)
    return url, last_error


def self_test() -> None:
    sample = b"""<?xml version="1.0" encoding="UTF-8"?>
    <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
      <url><loc>https://mrecipes.online/</loc></url>
      <url><loc>https://mrecipes.online/ar/</loc></url>
      <url><loc>https://mrecipes.online/fr/</loc></url>
      <url><loc>https://mrecipes.online/es/</loc></url>
      <url><loc>https://mrecipes.online/ru/</loc></url>
    </urlset>"""
    sitemap_urls = parse_sitemap(sample, "https://mrecipes.online")
    assert len(sitemap_urls) == 5
    manifest = {"summary": {"hugoManagedHtmlPages": 5}, "pages": [
        {"publicPath": path} for path in ("/", "/ar/", "/fr/", "/es/", "/ru/")
    ]}
    route_urls = parse_manifest_routes(json.dumps(manifest).encode(), "https://mrecipes.online", set(), sitemap_urls)
    assert len(route_urls) == 5
    route_paths = {urllib.parse.urlsplit(url).path for url in route_urls}
    valid_html = """<!doctype html><html><head><title>Home page title</title>
    <meta name="description" content="A sufficiently descriptive page summary with more than fifty characters for validation.">
    <meta name="robots" content="index,follow"><link rel="canonical" href="https://mrecipes.online/">
    <link rel="alternate" hreflang="en" href="https://mrecipes.online/">
    <link rel="alternate" hreflang="x-default" href="https://mrecipes.online/"></head><body></body></html>"""
    assert audit_live_html(valid_html, "https://mrecipes.online/", "mrecipes.online", route_paths) is None
    duplicate_paths = {"/fr/article/blueberry-muffins.html"}
    duplicate_routes = route_paths | duplicate_paths | {"/recipes/blueberry-muffins.html", "/fr/article/apple-cinnamon-crumble-bars.html"}
    duplicate_html = valid_html.replace('content="index,follow"', 'content="noindex,follow"', 1).replace('href="https://mrecipes.online/"', 'href="https://mrecipes.online/recipes/blueberry-muffins.html"', 1)
    duplicate_html = re.sub(r'<link\\b[^>]*rel=["\\']alternate["\\'][^>]*>', "", duplicate_html, flags=re.I)
    assert audit_live_html(duplicate_html, "https://mrecipes.online/fr/article/blueberry-muffins.html", "mrecipes.online", duplicate_routes, duplicate_paths) is None
    translated_html = valid_html.replace('href="https://mrecipes.online/"', 'href="https://mrecipes.online/fr/article/apple-cinnamon-crumble-bars.html"', 1)
    assert audit_live_html(translated_html, "https://mrecipes.online/fr/article/apple-cinnamon-crumble-bars.html", "mrecipes.online", duplicate_routes, duplicate_paths) is None
    invalid_html = valid_html.replace('href="https://mrecipes.online/"', 'href="https://example.com/"', 1)
    assert audit_live_html(invalid_html, "https://mrecipes.online/", "mrecipes.online", route_paths) is not None
    for bad in (
        sample.replace(b"https://mrecipes.online/fr/", b"http://mrecipes.online/fr/"),
        sample.replace(b"https://mrecipes.online/fr/", b"https://example.com/fr/"),
    ):
        try:
            parse_sitemap(bad, "https://mrecipes.online")
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid sitemap URL was accepted")
    print("Live sitemap crawler self-test passed.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="https://mrecipes.online")
    parser.add_argument("--sitemap-file", help="Use a previously downloaded sitemap XML file")
    parser.add_argument("--manifest-file", help="Also crawl every Hugo-managed route in the canonical content manifest")
    parser.add_argument("--exclude-path", action="append", default=[], help="Explicit non-HTTP route to exclude from the manifest crawl (repeatable)")
    parser.add_argument("--seo-audit", action="store_true", help="Audit title, description, robots, canonical and hreflang on every fetched route")
    parser.add_argument("--cache-buster", default="", help="Append a query token to bypass stale CDN cache entries")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    if not 1 <= args.workers <= 16:
        parser.error("--workers must be between 1 and 16")
    base = args.base_url.rstrip("/")
    parsed_base = urllib.parse.urlsplit(base)
    if parsed_base.scheme != "https" or not parsed_base.netloc:
        parser.error("--base-url must be an absolute HTTPS URL")
    host = parsed_base.netloc.lower()
    sitemap_urls = parse_sitemap(load_sitemap(base, args.sitemap_file), base)
    urls = list(sitemap_urls)
    if args.manifest_file:
        manifest_routes = parse_manifest_routes(Path(args.manifest_file).read_bytes(), base, set(args.exclude_path), sitemap_urls)
        urls = sorted(set(manifest_routes))
        print(f"Manifest route inventory verified: {len(urls)} Hugo-managed routes; sitemap subset: {len(sitemap_urls)} URLs.", flush=True)
    route_paths = {urllib.parse.urlsplit(url).path for url in urls}
    duplicate_paths: set[str] = set()
    if args.manifest_file:
        manifest_data = json.loads(Path(args.manifest_file).read_text(encoding="utf-8"))
        for page in manifest_data.get("pages", []):
            source_path = ROOT / page.get("path", "")
            if page.get("publicPath") and is_untranslated_duplicate(source_path, ROOT):
                duplicate_paths.add(page["publicPath"])
        print(f"Locale-aware duplicate policy loaded: {len(duplicate_paths)} noindex route(s).", flush=True)
    failures: list[tuple[str, str]] = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(check_url, url, host, 3, args.seo_audit, route_paths, duplicate_paths, args.cache_buster) for url in urls]
        for future in as_completed(futures):
            url, error = future.result()
            if error:
                failures.append((url, error))
                print(f"FAIL {url}: {error}", flush=True)
            else:
                print(f"HTTP 200 {url}", flush=True)
    if failures:
        print(f"Live sitemap crawl failed: {len(failures)}/{len(urls)} URLs failed.")
        return 1
    if args.manifest_file:
        print(f"Live route crawl passed: {len(urls)}/{len(urls)} Hugo-managed routes returned HTTP 200 HTML on {host}.")
        if args.seo_audit:
            print(f"Live SEO audit passed: {len(urls)}/{len(urls)} routes have valid title, description, robots, canonical and hreflang references.")
    else:
        print(f"Live sitemap crawl passed: {len(urls)}/{len(urls)} sitemap URLs returned HTTP 200 HTML on {host}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
