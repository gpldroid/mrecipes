# MRecipes — Hugo production implementation

Hugo is the production build engine for MRecipes. It manages the page inventory and generates the GitHub Pages artifact while preserving the existing public HTML output through a compatibility layout.

## Current architecture

- Hugo project configuration: `hugo.toml`.
- Generated Hugo content inventory: `generated-content/`.
- Normalized multilingual recipe data: `generated-data/recipes/<locale>/<slug>.json`.
- Preserved source snapshot: `static/` (tracked in Git; refreshed in the CI working copy from the prepared public website before production build).
- Compatibility renderer: `layouts/_default/raw-document.html`.
- Native recipe templates: `layouts/partials/recipes/` and `layouts/native-recipe-preview/`.
- Native template review surface: `/__hugo-native/` in the generated artifact; all preview pages must remain `noindex,nofollow`.
- Public assets and existing browser runtime remain in the static website source.

The compatibility layout is intentionally retained until native templates pass visual, accessibility, content, metadata, structured-data, and browser-behavior parity checks. Do not replace production routes merely because the Hugo build succeeds.

## Production build

The canonical production workflow is `../.github/workflows/pages.yml`. It prepares the existing website, runs SEO/content/image checks, synchronizes the prepared public files into this Hugo project, generates page/recipe data, builds Hugo, verifies route parity, and deploys the result to GitHub Pages.

The workflow currently pins Hugo `0.152.2` (standard edition). For a local reproduction, install that exact version and run from the repository root:

```sh
python3 scripts/sync-site-to-hugo.py
python3 hugo-site/migrate_html_to_hugo.py
hugo --source hugo-site --destination ../public --cleanDestinationDir
```

The standalone preview workflow `.github/workflows/hugo-preview.yml` validates the isolated preview and uploads a short-lived artifact; it does not deploy to the production domain.

## Validation and release safety

- The production build expects 281 source HTML pages and validates byte-for-byte SHA-256 parity for each generated public page.
- The recipe migration expects 241 recipe routes and 241 normalized records, with no missing required name/ingredient/instruction data.
- Native preview inventory expects 241 detail pages plus the locale-grouped index.
- The Google verification file, `CNAME`, `robots.txt`, sitemap, canonical URLs, hreflang, JSON-LD, and existing JavaScript/CSS behavior must remain valid.
- A successful CI build is not a substitute for checking live HTTP responses and visually testing the deployed site.

## Astro decision

The owner approved skipping Astro discovery. No genuine Astro source exists in the reviewed MRecipes repository, and the original static HTML site is not Astro. Do not create a misleading engine switcher or import the unrelated FastSEO Astro project. Reopen this scope only if an authentic, independently buildable MRecipes Astro source is supplied.

## Next work

Follow `../docs/MAINTENANCE_ROADMAP.md` for the ordered visual QA, browser regression, SEO/live-domain verification, native-template rollout, and automation fixes. Record each completed gate in `../docs/HUGO_IMPLEMENTATION_STATUS.md`.
