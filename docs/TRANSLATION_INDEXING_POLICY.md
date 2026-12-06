# MRecipes multilingual indexing policy

This policy applies to EN, AR, FR, ES, and RU. English is the source edition. It complements the content-aware route classifier introduced in PR #73; it does not replace editorial review.

## Separate technical validity from translation completeness

A successful Hugo build, CI workflow, HTML validator, sitemap parser, or SEO audit is not proof of a complete translation. These checks can validate structure and metadata, but only a page-by-page comparison with the English source can establish editorial completeness.

## Indexing eligibility

A localized recipe is eligible for indexing only when all of the following are true:

- Its full article body is translated, not merely its title, summary, metadata, or recipe name.
- All ingredient groups, quantities, preparation notes, and method steps are present and semantically faithful.
- Source sections such as tips, storage, make-ahead, serving suggestions, and FAQs are retained when present.
- Visible content and Recipe JSON-LD agree and are localized.
- Native-language editing has checked grammar, terminology, and natural phrasing.
- Canonical, hreflang, language/direction, and sitemap entries point to the correct equivalent page.

A machine classifier may identify obvious stubs or English duplicates, but it cannot certify a translation as editorially complete. Low text length and English residue are review triggers; a page with either finding must not be assumed complete merely because it passes a structural threshold.

## Required treatment by state

| State | Robots | Canonical | Sitemap | Hreflang |
|---|---|---|---|---|
| Complete and editorially approved | `index,follow` | Self | Include | Only real, equivalent approved pages |
| Incomplete but temporarily public for review | `noindex,follow` | Self unless it is a true duplicate | Exclude | Omit |
| English duplicate | `noindex,follow` | Matching English source | Exclude | Omit |
| Translated but awaiting native-language editorial approval | `noindex,follow` | Self | Exclude | Omit |
| Missing translation | No public placeholder | None | Exclude | Omit |

Do not block a public noindex review page in robots.txt; crawlers must be able to see the directive. Prefer keeping unpublished drafts out of the production artifact entirely.

## Editorial triage

The current audit flags are not interchangeable:

- Missing file: create the localized page from the full English source.
- English duplicate: translate the page; do not merely change metadata or language attributes.
- Short body: compare section-by-section and restore omitted content; do not pad with unrelated text.
- English residue: translate remaining fragments in visible HTML, ingredients, metadata, image text, and JSON-LD.
- Schema count mismatch: reconcile structured data with visible ingredients and instructions.
- Zero schema count mismatches does not prove that the quantities, wording, or method are accurate.

## Publication sequence

1. Complete the translation against the English source.
2. Check every section, ingredient, step, timing, and recipe-specific detail.
3. Localize metadata and Recipe JSON-LD.
4. Perform native-language editing.
5. Verify canonical, hreflang, robots, and sitemap behavior for that exact URL.
6. Build and inspect the Hugo output.
7. Index only the approved page; continue work on other languages independently.

The live status matrix and latest measured counts are maintained in `TRANSLATION_INDEXING_MATRIX.md`. The broader historical audit remains in `i18n-full-content-audit.md`.
