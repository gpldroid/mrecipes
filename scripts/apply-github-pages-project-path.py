#!/usr/bin/env python3
"""Make the same static artifact work at the custom domain root and GitHub Pages project path.

The source HTML remains canonical for https://mrecipes.online/. This post-build
compatibility pass runs only on the deploy artifact, after Hugo route-parity checks.
"""
from __future__ import annotations

import argparse
import re
import sys
import tempfile
from pathlib import Path

BASE_BOOTSTRAP = r"""<script data-mrecipes-base>
(function () {
  'use strict';
  var isProjectHost = location.hostname.toLowerCase() === 'gpldroid.github.io';
  var hasProjectPrefix = isProjectHost && /^\/mrecipes(?:\/|$)/.test(location.pathname);
  var prefix = hasProjectPrefix ? '/mrecipes' : '';
  var base = document.createElement('base');
  base.href = (prefix || '') + '/';
  document.head.insertBefore(base, document.head.firstChild);
  window.MRECIPES_BASE_PATH = prefix;
  window.MRECIPES_PATHNAME = hasProjectPrefix
    ? (location.pathname.slice(prefix.length) || '/')
    : location.pathname;

  function resolveProjectUrl(value) {
    if (typeof value === 'string' && (value.startsWith('#') || value.startsWith('?'))) {
      value = (window.MRECIPES_PATHNAME || location.pathname) + value;
    }
    if (!prefix) return value;
    var url;
    if (value instanceof URL) {
      url = new URL(value.href);
    } else if (typeof value === 'string') {
      if (value.startsWith('//')) return value;
      if (/^[a-z][a-z\d+.-]*:/i.test(value)) {
        try { url = new URL(value); } catch (_) { return value; }
      } else if (value.startsWith('/')) {
        return prefix + value;
      } else {
        return value;
      }
    } else {
      return value;
    }
    if (url.origin === location.origin &&
        url.pathname !== prefix &&
        !url.pathname.startsWith(prefix + '/')) {
      url.pathname = prefix + url.pathname;
      return url.href;
    }
    return value;
  }

  var nativeFetch = window.fetch.bind(window);
  window.fetch = function (resource, options) {
    if (resource instanceof Request) {
      var requestUrl = resolveProjectUrl(resource.url);
      if (requestUrl !== resource.url) resource = new Request(requestUrl, resource);
    } else {
      resource = resolveProjectUrl(resource);
    }
    return nativeFetch(resource, options);
  };

  var nativeSetAttribute = Element.prototype.setAttribute;
  Element.prototype.setAttribute = function (name, value) {
    var key = String(name).toLowerCase();
    if (key === 'href' || key === 'src' || key === 'action' || key === 'poster') {
      value = resolveProjectUrl(value);
    }
    return nativeSetAttribute.call(this, name, value);
  };

  [
    [window.HTMLAnchorElement, 'href'],
    [window.HTMLAreaElement, 'href'],
    [window.HTMLLinkElement, 'href'],
    [window.HTMLScriptElement, 'src'],
    [window.HTMLImageElement, 'src'],
    [window.HTMLSourceElement, 'src'],
    [window.HTMLVideoElement, 'src'],
    [window.HTMLVideoElement, 'poster'],
    [window.HTMLAudioElement, 'src'],
    [window.HTMLIFrameElement, 'src'],
    [window.HTMLFormElement, 'action']
  ].forEach(function (entry) {
    var ctor = entry[0], property = entry[1];
    if (!ctor || !ctor.prototype) return;
    var descriptor = Object.getOwnPropertyDescriptor(ctor.prototype, property);
    if (!descriptor || !descriptor.get || !descriptor.set || !descriptor.configurable) return;
    Object.defineProperty(ctor.prototype, property, {
      configurable: descriptor.configurable,
      enumerable: descriptor.enumerable,
      get: descriptor.get,
      set: function (value) {
        descriptor.set.call(this, resolveProjectUrl(value));
      }
    });
  });
})();
</script>"""

ROOT_PREFIXES = (
    "assets/", "recipes/", "pages/", "ar/", "es/", "fr/", "ru/", "i18n/",
    "video-recipes.html", "video-search.html", "recipes.html", "index.html",
    "404.html", "ads.txt", "sitemap.xml", "robots.txt", "favicon.ico",
)
ATTR_RE = re.compile(
    r'(?P<prefix>\b(?:href|src|action|poster|data-src|data-href|data-original|srcset)\s*=\s*)'
    r'(?P<quote>["\'])(?P<value>.*?)(?P=quote)',
    re.IGNORECASE | re.DOTALL,
)
PATHNAME_RE = re.compile(r'\b(?:window\.)?location\.pathname\b')
CSS_URL_RE = re.compile(r'url\((?P<q>["\']?)/assets/', re.IGNORECASE)


def is_root_site_path(value: str) -> bool:
    if not value.startswith("/") or value.startswith("//"):
        return False
    path = value[1:]
    return any(path == item or path.startswith(item) for item in ROOT_PREFIXES)


def rewrite_url(value: str, page_route: str) -> str:
    value = value.strip()
    if value.startswith("#"):
        return page_route + value
    if value.startswith("?"):
        return page_route + value
    if value == "/":
        return "./"
    if is_root_site_path(value):
        return value[1:]
    return value


def rewrite_srcset(value: str, page_route: str) -> str:
    chunks = []
    for candidate in value.split(","):
        candidate = candidate.strip()
        if not candidate:
            continue
        parts = candidate.split()
        parts[0] = rewrite_url(parts[0], page_route)
        chunks.append(" ".join(parts))
    return ", ".join(chunks)


def process_html(path: Path, root: Path) -> str:
    content = path.read_text(encoding="utf-8")
    relative = path.relative_to(root).as_posix()
    page_route = "./" if relative == "index.html" else relative
    if relative.endswith("/index.html"):
        page_route = relative[:-len("index.html")]


    def replace_attribute(match: re.Match[str]) -> str:
        value = match.group("value")
        if match.group("prefix").strip().lower().startswith("srcset"):
            value = rewrite_srcset(value, page_route)
        else:
            value = rewrite_url(value, page_route)
        return match.group("prefix") + match.group("quote") + value + match.group("quote")

    content = ATTR_RE.sub(replace_attribute, content)
    content = CSS_URL_RE.sub(lambda m: "url(" + m.group("q") + "assets/", content)
    content = PATHNAME_RE.sub("(window.MRECIPES_PATHNAME || location.pathname)", content)

    if 'data-mrecipes-base' not in content:
        head = re.search(r"<head\b[^>]*>", content, re.IGNORECASE)
        if not head:
            if relative == "googledd5a51d8de510678.html":
                return content
            raise ValueError(f"{relative}: missing <head> element")
        charset = re.search(r"<meta\\b(?=[^>]*\\bcharset\\s*=)[^>]*>", content[head.end():], re.IGNORECASE)
        insertion = head.end() + charset.end() if charset else head.end()
        content = content[:insertion] + "\n" + BASE_BOOTSTRAP + content[insertion:]
    return content


def process_css(path: Path) -> str:
    content = path.read_text(encoding="utf-8")
    # Stylesheets live in assets/css/, so ../images/ resolves to assets/images/
    # on both hostnames without relying on the document's <base> element.
    return CSS_URL_RE.sub(lambda m: "url(" + m.group("q") + "../", content)


def process_js(path: Path) -> str:
    content = path.read_text(encoding="utf-8")
    return PATHNAME_RE.sub("(window.MRECIPES_PATHNAME || location.pathname)", content)


def transform(site_dir: Path) -> tuple[int, int, int]:
    if not site_dir.is_dir():
        raise SystemExit(f"Site directory does not exist: {site_dir}")
    html_files = sorted(site_dir.rglob("*.html"))
    css_files = sorted(site_dir.rglob("*.css"))
    js_files = sorted(site_dir.rglob("*.js"))
    if not html_files:
        raise SystemExit("No HTML pages found in the deploy artifact")

    for path in html_files:
        path.write_text(process_html(path, site_dir), encoding="utf-8")
    for path in css_files:
        path.write_text(process_css(path), encoding="utf-8")
    for path in js_files:
        path.write_text(process_js(path), encoding="utf-8")

    # Fail closed if a root-absolute local URL remains in common HTML attributes.
    remaining = []
    for path in html_files:
        content = path.read_text(encoding="utf-8")
        for match in ATTR_RE.finditer(content):
            value = match.group("value").strip()
            candidates = [value]
            if match.group("prefix").strip().lower().startswith("srcset"):
                candidates = [part.strip().split()[0] for part in value.split(",") if part.strip()]
            if any(is_root_site_path(candidate) for candidate in candidates):
                remaining.append(f"{path.relative_to(site_dir)}: {value}")
    if remaining:
        raise SystemExit("Unrewritten root-absolute URLs:\n" + "\n".join(remaining[:30]))

    # Keep the custom-domain identity and SEO metadata intact.
    cname = site_dir / "CNAME"
    if cname.is_file() and cname.read_text(encoding="utf-8").strip() != "mrecipes.online":
        raise SystemExit("CNAME changed unexpectedly during path compatibility processing")
    return len(html_files), len(css_files), len(js_files)


def self_test() -> None:
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        (root / "assets/css").mkdir(parents=True)
        (root / "assets/js").mkdir(parents=True)
        (root / "recipes").mkdir()
        (root / "index.html").write_text(
            '<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="/assets/css/main.css">'
            '</head><body><a href="/recipes/demo.html">Recipe</a></body></html>', encoding="utf-8"
        )
        (root / "recipes/demo.html").write_text(
            '<html><head><link rel="stylesheet" href="/assets/css/main.css"></head>'
            '<body><a href="#ingredients">Jump</a><div id="ingredients"></div></body></html>', encoding="utf-8"
        )
        (root / "assets/css/main.css").write_text(
            'body{background-image:url("/assets/images/plate.webp")}', encoding="utf-8"
        )
        (root / "assets/js/app.js").write_text(
            "const p = location.pathname; fetch('/i18n/locales/en.json');", encoding="utf-8"
        )
        (root / "googledd5a51d8de510678.html").write_text(
            "google-site-verification: googledd5a51d8de510678.html", encoding="utf-8"
        )
        html_count, css_count, js_count = transform(root)
        home = (root / "index.html").read_text(encoding="utf-8")
        recipe = (root / "recipes/demo.html").read_text(encoding="utf-8")
        css = (root / "assets/css/main.css").read_text(encoding="utf-8")
        js = (root / "assets/js/app.js").read_text(encoding="utf-8")
        assert html_count == 3 and css_count == 1 and js_count == 1
        assert 'data-mrecipes-base' in home and 'href="assets/css/main.css"' in home
        assert '<meta charset="utf-8">\\n<script data-mrecipes-base>' in home
        assert 'href="recipes/demo.html"' in home
        assert 'href="recipes/demo.html#ingredients"' in recipe
        assert 'url("../images/plate.webp")' in css
        assert '(window.MRECIPES_PATHNAME || location.pathname)' in js
        assert 'fetch(\'/i18n/locales/en.json\')' in js  # runtime fetch resolver handles it


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--site-dir", type=Path, help="Hugo deploy artifact directory")
    parser.add_argument("--self-test", action="store_true", help="Run isolated transformation tests")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        print("GitHub Pages project-path transformation self-test passed.")
    if args.site_dir:
        html_count, css_count, js_count = transform(args.site_dir)
        print(
            f"Dual-host path compatibility applied to {html_count} HTML pages, "
            f"{css_count} stylesheets, and {js_count} JavaScript files."
        )
    if not args.self_test and not args.site_dir:
        parser.error("provide --site-dir and/or --self-test")


if __name__ == "__main__":
    main()
