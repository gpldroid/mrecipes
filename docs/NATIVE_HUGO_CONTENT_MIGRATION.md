# MRecipes — Native Hugo content migration

## Execution boundary

All work for this migration is isolated to `feat/native-hugo-content-migration`. The production branch and GitHub Pages deployment are not changed by this work. No source HTML page is deleted as part of the migration branch preparation.

## URL preservation contract

- The approved route map in `migration/phase-2-route-map.json` is the source of truth for legacy public URLs.
- A route whose `publicPath` equals `targetHugoPermalink` remains at exactly the same URL; no redirect is required.
- If a future content-model change intentionally changes a URL, add a `from` → `to` entry to `migration/redirects.json`.
- Redirect sources must not collide with routes that remain live, and redirect chains/loops are rejected.
- `scripts/validate-legacy-urls.py` checks all 281 approved routes and the redirect contract. A dedicated GitHub Actions workflow runs it for pull requests and branch pushes.

## Native-content migration sequence and status

1. **Inventory and route contract — complete.** All 281 public routes are frozen in the route map; legacy URL and redirect validation passes.
2. **Content-model extraction — complete.** All 241 recipe records are normalized with provenance: 213 Schema.org-derived and 38 Arabic renderer supplements.
3. **Editorial body conversion — substantially complete.** 236 pages use semantic Markdown; all 241 recipe routes have native Hugo bodies (215 Markdown plus 26 data-backed recipe partials). Thirteen specialized page surfaces retain source HTML intentionally while their interactive behavior is preserved.
4. **Template rendering — complete for the managed route inventory.** All 281 routes render through Hugo layouts. Recipe details, all six recipe index grids, and all five homepage recipe rails use shared native data/partials. Contact forms, video embeds, and specialized homepage sections remain explicit source-preserved HTML within Hugo-managed pages.
5. **Parity and structural accessibility — automated gates pass.** Text/route/content parity, recipe JSON-LD/data checks, all recipe card URLs, 281-route language/direction/main-landmark checks, and image-alt checks pass with zero structural accessibility warnings. Manual keyboard, screen-reader, contrast, responsive-device, and media-caption testing remains a pre-cutover task.
6. **Cutover gate — pending.** Production smoke tests and explicit approval are still required before merging to `main`, changing deployment, or retiring legacy source HTML.

## Current baseline and known limitation

- **Routes:** 281 managed public routes; the route map retains the existing public paths and the redirect list is intentionally empty.
- **Recipe data:** 241/241 complete; no recipe-data warnings.
- **Markdown:** 215 recipe bodies plus 21 localized information/legal/contact pages = 236 Markdown pages.
- **Native data partials:** 26 compact Arabic recipe pages render ingredients, instructions, nutrition, attribution, image, and timing/serving facts from normalized Hugo data.
- **Data-driven grids:** six recipe indexes and five homepage recipe rails render all locale recipe cards from Hugo data. Existing search and pagination hooks remain in place; Arabic legacy recipe data scripts are removed from these surfaces.
- **Specialized source-preserved segments:** five homepage sections outside the recipe rails, four contact forms, two video pages, the recipe authoring template, and the 404 page. They remain intact because flattening them would risk interaction, embed, or layout regressions.
- **Build quality:** the latest Hugo preview emits no deprecation or missing-layout warnings. The 281-route structural accessibility audit reports zero hard failures and zero warnings.
- **Execution boundary:** all changes remain on `feat/native-hugo-content-migration`; no merge to `main` or production deployment has occurred.

The dated sections below are the chronological execution log and may describe earlier intermediate snapshots. The current state is summarized above.

## Editorial conversion audit — first execution slice

- Added `scripts/audit-editorial-conversion.py` as a read-only inventory of the 281 managed public pages.
- The audit records per-page headings, semantic element counts, image alt coverage, internal/external links, tables, embeds, forms, custom elements, inline styles, and complex HTML that needs a Hugo partial or shortcode.
- The Pages workflow runs the audit self-test, generates `hugo-site/.editorial-conversion-audit.json`, and uploads it as the `mrecipes-editorial-conversion-audit` artifact.
- This is a safety gate before converting editorial bodies. It does not rewrite source HTML or switch public routes to Markdown. The next conversion slice must use the audit to select low-risk pages and build a source-to-rendered parity check before expanding to recipe pages.

## First native Markdown canary

- Converted the editorial body of `/pages/about.html` from HTML to semantic Markdown (headings, paragraphs, emphasis, and an internal link).
- The original page hero, document head, shared header/footer placeholders, scripts, and canonical URL remain in the Hugo page metadata/shell; the content-page wrapper is retained by the shared renderer.
- Added a strict allowlist: if the canary fragment contains an unsupported tag or interactive element, the generator stops instead of silently dropping it.
- The build parity check verifies the migrated page's expected headings and paragraphs are present in the rendered output. All other public routes continue using the existing source-faithful HTML path until their own conversion rules and parity checks are ready.
- The generator runs a self-test for Markdown conversion, link preservation, and rejection of unsupported HTML before processing the site.

## Canary validation result

- Isolated Hugo preview workflow passed on commit `dde1a301b5e0f403462272b919b2b8886e1c3c0e`: route inventory, recipe-data extraction, editorial audit, Hugo build, preview-card links, and route/content parity all completed successfully.
- Legacy URL contract workflow also passed for the same commit.
- Audit inventory: 281 managed pages across EN (61), AR (55), ES (55), FR (55), and RU (55); zero images missing alt text.
- The structural heuristic marked 270 pages as potential low-risk Markdown candidates. This is a triage signal, not automatic approval for conversion. The audit also found 11 pages with forms, one page containing 23 embedded frames, and 164 pages using inline styles; those patterns require dedicated handling and visual parity review.
- The only public editorial body converted so far is `/pages/about.html`. The 240 other recipe pages and remaining public pages have not been switched to Markdown.

## Five-language recipe Markdown canary

- Added `scripts/audit-recipe-canaries.py`, a read-only gate for the shared `apple-cinnamon-crumble-bars` recipe in EN, AR, FR, ES, and RU. It checks localized section headings, visible ingredient/instruction list parity against Schema.org Recipe JSON-LD, canonical URL retention, image presence, language/direction attributes, and unsupported complex elements.
- All five locale checks passed. Each version contains 11 ingredients, 5 instruction steps, 6 editorial section headings, one article image, and one article link. Paragraph counts: EN 8; AR/FR/ES/RU 9. Arabic is RTL; the other four are LTR.
- Added a strict Markdown converter for the five selected article bodies. It preserves the original order of headings, paragraphs, lists, emphasis, links, and the recipe image. Unsupported article tags cause a hard failure rather than being discarded.
- The normalized recipe JSON retains structured ingredient and instruction data for Schema.org and the existing templates. The converted Markdown is used only by the isolated `/__hugo-native/` preview for these five canaries; the live legacy recipe routes and original HTML files remain unchanged.
- Hugo preview workflow passed on commit `b1453b179a4525efb538b3ac4665d01cca3f4cf5`: all 281 public routes retained parity, all 241 recipe records were extracted (213 Schema.org records and 38 Arabic JS supplements), five Markdown canary previews passed fingerprint and visible-text checks, and there were zero recipe-data warnings.
- This validates only one recipe across five locales. It does not authorize conversion of the remaining 236 recipe pages or cutover of public routes. The next step is to expand the canary set across distinct recipe structures (images, FAQs, tables, video embeds, custom elements, and missing/alternate Schema.org fields) before broad conversion.

## Expanded recipe structure canaries — 2026-12-02

- Added `scripts/audit-recipe-structure-matrix.py` and attached its full 241-route report as the `mrecipes-recipe-structure-matrix` CI artifact. The matrix is read-only and fails if any recipe route source is missing.
- Added `scripts/audit-expanded-recipe-canaries.py` to test three additional data/content patterns:
  - `avocado-toast` across EN, AR, FR, ES, and RU: FAQ headings, localized section headings, canonical URL, language/direction, visible ingredient/instruction list parity with Recipe JSON-LD, and image presence.
  - Arabic `beef-vegetable-stir-fry`: normalizes the non-standard `recipeطريقة التحضير` property and checks ingredient/instruction counts against the visible lists.
  - Arabic `blueberry-muffins`: confirms the compact HTML page is supplemented by the existing `ar-recipes.js` data source (8 ingredients, 5 instructions).
- Expanded canary checks passed for all five FAQ pages, the alternate Arabic Schema.org property, and the Arabic JS fallback record. The existing five-language apple-cinnamon Markdown canary also passed.
- Corrected the matrix classifier to distinguish actual non-standard recipe keys from valid Schema.org fields and to identify the Arabic JS fallback/supplement source. Final matrix counts: FAQ sections 115; alternate recipe property names 8; Arabic JS fallback-only records 26; Arabic JS supplemental records 6; pages with no Recipe JSON-LD outside that fallback 2 (ES and RU creamy-garlic-parmesan-chicken); missing Schema.org ingredient fields 10; missing instruction fields 16. Categories can overlap.
- The matrix found no recipe-page HTML tables, video/iframe embeds, or custom HTML elements in the current 241-route snapshot. No conversion logic for those absent structures was added.
- Full Hugo preview and legacy URL contract passed on commit `f016f844dd362cc876223268873c078bff33c30d`: all 281 public routes retained parity, all 241 recipe records were extracted, and the five-language recipe canary plus expanded structural canaries passed. No public HTML, production routes, `main`, or deployment targets were changed.
- Remaining blockers before broad recipe conversion: review the two non-Arabic pages without Recipe JSON-LD and the non-Arabic pages with missing ingredient/instruction schema fields; preserve their visible content and define deterministic structured-data recovery before expanding Markdown conversion beyond the current five-language canary.

## Required recipe data recovery enforcement — 2026-12-02

- The two non-Arabic pages without Recipe JSON-LD (`es/article/creamy-garlic-parmesan-chicken.html` and `ru/article/creamy-garlic-parmesan-chicken.html`) both contain visible localized ingredient and preparation lists. These lists are now explicitly treated as the recovery source; no recipe text is generated or inferred.
- Updated `hugo-site/migrate_html_to_hugo.py` with an explicit `HTML_ONLY_RECIPE_RECOVERY` allowlist for these two routes. The migration now hard-fails unless both visible lists are extracted, both required fields are added to the normalized record, and provenance is exactly `html-content`.
- The existing extraction pipeline already restores missing ingredient/instruction fields from visible HTML where Schema.org omits them, and normalizes known localized property aliases. The full preview validates every generated record has a name, non-empty ingredients, and non-empty instructions.
- Verification passed on commit `cff6aada84bfb12c83635cb146289d57ef9f3c87`: 281 Hugo pages built, all 241 recipe routes normalized, all 241 records include required recipe data, all 281 legacy routes retained parity, and the expanded structure/FAQ/alternate-property/Arabic fallback canaries passed. No recipe-data warnings were emitted.
- This closes the structured recipe-data recovery gate for the current snapshot. It does not authorize public route cutover or deployment; editorial HTML bodies remain source-faithful except the already-approved isolated Markdown canary.


## Expanded recipe Markdown conversion canaries — 2026-12-02

- Expanded the isolated native recipe preview from five to ten Markdown body canaries. The set now covers the shared apple-cinnamon recipe in all five locales, plus English chocolate-chip cookies, classic pancakes, overnight oats, garlic-butter pasta, and French chocolate-chip cookies.
- Added semantic `figcaption` support to the strict recipe converter. Figure captions are retained as italic Markdown immediately after the image; inline emphasis inside captions is preserved. Unsupported article tags still fail closed.
- Updated preview assertions so localized ingredient/method headings are required for data-rendered recipes, while Markdown-converted pages are checked against their own source-derived visible phrases. This accepts legitimate localized source headings such as French “Préparation” without weakening the content parity checks.
- Hugo preview passed on commit `28764431ea16c97e49f8de2deaaa99ea0fb0b900`: ten Markdown recipe previews passed fingerprint, text, image, and structured-data checks; all 281 public legacy routes retained content parity; all 241 recipe records remained complete.
- Legacy URL contract passed on the same commit. These remain isolated preview conversions only; public recipe routes, production deployment, and `main` are unchanged.
- Next migration work: expand the Markdown conversion batch using the editorial audit's low-risk candidates, add source/rendered parity coverage for each newly admitted structure, then convert remaining recipe bodies in controlled batches. Do not convert pages with unsupported structures until a dedicated representation and parity test exists.


## First recipe-body Markdown batch — 2026-12-02

- The ten recipe Markdown canaries are now used as the actual page bodies in the isolated Hugo route build, not only as data in the noindex recipe preview. The shared renderer preserves the semantic `<article class="container content-page">` wrapper for Markdown recipe pages.
- The converted batch comprises apple-cinnamon-crumble-bars in EN/AR/FR/ES/RU, plus English chocolate-chip-cookies, classic-pancakes, overnight-oats, garlic-butter-pasta, and French chocolate-chip-cookies. The English About page remains the separate eleventh Markdown page.
- Source-derived headings, paragraphs, list items, image destinations, inline emphasis, links, and figure captions are retained and checked against the rendered Hugo output. Each recipe Markdown payload also retains a SHA-256 fingerprint in normalized recipe data.
- Hugo preview passed on commit `449c99d200a0ef692b449483f1b42ee20843fabe`: 281 routes built; 11 Markdown pages passed semantic parity; 241/241 recipe records were complete; 213 records came from Schema.org and 38 used Arabic renderer data; zero recipe-data warnings; all 241 native recipe preview cards linked to their matching pages.
- Legacy URL contract passed on commit `36527e8be2176c594a0a6d3d50421d9d01519a43`; it validates the same migration branch's legacy route/redirect inventory. The latest Hugo preview is the authoritative content-build check for commit `449c99d200a0ef692b449483f1b42ee20843fabe`.
- The 231 other recipe bodies and remaining editorial pages still use preserved source HTML within Hugo-managed pages. They are not silently rewritten. The next batch should use the route-level editorial audit, add any required tag/attribute handlers, and prove rendered text/media/link parity before expanding conversion.


## Structurally eligible recipe Markdown batch — 2026-12-02

- Extended the structural matrix with a per-recipe article-tag inventory and a strict Markdown eligibility flag. The matrix identified 122 of 241 recipe routes whose article bodies use only the converter's supported semantic tags; 119 routes remain blocked pending explicit handling of their additional markup.
- The migration now promotes all 122 eligible routes into the Markdown conversion batch. Conversion is performed inside the Hugo-managed page body, with the semantic article wrapper retained. The remaining 119 recipe pages keep their original HTML body; no unsupported markup is stripped or guessed.
- Hugo preview passed on commit `cb845410e449de8992c9b5e39a40807b1d831546`: 281 routes built, 123 pages passed semantic Markdown parity (122 recipe pages plus About), 241/241 recipe records remained complete, and there were zero source-data warnings. All native recipe preview card destinations also passed.
- Legacy URL contract passed on the same commit. Public routes, the production branch, and deployment remain unchanged.
- Remaining recipe-body work is now clearly scoped to 119 blocked routes. The next step is to report their exact unsupported tag inventory, add safe semantic conversion for common wrappers/inline elements, and keep complex or interactive structures on their original HTML until a dedicated Hugo partial is implemented.


## Complete native rendering of all recipe bodies — 2026-12-02

- Expanded the recipe structure audit to distinguish safe semantic wrappers from genuinely empty legacy recipe shells. The final inventory is 215 recipe routes with non-empty, supported editorial bodies and 26 compact Arabic routes whose original `.content-page` container was empty and whose recipe content was previously injected by `ar-recipes.js`.
- Converted all 215 supported article bodies to Markdown. The 26 empty-shell pages now render from normalized recipe data through the new `layouts/partials/recipes/body.html` partial, including recipe image, timing/serving facts, ingredients, instructions, nutrition, and attribution. The original page hero and document shell remain in place.
- The 26 generated pages no longer load `ar-recipes.js`; a CI assertion verifies this, and a source-to-rendered check compares every normalized ingredient and instruction against the native Hugo output.
- The migration report now records the two native recipe body modes and CI fails if their total is not exactly the complete recipe-route inventory.
- Final recipe-body preview passed on commit `5ea2c6127fbefd71327e4f937e072e06f32d4ed1`: 281 Hugo pages built; 215 recipe Markdown bodies plus 26 data-backed Hugo partials cover all 241 recipe routes; 216 Markdown pages passed semantic parity including About; 241/241 recipe data records are complete; 213 records are Schema.org-derived and 38 use Arabic renderer data; zero recipe-data warnings.
- Legacy URL contract passed on the same migration branch. No production route cutover, merge to `main`, or deployment was performed.
- Remaining content work is now limited to the non-recipe editorial pages. The editorial audit identifies 29 further low-risk Markdown candidates and 11 pages with forms/embedded behavior that require dedicated handling. Convert the low-risk set next; retain complex pages until their interactive behavior is represented by Hugo components and tested.


## Non-recipe editorial Markdown batch — 2026-12-02

- Converted the 20 localized About, Disclaimer, Privacy Policy, and Terms pages to semantic Markdown. Added the simple Arabic Contact information page as a twenty-first non-recipe Markdown conversion; the other contact pages contain interactive forms and remain source-preserved.
- The conversion is restricted to the audited `.content-page` containers. Document shell, hero sections, shared header/footer, canonical metadata, and locale direction remain in Hugo page metadata/shell. The converter's tag allowlist and rendered phrase checks fail closed if an unexpected structure appears.
- Hugo preview passed on commit `97ef22bb1995d96d5910a05c3c2797f32fb17acf`: 281 routes built, 236 pages passed semantic Markdown parity (215 recipe articles plus 21 information/legal pages), all 241 recipe routes remained complete, and there were zero recipe-data warnings.
- The remaining 19 non-recipe routes are intentionally source-preserved because they are page-family or interaction surfaces: five homepages, four contact forms, six recipe indexes, the recipe authoring template, two video pages, and the 404 page. The editorial audit reports 11 pages with forms and one page containing 23 iframe embeds; those need dedicated Hugo components/partials and interaction tests, not blind Markdown conversion.
- All 281 public routes continue to render through Hugo layouts. The remaining work is native component migration for these specialized pages, followed by complete link/accessibility/mobile checks and a final production-cutover review.


## Full Hugo preview structural accessibility gate — 2026-12-02

- Added `scripts/audit-hugo-preview-accessibility.py` to the Hugo preview workflow and published its JSON report as a CI artifact. The audit covers every generated route and checks language/direction, one main landmark, image alternative text within main content, and reports iframe titles, form-control labels, interactive names, heading counts, and duplicate IDs.
- The final audit passed on commit `b82454947b49bc19052d53cef2a4cca91ff548ae`: 281 routes, 380 content images, 23 iframes, and 304 form controls; zero hard failures and zero warnings.
- The same commit passed Hugo preview validation and the legacy URL contract. The build verified 281 routes, 236 Markdown pages, all 241 recipe data records, all recipe body modes, and no recipe-data warnings.
- This is a structural accessibility gate, not a complete WCAG conformance certification. Color contrast, keyboard-only operation, screen-reader reading order, form submission behavior, and video captions still require browser/manual testing before production cutover.
- Current branch comparison: `feat/native-hugo-content-migration` is 96 commits ahead of `main` and 0 behind. All changes remain isolated on the migration branch; no merge or production deployment has occurred.


## Native Hugo recipe indexes and homepage rails — 2026-12-02

- Replaced the recipe-card grids on all six recipe index routes (`/recipes/`, `/recipes.html`, and the four localized `/{locale}/recipes.html` routes) with the normalized `hugo.Data.recipes` collection and shared Hugo card/grid partials.
- Replaced the recipe rails on all five localized homepages with the same native data source. Homepage rails show three cards per batch; recipe index pages show eight. Existing search controls, pagination behavior, CSS classes, and main.js interactions remain in place through `data-supabase-recipes`, `data-recipe-card`, and `data-tags` hooks.
- Removed the legacy `ar-recipes.js` content loader from the five Arabic recipe/home index surfaces after their cards became Hugo-rendered. The 26 Arabic detail pages also no longer load that legacy renderer.
- CI now verifies all six index routes and five homepage rails against the locale JSON inventory: card counts must match each locale's recipe records, and every normalized recipe URL must appear in the rendered grid. The public preview index inventory remains 241 cards.
- Hugo preview passed on commit `c08e262732819a9b9585d789c628eadb3f570ebf`: 281 routes, 241/241 normalized recipe routes, 215 Markdown recipe bodies plus 26 data-backed detail partials, 236 Markdown pages total, and zero recipe-data warnings. Structural accessibility audit: 281 routes, zero hard failures, zero warnings. Hugo emitted no deprecation or missing-layout warnings.
- The remaining specialized source HTML is limited to the five homepage sections outside the native recipe rails, four contact forms, two video pages with embed/search behavior, the recipe authoring template, and the 404 page. These require dedicated partials or intentional raw-HTML blocks to preserve behavior; they are not discarded or flattened.


## Native homepage recipe rails and preserved page-shell parity — 2026-12-02

- Migrated the recipe rails on all five homepages to the normalized Hugo recipe data collection. The homepage uses a three-card initial batch and three-card increments; the six recipe indexes retain their eight-card pagination batches.
- Search, load-more, live status, CSS, and page-specific controls remain driven by the existing `main.js` selectors and data attributes. Arabic homepage/index pages no longer load the legacy `ar-recipes.js` data renderer.
- Added SHA-256 fingerprints for the exact main-content fragments before and after each replaced recipe grid. CI extracts the rendered grid with balanced HTML tag handling and verifies both surrounding fragments remain byte-identical to the source. It also checks each grid's card count and all locale recipe URLs.
- Hugo preview passed on commit `a6dbbbb5493ec04bc1883eb6536213783f504cc7`: 281 routes, 241/241 recipe records, all 6 recipe indexes and 5 homepage rails validated against their locale data, 236 Markdown pages, zero recipe-data warnings, zero Hugo deprecation/layout warnings, and zero accessibility structural failures/warnings.
- The remaining 13 specialized page surfaces are intentionally isolated for their own migration: homepage sections outside the recipe rails, four contact forms, two video pages, the recipe template, and the 404 page. Their current source HTML remains intact inside Hugo-managed pages while component-level migration is prepared.


## Native Hugo not-found route — 2026-12-02

- Migrated `/404.html` from a source-preserved body to a dedicated `native-not-found` Hugo layout and `site/not-found.html` partial.
- The not-found component now uses the shared Hugo header/footer shell and existing responsive CSS/JavaScript assets. The page keeps its `noindex` metadata and the original home/recipe recovery destinations.
- Added CI assertions for the exact public 404 output, native layout assignment, main landmark, recovery links, and shared shell markers.
- The remaining specialized source-preserved surfaces are now 12: homepage sections outside the native recipe rails, four interactive contact forms, two video pages with embed/search behavior, and the editorial recipe template. These will be migrated through dedicated components with their behavior and content parity tested; no interactive behavior is to be flattened into Markdown.


## Native Hugo editorial recipe starter — 2026-12-02

- Migrated `/recipes/recipe-template.html` to a dedicated `native-recipe-template` layout and reusable site partial. The template keeps its noindex/follow metadata, editorial placeholders, measured-ingredient and step placeholders, attribution link, and shared header/footer assets.
- Added migration-report and preview-output assertions for the route, page type, noindex directive, editorial headings, and shared shell markers.
- Extended the Playwright smoke suite to exercise the native recipe template and the custom 404 wording.
- The remaining specialized source-preserved page bodies/sections are now 11: five homepage editorial sections outside the native recipe rails, four localized contact forms, and two video pages with embed/search behavior. The recipe template and 404 route now use dedicated Hugo layouts/partials.


## Native localized contact-form component — 2026-12-02

- Replaced the duplicated English, French, Spanish, and Russian contact-form HTML blocks with one Hugo partial and locale dictionaries. The four pages retain their original field IDs/names, required constraints, input lengths, mailto action, submit semantics, status region, and surrounding translated guidance.
- The migration script now extracts exactly one source form on each of the four routes and inserts a Hugo component marker. It fails closed if a form is missing or duplicated.
- CI checks all four route records and rendered form controls, mailto destination, status region, and required field IDs. Playwright continues to verify that the form blocks an empty submission.
- The remaining specialized source-preserved page bodies/sections are now seven: five homepage editorial sections outside the native recipe rails and two video pages with embed/search behavior. The contact forms, recipe template, and 404 page now use native Hugo partials/layouts.


## Native localized homepage hero components — 2026-12-02

- Extracted the five homepage hero sections (English, Arabic, French, Spanish, Russian) into a shared Hugo partial with locale-specific copy and destinations. The English hero retains its visual-art structure; the four localized heroes retain their existing page-hero presentation.
- The migration script now requires exactly one hero section on every homepage and replaces it with a Hugo component marker. The shared render partial inserts the localized component while preserving the existing homepage grid and slider hooks.
- CI verifies that all five homepages use the native hero component and normalizes the component wrapper when checking the source-to-rendered page fragments around the native recipe grid.
- Hugo preview passed on commit `d92e3d873da2582c20955b13bfce9a25b5b15c82`: all 281 routes built; 236 Markdown pages passed semantic parity; 241/241 recipe records remained complete with zero source warnings; 215 recipe bodies use Markdown and 26 use the data-backed recipe partial.
- Playwright passed across five homepages, six recipe indexes, four contact forms, two video pages, five recipe detail locales, the 404 page, and the editorial recipe template. Native preview-link validation confirmed all 241 recipe cards point to their matching generated recipe pages.
- The only two page bodies still retained as source HTML are the video collection and YouTube search pages. They remain under the native Hugo video layout because their 23 embedded player instances and YouTube search/player JavaScript are interactive behavior, not static editorial copy. Their embed inventory and browser behavior are covered by the preview smoke tests.
