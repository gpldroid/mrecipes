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
- Normalized translated JSON-LD property names (for example, localized equivalents of `recipeInstructions`) and recovered missing ingredient/instruction lists from visible page sections in their own locale.
- Excluded recipe listing and template pages from the recipe inventory.
- The final extraction report has **241/241 recipe routes** with names, ingredients, and instructions and **zero recipe-data warnings**.

### Stage 5 — normalized multilingual Hugo data model

- Added a generated JSON record for each recipe at `generated-data/recipes/<locale>/<slug>.json`.
- Added a stable `recipe_key` to each Hugo-managed recipe page.
- Configured Hugo to load the generated data directory and added a shared data resolver partial.
- The raw-document layout now resolves and validates each record before emitting the original HTML. This validates the data model without changing rendered page output.
- Every record stores locale, slug, original route, canonical URL, normalized Schema.org fields, and extraction provenance.
- Ingredients are normalized to string arrays; instructions to ordered `HowToStep` objects.
- Missing preparation/cooking times remain absent rather than fabricated.

## Latest successful validation

- [Run 46204714768](https://github.com/gpldroid/mrecipes/actions/runs/46204714768) passed after localized heading normalization: 281 HTML files remained byte-identical; 241/241 recipe routes had structured data and zero warnings.
- The normalized data-model implementation is committed separately and awaits its own Hugo validation run.

## Current scope boundary

The Hugo content inventory and multilingual recipe data layer are in place. Page bodies still use preserved original HTML; native reusable recipe layouts have not replaced the compatibility layout. No production routing or engine switch has been made.

## Remaining work

1. Validate the normalized data directory and Hugo partial resolution in CI, alongside byte-for-byte output parity.
2. Begin building reusable recipe templates from the normalized data, one component at a time, behind regression checks.
3. Audit the five locale experiences, JavaScript behavior, Supabase integration, search, consent, and internal links.
4. Prepare a non-production preview and discuss same-domain routing only after parity and functional audits.

## Production safety

Production `main`, `CNAME`, GitHub Pages settings, and live `mrecipes.online` have not been changed. The Hugo workflow builds only an isolated preview and never deploys to Pages.
