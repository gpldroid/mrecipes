# MRecipes — Hugo parallel implementation

This is an isolated Hugo build target created from the existing MRecipes website baseline.

## Current implementation stage

- Hugo builds and publishes a byte-preserving static compatibility copy from `static/`.
- Existing URL paths, five locale directories, HTML pages, assets, robots.txt, sitemap.xml, verification file, and i18n resources are retained.
- This first stage deliberately avoids lossy HTML-to-Markdown conversion and avoids changing the live site.
- It is a Hugo-generated preview shell, not yet a native Hugo content/theme conversion. Recipe content and shared templates can be migrated to Hugo-native structures after output parity is established.

## Build

Install Hugo (standard edition), then run:

```sh
hugo --source hugo-site --destination ../hugo-preview --cleanDestinationDir
```

The output is written to `hugo-preview/` at repository root. It is not deployed to production.

## Source baseline

The files under `static/` are Git blob references copied from the existing MRecipes working baseline. See `../migration/content-manifest.json` for the inventory. The production `main`, CNAME, Pages settings, and current deployment remain untouched.
