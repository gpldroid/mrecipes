# MRecipes — Route Compatibility Map

**Baseline commit:** `6859d4efe5f4f79c86a0016283b6d4b01053bfc0`  
**HTML routes mapped:** 575  
**Machine-readable source:** `migration/phase-2-route-map.json`

Every current HTML document has a route record containing:
- repository source path;
- public URL path;
- locale (en/ar/es/fr/ru);
- page/content type;
- source byte size and Git blob SHA-1;
- intended Hugo permalink.

## Route policy

The `targetHugoPermalink` is deliberately identical to `publicPath`. This is a preservation contract, not a proposal to normalize routes. Existing `.html` suffixes and locale-specific route shapes remain unchanged.

## Route inventory by locale

| Locale | HTML documents |
|---|---:|
| en | 355 |
| ar | 55 |
| es | 55 |
| fr | 55 |
| ru | 55 |

## Route inventory by content type

| Type | Count |
|---|---:|
| homepage | 5 |
| information-or-legal-page | 50 |
| not-found | 1 |
| other-html | 263 |
| recipe-detail | 241 |
| recipe-index | 11 |
| template | 2 |
| video-page | 2 |

## Change control

Any future permalink change requires:
1. identifying all inbound/internal references;
2. adding an explicit redirect from the old URL;
3. preserving canonical and hreflang correctness;
4. checking sitemap output;
5. running route coverage and redirect tests;
6. recording the change in the migration changelog.

No permalink changes are included in Phase 2.


## Distinguishing repository files from public routes

The 575 records in the Phase 2 route map cover all tracked HTML paths. They include duplicated root/static snapshot copies and Hugo layout HTML. The 282 public source routes are separately listed in `migration/content-manifest.json`; their source files remain at the root public-site paths. Hugo manages 281 pages and preserves the Google verification HTML as static content.

## Reproducible inventory updates

The approved route contract and public content manifest are regenerated together:

```bash
# Verify the committed inventory matches the working tree
python3 scripts/update-content-inventory.py --check

# After an intentional HTML content edit, refresh hashes and document why
python3 scripts/update-content-inventory.py --write --reason "Describe the approved content correction"

# Run all route/baseline checks before opening a pull request
python3 scripts/validate-phase-2-baseline.py
python3 scripts/validate-content-manifest.py
python3 scripts/validate-route-seo.py
```

The updater refreshes byte counts and Git blob hashes in the route map and public manifest. It records controlled HTML edits in `phase-2-baseline.json:allowedChanges` with the exact Git blob SHA, reason, and update date. It refuses route additions/removals, non-HTML baseline edits, and permalink changes. Those require a separately reviewed migration change.

Pull requests run read-only validation and SEO preflight. The GitHub Pages workflow is production-only and runs on pushes to `main` or manual dispatch; it does not build/deploy from pull request events.
