# MRecipes

A multilingual, mobile-first recipe website published on GitHub Pages at **https://mrecipes.online/**. The production artifact is built with Hugo; the original page HTML is retained through a byte-preserving compatibility layout while native Hugo recipe templates are validated separately.

 > **Architecture status (reviewed 2026-11-29):** the original content baseline is static HTML/CSS/JavaScript and no Astro source was found in the reviewed repository/branches. The Hugo implementation now manages the page inventory and builds the production artifact. Original HTML bodies remain unchanged during the compatibility phase. Per owner approval, Astro discovery is skipped; do not describe the old static baseline as Astro or claim an Astro/Hugo switcher exists.

## Current production architecture

- Hosting: GitHub Pages, deployed by `.github/workflows/pages.yml`.
- Domain: `mrecipes.online`, configured by the root `CNAME` file.
- Rendering/build: Hugo manages routes and emits the preserved HTML documents through `hugo-site/layouts/_default/raw-document.html`; CSS and browser JavaScript remain shared static assets. There is no Node-based production build.
- Languages: English (default), Arabic (RTL), French, Spanish, and Russian.
- English recipes: `recipes/<slug>.html`; localized recipes: `<locale>/article/<slug>.html`.
- English homepage/index: `index.html`, `recipes.html`; localized home/index pages live under each locale directory.
- Information/legal pages: `pages/` and localized `<locale>/pages/`.
- Shared front-end: `assets/css/`, `assets/js/`, and `assets/images/`.
- Locale configuration and UI dictionaries: `i18n/config.json` and `i18n/locales/*.json`.
- Backend integration: optional Supabase client integration; schema and row-level security policies are in `supabase/schema.sql`.
- SEO: per-page metadata and Recipe JSON-LD, generated metadata/hreflang/sitemap helpers in `scripts/`, and root `robots.txt` / `sitemap.xml`.

## Repository structure

```text
.
├── .github/workflows/       # GitHub Pages, Hugo, SEO, and image workflows
├── assets/
│   ├── css/                 # Shared and page-specific styles
│   ├── images/              # Logos, recipe photos, generated image assets
│   └── js/                  # Header/footer, search, recipes, consent, integrations
├── ar/                      # Arabic pages and articles (RTL)
├── es/                      # Spanish pages and articles
├── fr/                      # French pages and articles
├── ru/                      # Russian pages and articles
├── docs/                    # Architecture, Hugo status, SEO, localization, and runbooks
├── hugo-site/               # Independent Hugo source, layouts, data model, and preserved static snapshot
├── migration/               # Content manifest and migration evidence
├── i18n/
│   ├── config.json          # Locale routing and hreflang configuration
│   └── locales/             # Shared UI translations
├── pages/                   # English information/legal pages
├── recipes/                 # English recipe articles and editorial template
├── scripts/                 # SEO, validation, image, and content automation
├── supabase/schema.sql      # Optional database schema and RLS policies
├── index.html               # English homepage
├── recipes.html             # English recipe directory
├── sitemap.xml              # Generated sitemap (tracked)
├── robots.txt
└── CNAME
```

## Local development and validation

The public HTML is preserved for compatibility, but the production artifact is built with Hugo. Use Hugo Extended 0.152.2 and Python 3 for a reproducible build. Use a local HTTP server rather than opening pages as `file://`.

Recommended pre-PR checks (run from the repository root):

```bash
python3 scripts/sync-site-to-hugo.py
python3 hugo-site/migrate_html_to_hugo.py
hugo --source hugo-site --destination ../public --cleanDestinationDir
python3 scripts/seo-build-v2.py
python3 scripts/seo-description-fix.py
python3 scripts/seo-geo-keywords.py
python3 scripts/enhance-recipe-schema.py
python3 scripts/validate-recipe-structured-data.py
python3 scripts/validate-i18n.py
python3 scripts/apply-author-attribution.py
python3 scripts/audit-i18n-content.py
python3 scripts/seo_audit.py
node --check assets/js/components/header.js
node --check assets/js/components/footer.js
node --check assets/js/main.js
```

The Pages workflow also checks local links/assets, required files, metadata, canonical URLs, sitemap targets, selected inline JavaScript, and responsive image generation. A successful static check does **not** prove that production URLs return HTTP 200, that Google indexed them, or that every translation is editorially complete.

## GitHub Pages deployment

1. In repository Settings → Pages, use **GitHub Actions** as the deployment source.
2. The current Pages workflow requires the repository secret `YOUTUBE_API_KEY` for non-pull-request builds (push to `main` and manual runs). The workflow generates an ignored browser configuration file during the build; never commit that generated file or a secret/service-role key.
3. Google/Bing verification values are read from their corresponding repository secrets when supplied; review `scripts/site-verification.py` before changing this behavior.
4. After SEO, verification, attribution, responsive-image generation, and static checks, the workflow synchronizes the public website files into `hugo-site/static/`, generates Hugo content/data, builds the Hugo artifact, validates byte-for-byte route parity, and deploys `public/` to GitHub Pages. Confirm the deploy job and live domain separately after a successful run.

Other workflows:
- `seo-audit.yml`: scheduled and PR/push SEO preflight.
- `generate-responsive-images.yml`: creates image derivatives using `sharp`.
- `gemini-recipe-image.yml`: manual single-recipe illustration workflow; it explicitly refuses to write directly to `main`.

## Content, attribution, and image rules

- Recipe instructions, ingredient quantities, yield, and times must be accurate and consistent with the visible article.
- Recipe JSON-LD must reflect visible page content. Never invent ratings, reviews, nutrition facts, or recipe testing claims.
- Recipe author attribution is **Imad Limrani** where the source content establishes that attribution. Do not invent translator/reviewer credits.
- Preserve image source/licensing records in `assets/images/` documentation. Do not replace licensed imagery without checking attribution and source terms.
- `recipes/recipe-template.html` is an editorial starter and must remain noindex; do not publish it as a recipe.
- Localized pages require full-content review, not just translated titles or metadata. See `docs/i18n-full-content-audit.md`.

## Supabase and browser security

Run `supabase/schema.sql` in the Supabase SQL editor only when using the optional database features. Configure only the project URL and public publishable/anon key in browser code. **Never** expose a Supabase service-role key, secret key, or other privileged credential in HTML, JavaScript, Git history, or a public build artifact. Keep row-level security enabled and review policies before changing permissions.

Static recipe content must remain usable if Supabase is unavailable or unconfigured. Public comments are submitted as pending for moderation; do not add public update/delete permissions without a deliberate security review.

## Astro + Hugo dual-version policy

The requested architecture is **two complete, parallel implementations**, not a migration that replaces one engine with the other:

- Preserve the original Astro project as an independent, buildable implementation. Do not delete, rewrite, or move its source.
- Create a separate Hugo implementation and copy the complete site content into it: all recipes, pages, translations, images, metadata, structured data, attribution, and required behavior.
- Keep both implementations independently buildable and testable. Shared content/data may be introduced only through a deliberate, lossless design; do not make one engine dependent on the other's generated output.
- Add a common visitor-facing appearance/engine switch only after both versions are complete. It must map the current locale and page/recipe to its equivalent in the other engine, with safe fallbacks when no equivalent exists.
- Make both versions accessible under the same public domain through a reviewed routing/deployment design. Do not overwrite the current root site or change Pages/CNAME during prototype work.
- Define canonical, hreflang, sitemap, and indexing rules before exposing both versions publicly, so alternate implementations do not create duplicate-indexing or conflicting URL behavior.

The repository's inspected `main` baseline is static HTML/CSS/JavaScript, and no Astro source was found in that tree or the reviewed branch inventory. Therefore, locating and preserving the actual Astro source is a prerequisite. If the source is stored elsewhere, bring it into the project as a separate implementation; do not silently relabel the static baseline as Astro.

Detailed scope, sequencing, and acceptance gates: `docs/PROJECT_ARCHITECTURE.md` and `docs/ASTRO_HUGO_MIGRATION_PLAN.md`. The MRecipes content inventory is in `migration/content-manifest.json`; Astro source discovery findings are in `docs/ASTRO_SOURCE_DISCOVERY.md`.

