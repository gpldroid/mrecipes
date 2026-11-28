# Astro + Hugo parallel-version migration plan

**Status:** PREPARATION / BLOCKED ON ASTRO SOURCE IDENTIFICATION  
**Reviewed:** 2026-11-28  
**Production branch:** `main` — do not modify for the prototype  
**Working branch:** `migration/hugo-parallel`  
**Backup branch:** `backup/pre-hugo-migration-2026-11-28`

## 1. Objective

Create and maintain two complete website implementations (Astro and Hugo), preserve the current public website and URLs, and eventually offer a safe switch between engines. The switch must preserve the visitor's locale and equivalent page/recipe where a corresponding route exists.

## 2. Verified blocker

The inspected repository baseline is static HTML/CSS/JavaScript. The recursive tree did not contain:
- `astro.config.*` or `.astro` files;
- `package.json` or a Node lockfile;
- Hugo config files such as `hugo.toml`, `hugo.yaml`, or `config.toml`;
- Hugo `content/` or `layouts/` directories.

No Astro-named branch was found in the branch inventory reviewed on 2026-11-28. Therefore, no Astro application has yet been copied or preserved by this migration. Do not label the current static website as Astro.

**Required prerequisite:** identify the Astro repository/branch/archive, or obtain explicit owner approval that the current static website is the only available source of truth and that Astro must be reconstructed separately.

## 3. Non-negotiable safeguards

- Never replace or force-push `main`.
- Keep the production custom domain `mrecipes.online`, root `CNAME`, Pages source, and production deployment workflow unchanged during prototype work.
- Keep the current live website as the rollback baseline.
- Do not rename existing public routes without a complete redirect and sitemap plan.
- Do not publish two indexable copies of the same content without an approved canonical/noindex strategy.
- Never copy credentials into the new source tree; preserve secret management and least privilege.
- Preserve image attribution/licensing and all original editorial content.

## 4. Inventory required before porting

Build a machine-readable manifest containing, for every page:
- source path and public URL;
- locale, language direction, title, description, canonical and hreflang set;
- page type (home, recipe index, recipe, legal/information, video/search, 404);
- headings, body content, author/byline, images and alt text;
- Recipe/Organization/WebSite JSON-LD and all visible/schema ingredient and instruction data;
- inbound/outbound internal links and asset dependencies;
- scripts/data attributes required for runtime behavior;
- indexability, sitemap inclusion, redirects and query-string behavior.

Also inventory:
- all shared CSS/JS and third-party scripts;
- Supabase tables/RLS and fallback behavior;
- cookie/analytics/advertising consent flows;
- YouTube integration and required secrets;
- image pipelines, generated derivatives, and attribution files;
- GitHub Actions, Pages environment, CNAME, robots and sitemap generation.

## 5. Target parallel architecture

The preferred initial proof of concept is an isolated Hugo build under a preview destination, not the production root. The current static production site remains untouched. The eventual Astro and Hugo builds should be independently reproducible from source, with shared content/data where feasible rather than maintaining two manually divergent copies.

The eventual switcher should:
- identify the current locale and page/recipe slug;
- map to the equivalent route in the other engine;
- fall back to that engine's localized homepage or recipe index when no exact equivalent exists;
- be accessible by keyboard and screen reader;
- never imply that a page exists when it does not;
- avoid sending visitors to a broken URL.

Do not add the switcher until both targets pass parity tests.

## 6. SEO and indexing policy

For the preview phase, keep the Hugo preview out of search indexing and prevent it from entering the production sitemap. Prefer a staging hostname or protected preview deployment over a public subdirectory when the hosting architecture makes that safer.

Before enabling public dual-version access, decide whether the versions are:
1. alternate implementations of identical content (one canonical/indexable version, the other noindex), or
2. deliberately separate user-facing versions with unique value and a carefully designed indexing policy.

Do not set cross-engine canonicals or hreflang automatically. Validate reciprocal hreflang only between true localized equivalents. Keep existing production canonicals unchanged until a cutover is explicitly approved.

## 7. Acceptance gates

### Gate A — source and baseline
- [ ] Astro source located and ownership/version identified, or owner approves reconstruction from current static baseline.
- [ ] Backup branch and production commit recorded.
- [ ] Full page/asset/route manifest generated.
- [ ] Current CI and live representative URLs pass baseline checks.

### Gate B — Hugo build
- [ ] Hugo project builds reproducibly in isolation.
- [ ] All locales and route patterns are mapped.
- [ ] All 275 current sitemap URLs have a deliberate mapping (or documented exclusion/redirect).
- [ ] Content, images, author attribution, metadata, structured data, and accessibility parity reviewed.
- [ ] Search, navigation, consent, ads/analytics, video, and Supabase fallback behavior tested.

### Gate C — Astro preservation and parity
- [ ] Astro source remains buildable and independently deployable.
- [ ] Both engines produce expected equivalent content and page behavior.
- [ ] Route switch mapping tested for every page class and locale.
- [ ] Missing equivalent routes have safe fallbacks.

### Gate D — preview, SEO, and release
- [ ] Preview deployment does not overwrite production or pollute production sitemap.
- [ ] Canonical/noindex/hreflang policy reviewed.
- [ ] Mobile, desktop, keyboard, accessibility, link, and performance checks pass.
- [ ] Production rollback procedure tested.
- [ ] Owner approves the final public switcher and release plan.

## 8. Current work completed

- [x] Reviewed current `main` recursive Git tree and key deployment/configuration files.
- [x] Confirmed current site is static HTML/CSS/JavaScript, not Astro or Hugo.
- [x] Created backup branch `backup/pre-hugo-migration-2026-11-28`.
- [x] Created isolated work branch `migration/hugo-parallel`.
- [ ] Locate the Astro source or obtain explicit approval to reconstruct it.
- [ ] Generate full route/content/asset manifest.
- [ ] Implement Hugo only after the prerequisite and inventory are complete.

## 9. Rollback

Until the public cutover is approved, rollback is simply to leave production `main` and the current GitHub Pages deployment unchanged. The backup branch points to the baseline commit recorded above. Never use a force push to restore production; use a reviewed revert or restore PR if production changes are ever introduced.
