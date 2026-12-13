# JavaScript And TypeScript Rules

Use these rules for JavaScript and TypeScript in browsers, server runtimes,
build tools, and scripts. Browser UI concerns belong to `application/web-ui.md`;
server-only or script work does not load that reference automatically.

## Project And Tooling

- Establish the runtime, supported versions, package manager, workspace layout,
  module system, and existing build, lint, type-check, and test commands from
  repository configuration. Preserve the lockfile and use its owning package
  manager; do not create a competing lockfile or mix installation tools.
- When a project requires Node.js and has no version-management scheme, prefer
  nvm with a project-level `.nvmrc` for local development where the platform
  and shell support it ([nvm `.nvmrc` docs](https://github.com/nvm-sh/nvm#nvmrc));
  never add Node.js, nvm, or `.nvmrc` to projects that do not require Node.js.
  Before Node-dependent installs, builds, or tests, verify and activate the
  required version in the execution environment, surfacing any conflicting
  version declarations before choosing one. Preserve existing version managers
  and CI/container configuration without migrating tooling or upgrading Node.js
  for nvm; if nvm is unavailable or unsuitable, use a project-compatible
  mechanism or compliant runtime, or report the missing version prerequisite
  rather than forcing tool installs or shell changes.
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
