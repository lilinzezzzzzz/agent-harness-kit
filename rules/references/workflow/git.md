# Git Workflow Rules

Use these rules for Git workspace safety, repository history, and remote state.
Read-only status, diff, log, and show commands are safe discovery; mutation
must remain within the user's requested workflow.

## Workspace Safety

- Inspect `git status --short`, the relevant staged/unstaged diff, current
  branch, and required refs before staging, committing, switching,
  pulling, cherry-picking, merging, rebasing, reverting, resetting, stashing,
  tagging, or pushing.
- Do not stage, stash, reformat, discard, or include unrelated work. If changes
  overlap, adapt around them or explain the concrete conflict.
- Do not use destructive reset, clean, checkout/restore, broad removal,
  history rewrite, or force push without explicit authorization and a stated
  recovery path. Prefer `git revert` for reversing published commits.
- Use non-interactive commands where practical; never bypass hooks or branch
  protection merely to make an operation succeed unless explicitly approved.

## Branches And Refs

- Unless the user specifies a branch name or prefix, use a semantic prefix
  (`feature/`, `bugfix/`, `hotfix/`, `docs/`, `refactor/`, `test/`, `ci/`,
  `chore/`, `release/`) matching the task's dominant intent (inspecting
  the real diff for existing changes, or naming from the requested task before
  work starts; reserve `refactor/` for behavior-preserving changes and keep
  feature/fix prefixes when docs or tests are supporting work).
- Validate new branch names against existing refs, reusing only a branch owned
  by the current task without resetting or overwriting unrelated branches.
- Resolve the default branch only when needed, from user input, repository
  config/docs, or remote symbolic HEAD—never assume `main` or `master`, and ask
  when ambiguity alters the target. For PR review or drafting,
  resolve unqualified base names (`main`, `master`, `dev`) to up-to-date
  remote-tracking refs and report the resolved ref.

## Fetch, Pull, And Upstreams

- Do not inherit base-branch tracking on a new task branch; set upstream only
  from an established publication/tracking target (configuring upstream does
  not authorize push).
- Fetch only when fresh remote evidence matters and permissions/scope allow
  (missing current upstream or default branch does not block fetching an
  explicit remote/ref); never imply a local tracking ref is current without
  evidence.
- Before integrating fetched changes, inspect branch, dirty workspace,
  upstream, and divergence; prefer `fetch` plus explicit fast-forward
  (`pull --ff-only` when no local commits exist), rebase, or merge per user
  choice—never pull from an inferred remote, while detached without a
  plan, or by autostashing/stashing/discarding/resolving conflicts on the
  user's behalf.

## Cherry-Pick

- Before cherry-pick, verify the destination branch, ordered commit list,
  source refs, workspace state, and whether any commit or equivalent patch is
  already present.
- Preserve the requested commit order. Do not cherry-pick a merge commit without
  an explicit mainline-parent decision, and do not silently skip an empty or
  duplicate commit without establishing why it is empty.
- On conflict, inspect the affected paths and operation state before resolving,
  continuing, skipping, or aborting. Preserve unrelated work and do not choose
  a semantic resolution from conflict markers alone.
- After completion, inspect the resulting commits and diff, verify required
  artifacts, and run checks appropriate to the transplanted behavior. Report
  original and new commit IDs when cherry-pick created new commits.

## Commit Messages

- Follow explicit user commit-message conventions; when none is specified,
  prefer [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/)
  as a workflow choice rather than a specification mandate.
- Format Conventional Commits as `<type>[scope][!]: <description>` with a noun
  type (`feat` for features, `fix` for bug fixes; other types are allowed and
  common lists are not closed enums) and a short description after `: `.
  Separate optional free-form body and `token: value` / `token #value` footers
  with blank lines (hyphenating whitespace in footer tokens except
  `BREAKING CHANGE`).
- Mark breaking changes of any type with `!` (also describing the break in the
  title), an uppercase `BREAKING CHANGE:` / `BREAKING-CHANGE:` footer, or both.
- Treat language, lowercase types, imperative mood, trailing punctuation, and
  length limits as writing style choices rather than specification
  rules; apart from uppercase breaking-change tokens, do not reject tokens
  solely for casing, and preserve code identifiers as written.

## Commits And Remote Actions

- Commit, cherry-pick, pull, push, tag, merge or open/update a PR/MR only
  within the requested scope. An invoked workflow defines the steps.
  Each restricted action still needs authorization covering its actual target.
- Base message drafts on the user-designated diff or range (defaulting to the
  staged diff); drafting does not authorize staging or committing. Before
  commit, verify the staged file list and diff for unrelated changes, secrets,
  generated noise, and incomplete required artifacts so the message matches the
  final staged scope.
- When staging is included and authorized for a clear scope, stage only those
  changes and re-inspect the staged diff without pausing merely because nothing
  was initially staged; otherwise do not auto-select files to stage.
- Respect existing local Git signing configuration and do not amend commits
  without explicit direction. Before push, verify the destination remote,
  branch, and upstream; when force push is approved, prefer `--force-with-lease`
  and confirm the expected remote ref.
- Remote branch deletion requires approval for the specific push destination,
  branch ref and full commit ID. Bind deletion to that approved value using
  an explicit lease. Never replace it with a fresh value or an unconditional
  delete on failure. Recheck ambiguous results before any retry.
