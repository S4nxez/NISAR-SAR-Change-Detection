#!/usr/bin/env bash
# Tests of tools/ci/delete-pr-caches.sh against a fake gh command: no network.
#
# Usage: tools/ci/test-delete-pr-caches.sh
#
# The fake lists the caches in $FAKE_CACHES ("id ref" per line; FAKE_LIST_FAIL=1 makes the listing fail), answers
# the state of the pull requests in $FAKE_CLOSED as closed and of any other as open (those in $FAKE_STATE_FAIL fail),
# fails the deletion of the ids in $FAKE_DELETE_FAIL and logs every call to $FAKE_LOG. Any other call fails the test.
#
# Exits 1 if any check fails. Run by CI (ci.yml).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SCRIPT="$ROOT/tools/ci/delete-pr-caches.sh"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/bin"

cat > "$TMP/bin/gh" <<'FAKE'
#!/usr/bin/env bash
set -euo pipefail
call="$*"
echo "$call" >> "$FAKE_LOG"
in_list() { local x; for x in $2; do [[ "$x" != "$1" ]] || return 0; done; return 1; }
case "$call" in
  "api --paginate repos/o/r/actions/caches?per_page=100 --jq "*)
    [[ "$FAKE_LIST_FAIL" != 1 ]] || exit 1
    [[ -z "$FAKE_CACHES" ]] || printf '%s\n' "$FAKE_CACHES" ;;
  "api repos/o/r/pulls/"*" --jq .state")
    pr="${call#api repos/o/r/pulls/}"; pr="${pr%% *}"
    ! in_list "$pr" "$FAKE_STATE_FAIL" || exit 1
    if in_list "$pr" "$FAKE_CLOSED"; then echo closed; else echo open; fi ;;
  "api -X DELETE repos/o/r/actions/caches/"*)
    ! in_list "${call##*/}" "$FAKE_DELETE_FAIL" || exit 1 ;;
  *) echo "unexpected gh call: $call" >&2; exit 99 ;;
esac
FAKE
chmod +x "$TMP/bin/gh"

# The FAKE_* variables set before a call to run reach the fake only if exported
export FAKE_CACHES="" FAKE_CLOSED="" FAKE_STATE_FAIL="" FAKE_DELETE_FAIL="" FAKE_LIST_FAIL=""
failures=0
# run NAME EXPECTED_STATUS EXPECTED_OUTPUT_PATTERN [ARGS...]; leaves the calls in $TMP/log
run() {
  local name="$1" want_status="$2" want_out="$3" status=0 out
  shift 3
  : > "$TMP/log"
  out="$(PATH="$TMP/bin:$PATH" GITHUB_REPOSITORY=o/r FAKE_LOG="$TMP/log" "$SCRIPT" "$@" 2>&1)" || status=$?
  if [[ "$status" != "$want_status" || "$out" != *"$want_out"* ]]; then
    echo "FAIL $name: status $status, output: $out"
    failures=$((failures + 1))
  else
    echo "ok   $name"
  fi
}
calls() { grep -c -- "$1" "$TMP/log" || true; }
check() { if [[ "$1" != "$2" ]]; then echo "FAIL   $3: got $1, want $2"; failures=$((failures + 1)); fi; }

CACHES="1 refs/heads/develop
2 refs/heads/main
3 refs/pull/52/merge
4 refs/pull/52/merge
5 refs/pull/53/merge
6 refs/pull/57/merge
7 refs/heads/feature/x"

FAKE_CACHES="$CACHES" FAKE_CLOSED="52 57" run "deletes the caches of closed pull requests only" 0 "Deleted 3 caches" 
check "$(calls 'DELETE')" 3 "three deletions"
for id in 3 4 6; do check "$(calls "DELETE .*caches/$id\$")" 1 "deletes cache $id"; done
for id in 1 2 5 7; do check "$(calls "DELETE .*caches/$id\$")" 0 "keeps cache $id"; done
check "$(calls 'pulls/52 ')" 1 "reads the state of #52 once for its two caches"
check "$(calls 'pulls/')" 3 "reads only the pull requests that have caches"

FAKE_CACHES="" run "no caches" 0 "Deleted 0 caches"
check "$(calls 'DELETE')" 0 "no deletion without caches"

FAKE_CACHES="$CACHES" run "open pull requests keep their caches" 0 "Deleted 0 caches"
check "$(calls 'DELETE')" 0 "no deletion while open"

FAKE_CACHES="$CACHES" FAKE_CLOSED="52 53 57" FAKE_STATE_FAIL="52" run "an unreadable state keeps those caches" 0 \
  "Could not read the state of #52"
check "$(calls 'DELETE')" 2 "deletes the others"
check "$(calls 'pulls/52 ')" 1 "does not ask again for #52"

FAKE_CACHES="$CACHES" FAKE_CLOSED="52 57" FAKE_DELETE_FAIL="3" run "a failed deletion warns and goes on" 0 \
  "Could not delete 1 caches"
check "$(calls 'DELETE')" 3 "tries every cache"

FAKE_LIST_FAIL=1 run "a failed listing warns and exits 0" 0 "Could not list the Actions caches"
check "$(calls 'DELETE')" 0 "no deletion when listing fails"

run "an argument is rejected" 2 "usage:" 52
check "$(wc -l < "$TMP/log")" 0 "no gh call on invalid input"

if (( failures > 0 )); then echo "$failures checks failed"; exit 1; fi
echo "All checks passed"
