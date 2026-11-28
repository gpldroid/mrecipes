# Hugo implementation status

**Working branch:** `migration/hugo-parallel`  
**Current Hugo commit:** `2fc0fc7d8ca1dce9af321526f224db101227f0ab`  
**Production:** unchanged; no Pages deployment or domain cutover performed.

## Owner decision

The owner approved skipping discovery of the missing Astro source and proceeding with Hugo. The existing MRecipes website is the accepted content/route baseline for this Hugo work. No files from the unrelated FastSEO Astro project are used.

## Completed — Hugo compatibility foundation

- Added an independent Hugo project at `hugo-site/`.
- Added `hugo-site/hugo.toml` with an isolated output directory (`hugo-preview/`).
- Mirrored 365 existing site files into `hugo-site/static/` by reusing their exact Git blobs: 282 HTML pages, 74 asset files, and 6 i18n resources, plus root SEO/verification resources.
- Preserved the current public path structure, including the English root, `/ar/`, `/fr/`, `/es/`, `/ru/`, recipe paths, legal pages, and asset URLs.
- Added an independent GitHub Actions workflow, `.github/workflows/hugo-preview.yml`, that installs Hugo, builds the isolated output, and checks the five locale roots, recipe index, sitemap, robots file, and assets.
- The Hugo preview workflow completed successfully on 2026-11-28 (run 46192341501).

## Important scope boundary

This is a **working Hugo-generated compatibility build**, not the final native Hugo content/theme refactor. Existing HTML is intentionally retained as static source in this first phase to avoid changing recipe text, structured data, attribution, JavaScript behavior, or SEO URLs through a rushed conversion.

The next Hugo phase is to move page content into Hugo-managed content/data structures and implement reusable layouts/partials while comparing generated output against the preserved compatibility baseline. That work must preserve the original 282 HTML routes and all current behavior. The static snapshot remains available until each route passes parity checks.

## Not yet completed

- Native Hugo content model and reusable layouts for all page types.
- Automated page-by-page HTML/metadata/JSON-LD/internal-link parity comparison.
- Full runtime checks for search, navigation, consent, YouTube integration, and Supabase-dependent behavior.
- A visitor-facing engine switcher.
- Same-domain dual-engine routing and SEO/canonical policy.
- Public deployment or production cutover.

## Safety

The Hugo build writes only to the isolated `hugo-preview/` output in CI. The production `main` branch, `CNAME`, GitHub Pages settings, and live `mrecipes.online` deployment were not changed. The preview workflow does not deploy to GitHub Pages.
