# Git 工作树列表

在已确认的 Git 仓库中运行 `git worktree list --porcelain -z`。这是只读登记查询。用 NUL 分隔字段，以空字段分隔记录。将字段名与值在第一个空格处分开，完整保留路径和状态原因。列表读取失败时报告具体原因。

- 列表首条记录若非 `bare`，即为主工作树。根据已确认的当前 checkout 根目录，按规范化后的绝对路径唯一匹配登记。保留原始登记路径用于展示。路径无法唯一匹配时，当前项未确认。
- 分支取 `branch refs/heads/...` 中的完整分支名。短 HEAD OID 来自同一条登记，并保留完整 OID 供后续核验。`detached` 项显示 `detached HEAD` 和可用的短 OID。全零的 HEAD 显示“尚无提交”，分支或 HEAD 无法确认时注明原因。`bare` 项显示“裸仓库，无 checkout”。

将调用方要展示的条目按 Git 返回顺序排成 Markdown 有序列表。每条依次显示编号、绝对路径、适用标记、分支和短 HEAD OID。标记放在路径后的括号内，例如“主工作树”“当前工作树”、`locked` 或 `prunable`。路径、分支名和 OID 使用行内代码。

```markdown
1. `/path/to/repo`（主工作树、当前工作树） · 分支 `main` · HEAD `a1b2c3d`
2. `/path/to/feature` · 分支 `feature/example` · HEAD `d4e5f6a`
3. `/path/to/inspection`（locked） · detached HEAD `b7c8d9e`
```
