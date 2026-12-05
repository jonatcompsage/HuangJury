#!/bin/zsh
# Publish the site to https://huangjury.ai : upload the app/ folder to its S3 bucket and tell CloudFront to refresh.
# The dataset folder is not uploaded (the app no longer links to it). Needs the AWS command line tool, signed in.
set -e
cd "$(dirname "$0")"
# the live site is published from main only; feature branches hold unreleased work
if [ "$(git branch --show-current)" != "main" ]; then echo "refusing to publish: the current branch is $(git branch --show-current), not main"; exit 1; fi
aws s3 sync app/ s3://huangjury-ai-site/ --exclude "data/dataset/*" --exclude "data/counter*.json" --exclude ".nojekyll" --exclude "*.DS_Store" --cache-control "public, max-age=300" --delete
# the page itself is always re-checked, so a reload picks up a new version at once (its scripts and styles carry a version stamp)
aws s3 cp app/index.html s3://huangjury-ai-site/index.html --cache-control "no-cache" --content-type "text/html; charset=utf-8" --only-show-errors
aws cloudfront create-invalidation --distribution-id E26THLZ5600TIM --paths "/*" --query 'Invalidation.Status' --output text
echo "Published to https://huangjury.ai (changes show within a minute or two)."
