# GitHub Pull Request

以下示例中的 `repo` 为已核实的 `HOST/OWNER/REPO`，`number` 为相应 PR 编号。
先确认所用连接器或 `gh` 支持所需字段和保护条件，按请求只执行对应步骤。

## 只读定位与检查

```bash
gh pr view "$number" --repo "$repo" \
  --json number,url,state,isDraft,isCrossRepository,headRepository,headRefName,headRefOid,baseRefName,baseRefOid,reviewDecision,mergeable,mergeStateStatus,statusCheckRollup,autoMergeRequest,mergedAt,mergeCommit
```

- 查重从 `gh pr list --repo "$repo" --state open --head "$source_branch"` 开始，并通过 `gh api --hostname "$host" --method GET --paginate` 补齐分页，按源仓库身份、源分支和 base 复核，不凭分支同名判断同仓库。
- 检查当前 head 上的必需 checks、review decision、分支保护、未解决讨论以及自动合并 / Merge Queue 状态（必要时查 GraphQL `mergeQueueEntry`）。区分未知、待处理和失败。

## 已授权的发布

显式指定已推送并核实的 head，避免隐式推送或 fork。正文来自已审查的本地文件；用户要求草稿或宿主强制草稿时加 `--draft`，否则去掉。

```bash
gh pr create --repo "$repo" --base "$target_branch" --head "$source_branch" \
  --title "$title" --body-file "$body_file" --draft
```

- 起草文案时不要调用创建命令（`gh pr create --dry-run` 仍可能推送）。
- 读回 PR 的 URL、源和目标、`headRefOid` 及草稿状态，并核对仓库是否开启自动删除已合并分支。

## 已授权的合并

仅支持直接同步合并。确认允许直接合并、没有强制队列且已核验 head 后，使用[同步合并接口](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request)并绑定原批准 `sha`（`merge_method` 为平台允许且符合授权的 `merge`、`squash` 或 `rebase`）：

```bash
gh api --hostname "$host" --method PUT "repos/$owner/$repository/pulls/$number/merge" \
  -f sha="$approved_sha" -f merge_method="$merge_method"
```

- 不调用可能隐式入队或开启自动合并的 `gh pr merge` 流程，不开启 `--auto`，不使用 `--admin` 绕过门禁，也不使用会连带删本地分支的 `--delete-branch`。
- 遇 405、409、强制合并队列或门禁变化时直接停止并报告阻塞，不切换为异步接口、排队或换新 SHA 重试。目标分支推进时重新核实差异与授权。
- 通过 `state`、`mergedAt`、实际合并提交及目标引用核实结果。

确认合并后（或用户明确要求为已在平台合并的同仓库 PR 收尾时），按[合并后清理与本地同步](../merging.md#合并后清理)执行远端源分支清理与本地目标分支快进。若 GitHub 已自动删除，核实后直接报告，不按分支名直接调删除接口。

官方说明见 [创建](https://cli.github.com/manual/gh_pr_create) 与 [合并接口](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request)。
