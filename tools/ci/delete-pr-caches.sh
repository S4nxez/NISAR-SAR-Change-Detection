#!/usr/bin/env bash
# Deletes the GitHub Actions caches of closed pull requests (ref refs/pull/<N>/merge). Once a pull request is closed
# nothing reads its caches again: pull requests restore the caches of their own ref or of their base branch, never
# those of another pull request, so they only take storage until GitHub evicts them after 7 days unused.
# The caches of develop and main, the ones every pull request restores, are never touched.
#
# Usage: tools/ci/delete-pr-caches.sh
#
# Run by PR preview (preview.yml) when a pull request is closed, as a step of a job that already runs, so it costs no
# extra job. It cleans every closed pull request, not only the one that triggered it: the weekly release pull request
# into main (weekly-merge.yml) is merged while its checks may still be saving caches, and those go with the next one.
# Needs gh, with GH_TOKEN (actions: write) and GITHUB_REPOSITORY.
# Cleaning up never fails the run: what cannot be listed or deleted is reported and left for GitHub to evict.
set -euo pipefail

(( $# == 0 )) || { echo "usage: delete-pr-caches.sh" >&2; exit 2; }

if ! caches="$(gh api --paginate "repos/$GITHUB_REPOSITORY/actions/caches?per_page=100" \
  --jq '.actions_caches[] | "\(.id) \(.ref)"')"; then
  echo "::warning::Could not list the Actions caches, left for GitHub to evict"
  exit 0
fi

deleted=0 failed=0 open_prs=" " closed_prs=" "
while read -r id ref; do
  [[ "$ref" =~ ^refs/pull/([1-9][0-9]*)/merge$ ]] || continue
  pr="${BASH_REMATCH[1]}"
  if [[ "$open_prs" == *" $pr "* ]]; then continue; fi
  if [[ "$closed_prs" != *" $pr "* ]]; then
    if ! state="$(gh api "repos/$GITHUB_REPOSITORY/pulls/$pr" --jq .state)"; then
      echo "::warning::Could not read the state of #$pr, its caches are kept"
      open_prs+="$pr "
      continue
    fi
    if [[ "$state" != closed ]]; then open_prs+="$pr "; continue; fi
    closed_prs+="$pr "
  fi
  if gh api -X DELETE "repos/$GITHUB_REPOSITORY/actions/caches/$id" >/dev/null; then
    deleted=$((deleted + 1))
  else
    failed=$((failed + 1))
  fi
done <<< "$caches"

echo "Deleted $deleted caches of closed pull requests"
if (( failed > 0 )); then echo "::warning::Could not delete $failed caches, left for GitHub to evict"; fi
exit 0
