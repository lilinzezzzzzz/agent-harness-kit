#!/usr/bin/env bash
# 只在来源明确时输出一个提交 ID，避免将过期跟踪引用当成本次抓取结果。
set -euo pipefail

if [[ $# != 2 || -z "$1" || "$1" == -* || "$2" != refs/heads/* ]] ||
    ! git check-ref-format "$2"; then
    echo 'Usage: bash fetch-remote-base.sh REMOTE refs/heads/BRANCH' >&2
    exit 2
fi
remote=$1
ref=$2
git remote get-url "$remote" >/dev/null
git fetch --no-tags --no-recurse-submodules "$remote" "$ref"
sha=$(git rev-parse --verify 'FETCH_HEAD^{commit}')

# FETCH_HEAD 可能被并发 fetch 覆盖。只接受与完整远端引用一致的结果。
advertised=$(git ls-remote --exit-code --refs "$remote" "$ref")
if [[ "$advertised" != "$sha"$'\t'"$ref" ]]; then
    echo 'Remote base is ambiguous or changed during fetch. Recheck before comparing.' >&2
    exit 1
fi
printf '%s\n' "$sha"
