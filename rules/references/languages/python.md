# Python Rules

Preserve the supported runtime, framework and test runner. Enforce the
typing, formatting and error-handling standards below even in legacy code
you change. Keep unrelated cleanup outside the task.

## Environment And Dependencies

- Preserve the project's Python version, pins and compatible environment
  manager. Avoid unrelated upgrades. Verify version-sensitive details from
  installed metadata or primary docs. For greenfield work, prefer Python 3.11+
  with `uv` and `pyproject.toml`.
- In `uv` projects, run tools via `uv run` and manage environments, dependencies
  and locks with `uv`. Check `pyproject.toml` and `uv.lock` for unrelated churn.

## Types And Data Models

- Annotate new or materially changed signatures and data-model fields precisely
  (including container element/key/value types); annotate locals only when
  type inference is unclear. Use `Any` deliberately for genuinely dynamic
  values and validate or narrow it at correctness, security, persistence, or
  public-contract boundaries.
- Use `T | None` on Python 3.10+. Keep legacy forms for older targets or
  untouched code. On 3.9+, use built-in generics and import collection ABCs
  (including `Callable` and generator types) from `collections.abc`.
- Accept the weakest input contract that suffices. Use concrete containers
  when the contract requires them, including for mutation or ownership.
  For repeated traversal or storage, require more than `Iterable[T]` or
  materialize explicitly.
- Annotate `@contextmanager` and `@asynccontextmanager` with
  `Generator[T, None, None]` and `AsyncGenerator[T, None]` respectively.
  For factories returning context managers, use `contextlib`'s
  `AbstractContextManager[T]` or `AbstractAsyncContextManager[T]`.
- Choose data models by semantics and existing contracts. Prefer `dict[K, V]`
  for dynamic keys, `TypedDict` for fixed fields requiring mapping semantics,
  and `dataclass` for internal records and value objects. Consider `NamedTuple`
  for tuple semantics such as positional unpacking, and Pydantic v2 for I/O
  requiring runtime validation.
- When dynamic keys encode variants and complicate overloads or generics,
  consider fixed fields or discriminated unions while preserving precise types.
- Separate internal models from serialized formats only when clearer invariants
  or independent evolution justify conversion and maintenance costs.
- Prefer `Enum`/`StrEnum` for runtime or persisted identity and `Literal` for
  narrow type-only tags or overloads.
  Make optionality, ownership, mutability, units, time zones, and serialization
  explicit at boundaries.
- Narrow every optional value before non-optional use. Guard related values
  together, preferably early. Do not infer one variable's presence from
  another's. Model inseparable values as one object or a discriminated state.
- Use `assert value is not None` only after an established invariant. Do not
  use `cast`, `# type: ignore`, or a redundant annotation merely to suppress a
  Pylance/type-checker error; correct the control flow or data model instead.

## Formatting And Naming

Use [PEP 8](https://peps.python.org/pep-0008/) for unspecified details.
Explicit formatting rules take precedence over local formatter settings.

- Keep short, readable calls on one line. For generated multiline calls,
  function definitions, and list/tuple/set/dict literals, use hanging
  indentation: put no items on the opening line, indent by four spaces from the
  statement or expression base, place one item per line with a trailing comma
  (recursively for nested expressions, but never in comprehensions or generator
  expressions), and align the closing delimiter on its own line (keeping
  `-> ReturnType:` after `)`). Do not vertically align under the first item.
- Enforce PEP 8 naming (`snake_case`, `CapWords`, `UPPER_SNAKE_CASE`), operator
  spacing, and blank-line conventions on new or touched symbols even if
  surrounding code is inconsistent, preserving names required by existing
  public contracts or external schemas.

## Design And Imports

- Prefer simple module functions and concrete classes. Introduce a small,
  consumer-owned `Protocol` for multiple implementations or a test seam (and
  `ABC` only for nominal inheritance or shared implementation); inherit a
  neutral-layer `Protocol` explicitly when acyclic, keeping structural
  conformance across ownership boundaries.
- Keep explicit module-level imports (standard library, third-party, local)
  without wildcards; use local imports only for a clear cycle, optional
  dependency, startup-cost, or framework-registration constraint.
- Prefer keyword arguments when they clarify call sites while preserving public
  call compatibility. Never use mutable parameter defaults: default to `None`
  (or a sentinel when `None` is valid) and allocate inside, or use
  `field(default_factory=...)` on dataclasses.
- Introduce a parameter object only for a cohesive concept shared across call
  sites, not merely to shorten argument lists.

## Errors, Resources, And Async

- Use built-in exceptions for programming/value-contract errors and a small
  domain hierarchy only when callers branch programmatically (never string
  matching). Catch specific recoverable exceptions, chain translations with
  `raise DomainError(...) from exc`, and catch `Exception` only at top-level
  boundaries that propagate or report failure—never use bare `except:` or
  merely log-and-continue / return false success.
- Manage I/O, sessions, transactions, tasks, and temporary resources with
  context managers or explicit lifecycle ownership.
- Keep blocking I/O off the event loop, propagate cancellation and bound
  concurrency, timeouts and resource use regardless of the library.
- Prefer [HTTPX2](https://pypi.org/project/httpx2/) (`httpx2` package and import)
  for new HTTP clients, using its async client for async requests. Reuse a
  compatible existing client when switching has material integration costs.
- Prefer AnyIO task groups for structured concurrency and AnyIO worker threads
  for unavoidable blocking I/O in async paths.
- Cancelling a wait does not stop a running worker thread. For blocking work
  with external side effects, set underlying I/O timeouts, use cooperative
  cancellation where supported and retain resource ownership through completion.

## Framework Preferences And Persistence Boundaries

- For new services and persistence, prefer FastAPI with explicit request and
  response models, dependency injection and stable error envelopes. Prefer
  Pydantic v2 for validation, SQLAlchemy 2.x with typed models, queries and
  sessions, and Alembic for migrations. Add only needed frameworks. Preserve
  existing Pydantic v1 contracts and migration tooling unless migrating.
- Separate transport validation, dependency injection, ORM/session ownership,
  and domain logic enough to test core behavior without a live framework stack.

## Documentation And Verification

- Document public contracts and non-obvious invariants in Chinese prose unless
  the user specifies another language (keeping code identifiers and established
  technical terms in English): comments should explain
  why, ownership, and edge behavior rather than syntax, and
  [PEP 257](https://peps.python.org/pep-0257/) docstrings should cover
  non-obvious semantics, side effects, and raised exceptions without repeating
  types or obvious names.
- Use the repository's test, lint, and type-check setup (preferring pytest and
  Ruff plus a type checker for greenfield work), mocking only at external I/O
  or ownership boundaries, and select checks per `workflow/verification.md`.
- Use a formatter only when it preserves the explicit formatting rules above.
  Report remaining formatter conflicts without changing project configuration or
  suppressing diagnostics; any other diagnostic suppression needs a narrow,
  documented reason.
