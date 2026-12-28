# Review Output Template

When the review confirms an issue, make the highest-impact finding the first sentence and state its consequence. The first finding can serve as the opening. When no issue is confirmed, open with that result for the inspected scope and identify any gap that materially limits the conclusion (see [No Findings](#no-findings)).

Report issues to address and optional improvements separately. Preserve evidence, scope, verification results and material caveats. Omit checklist recitals, repeated summaries, generic praise and empty sections.

## Findings

Order findings by severity, then impact. Use one item per root cause. For a delta, explain what the change introduced, worsened or now relies on. For [incomplete coverage of a contract](./review-risk-checklist.md#exclusions), show which obligation changed, why it applies to the unchanged path and how that path violates it. Show the dependency or increased impact for an existing defect. Exclude unrelated historical issues and avoid attributing origin without comparison evidence.

A finding must connect the reviewed code or change to a reachable trigger or concrete maintenance scenario, an incorrect outcome or material risk, and inspected evidence. For maintainability issues, explain how the structure increases the chance of missed updates, inconsistency, or future defects. A size metric or style preference is insufficient. Static reasoning can establish a finding without an executed reproduction. If the core trigger or causal link is only hypothetical, use Open Questions instead. Cite the smallest relevant code location in the reviewed version.

```text
1. [high] Concise defect title
   - Location: file path and line or specific symbol in the reviewed snapshot
   - Problem and impact: specific structure or behavior and its user, operational, or maintenance consequence
   - Evidence: inspected source in the reviewed snapshot and the causal path or concrete maintenance scenario it supports. When a runtime check supports the finding, give the decisive command, expected and observed results, and the snapshot it actually exercised.
   - Recommendation: smallest viable adjustment or follow-up; add a short local example only when it clarifies the change
   - Trade-offs and verification: expected benefit and cost, behavior to preserve, key scenarios to check, and material evidence gaps; distinguish suggested checks from observed results
```

Assess severity using impact, affected scope, triggering conditions, and recoverability. These examples are guides, not keyword-based assignments; a race is not automatically high, nor every outage critical.

| Level | Meaning |
| --- | --- |
| `critical` | Security breach, auth bypass, data loss or corruption, irreversible migration failure, or outage |
| `high` | User-visible bug, contract break, race, unsafe rollback, or major failure-path gap |
| `medium` | Missing validation, error-handling gap, performance regression, observability gap, or test gap hiding concrete risk |
| `low` | Changed-path maintainability issue that materially increases future defect risk |

## Unmet Standards

When a change violates an applicable engineering standard without a proven
runtime defect, cite the rule, changed location, evidence and smallest
compatible correction. Keep this separate from defect severity. Do not
repeat an issue already covered by a finding. Preferences and heuristics
alone do not belong here.

## Optional Improvements

Use this section for evidence-backed reductions in complexity or maintenance effort that do not establish a defect requiring correction. Order them by practical benefit and use the same location, problem, evidence, recommendation, and trade-off fields as findings. Label them optional rather than assigning defect severity. Explain the actual benefit and cost; personal style preferences and speculative reuse do not qualify. Do not repeat a finding here or move an unverified defect into this section.

Examples should illustrate only the relevant local adjustment. Do not rewrite entire functions or modules as a substitute for explaining the issue, and do not apply suggested edits during a review-only task.

## Scope

Use this part of the report as the review record in the conversation. Keep it brief, with no separate file, database or duplicate summary. Identify the repository and branch or PR/MR, distinguishing worktrees when relevant. State the mode, focus or filter, comparison endpoints and how they were selected (fixed versions or moving inputs), including local changes covered or excluded. Use recoverable commit IDs where available. Keep findings identifiable by root cause or thread and link checks and gaps to the actual version.

For a focused review, identify just the target and version or supplied material needed to distinguish it. A successful check of one issue gives no assurance about the rest of the change.

For uncommitted review without a filter, state HEAD SHA (or empty tree) → final working tree, including staged, unstaged and non-ignored untracked changes. For any working-tree endpoint give its snapshot identifier, unresolved paths and material differences from the index. Include the separate index identifier for index-dependent conclusions, or its identification limit. A digest identifies content but cannot reconstruct it.

For incremental review, give the start and end identifiers, how the baseline was established, commits and local changes covered or excluded, and any uncertainty from rewritten history or missing feedback. Distinguish the current HEAD from the actual endpoint.

For branch review, report the verified base per the shared remote-base rules, its source and SHA, actual merge-base SHA and reviewed source SHA. Identify any mismatch with local HEAD. For material interactions, name both sides and the combined outcome. Label simulated results and unresolved conflicts.

For staged-only review, state `HEAD` → index, with the inspected `HEAD` SHA (or empty tree for an unborn branch) and index snapshot identifier, or the limitation preventing identification. Make clear that unstaged and untracked changes are excluded. No user-provided base or fetch details are required.

For unstaged-only review, state index → working tree plus non-ignored untracked additions, excluding staged-only changes.

Disclose material uninspected portions and any snapshot changes that limit the report. Do not imply the current revision was reviewed when conclusions apply only to an earlier snapshot.

## Feedback

On follow-up, associate in-scope comments with their round, original version and prior finding. Group duplicate claims by root cause while retaining thread IDs when available. Split independent claims and give the evidence for each outcome. A short sentence is enough for one item.

| State | Evidence |
| --- | --- |
| Resolved | The original issue was real and the selected final version satisfies the affected contract. |
| Partially resolved | Some confirmed paths are fixed and others demonstrably still fail. Name both. |
| Unresolved | The defect still reproduces or has returned. Distinguish recurrence from a never-fixed issue. |
| Disproved | Evidence on the original version contradicts the claim. |
| Unverified | Evidence is insufficient. Name the missing version, path or check. Unknown paths alone do not prove partial failure. |

Report remaining defects once under Findings and refer back to them. Separate new regressions from previously missed issues. A vanished hunk, a closed thread or a fix in another snapshot cannot establish resolution.

When rechecking a fix with relevant tests, briefly explain which assertion would catch the original failure and whether it also detects any direct regression. If no assertion covers the trigger, identify that gap. Distinguish a predicted test outcome from an observed run.

## Verification

Briefly state what ran, which version it exercised (committed, staged or working tree) and the observed results. Flag differences from the reviewed or intended delivery version. Distinguish execution from static reasoning and material gaps. A denied command, failed setup or skipped test cannot establish the claimed behavior. If nothing ran, say so.

For consequential recommendations, distinguish the evidence for the original finding from any candidate experiment. State what changed in the experiment, which outcomes were checked and what remains unverified. If a proposal was only reasoned through, say so. Refer back to evidence already cited rather than repeating it. A successful simulation does not mean the fix was applied.

## Open Questions

For a material uncertainty, name the missing fact, how it would change the verdict and the smallest check that could settle it. Omit hypotheses already ruled out.

## No Findings

If there are no confirmed issues to address, say so explicitly; report optional improvements only when their benefit is supported by evidence. Say the code is sufficiently clear and recommend retaining it only when inspected evidence supports that judgment, no material coverage gap or unresolved question affects it, and no change offers enough benefit to justify its cost. Limit that conclusion to the inspected scope.

When a coverage gap or unresolved question materially affects the conclusion, state that no issue has been confirmed in the inspected content, identify the missing evidence, and recommend the smallest check needed to resolve it. Do not turn the absence of confirmed findings into a positive assessment of the affected scope. Preserve material verification gaps or residual risks. For stateful changes, name the relevant data volumes, atomicity guarantees and lifecycle transitions inspected.

## Priority

End with the most valuable next action, referring to the reported items without repeating their analysis. A recommendation to keep the current implementation must satisfy the prerequisites in [No Findings](#no-findings); when missing evidence materially affects the conclusion, prioritize the check needed to resolve it. Do not treat optional improvements as release blockers or infer approval to implement them.
