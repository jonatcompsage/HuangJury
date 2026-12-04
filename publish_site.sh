#!/bin/zsh
# Publish the site: push the app/ folder to the gh-pages branch, which GitHub Pages serves.
# Run after committing. The page itself is static, so this is all a release needs.
set -e
cd "$(dirname "$0")"
git diff --quiet && git diff --cached --quiet || { echo "Commit your changes first."; exit 1; }
git push origin main
git push origin "$(git subtree split --prefix app main)":refs/heads/gh-pages --force
echo "Published. GitHub takes a minute or two to update the site."
