---
name: rename-conversation
description: 为 Antigravity 对话标题加上工作区标识。用于用户要求按主工作区（primary）或 linked worktree 当前 Git 分支名重命名当前对话或指定对话的场景，也支持仅拟定标题。
---

# 用工作区标识重命名 Antigravity 对话

结合 Git 工作树判定规则与 Antigravity 内置 `conversations` 技能（`ConversationService` HTTP+JSON 接口）为对话标题加上工作区前缀。共享工作树判定规则路径相对于本 `SKILL.md`：仓库中用 `../../_shared/git-worktree-list.md`，平铺安装后用 `../_shared/git-worktree-list.md`。

## 接口调用约定

- 对话读写直接遵循 Antigravity 内置 `conversations` 技能，使用 `POST http://$ANTIGRAVITY_LS_ADDRESS/product.v1.ConversationService/<Method>`，请求头带 `Content-Type: application/json`、`Connect-Protocol-Version: 1`、`x-antigravity-csrf-token: $ANTIGRAVITY_CSRF_TOKEN`。
- 若终端沙箱返回连接被拒或 HTTP 403（`Port ... not allowed for HTTP`），先核实失败原因。仅在宿主允许并满足审批要求时重试该请求。写入结果不明时先重新读取目标标题，避免重复更新。
- 构造 JSON 请求体时避免手拼未转义字符（标题含引号、反斜杠或中文时用安全序列化，如 `jq -n --arg ...` 或 `python3 -c` 生成 JSON）。

## 执行步骤

1. **确定工作区标签。** 在目标工作目录执行只读 Git 检查（`git rev-parse --show-toplevel`、`git symbolic-ref --quiet --short HEAD`、`git worktree list --porcelain -z`），按共享工作树规则判定：
   - **主工作树**（列表首条且非 `bare`，与当前根目录规范化路径唯一匹配）：标签固定为 `primary`。
   - **linked worktree**：标签为当前 Git 分支名（例如 `feat/login`）。
   - 若处于 `detached HEAD`（无分支名）、目录非 Git 仓库、为裸仓库或工作树类型无法确认，不要猜测标签；向用户确认（可给出 `detached-<short-head>` 或目录名作为候选）。

2. **确认目标对话并读取现有标题。** 调用 `GetConversation`：
   - 默认目标为当前对话（`$ANTIGRAVITY_CONVERSATION_ID`）。
   - 在子会话中用户要求重命名主对话时，先读取当前对话的 `metadata.rootConversationId`，再以其为目标读取主对话。
   - 用户明确指定其他对话时，用 `ListConversations`（可按 `$ANTIGRAVITY_PROJECT_ID` 过滤）查找；仅在上下文能唯一确定目标时继续，否则向用户确认。

3. **拟定标题。**
   - 默认格式为 `[<工作区标签>] <标题正文>`。
   - 用户明确提供新标题时，以其作为正文。
   - 否则结合当前对话的工作上下文和实际工作内容，用简短措辞概括主要任务（可参考 `annotations.title` 与 `state.summary`）；缺少依据时向用户确认。
   - 原标题准确概括当前任务时可沿用正文，仅移除开头已确认属于旧工作区标识的方括号前缀（如旧 `[primary]` 或旧分支前缀），保留正文中的其他方括号内容；新标签在开头只保留一次。

4. **执行或返回建议。**
   - 用户只要求拟标题时，返回建议标题，不调用 `UpdateConversation`。
   - 用户要求执行重命名时，先对比拟定标题与现有 `annotations.title`；一致时直接报告现有标题无需更改。否则调用 `UpdateConversation` 仅更新 `annotations.title`，核对返回结果中的 `annotations.title` 与预期一致后报告最终名称（若修改的是非当前对话，一并说明目标对话 ID）。
