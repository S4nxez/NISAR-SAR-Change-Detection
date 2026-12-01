#!/usr/bin/env bash
# Says whether a pull request needs a preview: "true" if it changes the app the frontend image serves, else "false".
# A preview runs on develop's fixtures and without the worker, so it shows nothing new of the other pull requests.
#
# Usage: tools/ci/needs-preview.sh BASE HEAD
#   BASE, HEAD    the commits to compare: develop and the pull request merged into it (HEAD^1 and HEAD of the merge
#                 commit GitHub runs pull requests on), so every push is judged by the whole pull request
#   FORCE_PREVIEW true: the pull request has the preview label, it gets a preview whatever it changes
#
# The paths below are what frontend/.dockerignore lets into the image, plus the two files that define it: a new folder
# the app serves changes .dockerignore, and is added here.
#
# The reason goes to stderr. Run by PR preview (preview.yml). Exits 2 on usage errors, or git's status if the diff fails.
set -euo pipefail

(( $# == 2 )) || { echo "usage: needs-preview.sh BASE HEAD" >&2; exit 2; }

if [[ "${FORCE_PREVIEW:-}" == true ]]; then
  echo "Preview: forced by the preview label" >&2
  echo true
  exit 0
fi

# --no-renames: a file moved out of frontend/ also counts, as a deletion
changed="$(git diff --name-only --no-renames "$1" "$2" -- frontend/)"
visible="$(grep -E '^frontend/(src/|public/|(index\.html|Containerfile|\.dockerignore)$)' <<<"$changed" || true)"

if [[ -n "$visible" ]]; then
  echo "Preview: the pull request changes the frontend" >&2
  sed 's/^/  /' <<<"$visible" >&2
  echo true
else
  echo "No preview: nothing the frontend serves changes. Add the preview label to the pull request to get one" >&2
  echo false
fi
