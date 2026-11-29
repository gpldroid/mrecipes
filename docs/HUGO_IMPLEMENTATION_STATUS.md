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
- The production Pages artifact is built by Hugo only after SEO, verification, attribution, responsive-image generation, and existing validation steps.
- The public route inventory, custom domain, metadata, and front-end runtime are preserved by the compatibility layer.
- The original committed snapshot is retained in Git; CI refreshes its working copy without committing the refreshed snapshot.

## Production release and latest successful validation

- PR #40 was merged into `main` as `7492cda761f11e72156e2691c0628bf4e27621de` on 2026-11-29.
- [GitHub Pages production run 46206585230](https://github.com/gpldroid/mrecipes/actions/runs/46206585230) completed successfully. The build used Hugo, passed the full production route/data/preview checks, uploaded the Hugo artifact, and the deploy job reported success. GitHub Pages reported the environment URL `https://gpldroid.github.io/mrecipes/`; the repository retains `CNAME` for `mrecipes.online`.
- The workflow persisted its generated sitemap to `main`; current main at the time of this record was `e6885664cce44334a31b6ed73cf001ffa75cea23`.

## Latest successful validation

- [Hugo preview – PR run 46206499644](https://github.com/gpldroid/mrecipes/actions/runs/46206499644) and [push run 46206495763](https://github.com/gpldroid/mrecipes/actions/runs/46206495763): Hugo build and recipe data checks passed on the final PR head.
- [SEO preflight – PR run 46206499610](https://github.com/gpldroid/mrecipes/actions/runs/46206499610) and [main run 46206585194](https://github.com/gpldroid/mrecipes/actions/runs/46206585194): SEO checks passed.
- [Pages PR build 46206499651](https://github.com/gpldroid/mrecipes/actions/runs/46206499651): Hugo production artifact and all validation steps passed; deployment was correctly skipped for the PR event.
- Production run 46206585230: all build and deploy jobs passed.
- The Hugo test generated and validated **241/241** recipe JSON records and reported **zero recipe-data warnings**.

## Owner-approved Astro scope decision

The owner approved skipping Astro source discovery and continuing with Hugo. The reviewed repository and branch inventory contained no Astro source/configuration, so the project does not fabricate an Astro implementation or expose a misleading Astro/Hugo switcher. The dual-engine switcher remains deferred unless a genuine Astro source is later supplied.

## Current scope boundary

The Hugo content inventory and multilingual recipe data layer are complete for the current source snapshot. Production is now built and deployed by Hugo. Existing public page bodies still use preserved original HTML through the compatibility layout; native reusable recipe layouts have not replaced original routes. Public paths and domain remain unchanged.

## Remaining work

1. Complete a visual review of the native recipe preview across all five locales and common mobile/desktop breakpoints.
2. Test browser interactions (navigation, search, consent, recipe enhancements, video pages) on the Hugo-generated production artifact.
3. Continue converting original recipe routes to native Hugo layouts only after visual, accessibility, metadata, structured-data, and behavior parity checks pass.
4. Revisit an Astro/Hugo switcher only if a real Astro source implementation becomes available.

## Production and rollback

The Hugo production build retained `CNAME` and passed 281/281 byte-identical HTML route checks before deployment. GitHub Pages reported a successful deployment in run 46206585230 and supplied `https://gpldroid.github.io/mrecipes/` as the environment URL. A direct external HTTP check of the custom domain could not be completed from this environment, so confirm `https://mrecipes.online/` in a normal browser. Rollback is a revert of the deployment integration commit or a redeploy of the previous `main` revision; do not manually change DNS or Pages settings.
