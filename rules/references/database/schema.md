# Database Schema And Migration Rules

Use these rules for persisted structure and data evolution. Verify from evidence
the database engine and version, table size and traffic, ownership boundaries,
deployment order, external readers, and rollback expectations relevant to the
current step.

## Fields And Constraints

- Model domain invariants explicitly with types, nullability, defaults, checks,
  and uniqueness aligned with application validation. Size string/text/binary
  types, charsets, and collations from real bounds and comparison semantics
  without copying dialect-specific names across engines.
- Store money and exact quantities in integer multiples of a defined unit,
  fixed-point decimals or another exact representation. Define units, range,
  precision, scale and rounding. Preserve required precision through conversions
  and intermediate calculations.
- Define timestamp time zone, precision, and business-versus-audit meaning.

## Denormalization And Redundant Fields

- Add necessary redundant fields or dedicated read models when they remove
  runtime joins from important read paths and the read benefit justifies the
  additional write, storage, and consistency cost.
- Define one authoritative source for every redundant value. Document its
  provenance, refresh trigger, consistency window, and behavior when the source
  changes or is deleted; do not let multiple copies become independently
  writable sources of truth.
- Keep redundant values synchronized in the same transaction when they share a
  local atomic boundary. Otherwise use an observable, retryable, idempotent
  propagation workflow with outbox/event, checkpoint, or reconciliation as
  appropriate.
- Prefer the smallest stable fields needed by the read contract instead of
  copying an entire related entity. Reassess high-churn, sensitive, large, or
  frequently corrected data because duplication increases update fan-out and
  exposure.
- Provide bounded backfill, drift detection, repair, and rollback for new or
  changed redundant fields. Test source updates, deletes, retries, partial
  propagation, and stale-read behavior.

## Indexes

- Design indexes from complete query shapes: equality and range predicates,
  lookups, ordering, pagination, uniqueness, and active-row filters. Inspect
  existing indexes and representative query plans before adding one.
  For plan analysis or query resource risks use `database/query-performance.md`.
- Do not index every logical-reference, audit, status, boolean, or soft-delete
  column mechanically. Add an index when lookups, integrity checks, rare-value
  access, cleanup, ordering, or an actual hot path justifies its read benefit.
- Order composite columns from reusable prefixes and real predicates, not
  cardinality folklore. Include a stable tie-breaker where the index supports
  ordered pagination.
- Verify uniqueness, column order, sort direction, included columns,
  expressions, partial predicates, and engine behavior before calling an index
  redundant or removing it.
- For large text/binary or specialized search, choose a dialect-appropriate
  prefix, full-text, expression, hash, or external index rather than assuming a
  universal B-tree strategy.
- Account for write amplification, storage, cache pressure, build time, lock
  behavior, online/concurrent options, replication lag, and rollback on large
  or busy tables.

## Relationships And Referential Integrity

- Use logical references for every newly introduced relationship, reference
  column, schema, or migration, regardless of ownership or datastore boundary.
  Do not add physical `FOREIGN KEY` constraints, ORM-generated foreign-key
  constraints, or database cascades for new relationships.
- Keep each logical reference aligned with the target identifier's type, size,
  encoding, and semantics. Document the target entity and field, ownership,
  cardinality, and update/delete lifecycle.
- Enforce referential integrity, concurrency control, and lifecycle policy
  (restrict, soft-delete, cascade, or orphan retention) in the application
  ownership layer across every write path—APIs, jobs, imports, bulk writes,
  migrations, and repair scripts. Guard race-prone checks with an atomic
  operation, lock, transaction, or observable idempotent workflow rather than a
  pre-check alone, provide bounded orphan detection and safe reconciliation on
  important relationships, and test missing-reference or concurrent update/delete
  behavior on critical contracts.
- Treat existing physical foreign keys as compatibility surfaces. Do not remove,
  replace, or extend them outside an explicit migration; first assess existing
  data, dependent readers and writers, lock impact, deployment order, rollback,
  and compatibility.

## Migrations And Backfills

- Prefer an expand-migrate-contract sequence: add backward-compatible shape,
  deploy tolerant readers/writers, backfill, verify, enforce the new invariant,
  then remove the old shape only after all consumers have moved.
- Separate schema deployment from application dependency when mixed-version
  instances or rollback can occur. Make old code tolerate additive schema and
  new code tolerate incomplete backfill where necessary.
- Treat `NOT NULL`, defaults, unique constraints, index builds, changes to
  type, length, encoding, collation, or precision, column rewrites, and table
  rebuilds as potential truncation, lock, rewrite, replication, compatibility,
  and outage risks; verify behavior on the exact engine/version and assess
  rollback.
- Run large backfills in bounded, resumable, observable, and idempotent batches.
  Define ordering, checkpointing, throttling, retry, concurrent-write handling,
  validation queries, and completion criteria.
- Do not combine destructive schema removal with the first deployment that
  stops using it. State rollback limits explicitly when data transformation is
  lossy or dual-write cannot be reversed.
- Review generated migration SQL and downgrade/rollback behavior. Test on
  representative data or a safe rehearsal environment when risk warrants it.
