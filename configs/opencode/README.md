# OpenCode Config

本目录维护可复用的 OpenCode 配置 [opencode.jsonc](opencode.jsonc)。通用同步入口
与维护约定见 [Configs](../README.md)。

后续新增配置时，请勿提交 API Key、token、cookie、真实服务凭证或其他机器私有信息。

## 同步与受管范围

在仓库根目录运行以下命令，再依次选择 `config` → `opencode`：

```bash
./sync-agents.sh
```

默认目标为 `~/.config/opencode/opencode.jsonc`，可通过 `OPENCODE_ROOT`
环境变量改变目标根目录。[同步脚本](../../sync-agents.sh) 通过 uv 和 Python 3.11+
运行 [JSONC 合并器](../../scripts/merge_opencode_config.py)。

- 首次安装保留模板原文，若客户端同时创建了配置，停止同步并保留客户端文件。
  已有配置按模板当前包含的键逐层合并。
  例如，更新 `mcp.servers.context7.url` 会保留本机的 `mcp.servers.browse`
  和 `context7` 内未受管的键。模板移除某个键后不再管理它，也不会从本机删除它。
- 数组、标量及类型发生变化的受管值整项替换。请在模板维护 `permissions`、
  `plugins` 等受管数组，避免依赖只添加在本机数组中的条目。
- 保留本机未改动区域的注释。合并前校验源与目标，拒绝重复键、无效 JSONC
  和符号链接目标。内容不变时显示 `Config unchanged`，不写配置，也不创建或覆盖备份。
  内容有变化时，先备份原文至同目录的 `opencode.jsonc.backup`，再原子替换目标。
  新写入的文件权限为 `0600`。备份保留最近一次实际更新前的版本。
- 同步需要支持目录 `flock` 和硬链接的 POSIX 环境。两个同步进程竞争同一目录时，
  后者会退出。脚本在备份前和替换目标前核对文件身份、修改时间及内容。
  检测到客户端写入时会中止，保留客户端文件并撤回本次备份更新。
  不遵守该锁的客户端仍可能在最终检查和替换之间写入，建议避免同时保存。
- 同步不验证 OpenCode schema，也不会启动插件或 MCP 服务。

配置按 OpenCode V2 原生字段维护（`formatter`、`permissions`、`agents`、`plugins`、`mcp.servers`），文件使用 JSONC 语法，可写 `//` 注释说明选型与用途。V2 插件实现与 V1 不兼容，npm 插件需使用 V2 原生包。

## 浏览器自动化

需要连接日常浏览器时，可在本机单独配置 `mcp.servers.browse`。本机可执行文件
路径和环境变量不写入仓库模板。

- 默认使用桌面端内置 `browser` 工具（导航、点击、填表、截图、console/network、性能 trace、Lighthouse、CPU/堆分析），无需额外安装；截图要求标签页可见且聚焦。
- 仅当需要 Playwright 独有能力（`run_code_unsafe` 任意脚本、视口 resize/media 模拟）或非桌面端场景（TUI/CLI/headless）时，才把 `mcp.servers.playwright` 加回配置，并先安装浏览器副本：macOS `npx playwright install chromium`；Linux `npx playwright install --with-deps chromium`。
