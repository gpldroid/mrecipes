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

- Added `migrate_html_to_hugo.py`, which turns every eligible source HTML page into a Hugo content file with front matter for title, description, language, and exact URL.
- Added a `raw-document` layout. It emits the complete original HTML document so all existing metadata, JSON-LD, hreflang, scripts, markup, and attribution remain unchanged during this transitional phase.
- The Google verification HTML remains an unchanged static file.
- Assets and root sitemap/robots/i18n resources remain static.
- The CI workflow runs the migration only in its temporary checkout. The committed `static/` snapshot is not modified.
- CI now compares every generated page against its source SHA-256 to enforce byte-for-byte output parity.

## Stage 2 validation result\n\n- Hugo content migration completed successfully in GitHub Actions run [46193186984](https://github.com/gpldroid/mrecipes/actions/runs/46193186984).\n- 281 complete HTML pages were converted to Hugo-managed content files; the Google verification file remains static.\n- All 281 rendered page outputs passed byte-for-byte SHA-256 comparison against their preserved source documents.\n- Required locale roots, recipe routes, sitemap, robots, and assets passed the workflow checks.\n\n## Current scope boundary

Hugo now manages the page inventory and output routes, but the page bodies are still preserved full HTML documents. This is a safe migration bridge, not the final native recipe Markdown model or reusable design system.

## Remaining work

1. Run and pass the updated Hugo content migration and byte-parity workflow.
2. Convert recipe documents into structured Hugo front matter/data (ingredients, instructions, times, servings, images, JSON-LD) while retaining the same output.
3. Build reusable layouts and partials incrementally, with route and HTML regression checks.
4. Audit all five locales, JavaScript behavior, Supabase integration, search, consent, and internal links.
5. Only after parity, plan a non-production preview and then discuss same-domain routing and the engine switcher.

## Production safety

The production `main`, `CNAME`, GitHub Pages settings, and live domain have not been changed. The Hugo workflow builds only an isolated preview and never deploys to Pages.
