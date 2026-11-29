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
- Final extraction: **241/241 recipe routes**, each with a name, ingredients, and instructions; **zero recipe-data warnings**.

### Stage 5 — normalized multilingual Hugo data model

- Generates one JSON data record per recipe at `generated-data/recipes/<locale>/<slug>.json`.
- Adds a stable `recipe_key` to each Hugo content page.
- Configures Hugo to load the generated data directory and adds a shared data resolver partial.
- The raw-document layout resolves and validates each record before emitting the original HTML.
- Every record stores locale, slug, original route, canonical URL, normalized Schema.org fields, and extraction provenance.
- Ingredients are normalized as string arrays; instructions as ordered `HowToStep` objects.
- Missing preparation/cooking times remain absent rather than fabricated.
- Generated JSON data is reproducibly derived from the preserved source snapshot during CI; the source HTML snapshot is not rewritten.

### Stage 6 — isolate production SEO and site validation from Hugo source files

- Updated the production SEO build, description-fix, author-attribution, and static audit scripts to exclude the parallel `hugo-site/` source tree.
- Excluded the Google verification HTML from sitemap generation and SEO metadata scans while keeping the verification file intact.
- Updated the Pages workflow's structural validator to apply the same exclusions. Hugo layout and source snapshot HTML are no longer treated as production pages or expected sitemap URLs.

## Latest successful validation

- [Hugo preview – PR run 46205233660](https://github.com/gpldroid/mrecipes/actions/runs/46205233660): build, route checks, normalized data validation, and all 281 byte-for-byte SHA-256 comparisons passed.
- [SEO preflight – PR run 46205233663](https://github.com/gpldroid/mrecipes/actions/runs/46205233663): locale inventory and static SEO audit passed.
- [Pages build validation – PR run 46205233672](https://github.com/gpldroid/mrecipes/actions/runs/46205233672): responsive images, JavaScript checks, SEO/local-link validation, site structure, and sitemap validation passed. The deploy job was skipped because this was a pull-request run.
- The Hugo test generated and validated **241/241** recipe JSON records and reported **zero recipe-data warnings**.

## Current scope boundary

The Hugo content inventory and multilingual recipe data layer are complete for the current source snapshot. Page bodies still use preserved original HTML; native reusable recipe layouts have not replaced the compatibility layout. No production routing or engine switch has been made.

## Remaining work

1. Build reusable native Hugo recipe templates from the normalized model, one component at a time, behind route and HTML regression checks.
2. Audit the five locale experiences, JavaScript behavior, Supabase integration, search, consent, and internal links.
3. Review a non-production Hugo preview before considering same-domain routing or an engine switch.

## Production safety

Production `main`, `CNAME`, GitHub Pages settings, and live `mrecipes.online` have not been changed. The Hugo workflow builds only an isolated preview and never deploys to Pages.
