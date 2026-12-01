#!/usr/bin/env bash
# Tests of tools/ci/needs-preview.sh on throwaway git repositories: no network.
#
# Usage: tools/ci/test-needs-preview.sh
#
# Exits 1 if any check fails. Run by CI (ci.yml).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SCRIPT="$ROOT/tools/ci/needs-preview.sh"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
ERR="$TMP/err"
mkdir "$TMP/repo"
cd "$TMP/repo"
unset FORCE_PREVIEW

git init -q .
git config user.email test@example.com
git config user.name test
git config commit.gpgsign false
git config core.autocrlf false

put() { mkdir -p "$(dirname "$1")"; echo "${2:-$RANDOM}" > "$1"; }
commit() { git add -A; git commit -q --allow-empty -m "$1"; }

put frontend/index.html base
put frontend/src/app.js base
put frontend/src/old.js "a file long enough for git to see its move as a rename"
put frontend/public/images/a.svg base
put frontend/Containerfile base
put frontend/tests/app.test.js base
put frontend/package.json base
put server/src/main/java/A.java base
put worker/src/worker/a.py base
commit base
BASE="$(git rev-parse HEAD)"

failures=0
# expect NAME WANT [BASE]: compares the working tree, committed, with BASE (the base commit by default), and resets it
expect() {
  local name="$1" want="$2" base="${3:-$BASE}" got status=0
  commit "$name"
  got="$("$SCRIPT" "$base" HEAD 2>"$ERR")" || status=$?
  if [[ "$status" != 0 || "$got" != "$want" ]]; then
    echo "FAIL $name: status $status, got '$got', want '$want'"
    sed 's/^/  /' "$ERR"
    failures=$((failures + 1))
  else
    echo "ok   $name"
  fi
  rm -f "$ERR"
  git reset -q --hard "$BASE"
}

# What the page shows
for file in frontend/index.html frontend/src/app.js frontend/src/styles/new.css frontend/public/images/a.svg \
  frontend/Containerfile frontend/.dockerignore; do
  put "$file"
  expect "$file needs a preview" true
done

# What it does not
for file in frontend/tests/app.test.js frontend/package.json frontend/package-lock.json frontend/README.md \
  frontend/TODO.md frontend/.prettierrc.json frontend/.prettierignore server/src/main/java/A.java \
  worker/src/worker/a.py docs/frontend/src/a.md api/frontend/index.html .github/workflows/preview.yml; do
  put "$file"
  expect "$file needs none" false
done

expect "no change needs none" false

put frontend/tests/app.test.js; put worker/src/worker/a.py; put frontend/src/app.js
expect "one frontend file among others needs a preview" true

rm frontend/src/old.js
expect "a deleted file needs a preview" true

git mv frontend/src/old.js docs-old.js
expect "a file moved out of the frontend needs a preview" true

# As preview.yml calls it: a merge commit against its first parent, so develop's own frontend changes don't count
git checkout -q -b pr
put worker/src/worker/a.py; commit "pull request: worker"
git checkout -q -b develop "$BASE"
put frontend/src/app.js; commit "develop: frontend"
git merge -q --no-ff -m merge pr
got="$("$SCRIPT" HEAD^1 HEAD 2>/dev/null)"
if [[ "$got" == false ]]; then echo "ok   develop's changes don't count"; else echo "FAIL develop's changes count"; failures=$((failures + 1)); fi

# A push without frontend changes after one with them: the whole pull request counts
git checkout -q pr
put frontend/src/other.js; commit "pull request: frontend"
put worker/src/worker/a.py; commit "pull request: worker again"
git checkout -q develop
git merge -q --no-ff -m merge pr
got="$("$SCRIPT" HEAD^1 HEAD 2>/dev/null)"
git checkout -q -B develop "$BASE"
if [[ "$got" == true ]]; then echo "ok   the earlier pushes of the pull request count"; else echo "FAIL the earlier pushes don't count"; failures=$((failures + 1)); fi

put worker/src/worker/a.py
FORCE_PREVIEW=true expect "the preview label forces it" true
put worker/src/worker/a.py
FORCE_PREVIEW=false expect "without the label nothing is forced" false

# fails NAME WANT_STATUS ARGS...: prints no answer, so the workflow stops instead of skipping the preview
fails() {
  local name="$1" want="$2" status=0 out
  shift 2
  out="$("$SCRIPT" "$@" 2>/dev/null)" || status=$?
  if [[ "$status" == "$want" && -z "$out" ]]; then echo "ok   $name"; else
    echo "FAIL $name: status $status, got '$out'"
    failures=$((failures + 1))
  fi
}
fails "missing arguments are rejected" 2 "$BASE"
fails "an unknown commit fails" 128 no-such-commit HEAD

if (( failures > 0 )); then echo "$failures checks failed"; exit 1; fi
echo "All checks passed"
