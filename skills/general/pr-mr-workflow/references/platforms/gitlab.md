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
- 检查 `state`、草稿、冲突、`detailed_merge_status`、阻塞讨论和项目要求。状态正在计算时重新查询。核对相关 MR pipeline 和必需 jobs，区分源提交流水线、合并结果流水线及 Merge Train 流水线。合成提交 SHA 可能与源分支不同，需证明它对应本次变更。
- 有审批要求时检查当前适用的审批规则及满足情况。可用时查询 `GET /projects/:id/merge_requests/:iid/approval_state`。不能从 `approved_by` 非空推断达标。若实例不提供相应接口，使用等效平台证据，未查明的条件标为未知。
- 查明已有自动合并和 Merge Train 状态，以及项目和 MR 的源分支删除配置。接口不支持、无权限和不存在是不同结果。

## 已授权的发布或修改

保存描述时，独立成行的 [Quick actions](https://docs.gitlab.com/user/project/quick_actions/) 可能由服务端执行。创建、更新或转发模板前，检查最终正文中去除行首空白后以 `/` 开头的行，特别是 `/merge`、`/approve`、`/assign`。即使用户只要求原样复制，也不能据此触发额外操作。改用不会被解释成命令的普通文字；若无法保持用户要求的原意或格式，先返回安全草稿并说明冲突。合并和审批不能借道正文执行。

源分支已推送且核实 SHA 后创建。以下示例创建可审阅 MR，远端草稿加 `--draft`。若当前版本不支持所需开关，改用等效 API 或先报告限制。

```bash
glab mr create --repo "$project_url" --source-branch "$source_branch" \
  --target-branch "$target_branch" --title "$title" --description-file "$body_file" \
  --push=false --remove-source-branch=false
```

不要让 `--fill` 隐式推送或用提交记录代替差异分析。更新用 `glab mr update` 指定项目与 IID，仅传授权字段。改成可审阅状态使用 `--ready`，转草稿使用 `--draft`。读回 `web_url`、项目、分支、SHA 和草稿状态。

## 已授权的合并

流水线运行时 `glab mr merge` 可能默认启用自动合并。只允许立即合并且所有条件已满足时，显式关闭自动合并并绑定原批准 SHA。

```bash
glab mr merge "$iid" --repo "$project_url" --sha "$approved_sha" --auto-merge=false
```

- 保留源分支。需要显式控制时可用 `PUT /projects/:id/merge_requests/:iid/merge`，传 `sha`、`should_remove_source_branch=false` 和相应的 `auto_merge`。按项目能力选择 squash 或保留提交。合并方法由项目限制，不为本次操作更改项目设置。
- 仅获准自动合并时设 `auto_merge=true`。核实当前版本语义，不默认使用已弃用参数。仅获准入队时用支持的 `POST /projects/:id/merge_trains/merge_requests/:iid`，传原批准 `sha` 和 `auto_merge=false`。先核实项目是否强制使用列车，不能通过普通合并接口绕过。
- SHA 冲突（如 HTTP 409）时停止旧操作，不刷新批准值重试。通过 MR 的 `state`、`merged_at`、合并或 squash 提交及目标分支核实结果。等待、自动合并已开启或已加入列车都不等于合并完成。

官方说明见 [创建](https://docs.gitlab.com/cli/mr/create/)、[合并](https://docs.gitlab.com/cli/mr/merge/)、[MR API](https://docs.gitlab.com/api/merge_requests/)、[审批](https://docs.gitlab.com/api/merge_request_approvals/) 和 [Merge Trains](https://docs.gitlab.com/api/merge_trains/)。
