# MRecipes maintenance and release runbook

## Project facts

- Production domain: https://mrecipes.online/
- Default branch: `main`
- Hugo work: `hugo-site/`
- Production workflow: `.github/workflows/pages.yml`
- Hugo validation workflow: `.github/workflows/hugo-preview.yml`
- SEO workflow: `.github/workflows/seo-audit.yml`
- Locales: `en`, `ar`, `fr`, `es`, `ru`
- Public route contract: English `/recipes/<slug>.html`; localized `/<locale>/article/<slug>.html`; locale homepages `/<locale>/`.

## Source-of-truth rules

1. Edit public content in the current root website source, not in `hugo-site/static/`.
2. `hugo-site/static/` is a preserved baseline and a CI working snapshot. The sync script refreshes it from the prepared root website before Hugo builds.
3. Edit reusable Hugo layouts/partials only under `hugo-site/layouts/`.
4. Recipe data is regenerated from the visible HTML, JSON-LD and existing Arabic renderer data. Do not hand-edit generated JSON.
5. Never commit generated secrets such as `assets/js/youtube-config.js`.
6. Keep image licenses/credits and author attribution with their assets/content.

## Local validation

Use Python 3 and Hugo Extended 0.152.2:

```bash
python3 scripts/sync-site-to-hugo.py
python3 hugo-site/migrate_html_to_hugo.py
hugo --source hugo-site --destination ../public --cleanDestinationDir
python3 scripts/validate-i18n.py
python3 scripts/validate-recipe-structured-data.py
python3 scripts/seo_audit.py
```

The sync command overwrites the local `hugo-site/static/` working snapshot. Inspect `git status --short` afterward and do not commit snapshot churn unless deliberately updating the canonical baseline.

## Pull request acceptance

- Hugo build completes without warnings/errors.
- All 281 HTML source routes are emitted and pass SHA-256 parity when still on compatibility layout.
- All 241 recipe records have a name, non-empty ingredients, and non-empty instructions.
- Native preview index and all native detail preview pages exist; they remain `noindex,nofollow`.
- SEO preflight, link/asset validation, sitemap checks, and JavaScript syntax checks pass.
- Review the diff for unintended edits to root content, CNAME, sitemap, robots, verification HTML, and secrets.

## Release procedure

1. Open a PR from a feature branch into `main`.
2. Wait for Hugo, Pages build validation, and SEO checks to pass on the exact PR head SHA.
3. Review the final changed-file list and ensure no secrets or generated snapshot churn is included.
4. Merge only after the checks are green.
5. Confirm the Pages deploy workflow (not just the build job) succeeds.
6. Verify live `/`, `/recipes.html`, one recipe per locale, `/sitemap.xml`, `/robots.txt`, `/CNAME` behavior, and core CSS/JS/images.
7. Confirm canonical and hreflang tags still point to the intended production URLs.

## Rollback

If the deployment has a route, content, SEO, or runtime regression, revert the deployment integration commit on `main` and let the Pages workflow redeploy the previous build. Do not change DNS or remove CNAME. Keep the Hugo branch/PR for diagnosis and fix forward separately.

## Astro and switcher status

No Astro project was found in the reviewed repository. Per owner approval, Astro discovery is skipped and no fake Astro selector is shipped. The engine switcher remains deferred unless a genuine Astro implementation is later supplied.
