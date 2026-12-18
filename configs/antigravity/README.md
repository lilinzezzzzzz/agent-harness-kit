# Antigravity Config

本目录维护可复用的 Antigravity 配置源文件（JSONC 格式，支持 `//`、`/* */` 注释与尾逗号）：

- [config.jsonc](config.jsonc)：通用 `userSettings` 偏好模板（剥离注释后按受管键递归合并为标准 `config.json`）。
- [mcp_config.jsonc](mcp_config.jsonc)：MCP 服务器配置（剥离注释后整文件覆盖为标准 `mcp_config.json`）。

通用同步入口与维护约定见 [Configs](../README.md)。后续更新时，请勿提交 API Key、token、cookie、本机主机名、个人目录授权路径或安装时间戳等机器私有信息。

## 同步

在仓库根目录运行以下命令，再依次选择 `config` → `antigravity`：

```bash
./sync-agents.sh
```

默认目标为 `~/.gemini/config/config.json` 与 `~/.gemini/config/mcp_config.json`，可通过 `ANTIGRAVITY_ROOT` 环境变量改变目标根目录。

## 同步边界

- **`config.jsonc` → `config.json`（按受管键合并）**：[合并脚本](../../scripts/merge_antigravity_config.py) 剥离 JSONC 注释与尾逗号后，对 JSON 对象做递归合并，仅更新模板中存在的键，保留目标文件里的 `plugins`（含安装来源与时间戳）、`sidecars`、`userSettings.remoteControlHostname`、`userSettings.globalPermissionGrants` 等本机状态与路径授权。目标已存在时，先备份到同目录的 `config.json.backup`（权限 `0600`）。
- **`mcp_config.jsonc` → `mcp_config.json`（整文件覆盖）**：通过同一脚本带 `--overwrite` 剥离注释并校验为合法 JSON 后，整文件覆盖目标 `mcp_config.json`，不自动备份已有设置。

## 机器路径与运行前提

- [mcp_config.jsonc](mcp_config.jsonc) 中的 `/opt/homebrew/bin/mise` 适用于 macOS（Apple Silicon Homebrew）环境；在其他平台或不同安装路径下复用前，请调整为本机可用的 `mise` 路径。
- `chrome-devtools-mcp` 通过 `--autoConnect` 自动连接本机运行中的 Chrome 实例（需 Chrome 144+ 并在 `chrome://inspect/#remote-debugging` 开启远程调试，macOS 还需允许宿主应用访问 Chrome 数据目录）；同步成功不代表浏览器远程调试或外部工具已就绪。
