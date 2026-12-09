# Markdown Documentation Rules

Use these rules to keep technical documents accurate, decision-oriented, and
maintainable. Follow a repository's more specific documentation convention
when one exists.

## Establish The Document Contract

- Identify the document type, intended readers, decisions or actions it must
  support, and its scope/non-goals when overlap with adjacent documents could
  cause ambiguity.
- Give each fact or completion state one canonical owner: link to authoritative
  sources (code, schemas, configuration, tests, generated specs, or runtime
  evidence) instead of duplicating volatile details across documents or
  repeating one status across prose, task lists, and tables without explicit
  synchronization.
- Do not add a table of contents, status/owner/review-date metadata block,
  fixed section template, or repeated summary by default; include them only
  when they improve navigation or decisions and will be maintained. Mark
  obsolete documents as superseded and link to the replacement.

## Separate Truth From Intent

- Distinguish current behavior, target design, planned work, assumptions, and
  open questions. Do not describe a proposed design as already implemented.
- Support current-behavior claims with the best available source of truth. If
  code, configuration, tests, and documentation disagree, expose the conflict
  instead of silently choosing or normalizing one representation.
- Qualify observed results with environment, profile, version, date, and
  verification scope without generalizing partial results, and label incomplete
  evidence explicitly (`planned`, `inferred`, `not verified`) rather than
  converting intent or code presence into a verification claim.

## Match Structure To Document Type

| Document type | Decisions the document should support |
| --- | --- |
| Architecture | Boundaries, current or target topology, component responsibilities, interactions, invariants, failure semantics, constraints, and evolution triggers |
| Implementation plan | Goals and non-goals, phases and dependencies, tracked status, acceptance gates, verification, rollback conditions, and definition of done |
| Runbook | Preconditions and safety checks, ordered operations, expected signals, failure handling, rollback, and escalation |
| ADR | Context, decision, alternatives considered, trade-offs, consequences, status, and superseding decision |
| Investigation | Question, known constraints, evidence, candidate explanations or options, conclusion, uncertainty, and follow-up work |

Treat this table as decision concerns rather than mandatory section names; omit
concerns that do not apply.

## Choose Lists By Meaning

| Syntax | Use when | Do not use merely because |
| --- | --- | --- |
| `- [ ]` / `- [x]` | The document owns an actionable, independently verifiable completion state | An action is mentioned or a procedure has not run yet |
| `1.` | Order, dependency, priority, or later reference by step number matters | The items happen to be actions |
| `-` | Items are peers and reordering them does not change meaning | The section contains multiple lines |

- Write each checkbox as one verifiable outcome (never combining unrelated
  actions whose completion can diverge). Mark `[x]` only when supported by
  repository, command, or runtime evidence, keeping partial items `[ ]` with
  completed/remaining detail (or split into independent verifiable checkboxes).
  Keep one list meaning per nesting level, and renumber sequential steps when
  readers may cite step numbers.

## Make Evidence And Examples Usable

- Use exact repository-relative paths, symbols, config keys, API fields,
  commands, and observable signals, validating links/anchors after moves. Tag
  fenced code blocks with a language (noting runnable vs illustrative/pseudocode
  when ambiguous), include prerequisites/cwd/expected signals for runnable
  commands without sensitive payloads, and use one term per concept (explaining
  non-obvious abbreviations on first use and preserving exact identifiers).
- Use tables for structured comparisons and diagrams only when clearer than
  prose, keeping names, boundaries, current-vs-target status, and omitted
  failure/transaction notes aligned with the text.

## Keep Documents Consistent

- When a plan changes, update its summary, task state, ordered steps,
  dependencies, acceptance criteria, verification, rollback, and completion
  definition wherever they are affected.
- Keep heading hierarchy coherent and remove stale instructions or examples
  when the underlying contract changes. Preserve historical detail only when
  it supports audit, migration, rollback, or an explicit decision record.
