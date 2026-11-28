# Hugo implementation status

**Working branch:** `migration/hugo-parallel`

## Owner decision

The owner approved skipping discovery of the missing Astro source. The existing MRecipes website is the accepted content and route baseline. No files from the unrelated FastSEO Astro project are used.

## Completed Hugo stages

### Stage 1 — isolated compatibility build

- Added an independent Hugo project.
- Preserved the five-language site snapshot and original public paths.
- Added a separate preview workflow. The initial Hugo build and route checks passed.

### Stage 2 — Hugo-managed page inventory

- Added `migrate_html_to_hugo.py`, which turns eligible source HTML pages into Hugo content files with front matter for title, description, language, and exact URL.
- Added a `raw-document` layout. It emits the complete original HTML document so existing metadata, JSON-LD, hreflang, scripts, markup, and attribution remain unchanged.
- The Google verification HTML remains an unchanged static file.
- Assets and root sitemap/robots/i18n resources remain static.
- The migration runs only in the temporary CI checkout; the committed `static/` snapshot is not modified.
- CI compares every generated page against its source SHA-256.

### Stage 3 — structured recipe data extraction

- The migration parser now reads `application/ld+json` blocks and locates Schema.org `Recipe` objects, including objects nested in arrays or `@graph`.
- Recipe properties are exposed in Hugo front matter: name, description, image, author, publication dates, preparation/cooking/total times, yield, category, cuisine, keywords, ingredients, instructions, nutrition, ratings, and video when present.
- Canonical URL and Open Graph image metadata are also captured as page-level front matter.
- Recipe routes remain byte-preserved HTML documents in this stage. No recipe text, markup, structured data, scripts, or styling is rewritten.
- The migration report records recipe-route coverage, ingredient/instruction counts, and extraction warnings.
- CI now requires every identified recipe route to have valid Recipe JSON-LD with non-empty ingredients and instructions, while retaining the byte-for-byte output check.

## Validation history

- Stage 2 passed in GitHub Actions run [46193186984](https://github.com/gpldroid/mrecipes/actions/runs/46193186984): 281 pages passed SHA-256 parity.
- Stage 3 implementation is committed on the parallel migration branch; its GitHub Actions run is the acceptance gate for structured recipe extraction and parity.

## Current scope boundary

Hugo now manages the page inventory and extracts structured recipe data, but page bodies still use the preserved full HTML documents. This is a safe migration bridge, not yet the final native recipe templates or reusable design system.

## Remaining work

1. Validate the structured extraction against every recipe route and all five locales in GitHub Actions.
2. Normalize recipe content into Hugo data/content models and reusable partials, one template component at a time, retaining route and HTML regression checks.
3. Audit all five locales, JavaScript behavior, Supabase integration, search, consent, and internal links.
4. Only after parity, prepare a non-production preview and discuss same-domain routing and the engine switcher.

## Production safety

The production `main`, `CNAME`, GitHub Pages settings, and live domain have not been changed. The Hugo workflow builds only an isolated preview and never deploys to Pages.
