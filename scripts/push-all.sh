#!/usr/bin/env bash
# push-all.sh
# Utility script to ensure all local commits are pushed to the remote repository.
# This is useful when you have made many commits locally and want to sync them upstream.

set -euo pipefail

# Determine current branch
BRANCH=$(git rev-parse --abbrev-ref HEAD)

if [ -z "$BRANCH" ]; then
  echo "Unable to determine current branch. Are you in a git repository?" >&2
  exit 1
fi

echo "Pushing all commits from branch '$BRANCH' to remote 'origin'..."

git fetch origin

git push origin "$BRANCH" --follow-tags

if [ $? -eq 0 ]; then
  echo "✅ Successfully pushed all commits to origin/$BRANCH.";
else
  echo "⚠️ Push failed. Please inspect git output above for errors." >&2;
  exit 1;
fi
