# GitHub Pull Request

以下示例中的 `repo` 为已核实的 `HOST/OWNER/REPO`，`number` 为相应 PR 编号。
先确认所用连接器或 `gh` 支持需要的字段和保护条件。按请求选择单项操作，不顺序执行所有示例。

## 只读定位与检查

```bash
gh pr view "$number" --repo "$repo" \
  --json number,url,state,isDraft,isCrossRepository,headRepository,headRefName,headRefOid,baseRefName,baseRefOid,reviewDecision,mergeable,mergeStateStatus,statusCheckRollup,autoMergeRequest,mergedAt,mergeCommit
```

- 查重从 `gh pr list --repo "$repo" --state open --head "$source_branch"` 开始。默认列表有数量上限，需补齐分页，例如通过 `gh api --hostname "$host" --method GET --paginate` 查询目标仓库的开放 PR。按源仓库身份、源分支和 base 复核。不能仅凭分支同名判断来自同一仓库。
- 检查当前 head 上的必需 checks、review decision、分支保护和未解决讨论。区分未知、待处理和失败。核实自动合并及 Merge Queue 状态，必要时通过 GraphQL 查询 `mergeQueueEntry`。只有列表、缺少字段或无法读取队列时，不能推断未入队。

## 已授权的发布或修改

显式指定已经推送并核实的 head，避免隐式推送或 fork。以下创建示例使用草稿，获准且符合宿主要求时可去掉 `--draft`。正文来自已审查的本地文件。

```bash
gh pr create --repo "$repo" --base "$target_branch" --head "$source_branch" \
  --title "$title" --body-file "$body_file" --draft
```

- 起草文案时不要调用创建命令，`gh pr create --dry-run` 仍可能推送。更新已有 PR 使用 `gh pr edit` 加编号、仓库及仅有的获准字段。转换草稿状态须单独核对请求。
- 读回 PR 的 URL、源和目标、`headRefOid` 及草稿状态。核对仓库是否自动删除已合并分支，不能通过修改仓库设置解决冲突。

## 已授权的合并

仅授权立即合并时，用[同步合并接口](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request)限定操作。确认允许直接合并、没有强制队列且已核验 head 后，传入原批准 SHA。下例的 `owner`、`repository` 和 `host` 来自同一已核验项目，`merge_method` 为平台允许且符合授权的 `merge`、`squash` 或 `rebase`。

```bash
gh api --hostname "$host" --method PUT "repos/$owner/$repository/pulls/$number/merge" \
  -f sha="$approved_sha" -f merge_method="$merge_method"
```

- 对要求合并队列的分支，`gh pr merge` 在检查完成时可能直接入队，检查未完成时可能开启自动合并。只授权立即合并时不要调用。只授权入队时，使用支持的 GraphQL `enqueuePullRequest`，提供已核对的 `pullRequestId` 节点 ID 和 `expectedHeadOid`。身份、SHA 或队列保护无法保证时停下。
- 禁止在 405、409 或门禁变化时自动转为异步接口、排队或换新 SHA 重试。同步接口的 SHA 只保护源提交，不能锁定 base。目标分支改变时重新核实授权。
- 明确授权自动合并才考虑 `gh pr merge --auto --match-head-commit "$approved_sha"`，指定原项目和编号，确认平台不会在授权外直接合并或入队。禁止用 `--admin` 绕过要求，不要用会连带删除本地分支的 `--delete-branch`。通过 `state`、`mergedAt`、实际合并提交及目标引用核实结果。

确认合并后执行[远端源分支清理](../merging.md#合并后清理)。若 GitHub 已自动删除，核实后直接报告。不要仅按分支名调用删除接口。

官方说明见 [创建](https://cli.github.com/manual/gh_pr_create)、[合并](https://cli.github.com/manual/gh_pr_merge) 和 [GraphQL PR 操作](https://docs.github.com/en/graphql/reference/pulls)。
