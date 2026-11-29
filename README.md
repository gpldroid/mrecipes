# MRecipes

A multilingual, mobile-first recipe website published on GitHub Pages at **https://mrecipes.online/**. Hugo builds and deploys all 281 Hugo-managed public routes using native document layouts. The original page-body markup is preserved as source content; all 241 recipe routes use normalized multilingual recipe data for generated Recipe JSON-LD.

 > **Architecture status (reviewed 2026-11-29):** the original content baseline is static HTML/CSS/JavaScript and no Astro source was found in the reviewed repository/branches. The Hugo implementation now manages the page inventory and builds the production artifact. Original editorial body fragments are retained as Hugo-managed page content and validated with per-route hashes; the HTML document shell is rendered by native Hugo layouts. Per owner approval, Astro discovery is skipped; do not describe the old static baseline as Astro or claim an Astro/Hugo switcher exists.

## Current production architecture

- Hosting: GitHub Pages, deployed by `.github/workflows/pages.yml`.
- Domain: `mrecipes.online`, configured by the root `CNAME` file.
- Alternate project URL: `https://gpldroid.github.io/mrecipes/` is supported by a deploy-artifact compatibility pass. A runtime base-path bootstrap selects `/mrecipes/` on the GitHub Pages host and `/` on `mrecipes.online`; source canonical URLs, CNAME, sitemap, and original content files remain unchanged.
- Rendering/build: Hugo renders all 281 managed routes through `hugo-site/layouts/_default/native-document.html` or `native-recipe.html`; source body markup is retained while Hugo owns the document shell and normalized recipe structured data. CSS and browser JavaScript remain shared static assets. There is no Node-based production build.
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
python3 scripts/seo-build-v2.py
python3 scripts/seo-description-fix.py
python3 scripts/seo-geo-keywords.py
python3 scripts/enhance-recipe-schema.py
python3 scripts/validate-recipe-structured-data.py
python3 scripts/validate-i18n.py
python3 scripts/apply-author-attribution.py
python3 scripts/audit-i18n-content.py
python3 scripts/seo_audit.py
python3 scripts/sync-site-to-hugo.py
python3 hugo-site/migrate_html_to_hugo.py
hugo --source hugo-site --destination ../public --cleanDestinationDir
node --check assets/js/components/header.js
node --check assets/js/components/footer.js
node --check assets/js/main.js
```

The Pages workflow also checks local links/assets, required files, metadata, canonical URLs, sitemap targets, selected inline JavaScript, and responsive image generation. It validates native Hugo review pages before removing that review-only directory from the production artifact. A successful static check does **not** prove that production URLs return HTTP 200, that Google indexed them, or that every translation is editorially complete.

## GitHub Pages deployment

1. In repository Settings → Pages, use **GitHub Actions** as the deployment source.
2. The current Pages workflow requires the repository secret `YOUTUBE_API_KEY` for non-pull-request builds (push to `main` and manual runs). The workflow generates an ignored browser configuration file during the build; never commit that generated file or a secret/service-role key.
3. Google/Bing verification values are read from their corresponding repository secrets when supplied; review `scripts/site-verification.py` before changing this behavior.
4. After SEO, verification, attribution, responsive-image generation, and static checks, the workflow synchronizes the public website files into `hugo-site/static/`, generates Hugo content/data, builds the Hugo artifact, and validates byte-for-byte route parity.
5. Before upload, `scripts/apply-github-pages-project-path.py` rewrites deploy-artifact URLs and injects a host-aware base-path bootstrap so both `https://mrecipes.online/` and `https://gpldroid.github.io/mrecipes/` resolve assets and navigation correctly. This transformation is applied only to `public/`; it does not modify source HTML, canonical metadata, CNAME, or sitemap. The workflow runs an isolated self-test before transforming the production artifact.
6. Deploy `public/` to GitHub Pages. Confirm the deploy job and test both hostnames, including a recipe page and its CSS/JavaScript, after a successful run.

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

## Astro status and future scope

The owner approved skipping further Astro source discovery and continuing with Hugo. The reviewed MRecipes repository and branch inventory contained no genuine Astro source: there is no `astro.config.*`, `.astro` source tree, or Node package manifest in the project. The original website baseline is static HTML/CSS/JavaScript; it must not be relabeled as Astro.

Current state:
- Hugo is the production build engine on GitHub Pages.
- All 281 managed public routes are rendered in production through native Hugo document layouts; the source body markup is preserved and validated against per-page hashes.
- All 241 recipe routes use normalized Hugo data for Recipe JSON-LD. The separate `/__hugo-native/` review surface remains excluded from the public artifact.
- No Astro/Hugo visitor switcher exists. Do not add one until a real, independently buildable Astro source is supplied and a same-domain routing/SEO design is approved.

The historical dual-engine objective is documented in `docs/ASTRO_HUGO_MIGRATION_PLAN.md`. Current executable work and acceptance gates are tracked in `docs/MAINTENANCE_ROADMAP.md` and `docs/HUGO_IMPLEMENTATION_STATUS.md`.
