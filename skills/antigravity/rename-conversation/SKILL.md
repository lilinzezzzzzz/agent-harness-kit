---
name: rename-conversation
description: 仅在用户显式调用 /rename-conversation 或手动选择本技能时，才为 Antigravity 主对话或指定对话拟定或更新带工作区标识的标题。普通拟标题、改名或总结请求不触发。
---

# 用工作区标识重命名 Antigravity 对话

仅手动触发。在读取对话或工作树之前，先确认用户直接调用了 `/rename-conversation`、在客户端选用了本技能，或明确点名要求使用它。
仅引用、讨论技能名或自动加载不算调用。未调用时按原请求处理，不执行下列步骤，不自动添加标签或转向主对话。

结合 Git 工作树判定规则与 Antigravity 内置 `conversations` 技能（`ConversationService` HTTP+JSON 接口）为对话标题加上工作区前缀。共享工作树判定规则路径相对于本 `SKILL.md`：仓库中用 `../../_shared/git-worktree-list.md`，平铺安装后用 `../_shared/git-worktree-list.md`。

## 接口调用约定

- 对话读写直接遵循 Antigravity 内置 `conversations` 技能，使用 `POST http://$ANTIGRAVITY_LS_ADDRESS/product.v1.ConversationService/<Method>`，请求头带 `Content-Type: application/json`、`Connect-Protocol-Version: 1`、`x-antigravity-csrf-token: $ANTIGRAVITY_CSRF_TOKEN`。
- 若终端沙箱返回连接被拒或 HTTP 403（`Port ... not allowed for HTTP`），先核实失败原因。仅在宿主允许并满足审批要求时重试该请求。写入结果不明时先重新读取目标标题，避免重复更新。
- 构造 JSON 请求体时避免手拼未转义字符（标题含引号、反斜杠或中文时用安全序列化，如 `jq -n --arg ...` 或 `python3 -c` 生成 JSON）。

## 执行步骤

1. **定位目标对话。** 在侧边对话中直接调用 `rename-conversation` 即表示重命名所属主对话，无需再指定“主对话”。用 `$ANTIGRAVITY_CONVERSATION_ID` 调用 `GetConversation` 读取调用方。
   - 从侧边对话发起时，优先用 `metadata.rootConversationId` 读取主对话。缺少根 ID 时，可沿 `metadata.parentConversationId` 逐级读取到已确认的主对话。在主对话直接调用时，使用当前主对话。
   - 用户明确指定其他目标时，以指定目标为准，必要时用 `ListConversations` 辅助查找。关系缺失、冲突、循环或目标不唯一时，先向用户确认，不得回退到侧边对话或按最近活动猜测。
   - 用 `GetConversation` 返回的目标 `id` 核对身份，后续始终使用该目标的工作区、标题和摘要。

2. **确定目标对话的工作区标签。** 根据宿主提供的工作区上下文定位目标目录。`GetConversation` 的 `metadata.projectId` 和 `environmentId` 可用于核对项目和环境。只有能确认侧边对话与主对话共用同一工作树时，才可复用侧边对话的工作目录。
   - 在目标目录执行只读检查 `git rev-parse --show-toplevel`、`git symbolic-ref --quiet HEAD` 和 `git worktree list --porcelain -z`。按共享工作树规则匹配根目录并核对分支，无需展示列表。
   - 主工作树用 `primary`。关联工作树用完整分支名，仅去掉 `refs/heads/`，保留所有 `/`。
   - 目录无法确定或不可访问、非 Git 仓库、裸仓库、处于 `detached HEAD` 或工作树与分支无法确认时，说明原因并向用户确认路径或标签。

3. **拟定标题。**
   - 默认格式为 `[<工作区标签>] <标题正文>`。
   - 用户明确提供新标题时，以其作为正文。
   - 否则结合目标对话的 `annotations.title`、`state.summary` 和已知任务上下文概括主要任务，排除侧边对话中的重命名操作。缺少依据时向用户确认。
   - 原标题准确概括当前任务时可沿用正文，仅移除开头已确认属于旧工作区标识的方括号前缀（如旧 `[primary]` 或旧分支前缀），保留正文中的其他方括号内容；新标签在开头只保留一次。

4. **执行或返回建议。**
   - 用户只要求拟标题时，返回建议标题，不调用 `UpdateConversation`。
   - 执行时先对比目标的 `annotations.title`，一致时直接报告现有标题。否则调用 `UpdateConversation`，将 `conversationId` 显式设为已确认的目标 ID，仅更新 `annotations.title`。核对返回的 `id` 与标题后报告最终名称，若修改的是非当前对话，一并说明目标对话 ID。
