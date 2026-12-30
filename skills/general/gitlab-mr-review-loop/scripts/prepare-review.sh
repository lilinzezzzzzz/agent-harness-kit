#!/usr/bin/env bash
# 在全新目录中检出两个已核实提交中的源提交，保留目标历史供集成检查。
set -euo pipefail

if [[ $# != 3 || ! $1 =~ ^[0-9a-f]{40}$ || ! $2 =~ ^[0-9a-f]{40}$ || $3 != /* ]]; then
    echo "Usage: bash prepare-review.sh HEAD_SHA TARGET_SHA NEW_ABSOLUTE_DIRECTORY" >&2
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
review_git checkout --quiet --detach "$head_sha"
[[ $(review_git rev-parse HEAD) == "$head_sha" ]]

# 大小写或 Unicode 归一化可能使多个路径落到同一项。内容相同时 diff 仍可通过。
# 同时统计文件、目录与链接，用 NUL 分隔以容纳路径中的换行。
expected=$(review_git ls-tree -rtz --name-only HEAD | LC_ALL=C tr -cd '\000' | wc -c)
actual=$(
    cd "$destination" || exit 1
    find . -path ./.git -prune -o ! -path . -print0 | LC_ALL=C tr -cd '\000' | wc -c
)
if [[ $actual -ne $expected ]] || ! review_git diff --quiet --no-ext-diff --no-textconv HEAD --; then
    echo "MR snapshot has an incomplete checkout or local changes at $head_sha" >&2
    exit 1
fi
