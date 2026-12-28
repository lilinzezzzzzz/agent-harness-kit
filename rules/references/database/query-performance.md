# Database Query Performance Rules

Use these rules for query tuning, execution plans and plausible resource
risks, even before a failure occurs. Apply `database/access.md` when query
semantics, assembly, locking or transaction boundaries are involved.

## Execution Plans

- Inspect generated SQL and target-engine plans with representative parameters.
  Check relevant schema, indexes, statistics and engine version. Trace row
  counts and widths through joins, sorts, aggregation, window functions and
  materialization. A small page or streamed response cannot establish bounds
  on server work, memory, temporary storage or locks.
- For failures or regressions, compare estimates with available runtime
  evidence on rows, memory, spills and waits. Distinguish operator limits,
  overall pressure and temporary space exhaustion before assigning a cause.

## Query Shape And Wide Rows

- Reduce unnecessary rows and columns while preserving completeness, order,
  deduplication, aggregation and consistency. Avoid shifting unbounded work
  into application memory.
- Evaluate filtering and ordering together. Verify index use and sort
  elimination in the plan. Apply `database/schema.md` when changing indexes
  or storage layout.
- When wide rows dominate cost, weigh deferring or separating payloads against
  extra round trips, consistency and migration costs. For multi-step reads,
  bound key counts and bytes, preserve order and locking guarantees, handle
  missing rows and check that later stages do not repeat the expensive work.

## Memory, Temporary Storage And Validation

- Measure sort and spill costs against memory, temporary storage and I/O
  limits. Check how the engine allocates resources across concurrent queries
  and parallel workers. Account for pool occupancy, timeouts and cancellation.
- Tune memory or concurrency only with plan and workload evidence. Scope
  trials narrowly, restore pooled settings and plan rollback. Respect
  approval requirements for live configuration changes.
- For material changes in resource use, run the smallest target-engine check
  that tests the expected impact. Use representative data and cover skew,
  boundary cardinalities or concurrency as relevant. Reuse adequate evidence
  and disclose gaps. Mocks and other engines cannot establish resource use
  on the target engine.
  Use a safe test environment for failure reproductions and plan inspection
  that executes the query.
