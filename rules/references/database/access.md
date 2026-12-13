# Database Access And Transaction Rules

Use these rules for database access and persistence behavior. Verify from
evidence the engine, version, workload, data volume, indexes, and transaction
model relevant to the current decision before relying on dialect-specific
behavior or making workload-dependent claims.

## Query Shape And Bounds

- Project only columns and rows required by the contract (especially for list,
  existence, and locking queries, avoiding unneeded JSON/TEXT/BLOB or implicit
  eager loads) and bound large/user-facing reads with capped pagination,
  limits, or streaming. Verify when full entities are required and guard
  deferred access against N+1 queries.
- Replace per-item query loops with set-based, batched, or preloaded queries
  when semantics hold; if ordering, locking, error isolation, or memory bounds
  prevent batching, document why and bound the loop.
- Order only when required by the contract or pagination, adding a unique
  tie-breaker for deterministic `LIMIT`/pagination (never relying on natural
  order or changing/adding timestamp sorts as an unverified memory fix). Prefer
  cursor/keyset over deep offset pagination on hot or large changing datasets
  when navigation semantics allow.
- For query tuning, plan analysis or credible resource risk, apply
  `database/query-performance.md`. Keep routine access checks focused on
  correctness, bounded work and transaction ownership.

## Joins And Application-Side Assembly

- Preserve sound established data-access boundaries without copying N+1 loops,
  unbounded loads, or unsafe query habits; compare database joins against
  bounded set-based batch queries (`IN`/bulk lookups projecting needed columns)
  plus keyed in-memory assembly (`O(n+m)` maps, never `O(n*m)` scans, N+1
  loops, or unbounded memory loads).
- Define duplicate-key, missing-reference, one-to-many, ordering, and
  partial-data semantics explicitly for application assembly; choose a database
  join when consistency, filtering, ordering, aggregation, memory bounds, or
  measured plan/resource evidence favors it.

## Writes And Batching

- Prefer set-based or bulk writes when validation, hooks, audit behavior,
  returned values, and per-row error semantics remain correct. Chunk by
  parameter limits, transaction duration, lock footprint, and memory.
- Enforce business uniqueness and invariants in the database where the
  ownership model supports it. An application pre-check alone is race-prone.
  For relationship integrity, follow `database/schema.md`'s logical-reference
  policy; this rule does not require new physical foreign keys.
- Define partial-failure and retry behavior for bulk operations. Make resumable
  jobs checkpointed or idempotent rather than restarting an unbounded batch.

## Transactions And Concurrency

- Choose the transaction boundary from the business invariant. Keep it short,
  explicit, and free of user interaction or unrelated work.
- Keep external network I/O outside a transaction unless an established design
  bounds timeout, retry, idempotency, lock duration, and partial failure.
- Protect read-modify-write logic with an atomic statement, unique constraint,
  optimistic version check, or appropriate lock. Select isolation and lock
  mode from the anomaly being prevented.
- Acquire multiple locks in a stable order where practical. Retry deadlock or
  serialization failures only with bounded policy and a transaction safe to
  repeat.
- For `SELECT ... FOR UPDATE`, project only keys and state required by the
  invariant when possible, and inspect the access path and lock footprint
  (result ordering does not prove lock acquisition order). Before removing
  `ORDER BY` or splitting key selection, locking, and payload reads, preserve
  caller transaction ownership and established protection across both steps
  without introducing an unlocked selection window or chunking away required
  atomicity; two statements in one transaction are not automatically race-free.
  Account for concurrent inserts, updates, deletes, revalidation, pre-existing
  snapshots, and lock waits under the actual isolation level, and verify
  database payload visibility separately from ORM refresh.
- Define transaction ownership across helper and repository layers. Do not
  unexpectedly commit, roll back, or open a nested transaction inside a helper
  whose caller owns atomicity.
- Apply supported statement and transaction timeouts, propagate cancellation,
  and release rows, locks, cursors, sessions, and connections on every path.
