# MRecipes

A multilingual, mobile-first recipe website published on GitHub Pages at **https://mrecipes.online/**.

> **Architecture status (reviewed 2026-11-28):** the current `main` branch is a static HTML/CSS/JavaScript website. It is **not currently an Astro or Hugo project**. No `astro.config.*`, `.astro` source files, `package.json`, Hugo configuration, or Hugo content/layout directories were found in the inspected `main` tree. Do not assume an Astro source copy exists until its repository, branch, or local archive is identified.

## Current production architecture

- Hosting: GitHub Pages, deployed by `.github/workflows/pages.yml`.
- Domain: `mrecipes.online`, configured by the root `CNAME` file.
- Rendering: static HTML pages with shared CSS and browser JavaScript; there is no current Node-based site build manifest.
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
├── .github/workflows/       # GitHub Pages, SEO, and image workflows
├── assets/
│   ├── css/                 # Shared and page-specific styles
│   ├── images/              # Logos, recipe photos, generated image assets
│   └── js/                  # Header/footer, search, recipes, consent, integrations
├── ar/                      # Arabic pages and articles (RTL)
├── es/                      # Spanish pages and articles
├── fr/                      # French pages and articles
├── ru/                      # Russian pages and articles
├── docs/                    # SEO, localization, and project documentation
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

The production site is static. You can preview it with any local static HTTP server; use a local server rather than opening pages as `file://` because shared assets and browser APIs expect HTTP.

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
node --check assets/js/components/header.js
node --check assets/js/components/footer.js
node --check assets/js/main.js
```

The Pages workflow also checks local links/assets, required files, metadata, canonical URLs, sitemap targets, selected inline JavaScript, and responsive image generation. A successful static check does **not** prove that production URLs return HTTP 200, that Google indexed them, or that every translation is editorially complete.

## GitHub Pages deployment

1. In repository Settings → Pages, use **GitHub Actions** as the deployment source.
2. The current Pages workflow requires the repository secret `YOUTUBE_API_KEY` for non-pull-request builds (push to `main` and manual runs). The workflow generates an ignored browser configuration file during the build; never commit that generated file or a secret/service-role key.
3. Google/Bing verification values are read from their corresponding repository secrets when supplied; review `scripts/site-verification.py` before changing this behavior.
4. The workflow deploys the checked-out site artifact to GitHub Pages. Confirm the deploy job and live domain separately after a successful run.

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

## Astro / Hugo parallel migration policy

The requested Astro/Hugo dual-version work is a separate, not-yet-implemented migration. The current repository does not contain the claimed Astro source project in `main`; no Astro-named branch was found in the branch inventory reviewed on 2026-11-28. Before implementation:

1. Identify and verify the actual Astro source repository, branch, or local archive. If it cannot be found, record that fact and decide whether the existing static website is the only source of truth.
2. Preserve the production static site and its existing URLs. Do not replace `main`, `CNAME`, GitHub Pages settings, or production workflows during the prototype stage.
3. Build Hugo in an isolated branch and a separate preview path/site. Do not publish it over the production root.
4. Inventory and map every page, locale, image, script, integration, metadata field, canonical, hreflang, structured-data block, redirect, and sitemap URL before porting.
5. Validate content and route parity, functionality, accessibility, performance, and SEO before considering a public switcher.
6. Prevent duplicate-indexing problems: define canonical/noindex policy for the preview and only expose a public engine switch after both implementations have been approved.
7. Keep rollback instructions and a known-good production reference.

Detailed status and acceptance criteria: `docs/PROJECT_ARCHITECTURE.md` and `docs/ASTRO_HUGO_MIGRATION_PLAN.md`.

## Compatibility and change policy

- Do not rename or remove existing public URLs without an approved redirect and sitemap/canonical plan.
- Do not change the domain, default language, locale route patterns, Supabase schema, ad/analytics consent behavior, or GitHub Pages deployment path as an incidental part of a design or framework migration.
- Work on a dedicated branch, run the validators, inspect the complete diff, and merge only after review.
- Update this README and the architecture/migration documents whenever the deployment or application architecture materially changes.
