#!/usr/bin/env python3
from pathlib import Path
from html import escape
from html import escape
from html.parser import HTMLParser
from urllib.parse import urlparse
from seo_locale_policy import compute_locale_status_map
import re, datetime, json

ROOT=Path(__file__).resolve().parents[1]; DOMAIN='https://mrecipes.online'
LOCALES={
'en':('/', '/recipes/', '/pages/', 'ltr'),
'ar':('/ar/', '/ar/article/', '/ar/pages/', 'rtl'),
'es':('/es/', '/es/article/', '/es/pages/', 'ltr'),
'fr':('/fr/', '/fr/article/', '/fr/pages/', 'ltr'),
'ru':('/ru/', '/ru/article/', '/ru/pages/', 'ltr')}

class P(HTMLParser):
 def __init__(self):
  super().__init__(convert_charrefs=True); self.title=''; self.h1=''; self.h2=[]; self.h3=[]; self.desc=''; self.it=None; self.buf=[]
 def handle_starttag(self,t,a):
  d=dict(a)
  if t in ('title','h1','h2','h3'): self.it=t; self.buf=[]
  if t=='meta' and d.get('name','').lower()=='description': self.desc=d.get('content','').strip()
 def handle_endtag(self,t):
  if t==self.it:
   s=re.sub(r'\s+',' ',' '.join(self.buf)).strip()
   if t=='title': self.title=s
   elif t=='h1': self.h1=s
   elif t=='h2' and s: self.h2.append(s)
   elif t=='h3' and s: self.h3.append(s)
   self.it=None
 def handle_data(self,d):
  if self.it: self.buf.append(d)

def pages(): return sorted(p for p in ROOT.rglob('*.html') if not any(part in {'.git', 'hugo-site', 'node_modules'} for part in p.parts) and p.name not in {'404.html', 'googledd5a51d8de510678.html'})
LOCALE_STATUS = {}

def locale_status(path):
 return LOCALE_STATUS.get(path, 'not-localized')

def untranslated_duplicate(path):
 return locale_status(path) in ('stub', 'duplicate')

def pending_editorial_review(path):
 return locale_status(path) == 'pending'
def set_title(raw, value):
 value=re.sub(r'\s+', ' ', value).strip()
 if not value: return raw
 if 'MRecipes' not in value:
  value=(value[:52].rstrip() + ' | MRecipes') if len(value) > 52 else value + ' | MRecipes'
 tag='<title>'+escape(value)+'</title>'
 if re.search(r'<title\b[^>]*>.*?</title>', raw, re.I|re.S):
  return re.sub(r'<title\b[^>]*>.*?</title>', tag, raw, count=1, flags=re.I|re.S)
 return re.sub(r'</head\s*>', tag+'</head>', raw, count=1, flags=re.I)

def set_html_language(raw, language, direction):
 def update_tag(match):
  tag=match.group(0)
  if re.search(r'\blang=["\'][^"\']*["\']', tag, re.I):
   tag=re.sub(r'\blang=["\'][^"\']*["\']', f'lang="{language}"', tag, count=1, flags=re.I)
  else:
   tag=tag[:-1]+f' lang="{language}">'
  if re.search(r'\bdir=["\'][^"\']*["\']', tag, re.I):
   tag=re.sub(r'\bdir=["\'][^"\']*["\']', f'dir="{direction}"', tag, count=1, flags=re.I)
  else:
   tag=tag[:-1]+f' dir="{direction}">'
  return tag
 return re.sub(r'<html\b[^>]*>', update_tag, raw, count=1, flags=re.I)

def pathof(p):
 r=p.relative_to(ROOT).as_posix()
 if r=='index.html': return '/'
 if r.endswith('/index.html'): return '/'+r[:-10].strip('/')+'/'
 return '/'+r
def locale(path):
 for k in ('ar','es','fr','ru'):
  if path.startswith('/'+k+'/'): return k
 return 'en'
def info(path,k):
 home,art,pagesp,_=LOCALES[k]
 if path==home:return 'home',''
 if path.startswith(art) and path.endswith('.html'):return 'article',path[len(art):-5]
 if path.startswith(pagesp) and path.endswith('.html'):return 'page',path[len(pagesp):-5]
 if path==('/recipes.html' if k=='en' else f'/{k}/recipes.html'):return 'recipes',''
 return 'other',''
def target(k,kind,slug):
 home,art,pagesp,_=LOCALES[k]
 if kind=='home':return DOMAIN+home
 if kind=='article':return DOMAIN+art+slug+'.html'
 if kind=='page':return DOMAIN+pagesp+slug+'.html'
 if kind=='recipes':return DOMAIN+('/recipes.html' if k=='en' else f'/{k}/recipes.html')
 return None
def trim(s,n=155):
 s=re.sub(r'\s+',' ',s).strip()
 if len(s)<=n:return s
 return s[:n-1].rsplit(' ',1)[0].rstrip('.,;:—-')+'…'
def meta(html,name,val):
 tag=f'<meta name="{name}" content="{escape(val,quote=True)}">'; pat=re.compile(r'<meta\s+[^>]*name=["\']'+re.escape(name)+r'["\'][^>]*>',re.I)
 return pat.sub(tag,html,count=1) if pat.search(html) else re.sub(r'</head>',tag+'\n</head>',html,count=1,flags=re.I)
def prop(html,name,val):
 tag=f'<meta property="{name}" content="{escape(val,quote=True)}">'; pat=re.compile(r'<meta\s+[^>]*property=["\']'+re.escape(name)+r'["\'][^>]*>',re.I)
 return pat.sub(tag,html,count=1) if pat.search(html) else re.sub(r'</head>',tag+'\n</head>',html,count=1,flags=re.I)
def link(html,rel,href):
 tag=f'<link rel="{rel}" href="{escape(href,quote=True)}">'; pat=re.compile(r'<link\s+[^>]*rel=["\']'+re.escape(rel)+r'["\'][^>]*>',re.I)
 return pat.sub(tag,html,count=1) if pat.search(html) else re.sub(r'</head>',tag+'\n</head>',html,count=1,flags=re.I)
def hreflang(html,kind,slug,existing):
 # Static English-only pages (such as video search/recipes) may already have
 # a deliberate en/x-default pair. Preserve it rather than stripping it and
 # generating an empty set for the unsupported "other" page kind.
 if kind == 'other':
  return html
 html=re.sub(r'\s*<link\s+[^>]*rel=["\']alternate["\'][^>]*hreflang=["\'][^"\']+["\'][^>]*>','',html,flags=re.I)
 tags=[]
 for k,(home,art,pagesp,_) in LOCALES.items():
  path=home if kind=='home' else art+slug+'.html' if kind=='article' else pagesp+slug+'.html' if kind=='page' else ('/recipes.html' if k=='en' else f'/{k}/recipes.html') if kind=='recipes' else None
  if path and path in existing: tags.append(f'<link rel="alternate" hreflang="{k}" href="{DOMAIN}{path}">')
 if kind in ('home','article','page','recipes'):
  home,art,pagesp,_=LOCALES['en']; ep=home if kind=='home' else art+slug+'.html' if kind=='article' else pagesp+slug+'.html' if kind=='page' else '/recipes.html'
  if ep in existing: tags.append(f'<link rel="alternate" hreflang="x-default" href="{DOMAIN}{ep}">')
 return re.sub(r'</head>','\n'.join(tags)+'\n</head>',html,count=1,flags=re.I)
def toc(html,p,k):
 if len(p.h2)<2 or 'table-of-contents' in html:return html
 labels={'en':'Table of contents','ar':'جدول المحتويات','es':'Tabla de contenidos','fr':'Sommaire','ru':'Содержание'}; title=labels[k]
 used=set(); items=[]
 for tag in ('h2','h3'):
  for m in re.finditer(r'<'+tag+r'([^>]*)>(.*?)</'+tag+r'>',html,re.I|re.S):
   text=re.sub(r'<[^>]+>','',m.group(2)); text=re.sub(r'\s+',' ',text).strip(); base=re.sub(r'[^\w\u00C0-\uFFFF-]+','-',text.lower()).strip('-') or 'section'; ident=base; n=2
   while ident in used: ident=f'{base}-{n}'; n+=1
   used.add(ident); items.append((tag,ident,text))
 # Add ids only to headings without an id, in document order.
 n=0
 def repl(m):
  nonlocal n
  tag,attrs,body=m.group(1),m.group(2),m.group(3)
  if ' id=' in attrs.lower():return m.group(0)
  text=re.sub(r'<[^>]+>','',body); base=re.sub(r'[^\w\u00C0-\uFFFF-]+','-',text.lower()).strip('-') or f'section-{n+1}'; ident=base; x=2
  while re.search(rf'\bid=["\']{re.escape(ident)}["\']',html,re.I): ident=f'{base}-{x}'; x+=1
  n+=1; return f'<{tag}{attrs} id="{escape(ident,quote=True)}">{body}</{tag}>'
 html=re.sub(r'<(h2|h3)([^>]*)>(.*?)</\1>',repl,html,re.I|re.S)
 rows=[]
 for m in re.finditer(r'<h([23])\s+[^>]*id=["\']([^"\']+)["\'][^>]*>(.*?)</h\1>',html,re.I|re.S):
  text=re.sub(r'<[^>]+>','',m.group(3)); text=re.sub(r'\s+',' ',text).strip(); cls=' class="toc-subitem"' if m.group(1)=='3' else ''; rows.append(f'<li{cls}><a href="#{escape(m.group(2),quote=True)}">{escape(text)}</a></li>')
 nav=f'<nav class="table-of-contents" aria-label="{escape(title)}"><strong>{escape(title)}</strong><ol>{"".join(rows)}</ol></nav>'
 return re.sub(r'(<article\b[^>]*>)',nav+'\n\\1',html,count=1,flags=re.I) if re.search(r'<article\b',html,re.I) else re.sub(r'(<main\b[^>]*>)',r'\\1\n'+nav,html,count=1,flags=re.I)

allp=pages()
LOCALE_STATUS.clear()
LOCALE_STATUS.update(compute_locale_status_map(ROOT))
(ROOT/".seo-locale-status.json").write_text(json.dumps(LOCALE_STATUS, ensure_ascii=False, sort_keys=True), encoding="utf-8")
existing={pathof(p) for p in allp if not untranslated_duplicate(pathof(p)) and not pending_editorial_review(pathof(p))}
for page in allp:
 raw=page.read_text(encoding='utf-8'); path=pathof(page)
 if untranslated_duplicate(path):
  status=locale_status(path)
  if status == 'duplicate': raw=set_html_language(raw, 'en', 'ltr')
  title_parser=P(); title_parser.feed(raw)
  raw=set_title(raw, title_parser.h1 or title_parser.title)
  slug=path.rsplit('/',1)[-1]
  canonical=DOMAIN+'/recipes/'+slug if status == 'duplicate' else DOMAIN+path
  source_path=ROOT/'recipes'/slug
  source_parser=P()
  if source_path.is_file(): source_parser.feed(source_path.read_text(encoding='utf-8'))
  localized_parser=P()
  localized_parser.feed(raw)
  title_source = (source_parser.title or source_parser.h1) if status == 'duplicate' else (localized_parser.title or localized_parser.h1 or source_parser.title or source_parser.h1)
  title = trim(title_source or 'MRecipes recipe', 60)
  title_tag = f'<title>{escape(title)}</title>'
  if re.search(r'<title\b', raw, re.I):
   raw = re.sub(r'<title\b[^>]*>.*?</title>', title_tag, raw, count=1, flags=re.I|re.S)
  else:
   raw = re.sub(r'</head\s*>', title_tag+'\n</head>', raw, count=1, flags=re.I)
  description=trim(source_parser.desc or 'Read the original English recipe with ingredients and step-by-step instructions on MRecipes.')
  raw=re.sub(r'<meta\s+[^>]*name=["\']robots["\'][^>]*>','',raw,flags=re.I)
  raw=meta(raw,'robots','noindex,follow')
  raw=meta(raw,'description',description)
  raw=link(raw,'canonical',canonical)
  raw=re.sub(r'\s*<link\s+[^>]*rel=["\']alternate["\'][^>]*hreflang=["\'][^"\']+["\'][^>]*>','',raw,flags=re.I)
  raw=prop(raw,'og:url',canonical)
  raw=prop(raw,'og:description',description)
  raw=meta(raw,'twitter:description',description)
  page.write_text(raw,encoding='utf-8')
  continue
 if pending_editorial_review(path):
  k=locale(path); direction=LOCALES[k][3]
  pending_parser=P(); pending_parser.feed(raw)
  raw=set_html_language(raw,k,direction)
  title=trim(pending_parser.title or pending_parser.h1 or 'MRecipes recipe',60)
  raw=set_title(raw,title)
  description=trim(pending_parser.desc or f'{title}. Read the full recipe with ingredients and step-by-step instructions on MRecipes.')
  raw=re.sub(r'<meta\s+[^>]*name=["\']robots["\'][^>]*>','',raw,flags=re.I)
  raw=meta(raw,'robots','noindex,follow')
  canonical=DOMAIN+path
  raw=link(raw,'canonical',canonical)
  raw=re.sub(r'\s*<link\s+[^>]*rel=["\']alternate["\'][^>]*hreflang=["\'][^"\']+["\'][^>]*>','',raw,flags=re.I)
  raw=prop(raw,'og:url',canonical)
  raw=prop(raw,'og:description',description)
  raw=meta(raw,'twitter:description',description)
  page.write_text(raw,encoding='utf-8')
  continue
 p=P(); p.feed(raw); k=locale(path); kind,slug=info(path,k)
 raw=re.sub(r'<meta\s+[^>]*name=["\']robots["\'][^>]*>','',raw,flags=re.I); raw=meta(raw,'robots','index,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1')
 raw=re.sub(r'<html\b[^>]*>',f'<html lang="{k}" dir="{LOCALES[k][3]}">',raw,count=1,flags=re.I)
 title=trim(p.title or p.h1 or ('MRecipes — Easy Recipes' if kind in ('home','recipes') else 'MRecipes'), 60)
 if re.search(r'<title\b',raw,re.I): raw=re.sub(r'<title>.*?</title>',f'<title>{escape(title)}</title>',raw,count=1,flags=re.I|re.S)
 else: raw=re.sub(r'</head>',f'<title>{escape(title)}</title>\n</head>',raw,count=1,flags=re.I)
 desc=p.desc
 if len(desc)<70:
  for x in re.findall(r'<p\b[^>]*>(.*?)</p>',raw,re.I|re.S):
   x=re.sub(r'<[^>]+>','',x); x=re.sub(r'\s+',' ',x).strip()
   if len(x)>=70: desc=trim(x); break
 if not desc: desc=trim(f'{title}. Discover easy homemade recipes, cooking ideas, ingredients, tips and step-by-step instructions on MRecipes.')
 raw=meta(raw,'description',trim(desc)); raw=meta(raw,'keywords',', '.join(re.findall(r'[\w\u00C0-\uFFFF][\w\u00C0-\uFFFF\'’-]{2,}',(title+' '+p.h1).lower())[:12]))
 canonical=target(k,kind,slug) or DOMAIN+path; raw=link(raw,'canonical',canonical); raw=hreflang(raw,kind,slug,existing)
 raw=prop(raw,'og:type','article' if kind in ('article','page') else 'website'); raw=prop(raw,'og:title',title); raw=prop(raw,'og:description',trim(desc)); raw=prop(raw,'og:url',canonical)
 raw=meta(raw,'twitter:card','summary_large_image'); raw=meta(raw,'twitter:title',title); raw=meta(raw,'twitter:description',trim(desc))
 if kind in ('article','page'): raw=toc(raw,p,k)
 if 'assets/css/seo-enhancements.css' not in raw: raw=re.sub(r'</head>','<link rel="stylesheet" href="/assets/css/seo-enhancements.css">\n</head>',raw,count=1,flags=re.I)
 page.write_text(raw,encoding='utf-8')

# Complete sitemap from real HTML files; exclude 404 and recipe template.
urls=[]
for p in allp:
 path=pathof(p)
 if path=='/recipes/recipe-template.html' or untranslated_duplicate(path) or pending_editorial_review(path):continue
 urls.append(path)
today=datetime.date.today().isoformat(); out=['<?xml version="1.0" encoding="UTF-8"?>','<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for u in sorted(set(urls)): out += ['  <url>',f'    <loc>{DOMAIN}{escape(u)}</loc>',f'    <lastmod>{today}</lastmod>','  </url>']
out.append('</urlset>'); (ROOT/'sitemap.xml').write_text('\n'.join(out)+'\n',encoding='utf-8')
print(f'SEO build complete: {len(allp)} HTML pages; sitemap URLs: {len(set(urls))}.')
