# Hugo implementation status

**Working branch:** `migration/hugo-parallel`

## Owner decision

The owner approved skipping discovery of the missing Astro source. The existing MRecipes website is the accepted content and route baseline. No files from the unrelated FastSEO Astro project are used.

## Completed Hugo stages

### Stage 1 — isolated compatibility build

- Added an independent Hugo project and preserved the five-language site snapshot, routes, assets, and SEO files.
- The Hugo preview builds separately and never deploys to production.

### Stage 2 — Hugo-managed page inventory

- Converted **281 HTML pages** into Hugo-managed content with title, description, language, and exact URL metadata.
- The Google Search Console verification HTML remains unchanged static content.
- A raw-document layout emits each original HTML document without escaping or rewriting it.
- CI compares every generated HTML page against its source SHA-256.

### Stage 3 — structured recipe extraction

- Extracted Schema.org Recipe objects, including nested `@graph` objects.
- Captured page-level canonical and Open Graph image metadata.
- Kept the original HTML, JSON-LD, hreflang, scripts, and styling unchanged.

### Stage 4 — complete recipe data recovery from existing sources

- Audited all 48 Arabic article routes and the existing `assets/js/ar-recipes.js` renderer.
- Parsed its 38 localized recipe records without executing the JavaScript.
- Filled only missing Arabic JSON-LD fields from the renderer data.
- Normalized translated JSON-LD property names and recovered missing ingredient/instruction lists from visible page sections in their own locale.
- Excluded recipe listing and template pages from the recipe inventory.
- Final extraction: **241/241 recipe routes**, with names, ingredients, and instructions; **zero recipe-data warnings**.

### Stage 5 — normalized multilingual Hugo data model

- Added a generated JSON record for each recipe at `generated-data/recipes/<locale>/<slug>.json`.
- Added a stable `recipe_key` to each Hugo-managed recipe page.
- Configured Hugo to load the generated data directory and added a shared data resolver partial.
- The raw-document layout resolves and validates each record before emitting the original HTML.
- Every record stores locale, slug, original route, canonical URL, normalized Schema.org fields, and extraction provenance.
- Ingredients are normalized to string arrays; instructions to ordered `HowToStep` objects.
- Missing preparation/cooking times remain absent rather than fabricated.
- Generated records are reproducibly built from the preserved source snapshot in CI; the source HTML snapshot is not modified.

## Latest successful validation

- [Run 46204959866](https://github.com/gpldroid/mrecipes/actions/runs/46204959866) passed all Hugo stages:
  - 281 pages migrated and rendered.
  - 241 normalized recipe JSON records generated and validated.
  - All 241 recipe pages resolved their data through the Hugo partial.
  - Zero recipe-data warnings.
  - All 281 HTML outputs passed byte-for-byte SHA-256 comparison with their original source.

## Current scope boundary

The Hugo content inventory and multilingual recipe data layer are complete for the existing snapshot. Page bodies still use preserved original HTML; native reusable recipe layouts have not replaced the compatibility layout. No production routing or engine switch has been made.

## Remaining work

1. Build reusable recipe templates from the normalized data, one component at a time, behind route and HTML regression checks.
2. Audit the five locale experiences, JavaScript behavior, Supabase integration, search, consent, and internal links.
3. Prepare a non-production preview and discuss same-domain routing only after parity and functional audits.
4. Resolve the separate SEO preflight issue affecting the Google verification HTML before treating the entire PR check suite as green.

## Production safety

Production `main`, `CNAME`, GitHub Pages settings, and live `mrecipes.online` have not been changed. The Hugo workflow builds only an isolated preview and never deploys to Pages.
