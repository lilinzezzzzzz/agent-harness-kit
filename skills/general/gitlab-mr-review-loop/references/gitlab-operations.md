# GitLab 操作与门禁

支持 GitLab.com 与已核实的自建实例（含多级群组）。下述命令中的 `$host` 为实例主机名（含必要端口），`$project_id` 为数字项目 ID 或完整 URL 编码的项目路径（如 `group%2Fsubgroup%2Fproject`），`$iid` 为项目内 MR 编号（不可使用全局 MR ID）。无法连接自建实例时，绝不回退到公共 GitLab。

## 只读定位与元数据查询

从 MR 链接或已核实的项目上下文确定实例、目标项目和 IID。优先使用已认证的 `glab`，先读取 MR 本身。

```bash
glab api --hostname "$host" "projects/$project_id/merge_requests/$iid"
```

核对 `web_url`、`iid`、`state`、`source_project_id`、`target_project_id`、`source_branch`、`target_branch`。确定同仓库或 fork。先处理[上次未确认的合并](#合并回读与跨轮恢复)。已合并或关闭时不再启动新审查。

对开放的 MR，记录源提交 `head_sha`（`sha` 或 `diff_refs.head_sha`）和[门禁表](#合并门禁与-sha-绑定合并)中的平台字段，包括 `head_pipeline` 的 ID、SHA 和状态。源提交字段不一致时重新核实。按流程分页读取全部讨论，需要核验审批时再查询审批规则。

[GitLab 异步计算合并状态](https://docs.gitlab.com/api/merge_requests/#single-merge-request-response-notes)。按 `detailed_merge_status` 区分原因，不能仅凭 `has_conflicts == false` 报告无冲突。

- `checking`、`preparing`、`unchecked` 表示平台尚未确认。可稍后有限重查或等下一轮，仍未确认时暂不合并，也不据此解除已知冲突。
- `conflict` 或 `has_conflicts == true` 按冲突处理。`need_rebase`、`ci_still_running` 等分别报告实际门禁原因，不推断存在文本冲突。
- 仅 `mergeable` 且 `has_conflicts == false` 可通过平台冲突检查，仍须核实隔离检查和其余门禁。

```bash
glab api --hostname "$host" --paginate \
  "projects/$project_id/merge_requests/$iid/discussions?per_page=100"
glab api --hostname "$host" "projects/$project_id/merge_requests/$iid/approval_state"
```

讨论读取不全时只能报告已知情况，不能断言没有新反馈，也不能写入。无权限或实例不支持审批查询时标明未知，不推断为已批准。

## 拉取远端目标与 MR 提交

匹配本地 Git 远端与目标主机及仓库路径（兼容 SSH 与 HTTPS），保持当前工作区和本地分支完全不变：

1. 按 `SKILL.md` 中的共享抓取脚本抓取远端目标分支最新提交，记为 `target_sha`。
2. 仅拉取该 MR 的发布头提交到 `FETCH_HEAD`，不更新任何本地分支或跟踪引用：

   ```bash
   git fetch --no-tags --no-recurse-submodules --refmap= "$remote" "refs/merge-requests/$iid/head" || exit 1
   fetched_sha="$(git rev-parse --verify 'FETCH_HEAD^{commit}')" || exit 1
   ```

3. 抓取或解析失败时不能沿用旧的 `FETCH_HEAD`。校验 `fetched_sha == head_sha`。若不一致，重新查询 MR 并核实最新版本。无法核实时停止依赖该版本的审查、评论和合并，报告差异，不用本地 `HEAD` 替代。

## 审查记录核验

按时间从近到远，在会话、巡检记录和全部讨论中找同时满足以下条件的最近一次审查。

1. **来源可信**。有本流程实际完成审查的可核验执行记录，或能用发布回执核对实例、项目、IID、评论 ID、作者用户 ID 和原文。编辑过的评论、显示名、普通 SHA、引用的锚点或他人的局部评审都不能单独证明覆盖范围。
2. **对象一致**。同一实例、MR、源和目标项目及分支，两个完整提交及[交付范围](review-and-report.md#核对交付范围)均可还原。记录中的源和目标提交分别记为 `last_reviewed_sha`、`last_target_sha`。
3. **覆盖连续**。此前已审整个 MR，后续增量及目标集成审查连续覆盖到记录版本。能还原结论、验证依据、未完成检查和历轮尚未解除的审查阻塞项。定向复核、部分审查或中断记录不能推进基线。

只读审查也可形成基线。有未解决的问题不等于审查范围不完整。记录相互矛盾或无法确认覆盖时回到完整审查，保留已知问题及待验证事项。

在会话或巡检记录中保留这些事实。只有获准、确需发帖且本轮满足上述条件时，才在评论末尾加以下定位信息。两处源 SHA 相同，目标为本轮核实的完整 SHA。新旧格式的锚点都只用于查找记录。

```markdown
Reviewed-Commit: <full_head_sha>
<!-- review-checkpoint: sha=<full_head_sha> target=<target_branch>@<target_sha> -->
```

## 每次写入前核验

评论和合并各自在写入前重读 MR、核实源 SHA、用共享抓取脚本刷新目标 SHA，并分页重读讨论。不能沿用预检或上一次写入的结果。

| 刷新结果 | 处理 |
| --- | --- |
| MR 已合并或关闭 | 停止后续写入，报告实际状态 |
| 实例、项目、IID、源或目标项目、分支或任一端 SHA 变化 | 放弃旧稿及旧操作，重新核对对象、授权和[审查范围](../SKILL.md#3-选择审查范围)，不直接替换 SHA |
| 无法核实身份、开放状态、任一端版本或完整讨论 | 停止写入，报告缺口 |
| 有新反馈或证据 | 先复核并更新结论。需要重新审查时，完成后再次执行写前核验 |
| 对象和版本一致，确认仍为 `opened`，没有未复核反馈 | 评论重新查重，合并重新核验全部门禁 |

## 评论写前核验与去重

在评论授权范围内，按[每次写入前核验](#每次写入前核验)刷新。按触发场景和影响识别同一问题。先排除冲突提醒和发布结果未明的内容，再按该 MR 的实际讨论和发布回执选择评论栏目。内部记录中的问题编号、解决或复发状态均不能证明作者已收到反馈。

| 情况 | 是否发帖 |
| --- | --- |
| 问题仍有效且从未有等价反馈 | 按新增问题完整反馈，包括只读审查后版本未变或内部已重开的复发问题 |
| 已有等价反馈，包括他人刚发布的评论 | 只补充有实质变化的剩余问题或验证缺口。已核实解决后复发属于实质变化，按原项去重反馈一次。仅作者声称修复而现象未变时不重发。必要回应和新建议仅在授权涵盖时发送 |
| 已解决或已证伪 | 不补发。笼统要求“有进展时评论”时，若只剩解决结果就仅向用户汇报。只有明确要求在 MR 发布解决通知时，才对已反馈的问题去重后汇总一次 |
| 上次发布结果不明 | 跨轮保留待核实状态，查明前不重发相关内容 |
| 合并冲突出现、持续或解除 | 均不发帖。即便反馈其他问题，正文也不写冲突提醒 |

无可发布差异时跳过评论，不为保存记录单独发帖。去重不解除阻塞。写前刷新无法原子防止并行发布。

## 发布评论与 Quick Actions 防护

仅在当前请求或定时指令明确授权发布评论时执行写入：

1. **Quick Actions 检查**：发布前逐行扫描评论正文（包含代码块外的普通行），检查去除行首空白后以 `/` 开头的独立行（如 `/merge`、`/approve`、`/close`、`/assign`、`/rebase`、`/label` 等 [GitLab Quick Actions](https://docs.gitlab.com/user/project/quick_actions/)），避免借评论正文误触发平台操作；若出现，改写为行内代码或普通叙述文字后再发。
2. **安全传参发布**：将最终 Markdown 写入临时文件，使用 `-F body=@"$body_file"` 或安全 JSON 序列化提交，避免 shell 引号转义破坏正文：

   ```bash
   glab api --hostname "$host" --method POST \
     "projects/$project_id/merge_requests/$iid/notes" \
     -F "body=@$body_file"
   ```

3. **回读核验**：按返回的 `id` 回读评论，核对作者用户 ID 和原文，按问题记录已反馈内容、评论链接（`#note_<id>`）和发布回执。超时或无法确认时分页读取 `discussions` 查重，仍不明时记录待核实项并报告。无论结果如何都清理临时正文文件。

## 合并门禁与 SHA 绑定合并

先判断审查结论，再核验当前平台状态。**未获合并授权、任一条件不满足或无法核实，均不调用合并接口。** 向用户说明具体原因。

1. 确认当前请求或定时指令授权直接合并该 MR。存在结果未明的合并操作时，必须另行满足[跨轮恢复中的人工重试条件](#合并回读与跨轮恢复)。只有评论授权时不合并。
2. 确认本轮所需的审查和必要验证已完成并通过。所有历史审查阻塞项均已核实为 `Resolved` 或 `Disproved`，本轮无新增阻塞项。将已审源提交固定为 `reviewed_sha`。
3. 合并前独立执行[每次写入前核验](#每次写入前核验)，刷新审批和流水线。根据刷新后的证据重新判断审查结论及下表各项。

| 门禁 | 放行条件 |
| --- | --- |
| MR 与版本 | `state == "opened"`、`draft == false`、同仓库（`source_project_id == target_project_id`），当前 `sha == reviewed_sha`，远端目标 SHA 与已审 `target_sha` 一致 |
| 冲突与可合并状态 | `has_conflicts == false` 且 `detailed_merge_status == "mergeable"`。若[集成检查](review-and-report.md#审查当前版本)曾发现冲突，已核实当前版本冲突解除 |
| 讨论 | 已读全部讨论，没有未复核的新反馈，且 `blocking_discussions_resolved == true` |
| 审批 | 确认无审批要求，或所有适用的审批规则均已满足 |
| CI | 已配置时，`head_pipeline` 存在、`head_pipeline.sha == reviewed_sha` 且 `head_pipeline.status == "success"`。仅独立核实项目未配置 CI 后可标为不适用，并披露“无流水线门禁” |

**冲突处理**。GitLab 或适用的隔离集成检查任一方报告冲突都禁止合并，仅向用户说明依据。一方通过不能抵消另一方的冲突。若[模拟策略](review-and-report.md#隔离验证)与平台的一致性存疑，单独报告模拟结果与验证缺口，不能靠该模拟确认或排除冲突。冲突解除后按[第 3 步](../SKILL.md#3-选择审查范围)完成所需复审，再核验全部门禁。

**流水线支持范围**。缺少流水线或配置不可读不能证明未配置 CI。仅支持直接验证已审源提交的流水线。[Merged Results Pipeline（合并结果流水线）](https://docs.gitlab.com/ci/pipelines/merged_results_pipelines/)验证临时合并提交，暂不支持以其成功结果放行。向用户报告限制，仅在授权涵盖门禁状态反馈时才就此发帖。

[GitLab 合并接口](https://docs.gitlab.com/api/merge_requests/#merge-a-merge-request)的 `sha` 只约束源提交。若授权要求合并瞬间也必须锁定目标 SHA，写前抓取无法提供此保证，不执行合并。不开启自动合并，不加入 Merge Train，不覆盖 MR 的源分支删除设置。

仅在全部达标且即将发送请求时，在会话或巡检记录中保存实例、项目、IID、两端分支与已审 SHA、授权范围和尝试时间，标记结果待核实。发送后立即按下节回读。

```bash
glab api --hostname "$host" --method PUT \
  "projects/$project_id/merge_requests/$iid/merge" \
  -f "sha=$reviewed_sha"
```

## 合并回读与跨轮恢复

每次调用后（包括超时）重读原 MR，保留响应和核验结果。下一轮发现待核实记录时，先按原操作身份和已审版本核对，不用当前分支顶端替代当时的提交。

| 回读结果 | 处理 |
| --- | --- |
| 已合并 | 按实际合并策略核对已交付的源提交、目标分支与基线、`merge_commit_sha` 或 `squash_commit_sha`。必要时核对提交历史及平台事件。版本不符或证据不足时报告差异或未知项，不再写入。无法证明由本次请求完成时只报告“MR 已合并” |
| 已关闭未合并 | 记录实际状态并结束，不重开或重发 |
| 仍开放且确认上次请求已失败或未生效 | 记录依据，结束上次尝试。再次发起前重新判断授权、审查范围和全部门禁，不能直接重放旧请求 |
| 结果仍不明 | 跨轮保留待核实记录，报告缺口，不自动重发。仅见 `opened` 不足以证明上次请求已失败。身份和版本可核实时可继续独立审查 |

**持续未明时的人工重试**。下一轮核验后仍无法确认时，向用户列明原操作、已查证的状态、证据缺口和重复请求风险，请其人工核对。默认继续只读核验该操作，不能因等待时间、巡检次数或原有合并授权而重发。

仅当适用规则允许，且用户明知原请求可能已执行、明确接受重复风险并针对指定 MR、源和目标分支及两端 SHA 特别批准重试一次时，才可在原结果未明时发起新尝试。授权不能证明原请求失败，源 SHA 绑定也不能保证防重。若仍有必须证明未生效或防止重复的约束而无法满足，保持待核实，不发送。

重试前重新核对原操作结果、审查范围、必要验证及全部写前门禁。已合并、关闭、身份或版本变化、任一门禁不满足或无法核实时均停止。保留原记录，发送前关联新尝试并消耗一次性授权，再次超时不得沿用。

合并后结束，不另外删除远端分支或改动本地分支。另有收尾请求时使用 `pr-mr-workflow`。
