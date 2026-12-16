# Test Effectiveness Review Checklist

Pick a plausible wrong implementation for a material invariant. For a fix, start with the original failure. Follow the same input through both implementations. Which assertion would fail for the intended reason? If both would pass, identify the smallest change that distinguishes them.

## Exercise the Behavior

- Does the selected test reach the affected entry point and branch? Choose inputs that separate competing rules, sources or identities. Equal defaults can hide a swapped source.
- Do fixtures and mocks leave the decision under review intact? A mock that supplies the expected decision can bypass the defect. Identify what remains untested across the mocked boundary.

## Observe the Difference

- Do assertions check the contracted result at the affected consumer? A correct intermediate value can still be lost during persistence, serialization or later processing.
- On error or pause, would the test catch false success, unintended progress or lost recovery state? On resume or retry, check the resulting state and effects.
- Could the return value stay correct while an effect is missing, repeated or applied to the wrong target? Check order, count and scope where they matter. Would the assertions detect a change to a relationship that should survive the operation?

Preserve valid assertions when recommending changes. Prefer the smallest discriminating case over mirroring implementation steps. Review is read-only by default. Reasoning through a faulty variant requires neither editing the implementation nor installing mutation-testing tools. Report a test failure as observed only if it ran and failed for the stated reason.
