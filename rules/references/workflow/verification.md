# Verification Rules

Match each material claim to an observation that could disprove it.
A written plan is optional unless requested.

## Select Evidence

- Start with the fastest meaningful check. Use a static check for a structural
  claim, exercise the relevant boundary for behavior, and test the actual
  interaction or integration when that is what the user relies on. A build
  cannot demonstrate usability. Queue acceptance cannot establish completion.
- For nondeterministic behavior, a single success cannot establish reliability.
  Report the conditions, number of trials and outcomes behind reliability claims.
- Cover concrete failure modes. Expand to broader tests, lint, type checks,
  race detection, security checks, end-to-end runs or migration rehearsals
  when impact warrants it. Complete explicitly requested checks within
  authorization. Verify targets before migrations, backfills, load tests or
  external effects. Never run destructive tests on production or shared data.
- For documentation and agent rules, check headings, frontmatter, filenames,
  links, trigger boundaries, examples and consistency with authoritative
  sources. Use the owning parser, validator, generator, dry run or diff for
  configuration and schemas. Regenerate or render changed outputs and inspect
  them. Static checks alone cannot establish model behavior.

## Test The Contract

- Use the existing runner, environments and sound fixtures. Avoid introducing
  a framework for a small change. Cover meaningful success, failure, boundary
  and state transitions. Never weaken, skip or delete valid assertions to
  make a check pass.
- When changing shared logic or consolidating implementations, verify that
  affected callers agree on the shared decision and retain intentional
  differences. Check affected paths for other implementations of the same
  rule that could drift out of sync.
- For bugs, reproduce the failure and verify the fix automatically when
  practical. If local tests accept a known bad result, cover the gap within
  scope. For recurring mistakes, enforce the invariant with the smallest
  suitable type, schema, static check or regression test.
- Check that a new guard rejects a known bad case for the intended reason
  and accepts valid alternatives. Avoid assertions tied to incidental
  implementation choices or duplicating existing coverage.
- Keep tests deterministic, isolated and repeatable. Control time, randomness,
  concurrency and external I/O. Avoid sleep-based waits and order dependence.
  Mock at ownership or external boundaries, never the behavior under test.
  Fully mocked collaborators cannot establish integration coverage.

## Attribute Results

- Inspect exit status and relevant output. Record which command, revision,
  environment and inputs were actually checked. An incomplete run is unverified.
  A deliberate negative test counts only if the expected assertion failed.
- On failure, distinguish introduced defects, pre-existing issues, environmental
  failures and uncertainty from evidence. Fix introduced failures within
  authorized implementation scope. For read-only work, report the failure
  and smallest correction. Explain unresolved impact and skipped checks.
- Reuse results while their assumptions hold. After a correction, rerun
  affected checks and distinguish them from earlier broader runs. Expand
  or repeat only for changes, failures or remaining material risks.
