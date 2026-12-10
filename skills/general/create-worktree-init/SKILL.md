---
name: create-worktree-init
description: >-
  分析 Git 项目的 worktree 初始化需求，生成或按请求更新配合 create-worktree 使用的项目专属
  init.sh 脚本（~/Developer/.worktrees/<project>/init.sh）。用于盘点被 Git 忽略的本地文件、
  依赖安装、可选重步骤开关和初始化验证；不用于直接创建或清理 Git worktree。
---

# Worktree 环境设置

依据项目实际内容，为 `create-worktree` 配套生成可审阅、幂等且安全的项目专属初始化脚本 `init.sh`。

## 范围与授权边界

- 默认交付可审阅的候选内容（项目盘点清单与 `init.sh` 脚本草案）；仅在用户明确要求落盘或更新时，才写入 `~/Developer/.worktrees/<project>/init.sh`（随 `WORKTREE_BASE` 联动）并设置可执行权限（`chmod +x`）。项目专属 `init.sh` 属于本机/项目钩子，不放入通用规则或技能仓库。
- 对密钥、凭据和可能指向共享或生产资源的配置，仅在用户已明确授权从主工作树复制到目标 worktree 用于该用途时，才写入复制逻辑；项目需要但缺少复制授权的文件列为待配置项。绝不输出秘密值，也不将其写入脚本、样例或日志。
- 启动常驻服务、清理数据或连接外部业务系统属于独立选择，不要隐含加入初始化脚本。
- 未经仓库证据证实的命令、工具版本、环境变量或本地路径不得当作通用默认值；无法证实的命令标为待验证。

## `init.sh` 钩子契约

`create-worktree` 创建新 worktree 后，若 `~/Developer/.worktrees/<project>/init.sh` 存在，会执行 `bash <init.sh>` 并注入以下环境变量，同时将 `--` 之后的参数原样透传为 `"$@"`：

- `WORKTREE_PATH`：新创建的 worktree 绝对路径
- `SOURCE_WORKTREE`：主工作树绝对路径（作为忽略文件复制来源）
- `WORKTREE_PROJECT`：项目名（默认取主工作树目录名）
- `WORKTREE_BRANCH`：新创建的分支名
- `WORKTREE_DRY_RUN`：预检标志（`1` 为 dry-run，`0` 为实际执行）

## 执行步骤

1. **盘点项目与基线。**
   - 确定当前仓库主工作树路径、项目名、目标分支和现有工作树状态。
   - 检查是否已有 `~/Developer/.worktrees/<project>/init.sh`、`.gitignore`、适用的项目指令、依赖锁文件、版本约束（如 `.python-version`、`.nvmrc`、`mise.toml`、`pyproject.toml`、`package.json`）、初始化文档及配置实际加载路径。
   - 遵守仓库的搜索排除规则，不输出密钥内容。

2. **分类初始化需求。**
   - **需复制的忽略文件**：核对候选路径在 `SOURCE_WORKTREE` 中存在且被 Git 忽略，不把已跟踪文件纳入复制；在不跟随符号链接的前提下检查文件类型（符号链接标明处理方式，不盲目展开）；目标路径若已存在（含目标分支已跟踪同名文件）默认不覆盖。
   - **需重新生成的依赖或产物**：依据锁文件与工具链确定安装/构建命令；除非有明确项目需要，否则不复制虚拟环境、`node_modules`、缓存或日志。
   - **可选重步骤**：耗时或按需使用的初始化（例如浏览器驱动、测试夹具构建）设计为通过 `"$@"` 显式开关触发（如 `--with-playwright`）。
   - **敏感或待确认项**：涉及凭据、共享或生产环境配置时，说明来源、用途与风险，按授权边界决定写入复制或列为待配置项。

3. **编写 `init.sh` 脚本。**
   - 使用 `#!/usr/bin/env bash` 与 `set -euo pipefail`，对必需环境变量（`WORKTREE_PATH`、`SOURCE_WORKTREE`）做非空校验，支持清晰的错误退出与状态输出。
   - 完整支持 `WORKTREE_DRY_RUN=1`：预检模式下仅打印将要执行的复制和安装步骤，不复制文件、不修改目标目录、不触发依赖安装。
   - 正确解析透传参数 `"$@"`，对未知参数给出明确报错与用法提示。
   - 如更新已有 `init.sh`，保留用户已有的有效定制内容，仅做必要增改并说明差异。

4. **执行安全验证。**
   - 对脚本执行 `bash -n` 语法检查；如已落盘，确认文件权限为可执行。
   - 可通过 `WORKTREE_DRY_RUN=1`（或配合 `create-worktree.sh --dry-run`）验证参数解析、路径拼接与预检输出，不改动 Git 状态或安装依赖。
   - 明确列出实际执行的命令、结果及未验证项（例如真实网络安装或完整 worktree 创建流程），不将语法检查或 dry-run 等同于端到端安装成功。

5. **交付结果。**
   - 交付盘点清单（复制项及来源、依赖安装项、可选参数、待配置项）、`init.sh` 脚本、风险说明与验证结果。
   - 明确说明是否已写入 `~/Developer/.worktrees/<project>/init.sh` 以及任何待决的配置来源、授权项或验证缺口。
