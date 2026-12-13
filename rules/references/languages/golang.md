# Go Rules

Use these rules for Go work. Respect the repository's Go version, module
layout, build tags, code generation, and toolchain, while enforcing the
package, error, and concurrency standards below over low-quality local habits.

## Tooling And Modules

- Do not upgrade the `go` or `toolchain` directive or broad dependency sets
  unless the task requires it. Prefer the standard library and existing
  dependencies; assess maintenance, license, security, and transitive cost
  before adding one.
- Use Go commands such as `go get`, `go mod edit`, and `go mod tidy` for module
  metadata. Run `go mod tidy` only when imports, dependencies, or tool metadata
  changed, then inspect `go.mod` and `go.sum` for unrelated churn.
- Never commit temporary local `replace` directives, workspace paths, proxy
  overrides, or credentials. Preserve intentional repository-owned replaces.
- Format changed files with `gofmt` and use the repository's established
  import, lint, generation, and test commands.

## Packages, APIs, And Ownership

- Keep packages cohesive and acyclic with domain names (placing narrow helpers
  near consumers where practical). Prefer simple functions and concrete
  types. Multiple implementations, a test seam or a meaningful ownership
  boundary can justify a small consumer-side interface. Choose generics for
  proven type-safe reuse with minimal constraints.
- Make zero values useful when practical; constructors should establish
  invariants or dependencies rather than mirroring struct literals.
- Use pointer receivers for mutation, identity, large values, or sync
  primitives and value receivers for small immutable values, keeping method
  sets consistent. Never copy values after use when they hold a mutex,
  `sync.Once`, atomic, or other no-copy resource, and make slice, map, buffer,
  and pointer ownership explicit (copying mutable data when retention or
  encapsulation requires it).
- Avoid mutable package-level state and hidden `init` side effects unless
  intrinsic to the package and testable.

## Errors And Control Flow

- Handle meaningful errors explicitly (discarding with `_` only when failure is
  impossible or intentionally irrelevant for a clear reason). Wrap context with
  `%w`, branch with `errors.Is`/`errors.As` (not string matching), expose
  sentinel or typed errors only for programmatic callers, keep error strings
  lowercase, and avoid duplicate log-and-return across non-owning layers.
- Reserve `panic` for unrecoverable programmer/init invariants, and keep the
  happy path shallow with early returns without sacrificing cleanup or
  state-transition clarity.

## Context, Resources, And Concurrency

- Pass `context.Context` first as `ctx` for I/O or blocking calls (never stored
  in structs, `nil`, or replaced mid-path with `context.Background`). Propagate
  deadlines/cancellation, call every created cancel function, and register
  cleanup only after successful acquisition.
- Give every goroutine an owner, bounded creation, and termination/cancellation
  path, waiting for completion unless detachment is an explicit lifecycle
  contract. The sending owner normally closes a channel; choose channels for
  ownership transfer/coordination and mutexes/atomics for shared memory when
  clearer, protecting shared state, propagating concurrent errors, and avoiding
  sleep-based sync, leaked timers, unbounded fan-out, or uncancelable sends.

## Documentation And Verification

- Document exported contracts, ownership, invariants, concurrency, and
  surprising behavior in Chinese prose unless the user specifies another
  language, keeping identifiers and established terms in English.
- Use the standard `testing` package and existing helpers; use table-driven
  tests only when they improve clarity, keeping tests deterministic and
  parallel-safe.
- Select checks per `workflow/verification.md`: run targeted package tests for
  executable changes, static/artifact checks for non-executable edits, and
  broader tests, `go vet`, `-race`, or vulnerability scans only when concrete
  failure modes or explicit user requests require them and tooling supports
  them.
