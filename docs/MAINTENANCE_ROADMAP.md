# MRecipes — Hugo completion roadmap

**Audit date:** 2026-11-29  
**Production engine:** Hugo 0.152.2  
**Production branch:** `main`  
**Production domain:** https://mrecipes.online/

This document is the current authoritative work queue. Older migration notes and changelog entries are historical evidence; they must not override the current status below.

## Verified architecture and production state

- PR #48 merged the source-faithful Hugo inventory and production workflow.
- PR #50 merged the taxonomy inventory artifact; it is retained as a 14-day CI artifact and is not published to visitors.
- PR #51 merged as `02cdbdfcccd62ccd681c0b82a8d3cf95ebc6a9cc`: all 281 Hugo-managed public HTML routes now render through `native-document` or `native-recipe` layouts.
- PR #52 merged as `ac50ee51c04af7ff1687890a10cba63b32f7be39`: implementation documentation and CI success messaging were synchronized with the native-layout rollout.
- The Google Search Console verification HTML remains a static file outside the 281 Hugo-managed routes.
- The build validates 241 normalized recipe records and generated Recipe JSON-LD, with no recipe-data warnings on the recorded successful runs.
- Five locale editions are represented: English, Arabic, French, Spanish, and Russian. Arabic pages preserve RTL direction.
- Existing public paths, canonical URLs, hreflang, CNAME, sitemap policy, ads/analytics integrations, verification files, CSS, JavaScript, and editorial body fragments are preserved by the current release design.
- The Hugo layouts own the document shell. The original editorial body is retained as HTML content inside generated Hugo pages and is checked with per-route body/main hashes. This is a deliberate fidelity-preserving step; it is not yet a full editorial conversion of every body section into Markdown or reusable Hugo partials.
- The original root HTML files remain the upstream content source synchronized into the Hugo project during CI. The build/deploy engine is Hugo, but a future content-authoring migration would move the source of truth into reviewed Hugo content/data files.

## Confirmed successful checks

- PR #51 checks passed: immutable baseline, SEO preflight, isolated Hugo preview, and production artifact build.
- The post-merge production run for PR #51, [46273791481](https://github.com/gpldroid/mrecipes/actions/runs/46273791481), completed successfully with Hugo build and GitHub Pages deployment.
- PR #52 checks passed on head `a0eff8f2d6f4fe68f6aca6dd1b662b2a3a8e14e6`: baseline, SEO preflight, isolated Hugo preview, and Pages build.
- The production workflow triggered by PR #52 merge is [46274123175](https://github.com/gpldroid/mrecipes/actions/runs/46274123175); its final deployment result must be checked before release status is updated.
- Taxonomy inventory artifact from the successful main build is available in [run 46273791481](https://github.com/gpldroid/mrecipes/actions/runs/46273791481). Its source inventory reports 48 category labels and 25 cuisine labels across normalized recipe records. These are raw source terms, not approved public URL groups.

## Remaining acceptance gates

### 1. Production deployment and live HTTP verification

- [ ] Confirm the latest main Pages build and deploy jobs both succeed after PR #52.
- [ ] Verify `https://mrecipes.online/`, all locale homepages, a recipe page per locale, an information page, and video pages return the expected HTTP status and content.
- [ ] Verify `/robots.txt`, `/sitemap.xml`, CSS, JavaScript, and representative images.
- [ ] Confirm canonical and hreflang values resolve to the intended custom domain and that the GitHub Pages project URL also behaves correctly.

**Known limitation:** direct retrieval of the custom domain was unavailable in the current web inspection environment. That is not evidence that the website is down; an independent browser/HTTP check remains required.

### 2. Browser and interaction regression

- [ ] Run the Playwright browser regression against the Hugo-built artifact for all five locales, recipe pages, indexes, information pages, and video pages.
- [ ] Verify responsive navigation, language selector, search, cookie consent and preferences, recipe filters/pagination, print/share, and video behavior.
- [ ] Verify consent gating for analytics and advertising, and static fallback behavior when optional Supabase or YouTube configuration is unavailable.
- [ ] Check keyboard navigation, visible focus, accessible names, and critical browser-console errors.

The Playwright test and Pages-workflow integration are being added in the current QA branch. They are not considered merged until their pull request checks pass and the request is merged.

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

- [ ] Confirm the responsive-image workflow's rebase-before-push fix succeeds on a fresh run.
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
