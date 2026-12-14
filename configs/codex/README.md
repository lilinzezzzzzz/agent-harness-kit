# Codex Config

本目录维护 Codex 的受管配置模板 [config.toml](config.toml)。具体配置值以模板
为准，通用同步入口与维护约定见 [Configs](../README.md)。

## 同步

在仓库根目录运行以下命令，再依次选择 `config` → `codex`：

```bash
./sync-agents.sh
```

默认目标为 `~/.codex/config.toml`，可通过 `CODEX_ROOT` 环境变量改变目标根目录。
此流程需要 `uv` 和 Python 3.11+；[同步脚本](../../sync-agents.sh) 使用仓库的
锁定依赖运行[合并器](../../scripts/merge_codex_config.py)。

## 受管键与本地设置

合并器使用模板中当前存在的键更新目标，保留目标中的其他键与区块。
新增模板键会开始接管目标同名键；从模板删除键不会自动删除目标中的同名键，
需要移除旧配置时应单独清理目标。

服务档位 `service_tier` 由 Codex 客户端管理。同步时保留本机已有值，未设置时也不会写入默认值。

模板默认使用 `medium` 输出详细度和 `auto_review` 审批审核，保留 `on-request`
审批策略及 `workspace-write` 沙盒边界。

模板默认允许自动注入项目指令，合计上限为 32 KiB。同步 config 会覆盖本机原有的
`project_doc_max_bytes = 0`。仅同步 rules 或 skills 不会改变宿主加载方式。
如需在单个已信任项目中关闭注入，在该项目的 `.codex/config.toml` 顶层设置
`project_doc_max_bytes = 0`。全局指令仍会加载。项目指令的采纳范围见
[全局规则](../../rules/README.md)。

在 Codex CLI 0.177.3 上可用 `codex debug prompt-input` 检查默认注入和项目级禁用。
在仓库根目录运行
`uv run --locked pytest -q tests/test_evaluation.py -k CodexDiscovery` 复核。
测试检查模型输入，无法证明模型遵循率。没有 CLI 时会跳过。

旧 `mcp_servers.computer-use` 属于本机集成配置，模板不接管该区块。确认
`unified-computer-use` 的 `cua_repl` 浏览器与桌面控制可用后，可在已有的本地
区块中设置 `enabled = false`，保留启动参数以便恢复。不要仅创建含 `enabled`
的 MCP 区块：当前 CLI 即使对停用项也要求有效的传输配置。同步会保留本地停用状态；
不要删除仍可能被新版服务和 `notify` 使用的 Computer Use 程序。

2.0 将模板默认模型切换为 `gpt-6.3-astra`，保留 `high` 推理档位。仅同步 rules 或 skills 不会切换模型。同步 config 前确认目标客户端可选该模型。模板设置 `model_context_window = 872000`，按 95% 有效比例
界面约显示 828K。本次更新移除了模板中的 `personality`、`features.js_repl`、
`tools.view_image` 和 `agents.job_max_runtime_seconds`，
并将 `agents.max_threads` 改为 `agents.max_concurrent_threads_per_session`。
若目标配置此前含有这些旧键，同步后需手动移除，以免旧值继续生效或与新键并存。

模板中的每个键都属于受管范围，包括 `notify`。当前 `notify` 含有本机绝对路径，
复用前应检查并调整为目标机器可用的命令，或从模板移除该键以保留目标原值。

## 备份与校验

目标已存在时，先备份到同目录的 `config.toml.backup`，仅保留最近一次同步前
的版本。写入的目标和备份权限为 `0600`；TOML 解析或合并结果校验失败时，
不覆盖原目标。

合并校验不等于 Codex 运行验证。同步后仍需在实际使用环境中确认相关配置、
通知命令和外部服务可用。
