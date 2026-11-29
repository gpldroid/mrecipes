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

### Stage 7 — native recipe components and review surface

- Added shared Hugo partials for recipe data lookup, image URL selection, cards, detail sections, and Recipe JSON-LD.
- Added a native Hugo preview index and one detail preview per normalized recipe, grouped across all five languages.
- Preview URLs are isolated under `/__hugo-native/`, use `noindex,nofollow`, and link back to the corresponding original route.
- These native layouts are a review surface only; original production recipe routes continue to use the byte-preserving compatibility layout until visual and behavior parity is approved.

### Stage 8 — Hugo production build integration

- Added a deterministic public-file sync step that refreshes `hugo-site/static/` from the files prepared by the existing Pages workflow.
- The intended Pages artifact is built by Hugo only after SEO, verification, attribution, responsive-image generation, and existing validation steps.
- The public route inventory, custom domain, metadata, and front-end runtime are preserved by the compatibility layer.
- The original committed snapshot is retained in Git; CI refreshes its working copy without committing the refreshed snapshot.

## Latest successful validation

- [Hugo preview – PR run 46205233660](https://github.com/gpldroid/mrecipes/actions/runs/46205233660): build, route checks, normalized data validation, and all 281 byte-for-byte SHA-256 comparisons passed.
- [SEO preflight – PR run 46205233663](https://github.com/gpldroid/mrecipes/actions/runs/46205233663): locale inventory and static SEO audit passed.
- [Pages build validation – PR run 46205233672](https://github.com/gpldroid/mrecipes/actions/runs/46205233672): responsive images, JavaScript checks, SEO/local-link validation, site structure, and sitemap validation passed. The deploy job was skipped because this was a pull-request run.
- The Hugo test generated and validated **241/241** recipe JSON records and reported **zero recipe-data warnings**.

## Owner-approved Astro scope decision

The owner approved skipping Astro source discovery and continuing with Hugo. The reviewed repository and branch inventory contained no Astro source/configuration, so the project does not fabricate an Astro implementation or expose a misleading Astro/Hugo switcher. The dual-engine switcher remains deferred unless a genuine Astro source is later supplied.

## Current scope boundary

The Hugo content inventory and multilingual recipe data layer are complete for the current source snapshot. Page bodies still use preserved original HTML; native reusable recipe layouts have not replaced the compatibility layout. No production routing or engine switch has been made.

## Remaining work

1. Complete a visual review of the native recipe preview across all five locales and common mobile/desktop breakpoints.
2. Test browser interactions (navigation, search, consent, recipe enhancements, video pages) on the Hugo-generated production artifact.
3. Continue converting original recipe routes to native Hugo layouts only after visual, accessibility, metadata, structured-data, and behavior parity checks pass.
4. Revisit an Astro/Hugo switcher only if a real Astro source implementation becomes available.

## Production and rollback

The Hugo production build must retain `CNAME` and all existing public routes. Rollback is a revert of the deployment integration commit or a redeploy of the previous `main` revision; do not manually change DNS or Pages settings. Confirm the live homepage, representative recipe routes in each locale, sitemap, robots.txt, verification file, and critical assets after deployment.
