# TheTechNetwork fork

Only the ML API is built from this fork, as `ghcr.io/thetechnetwork/obico-ml-api`
(`ml_api/Containerfile.fork`, `.github/workflows/fork-ml-api-image.yml`). Bambuddy
uses it as its Obico failure-detection backend.

Changes from upstream:

- Python 3.14 with current dependencies from a hash-locked file
  (`ml_api/requirements.fork.lock`); newrelic dropped.
- Rootless (65534), catatonit as init, runs on a read-only root; model baked in and
  checksum-verified.
- Constant-time bearer-token check (`ml_api/auth.py`).
- Optional `ML_API_ALLOWED_HOSTS` (comma-separated `host` or `host:port`): `/p/` refuses
  image URLs on any other host (`ml_api/server.py`).

Run it on 127.0.0.1 or a private network with `ML_API_TOKEN` set: `/p/` fetches the URL
it is given.

## Tracking upstream

Our work lives on `main` (the default branch). `release` is left as upstream had it:
pushing to it would start upstream's own image workflows.

- `.github/workflows/upstream-watch.yml` checks daily and opens an issue when upstream
  publishes a release tag (`YYYY.M.D`) that `main` doesn't contain yet.
- To take it: `git fetch https://github.com/TheSpaghettiDetective/obico-server.git tag <ver>`,
  `git merge <ver>` on `main`, push. The image is then tagged `<ver>` as well as `rolling`
  and the short commit SHA.

## Dependencies

Renovate (shared `unabandoned/renovate-config` preset) keeps `main` current; non-major
updates automerge once CI is green. The frontend (Vue 2) is left out.

- `backend/requirements.txt` is what the images and CI install, and what Renovate updates.
  After merging an upstream release, regenerate both backend locks so they agree:
  `cd backend && pipenv lock --python 3.12 && pipenv requirements > requirements.txt`.
- `ml_api/requirements.fork.lock` (our image) is hash-locked; upstream's own ML image files
  are not built here and Renovate leaves them alone.
- `website/package.json` uses Yarn `resolutions` to swap Docusaurus's abandoned `file-loader`,
  `url-loader` and `@svgr/webpack` for our `@unabandoned` forks. Drop an entry once Docusaurus
  stops asking for that package.
