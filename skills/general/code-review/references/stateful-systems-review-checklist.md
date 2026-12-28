# Stateful Systems Review Checklist

Use only the sections relevant to the changed state and its consumers.

## 1. State Model

- Which values represent distinct sources, versions, phases or identities even when their contents coincide? For each, identify its authority, writer, lifetime and final consumer. Include derived state such as caches, indexes, counters and status fields.
- Trace each value through writes, copies, merges, overwrites, clearing and invalidation. Which source wins on conflict or omission? Can sharing a mutable object or refreshing one value destroy evidence another decision still needs?
- Can missing or stale derived state be repaired from the authoritative source?
- Could a stale or filtered view give the wrong membership or authorization decision?

## 2. Lifecycle Symmetry

- For multi-step operations, shared derived results or significant side effects, work backward from the final consumer or effect. Trace creation, updates, consumption, invalidation and cleanup only as far as needed to confirm or rule out the risk.
- Can one step consume or clear a result before another needs it? After a failure, retry or rollback, what was skipped, repeated or applied out of order? Compare the actual targets with the intended scope, including related objects that must remain untouched.
- For distributed writes that can run from multiple workers, requests, retries,
  callbacks, or schedulers, is there an explicit lock, ownership claim,
  unique constraint, compare-and-set, lease, or transaction boundary?
- Does the actual atomicity boundary cover every resource that must change
  together, including across partitions or owners?
- If the distributed write is retried or delivered twice, is there an
  idempotency key, deduplication record, natural unique key, or replay-safe
  state transition that prevents duplicate side effects?
- Can expiry or deletion leave stale cache entries or orphaned index records? Can cleanup keep up as data grows, even for entries never read again?
- For one request or job, how do operations and bytes read or written grow with the collection? Check for full scans to answer a single lookup, per-item work hidden by batching, and repeated writes or expiry refreshes.

## 3. Counterexamples

Apply [Validate Conclusions](../SKILL.md#3-validate-conclusions). Select sequences by risk and combine steps only where they interact. When mutable reference data, persisted decisions or compatibility paths interact, include a state change between supported calls. Compare the expected and actual observations at each affected consumer.

- If a decision compares the current value with both the original and the previous round, try **original → previous → current**. With `A → B → B`, the current value differs only from the original. With `A → B → A`, it differs only from the previous round. Can a repeated operation or consecutive transition overwrite either baseline before comparison?
- Give two distinct objects equal content. Can an update, deduplication or cleanup affect the wrong identity?
- Expire or delete an entry between check and use. Is absence handled correctly? Reuse the key for a new entry. Can the old decision affect its replacement?
- Let a lease expire and a new owner take over. Can a late write from the former owner overwrite newer work? Do renewal and release check ownership atomically?
- Change or remove supporting evidence between a check or confirmation and the action. Does the contract bind the action to a snapshot or to current facts? What enforces that at the point of effect?
- Keep inputs fixed. Preview under the old rules, then submit the original token under new rules that change the result. If confirmation binds the displayed result, can a different result take effect without renewed confirmation? Separately check which saved decisions and historical snapshots must remain readable or unchanged.
- Retry or replay after partial success, such as a completed write and failed index update. Can work repeat, regress or remain invisible? Who repairs it?
- Write during a mixed-version upgrade, then read or replay after rollback. Can each supported version still interpret the state?

## 4. Compatibility and Rollout

- Does the change affect public API, persisted format, message schema, or cross-service contract?
- Does validation distinguish explicit input from defaulted or inherited values when the contract gives them different semantics?
- After reference data changes, do older callers and persisted decisions still behave as contracted? Identify which values must follow current reference data and which must retain their historical snapshot.
- Can old and new readers and writers coexist during mixed-version rollout?
- Is rollback safe, or does the new state become unreadable, unrepairable, or semantically ambiguous to older code?
