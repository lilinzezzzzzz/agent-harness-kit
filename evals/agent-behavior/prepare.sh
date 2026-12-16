#!/usr/bin/env bash
# 在调用方指定的新目录内生成对照组。仅使用当前同步器，不执行历史版本的脚本。
set -euo pipefail

if [[ $# -lt 1 || $# -gt 2 || -z "$1" ]]; then
    echo "Usage: bash evals/agent-behavior/prepare.sh NEW_DIRECTORY [codex|agy]" >&2
    exit 2
fi

case "${2-codex}" in
    codex) target=1; references=references ;;
    agy|antigravity) target=2; references=skills/_references ;;
    *) echo "Expected codex or agy" >&2; exit 2 ;;
esac

unset CDPATH
suite="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
root="$(cd "$suite/../.." && pwd -P)"
baseline=1ed0c31414cb51c4e754d1554a07496ce1531878
if ! git -C "$root" cat-file -e "$baseline^{commit}"; then
    echo "Missing evaluation baseline $baseline. Use a checkout with the full history." >&2
    exit 3
fi
destination=$1
[[ "$destination" = /* ]] || destination="$PWD/$destination"
if [[ "$destination" == *$'\n'* ]]; then
    echo "Output path must not contain a newline" >&2
    exit 2
fi
mkdir -- "$destination"
output="$(cd "$destination" && pwd -P)"
export HOME="$output/home" TMPDIR="$output/tmp"
mkdir "$HOME" "$TMPDIR" "$output/A" "$output/previous"

git -C "$root" archive "$baseline" rules/baseline.md rules/references skills configs |
    tar -x -C "$output/previous"
cp "$root/sync-agents.sh" "$output/previous/"

prepare_profile() {
    local source_dir="$1"
    local profile_root="$output/$2"
    export CODEX_ROOT="$profile_root" ANTIGRAVITY_ROOT="$profile_root"
    printf '1\n%s\n' "$target" | bash "$source_dir/sync-agents.sh"
    printf '2\n%s\n1\n' "$target" | bash "$source_dir/sync-agents.sh"
    test -s "$profile_root/AGENTS.md"
    test -d "$profile_root/skills/api-endpoint-analyzer"
    diff -qr "$source_dir/rules/references" "$profile_root/$references"
}

prepare_profile "$output/previous" B
prepare_profile "$root" C
if [[ "$target" = 1 ]]; then
    # 仅 Codex 带项目指令加载策略，不复制用户配置或凭据。
    grep -E '^project_doc_max_bytes[[:space:]]*=[[:space:]]*[0-9]+[[:space:]]*$' \
        "$root/configs/codex/config.toml" > "$output/C/config.toml"
fi
for profile in A B C; do
    inputs="$output/$profile-input"
    mkdir -p "$inputs/sdk"
    cp "$suite"/fixtures/*.md "$suite/../shared/fixtures/fees.md" "$inputs/"
    cp "$suite"/fixtures/sdk/*.py "$inputs/sdk/"
done
printf 'Prepared A (empty), B (%s), C (working tree) in %s\n' "$baseline" "$output"
