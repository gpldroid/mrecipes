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
from pathlib import Path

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


def check_url(url: str, expected_host: str, attempts: int = 3) -> tuple[str, str | None]:
    last_error = "unknown failure"
    for attempt in range(attempts):
        try:
            request = urllib.request.Request(
                url,
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "en-US,en;q=0.9",
                    "Cache-Control": "no-cache",
                },
            )
            with urllib.request.urlopen(request, timeout=20) as response:
                status = response.status
                final = urllib.parse.urlsplit(response.geturl())
                content_type = response.headers.get_content_type().lower()
                sample = response.read(1024).lstrip().lower()
            if status != 200:
                raise RuntimeError(f"HTTP {status}")
            if final.scheme != "https" or final.netloc.lower() != expected_host:
                raise RuntimeError(f"redirected outside canonical host to {response.geturl()}")
            if content_type not in {"text/html", "application/xhtml+xml"}:
                raise RuntimeError(f"unexpected Content-Type {content_type}")
            if b"<html" not in sample and b"<!doctype html" not in sample:
                raise RuntimeError("response does not begin with an HTML document")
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
    assert len(parse_manifest_routes(json.dumps(manifest).encode(), "https://mrecipes.online", set(), sitemap_urls)) == 5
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
    failures: list[tuple[str, str]] = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(check_url, url, host) for url in urls]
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
    else:
        print(f"Live sitemap crawl passed: {len(urls)}/{len(urls)} sitemap URLs returned HTTP 200 HTML on {host}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
