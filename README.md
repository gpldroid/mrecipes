# MRecipes

A multilingual, mobile-first recipe website published on GitHub Pages at **https://mrecipes.online/**. Hugo builds and deploys all 281 Hugo-managed public routes using native document layouts. The original page-body markup is preserved as source content; all 241 recipe routes use normalized multilingual recipe data for generated Recipe JSON-LD.

 > **Architecture status (reviewed 2026-11-29):** the original content baseline is static HTML/CSS/JavaScript and no Astro source was found in the reviewed repository/branches. The Hugo implementation now manages the page inventory and builds the production artifact. Original editorial body fragments are retained as Hugo-managed page content and validated with per-route hashes; the HTML document shell is rendered by native Hugo layouts. Per owner approval, Astro discovery is skipped; do not describe the old static baseline as Astro or claim an Astro/Hugo switcher exists.

## Current production architecture

- Hosting: GitHub Pages, deployed by `.github/workflows/pages.yml`.
- Domain: `mrecipes.online`, configured by the root `CNAME` file.
- Alternate project URL: `https://gpldroid.github.io/mrecipes/` is supported by a deploy-artifact compatibility pass. A runtime base-path bootstrap selects `/mrecipes/` on the GitHub Pages host and `/` on `mrecipes.online`; source canonical URLs, CNAME, sitemap, and original content files remain unchanged.
- Rendering/build: Hugo renders all 281 managed routes through native layouts. In the migration branch, all 241 recipe bodies are rendered natively by Hugo: 215 as semantic Markdown and 26 through a data-backed Hugo partial. The English About page is also Markdown-converted. 21 information/legal pages also use semantic Markdown. All six recipe index grids and five homepage recipe rails now render from normalized Hugo data while retaining the existing search and pagination hooks. Two specialized page bodies remain source-preserved: the video collection and YouTube search pages, whose embedded players and dynamic search/player scripts remain under the native Hugo video layout. All five homepage heroes, four localized contact forms, the 404 route, and the editorial recipe template now use native Hugo partials/layouts. Hugo owns the document shell and normalized recipe structured data. CSS and browser JavaScript remain shared static assets. There is no Node-based production build.
- Languages: English (default), Arabic (RTL), French, Spanish, and Russian.
- English recipes: `recipes/<slug>.html`; localized recipes: `<locale>/article/<slug>.html`.
- English homepage/index: `index.html`, `recipes.html`; localized home/index pages live under each locale directory.
- Information/legal pages: `pages/` and localized `<locale>/pages/`.
- Shared front-end: `assets/css/`, `assets/js/`, and `assets/images/`.
- Locale configuration and UI dictionaries: `i18n/config.json` and `i18n/locales/*.json`.
- Backend integration: optional Supabase client integration; schema and row-level security policies are in `supabase/schema.sql`.
- SEO: per-page metadata and Recipe JSON-LD, generated metadata/hreflang/sitemap helpers in `scripts/`, and root `robots.txt` / `sitemap.xml`.

## Hugo migration status

The staged migration plan, route-preservation rules, audit results, and current conversion batch are tracked in [docs/NATIVE_HUGO_CONTENT_MIGRATION.md](docs/NATIVE_HUGO_CONTENT_MIGRATION.md). The active work branch is `feat/native-hugo-content-migration`; its preview validates 281 managed routes and 241 normalized recipe records. All 241 recipe routes have native Hugo body rendering (215 Markdown + 26 data-backed partials), and 21 information/legal pages are Markdown-converted. Two interactive video page bodies remain source-preserved under the native Hugo video layout; all five homepage heroes, four localized contact forms, the 404 route, and the editorial recipe template are rendered by native Hugo partials/layouts; the recipe index grids and homepage recipe rails are already data-driven Hugo partials. The latest Hugo preview also passed a 281-route structural accessibility audit (380 content images, 23 iframes, 304 form controls; zero structural failures or warnings). This does not replace manual WCAG contrast, keyboard, screen-reader, or media-caption testing. Remaining editorial bodies are deliberately preserved until their individual conversion and parity checks are complete. Do not merge the migration branch into `main` or change production deployment without separate owner approval.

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


## Current implementation handoff — 2026-11-30

The approved Modern Colorful redesign is merged into `main` (PR #71, commit `40aef784669c96edcb5dbabb7c85427d45aba2ca`). The current visual direction uses a coral-red accent, responsive recipe cards and shared Hugo shell, original MRecipes SVG logo/favicon assets, and a persistent Light/Dark theme control. This is an implementation handoff, not a claim that every editorial page has been visually or linguistically reviewed after deployment.

### Current source-of-truth boundaries

- Hugo 0.170.1 is the pinned production renderer in `.github/workflows/pages.yml`; Hugo is the only production generator.
- Root-level public HTML and assets remain the upstream editorial source synchronized into `hugo-site/` during CI. Do not assume all article bodies have been converted into Hugo Markdown/content files.
- Hugo owns the document shell and managed page layouts; preserved source body fragments and route/body parity checks protect existing editorial content.
- Five locales remain in scope: EN, AR, FR, ES, RU. Arabic must retain RTL; localized content must be reviewed beyond translated titles.
- Public URLs, canonical policy, recipe JSON-LD, consent-gated integrations, verification files, and GitHub Pages custom-domain behavior are release-critical.

### Branding and theme

- Canonical SVG assets: `assets/images/mrecipes-logo.svg`, `assets/images/mrecipes-logo-light.svg`, and `assets/images/mrecipes-favicon.svg`; synchronized Hugo copies live under `hugo-site/static/assets/images/`.
- Shared design styles are sourced from root `assets/css/` and synchronized by the Pages workflow. Avoid maintaining a second divergent copy by hand.
- Theme preference key: `mrecipes-theme`; the early theme bootstrap and header control are part of the shared Hugo shell. Test first visit, saved preference, system preference, and both themes.

### Build and release

Use the Pages workflow as the canonical production build; do not deploy a manually assembled `hugo-site` directory. The workflow includes source preparation, SEO/content checks, Hugo generation, route/body and metadata parity, browser regression, artifact validation, and deployment. The production build requires the repository secret `YOUTUBE_API_KEY`; never commit generated secret configuration or privileged keys. See `hugo-site/README.md`, `docs/MAINTENANCE_ROADMAP.md`, and `docs/HUGO_IMPLEMENTATION_STATUS.md`.

### SEO handoff

The deployed sitemap subset is 135 URLs, while the Hugo-managed route manifest contains 281 public routes; these are different inventories and must be reported separately. The latest recorded full sitemap crawl passed 135/135 HTTP 200, and the full managed-route crawl passed 281/281 HTTP 200. A later live metadata audit recorded 235 metadata issues across 281 routes; the mismatch is not accepted as resolved until final-artifact head parity and cache-busted live checks both pass. See `docs/SEO_BUILD_HANDOFF.md` and the maintenance roadmap. A successful build or HTTP crawl does not prove Google indexing or editorial translation completeness.
