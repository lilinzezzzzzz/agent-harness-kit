# Review Output Template

Open with the highest-impact finding and its consequence, or the scoped
[no-findings verdict](#no-findings). Give one concise report across both
passes. Omit empty sections, repeated summaries and checklist recitals.
When action remains, close with the highest priority, including any evidence
needed to settle the verdict.

Throughout the report, cite code locations as `path/to/file:line` (e.g.
`backend/app/services/user.py:42`). Prefer paths relative to the repository
root. Absolute paths are also valid. Use 1-based line numbers from the cited
revision. For deleted lines, identify the location as part of the old revision.

## Findings

Order by severity and impact. Group by root cause unless remedies differ.
For each issue give the smallest useful location, trigger, observed or
demonstrable consequence, supporting evidence and smallest viable correction.
For a delta, explain how the change introduced, worsened or depends on the
problem. For a maintenance defect, show how a specific future change could
break an invariant or miss a required update. Classify simplifications
that only ease understanding or reduce effort as optional. Include relevant
trade-offs, behavior to preserve and how to check it. Keep examples brief.

Judge severity by actual impact, reach, triggering conditions and recoverability.

| Level | Typical impact |
| --- | --- |
| critical | Security breach, authorization bypass, data loss or corruption, irreversible migration failure, outage |
| high | User-visible bug, contract break, consequential race, unsafe rollback or major failure-path gap |
| medium | Material validation, error handling, performance or test gap |
| low | Concrete maintenance issue that raises future defect risk |

## Unmet Standards

For an applicable standard violated without a demonstrated defect, cite the
rule, location, evidence and smallest compatible correction separately.
Exclude preferences and heuristics. Never report the same issue twice.

## Optional Improvements

Order by practical benefit without defect severity or release gates. Identify
the location, current cost, evidence, suggested change, trade-offs and checks.
Keep unresolved defect hypotheses under Open Questions.

## Scope

Keep a brief record in the conversation for repeat reviews. Identify the repository,
branch or PR/MR, relevant worktree, task and round. Give the mode, focus,
inclusions and exclusions. Distinguish fixed and moving endpoints with
recoverable commit IDs where available. For a focused check, identify only
the target, scope and version needed to distinguish it.

| Comparison | Record |
| --- | --- |
| All uncommitted | HEAD (or empty tree) → final working tree including staged, unstaged and non-ignored untracked changes |
| Staged only | HEAD (or empty tree) → index, excluding unstaged and untracked changes |
| Unstaged only | Index → working tree including non-ignored untracked additions, excluding staged-only edits |
| Incremental | Old → new endpoints, baseline evidence, commits and local edits included or excluded, missing history or uncertain attribution |
| Branch or PR/MR | Target ref, source of base and freshness, target SHA, merge base → source SHA, local HEAD differences, interacting versions, simulated combinations and conflicts |

For working trees, give the snapshot ID, unresolved paths and material index
differences. Report index identity for staged or index-dependent conclusions.
Note snapshot changes and identification limits. A digest cannot restore content.

## Feedback

Map each comment to its round, original version and finding. Group duplicates
but retain thread IDs. Split independent claims. Give evidence for each state.

| State | Meaning |
| --- | --- |
| Resolved | Confirmed originally, correct on the selected final version |
| Partially resolved | Some paths fixed, others demonstrably still failing |
| Unresolved | Distinguish a continuing failure from a recurrence after a verified fix. |
| Disproved | Original evidence contradicts the claim |
| Unverified | Missing version, path or check prevents a verdict |

Link remaining issues to findings. Separate new regressions from earlier
misses. For fixes, identify assertions that catch the original failure and
direct regressions, or the exact gap. Distinguish predicted and observed results.

## Verification

Tie checks to the version exercised. Give decisive commands, expected and
actual outcomes, static inferences and unverified behavior. Separate candidate
experiments from the reviewed snapshot. Say what was tried, what remained
untested and why. If nothing ran, say so.

## Open Questions

Identify the material unknown, how it could change the verdict and the smallest
deciding check.

## No Findings

State that no issue was confirmed in the inspected scope. Disclose material
gaps up front. For stateful changes, identify relevant data volumes, atomicity
and lifecycle transitions inspected. Recommend retaining the implementation
only when evidence supports it, no material uncertainty remains and no change
offers meaningful benefit.
