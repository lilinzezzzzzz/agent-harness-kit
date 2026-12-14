# Git Remote Base Resolution

Use this shared rule whenever a git skill accepts, infers, reviews against, drafts against, or checks out from a base branch or base ref.

## Default Resolution

- Apply this rule to all specified base branches, not just `dev`.
- Treat an unqualified base branch name such as `dev`, `main`, `master`, or `release/1.0` as a remote branch by default. Resolve it to the corresponding remote-tracking ref `<remote>/<branch>`, for example `dev` -> `origin/dev`.
- Use `origin` as the default remote when it exists. If `origin` is absent and exactly one remote exists, use that remote. If multiple non-`origin` remotes exist, ask which remote to use.
- If the user provides a full remote-tracking ref such as `origin/main` or `upstream/release/1.0`, use that remote and branch. Parse the first path component as the remote and fetch the remaining branch name.
- For an unqualified branch with slashes such as `release/1.0`, do not treat the first path component as a remote unless it is a configured git remote.
- Use a local ref only when the user explicitly asks for local branch state or provides a full local ref such as `refs/heads/main`.
- Never silently fall back to a same-name local branch when the remote-tracking ref is missing or ambiguous.

## Freshness

- The default base for remote-tracking refs is the latest remote base, not the local cached state.
- For a remote branch, use [fetch-remote-base.sh](fetch-remote-base.sh) from this shared directory. Run `bash "<shared-dir>/fetch-remote-base.sh" origin refs/heads/dev` with the verified remote and full branch ref. Check the exit status before using the returned SHA. Local refs and explicit commits do not need this step.
- Pin comparisons to the verified SHA. Restricted refspecs can leave tracking refs stale. The helper skips updates to symbolic refs, unverifiable destinations and refs outside `refs/remotes/`. If the helper is unavailable, fetch only that full ref with `--refmap=` to avoid updating local branches, capture `FETCH_HEAD^{commit}` immediately and match it to the exact branch returned by `git ls-remote --refs`. A mismatch or missing ref blocks freshness claims.
- If fetch is skipped, blocked, or fails, pause steps that require a verified remote base and report the freshness limitation. Continue independent authorized preparation, subject to the calling workflow's explicit gates.
- Use a cached remote-tracking ref only with explicit user approval; reuse approval that remains applicable, and state that the cached ref may not match the latest remote branch.

## Reporting

- State the exact base ref used, for example `origin/dev`.
- State whether the base ref is `remote-tracking`, `local`, or another explicit ref.
- For a fetched remote branch, report the remote, branch and fetched SHA. If the local tracking ref differs or is absent, disclose that and do not describe it as updated.
- For an explicit downgrade, state `fetch: degraded` or `base_freshness: local-cached`, and say the ref may not match the latest remote branch.
