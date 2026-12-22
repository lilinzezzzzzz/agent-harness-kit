# Local Git Snapshots

Work from the repository root. Preserve the real index and working tree. Local inspection needs no remote base, fetch, staging or stash. Report an empty scope without switching scopes. For a feedback request, still verify the reported behavior where evidence permits.

## Final Working Tree

Use the pinned starting commit for an incremental review or the current `HEAD` for all uncommitted changes. Record the current HEAD separately. Before the first commit, compare the final files with the empty tree.

- Use `git --no-optional-locks diff --no-ext-diff --no-textconv <start-sha> --` for tracked changes. Include non-ignored untracked paths from `git ls-files --others --exclude-standard -z`. Before declaring the scope empty, check staged, unstaged and untracked state even when the net diff is empty.
- Compare each path once against its starting content. A staged deletion followed by an untracked recreation at the same path can be a modification or no change. When local edits cancel staged changes, report the empty final delta separately from any concrete risk in the index. Never attribute an index-only defect to the final files.
- Check `git ls-files --unmerged`. Identify unresolved paths as gaps in the final result and review the remaining paths without resolving conflicts.
- For working-tree endpoints, capture a digest of the tracked diff with `--binary` and a manifest of untracked paths, file types and content hashes (hash link targets without following symlinks). Record a compact identifier covering both. Disclose unreadable inputs or identification limits.

If a conclusion depends on the index, also identify and recheck its state separately (e.g. a tree ID from a temporary copy of the index). The final working-tree digest can stay unchanged when staging changes.

## Staged Only

- Review only the delta from `HEAD` to the index using `git diff --cached`. Record HEAD or its absence and the index identity as above. On an unborn branch, review the staged additions against the empty tree.
- If the index has no staged changes, report that and stop; do not expand to the branch or workspace. If it contains unresolved merge entries, report that the staged artifact is not ready for review; do not resolve conflicts or change the index.
- Read staged file content from the index, for example with `git show :path/to/file`, and compare with `HEAD` where relevant. A file can contain both staged and unstaged edits; do not substitute its working-tree content for its staged version. Exclude unstaged and untracked changes from the artifact.
- Inspect relevant callers, tests, and configuration as context, using the index version when available. Tie findings to the staged delta rather than unrelated existing defects.

## Unstaged Only

- Review the index-to-working-tree delta from the repository root using `git --no-optional-locks diff --no-ext-diff --no-textconv --`. Include non-ignored untracked files as additions using `git ls-files --others --exclude-standard -z` and their working-tree content. Staged-only changes and ignored untracked files are outside this scope. This works without `HEAD` on an unborn branch.
- For a partially staged file, use the index version as the baseline and the working-tree version as the result. Tie findings to the unstaged hunks or untracked additions. Use surrounding code, including staged content, as context where it affects a finding.
- Detect unresolved index entries with `git ls-files --unmerged`. Report those paths as coverage gaps because they lack a single index baseline. Review the remaining in-scope changes without resolving conflicts. If there are no eligible changes, report that and stop.
- Apply the working-tree identification rules above to this index-relative diff. Working-tree tests can exercise staged changes too.
