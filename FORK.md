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
- `ML_API_ALLOWED_HOSTS` (comma-separated `host` or `host:port`) is required: `/p/` downloads
  images from those hosts only, follows no redirects, and refuses every image when it is
  not set (`ml_api/image_url.py`). `docker-compose.yml` and the chart set it to the web
  service. Bambuddy and other standalone users set it to where their snapshots are.

Run it on 127.0.0.1 or a private network with `ML_API_TOKEN` set.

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
updates automerge once CI is green. For the frontend, CI also signs in and opens the main pages
in a browser, uploads G-code, sends a JusPrin message and prints on a simulated OctoPrint printer and watches its live video (`frontend/tests/`).

- `backend/requirements.txt` is what the images and CI install. It is a uv lock generated from
  `backend/requirements.in`; the command is at the top of the lock. Don't generate it from the
  Pipfile: that is upstream's, and still lists packages we dropped as abandoned (authy, backoff,
  channels, channels-redis, django-channels-presence, django-cors-headers, django-extensions,
  django-jstemplate, django-settings-export, ipdb, jsonfield, nplusone, oauth2client,
  pushbullet.py, requests-toolbelt, six). After merging an upstream release, copy any package
  upstream added to its Pipfile into `requirements.in`, regenerate the lock, and check that the
  merge didn't bring back an import of a dropped one.
- The backend has its own websocket code, `backend/lib/websockets`, in place of `channels` and
  `channels-redis`, and its own `backend/channels_presence` in place of
  `django-channels-presence`: all three went more than a year without a release. In code merged
  from upstream, import consumers and routing from `lib.websockets`, and turn
  `async_to_sync(self.channel_layer.group_send)(...)` into `group_send(...)` (the same for
  `group_add` and `group_discard`).
- The backend runs on the newest Django; upstream stays on 5.2. Django 6.1 needs PostgreSQL 15 or
  newer. After merging an upstream release, run the tests with `-W default` and look for
  `RemovedInDjango` warnings. The `EMAIL_*` settings give one today: they work until Django
  2028, and stay because upstream uses them.
- `frontend/` builds with Vite instead of upstream's Vue CLI 4, which is abandoned.
  `backend/app/templatetags/vue.py` loads the result, or the Vite dev server when
  `WEBPACK_LOADER_ENABLED` is true, so `django-webpack-loader` is gone too. In code merged from
  upstream, turn `:src="require('@static/x')"` into `src="@static/x"`, and `require` with a
  computed path into `import.meta.glob`.
- `frontend/` is on Vue 3, `bootstrap-vue-next` and Bootstrap 5; upstream is on Vue 2,
  `bootstrap-vue` and Bootstrap 4. Frontend changes merged from upstream have to be ported by
  hand, in the Vue files and in the Bootstrap classes of `backend/app/templates` (`ml-2` is
  `ms-2`, `data-toggle` is `data-bs-toggle`). The Django pages have no jQuery any more.
- The templates and the bundle checked in under `frontend/builds` have to match. After a change
  to how the frontend is built or loaded, run `npm ci && npm run build` in `frontend/` and
  commit the result.
- `ml_api/requirements.fork.lock` (our image) is hash-locked; upstream's own ML image files
  are not built here and Renovate leaves them alone.
- `website/package.json` uses Yarn `resolutions` to swap abandoned packages that Docusaurus pulls in
  for our `@unabandoned` forks: `file-loader`, `url-loader`, `null-loader`, `@svgr/webpack`, `serve-static`,
  `readable-stream`, `events`, `xml-js`, `prism-react-renderer` and `@mdx-js/react`. Drop an entry
  once nothing asks for that package.
  `send` and `color-convert` also have forks, but Express 4 needs `send.mime` and `ansi-styles` 4
  needs a CommonJS `color-convert`, which the forks dropped.
  The other entries (`css-what`, `parse5`, `serialize-javascript`, `tinypool`, `uuid`,
  `websocket-driver`) lift build tools past security advisories their parents' version ranges
  still hold them under. Drop each one once its parents ask for a fixed version.
  `domutils` points at `website/shims/domutils`: the fixed version 4, plus the type checks it dropped,
  which the HTML parsers under Docusaurus still import. Drop it, and the folder, once they all ask for `domutils` 4.
