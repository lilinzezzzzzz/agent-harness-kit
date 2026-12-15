---
name: create-worktree
description: 为当前仓库创建 Git 工作树，按统一或自定义路径检出新分支并执行项目初始化。查询、清理或编写初始化脚本时不用。
---

# 创建 Git 工作树

仅在用户要求创建时使用。遵守当前宿主明确规定的检出位置，路径偏好不覆盖用户选择。

1. **选分支和基线。** 在已核实的仓库运行下方列表命令。只列本地分支，优先展示 `main`、`master`。未指定基线时脚本依次尝试本地 `main`、`master`、当前分支。遵循指定的新分支名，否则根据任务意图和 Git 工作流建议名称，缺少上下文时询问。
2. **核对路径与钩子。** 管理根目录依次取 `--base-dir`、`WORKTREE_BASE`、`~/Developer/.worktrees`。项目名取 `--project` 或主工作树目录名。默认检出到 `<根目录>/<项目名>/<分支名中所有斜杠替换为短横线>`。用户指定的 `--path` 只改变检出位置，钩子仍取 `<根目录>/<项目名>/init.sh`。相对路径从当前工作树根目录解析。
3. **一次确认后执行。** 核对钩子内容与权限，说明分支、基线、远端策略、目标路径和初始化计划。建议分支或改变已指定路径时先取得确认，已有完整授权不重复询问。

通过[创建入口](scripts/create-worktree.sh)运行共享脚本（仓库中为 `../../_shared/create-worktree.sh`，平铺安装为 `../_shared/create-worktree.sh`）。预检和创建统一使用 Bash + Git + Python 3.9+（`python3`，仅标准库）。项目钩子的依赖单独核对。`skill_dir` 取本技能目录。需要自定义检出位置时追加 `--path "$actual"`。项目参数放在 `--` 之后。

```bash
bash "$skill_dir/scripts/create-worktree.sh" --list-bases
bash "$skill_dir/scripts/create-worktree.sh" --branch "$branch" --base "$base"
```

- 存在 upstream 或对应的 `origin/<base>` 时默认先 fetch。本地一致或落后时按远程跟踪提交创建，不改主工作区。领先或分叉时退出码为 3，明确选择保留本地（`--base <base> --no-fetch`）或使用远端（`--base <remote>/<base>`）后再继续。无对应远程分支时用本地分支。
- `--dry-run` 跳过 fetch 和创建，但仍以 `WORKTREE_DRY_RUN=1` 调用已有钩子。先确认钩子遵守预检约定。实际执行时为 0，另传入 `WORKTREE_PATH`、`SOURCE_WORKTREE`、`WORKTREE_PROJECT`、`WORKTREE_BRANCH`。钩子不提供额外授权。
- 脚本在创建前排除残留 Git 登记，在初始化前后核对目录身份、所属仓库与分支。核验失败时先查 `git worktree list --porcelain -z` 和实际目录，不要向被替换的目录补跑钩子。已创建时只补未完成步骤，不自动删除或重跑创建。报告项目、基线、目标目录、HEAD 和初始化结果，钩子缺失时说明预期路径。
