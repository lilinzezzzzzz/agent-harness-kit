#!/usr/bin/env bash
set -euo pipefail

# 保留原调用路径。仓库中技能位于 skills/general/，安装后平铺在 skills/。
skills_root=$(CDPATH= cd -P -- "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
if [[ "${skills_root##*/}" == general ]]; then
  skills_root=${skills_root%/*}
fi
exec bash "$skills_root/_shared/create-worktree.sh" "$@"
