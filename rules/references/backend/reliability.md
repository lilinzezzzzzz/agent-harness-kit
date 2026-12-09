# Backend Reliability And Security Rules

Use these rules at service, worker, message, and external-integration
boundaries. Derive reliability behavior from the operation's contract and
failure modes.

## Boundaries And Validation

- Use explicit request, response, message, config, and persistence models at
  important boundaries. Validate shape, size, range, encoding, identity, and
  state preconditions strictly on new entrypoints and write paths before
  executing side effects; on legacy read or integration paths where historical
  dirty data or loose callers may exist, verify real shapes and parse,
  normalize, or quarantine explicitly at the boundary rather than crashing on
  assumed invariants or passing raw state into domain logic.
- Treat client input, headers, uploaded content, queue messages, database data,
  and upstream responses as untrusted at their ownership boundary. Prevent
  injection, path traversal, SSRF, unsafe deserialization, and confused-deputy
  behavior with project-standard controls.
- Keep domain decisions outside routers, controllers, consumers, and framework
  glue when practical. Reuse project helpers for parsing, dependency injection,
  config, error envelopes, logging, metrics, and tracing.
- Preserve API, event, persisted-data, and SDK contracts unless rollout,
  compatibility, and rollback are explicitly part of the task.

## Failure And Distributed Operations

- Classify domain, validation, dependency, cancellation, and unexpected
  failures explicitly (never swallowing errors, masking partial failure, or
  leaking internal/sensitive details in public error envelopes).
- Derive timeouts from an end-to-end budget and propagate deadlines/cancellation.
  Retry only transient failures with bounded attempts, backoff/jitter, and
  cross-layer retry budgets while respecting upstream retry signals.
- Guard repeatable writes with idempotency keys, uniqueness/version checks,
  outbox/inbox, or deduplication records (defining in-flight duplicate
  behavior), and design cross-system workflows for partial failure without
  implying unsupported atomicity.
- Bound concurrency, queues, payloads, and memory, and preserve graceful
  shutdown (stop intake, propagate cancellation, finish or requeue work,
  release resources).

## Authorization And Data Protection

- Authenticate the caller and authorize the action against the actual target
  resource and tenant. Default-deny when policy is missing or ambiguous.
- Use least-privilege credentials and secret stores; minimize sensitive-data
  collection, redact logs and traces (avoiding full payload logging without an
  approved redaction path), and never expose tokens, private keys, cookies, or
  live credentials in source, logs, fixtures, prompts, or command output.
- Validate redirect destinations, webhook targets, file paths, archive
  contents, and outbound URLs before use.

## Observability And Operations

- Emit structured failure context (operation, dependency, tenant-safe
  identifier, attempt, latency) without sensitive content.
- Use metrics and traces for retries, timeouts, queue lag, saturation, partial
  failure, and dependency health when they are operationally material.
- Preserve audit events for privileged or externally visible state changes.
  Ensure observability failure does not silently change business semantics.
