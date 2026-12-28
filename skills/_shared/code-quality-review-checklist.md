# Code Quality Review Checklist

Assess only the selected implementation and its direct effects. Use the
questions that expose a concrete maintenance cost. Respect the user's standards
and verified contracts. When they conflict, identify the dependent consumer
or enforced gate and look for a compatible boundary fix. Avoid propagating
legacy defects or treating preferences and size metrics as requirements.

## 1. Control Flow and State

- Do deep nesting, repeated conditions, scattered special cases, or distant state mutations make supported execution paths hard to follow?
- Are flags, mutable variables, intermediate results, and separately tracked states necessary, or can they diverge from information already available?
- Would guard clauses, explicit preconditions, or merging equivalent branches make the flow clearer? Preserve condition precedence, mutual exclusion, evaluation order, and side effects.

## 2. Responsibilities and Abstraction

- Does a function, class, or module combine unrelated responsibilities that change for different business reasons?
- Which caller, responsibility, invariant or interface justifies each layer, wrapper or extension point? Could a simpler design meet the same need?
- Prefer simple single-use logic inline. Keep or extract a named boundary when it clarifies intent, isolates a responsibility, enforces an invariant or satisfies an interface.

## 3. Naming and Expression

- Do names convey business meaning, the nature of the data, operation results, and side effects? Identify ambiguous names, excessive abbreviations, unclear boolean semantics, or names that disagree with behavior.
- Do dense one-liners, complex comprehensions, implicit conversions, or clever constructs hide decisions or failure paths? Prefer a straightforward expression when it makes the logic easier to follow.
- Do comments explain necessary context, constraints, and reasons, and do they still match the code?

## 4. Duplication and Consistency

- Does duplicated logic encode the same business rule and need to evolve together? Identify a concrete change that would require synchronized edits and could be missed before recommending consolidation.
- Are apparently similar blocks different business rules or likely to evolve independently? Preserve their boundaries when sharing would introduce coupling or extra switches.
- Are repeated calculations, redundant conversions, unnecessary wrappers, or confirmed unused code adding cost without a purpose? Do not assume repeated operations are equivalent when their timing, inputs, or side effects differ.

## 5. Dependencies and Cost of Change

- Are inputs, outputs, dependencies, and side effects explicit enough to understand the behavior at the relevant boundary?
- Does the path depend on hidden global state, call order, or implicit initialization?
- Do cycles couple initialization or prevent independent use? Do business rules depend on another layer's implementation details?
- Does a broad interface expose internal structures or require unrelated data? Which callers would need to change if the implementation changed?
- Who can mutate shared objects? Can one component silently change another's inputs or make write order significant?
- For a representative business change, which locations must be understood and edited together? Where could an update be missed or a fault become hard to locate?
- Can important logic be understood and verified independently? If verification is difficult, identify the responsibility or dependency causing it rather than treating testability alone as proof of a design defect.

## Assess a Proposed Improvement

- Compare the concrete maintenance benefit with added indirection, coupling, migration work, and behavior risk. A local adjustment should be the default; a larger refactor needs a clear benefit and conditions under which it is worthwhile.
- When usage or equivalence is uncertain, identify the missing evidence and the smallest check needed to support removal or merging.
