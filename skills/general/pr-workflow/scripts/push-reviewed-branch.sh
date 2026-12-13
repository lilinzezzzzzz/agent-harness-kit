#!/usr/bin/env bash
# 调用方负责核实仓库、请求、门禁及推送授权。只允许创建或已核验的快进。
set -euo pipefail

if [[ $# != 6 || ( "$1" != --apply && "$1" != --dry-run ) ]]; then
    echo 'Usage: bash push-reviewed-branch.sh --dry-run|--apply REMOTE SOURCE_REF TARGET_REF absent|OLD_SHA HEAD_SHA' >&2
    exit 2
fi
mode=$1
remote=$2
source_ref=$3
target_ref=$4
expected=$5
head_sha=$6

if [[ -z "$remote" || "$remote" == -* || "$source_ref" == "$target_ref" ]]; then
    echo 'Expected a named remote and distinct source and target branches.' >&2
    exit 2
fi
for ref in "$source_ref" "$target_ref"; do
    if [[ "$ref" != refs/heads/* ]] || ! git check-ref-format "$ref"; then
        echo 'Expected a full branch ref.' >&2
        exit 2
    fi
done
push_urls=$(git remote get-url --push --all "$remote")
if [[ -z "$push_urls" || "$push_urls" == *$'\n'* ]]; then
    echo 'Expected exactly one push destination.' >&2
    exit 2
fi

export GIT_NO_REPLACE_OBJECTS=1
require_commit() {
    local actual
    if [[ ! "$1" =~ ^([0-9a-f]{40}|[0-9a-f]{64})$ ]] ||
        ! actual=$(git rev-parse --verify "${1}^{commit}") || [[ "$actual" != "$1" ]]; then
        echo 'Expected a full, locally verified commit ID.' >&2
        exit 2
    fi
}

require_commit "$head_sha"
if [[ "$expected" == absent ]]; then
    # 空期望值只允许创建。不得把查询失败解释成不存在。
    expected=''
else
    require_commit "$expected"
    if ! git merge-base --is-ancestor "$expected" "$head_sha"; then
        echo 'Cannot establish a fast-forward. Refusing to rewrite the source branch.' >&2
        exit 1
    fi
fi

args=(--no-follow-tags --recurse-submodules=no --force-with-lease="$source_ref:$expected")
if [[ "$mode" == --dry-run ]]; then
    args+=(--dry-run)
fi
git -c push.pushOption= push "${args[@]}" -- "$remote" "${head_sha}:${source_ref}"
