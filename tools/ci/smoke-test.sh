#!/usr/bin/env bash
# Smoke test for a running stack, through the entry point users hit (Caddy).
#
# Usage: tools/ci/smoke-test.sh [BASE_URL]
#   BASE_URL       where Caddy serves the app (default: http://127.0.0.1:8089,
#                  the port published by podman-compose.yml), or a URL proxied
#                  to it, path prefix included (e.g. the public Tailscale URL)
#   SMOKE_TIMEOUT  seconds to wait for the backend to answer (default: 180)
#
# Checks:
#   - backend: GET <base>/api/v1/health answers 200 with "status": "ok" and a
#     loaded catalog: Spring started, the Flyway migrations ran against MySQL
#     and the API read a catalog from its data (CONTRACTS.md).
#   - frontend: GET <base>/ serves the app page and every local asset it
#     references answers 200 (JavaScript modules with a JavaScript MIME type).
#
# Exits 1 if any check fails, 2 on usage errors. Needs curl and jq.
#
# Used after each deployment by Deploy (deploy.yml) and PR preview
# (preview.yml), which run it on the Raspberry Pi from stdin (ssh ... bash -s):
# no command may read stdin. CI (ci.yml) checks the stack with scripts/smoke.sh.
set -euo pipefail

BASE_URL="${1:-http://127.0.0.1:8089}"
BASE_URL="${BASE_URL%/}"
TIMEOUT="${SMOKE_TIMEOUT:-180}"
RETRY_INTERVAL=5

usage_error() { echo "smoke-test: $*" >&2; exit 2; }

for cmd in curl jq; do
  command -v "$cmd" >/dev/null || usage_error "'$cmd' is required"
done
[[ "$TIMEOUT" =~ ^[0-9]+$ ]] || usage_error "SMOKE_TIMEOUT must be a number of seconds, got '$TIMEOUT'"
[[ "$BASE_URL" =~ ^https?://[^/]+ ]] || usage_error "BASE_URL must be an http(s) URL, got '$BASE_URL'"
ORIGIN="${BASH_REMATCH[0]}"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

checks=0
failures=0

pass() {
  checks=$((checks + 1))
  printf '[ OK ] %s\n' "$1"
}

# fail SUMMARY [DETAIL...] (empty details are skipped)
fail() {
  local summary="$1" detail
  shift
  checks=$((checks + 1))
  failures=$((failures + 1))
  printf '[FAIL] %s\n' "$summary"
  for detail in "$@"; do
    if [[ -n "$detail" ]]; then printf '       %s\n' "$detail"; fi
  done
  if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    # Annotation shown on the run summary; % and newlines must be escaped
    summary="${summary//%/%25}"
    printf '::error title=Smoke test::%s\n' "${summary//$'\n'/%0A}"
  fi
}

# fetch URL: body in $TMP/body; STATUS (000 without an HTTP response), CONTENT_TYPE and ERROR
fetch() {
  local out
  if out="$(curl -sS --max-time 10 -o "$TMP/body" -w '%{http_code} %{content_type}' "$1" 2>"$TMP/err")"; then
    STATUS="${out%% *}" CONTENT_TYPE="${out#* }" ERROR=""
  else
    STATUS="000" CONTENT_TYPE="" ERROR="$(head -n 1 "$TMP/err")"
    : > "$TMP/body"
  fi
}

# Outcome of the last fetch, for messages
result() { if [[ -n "$ERROR" ]]; then echo "$ERROR"; else echo "HTTP $STATUS"; fi; }

# "body: <start of a response body>" on one line (default: the last one), nothing if empty
body_detail() {
  local excerpt
  excerpt="$(head -c 300 "${1:-$TMP/body}" | tr -s '[:space:]' ' ')"
  if [[ -n "${excerpt// /}" ]]; then echo "body: $excerpt"; fi
}

# Where to look when the backend never answered 200, from the last fetch
backend_hint() {
  case "$STATUS" in
    000) echo "Nothing answered at $BASE_URL: is Caddy running and is the URL right?" ;;
    502|503|504) echo "Caddy is up but the backend is not answering: Spring initialization, Flyway migration and database connection errors are in the backend and mysql logs." ;;
    *) echo "Unexpected answer: check the backend logs and that Caddy routes /api/* to the backend." ;;
  esac
}

is_module() { [[ "${1%%[?#]*}" =~ \.m?js$ ]]; }

echo "Smoke testing $BASE_URL (backend timeout: ${TIMEOUT}s)"

# --- Backend: wait for Spring to answer and to load a catalog (it reads it shortly after starting)
HEALTH_IS_OK='.status == "ok" and .catalog.loaded == true'
HEALTH_SUMMARY='"api \(.api_version), catalog schema \(.catalog.schema_version) generated \(.catalog.generated_at)"'
healthy() { [[ "$STATUS" == 200 ]] && jq -e "$HEALTH_IS_OK" "$TMP/body" >/dev/null 2>&1; }

start=$SECONDS
while :; do
  fetch "$BASE_URL/api/v1/health"
  elapsed=$((SECONDS - start))
  if healthy || (( elapsed >= TIMEOUT )); then break; fi
  echo "  waiting for the backend (${elapsed}s/${TIMEOUT}s): $(result)"
  sleep "$RETRY_INTERVAL"
done

if [[ "$STATUS" != 200 ]]; then
  fail "backend: GET /api/v1/health did not answer 200 within ${TIMEOUT}s (last: $(result))" \
    "$(body_detail)" "$(backend_hint)"
elif ! healthy; then
  fail "backend: GET /api/v1/health answered 200 without status ok and a loaded catalog within ${TIMEOUT}s" \
    "$(body_detail)" "Check RIVER_DATA_DIR / RIVER_SOURCE in the backend logs: the API found no usable catalog."
else
  pass "backend: GET /api/v1/health -> 200, $(jq -r "$HEALTH_SUMMARY" "$TMP/body")"
fi

# --- Frontend: the app page, then every local asset it references
fetch "$BASE_URL/"
if [[ "$STATUS" != 200 ]]; then
  fail "frontend: GET / -> $(result)" "$(body_detail)"
elif [[ "$CONTENT_TYPE" != text/html* ]]; then
  fail "frontend: GET / -> 200 with Content-Type '$CONTENT_TYPE', expected text/html"
else
  pass "frontend: GET / -> 200 ($CONTENT_TYPE)"
  cp "$TMP/body" "$TMP/page"
  # src/href attribute values, skipping URLs with a scheme (https:, data:...),
  # protocol-relative URLs and fragments
  mapfile -t assets < <(grep -oE "(^|[[:space:]])(src|href)=(\"[^\"]*\"|'[^']*')" "$TMP/page" \
    | sed -E 's/^[[:space:]]*(src|href)=.//; s/.$//' \
    | grep -vE '^([a-zA-Z][a-zA-Z0-9+.-]*:|//|#|$)' \
    | awk '!seen[$0]++')
  modules=0
  for asset in "${assets[@]}"; do
    case "$asset" in
      /*) url="$ORIGIN$asset" ;;
      *) url="$BASE_URL/${asset#./}" ;;
    esac
    fetch "$url"
    if [[ "$STATUS" != 200 ]]; then
      fail "frontend: GET $asset -> $(result)"
    elif is_module "$asset" && [[ "$CONTENT_TYPE" != *javascript* ]]; then
      fail "frontend: GET $asset -> 200 with Content-Type '$CONTENT_TYPE', browsers only run JavaScript modules served as JavaScript"
    else
      pass "frontend: GET $asset -> 200 ($CONTENT_TYPE)"
    fi
    if is_module "$asset"; then modules=$((modules + 1)); fi
  done
  if (( modules == 0 )); then
    fail "frontend: GET / references no local JavaScript module, is it the app page?" "$(body_detail "$TMP/page")"
  fi
fi

echo
if (( failures > 0 )); then
  echo "Smoke test FAILED: $failures of $checks checks failed against $BASE_URL"
  exit 1
fi
echo "Smoke test passed: $checks checks against $BASE_URL"
