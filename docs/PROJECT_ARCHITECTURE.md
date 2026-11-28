# MRecipes — project architecture and maintenance guide

**Last verified:** 2026-11-28  
**Baseline:** `main` at `f01183938f7df7eaf6e32641dadf9a10c01a511f`

## 1. Current system at a glance

MRecipes is currently a static multi-page website. HTML pages are stored directly in the repository. Shared CSS and browser JavaScript provide navigation, search, recipe listing, consent management, advertising/analytics loading, and optional integrations. GitHub Actions validates and deploys the repository to GitHub Pages.

There is no evidence in the current baseline of Astro, Hugo, a Node package manifest, or a framework-generated source/build directory.

## 2. Canonical source-of-truth locations

| Concern | Current source |
|---|---|
| Production homepage | `index.html` |
| English recipe directory | `recipes.html` |
| English recipe articles | `recipes/*.html` |
| Localized pages/articles | `ar/`, `fr/`, `es/`, `ru/` |
| Information/legal pages | `pages/` and localized equivalents |
| Shared styles | `assets/css/` |
| Shared browser behavior | `assets/js/` |
| Shared translation catalogs | `i18n/locales/*.json` |
| Locale route contract | `i18n/config.json` |
| Supabase schema and RLS | `supabase/schema.sql` |
| SEO/image automation | `scripts/` |
| Production deployment | `.github/workflows/pages.yml` |
| SEO checks | `.github/workflows/seo-audit.yml` |
| Responsive image generation | `.github/workflows/generate-responsive-images.yml` |
| Image/source attribution | `assets/images/**/README.md`, `ATTRIBUTION.md`, source manifests |

## 3. Routing contract — preserve unless a migration map is approved

- English homepage: `/`
- Localized homepage: `/<locale>/`
- English recipe directory: `/recipes.html`
- Localized recipe directory: `/<locale>/recipes.html`
- English recipe: `/recipes/<slug>.html`
- Localized recipe: `/<locale>/article/<slug>.html`
- English information page: `/pages/<slug>.html`
- Localized information page: `/<locale>/pages/<slug>.html`

Supported locales are `en`, `ar`, `fr`, `es`, and `ru`. English is the default. Arabic is RTL; the other current locales are LTR. `i18n/config.json` and `scripts/validate-i18n.py` encode important parts of this contract.

## 4. Runtime and integration boundaries

### Browser JavaScript
Shared files under `assets/js/` are loaded by the static pages. The migration must preserve selectors/data attributes and load order relied upon by the scripts, including header/footer mounting points, recipe-card attributes, search fields, pagination, and consent events. Do not assume that copying CSS alone recreates the application behavior.

### Consent, analytics, and advertising
Analytics and AdSense initialization are consent-dependent. Preserve default-denied behavior, consent categories, event names, and the ability to reopen preferences. Regression tests must cover first visit, accept/reject, preference changes, and navigation between localized pages.

### Supabase
The repository contains a schema for recipes and moderated comments with row-level security. Static recipe content must continue to render if Supabase is not configured or unavailable. Browser clients may use only public publishable/anon credentials. Never expose service-role or secret credentials.

### YouTube and image processing
The Pages build creates a generated YouTube browser config from a GitHub secret. Image workflows import/derive image assets and may commit generated changes. Preserve licensing/attribution records and ensure generated secret configuration never enters Git.

## 5. Build and deployment contract

The production workflow is `.github/workflows/pages.yml`. It runs on pushes to `main`, pull requests targeting `main`, and manual dispatch. It currently has write permissions because some build steps persist imported photo references and sitemap changes. Any refactor must deliberately decide whether to retain that behavior or move generated content into a separate controlled process.

The current production workflow expects `YOUTUBE_API_KEY` for non-PR builds. The Pages environment deploy is separate from static validation: only a successful deploy job and a live URL check confirm publication.

## 6. Change safety rules

1. Work on a feature/migration branch; do not develop directly on `main`.
2. Preserve the original file tree and Git history.
3. Avoid bulk HTML rewrites without reviewing a complete diff.
4. Preserve public paths, canonical URLs, hreflang, JSON-LD, sitemap, robots rules, and custom-domain settings.
5. Preserve content, locale direction, author attribution, image licensing, and consent behavior.
6. Keep optional backend integrations optional; static content remains the fallback.
7. Never put secrets in tracked files or public browser bundles.
8. Run all validators and inspect generated diffs before creating a PR.
9. Do not merge or switch production hosting until explicit parity acceptance and rollback are ready.

## 7. Astro + Hugo parallel architecture

The required end state is two independent implementations, not a one-way migration:

- Preserve the original Astro project as a complete, independently buildable website.
- Create a separate Hugo project and copy the complete website content into it: recipes, information/legal pages, all five locales, images, metadata, structured data, author credits, attribution, and required runtime behavior.
- Keep the two implementations independent. Shared data or assets are acceptable only through a deliberate, lossless shared contract.
- Implement one consistent visitor-facing switcher in both versions. It must preserve locale and equivalent page/recipe through a verified route map, with a safe localized fallback where no counterpart exists.
- Serve both implementations under the same public domain only after choosing and testing a routing design compatible with the actual hosting platform.

### Source-discovery blocker

The inspected baseline `main` is static HTML/CSS/JavaScript; no Astro source files or configuration were found in that tree, and no Astro-named branch was found in the branch inventory reviewed on 2026-11-28. The static site must not be mislabeled as Astro. Locate the real Astro source repository, branch, or archive and preserve it before implementation proceeds.

### Implementation sequence

1. Locate and snapshot Astro source; verify its build.
2. Produce a complete content/route/asset/functionality manifest from the current site and Astro source.
3. Create Hugo independently and port/copy the full content with no omissions.
4. Validate content, routes, metadata, structured data, assets, and behavior in both builds.
5. Implement and test the shared engine switcher and route mapping.
6. Approve same-domain routing, canonical/hreflang/sitemap policy, preview isolation, and rollback.
7. Only then request approval for public exposure. Keep production unchanged before that approval.

The detailed acceptance gates and safeguards are maintained in `docs/ASTRO_HUGO_MIGRATION_PLAN.md`.
