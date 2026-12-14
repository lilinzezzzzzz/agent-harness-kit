#!/usr/bin/env bash
# 调用方核实仓库、请求、门禁和授权。删除还须确认已合并及默认分支身份。
set -euo pipefail

if [[ $# != 6 && $# != 7 ]]; then
    echo 'Usage: bash push-reviewed-branch.sh --dry-run|--apply REMOTE SOURCE_REF TARGET_REF absent|OLD_SHA HEAD_SHA' >&2
    echo '       bash push-reviewed-branch.sh --dry-run-delete-merged|--delete-merged REMOTE SOURCE_REF TARGET_REF DEFAULT_REF APPROVED_SHA APPROVED_PUSH_URL' >&2
    exit 2
fi
mode=$1
remote=$2
source_ref=$3
target_ref=$4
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

# 仓库中技能位于 skills/general/，安装后平铺在 skills/。
skills_root=$(CDPATH= cd -P -- "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
if [[ "${skills_root##*/}" == general ]]; then
    skills_root=${skills_root%/*}
fi
source "$skills_root/_shared/git-tracking-refs.sh"

git_cmd=(git -c push.pushOption= -c push.autoSetupRemote=false)
destination=$remote
case "$mode" in
    --apply|--dry-run)
        if [[ $# != 6 ]]; then
            echo 'Unexpected argument for publication.' >&2
            exit 2
        fi
        require_commit "$head_sha"
        expected=$5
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
        refspec="${head_sha}:${source_ref}"
        ;;
    --delete-merged|--dry-run-delete-merged)
        approved_url=${7-}
        if [[ -z "$approved_url" || "$approved_url" != "$push_urls" ||
              "$approved_url" == *'='* || "$approved_url" == *$'\r'* ]]; then
            echo 'Missing, changed or unsupported approved push destination.' >&2
            exit 2
        fi
        default_ref=$5
        if [[ "$default_ref" != refs/heads/* || "$source_ref" == "$default_ref" ]] ||
            ! git check-ref-format "$default_ref"; then
            echo 'Expected a verified default branch distinct from the source.' >&2
            exit 2
        fi
        # 经平台核实的原 head 可能不在本地对象库中，不能用当前 HEAD 代替。
        if [[ ! "$head_sha" =~ ^([0-9a-f]{40}|[0-9a-f]{64})$ || "$head_sha" =~ ^0+$ ]]; then
            echo 'Expected the full nonzero source commit ID approved for deletion.' >&2
            exit 2
        fi
        expected=$head_sha
        refspec=":${source_ref}"
        # 已解析的地址不能再经 remote 名称或 URL 重写规则解析一次。
        # 用本次命令独有的完整前缀映射到核准地址，不写入任何 Git 配置文件。
        destination="pr-mr-cleanup-$$-$RANDOM-$RANDOM"
        git_cmd+=(-c "url.$approved_url.insteadOf=$destination"
                  -c "url.$approved_url.pushInsteadOf=$destination")
        ;;
    *)
        echo 'Unknown operation.' >&2
        exit 2
        ;;
esac

args=(--no-follow-tags --recurse-submodules=no --force-with-lease="$source_ref:$expected")
if [[ "$mode" == --dry-run || "$mode" == --dry-run-delete-merged ]]; then
    args+=(--dry-run)
fi
if mappings=$(git config --get-all "remote.$remote.fetch"); then
    while IFS= read -r mapping; do
        check_tracking_destination "$source_ref" "$mapping" || exit 1
    done <<< "$mappings"
elif [[ $? != 1 ]]; then
    echo 'Cannot verify remote fetch mappings.' >&2
    exit 1
fi
"${git_cmd[@]}" push "${args[@]}" -- "$destination" "$refspec"
