# MRecipes — parallel Hugo implementation

This is an isolated Hugo implementation built from the existing MRecipes website baseline. The original site remains preserved under `static/` in Git and is not deployed from this project.

## Current implementation

- Hugo manages the page inventory through generated content files in `generated-content/`.
- `migrate_html_to_hugo.py` extracts title, description, language and exact public URL into Hugo front matter from the preserved HTML snapshot.
- A dedicated `raw-document` layout emits each complete HTML document unchanged. This deliberately preserves head metadata, JSON-LD, hreflang, existing scripts, navigation hooks, attribution and page markup while Hugo takes ownership of the page routes.
- The Google Search Console verification file remains a byte-exact static file.
- CSS, JavaScript, images, fonts, sitemap, robots and i18n resources remain static assets.
- The migration runs in the CI checkout; it does not delete or rewrite the committed source snapshot.

This is the first content-managed Hugo stage. It is intentionally a compatibility bridge, not yet the final semantic Markdown recipe model or reusable visual theme. Those can be introduced after route and HTML parity are verified.

## Build

Install Hugo standard edition and run:

```sh
python3 hugo-site/migrate_html_to_hugo.py
hugo --source hugo-site --destination ../hugo-preview --cleanDestinationDir
```

The generated preview is written to `hugo-preview/` at repository root. It is not deployed to production.

## Validation

The `Hugo parallel preview validation` workflow verifies the five locale roots, important recipe routes, static assets, and byte-for-byte equality between each original HTML document and its Hugo-rendered output.

## Source baseline

The source snapshot under `static/` is retained in Git. See `../migration/content-manifest.json` and `../docs/HUGO_IMPLEMENTATION_STATUS.md`. Production `main`, CNAME, Pages settings and the live domain remain untouched.
