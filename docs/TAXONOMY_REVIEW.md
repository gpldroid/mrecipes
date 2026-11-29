# MRecipes taxonomy source review

**Review date:** 2026-11-29  
**Source artifact:** `mrecipes-taxonomy-inventory`  
**Workflow run:** [46273791481](https://github.com/gpldroid/mrecipes/actions/runs/46267013327)  
**Artifact ID:** `15314589939` (retained until 2026-12-13)  
**Source records:** 241 normalized recipes

## Decision

**Do not enable public Hugo taxonomy routes yet.** The inventory is reproducible and source-faithful, but its values are not yet a safe public navigation taxonomy. Keep `disableKinds = ["taxonomy", "term", "RSS"]` unchanged.

This is a deliberate hold, not a failed Hugo migration. All 281 managed public HTML routes already render through native Hugo document layouts. Existing public URLs and canonical/hreflang behavior must remain unchanged.

## Inventory findings

| Field | Distinct source labels | Recipe records carrying at least one value | Records without a value |
|---|---:|---:|---:|
| `recipeCategory` | 48 | 229 / 241 | 12 |
| `recipeCuisine` | 25 | 137 / 241 | 104 |

Counts are based only on explicit source values. A recipe may appear under more than one value, so counts per label are not additive unique-recipe totals.

### Category labels (48)

| Source label | Records |
|---|---:|
| Almuerzo y cena | 1 |
| baking | 8 |
| breakfast | 15 |
| Cena | 2 |
| Chicken Dinner | 4 |
| Desayuno | 2 |
| dessert | 7 |
| dinner | 63 |
| Déjeuner et dîner | 1 |
| Dîner | 2 |
| Italian-inspired dinner | 1 |
| lunch | 12 |
| Lunch and dinner | 1 |
| Pasta Dinner | 1 |
| Petit-déjeuner | 2 |
| Plat de pâtes | 1 |
| Plato de pasta | 1 |
| Postre | 1 |
| salad | 8 |
| side dish | 12 |
| snack | 8 |
| soup | 12 |
| Vegetarian Dinner | 5 |
| Vegetarian Lunch | 4 |
| Десерт | 1 |
| Завтрак | 2 |
| Обед и ужин | 1 |
| Основное блюдо из пасты | 1 |
| Ужин | 2 |
| أطباق جانبية | 1 |
| الأطباق الجانبية | 1 |
| الحلوى | 1 |
| الخبز والحلويات | 4 |
| السلطات | 1 |
| الشوربات | 3 |
| العشاء | 17 |
| الغداء | 2 |
| الغداء والعشاء | 1 |
| الفطور | 4 |
| المأكولات البحرية | 1 |
| المعكرونة | 2 |
| الوجبات الخفيفة | 1 |
| حلويات | 1 |
| سلطات | 2 |
| طبق معكرونة رئيسي | 1 |
| عشاء مستوحى من المطبخ الإيطالي | 1 |
| فطور | 2 |
| نباتي | 2 |

### Cuisine labels (25)

| Source label | Records |
|---|---:|
| Asian-inspired | 5 |
| Breakfast | 5 |
| Cocina casera | 2 |
| Comfort food | 5 |
| Cuisine maison | 2 |
| Everyday cooking | 5 |
| Family favorite | 5 |
| Home baking | 1 |
| Home cooking | 66 |
| Italian-inspired | 5 |
| Japanese-inspired | 5 |
| Mediterranean-inspired | 6 |
| mediterránea | 1 |
| Mexican-inspired | 4 |
| méditerranéenne | 1 |
| North African-inspired | 4 |
| Pâtisserie maison | 1 |
| Repostería casera | 1 |
| Tropical-inspired | 5 |
| Домашняя выпечка | 1 |
| Домашняя кухня | 2 |
| средиземноморская | 1 |
| متوسطي | 1 |
| مخبوزات منزلية | 1 |
| مطبخ منزلي | 2 |

## Quality issues that block public taxonomy output

1. **Mixed locale labels:** the same or similar concepts appear in English, Arabic, French, Spanish, and Russian, but no verified translation-key map is present in the inventory.
2. **Inconsistent granularity:** category values mix meal types (breakfast/dinner), dish types (soup/salad), dietary concepts (vegetarian), and editorial phrases.
3. **Field contamination:** cuisine values include non-cuisine concepts such as `Breakfast`, `Home cooking`, `Family favorite`, and `Comfort food`.
4. **Near-duplicates:** casing, accents, and translations create separate values (for example `mediterránea`, `méditerranéenne`, `средиземноморская`, and `متوسطي`).
5. **Incomplete coverage:** 12 records have no explicit category and 104 have no explicit cuisine. Do not infer missing classifications.
6. **SEO risk:** publishing these raw values would create fragmented, thin, or misleading archive pages and could alter crawl/index behavior.

## Safe next steps

- Keep the source-faithful inventory and its provenance in CI; do not edit generated recipe JSON to force taxonomy completeness.
- Prepare a separately reviewed, locale-aware taxonomy mapping only when editorially approved. Preserve the original source value and record every normalization decision.
- Require explicit mapping for each public term, a minimum-content rule, localized labels, stable slugs, canonical/hreflang rules, and sitemap inclusion policy before enabling Hugo taxonomy output.
- Add automated checks for duplicate normalized keys, unmapped source labels, empty archive pages, route collisions, and preservation of every existing public URL.
- Until those gates pass, retain the current route contract and leave taxonomy/term output disabled.

## Scope and preservation

This review changes no recipe, source HTML, image, public route, canonical, hreflang, sitemap, CNAME, analytics, advertising, verification file, or production Hugo configuration.
