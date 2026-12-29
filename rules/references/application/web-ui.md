# Frontend Web Rules

Use these rules for browser interfaces and their behavior, including HTML/CSS,
components, client state, and browser rendering. Reuse the project's framework,
design system, and browser support policy while enforcing the state,
accessibility, and security floors below even when neighboring UI code cuts
corners. JavaScript and TypeScript code also uses
`languages/javascript-typescript.md`; plain HTML/CSS changes do not load
language rules merely because the project contains scripts.

## Project Structure And Component Boundaries

- Check affected pages, routing, styling and data access. Prefer existing
  components, tokens, form helpers and query tools when they meet interaction,
  accessibility and data requirements. Correct gaps locally without imposing
  a second stack or reproducing inaccessible patterns for consistency.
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
  Apply `application/http-api.md` when endpoint contracts are affected.
  Consuming a stable API alone does not require service or database rules.
- Account for loading, empty, error, success, and refreshing states as relevant
  to the feature. Distinguish empty results from failed requests; preserve
  useful existing data and user input where appropriate.
- For writes, make pending, success, and failure visible and guard duplicate
  submission. Automatic retries require safe operation semantics. Optimistic
  updates need rollback or reconciliation; invalidate or update affected
  cached views after success. Do not claim a cancelled request undid a write.

## Forms And Interaction

- Use semantic controls with associated labels, instructions, and discoverable
  validation errors while preserving recoverable user input.
- Support logical focus order, visible focus, keyboard operation, and dialog/nav
  focus management with native semantics or accessible primitives (ARIA alone
  does not add keyboard behavior). Keep controls and navigation honest (a
  visible action must perform its stated function or clearly show its
  unavailable state, with confirmation for destructive product actions scaled
  to impact). Do not rely solely on color, hover, motion, or pointer input, and
  respect `prefers-reduced-motion`.

## Visual Design And Information Hierarchy

- Base visual decisions on the product's purpose, audience, content and
  primary tasks. Preserve established branding, typography and interaction
  patterns. When design choices are delegated, choose a direction suited to
  the product instead of defaulting to a generic landing page or dashboard.
- Establish a clear reading order across the page and within sections. Use
  type size, weight, spacing, contrast and placement to distinguish primary
  content and actions from supporting information. Keep secondary text
  readable and avoid giving everything equal emphasis. Emphasize key values
  when central to the task and align comparable numbers for easy scanning.
- Match layout and information density to the task. Use lists, tables,
  sections or cards to clarify relationships. Avoid forcing unrelated content
  into equal-sized cards, nesting cards unnecessarily or repeating borders.
  Show navigation hierarchy through grouping, indentation or other
  consistent cues.
- Use consistent spacing and alignment to express relationships. When
  spacing signals grouping, prefer smaller gaps within groups than between
  them. Provide sufficient padding and use whitespace deliberately.
  Without an established spacing scale, consider 4, 8, 12, 16, 24, 32
  and 48 CSS pixels or equivalent units as starting points.
- Keep shapes, corner radii, icon sizes, stroke weights and icon-to-text
  spacing consistent across comparable components. Adapt radii to component
  size and account for the gap between nested edges when choosing inner
  radii. Avoid defaulting to pill shapes for every button and label.
- Use color, elevation and decoration deliberately. Avoid defaulting to
  blue-purple gradients, glow effects, heavy shadows or colored backgrounds
  behind every icon.
- Prefer real, representative content. Do not present invented metrics,
  endorsements, capabilities or business claims as real. Clearly identify
  sample content in prototypes and demos where it could be mistaken for
  real data.
- Avoid filler content, redundant headings, unnecessary summaries and
  promotional sections added merely to fill space.

## Layout, Styling, And Compatibility

- Reuse scoped selectors and design tokens; avoid global overrides or
  specificity escalation for local fixes. Support narrow/wide viewports, long
  text, empty/error states, and zoom without clipping or overflow.
- Match project browser/device targets (verifying version-sensitive APIs in
  official docs rather than assuming the newest browser or adding unrequested
  legacy polyfills).

## Browser Security And Privacy

- Treat browser code, public env vars, source maps, and bundles as
  user-accessible: enforce secrets, tamper-resistant authorization, and shared
  invariants on a trusted server rather than via client checks or hidden UI.
- Render untrusted data (including API or model output) as text by default,
  using the established sanitization boundary when rich HTML is required.
- Follow the application's session design. Do not introduce authentication
  tokens or session identifiers in `localStorage` or `sessionStorage`; account
  for JS access, cookie protections, and CSRF, and review compatibility and
  access control before changing existing auth.
- Keep sensitive values out of URLs, analytics, logs, and client storage, and
  validate origins/destinations across `postMessage` and redirect boundaries.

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
  For visual changes, check affected aspects of hierarchy, alignment,
  spacing, legibility and design consistency using representative content
  and states.
- For a reported visual regression, compare the affected state before and
  after under equivalent conditions where feasible. For transient problems,
  exercise the sequence (e.g. refresh during editing) and inspect the actual
  transition. Use a recording when useful and available. A still frame
  cannot establish focus order, timing or recovery.
