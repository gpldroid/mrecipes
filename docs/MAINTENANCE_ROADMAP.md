# MRecipes — Hugo completion roadmap

**Audit date:** 2026-11-29  
**Production engine (upgrade PR):** Hugo 0.170.1; production remains on the last merged version until this upgrade passes CI and is merged.  
**Production branch:** `main`  
**Production domain:** https://mrecipes.online/

This document is the current authoritative work queue. Older migration notes and changelog entries are historical evidence; they must not override the current status below.

## Live sitemap crawl — implementation

- Add a bounded, read-only crawler that fetches every URL in the deployed XML sitemap after the Pages deployment succeeds.
- Validate sitemap host/scheme, uniqueness, five locale homepages, HTTP 200, same-host final redirect, and HTML content type; use bounded concurrency and retries to avoid stressing the origin.
- Keep the existing representative smoke checks as fast diagnostics. The sitemap crawl is an additional check of all indexable URLs, not a claim that all 281 managed routes are in the sitemap.
- Run the crawler's parser/self-test during PR build validation. The post-deploy crawl runs only after a successful production deployment.
- Continue using Hugo 0.152.2 as the single production generator and maintain one shared architecture. No alternate framework, parallel generator, or duplicate production tree is in scope.

## Full live route-manifest verification

- The sitemap crawler was merged and production run [46281038838](https://github.com/gpldroid/mrecipes/actions/runs/46281038838) passed: 135/135 sitemap URLs returned HTTP 200 HTML.
- Extend the same post-deploy checker to the canonical content manifest and validate all 281 Hugo-managed public routes, including noindex/unlisted pages not present in the sitemap.
- Exclude only the Google Search Console verification HTML from the managed-route crawl; it remains a static verification file and is not modified.
- Treat the expanded crawl as pending until a production deployment reports 281/281. Keep the sitemap result and route-manifest result distinct.
- Hugo remains the single production generator and the existing unified architecture remains unchanged.

## Live SEO metadata verification

- Production run [46281522824](https://github.com/gpldroid/mrecipes/actions/runs/46281522824) passed the full route crawl: 281/281 Hugo-managed public routes returned HTTP 200 HTML. The sitemap subset passed 135/135.
- Add a live HTML audit for all 281 routes: one non-empty title, one 50–160 character description, one canonical URL resolving to a managed route on the canonical host, and valid unique hreflang references resolving to managed routes.
- Enforce the established robots/canonical policy for localized FR/ES/RU recipe duplicates; do not change the policy as part of the audit.
- Treat the live SEO audit as pending until the next production run reports all 281 routes clean. The Google verification file remains outside the managed-route set.
- Continue with Hugo as the single production generator and one unified site architecture.

## Live SEO mismatch — diagnose before acceptance

- The first head-parity validator attempt failed because it tried to read `hugo-site/static` after the migration script had intentionally consumed that temporary snapshot. This was a validator-path defect, not a content loss.
- Correct the source comparison to use the preserved root HTML files, which remain available after migration. Keep the final output parity gate enabled.

- Production run [46282096044](https://github.com/gpldroid/mrecipes/actions/runs/46282096044) built and deployed successfully, but the live metadata audit failed with 235 issues across 281 routes.
- Reported classes: missing robots metadata, FR/ES/RU duplicate recipe pages not marked noindex, missing titles, and descriptions outside the expected length. All routes still passed HTTP 200; do not conflate HTTP availability with SEO correctness.
- The audit may be observing stale CDN responses or an artifact/head mismatch. Add a build-time comparison of prepared source head metadata against final Hugo output, then re-run live checks with a deployment-specific cache-busting query and no-store headers.
- Keep live SEO acceptance open until both artifact parity and cache-busted live checks pass. Do not weaken robots/canonical policy to make the audit green.
- Hugo 0.152.2 remains the sole production generator and the architecture remains unified.

## Verified architecture and production state

- PR #48 merged the source-faithful Hugo inventory and production workflow.
- PR #50 merged the taxonomy inventory artifact; it is retained as a 14-day CI artifact and is not published to visitors.
- PR #51 merged as `02cdbdfcccd62ccd681c0b82a8d3cf95ebc6a9cc`: all 281 Hugo-managed public HTML routes now render through `native-document` or `native-recipe` layouts.
- PR #52 merged as `ac50ee51c04af7ff1687890a10cba63b32f7be39`: implementation documentation and CI success messaging were synchronized with the native-layout rollout.
- PR #56 merged as `534636ef2de8ee870fe4ddfece92297498e0f2fd`; PR #58 merged as `a679a64a1eabf9910a3fee66df2d18a222625695` to document release gates and harden live-domain diagnostics.
- Main Pages deployment [run 46279026089](https://github.com/gpldroid/mrecipes/actions/runs/46279026089) completed successfully: Hugo build, Pages deployment, and post-deploy live-domain smoke all passed.
- The Google Search Console verification HTML remains a static file outside the 281 Hugo-managed routes.
- The build validates 241 normalized recipe records and generated Recipe JSON-LD, with no recipe-data warnings on the recorded successful runs.
- Five locale editions are represented: English, Arabic, French, Spanish, and Russian. Arabic pages preserve RTL direction.
- Existing public paths, canonical URLs, hreflang, CNAME, sitemap policy, ads/analytics integrations, verification files, CSS, JavaScript, and editorial body fragments are preserved by the current release design.
- The Hugo layouts own the document shell. The original editorial body is retained as HTML content inside generated Hugo pages and is checked with per-route body/main hashes. This is a deliberate fidelity-preserving step; it is not yet a full editorial conversion of every body section into Markdown or reusable Hugo partials.
- The original root HTML files remain the upstream content source synchronized into the Hugo project during CI. The build/deploy engine is Hugo, but a future content-authoring migration would move the source of truth into reviewed Hugo content/data files.

## Confirmed successful checks

- PR #53 merged as `8304eb08639ed7b7798d7b689dcdee2dcb479a26` after required checks passed.
- Pages workflow run [46276230604](https://github.com/gpldroid/mrecipes/actions/runs/46276230604) passed all build steps, including Hugo production-artifact validation, responsive image generation, Playwright browser regression, and artifact upload. The deploy job was skipped because the run was a pull-request event; a post-merge `main` deployment still needs separate confirmation.
- Hugo preview [46276230610](https://github.com/gpldroid/mrecipes/actions/runs/46276230610), SEO preflight [46276230642](https://github.com/gpldroid/mrecipes/actions/runs/46276230642), and immutable baseline [46276230662](https://github.com/gpldroid/mrecipes/actions/runs/46276230662) all passed.

- PR #51 checks passed: immutable baseline, SEO preflight, isolated Hugo preview, and production artifact build.
- The post-merge production run for PR #51, [46273791481](https://github.com/gpldroid/mrecipes/actions/runs/46273791481), completed successfully with Hugo build and GitHub Pages deployment.
- PR #52 checks passed on head `a0eff8f2d6f4fe68f6aca6dd1b662b2a3a8e14e6`: baseline, SEO preflight, isolated Hugo preview, and Pages build.
- The production workflow triggered by PR #52 merge is [46274123175](https://github.com/gpldroid/mrecipes/actions/runs/46274123175); build and deploy both succeeded. PR #53 is merged, but its post-merge `main` Pages deployment remains to be confirmed.
- Taxonomy inventory artifact from the successful main build is available in [run 46273791481](https://github.com/gpldroid/mrecipes/actions/runs/46273791481). Its source inventory reports 48 category labels and 25 cuisine labels across normalized recipe records. These are raw source terms, not approved public URL groups.

## Remaining acceptance gates

### 1. Production deployment and live HTTP verification

- [x] Confirm the post-merge `main` Pages build and deploy jobs succeed: run [46279026089](https://github.com/gpldroid/mrecipes/actions/runs/46279026089) passed both jobs.
- [x] Verify representative live routes: five locale homepages, recipe indexes, video pages, and one French recipe returned HTTP 200 in the post-deploy smoke.
- [x] Verify `/robots.txt`, `/sitemap.xml`, main CSS, and header JavaScript return HTTP 200; sitemap XML parsed with 135 URLs and all five locale homepages present.
- [ ] Verify a representative recipe page in each locale, information/legal pages, representative images, and canonical/hreflang behavior on the live domain.
- [ ] Run a broader live crawl of all 281 Hugo-managed routes and verify the GitHub Pages project URL behavior independently.

**Known limitation:** the post-deploy smoke confirms the sampled production routes and assets, not every URL or all visual behavior. The earlier 403 was not reproduced after adding browser-like request headers; do not classify it as a site outage.

### 2. Browser and interaction regression

- [x] Run the Playwright browser regression against the Hugo-built artifact for 16 representative routes across all five locales, recipe pages, indexes, information pages, and video pages.
- [x] Verify responsive navigation and cookie consent/preferences in the browser regression. Language selector, search, recipe filters/pagination, print/share, and full video interactions still need broader manual/automated coverage.
- [ ] Verify consent gating for analytics and advertising, and static fallback behavior when optional Supabase or YouTube configuration is unavailable.
- [ ] Check keyboard navigation, visible focus, accessible names, and critical browser-console errors.

The Playwright test and Pages-workflow integration were merged in PR #53. PR validation and the post-merge production deployment both passed; the live smoke is representative and does not replace manual visual or accessibility review.

### 3. Visual parity

- [ ] Compare homepage, recipe detail, recipe index, legal/information, and video layouts at desktop and mobile breakpoints.
- [ ] Check Arabic RTL, image crops and alt text, typography, cards, navigation/footer, responsive overflow, and cookie dialog layout.
- [ ] Capture and review screenshots for representative routes. Automated HTTP/DOM smoke tests do not replace visual inspection.

### 4. Multilingual editorial completeness

- [ ] Re-run `scripts/audit-i18n-content.py` and inspect the latest diagnostic report.
- [ ] Review every localized recipe body and its Recipe JSON-LD against the English source; verify ingredient quantities, instructions, storage/serving guidance, and safety details.
- [ ] Review localized homepages, recipe indexes, and all information/legal pages for completeness and meaning.
- [ ] Keep missing or unverified translations explicitly flagged; do not equate route existence or a successful Hugo build with translation completeness.

See `docs/i18n-full-content-audit.md` for the existing audit findings and editorial acceptance rules.

### 5. Hugo content-model evolution

- [x] Modularized the CI-only native recipe detail preview into ingredient, instruction, nutrition, and attribution partials; retained shared recipe data, image, card, and structured-data partials.
- [ ] Identify repeated sections in the public editorial bodies and migrate them in small route batches only after exact source/body, metadata, structured-data, accessibility, and browser parity checks.
- [x] Keep original source HTML and per-route hashes as the rollback/reference during incremental migration.
- [x] Explicitly prohibit replacing public recipe bodies with the simplified native preview until full editorial parity is demonstrated.

### 6. Taxonomy policy

- [x] Reviewed the retained inventory from 241 normalized recipe records: 48 category labels (229 memberships) and 25 cuisine labels (137 memberships); 21 category labels and 9 cuisine labels are single-recipe terms.
- [x] Recorded the source audit in `docs/TAXONOMY_REVIEW.md`, including mixed-language labels and generic descriptors incorrectly occupying the cuisine field.
- [x] Decision: do not enable public taxonomy URLs. Keep Hugo taxonomy and term output disabled.
- [ ] Normalize multilingual vocabulary, separate cuisines from meal/dish/editorial labels, define stable taxonomy IDs and locale display names, then reassess useful indexable coverage.

### 7. Automation and release hygiene

- [x] Responsive WebP/JPEG generation completed successfully in Pages run 46276230604. The separate scheduled rebase-before-push workflow still needs its own fresh-run verification.
- [ ] Keep the canonical content manifest and immutable baseline checks green.
- [ ] Record every merged SHA, production workflow run, artifact, and rollback point in the changelog/status document.

## Explicitly deferred

- **Astro and an engine switcher:** owner direction approved proceeding with Hugo because no genuine MRecipes Astro source was found. Do not fabricate an Astro project or claim a working switcher.
- **Taxonomy URLs:** disabled pending review and SEO route design.
- **Lossy HTML-to-Markdown conversion:** not allowed. Preserve source content and migrate only when parity is testable.

## Release and rollback rules

- Work on a dedicated branch and review the full diff.
- Merge only after all required checks pass. The owner has authorized automatic merge after successful checks.
- Deploy only through the GitHub Pages workflow.
- Do not change CNAME, DNS, public routes, canonical policy, or sitemap behavior as part of unrelated QA work.
- If production regresses, revert the responsible deployment commit and redeploy the last known-good main revision; then verify key routes and assets.


## Current handoff update — 2026-11-30

- PR #71, “Modern colorful red redesign and MRecipes SVG brand identity”, is merged into `main` as `40aef784669c96edcb5dbabb7c85427d45aba2ca`.
- The merged visual direction is Modern Colorful with coral-red accents, Light/Dark theme switching, updated shared Hugo presentation, and original SVG logo/favicon assets. Five locales remain supported; preserve Arabic RTL.
- The merged PR's Hugo build, SEO preflight, and browser regression checks passed. This does not close the separately recorded post-deploy live SEO metadata mismatch below.
- Inventory distinction: the current sitemap contains 135 URLs; the Hugo-managed route manifest contains 281 public routes. Do not describe the sitemap as containing all 281 routes.
- Recorded production crawls: 135/135 sitemap URLs returned HTTP 200 and 281/281 managed routes returned HTTP 200. The later live metadata audit reported 235 issues across 281 routes. Keep the metadata acceptance gate open until final-artifact source/output parity and cache-busted live checks pass.
- Search Console performance/indexing conclusions require access to the `mrecipes.online` property. If the connected account does not expose that property, record GSC coverage as unverified rather than inferring indexing from HTTP responses.
- The canonical build/deploy workflow remains `../.github/workflows/pages.yml`; Hugo 0.170.1 is pinned there. Root HTML/assets are upstream sources synchronized into Hugo during CI; article body content has not all been converted to native Hugo Markdown.
- Follow `SEO_BUILD_HANDOFF.md` for next actions and the release checklist. Do not change canonical, hreflang, or noindex policy merely to silence a validator.


## Dark & Gold redesign — 2026-11-30

- PR #72 (feat/dark-gold-3d-redesign) introduces the shared Dark & Gold CSS layer, fixed dark default, CSS 3D card depth, redesigned navigation/buttons/categories/footer, and accessible share actions. All five locale routes continue to use the same Hugo partials and CSS asset.
- The design PR intentionally does not replace recipe photography. The current image pipeline creates responsive derivatives from existing images; the manual Gemini workflow creates generic SVG illustrations rather than photorealistic recipe photography. Replacing images requires a recipe-by-recipe visual and licensing audit first. Locale pages share recipe slugs/assets, so one approved image per recipe can serve every translation without duplicating files.
- Latest production Pages run 46335610032 (https://github.com/gpldroid/mrecipes/actions/runs/46335610032) completed the Hugo build and deployment, but the post-deploy route/SEO audit failed: 235 of 281 managed routes reported metadata findings. Classes include missing robots tags, incorrect noindex policy on FR/ES/RU duplicate recipes, and descriptions outside the 50–160 character requirement. Do not treat the successful separate SEO preflight as proof of live SEO health: .github/workflows/seo-audit.yml currently checks prepared source files, while pages.yml performs the stricter post-deploy audit.
- PR #72 expands the separate SEO preflight with Recipe structured-data validation and self-tests for the live SEO, Hugo metadata, and design validators. The production live SEO failure remains an independent release blocker until the generated/live head mismatch is corrected and a fresh 281/281 audit passes.


## 2026-11-30 — Dark & Gold and recipe image unification

- PR #72 remains open on `feat/dark-gold-3d-redesign`; it has not been merged or deployed.
- Dark & Gold is implemented as a shared Hugo stylesheet across the five locales. Recipe cards now have consistent aspect ratios, 3D hover depth, focus-visible treatment, bounded text, responsive spacing, and intrinsic image dimensions.
- Recipe photography is synchronized at build time by recipe slug. The current audit covers 241 locale routes and 49 recipe slugs and passed with 49 distinct hero images. The build imports 38 distinct public-domain WebP photos, repairs 26 image-less Arabic stubs, and synchronizes hero, Open Graph, Twitter and Recipe JSON-LD image references across the available locale pages.
- The synchronization is intentionally build-local for HTML: only photo assets are committed by the import step, so the canonical 282-route content manifest and immutable route map are not rewritten by generated image markup.
- The live SEO crawler previously reported 235/281 metadata mismatches. Hugo source/preflight checks pass, and a no-cache-header readiness gate (without query-string cache keys) now waits up to five minutes for representative indexable, noindex duplicate-locale, and legal pages to expose the newly deployed SEO head before crawling all routes. This is not yet considered resolved: require a fresh post-deploy result of 281/281.
- Release acceptance remains: full Hugo artifact metadata parity, browser regression, successful Pages deployment, then successful live sitemap SEO crawl. Do not merge or deploy if any of those gates fail.


## 2026-11-30 — Locale-aware SEO correction

- Follow-up PR: `fix/locale-aware-seo-indexing`. This corrects an over-broad rule that had treated every `/fr/article/`, `/es/article/` and `/ru/article/` route as duplicate content.
- The shared classifier now checks recipe completeness and compares localized main-content text with the English source. Fully translated Arabic/French/Spanish/Russian pages are indexable with self-canonicals; missing Recipe JSON-LD is generated from visible localized ingredients, steps, images and available time data. Only incomplete stubs and near-identical English duplicates receive noindex,follow and an English canonical. The pipeline does not invent unavailable durations.
- The same policy is used by `seo-build-v2.py`, `seo-geo-keywords.py`, `enhance-recipe-schema.py`, `validate-recipe-structured-data.py`, `validate-i18n.py`, `validate-hugo-head-metadata.py`, and `check-live-sitemap.py`, preventing the build, schema/GEO checks, i18n coverage, artifact validator and production crawler from disagreeing.
- The French blueberry-muffin page is the confirmed duplicate used by the post-deploy propagation test; the French apple-cinnamon page is translated and must remain indexable.
- This is a semantic SEO correction, not merely a metadata green-check. Keep it separate from the already-merged visual/photo redesign until its preflight, full Hugo output validation, browser tests and post-deploy 281/281 live audit pass.


## 2026-11-30 — Translation completion is separate from green CI

- Added `docs/TRANSLATION_INDEXING_MATRIX.md` and `docs/TRANSLATION_INDEXING_POLICY.md` to make the editorial backlog visible beside the SEO/indexing implementation.
- Latest Pages build diagnostic: 49 EN recipe routes and 22 sitemap recipe routes in each of AR/FR/ES/RU; 78 English-duplicate localized routes quarantined; 30 missing localized article files; 36 short-body flags; 26 English-residue flags; zero ingredient/step schema count mismatches.
- The 36 and 26 diagnostic groups can overlap. They must be reviewed by page and locale; they are not proof of translation quality.
- PR #73 already implements locale-aware robots/canonical/hreflang/sitemap behavior. Do not reintroduce blanket noindex rules for all non-English routes.
- SEO preflight and Pages deploy succeeded on run #958, but the post-deploy live-domain SEO propagation check failed. Re-verify live metadata and sitemap after propagation.
- Outstanding: generate a fresh per-page locale/slug backlog, complete missing and incomplete translations, editorially approve pages individually, and only then allow indexing.


## 2026-11-30 — Corrected locale-by-locale audit

- The per-page audit now checks disk presence before calling an absent sitemap route a missing translation. Existing routes outside the sitemap are tracked separately.
- Current PR #79 diagnostic: 4 missing files (`marry-me-chickpeas` in AR/FR/ES/RU); 26 existing Arabic pages outside sitemap; 78 confirmed FR/ES/RU English duplicates; 62 short-body flags; 28 English-residue flags; 26 missing Arabic Recipe JSON-LD records; zero ingredient/step count mismatches among records that exist.
- Short-body and English-residue findings overlap on 6 locale/recipe pairs. The 26 missing JSON-LD records belong to the same 26 Arabic pages outside the sitemap.
- Complete the four missing translations and the 26 existing Arabic stubs before revisiting sitemap eligibility. Keep English duplicates quarantined until actually translated.


## Recipe photography and embedded card consistency

- Canonical recipe photos live at `assets/images/recipes/<recipe-slug>.webp`; every translated route for the same recipe reuses that asset or the same canonical hero source.
- Responsive WebP/AVIF variants are generated only from canonical source photos. Numeric-width derivatives must never be treated as source inputs.
- The responsive-image workflow validates source and derivative content hashes so the same photo cannot silently appear under different recipe slugs.
- The derivative hash audit is asset-only and read-only; the image workflow cleans build artifacts before rebasing and pushing generated variants.
- Related-recipe link lists are transformed during the Hugo build into localized image cards. Card titles and destinations remain language-specific while image paths remain shared by recipe slug.
- The Dark & Gold stylesheet owns related-recipe and embedded related-post card layouts, 3D hover treatment, focus states, and mobile grid behavior.
- Production acceptance still requires a successful custom-domain live metadata crawl. The latest deployment returned HTTP 200 for 14 representative routes; a direct GitHub Pages origin probe returned HTTP 404, so the workflow now verifies the public edge metadata directly.


## Hugo modular page redesign — 2026-12-01

- [x] Establish the shared dark culinary editorial design layer in `assets/css/hugo-page-system.css`.
- [x] Load the shared page composition layer from the Hugo document head for all managed routes.
- [x] Define the target section order and Hugo partial boundaries for home, recipe index/taxonomy, recipe detail, editorial, and video page families in `docs/HUGO_PAGE_DESIGN_SYSTEM.md`.
- [ ] Run the canonical Pages PR workflow and review Hugo build, SEO preflight, browser regression, and artifact validation before merging the visual foundation.
- [ ] Capture desktop/mobile visual comparisons for all five locales, including Arabic RTL and long headings.
- [ ] Begin actual content decomposition with one isolated English homepage preview; retain source-body parity and route/metadata/JSON-LD checks.
- [ ] Expand the partial-based implementation to localized homepages, indexes, recipe detail, static/editorial, and video pages in small verified batches.
- [ ] Re-run live SEO metadata parity and route checks after the first production release; do not treat a successful build as proof of visual or indexing correctness.

**Important:** This foundation styles the current Hugo-rendered source bodies. It does not claim that all existing editorial HTML has already been converted into reusable Hugo partials. That conversion remains a separate, gated content-model task.

### Modular Hugo partials — first pilot batch

- [x] Add shared page hero, recipe facts, recipe grid, and homepage section-heading partials.
- [x] Refactor the native recipe detail preview to compose reusable page/recipe partials.
- [x] Refactor both native recipe-preview archive templates to use the shared recipe grid and section heading.
- [ ] Build and inspect the isolated Hugo preview for EN/AR/FR/ES/RU before expanding the component system.
- [ ] Implement the homepage as locale-aware section partials in a noindex preview, then verify content, links, images, and source-body parity.
- [ ] Apply the same staged approach to taxonomy, static/editorial, and video page families.

## Release update — 2026-12-06

- [x] Fix localized SEO metadata validation for `stub` and `duplicate` recipe pages; add a regression self-test (PR #110).
- [x] Migrate all five localized homepage surfaces and both video pages to native Hugo partials without changing public route paths (PR #109).
- [x] Validate homepage recipe grids, video page controls/scripts and video Recipe ItemList JSON-LD in the isolated Hugo preview.
- [x] Complete the post-merge GitHub Pages build and deployment for commit `7ff6f3185f78212c61aa8438e8ce7d9f89171c6c` (workflow [47658181582](https://github.com/gpldroid/mrecipes/actions/runs/47658181582)).
- [ ] Investigate the three external PR checks for redirect rules, header rules and Pages changes; the GitHub Pages deployment itself succeeded.
- [ ] Finish the full-content translation branch `i18n/full-content-translation-audit`, re-run the multilingual audit, and merge only after all translated pages pass content, JSON-LD, canonical and hreflang checks.
- [ ] Capture desktop/mobile visual comparisons across EN/AR/FR/ES/RU, including RTL and long headings.
- [ ] Continue native partial decomposition for recipe detail, taxonomy and static/editorial page families in small verified batches; do not claim those families are complete yet.
