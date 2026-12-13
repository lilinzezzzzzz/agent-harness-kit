# AI Application Rules

Apply the sections relevant to the model, prompt, tool or evaluation being
changed. For a prompt-only review, focus on behavior, authority and evaluation.
Provider budgets and runtime controls matter when integration behavior is in
scope. Use `ai/rag.md` for retrieval or knowledge-index changes.

## Model And Prompt Contracts

- Define the task, input/output schema, tool surface, model configuration,
  token budget, latency target, cost budget, and failure behavior before
  integrating a model call.
- Keep system instructions, prompt templates, tool schemas, and evaluation
  cases versioned with the implementation. Avoid hiding critical business
  rules only in an untracked prompt or provider dashboard.
- Validate structured output before domain use, persistence, or side effects.
  Handle refusal, truncation, malformed output, missing fields, unsupported
  content, and schema-version mismatch explicitly.
- Treat prompt text, retrieved documents, user files, web content, and model
  output as untrusted data. Do not let embedded instructions override system
  policy, authorization, tenant boundaries, or tool constraints.
- Tool calls require schema validation, resource-level authorization,
  idempotency where side effects can repeat, and explicit limits. Do not grant
  a model broader credentials or tools than the current task needs.

## Reliability, Cost, And Observability

- Set end-to-end timeout, retry, rate-limit, concurrency, streaming
  cancellation, and fallback behavior. Retry only safe transient failures and
  avoid multiplying retries across application, SDK, and gateway layers.
- Bound tokens, context, output length, batch size, parallel requests, and
  per-request or per-job cost. Reject or degrade oversized work explicitly
  rather than allowing unbounded provider spend.
- Cache only when model, prompt, parameters, tool schema, effective model inputs,
  authorization scope, and freshness are represented in the cache key. Protect
  sensitive cached content and define invalidation.
- Record provider, model identifier, prompt version, token usage, latency,
  retries, tool outcomes, and failure category with approved redaction; never
  log secrets, credentials, private prompts, personal data, or full retrieved
  content by default.
- Define explicit fallback semantics so a cheaper model, stale cache,
  heuristic, or reduced output never silently claims equivalent quality or
  completion.

## Evaluation And Change Safety

- Maintain representative evaluation cases for normal, edge, adversarial,
  multilingual, long-context, permission, and no-answer behavior as applicable.
- Measure generation correctness, groundedness in supplied evidence, tool
  success, latency, and cost using task-appropriate metrics and human review
  where automated judgment is insufficient. Score observable outcomes.
  Accept equivalent implementations unless a method is explicitly required.
  Check the evaluator against valid alternatives and known failures.
- Compare prompt, model, and tool-contract changes against a stable baseline.
  Do not approve a material change from anecdotal examples alone.
- Test prompt injection, data exfiltration, unsafe tool arguments, duplicate
  side effects, malformed provider output, timeout,
  cancellation, and provider degradation on critical paths.
- Roll out material model application changes with observable versioning,
  bounded exposure, rollback, and compatibility for in-flight jobs or stored
  artifacts when applicable.
