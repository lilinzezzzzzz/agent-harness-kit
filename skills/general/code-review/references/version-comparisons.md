# Version Comparisons

Use the pinned inputs for the selected mode. Keep the verdict tied to the requested change. Inspect relevant upstream behavior even when the two sides touch different files.

## Branch Compatibility

1. Let B be the merge base, T the verified target and S the source commit. Cover all of B → S within any explicit focus. If T advanced, inventory B → T for changes to the contracts S defines, consumes or assumes. Check both directions, including new target callers of source changes. Trace shared state, migrations, defaults, registration and deployment order where relevant.
2. For each material interaction, compare the two tips independently with their expected combination. Try a concrete input under the combined contract. A clean textual merge can still change behavior. A target-only defect needs an evidenced dependency or increased impact to belong in this review.
3. Where feasible, exercise a clean combined snapshot in an isolated temporary directory. For example, in an isolated repository containing the pinned commits, use a supported `git merge-tree --write-tree <T> <S>`, check its exit status and inspect the resulting tree before testing. This writes objects. Do not merge into the user's checkout, change refs, stage, switch branches, create a linked worktree or resolve conflicts to run a review.
4. Keep a conflict distinct from a proven runtime defect. If the result depends on a resolution, merge strategy, ambiguous merge base or unavailable inputs, report the gap and continue independent checks. Distinguish static analysis, tests of a tip and tests of a simulated combination. Revisit the affected comparisons if either tip moves.

## Incremental Attribution

Keep the actual old and new endpoints O and N. Compare their final content directly, including outstanding local edits when selected. Check ancestry and intervening merges before attributing differences. Apply the following only where relevant.

| History | Evidence to use |
| --- | --- |
| Linear additions on the same base | Inspect O → N and the final behavior across all intervening commits. |
| Amend or squash | Compare final trees and the old and new feature changes against their respective bases. Changed commit IDs or counts alone establish no behavior change. |
| Rebase or changed base | Recover the historical fork point from the old review or MR version and establish the new one separately. Compare old-base → O, new-base → N, and the two bases. Keep upstream-only changes separate. Check how even an unchanged patch now interacts with new dependencies. |
| Target merged into source | Inspect both parents and the actual merge result. Separate imported changes from manual resolutions, dropped edits and new interactions. An ancestry check or first-parent diff alone cannot do this. |

For rewritten series, `git range-diff <old-base>..<old-tip> <new-base>..<new-tip>` may help match patches. Verify correspondence against the actual files and behavior, including merge resolutions and any local overlay outside the two commit ranges.

Do not infer old bases from today's target alone. If attribution is uncertain, report what the endpoints prove, identify the missing evidence and ask only if it affects the requested scope. Offer a full branch review when the increment cannot be reconstructed. Never substitute one silently.
