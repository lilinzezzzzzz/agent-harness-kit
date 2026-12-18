# JavaScript And TypeScript Rules

Use these rules for JavaScript and TypeScript in browsers, server runtimes,
build tools, and scripts. Browser UI concerns belong to `application/web-ui.md`;
server-only or script work does not load that reference automatically.

## Project And Tooling

- Establish the runtime, supported versions, package manager, workspace layout,
  module system, and existing build, lint, type-check, and test commands from
  repository configuration. Preserve the lockfile and use its owning package
  manager; do not create a competing lockfile or mix installation tools.
- Preserve existing version managers, CI and container setup. For each tool
  the project needs without an established manager, prefer globally installed
  [mise](https://mise.jdx.dev/lang/node.html) locally for Node.js and pnpm.
  Reuse native declarations such as `.nvmrc` or `.node-version` for Node.js
  and `package.json`'s `packageManager` for pnpm. When configuring versions,
  supplement with project-level `mise.toml` only for unmet needs. Avoid
  duplicate pins, upgrades and changes to global defaults for one project.
- Surface conflicting requirements before selecting versions. Before
  installs, builds or tests, activate and verify the runtime and package
  manager in the execution environment. If mise is unavailable, unsuitable
  or ignores a declaration, use a compatible mechanism or existing compliant
  tools. Report missing prerequisites without forcing installs or shell
  changes. Never introduce Node.js or pnpm solely to follow this preference.
- Respect existing language mode (JS versus TS), module boundaries
  (ESM/CommonJS), compiler/lint tooling, and dependency sets without
  unrequested migrations, broad upgrades, or weakened checks—while enforcing
  the type, boundary, and async safety rules below even if neighboring code is
  lax. Prefer platform capabilities and existing packages; assess runtime
  support, maintenance, security, transitive cost, and bundle impact before
  adding dependencies via the project package manager.
- Respect package exports and server/browser boundaries, keeping server-only
  code, secrets, and incompatible dependencies out of client bundles.
  Framework-supported imports that compile to remote-call references are
  allowed when verified against framework docs, server execution boundaries,
  and emitted client artifacts (e.g., React Server Functions). Avoid module-init
  I/O and mutable global state.

## Types And Data Boundaries

- Model valid states and public contracts with simple/discriminated unions and
  explicit narrowing rather than heavy generic machinery.
- Parse or validate untrusted external values (`unknown`) at the owning
  boundary—type annotations, assertions, and generated client types provide no
  runtime validation. Reuse project validators when they enforce the actual
  contract. Avoid redundant validation inside a trusted boundary. Keep any
  unavoidable interop cast narrow and justified at the boundary rather than
  introducing `any`, non-null assertions, or suppressions.
- Preserve contract distinctions among absent, `undefined`, `null`, empty, `0`,
  and `false` (avoiding truthiness filtering or turning omitted fields into
  explicit updates), and keep wire serialization explicit for dates/time zones,
  >53-bit integers, decimals, and non-JSON values.

## Async Work, Errors, And Ownership

- Await or return caller-owned promises; give background tasks, timers,
  listeners, streams, and requests an explicit owner, rejection handling, and
  cleanup/cancellation path (noting that cancelling a client request does not
  prove server rollback).
- Preserve error causes, distinguish cancellation from operational failure, and
  never mask failures as empty successes. Bound concurrent fan-out (promise
  aggregation neither cancels siblings nor makes writes atomic) and copy only
  at mutation ownership boundaries.

## Verification And Documentation

- Follow `workflow/verification.md` and repository commands. Type-checking,
  transpilation, bundling, and runtime tests establish different properties;
  do not claim one passed merely because another did.
- Exercise changed runtime boundaries, rejection paths, nullable inputs, and
  cleanup with existing test tools, and check official documentation for
  version-sensitive runtime, compiler, or package behavior.
