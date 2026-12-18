# GitLab Merge Request

支持 GitLab.com 和已核实的自建实例。示例中的 `project_url` 是含完整群组路径的项目 URL，`host` 包含必要端口，`project_id` 使用该实例的数字项目 ID 或完整 URL 编码的项目路径，`iid` 是项目内的 MR 编号（如 `!342` 对应 `342`），不能使用全局 MR ID 代替。

按当前 `glab` 版本、实例版本和权限核实能力，执行写入前须满足入口与流程中的授权条件。无法连接实例时不得用公共 GitLab 代替自建实例试跑。

## 只读定位与检查

```bash
glab mr view "$iid" --repo "$project_url" --output json
glab api --hostname "$host" --method GET --paginate \
  "projects/$project_id/merge_requests?state=opened&per_page=100"
```

- 查询时显式指定主机和 GET，按 `source_project_id`、`source_branch` 精确筛选并核对 `target_project_id`、`target_branch` 与 `sha`。
- 仅在用户要求查状态或可合并性时检查 `state`、草稿、冲突、`detailed_merge_status`、阻塞讨论、对应当前提交的 MR pipeline 及审批状态（可用时查 `GET /projects/:id/merge_requests/:iid/approval_state`，无权限或不支持时标为未知）。
- 复用已有源分支前，查明已有自动合并、Merge Train 及源分支删除配置。

## 创建或复用 MR

已有唯一匹配的开放 MR 时直接复用，不重复创建或改写已有 MR。若存在自动合并或列车安排，不推送新提交触发，也不擅自取消。

保存描述前，检查最终正文中去除行首空白后以 `/` 开头的独立行（[Quick actions](https://docs.gitlab.com/user/project/quick_actions/)，如 `/merge`、`/approve`、`/assign`），不得借正文触发额外操作；改为普通文字或先返回安全草稿说明冲突。

源分支已推送且核实 SHA 后创建（远端草稿加 `--draft`）：

```bash
glab mr create --repo "$project_url" --source-branch "$source_branch" \
  --target-branch "$target_branch" --title "$title" --description-file "$body_file" \
  --push=false --remove-source-branch=false
```

不要用 `--fill` 隐式推送或用提交记录代替差异分析；响应不明确时先查重再决定是否重试。

## 核验后结束

按项目和 IID 读回 `web_url`、源与目标项目和分支、完整 `sha`、草稿及开放状态，核对实际差异并报告结果。

发布流程到此结束，保留源分支。不等待 CI 或审批，不合并、开启自动合并或加入 Merge Train。仅要求合并已有 MR 或入队时，返回只读状态和未执行说明，不新建 MR。

## 已合并 MR 收尾

仅当用户明确要求为已在平台合并的同仓库 MR 收尾时执行，不由此触发合并操作。

1. 用 `glab mr view "$iid" --repo "$project_url" --output json` 核实 `state` 为 `merged`、`merged_at` 非空且 `source_project_id` 等于 `target_project_id`（未提供编号时可先按 `state=merged&source_branch=...` 查询确认唯一 MR）；读取 `source_branch`、`target_branch`、`sha`（或 `diff_refs.head_sha`）和 `merge_commit_sha`（或 `squash_commit_sha`）。再查项目默认分支，分页查询开放 MR（`state=opened`）确认没有其他开放 MR 仍以该源分支为源或目标。
2. 满足条件且获授权后，按[合并后清理与本地同步](../merging.md#合并后清理)删除远端源分支并安全快进本地目标分支。若 GitLab 已在合并时自动删除源分支，回读核实后直接报告已清理，不重复删除。

官方说明见 [创建](https://docs.gitlab.com/cli/mr/create/)、[MR API](https://docs.gitlab.com/api/merge_requests/) 和 [审批](https://docs.gitlab.com/api/merge_request_approvals/)。
