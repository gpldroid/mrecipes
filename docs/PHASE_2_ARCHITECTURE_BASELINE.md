# MRecipes — Phase 2 Architecture Baseline

**Date:** 2026-11-29  
**Repository:** [gpldroid/mrecipes](https://github.com/gpldroid/mrecipes)  
**Production domain:** https://mrecipes.online/  
**Baseline commit:** `6859d4efe5f4f79c86a0016283b6d4b01053bfc0`  
**Work branch:** `migration/phase-2-architecture-baseline`

## Decision

Hugo is the sole production build and deployment engine. Migration is incremental: the original HTML documents remain preserved as compatibility inputs until each corresponding native Hugo page has passed content, route, SEO, accessibility, and browser-behavior parity checks. This is not permission to run a second production site or to replace all pages at once.

## Repository baseline

The baseline Git tree contains **1015 tracked files**, including **575 HTML documents**.

| HTML inventory | Count |
|---|---:|
| English/root locale | 355 |
| Arabic | 55 |
| Spanish | 55 |
| French | 55 |
| Russian | 55 |
| Recipe detail routes | 241 |
| Information/legal pages | 50 |
| Homepage routes | 5 |
| Recipe index routes | 11 |
| Video pages | 2 |

The complete file-level inventory and Git blob SHA-1 values are in `migration/phase-2-baseline.json`. The complete HTML route inventory is in `migration/phase-2-route-map.json`.

## Current Hugo facts

- Hugo project: `hugo-site/`; config: `hugo-site/hugo.toml`.
- Existing content/data generation scripts and native recipe preview partials remain in place.
- The current production workflow syncs the original public files into `hugo-site/static/` and builds the GitHub Pages artifact with Hugo.
- The current raw-document compatibility layout is still used for public HTML parity. Native recipe templates are a review surface, not yet the public article renderer.
- Current Hugo config disables taxonomy and term kinds. This is retained until the term inventory and canonical taxonomy routes are verified.
- Existing language configuration is in `i18n/config.json`: en, ar, es, fr, ru; Arabic is RTL.

## Target architecture contract

See `migration/phase-2-architecture-contract.json` for the machine-readable contract. Its main rules are:

1. Keep public permalinks exactly as listed in the route map.
2. Separate content (`content/`), structured data (`data/`), layouts/partials (`layouts/`), and public static files (`static/`).
3. Normalize recipe fields without inventing missing ingredients, instructions, cuisine, ratings, times, or dates.
4. Model videos separately while preserving provider IDs, embed URLs, thumbnails, metadata, and recipe relationships.
5. Use Hugo language configuration only after route mapping is verified; never generate a language-switch link to a nonexistent translation.
6. Enable Categories, Tags, and Cuisines only after source values are inventoried and validated.
7. Keep AdSense and Analytics consent-gated; preserve the existing publisher/measurement identifiers and verification artifacts.
8. Keep `ads.txt`, `robots.txt`, `sitemap.xml`, `CNAME`, and the Search Console verification file intact.
9. Do not store secrets in the repository.
10. Make each native-template rollout independently reversible.

## Route preservation policy

The route map records the source path, public path, locale, content type, byte size, source Git blob SHA, and intended Hugo permalink for every HTML document. No route rename, slug normalization, extension removal, locale-prefix change, or trailing-slash change is part of Phase 2.

If a later phase proposes a route change, it must add an explicit redirect and document the SEO reason before changing any output path.

## Protected production assets

| Asset | Baseline blob SHA |
|---|---|
| `ads.txt` | `ea99b72b4149c177b68ce9850bdba40f960b348e` |
| `robots.txt` | `1a6afa4131549e9f1f5ff441d2ee06e8bfda2cf5` |
| `sitemap.xml` | `3726f05c9d26c1e3885912da42ca217d6e9ad6f2` |
| `CNAME` | `ed52f56e731d0a01e37ac3d105194900ce82db84` |
| `googledd5a51d8de510678.html` | `27aa7b260fc66f172edbb377fd17d33db3f76942` |

AdSense and GA4 code are also covered by the complete tracked-file baseline. Consent behavior is a production invariant: advertising must remain gated by marketing consent and analytics by analytics consent.

## Verification

Run:

```bash
python3 scripts/validate-phase-2-baseline.py
```

The validator recomputes Git blob SHA-1 for each baseline file. It fails on any missing or changed baseline file and permits newly added migration documentation and scripts.

## Scope boundary

Phase 2 adds architecture and migration controls only. It does not modify the Hugo production config, HTML content, recipes, videos, styles, JavaScript, sitemap generation, robots behavior, AdSense, Analytics, Search Console, CNAME, or GitHub Pages deployment workflow.


## Public-route count clarification — Phase 3 audit

The repository-wide baseline count of 575 HTML files is a tracked-file count, not 575 unique public pages. It consists of:
- 282 root-level public HTML source files;
- 282 committed mirror copies under `hugo-site/static/`;
- 11 HTML files used by Hugo layouts.

The canonical public inventory therefore contains **282 HTML files**, not 575. The Hugo migration converts **281** of them into generated content; `googledd5a51d8de510678.html` remains a byte-exact static verification file. The canonical public inventory and its hash checks are recorded in `migration/content-manifest.json` and `scripts/validate-content-manifest.py`.
