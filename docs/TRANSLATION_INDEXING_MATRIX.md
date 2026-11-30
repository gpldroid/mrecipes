# MRecipes — Translation and indexing matrix

**Audit date:** 2026-11-30  
**Source of truth:** English recipe pages and five-locale public inventory on `main`.  
**Production renderer:** Hugo 0.170.1 / GitHub Pages.  
**Related implementation:** merged PR #73, `scripts/seo_locale_policy.py`.

## Why this matrix exists

A successful build, sitemap check, or green CI badge proves only that the tested technical rules passed. It does not prove that a recipe is fully translated, complete, accurate, or ready for search indexing.

This matrix deliberately separates:
1. URLs currently included in the sitemap by the automated content-aware policy.
2. Confirmed English duplicates and incomplete stubs that must stay out of the sitemap.
3. Missing or editorially suspect content that must be completed and reviewed before it can be considered publishable.

## Current observed inventory

The historical main Pages build (run #958, commit `96d80eb7353ae3d62297eacc7fab39e00d1b5b56`) reported the following sitemap recipe inventory:

| Locale | Recipe URLs in sitemap | Current interpretation |
|---|---:|---|
| English (EN) | 49 | Source recipe edition |
| Arabic (AR) | 22 | Automated indexable candidates; editorial review still required |
| French (FR) | 22 | Automated indexable candidates; editorial review still required |
| Spanish (ES) | 22 | Automated indexable candidates; editorial review still required |
| Russian (RU) | 22 | Automated indexable candidates; editorial review still required |
| **Total** | **137** | **49 source + 88 localized candidates** |

The original run #958 content diagnostic reported the following historical counts; the corrected per-page recheck below supersedes its missing-file and short-body classification:

| Finding | Count | Required action |
|---|---:|---|
| Existing FR/ES/RU pages substantially duplicated from English and correctly quarantined | 78 | Keep `noindex,follow`; complete the actual translation before reconsidering indexing |
| Missing localized article pages/files in the audited inventory | 30 | Create/complete from the English source before publishing |
| Localized bodies below 55% of the English visible-text length | 36 | Inspect each page against the source; restore omitted recipe sections and details |
| Localized pages with known English-residue patterns | 26 | Translate remaining English text in body, ingredients, headings, metadata, and schema |
| Recipe JSON-LD ingredient/step count mismatches | 0 | Structural count check passed; this does not certify semantic accuracy |

**Important:** the 36 short-body and 26 English-residue flags are diagnostic groups and may overlap. Do not add them together as unique pages. They are editorial triage signals, not proof of translation quality. The build log does not provide a verified per-locale split for the 30 missing files, so this matrix does not invent one.

The 88 localized sitemap URLs are automated indexable candidates under PR #73's current classifier, not editorially certified translations. Pages flagged by the content audit must be manually checked and, if incomplete, moved out of the index until corrected. The classifier's technical result must not override the editorial findings.

## Corrected per-page recheck — 2026-11-30 (PR #79)

The audit was corrected to inspect the localized file on disk before calling a route absent from the sitemap a missing file. This matters because a page can exist but be intentionally excluded from the sitemap while awaiting completion.

| Finding | AR | FR | ES | RU | Total |
|---|---:|---:|---:|---:|---:|
| Truly missing localized article files | 1 | 1 | 1 | 1 | 4 |
| Existing localized pages outside sitemap (not confirmed English duplicates) | 26 | 0 | 0 | 0 | 26 |
| Confirmed English duplicates quarantined with noindex + English canonical | 0 | 26 | 26 | 26 | 78 |
| Bodies below 55% of English visible-text length | 35 | 9 | 9 | 9 | 62 |
| Known English-residue patterns | 9 | 7 | 6 | 6 | 28 |
| Arabic Recipe JSON-LD served by shared runtime generator | 26 | 0 | 0 | 0 | 26 |
| Ingredient/step count mismatches where Recipe JSON-LD exists | 0 | 0 | 0 | 0 | 0 |

The four missing files are the same slug in each locale: `marry-me-chickpeas` (AR, FR, ES, RU). The 26 existing Arabic pages outside the sitemap are: `blueberry-muffins`, `cauliflower-cheese-bake`, `chicken-broccoli-mash`, `chicken-fried-rice`, `chicken-tomato-stew`, `creamy-pasta`, `creamy-tomato-tortellini-soup`, `crispy-baked-chicken-thighs`, `crispy-oven-potato-wedges`, `easy-chickpea-curry`, `easy-fudgy-brownies`, `easy-shakshuka`, `ground-beef-tacos`, `juicy-baked-chicken-breast`, `lemon-garlic-shrimp-pasta`, `lemon-herb-lentil-salad`, `marry-me-chicken`, `moist-banana-bread`, `no-bake-chocolate-oat-bars`, `one-pot-chicken-orzo`, `roasted-chickpea-bowl`, `roasted-vegetable-salad`, `scrambled-eggs-on-toast`, `spaghetti-pasta`, `stuffed-bell-peppers`, and `tomato-pasta-soup`. They must be reviewed and completed; their presence on disk does not make them indexable.

The short-body and English-residue groups overlap on six locale/recipe pairs: AR `roasted-red-pepper-hummus`, AR `roasted-vegetable-salad`, AR `scrambled-eggs-on-toast`, and `roasted-red-pepper-hummus` in FR, ES, and RU. These groups contain 84 distinct locale/recipe pairs in total. The 26 Arabic pages outside the sitemap do not contain an inline Recipe JSON-LD block because the shared `assets/js/ar-recipes.js` generator injects the Recipe node at runtime. The structured-data validator checks that generator's required fields. These pages should not be counted as missing schema solely because their JSON-LD is dynamic; their content and indexing eligibility still require completion review.

The full table is retained in the `mrecipes-page-level-i18n-audit` artifact from the PR #79 Pages validation run. These are automated triage findings, not linguistic approval.

## Page states

Use one explicit state for every locale/recipe pair:

- **Indexable candidate:** current classifier sees a complete localized body that differs materially from English. This is not final editorial approval.
- **Needs completion:** missing sections, abbreviated instructions, incomplete ingredient details, absent storage/serving/FAQ content where present in the source, or incomplete localized metadata/schema.
- **English duplicate:** localized route substantially reproduces English content; keep `noindex,follow` and canonicalize to the English recipe until translated.
- **Missing translation:** localized page/file is absent; create it from the English source and review before publication.
- **Editorially approved:** complete end-to-end comparison and native-language edit completed; only then can the page be treated as fully ready for indexing.

## Rules for sitemap and SEO metadata

- Only genuinely translated, complete pages may have `index,follow`, a self-referencing canonical, reciprocal hreflang alternates, and a sitemap entry.
- Incomplete stubs and English duplicates must use `noindex,follow`, must not appear in the sitemap, and must not publish hreflang alternates as if they were equivalent translations.
- Do not point an incomplete page's canonical to a translated page. For an English duplicate, the English canonical is appropriate; for a genuinely distinct but incomplete draft, prefer excluding it from public output, or use noindex while retaining a self-canonical if it must remain accessible for editorial review.
- Never create empty placeholder routes to make locale counts match.
- A page becomes indexable only after its own content is complete; do not wait for all five editions if an individual translation has already passed review.
- Keep URL paths, the `mrecipes.online` domain, Hugo architecture, and existing recipe data/metadata conventions unchanged unless a separate approved task requires otherwise.

## Recipe-by-recipe completion checklist

For every recipe and each of AR, FR, ES, RU, compare the localized page against its EN source:

1. Title, summary, description, headings, and full article sections.
2. Ingredient names, quantities, units, preparation notes, and every ingredient group.
3. All method steps in the correct order, with timings and temperatures preserved.
4. Tips, substitutions, storage, make-ahead, serving suggestions, and FAQs where present in the source.
5. Image alt text and visible captions.
6. Recipe JSON-LD: localized name/description/ingredients/instructions and consistency with visible content.
7. Canonical, hreflang, language/direction, and sitemap membership.
8. Native-language editorial review; machine translation or text-length similarity alone is insufficient.

## Verification record and release caveat

- PR #73 is merged and introduces the shared content-aware SEO classifier and cross-pipeline checks.
- SEO preflight run #587 passed.
- Pages build and deploy jobs in run #958 succeeded.
- The post-deployment custom-domain verification job in run #958 failed: the live domain did not expose the expected SEO metadata within its five-minute propagation window. This is a release-verification failure, not evidence that the content audit passed or that all translations are complete.
- Re-run live metadata and sitemap verification after propagation; do not weaken the content/indexing policy merely to turn the deployment check green.

## Next work

1. Generate a current per-page report from `scripts/audit-i18n-content.py` and reconcile it with `scripts/seo_locale_policy.py`.
2. Complete the four truly missing `marry-me-chickpeas` locale files and the 26 existing Arabic pages outside the sitemap.
3. Review and complete the 62 short-body and 28 English-residue findings; the two groups overlap on six locale/recipe pairs.
4. Rebuild and confirm that only complete localized pages are in the sitemap.
5. Complete the same source-to-translation review for localized homepages, recipe indexes, and all five information/legal pages.
6. Verify production metadata and all sitemap URLs after the Pages artifact is live.

