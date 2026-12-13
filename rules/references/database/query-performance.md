# Database Query Performance Rules

Use these rules for query tuning, execution plans and plausible resource
risks, even before a failure occurs. Apply `database/access.md` when query
semantics, assembly, locking or transaction boundaries are involved.

## Execution Plans

- Inspect generated SQL and target-engine query plans with representative
  cardinalities rather than inferring index use from ORM code, accounting for
  pool occupancy, timeouts, cancellation, materialization, and memory.
- For queries with plausible resource risk, inspect generated SQL and plans for
  costly sorts, DISTINCT, grouping, window functions, joins, materialization,
  and intermediate row counts and widths. Small results, pagination, and
  application streaming alone do not prove bounded server-side work, memory,
  temporary storage, or locks.
- For resource failures or regressions, inspect exact SQL, representative
  parameters, engine/version, schema/indexes, payload sizes, statistics, and
  estimated versus safe runtime plans (cardinalities, memory, spills, waits).
  Distinguish operator limits, overall memory pressure, and temporary-storage
  exhaustion; do not infer causes from an error label such as MySQL 1038 alone
  or apply one engine's remedy to another.

## Query Shape And Wide Rows

- Trim unnecessary projected data and intermediate rows where semantics permit,
  then evaluate filtering and ordering access paths together (including tenant
  and soft-delete predicates, sort direction, and expressions). An indexed sort
  column or primary key alone does not prove sort elimination; treat composite
  indexes as candidates until supported by schema and plan evidence, and follow
  `database/schema.md` when changing indexes.
- Preserve required ordering, complete results, aggregation, and consistency.
  Do not suppress failures by arbitrarily truncating results, removing DISTINCT
  or ORDER BY, or moving an unbounded sort/aggregation into application memory.
- For tables with wide fields, project only required columns when wide payloads
  are unneeded; single-row primary-key lookups normally need one query. When
  wide payloads are needed alongside sorting, pagination, or broad filtering,
  evaluate two-phase fetching from plan, cardinality, payload-size, and
  round-trip evidence: select primary and sort keys with filters and bounds,
  batch fetch payloads by key without repeating the wide-row sort (avoiding
  per-key fetches), restore order in application memory (`IN` does not preserve
  order), define missing-row behavior, bound both payload bytes and key count,
  and apply the locking rules in `database/access.md`.
- Split wide payloads into separate storage only when measured size, access
  frequency, or lifecycle warrants it, not merely because the type is JSON or
  large text. Account for batch loading, atomic updates, and migration; joining
  payloads back before a costly operator can reintroduce the same problem.

## Memory, Temporary Storage And Validation

- Tune memory or workload concurrency when plan and workload evidence warrants
  it. Establish the engine/version's allocation model: limits may apply per
  operator, worker, query, or session, and concurrent demand can multiply.
  Do not equate MySQL sort_buffer_size with PostgreSQL work_mem. Prefer a
  narrowly scoped trial where supported, handle pooled
  connection setting restoration, and define rollback before broader changes.
  Preserve approval requirements for live configuration changes.
- Treat sorts and disk spills as measured costs, not automatic defects or
  guaranteed safe fallbacks. Where spills occur, account for temporary-space
  quotas/capacity, I/O latency, and concurrent usage as well as RAM; increasing
  an operator's memory allocation can worsen total memory pressure.
- For material resource changes, run the smallest target-engine check testing
  the claimed improvement, covering large payloads, skew, boundary
  cardinalities, or concurrency only when relevant and reusing adequate
  existing evidence. Mocked ORM tests or another engine do not prove
  target-engine resource behavior; run execution-based tools such as
  `EXPLAIN ANALYZE` and failure reproductions only in a safe test environment.
