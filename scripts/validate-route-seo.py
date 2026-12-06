#!/usr/bin/env python3
"""Validate public HTML links and SEO URL targets against the generated sitemap."""
from __future__ import annotations
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse, unquote
import argparse, json, re, sys
from seo_locale_policy import load_locale_status_map, status_for_path
ROOT=Path(__file__).resolve().parents[1]
MANIFEST=ROOT/"migration/content-manifest.json"

class Metadata(HTMLParser):
    def __init__(self):
        super().__init__(); self.links=[]; self.canonicals=[]; self.hreflangs=[]; self.robots=""
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="a" and a.get("href"): self.links.append(a["href"])
        if tag=="meta" and a.get("name","").lower()=="robots": self.robots=a.get("content","").lower()
        if tag=="link" and a.get("href"):
            rel=a.get("rel","").lower().split()
            if "canonical" in rel: self.canonicals.append(a["href"])
            if "alternate" in rel and a.get("hreflang"): self.hreflangs.append((a["hreflang"].lower(),a["href"]))

def local_target(url,source):
    parsed=urlparse(url)
    if parsed.scheme or parsed.netloc: return None
    raw=unquote(parsed.path)
    if not raw: return None
    target=(ROOT/raw.lstrip("/")) if raw.startswith("/") else (ROOT/source).parent/raw
    target=target.resolve()
    try: target.relative_to(ROOT.resolve())
    except ValueError: return None
    if target.is_dir(): target=target/"index.html"
    return target

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    args=p.parse_args()
    if args.self_test:
        parser=Metadata(); parser.feed('<link rel="canonical" href="https://mrecipes.online/a"><link rel="alternate" hreflang="en" href="https://mrecipes.online/a"><a href="../img/a.webp">x</a>')
        assert parser.canonicals and parser.hreflangs and parser.links
        pending=Metadata(); pending.feed('<meta name="robots" content="noindex,follow"><link rel="canonical" href="https://mrecipes.online/fr/article/a.html">')
        assert "noindex" in pending.robots and pending.canonicals == ["https://mrecipes.online/fr/article/a.html"]
        assert local_target("../img/a.webp","pages/x.html") is not None
        print("Route/SEO validator self-test passed."); return 0

    errors=[]; checked=0
    sitemap=ROOT/"sitemap.xml"
    if not sitemap.is_file(): print("sitemap.xml: file missing",file=sys.stderr); return 1
    sitemap_text=sitemap.read_text(encoding="utf-8",errors="replace")
    sitemap_urls=re.findall(r"<loc>\s*(.*?)\s*</loc>",sitemap_text,re.I)
    sitemap_set=set(sitemap_urls); sitemap_hosts={urlparse(u).netloc for u in sitemap_urls}
    if len(sitemap_set)!=len(sitemap_urls): errors.append("sitemap.xml: duplicate loc entries")
    if not sitemap_urls: errors.append("sitemap.xml: no loc entries")

    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))
    status_map=load_locale_status_map(ROOT)
    public_pages=manifest.get("pages",[])
    for page in public_pages:
        rel=page["path"]
        if page.get("type") in ("not-found", "template"): continue
        if rel.startswith("googledd") and rel.endswith(".html"): continue
        file=ROOT/rel
        if not file.is_file(): errors.append(f"{rel}: public manifest source is missing"); continue
        parser=Metadata()
        try: parser.feed(file.read_text(encoding="utf-8",errors="replace"))
        except OSError as exc: errors.append(f"{rel}: cannot read HTML: {exc}"); continue
        checked+=1
        for href in parser.links:
            if href.startswith(("#","mailto:","tel:","javascript:")): continue
            parsed=urlparse(href)
            if parsed.scheme or parsed.netloc: continue
            target=local_target(href,rel)
            if target and not target.exists(): errors.append(f"{rel}: broken local link {href}")
        if len(parser.canonicals)!=1:
            errors.append(f"{rel}: expected exactly one canonical link, found {len(parser.canonicals)}")
        public_path="/" + rel
        locale_status=status_for_path(public_path,ROOT,status_map)
        excluded=locale_status in {"stub","duplicate","pending"}
        expected_canonical=(
            "https://mrecipes.online/recipes/" + rel.rsplit("/",1)[-1]
            if locale_status=="duplicate"
            else "https://mrecipes.online" + public_path
        )
        for href in parser.canonicals:
            parsed=urlparse(href)
            if parsed.scheme not in ("http","https") or parsed.netloc not in sitemap_hosts:
                errors.append(f"{rel}: canonical is not a same-site URL: {href}")
            elif excluded and href != expected_canonical:
                errors.append(f"{rel}: noindex {locale_status} canonical should be {expected_canonical}: {href}")
            elif not excluded and href not in sitemap_set:
                errors.append(f"{rel}: canonical is not a sitemap URL: {href}")
        if excluded:
            robots={token.strip() for token in parser.robots.split(",") if token.strip()}
            if "noindex" not in robots or "follow" not in robots:
                errors.append(f"{rel}: {locale_status} page must declare noindex,follow")
            if parser.hreflangs:
                errors.append(f"{rel}: noindex {locale_status} page must omit hreflang")
        langs=[lang for lang,_ in parser.hreflangs]
        if len(langs)!=len(set(langs)): errors.append(f"{rel}: duplicate hreflang language entries")
        for lang,href in parser.hreflangs:
            parsed=urlparse(href)
            if parsed.scheme not in ("http","https") or parsed.netloc not in sitemap_hosts or href not in sitemap_set:
                errors.append(f"{rel}: hreflang {lang} target is not a same-site sitemap URL: {href}")
        if parser.hreflangs and "x-default" not in langs:
            errors.append(f"{rel}: hreflang cluster is missing x-default")

    if errors:
        print("\n".join(errors[:200]),file=sys.stderr)
        print(f"Route/SEO validation FAILED: {len(errors)} issue(s) across {checked} public HTML files.",file=sys.stderr)
        return 1
    print(f"Route/SEO validation passed: {checked} public HTML files and {len(sitemap_urls)} sitemap URLs; canonical and hreflang targets verified.")
    return 0

if __name__=="__main__": raise SystemExit(main())
