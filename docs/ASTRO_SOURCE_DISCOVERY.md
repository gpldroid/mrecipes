# Astro source discovery — MRecipes

**Checked:** 2026-11-28  
**Target site:** `mrecipes.online`  
**Target repository:** `gpldroid/mrecipes`

## Result

The actual Astro source for **MRecipes** has not yet been located.

The inspected `gpldroid/mrecipes` repository has no Astro configuration or `.astro` source files in its `main` tree, and the reviewed branch inventory contains no Astro-named branch. The tracked website is the existing static HTML/CSS/JavaScript implementation.

A separate repository, `gpldroid/mseo`, does contain Astro-named development branches (including `feat/astro-all-pages`). However, inspection of its `astro.config.mjs` and `package.json` identifies it as **FastSEO**, configured for `https://fastseo.site`, not MRecipes. Its current `main` branch is a Hugo FastSEO project. It is therefore not a valid source to copy into MRecipes and must not be imported as the MRecipes Astro implementation.

## Safety decision

- Do not copy the FastSEO Astro branches into MRecipes.
- Do not rename or rebrand FastSEO files as MRecipes.
- Do not infer an Astro implementation from the current static HTML site.
- Preserve the current MRecipes production implementation and its custom domain unchanged.
- Continue preparing a lossless MRecipes content/asset inventory so the Hugo implementation can be built when the source and route requirements are settled.

## Inventory artifact

`migration/content-manifest.json` records the tracked files at the audited MRecipes working commit, including each HTML path, inferred locale/page category, file size, and Git blob SHA. It also records all tracked paths and the tree/commit identifiers used to generate the inventory.

The inventory contains 397 tracked files: 282 HTML files (62 in the default English path group and 55 in each of Arabic, French, Spanish, and Russian), plus 70 image/style/script/font assets. These are repository inventory counts, not a claim that all pages have passed semantic content-parity review.

## Required next action

Locate the MRecipes Astro source in the correct repository, branch, archive, or local project backup. Once identified:

1. Record its repository/ref/commit and preserve an immutable source snapshot.
2. Verify its site identity and configured production domain are MRecipes, not another project.
3. Compare its pages, routes, assets, languages, and runtime behavior with `migration/content-manifest.json`.
4. Add it as a separate Astro implementation without replacing the current production site.
5. Build the independent Hugo copy from the MRecipes content inventory and define the shared engine-switch route map only after both versions exist.

No production files, Pages settings, CNAME, or live routing were changed by this source-discovery step.
