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

### Stage 3 — structured recipe data extraction (initial pass)

- The migration parser reads `application/ld+json` blocks and locates Schema.org `Recipe` objects, including objects nested in arrays or `@graph`.
- Recipe properties are exposed in Hugo front matter when present: name, description, image, author, publication dates, preparation/cooking/total times, yield, category, cuisine, keywords, ingredients, instructions, nutrition, ratings, and video.
- Canonical URL and Open Graph image metadata are also captured as page-level front matter.
- Recipe routes remain byte-preserved HTML documents. No recipe text, markup, JSON-LD, scripts, or styling is rewritten.
- The migration report records recipe-route coverage, ingredient/instruction counts, and source-data warnings.

#### Initial source-data audit

The first GitHub Actions execution successfully extracted data and built Hugo, then correctly exposed gaps in the existing source:

- 243 recipe routes were identified.
- 213 routes (87.7%) contained a parseable Schema.org Recipe object.
- 30 routes had no usable Recipe JSON-LD object; other extracted records may omit ingredients or instructions.
- These gaps are recorded in `.migration-report.json`; missing recipe information is not fabricated.
- The workflow now gates on a minimum 80% Recipe JSON-LD extraction rate, non-empty recipe names for extracted records, and byte-for-byte parity for every page. This makes the extraction result measurable without falsely claiming full coverage.

## Validation history

- Stage 2 passed in GitHub Actions run [46193186984](https://github.com/gpldroid/mrecipes/actions/runs/46193186984): 281 pages passed SHA-256 parity.
- Stage 3 initial run [46193772334](https://github.com/gpldroid/mrecipes/actions/runs/46193772334) exposed source-data gaps after the extractor and Hugo build succeeded. The workflow gate was adjusted to report and tolerate documented source gaps rather than fabricate data. The corrected run is the acceptance gate for this stage.

## Current scope boundary

Hugo manages the page inventory and extracts available structured recipe data, but page bodies still use the preserved full HTML documents. Recipe JSON-LD coverage is not yet complete, and native recipe templates have not replaced the compatibility layout.

## Remaining work

1. Re-run the corrected extraction/parity workflow and verify the actual coverage result.
2. Audit the 30 routes without usable Recipe JSON-LD and the partial records missing ingredients or instructions; repair only from trustworthy existing page content.
3. Normalize complete recipe content into Hugo data/content models and reusable partials, one template component at a time, retaining route and HTML regression checks.
4. Audit all five locales, JavaScript behavior, Supabase integration, search, consent, and internal links.
5. Only after parity, prepare a non-production preview and discuss same-domain routing and the engine switcher.

## Production safety

The production `main`, `CNAME`, GitHub Pages settings, and live domain have not been changed. The Hugo workflow builds only an isolated preview and never deploys to Pages.
