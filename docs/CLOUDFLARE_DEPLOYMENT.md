# Cloudflare Pages deployment

The production Cloudflare Pages project is `mrecipes` and its source is this repository's `main` branch.

All repository paths must trigger production builds. Keep the Cloudflare Pages source path include filter set to `*` and the exclude filter empty; an empty include filter caused production pushes to be recorded as skipped with `path_config`, leaving the production deployment pinned to an old commit.

Cloudflare Pages production deployments must remain enabled for `main`. After changing the project source filters, verify that the latest production deployment is not skipped and that its `deployment_trigger.metadata.commit_hash` matches the current `main` commit.
