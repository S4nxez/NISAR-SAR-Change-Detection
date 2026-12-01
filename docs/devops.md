# DevOps

**Flow:** short-lived branch → PR to `develop` (green **CI**, a **PR preview** if it changes the frontend) → merge → **Develop** deploys the develop
stack → the **weekly merge** releases `develop` into `main` → **Build Images** and **Deploy** release production. The whole
pipeline, the develop stack, PR previews and rollback are described in [tools/ci/README.md](../tools/ci/README.md).

| Workflow | When | What it does |
|---|---|---|
| `ci.yml` | Every PR, and the validation stage of Build Images | On PRs, `scripts/check-tests-changed.sh` (code changes need test changes, see `AGENTS.md`). Frontend `node --check`, Prettier check and unit tests, worker Ruff + pytest, the tests of `tools/ci`, `mvn verify` (unit tests + Spotless check), starts the full stack with `compose.build.yml` and runs `scripts/smoke.sh` |
| `build.yml` (Build Images) | Push to `main`; called by Develop and PR preview | CI → images of the backend, the worker and the frontend on GHCR: `latest` (main), `develop` or `pr-<N>` |
| `deploy.yml` (Deploy) | After Build Images on `main`; called by Develop | Over Tailscale + SSH: marks the running version as known-good, copies `podman-compose.yml`, `Caddyfile`, `fixtures/` and `early-warning/` to the stack's checkout, `podman pull`, `podman-compose up` → smoke tests on the Pi and on the public URL → rolls back to the known-good images if anything failed |
| `develop.yml` | Push to `develop` | Build Images (`develop`) and Deploy to the develop stack |
| `preview.yml` | PR into `develop` that changes the frontend, or has the `preview` label | Build Images (`pr-<N>`) and `tools/ci/preview.sh` runs the PR next to the develop stack at `<develop URL>/pr-<N>/` |
| `preview-comment.yml` | A comment that says `preview` on a PR into `develop`, by someone with write access | Adds the `preview` label and runs `preview.yml` again, whatever the PR changes |
| `weekly-merge.yml`, `sync-main.yml` | Wednesdays 21:00 UTC; push to `main` | Release `develop` into `main`; merge `main` back into `develop` |

**Smoke tests:** `scripts/smoke.sh URL [seconds]` (CI): `/api/v1/health` says `"status":"ok"` (Spring, Flyway and MySQL are up, and a catalog was loaded from the data folder) and `/` serves the page. `tools/ci/smoke-test.sh [URL]` (Deploy, PR preview) checks the same plus every local asset of the page. Both only send GET requests and work locally too.

**Rollback:** automatic when a deployment fails (`tools/ci/rollback.sh restore`, to the last version that passed the smoke test, without pulling or building). By hand, on the Pi: `DEPLOY_DIR=/opt/NISAR-SAR-Change-Detection tools/ci/rollback.sh status|restore`. See [tools/ci/README.md](../tools/ci/README.md#rollback).

| Stack | Checkout on the Pi | Images | Caddy | Public URL (Tailscale Funnel) |
|---|---|---|---|---|
| Production | `/opt/NISAR-SAR-Change-Detection` | `latest` | `127.0.0.1:8089` | https://raspberrypi.tail0a4b52.ts.net/terra-pulse |
| Develop | `/opt/NISAR-SAR-Change-Detection-develop` | `develop` | `127.0.0.1:8090` | https://raspberrypi.tail0a4b52.ts.net/terra-pulse-dev |

**Local**
- `docker compose -f compose.dev.yml up -d`: MySQL (root/root, same as `application.properties`) and the frontend on http://localhost:5500, served from disk (reload to see edits) with `/api` proxied to the backend on the host's port 8080. Run the backend from the IDE or with `mvn spring-boot:run` in `server/`: it serves the API from `../fixtures/data` (env `RIVER_DATA_DIR`, `PORT`, `DEFAULT_AOI`, `CORS_ORIGINS` override it); `RIVER_SOURCE=pipeline` serves the worker's results from MySQL and the raster store instead, painting each layer image the first time it is asked for (`<raster dir>/images/`). With `WORKER_TOKEN` set, the worker API answers on http://localhost:8080/internal/worker (`api/worker-api.md`); with `EARTHDATA_TOKEN` it also stages NISAR passes. Raster bodies go to `server/rasters/` (git-ignored, `RIVER_RASTER_DIR` overrides it); `PIPELINE_SCHEDULE=false` keeps it from calling the external services.
- Full stack as in production: `mvn -f server/pom.xml -DskipTests package`, then `docker compose -f podman-compose.yml -f compose.build.yml up -d --build` → http://127.0.0.1:8089
- Everything at once on Windows: `make stack` (or `scripts/local-stack.ps1`, or the IntelliJ run configuration "Local stack" in `.run/`). It builds the jar, starts the full stack plus the `front` of `compose.dev.yml` on http://localhost:5500 (the frontend from disk, so a reload shows every edit, with `/api` proxied to :8089; open to other devices such as a phone on the tailnet), opens the browser and follows the backend logs. Stopping it runs `docker compose down`. `make up` instead runs MySQL, the backend and a hot-reloading frontend on their own (see [tools/dev/README.md](../tools/dev/README.md)).

**Formatting** (120 columns, LF line endings via `.gitattributes`, CRLF for the Windows scripts)
- Frontend: Prettier, version pinned in `frontend/package.json`. Server: Spotless with palantir-java-format (`server/pom.xml`). Worker: Ruff (`worker/pyproject.toml`), run from its virtualenv (`worker/README.md`).
- Once per clone: `npm --prefix frontend install`. It installs Prettier and enables `.githooks/pre-commit`, which formats the staged files on every commit.
- By hand: `npm --prefix frontend run format` and `mvn -f server/pom.xml spotless:apply`. CI rejects unformatted code.

**Team rules**
- Flyway migrations: claim a version number before creating one (`V8__` A, `V9__` B…). Never edit a merged migration: Flyway refuses to start on a checksum mismatch.
- Data: the backend reads the processing output read-only. A new study area is a new folder `aois/<id>/` in the data folder; no code or configuration change. A change to the files' or the API's shape follows CONTRACTS.md (contract, fixtures and all layers in one PR).
- The frontend uses relative URLs (`./api/...`): the app is served under `/terra-pulse/`, `/terra-pulse-dev/` and `/terra-pulse-dev/pr-<N>/`.
- Do not develop in the stacks' checkouts on the Pi (`/opt/NISAR-SAR-Change-Detection`, `/opt/NISAR-SAR-Change-Detection-develop`): Deploy replaces their stack files.

**Configuration:** secrets `CLIENT_ID`/`CLIENT_SECRET` (Tailscale OAuth client, tag `tag:ci`), `SSH_PRIVATE_KEY` (the Pi's deploy user) and `RELEASE_TOKEN` (weekly merge), and the variable `DEVELOP_PUBLIC_URL`. On the Pi, each stack's checkout has a `.env` next to `podman-compose.yml` with `MYSQL_ROOT_PASSWORD` and `WORKER_TOKEN` (the shared secret of the backend and the `worker` service; without it the worker API is off and the worker exits), plus the develop stack's `NISAR_IMAGE_TAG=develop`, `NISAR_HTTP_PORT=8090` and `NISAR_PR_PREVIEWS=true`. Where `/api/v1` reads from: `RIVER_SOURCE=files` (default: the folder `RIVER_DATA_HOST_DIR`, default the copied `./fixtures/data`) or `RIVER_SOURCE=pipeline` (the worker's results), which needs `EARTHDATA_TOKEN` (NASA Earthdata user token, to read NISAR products) and `PIPELINE_SCHEDULE=true` (the backend's recurring work: pass search, gauge, staging). **Every variable `podman-compose.yml` reads must be in the `.env`, even empty** (`DEFAULT_AOI=`, `EARTHDATA_TOKEN=`): the Pi's podman-compose 1.3 leaves `NAME: ${NAME:-default}` unexpanded when `NAME` is unset and the container gets the literal text. Deploy checks it before changing anything. Also: `DEFAULT_AOI`, `RIVER_EARLY_WARNING_HOST_DIR` (a folder outside the checkout with `aois/<id>/early_warning.json`, default the empty `./early-warning`). Raster bodies live on the `rasters` volume.
