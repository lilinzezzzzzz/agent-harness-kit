# Review Risk Checklist

Use only the questions relevant to the changed behavior. This is a thinking aid, not an output template.

## Correctness and Compatibility

- Does the implementation match the intended behavior on success, failure, partial-success, empty, omitted, and boundary cases?
- Did defaults, fallbacks, control flow, state transitions, or shared helpers change for existing callers?
- Did any public API, persisted format, message schema, configuration contract, or mixed-version behavior change?
- Can old and new readers, writers, producers, and consumers coexist during rollout and rollback?
- Were affected tests, schemas, generated artifacts, configuration, and documentation kept aligned?

## Input Completeness

- For imports, parsers, or paginated input, can in-scope data be silently skipped or truncated while the operation reports success or an empty result? Trace completeness through reading, validation, and the final result; distinguish intended filtering from data loss.
- Which metadata controls iteration or termination, and what happens when it disagrees with actual content? Inspect the reader and relevant analogous handling rather than assuming declared bounds are authoritative.
- Do validation and resource limits account for actual input, including content outside inaccurate declared bounds?

## State, Concurrency, and External Effects

- Is authoritative state clear, and do create, update, delete, expire, retry, replay, repair, and rollback paths keep derived state consistent?
- Can partial failure, retries, duplicate delivery, reordering, cancellation, or timeout duplicate work or corrupt state?
- Is shared or distributed state protected by an appropriate transaction, ownership, lock, uniqueness, idempotency, or deduplication boundary?
- Are external calls bounded by appropriate timeout, cancellation, retry, and isolation behavior?
- Can old and new versions operate safely at the same time?

## Security, Performance, and Operations

- Are authentication, authorization, tenant isolation, and input validation preserved at every affected trust boundary?
- Could untrusted input reach injection, SSRF, path traversal, unsafe deserialization, privileged tools, or sensitive logs?
- Does the changed path introduce N+1 access, unbounded work or reads, full materialization, blocking I/O, or load-amplifying retries?
- Are resources released correctly, and can operators detect, diagnose, and roll back failures without exposing secrets?
- Did runtime defaults, feature flags, alerts, metrics, traces, or audit behavior change?
- When packaging or deployment changes, do supported Python and dependency versions, lockfiles, container contents, startup commands, and deployment settings remain consistent?

## Evidence and Verification

- Would the tests fail on the original defect or a plausible regression? Check whether the exercised entry point, inputs, assertions and mocks can distinguish the required result, error and side effects from a broken implementation.
- Does each finding cite inspected evidence and a direct user, operational, or concrete maintenance impact?
- Were immediate callers, callees, and nearest tests inspected when the conclusion depends on shared behavior?
- Were plausible counterexamples used to challenge high-risk conclusions?
- Is an unverified concern phrased as an assumption, question, or residual risk rather than a confirmed defect?
- Does the reported verification match commands and evidence actually observed?

## Exclusions

- Do not report style preferences without correctness, contract, or material maintainability impact.
- Do not split one root cause into multiple findings unless remediation differs.
- Do not recommend broad refactors unrelated to the changed risk surface.
- Evaluate the failure behavior and existing controls, not the presence of a particular mechanism. Missing a circuit breaker, lock, or fallback is not itself a defect if the required boundary is already enforced appropriately.
- Keep speculative concerns out of findings. In a delta review, report a pre-existing issue only if the change worsens or depends on it. When reviewing a function or file directly, assess the behavior in scope without claiming it was newly introduced.
