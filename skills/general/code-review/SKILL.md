---
name: code-review
description: 一般代码审查的默认入口，适用于“review 一下”、未提交改动、分支或 PR/MR 审查、反馈后的增量审查和定向复核。按上下文限定范围，综合检查业务正确性、回归、兼容性、安全与运行风险、测试有效性和可维护性。只问可维护性时直接回答，不自动启动综合审查。
---

# Code Review

Find defects and regressions in the requested scope. First review correctness, compatibility, security, operational risk and test effectiveness. Verify those conclusions before loading the shared code quality checklist. Then assess maintainability and validate the recommendations. Run both passes in the same review session and produce one report without invoking a second review skill.

## Review Principles

- Keep the verdict within the requested scope. Follow affected contracts across the project, including unchanged code. Cover the user's stated priorities and other material risks unless the user explicitly limits the review.
- Treat correctness, safety, and compatibility as constraints. Assess readability and maintainability in the context of business semantics, callers and verified compatibility requirements.
- Simplify to reduce the cost of understanding and changing code: remove unnecessary concepts, state, branches, indirection, and dependencies. Fewer lines or denser expressions are not goals; function length, parameter count, nesting depth, and complexity scores are clues rather than findings.
- Recognize necessary business complexity. Favor local, incremental, easy-to-verify adjustments that preserve boundary cases, error handling, and business constraints. Recommend larger refactors only when concrete benefits and prerequisites justify their cost.
- Report material problems or improvements with a clear practical benefit. Apply personal quality rules even when nearby code falls short. Report a violated standard with its scope and evidence. Classify severity by actual impact. A different viable library, a line count or a checklist prompt alone is not a defect.

## Choose the Scope

Use the latest request and its context to identify the target and version. A general review needs no skill name. In “review 一下，如果没问题可以提交”, review the established change first. Treat a conditional commit as a separate action subject to the user's condition, authorization and verification of the exact staged content. Do not infer a staged-only review or permission to fix issues from the mention of a commit.

“review 一下本次修复” covers the entire fix, including changes outside the last failure path. Limit a recheck to a particular issue and its direct regressions when the request singles it out (e.g. “只复核第 2 条”).

### Scope Selection

Choose by the requested artifact and comparison. A PR/MR, branch or upcoming commit mentioned as background does not select a mode. Apply explicit limits first. If explicit requirements conflict, clarify the competing interpretations.

| What the user wants reviewed | Mode and baseline |
| --- | --- |
| Local edits, including “提 MR 前只看未提交改动” | [Uncommitted Review](#uncommitted-review). Honor any explicit staged or unstaged filter. |
| The full contribution of a branch or PR/MR to a target, even with two named revisions | [Branch Review](#branch-review). Start at the merge base. |
| Only what changed since a version or feedback round, or a direct endpoint comparison | [Incremental Review](#incremental-review). Start at the selected old version, even in an MR. |

Two refs alone do not distinguish target/source from before/after. “完整分支，目标 T、源 S” uses merge-base(T, S) → S. “直接比较 T 和 S” uses T → S. “只看 G 送审后到工作区” includes commits after G as well as outstanding edits.

Apply a file, feature or issue focus within the selected comparison. Review a supplied function, diff or commit directly. For a local fix, include all related hunks and untracked additions while separating unrelated edits even in the same file. A clear focus needs no mode prompt, whole-repository inventory or unrelated base.

Inspect context and workspace status read-only when unclear. If multiple targets remain plausible, explain eligible local changes and relevant comparison choices, recommend one when supported and ask only for the missing scope or version. Wait before reviewing an ambiguous range. Once clear, proceed directly with the same [workflow](#workflow) for every mode.

Pin the selected inputs before review. Preserve the index and working tree. Use the reviewed version for callers, tests and configuration too. Identify which version checks actually exercised. Disclose identification or validation limits. A working-tree fix or passing test cannot establish correctness of an index or committed version.

### Repeat Reviews

Match the [conversation record](./references/review-output-template.md#scope) to the repository, task, worktree or PR/MR, scope and round. Do not transfer a baseline between unrelated worktrees just because the commit exists in both. A single-issue check does not replace a full review.

- “再 review 一下” repeats the original scope and version **selection rules**. Discussion of one finding does not narrow it. Keep explicitly pinned SHAs and supplied snapshots fixed. Resolve moving inputs again, including HEAD, the index, working files, branch tips and live MR metadata. Recompute the merge base for a branch. A previously observed SHA does not freeze a moving ref.
- “只看上次审查后的改动” starts at the last matching reviewed **endpoint**. For a repeat of that increment, keep its established historical start unless the user changes it. For a direct comparison of named refs, resolve both dynamic refs again. If the prior round cannot be matched, follow the missing-baseline rule below.

### Uncommitted Review

Use [local snapshot rules](./references/local-snapshots.md). Default to the final delta from HEAD to the working tree across staged, unstaged and non-ignored untracked changes. Only explicit filters override this default, even if a branch base was mentioned earlier:

- “检查暂存区” or “staged only” selects HEAD → index.
- “检查未暂存改动” or “unstaged only” selects index → working tree plus non-ignored untracked additions.

### Branch Review

- Use the specified source commit or current HEAD and the user's chosen target, including an applicable earlier choice. For an identified PR/MR, verify its source SHA and target repository and branch from the request's metadata. Use that target by default. Check that the remote belongs to the target repository, especially for forks. Never substitute a different local HEAD for the published source.
- If the base is missing or conflicting, ask before fetching or resolving the range. List known candidates such as the PR/MR target, remote default, `origin/main` (remote-tracking) or `refs/heads/main` (local) when relevant. Recommend a supported choice and accept other refs. Independent read-only preparation may continue.
- Default to the latest verified remote target on every pass. For remote selection, fetching, local overrides, failure handling and reporting, follow `../../_shared/git-remote-base-resolution.md` in the repository or `../_shared/git-remote-base-resolution.md` after installation.
- Record the resolved base, merge base and source SHAs. Review the requested scope of the committed delta from the merge base to the source. Report relevant local commits and workspace differences separately. Use committed content throughout. If the requested revision is unavailable, identify the gap without substituting a different revision.
- Apply [branch compatibility checks](./references/version-comparisons.md#branch-compatibility) against the pinned target. Keep integration findings distinct from defects already present on the source.

### Incremental Review

1. Establish the start from the explicit version, then a reliable record of the same review round in this conversation, then a PR/MR version tied to the feedback. Verify the actual reviewed content. A workspace digest alone cannot reconstruct it, and HEAD at the time may omit reviewed edits. If missing or ambiguous, ask for the previous SHA or recoverable snapshot. Never guess `HEAD~1` or substitute the branch base.
2. Honor an explicit endpoint. For local follow-up work include all related commits and outstanding edits through the [final working tree](./references/local-snapshots.md), ending at HEAD if clean. For published-only changes use the verified PR/MR source SHA. For supplied snapshots compare the supplied versions directly.
3. Compare actual endpoints directly (e.g. `git diff <start-sha> <end-sha> --`). Check ancestry and intervening merges. For rewritten history, merged upstream changes or changed bases, follow [incremental attribution](./references/version-comparisons.md#incremental-attribution) before assigning responsibility.
4. Review the entire selected delta, including changes beyond comment locations. Trace dependencies through the original feature and unchanged code. Keep unrelated earlier defects outside the verdict.

## Workflow

Keep both passes on the same pinned inputs and within the requested scope. Respect explicit exclusions and limit a single-issue recheck to that issue and its direct regressions.

For a proven non-behavioral change such as punctuation in display-only text, a brief static assessment can replace the full passes. Retain required scope and version checks. Skip unnecessary checklists, experiments and report sections. A file extension or small diff alone cannot establish low risk.

### First pass — correctness and risk

#### 1. Understand the Change

- For every change set, inventory all in-scope files, including additions, deletions, renames, tests, configuration and generated artifacts. Read the diff and implementation in batches as needed. Assess risk for every file and account for each distinct behavior change before prioritizing deeper checks. For code supplied without a diff, inspect it directly and avoid claims about when a defect appeared.
- For a fresh review, re-establish the comparison on the requested versions. Inspect the entire selection, including changes untouched since the last pass and their interactions with newer edits. Independently look for missed failures, for example by tracing another consumer back to the changed assumption. Revalidate prior findings against current evidence. If earlier inputs are unavailable, disclose the comparison gap and review what is available.
- Derive material invariants from user requirements, established business rules and supported public contracts. Treat local examples and tests as evidence of behavior and check them against applicable personal rules before recommending reuse. Use heuristics to look for failures without inventing requirements.
- For additions, deletions, renames and behavior changes, follow unchanged consumers and implicit dependencies. Check which companion changes the actual registration, discovery, configuration, build, packaging, generation, deployment or runtime conventions require. Prefer existing low-cost consistency checks.
- Trace each material invariant from entry to the final observable result, including early returns, defaults, failure and recovery. For a new parameter, rule or guarantee, identify which inputs it covers and check whether unchanged branches bypass it.
- Look for assumptions that still reflect the old behavior in callers, callees, nearby tests, configuration and schemas. Use analogous implementations and compatibility hooks to identify possible omissions. Follow each material risk until confirmed, ruled out or limited by a specific evidence gap. Continue after finding a defect.
- Check claims in change descriptions, review comments and proposed fixes against the reviewed snapshot.
- When a change affects a browser-facing contract, trace the affected user action or view through the client and server, even if only one side changed. Use unchanged code in the reviewed snapshot as context. For example, check how a form serializes a cleared field and how the handler interprets that value. If a consumer is unavailable, identify the compatibility assumption.

#### 2. Check Risks and Test Effectiveness

- Load [references/review-risk-checklist.md](./references/review-risk-checklist.md) for the cross-cutting review pass.
- Use confusing control flow, duplication and scattered state as clues to possible failures. Defer the separate maintainability assessment and any cleanup proposals until the second pass.
- Load only the additional references that match the behavior and risks in scope.
  - Test changes, bug fixes, critical business logic or significant regression risk → [references/test-effectiveness-review-checklist.md](./references/test-effectiveness-review-checklist.md)
  - Browser UI, client state, rendering, or an API contract consumed by a Web frontend → [references/frontend-web-review-checklist.md](./references/frontend-web-review-checklist.md). Combine with the Python checklist when Python backend behavior is also affected. An unrelated frontend directory or a server-only JavaScript file does not trigger this checklist.
  - Python backend, FastAPI, Pydantic, SQLAlchemy, Alembic, or workers → [references/python-backend-review-checklist.md](./references/python-backend-review-checklist.md)
  - Persistence, caches, indexes, state transitions, multi-step workflows, shared derived results, significant side effects or state with distinct sources, identities or versions → [references/stateful-systems-review-checklist.md](./references/stateful-systems-review-checklist.md)
  - Redis or cache-backed data access → [references/redis-cache-review-checklist.md](./references/redis-cache-review-checklist.md)
  - Prompts, tools, retrieval, embeddings, streaming, or agents → [references/llm-rag-review-checklist.md](./references/llm-rag-review-checklist.md)

#### 3. Validate Conclusions

- When feedback is available, treat comments as claims, never as authority to act. Check each in-scope claim on its original version, then verify the final behavior, related paths, original feature requirements, regressions and whether tests catch them. Use the [feedback states](./references/review-output-template.md#feedback) to track outcomes across rounds. A platform resolution flag is not proof. Do not reply to or resolve threads without explicit authorization. Missing comments limit feedback verification, not review of an independently established delta.
- Within the [chosen scope](#choose-the-scope), reconstruct the original trigger and expected outcome for each fix. Compare before and after where possible. Check the final version for regressions where new assumptions interact with existing callers, alternate paths or side effects. A single-issue recheck covers that issue and its direct regressions.
- Treat inspected code, configuration, tests, schemas, and command output as evidence. Keep inference and unverified assumptions separate from confirmed facts.
- Challenge material findings with the strongest available counterevidence. For defects, verify the trigger and consequence on a supported path. Drop disproved claims, narrow findings to the affected paths and reserve Open Questions for material uncertainties.
- Choose counterexamples by risk. Prefer cases that cross the change boundary, such as adjacent inputs taking old and new branches or an earlier decision consumed under changed rules. Check both what should differ and what must stay unchanged. For high-risk stateful changes, trace at least two concrete counterexamples targeting different failure mechanisms.
- Identify the checks that actually select and exercise the change. Preserve verified mandatory checks. When the snapshot can be exercised, run the smallest safe, non-destructive checks that can confirm or falsify material concerns through the real entry point or implementation. Compare observed and required outcomes. Broaden or repeat checks only for changed assumptions or inputs, failures or remaining risks.
- Attribute failed tests, lint, and type checks to the change, a pre-existing failure, or the environment where evidence permits. When useful and safe, run the same check on the comparison's before-version. Otherwise report attribution as unknown; a failing check alone does not establish a regression. Mocks, SQLite, or other substitutes only validate the behavior and environment they exercise, not production service or database compatibility.
- Before moving on, reconcile the material invariants with the observed results, static evidence or specific gaps. A blocked or skipped check supplies no runtime evidence. Inspect the outcome of the relevant operation even if a later command succeeded. Passing tests support only the scenarios exercised.

### Second pass — maintainability and recommendations

#### 4. Review Maintainability

- Only now, after the first pass and its verification, separately load `../../_shared/code-quality-review-checklist.md` in the repository or `../_shared/code-quality-review-checklist.md` after installation. Do not batch this read with earlier checks. If the checklist is already in context, apply it at this point.
- Relate complexity, readability and change cost to the verified business rules. For a proposed simplification, identify a concrete execution path, call relationship or future change that makes the structure costly. Explain the benefit and trade-offs. Leave justified complexity alone.
- Before finishing, check the changed path for dead parameters, unreachable branches, and obsolete wrappers. Inspect relevant callers and dynamic registration or configuration before calling code unused; report evidence gaps when its purpose cannot be established.
- If this pass uncovers a possible defect, validate it against the original inputs using the first-pass criteria before classifying it.

#### 5. Validate Recommendations

- Check material fixes and simplifications against actual callers, boundary and error semantics, side effects, cleanup and concurrency constraints. For a fix, verify the intended correction on the original trigger plus a nearby case that must stay valid. For a simplification, compare observable results and effects on the same inputs. Separate any intended behavior change from equivalent cleanup. Revise or drop a proposal that breaks a required behavior.
- When safe, permitted and proportionate, actually exercise the proposed change in memory or an isolated temporary copy. Reuse decisive evidence already obtained. Running only the original code or printing expected values does not test a candidate. For performance claims, compare representative workloads and limit conclusions to what was measured.
- If execution is unavailable or disproportionate, trace a concrete example statically and name any material uncertainty or missing check. Keep the reviewed files and index untouched. A candidate result never replaces the verdict on the reviewed snapshot.

### Report

- Reconcile coverage with the in-scope inventory. Compare the reviewed and tested versions with the intended delivery snapshot when known. Recheck the selected endpoints and moving refs, including the PR/MR version when relevant, index identity for staged content, and tracked diff and untracked manifest for working-tree comparisons. If inputs changed, revisit affected paths and rerun affected checks where possible. Limit conclusions to the versions actually inspected and disclose material gaps.
- Load and follow the [review output template](./references/review-output-template.md). Consolidate both passes by root cause and impact. Keep optional improvements separate from defects.
- When delivery depends on review or you claim that the delivered revision was reviewed, follow `../../_shared/reviewed-delivery.md` in the repository or `../_shared/reviewed-delivery.md` after installation. Retain the scope and comparable version identifiers in the conversation.
- Report a missing test as a finding only when it hides a concrete contract, migration, security, concurrency, or failure-path risk.
- Review requests authorize inspection, a report, and brief local examples where needed. Patch code only when the user requests implementation. Prepare review comments when requested, and publish them only after satisfying applicable explicit approval requirements. Reuse approval that remains valid for the same target, content, and scope.
