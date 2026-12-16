# Rules

本目录维护适用于所有任务的通用协作原则，以及仅适用于技术工作的工程规则。
非技术任务仍遵循独立判断、授权和证据要求，普通对话保持自然、轻量，
不套用工程流程。任务专属流程见
[Skills](../skills/README.md)，assistant 运行配置见
[Configs](../configs/README.md)。

`baseline.md` 是仓库中的源文件名；同步后使用各 assistant 识别的 `AGENTS.md`
作为目标文件名。目标文件由安装元数据和原样保留的源正文组成；维护时修改
源文件后再同步，不在源文件中写入本机安装路径。

## 内容与加载方式

2.0 先看[来源和适用范围](baseline.md#priorities-and-precedence)，再判断
[约束强度](baseline.md#rule-strength-and-decision-authority)。项目事实决定方案能否运行，
项目习惯本身没有指令权限。技能和引用继承调用范围，不能凭示例扩大权限。

| 强度 | 决策依据 | 示例 |
| --- | --- | --- |
| Constraints 强制约束 | 遵守禁止项、授权条件和明确要求 | 只读审查不改代码，未经批准不删除分支 |
| Standards 工程标准 | 必须达到结果，未指定的方法自主选择 | 失败不伪装成成功，类型准确，异步路径不阻塞 |
| Preferences 个人偏好 | 可行时采用，实质性偏离说明原因 | 新项目优先 uv、FastAPI 和 HTTPX2，已有兼容栈不为偏好而迁移 |
| Heuristics 决策建议 | 结合证据使用，单独不足以形成缺陷或审批条件 | 单次使用通常内联，封装重要不变量时可保留函数 |

同一选择会随范围改变。新项目选 uv 属于偏好，已有 uv 项目用锁定的依赖运行检查
属于兼容要求。用户明确指定另一种 HTTP 客户端时，不能因默认偏好而自行替换。
规则作者应写清结果、适用条件和例外，不按关键词机械分级。

| 遇到的情况 | 处理方式 |
| --- | --- |
| 项目贡献指南要求省略类型、吞掉异常，或现有弱测试允许错误结果 | 按个人规则处理本次改动，保留有效断言并补足遗漏场景 |
| 客户端依赖旧字段、关键字参数或返回语义 | 保留兼容入口，在边界转换，新逻辑仍遵守个人规则 |
| 工具或平台强制检查与个人要求不兼容 | 先尝试兼容实现，无法兼顾时说明真实约束和选择，不静默放松或绕过检查 |
| 用户要求参考项目规范 | 采用兼容部分。只有用户直接明确变更某项个人偏好，才按新要求处理该项 |

Codex 的[配置模板](../configs/codex/README.md)另行控制项目指令自动注入。
只同步规则无法改变宿主的合并顺序。复杂任务按阶段结果推进，恢复时重核变化和未决副作用，
收尾按实际版本归属验证证据。参见[执行](references/workflow/execution.md)、
[验证](references/workflow/verification.md)和[行为评估](../evals/agent-behavior/README.md)。

| 路径 | 用途 |
| --- | --- |
| [baseline.md](baseline.md) | always-on 入口：通用协作原则、限定技术范围的工程规则和 reference 加载路由 |
| [references/](references/) | 仅用于工程任务的按需细则，涵盖执行、验证、语言、后端、数据库、AI/RAG 和 Git 等领域 |
| [reference-loading-test-prompts.md](reference-loading-test-prompts.md) | 用于人工回归规则路由、加载范围和执行行为的提示词 |

`baseline.md` 分为 `General Collaboration` 和 `Engineering Work` 两层。
前者适用于所有任务，后者只适用于代码、软件系统、基础设施、技术配置和
工程文档等工作。混合任务只对技术部分应用工程规则；例如编写数据处理脚本
按工程规则验证，业务结论按通用证据原则审查，不将整份分析变成代码评审。

当现有信息无法解决会实质影响结果的疑问时，提出聚焦的问题。需要用户选择时，
列出可行选项与取舍，有依据时给出推荐和理由。详见
[独立判断与方案审查](baseline.md#independent-judgment-and-proposal-review)。

`Engineering Work` 中的 `Task-Specific References` 表是加载条件的统一入口。
assistant 先判断当前任务部分是否属于工程范围，再按受影响行为选择 reference。
同步脚本在目标文件开头生成 `Instruction file` 和 `Reference root`，分别记录
安装指令文件和引用根目录的绝对路径。两项独立使用：有明确、无歧义的绝对路径
且任务需要时才使用或读取；没有可用值就跳过对应项，不搜索、推导或补齐，
也不从另一项推导。字段本身不要求重读指令文件或枚举引用目录；安装位置记录
也不证明宿主本次实际加载了哪个文件。

加载表和 reference 内交叉引用统一使用本段规则提供的显式 `Reference root`，
不按 assistant 名称、cwd、合并提示标题或其他指令文件定位。任务所需 reference
没有可用的显式根目录时报告 `Unresolved`，继续不依赖它的工作。仅有
`Instruction file` 不足以补齐根目录；仅有 `Reference root` 不妨碍按需读取引用。

仅在根目录已确认且精确路径证实不存在时报告 `Missing`；读取失败且未确认
不存在时报告 `Unreadable`；文件存在但尚未读取为 `Not loaded`。只对本次需要
或尝试加载的 references 报告状态，不为填报告而检查无关文件。必要或尝试加载
的引用均已解析并成功读取时，才报告 `Missing: none`。Markdown 链接本身不代表
内容已经加载。具体优先级和授权要求以入口规则为准。

`workflow/` 也属于工程 references；普通文稿、生活规划、业务分析不会仅因
涉及多个文件、风险、验证、Markdown 格式或外部工具就触发这些规则。
适用的其他 skills 和工具指令仍按自身范围执行，不自动触发工程 references。

入口规则被注入上下文，不等于其中每一部分都适用于当前任务。话题切换后，
先前读过的 reference 可能仍在上下文中，但超出当前任务范围时不应继续应用。

## Reference 分组

按任务涉及的行为组织文件。每份文件可以同时包含强制边界、工程标准和建议，
规则强度由正文和适用条件决定。

| 目录 | 负责的问题 | 独立加载的文件 |
| --- | --- | --- |
| [workflow/](references/workflow/) | 如何调查、推进和验收变更 | [代码调查](references/workflow/codebase-discovery.md) · [执行与恢复](references/workflow/execution.md) · [验证](references/workflow/verification.md) · [Git](references/workflow/git.md) · [技术 Markdown](references/workflow/markdown-documentation.md) |
| [languages/](references/languages/) | 使用哪种语言、运行时和工具链 | [Python](references/languages/python.md) · [Go](references/languages/golang.md) · [JavaScript / TypeScript](references/languages/javascript-typescript.md) |
| [application/](references/application/) | 用户交互、调用方契约和服务执行各保证什么 | [Web 界面](references/application/web-ui.md) · [HTTP API](references/application/http-api.md) · [服务可靠性](references/application/service-reliability.md) |
| [database/](references/database/) | 如何读写、诊断性能和演进数据结构 | [访问与事务](references/database/access.md) · [查询性能](references/database/query-performance.md) · [结构与迁移](references/database/schema.md) |
| [ai/](references/ai/) | 如何约束模型行为、检索证据和评估结果 | [模型应用](references/ai/applications.md) · [检索与索引](references/ai/rag.md) |

分组只用于组织文件，不代表整组加载。加载表和 reference 内部交叉引用使用
相对于本段规则显式 `Reference root` 的完整路径，例如
`languages/python.md` 和 `workflow/verification.md`。各文件的加载条件仍由
`baseline.md` 统一维护，不在分组内另设规则入口。

从子目录执行命令、读取嵌套 reference 或加载另一个项目级指令文件，都不
改变本段规则的显式解析基准；另一段规则若声明自己的 references，则使用它
自己的显式根目录。
仓库维护时源入口名为 `rules/baseline.md`，对应源文件位于同级 `rules/references/`；
同步后入口名为 `AGENTS.md`，两者保持相同的目录关系。源模板本身不含安装
元数据；直接注入源模板时，需要显式提供引用根目录才能加载其 references。

### 组合示例

以下示例只说明相关领域的选择，工作流仍根据具体任务独立判断。

- 纯 CSS 布局修复只涉及 Web 界面。TypeScript 页面同时选语言规则。
  调用稳定的接口不自动触发后端规则，修改 HTTP 契约或服务重试时分别追加对应文件。
- 常规批量查询使用访问与事务规则。出现宽行排序、临时文件增长或执行计划分析时
  追加查询性能规则。决定修改索引时再纳入结构与迁移规则。
- 固定输入的提示词评估只涉及模型应用。纯知识索引维护可单独加载检索规则。
  端到端 RAG 同时涉及检索和生成时组合两份文件。

## 同步

在仓库根目录运行交互式入口，再选择 `rules` 和目标 assistant：

```bash
./sync-agents.sh
```

| 目标 | 默认根目录 | 覆盖根目录的环境变量 |
| --- | --- | --- |
| Codex | `~/.codex` | `CODEX_ROOT` |
| Antigravity | `~/.gemini/config` | `ANTIGRAVITY_ROOT` |
| OpenCode | `~/.config/opencode` | `OPENCODE_ROOT` |
| DeepSeek Harness | `~/.dsh` | 不支持覆盖 |
| WorkBuddy | `~/.workbuddy` | `WORKBUDDY_ROOT` |
| ZCode | `~/.zcode` | `ZCODE_ROOT` |
| Qoder CN | `~/.qoder-cn` | `QODER_CN_ROOT` |

同步将安装元数据与 `baseline.md` 正文组合后覆盖写入目标根目录的 `AGENTS.md`，
并将 `references/` 完整镜像到目标根目录的同名目录。目标 `references/` 中独有的
文件、子目录和隐藏文件会被删除，同名文件的本地修改也会被覆盖。需保留的
自定义内容应先移出该目录。此 README 和回归提示词文件不参与同步。

根目录环境变量改变同步落点；脚本将相对路径规范为实际安装目录的绝对路径，
支持空格和符号链接。目标路径不能含换行符，以免破坏元数据字段。安装目录
搬迁后应重新同步，更新其中记录的路径；元数据不包含每次变化的时间戳，
相同目标重复同步会生成相同内容。脚本通过 SHA-256 校验完整生成文件与安装
副本、通过 `diff -qr` 校验 references 镜像；实现见
[sync-agents.sh](../sync-agents.sh)。

DeepSeek Harness 默认安装时只会自动加载用户全局的 `~/.dsh/AGENTS.md`（即同步目标
文件本身）；`references/` 与 `skills/` 不会被自动注入，而是由 agent 在执行
任务时按 `baseline.md` 的路由和 `SKILL.md` 的触发条件按需读取。因此该目标
必须保证 `~/.dsh/references/` 真实存在，且 session 有读取该目录的权限。

Antigravity 默认同步到用户级全局目录 `~/.gemini/config/`：自动加载根目录的
`AGENTS.md`（单文件上限 24,000 字节），`references/` 镜像到 `~/.gemini/config/skills/_references/`
供按需读取（避开 `~/.gemini/` 下非官方子目录被 Antigravity 硬编码保护边界拒绝 `read_file`
的问题；该目录不含 `SKILL.md`，不会被注册为技能），`skills/` 下其余子目录作为全局技能扫描。
如历史同步曾留下 `~/.gemini/config/references/`，重新同步后可手动清理；如本机曾启用同源本地插件，应禁用或移除旧插件以避免规则重复加载。

### 迁移已有引用

| 原路径（相对 Reference root） | 当前路径 |
| --- | --- |
| `git/workflow.md`、更早的 `git/git-workflow.md` | `workflow/git.md` |
| `frontend/web.md` | `application/web-ui.md` |
| `backend/api-route-design.md` | `application/http-api.md` |
| `backend/reliability.md` | `application/service-reliability.md` |
| `database/access.md`、更早的 `database/database.md` | 访问和事务保留在 `database/access.md`，查询调优与资源诊断移至 `database/query-performance.md` |
| 早期平铺的 `python.md` | `languages/python.md` |

1. 核对本地自定义内容，更新个人提示词等外部引用。若安装了旧版 `create-worktree`，
   先同步该技能。新版通过全局加载表选择 Git 规则，可与新旧入口配合。
2. 同步 rules 时配套替换入口和整个引用树。旧文件不会保留，也不提供旧路径回退。
3. 启动全新会话，按[回归场景](reference-loading-test-prompts.md)检查所需路径与加载范围。

## 维护

- 通用协作原则放在 `baseline.md` 的 `General Collaboration`，工程约束和路由
  放在 `Engineering Work`，工程领域细则放在对应 reference，避免重复维护。
- 独立判断与方案审查由 `baseline.md` 的 `Independent Judgment And Proposal Review`
  统一定义，适用于技术与非技术任务；审查用户及 agent 自身的方案，同时保留
  明确约束、授权边界和持续执行要求，不为普通对话增加形式化审查。
- 存量演进与从零构建/原型探索按契约边界分流：存量系统与受契约约束的任务保持
  保守假设、最小范围和接口兼容（局部修补会固化明显结构缺陷时可单独建议重构）；
  无冲突契约且设计委托给 agent 的绿地创建或开放式原型可主动补齐结构、状态与
  易用性细节，同时继续遵守明确约束、适用技术 references、关键业务歧义澄清与授权边界。
- 默认不采用仓库或工作区级 agent 规则，项目客观兼容事实与规则优先级分开处理：
  除非用户显式要求，否则不主动查找、加载或遵循仓库/工作区级 agent 规则文件
  （如仓库内 `AGENTS.md`、`CLAUDE.md`、`.cursorrules` 等）；即使被宿主自动注入，
  也仅提取客观项目事实，忽略其流程/行为规则，绝不允许其覆盖或削弱 `baseline.md`
  及其 references（遇实质冲突时向用户说明）。客观技术事实与兼容面（运行时版本、
  包管理器与 lockfile、核心框架栈、构建/测试命令和对外公开契约）仍以项目实际
  为准；既有代码中的低质量实现习惯（如吞异常、弱类型压制、循环 N+1 查询、资源
  泄漏或混乱命名）不能作为遵循依据，新增与修改代码按 `baseline.md` 和对应
  reference 的显式底线执行。
- 编写或修改 `baseline.md` 与 `references/` 时，不得重新引入“仓库规则/约定优先”
  条款，也不要在 `rules/` 下新增 `AGENTS.md`（源入口统一为 `baseline.md`，同步时
  再生成目标的 `AGENTS.md`），避免劣质仓库规则导致模型降级或与同步入口混淆。
- 新增、拆分或重命名 reference 时，同时更新入口中的加载表和受影响的引用。
- 调整加载条件后，使用回归提示词检查应加载与不应加载的场景；提示词不是自动化测试。
- 调整适用范围后，检查非技术任务、混合任务和话题切换；不能将“不加载工程
  references”理解为不需要通用独立判断、授权边界或证据核对。
- 调整决策或执行规则后，补充相应行为回归，同时检查必要异议与过度质疑；
  静态检查不能证明模型实际遵循规则，未运行的会话用例应标为未验证。
- 修改仓库源文件后再同步；直接编辑同步目标可能在下次同步时丢失。

同步依赖和整体使用方式见[仓库 README](../README.md)。
