#!/bin/sh
# main을 고친 뒤 실행하면 main과 게시 브랜치(gh-pages)를 함께 올립니다.
set -e
cd "$(dirname "$0")"
git add -A
git commit -m "${1:-Update pages}" || true
git push origin main
git push origin main:gh-pages --force
