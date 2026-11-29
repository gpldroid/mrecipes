# MRecipes normalized Hugo recipe data model

## Purpose

Provide Hugo with one stable, locale-aware recipe record per existing recipe route while preserving every original HTML document and public URL. This is a migration model, not yet a replacement page design.

## Generation

`hugo-site/migrate_html_to_hugo.py` creates one JSON data file for each recipe route in the temporary build workspace:

`hugo-site/generated-data/recipes/<locale>/<slug>.json`

The directory is configured as Hugo's `dataDir` (`generated-data`). It is regenerated from the preserved site snapshot on every preview build and is not a manually maintained duplicate.

The corresponding Hugo content page stores a `recipe_key` such as `fr/beef-vegetable-stir-fry`. The `recipes/data.html` partial resolves that key through `.Site.Data.recipes`. The raw-document layout checks that the resolved record contains a name, ingredients, and instructions before emitting the unchanged source HTML.

## Record contract

- `slug`, `locale`, `url`, `canonical`: stable identity and route metadata.
- Schema.org fields when available: `name`, `description`, `image`, `author`, `datePublished`, `dateModified`, `prepTime`, `cookTime`, `totalTime`, `recipeYield`, `recipeCategory`, `recipeCuisine`, `keywords`, `recipeIngredient`, `recipeInstructions`, `nutrition`, `aggregateRating`, `video`, `inLanguage`.
- `recipeIngredient` is always a list of non-empty strings.
- `recipeInstructions` is always a list of `HowToStep` objects with position and text.
- `provenance.primary` records the main source (`schema-jsonld`, `ar-recipes.js`, or `html-content`).
- `provenance.fallbackFields` lists fields filled from existing page or renderer content.
- `provenance.normalizedJsonLdKeys` records translated non-standard JSON-LD keys normalized into Schema.org property names.

## Source precedence and safety

1. Existing Schema.org Recipe data is authoritative when populated.
2. The existing Arabic `ar-recipes.js` data fills only missing fields for Arabic routes.
3. Visible article sections fill only fields still missing, using the page's own locale.
4. Missing values such as preparation or cooking time are never guessed.

The original HTML body, canonical tags, hreflang links, JSON-LD scripts, JavaScript, CSS, and media are still emitted from the byte-preserved snapshot. The normalized data is an additional Hugo data layer only.

## Validation

The preview workflow requires:

- 241 recipe records and 241 locale/slug JSON files.
- All records to have names, ingredients, and instructions.
- Every content page's `recipe_key` to resolve successfully in Hugo.
- All 281 HTML output files to remain byte-for-byte identical to their source files.
