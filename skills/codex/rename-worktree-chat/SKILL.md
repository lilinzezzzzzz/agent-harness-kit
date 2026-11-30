---
name: rename-worktree-chat
description: 为 Codex 主聊天标题加上工作区标识。用于用户要求按主工作区或 worktree 标识重命名主聊天的场景，包括从侧边聊天发起的请求。
---

# 用工作区标识重命名主聊天

1. 确认目标聊天。从侧边聊天收到“主聊天”或“main chat”的请求时，使用父聊天引用中的 `threadId` 和 `hostId`。在主聊天直接收到请求时，使用当前聊天的标识。用 `read_thread`（`includeTurns: false`）读取目标标题与 `cwd`。需要通过 `list_threads` 查找时，只在现有上下文能唯一确定目标的情况下继续。
2. 读取共享标题规则。路径相对于本 `SKILL.md` 所在目录，仓库中用 `../../_shared/worktree-chat-title.md`，平铺安装后用 `../_shared/worktree-chat-title.md`。按规则根据目标聊天的 `cwd` 取标签，并根据该聊天的工作上下文和工作内容拟定正文。无法确定标签时，向用户确认路径或标签。缺少拟定正文的依据时，向用户确认主要任务或标题。
3. 用户要求执行重命名时，按共享规则更新并核对标题，报告最终名称。用户只要求拟标题时，返回建议标题。
