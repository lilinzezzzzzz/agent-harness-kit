---
name: code-maintainability-review
description: 仅在用户显式调用 $code-maintainability-review 或手动选择本技能时使用。只读审查命名与可读性、控制流与复杂度、职责划分与抽象边界、重复代码与简化机会，以及维护成本。只给建议，不修改代码。
---

# Code Maintainability Review

## Explicit invocation only

Use this workflow only when the user invokes `$code-maintainability-review`,
explicitly asks to use it by name, or selects it in the client. A matching
topic, automatic loading, or a mention in a quote, example or discussion
does not count. For ordinary maintainability questions, answer directly
without starting a review workflow or asking the user to invoke one.

## Scope

- Review only maintainability, even when the user selects an entire change. Use the supplied code, files, diff or established context. A local diff can locate the relevant code. Skip Git snapshot selection, branch baselines and snapshot inventories.
- Stay read-only. Direct cleanup or refactoring belongs to the normal implementation workflow. For general or mixed reviews, use `code-review` alone. It already uses the same checklist.
- Do not independently audit business correctness, regressions, compatibility, concurrency, state or data consistency, security, operational risk, test effectiveness or coverage.

## Review

Use the shared checklist at `../../_shared/code-quality-review-checklist.md` in the repository or `../_shared/code-quality-review-checklist.md` after installation. Apply the relevant questions within these five areas:

- Naming and readability. What must the reader infer from names or expressions?
- Control flow and complexity. Which decisions or state changes are hard to follow?
- Responsibilities and abstraction boundaries. Which layers hide a responsibility or couple unrelated changes?
- Duplication and simplification. Which repeated rules must change together, and which operations are redundant?
- Maintainability. For a concrete future change, what dependencies or scattered edits increase the cost or chance of a missed update?

Check behavior and compatibility only to evaluate a specific recommendation. For example, check public keyword callers before suggesting a rename, rule semantics before merging similar code, evaluation order and side effects before simplifying a branch, or dynamic registration before suggesting deletion. Consult adjacent code, contracts or tests only as needed to settle that question. If equivalence is unclear, state the uncertainty and what would resolve it. Stop there.

## Report

- Order suggestions by practical maintenance benefit. Give the location, concrete cost and smallest useful improvement. Avoid style-only objections, severity ratings and verdicts on readiness to commit.
- If a clearly established serious defect is incidentally visible, briefly flag it separately with its evidence and impact. Do not investigate unrelated risks or expand the review.
- If the current implementation is clear enough and available changes offer little benefit, say so and give the reason.
