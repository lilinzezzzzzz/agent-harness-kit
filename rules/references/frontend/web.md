# Frontend Web Rules

Use these rules for browser interfaces and their behavior, including HTML/CSS,
components, client state, and browser rendering. Follow the project's framework,
design system, and browser support policy. JavaScript and TypeScript code also
uses `languages/javascript-typescript.md`; plain HTML/CSS changes do not load
language rules merely because the project contains scripts.

## Project Structure And Component Boundaries

- Inspect neighboring pages, routing, styling, and data access first; reuse the
  established component library, design tokens, form helpers, and query tools
  rather than introducing a second stack for a local feature.
- Keep components cohesive and data flow explicit, avoiding both monolithic
  pages and pass-through wrapper layers without a clear responsibility.
- Purely local calculations and offline business logic follow the project
  architecture and do not require a backend merely because they are business
  logic; share or mirror client validation for feedback where appropriate.
- Respect server/client rendering boundaries when the framework has them.
  Avoid browser APIs during server execution and request-specific data in
  shared module state. Keep initial rendering consistent across hydration;
  do not switch rendering strategy or suppress hydration errors as a shortcut.

## State, Requests, And Contracts

- Distinguish local interaction state, navigation or URL state, server data,
  and editable drafts. Use the existing owner for each; avoid duplicating
  derived data or introducing a global store for a local interaction.
- Give requests and caches keys that include all relevant identity, tenant,
  filter, sort, and pagination inputs. Prevent stale responses from replacing
  results for a newer selection. Clear or partition private cached data when
  user or tenant context changes.
- Match actual request, response, error, pagination, and serialization
  contracts. Reuse generated clients and their source-of-truth workflow when
  present; do not hand-edit generated output or invent fields to complete UI.
  Load `backend/api-route-design.md` when endpoint contracts are affected, and
  backend or database rules only when their behavior is materially involved.
- Account for loading, empty, error, success, and refreshing states as relevant
  to the feature. Distinguish empty results from failed requests; preserve
  useful existing data and user input where appropriate.
- For writes, make pending, success, and failure visible and guard duplicate
  submission. Automatic retries require safe operation semantics. Optimistic
  updates need rollback or reconciliation; invalidate or update affected
  cached views after success. Do not claim a cancelled request undid a write.

## Forms And Interaction

- Use semantic controls with labels, instructions, and actionable validation
  feedback. Preserve input on recoverable failure and move or announce errors
  in a way users can discover.
- Support keyboard use, logical focus order, visible focus, and appropriate
  focus management for dialogs and navigation. Prefer native semantics and
  established accessible primitives; adding ARIA alone does not implement
  keyboard behavior. See the
  [W3C form labeling guide](https://www.w3.org/WAI/tutorials/forms/labels/).
- Keep controls and navigation honest: a visible action must perform its
  stated function or clearly communicate its unavailable state. Use project
  confirmation patterns for destructive product actions, scaled to impact.
- Do not rely solely on color, hover, animation, or pointer input to convey
  essential information or expose required actions. Respect reduced-motion
  preferences when adding motion.

## Layout, Styling, And Compatibility

- Follow existing spacing, typography, colors, and component states with scoped
  selectors and design variables; avoid global overrides or specificity
  escalation for local fixes.
- Support relevant narrow and wide viewports, long text, empty states,
  validation errors, and zoom without hiding essential content or introducing
  overflow to fit one screenshot.
- Select features and fallbacks from project browser/device targets, checking
  official documentation for version-sensitive APIs ([MDN Baseline](https://developer.mozilla.org/en-US/docs/Glossary/Baseline/Compatibility)
  summarizes support without replacing project targets or device/accessibility
  testing). Resolve material support gaps first rather than targeting only the
  newest browser or adding unspecified legacy polyfills.

## Browser Security And Privacy

- Treat browser code, public environment variables, source maps, and bundled
  assets as user-accessible. Keep secrets and tamper-resistant authorization or
  shared-state invariants on a trusted server; browser checks and hidden
  controls do not enforce access rights.
- Render untrusted content as text by default. When rich HTML is required,
  use the established sanitization boundary; do not bypass escaping or trust
  raw HTML merely because it came from an API or model.
- Follow the application's session design. Do not introduce authentication
  tokens or session identifiers in localStorage or sessionStorage. Account
  for JavaScript access, cookie protections, and CSRF in the chosen design;
  existing auth changes require compatibility and access-control review rather
  than an incidental migration. See the
  [OWASP HTML5 security guide](https://cheatsheetseries.owasp.org/cheatsheets/HTML5_Security_Cheat_Sheet.html)
  and [session management guide](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).
- Avoid sensitive values in URLs, analytics, console output, and client-side
  persistence. Treat cross-window messages and redirects as trust boundaries
  when used, validating origins and allowed destinations.

## Performance And Verification

- Diagnose the affected path before adding memoization, caching, virtualized
  lists, or code splitting. Consider request waterfalls, bundle and asset
  sizes, rendering work, and layout shifts; preserve correctness and usability
  when optimizing. Do not equate fewer renders with measured improvement.
- Apply `workflow/verification.md`, exercising relevant state transitions and
  API failures (fully mocked data does not establish backend integration) and
  selecting end-to-end tests for material user journeys and integration risks.
- For changed layout or interaction, inspect the rendered page at relevant
  viewports and exercise affected behavior (including keyboard access and
  focus); a build or screenshot alone does not prove interactions work. Report
  what was checked and what remains unverified if browser validation is
  unavailable.
