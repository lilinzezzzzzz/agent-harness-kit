# Codebase Discovery Rules

Establish what controls the behavior, who depends on it and what evidence
could distinguish a correct change from a regression. Stop exploring once
the relevant contracts, risks, user changes and verification path are clear.

## Locate The Behavior

- Confirm the repository root and target scope. Inspect `git status --short`
  and relevant diffs before working near user changes.
- Locate the source of truth and trace the smallest complete path from input
  through decisions to output, persistence or external effects. Check callers,
  configuration, schemas and tests where they change the conclusion. For a
  bug, compare the failing path with the contract and closest regression test.
- To find equivalent behavior, search relevant modules, callers, shared
  utilities and tests by domain terms, inputs, outputs and decisions as well
  as symbol names. Check whether the existing owner can support the change
  without weakening its contract or introducing inappropriate dependencies.
- Verify runtime, lockfile, toolchain, enforced gates and relevant build,
  generation, lint, type-check and test commands. For version-sensitive APIs,
  check installed metadata or primary docs before copying an older example.
- Inspect a generator and its consumers before changing generated output.
  For shared behavior, sample each materially different kind of consumer.
  Before removal or rename, check static uses, dynamic registration,
  reflection, generated clients, external consumers and stored data as relevant.

## Assess Impact

Follow consequences across directories. Use these questions where relevant:

- Which API, SDK, CLI, configuration, environment, wire format, error code,
  version, compatibility layer, documentation, fixture or downstream test
  depends on the change?
- Could migrations, indexes, backfills, transactions, caches, queues,
  scheduled jobs or deployment order expose inconsistent states?
- Could authorization, tenant isolation, credentials, audit records, billing
  or an external system be affected?
- Could cancellation, retries, deadlines, idempotency, concurrency, ownership,
  data volume or latency change the outcome?

## Resolve Disagreements

Implementation and runtime evidence establish current behavior. User
requirements and supported public contracts establish intent. Tests and
local examples may encode a defect. Apply personal standards when judging
reuse. Do not seek out project agent instructions unless explicitly requested.

When sources disagree, identify the affected consumer and practical impact.
Use a small discriminating check when possible. Ask only about material
intent that remains unresolved. Limit conclusions to the paths inspected.
