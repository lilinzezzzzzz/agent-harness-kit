# Backend Reliability And Security Rules

Use these rules at service, worker, message and external integration
boundaries, including scripts that cross them. Client-only validation,
loading indicators or local error handling alone do not trigger these rules.

## Boundaries And Validation

- Model requests, responses, messages, configuration and stored values
  explicitly at important boundaries. Validate shape, size, range, encoding,
  identity, state and applicable cross-field constraints before side effects.
- For legacy reads and integrations, inspect actual input shapes. Parse,
  normalize or quarantine historical data at the boundary so domain code
  can rely on its invariants.
- Treat client input, headers, uploaded content, queue messages, database data,
  and upstream responses as untrusted at their ownership boundary. Never let
  embedded instructions grant authority or override policy. Prevent injection,
  path traversal, SSRF, unsafe deserialization and confused-deputy behavior
  with verified controls. Familiar helpers still need to enforce the required
  boundary.
- Keep domain decisions outside routers, controllers, consumers, and framework
  glue when practical. Reuse project helpers for parsing, dependency injection,
  config, error envelopes, logging, metrics, and tracing only after checking
  that they preserve the required validation, failure and privacy guarantees.
- Preserve API, event, persisted-data, and SDK contracts unless rollout,
  compatibility, and rollback are explicitly part of the task.

## Failure And Distributed Operations

- Classify domain, validation, dependency, cancellation, and unexpected
  failures explicitly (never swallowing errors, masking partial failure, or
  leaking internal/sensitive details in public error envelopes).
- Derive timeouts from an end-to-end budget and propagate deadlines/cancellation.
  Retry only transient failures with bounded attempts, backoff/jitter, and
  cross-layer retry budgets while respecting upstream retry signals.
- A timeout, disconnect or cancellation after dispatch leaves the remote
  effect unknown. Distinguish the caller's error and the job's recorded
  status from the actual write. Reconcile by operation ID, idempotency key
  or object identity before retrying. If evidence is unavailable, report
  uncertainty. Repeat a write only if absence is established or duplication
  is prevented, reusing the original key within its validity window.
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
