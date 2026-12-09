# Python Rules

Follow the repository's Python version, environment, dependency, framework,
typing, and test conventions, subject to the explicit rules below.

Use [PEP 8](https://peps.python.org/pep-0008/) for style details not specified
here. Explicit formatting rules take precedence over repository formatter
settings for generated code.

## Environment And Dependencies

- Use the repository's supported Python versions and pinning mechanism. For
  greenfield work, use Python 3.11 or newer, pin it in project configuration,
  and prefer `uv` with `pyproject.toml`.
- Use the repository's environment and dependency tool. When it uses `uv`,
  prefer `uv run ...` over bare `python`, `pip`, `pytest`, `ruff`, or
  type-checker commands.
- In `uv` projects, use `uv sync` to materialize the environment,
  `uv add`/`uv remove` for dependencies, and `uv lock` when only lock metadata
  requires refresh. Inspect `pyproject.toml` and `uv.lock` for unrelated churn.
- Avoid unrelated upgrades. Verify package, API, and version details from
  installed metadata or current primary documentation when they matter.

## Types And Data Models

- Default to meaningful, precise type annotations in new or materially changed
  function and method signatures and data-model fields, including known
  container element and key/value types. Annotate other attributes and locals
  only when this clarifies intent beyond type inference.
- Use `Any` deliberately for dynamic values or when a more precise type adds
  little value, not merely to fill annotation slots. Validate or narrow it when
  runtime correctness, security, persistence, or a public contract depends on
  the value.
- For nullable annotations in Python 3.10+ code, write `T | None`. Do not
  introduce `typing.Optional`, `Optional[T]`, or `Union[T, None]`; preserve
  them only when required by an established Python <3.10 compatibility
  constraint or when an out-of-scope legacy file must remain stylistically
  consistent.
- Use built-in generics, and on Python 3.9+ import collection ABCs (including
  `Callable`) from `collections.abc` rather than `typing` (keep `typing` for
  `Any`, `Literal`, `Protocol`, and `TypedDict`, or older-version compatibility).
  For inputs, choose the weakest `collections.abc` contract supporting the
  required operations (`Iterable`, `Sized`, `Container`, `Collection`,
  `Sequence`, `Mapping`, `Set`, or `Mutable*`), using `list`/`dict`/`set` when
  concrete behavior or ownership is part of the contract. Require a stronger
  contract than `Iterable[T]` or materialize explicitly for repeated traversal
  or storage. See the
  [collection ABC definitions](https://docs.python.org/3/library/collections.abc.html#collections-abstract-base-classes).
- Annotate `@contextmanager` generators with `Generator[T, None, None]` and
  `@asynccontextmanager` generators with `AsyncGenerator[T, None]` (from
  `collections.abc` on 3.9+, spelling out type parameters for Python 3.11–3.12),
  not deprecated `Iterator`/`AsyncIterator` overloads. Use
  `AbstractContextManager[T]` or `AbstractAsyncContextManager[T]` from
  `contextlib` for ordinary factories returning a context manager, and keep
  `Iterator`/`AsyncIterator` for normal iteration.
- Use `TypedDict` for a mapping-shaped contract, `dataclass` for a plain data
  carrier, and Pydantic v2 models for validated I/O. Do not use a runtime model
  for a local internal record without validation needs.
- Use `Enum`/`StrEnum` when values need runtime identity, shared behavior,
  validation, or stable wire/persistence semantics. Use `Literal` for narrow
  type-only choices, overloads, and discriminated tags.
- Make optionality, ownership, mutability, units, time zones, and serialization
  behavior explicit at boundaries.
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

- Keep short, readable calls on one line. For generated multiline calls,
  function definitions, and list/tuple/set/dict literals, use hanging
  indentation: put no items on the opening line, indent by four spaces from the
  statement or expression base, place one item per line with a trailing comma
  (recursively for nested expressions, but never in comprehensions or generator
  expressions), and align the closing delimiter on its own line (keeping
  `-> ReturnType:` after `)`). Do not vertically align under the first item.
- Follow PEP 8 naming (`snake_case`, `CapWords`, `UPPER_SNAKE_CASE`), operator
  spacing, and blank-line conventions while preserving names required by
  existing public contracts or external schemas.

## Design And Imports

- Prefer simple module functions and concrete classes. Introduce a small,
  consumer-owned `Protocol` for multiple implementations or a boundary test
  seam, and `ABC` only when nominal inheritance or shared implementation is
  required. Inherit a `Protocol` explicitly when it lives in a neutral layer
  without creating a cycle; keep structural conformance across ownership
  boundaries.
- Keep explicit imports at module level (grouped as standard library,
  third-party, local) without wildcards. Use a local import only for a proven
  cycle, optional dependency, startup-cost boundary, or framework registration
  constraint, keeping the reason clear.
- Prefer keyword arguments when they clarify call sites while preserving public
  call compatibility. Never use mutable parameter defaults: default to `None`
  (or a sentinel when `None` is valid) and allocate inside the function, or use
  `field(default_factory=...)` on dataclasses.
- Introduce a parameter object only when values form a cohesive concept shared
  across call sites, not merely to reduce argument count or shorten a call.

## Errors, Resources, And Async

- Raise built-in exceptions for programming and value-contract errors. Use a
  small domain exception hierarchy only when callers need stable business
  handling; do not use exception strings as programmatic error codes.
- Catch the specific exceptions the operation can handle. When translating
  an exception, use `raise DomainError(...) from exc` to preserve its cause
  and add context at ownership boundaries. Catch `Exception` only at a
  boundary that must handle otherwise unexpected failures and explicitly
  propagates or reports failure; do not merely log and continue or return a
  false success. Do not use bare `except:`.
- Manage files, streams, clients, sessions, transactions, tasks, and temporary
  resources with context managers or explicit lifecycle ownership.
- In projects that support async coroutines, prefer AnyIO for structured
  concurrency and task groups, HTTPX for HTTP clients, and
  `anyio.to_thread.run_sync` for unavoidable blocking I/O in async paths.
  Apply this preference to new or materially changed code while preserving
  compatibility and keeping unrelated migrations out of scope. Propagate
  cancellation and bound concurrency and resource use.
- Cancelling a task waiting for a worker thread does not stop the thread.
  AnyIO shields that wait from cancellation by default; `abandon_on_cancel=True`
  allows the waiting task to be cancelled while the thread continues running.
  For blocking operations with external side effects, define underlying I/O
  timeouts, cooperative cancellation where supported, and resource ownership
  through completion. See [AnyIO's thread cancellation behavior](https://anyio.readthedocs.io/en/stable/threads.html#running-a-function-in-a-worker-thread).

## Frameworks And Persistence

- For greenfield services and persistence, prefer FastAPI (explicit
  request/response models, `Depends`, stable error envelope), Pydantic v2
  (preserving established v1 compatibility unless migrating), SQLAlchemy 2.x
  (typed models, queries, and session patterns), and Alembic (or the
  repository's migration tool as source of truth); do not add unused frameworks.
- Separate transport validation, dependency injection, ORM/session ownership,
  and domain logic enough to test core behavior without a live framework stack.

## Documentation And Verification

- Document public contracts and non-obvious invariants; comments should explain
  why, ownership, and edge behavior rather than syntax, defaulting to Chinese
  when the repository establishes no prose language. Follow
  [PEP 257](https://peps.python.org/pep-0257/) for docstrings, covering
  parameter/return semantics, side effects, and raised exceptions not apparent
  from the signature without repeating types or obvious names.
- Use the repository's test, lint, and type-check setup (preferring pytest and
  Ruff plus a type checker for greenfield work), mocking only at external I/O
  or ownership boundaries, and select checks per `workflow/verification.md`.
- Use a formatter only when it preserves the explicit formatting rules above.
  Report remaining formatter conflicts without changing project configuration or
  suppressing diagnostics; any other diagnostic suppression needs a narrow,
  documented reason.
