# Execution Workflow Rules

Use this workflow when coordination prevents missed dependencies or unsafe
sequencing. A focused change can proceed directly; a migration or public
contract change needs explicit phases, compatibility, and rollback reasoning.
Apply the global agent instructions' authorization and completion boundaries;
planning is not a separate approval gate for already authorized work.

## Workflow

1. **Understand**: inspect the applicable instructions, source of truth,
   contracts, relevant user diffs, consumers, and representative tests. Resolve
   discoverable facts before asking the user.
2. **Plan when needed**: identify the outcome, affected files, dependencies,
   verification, and any compatibility, migration, security, data, external
   state, or rollback concern. For a migration or other high-risk work with
   dependent phases, define the observable result each material phase must
   establish. Keep the plan proportional to risk and update it when scope
   changes.
3. **Implement when authorized**: for change requests, make cohesive edits
   that respect repository architecture and compatibility contracts without
   copying local anti-patterns, avoiding speculative abstractions and broad
   formatting while keeping affected contracts and supporting artifacts aligned.
4. **Verify**: run the smallest check capable of falsifying the changed
   behavior, then broaden according to blast radius. Verify the observable
   result of each material phase before proceeding with work that depends on it.
   Inspect the final diff for accidental scope, secrets, generated noise, and
   compatibility changes.
   Before finalizing, reconcile the result with the user's requested outcomes
   and accepted follow-up requirements. Complete omissions within scope and
   identify anything remaining. Use an explicit checklist only when complexity
   warrants it.

## Tool Failures, Retries, And Blockers

- After a timeout or ambiguous result, inspect the operation's state before
  retrying. If it may have taken effect, retry only when duplicate execution
  is prevented or evidence shows the effect did not occur.
- Retry only with a concrete reason to expect a different result, such as
  corrected input, changed state, or a plausibly transient failure. Examine
  safe, in-scope evidence and viable local alternatives before declaring a
  blocker; if it persists without new evidence, stop that path and report what
  would unblock it. Retries and workarounds must respect approval, sandbox,
  credential, and environment boundaries.
- When distinct fixes that share an assumption fail the same check, state the
  shared assumption and test it directly before attempting another fix that
  relies on it. Choose an observation that would differ if the assumption were
  false.
