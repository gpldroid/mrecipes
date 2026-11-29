# MRecipes — project architecture and maintenance guide

**Last verified:** 2026-11-29  
**Baseline:** `main` audited 2026-11-29 00:43 UTC (pre-doc update `a5560563e7f580e0f564f2bcbca99c4e135bc678`)

## 1. Current system at a glance

MRecipes retains its original multi-page HTML as the editorial/content source. Hugo now manages the route inventory and builds the production artifact through a byte-preserving compatibility layout. Shared CSS and browser JavaScript continue to provide navigation, search, recipe listing, consent management, advertising/analytics loading, and optional integrations. GitHub Actions prepares the public source files, builds with Hugo, validates route parity, and deploys the Hugo output to GitHub Pages.

No Astro source was found in the reviewed repository/branches. Per owner approval, Astro discovery is skipped; the original static site is not mislabeled as Astro.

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
| Hugo page inventory and compatibility rendering | `hugo-site/` |
| Public file synchronization before build | `scripts/sync-site-to-hugo.py` |
| Production deployment | `.github/workflows/pages.yml` (Hugo output) |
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

The production workflow is `.github/workflows/pages.yml`. It runs on pushes to `main`, pull requests targeting `main`, and manual dispatch. It prepares the original public files, then syncs them into the Hugo source snapshot, generates Hugo content and normalized recipe data, builds the `public/` artifact, validates every compatibility route against its source SHA-256, and deploys that artifact on non-PR events. It retains write permissions because some preparation steps persist imported photo references and sitemap changes.

The current production workflow expects `YOUTUBE_API_KEY` for non-PR builds. The Pages environment deploy is separate from validation: only a successful deploy job and live URL checks confirm publication. The latest audited production deployment is run [46206585230](https://github.com/gpldroid/mrecipes/actions/runs/46206585230).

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

## 7. Hugo production architecture and Astro decision

The production site is now built by Hugo. The original public HTML remains the editorial source and is synchronized into Hugo during the Pages workflow after SEO and asset preparation.

- Hugo manages the page inventory and emits the original HTML through a byte-preserving compatibility layout.
- The existing CSS, JavaScript, metadata, structured data, locale routing, canonical URLs, hreflang, sitemap, robots rules, and CNAME are retained.
- Native Hugo recipe cards, detail sections, image handling, and Recipe JSON-LD are built and validated in a CI-only review output. The Pages workflow removes `/__hugo-native/` from the production artifact before upload; those templates have not yet replaced the original public recipe bodies.
- The owner approved skipping Astro discovery because no genuine Astro source was found. The original static website is not Astro, and no misleading Astro/Hugo switcher is shipped.
- Reopen the switcher scope only if an independently buildable Astro project is later supplied.

### Production deployment record

PR #40 was merged as `7492cda761f11e72156e2691c0628bf4e27621de`. GitHub Actions run [46206585230](https://github.com/gpldroid/mrecipes/actions/runs/46206585230) built the Hugo artifact, validated all 281 original HTML routes and 241 recipe records, uploaded the artifact, and reported a successful GitHub Pages deployment. The repository CNAME remains `mrecipes.online`.

### Ongoing acceptance sequence

1. Visually review the native recipe preview in all five locales and on mobile/desktop.
2. Test navigation, search, consent, recipe enhancements, video pages, Supabase fallback, and critical assets on the deployed Hugo site.
3. Replace original compatibility HTML with native Hugo templates only after content, accessibility, metadata, structured-data, and behavior parity passes.
4. Keep canonical/hreflang/sitemap and rollback checks in every production release.
5. Add an engine switcher only if a real Astro implementation becomes available.


## 8. Latest maintenance audit — 2026-11-29

- PR #40 is merged; production build/deploy run 46206585230 succeeded.
- Hugo production route/data validation is green: 281/281 original HTML routes and 241/241 recipe records.
- The separate responsive-image workflow generated image variants but failed while pushing its commit due to a non-fast-forward race. The workflow is being hardened to rebase onto the latest `main` before pushing.
- The current Pages workflow independently generates responsive images during its production build, so this auxiliary workflow failure did not block the successful Pages deployment.
- No Astro project files are present. Astro/Hugo switching remains deferred by owner decision.
- See `docs/MAINTENANCE_ROADMAP.md` for the next ordered QA gates and `docs/HUGO_IMPLEMENTATION_STATUS.md` for the implementation record.


## Production route isolation — 2026-11-29

The native Hugo template review surface is a CI-only output. The production Pages workflow validates all review pages and cards, then removes `public/__hugo-native/` before uploading the site artifact. The shared header no longer links to that internal path. This keeps the review implementation available to maintainers without exposing it on `mrecipes.online`.
