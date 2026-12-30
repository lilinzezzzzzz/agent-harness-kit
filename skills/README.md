# Skills

本目录维护可复用的任务工作流。每个 skill 的触发条件、执行步骤和授权边界由
自己的 `SKILL.md` 定义；跨任务规则见 [Rules](../rules/README.md)。

## 技能索引

| Skill | 适用场景 |
| --- | --- |
| [api-endpoint-analyzer](general/api-endpoint-analyzer/SKILL.md) | 仅手动触发。分析 API 契约、调用链、业务分支、副作用和错误行为 |
| [cleanup-worktree](general/cleanup-worktree/SKILL.md) | 只读盘点实际 Git 工作树及兼容链接，按确认范围移除工作树、链接、本地分支和远端源分支 |
| [code-review](general/code-review/SKILL.md) | 普通代码审查的默认入口。支持未提交、分支、增量审查和定向复核，覆盖业务正确性、回归、兼容性、安全与运行风险、测试有效性和可维护性 |
| [code-maintainability-review](general/code-maintainability-review/SKILL.md) | 仅手动触发。只读审查可维护性，按维护收益给出具体建议 |
| [commit-helper](general/commit-helper/SKILL.md) | 根据 staged changes 或明确范围生成 Conventional Commit 信息，用户要求提交时执行提交流程 |
| [codex-create-worktree](codex/codex-create-worktree/SKILL.md)（Codex） | 按当前会话要求选择工作树路径并核验关联，复用项目 `init.sh`，默认不建管理目录链接 |
| [create-worktree](general/create-worktree/SKILL.md)（其他助手） | 在统一或自定义目录创建 Git 工作树，按需执行项目 `init.sh` 钩子 |
| [create-worktree-init-script](general/create-worktree-init-script/SKILL.md) | 为两个创建入口起草或更新项目专属的 Bash 初始化脚本 `init.sh` |
| [current-workspace-context](general/current-workspace-context/SKILL.md) | 完整查询当前工作区时，若工作树干净且仅落后于上游，默认安全快进当前分支。单项查询只读 |
| [gitlab-mr-review-loop](general/gitlab-mr-review-loop/SKILL.md) | 跟进同事的 GitLab MR，复核增量和旧阻塞项，按授权评论或在门禁通过后直接合并 |
| [pr-mr-workflow](general/pr-mr-workflow/SKILL.md) | 提交并推送当前改动到 GitHub PR 或 GitLab MR（含自建实例），支持 GitHub 直接合并与双平台已合并收尾 |
| [rename-chat](codex/rename-chat/SKILL.md)（Codex） | 仅手动触发。在侧边聊天直接调用 `$rename-chat`，默认重命名所属主聊天 |
| [rename-conversation](antigravity/rename-conversation/SKILL.md)（Antigravity） | 仅手动触发。在侧边对话直接调用 `/rename-conversation`，默认重命名所属主对话，也支持明确指定其他对话 |

使用时提供任务所需的上下文，例如目标仓库、提交范围或 base ref。需要显式调用
的技能应按其 `SKILL.md` 要求指定名称；生成文案与实际提交、变更历史是不同的
执行范围。

## 技能选择与授权

| 请求 | 选择与边界 |
| --- | --- |
| “review 一下，如果没问题可以提交” | `code-review` 先综合审查上下文中的改动。提交另按授权、条件和实际暂存内容判断 |
| “只复核刚才的修复” | `code-review` 检查原问题、修复和相关回归，结论限于这次修复 |
| “审查所有未提交改动” | `code-review` 从 HEAD 比到当前工作区，按最终内容判断，包含已暂存、未暂存和未被忽略的未跟踪文件 |
| “审查未暂存改动” | `code-review` 从暂存区比到工作区，包含未被忽略的未跟踪文件 |
| “检查暂存区” | `code-review` 从 HEAD 比到暂存区，工作区测试不能证明暂存版通过 |
| “提 MR 前审查整个分支，目标是 dev” | `code-review` 默认抓取并核实远程 dev，从它与 HEAD 的共同祖先比到 HEAD，只审查已提交差异 |
| “review 这个 MR” | `code-review` 核实 MR 的目标仓库、目标分支和已发布的源提交，排除尚未推送的本地改动 |
| “继续巡检同事的 GitLab MR，达标时直接合并” | `gitlab-mr-review-loop` 复核审查记录与实时门禁。合并授权不包含发评论，也不开启平台自动合并 |
| “review 根据 MR 评论做的新修改” | `code-review` 从评论对应的送审版本比到本地最终状态。若指定只看已推送内容，止于 MR 源提交 |
| “再 review 一下” | `code-review` 保持原范围和版本来源，重新审查当前结果。只讨论过一条反馈也不缩小范围 |
| “只看命名和重复逻辑” | 直接回答，不自动启动专项或综合审查。直接整理或重构代码走常规开发流程 |
| `$code-maintainability-review 检查本次改动` | 启用可维护性专项审查，只给建议，不修改代码 |
| “分析这个接口的完整调用链”“导出任务完成了吗” | 按普通请求处理，不自动启用接口专项技能，也不要求用户补充技能名 |
| `$api-endpoint-analyzer 判断导出任务是否完成` | 启用专项分析，追踪同一任务的结果，区分受理、完成和未知副作用 |
| 仅写提交信息或 PR/MR 文案 | 分别用 `commit-helper` 或 `pr-mr-workflow`。不得据此提交或发布 |
| “总结本次开发”“排查这个 CI 测试失败” | 无 PR/MR 任务时直接处理，不启动 `pr-mr-workflow` |
| 创建 PR/MR 或检查状态 | `pr-mr-workflow` 查看状态只读，创建远端草稿属于发布。GitLab 创建或复用 MR 后核验并结束 |
| “当前分支是什么”“列出工作树” | Codex 直接回答，不自动调用 `current-workspace-context`。其他任务内部的 Git 检查不额外触发本技能 |
| “哪些工作树可以清理” | `cleanup-worktree` 只列候选和理由，不执行删除 |
| `$create-worktree-init-script 帮我写一个工作树初始化脚本` | `create-worktree-init-script` 默认给出清单和脚本草案，明确要求写入或更新时才落盘，不创建工作树 |
| 创建工作树 | Codex 用 `codex-create-worktree`，其他助手用 `create-worktree`。两个入口共用[创建脚本](_shared/create-worktree.sh)和[工作树核验脚本](_shared/worktree-link.py) |
| 清理工作树 | 执行前核对实际路径和可选的管理目录链接。删除链接、本地或远端分支须在确认范围内 |

选择技能不改变[个人规则的优先级和强度](../rules/baseline.md#rule-strength-and-decision-authority)。
操作范围、快照身份、授权及真实验证是必要条件。模板和命名默认值可按明确要求调整，
检查清单用于发现风险，不要求凑足发现数量。默认提示词、项目钩子、贡献指南和工具推荐项
都不能代替用户授权。用[隔离场景](../evals/agent-behavior/README.md#输入与判据)分别检查显式调用和自动选择。

### 手动调用专项技能

在客户端手动选择技能，或明确点名要求使用该技能。仅讨论技能、引用示例或在材料中出现技能名均不算调用。
Codex 通过[接口分析配置](general/api-endpoint-analyzer/agents/openai.yaml)、[可维护性审查配置](general/code-maintainability-review/agents/openai.yaml)
和[标题配置](codex/rename-chat/agents/openai.yaml)关闭隐式调用。其他客户端若不读取该配置，依靠技能描述和正文限定范围。
Codex 的 `$current-workspace-context` 和 `$create-worktree-init-script` 也仅供手动调用。普通工作区查询和初始化脚本请求直接处理，不自动加载这两个技能。

普通拟标题、改名和摘要请求不触发重命名技能，也不自动转向主会话。只要求拟标题时不写入。
Antigravity 使用[手动斜杠命令](https://antigravity.google/docs/skills/)和技能内的调用条件，技能仍可能出现在自动发现列表里。

### 审查范围

两种审查共用[质量检查清单](_shared/code-quality-review-checklist.md)。即使检查本次全部改动，专项审查也只看以下五项。

- 命名与可读性
- 控制流与复杂度
- 职责划分与抽象边界
- 重复代码与简化机会
- 可维护性，包括依赖关系、理解成本和修改时需要同步调整的位置

`code-maintainability-review` 只为判断具体建议是否可行而核对行为和兼容性。例如，建议合并两个分支前，
先确认业务规则是否相同、求值顺序是否影响副作用。偶然发现证据明确的严重缺陷时可单独简短提醒。
专项审查不要求选择 Git 快照，不按缺陷严重程度分级，也不给出能否提交的结论。

若还需要检查业务正确性、功能回归与兼容性、并发、状态与数据一致性、安全与运行风险或测试有效性与覆盖缺口，
只用 `code-review`。审查对象不明确时，先只读核对上下文和工作区状态，再确认范围。

#### 综合审查流程

[综合审查](general/code-review/SKILL.md#workflow)的两个阶段在同一会话内完成，使用同一份待审内容。

1. 先检查正确性、兼容性、安全与运行风险和测试有效性。沿实际调用路径核实结论，记录无法验证的部分。
   复杂分支和分散状态可以提示潜在缺陷，先保留原实现作为判断依据。
2. 再单独读取共享质量清单，结合已核实的约束评估可维护性。说明具体维护成本、简化收益及代价。
   在安全、获准且成本合理时，用内存模拟或隔离副本验证重要建议。修复要覆盖原故障和相邻正常路径，
   等价整理要对比相同输入下的结果和副作用。发现新的行为风险时回到待审版本核实。

最后按影响统一报告，区分原实现的证据、候选方案的验证和未验证项。审查本身不改动待审文件。
确认只影响展示的标点等小改动可以简短静态判断。参与解析的文本仍需追踪使用方。

#### 综合审查的三种模式

[三种模式](general/code-review/SKILL.md#choose-the-scope)共用审查流程和质量标准。指定文件、功能或问题可以限定范围。
“review 本次修复”覆盖整个修复，排除同文件内无关的编辑。“只复核第 2 条”只检查该问题和直接回归。
优先看明确指定的对象和比较方式。例如“提 MR 前只看未提交改动”仍然检查本地改动。
同一对版本 T 和 S，审查合入 T 的完整分支从共同祖先开始，直接比较两个快照则从 T 开始。
直接在“review 一下”后贴 GitHub PR 或 GitLab MR 链接，默认按分支审查已发布的完整变更。
追加“只看上次审查后的改动”则按增量审查，终点默认为已发布的源提交。

- **未提交审查**按最终内容判断。例如暂存版有缺陷、工作区已修好时，指出提交风险，并区分两版结论。
  即使最终差异为空，也检查被工作区改动抵消的暂存风险。只看暂存区或未暂存内容时需明确指定。
- **分支审查**默认使用最新远程目标分支。指定 `dev` 时，通常会抓取并核实 `origin/dev`，再从该提交与源提交的共同祖先开始审查。
  已指定 PR/MR 时按其目标仓库选择远程。报告记录目标、共同祖先和源提交的 SHA。
  只有明确说“本地 dev”或指定 `refs/heads/dev` 才用本地分支。抓取失败时不会自动回退，使用可能过期的远程跟踪引用需要明确同意。
  详见[远程基线规则](_shared/git-remote-base-resolution.md)。
- **增量审查**优先使用明确指定的起点，其次是会话中同一轮的可信记录，再其次是与反馈对应的 PR/MR 历史版本。
  例如复核本地修复时，G 送审后提交 H、I，又继续本地修改，默认从 G 比到工作区，覆盖 H、I 和剩余修改。
  逐条核实反馈和修复效果，也检查评论之外的新改动及其影响。只提供了摘要、无法还原上轮内容时，需补充当时的提交或快照。

#### 跨版本核对

- **分支合并**还要看目标分支新增的调用方、配置和契约。例如目标允许返回空值，源分支新增的比较可能在合并后才报错。
  报告区分源分支缺陷、合并后才有的问题和未验证的组合。需要试验时使用隔离副本，保留原工作区。
- **历史重写**先对照实际端点。变基后分别还原两轮功能差异和基线变化，压缩提交后核对最终内容，合入目标分支后区分上游变化与合并时新增的行为。见[版本比较](general/code-review/references/version-comparisons.md)。
- **多轮复审**在会话报告里保留仓库、分支或 MR、范围、起止版本和验证依据，不另写记录文件。“只看上次完整审查后”从匹配任务的上次终点开始。局部复核或另一棵工作树的无关任务不会覆盖这个基线。
  [再次审查](general/code-review/SKILL.md#repeat-reviews)保留范围和版本选择方式。明确固定的 SHA 不变，HEAD、暂存区、工作区及 MR 当前源和目标重新核实，分支重新计算共同祖先。
- **反馈核实**按轮次和问题归并重复评论，保留讨论编号，区分已解决、部分解决、未解决、原反馈不成立和证据不足。已关闭的讨论仍可能复发。复核本身不回复或关闭评论。
- **交付核对**仅在交付依赖审查结果或需要声明版本已审时，按[共享规则](_shared/reviewed-delivery.md)核对最终暂存内容、实际提交和发布目标。内容变化就复核差异及关联影响，可证明等价的格式调整不必从头审查。审核通过本身不授权写入。

### PR 与 MR 示例

默认在当前检出的分支提交，哪怕它是 `main`。创建本地分支、切换分支、设置或更改 upstream（上游跟踪关系）分别需要明确要求。
例如当前在 `main`，用户指定远端源分支 `feature/invoice`、目标 `main`，获准发布后直接推送
`<核准提交 SHA>:refs/heads/feature/invoice`。本地仍在 `main`，原来没有 upstream 时也不新增。
此时远端 `main` 尚未改变。GitLab 创建或复用 MR 后核对链接、分支和 SHA，保留源分支并结束；
不等待 CI、合并、开启自动合并或加入 Merge Train。仅当 PR/MR 已在平台合并且用户明确要求收尾时，才可核验后清理远端源分支并安全快进本地目标分支。

GitHub PR 合并时，默认一次确认[远端清理和本地快进](general/pr-mr-workflow/references/merging.md#已授权的合并)。
例如 PR 指向 `main`，在本地 `main` 上发起合并时，两项一起确认。在功能分支上发起时，跳过本地同步，不切换分支。
独立为已合并的 GitHub PR 或 GitLab MR 收尾时，同样核实平台已合并且无其他开放请求依赖源分支后，按授权先清理远端源分支，再按条件安全快进本地目标分支（当前不在目标分支时，若本地目标分支存在、未被任何工作树检出且可快进，可在不切换分支的情况下更新该分支引用）。保留本地分支、工作树和上游配置。

| 例子 | 预期结果 |
| --- | --- |
| `$pr-mr-workflow 以 dev 为基线，帮我准备 MR 标题和描述` | 核实基线和已提交差异，返回文案，不推送 |
| `$commit-helper 提交已暂存的发票修改` | 在当前分支只提交获准内容，不推送 |
| `$pr-mr-workflow 把当前提交向 main 提一个 Draft PR` | 复用已核准的提交，核实项目和发布授权，创建或复用远端草稿，不合并 |
| `$pr-mr-workflow 检查这个 GitLab 项目的 !342 是否能合并` | 只读核对流水线、审批、讨论、冲突和当前提交 |
| `$pr-mr-workflow 合并 GitHub 的 #34` | 核验目标、提交和门禁，合并成功后按授权清理远端源分支，符合条件时快进本地目标分支 |
| `$pr-mr-workflow 向 main 创建 GitLab MR 并合并` | 创建或复用 MR，核验后返回链接，说明未执行合并，保留源分支 |
| `$pr-mr-workflow 为已合并的 !342 收尾，删远端分支并更新本地 main` | 核实 MR 已合并且源分支无其他引用，按授权条件删除远端源分支，不切分支安全快进本地 `main` |

只起草时无需平台登录，远端基线仍需按共享规则核实。远端操作可用平台连接器，
或按平台使用已认证的 `gh`、`glab` 或 API。跨仓库 fork 限只读。

远端基线由[共享抓取脚本](_shared/fetch-remote-base.sh)核对并返回 SHA。
[条件推送脚本](general/pr-mr-workflow/scripts/push-reviewed-branch.sh)在发布时仅创建或快进源分支，已合并的同仓库 PR/MR 收尾时使用 `--delete-merged` 模式清理。
清理和清理预检都必须传入授权时固定的完整推送地址，防止远端名被重新指向其他仓库。
两个脚本均通过 Bash 调用，并依赖[跟踪引用检查](_shared/git-tracking-refs.sh)。若匹配的 fetch 映射会写到
`refs/remotes/` 之外、指向符号引用或无法确认目标，抓取时跳过该映射，推送时在远端写入前停止。
GitLab 描述中的快捷命令可能触发额外操作，写入前按
[GitLab 指引](general/pr-mr-workflow/references/platforms/gitlab.md)检查正文。

删除远端源分支时，`cleanup-worktree` 需要对应的目标和批准时的完整提交 SHA。
[删除脚本](general/cleanup-worktree/scripts/delete-remote-branch.sh)只接受一个推送地址，
并用显式 lease 核对远端引用。旧版技能没有这项保护，升级时需同步技能目录。

## 目录约定

```text
skills/
├── README.md
├── _shared/                  # 多个 skill 共用的 reference，不是独立技能
├── antigravity/
│   └── <skill-name>/         # Antigravity 专用技能，与通用技能采用相同结构
├── codex/
│   └── <skill-name>/         # Codex 专用技能，与通用技能采用相同结构
└── general/
    └── <skill-name>/
        ├── SKILL.md          # 必需：名称、触发描述、核心工作流与边界
        ├── agents/openai.yaml
        ├── references/       # 可选：模板、检查清单和细则
        └── scripts/          # 可选：技能专属辅助脚本
```

共享规则统一维护在 `skills/_shared/`，例如
[远端 base 解析](_shared/git-remote-base-resolution.md)和
[Git 工作树列表](_shared/git-worktree-list.md)。共享规则路径以引用它的文档所在目录为准。
从 `SKILL.md` 引用时，仓库中用 `../../_shared/`，平铺安装后用 `../_shared/`。
从 `references/` 内的文件引用时，两种路径都需要多一级 `../`。在文档中注明
对应路径，技能文件即可原样同步。

## 同步

在仓库根目录运行：

```bash
./sync-agents.sh
```

依次选择 `skills`、目标 assistant（或选择 `all` 一键同步全部目标各自支持的全部技能）、单个技能或 `all`。目标和技能菜单使用
显示的数字选择，`all` 在目标菜单表示全部目标，在技能菜单表示所选目标支持的全部技能。支持的目标及根目录环境变量见
[Rules 的同步说明](../rules/README.md#同步)。

[同步脚本](../sync-agents.sh)为各目标筛选 `skills/general/` 下的通用技能，为 Codex 额外列出
`skills/codex/` 下的 Codex 专用技能，为 Antigravity 额外列出 `skills/antigravity/` 下的
Antigravity 专用技能。每个分组下含有 `SKILL.md` 的直接子目录是候选技能。
Codex 的菜单、同步和预检都排除通用 `create-worktree`，创建工作树只提供 `codex-create-worktree`。
其他目标保留通用入口。所有目标继续使用 `create-worktree-init-script` 和 `cleanup-worktree`。

所有技能均安装到目标的 `skills/<skill-name>/`。例如，
`skills/codex/rename-chat/` 安装到 `~/.codex/skills/rename-chat/`，
`skills/antigravity/rename-conversation/` 安装到 `~/.gemini/config/skills/rename-conversation/`，
均可原位更新现有安装。`general/` 与同一目标专属分组（如 `codex/`、`antigravity/`）中的技能名必须唯一，避免指向同一安装路径；不同目标专属分组可维护同名技能。

每次同步先替换目标的 `skills/_shared/`，再替换选中技能的整个目录。同步范围之外的目录
由目标自行管理，例如其他目标上历史安装的 Codex 专用技能，以及 Antigravity 的规则引用目录
`skills/_references/`（由 rules 同步管理，不含 `SKILL.md`）。收窄技能的目标范围后，
在受影响的目标上核对旧副本，保留所需的本地改动，再清理旧目录。

### 从旧技能名迁移

可先用 `./sync-agents.sh --dry-run both skills` 查看 Codex 和 agy 的技能变更。
`RETIRED` 按[退役清单](retired.txt)匹配目录名或 `目标/目录名`，不执行删除。例如 `codex/create-worktree` 仅提示 Codex 上的旧入口。先确认目录来源，保留同名自建技能和本地定制。
技能更名或退役时维护该清单。

已有安装按目标同步 `all` 后，新旧目录会并存。下表中的名称同时用于
目标的 `skills/` 子目录和显式调用。命令前缀按客户端选择，如 Codex 的 `$` 或 Antigravity 的 `/`。

| 旧名称 | 新名称 |
| --- | --- |
| `git-code-reviewer`、`review-changes`、`code-changes-review` | `code-review` |
| `code-quality-review` | `code-maintainability-review`（可维护性只读审查，综合审查用 `code-review`） |
| `git-commit-helper` | `commit-helper` |
| `create-worktree`（仅 Codex） | `codex-create-worktree` |
| `git-create-worktree`、`create-project-worktree` | Codex 用 `codex-create-worktree`，其他助手用 `create-worktree` |
| `cleanup-project-worktree` | `cleanup-worktree`（盘点候选或按确认范围清理） |
| `worktree-environment-setup` | `create-worktree-init-script`（按当前项目需求起草 Bash 初始化脚本） |
| `create-worktree-init` | `create-worktree-init-script`（原有 `init.sh` 路径和调用方式不变） |
| `pr-workflow` | `pr-mr-workflow` |
| `git-draft-pr-or-mr`、`draft-pr-or-mr`、`create-pr-or-mr`、`commit-and-merge-pr` | `pr-mr-workflow` |
| `rename-worktree-chat`（Antigravity） | `rename-conversation` |
| `rename-worktree-chat`（Codex） | `rename-chat` |
| `workspace-context`、`currrent-workspace-context` | `current-workspace-context` |

对每个装过旧版技能的目标，按以下顺序迁移。

迁移早期工作树流程时，先核对原请求是否涉及复用已有工作树、附加会话或管理项目入口。
这些操作不随技能更名自动执行。旧的 `.worktreeinclude` 和本地环境设置脚本也不会自动转换为
`init.sh`，需要按[初始化脚本契约](general/create-worktree-init-script/SKILL.md)重新核对复制项和安装步骤。

迁移 PR/MR 提示词时保留原请求的动作，例如明确写“仅起草”“创建草稿”或“提交并提 PR”。
只调用 `$pr-mr-workflow` 不会自动沿用旧名称隐含的动作。单独的本地提交仍使用 `commit-helper`。

1. 先检查新名称是否与自建技能重名。同步会替换选中的同名目录，有冲突时先将自建内容移出同步范围。同步所需的新技能，核对安装内容与源目录一致。
2. 检查对应旧目录中是否有自行添加或修改的文件。将需要保留的内容保存到同步目录之外，或合并回维护该技能的源文件。
3. 确认所需内容已保留后，逐项删除该目标 `skills/` 下对应的旧目录。
4. 更新个人提示词、项目指令和自动化中的显式调用，例如将 `$code-changes-review` 改为 `$code-review`。旧版审查技能仍可能被客户端发现，迁移后在新会话核对可用入口。

### 清理已退役的分支创建技能

分支创建技能曾使用 `git-checkout-branch` 和 `create-branch-from-changes` 两个名称，现已退役，没有替代技能。
在每个安装过它的目标中，检查 `skills/git-checkout-branch/` 和 `skills/create-branch-from-changes/`。
先将需要保留的本地修改移到同步目录之外，再删除实际存在的旧目录，并移除个人提示词、项目指令和自动化中对这两个名称的显式调用。

## 维护

- 新增或重命名技能时，保持目录名、`SKILL.md` 的 `name` 和 `agents/openai.yaml`（如有）的 `interface.display_name` 一致，并更新本页索引。
- Codex 专用技能放在 `skills/codex/`，Antigravity 专用技能放在 `skills/antigravity/`，通用技能放在 `skills/general/`。
- 核心工作流放在 `SKILL.md`，较长模板和检查清单放在 `references/`。
- 修改 `_shared/` 前检查所有引用它的技能，避免共同约定与各技能流程冲突。
- 编写或更新技能时遵循全局规则优先级，不添加“仓库规则/约定优先”条款（如默认沿用仓库分支命名、提交规范、贡献指南或 PR 模板）；仅在用户显式要求时遵循对应格式，保留客观技术事实与远端平台必需门禁。
- 更新技能后核对 frontmatter、相对链接和展示元数据；按实际变更验证示例或脚本。

项目概览与同步依赖见[仓库 README](../README.md)。
