# Review Risk Checklist

Use only the questions relevant to the changed behavior. This is a thinking aid, not an output template.

## Change Completeness

- Can callers discover an addition through actual registration, naming and inclusion rules? Could a direct test bypass discovery?
- After removal or renaming, can configuration, stored values or generated artifacts still resolve the old name? Which consumers assume old behavior behind an unchanged signature?
- Trace source through manifests, generation, build, packaging and deployment to runtime lookup. Which companion changes are manual? Use existing checks or artifact listings to verify suspected omissions.

## Correctness and Compatibility

- What reaches the final consumer through persisted or serialized data, including effects completed after return?
- Vary the branch condition. Do defaults, fallbacks and shared helpers handle omitted, empty and boundary inputs correctly? Which values and relationships must survive either outcome?
- Does a safeguard actually run on every supported path? A direct helper call can bypass a mandatory guard. Another caller may legitimately skip it.
- If the same inputs now yield a different result, what binds a preview or prior decision to the eventual action? Check what tokens, snapshots or invalidation actually protect. For cached results, verify when reuse remains valid.
- Can old and new readers, writers, producers and consumers still agree on API, storage, message and configuration contracts during rollout and rollback?
- Were affected tests, schemas and documentation kept aligned?

## Input Completeness

- When an action requires supporting evidence, distinguish a wrong value, an absent field, a missing related record and conflicting sources where each could affect the decision. Can a filter, join or default make incomplete evidence look like proof that the action is safe? Check what the contract and source guarantees actually allow you to infer from absence.
- For imports, parsers, or paginated input, can in-scope data be silently skipped or truncated while the operation reports success or an empty result? Trace completeness through reading, validation, and the final result; distinguish intended filtering from data loss.
- Which metadata controls iteration or termination? What if it disagrees with actual content?
- Do validation and resource limits account for actual input, including content outside inaccurate declared bounds?

## State, Concurrency, and External Effects

- Is authoritative state clear, and do create, update, delete, expire, retry, replay, repair, and rollback paths keep derived state consistent?
- Can partial failure, retries, duplicate delivery, reordering, cancellation, or timeout duplicate work or corrupt state?
- Is shared or distributed state protected by an appropriate transaction, ownership, lock, uniqueness, idempotency, or deduplication boundary?
- Do existing controls bound external calls, retries and failure propagation under timeout, cancellation and load? A particular isolation or fallback mechanism is optional unless the contract requires it.

## Security, Performance, and Operations

- Are authentication, authorization, tenant isolation, and input validation preserved at every affected trust boundary?
- Could untrusted input reach injection, SSRF, path traversal, unsafe deserialization, privileged tools, or sensitive logs?
- Does the changed path introduce N+1 access, unbounded work or reads, full materialization, blocking I/O, or load-amplifying retries?
- Are resources released correctly, and can operators detect, diagnose, and roll back failures without exposing secrets?
- Did settings precedence, runtime defaults or feature flags change? Could a missing or malformed value silently disable a safeguard?
- Did alerts, metrics, traces or audit behavior change, including exposure of sensitive data?
- For packaging or deployment changes, do supported runtime and dependency versions, lockfiles, container contents, startup commands and deployment settings agree?

## Evidence and Verification

- Which checks actually ran? Inspect runner selection, filters, skips, CI conditions and hooks for build, test, static analysis, configuration and generated artifacts.
- Could a passing check bypass the affected path through mocks, a substitute environment, missing packaging or skipped runtime discovery?
