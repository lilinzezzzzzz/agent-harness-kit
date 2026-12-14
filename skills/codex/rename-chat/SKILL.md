---
name: rename-chat
description: 仅在用户显式调用 $rename-chat 或手动选择本技能时，才为 Codex 主聊天拟定或更新带工作区标识的标题。普通拟标题、改名或总结请求不触发。
---

# 用工作区标识重命名主聊天

仅手动触发。先确认用户直接调用了 `$rename-chat`、在客户端选用了本技能，或明确点名要求使用它。
仅引用、讨论技能名或自动加载不算调用。未调用时按原请求处理，不执行下列步骤，不自动添加标签或转向主聊天。

1. **定位主聊天。** 在侧边聊天中只输入 `$rename-chat` 即表示重命名所属主聊天，无需再指定“主聊天”。使用父聊天引用中的 `threadId` 和 `hostId`。在主聊天直接调用时，使用当前聊天的标识。
   - 用目标标识调用 `read_thread`（`includeTurns: false`），核对主聊天 ID，读取其标题和 `cwd`。必要时用 `list_threads` 辅助查找。若无法唯一确认主聊天，先向用户确认，不得回退到侧边聊天或按最近活动猜测。
2. **识别目标聊天的工作树。** 在目标聊天所在主机的 `cwd` 执行只读检查 `git rev-parse --show-toplevel`、`git symbolic-ref --quiet HEAD` 和 `git worktree list --porcelain -z`。按共享工作树规则匹配根目录并核对分支，无需展示列表。规则路径相对于本文件，仓库中用 `../../_shared/git-worktree-list.md`，平铺安装后用 `../_shared/git-worktree-list.md`。
   - 主工作树用 `primary`。关联工作树用当前分支的完整名称，仅去掉 `refs/heads/`，保留所有 `/`。
   - 若目标目录缺失或不可访问、非 Git 仓库、裸仓库、处于 `detached HEAD`，或无法唯一确认工作树与分支，说明原因并向用户确认路径或标签。不要改查侧边聊天的目录或从目录名推断标签。
3. **拟定或更新主聊天标题。** 按共享标题规则处理正文和前缀，仓库中用 `../../_shared/worktree-chat-title.md`，平铺安装后用 `../_shared/worktree-chat-title.md`。概括主聊天的任务，排除侧边聊天中的重命名操作。只要求拟标题时返回建议，不写入。执行时仅更新已确认的主聊天，核对并报告最终名称。
