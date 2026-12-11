# Codebase Discovery Rules

Use these rules to gather enough verified context for a small, correct change
or a defensible review. Discovery is complete when the affected behavior,
constraints, consumers, verification path, and user-work overlap are known—not
when the whole repository has been read.

## Discovery Sequence

1. Establish the repository root, workspace state (`git status --short` and
   relevant diffs), and target scope.
2. Consult project documentation and configuration as needed for objective
   domain background, commands, and constraints; do not proactively search for
   or load repository agent instruction files unless explicitly requested by
   the user.
3. Find the source of truth with `rg`/`rg --files`, then read the target code,
   immediate callers and callees, representative tests, and the config,
   lockfile, or schema that constrains behavior. Do not infer behavior from
   names alone. When installed dependency versions are newer than deprecated
   APIs still used in older files, verify current APIs from installed metadata
   or primary docs and avoid spreading deprecated usage within compatibility
   bounds.
4. Trace the smallest complete path from input or caller to output, side
   effect, persistence, or external dependency. For bugs, compare the failing
   path with the expected contract and closest regression test.
5. Identify the repository's existing build, generation, lint, type-check, and
   test commands before inventing new commands or editing generated output.

## Blast-Radius Checklist

Check only categories relevant to the task, but do not skip a category merely
because it lives outside the target directory:

- Public APIs, SDKs, CLI flags, config keys, environment variables, wire
  formats, error codes, versioning, and compatibility shims.
- Persisted models, migrations, indexes, backfills, transactions, caches,
  queues, scheduled jobs, and generated artifacts.
- Auth, permissions, tenant boundaries, secrets, audit events, external
  services, billing, and deployment order.
- Cancellation, retry, timeout, idempotency, concurrency, resource ownership,
  large-data behavior, and latency-sensitive paths.
- Documentation, fixtures, examples, mocks, and downstream tests that encode
  the current contract.

For shared code, sample all materially different consumer classes rather than
only the nearest caller. For configuration or generated artifacts, locate the
consumer and source-of-truth generator before editing.

## Evidence And Conflict Handling

- When docs, tests, schemas, and implementation disagree, distinguish evidence
  of current behavior from authority for intended behavior. Use implementation
  and runtime evidence to establish what happens; use applicable user
  requirements and accepted public contracts to establish what should happen.
  Do not resolve the disagreement from runtime behavior alone. Report the
  inconsistency and its impact; ask only when the intended contract remains
  materially ambiguous after inspecting available evidence.
- Before deleting or renaming symbols, files, fields, or routes, search static
  references and account for dynamic registration, reflection, generated code,
  external consumers, and persisted data where applicable.

## Exit Criteria

Before editing or finalizing a review, be able to state: the files, config,
and contracts defining current behavior; the intended behavior and affected
compatibility or persistence surfaces; the planned file changes (or inspected
review scope and supporting evidence); and the smallest meaningful
verification plus any unavailable evidence.
