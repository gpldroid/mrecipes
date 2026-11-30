## [2026-11-30] — Dark & Gold redesign and multilingual recipe photography

### Changed
- Added the shared Dark & Gold visual layer across all five locales, including responsive recipe cards, CSS 3D depth, refined navigation/buttons/category chips, accessible share links, and reduced-motion handling.
- Refined recipe cards inside listing and embedded page sections; fixed image dimensions to reduce layout shift.
- Added a build-time photo synchronization pass: 38 distinct public-domain WebP photos, 26 previously image-less Arabic recipe stubs repaired, and 73 recipe locale routes normalized to the same hero image and image metadata.
- Added a strict image audit covering 241 locale routes / 49 recipe slugs. It verifies one shared image per recipe across available locales and rejects reuse of a hero image across different recipes or byte-identical imported photographs.
- Added a cache-busted live SEO propagation gate before the exhaustive production crawl, while retaining the strict robots, canonical, hreflang and description checks.

### Validation
- SEO preflight, Hugo preview validation, and the Phase 2 architecture baseline pass on the current implementation branch.
- The image audit passed with 241 routes, 49 recipe slugs and 49 distinct hero images.
- Final Hugo artifact validation, browser regression, and the post-deploy 281/281 live SEO crawl remain required before merge and production release.

## [2026-11-29] — Unify the homepage with the Hugo production renderer

### Changed
- The root homepage now delegates to the same shared Hugo document renderer used by recipe, recipe-index, video, static, and general document layouts.
- Added a mandatory architecture gate after Hugo content generation. It checks the six page-family layouts, shared header/footer/design partials, normalized Recipe data/JSON-LD path, and 281-route native-layout inventory.
- This removes the final separate homepage rendering path without rewriting or dropping any source editorial body content.

### Acceptance
- The new architecture gate runs before the Hugo production build; merge and deployment remain conditional on the full Pages workflow and live-domain verification.

## [2026-11-29] — Add dedicated Hugo layouts for each page family

### Added
- Classified managed routes into dedicated Hugo layouts for homepages, recipe detail pages, recipe indexes, video pages, and informational/static pages, with a generic document fallback.
- Added a shared Hugo document renderer so each layout uses the same localized header/footer, design system, document metadata, and recipe structured-data path.
- Added a page-type marker to the rendered body and type-specific design hooks.
- Extended source-parity and design validation to cover every dedicated layout and its page-type marker.

### Preservation
- Existing editorial HTML bodies and main-content hashes remain source-faithful.
- Existing public URLs, metadata, canonical/hreflang, Recipe JSON-LD, and consent behavior remain protected by the existing gates.

## [2026-11-29] — Add desktop and mobile visual regression gates

### Added
- Playwright now verifies the unified Hugo stylesheet and active design tokens on every representative locale/page route.
- Added desktop checks for the real homepage food photograph, three-column recipe grid, and footer surface.
- Added 390px mobile checks for bottom navigation visibility and the one-column recipe grid.
- Kept the existing locale, RTL, SEO, recipe structured-data, menu interaction, and consent regression coverage.

## [2026-11-29] — Move shared header and footer rendering into Hugo

### Added
- Added localized Hugo partials for the shared header and footer and applied them to the homepage, document pages, and recipe pages.
- Moved primary navigation, recipe mega-menu, language selector, search form, mobile tab bar, footer navigation, and category links into server-rendered Hugo markup for all five locales.
- Changed the existing header/footer JavaScript to bind behavior to server-rendered elements instead of rebuilding and replacing the shared shell.
- Kept the cookie-consent state, preference controls, analytics/ad consent integration, and existing interaction behavior in the current runtime.

### Validation
- Extended the all-route design validator to require exactly one Hugo-rendered header and footer on every managed route.
- Preserve source editorial content, main-content hashes, canonical/hreflang policy, recipe structured data, and public route URLs.

# Changelog

## [2026-11-29] — Establish unified Hugo visual design system

### Added
- Added one shared Hugo-injected stylesheet, `assets/css/hugo-redesign.css`, for the homepage, all managed documents, and all 241 recipe routes.
- Introduced a coherent culinary art direction: warm editorial paper, deep herb-green surfaces, paprika accents, image-led recipe cards, restrained depth, and consistent typography.
- Added responsive desktop/tablet/mobile layouts for the hero, recipe grids, sidebars, article reading surfaces, recipe detail sections, video/category cards, footer, and mobile navigation.
- Added RTL-aware behavior, dark-theme variable support for the existing theme states, visible keyboard focus, and reduced-motion handling.
- Added a shared Hugo partial, `site/design-assets.html`, so the design asset is injected by the Hugo templates rather than manually added to individual HTML pages.
- Added `scripts/validate-hugo-design.py` and wired it into Pages CI to verify exactly one design stylesheet on every managed route and required responsive/accessibility rules.

### Scope and preservation
- Hugo remains the only production generator and GitHub Pages remains the deployment target.
- Original page bodies, public URLs, canonical/hreflang metadata, recipe JSON-LD, consent logic, verification tokens, analytics/ad integrations, and recipe source images are not rewritten by this visual layer.
- This is the first visual-system implementation pass; the production browser review at desktop/mobile and all five locales remains a required acceptance gate after CI deployment.

# Changelog

## [2026-11-29] — Diagnose live SEO parity after deployment

### Verified
- PR #62 merged as `8d69ac82ced89d50d606ac88e52bfc8801d0bf40`.
- Production run [46282096044](https://github.com/gpldroid/mrecipes/actions/runs/46282096044) passed Hugo build and GitHub Pages deployment, but the live SEO audit failed.
- The live audit reported 235 metadata issues across 281 routes: missing robots directives, localized duplicate recipes not carrying noindex, missing titles, and descriptions outside the expected length. These are live-response findings, not HTTP availability failures.

### Validator path correction
- The first PR validation exposed a path mistake in the new parity checker: `migrate_html_to_hugo.py` intentionally consumes and removes the temporary `hugo-site/static` HTML snapshot after generating Hugo content.
- Corrected the checker to compare the final Hugo artifact against the preserved, SEO-prepared repository source files instead. No production content or route was changed by this correction.

### Added for diagnosis
- Add a build-time parity validator comparing prepared source head metadata with the final Hugo artifact for every managed route.
- Add a cache-busting query token plus no-store request headers to the live crawler so CDN-stale HTML cannot masquerade as current deployment output.
- Keep the SEO audit gate failing until the final artifact and cache-busted live responses both satisfy the current SEO policy.

### Architecture
- Hugo remains the sole production generator. This is a validation/diagnostic improvement to the existing Hugo deployment.

## [2026-11-29] — Full Hugo-managed route crawl passed

### Verified
- PR #61 merged as `c04da31aea54bbe2d40c15ec732c468370a71647`.
- Production Pages run [46281522824](https://github.com/gpldroid/mrecipes/actions/runs/46281522824) completed successfully: Hugo build, Pages deployment, and post-deploy verification all passed.
- The deployed sitemap returned HTTP 200 for 135/135 URLs.
- The canonical content manifest returned HTTP 200 HTML for all 281/281 Hugo-managed public routes. The Google verification HTML remains excluded and unchanged.

### Added
- Extend the same live route audit to validate each page's title, description length, robots policy, canonical destination, and hreflang targets/uniqueness.
- Apply the existing SEO policy: FR/ES/RU recipe duplicates must be noindex,follow and canonicalize to their English recipe route; other managed pages must allow index,follow (except the special 404 document).
- The live SEO metadata audit remains pending until its own post-deploy run passes.

### Architecture
- Hugo remains the sole production generator; this change strengthens QA in the same Hugo workflow.

## [2026-11-29] — Verify all Hugo-managed routes in production

### Verified
- PR #60 merged as `47826650ef8496d7d33a000787acf84861af01a7`.
- Production Pages run [46281038838](https://github.com/gpldroid/mrecipes/actions/runs/46281038838) passed Hugo build, deployment, representative smoke, and the new full sitemap crawl.
- The live sitemap contained 135 URLs and all 135 returned HTTP 200 with HTML content on `mrecipes.online`.

### Added
- Extended the same crawler to read `migration/content-manifest.json` and validate all 281 Hugo-managed public routes, including routes intentionally excluded from the sitemap.
- The Google Search Console verification HTML remains excluded from the Hugo-managed route crawl and unchanged as a static verification asset.
- The next deployment will verify the expanded 281-route live crawl; it is not marked passed until that production run completes.

### Architecture
- Hugo remains the only production generator. This is an extension of the existing post-deploy QA, not a second architecture.

## [2026-11-29] — Add complete live sitemap route crawl

### Added
- Added `scripts/check-live-sitemap.py`, a standard-library, bounded-concurrency crawler for every URL published in the live XML sitemap.
- The crawler validates HTTPS/canonical-host scope, duplicate-free sitemap entries, all five locale homepages, HTTP 200 responses, final redirect host, and HTML content types.
- Added crawler self-tests to the Hugo production build and wired the full read-only crawl after successful GitHub Pages deployment. The existing 14-route smoke remains as a fast diagnostic layer.

### Scope
- The crawl covers every URL currently listed in the sitemap; it does not claim coverage of all 281 Hugo-managed routes where noindex or other sitemap policy excludes a route.
- Hugo remains the single production generator and the only site architecture. No second framework, parallel production build, or route migration was introduced.

## [2026-11-29] — Hugo production deployment and live-domain acceptance passed

### Verified
- PR #56 merged as `534636ef2de8ee870fe4ddfece92297498e0f2fd`; PR #58 merged as `a679a64a1eabf9910a3fee66df2d18a222625695`.
- Main Pages deployment [run 46279026089](https://github.com/gpldroid/mrecipes/actions/runs/46279026089) completed successfully: Hugo build, GitHub Pages deploy, and post-deploy custom-domain smoke all passed.
- Live smoke returned HTTP 200 for 14 representative routes/assets: five locale homepages, recipe indexes, video pages, a French recipe, `robots.txt`, `sitemap.xml`, main CSS, and header JavaScript.
- The live sitemap parsed successfully and contained 135 URLs, including all five locale homepages.
- Browser-like request headers resolved the earlier 403 seen with the previous command-line request profile; no HTTP 403 remained in the successful post-deploy smoke.

### Remaining
- Live smoke is representative, not a full crawl of all 281 managed routes or a recipe-per-locale audit.
- Manual visual/accessibility review, full localized editorial review, broad interaction coverage, and public editorial-body partial decomposition remain open.


## [2026-11-29] — Browser regression passed and Hugo QA PR merged

### Verified
- PR #53 merged as `8304eb08639ed7b7798d7b689dcdee2dcb479a26` after all required PR checks passed.
- Pages workflow run [46276230604](https://github.com/gpldroid/mrecipes/actions/runs/46276230604) passed the complete build, Hugo route/recipe validation, responsive image generation, Playwright browser regression, and artifact upload steps. Its deploy job was skipped because this run was triggered by a pull-request event; a post-merge `main` deployment must be confirmed separately.
- Hugo preview run [46276230610](https://github.com/gpldroid/mrecipes/actions/runs/46276230610), SEO preflight [46276230642](https://github.com/gpldroid/mrecipes/actions/runs/46276230642), and Phase 2 baseline [46276230662](https://github.com/gpldroid/mrecipes/actions/runs/46276230662) all passed.

### Fixed
- Aligned Playwright hreflang expectations with the current SEO policy: untranslated FR/ES/RU duplicate recipe pages remain noindex and canonicalize to English; English-only video pages retain their authored static hreflang links.

### Remaining
- Live custom-domain HTTP checks and manual visual/accessibility review remain open because the external inspection environment could not retrieve the domain.
- Public editorial body decomposition into additional partials remains gated on exact content and behavior parity; the merged partial refactor is limited to the noindex review surface.


## [2026-11-29] — Modularize reusable Hugo recipe preview sections

### Changed
- Split the CI-only native recipe detail preview into reusable ingredient, instruction, nutrition, and source-attribution partials.
- Kept the existing recipe data resolver, image helper, card partial, and Recipe JSON-LD partial as shared components.

### Preserved
- This refactor is limited to the noindex Hugo review surface. It does not replace or rewrite any of the 241 public editorial recipe bodies; those retain their source HTML and route-level hash checks.
- Public layout, SEO metadata, structured data, URLs, and production behavior remain unchanged.


## [2026-11-29] — Keep native Hugo review pages off production

### Fixed
- Keep Hugo as the GitHub Pages production build engine and retain the custom-domain `CNAME` and original public routes.
- Validate native Hugo recipe review pages during CI, then remove `/__hugo-native/` from the production artifact before upload.
- Remove the visitor-facing Hugo preview shortcut from the shared header while preserving the existing language selector and responsive navigation.
- Add a deployment-artifact guard that fails if the native review path remains in the published output.


## [2026-11-29] — Fix native Hugo preview navigation

### Fixed
- Corrected native Hugo recipe index cards so both the image and title link to the matching generated Hugo recipe preview instead of returning visitors to the original HTML route.
- Added automated validation to both the GitHub Pages production build and the isolated Hugo preview workflow. It checks all 241 card destinations against generated native recipe pages.
- Kept the original public recipe cards and routes unchanged.


## [2026-11-29] — Native Hugo preview shortcut

### Added
- Added a separate localized Hugo action directly below the existing language selector on every page, on desktop and mobile, without changing the language button markup, styling, dropdown, or behavior.
- Recipe pages open the matching native Hugo preview while preserving locale and slug. Other pages open the native Hugo preview index because native page-by-page previews currently exist only for recipes.
- The action opens the existing noindex review surface; original public routes and production rendering remain unchanged.


## [2026-11-29] — Post-deployment documentation and maintenance audit

### Changed
- Aligned README and Hugo documentation with the actual deployed Hugo production architecture and owner-approved Astro scope decision.
- Updated architecture and implementation records with the latest production deployment evidence and remaining QA gates.
- Added a maintenance roadmap for visual, functional, SEO, live-domain, and native-template validation.
- Hardened the auxiliary responsive-image workflow to rebase before pushing generated variants, reducing non-fast-forward failures when other workflows update `main` concurrently.

### Notes
- The responsive-image run 46206585195 generated derivatives successfully but failed at its Git push because `main` had advanced. The main Pages deployment run 46206585230 succeeded independently.


All notable project changes are recorded here. Dates use ISO 8601.

## [2026-11-29] — Hugo production deployment

### Added
- Independent Hugo project under `hugo-site/`, built from the existing MRecipes static-site baseline.
- CI synchronization of the prepared public website files into Hugo's static input before the production build.
- Hugo-managed page inventory with exact URL preservation and a byte-preserving compatibility layout.
- Normalized multilingual Recipe data for 241 recipe routes, with source provenance and no fabricated missing values.
- Native Hugo recipe card/detail/structured-data templates and an isolated `/__hugo-native/` review surface.
- Hugo migration, route/hash, recipe-data, and native-preview validation in GitHub Actions.
- Project architecture, migration status, content manifest, and maintenance guidance.

### Changed
- Production Pages artifact is generated by Hugo after the existing SEO, verification, attribution, image, and link-validation steps.
- Production source remains the existing five-language content and assets; the Hugo build preserves its current public routes, canonical metadata, hreflang, JSON-LD, and HTML output.
- SEO and content-audit scripts exclude Hugo's source tree so duplicate source files are not mistaken for public pages.

### Preserved
- Existing custom domain `mrecipes.online`, root `CNAME`, current public URLs, five locales, original page content, assets, and existing front-end integrations.
- The original source snapshot under `hugo-site/static/` in Git. CI refreshes this working copy from the prepared website before building; it does not rewrite the committed snapshot.
- Current production appearance and behavior through the compatibility layout.

### Deferred
- No Astro source was found in the repository or reviewed branches. Per owner direction, Astro discovery is skipped; no Astro project is fabricated and no Astro/Hugo switcher is claimed.
- Native Hugo layouts are available on the isolated noindex review surface. Replacing original route HTML with fully native layouts remains a separate visual/functional parity task.

## 2026-11-29 — Phase 2 architecture baseline

- Started the Hugo-only production architecture work on `migration/phase-2-architecture-baseline`; `main` and the live deployment were not modified.
- Recorded a fresh immutable baseline at `6859d4efe5f4f79c86a0016283b6d4b01053bfc0`: 1015 tracked files and 575 HTML documents.
- Added a complete route compatibility map for all 575 HTML documents. Each mapped Hugo permalink preserves the current public path.
- Added the Hugo architecture contract covering content models, five locales, RTL, taxonomies, video metadata, protected SEO/ad/analytics assets, consent gates, and rollback rules.
- Added a baseline validator that checks Git blob SHA-1 values against the working tree. It is intended to detect accidental edits or deletions before native route migration.
- No existing recipe, video, page, asset, verification, SEO, analytics, or advertising file was modified or deleted in this phase.
- Hugo configuration and production workflow are intentionally unchanged until the baseline and migration contracts are reviewed and validated.


## 2026-11-29 — Phase 3 content inventory and taxonomy audit

### Added
- Rebuilt `migration/content-manifest.json` from the approved Phase 2 route map, limited to the 282 canonical public HTML source files.
- Added `scripts/validate-content-manifest.py` to verify exact path coverage, route metadata, and Git blob hashes against the immutable route baseline.
- Added `scripts/build-hugo-taxonomy-inventory.py` to extract only explicitly supplied recipe categories and cuisines from the 241 normalized records, with locale/recipe provenance.
- Wired both checks into the production Pages and isolated Hugo preview workflows.

### Clarified
- The 575 HTML entries in the repository-wide baseline are not 575 distinct public pages: they include 282 root public HTML files, their 282 committed Hugo static mirror copies, and 11 Hugo layout HTML files.
- The public inventory is 282 HTML files; 281 are Hugo-managed pages because the Google Search Console verification HTML remains a byte-exact static file.
- No public routes, recipes, source content, SEO files, ad integrations, analytics code, or verification assets were changed.


## [2026-11-29] — Phase 3 release and taxonomy review preparation

### Added
- Merged the canonical 282-file public content manifest, exact route/hash validator, and source-faithful taxonomy inventory builder.
- Added a follow-up CI artifact step to retain the generated category/cuisine inventory for 14 days so its terms and source provenance can be reviewed before taxonomy URL decisions.

### Verified
- Production Pages run 46264673055 completed successfully on merge commit `7062c6382eb964a3677bfbaf1d46e4422a8841c5`; both Hugo build and GitHub Pages deploy jobs passed.
- 281/281 public HTML routes passed byte-identical parity; 241/241 normalized recipes and 241 native review pages passed validation with zero recipe warnings.
- Native Hugo review pages remain excluded from the public artifact; existing public routes and taxonomy URL output remain unchanged.

### Pending
- External live-domain HTTP and browser verification, plus review of the generated taxonomy artifact before approving any new taxonomy routes.

## [2026-11-29] — All managed public routes rendered through native Hugo layouts

### Changed
- Moved all 281 Hugo-managed public routes from the full-document compatibility renderer to native Hugo document layouts.
- Added a native recipe document layout for all 241 recipe routes; Recipe JSON-LD is generated from normalized multilingual Hugo recipe data.
- Preserved original body/main markup, head metadata, canonical/hreflang, locale direction, scripts, public URLs, and the static Search Console verification file.
- Updated production and isolated-preview validation to require native-layout coverage and exact body/main-fragment hash preservation.

### Verified
- PR #51 merged as `02cdbdfcccd62ccd681c0b82a8d3cf95ebc6a9cc`.
- Phase 2 baseline, SEO preflight, isolated Hugo preview, and production artifact build passed on the PR head.
- Post-merge production deployment and external browser/domain QA remain pending verification.


## [2026-11-29] — Hugo browser regression and completion-gate alignment

### Added
- Added Playwright browser smoke tests for the Hugo production artifact, covering representative public routes across all five locales, Recipe JSON-LD, responsive navigation, and cookie preference interactions.
- Integrated the browser checks into the GitHub Pages build before artifact upload, so a browser regression blocks deployment.

### Changed
- Replaced the stale maintenance roadmap with current, evidence-based Hugo status and explicit remaining acceptance gates.
- Clarified that Hugo owns all managed document shells while original editorial body fragments remain preserved as source HTML content.
- Updated Hugo implementation metadata to describe the native-layout production architecture.

### Pending
- Playwright checks must pass on the PR and merged main build.
- Live custom-domain HTTP verification, manual visual QA, full multilingual editorial review, and incremental native content decomposition remain open.

## [2026-11-29] — Production verification and taxonomy source audit

### Verified
- Production Pages run 46274123175 completed successfully on merge commit `ac50ee51c04af7ff1687890a10cba63b32f7be39`; build and deploy jobs both succeeded.
- 281/281 managed routes rendered through native Hugo layouts with exact source body/main hashes; 241/241 recipe records validated with zero recipe warnings.
- SEO preflight 46273791495 passed on the production merge commit.

### Added
- Added `docs/TAXONOMY_REVIEW.md` with the source-faithful review of 48 category labels and 25 cuisine labels.
- Kept public taxonomy URLs disabled because the source values are not yet a consistent multilingual taxonomy.


## [2026-11-29] — SEO hreflang regression guard

### Fixed
- Preserve the authored `en` and `x-default` hreflang links on English-only static pages such as video recipes and video search. The SEO build previously removed them when a page did not belong to a localized route family.
- Make browser regression expectations explicit for FR/ES/RU recipe pages that the current content policy marks `noindex,follow` and canonically consolidates to the English source until full translations are approved.

### Verified
- The browser suite now checks locale/direction, production canonical, hreflang policy, image alt/source presence, and Recipe JSON-LD parity on representative routes.

- Preserved each localized duplicate recipe page's source `lang`/direction while keeping it `noindex,follow` and canonically consolidated to English; non-indexable does not mean its locale metadata should be falsified.


## [2026-11-29] — Deployment isolation and live-domain verification

### Fixed
- Isolated Pages workflow concurrency by pull-request number or Git ref. PR validation can no longer cancel an in-progress production deployment on `main`.
- Added a post-deploy live-domain smoke job that checks five locale homepages, representative recipe/index/video routes, robots.txt, sitemap.xml, and critical CSS/JavaScript assets.
- Validate the live sitemap XML and require all five locale homepages to be present.

### Release gate
- The live-domain smoke job runs only after the GitHub Pages deployment job succeeds on `main` or a manual production workflow run; it is skipped for pull-request builds.


## [2026-11-29] — Fix post-deploy live smoke route splitting

### Fixed
- Correct the Bash `printf` newline escape in the post-deploy HTTP smoke job so each route is passed to `curl` as an independent request rather than one concatenated path.
- The previous live-check failure was caused by the malformed route list; it did not establish that the production site itself returned 403 for the intended routes.

### Validation
- Re-run the main Pages deployment and post-deploy live-domain checks after this fix merges.


## [2026-11-29] — Improve live-domain smoke diagnostics

### Fixed
- Send standard browser-like Accept, Accept-Language, and User-Agent headers during live HTTP checks to avoid treating a command-line-client block as a site outage.
- Print response headers and a short response-body excerpt when a live route still fails, so domain/CDN/GitHub Pages responses can be diagnosed precisely.

## [2026-11-30] — Content-aware multilingual SEO indexing

### Changed
- Replaced the blanket noindex rule for every French, Spanish and Russian recipe URL with a shared content-aware locale policy.
- Fully translated Arabic, French, Spanish and Russian recipe pages remain indexable with self-canonicals and hreflang links; missing Recipe JSON-LD is generated from the visible localized ingredients, steps, image and timing metadata.
- Incomplete localized recipe stubs and pages whose main content is substantially identical to the English recipe are noindex,follow and canonicalize to the English recipe.
- Added shared policy tests and applied the same classification in the SEO builder, GEO keyword localizer, Recipe schema enhancer and validator, i18n coverage validator, final Hugo head-metadata validator and live-domain SEO crawler.
- Updated the post-deploy readiness check to use a confirmed English-duplicate French route rather than a fully translated page.

### Validation
- Regression tests cover a fully translated French page, an English duplicate, and an incomplete Arabic stub.
- Full Hugo artifact and live 281-route SEO validation must pass on the new PR before this correction is considered released.


## [2026-11-30] — Translation backlog and indexing matrix

### Added
- Added `docs/TRANSLATION_INDEXING_MATRIX.md` to distinguish current sitemap candidates, English duplicates, missing localized recipe pages, and pages flagged for short content or English residue.
- Added `docs/TRANSLATION_INDEXING_POLICY.md` with page-level requirements for indexing, canonical, hreflang, noindex, and translation completion.
- Recorded the latest measured audit counts and explicitly separated technical CI success from editorial translation approval.

### Validation status
- PR #73's content-aware SEO policy is already merged.
- SEO preflight passed; Pages build/deploy passed; post-deploy live metadata propagation check failed and remains open.
- The 88 localized sitemap recipe URLs are classifier-approved candidates only; they are not all manually certified. The 30 missing pages and all short-body/English-residue flags remain in the translation completion backlog.


## [2026-11-30] — Correct page-level multilingual audit classification

### Fixed
- Corrected the i18n audit to check whether a localized HTML file exists before classifying a route absent from the sitemap as missing.
- Report existing pages outside the sitemap separately from true missing files and correctly quarantined English duplicates.
- Count missing Recipe JSON-LD separately from ingredient/step count mismatches.

### Verified diagnostic
- The corrected PR #79 audit found 4 truly missing locale files (the `marry-me-chickpeas` slug in all four translated locales), 26 existing Arabic pages outside the sitemap, and 78 FR/ES/RU English duplicates correctly quarantined.
- It flagged 62 short bodies, 28 English-residue cases, and 26 missing Arabic Recipe JSON-LD records; short-body and residue groups overlap on 6 locale/recipe pairs. No ingredient/step count mismatches remain when comparing records that actually contain Recipe JSON-LD.


## [2026-11-30] — Correct schema audit and Russian recipe times

### Fixed
- Updated the multilingual content audit to recognize the validated shared Arabic runtime Recipe JSON-LD generator instead of reporting its 26 dynamically marked Arabic routes as missing static schema.
- Corrected Russian cooking-time parsing for the visible label “Готовка”, allowing Recipe JSON-LD to derive the displayed cook and total duration without inventing values.
- Removed a duplicated invocation of the multilingual audit unit tests and added regression coverage for dynamic Arabic schema and Russian time extraction.

### Validation
- The Arabic generator is accepted only when all required Recipe fields are present in the shared JavaScript source.
- The Russian time test uses the page's visible 20-minute preparation and 30-minute cooking values and expects PT50M total time.


## [2026-11-30] — Correct schema audit and Russian recipe times

### Fixed
- Updated the multilingual content audit to recognize the validated shared Arabic runtime Recipe JSON-LD generator instead of reporting dynamically marked Arabic routes as missing static schema.
- Corrected Russian cooking-time parsing for the visible label “Готовка”, allowing Recipe JSON-LD to derive cookTime and totalTime from the displayed values.
- Removed a duplicated audit-test invocation and added regression coverage for dynamic Arabic schema and Russian time extraction.

### Validation
- The Arabic generator is accepted only when all required Recipe fields are present in the shared JavaScript source.
- The Russian time regression test uses the visible 20-minute preparation and 30-minute cooking values and expects PT50M total time.
