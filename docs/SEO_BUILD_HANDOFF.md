# MRecipes — SEO and build handoff

**Reviewed:** 2026-11-30  
**Production domain:** https://mrecipes.online/  
**Production branch:** `main`  
**Production generator:** Hugo 0.170.1 (pinned by `.github/workflows/pages.yml`)

This document records the current known state and the next safe actions. It deliberately separates build validation, live HTTP availability, metadata correctness, Google indexing, and translation quality; passing one does not prove the others.

## Architecture and source-of-truth

- Hugo is the sole production generator. Do not introduce a second generator or a parallel public site.
- The root public HTML and asset folders remain the upstream editorial sources synchronized into `hugo-site/` during the Pages workflow.
- Hugo renders the managed document shell/layouts and generated recipe structured data while preserving source editorial body fragments. Keep route/body parity checks enabled.
- The five locales are EN, AR, FR, ES, and RU. Preserve RTL for Arabic and verify locale metadata/alternates on representative pages in every language.
- PR #71 merged the Modern Colorful coral-red visual system, SVG identity assets, and persistent Light/Dark theme. Merge commit: `40aef784669c96edcb5dbabb7c85427d45aba2ca`.

## Known inventory and SEO observations

| Inventory/check | Recorded result | Interpretation |
|---|---:|---|
| Sitemap URL count | 135 | Indexable sitemap subset; not the complete managed route count |
| Hugo-managed public routes | 281 | Build/content route manifest |
| Live sitemap crawl | 135/135 HTTP 200 | URLs responded; not proof of indexing |
| Live managed-route crawl | 281/281 HTTP 200 | Route availability passed |
| Live metadata audit | 235 issues / 281 routes | SEO metadata acceptance remains open |

The metadata mismatch was previously observed after a successful deployment. Reported issue classes included missing or unexpected robots directives, localized duplicate recipe noindex/canonical policy mismatches, missing titles, and description lengths outside the validator's expected range. A stale CDN response or artifact/head mismatch was proposed as a hypothesis, not established as the cause.

A static inspection of `hugo-site/static/sitemap.xml` found no `xhtml:link` hreflang annotations and no image sitemap entries. This is a sitemap-specific observation only: it does not prove that HTML hreflang links are absent. Validate rendered HTML alternates separately.

## Priority work queue

1. **Establish one source/output comparison.** Run the SEO preparation steps and retain the prepared root HTML as the expected metadata source. Compare the final Hugo artifact's title, description, robots, canonical, hreflang, Open Graph, and structured data against that source for every managed route.
2. **Fix the validator inputs, not the policy.** The migration step may consume the temporary `hugo-site/static` snapshot. Validators running after migration must read the preserved root source or an explicit retained artifact; do not point them at a directory that has intentionally been consumed.
3. **Verify localized duplicate policy.** Confirm the expected index/noindex and canonical behavior for FR/ES/RU recipe pages against the approved policy in the current source. Do not remove noindex or redirect/canonicalize language variants simply to reduce the error count.
4. **Validate alternates.** For each indexable localized page, ensure self-referencing and reciprocal hreflang links point to real, canonical, language-matched routes; verify `x-default` only where the site's routing policy defines it. Check locale code, URL, and reciprocal coverage.
5. **Validate sitemap completeness by policy.** Compare sitemap entries with the intended indexable URL inventory, not blindly with all 281 routes. Exclude noindex/duplicate/quarantined routes where the policy requires. Require unique HTTPS URLs on `mrecipes.online`, valid lastmod values, and existing canonical targets.
6. **Validate structured data.** Check Recipe JSON-LD against visible recipe content; do not invent ratings, reviews, nutrition, author, or recipe facts. Keep JSON-LD counts and language consistent with visible content.
7. **Run cache-busted live checks after deployment.** Use a deployment-specific query string and no-store request headers. Compare live HTML with the exact deployed artifact. Record each failure with route, locale, response, and expected/actual metadata.
8. **Check Google Search Console separately.** Verify the `mrecipes.online` Domain property or URL-prefix property is accessible, then review indexing, Page indexing, sitemap processing, performance, and Core Web Vitals by locale. HTTP 200 and sitemap inclusion are not evidence of Google indexing.
9. **Review editorial translation completeness.** Use `scripts/audit-i18n-content.py` as triage only; manually compare full article bodies, ingredients, instructions, visible metadata, and Recipe JSON-LD. The audit is not a translation-quality certificate.

## Reproducible local build

Use the Hugo version pinned in `.github/workflows/pages.yml` (currently 0.170.1 standard edition), Python 3, and Node.js for JavaScript/browser checks. From the repository root:

```sh
python3 scripts/seo-build-v2.py
python3 scripts/seo-description-fix.py
python3 scripts/seo-geo-keywords.py
python3 scripts/enhance-recipe-schema.py
python3 scripts/validate-recipe-structured-data.py
python3 scripts/validate-i18n.py
python3 scripts/apply-author-attribution.py
python3 scripts/audit-i18n-content.py
python3 scripts/seo_audit.py
python3 scripts/sync-site-to-hugo.py
python3 hugo-site/migrate_html_to_hugo.py
hugo --source hugo-site --destination ../public --cleanDestinationDir
node --check assets/js/components/header.js
node --check assets/js/components/footer.js
node --check assets/js/main.js
```

This is the documented local preparation/build sequence, not a substitute for the full Pages workflow. The canonical release pipeline is `.github/workflows/pages.yml`; it also performs route/body parity, metadata validation, responsive image work, browser regression, artifact checks, and deployment. The production workflow requires the repository secret `YOUTUBE_API_KEY` for non-PR builds. Never write secrets or generated secret configuration into tracked files.

For an isolated Hugo template preview, see `.github/workflows/hugo-preview.yml`; it does not deploy to the production domain.

## Release acceptance checklist

- [ ] Correct pinned Hugo version used.
- [ ] SEO/content preparation and validation scripts pass.
- [ ] All 281 managed routes are generated and body/main hashes match the preserved source.
- [ ] All 241 normalized recipe records and Recipe JSON-LD validations pass.
- [ ] Final artifact head metadata parity passes for every managed route.
- [ ] Sitemap matches the approved indexable-route policy; no accidental noindex URLs are included.
- [ ] HTML hreflang is valid, reciprocal, and resolves to canonical pages in the five locales.
- [ ] Canonical, robots, descriptions, titles, and Open Graph metadata pass locale-aware checks.
- [ ] Playwright regression passes desktop/mobile, Light/Dark, navigation, search, and RTL checks.
- [ ] GitHub Pages deployment succeeds.
- [ ] Cache-busted live sitemap and full-route checks pass.
- [ ] Live metadata parity passes; record failures instead of weakening policy.
- [ ] Google Search Console property and indexing reports are reviewed by an authorized operator.
- [ ] Manual visual and editorial review completed for EN/AR/FR/ES/RU.

## Related documents

- `README.md` — repository architecture and production workflow.
- `hugo-site/README.md` — Hugo implementation and preview build.
- `docs/MAINTENANCE_ROADMAP.md` — authoritative engineering backlog and live verification status.
- `docs/HUGO_IMPLEMENTATION_STATUS.md` — implementation history and acceptance notes.
- `docs/i18n-full-content-audit.md` — full-content localization audit baseline.
