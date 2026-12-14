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
# 只向 Git 传递安全的跟踪映射。无法安全回写时仍能从 FETCH_HEAD 核实基线。
shared_dir=$(CDPATH= cd -P -- "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$shared_dir/git-tracking-refs.sh"
args=(--no-tags --no-recurse-submodules --refmap=)
if mappings=$(git config --get-all "remote.$remote.fetch"); then
    while IFS= read -r mapping; do
        if check_tracking_destination "$ref" "$mapping"; then
            args+=("--refmap=$mapping")
        fi
    done <<< "$mappings"
elif [[ $? != 1 ]]; then
    echo 'Cannot read remote fetch mappings.' >&2
    exit 1
fi
git fetch "${args[@]}" "$remote" "$ref"
sha=$(git rev-parse --verify 'FETCH_HEAD^{commit}')

# FETCH_HEAD 可能被并发 fetch 覆盖。只接受与完整远端引用一致的结果。
advertised=$(git ls-remote --exit-code --refs "$remote" "$ref")
if [[ "$advertised" != "$sha"$'\t'"$ref" ]]; then
    echo 'Remote base is ambiguous or changed during fetch. Recheck before comparing.' >&2
    exit 1
fi
printf '%s\n' "$sha"
