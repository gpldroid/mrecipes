## Hugo 0.170.1 upgrade — 2026-11-29

- Prepared on branch `chore/hugo-0.170.1-upgrade`; both production Pages and isolated preview workflows now pin the latest stable Hugo release, 0.170.1.
- Existing 281 managed routes, 241 recipe records, source HTML, public URLs, consent-gated AdSense, analytics scripts, and Search Console verification files are left untouched by this version-only upgrade.
- Taxonomy output remains disabled intentionally: the reviewed source inventory contains mixed-language and semantically inconsistent labels, so publishing taxonomy URLs before normalization would create thin/incorrect archives and risk SEO.
- Merge/deployment is gated on the complete Pages PR workflow, including Hugo build, route/body parity, head metadata parity, Playwright regression, and live checks after merge. This note does not claim those checks have passed yet.

## Unified Hugo production rendering — 2026-11-29

- The root homepage now calls `site/render-document.html`, the same renderer used by the five dedicated page-family layouts.
- Added `scripts/validate-hugo-architecture.py` and made it a required Pages build step after route generation. It checks all six dedicated layout files, the shared header/footer/design partials, Recipe data/JSON-LD wiring, and the complete 281-route layout inventory.
- This closes the separate homepage rendering path while preserving the original editorial body fragments, public URLs, metadata, localized navigation, and recipe content.
- The architecture gate is not a substitute for a successful post-merge Pages deployment or live desktop/mobile visual review.

## Dedicated Hugo page layouts — 2026-11-29

- The migration inventory now assigns a semantic page type and dedicated Hugo layout to each managed route:
  - `native-home` for locale homepages
  - `native-recipe` for recipe details
  - `native-recipe-index` for recipe listing/index pages
  - `native-video` for video routes
  - `native-static` for informational/static pages
  - `native-document` as the general fallback
- Added one shared document renderer partial. The dedicated layouts delegate document head, localized Hugo header/footer, design assets, body, and optional Recipe JSON-LD to this shared renderer.
- The root homepage retains its source-faithful editorial body while being explicitly marked as a Hugo home page and using the same Hugo header/footer partials.
- Each rendered body now carries a `data-page-type` attribute for type-specific presentation and QA.
- The route-parity validator now treats every `native-*` layout as a Hugo-rendered page and continues to compare original main/body hashes after restoring only the marked shared-shell placeholders.
- The design validator checks that every one of the 281 managed routes has the expected page-type marker and one shared header/footer/design stylesheet.
- Production browser acceptance remains pending until the updated 281-route build, 16-route Playwright regression, and post-deploy live checks pass.

## Visual regression acceptance — 2026-11-29

- Extended the Playwright browser regression to verify the shared Hugo stylesheet is loaded exactly once on all 16 representative routes.
- Added computed-style checks for the active culinary design tokens, real local homepage hero photograph, three-column desktop recipe grid, and dark-green footer.
- Added mobile viewport assertions for the visible bottom navigation and one-column recipe-card grid at 390px.
- Existing checks still cover the five locales, RTL direction, metadata/canonical/hreflang, Recipe JSON-LD parity, responsive navigation interactions, and cookie-consent preferences.
- These assertions are build-artifact checks; production visual acceptance still requires the post-merge custom-domain deployment smoke and manual image/content review.

## Hugo-native shared site shell — 2026-11-29

- Added reusable localized Hugo partials for the shared header and footer: `site/header.html` and `site/footer.html`.
- The homepage, native document layout, and native recipe layout now replace the legacy empty header/footer placeholders with server-rendered Hugo markup.
- Header output includes localized primary navigation, recipe mega-menu, language selector, search form, and mobile tab navigation for EN/AR/FR/ES/RU.
- Footer output includes localized recipe-category links, information links, privacy-preference entry point, and copyright/author attribution.
- Updated the existing header/footer JavaScript to enhance the Hugo-rendered markup rather than replacing it. The consent-management runtime remains active and unchanged in behavior.
- This removes runtime-generated shared header/footer markup from managed production pages; JavaScript remains responsible for interactions only.
- The existing content-hash, SEO metadata, and route validation gates remain required. A new shell audit checks for exactly one Hugo header and footer on every managed route.
- Production browser verification is pending; the change is not accepted until the full 281-route shell audit and five-locale browser regression pass.

# MRecipes — Hugo implementation status

## Visual redesign implementation — 2026-11-29

- Added a single Hugo design-asset partial at `hugo-site/layouts/partials/site/design-assets.html`.
- The homepage, native document layout, and native recipe layout now include the shared `/assets/css/hugo-redesign.css` stylesheet.
- The design layer covers the five-locale site consistently: homepage hero and feed, recipe cards, latest rail, sidebar, reading surfaces, recipe details, video/category cards, footer, mobile navigation, RTL, dark theme states, keyboard focus, and reduced motion.
- The stylesheet is stored in the root asset source and is synchronized into Hugo's static output by the existing production workflow.
- CI now checks that the design stylesheet is present exactly once on all 281 managed routes and that the responsive, RTL, dark-mode, and accessibility rules are present.
- This visual pass preserves original body/main hashes and all SEO head metadata. It does not convert all legacy body fragments into Markdown or replace existing consent/search/video application behavior.
- Production visual acceptance is still pending until the new CI build succeeds and browser QA is performed against the deployed site at desktop/mobile sizes across EN/AR/FR/ES/RU.

## Architecture boundary and remaining work

- Hugo remains the sole production generator. No Astro or second generator is introduced.
- The new visual system is a shared Hugo-managed design layer, not a claim that every editorial body fragment has already been converted to native Hugo content.
- Remaining structural work: move the repeated page-shell/header/footer markup into reusable Hugo partials while preserving existing localized interactions; replace remaining client-generated shared chrome only after parity tests; then perform visual and interaction review on the production artifact.
- Remaining editorial work: validate image-to-recipe matching, translated copy completeness, and content structure without rewriting source-faithful recipe instructions or losing existing page sections.
- Taxonomies remain disabled until a multilingual URL, canonical, hreflang, and sitemap plan is established.

# MRecipes — Hugo implementation status

## Current authoritative status — 2026-11-29 (post production deployment)

## Current authoritative status — 2026-11-29 (live SEO mismatch under diagnosis)

- PR #62 merged as `8d69ac82ced89d50d606ac88e52bfc8801d0bf40`.
- Production run [46282096044](https://github.com/gpldroid/mrecipes/actions/runs/46282096044) passed Hugo build and deployment, but the new live SEO audit failed with 235 metadata issues across 281 routes. The same run's route HTTP checks had already confirmed 281/281 HTTP 200 responses.
- Failures included missing robots directives, localized duplicate recipe pages not marked noindex, missing titles, and meta descriptions outside the 50–160 character policy. The audit is not accepted as passed.
- PR #63's initial build exposed a validator-path mistake: the Hugo migration intentionally consumes the temporary `hugo-site/static` snapshot, so it is not available for post-build comparison.
- Corrected the parity checker to compare against the preserved, SEO-prepared root HTML source instead. This correction does not modify or delete source content.

- The next change adds final Hugo head-metadata parity validation and deployment-specific cache-busting for live requests to distinguish output regressions from stale CDN responses.
- Hugo 0.152.2 remains the only production generator and the project retains one unified architecture.

## Current authoritative status — 2026-11-29 (281 live routes verified)

- PR #61 merged as `c04da31aea54bbe2d40c15ec732c468370a71647`.
- Production Pages run [46281522824](https://github.com/gpldroid/mrecipes/actions/runs/46281522824) passed the Hugo build, deployment, representative smoke, and expanded live route crawl.
- The live sitemap returned HTTP 200 for 135/135 URLs; the canonical content manifest returned HTTP 200 HTML for 281/281 Hugo-managed public routes. The Google verification HTML remains static and excluded.
- The next QA increment adds a live SEO metadata audit across those routes: title, description, robots, canonical target, and hreflang target/uniqueness. It is pending its post-deploy result.
- Hugo 0.152.2 remains the sole production generator; no second framework or parallel production architecture is being introduced.

## Current authoritative status — 2026-11-29 (sitemap crawl passed; full route crawl next)

- PR #60 merged as `47826650ef8496d7d33a000787acf84861af01a7`.
- Production workflow [46281038838](https://github.com/gpldroid/mrecipes/actions/runs/46281038838) succeeded: Hugo build, GitHub Pages deploy, representative live smoke, and full sitemap crawl all passed.
- The live sitemap contained 135 URLs; the post-deploy crawler confirmed 135/135 returned HTTP 200 HTML on the canonical host.
- The next QA increment extends the same checker to all 281 Hugo-managed routes from `migration/content-manifest.json`, including noindex/unlisted routes. The Google verification HTML remains static and excluded.
- The 281-route live crawl is pending its next successful production deployment; do not mark it complete before the workflow reports 281/281.
- Hugo 0.152.2 remains the sole production generator and the site retains one unified architecture.

## Current authoritative status — 2026-11-29 (full sitemap crawl added)

- PR #59 merged as `001b460278706b3b9e437c0c0c8401cba793ca2f`; its documentation records the successful Hugo production deployment and representative live smoke.
- The next QA improvement is implemented on branch `qa/full-live-sitemap-crawl`: a standard-library crawler validates every URL in the deployed sitemap with bounded concurrency, retries, same-host HTTPS enforcement, HTTP 200, and HTML content type.
- The crawler has a self-test wired into the Hugo build and will run after production deploy; PR validation does not call the live domain.
- The sitemap crawl scope is the currently published sitemap (135 URLs at the last verified deployment), not all 281 Hugo-managed routes. Noindex/unlisted routes require a separate route-manifest check and must not be mislabeled as sitemap failures.
- Hugo 0.152.2 remains the sole production generator and the site retains one unified architecture. No alternate framework or parallel production implementation is being introduced.

- PR #53 merged as `8304eb08639ed7b7798d7b689dcdee2dcb479a26`.
- PR #56 merged as `534636ef2de8ee870fe4ddfece92297498e0f2fd`; PR #58 merged as `a679a64a1eabf9910a3fee66df2d18a222625695`.
- Main production Pages run [46279026089](https://github.com/gpldroid/mrecipes/actions/runs/46279026089) completed successfully: Hugo build, GitHub Pages deployment, and post-deploy live-domain smoke all succeeded.
- Live smoke returned HTTP 200 for 14 representative routes/assets across all five locale homepages, recipe indexes, video routes, a French recipe, robots/sitemap, CSS, and JavaScript. The live sitemap parsed and contained 135 URLs including all five locale homepages.
- Pages PR validation run [46276230604](https://github.com/gpldroid/mrecipes/actions/runs/46276230604) passed all build steps, including Hugo artifact generation, 281-route/241-recipe validation, responsive images, Playwright browser regression, and artifact upload. Its deploy job was skipped for the PR event; verify the post-merge `main` deployment separately.
- Hugo preview [46276230610](https://github.com/gpldroid/mrecipes/actions/runs/46276230610), SEO preflight [46276230642](https://github.com/gpldroid/mrecipes/actions/runs/46276230642), and Phase 2 baseline [46276230662](https://github.com/gpldroid/mrecipes/actions/runs/46276230662) passed.
- Browser regression now covers 16 representative routes across EN/AR/FR/ES/RU, locale direction, headings, SEO title/description, canonical/hreflang policy, image source/alt attributes, Recipe JSON-LD parity, responsive navigation, and consent preferences.
- The test policy explicitly preserves `noindex` plus English canonical consolidation for untranslated FR/ES/RU recipe duplicates, and authored `en`/`x-default` alternates on English-only video pages.
- The earlier HTTP 403 from a command-line request profile was not reproduced after the smoke test added browser-like User-Agent/Accept/Accept-Language headers. The successful run confirms the sampled live routes, not every route.

- Production build engine: Hugo 0.152.2 on GitHub Pages.
- PR #51 merged the native document rollout as `02cdbdfcccd62ccd681c0b82a8d3cf95ebc6a9cc`; all 281 Hugo-managed public routes use `native-document` or `native-recipe` layouts.
- PR #52 merged the documentation/CI alignment as `ac50ee51c04af7ff1687890a10cba63b32f7be39`.
- The successful main deployment for PR #51 is [run 46273791481](https://github.com/gpldroid/mrecipes/actions/runs/46273791481). The post-PR-52 main deployment is [run 46274123175](https://github.com/gpldroid/mrecipes/actions/runs/46274123175) and must be confirmed separately.
- 241 normalized recipe records and generated Recipe JSON-LD are validated. The Google Search Console verification HTML remains a static file; the other 281 public HTML routes are Hugo-managed.
- Original editorial body fragments remain preserved as HTML content and checked with source hashes. The Hugo document shell and normalized recipe JSON-LD are generated by Hugo. The CI-only recipe preview now composes ingredient, instruction, nutrition, and attribution sections from reusable partials; public editorial body decomposition remains gated on exact parity.
- The source HTML tree is synchronized into the Hugo project during CI; Hugo is the production builder, while the root source files remain the upstream content source for now.
- Taxonomy output remains disabled. The reviewed inventory contains 48 category labels (229 memberships) and 25 cuisine labels (137 memberships) across 241 recipe records; 21 categories and 9 cuisines are single-recipe labels. Mixed-language labels and non-cuisine descriptors require normalization. See `docs/TAXONOMY_REVIEW.md`; no taxonomy URL, canonical, or sitemap policy has been activated.
- PR #53 has merged; Playwright browser smoke tests are now required before Pages artifact upload and passed in PR validation run 46276230604.
- Remaining acceptance gates: full live crawl of all 281 managed routes; recipe and information-page checks across locales; canonical/hreflang and GitHub Pages project-URL verification; manual visual/accessibility QA at mobile/desktop sizes; broader interaction coverage; complete localized editorial review; and further lossless public-content decomposition.

The dated sections below are retained as historical implementation records. Where they conflict with this current status, this section and `docs/MAINTENANCE_ROADMAP.md` are authoritative.

---

# Hugo implementation status

**Production branch:** `main`  
**Implementation branch:** merged via PR #40

## Owner decision

The owner approved skipping discovery of the missing Astro source. The existing MRecipes website is the accepted content and route baseline. No files from the unrelated FastSEO Astro project are used.

## Completed Hugo stages

### Stage 1 — isolated compatibility build

- Added an independent Hugo project and preserved the five-language site snapshot, routes, assets, and SEO files.
- The Hugo preview builds separately and never deploys to production.

### Stage 2 — Hugo-managed page inventory

- Converted **281 HTML pages** into Hugo-managed content with title, description, language, and exact URL metadata.
- The Google Search Console verification HTML remains unchanged static content.
- A raw-document layout emits each original HTML document without escaping or rewriting it.
- CI compares every generated HTML page against its source SHA-256.

### Stage 3 — structured recipe extraction

- Extracted Schema.org Recipe objects, including nested `@graph` objects.
- Captured page-level canonical and Open Graph image metadata.
- Kept the original HTML, JSON-LD, hreflang, scripts, and styling unchanged.

### Stage 4 — complete recipe data recovery from existing sources

- Audited all 48 Arabic article routes and the existing `assets/js/ar-recipes.js` renderer.
- Parsed its 38 localized recipe records without executing the JavaScript.
- Filled only missing Arabic JSON-LD fields from the renderer data.
- Normalized translated JSON-LD property names and recovered missing ingredient/instruction lists from visible page sections in their own locale.
- Excluded recipe listing and template pages from the recipe inventory.
- Final extraction: **241/241 recipe routes**, each with a name, ingredients, and instructions; **zero recipe-data warnings**.

### Stage 5 — normalized multilingual Hugo data model

- Generates one JSON data record per recipe at `generated-data/recipes/<locale>/<slug>.json`.
- Adds a stable `recipe_key` to each Hugo content page.
- Configures Hugo to load the generated data directory and adds a shared data resolver partial.
- The raw-document layout resolves and validates each record before emitting the original HTML.
- Every record stores locale, slug, original route, canonical URL, normalized Schema.org fields, and extraction provenance.
- Ingredients are normalized as string arrays; instructions as ordered `HowToStep` objects.
- Missing preparation/cooking times remain absent rather than fabricated.
- Generated JSON data is reproducibly derived from the preserved source snapshot during CI; the source HTML snapshot is not rewritten.

### Stage 6 — isolate production SEO and site validation from Hugo source files

- Updated the production SEO build, description-fix, author-attribution, and static audit scripts to exclude the parallel `hugo-site/` source tree.
- Excluded the Google verification HTML from sitemap generation and SEO metadata scans while keeping the verification file intact.
- Updated the Pages workflow's structural validator to apply the same exclusions. Hugo layout and source snapshot HTML are no longer treated as production pages or expected sitemap URLs.

### Stage 7 — native recipe components and review surface

- Added shared Hugo partials for recipe data lookup, image URL selection, cards, detail sections, and Recipe JSON-LD.
- Added a native Hugo preview index and one detail preview per normalized recipe, grouped across all five languages.
- Preview URLs are isolated under `/__hugo-native/`, use `noindex,nofollow`, and link back to the corresponding original route.
- These native layouts are a review surface only; original production recipe routes continue to use the byte-preserving compatibility layout until visual and behavior parity is approved.

### Stage 8 — Hugo production build integration

- Added a deterministic public-file sync step that refreshes `hugo-site/static/` from the files prepared by the existing Pages workflow.
- The production Pages artifact is built by Hugo only after SEO, verification, attribution, responsive-image generation, and existing validation steps.
- The public route inventory, custom domain, metadata, and front-end runtime are preserved by the compatibility layer.
- The original committed snapshot is retained in Git; CI refreshes its working copy without committing the refreshed snapshot.

## Production release and latest successful validation

- PR #40 was merged into `main` as `7492cda761f11e72156e2691c0628bf4e27621de` on 2026-11-29.
- [GitHub Pages production run 46206585230](https://github.com/gpldroid/mrecipes/actions/runs/46206585230) completed successfully. The build used Hugo, passed the full production route/data/preview checks, uploaded the Hugo artifact, and the deploy job reported success. GitHub Pages reported the environment URL `https://gpldroid.github.io/mrecipes/`; the repository retains `CNAME` for `mrecipes.online`.
- The workflow persisted its generated sitemap to `main`. The repository main head was subsequently advanced by deployment-generated commits; the audit on 2026-11-29 identified `a5560563e7f580e0f564f2bcbca99c4e135bc678` as the pre-documentation-update head.

## Latest successful validation

- [Hugo preview – PR run 46206499644](https://github.com/gpldroid/mrecipes/actions/runs/46206499644) and [push run 46206495763](https://github.com/gpldroid/mrecipes/actions/runs/46206495763): Hugo build and recipe data checks passed on the final PR head.
- [SEO preflight – PR run 46206499610](https://github.com/gpldroid/mrecipes/actions/runs/46206499610) and [main run 46206585194](https://github.com/gpldroid/mrecipes/actions/runs/46206585194): SEO checks passed.
- [Pages PR build 46206499651](https://github.com/gpldroid/mrecipes/actions/runs/46206499651): Hugo production artifact and all validation steps passed; deployment was correctly skipped for the PR event.
- Production run 46206585230: all build and deploy jobs passed.
- The Hugo test generated and validated **241/241** recipe JSON records and reported **zero recipe-data warnings**.

## Owner-approved Astro scope decision

The owner approved skipping Astro source discovery and continuing with Hugo. The reviewed repository and branch inventory contained no Astro source/configuration, so the project does not fabricate an Astro implementation or expose a misleading Astro/Hugo switcher. The dual-engine switcher remains deferred unless a genuine Astro source is later supplied.

## Current scope boundary

The Hugo content inventory and multilingual recipe data layer are complete for the current source snapshot. Production is now built and deployed by Hugo. Existing public page bodies still use preserved original HTML through the compatibility layout; native reusable recipe layouts have not replaced original routes. Public paths and domain remain unchanged.

## Remaining work

1. Complete a visual review of the native recipe preview across all five locales and common mobile/desktop breakpoints.
2. Test browser interactions (navigation, search, consent, recipe enhancements, video pages) on the Hugo-generated production artifact.
3. Continue converting original recipe routes to native Hugo layouts only after visual, accessibility, metadata, structured-data, and behavior parity checks pass.
4. Revisit an Astro/Hugo switcher only if a real Astro source implementation becomes available.

## Production and rollback

The Hugo production build retained `CNAME` and passed 281/281 byte-identical HTML route checks before deployment. GitHub Pages reported a successful deployment in run 46206585230 and supplied `https://gpldroid.github.io/mrecipes/` as the environment URL. A direct external HTTP check of the custom domain could not be completed from this environment, so confirm `https://mrecipes.online/` in a normal browser. Rollback is a revert of the deployment integration commit or a redeploy of the previous `main` revision; do not manually change DNS or Pages settings.


## Maintenance audit update — 2026-11-29 00:43 UTC

- Re-audited the current `main` tree at `a5560563e7f580e0f564f2bcbca99c4e135bc678`, the production Pages workflow, the Hugo preview workflow, the Astro discovery/plan documents, and recent Actions runs.
- Confirmed PR #40 is merged and production run [46206585230](https://github.com/gpldroid/mrecipes/actions/runs/46206585230) completed successfully on merge commit `7492cda761f11e72156e2691c0628bf4e27621de`.
- Confirmed the responsive-image workflow [46206585195](https://github.com/gpldroid/mrecipes/actions/runs/46206585195) generated derivatives successfully but failed at its final Git push. This is an automation race/non-fast-forward issue, not an image-generation failure. A workflow hardening change is included with this documentation update.
- Confirmed the repository still has no `astro.config.*`, `.astro` source, or `package.json`; no Astro implementation or switcher should be claimed.
- The earlier statement that an external HTTP check could not be completed remains in force. CI deployment success does not by itself prove that every custom-domain URL responds correctly.
- The README, Hugo README, architecture guide, migration plan, changelog, and maintenance roadmap are being aligned to the deployed Hugo state and remaining work.


## Native preview navigation fix — 2026-11-29

- Identified that the native Hugo recipe index reused the shared card partial, whose links intentionally target original public recipe URLs. This caused preview-index clicks to leave the native Hugo implementation.
- Added an optional `preview_url` to the shared recipe-card partial. Native preview list and section templates now pass the locale/slug-specific Hugo preview URL; ordinary public cards continue using their existing URL.
- Added `scripts/validate-hugo-preview-links.py` to verify that both card links resolve to the corresponding generated native preview page for every recipe.
- Wired the validation into both `.github/workflows/pages.yml` and `.github/workflows/hugo-preview.yml`. The production workflow continues to build and deploy the Hugo artifact to GitHub Pages; pull requests run the same build checks without deploying.


## Production artifact hardening — 2026-11-29

- Confirmed the latest deployment for commit `a5453b4fe0451d2d347c0f329a8f17edaf0b8bf9` completed successfully on GitHub Pages (build and deploy jobs both succeeded).
- The native Hugo review surface remains generated and validated in CI, but it is no longer published to the custom domain. The Pages workflow removes `public/__hugo-native/` after native-preview validation and asserts that the directory is absent before artifact upload.
- Removed the header shortcut that linked visitors to the review-only path. The language selector and its existing desktop/mobile placement remain intact.
- Original public URLs, `CNAME`, and the Hugo production build/deploy sequence remain unchanged.


## Phase 3 — canonical public content inventory and taxonomy source audit

- Corrected the meaning of the earlier repository-wide count: 575 tracked HTML paths comprise 282 root public HTML files, 282 tracked copies in `hugo-site/static/`, and 11 Hugo layout HTML files. The 575 count is a repository file count, not a unique public route count.
- Established the canonical public manifest at `migration/content-manifest.json`: 282 public HTML files across five locales. Of these, 281 are Hugo-managed; the Search Console verification HTML remains static.
- The public content inventory includes 241 recipe detail routes, 5 homepage routes, 25 information/legal pages, 6 recipe indexes, 2 video pages, one not-found page, one recipe template, and the verification HTML.
- Added a manifest validator that checks every route against the approved Phase 2 route map and current Git blob SHA. It rejects missing/extra routes and any changed source blob.
- Added a taxonomy inventory builder that reads normalized recipe JSON and records only explicit category/cuisine values with recipe/locale provenance. It does not infer tags or cuisines.
- Wired both scripts into the production Pages build and isolated Hugo preview validation. Taxonomy URL generation remains disabled pending review of source terms and SEO route design.


## Phase 3 production deployment — 2026-11-29

- PR #48 merged into `main` as `7062c6382eb964a3677bfbaf1d46e4422a8841c5`.
- Production workflow [46264673055](https://github.com/gpldroid/mrecipes/actions/runs/46264673055) completed successfully; both build and deploy jobs passed.
- Build validation confirmed 281/281 public HTML routes byte-identical to the prepared source, 241/241 normalized recipes, 241 native review pages validated, and zero recipe warnings. Native review pages were excluded from the public Pages artifact.
- The Hugo taxonomy inventory is generated from explicit `recipeCategory` and `recipeCuisine` fields only. Taxonomy URL output remains disabled; no category/cuisine route was introduced.
- Direct live HTTP verification of the custom domain and representative pages/assets remains outstanding because the available web inspection path could not access the domain.
- Next, preserve the generated taxonomy JSON as a short-lived CI artifact so the category/cuisine terms and their locale/recipe provenance can be reviewed before any SEO route decision.

## Native Hugo production document rollout — 2026-11-29

- PR #51 merged into `main` as `02cdbdfcccd62ccd681c0b82a8d3cf95ebc6a9cc`.
- All 281 Hugo-managed public routes now render through `native-document` or `native-recipe` layouts; the Google Search Console verification HTML remains unchanged static content.
- All 241 recipe pages generate Recipe JSON-LD from normalized multilingual Hugo data records. Original canonical, hreflang, head metadata, locale direction, body markup, and page scripts are retained.
- The PR checks passed: Phase 2 baseline, SEO preflight, isolated Hugo preview, and production artifact build. The PR Pages event correctly skipped deployment; the post-merge production deployment is tracked separately.
- Original editorial body fragments remain HTML source content in generated Hugo pages. This is an intentional fidelity-preserving content representation, not a conversion of every paragraph/list into Markdown.
- Remaining release gates: verify the post-merge Pages deployment, perform browser-based visual and interaction QA, verify the custom domain and representative locale/assets externally, and continue structured native partials for page-specific content where they can be introduced without loss of source detail.


## Current implementation handoff — 2026-11-30

- PR #71 (Modern Colorful red redesign and SVG brand identity) is merged into `main` as `40aef784669c96edcb5dbabb7c85427d45aba2ca`.
- The approved visual system is Modern Colorful with coral-red accents, Light/Dark modes, responsive shared Hugo presentation, and original SVG logo/favicon assets. The theme preference is persisted under `mrecipes-theme`.
- The PR's Hugo build, SEO preflight, and browser regression checks passed before merge. This statement is limited to the checks recorded for PR #71; it does not close the previously documented live SEO metadata mismatch.
- Current inventory counts must remain distinct: 135 sitemap URLs versus 281 Hugo-managed public routes. Recorded production crawls passed 135/135 sitemap HTTP checks and 281/281 managed-route HTTP checks.
- The latest recorded live metadata audit still reported 235 issues across 281 routes. Keep SEO acceptance open until final Hugo artifact metadata is compared with the SEO-prepared source and cache-busted live checks confirm the result.
- Root HTML/assets remain upstream content sources synchronized into Hugo during the canonical Pages workflow. The body-preservation strategy is intentional; do not describe all editorial bodies as fully decomposed into native Hugo content.
- Continue with Hugo 0.170.1 as the only production generator. See `SEO_BUILD_HANDOFF.md` and `docs/MAINTENANCE_ROADMAP.md` for build and release steps.

## Homepage/video partials and localized SEO validation — 2026-12-06

- PR #110 merged into `main` as `f5e6cea6b2791d59866f6e936576150fbcb3c5dc`. The localized SEO metadata validator now treats both `stub` and `duplicate` pages as excluded from indexing and has a regression self-test for stub pages.
- PR #109 merged into `main` as `7ff6f3185f78212c61aa8438e8ce7d9f89171c6c`. The five locale homepages and both video pages now use native Hugo partials for their page-specific sections.
- The migration keeps the English homepage source in Hugo's root home content file, isolates only its newsletter section, and preserves the recipe-grid marker when localized editorial sections are replaced.
- The preview validator checks recipe-index byte parity where source fragments remain unchanged, and semantic contracts for generated home grids and native video pages. Video recipe pages must expose their cards, load-more control, JavaScript and ItemList JSON-LD; video search pages must expose the form, results, load-more control and search script.
- Post-merge production workflow [47658181582](https://github.com/gpldroid/mrecipes/actions/runs/47658181582) completed successfully, including build and GitHub Pages deployment. The workflow validated the 281 managed routes and 241 normalized recipe records.
- Three external PR checks named `Redirect rules`, `Header rules` and `Pages changed` were red but did not block the merge. Keep their provider/configuration as a follow-up item; do not treat them as GitHub Pages deployment failures.
- Full multilingual content remediation remains in progress on `i18n/full-content-translation-audit`. The current branch restores four complete blueberry-muffins translations and one full Arabic cauliflower-cheese-bake translation. The four marry-me-chickpeas locale files and the remaining short/duplicate/residue pages are not yet complete or merged.
- Do not describe the entire editorial site as decomposed into native partials. This release covers homepage and video page-specific surfaces only; recipe-detail, taxonomy and broader editorial decomposition remain separate tasks.
