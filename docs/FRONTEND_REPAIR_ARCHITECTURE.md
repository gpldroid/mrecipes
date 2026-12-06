# MRecipes Frontend Repair Architecture

## Production build contract

- Hugo is the only production static-site generator and the only engine that renders the site's HTML pages.
- The production Pages workflow installs Hugo, builds from `hugo-site/`, and deploys the resulting static artifact.
- Python and Node scripts may preprocess assets, validate content, or perform post-build URL compatibility checks; they must not generate a parallel set of site pages or introduce another static-site generator.
- Public HTML is not deployed from a second generator or a parallel hand-maintained build pipeline.
- `hugo-site/layouts/partials/site/render-document.html` is the shared document renderer. It composes the shared header, footer, design assets, and page body.
- The GitHub Pages path compatibility pass is a post-build URL transformation of the Hugo artifact; it is not a separate build system.

## Styling contract

The stylesheet responsibilities are intentionally separated:

1. `assets/css/main.css` provides the existing site-wide foundations and component behavior.
2. `assets/css/hugo-page-system.css` provides Hugo page composition and responsive page layouts.
3. `assets/css/mrecipes-gold-wave.css` is the sole visual identity layer: black/charcoal surfaces, gold accents, and the shared MRecipes Gold Wave look.

The shared Hugo partial `hugo-site/layouts/partials/site/design-assets.html` loads the page-system stylesheet followed by the Gold Wave stylesheet. Competing visual themes (`hugo-redesign.css`, `mrecipes-modern.css`, and `dark-gold.css`) have been retired and removed; the design validator rejects any future references to those names.

CSS assets are versioned by content hash during the Pages workflow so browsers do not retain stale styles after deployment.

## Shared components and localization

- Header and footer markup for Hugo-managed pages must be rendered through shared Hugo partials.
- Keep one source of truth for each interactive component. Compatibility entry points may delegate to the canonical component module, but must not duplicate its implementation.
- Preserve the five supported locales (English, Arabic, French, Spanish, and Russian).
- Arabic pages must retain `dir="rtl"`; layout rules should prefer logical CSS properties such as `margin-inline`, `padding-inline`, and `inset-inline`.

## GitHub Pages path compatibility

The same Hugo artifact must work at both:

- `https://mrecipes.online/`
- `https://gpldroid.github.io/mrecipes/`

The path transformation and browser regression tests must cover root pages, nested locale routes, CSS, JavaScript, images, and internal navigation. Do not introduce a second static-site generator to solve project-path differences.

## Required regression checks

Before merging frontend changes, the Pages workflow should:

- Build the site with Hugo.
- Verify one shared Hugo page-composition stylesheet and one Gold Wave theme stylesheet on every managed route.
- Reject links to the retired competing theme stylesheets.
- Verify exactly one Hugo-rendered header and footer shell per managed route.
- Run JavaScript syntax checks on the transformed artifact.
- Run Playwright smoke tests across all five locales, recipe pages, index pages, static pages, and video pages.
- Exercise mobile navigation and cookie-consent preferences.
- Check both the custom-domain and GitHub Pages project-path behavior.
- Check responsive layout at 320, 390, 768, 1024, and 1440 pixels, including Arabic RTL on mobile.

## Visual QA acceptance checklist

- No unintended horizontal overflow at mobile, tablet, and desktop widths.
- Header, navigation, search, recipe cards, content panels, and footer use consistent Gold Wave styling.
- Text remains readable and images preserve their aspect ratios.
- Arabic layout and text direction remain correct.
- No duplicate header/footer, missing local assets, failed internal navigation, or uncaught browser errors.
