# GitLab 操作与门禁

支持 GitLab.com 与已核实的自建实例（含多级群组）。下述命令中的 `$host` 为实例主机名（含必要端口），`$project_id` 为数字项目 ID 或完整 URL 编码的项目路径（如 `group%2Fsubgroup%2Fproject`），`$iid` 为项目内 MR 编号（不可使用全局 MR ID）。无法连接自建实例时，绝不回退到公共 GitLab。

## 只读定位与元数据查询

从 URL 解析主机、完整项目路径与 MR 编号，优先使用已认证的 `glab` 读取实时状态与讨论：

```bash
glab api --hostname "$host" "projects/$project_id/merge_requests/$iid"
glab api --hostname "$host" --paginate \
  "projects/$project_id/merge_requests/$iid/discussions?per_page=100"
```

需要核验审批状态时尝试查询（无权限或实例版本不支持时标为“审批状态未知”，不得假定已批准）：

```bash
glab api --hostname "$host" "projects/$project_id/merge_requests/$iid/approval_state"
```

核对返回字段：`web_url`、`state`、`draft`、`source_project_id`、`target_project_id`、`source_branch`、`target_branch`、`sha`（或 `diff_refs.head_sha`）、`has_conflicts`、`detailed_merge_status`、`blocking_discussions_resolved`、`head_pipeline`（含其 `id`、`sha`、`status`）。

## 拉取远端目标与 MR 提交

匹配本地 Git 远端与目标主机及仓库路径（兼容 SSH 与 HTTPS），保持当前工作区和本地分支完全不变：

1. 按 `SKILL.md` 中的共享抓取脚本抓取远端目标分支最新提交，记为 `target_sha`。
2. 仅拉取该 MR 的发布头提交到 `FETCH_HEAD`，不更新任何本地分支或跟踪引用：

   ```bash
   git fetch --no-tags --no-recurse-submodules --refmap= "$remote" "refs/merge-requests/$iid/head" || exit 1
   fetched_sha="$(git rev-parse --verify 'FETCH_HEAD^{commit}')" || exit 1
   ```

3. 抓取或解析失败立即停止，不能沿用旧的 `FETCH_HEAD`。校验 `fetched_sha == head_sha`（与 API 返回一致）。若不一致，重新查询 MR 元数据确认作者是否刚推送新提交；核对失败时停止审查与合并并报告版本差异，绝不用本地 `HEAD` 替代。

## 审查记录核验

按时间核对本会话或受信巡检历史与全部讨论页。只有满足以下条件的最近一次记录才可作为基线：

1. 来源是本流程实际完成的审查。使用可核验的会话或任务执行记录，或核对发布回执中的实例、项目、IID、评论 ID、作者用户 ID 和原文。评论被编辑、归属不明或只有正文标记时，不能仅凭该评论采信。显示名、普通 SHA、引用的锚点和其他人的局部评审都不能证明覆盖范围。
2. 同一实例、MR、源与目标项目、分支均匹配，两个完整提交可还原。能确认此前已审整个 MR，后续增量与目标集成检查连续覆盖到记录中的版本。定向复核、部分审查和中断记录不得推进基线。
3. 能还原审查结论、验证依据及全部未解除阻塞项（含更早轮次沿用的项）。审查完成可以仍有阻塞。记录冲突、证据不足时回到完整审查，不因缺少基线而忽略已知问题。讨论读取不全时披露缺口，不据此断言没有新反馈或允许合并。

在会话或巡检记录中保留上述事实。只读审查也可形成审查基线。对已授权且确需发布的评审，只有覆盖完整、结论可还原时才在末尾附以下定位信息。两处源 SHA 必须相同，目标为本轮核实的完整 SHA。旧格式也只作为查找线索，仍按上述条件核验。

```markdown
Reviewed-Commit: <full_head_sha>
<!-- review-checkpoint: sha=<full_head_sha> target=<target_branch>@<target_sha> -->
```

## 每次写入前核验

发布评论和执行合并前各自刷新一次，不沿用预检或另一次写入的结果。

- 重新读取 MR，确认仍为 `opened`，实例、项目、IID、源和目标项目及分支均未变。核对当前源 SHA，用共享抓取脚本重新核实目标 SHA，两端都须与本轮已审版本一致。
- 分页重读全部讨论。先复核新反馈和证据，更新结论及待发内容。若需重新审查，完成后再次执行写前核验。
- 已合并或关闭时结束。身份或版本变化时放弃旧稿和旧操作，重新判定范围及授权，不直接替换 SHA。核验失败或讨论不完整时停止写入并报告缺口。

## 评论写前核验与去重

仅在授权范围内，按[每次写入前核验](#每次写入前核验)刷新后，逐项对照该 MR 的实际讨论和发布回执。审查基线决定检查范围，已发布反馈决定评论差异。

- 按触发场景和影响识别同一问题。确认尚无等价反馈的有效阻塞项，首次获准反馈时按新增问题写明，即使上轮已只读审查且两端未变。已解决或证伪的项不补发。
- 已有等价反馈（包括他人刚发布的评论）时，仅补充有实质变化的复核进展、必要回应或新建议。没有差异则不发。去重不解除阻塞，也不证明已完成审查。
- 先前发布结果不明时，跨轮保留待核实状态。查明前不重复发送相关内容。写前刷新无法原子防止并行发布，回读异常时同样先查重。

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

仅当以下条件**全部同时满足**时才允许执行合并；任一项不满足或无法核实，均暂不合并并明确说明原因：

1. 本次请求或定时指令明确授权在无阻塞时执行合并。
2. 所有历史阻塞项均已核实为 `Resolved` 或经证据证伪为 `Disproved`，本轮没有任何新阻塞项（包括目标集成、反馈与验证中发现的问题）。
3. 已完成本轮所需的审查和验证。合并前独立执行[每次写入前核验](#每次写入前核验)，重新读取审批和流水线。确认没有尚未复核的新反馈，按刷新后的结论重判全部门禁。
4. 刷新后的平台状态全部满足：
   - `state == "opened"` 且 `draft == false`；
   - `source_project_id == target_project_id`（同仓库；跨仓库 fork 默认不自动合并并说明限制）；
   - 当前 `sha` 与刚审完的 `reviewed_sha` 完全一致（若期间作者推了新提交，立即中止合并）；
   - `has_conflicts == false` 且 `detailed_merge_status == "mergeable"`。若 GitLab 或[隔离集成检查](review-and-report.md#增量审查与旧阻塞项闭环)任一方报告当前源与目标提交存在冲突，禁止调用合并接口。说明冲突依据，待确认冲突已消除后重新核验全部门禁；
   - `blocking_discussions_resolved == true`；
   - 已配置 CI 时，要求 `head_pipeline` 存在、`head_pipeline.sha == reviewed_sha` 且 `head_pipeline.status == "success"`。仅在已独立核实项目未配置 CI 时可将此项标为不适用，披露“无流水线门禁”。缺少流水线或配置不可读不能证明未配置；
   - 若仓库配置了审批规则，确认审批已满足（审批要求或满足情况未知时不合并）。

**流水线支持范围**：CI 门禁仅支持直接验证已审源提交的流水线。[Merged Results Pipeline（合并结果流水线）](https://docs.gitlab.com/ci/pipelines/merged_results_pipelines/)验证临时合并提交，暂不支持以其成功结果放行。向用户说明该限制并暂不合并。仅在授权涵盖门禁状态反馈时才就此发帖。

[GitLab 合并接口](https://docs.gitlab.com/api/merge_requests/#merge-a-merge-request)的 `sha` 仅约束源提交。写前抓取不能原子锁定目标，若授权要求目标 SHA 在合并瞬间也必须固定，无法保证时不写入。满足全部条件后，使用已审源提交执行直接合并（不开启 `merge_when_pipeline_succeeds` / `auto_merge`，不加入 Merge Train，也不擅自覆盖 MR 原有的源分支删除配置）：

```bash
glab api --hostname "$host" --method PUT \
  "projects/$project_id/merge_requests/$iid/merge" \
  -f "sha=$reviewed_sha"
```

合并调用返回后（或超时结果不明时），重新 `GET` MR 元数据核实 `state == "merged"` 与实际 `merge_commit_sha`（或 `squash_commit_sha`），核对实际交付的源和目标，发现漂移或无法确认时披露差异与证据缺口，绝不盲目重试。本技能合并成功后即收口，不顺带删除远端源分支或修改本地分支（如需收尾请由用户另行发起或交由 `pr-mr-workflow` 处理）。
