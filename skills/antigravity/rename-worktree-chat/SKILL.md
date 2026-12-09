---
name: rename-worktree-chat
description: 为 Antigravity 对话标题加上工作区标识。用于用户要求按主工作区（primary）或 linked worktree 当前 Git 分支名重命名当前对话或指定对话的场景，也支持仅拟定标题。
---

# 用工作区标识重命名 Antigravity 对话

使用本技能自带脚本 [conversation_title.py](./scripts/conversation_title.py) 识别当前工作区标签并读写 Antigravity `ConversationService` 标题。共享工作树判定规则路径相对于本 `SKILL.md`：仓库中用 `../../_shared/git-worktree-list.md`，平铺安装后用 `../_shared/git-worktree-list.md`。

## 脚本调用约定

优先使用本技能安装目录中的脚本路径（默认 `~/.gemini/config/skills/rename-worktree-chat/scripts/conversation_title.py`；在源码仓库内调试时可使用仓库内路径）。

- `inspect` 只执行本地只读 Git 查询，在标准沙箱内直接运行。
- `get`、`set`、`list` 调用本机 `ConversationService`（从进程环境变量读取地址与 CSRF token，不要在命令行拼接 `$ANTIGRAVITY_*` 变量）。如标准沙箱返回 HTTP 403（`Port ... not allowed for HTTP`）或连接受限，**仅将这一条单独的脚本命令**切到非沙箱重试，保持 `python3 <脚本路径> <子命令> ...` 的直接参数形式，避免 shell 变量展开和命令串接，便于用户一次性授权。

## 执行步骤

1. **确定工作区标签。** 在目标工作目录运行 `inspect`：

   ```bash
   python3 ~/.gemini/config/skills/rename-worktree-chat/scripts/conversation_title.py inspect
   ```

   按共享工作树规则判定结果：
   - **主工作树**（`worktree_type == "primary"`）：标签固定为 `primary`。
   - **linked worktree**（`worktree_type == "linked"`）：标签为当前 Git 分支名（`branch`，例如 `feat/login`）。
   - 若 linked worktree 处于 `detached HEAD`（无分支名）、目录非 Git 仓库、为裸仓库，或工作树类型无法确认（`tag` 为空），不要猜测标签；向用户确认标签（可附上脚本给出的 `suggested_fallback_tag` 作为候选）。

2. **确认目标对话并读取现有标题。** 运行 `get`：

   ```bash
   python3 ~/.gemini/config/skills/rename-worktree-chat/scripts/conversation_title.py get
   ```

   - 默认针对当前对话（`ANTIGRAVITY_CONVERSATION_ID`）。
   - 在子会话中用户要求重命名主对话时，传入 `--root`，解析到 `metadata.rootConversationId`。
   - 用户明确指定其他对话时，可用 `list --current-project` 查找；仅在上下文能唯一确定目标时继续，否则向用户确认。

3. **拟定标题。**
   - 默认格式为 `[<工作区标签>] <标题正文>`。
   - 用户明确提供新标题时，以其作为正文。
   - 否则结合当前对话的工作上下文和实际工作内容，用简短措辞概括当前主要任务，尽量写明工作对象和目标；可参考 `get` 返回的 `title` 与 `summary`。缺少拟定正文的依据时，向用户确认主要任务或标题。
   - 原标题准确概括当前任务时，可以沿用其正文。沿用时仅移除开头已确认属于旧工作区标识的方括号前缀（例如旧 `[primary]` 或旧分支前缀），保留正文中的其他方括号内容；新标签在开头只保留一次。

4. **执行或返回建议。**
   - 用户只要求拟标题时，返回建议标题，不调用 `set`。
   - 用户要求执行重命名时，先对比拟定标题与当前 `title`；一致时直接报告现有标题无需更改。否则运行 `set` 更新并核对返回的 `verified: true` 与最终标题，报告最终名称（如修改的是非当前对话，一并说明目标对话 ID）：

     ```bash
     python3 ~/.gemini/config/skills/rename-worktree-chat/scripts/conversation_title.py set --title "[<工作区标签>] <标题正文>"
     ```
