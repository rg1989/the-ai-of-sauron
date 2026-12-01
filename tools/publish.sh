#!/bin/sh
# One snapshot commit on the public repository's main: the tree of a commit here, without its history (CLAUDE.md,
# "Git"). The owner's word for each run.
#
#   tools/publish.sh [<commit>] ["<message>"]      default: main, "Update <date>"
#
# The new commit's only parent is the public main (none the first time) and its author is the owner's public
# identity, so the private history and the local git identity never reach the public repository. The script stops
# when gitleaks finds a secret in the tree. A push of anything else to `public` is refused by .git/hooks/pre-push
# (not in git: it holds the private names it looks for).
set -eu
tree=${1:-main}
message=${2:-"Update $(date +%Y-%m-%d)"}

GH_TOKEN=$(gh auth token -u rg1989)
GIT_AUTHOR_NAME=rg1989
GIT_AUTHOR_EMAIL=19391221+rg1989@users.noreply.github.com
GIT_COMMITTER_NAME=$GIT_AUTHOR_NAME
GIT_COMMITTER_EMAIL=$GIT_AUTHOR_EMAIL
export GH_TOKEN GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL GIT_COMMITTER_NAME GIT_COMMITTER_EMAIL

scan=$(mktemp -d)
trap 'rm -rf "$scan"' EXIT
git archive "$tree" | tar -x -C "$scan"
gitleaks dir "$scan" --no-banner --redact

if git fetch --quiet public main 2>/dev/null; then
  commit=$(git commit-tree "$tree^{tree}" -p FETCH_HEAD -m "$message")
else
  commit=$(git commit-tree "$tree^{tree}" -m "$message") # the first snapshot: no parent
fi
git push public "$commit:refs/heads/main"
echo "Published $commit"
