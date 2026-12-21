---
name: rename-conversation
description: 仅在用户显式调用 /rename-conversation 或手动选择本技能时，才为 Antigravity 主对话或指定对话拟定或更新标题。普通拟标题、改名或总结请求不触发。
---

# 重命名 Antigravity 对话

仅手动触发。在读取对话之前，先确认用户直接调用了 `/rename-conversation`、在客户端选用了本技能，或明确点名要求使用它。
仅引用、讨论技能名或自动加载不算调用。未调用时按原请求处理，不执行下列步骤，不自动转向主对话。

使用 Antigravity 内置 `conversations` 技能（`ConversationService` HTTP+JSON 接口）为目标对话拟定或更新标题。

## 接口调用约定

- 对话读写直接遵循 Antigravity 内置 `conversations` 技能，使用 `POST http://$ANTIGRAVITY_LS_ADDRESS/product.v1.ConversationService/<Method>`，请求头带 `Content-Type: application/json`、`Connect-Protocol-Version: 1`、`x-antigravity-csrf-token: $ANTIGRAVITY_CSRF_TOKEN`。
- 若终端沙箱返回连接被拒或 HTTP 403（`Port ... not allowed for HTTP`），先核实失败原因。仅在宿主允许并满足审批要求时重试该请求。写入结果不明时先重新读取目标标题，避免重复更新。
- 构造 JSON 请求体时避免手拼未转义字符（标题含引号、反斜杠或中文时用安全序列化，如 `jq -n --arg ...` 或 `python3 -c` 生成 JSON）。

## 执行步骤

1. **定位目标对话。** 在侧边对话中直接调用 `rename-conversation` 即表示重命名所属主对话，无需再指定“主对话”。用 `$ANTIGRAVITY_CONVERSATION_ID` 调用 `GetConversation` 读取调用方。
   - 从侧边对话发起时，优先用 `metadata.rootConversationId` 读取主对话。缺少根 ID 时，可沿 `metadata.parentConversationId` 逐级读取到已确认的主对话。在主对话直接调用时，使用当前主对话。
   - 用户明确指定其他目标时，以指定目标为准，必要时用 `ListConversations` 辅助查找。关系缺失、冲突、循环或目标不唯一时，先向用户确认，不得回退到侧边对话或按最近活动猜测。
   - 用 `GetConversation` 返回的目标 `id` 核对身份，后续始终使用该目标的标题和摘要。

2. **拟定标题。**
   - 用户明确提供新标题时，直接采用。
   - 否则结合目标对话的 `annotations.title`、`state.summary` 和已知任务上下文概括主要任务，排除侧边对话中的重命名操作。缺少依据时向用户确认。

3. **执行或返回建议。**
   - 用户只要求拟标题时，返回建议标题，不调用 `UpdateConversation`。
   - 执行时先对比目标的 `annotations.title`，一致时直接报告现有标题。否则调用 `UpdateConversation`，将 `conversationId` 显式设为已确认的目标 ID，仅更新 `annotations.title`。核对返回的 `id` 与标题后报告最终名称，若修改的是非当前对话，一并说明目标对话 ID。
