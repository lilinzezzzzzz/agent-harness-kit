# Python Rules

Preserve the supported runtime, framework and test runner. Enforce the
typing, formatting and error-handling standards below even in legacy code
you change. Keep unrelated cleanup outside the task.

## Environment And Dependencies

- Use the repository's Python version, pinning, and environment tool; avoid
  unrelated upgrades and verify version-sensitive package details from
  installed metadata or primary docs. For greenfield work, prefer Python 3.11+
  with `uv` and `pyproject.toml`. Keep an existing compatible environment
  manager. A tool preference alone does not justify migrating a project.
- In `uv` projects, run tools via `uv run ...` (not bare `python`/`pip`/`pytest`/`ruff`),
  manage environments and packages with `uv sync`, `uv add`/`uv remove`, and
  `uv lock`, and inspect `pyproject.toml` and `uv.lock` for unrelated churn.

## Types And Data Models

- Annotate new or materially changed signatures and data-model fields precisely
  (including container element/key/value types); annotate locals only when
  type inference is unclear. Use `Any` deliberately for genuinely dynamic
  values and validate or narrow it at correctness, security, persistence, or
  public-contract boundaries.
- On Python 3.10+, write `T | None` rather than `Optional` or `Union[T, None]`,
  preserving legacy forms only for `<3.10` compatibility or out-of-scope
  stylistic consistency.
- Use built-in generics and import collection ABCs (including `Callable`) from
  `collections.abc` on 3.9+ (keeping `typing` for `Any`, `Literal`, `Protocol`,
  `TypedDict`, or legacy compatibility). Accept the weakest `collections.abc`
  input contract needed (using `list`/`dict`/`set` when concrete mutation or
  ownership is part of the contract), and require stronger than `Iterable[T]`
  or materialize explicitly before repeated traversal or storage.
- Annotate `@contextmanager` with `Generator[T, None, None]` and
  `@asynccontextmanager` with `AsyncGenerator[T, None]` (from
  `collections.abc` on 3.9+, spelling out type parameters on 3.11–3.12), not
  `Iterator`/`AsyncIterator`. Use `contextlib.AbstractContextManager[T]` or
  `AbstractAsyncContextManager[T]` for factories returning context managers.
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
- Narrow every optional value before passing it to a non-optional boundary. If
  several optional variables describe one valid state, guard all values used by
  that state together; do not rely on an earlier assignment or another
  variable's non-null check to narrow them implicitly. Prefer an early guard:
  `if path is None or section is None: continue`. When the values must always
  co-exist, model them as one object or a discriminated state instead of
  parallel optional variables.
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
- Prefer [HTTPX2](https://pypi.org/project/httpx2/) for new Python HTTP
  clients. Use the `httpx2` package and import, with `httpx2.AsyncClient`
  for async requests. Reuse a compatible existing client when switching
  would impose material integration costs.
- Prefer AnyIO task groups for structured concurrency and
  `anyio.to_thread.run_sync` for unavoidable blocking I/O in async paths.
- Cancelling a task waiting for a worker thread does not stop the thread.
  AnyIO shields that wait from cancellation by default; `abandon_on_cancel=True`
  allows the waiting task to be cancelled while the thread continues running.
  For blocking operations with external side effects, define underlying I/O
  timeouts, cooperative cancellation where supported, and resource ownership
  through completion. See [AnyIO's thread cancellation behavior](https://anyio.readthedocs.io/en/stable/threads.html#running-a-function-in-a-worker-thread).

## Framework Preferences And Persistence Boundaries

- For greenfield services and persistence, prefer FastAPI (explicit
  request/response models, `Depends`, stable error envelope), Pydantic v2
  (preserving established v1 compatibility unless migrating), SQLAlchemy 2.x
  (typed models, queries, and session patterns), and Alembic (or the
  repository's migration tool as source of truth); do not add unused frameworks.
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
