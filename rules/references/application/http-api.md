# API Route Design Rules

Use these rules for the contract visible to HTTP callers. When the task also
affects how a service enforces permissions, handles retries or recovers from
failure, apply `application/service-reliability.md` to that behavior.

## Method And Path Model

- Identify the supported method and path model from published contracts,
  gateway constraints, active routes and client SDKs. A repeated legacy
  spelling or unsafe operation alone does not establish a requirement.
  Apply the rules below to additions within the supported model. Preserve
  existing callers. Breaking changes to method, path, parameter location,
  schema, status/error behavior, authorization, idempotency or side effects
  require explicit versioning, deprecation, client rollout and removal planning.
- In a GET/POST-only system, use noun-oriented GET paths (without redundant
  `get`, `list`, or `query` verbs) for read-only retrieval and POST with a
  precise trailing action (`/resources/create`, `/resources/{id}/update`,
  `/resources/{id}/delete`, `/resources/{id}/cancel`) for every write or
  externally visible command; never add PUT, PATCH, DELETE, or other methods.
- In a system using standard REST method semantics, follow its established
  GET/POST/PUT/PATCH/DELETE contract and resource naming. Do not introduce the
  GET/POST command style as an unrequested second convention.
- Prefer stable resource nouns and precise domain actions over implementation
  names or generic verbs such as `handle`, `operate`, `process`, or `execute`.
  Idempotency comes from the operation contract, not the HTTP method alone.

## Resource And Command Semantics

- Use path parameters for stable identity and hierarchy; use query parameters
  for filtering, sorting, pagination, optional projection, and non-sensitive
  read controls. Do not place credentials or secrets in URLs.
- In command-style APIs, use `create` only for resource creation; a conflicting
  stable identity should fail rather than silently update. Use `replace` for
  full replacement, `update` for partial update, and `upsert` only when a
  documented stable key determines both paths and response semantics.
- Use `add`/`remove` for membership or relationship changes and
  `create`/`delete` for resource lifecycle. Prefer domain actions such as
  `approve`, `publish`, `revoke`, or `cancel` for state transitions.
- Batch endpoints need per-item versus atomic semantics, limits, partial
  failure behavior, ordering expectations, and retry behavior.
- Asynchronous commands should return or identify an operation or job resource
  whose state and failure can be queried. Do not imply synchronous completion
  when work merely entered a queue.

## Contract Consistency

Check the affected parts of the contract against callers and implementation:

- Request and response schemas, content types, status codes, validation, and
  stable error codes or envelopes.
- Authentication, authorization on the target resource, tenant context,
  preconditions, state transitions, side effects, and audit behavior.
- Idempotency and retry semantics, with a duplicate guard when retries can
  repeat a visible write.
- Pagination bounds and stable ordering; caching and conditional requests where
  relevant.
- OpenAPI, gateway registration, generated clients, SDKs, examples,
  permissions, metrics, events, and regression tests.
