# Review Risk Checklist

Use only the questions relevant to the changed behavior. This is a thinking aid, not an output template.

## Change Completeness

- For an addition, how does a supported caller discover and use it? Check explicit registries or automatic discovery rules, including naming and inclusion filters. A direct call can bypass both.
- For a removal or rename, what still resolves the old name through configuration, stored values or generated artifacts? For a behavior change, which unchanged consumers rely on the old meaning even when the name and signature still match?
- Follow the relevant path from source through manifests, generation, build, packaging and deployment to runtime lookup. Which companion updates are required, and which happen automatically? Prefer an existing consistency check or artifact listing. Confirm a reachable mismatch before reporting an omission.

## Correctness and Compatibility

- What must the final consumer observe or never experience under the applicable rule? Follow indirect inputs such as persisted or serialized data and effects that complete after the immediate return.
- For a consequential decision, vary the condition that selects the branch. Would a nearby valid operation still succeed? Would the opposite branch still enforce its limits? Check which existing values or relationships must survive either outcome.
- Do empty, omitted and boundary inputs produce the contracted outcomes?
- Did defaults, fallbacks, control flow, state transitions, or shared helpers change for existing callers?
- If the same inputs now yield a different result, what binds a preview or prior decision to the eventual action? Check what tokens, snapshots or invalidation actually protect. For cached results, verify when reuse remains valid.
- Did any public API, persisted format, message schema, configuration contract, or mixed-version behavior change?
- Can old and new readers, writers, producers, and consumers coexist during rollout and rollback?
- Were affected tests, schemas and documentation kept aligned?

## Input Completeness

- When an action requires supporting evidence, distinguish a wrong value, an absent field, a missing related record and conflicting sources where each could affect the decision. Can a filter, join or default make incomplete evidence look like proof that the action is safe? Check what the contract and source guarantees actually allow you to infer from absence.
- For imports, parsers, or paginated input, can in-scope data be silently skipped or truncated while the operation reports success or an empty result? Trace completeness through reading, validation, and the final result; distinguish intended filtering from data loss.
- Which metadata controls iteration or termination, and what happens when it disagrees with actual content? Inspect the reader and relevant analogous handling rather than assuming declared bounds are authoritative.
- Do validation and resource limits account for actual input, including content outside inaccurate declared bounds?

## State, Concurrency, and External Effects

- Is authoritative state clear, and do create, update, delete, expire, retry, replay, repair, and rollback paths keep derived state consistent?
- Can partial failure, retries, duplicate delivery, reordering, cancellation, or timeout duplicate work or corrupt state?
- Is shared or distributed state protected by an appropriate transaction, ownership, lock, uniqueness, idempotency, or deduplication boundary?
- Are external calls bounded by appropriate timeout, cancellation, retry, and isolation behavior?

## Security, Performance, and Operations

- Are authentication, authorization, tenant isolation, and input validation preserved at every affected trust boundary?
- Could untrusted input reach injection, SSRF, path traversal, unsafe deserialization, privileged tools, or sensitive logs?
- Does the changed path introduce N+1 access, unbounded work or reads, full materialization, blocking I/O, or load-amplifying retries?
- Are resources released correctly, and can operators detect, diagnose, and roll back failures without exposing secrets?
- Did settings precedence, runtime defaults or feature flags change? Could a missing or malformed value silently disable a safeguard?
- Did alerts, metrics, traces or audit behavior change, including exposure of sensitive data?
- When packaging or deployment changes, do supported Python and dependency versions, lockfiles, container contents, startup commands, and deployment settings remain consistent?

## Evidence and Verification

- Which suite or target owns the affected tests? Check discovery rules, filters, skips and actual selection. Would the selected cases detect the original defect or a plausible regression?
- Which build, static analysis, test, configuration and generated-artifact checks run automatically, require explicit invocation or can be skipped? Inspect relevant runner settings, CI conditions and active hooks. Distinguish configured checks from observed runs.
- What does each result establish? A passing build can omit tests, and a passing unit test can bypass packaging or runtime discovery. Select checks for the risks that remain.
- Does each finding cite inspected evidence and a direct user, operational, or concrete maintenance impact?
- Does a guard, caller constraint or contract actually prevent the failure on the claimed path? Check where it runs and which inputs it covers. A direct helper call can bypass a mandatory guard, while another supported caller may legitimately skip it.
- Would the proposed correction prevent the demonstrated failure and preserve the nearest valid case? Check against existing assertions and callers before recommending it, even when the diagnosis is sound.
- Does the reported verification match commands and evidence actually observed?

## Exclusions

- Do not report style preferences without correctness, contract, or material maintainability impact.
- Do not split one root cause into multiple findings unless remediation differs.
- Do not recommend broad refactors unrelated to the changed risk surface.
- Evaluate the failure behavior and existing controls, not the presence of a particular mechanism. Missing a circuit breaker, lock, or fallback is not itself a defect if the required boundary is already enforced appropriately.
- Keep speculative concerns out of findings. In a delta review, report a pre-existing issue only if the change worsens or depends on it. An incomplete implementation of a new or expanded contract is an introduced defect when a reachable unchanged path falls under that contract and violates it. When reviewing a function or file directly, assess the behavior in scope without claiming it was newly introduced.
