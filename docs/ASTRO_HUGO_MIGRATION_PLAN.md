# Astro + Hugo — parallel implementations and shared appearance switch

**Status:** HUGO PRODUCTION BUILD DEPLOYED — NATIVE TEMPLATE QA CONTINUES  
**Reviewed:** 2026-11-28  
**Production branch:** `main` — preserve unchanged during implementation  
**Working branch:** `migration/hugo-parallel`  
**Backup branch:** `backup/pre-hugo-migration-2026-11-28`  
**Production domain:** `mrecipes.online`

## 1. Owner-approved scope decision

The owner explicitly approved skipping the Astro source-discovery step if no Astro implementation could be found and proceeding with Hugo. The reviewed repository and branch inventory contain no Astro project. Therefore this plan now tracks the Hugo implementation of the existing static website. It does not claim that the static source is Astro, does not fabricate an Astro project, and does not claim a working Astro/Hugo switcher. Reopen the dual-engine portion only if a genuine Astro source is supplied.

## 2. Historical objective

This project is **not** moving from Astro to Hugo and is **not** replacing one website with another.

The required result is two complete, independent website implementations:

1. **Astro version:** preserve the original Astro source, content, configuration, routes, assets, and behavior. It remains buildable and usable as its own implementation.
2. **Hugo version:** create a separate Hugo project and copy the complete website content into it, including every recipe, information/legal page, translation, image, author credit, metadata field, structured-data block, and required front-end behavior.
3. **Shared appearance/engine switch:** provide a common visitor-facing control to switch between Astro and Hugo. Where an equivalent page exists, preserve the visitor's locale and current page/recipe. Provide a safe fallback when it does not.
4. **One public domain:** make both versions available through `mrecipes.online` using an explicit routing design. The current production site must remain intact throughout development and validation.

The switch changes the rendered implementation/appearance, not the site's content identity or language.

## 3. Verified repository baseline and source discovery

The inspected `main` tree is a static HTML/CSS/JavaScript website. The reviewed tree did not contain `astro.config.*`, `.astro` files, a Node package manifest/lockfile, Hugo configuration, or Hugo content/layout directories. No Astro-named branch was found in the branch inventory reviewed on 2026-11-28.

This is a source-discovery issue, not a reason to abandon the Astro + Hugo requirement. The actual Astro project may be in another repository, branch, archive, or local copy.

**Do not treat the existing static website as Astro. Do not reconstruct or replace the Astro version without first locating its source or obtaining an explicit decision from the owner.**

The currently tracked site remains an important content and behavior reference. Its baseline includes five locales (English, Arabic, French, Spanish, Russian) and 275 sitemap URLs.

## 4. Non-negotiable safeguards

- Keep the original Astro source intact and independently buildable.
- Keep the existing production website, root paths, custom domain, and current deployment unchanged during prototype work.
- Build Hugo in a separate project directory and isolated preview deployment.
- Do not use generated output from Astro as Hugo's source of truth; copy/migrate the underlying content and assets into Hugo-managed source files.
- Preserve all existing public URL semantics unless a complete, tested route mapping and redirect plan is approved.
- Preserve image licensing/attribution, author credits, recipe quantities/instructions, locale direction, metadata, JSON-LD, consent behavior, and optional integrations.
- Never copy secrets into source files or public bundles.
- Do not expose the switcher until both implementations pass content, route, behavior, and accessibility parity checks.
- Do not publish two indexable copies without an explicit canonical/indexing strategy.

## 5. Full content and functionality inventory

Before porting, generate a machine-readable manifest for every existing page and asset. It must record:

- source path, current public URL, page type, locale, language direction;
- title, description, canonical, hreflang, robots directives;
- headings, full body content, author/byline and image alt text;
- images, asset dependencies, attribution/licensing records;
- Recipe, Organization, and WebSite structured data;
- recipe ingredients, quantities, yield, times, and instructions;
- internal links, external links, redirects, query-string behavior;
- JavaScript selectors, data attributes, events, and runtime dependencies;
- sitemap inclusion and indexability.

Also inventory shared CSS/JS, search/navigation, recipe listing, consent, analytics/advertising, YouTube integration, Supabase schema/RLS and fallback behavior, image workflows, and GitHub Actions.

The initial route baseline to map includes:
- English home: `/`
- localized home: `/<locale>/`
- English recipe index: `/recipes.html`
- localized recipe index: `/<locale>/recipes.html`
- English recipe: `/recipes/<slug>.html`
- localized recipe: `/<locale>/article/<slug>.html`
- English information page: `/pages/<slug>.html`
- localized information page: `/<locale>/pages/<slug>.html`

The 275 URLs in the current sitemap must each receive a deliberate mapping or documented exception.

## 6. Target project structure

Keep the two engines separate and recognizable, for example:

```text
/
├── astro-site/                 # original Astro source, preserved
├── hugo-site/                  # new independent Hugo implementation
├── shared/                     # only deliberately shared data/assets/contracts
├── migration/
│   ├── route-map.json          # source URL ↔ Astro ↔ Hugo mapping
│   └── content-manifest.json   # audited content inventory
└── .github/workflows/          # independent validation/build/preview workflows
```

This is a target design, not a claim that these directories already exist. Final placement must be adapted after the actual Astro source is located and its current structure is inspected.

Content should be represented in Hugo-native content/data structures. Preserve original editorial text and locale relationships; avoid lossy HTML-to-Markdown conversion. If raw HTML is required for fidelity, use it deliberately and validate its output.

## 7. Deferred dual-engine switcher

The switcher must be a shared, consistent visitor-facing component available in both implementations. It must:

- clearly identify the two choices (Astro and Hugo);
- retain locale and current page/recipe when the equivalent route exists;
- use an explicit, tested route map rather than guessing slugs;
- fall back to the corresponding localized homepage or recipe index if no equivalent exists;
- preserve accessibility, keyboard operation, focus visibility, and screen-reader labels;
- avoid loops, broken links, and accidental language changes;
- remember the visitor's choice only if persistence is privacy-compatible and does not override an explicit later choice.

The switcher must not be a superficial theme toggle that only changes CSS while leaving the engine unchanged. It selects the parallel implementation.

## 8. Same-domain routing and SEO

The same-domain requirement needs a deliberate deployment design. Possible patterns include path namespaces, reverse-proxy routing, or a controlled primary/alternate route scheme. Choose only after reviewing GitHub Pages constraints and the actual hosting arrangement. GitHub Pages alone may not provide the routing flexibility needed for arbitrary engine selection under identical paths.

During development, Hugo must use a separate preview target and remain out of the production sitemap. Do not change the root `CNAME`, Pages settings, or production deployment workflow during this stage.

Before public release:
- decide which implementation owns each canonical URL, or define a valid alternate-version policy;
- ensure hreflang links only true localized equivalents;
- prevent preview URLs from being indexed;
- generate and validate the correct sitemap(s);
- test redirects and deep links;
- ensure the same-domain switch does not create duplicate or contradictory canonical tags.

## 8. Acceptance gates

### Gate A — locate and preserve Astro
- [ ] Locate the actual Astro source repository/branch/archive.
- [ ] Record its source commit and preserve an untouched snapshot.
- [ ] Confirm it builds independently.
- [ ] Inventory the current production content, routes, assets, integrations, and behavior.

### Gate B — build the independent Hugo copy
- [ ] Create a separate Hugo project without overwriting Astro or production.
- [ ] Copy all site content and assets with locale and attribution relationships intact.
- [ ] Map every current sitemap URL.
- [ ] Build all five locales and validate RTL/LTR behavior.
- [ ] Reproduce metadata, structured data, navigation, search, consent, and required integrations.
- [ ] Confirm Hugo output is reproducible and independently deployable.

### Gate C — parity and shared switcher
- [ ] Compare every page against the content manifest.
- [ ] Test recipe data and structured data equivalence.
- [ ] Test all route mappings and safe fallbacks.
- [ ] Implement the same switcher behavior in both versions.
- [ ] Test desktop, mobile, keyboard, screen readers, and language preservation.

### Gate D — same-domain release readiness
- [ ] Confirm the hosting/routing design can serve both implementations on the same domain.
- [ ] Approve canonical, hreflang, robots, and sitemap policy.
- [ ] Validate all deep links, assets, redirects, and query behavior.
- [ ] Test rollback to the unchanged production implementation.
- [ ] Obtain explicit approval before exposing the switcher or changing production routing.

## 9. Work already completed

- [x] Reviewed the current `main` recursive tree and key deployment/configuration files.
- [x] Created `migration/content-manifest.json` from the working-branch Git tree: 397 tracked files, 282 HTML files, five locale groups, and 70 image/style/script/font assets.
- [x] Documented source discovery in `docs/ASTRO_SOURCE_DISCOVERY.md`; verified that Astro branches in `gpldroid/mseo` belong to FastSEO (`fastseo.site`) and are not MRecipes source.
- [x] Confirmed the inspected `main` baseline is static HTML/CSS/JavaScript, not Astro or Hugo.
- [x] Created backup branch `backup/pre-hugo-migration-2026-11-28`.
- [x] Created isolated working branch `migration/hugo-parallel`.
- [x] Generate the content/route/asset manifest for the existing site.
- [x] Implement the Hugo compatibility build and deploy it without changing public routes.
- [ ] Review native Hugo recipe templates and progressively replace compatibility pages after parity checks.
- [ ] Reopen Astro discovery and the shared switcher only if a genuine Astro source is supplied.

## 10. Rollback

The Hugo compatibility build is now deployed through GitHub Pages. The backup branch preserves the reviewed baseline. If the deployment regresses, revert the Hugo deployment integration commit and let the Pages workflow redeploy the prior build. Do not force-push production or change DNS/CNAME manually.


## Current implementation record (2026-11-29)

- Hugo project and content inventory are present under `hugo-site/`.
- CI extracts and validates 241 normalized recipe records and compares 281 HTML routes byte-for-byte.
- Native recipe templates are available on a noindex review surface; they have not replaced the original public page bodies.
- Hugo compatibility build is deployed to GitHub Pages; production run 46206585230 succeeded and public routes/content remain unchanged.
- Astro discovery and the visible engine switcher are deferred by explicit owner decision; do not represent either as completed.


## 11. Current-state clarification — 2026-11-29

Hugo is now the production build engine: PR #40 was merged as `7492cda761f11e72156e2691c0628bf4e27621de`, and Pages run 46206585230 completed successfully. This does not mean the native Hugo recipe theme has replaced the existing page markup: production still uses the byte-preserving compatibility layout, while native recipe templates remain a noindex review surface.

The owner-approved scope is Hugo completion. Astro source discovery remains skipped; there is no Astro app in this repository, and no Astro/Hugo switcher is implemented. The historical dual-engine objective above is retained as project history, not as a current acceptance requirement. The active QA and maintenance gates are listed in `docs/MAINTENANCE_ROADMAP.md`.
