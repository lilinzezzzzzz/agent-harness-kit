#!/usr/bin/env bash
# 从项目根目录调用。检查函数由评审者提供，不从 MR 中加载。
set -euo pipefail

if [[ $# != 3 || $3 != /* || ! -f $3 || ! -r $3 ]]; then
    echo "Usage: bash run-review.sh HEAD_SHA TARGET_SHA ABSOLUTE_CHECKS_FILE" >&2
    exit 2
fi
head_sha=$1
target_sha=$2
checks_file=$3
script_dir=$(CDPATH= cd -P -- "$(dirname "${BASH_SOURCE[0]}")" && pwd)
prepare="$script_dir/prepare-review.sh"

# 不把调用方的工作树、对象库或索引带进副本。
git_vars=$(git rev-parse --local-env-vars)
while IFS= read -r name; do unset "$name"; done <<< "$git_vars"

run_snapshot_check() (
    local directory=$1 revision=$2 expected=$3 check=$4
    cd -P -- "$directory" || exit 1
    [[ $(git rev-parse --show-toplevel) == "$PWD" && $(git rev-parse "$revision") == "$expected" ]] || {
        echo "Unexpected repository or revision for $check" >&2
        exit 1
    }
    local changes
    changes=$(git --no-optional-locks status --porcelain --ignored --untracked-files=all) || exit 1
    if [[ -n $changes ]]; then
        echo "Refusing to run $check on a dirty snapshot" >&2
        exit 1
    fi
    # 独立 Bash 不继承外层 if / || 对 errexit 的抑制。
    bash -eo pipefail -c '
        source "$1"
        declare -F "$2" >/dev/null || { echo "Missing check: $2" >&2; exit 2; }
        "$2"
    ' review-check "$checks_file" "$check"
)

review_tmp=$(mktemp -d /tmp/agent-task.XXXXXX)
readonly review_tmp
trap 'rm -r -- "$review_tmp" || exit 1' EXIT
bash "$prepare" "$head_sha" "$target_sha" "$review_tmp/source" || exit 1
source_status=0
run_snapshot_check "$review_tmp/source" HEAD "$head_sha" verify_review || source_status=$?

# 源检查结束后才创建组合副本，拒绝复用源检查预先写出的目录。
merge_status=0
combined_status=skipped
if merged_tree=$(bash "$prepare" --merge "$head_sha" "$target_sha" "$review_tmp/combined"); then
    printf 'target=%s head=%s merged_tree=%s\n' "$target_sha" "$head_sha" "$merged_tree" >&2
    combined_status=0
    run_snapshot_check "$review_tmp/combined" 'HEAD^{tree}' "$merged_tree" verify_combination || combined_status=$?
else
    merge_status=$?
fi
printf 'source=%s merge_prepare=%s combined=%s\n' "$source_status" "$merge_status" "$combined_status" >&2
if [[ $source_status != 0 ]]; then exit "$source_status"; fi
if [[ $merge_status != 0 ]]; then exit "$merge_status"; fi
exit "$combined_status"
