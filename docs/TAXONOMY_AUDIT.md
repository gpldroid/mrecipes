# MRecipes taxonomy source audit

**Audit date:** 2026-11-29  
**Source:** `mrecipes-taxonomy-inventory` artifact from Pages run [46274123175](https://github.com/gpldroid/mrecipes/actions/runs/46274123175)  
**Recipe records reviewed:** 241

## Inventory

| Source field | Distinct labels | Total recipe memberships | Single-recipe labels |
|---|---:|---:|---:|
| `recipeCategory` | 48 | 229 | 21 |
| `recipeCuisine` | 25 | 137 | 9 |

Locale distribution of category memberships:

- English: 49
- Arabic: 48
- Spanish: 44
- French: 44
- Russian: 44

Locale distribution of cuisine memberships:

- English: 31
- Arabic: 13
- Spanish: 31
- French: 31
- Russian: 31

The inventory is source-faithful: it includes only explicit category/cuisine values and records each term's recipe, locale, and original route provenance. It does not infer missing values.

## Findings

1. Category labels are not a controlled vocabulary. The inventory contains mixed-language equivalents (for example, dinner labels in English, Arabic, French, Spanish, and Russian), capitalization variants, broad meal groupings, and specific dish labels.
2. Cuisine labels are not consistently cuisine classifications. Alongside cuisine-like values such as Mediterranean-inspired, Mexican-inspired, and Japanese-inspired, the source includes generic editorial descriptors such as Home cooking, Comfort food, Family favorite, and Breakfast.
3. Many values have very low coverage: 21 category labels and 9 cuisine labels appear on only one recipe each.
4. Not every recipe has an explicit category or cuisine value. Membership counts are therefore lower than the 241 normalized recipe records.

## Decision

**Do not enable public taxonomy URLs yet.** Hugo taxonomy and term output must remain disabled.

Creating public category/cuisine pages from these raw values would fragment localized equivalents, expose inconsistent labels, and create thin or duplicate pages. It could also imply a taxonomy hierarchy that the source data does not support.

## Required work before any taxonomy URL proposal

- Define stable internal taxonomy IDs independent of display language.
- Create reviewed locale-specific display labels for each approved ID.
- Separate actual cuisines from meal types, dish types, and editorial descriptors.
- Decide which terms merit indexable landing pages based on useful recipe coverage and search intent.
- Map each approved term to its recipes and localized equivalents; preserve original source values and provenance.
- Specify canonical, hreflang, pagination, and sitemap behavior before enabling any Hugo taxonomy routes.
- Validate that every proposed landing page has unique, useful content and does not compete with recipe detail pages.

Until these gates are approved, keep the inventory as a CI review artifact only. Do not publish it as a public page or change existing recipe URLs, canonical tags, hreflang links, or sitemap policy.
