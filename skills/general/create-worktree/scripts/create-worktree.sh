#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
用法:
  create-worktree.sh --list-bases
  create-worktree.sh --branch <name> [选项] [-- <init.sh 参数...>]

通用 Git worktree 创建脚本：
  1. 默认按本地分支选择基础分支（优先 main，其次 master，否则当前分支；可用 --base 覆盖）
  2. 若本地基础分支存在对应远程分支（upstream 或 origin/<base>），默认先 git fetch：
     - 本地与远端一致或仅落后远端：直接基于远端最新提交创建 worktree（不改动主工作区）
     - 本地领先远端或分叉：退出码 3 中止，提示显式选择本地或远端基线
     - 无对应远程分支：直接基于本地分支创建
  3. 默认路径为 ~/Developer/.worktrees/<project>/<flat-branch>（分支名中的 "/" 替换为 "-"）
  4. 创建后查找 ~/Developer/.worktrees/<project>/init.sh，存在则执行；不存在则跳过初始化并提示

选项:
  --list-bases        仅列出本地分支作为基础分支候选（main、master 排在最前）
  --branch <name>     新分支名（必填，例如 feature/ws-2280）
  --base <ref>        基础分支或引用（默认自动选择本地 main/master/当前分支）
  --path <dir>        显式指定新 worktree 路径（覆盖默认路径）
  --project <name>    显式指定项目名（默认取主工作树目录名）
  --base-dir <dir>    worktree 根目录（默认取 WORKTREE_BASE 或 ~/Developer/.worktrees）
  --no-fetch          跳过 git fetch，并直接使用本地基础分支不对齐远端
  --dry-run           仅执行检查并打印将运行的步骤，不修改 Git 状态或目录；若存在 init.sh 会以 WORKTREE_DRY_RUN=1 调用（init.sh 需自行遵守预检无副作用）
  -h, --help          显示此帮助信息
  --                  其后所有参数原样透传给项目 init.sh（例如 -- --with-playwright）
EOF
}

list_bases_only=0
target_branch=""
base_ref=""
custom_path=""
project_name=""
worktree_base="${WORKTREE_BASE:-$HOME/Developer/.worktrees}"
no_fetch=0
dry_run=0
init_args=()

while [ "$#" -gt 0 ]; do
  case "$1" in
    --list-bases)
      list_bases_only=1
      shift
      ;;
    --branch)
      if [ "$#" -lt 2 ]; then
        printf '%s\n' '参数 --branch 缺少分支名。' >&2
        exit 2
      fi
      target_branch="$2"
      shift 2
      ;;
    --base)
      if [ "$#" -lt 2 ]; then
        printf '%s\n' '参数 --base 缺少基线引用。' >&2
        exit 2
      fi
      base_ref="$2"
      shift 2
      ;;
    --path)
      if [ "$#" -lt 2 ]; then
        printf '%s\n' '参数 --path 缺少目录路径。' >&2
        exit 2
      fi
      custom_path="$2"
      shift 2
      ;;
    --project)
      if [ "$#" -lt 2 ]; then
        printf '%s\n' '参数 --project 缺少项目名。' >&2
        exit 2
      fi
      project_name="$2"
      shift 2
      ;;
    --base-dir)
      if [ "$#" -lt 2 ]; then
        printf '%s\n' '参数 --base-dir 缺少目录路径。' >&2
        exit 2
      fi
      worktree_base="$2"
      shift 2
      ;;
    --no-fetch)
      no_fetch=1
      shift
      ;;
    --dry-run)
      dry_run=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    --)
      shift
      init_args=("$@")
      break
      ;;
    *)
      printf '未知参数: %s（如需传给项目 init.sh，请放在 -- 之后）\n' "$1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

current_root="$(git rev-parse --show-toplevel)"
cd "$current_root"

list_local_bases() {
  local all_branches
  all_branches="$(git for-each-ref --sort=refname --format='%(refname:short)' refs/heads)"
  if printf '%s\n' "$all_branches" | grep -Fxq 'main'; then
    printf '%s\n' 'main'
  fi
  if printf '%s\n' "$all_branches" | grep -Fxq 'master'; then
    printf '%s\n' 'master'
  fi
  printf '%s\n' "$all_branches" | awk '$0 != "" && $0 != "main" && $0 != "master" { print }'
}

if [ "$list_bases_only" -eq 1 ]; then
  list_local_bases
  exit 0
fi

if [ -z "$target_branch" ]; then
  printf '%s\n' '必须通过 --branch <name> 指定新分支名。' >&2
  exit 2
fi

if ! git check-ref-format --branch "$target_branch" >/dev/null 2>&1; then
  printf '无效的 Git 分支名: %s\n' "$target_branch" >&2
  exit 2
fi

if git show-ref --verify --quiet "refs/heads/$target_branch"; then
  printf '目标分支已存在: %s（按规则不覆盖已有分支，请更换分支名）。\n' "$target_branch" >&2
  exit 1
fi

detect_primary_worktree() {
  git worktree list --porcelain | awk '
    /^worktree / { path = substr($0, 10); is_bare = 0; next }
    /^bare$/     { is_bare = 1; next }
    /^$/         { if (path != "" && !is_bare) { print path; found = 1; exit } path = ""; is_bare = 0 }
    END          { if (!found && path != "" && !is_bare) { print path } }
  '
}

primary_root="$(detect_primary_worktree)"
if [ -z "$primary_root" ]; then
  printf '%s\n' '未能识别当前仓库的主工作树根目录。' >&2
  exit 1
fi

if [ -z "$project_name" ]; then
  project_name="$(basename "$primary_root")"
fi

worktree_base="${worktree_base/#\~/$HOME}"
init_script="$worktree_base/$project_name/init.sh"

if [ -n "$custom_path" ]; then
  target_root="${custom_path/#\~/$HOME}"
  if [[ "$target_root" != /* ]]; then
    target_root="$current_root/$target_root"
  fi
else
  flat_name="${target_branch//\//-}"
  target_root="$worktree_base/$project_name/$flat_name"
fi

if [ -e "$target_root" ]; then
  printf '目标路径已存在: %s（请更换分支名或 --path）。\n' "$target_root" >&2
  exit 1
fi

# 默认基础分支：优先本地 main，其次 master，否则当前本地分支
if [ -z "$base_ref" ]; then
  if git show-ref --verify --quiet 'refs/heads/main'; then
    base_ref="main"
  elif git show-ref --verify --quiet 'refs/heads/master'; then
    base_ref="master"
  else
    base_ref="$(git symbolic-ref --quiet --short HEAD || true)"
    if [ -z "$base_ref" ]; then
      printf '%s\n' '未能确定默认基础分支（当前为 detached HEAD 且无本地 main/master），请通过 --base 指定。' >&2
      exit 2
    fi
  fi
fi

resolved_base="$base_ref"
base_note="$base_ref"

if git show-ref --verify --quiet "refs/heads/$base_ref"; then
  if [ "$no_fetch" -eq 1 ]; then
    base_note="$base_ref (使用本地分支，已跳过远端同步)"
  else
    remote_ref="$(git rev-parse --abbrev-ref --symbolic-full-name "${base_ref}@{upstream}" 2>/dev/null || true)"
    if [ -z "$remote_ref" ] && git show-ref --verify --quiet "refs/remotes/origin/$base_ref"; then
      remote_ref="origin/$base_ref"
    fi

    if [ -n "$remote_ref" ]; then
      remote_name="${remote_ref%%/*}"
      if git remote | grep -Fxq "$remote_name"; then
        if [ "$dry_run" -eq 1 ]; then
          printf '[dry-run] git fetch %s\n' "$remote_name"
        else
          git fetch "$remote_name"
        fi
      fi

      read -r ahead behind < <(git rev-list --left-right --count "$base_ref...$remote_ref")
      if [ "$ahead" -gt 0 ]; then
        printf '本地基础分支 %s 领先远端 %s（ahead=%s, behind=%s），未自动覆盖。\n' "$base_ref" "$remote_ref" "$ahead" "$behind" >&2
        printf '请显式选择基线：保留本地提交用 --base %s --no-fetch，使用远端提交用 --base %s。\n' "$base_ref" "$remote_ref" >&2
        exit 3
      fi

      resolved_base="$remote_ref"
      if [ "$behind" -gt 0 ]; then
        base_note="$remote_ref (由本地 $base_ref 自动对齐远端最新)"
      else
        base_note="$remote_ref (与本地 $base_ref 同步)"
      fi
    else
      base_note="$base_ref (仅本地分支，无对应远程分支)"
    fi
  fi
else
  if [ "$no_fetch" -eq 0 ] && [[ "$base_ref" == */* ]]; then
    remote_candidate="${base_ref%%/*}"
    if git remote | grep -Fxq "$remote_candidate"; then
      if [ "$dry_run" -eq 1 ]; then
        printf '[dry-run] git fetch %s\n' "$remote_candidate"
      else
        git fetch "$remote_candidate"
      fi
    fi
  fi
fi

if ! git rev-parse --verify --quiet "${resolved_base}^{commit}" >/dev/null; then
  printf '无效的基线引用: %s（请确认分支或远程跟踪引用存在）。\n' "$resolved_base" >&2
  exit 1
fi

if [ "$dry_run" -eq 1 ]; then
  printf '[dry-run] mkdir -p %s\n' "$(dirname "$target_root")"
  printf '[dry-run] git worktree add --no-track -b %s %s %s\n' "$target_branch" "$target_root" "$resolved_base"
  branch_status="would create $target_branch (from $base_note)"
else
  mkdir -p "$(dirname "$target_root")"
  git worktree add --no-track -b "$target_branch" "$target_root" "$resolved_base"
  branch_status="created $target_branch (from $base_note)"
fi

init_status=""
if [ -f "$init_script" ]; then
  if [ "$dry_run" -eq 1 ]; then
    printf '[dry-run] bash %s%s\n' "$init_script" "${init_args[*]:+ ${init_args[*]}}"
  fi
  WORKTREE_PATH="$target_root" \
  SOURCE_WORKTREE="$primary_root" \
  WORKTREE_PROJECT="$project_name" \
  WORKTREE_BRANCH="$target_branch" \
  WORKTREE_DRY_RUN="$dry_run" \
  bash "$init_script" ${init_args[@]+"${init_args[@]}"}
  if [ "$dry_run" -eq 1 ]; then
    init_status="dry-run ($init_script)"
  else
    init_status="ran ($init_script)"
  fi
else
  init_status="skipped（未找到 ${init_script}，未执行项目初始化）"
fi

printf '\nWorktree 创建%s:\n' "$([ "$dry_run" -eq 1 ] && printf '预检完成' || printf '完成')"
printf '  project: %s\n' "$project_name"
printf '  target:  %s\n' "$target_root"
printf '  branch:  %s\n' "$branch_status"
printf '  init:    %s\n' "$init_status"
