# MRecipes — Hugo page design and composition system

**Implementation branch:** `redesign/hugo-modular-page-system`  
**Scope:** shared visual composition for all five locales, with Hugo remaining the only production generator.

## Design direction

The shared visual direction is dark culinary editorial: near-black surfaces, restrained gold accents, high-quality food photography, clear typographic hierarchy, generous spacing, and subtle depth. The layout must remain responsive, keyboard accessible, and readable in English, Arabic (RTL), French, Spanish, and Russian.

## Page families and section order

### 1. Homepage

1. Editorial hero: localized headline, short introduction, primary browse action, featured food image.
2. Latest recipes: newest eligible recipes in a compact carousel or horizontal rail.
3. Featured recipes: curated cards, with no duplicate items from the latest section.
4. Browse by category: category links with recipe counts.
5. Browse by cuisine: cuisine discovery cards or links.
6. Quick and seasonal collections: selected editorial groups only when source data exists.
7. Popular recipes: ranked only when a reliable popularity signal exists; never fabricate ranking.
8. Newsletter / about block: render only when a working form or real destination is configured.

### 2. Recipe index and taxonomy pages

1. Page title and concise localized introduction.
2. Search and filter controls, with a no-JavaScript HTML fallback.
3. Category/cuisine navigation where applicable.
4. Consistent responsive recipe-card grid.
5. Pagination with crawlable previous/next links.
6. Empty state only when the collection is genuinely empty.

### 3. Recipe detail pages

1. Breadcrumbs and recipe title.
2. Hero image, author, timing, yield, and key recipe facts when verified.
3. Short introduction and jump-to-recipe action.
4. Ingredients and quantities.
5. Ordered preparation instructions.
6. Tested tips, substitutions, storage, and serving suggestions when present in source content.
7. Nutrition only when supported by the recipe data.
8. Related recipes selected by validated taxonomy, excluding the current recipe.
9. Print/share actions and visible attribution.

Recipe JSON-LD remains generated from normalized recipe data and must match the visible content. Never invent ratings, reviews, nutrition values, author credentials, or recipe testing claims.

### 4. Editorial and information pages

1. Page hero with title and optional summary.
2. Readable article column with a consistent heading hierarchy.
3. Optional table of contents for long pages.
4. Related links only when relevant.
5. Shared footer and navigation.

### 5. Video and media pages

1. Page title and introduction.
2. Featured video or media card.
3. Video collection grid.
4. Related recipes and transcript/description when available.
5. Native links and accessible playback controls.

## Hugo template and partial boundaries

The intended reusable structure is:

- `layouts/index.html`: homepage entry point.
- `layouts/_default/list.html`: recipe index and taxonomy list entry point.
- `layouts/_default/single.html`: editorial and recipe detail entry point.
- `layouts/partials/site/header.html` and `footer.html`: shared shell.
- `layouts/partials/home/hero.html`, `latest.html`, `featured.html`, `taxonomy.html`, `popular.html`, and `newsletter.html`: homepage sections.
- `layouts/partials/recipes/card.html`, `grid.html`, `facts.html`, `ingredients.html`, `instructions.html`, and `related.html`: reusable recipe components.
- `layouts/partials/content/page-hero.html`, `article-body.html`, and `toc.html`: editorial page components.
- `layouts/partials/video/card.html` and `grid.html`: video components.

The current production implementation deliberately preserves original editorial body fragments and verifies their hashes. Therefore, these partials must be introduced in controlled route batches; do not switch all 281 pages to new content templates in one unverified change.

## Implemented in this change

- Added `assets/css/hugo-page-system.css` as a shared composition layer for the current homepage, indexes, recipe details, static/editorial pages, and media grids.
- Loaded that stylesheet from the Hugo-managed shared document head, after the current brand/theme styles.
- Added responsive two/three-column card grids, stacked mobile layouts, consistent reading widths, form styling, article section hierarchy, media cards, focus states, and reduced-motion handling.
- Kept existing page body markup, content, route paths, metadata, canonical/hreflang, recipe JSON-LD, consent integrations, and source asset files unchanged.

## Safe migration sequence for actual content decomposition

1. Use the preserved source HTML as the content baseline and inventory the real sections per page family.
2. Convert one representative English homepage to Hugo partials in an isolated preview; compare visible content, links, image sources, metadata, and body semantics.
3. Add the equivalent localized homepage sections using locale-aware data and preserve Arabic RTL.
4. Convert one recipe index and one taxonomy page; verify search/filter/pagination behavior and crawlable links.
5. Convert one recipe detail page using the normalized Hugo recipe record; compare every visible ingredient/instruction and generated Recipe JSON-LD.
6. Convert static/editorial and video page families.
7. Expand by route batches only after HTML, SEO, accessibility, browser, and source-content parity checks pass.

## Release gates

- No direct production deployment from this branch.
- Do not modify the canonical domain, public paths, CNAME, sitemap policy, robots/canonical rules, hreflang, verification files, ads, analytics, consent behavior, or Supabase/YouTube integrations as part of the visual rollout.
- Preserve the five-language route inventory and the current content-hash gate until each migrated route has an explicit replacement parity check.
- Run the canonical Pages workflow and inspect its Hugo build, SEO preflight, browser regression, and deployment artifact checks before merge.
- Review desktop and mobile screenshots for EN/AR/FR/ES/RU, including long Arabic headings, RTL card order, image crops, keyboard focus, and reduced-motion behavior.

## First reusable-partial implementation — 2026-12-01

The first component batch is now wired into the isolated, noindex Hugo recipe-preview surface:

- `layouts/partials/content/page-hero.html`: shared localized page-title/intro structure.
- `layouts/partials/recipes/facts.html`: reusable recipe timing and yield facts.
- `layouts/partials/recipes/grid.html`: one responsive recipe-card grid used by both preview archive templates.
- `layouts/partials/home/section-heading.html`: reusable section heading used by the preview archive groups and ready for homepage sections.
- `layouts/partials/recipes/detail.html`: now composes the hero, facts, ingredients, instructions, nutrition, and attribution partials.

This is a safe pilot against the parallel noindex Hugo preview. It does not yet replace the 281 production source-body fragments or change production homepage markup. The production content-hash gate remains authoritative; homepage decomposition is the next separate preview task and must compare the full source HTML before rollout.
