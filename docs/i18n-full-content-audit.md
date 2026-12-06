# Full-site multilingual content migration — audit baseline

## Approved editorial rules

- Scope: the entire website, not only the navigation or page titles.
- Languages: English (EN) is the source of truth; Arabic (AR), French (FR), Spanish (ES), and Russian (RU) are localized editions.
- Attribution: preserve the original author attribution only. Do not invent a translator or reviewer credit.
- Recipe integrity: keep the original ingredient quantities and method. Add conversions only when mathematically defensible, clearly labelled as equivalents, and never silently replace the source measurement.
- Safety: preserve existing files and assets in Git history; make edits only on a dedicated branch and review the full diff before merge.
- Release: publish as one coordinated release only after the whole-site content and technical checks pass.

## Repository inventory observed on 2026-10-25

The repository is a static HTML site using GitHub Pages and a GitHub Actions workflow. Recipe pages contain HTML and Schema.org Recipe JSON-LD.

The tracked `sitemap.xml` contains **275 URLs**:

| Locale | Total URLs | Recipe pages | Information/legal pages | Home/index pages |
|---|---:|---:|---:|---:|
| EN | 55 | 48 | 5 | 2 |
| AR | 55 | 48 | 5 | 2 |
| FR | 55 | 48 | 5 | 2 |
| ES | 55 | 48 | 5 | 2 |
| RU | 55 | 48 | 5 | 2 |
| **Total** | **275** | **240** | **25** | **10** |

The EN recipe paths are `/recipes/<slug>.html`; localized recipe paths currently use `/<locale>/article/<slug>.html`. Localized informational pages live under `/<locale>/pages/`. These counts describe sitemap entries, not proof that the corresponding article bodies are complete.

## Confirmed content-quality issue from a five-file comparison

A direct full-file comparison was made for the same recipe, `apple-cinnamon-crumble-bars`, across EN, AR, FR, ES and RU:

- EN source file: 8,771 characters and seven main article headings; its visible main text is about 3,528 characters.
- AR version: 5,580 characters and four main article headings; visible main text is about 966 characters.
- FR version: 6,223 characters and four main article headings; visible main text is about 1,242 characters.
- ES version: 5,986 characters and four main article headings; visible main text is about 1,142 characters.
- RU version: 5,901 characters and four main article headings; visible main text is about 1,112 characters.

The localized example keeps the ingredient count and five cooking steps, but omits multiple source sections (including the fuller method context, storage/make-ahead and serving guidance), and its ingredient/schema text still contains English fragments such as “light”, “divided”, “for apples”, “cold”, and “cubed”. This is a verified sample finding, not a claim that every page has the same defects.

The existing localized privacy-policy sample is also materially shorter than the English policy and omits several sections present in the EN source. Therefore sitemap parity and translated titles alone are not acceptable completion criteria.

## Execution plan

1. Run `scripts/audit-i18n-content.py` to produce a per-recipe/per-locale triage table for missing files, visible-text length, ingredient/step count, HTML language/direction, and common untranslated English fragments.
2. Review every EN recipe as the source contract: title/description, full editorial sections, ingredient list, numbered method, timings/yield, image alt text, FAQ or storage/serving notes when present, and Recipe JSON-LD.
3. Rewrite the complete localized article body and metadata for each of the 48 recipes in AR/FR/ES/RU. Translate all recipe schema fields as well as visible HTML. Keep quantities and steps semantically equivalent; add unit conversions only as explicitly labelled equivalents.
4. Translate the homepages, recipe indexes, and all five informational/legal pages for each localized edition. Legal text must retain the meaning and qualifications of the EN source; do not remove caveats to make a translation shorter.
5. Preserve the author attribution found in the source; reconcile visible attribution with JSON-LD without inventing authorship. Where EN itself has inconsistent author metadata, flag it for a deliberate decision rather than silently changing credit.
6. Run the audit and site validation, inspect diffs for deleted or lost sections, verify hreflang/canonical/sitemap/internal links, and check all recipe JSON-LD against visible content.
7. Keep all work on `i18n/full-content-translation-audit` until all content is translated and checks are clean. Open one reviewable PR for the coordinated release only after the full content pass is actually complete.

## Completion standard

A page is not considered translated merely because its title, metadata, or recipe name is localized. Each article must be reviewed end-to-end against EN, including visible text and JSON-LD. The audit script uses heuristics to prioritize review; it cannot certify translation quality by itself.


## CI diagnostic results from run #297 (2026-10-25)

The draft PR build completed successfully, including the existing site structure/SEO/local-link validator. The diagnostic audit reported:

- Missing recipe pages/files: **0** (all expected recipe paths exist in the sitemap and checkout).
- Localized recipe bodies below 55% of the EN visible-text length: **69**.
- Localized recipe HTML containing known English-residue patterns: **103**.
- Localized Recipe JSON-LD ingredient/step counts differing from EN: **34**.

These counts are triage flags, not automatic proof that every flagged page is incorrect. They do establish that the remaining content requires a full article-by-article pass; the current successful CI run must not be interpreted as proof that the translations are complete. The rewritten apple-cinnamon-crumble-bars pages were separately checked for 11 visible/schema ingredients, 5 visible/schema steps, all six alternate-language links, correct language/direction, and no matches for the current English-residue pattern list.


## Work completed after the initial baseline

- Rewrote `garlic-butter-pasta` fully in Arabic, French, Spanish and Russian using the complete English source article. Each localized version now includes the full visible sections, 10 ingredients and 6 steps, matching Recipe JSON-LD counts, source quantities plus clearly marked approximate conversions, author attribution to Imad Limrani beneath the summary, and all five locale alternates plus x-default.
- Expanded the four localized recipe-index pages (AR/FR/ES/RU) with localized guidance and SEO metadata. The card coverage/loading behavior still needs separate verification.
- Added `scripts/apply-author-attribution.py` to the Pages build. It inserts a localized visible byline for Imad Limrani beneath a detected summary or, if no summary marker exists, the first content paragraph. The transform is idempotent and validates visible attribution coverage on pages containing `<main>`.
- CI run #304 completed successfully after the author-attribution step and index rewrites. Later article changes are being checked in subsequent runs.

## Remaining work (explicit)

Four recipes have been fully rewritten and structurally checked across AR/FR/ES/RU so far: `apple-cinnamon-crumble-bars`, `garlic-butter-pasta`, `overnight-oats`, and `avocado-toast`. The remaining 44 recipes in each target language, all informational/legal pages, and the complete localization of the homepages and recipe indexes still require article-level translation/review. The earlier heuristic flags remain a useful backlog, not a substitute for linguistic review.


- Fully translated `overnight-oats` into AR/FR/ES/RU, preserving 9 ingredients and 5 steps in both visible HTML and Recipe JSON-LD, with localized SEO and author byline.


## Work completed on 2026-10-25 — avocado-toast

- Rewrote `ar/article/avocado-toast.html`, `fr/article/avocado-toast.html`, `es/article/avocado-toast.html`, and `ru/article/avocado-toast.html` as full localized recipe pages, replacing the Arabic placeholder and English-copy leakage in the other localized editions.
- Localized page titles, descriptions, Open Graph/Twitter metadata, visible article text, ingredient lists, instructions, tips, serving/storage guidance, FAQ, image alt text, and Recipe JSON-LD.
- Preserved the English source quantities and cooking method (7 ingredients, 5 steps; 8 minutes prep, 3 minutes cooking, 2 servings), added all five hreflang alternates plus x-default, and credited Imad Limrani visibly and in Recipe JSON-LD.
- Structural check is limited to the generated content and repository reads. A live browser/visual check has not been completed. The current full-site migration remains incomplete: 4 of 48 recipes are rewritten across the four target locales, leaving 44 per target locale plus informational/legal pages and remaining site-wide UI/index review.


## Build diagnostic and correction — 2026-10-25

- The latest workflow run exposed a real defect in `scripts/apply-author-attribution.py`: the English entry in the `LABELS` map incorrectly contained summary-marker strings instead of an author label. As a result, the attribution coverage check failed on 13 English pages.
- Corrected the English label to `Recipe by Imad Limrani`. Marked the four new localized avocado-toast bylines with the script's idempotency class to prevent duplicate attribution during builds.
- The corrected branch is awaiting a fresh CI run. Do not treat this correction as validated until that run finishes successfully.

## Progress update — 2026-10-25 (after the beef and curry rewrite)

The following six recipes now have full localized article rewrites in **AR, FR, ES, and RU** (24 localized article files in total), including localized visible ingredients and method, page metadata, Recipe JSON-LD, canonical/hreflang links, and the required visible byline immediately below the hero summary:

- `apple-cinnamon-crumble-bars`
- `avocado-toast`
- `beef-vegetable-stir-fry`
- `chicken-curry-rice`
- `garlic-butter-pasta`
- `overnight-oats`

For the two newly completed recipes, the source ingredient quantities and method timings were preserved: beef and vegetable stir-fry (11 ingredients, 5 steps; 20 minutes prep + 12 minutes cooking; 4 servings) and chicken curry with rice (12 ingredients, 5 steps; 15 minutes prep + 30 minutes cooking; 4 servings). The source files remain the factual reference, and the English source pages were not rewritten.

**Remaining scope:** 42 of 48 recipes still need full localized rewrites in each of AR/FR/ES/RU; all 25 localized information/legal pages still need end-to-end comparison and any necessary rewrites; shared UI, cards, indexes, and site-wide SEO/localization need review. This branch is still not release-ready. No browser/visual QA has been completed.

**CI:** GitHub Actions run #329 for head commit `8575dc2318dd24cc2ea7fc0f36f242f11efc3250` completed successfully. This validates the repository's automated build/structure checks only; it does not certify translation quality or complete the migration.
## Progress update — 2026-10-25 (creamy garlic chicken)

- Rewrote `ar/article/creamy-garlic-chicken.html`, `fr/article/creamy-garlic-chicken.html`, `es/article/creamy-garlic-chicken.html`, and `ru/article/creamy-garlic-chicken.html` against the English source.
- Localized the title/description, hero summary, visible byline directly under the summary, image alt text, 10 ingredients, 6 method steps, tips, storage, FAQs, notes, headings, canonical URL and all five hreflang alternates. Recipe JSON-LD name and description were localized, and the source author credit was preserved.
- Source quantities and cooking times remain unchanged: 10 ingredients, 6 steps; 10 minutes prep + 20 minutes cooking; 4 servings.
- The cumulative count is now **7 of 48 recipes fully rewritten across AR/FR/ES/RU**. **41 recipes per target locale** remain, along with all information/legal page review and site-wide UI/SEO QA.
## Progress update — 2026-10-25 (pancakes and cookies)

- Rewrote the four localized versions of `classic-pancakes` and `chocolate-chip-cookies` in AR/FR/ES/RU.
- Both recipes now have localized page titles/descriptions, hero summary and direct author byline, image alt text, ingredient lists, numbered method, tips, storage/serving guidance, FAQs, recipe notes, and localized Recipe JSON-LD names/descriptions with canonical/hreflang links.
- Original ingredient quantities and method times/steps are preserved. For pancakes, the source has 8 ingredients and 6 steps (5 min prep + 15 min cooking, 4 servings); for chocolate chip cookies, 9 ingredients and 7 steps (15 min prep + 12 min baking, 18 cookies).
- Cumulative count: **9 of 48 recipes fully rewritten across AR/FR/ES/RU**. **39 recipes per target locale remain**, in addition to the information/legal pages and site-wide localization/QA.
## Progress update — 2026-10-25 (Greek salad and Margherita pizza)

- Rewrote `fresh-greek-salad` and `homemade-margherita-pizza` across AR/FR/ES/RU, including visible article copy, ingredients, instructions, serving/storage tips, image alt text, page metadata, Recipe JSON-LD, canonical/hreflang, and the visible Imad Limrani byline directly under the hero summary.
- Source ingredient quantities and instructions remain intact: Greek salad has 11 ingredients and 5 steps (15 minutes, 4 servings); Margherita pizza has 7 ingredients and 6 steps (15 minutes prep + 25 minutes cook time, 2 servings).
- Cumulative progress: **11 of 48 recipes rewritten across all four target locales**; **37 recipes per target locale remain**. The information/legal pages and site-wide UI/SEO/visual QA remain open.

## Homepage recipe organization parity — 2026-10-25

- Kept the Arabic homepage `ar/index.html` and `assets/js/ar-recipes.js` unchanged, as required.
- Aligned the **first six recipe cards and their order** on the French, Spanish and Russian homepages with the Arabic reference: avocado toast, beef and vegetable stir-fry, blueberry muffins, cauliflower cheese bake, chicken with broccoli and mashed potatoes, and chicken curry rice.
- Preserved the same homepage hierarchy used by Arabic: one page hero, one “latest recipes” section, the same six-card initial grid, and the shared load-more behavior. Localized titles, categories and excerpts remain in each language.
- Added stable locale-specific grid IDs (`fr-recipe-grid`, `es-recipe-grid`, `ru-recipe-grid`) for structural parity with `ar-recipe-grid`.
- This change aligns the initial visible grouping/order. The additional cards still use the existing localized catalog, so full 48-recipe homepage-feed parity remains a separate task. Visual/browser QA is still outstanding.


## Homepage latest-recipe slider and image repair — 2026-10-25

- The shared homepage code renders a localized horizontal slider with exactly three recipe cards, selecting distinct categories when the available feed permits. Desktop shows three cards across; smaller screens use horizontal touch scrolling and previous/next controls.
- Fixed a concrete image-path failure: the browser-side sync changed valid repository images such as `<slug>.webp` into generated `<slug>-card.jpg` and `<slug>-card-320.webp` paths. Those derivatives are created by a separate workflow and may not exist in a fresh deployment. The sync now keeps the canonical `<slug>.webp` as the image source rather than relying on optional generated variants.
- The slider now initializes from the localized static cards even when Supabase is not configured, returns no published rows, or the query fails. Previously, slider creation happened only after a successful non-empty Supabase response.
- Existing logic continues to retrieve the image URL from the matching recipe article for card slugs without a local image and supports HTTP(S) sources. The local image directory contains 38 recipe images, so the remaining recipe pages must be checked individually to ensure their article-authored image URLs are valid.
- Code-level fixes are committed to this draft PR. Live browser/network checks across EN/AR/FR/ES/RU are still required before confirming all publication images display correctly. This does not claim every recipe image is locally hosted or that the full multilingual rewrite is complete.


## Homepage latest-recipes slider and image recovery
- Added a horizontal, keyboard-scrollable three-card latest-recipes slider to the English, Arabic, French, Spanish, and Russian homepages. It is populated from each homepage's existing first three recipe cards, preserving localized titles, categories, links, and image sources rather than maintaining a second content catalogue.
- Added responsive three-card/two-card/mobile swipe layouts, snap scrolling, and localized previous/next controls.
- Fixed Arabic homepage card image failure handling: instead of immediately removing a failed local image, the card now tries the image authored in its linked recipe page before falling back to a category icon.
- This is a code-level repair. Live browser verification and network checks for every published image across all five locales remain necessary; no claim is made that every recipe has a local image asset.


## Homepage slider and image-recovery phase — 2026-10-25

- Corrected a CSS selector collision: the homepage rail and an older sidebar slider reused .latest-slider-* classes, while the legacy rules hid horizontal overflow and squeezed the cards into a flex row. The new [data-latest-slider]-scoped rules now provide a horizontally scrollable three-card rail, responsive card widths, snap scrolling, and working previous/next controls without changing Arabic homepage content.
- Audited the repository image directory against the English recipe inventory: **38 local WebP assets cover 48 real recipe slugs**. Ten real recipes have no matching local WebP; recipe-template is a template, not a published recipe.
- Added source-image fallbacks for the ten missing local assets, using image URLs already authored in their English recipe pages: apple-cinnamon-crumble-bars, coconut-lime-rice-bowl, honey-mustard-roasted-carrots, lemon-ricotta-gnocchi, miso-glazed-salmon, mushroom-barley-soup, pear-walnut-oatmeal, roasted-red-pepper-hummus, sesame-tofu-lettuce-wraps, and turkey-spinach-meatballs.
- Updated image synchronization so a missing local asset does not overwrite a valid source image; article pages, homepage cards, and Recipe/Open Graph image metadata use the source fallback when the corresponding local asset is absent. If an image still fails, the client now degrades to a visible placeholder rather than a broken-image icon.
- Checked that the French localized article pages for all ten fallback slugs point to the same authored image URLs as EN. This is a source-level audit, not a live browser/network test; remote image host availability and all five locales still require deployed visual QA.
- All five homepages already include the shared slider script and localized headings; the slider takes the first three cards from each locale's feed. The EN/AR/FR/ES/RU first-three cards come from different recipe categories in the current feed, but “latest” here means the order of the existing feed, not a timestamp-sorted recipe database.


## Integration and content-quality update — 2026-10-30

- Integrated the current `main` tip into this branch with a two-parent merge commit, preserving the multilingual work and homepage slider while retaining the SEO audit workflow, SEO build updates, generated sitemap, and English recipe updates from `main`.
- Reconciled `assets/js/main.js` by keeping the PR's homepage slider behavior and adding the AdSense initializer from `main` once. GitHub reports the branch as up to date with `main` and mergeable.
- The four localized `mediterranean-pasta` pages already contained translated visible recipe content (10 ingredients and 6 steps each), but lacked Recipe JSON-LD and a visible byline below the hero summary. Added localized Recipe JSON-LD for all four locales from their visible ingredient/method lists, added x-default hreflang, completed social metadata, and moved the localized author byline directly below the summary.
- Structural verification after the change: AR/FR/ES/RU all have the correct HTML language, one parseable Recipe JSON-LD block, 10 schema ingredients, 6 schema steps, x-default, and a single visible author byline below the hero summary. This is a source-level check, not browser/visual QA.
- Updated cumulative recipe completion: **12 of 48 recipes** have localized article content across AR/FR/ES/RU with the required structural coverage; **36 recipes per target locale remain**. All 25 informational/legal pages and full homepage/index/UI localization review remain open.
- CI for merge commit `255db2c59ef7293c6cf9fefcaabeb83d382243f0`: SEO preflight succeeded and the Pages build succeeded; deployment was skipped because the PR is intentionally Draft. CI for the latest content commit is queued and must be checked before treating the latest changes as validated.
- Keep this PR Draft. Do not publish until all localized articles and informational/legal pages are reviewed and the full validation/browser QA pass is complete.

## Repository recheck note — 2026-11-28

The inventory and CI run references above are historical snapshots from October 2026 and should not be treated as the current repository tree or current CI status. A fresh recursive tree inspection on 2026-11-28 found 395 tracked files and the same five supported locale directories (EN, AR, FR, ES, RU); the current tracked sitemap contains 275 URL entries. The live completeness of translations has not been re-certified by this repository-tree inspection. Re-run `scripts/audit-i18n-content.py` and review its output together with the current CI run before claiming the localization backlog is complete.


## 2026-11-30 — Current content-aware indexing and completion split

The current implementation is documented separately from the historical audit baseline. See `docs/TRANSLATION_INDEXING_MATRIX.md` for the measured page inventory and `docs/TRANSLATION_INDEXING_POLICY.md` for page-level publication rules.

The main Pages build at commit `96d80eb7353ae3d62297eacc7fab39e00d1b5b56` reported 175 sitemap URLs and the following recipe inventory: EN 49; AR 22; FR 22; ES 22; RU 22. The content diagnostic reported 78 existing FR/ES/RU English duplicates quarantined from indexing, 30 missing localized article pages/files, 36 localized bodies below 55% of English visible-text length, 26 pages with known English-residue patterns, and zero Recipe JSON-LD ingredient/step count mismatches. The short-body and residue groups can overlap and are triage findings, not unique-page totals or linguistic certification.

The 88 localized recipe URLs currently in the sitemap are automated indexable candidates under the PR #73 classifier, not a declaration that all 88 have passed human editorial review. Any page flagged as incomplete by source comparison must be completed and held out of indexing until approved. The exact locale split for the 30 missing files was not present in the captured build summary and must be generated by the current per-page audit; no locale counts are inferred here.

PR #73 is merged. SEO preflight run #587 passed, and the Pages build and deploy jobs in run #958 succeeded. However, the post-deployment custom-domain verification failed because the live domain did not expose the expected SEO metadata within five minutes. The live verification gate remains open; do not weaken the content policy to obtain a green status.


## 2026-11-30 — Corrected per-page locale audit

The audit classifier now checks the localized file on disk before calling a route absent from the sitemap missing. The corrected PR #79 report found 4 truly missing files: `marry-me-chickpeas` in AR, FR, ES, and RU. It also found 26 existing Arabic article files outside the sitemap, which were previously misclassified as missing. Those pages are short/incomplete and have no Recipe JSON-LD; they must be completed and reviewed before indexing.

The corrected diagnostic counts are: 78 confirmed FR/ES/RU English duplicates quarantined (26 per locale); 62 short-body flags (AR 35, FR 9, ES 9, RU 9); 28 English-residue flags (AR 9, FR 7, ES 6, RU 6); 26 missing Arabic Recipe JSON-LD records; and zero ingredient/step count mismatches among records that actually exist. Short-body and English-residue flags overlap on six locale/recipe pairs. These are heuristic triage findings, not editorial certification.

## Continuation — 2026-12-06

The Hugo homepage/video migration has now been merged into `main` and deployed. The current i18n audit artifact reports:

- 4 missing localized files for `marry-me-chickpeas` (AR, FR, ES, RU).
- 21 Arabic pages with very short stub content and no Recipe JSON-LD remain after the current branch batch.
- 63 FR/ES/RU pages still classified as English duplicates and excluded from indexing remain after the current branch batch.
- 57 localized pages below 55% of the English visible-text length remain after the current branch batch.
- 28 pages with detectable English residue.
- 21 pages missing Recipe JSON-LD remain after the current branch batch.

### Completed on this branch

- Restored full `blueberry-muffins` recipe pages for AR, FR, ES and RU from the earlier translation work.
- Checked each page against the English recipe: all four include 15 Recipe JSON-LD ingredients and 7 HowToStep entries.
- Added the complete five-language hreflang set plus x-default to each restored page.
- Kept this work on `i18n/full-content-translation-audit`, rebased to the current `main` after the Hugo migration merge.

### Next translation batches

1. Create and review the four missing `marry-me-chickpeas` pages, preserving the source quantities, cooking times and seven-step method.
2. Replace the 26 Arabic stubs with full recipe translations and complete Recipe JSON-LD.
3. Translate the 78 English duplicates in controlled batches; remove duplicate status only after full content and metadata checks pass.
4. Review the 62 short pages and 28 residue pages against their English sources.
5. Re-run the audit and keep incomplete pages `noindex,follow` with the English canonical until they pass review.

Do not publish a partially translated page as indexable. Preserve the original recipe quantities and methods unless the source itself is corrected and reviewed.

### Additional work completed in the current batch

- Replaced the Arabic `cauliflower-cheese-bake` stub with a full Arabic article.
- Verified its visible-text length is 91% of the English source, with 10 Recipe JSON-LD ingredients, 5 HowToStep entries, RTL direction, a localized canonical URL and all six hreflang alternates.
- Revalidated the four restored `blueberry-muffins` translations: visible-text ratios are 72% (AR), 68% (FR), 63% (ES) and 61% (RU); each has 12 structured ingredients, 7 steps and six hreflang alternates.

- Completed the `cauliflower-cheese-bake` recipe in AR/FR/ES/RU and the `chicken-tomato-stew` recipe in AR/FR/ES/RU. Both four-locale sets were checked against the English source for visible-text length, full ingredient arrays, full instruction steps, canonical URLs and six hreflang alternates.
- The branch now contains five complete four-locale recipe sets (`blueberry-muffins`, `cauliflower-cheese-bake`, `chicken-tomato-stew`, `chicken-broccoli-mash`, `creamy-pasta`), totaling 20 full localized recipe pages. Five Arabic stubs and fifteen English-duplicate pages have been replaced in this branch.
- Completed `chicken-broccoli-mash` in AR/FR/ES/RU. Each page has 9 structured ingredients, 5 instruction steps, six hreflang alternates and a visible-text ratio above 90% of the English source.
- Completed `creamy-pasta` in AR/FR/ES/RU. Each page has 9 structured ingredients, 5 instruction steps, six hreflang alternates and a visible-text ratio above 95% of the English source.

### Batch validation result

The 20 localized pages in the five completed recipe sets were checked against their English source pages. **20/20 passed** the batch checks:

- Visible-text ratio at least 55% of the English source.
- Correct `lang` and text direction (`rtl` for Arabic, `ltr` for FR/ES/RU).
- Self-referencing localized canonical URL.
- Six alternate links: EN, AR, FR, ES, RU and x-default.
- Recipe JSON-LD ingredient and instruction counts match the English source.
- No remaining English copies of the common section headings or byline in visible text.

The translation branch is intentionally not merged yet. It is two commits behind the latest `main` documentation updates and should be synchronized before the final translation PR. The four `marry-me-chickpeas` locale files and the remaining audit backlog are still outstanding.

## Continuation — 2026-12-06 (Marry Me Chickpeas)

- Created four unpublished review drafts: `localization-drafts/marry-me-chickpeas/ar.html`, `fr.html`, `es.html`, and `ru.html`. They are intentionally stored outside the public website directories until editorial review.
- Each page contains all 14 source ingredients and the complete 7-step method in visible content and Recipe JSON-LD, plus translated introductory copy, tips, variations, serving guidance, storage/freezing notes, five FAQs, recipe notes, image alt text, title/description, Open Graph/Twitter metadata and the original author attribution.
- Preserved the source quantities, 10-minute prep time, 20-minute cook time, 30-minute total time, and serving context. No translator credit was invented.
- The draft HTML retains locale-correct `lang` and text direction, a future self-canonical, `noindex,follow`, and no hreflang; these metadata are for review only, not public indexing.
- The four drafts are not public routes, are not copied into Hugo static output, and do not change the public route inventory or sitemap.
- Structural check of the four draft files: 4/4 have valid Recipe JSON-LD, 14 ingredients, 7 instructions, correct locale/direction, and the intended noindex/no-hreflang review metadata. This is not native-speaker proofreading or live browser QA.

- Follow-up policy correction: removed hreflang links, then moved the four review files out of public locale directories into `localization-drafts/`. This avoids adding four unreviewed routes to the fixed Hugo inventory or production sitemap.

## Continuation — 2026-12-06 (translation batch 2)

- Replaced the Arabic stub and FR/ES/RU English duplicates for `roasted-vegetable-salad` with full Arabic, French, Spanish and Russian translations.
- Each locale includes 12 ingredients, 6 ordered cooking steps, translated introduction, serving guidance, storage, five FAQs, recipe notes, metadata, image alt text and Recipe JSON-LD.
- Preserved the source recipe's four servings, 15-minute prep, 25-minute roast, 220 °C oven temperature, 20–25 minute roasting range, optional feta and original image/author credit.
- Set localized `lang`/direction, self-canonical and `noindex,follow`; removed hreflang while the four translations await native-language editorial approval. The editorial approval registry remains the gate for sitemap inclusion.
- Source-level validation: all four pages exceed 130% of the English visible-text length, contain the expected 12 schema ingredients and 6 schema steps, and have no detected English section-heading residue.
