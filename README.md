# Agent Harness Kit 2.1

[![MIT 许可证](https://img.shields.io/badge/License-MIT-blue)](LICENSE)

> 面向多个 AI 助手的个人 harness 工具包，统一管理和同步规则、技能与配置。

以 `AGENTS.md` 作为协作基线，按任务加载工程规则与技能。规则和技能可同步到
Codex、WorkBuddy、OpenCode、ZCode、Qoder CN、DeepSeek Harness 和 Antigravity，
其中 Codex、OpenCode 和 Antigravity 还支持工具配置同步。

目录文档：[Rules](rules/README.md) · [Skills](skills/README.md) ·
[Configs](configs/README.md) · [评估套件](evals/README.md)。

## 设计取舍

先确定指令来源和适用范围，再按[四类规则](rules/baseline.md#rule-strength-and-decision-authority)
决定执行方式。强制约束限定能做什么，工程标准规定必须达到的结果，个人偏好指导
可行方案之间的选择，决策建议帮助判断。项目惯例不能自行降低标准或取代个人偏好。

遇到水平参差的项目，先核实调用方、运行环境、
强制检查和对外契约，再判断历史写法是否值得复用。例如 SDK 调用方依赖旧参数名时，
保留关键字调用兼容性，内部仍按个人标准补齐类型、处理错误、验证失败路径。
只改任务涉及的部分。强制约束无法同时满足时，说明影响和可行选择。

以 Codex 上的 GPT-6.3 Astra 为主要评估对象，同时验收 Antigravity（agy）的兼容性。
其他目标保留同步能力，文件同步检查不代表通过客户端行为验收。升级时分别选择
`rules` 与 `skills`，先核对目标目录里的本地修改。只有同步 Codex `config` 才会写入
新的模型默认值、项目指令加载设置及模板中的其他受管键。参见
[Codex 配置说明](configs/codex/README.md)。需要比较升级效果时先使用隔离评估，不覆盖日常环境。

---

## 📋 目录结构

```text
agent-harness-kit/
├── .github/
│   └── rulesets/             # GitHub repository ruleset exports
├── pyproject.toml             # uv 项目与 Python 版本约束
├── uv.lock                    # uv 锁文件
├── sync-agents.sh            # 交互同步与只读预检
├── configs/       # 各 assistant 配置源文件
│   ├── antigravity/           # 用户配置及 MCP 模板
│   ├── codex/
│   │   └── config.toml        # Codex config 受管键模板
│   └── opencode/
│       └── opencode.jsonc     # OpenCode 全局配置源文件
├── scripts/
│   ├── preview_sync.py        # 比较规则、技能与配置，不写安装目录
│   ├── merge_antigravity_config.py # 合并 Antigravity 配置并转换 MCP 模板
│   ├── merge_codex_config.py # 保留本机设置的 TOML 合并器
│   └── merge_opencode_config.py # 按受管键合并 OpenCode JSONC
├── tests/
│   ├── test_merge_codex_config.py  # Codex config 合并与入口测试
│   ├── test_sync_preview.py   # 预检只读性与同步结果对照
│   └── test_sync_agents.py   # rules 目标选择与同步测试
├── evals/                    # Agent 行为、代码审查和 PR/MR 工作流评估，不参与安装
├── rules/                    # 个人协作与工程规则源文件
│   ├── baseline.md             # 各 assistant 的 AGENTS.md 源模板
│   ├── reference-loading-test-prompts.md  # references 路由与精简回归提示词
│   └── references/           # 按职责分组，按文件加载
│       ├── workflow/         # 代码库发现、执行、验证、Git 与技术文档
│       ├── languages/        # Python、Go 与 JavaScript/TypeScript
│       ├── application/      # Web 界面、HTTP 契约、服务可靠性
│       ├── database/         # 数据访问与事务、查询性能、Schema 与迁移
│       └── ai/               # AI 应用与 RAG
├── skills/
│   ├── retired.txt           # 只用于预检提示的旧技能目录名
│   ├── _shared/              # 多个技能共用的规则与脚本
│   ├── antigravity/          # 仅同步到 Antigravity 的技能
│   ├── codex/                # 仅同步到 Codex 的技能
│   ├── general/              # 通用技能
│   └── README.md
└── README.md
```

---

## 🎯 核心组件

### rules/

规则源文件。同步 rules 时，脚本将安装元数据与 `rules/baseline.md` 原正文组合为
目标根目录的 `AGENTS.md`，`rules/references/` 下的规则文件会同步到对应根目录的
`references/`（Antigravity 为 `skills/_references/`），供渐进式披露读取。Codex、WorkBuddy 的默认根目录分别为 `~/.codex` 和
`~/.workbuddy`；DeepSeek Harness 的默认根目录是 `~/.dsh`，即用户全局
`AGENTS.md` 所在位置；Antigravity 的默认根目录是 `~/.gemini/config`（用户级全局配置目录）。当前 references 覆盖执行流程、
代码库发现、Git 工作流、Python、Go、JavaScript/TypeScript、前端 Web、AI 应用、
RAG 检索、API 路由设计、后端可靠性、数据库访问、Schema/迁移、Markdown 文档、测试验证等高频
技术场景。

- **适用范围**: Codex、WorkBuddy、DeepSeek Harness、Antigravity 和其他支持 `AGENTS.md`
  规则注入的工具
- **角色定位**: 跨项目安全基线、执行边界和渐进式规则路由
- **规则优先级与兼容分离**: 默认不采用仓库或工作区级 agent 规则文件（除非用户显式要求），避免劣质仓库规则导致表现降级；运行时、工具链、框架栈与对外公开契约等客观技术事实仍以项目实际为准，代码质量、类型安全、错误处理与个人强约定不向低水平项目的既有坏习惯妥协
- **授权边界**: 只读任务允许安全检查但不实施；变更任务直接完成范围内本地修改
  和非破坏性验证；外部、破坏性、高成本或扩张范围的动作需要确认
- **规则质量**: 强规则必须有明确作用域、触发条件和可验证结果
- **Git 规范**: 保护用户工作区和历史，用户显式指定外默认使用语义前缀与 Conventional Commits
- **渐进式披露**: 执行流程、代码库发现、Git、Python、Go、JavaScript/TypeScript、
  前端 Web、AI 应用、RAG 检索、API 路由设计、后端可靠性、数据库访问、Schema/迁移、
  Markdown 文档和验证细则
  下沉到 `rules/references/`，同步时写入 `Instruction file` 和 `Reference root`
  的绝对路径。两项按需使用，不可用时跳过对应项，不搜索、推导或补齐。
  加载表和文件内交叉引用统一使用本段规则的显式根目录，不受 cwd、其他入口
  或 assistant 名称影响。所需引用缺少可用根目录时报告 `Unresolved`，继续独立工作；
  根目录确定且精确路径证实不存在时才报告 `Missing`，读取失败与未加载分别报告。
  缺少元数据时不回退到其他目录，也不依赖 Markdown 链接自动展开
- **Harness engineering**: 把 always-on 基线、按需 references、skills
  和同步脚本拆成可演进的 assistant runtime 配置，避免把长期规则散落在
  单次 prompt 中

### Skills 与同步脚本

当前目录已经包含一组可复用能力：

- **sync-agents.sh**: 统一同步入口，可交互选择 `rules` 或单个
  `skill`；同步 rules 到 Codex、WorkBuddy、OpenCode、ZCode、Qoder CN、
  DeepSeek Harness 或 Antigravity 时写入 `AGENTS.md` 和对应的引用目录
  （Antigravity 为 `skills/_references/`，其他目标为 `references/`）。Codex 和 OpenCode 按模板管理配置键，保留本机独有键
- **[api-endpoint-analyzer](skills/general/api-endpoint-analyzer/SKILL.md)** 仅手动触发，分析接口契约、调用链、业务结果和错误处理
- **cleanup-worktree**: 只读盘点 Git 工作树及其兼容链接，按确认范围移除工作树、链接和对应本地、远端分支
- **[code-review](skills/general/code-review/SKILL.md)** 综合审查未提交改动、分支和反馈后的增量，支持定向复核
- **[code-maintainability-review](skills/general/code-maintainability-review/SKILL.md)** 仅手动触发，只读审查可维护性并给出改进建议
- **commit-helper**: 基于 staged diff 生成或执行规范的 Conventional Commit
- **[pr-mr-workflow](skills/general/pr-mr-workflow/SKILL.md)** 聚焦当前改动的提交推送与同仓库 PR/MR 发布（GitHub 支持直接合并，GitLab 创建或复用并核验后结束），双平台均支持已合并收尾
- **[create-worktree](skills/general/create-worktree/SKILL.md)** 供 Codex 以外的助手在统一目录或指定路径创建 Git 工作树，运行已核对的项目 `init.sh`
- **[codex-create-worktree](skills/codex/codex-create-worktree/SKILL.md)** 按 Codex 会话要求选择检出位置、复用项目初始化并核验会话关联
- **[create-worktree-init-script](skills/general/create-worktree-init-script/SKILL.md)** 为两个创建入口起草或更新项目专属的 Bash 初始化脚本 `init.sh`

### GitHub rulesets

[GitHub Rulesets](.github/rulesets/README.md) 记录仓库的规则集和导入方式。
当前的 `Protect-main-owner-control.json` 保护 `main`，并要求其他用户的 pull request 获得 Code Owner 批准。

### Skill 目录约定

技能目录采用统一结构。通用技能位于 `skills/general/<skill-name>/`，Codex 专用技能位于
`skills/codex/<skill-name>/`，Antigravity 专用技能位于 `skills/antigravity/<skill-name>/`。同步后统一平铺到目标的 `skills/<skill-name>/`。

```text
<skill-name>/
├── SKILL.md                  # 触发描述、核心工作流、边界规则
├── agents/
│   └── openai.yaml           # UI 展示名、短描述、默认 prompt
├── references/               # 按需加载的模板、检查清单、选择规则
└── scripts/                  # 可选，本地辅助脚本或命令封装
```

设计原则：

- `SKILL.md` 保持精简，只放高价值流程和决策规则
- 细节模板、checklist、示例下沉到 `references/`
- `agents/openai.yaml` 负责展示层和默认触发入口
- `scripts/` 只放 skill 专属、值得复用的执行逻辑，避免把复杂 shell
  直接塞进说明文档
- skill 命名与目录名保持一致，避免同步或调用时混淆
- `sync-agents.sh` 为所有目标扫描 `skills/general/`，为 Codex 额外扫描
  `skills/codex/`，为 Antigravity 额外扫描 `skills/antigravity/`。菜单只列出目标支持的技能。
  Codex 排除通用 `create-worktree`，只使用 `codex-create-worktree` 创建工作树。

---

## 🚀 快速开始

### 同步前检查

在仓库根目录运行。预检只针对 Codex 和 Antigravity（`agy`），依赖 uv 和本机可用的
Python 3.11+，离线运行。不会安装依赖、创建目标目录、写备份、删除技能或进入交互菜单。

```bash
./sync-agents.sh --check
./sync-agents.sh --dry-run
./sync-agents.sh --dry-run agy rules
./sync-agents.sh --dry-run codex skills pr-mr-workflow
./sync-agents.sh --dry-run codex skills codex-create-worktree
./sync-agents.sh --check both config
```

按顺序可指定目标（`both`、`codex`、`agy` 或 `antigravity`）、内容
（`all`、`rules`、`skills` 或 `config`），以及仅对 `skills` 有效的技能名。
默认检查两个目标的全部受管内容。单独选择技能也会检查共享目录。目标根目录沿用
`CODEX_ROOT` 与 `ANTIGRAVITY_ROOT`。

| 命令 | 输出及退出码 |
| --- | --- |
| `--check` | 按类别汇总。内容一致返回 0，有差异或发现已退役技能返回 1 |
| `--dry-run` | 逐项预演。成功返回 0，即使有差异 |
| 两种模式 | 参数、读取或解析错误返回 2。输出不含配置值 |

`ADD` 新增，`UPDATE` 覆盖同名文件，`REPLACE` 替换文件或目录，`DELETE` 表示
镜像会移除本机独有项。目录整体移除或替换计一项。没有上次安装快照时，同名差异
无法判断由哪一侧修改。同步前检查是否有要保留的本地内容。

`MERGE` 按实际合并器比较受管配置，保留非受管键。agy 的 MCP 文件整份覆盖，
没有自动备份。`KEEP` 和 `BACKUP` 仅作提示，前者保留，后者说明实际同步会写备份。
`OK` 表示内容一致，实际交互式同步仍可能重新写入相同文件和备份。
`RETIRED` 标识[已知旧技能](skills/retired.txt)，只提醒，不会自动删除。
预检不会锁定目录，实际同步前若本机内容有变化，请重新检查。

### 1. 应用个人配置

执行统一同步脚本后，按提示选择要同步的内容类型。选择 `config` 时，
脚本会继续要求选择目标 assistant（`codex`、`opencode` 或 `antigravity`）；选择 `skills` 时，
脚本会提示选择目标和要同步的技能。

```bash
./sync-agents.sh
```

**脚本功能说明**:

- **内容选择**: 支持 `rules`、`skills`、`config`
- **config 流程**: 将 `configs/codex/config.toml` 中出现的受管键合并到
  Codex 根目录的 `config.toml`，目标中的其他键和区块保持原样
- **config 受管边界**: 每次以模板中当前存在的键为受管键；从模板删除键不会
  自动删除目标中的同名键，需要时应在目标配置中显式清理
- **Codex config 备份**: 目标存在时先备份为 `config.toml.backup`；目标和备份
  都保持 `0600` 权限。备份保留最近一次同步前的版本；合并或 TOML 校验
  失败时不覆盖原文件
- **OpenCode config 流程** 按模板中的键递归合并至 `OPENCODE_ROOT/opencode.jsonc`，
  默认目录为 `~/.config/opencode`。受管数组整项替换，仅在更新已有文件时备份至
  `opencode.jsonc.backup`。无变化时跳过写入。详见 [OpenCode 配置](configs/opencode/README.md)。
- **rules 流程**: 先选择 `codex`、`antigravity`（别名 `agy`）、`opencode`、`dsh`、
  `workbuddy`、`zcode`、`qoder-cn` 或 `all`（一键同步全部 7 个目标）。Codex、Antigravity、OpenCode、WorkBuddy、ZCode
  和 Qoder CN 的默认根目录可分别通过 `CODEX_ROOT`、`ANTIGRAVITY_ROOT`、`OPENCODE_ROOT`、
  `WORKBUDDY_ROOT`、`ZCODE_ROOT` 和 `QODER_CN_ROOT` 覆盖；Qoder CN 默认使用
  `~/.qoder-cn`，DeepSeek Harness 固定同步到 `~/.dsh`，Antigravity 默认同步到
  `~/.gemini/config`
- **skills 流程**中，各目标只列出兼容的通用技能和专属技能。Codex 创建工作树只列出 `codex-create-worktree`。
  在目标菜单可直接选 `all`（数字菜单 `2` -> `8`）一键同步全部 7 个目标各自支持的全部技能，也可先选单个目标再选单个技能或 `all`。分组与安装路径见
  [技能同步说明](skills/README.md#同步)。
- **目标选择**: rules 和 skills 按顺序提供 `codex`、`antigravity`、`opencode`、`dsh`、
  `workbuddy`、`zcode`、`qoder-cn`、`all`
- **Antigravity 用户级全局配置**: Antigravity 默认同步到 `~/.gemini/config/`，
  `AGENTS.md` 作为用户级全局规则在所有项目生效，`references/` 镜像到
  `skills/_references/` 按需读取（避免 `~/.gemini/config/references/` 被硬编码保护边界
  拦截 `read_file`；不含 `SKILL.md`，不注册为技能），`skills/` 作为全局技能被扫描；
  如历史同步曾留下 `~/.gemini/config/references/`，重新同步后可手动删除；如本机曾启用同源本地插件，应禁用或移除旧插件以避免规则重复注入
- **DeepSeek Harness 默认安装的加载方式**: harness 只会自动注入用户全局
  `~/.dsh/AGENTS.md`（即本脚本写入的 `AGENTS.md`），`references/` 与
  `skills/` 不会被自动加载，而是在任务中按 `AGENTS.md` 的路由和 `SKILL.md`
  的触发条件按需读取；`skills/` 的默认扫描位置是 `~/.dsh/skills/`
- **覆盖策略**: Codex 与 OpenCode config 按受管键合并。
  `AGENTS.md` 直接覆盖；`references/` 全量镜像覆盖，整个目标目录由本仓库管理，
  目标独有文件、子目录和隐藏文件都会被删除，同名文件中的个人修改也会被覆盖。
  需保留的自定义规则应在同步前移出该目录；`skills/` 仍仅覆盖选中的同名项
- **references 分组迁移** 见[路径迁移表](rules/README.md#迁移已有引用)。
  先更新引用旧路径的技能和个人提示词，再同步 rules 并开启新会话。
- **完整性校验**: Codex 和 OpenCode 分别校验 TOML 和 JSONC 合并结果；`AGENTS.md` 使用
  包含目标路径元数据的完整生成文件校验安装副本，文件使用 SHA-256，目录使用
  `diff -qr`
- **依赖要求**: 需要 `diff`；`config` 流程额外需要 `uv` 和 Python
  3.11+。`uv` 根据项目 `pyproject.toml` 创建或复用虚拟环境；文件校验会
  优先使用 `sha256sum`，并兼容 `shasum` 或 `openssl`

### 2. 典型用法

- 选择 `rules` -> `all`（数字菜单 `1` -> `8`）：一键把 `AGENTS.md` 和 `references/`（Antigravity 为 `skills/_references/`）同步到全部 7 个目标
- 选择 `skills` -> `all`（数字菜单 `2` -> `8`）：一键把 `skills/_shared` 和各目标兼容的全部技能同步到全部 7 个目标
- 选择 `rules` -> `codex`：把 `rules/baseline.md` 同步为 Codex 根目录的
  `AGENTS.md`，并把 `rules/references/` 下的源规则同步到 `references/`
- 选择 `rules` -> `workbuddy`：把 `rules/baseline.md` 同步为 WorkBuddy 根目录的
  `AGENTS.md`，并把 `rules/references/` 下的源规则同步到 `references/`
- 选择 `rules` -> `qoder-cn`（数字菜单 `1` -> `7`）：把 `rules/baseline.md`
  同步为 `~/.qoder-cn/AGENTS.md`，并将 `rules/references/` 镜像同步到
  `~/.qoder-cn/references/`
- 选择 `config` -> `codex`：把 `configs/codex/config.toml` 中的受管键合并到
  Codex 根目录的 `config.toml`，同时备份原文件并保留本机专属配置
- 选择 `config` -> `opencode`：把 `configs/opencode/opencode.jsonc` 同步到
  `OPENCODE_ROOT/opencode.jsonc`
- 选择 `skills` 后，从所选目标的菜单中选定一个技能，将其同步到该目标的 `skills/`。
- 选择 `skills` -> `qoder-cn` -> `all`（数字菜单 `2` -> `7` -> `1`），将
  `skills/_shared` 和 Qoder CN 支持的全部技能同步到 `~/.qoder-cn/skills/`
- 选择 `rules` -> `dsh`（数字菜单 `1` -> `4`）：把 `rules/baseline.md` 同步为
  `~/.dsh/AGENTS.md`，并将 `rules/references/`
  镜像同步到 `~/.dsh/references/`；该文件会在每个项目的首次请求中作为
  用户全局指令注入
- 选择 `skills` -> `dsh` -> `all`（数字菜单 `2` -> `4` -> `1`），将
  `skills/_shared` 和 DeepSeek Harness 支持的全部技能同步到 `~/.dsh/skills/`。
  Harness 会按 skill 目录扫描并在匹配任务中按需加载
- 选择 `rules` -> `antigravity`（数字菜单 `1` -> `2`）：把 `rules/baseline.md`
  同步为 `~/.gemini/config/AGENTS.md`，并将 `rules/references/` 镜像同步到
  `~/.gemini/config/skills/_references/`
- 选择 `skills` -> `antigravity` -> `all`（数字菜单 `2` -> `2` -> `1`）：将
  `skills/_shared`、通用技能与 Antigravity 专用技能同步到 `~/.gemini/config/skills/`

当前已维护的 skill 更适合以下场景：

- 需要接口专项分析时，手动选择 `api-endpoint-analyzer` 或输入 `$api-endpoint-analyzer 分析这个接口的调用链`。
  普通接口开发、排错、评审和调用链分析照常处理，不自动启用该技能。
- 在 Codex 中手动调用 `$current-workspace-context` 查看当前工作区，完整查询默认尝试安全快进当前分支。只查目录、分支、改动状态或工作树名单时保持只读。开发、审查和提交中的例行 Git 检查不启动该技能。
- 评估清理候选或清理工作树用 `cleanup-worktree`。候选盘点只读，删除工作树和分支以明确确认的范围为准。
- 仅手动调用 [`$rename-chat`](skills/codex/rename-chat/SKILL.md)（Codex）或
  [`/rename-conversation`](skills/antigravity/rename-conversation/SKILL.md)（Antigravity）时启用对应重命名流程。
  从侧边会话直接调用默认操作所属主会话。普通拟标题或改名请求按原意处理。
- 普通的“review 一下”默认用 `code-review`，按上下文审查本次修复、指定文件、单个提交或给定差异。
  [综合审查](skills/README.md#综合审查流程)先核实正确性与风险，再检查可维护性并验证重要建议，最后统一报告。
  未提交审查看本地最终状态，分支审查默认基于最新远程目标分支检查已提交差异，增量审查看指定版本以来的新改动。
  [跨版本核对](skills/README.md#跨版本核对)覆盖合并兼容性、历史重写、历次反馈和交付版本变化。
- 普通可维护性问题直接回答。需要专项审查时，手动选择技能或输入 `$code-maintainability-review 检查本次改动`。
  若还要查回归、风险或测试缺口，直接用 `code-review`。
  两者共用一份清单。见[审查范围](skills/README.md#审查范围)。
- `commit-helper` 默认基于暂存改动生成提交信息，仅按明确要求在当前分支提交。单独提交不会推送。
- `pr-mr-workflow` 聚焦当前代码改动的 3 条主路径：发布 PR/MR（提交、推送并建单）、合并 GitHub PR（仅直接合并）、已合并 PR/MR 收尾（删远端源分支并安全快进本地目标分支）。
  普通开发总结和独立 CI 排错不触发。仅写文案或只查状态时在对应只读步骤停止，不写入。
  发布时把核准提交直接推到独立的远端源分支，默认不创建或切换本地分支，也不改变上游跟踪关系。
  GitLab 创建或复用 MR 后返回链接和核验结果，保留源分支，不继续合并；已在平台合并的同仓库 GitHub PR 或 GitLab MR 可按授权收尾。
  GitHub PR 合并确认默认包含远端源分支清理。当前就在目标分支时，一并确认合并后快进更新本地分支。
  详见[提交与发布示例](skills/README.md#pr-与-mr-示例)和[旧名称迁移表](skills/README.md#从旧技能名迁移)。
- Codex 使用 `$codex-create-worktree`，其他助手使用 `create-worktree`。没有指定检出位置或宿主限制时，默认检出到
  `~/Developer/.worktrees/<project>/<flat-branch>`。两者共用[创建脚本](skills/_shared/create-worktree.sh)，
  `--path` 只改变实际目录，仍从管理目录读取 `init.sh`，默认不建软链接。
  需要统一目录入口时可显式追加 `--link-default`。[cleanup-worktree](skills/general/cleanup-worktree/SKILL.md)
  按确认范围核验并清理该入口。工作树工具统一使用 **Bash + Git + Python 3.9+**，通过 `python3` 调用标准库。
  工具本身无需 uv、虚拟环境或第三方包。项目 `init.sh` 的依赖单独核对。
- 在 Codex 中手动调用 `$create-worktree-init-script` 盘点项目的忽略文件与依赖安装需求，默认提供脚本草案。
  按明确要求写入或更新 `~/Developer/.worktrees/<project>/init.sh`，由共享创建脚本在创建工作树后执行

### 3. 个性化定制

根据个人喜好和技术栈，在预留目录中添加：

- 个人偏好的 Agent 行为规则
- 符合个人工作流的事件处理
- 专业领域的个人技能模块
- 遵循
  `SKILL.md + agents/openai.yaml + optional references/ + optional scripts/`
  的 skill 结构

---

## 📋 开发规范摘要

### 编程语言规范

**Python 开发**:

- 新项目优先 Python 3.11+、`uv`、`pyproject.toml`、pytest 和 Ruff。
  已有项目保留兼容的工具链，在 uv 项目中通过 `uv run` 执行项目工具
- 有相应需求的新服务优先 FastAPI、Pydantic v2、SQLAlchemy 2.x 和 Alembic
- 结构化并发优先 AnyIO，新选 Python HTTP 客户端时默认使用 HTTPX2（`httpx2`）。
  无论选用哪种库，都要传播取消、
  限制并发和资源使用，避免阻塞事件循环
- 对新增或实质修改的签名准确标注类型，对关联 Optional 状态显式窄化。
  具体适用范围见 [Python 规则](rules/references/languages/python.md)

**Golang 开发**:

- 遵循项目声明的 Go 版本、module、生成和验证命令
- 优先标准库和现有依赖，避免无关 module churn
- 显式处理 error、context、资源 ownership 和 cancellation
- 每个 goroutine 都有 owner、边界和终止路径

### Git 工作流

**分支命名**:

除非用户另行指定，否则默认使用语义前缀：

- `feature/<description>`
- `bugfix/<description>`
- `hotfix/<description>`
- `release/<version>`

**提交信息格式**:

```text
<type>(<scope>): <subject>

[optional body]
```

**提交类型**:

- `feat`: 新功能
- `fix`: 修复 bug
- `chore`: 构建过程或辅助工具变动
- `docs`: 文档更新
- `style`: 代码格式调整
- `refactor`: 重构代码
- `test`: 测试相关
- `perf`: 性能优化
- `ci`: CI/CD 配置变更

---

## 🛠️ 使用建议

### 个人优化

1. 根据个人编码习惯调整规范细节
2. 定期回顾和优化个人工作流
3. 持续完善个人技能库

### 项目适配

1. 针对不同项目类型调整配置重点
2. 在 `skills/` 或预留目录中建立项目模板
3. 积累个人最佳实践案例

### 持续进化

1. 跟踪个人技术成长轨迹
2. 学习并整合新的开发方法
3. 定期重构个人配置体系

---

## 📚 相关资源

- [Conventional Commits 规范](https://www.conventionalcommits.org/)
- [Python 官方文档](https://docs.python.org/)
- [Go 编程语言规范](https://golang.org/doc/effective_go)
- 对应 assistant 或 IDE 的官方文档

---

## 📄 许可证

本仓库的原创内容采用 [MIT 许可证](LICENSE)。分发副本或实质性部分时，须保留版权声明和许可文本。

---

## 🤝 个人维护

建议 Fork 此配置作为个人开发环境的基础，根据自己的需求进行定制化改进！

**适用对象**: 独立开发者、技术爱好者
**核心价值**: 个人编码效率提升、AI 辅助开发体验优化
