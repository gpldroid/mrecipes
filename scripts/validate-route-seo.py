#!/usr/bin/env python3
"""Check local HTML routes, canonical/hreflang targets, and sitemap references."""
from __future__ import annotations
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse, unquote
import argparse, re, sys
ROOT = Path(__file__).resolve().parents[1]
SITE = "https://mrecipes.com"

class Metadata(HTMLParser):
    def __init__(self):
        super().__init__(); self.links=[]; self.canonicals=[]; self.hreflangs=[]
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag == "a" and a.get("href"): self.links.append(a["href"])
        if tag == "link" and a.get("href"):
            rel=a.get("rel","").lower().split()
            if "canonical" in rel: self.canonicals.append(a["href"])
            if "alternate" in rel and a.get("hreflang"): self.hreflangs.append((a["hreflang"],a["href"]))

def local_target(url, source):
    parsed=urlparse(url)
    if parsed.scheme or parsed.netloc:
        if parsed.netloc and parsed.netloc not in ("mrecipes.com","www.mrecipes.com"): return None
        if parsed.scheme and parsed.netloc not in ("mrecipes.com","www.mrecipes.com"): return None
        raw=unquote(parsed.path)
    else: raw=unquote(parsed.path)
    if not raw or raw.startswith(("mailto:","tel:","javascript:")): return None
    if raw.startswith("/"): target=ROOT / raw.lstrip("/")
    else: target=(ROOT / source).parent / raw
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
        parser=Metadata(); parser.feed('<link rel="canonical" href="/x"><link rel="alternate" hreflang="en" href="/en/"><a href="../img/a.webp">x</a>')
        assert parser.canonicals==["/x"] and parser.hreflangs and parser.links
        print("Route/SEO validator self-test passed."); return 0
    errors=[]; checked=0
    html_files=sorted(x for x in ROOT.rglob("*.html") if ".git" not in x.parts and "node_modules" not in x.parts)
    for file in html_files:
        rel=file.relative_to(ROOT).as_posix(); parser=Metadata()
        try: parser.feed(file.read_text(encoding="utf-8",errors="replace"))
        except OSError as exc: errors.append(f"{rel}: cannot read HTML: {exc}"); continue
        checked+=1
        for href in parser.links:
            if href.startswith(("#","mailto:","tel:","javascript:")): continue
            target=local_target(href,rel)
            if target and not target.exists(): errors.append(f"{rel}: broken local link {href}")
        for href in parser.canonicals:
            target=local_target(href,rel)
            if not target or not target.exists(): errors.append(f"{rel}: invalid canonical target {href}")
        for lang,href in parser.hreflangs:
            target=local_target(href,rel)
            if not target or not target.exists(): errors.append(f"{rel}: broken hreflang {lang} target {href}")
    sitemap=ROOT/"sitemap.xml"
    if sitemap.exists():
        text=sitemap.read_text(encoding="utf-8",errors="replace")
        for loc in re.findall(r"<loc>\s*(.*?)\s*</loc>",text,re.I):
            target=local_target(loc,"index.html")
            if target and not target.exists(): errors.append(f"sitemap.xml: missing URL target {loc}")
    else: errors.append("sitemap.xml: file missing")
    if errors:
        print("\n".join(errors[:200]),file=sys.stderr)
        print(f"Route/SEO validation FAILED: {len(errors)} issue(s) across {checked} HTML files.",file=sys.stderr)
        return 1
    print(f"Route/SEO validation passed: {checked} HTML files and sitemap references checked.")
    return 0
if __name__=="__main__": raise SystemExit(main())
