# MRecipes — maintenance and completion roadmap

**Last audited:** 2026-11-29 00:43 UTC  
**Production engine:** Hugo  
**Production domain:** https://mrecipes.online/  
**Production branch:** `main`

This is the active work queue after the Hugo production integration. It supersedes the historical dual-engine task ordering in `ASTRO_HUGO_MIGRATION_PLAN.md` where the two differ. Do not claim a task is complete solely because a build job passed.

## Confirmed baseline

- PR #40 merged as `7492cda761f11e72156e2691c0628bf4e27621de`.
- Production Pages run [46206585230](https://github.com/gpldroid/mrecipes/actions/runs/46206585230) succeeded.
- Hugo generates the production artifact.
- 281/281 original HTML routes pass byte-for-byte parity validation.
- 241/241 recipe routes have normalized data records with required name, ingredients, and instructions; zero recipe-data warnings.
- Native Hugo recipe review output contains 241 detail previews plus a locale-grouped index; CI validates it, but production excludes the review-only path.
- Five locales are represented: en, ar, fr, es, ru.
- Public content remains on the compatibility layout; native templates have not yet replaced production article bodies.
- Astro source is absent; owner approved skipping discovery. No switcher exists or should be simulated.

## Priority 1 — verify the deployed site externally

- [ ] Open `https://mrecipes.online/` and confirm HTTP 200 and correct homepage rendering.
- [ ] Check representative routes: English home/recipe, Arabic home/recipe (RTL), French, Spanish, Russian, and information/legal pages.
- [ ] Check `/robots.txt`, `/sitemap.xml`, `/CNAME` is not exposed as a public page, and representative CSS/JS/image assets.
- [ ] Confirm canonical and hreflang URLs point to the intended public domain.
- [ ] Confirm the GitHub Pages environment URL and custom domain resolve to the same current deployment.

**Acceptance:** sampled pages/assets return expected status/content; no unexpected redirect, 404, mixed-content, or wrong-domain canonical.

## Priority 2 — visual QA of native Hugo recipe templates (CI-only output)

- [ ] Review the CI-only preview index and at least one detail page in each locale.
- [ ] Compare with the equivalent original public page at mobile and desktop breakpoints.
- [ ] Verify Arabic RTL, ingredient/instruction ordering, image crop/alt text, typography, cards, navigation/footer, and responsive overflow.
- [ ] Inspect missing optional fields and ensure they remain omitted rather than fabricated.
- [ ] Check the preview is noindex/nofollow and links back to the original route.

**Acceptance:** no content truncation, layout breakage, wrong locale, broken images, or misleading structured data.

## Priority 3 — browser behavior regression

- [ ] Header/footer mounting and mobile navigation.
- [ ] Search, recipe directory, filters/pagination, and internal links.
- [ ] Recipe enhancements, print/share controls, and video pages.
- [ ] Consent banner, preference editing, and consent-gated analytics/ads.
- [ ] Supabase optional integration and static fallback when unavailable/unconfigured.
- [ ] YouTube API integration with and without generated key configuration.
- [ ] Keyboard navigation, focus visibility, and basic screen-reader labels.

**Acceptance:** core static recipe reading works without backend services; no browser console errors in critical flows.

## Priority 4 — SEO and content integrity

- [ ] Re-run sitemap/canonical/hreflang checks on the actual built artifact.
- [ ] Spot-check Recipe JSON-LD against visible ingredients and instructions in all locales.
- [ ] Check noindex rules for preview/template/duplicate localized pages.
- [ ] Review localized-content completeness separately from route existence.
- [ ] Confirm image attribution/licensing records survive image workflows.
- [ ] Confirm no generated secrets or private API credentials enter the repository/artifact.

**Acceptance:** no duplicate/conflicting canonicals, invalid structured data, broken locale links, or exposed credentials.

## Priority 5 — native Hugo rollout, incremental only

- [ ] Choose a small representative set of recipes across locales.
- [ ] Implement native templates without changing their public route.
- [ ] Compare page content, metadata, JSON-LD, accessibility, and browser behavior.
- [ ] Run route parity and regression checks for each batch.
- [ ] Expand only after the pilot is accepted; keep a revertable compatibility path.

**Acceptance:** each migrated route passes the same checks as the compatibility page before rollout.

## Priority 6 — automation and documentation

- [x] Record the responsive-image workflow failure: derivative generation succeeded; final Git push failed because main advanced concurrently.
- [x] Harden that workflow to fetch/rebase onto latest main before pushing.
- [ ] Confirm the next responsive-image workflow run completes successfully.
- [ ] Keep README, CHANGELOG, architecture, migration status, and this roadmap synchronized.
- [ ] Record every release SHA, workflow run, and rollback point.

## Deferred: Astro and engine switcher

Astro source discovery was explicitly skipped by owner direction. Do not create `astro.config.*`, `package.json`, placeholder Astro pages, or a fake switcher to satisfy the old plan. Reopen this only if the owner supplies a genuine MRecipes Astro project that can be independently built. Any future same-domain engine switch requires a hosting/routing and canonical/hreflang design first.

## Release and rollback rules

- Work on a feature branch and review diffs before merge.
- Do not change CNAME, DNS, or GitHub Pages settings as part of routine template work.
- Deploy only through the reviewed Pages workflow.
- If production regresses, revert the responsible deployment integration commit and redeploy the last known-good main revision; verify the domain and key routes afterward.


## Production route isolation — 2026-11-29

- [x] Keep Hugo as the GitHub Pages production builder; latest main deployment for `a5453b4` completed successfully.
- [x] Validate native review pages during the build, then remove `public/__hugo-native/` before artifact upload.
- [x] Remove the visitor-facing Hugo preview link from the shared header while preserving the language selector.
- [ ] After PR merge, verify the deployed custom domain returns 404 for `/__hugo-native/` and normal 200 responses for the homepage and representative recipe routes.


## Phase 3 content inventory correction and controls — 2026-11-29

- [x] Reconciled the repository-wide 575 HTML baseline entries with the actual public-site inventory.
- [x] Confirmed the 575 entries consist of 282 root public HTML files, 282 committed copies under `hugo-site/static/`, and 11 Hugo layout HTML files. These are not 575 distinct public URLs.
- [x] Confirmed 282 canonical public HTML source files: 241 recipe detail routes, 5 homepages, 25 information/legal pages, 6 recipe indexes, 2 video pages, 1 not-found page, 1 Google verification file, and 1 recipe template.
- [x] Confirmed 281 pages are migrated into Hugo content; the Google verification HTML remains static and unchanged.
- [x] Replaced the stale content manifest (which referenced an old branch/commit) with a canonical manifest derived from the approved route map.
- [x] Added a CI validator for exact manifest coverage and immutable Git blob hashes.
- [x] Added a reproducible taxonomy inventory from normalized recipe records. Categories and cuisines are included only when explicitly present in source data; no inferred values are added.
- [ ] Review the generated category/cuisine inventory and decide whether taxonomy URLs should be introduced. Hugo taxonomy output remains disabled until route/canonical/SEO design is approved.
- [ ] Continue native template visual and browser parity review before replacing any public HTML route.


## Phase 3 production release and Phase 4 taxonomy review preparation — 2026-11-29

- [x] Merged PR #48 (`7062c6382eb964a3677bfbaf1d46e4422a8841c5`) after the Phase 2 baseline, Hugo preview, SEO preflight, and production build checks succeeded.
- [x] Confirmed production Pages run [46264673055](https://github.com/gpldroid/mrecipes/actions/runs/46264673055) completed successfully: Hugo build and deploy jobs both succeeded; 281/281 public HTML routes passed byte-identical parity and 241/241 recipe records passed validation with zero recipe warnings.
- [x] Confirmed native Hugo review pages were validated and excluded from the public artifact before deployment.
- [ ] Verify live HTTP responses for the custom domain and representative locale/content/asset URLs. The web inspection environment could not access `mrecipes.online`; GitHub Actions success is not a substitute for this external check.
- [x] Retained the generated category/cuisine inventory as a CI artifact and reviewed it; see `docs/TAXONOMY_AUDIT.md`. Public taxonomy routes remain disabled pending vocabulary normalization.
- [ ] Continue native template visual QA and browser regression before replacing any existing public HTML route.

## Native Hugo production document rollout — 2026-11-29

- [x] Merged PR #51 (`02cdbdfcccd62ccd681c0b82a8d3cf95ebc6a9cc`): all 281 Hugo-managed routes now use native Hugo document layouts.
- [x] Rendered all 241 recipe routes through the native recipe layout and generated Recipe JSON-LD from the normalized multilingual data model.
- [x] Preserved original body/main fragments, canonical/hreflang metadata, locale direction, scripts, public routes, and the static Google verification file; CI checks body/main hashes.
- [x] PR checks passed for baseline integrity, SEO preflight, isolated Hugo preview, and production artifact build.
- [ ] Confirm the post-merge GitHub Pages deployment completes successfully.
- [ ] Run browser-based visual QA at mobile and desktop breakpoints for homepage, recipe pages in all five locales, indexes, information/legal pages, and video pages.
- [ ] Run interactive regression for navigation, search/filtering, consent, ads/analytics gating, YouTube, optional Supabase behavior, print/share, and keyboard accessibility.
- [ ] Verify live HTTP responses for the custom domain, localized pages, robots, sitemap, and representative assets.
- [ ] Continue converting repeated body sections into Hugo-native reusable partials/data structures only where source parity and editorial completeness remain demonstrably intact.

## Post-merge verification and taxonomy decision — 2026-11-29

- [x] Confirmed production Pages run [46274123175](https://github.com/gpldroid/mrecipes/actions/runs/46274123175) completed successfully: 31/31 build steps and 3/3 deploy steps passed on merge commit `ac50ee51c04af7ff1687890a10cba63b32f7be39`.
- [x] Confirmed 281/281 managed routes rendered through native Hugo layouts with exact source body/main hashes; 241/241 recipe records validated; zero recipe warnings; native preview pages excluded from public output.
- [x] Inspected the latest taxonomy artifact and recorded the source audit in `docs/TAXONOMY_AUDIT.md`.
- [x] Decision: keep taxonomy/term output disabled until multilingual labels, semantic classification, and indexable page value are reviewed and approved.
- [ ] Verify live HTTP responses for the custom domain and representative locale/content/asset URLs. The web/container inspection environments could not resolve or access `mrecipes.online`; GitHub Pages deployment success is independently confirmed.
- [ ] Run browser-based visual QA and interaction regression at mobile and desktop breakpoints for all five locales and the homepage, recipe pages, indexes, legal pages, and video pages.
