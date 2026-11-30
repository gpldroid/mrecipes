# MRecipes — Hugo production implementation

Hugo is the production build engine for MRecipes. All 281 Hugo-managed public routes render through native document layouts. The original page-body markup is preserved as source content; all 241 recipe routes use normalized multilingual Hugo data for generated Recipe JSON-LD.

## Current architecture

- Hugo project configuration: `hugo.toml`.
- Generated Hugo content inventory: `generated-content/`.
- Normalized multilingual recipe data: `generated-data/recipes/<locale>/<slug>.json`.
- Preserved source snapshot: `static/` (tracked in Git; refreshed in the CI working copy from the prepared public website before production build).
- Native document layouts: `layouts/_default/native-document.html` and `layouts/_default/native-recipe.html`.
- Recipe data/partials: `layouts/partials/recipes/`.
- Native template review surface: `/__hugo-native/` is generated and validated in CI, but excluded from the public production artifact.
- Public assets and existing browser runtime remain in the static website source.

All managed public routes are now rendered through Hugo-native document layouts. Source body fragments remain preserved to avoid content loss while the document shell and recipe structured data are Hugo-managed. Further content decomposition into reusable partials must preserve the same source parity.

## Production build

The canonical production workflow is `../.github/workflows/pages.yml`. It prepares the existing website, runs SEO/content/image checks, synchronizes the prepared public files into this Hugo project, generates page/recipe data, builds Hugo, verifies route parity, and deploys the result to GitHub Pages.

The workflow currently pins Hugo `0.170.1` (standard edition). For a local reproduction, install that exact version and run from the repository root:

```sh
python3 scripts/sync-site-to-hugo.py
python3 hugo-site/migrate_html_to_hugo.py
hugo --source hugo-site --destination ../public --cleanDestinationDir
```

The standalone preview workflow `.github/workflows/hugo-preview.yml` validates the isolated preview and uploads a short-lived artifact; it does not deploy to the production domain.

## Validation and release safety

- The production build expects 281 Hugo-managed pages and validates exact original body/main-fragment hashes for every native-layout route.
- The recipe migration expects 241 recipe routes and 241 normalized records, with no missing required name/ingredient/instruction data; Recipe JSON-LD is generated from this model.
- Native preview inventory expects 241 detail pages plus the locale-grouped index and remains noindex/excluded from production.
- The Google verification file, `CNAME`, `robots.txt`, sitemap, canonical URLs, hreflang, JSON-LD, and existing JavaScript/CSS behavior must remain valid.
- A successful CI build is not a substitute for checking live HTTP responses and visually testing the deployed site.

## Astro decision

The owner approved skipping Astro discovery. No genuine Astro source exists in the reviewed MRecipes repository, and the original static HTML site is not Astro. Do not create a misleading engine switcher or import the unrelated FastSEO Astro project. Reopen this scope only if an authentic, independently buildable MRecipes Astro source is supplied.

## Next work

Follow `../docs/MAINTENANCE_ROADMAP.md` for visual QA, browser regression, SEO/live-domain verification, and remaining native content-model improvements. Record each completed gate in `../docs/HUGO_IMPLEMENTATION_STATUS.md`.


## Current visual and brand implementation — 2026-11-30

- PR #71 is merged into `main` as `40aef784669c96edcb5dbabb7c85427d45aba2ca`.
- Approved direction: Modern Colorful, coral-red accent, Light and Dark themes, responsive layout, and five-locale support (EN/AR/FR/ES/RU).
- The Hugo shared shell loads the design assets and renders the localized header/footer. The theme toggle persists the preference using `mrecipes-theme` and respects the system preference when no saved value exists.
- Canonical SVG brand files are maintained in the root asset source and mirrored into `static/assets/images/`: `mrecipes-logo.svg`, `mrecipes-logo-light.svg`, and `mrecipes-favicon.svg`.
- Root assets are synchronized during the canonical Pages workflow. Edit the root source assets unless the workflow explicitly documents a generated-only Hugo artifact; do not let the copies drift.
- The merge's Hugo, SEO preflight, and browser regression checks passed as recorded in PR #71. Continue to require post-deploy live checks and visual review; do not infer successful deployment or Google indexing from PR checks alone.

## SEO and build handoff — 2026-11-30

The current sitemap contains 135 URLs; the managed Hugo route manifest contains 281 routes. These counts serve different purposes. Recorded production checks report 135/135 sitemap URLs and 281/281 managed routes returning HTTP 200. A separate live SEO metadata audit recorded 235 issues across 281 routes and remains under diagnosis. Do not weaken the canonical/robots policy to make this audit pass. Resolve final-artifact metadata parity and repeat cache-busted live checks before declaring SEO acceptance.

See `../docs/SEO_BUILD_HANDOFF.md` for the reproducible build sequence, release gates, and known SEO follow-up.
