# MRecipes — Native Hugo content migration

## Execution boundary

All work for this migration is isolated to `feat/native-hugo-content-migration`. The production branch and GitHub Pages deployment are not changed by this work. No source HTML page is deleted as part of the migration branch preparation.

## URL preservation contract

- The approved route map in `migration/phase-2-route-map.json` is the source of truth for legacy public URLs.
- A route whose `publicPath` equals `targetHugoPermalink` remains at exactly the same URL; no redirect is required.
- If a future content-model change intentionally changes a URL, add a `from` → `to` entry to `migration/redirects.json`.
- Redirect sources must not collide with routes that remain live, and redirect chains/loops are rejected.
- `scripts/validate-legacy-urls.py` checks all 281 approved routes and the redirect contract. A dedicated GitHub Actions workflow runs it for pull requests and branch pushes.

## Native-content migration sequence

1. **Inventory and route contract** — freeze the 281-route inventory and make URL preservation/redirect requirements executable.
2. **Content-model extraction** — move recipe fields, localized text, image references, author/date metadata, and structured data into Hugo front matter and data files with provenance.
3. **Editorial body conversion** — convert safe semantic structures (headings, paragraphs, lists, links, quotes, tables) into Markdown. Keep genuinely interactive or complex HTML components as explicit Hugo partials/shortcodes, not opaque page-sized HTML fragments.
4. **Template rendering** — render each page family from Hugo layouts and reusable partials. Remove duplicated document shells from page content.
5. **Parity and accessibility** — compare visible text, image/link destinations, canonical/hreflang, JSON-LD, RTL/LTR, keyboard behavior, and mobile layouts against the source pages.
6. **Cutover gate** — only after every route passes parity and production smoke tests may the legacy HTML source be retired. That cutover requires separate approval.

## Current baseline and known limitation

The current generator creates Hugo Markdown content files, but the body portion is still mostly copied HTML. This is Hugo-managed content, not yet a complete conversion to semantic Markdown/Hugo components. The existing normalized recipe data is a useful extraction layer; it does not prove that all editorial sections have been converted.

The route map currently preserves the old public path for each managed page. The redirect contract therefore starts with an empty redirect list; this is intentional, not a missing migration task.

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

## Five-language recipe canary preflight

- Added `scripts/audit-recipe-canaries.py`, a read-only gate for the shared `apple-cinnamon-crumble-bars` recipe in EN, AR, FR, ES, and RU.
- The gate checks localized section headings, visible ingredient/instruction list parity against Schema.org Recipe JSON-LD, canonical URL retention, image presence, language/direction attributes, and unsupported complex elements inside the recipe article.
- All five locale checks passed. Each version contains 11 ingredients, 5 instruction steps, 6 editorial section headings, one article image, and one article link. Paragraph counts: EN 8; AR/FR/ES/RU 9. Arabic is RTL; the other four are LTR.
- The gate is part of the Hugo preview workflow. Full preview validation also passed on commit `ce561dfd66ed70bf562a79dd801d500a2226a1d0`: all 281 routes retained parity, all 241 recipe records were extracted (213 Schema.org records and 38 Arabic JS supplements), and there were zero recipe-data warnings.
- This is a preflight, not yet the Markdown conversion of recipe bodies. Public recipe pages and their source HTML remain unchanged. The next implementation slice is a sequence-preserving editorial block model for these five samples, keeping ingredient/instruction blocks structured and converting only safe editorial blocks to Markdown.
