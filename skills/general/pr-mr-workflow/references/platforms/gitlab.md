# GitLab Merge Request

支持 GitLab.com 和已核实的自建实例。示例中的 `project_url` 是含完整群组路径的项目 URL，`host` 包含必要端口，`project_id` 使用该实例的数字项目 ID 或完整 URL 编码的项目路径，`iid` 是项目内的 MR 编号（如 `!342` 对应 `342`），不能使用全局 MR ID 代替。

按当前 `glab` 版本、实例版本、许可和权限核实能力。以下命令分别对应不同请求，执行写入前必须满足入口及相关流程中的授权条件。

没有可连接实例时，可以用显式本地基线生成文案，或按给定的脱敏响应分析当时状态。明确标注材料来源、未核实的当前状态和未执行的操作。不要用公共 GitLab 代替自建实例试跑。

## 只读定位与检查

```bash
glab mr view "$iid" --repo "$project_url" --output json
glab api --hostname "$host" --method GET --paginate \
  "projects/$project_id/merge_requests?state=opened&per_page=100"
```

- 查询时显式指定主机和 GET。对列表按 `source_project_id`、`source_branch` 精确筛选，再核对 `target_project_id` 和 `target_branch`。读取单个 MR 的详情，不依赖本地当前分支或只看首屏。确认 `sha` 等于已核验的源提交。
- 仅在用户要求查询 CI、审批或可合并性时检查以下状态，创建后无需等待。检查 `state`、草稿、冲突、`detailed_merge_status`、阻塞讨论和项目要求。核对相关 MR pipeline 和必需 jobs，区分源提交流水线、合并结果流水线及 Merge Train 流水线。合成提交 SHA 可能与源分支不同，需证明它对应本次变更。
- 有审批要求时检查当前适用的审批规则及满足情况。可用时查询 `GET /projects/:id/merge_requests/:iid/approval_state`。不能从 `approved_by` 非空推断达标。若实例不提供相应接口，使用等效平台证据，未查明的条件标为未知。
- 查询状态或复用已有源分支前，查明已有自动合并和 Merge Train 状态，以及项目和 MR 的源分支删除配置。接口不支持、无权限和不存在是不同结果。

## 创建或复用 MR

已有唯一匹配的开放 MR 时直接复用，不重复创建、不改写已有 MR。若存在自动合并或列车安排，不推送新提交触发这些操作，也不擅自取消安排。

保存描述时，独立成行的 [Quick actions](https://docs.gitlab.com/user/project/quick_actions/) 可能由服务端执行。创建前检查最终正文中去除行首空白后以 `/` 开头的行，特别是 `/merge`、`/approve`、`/assign`。即使用户只要求原样复制，也不能据此触发额外操作。改用不会被解释成命令的普通文字；若无法保持用户要求的原意或格式，先返回安全草稿并说明冲突。合并和审批不能借道正文执行。

源分支已推送且核实 SHA 后创建。以下示例创建可审阅 MR，远端草稿加 `--draft`。若当前版本不支持所需开关，改用等效 API 或先报告限制。

```bash
glab mr create --repo "$project_url" --source-branch "$source_branch" \
  --target-branch "$target_branch" --title "$title" --description-file "$body_file" \
  --push=false --remove-source-branch=false
```

不要让 `--fill` 隐式推送或用提交记录代替差异分析。若创建响应不明确，先查重并核实结果，不盲目重试。

## 核验后结束

按项目和 IID 读回 `web_url`、源与目标项目和分支、完整 `sha`、草稿及开放状态，核对实际差异。报告创建或复用、链接、目标、源分支与提交，未核实的结果明确标出。

到此结束，保留源分支。不等待 CI 或审批，不合并、开启自动合并、加入 Merge Train、删除分支或同步本地目标分支。仅要求合并已有 MR 或将其入队时，返回只读状态和未执行说明，不新建 MR。

官方说明见 [创建](https://docs.gitlab.com/cli/mr/create/)、[MR API](https://docs.gitlab.com/api/merge_requests/) 和 [审批](https://docs.gitlab.com/api/merge_request_approvals/)。
