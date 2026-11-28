#!/usr/bin/env bash
# Tests of tools/ci/preview.sh against a fake podman command: no container runs.
#
# Usage: tools/ci/test-preview.sh
#
# The fake keeps the images, volumes and containers in a temporary directory, logs every change it is asked
# for and only accepts the calls preview.sh makes: any other call fails the test, so a change in how the script
# calls podman shows up here. A temporary checkout plays the develop stack's (DEPLOY_DIR), whose running Caddy
# routes PR previews.
# preview.sh runs from stdin as in PR preview (bash -s) and the fake reads its stdin: a command reading it before
# bash has read the whole script would eat the rest of it.
#
# Exits 1 if any check fails. Run by CI (ci.yml).
#
# The tests given to check are single-quoted: it evaluates them once the command has run.
# shellcheck disable=SC2016
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SCRIPT="$ROOT/tools/ci/preview.sh"
BACK=ghcr.io/s4nxez/nisar-sar-change-detection-back
FRONT=ghcr.io/s4nxez/nisar-sar-change-detection-front
PROJECT=nisar-sar-change-detection-develop

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
DEVELOP="$TMP/develop"
mkdir -p "$TMP/bin" "$DEVELOP"
cp "$ROOT/podman-compose.yml" "$DEVELOP/"
# The fixtures Deploy copies into the develop stack's checkout
mkdir -p "$DEVELOP/fixtures/data"
DEVELOP="$(cd "$DEVELOP" && pwd -P)"

# --- Fake. State files: images (refs), volumes (names), containers (name), calls (changes made)
cat > "$TMP/bin/podman" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
cat >/dev/null
S="$FAKE_STATE"
ARGS="$*"
unsupported() { echo "fake podman: unsupported call: podman $ARGS" >&2; exit 99; }
networks='{{range $name, $_ := .NetworkSettings.Networks}}{{$name}}{{"\n"}}{{end}}'
describe='{{.Id}}|{{.Created.Format "2006-01-02 15:04 MST"}}|{{index .Labels "org.opencontainers.image.revision"}}'
case "${1:-} ${2:-}" in
  "ps --no-trunc")
    [[ "$ARGS" == "ps --no-trunc --filter label=com.docker.compose.project.working_dir=$FAKE_DEVELOP --filter label=com.docker.compose.service=caddy --filter status=running --format {{.ID}}" ]] \
      || unsupported
    if [[ -z "${FAKE_NO_CADDY:-}" ]]; then echo caddy-dev; fi ;;
  "ps -a")
    # Preview containers: "<pr> <name>" lines of the previews file
    case "$ARGS" in
      "ps -a --filter label=nisar.preview.pr --format {{index .Labels \"nisar.preview.pr\"}}")
        while read -r pr _; do echo "$pr"; done < "$S/previews" ;;
      "ps -a --no-trunc --filter label=nisar.preview.pr="*" --format {{.Names}} {{.State}} {{.ImageID}}")
        want="${ARGS#*label=nisar.preview.pr=}"; want="${want%% *}"
        while read -r pr name; do if [[ "$pr" == "$want" ]]; then echo "$name running id-$name"; fi; done < "$S/previews" ;;
      "ps -a --no-trunc --filter label=nisar.preview.pr --format "*) ;;
      *) unsupported ;;
    esac ;;
  "rm --force")
    [[ "$3" == --volumes ]] || unsupported
    grep -v " $4\$" "$S/previews" > "$S/previews.new" || true
    mv "$S/previews.new" "$S/previews"
    echo "podman $ARGS" >> "$S/calls" ;;
  "rmi "*)
    grep -vxF "$2" "$S/images" > "$S/images.new" || true
    mv "$S/images.new" "$S/images"
    echo "podman $ARGS" >> "$S/calls" ;;
  "exec caddy-dev")
    [[ "$ARGS" == "exec caddy-dev printenv NISAR_PR_PREVIEWS" ]] || unsupported
    echo true ;;
  "inspect --format")
    case "$3 $4" in
      "$networks caddy-dev") echo nisar-dev-net ;;
      "{{.State.Health.Status}} nisar-pr-"*-mysql) echo healthy ;;
      *) unsupported ;;
    esac ;;
  "info --format")
    [[ "$3" == '{{.Store.GraphRoot}}' ]] || unsupported
    echo "$S" ;;
  "image exists")
    grep -qxF "$3" "$S/images" ;;
  "image inspect")
    [[ "$3" == --format ]] || unsupported
    grep -qxF "$5" "$S/images" || { echo "Error: $5: image not known" >&2; exit 125; }
    case "$4" in
      '{{.Id}}') echo "id-${5##*/}" ;;
      "$describe") echo "id-${5##*/}|2026-11-10 17:54 UTC|513d16c0000" ;;
      '{{len .RepoTags}}') echo 1 ;;
      *) unsupported ;;
    esac ;;
  "pull -q")
    echo "$3" >> "$S/images"
    echo "podman $ARGS" >> "$S/calls" ;;
  "run -d")
    [[ "$3" == --name ]] || unsupported
    echo "$4" >> "$S/containers"
    echo "podman $ARGS" >> "$S/calls"
    echo "id-$4" ;;
  "healthcheck run") ;;
  *) unsupported ;;
esac
EOF
chmod +x "$TMP/bin/podman"

# --- State helpers
S="$TMP/state"

# fresh [VOLUME...]: no preview yet, the pr-15 images are in the registry and the volumes exist on the Pi
fresh() {
  rm -rf "$S" && mkdir -p "$S"
  : > "$S/images" && : > "$S/containers" && : > "$S/calls" && : > "$S/previews"
  printf '%s\n' "$@" > "$S/volumes"
}

# run COMMAND... [VAR=value...]: preview.sh from stdin, as PR preview runs it, on DEVELOP. Sets OUT and RC
run() {
  local args=() vars=()
  for arg in "$@"; do
    if [[ "$arg" == *=* ]]; then vars+=("$arg"); else args+=("$arg"); fi
  done
  RC=0
  OUT="$(env -u GITHUB_ACTIONS PATH="$TMP/bin:$PATH" FAKE_STATE="$S" FAKE_DEVELOP="$DEVELOP" DEPLOY_DIR="$DEVELOP" \
    MIN_FREE_MB=0 "${vars[@]}" bash -s -- "${args[@]}" < "$SCRIPT" 2>&1)" || RC=$?
}

# --- Checks
checks=0
failures=0
indent() { local line; while IFS= read -r line; do printf '         | %s\n' "$line"; done; }
check() {
  checks=$((checks + 1))
  if "${@:2}"; then
    printf '[ OK ] %s\n' "$1"
  else
    failures=$((failures + 1))
    printf '[FAIL] %s\n       preview.sh exit code: %s, output:\n' "$1" "$RC"
    indent <<<"$OUT"
    echo "       changes made:"
    indent < "$S/calls"
  fi
}
rc_is() { [[ "$RC" == "$1" ]]; }
says() { grep -qF -- "$1" <<<"$OUT"; }
# started NAME: the podman run line of container NAME (fails if it was not started)
started() { grep -m 1 "^podman run -d --name $1 " "$S/calls"; }
# run_has NAME TEXT: container NAME was started with TEXT among its arguments
run_has() { [[ "$(started "$1")" == *" $2 "* ]]; }
nothing_started() { [[ ! -s "$S/containers" ]]; }

echo "Testing tools/ci/preview.sh with a fake podman"

echo "--- river data"
fresh "${PROJECT}_mysql_data"
run deploy 15
check "deploy with develop's fixtures succeeds and starts mysql, backend and frontend" \
  eval 'rc_is 0 && started nisar-pr-15-mysql >/dev/null && started nisar-pr-15-backend >/dev/null && started nisar-pr-15-frontend >/dev/null'
check "deploy mounts develop's fixtures read-only in the backend as its data folder" \
  eval 'run_has nisar-pr-15-backend "-v $DEVELOP/fixtures/data:/data:ro" && run_has nisar-pr-15-backend "-e RIVER_DATA_DIR=/data"'
check "deploy serves the fixtures as files and runs no recurring pipeline work (no outside services)" \
  eval 'run_has nisar-pr-15-backend "-e RIVER_SOURCE=files" && run_has nisar-pr-15-backend "-e PIPELINE_SCHEDULE=false"'
check "deploy says which data the preview serves" \
  says "river data: $DEVELOP/fixtures/data (the develop stack's fixtures), read-only"
check "deploy mounts the data only in the backend, not in mysql or the frontend" \
  eval '[[ "$(started nisar-pr-15-mysql)" != *fixtures* && "$(started nisar-pr-15-frontend)" != *fixtures* ]]'
check "deploy runs the backend image of the pull request, after the data" \
  eval '[[ "$(started nisar-pr-15-backend)" == *"/data:ro $BACK:pr-15" ]] && run_has nisar-pr-15-frontend "--restart always --label nisar.preview.pr=15"'

fresh
rm -rf "$DEVELOP/fixtures"
run deploy 15
check "deploy fails and starts nothing when the develop stack's checkout has no fixtures" \
  eval 'rc_is 1 && says "has no fixtures/data" && says "deploy develop first" && nothing_started'
mkdir -p "$DEVELOP/fixtures/data"

echo "--- previews of closed pull requests"
# preview N: a running preview of pull request N, with its local images
preview() {
  local c
  for c in mysql backend frontend; do echo "$1 nisar-pr-$1-$c" >> "$S/previews"; done
  printf '%s\n' "$BACK:pr-$1" "$FRONT:pr-$1" >> "$S/images"
}
removed() { grep -q "^podman rm --force --volumes nisar-pr-$1-backend\$" "$S/calls" && grep -qxF "podman rmi $BACK:pr-$1" "$S/calls"; }
kept() { ! grep -q "nisar-pr-$1-" "$S/calls"; }

fresh "${PROJECT}_mysql_data"
preview 13; preview 41; preview 52
run deploy 15 OPEN_PRS="15 52"
check "deploy removes the previews of pull requests that are no longer open, then deploys" \
  eval 'rc_is 0 && removed 13 && removed 41 && kept 52 && says "#13 is no longer open" && started nisar-pr-15-backend >/dev/null'

fresh "${PROJECT}_mysql_data"
preview 13; preview 41; preview 52
run deploy 15
check "without OPEN_PRS deploy removes nothing and keeps the limit" \
  eval 'rc_is 1 && kept 13 && kept 41 && says "3 PR previews already run (pull requests 13 41 52)" && nothing_started'

fresh "${PROJECT}_mysql_data"
preview 13
run deploy 15 OPEN_PRS="52"
check "an OPEN_PRS without the pull request deployed is not trusted: nothing is removed" \
  eval 'rc_is 0 && kept 13'

fresh
run deploy 15 OPEN_PRS="15;rm"
check "deploy rejects an OPEN_PRS that is not numbers" \
  eval 'rc_is 2 && says "OPEN_PRS must be pull request numbers" && nothing_started'

echo "--- develop stack"
fresh
run deploy 15 FAKE_NO_CADDY=1
check "deploy fails and starts nothing without the develop stack's Caddy" \
  eval 'rc_is 1 && says "has no running caddy container" && nothing_started'

echo
if (( failures > 0 )); then
  echo "preview.sh tests FAILED: $failures of $checks checks failed"
  exit 1
fi
echo "preview.sh tests passed: $checks checks"
