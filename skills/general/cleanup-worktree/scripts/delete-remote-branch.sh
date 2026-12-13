#!/usr/bin/env bash
# 由调用方核对目标身份和用户授权。这里将删除条件绑定到批准时的完整远端 SHA。
set -euo pipefail

if [[ $# != 4 || ( $1 != --dry-run && $1 != --apply ) ]]; then
    echo "Usage: bash delete-remote-branch.sh --dry-run|--apply REMOTE refs/heads/BRANCH APPROVED_SHA" >&2
    exit 2
fi
mode=$1
remote=$2
ref=$3
approved_sha=$4

if [[ -z "$remote" || "$remote" == -* || "$ref" != refs/heads/* ]] ||
    ! git check-ref-format "$ref"; then
    echo 'Expected a named remote and a full branch ref.' >&2
    exit 2
fi
if [[ ! "$approved_sha" =~ ^([0-9a-f]{40}|[0-9a-f]{64})$ || "$approved_sha" =~ ^0+$ ]]; then
    echo 'Expected the full nonzero commit ID approved for deletion.' >&2
    exit 2
fi

# 同一个远端名可能配置多条推送地址，不能把单一目标的授权扩展到其他仓库。
push_urls="$(git remote get-url --push --all "$remote")"
if [[ -z "$push_urls" || "$push_urls" == *$'\n'* ]]; then
    echo 'Expected exactly one push destination.' >&2
    exit 2
fi

args=(--force-with-lease="$ref:$approved_sha" --delete)
if [[ "$mode" == --dry-run ]]; then
    args+=(--dry-run)
fi
git push "${args[@]}" -- "$remote" "$ref"
