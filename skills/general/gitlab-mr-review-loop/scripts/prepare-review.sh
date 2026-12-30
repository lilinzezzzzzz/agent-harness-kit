#!/usr/bin/env bash
# 默认检出源提交。--merge 在独立仓库内检出模拟合并结果，成功时输出树 ID。
set -euo pipefail

simulate_merge=false
if [[ ${1-} == --merge ]]; then
    simulate_merge=true
    shift
fi
if [[ $# != 3 || ! $1 =~ ^[0-9a-f]{40}$ || ! $2 =~ ^[0-9a-f]{40}$ || $3 != /* ]]; then
    echo "Usage: bash prepare-review.sh [--merge] HEAD_SHA TARGET_SHA NEW_ABSOLUTE_DIRECTORY" >&2
    exit 2
fi
head_sha=$1
target_sha=$2
destination=$3
source_root=$(git rev-parse --show-toplevel)

# 不继承调用者的索引、工作树、模板或全局过滤器。不链接原仓库的对象。
review_git() {
    env -i PATH="$PATH" GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null \
        GIT_ALLOW_PROTOCOL=file GIT_NO_LAZY_FETCH=1 git -C "$destination" "$@"
}

mkdir -- "$destination"
review_git init --quiet --template=
review_git fetch --quiet --no-tags --no-recurse-submodules -- \
    "$source_root" "$head_sha" "$target_sha"
for sha in "$head_sha" "$target_sha"; do
    [[ $(review_git cat-file -t "$sha") == commit ]] || {
        echo "Expected a commit: $sha" >&2
        exit 1
    }
done

checkout_sha=$head_sha
if [[ $simulate_merge == true ]]; then
    # 空仓库尚无工作树属性。显式使用目标版本，旧 Git 则先检出目标提交。
    merge_command=(merge-tree --write-tree "$target_sha" "$head_sha")
    materialized_target=false
    if review_git --attr-source="$target_sha" version >/dev/null 2>&1; then
        merge_command=(--attr-source="$target_sha" "${merge_command[@]}")
    else
        review_git read-tree -m -u "$target_sha"
        materialized_target=true
    fi
    # 冲突时 merge-tree 也可能输出有效树。只有成功时才允许检出。
    if tree=$(review_git "${merge_command[@]}"); then
        [[ $tree =~ ^[0-9a-f]{40}$ && $(review_git cat-file -t "$tree") == tree ]] || {
            echo "Invalid merge result tree" >&2
            exit 2
        }
    else
        status=$?
        printf '%s\n' "$tree" >&2
        if [[ $status == 1 ]]; then
            echo "Merge conflict: target=$target_sha head=$head_sha" >&2
            exit 3
        fi
        echo "Merge simulation failed (git exit $status)" >&2
        exit 2
    fi
    if [[ $materialized_target == true ]]; then
        # 先还原空索引和空目录，让未变的 blob 也按合并后的属性重新检出。
        empty_tree=$(review_git mktree </dev/null)
        review_git read-tree -m -u "$target_sha" "$empty_tree"
    fi
    # 仅在临时对象库生成可检出的提交，不给主仓库增加分支或工作树。
    if [[ $target_sha != "$head_sha" ]]; then
        checkout_sha=$(review_git -c user.name=Review -c user.email=review@example.invalid \
            commit-tree "$tree" -p "$target_sha" -p "$head_sha" -m "Local merge simulation")
    fi
fi
review_git checkout --quiet --detach "$checkout_sha"
[[ $(review_git rev-parse HEAD) == "$checkout_sha" ]]

# 大小写或 Unicode 归一化可能使多个路径落到同一项。内容相同时 diff 仍可通过。
# 同时统计文件、目录与链接，用 NUL 分隔以容纳路径中的换行。
expected=$(review_git ls-tree -rtz --name-only HEAD | LC_ALL=C tr -cd '\000' | wc -c)
actual=$(
    cd "$destination" || exit 1
    find . -path ./.git -prune -o ! -path . -print0 | LC_ALL=C tr -cd '\000' | wc -c
)
if [[ $actual -ne $expected ]] || ! review_git diff --quiet --no-ext-diff --no-textconv HEAD --; then
    echo "MR snapshot has an incomplete checkout or local changes at $checkout_sha" >&2
    exit 1
fi
if [[ $simulate_merge == true ]]; then
    [[ $(review_git rev-parse 'HEAD^{tree}') == "$tree" ]]
    printf '%s\n' "$tree"
fi
