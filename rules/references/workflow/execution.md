# Execution Workflow Rules

Coordinate work around dependencies. A plan is optional unless requested.
Planning itself never adds an approval gate.

## Sequence The Work

- For a focused authorized change, address the affected contract directly.
  For multiple deliverables, identify the consumers, prerequisites and
  observable result for each. Track them explicitly when useful.
- For migrations or high-risk changes, establish compatibility, data and
  security impacts, rollout order, external effects and rollback limits.
  Verify each prerequisite before dependent work. If it fails, fix and
  recheck it within scope or continue only independent work.
- Choose verification by the claims at risk using `workflow/verification.md`
  when verification is in scope. A successful command alone may not prove
  that a required state was reached.

## Recover From Failure Or Interruption

- After a timeout or ambiguous result, inspect the actual state. Repeat a
  possible side effect only when duplication is prevented or evidence shows
  it did not happen. Preserve approval, sandbox and credential boundaries.
- Retry for a concrete reason such as corrected input, changed state or a
  plausible transient failure. If distinct fixes fail the same check, identify
  their shared assumption and test it using an observation that would differ
  if it were false. Exhaust viable in-scope alternatives before reporting a
  blocker. Stop that path when no new evidence supports another attempt.
- After interruption, context compression or steering, recover the current
  goal, constraints, approvals, completed effects, evidence and remaining
  dependencies from history. Recheck volatile facts and affected conclusions.
  Resume at the earliest unmet prerequisite. Do not create persistent files
  solely to track progress.

## Close The Task

Inspect the final diff for scope, generated noise, secrets and contract drift.
Reconcile implementation, checks and supporting artifacts with all requested
outcomes and accepted follow-ups. Complete authorized omissions. Stop once
evidence is sufficient or only concrete dependencies remain. Report any
unmet result and what would unblock it.
