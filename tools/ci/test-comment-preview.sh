#!/usr/bin/env bash
# Tests of tools/ci/comment-preview.sh against a fake gh command: no network.
#
# Usage: tools/ci/test-comment-preview.sh
#
# The fake answers the user's permission ($FAKE_PERMISSION), the pull request ($FAKE_PULL), and the last run: line N of
# $FAKE_RUNS on the Nth listing (the last line from then on). Calls whose text contains $FAKE_FAIL fail. Every call is
# logged to $FAKE_LOG; any other call fails the test.
#
# Exits 1 if any check fails. Run by CI (ci.yml).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SCRIPT="$ROOT/tools/ci/comment-preview.sh"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/bin"

cat > "$TMP/bin/gh" <<'FAKE'
#!/usr/bin/env bash
set -euo pipefail
call="$*"
echo "${call//$'\n'/ }" >> "$FAKE_LOG"
if [[ -n "$FAKE_FAIL" && "$call" == *"$FAKE_FAIL"* ]]; then exit 1; fi
case "$call" in
  "api repos/o/r/collaborators/"*"/permission --jq .permission") echo "$FAKE_PERMISSION" ;;
  "api repos/o/r/pulls/12 --jq "*) echo "$FAKE_PULL" ;;
  "api repos/o/r/issues/12/labels -f labels[]=preview") ;;
  "api repos/o/r/actions/workflows/preview.yml/runs?event=pull_request&head_sha=abc&"*)
    n="$(grep -c 'preview.yml/runs' "$FAKE_LOG")"
    total="$(wc -l <<<"$FAKE_RUNS")"
    sed -n "$(( n < total ? n : total ))p" <<<"$FAKE_RUNS" ;;
  "api -X POST repos/o/r/actions/runs/"*"/rerun") ;;
  "api repos/o/r/issues/comments/99/reactions -f content="*) ;;
  "api repos/o/r/issues/12/comments -f body="*) ;;
  *) echo "unexpected gh call: $call" >&2; exit 99 ;;
esac
FAKE
chmod +x "$TMP/bin/gh"

export FAKE_PERMISSION FAKE_PULL FAKE_RUNS FAKE_FAIL COMMENT_BODY
defaults() {
  FAKE_PERMISSION=write FAKE_PULL="open develop abc o/r someone" FAKE_RUNS="7 completed" FAKE_FAIL="" COMMENT_BODY=preview
}
failures=0
# run NAME EXPECTED_STATUS EXPECTED_OUTPUT_PATTERN [ARGS...]; leaves the calls in $TMP/log and resets the fake
run() {
  local name="$1" want_status="$2" want_out="$3" status=0 out
  shift 3
  if (( $# == 0 )); then set -- 12 99 someone; fi
  : > "$TMP/log"
  out="$(PATH="$TMP/bin:$PATH" GITHUB_REPOSITORY=o/r FAKE_LOG="$TMP/log" WAIT_SECONDS=2 POLL_SECONDS=1 "$SCRIPT" "$@" 2>&1)" || status=$?
  if [[ "$status" != "$want_status" || "$out" != *"$want_out"* ]]; then
    echo "FAIL $name: status $status, output: $out"
    failures=$((failures + 1))
  else
    echo "ok   $name"
  fi
  defaults
}
calls() { grep -cF -- "$1" "$TMP/log" || true; }
check() { if [[ "$(calls "$1")" != "$2" ]]; then echo "FAIL   $3: $(calls "$1") calls of '$1', want $2"; failures=$((failures + 1)); fi; }
nothing_started() {
  check "/rerun" 0 "runs nothing again"
  check "/labels" 0 "adds no label"
}

defaults
for text in preview /preview Preview PREVIEW $'preview\r\n' "  preview "; do
  COMMENT_BODY="$text" run "'${text//[$'\r\n']/}' deploys it" 0 "running 7 again"
  check "POST repos/o/r/actions/runs/7/rerun" 1 "runs it again"
  check "/issues/12/labels" 1 "adds the label"
  check "content=rocket" 1 "reacts"
done
for text in "preview please" "the preview" previews "//preview" "" $'preview\nsecond line'; do
  COMMENT_BODY="$text" run "'${text//$'\n'/ }' does nothing" 0 "Not a preview comment"
  check "api" 0 "no call"
done

FAKE_PERMISSION=admin run "an admin may" 0 "running 7 again"
for permission in read none ""; do
  FAKE_PERMISSION="$permission" run "permission '$permission' is ignored" 0 "no write access"
  nothing_started
  check "/issues/" 0 "answers nothing"
done
FAKE_FAIL=/permission run "an unreadable permission is ignored" 0 "no write access"
nothing_started

FAKE_PULL="closed develop abc o/r someone" run "a closed pull request gets none" 1 "it is closed"
nothing_started
check "content=confused" 1 "reacts"
check "issues/12/comments -f body=" 1 "says why"
FAKE_PULL="open main abc o/r someone" run "a pull request into main gets none" 1 "into \`main\`"
nothing_started
FAKE_PULL="open develop abc stranger/r someone" run "a fork gets none" 1 "fork"
nothing_started
FAKE_PULL="open develop abc - someone" run "a deleted fork gets none" 1 "fork"
nothing_started
FAKE_PULL="open develop abc o/r dependabot[bot]" run "Dependabot gets none" 1 "Dependabot"
nothing_started
FAKE_FAIL=pulls/12 run "an unreadable pull request gets none" 1 "could not be read"
nothing_started

FAKE_RUNS=$'7 in_progress\n7 completed' run "waits for a run that then finishes" 0 "running 7 again"
check "/rerun" 1 "runs it again once"
FAKE_RUNS=$'\n8 completed' run "waits for a run that has not started" 0 "running 8 again"
FAKE_RUNS="7 in_progress" run "a run still in progress is left alone" 0 "already deploying"
check "/rerun" 0 "runs nothing again"
check "content=rocket" 1 "reacts"
FAKE_RUNS="" run "no run to repeat" 1 "no preview run to repeat"
check "/labels" 1 "keeps the label for the next push"
check "content=confused" 1 "reacts"

FAKE_FAIL=/labels run "a label that cannot be added stops it" 1 "label could not be added"
check "/rerun" 0 "runs nothing again"
FAKE_FAIL=/rerun run "a run that cannot be repeated is reported" 1 "could not be repeated"
check "content=confused" 1 "reacts"
FAKE_FAIL=preview.yml/runs run "runs that cannot be listed are reported" 1 "could not be listed"
FAKE_FAIL=/reactions run "a failed reaction changes nothing" 0 "running 7 again"

run "missing arguments are rejected" 2 "usage:" 12
run "an invalid number is rejected" 2 "must be numbers" 12x 99 someone
run "an invalid user is rejected" 2 "not a user name" 12 99 "a/b"
check "api" 0 "no call on invalid input"

if (( failures > 0 )); then echo "$failures checks failed"; exit 1; fi
echo "All checks passed"
