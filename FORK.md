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

- `backend/requirements.txt` is what the images and CI install. It is a uv lock generated from
  `backend/requirements.in`; the command is at the top of the lock. Don't generate it from the
  Pipfile: that is upstream's, and still lists packages we dropped as abandoned (authy,
  django-jstemplate, django-settings-export, ipdb, jsonfield, nplusone, oauth2client,
  pushbullet.py, requests-toolbelt, six). After merging an upstream release, copy any package
  upstream added to its Pipfile into `requirements.in`, regenerate the lock, and check that the
  merge didn't bring back an import of a dropped one.
- `ml_api/requirements.fork.lock` (our image) is hash-locked; upstream's own ML image files
  are not built here and Renovate leaves them alone.
- `website/package.json` uses Yarn `resolutions` to swap Docusaurus's abandoned `file-loader`,
  `url-loader` and `@svgr/webpack` for our `@unabandoned` forks. Drop an entry once Docusaurus
  stops asking for that package.
  The other entries (`css-what`, `parse5`, `serialize-javascript`, `tinypool`, `uuid`,
  `websocket-driver`) lift build tools past security advisories their parents' version ranges
  still hold them under. Drop each one once its parents ask for a fixed version.
