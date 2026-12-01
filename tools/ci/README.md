# CI tooling

Files used by the GitHub Actions pipeline in `.github/workflows/`.

## Pipeline

```

Weekly merge (weekly-merge.yml, Wed 21:00 UTC): PR develop ─> main (squash) ─┐
push to main ────────────────────────────────────────────────────────────────┴─> Build Images (build.yml): ci ─> build (multi-arch images pushed to GHCR)
                                                                                                                         └─> Deploy (deploy.yml): mark the running version as known-good ─> deploy on the Pi
                                                                                                                                                  ─> post-deployment smoke test ─> rollback if anything failed
push to main ─> Sync main into develop (sync-main.yml): merges main back into develop, so the next release PR doesn't conflict
push to develop ─> Develop (develop.yml): the same Build Images (images tagged develop) and Deploy, to the develop stack on the Pi (QA)
pull request into develop ─> PR preview (preview.yml), if it changes the frontend or has the preview label: the same Build Images (images tagged pr-<N>), then preview.sh runs them next to the
                             develop stack, at <develop URL>/pr-<N>/, linked in a comment. Closing the pull request removes it
```

Every push to `develop` goes through the same pipeline, with the same workflows, to its own stack on the Raspberry Pi: developers QA it there
before the weekly merge releases it to production. See [Develop stack](#develop-stack). Before that, every pull request into `develop` that
changes the frontend gets its own preview, see [PR previews](#pr-previews).

Every Wednesday at 21:00 UTC `weekly-merge.yml` releases `develop` into `main` (it does nothing if `develop` has nothing new):
it opens a pull request, approves it as `github-actions[bot]` and squash merges it (`main` requires 1 approval and a linear history).
The merge is pushed with the `RELEASE_TOKEN` secret, so the push event fires Build Images and Deploy as for any other push to `main`.
If it fails (e.g. conflicts) the PR stays open and the next run reuses it. It can also be run by hand from the Actions tab.

Every push to `main` also runs `sync-main.yml`, which merges `main` back into `develop` so the next release PR starts from it:
with the `ours` strategy when `main` is a squash merge of `develop` (its tree is that of a `develop` commit), with a normal merge
otherwise (e.g. a hotfix pushed to `main`). It runs whoever pushed, so `develop` can also be released by hand: squash merge a PR
`develop` -> `main` from the GitHub UI. If the merge conflicts the job fails and `main` must be merged into `develop` by hand, with a
pull request into `develop` merged with a merge commit (a squash would not record `main` as merged and the release PR would conflict).

Setup: a fine-grained PAT of the repository owner for this repository with *Contents* and *Pull requests* read and write, stored
as the `RELEASE_TOKEN` repository secret, and *Settings → Actions → General → Allow GitHub Actions to create and approve pull requests*
enabled (for the approval).

`ci` is the pre-deployment validation stage: CI (`ci.yml`), the same workflow every pull request runs, called by Build Images.
`build` needs it and Deploy only runs when the whole Build Images workflow succeeds (Develop's deploy job only once its images job
succeeds), so if any check fails no image is pushed and the Raspberry Pi keeps running the current version. `build` reuses the backend jar
CI built and tested.

| Step | Fails when |
|---|---|
| Pull request - code changes come with tests | Pull requests only: `scripts/check-tests-changed.sh` finds code changed without its tests (see `AGENTS.md`) |
| Frontend - formatting, syntax check, unit tests | Prettier finds unformatted files, an ES module under `frontend/` has a syntax error (`node --check`, the frontend has no build step) or a test under `frontend/tests` fails (`node:test` with `jsdom`) |
| Worker - formatting, lint and unit tests | Ruff or a test under `worker/tests` fails (pytest, architecture rules included) |
| Deploy tools - rollback.sh, preview.sh, needs-preview.sh, comment-preview.sh and delete-pr-caches.sh tests | `test-rollback.sh`, `test-preview.sh`, `test-needs-preview.sh`, `test-comment-preview.sh` or `test-delete-pr-caches.sh` fails: `needs-preview.sh` no longer tells the pull requests that need a preview (tested on throwaway git repositories), `comment-preview.sh` starts previews it should not or not those it should (fake `gh`), `rollback.sh` no longer marks or restores the known-good images as it should, `preview.sh deploy` no longer starts a preview as it should (tested against fake `podman` and `podman-compose`, no container runs), or `delete-pr-caches.sh` deletes caches it should keep or keeps those of closed pull requests (tested against a fake `gh`, no network) |
| Backend - build, test and formatting | `mvn verify` fails: compilation errors, failing tests (every test under `server/src/test`) or unformatted Java (Spotless) |
| Stack - start | `podman-compose.yml` plus `compose.build.yml` is not a valid compose configuration, a `Containerfile` does not build or a container cannot start |
| Stack - smoke test | `scripts/smoke.sh` fails: `/api/v1/health` does not say `"status":"ok"` (Spring, Flyway, MySQL, the catalog of the fixtures) or `/` does not serve the page |

The stack check runs the production `podman-compose.yml` (services, env vars, healthcheck, `Caddyfile`, published port) with `docker compose`,
layered with `compose.build.yml` (images built from the commit), against a fresh database with throwaway credentials. The backend serves the
repository's fixtures (`fixtures/data`), and the worker starts with it and polls the backend's worker API.

### Worker

The `worker` service (`worker/`, see `api/worker-api.md`) leases jobs from the backend's internal worker API, judges the passes and posts the
results back. Its image is published as `nisar-sar-change-detection-processing`, the public GHCR package the Pi pulls without credentials
(built by Build Images for `latest` and `develop`, not for PR previews). It needs the same `WORKER_TOKEN` as the backend, from the stack's
`.env`: without it the worker API is off and the worker exits (and restarts). The backend serves `/api/v1` from the fixtures
(`RIVER_SOURCE=files`, the default) or from the worker's results (`RIVER_SOURCE=pipeline`, which needs `EARTHDATA_TOKEN` to stage NISAR
passes and `PIPELINE_SCHEDULE=true` for the recurring work): see `docs/devops.md`. `rollback.sh` only switches the backend and the
frontend: the worker keeps the deployed image.

## Post-deployment smoke test

Once Deploy has pulled the images and recreated the stack on the Raspberry Pi, it runs `smoke-test.sh` from the deployed commit on the Pi
(`ssh ... bash -s`), so the checks hit production itself: the new backend starts against the production database and its data, Caddy routes `/api/*`
and the frontend is served, then the same through the public URL. Deploy fails if any check fails, and rolls back to the version it replaced, see [Rollback](#rollback).

| Step | Fails when |
|---|---|
| Check the stack settings | A setting of the stack to deploy is not valid, or a stack other than production uses production's checkout, image tag or port ([Develop stack](#develop-stack)) |
| Check the stack on the Pi | The stack's checkout has no `podman-compose.yml` or `.env` (the develop stack is not set up yet), podman-compose leaves a variable of this commit's `podman-compose.yml` unexpanded with that `.env` (podman-compose 1.3 ignores the default of `NAME: ${NAME:-...}` when `NAME` is unset: define it in the `.env`, even empty), or a stack other than production would be deployed with less than 2 GB free on the Pi. Nothing has changed then |
| Stack files - podman-compose.yml and Caddyfile of this commit | The Pi can't be reached or the files can't be written. Copies the deployed commit's `podman-compose.yml` and `Caddyfile` into the stack's checkout when they differ (a notice says so), since nothing else updates it: a new service or volume would otherwise not be deployed. In production's checkout they may then show as modified. Nothing else has changed if it fails |
| Deploy | An image cannot be pulled or `podman-compose up` fails |
| Smoke test - deployed stack | `smoke-test.sh http://127.0.0.1:8089` (Caddy) fails on the Pi: the backend does not answer within 120 s (Spring initialization, Flyway migrations on the production data, database connection), Caddy does not route `/api/*`, or the page or one of its assets is not served |
| Smoke test - public URL | The same checks fail at `https://raspberrypi.tail0a4b52.ts.net/terra-pulse`, through Tailscale Funnel, as browsers reach the app (the frontend calls `./api/v1/...`, under the `/terra-pulse` prefix). Only runs once the stack passed, so the cause is in front of Caddy: the Funnel mapping (`tailscale serve status` on the Pi) or a URL that ignores the prefix, e.g. an absolute asset path |

## Rollback

Deploy keeps the version it replaces on the Pi, so that a failed deployment goes back to it without pulling or building anything: a rollback only
recreates the backend and frontend containers. `rollback.sh` does it, run on the Pi like the smoke test (below for production; the develop stack
does the same with its own tags, `develop` and `develop-known-good`, see [Develop stack](#develop-stack)):

1. **Before deploying**, Deploy smoke tests the running version (one attempt). If it passes, `rollback.sh mark` tags the images its backend and frontend
   containers run as `known-good`: `ghcr.io/s4nxez/nisar-sar-change-detection-{back,front}:known-good`, local tags on the Pi, never pushed.
   If it fails, the `known-good` images marked before stay, so they always are the last version that passed the smoke test before being replaced.
2. **If the deployment or a smoke test fails**, or the run is cancelled, `rollback.sh restore` runs once the logs are printed: it tags the `known-good`
   images as `latest`, the tag `podman-compose.yml` runs, removes the backend and frontend containers that don't run them and recreates them with
   `podman-compose up -d`, which also creates any other missing container of the stack (e.g. after a deployment stopped half-way). The smoke test then
   checks the restored version. The run still fails, as the deployment did, and a `Rollback` annotation says what production runs.

| Step | Fails when |
|---|---|
| Rollback - mark the running version as known-good | Never fails the run. A warning says when the running version was not marked (it fails the smoke test, or tagging failed): a failed deployment then rolls back to the `known-good` images marked before, if any |
| Rollback - restore the known-good version | There are no `known-good` images or `podman-compose.yml` can't be read (nothing is changed then), or a recreated container does not run its `known-good` image |
| Rollback - smoke test | The restored version fails the smoke test too: the problem is not in the application images (the database, Caddy, the Pi), fix it on the Pi |

Deployments run one at a time (concurrency group `deploy-production`), so a rollback never undoes another run's deployment.

What a rollback changes, and what not:

- Only the `backend` and `frontend` containers of this stack, found by their compose labels. MySQL keeps running with its `mysql_data` volume,
  Caddy keeps running (both are only created if missing), and no other container, volume, network or pod of the Pi is touched. Nothing is pulled or pruned.
- The database is not rolled back: what the failed version wrote, and the Flyway migrations it applied, stay. The `known-good` backend still starts,
  Flyway ignores migrations newer than its own (`*:future` by default), as long as migrations are backward compatible: add tables and columns, and drop
  or rename them in a later deployment, once no version that may be rolled back to uses them.
- `known-good` is one version back: the one the last deployment replaced. Going further back needs a revert on `main`, built and deployed by the pipeline.
- The restored version stays until the next deployment: push the fix, or a revert, to `main`. Re-running the failed Deploy run deploys the same images again.
- `podman image prune` keeps the `known-good` images, they are tagged. `podman image prune -a` and `podman system prune -a` delete them while no container uses them.

### Rolling back by hand

For a deployment that passed the smoke tests but is faulty, or when Deploy could not roll back (e.g. the runner lost the connection to the Pi).
Not while a Deploy run is in progress: the concurrency group only keeps Deploy runs apart.

```bash
# On the Pi. From another machine: ssh <pi> 'bash -s -- restore' < tools/ci/rollback.sh
cd /opt/NISAR-SAR-Change-Detection
tools/ci/rollback.sh status    # images the backend and frontend containers run, latest and known-good (read-only)
tools/ci/rollback.sh restore   # back to the known-good images
tools/ci/smoke-test.sh         # check the restored version
```

`rollback.sh` acts on the stack that runs from `DEPLOY_DIR` (default `/opt/NISAR-SAR-Change-Detection`, the production checkout, with its
`podman-compose.yml` and `.env`; another stack also needs its `NISAR_IMAGE_TAG`, see [Develop stack](#develop-stack)); the script itself can
come from any checkout that has it. If `restore` fails after removing containers, `latest`
already points to the `known-good` images: `podman-compose up -d` in `/opt/NISAR-SAR-Change-Detection` recreates them.
Without the script, the same by hand (it recreates the whole stack, as Deploy does; the database keeps its data):

```bash
cd /opt/NISAR-SAR-Change-Detection
for image in back front; do
  podman tag ghcr.io/s4nxez/nisar-sar-change-detection-$image:known-good ghcr.io/s4nxez/nisar-sar-change-detection-$image:latest
done
podman-compose up -d --force-recreate
```

## Develop stack

A second deployment of the app on the Pi, from `develop`, for QA: what is merged into `develop` runs there first, and only reaches production
with the weekly merge. Every push to `develop` runs **Develop** (`develop.yml`), which calls the production workflows themselves:

1. **Build Images** (`build.yml`): the same `ci` stage, then the images are pushed tagged `develop` instead of `latest`.
2. **Deploy** (`deploy.yml`): the same deployment, smoke tests and rollback, on the develop stack. If anything fails, it rolls back to `develop-known-good`.

Called from `develop`, both workflows run as they are in the pushed commit: a change to the pipeline itself is tried on the develop stack before
it reaches `main`. Run on their own (a push to `main`, Build Images on `main`) they build and deploy production, as before. Develop runs one at a
time (concurrency group `develop`), so an older run never pushes or deploys `develop` images after a newer one. The sync of
`main` into `develop` (`sync-main.yml`) is pushed with `GITHUB_TOKEN`, which starts no workflow: it doesn't redeploy the develop stack (after a squash merge it changes nothing in it).

The two stacks share nothing but the host:

| | Production | Develop stack |
|---|---|---|
| Branch, workflows | `main`: Build Images, then Deploy | `develop`: Develop, calling both |
| Images (GHCR) | `:latest` | `:develop` |
| Rollback tag (Pi only) | `:known-good` | `:develop-known-good` |
| Checkout on the Pi | `/opt/NISAR-SAR-Change-Detection` | `/opt/NISAR-SAR-Change-Detection-develop` |
| Containers, database, volumes | compose project `nisar-sar-change-detection` | compose project `nisar-sar-change-detection-develop` (from the directory name): its own MySQL and data |
| Caddy | `127.0.0.1:8089` | `127.0.0.1:8090` |
| Public URL | `https://raspberrypi.tail0a4b52.ts.net/terra-pulse` | the `DEVELOP_PUBLIC_URL` variable, if set (see below) |
| Deploy concurrency group | `deploy-production` | `deploy-develop`: the two may deploy at the same time |

`podman-compose.yml` reads the tag and the port from `NISAR_IMAGE_TAG` and `NISAR_HTTP_PORT`, by default `latest` and `8089`: production runs
the defaults and the develop checkout sets them in its `.env`. Deploy also passes them to `podman-compose` and `rollback.sh`, whatever the `.env`
says. Safeguards keep a mistake on the develop side away from production:

- Deploy refuses to deploy a stack other than production to production's checkout, with `latest` or on port 8089.
- `rollback.sh` never changes `latest` or `known-good` for another checkout than production's: without `NISAR_IMAGE_TAG=develop` it refuses to run on the develop checkout.
- Build Images only pushes `latest` from `main`.
- Deploy doesn't deploy the develop stack with less than 2 GB free on the Pi (`MIN_FREE_MB`): the disk is production's too, and every deployment
  leaves the images it replaced behind (about 55 MB for a new backend, more when a base image changes). Free space with `podman image prune`:
  it removes the images that no tag and no container use, on the whole Pi (`latest`, `known-good`, `develop` and `develop-known-good` stay).

The develop stack runs a second MySQL, backend, frontend and Caddy: about 900 MB of RAM, as much as production's.

### Setting up the develop stack

Once, on the Pi, after this pipeline is merged into `develop`. Until then every Develop run fails at **Check the stack on the Pi**, before anything
changes on the Pi:

```bash
git clone --branch develop https://github.com/S4nxez/NISAR-SAR-Change-Detection.git /opt/NISAR-SAR-Change-Detection-develop
cd /opt/NISAR-SAR-Change-Detection-develop
# Its own database password and worker token. NISAR_* make podman-compose, run by hand here, act on the develop stack
# too. The API serves the fixtures; see "Worker" above for RIVER_SOURCE=pipeline
printf 'MYSQL_ROOT_PASSWORD=%s\nWORKER_TOKEN=%s\nRIVER_SOURCE=files\nPIPELINE_SCHEDULE=false\nDEFAULT_AOI=\nEARTHDATA_TOKEN=\nNISAR_IMAGE_TAG=develop\nNISAR_HTTP_PORT=8090\nNISAR_PR_PREVIEWS=true\n' \
  "$(openssl rand -hex 16)" "$(openssl rand -hex 16)" > .env
chmod 600 .env
```

Write this `.env` from scratch rather than copying production's, and never set `COMPOSE_PROJECT_NAME` in it: the compose project comes from the
directory name, which keeps the containers and the database of the two stacks apart. Then re-run the failed Develop run (or push to `develop`).
The first deployment creates the develop database (Flyway migrations) and has no `develop-known-good` to roll back to yet.
Deploy keeps its `podman-compose.yml` and `Caddyfile` at the deployed commit (as production's) and pulls the images; the rest of the checkout
is only updated by hand (`git pull`) and nothing in it is used by the stack.

To QA it:

- On the Pi: `http://127.0.0.1:8090`. From another machine: `ssh -L 8090:127.0.0.1:8090 sanxez@<pi>`, then `http://localhost:8090`.
- Publicly, like production: `tailscale funnel --bg --set-path /terra-pulse-dev http://127.0.0.1:8090` on the Pi, then set the repository variable
  `DEVELOP_PUBLIC_URL` (*Settings → Secrets and variables → Actions → Variables*) to `https://raspberrypi.tail0a4b52.ts.net/terra-pulse-dev`, so
  Deploy also smoke tests that URL. Without the variable, that check is skipped with a notice.

By hand, run `podman-compose` and `rollback.sh` in the develop checkout (`smoke-test.sh` needs its port):

```bash
cd /opt/NISAR-SAR-Change-Detection-develop
DEPLOY_DIR=$PWD NISAR_IMAGE_TAG=develop tools/ci/rollback.sh status    # read-only
DEPLOY_DIR=$PWD NISAR_IMAGE_TAG=develop tools/ci/rollback.sh restore   # back to develop-known-good
tools/ci/smoke-test.sh http://127.0.0.1:8090
podman-compose logs backend
```

## PR previews

Every pull request into `develop` from a branch of this repository that changes the frontend gets a preview, to try its changes before they
are merged: **PR preview** (`preview.yml`) runs on every push to it.

A preview runs on develop's fixtures and without the worker, so one of a pull request that leaves the frontend alone has nothing to show. The
`changes` job asks `needs-preview.sh`, which looks at the whole pull request, not only at the last push: what counts is what the frontend
image serves (`frontend/src/`, `frontend/public/`, `frontend/index.html`) and how it is built (`frontend/Containerfile`,
`frontend/.dockerignore`). Other pull requests build no images and take no room on the Pi, and their CI is the one every pull request gets.

- **The `preview` label** on the pull request gets it a preview whatever it changes, as soon as it is added: e.g. the backend changes what
  `/api/v1` answers for the fixtures, or the preview pipeline itself changes.
- **A comment that only says `preview`** (or `/preview`) does the same: **Preview comment** (`preview-comment.yml`) runs
  `comment-preview.sh`, which adds the label, so the next pushes keep the preview, and runs the last PR preview run again. Only from users
  with write access (others are ignored), on open pull requests into `develop` that are not from forks or Dependabot. The comment gets a
  rocket, or a reply saying why not. It also retries a failed preview. GitHub runs it from `main`: a change to it works once released. To
  stop, remove the label: without frontend changes the preview goes too.
- A pull request that **no longer needs** the preview it has (the frontend changes are gone, or the label) gets it removed, and the
  comment says so.
- Closing **any** pull request still runs the `remove` job, which also deletes the Actions caches of the closed pull requests.

When a pull request needs a preview:

1. **Build Images** (`build.yml`): the same `ci` stage on the pull request merged into `develop` (as GitHub tests pull requests), then
   the images are pushed tagged `pr-<N>`. If CI fails nothing is deployed.
2. **Deploy the preview**: `preview.sh deploy <N>`, run on the Pi like the other scripts, starts three containers on the develop stack's network:
   `nisar-pr-<N>-mysql`, `nisar-pr-<N>-backend` and `nisar-pr-<N>-frontend`. The develop stack's Caddy serves them at `/pr-<N>/`, so the
   preview is at `<develop URL>/pr-<N>/`, e.g. `https://raspberrypi.tail0a4b52.ts.net/terra-pulse-dev/pr-12/`.
3. **Smoke test**: the same `smoke-test.sh`, at `http://127.0.0.1:8090/pr-<N>` on the Pi and at the public URL if `DEVELOP_PUBLIC_URL` is set.
4. **Comment the preview link**: one comment on the pull request, updated on every run, links the preview (or says the deployment failed).

Closing the pull request (merged or not) runs `preview.sh remove <N>`: it removes the three containers, the preview's data and its
`pr-<N>` images on the Pi, and the comment says so. Reopening it deploys it again. A newer push cancels the run of an older one.
If that remove never runs (GitHub starts no `pull_request` workflow for a pull request closed while it has conflicts) or fails,
the next deployment of any preview cleans it up: PR preview passes the open pull requests (`OPEN_PRS`) and `preview.sh deploy`
first removes the previews of every other pull request.

How a preview relates to the other stacks:

- **Develop stack**: a preview reuses its network, its Caddy (with `NISAR_PR_PREVIEWS=true`) and its URL, and nothing else: it is not
  changed when a preview is deployed or removed, and redeploying develop leaves the previews running (Caddy finds the preview containers by
  name on every request, with no reload).
- **Database**: each preview has its own MySQL, empty on every deployment (no volume): Flyway runs the pull request's migrations and demo
  data from scratch, so a pull request may change its own migrations. It can't share the develop stack's MySQL, the migrations use the
  `NisarSar` database by name (`USE NisarSar`) and would write into develop's data.
- **River data** (`/api/v1`): the preview's backend serves the develop stack's fixtures, its checkout's `fixtures/data` (which Deploy
  copies there) mounted read-only, with `RIVER_SOURCE=files` and `PIPELINE_SCHEDULE=false`: previews run no worker and never call outside
  services. Without that folder (develop not deployed yet) the preview is not deployed.
- **Production**: untouched. `preview.sh` refuses production's checkout, the previews never join production's network, and production's
  Caddy has `NISAR_PR_PREVIEWS` unset, so `/terra-pulse/pr-<N>/` is the app's path as before.
- **Resources**: at most 3 previews at once (`MAX_PREVIEWS`), each a MySQL, a backend and an nginx, about 600 MB of RAM. A fourth pull request's
  preview fails with the list of the running ones, until one is closed. Like develop, nothing is pulled with less than 2 GB free on the Pi.
- **Forks and Dependabot**: no preview. Their pull requests get no secrets, and a fork's code must not run on the Pi.
- The `pr-<N>` images stay in GHCR (the workflow's token can't delete package versions): delete them from the package's page if needed.

### Setting up the PR previews

Once, on the Pi, after this pipeline is merged into `develop`. Until then **Deploy the preview** fails, before anything changes on the Pi:

```bash
cd /opt/NISAR-SAR-Change-Detection-develop
git pull                                     # Caddyfile and podman-compose.yml with the preview routes
echo 'NISAR_PR_PREVIEWS=true' >> .env
podman-compose up -d caddy                   # recreates only the develop stack's Caddy
```

For public links, publish the develop stack as in [Setting up the develop stack](#setting-up-the-develop-stack): `tailscale funnel --bg
--set-path /terra-pulse-dev http://127.0.0.1:8090`, and the `DEVELOP_PUBLIC_URL` variable. The previews come with it, under `/pr-<N>/`.
Without it, the comment gives the URL on the Pi (`ssh -L 8090:127.0.0.1:8090 sanxez@<pi>`, then `http://localhost:8090/pr-<N>/`).

By hand, on the Pi:

```bash
cd /opt/NISAR-SAR-Change-Detection-develop
tools/ci/preview.sh list                     # every preview (read-only)
tools/ci/preview.sh status 12                # its containers and images (read-only)
tools/ci/preview.sh remove 12                # e.g. a preview left behind
tools/ci/smoke-test.sh http://127.0.0.1:8090/pr-12
podman logs nisar-pr-12-backend
```

With previews running, `podman-compose down` in the develop checkout can't remove the network they use: remove them first.

## Files

| File | Purpose |
|---|---|
| `smoke-test.sh` | Checks a running stack through Caddy: `GET /api/v1/health` says `"status":"ok"` with a loaded catalog, and the page and every local asset it references are served. Usage: `smoke-test.sh [BASE_URL]` (default `http://127.0.0.1:8089`), waits up to `SMOKE_TIMEOUT` seconds (default 180) for the backend. Used by the post-deployment smoke tests of Deploy and PR preview (CI uses `scripts/smoke.sh`) |
| `rollback.sh` | Rollback of the stack on the Pi to its `known-good` images: `status` (read-only), `mark` (tags the images the backend and frontend containers run as `known-good`), `restore` (switches those containers back to them). `DEPLOY_DIR` and `NISAR_IMAGE_TAG` select the stack, production by default. Used by Deploy and by hand, see [Rollback](#rollback) and [Develop stack](#develop-stack) |
| `test-rollback.sh` | Tests of `rollback.sh` against fake `podman` and `podman-compose` commands, for production's and the develop stack's checkouts: no container runs, only bash is needed. Run by CI |
| `delete-pr-caches.sh` | Deletes the Actions caches of closed pull requests (`refs/pull/<N>/merge`), never those of `develop` or `main`. Run by PR preview when a pull request is closed, in its `remove` job, so it adds no job and no minutes to speak of |
| `test-delete-pr-caches.sh` | Tests of `delete-pr-caches.sh` against a fake `gh`: no network. Run by CI |
| `test-preview.sh` | Tests of `preview.sh deploy` against a fake `podman`: the data it mounts and its failures. No container runs, only bash is needed. Run by CI |
| `preview.sh` | PR previews on the develop stack: `deploy <N>` (its own MySQL, backend and frontend, from scratch, on develop's fixtures), `remove <N>`, `status <N>`, `list`. Used by PR preview and by hand, see [PR previews](#pr-previews) |
| `needs-preview.sh` | Says whether a pull request needs a preview: it changes what the frontend image serves, or has the `preview` label (`FORCE_PREVIEW`). Used by PR preview, see [PR previews](#pr-previews) |
| `test-needs-preview.sh` | Tests of `needs-preview.sh` on throwaway git repositories: no network. Run by CI |
| `comment-preview.sh` | Deploys the preview of a pull request someone commented `preview` on. Used by Preview comment, see [PR previews](#pr-previews) |
| `test-comment-preview.sh` | Tests of `comment-preview.sh` against a fake `gh`: no network. Run by CI |
| `pr-comment.sh` | Creates or updates the one comment of `github-actions[bot]` that starts with a marker on a pull request: the preview link |

## When CI fails

- The run marks the failing step. The smoke test prints a `[FAIL]` line per failed check, with a hint of where to look, and adds it as an annotation on the run summary.
- If the stack check fails, **Stack - logs** prints `docker compose ps -a` (crashed or restarting containers) and the backend, worker and
  MySQL logs (usually a `Caused by:` of a Spring startup failure, e.g. the SQL error of a broken migration).

## When Deploy fails

- The smoke test prints a `[FAIL]` line per failed check, with a hint, also annotated on the run summary.
- If the deployment or the deployed stack check failed, **Smoke test - container status and logs** prints `podman-compose ps` from the Pi,
  annotates the innermost `Caused by:` of the new backend's first start and prints the backend and mysql logs in collapsible groups,
  before the rollback removes those containers.
  Caddy and frontend logs are not printed: they record visitors' IP addresses and the Actions logs of this public repository are public.
  Read them on the Pi with `podman-compose logs caddy frontend` in the stack's checkout (`/opt/NISAR-SAR-Change-Detection` for production).
- Then Deploy rolls back (see [Rollback](#rollback)): the `Rollback` annotations say whether production runs the `known-good` version again or
  still needs a hand. To re-check production at any time, run `tools/ci/smoke-test.sh` on the Pi (see below).

## Running it locally

`tools/ci/smoke-test.sh [BASE_URL]` only sends GET requests, so it can check any running stack, production included: on the Pi, without arguments
it checks the deployed stack as Deploy does, and `tools/ci/smoke-test.sh https://raspberrypi.tail0a4b52.ts.net/terra-pulse` checks the public URL.
`tools/ci/test-rollback.sh` and `tools/ci/test-preview.sh` run anywhere with bash (they fake podman): run them after changing `rollback.sh`
or `preview.sh`. So does `tools/ci/test-needs-preview.sh`, for `needs-preview.sh`.

To reproduce the stack check use a separate worktree, since it writes `.env`, and not on the Raspberry Pi,
where `127.0.0.1:8089` is the production Caddy (and `127.0.0.1:8090` the develop stack's):

```bash
git worktree add ../nisar-ci HEAD && cd ../nisar-ci
mvn -B -ntp -f server/pom.xml verify
printf 'MYSQL_ROOT_PASSWORD=%s\nWORKER_TOKEN=%s\n' "$(openssl rand -hex 16)" "$(openssl rand -hex 16)" > .env
export COMPOSE_FILE=podman-compose.yml:compose.build.yml COMPOSE_PROJECT_NAME=ci
docker compose up -d --build
scripts/smoke.sh http://127.0.0.1:8089 180 && tools/ci/smoke-test.sh
docker compose down -v
```
