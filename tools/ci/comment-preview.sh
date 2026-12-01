#!/usr/bin/env bash
# Deploys the preview of a pull request because someone commented "preview" (or "/preview") on it, whatever it changes.
#
# Usage: tools/ci/comment-preview.sh PR_NUMBER COMMENT_ID USER
#   COMMENT_BODY   (environment) the comment: anything but preview or /preview, whatever the case, does nothing
#   WAIT_SECONDS   how long to wait for a run in progress to finish (default: 180)
#   POLL_SECONDS   how often to look at it (default: 10)
#
# It adds the preview label to the pull request, so its next pushes keep the preview too, and runs the last PR preview
# run (preview.yml) of its last commit again, which finds the label. A label added with the workflow's token starts no
# run, hence the second step. A run still in progress after the wait is deploying the preview already.
#
# Only for users with write access, and for pull requests PR preview deploys: open, into develop, from a branch of this
# repository and not Dependabot's. The comment gets a rocket, or a confused face and a reply saying why not; from users
# without write access it is ignored, so strangers can't make the bot write.
#
# Run by Preview comment (preview-comment.yml). Needs gh, with GH_TOKEN (actions, issues and pull-requests: write) and
# GITHUB_REPOSITORY. Exits 1 if the preview could not be started, 2 on usage errors.
set -euo pipefail

(( $# == 3 )) || { echo "usage: comment-preview.sh PR_NUMBER COMMENT_ID USER" >&2; exit 2; }
pr="$1" comment="$2" user="$3"
[[ "$pr" =~ ^[1-9][0-9]*$ && "$comment" =~ ^[1-9][0-9]*$ ]] \
  || { echo "comment-preview: PR_NUMBER and COMMENT_ID must be numbers, got '$pr' and '$comment'" >&2; exit 2; }
[[ "$user" =~ ^[A-Za-z0-9-]+$ ]] || { echo "comment-preview: '$user' is not a user name" >&2; exit 2; }
WAIT_SECONDS="${WAIT_SECONDS:-180}" POLL_SECONDS="${POLL_SECONDS:-10}"
REPO="repos/$GITHUB_REPOSITORY"

body="${COMMENT_BODY:-}"
if [[ ! "${body,,}" =~ ^[[:space:]]*/?preview[[:space:]]*$ ]]; then
  echo "Not a preview comment"
  exit 0
fi

# The permission, not the comment's author_association, which says CONTRIBUTOR or NONE of some users with access
permission="$(gh api "$REPO/collaborators/$user/permission" --jq .permission)" || permission=""
if [[ "$permission" != admin && "$permission" != write ]]; then
  echo "::notice title=Preview comment::$user has no write access, ignored"
  exit 0
fi

react() { gh api "$REPO/issues/comments/$comment/reactions" -f content="$1" >/dev/null || true; }

refuse() {
  echo "::error title=Preview comment::$1"
  react confused
  gh api "$REPO/issues/$pr/comments" -f body="No preview of this pull request was started: $1" >/dev/null || true
  exit 1
}

pull="$(gh api "$REPO/pulls/$pr" --jq '[.state, .base.ref, .head.sha, (.head.repo.full_name // "-"), .user.login] | join(" ")')" \
  || refuse "it could not be read."
read -r state base sha head_repo author <<<"$pull"
[[ "$state" == open ]] || refuse "it is closed."
[[ "$base" == develop ]] || refuse "only pull requests into \`develop\` get one, this one goes into \`$base\`."
[[ "$head_repo" == "$GITHUB_REPOSITORY" ]] || refuse "it comes from a fork, whose code must not run on the Pi."
[[ "$author" != "dependabot[bot]" ]] || refuse "Dependabot's get none."

# Creates the label if the repository doesn't have it. Before looking at the runs: a run that starts now finds it
gh api "$REPO/issues/$pr/labels" -f 'labels[]=preview' >/dev/null || refuse "the \`preview\` label could not be added."

# The last run of this commit that may deploy. preview.yml's run-name tells them from those of other labels and closings
last_run() {
  gh api "$REPO/actions/workflows/preview.yml/runs?event=pull_request&head_sha=$sha&per_page=50" \
    --jq "[.workflow_runs[] | select(.display_title | startswith(\"Preview of #$pr: \"))] | sort_by(.created_at) | last | select(. != null) | \"\\(.id) \\(.status)\""
}

waited=0
while true; do
  run="$(last_run)" || refuse "its runs could not be listed, try again."
  read -r id status <<<"$run"
  if [[ "${status:-}" == completed ]] || (( waited >= WAIT_SECONDS )); then break; fi
  sleep "$POLL_SECONDS"
  waited=$((waited + POLL_SECONDS))
done

if [[ -z "$run" ]]; then
  refuse "its last commit has no preview run to repeat (GitHub starts none while it conflicts with \`develop\`). It has the \`preview\` label now: the next push deploys it."
elif [[ "$status" == completed ]]; then
  gh api -X POST "$REPO/actions/runs/$id/rerun" >/dev/null \
    || refuse "run $id could not be repeated (GitHub allows it for 30 days). It has the \`preview\` label now: the next push deploys it."
  echo "Preview of #$pr: running $id again"
else
  echo "Preview of #$pr: run $id is already deploying it"
fi
react rocket
