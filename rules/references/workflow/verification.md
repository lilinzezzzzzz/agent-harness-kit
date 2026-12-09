# Verification Rules

Verification should produce evidence for the claims made about the change. Run
the smallest meaningful check first, then expand only when the blast radius or
repository convention justifies it.

## Build The Verification Plan

1. State the behavior, contract, or artifact property that could be wrong.
2. Choose the fastest check capable of falsifying it: focused static check,
   targeted unit test, integration test, build, render, migration rehearsal, or
   manual runtime observation.
3. Select additional checks for concrete failure modes: broader tests, lint,
   type-checking, race detection, security scans, or end-to-end checks may be
   relevant to shared, concurrent, persistence, auth, dependency, or
   cross-service changes. These categories are not a mandatory checklist.
   Complete explicitly required repository checks.
4. Reuse the repository's test runner, environments, and sound fixtures without
   copying weak or flaky habits from neighboring tests. Do not add a new test
   framework merely to validate a small change.
5. Once selected checks pass, broaden or repeat them only for new changes,
   failures, or identified unresolved risks; otherwise proceed to completion.

## Test Quality

- Bug fixes should reproduce the failure and prove the corrected behavior when
  a practical automated test path exists.
- When evidence shows a repeated mistake with a clear invariant, prefer the
  smallest in-scope way to enforce it using a project-standard type, schema,
  static check, or regression test. Verify that a new check catches a known bad
  case and accepts a valid case.
- Cover meaningful success, failure, boundary, and state-transition contracts
  rather than smoke-only status codes, implementation details, or tests that
  merely mirror the implementation or duplicate adequate existing evidence.
  Never weaken, skip, or delete a valid contract assertion merely to make
  checks pass.
- Keep tests deterministic, isolated, and safe to repeat. Control time,
  randomness, concurrency, and external I/O with project-standard mechanisms
  rather than sleep-based waits or order-dependent shared state.
- Mock at ownership or external-system boundaries. Do not mock the behavior
  under test or claim integration coverage from fully mocked collaborators.
- Never run destructive tests against production or shared data. Verify the
  target environment from evidence before executing migrations, backfills,
  load tests, or externally visible side effects.

## Non-Code Artifacts

- For documentation and agent rules, check frontmatter, headings, internal
  paths, filenames, examples, trigger coverage, and contradictions with the
  source of truth.
- For configuration and schemas, use the owning parser, validator, generator,
  dry-run, or diff command when available; text inspection alone may miss
  semantic errors.
- For generated or visual artifacts, regenerate or render and compare the
  actual output rather than assuming source validity.

## Evidence And Reporting

- When a check fails, classify it from evidence as introduced by the change,
  pre-existing, environmental, or uncertain. Fix introduced failures within
  authorized implementation scope without expanding into unrelated repairs;
  for review or diagnosis, report the failure and smallest correction. Report
  any unresolved failure and its impact rather than claiming a pass.
- Observe exit status and relevant output (an incomplete run is not a pass),
  and retain the command, environment, outcome, or skip/block reason and
  remaining risk; do not claim unmeasured coverage or infer runtime
  compatibility or performance from code inspection alone.
- Expected failures from a deliberate negative test are evidence only when the
  failure mode and assertion match the intended contract.
