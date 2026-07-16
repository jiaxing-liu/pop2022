# OFL-UI-001 — Product design system and responsive compositions specification

## Goal

Freeze a high-quality, accessible and scientifically honest visual/product
contract for the OpenFusionLab main site and Equilibrium Explorer before any
production page is implemented.  Deliver reusable design tokens, representative
data/state fixtures, code-native high-fidelity compositions at desktop/tablet/
mobile/zoom widths, deterministic rendered evidence and an adversarial visual
review that M11 can implement without guessing.

## Context and baseline

- Base branch/ref: `main` at `local-service-v1-accepted`, commit
  `2a5a8df7fd55a1716975adc7bbe99407cb97d1fb`.
- Frozen Kernel/service contracts: `python-kernel-contract-v1-accepted` and
  `local-service-v1-accepted`; API preview is non-equilibrium, exact work is an
  asynchronous bounded job, and browser code performs no science.
- Frozen physics: COCOS 3, `psi=Phi_p/(2*pi)`, no extra `2*pi`, `(NZ,NR)` arrays,
  R-fastest GEQDSK disk order, signed PF currents and existing exact-X Q hold.
- Product guidance: `docs/UI_DESIGN_AND_VALIDATION.md`,
  `docs/ADVERSARIAL_REVIEW_PROTOCOL.md`, `docs/TOOL_AND_SKILL_POLICY.md` and M10
  in `docs/PROGRAM_EXECUTION_PLAN.md`.
- Original POP sources, accepted scientific artifacts and canonical gfile are
  read-only; compositions consume copies/derived presentation fixtures only.

## Scope

In scope:

- Information architecture and content hierarchy for public home/model/guide/
  formats pages and the protected Equilibrium Explorer.
- A production design language: semantic colors, typography, numerical notation,
  spacing, radii, borders, elevation, grid, density, focus, motion and chart
  grammar with light theme as the frozen first-release theme.
- Components and variants for navigation, case selector, parameter/control
  groups, value+unit+range fields, coil-current rows, state badges, job progress,
  plot/legend/controls, diagnostics, warnings/errors, provenance and downloads.
- High-fidelity static compositions for a public landing page and Explorer at
  1440 px desktop, 1024 px tablet, 390 px mobile and 720 px reflow representing
  200% zoom of the desktop information hierarchy.
- Representative truth states: pristine, edited/non-equilibrium preview,
  queued, running/cancellable, exact success, success-with-warning,
  non-converged, topology changed, validation error, origin offline, version
  mismatch, stale result and download/integrity failure.
- Representative scientific content: the one Kernel-v1-qualified symmetric
  canonical case, negative/scientific-notation currents, long precision,
  multiple X points and a non-square `(Z,R)` grid.  Other paper reproductions
  may be documented but cannot appear as selectable exact-compute cases until a
  later Kernel contract qualifies them.
- WCAG 2.2 AA annotations, keyboard/focus order, touch targets, reduced-motion
  behavior, chart non-color cues, text alternatives and deterministic contrast/
  overflow/screenshot validation.
- Design evidence and a detached read-only aesthetic/accessibility/scientific-
  truth review followed by repair/re-review.

Out of scope:

- Production React/Vue/Next/Vite application code, reusable runtime components,
  API integration, authentication UI behavior, IndexedDB, import/export/ZIP,
  live solving, analytics, Cloudflare Pages/Tunnel/DNS or any external write.
- Any scientific computation, TypeScript/WASM/Pyodide solver, field resampling,
  sign/unit conversion or GEQDSK generation in the browser.
- A second visual theme, marketing illustration, animation beyond annotated
  reduced-motion-safe microtransition rules, or personal-name branding.
- Modification of M1–M9 contracts, solver outputs, original POP files or service
  deployment defaults.

## Requirements and constraints

### Product character and hierarchy

- The product must read as a calm precision instrument with editorial craft,
  not a generic admin dashboard, neon tokamak poster or dense spreadsheet.
- Hierarchy is fixed: model/truth/solve status; R-Z geometry; inputs and frozen
  conventions; diagnostics; export/provenance.  Visual polish may never hide a
  warning, unit, failed topology, stale result or non-exportable preview.
- Public pages explain what is computed, assumptions/limits and data formats
  without requiring authentication.  Protected compute is a finite-capacity
  beta and must show campus-origin offline honestly.

### Design system

- `design/tokens.json` is the repository source of truth and uses semantic names,
  not component-specific hex values.  Every composition style maps to a token.
- Typography uses a humanist sans for prose/UI and a tabular mono face for
  quantities, signed currents, exponents, hashes and residuals.  Fonts must have
  auditable open licenses and deterministic fallbacks; no runtime third-party
  font request is allowed.
- Minimum body size is 16 CSS px; dense table text is at least 13 px with 18 px
  line height.  Numeric minus is unmistakable, `e` notation aligns tabularly and
  symbols/units are never conveyed by tooltip alone.
- Primary controls have at least 44 by 44 CSS px touch targets.  Focus ring is
  at least 2 px, not clipped, and distinguishable from selection/validation.
- Chart roles include flux family, LCFS, matching surface, magnetic axis,
  X point, PF coil polarity, baseline/preview/exact, hover/focus and invalid data.
  Every critical distinction uses color plus line/marker/label semantics.
- Spatial equilibrium plots preserve equal R/Z physical aspect; axes, units,
  orientation and legend remain visible at all accepted viewports.

### Interaction/state contract

- Preview is always labelled `Frozen-source preview` and `Not an equilibrium`;
  it cannot expose a GEQDSK/export-success action.
- Exact actions distinguish queued, running, cancelling, cancelled, timed out,
  interrupted, scientific failure and success.  Old geometry remains visibly
  stale while edited inputs or a newer job exist.
- Non-converged/topology-change/version/integrity failures use an error title,
  plain-language consequence, preserved diagnostics and a recovery action;
  they never render a green/success badge or active equilibrium download.
- Success repeats result ID, model, solver/Kernel/service versions, timestamp,
  units/conventions, residual/rank/condition summary and warning count near the
  plot.  Artifact actions bind to that same result ID.
- Mobile disclosure may collapse secondary diagnostics but never removes model
  truth, solve state, units, warnings, result identity or export eligibility.

### Evidence format

- Code-native composition source lives only under `design/prototype/` and has no
  network/API/scientific behavior.  It is a disposable design source, not M11
  product implementation.
- Deterministic screenshots are produced from fixture state IDs under
  `design/evidence/screenshots/`; timestamps/cursors/animations are fixed.
- Machine checks verify token completeness, contrast, semantic state coverage,
  viewport overflow, accessible names/landmarks/focus order and exact screenshot
  dimensions.  Human review still inspects every baseline.
- If a callable Figma tool becomes available, variables/components/pages must be
  generated incrementally from the same repository tokens and screenshot-
  reconciled.  A Figma file is evidence, never the sole source or acceptance.

## Physics/numerical contract

This is design-only, but scientific meaning is an explicit display contract.

- Governing definitions and assumptions: no equation is evaluated; all numbers
  are fixed fixture copies derived from accepted result/API schemas.
- Units and normalization: fixture values retain their explicit normalized or SI
  unit labels.  The view never guesses or converts units.
- Coordinate/flux/current/field signs and COCOS: COCOS 3 and signed values pass
  through; negative current is never normalized to an unsigned magnitude.
- `2*pi` convention: convention copy states `psi=Phi_p/(2*pi)`; no arithmetic.
- Array axes and ordering: plot annotation says R horizontal/Z vertical and
  consumes non-square `(Z,R)` metadata without reshape logic.
- Success and failure semantics: only exact qualified success can be styled as an
  equilibrium/exportable result; preview and every failure remain ineligible.
- Independent validation path A: compare every scientific fixture field/label
  with accepted Kernel/API response schemas and expected output metadata.
- Independent validation path B: mutation tests change truth/export/warning/
  sign/stale/version states and require the composition/status contract to fail.

## Design contract

- User journeys: learn model; open an example; edit PF currents and inspect an
  instant non-equilibrium preview; authenticate/request exact; monitor/cancel;
  compare before/after; inspect diagnostics/provenance; download only qualified
  artifacts; recover from offline/version/failure states.
- Design-system source and tokens: repository JSON plus documented open-font/
  icon provenance; light neutral editorial canvas with high-contrast scientific
  plot and restrained semantic accents.
- Required component/data states: all states in Scope, plus disabled/read-only,
  hover/focus/pressed, long localized labels, empty lists and loading skeletons.
- Target viewports and zoom: 1440x1024, 1024x1366, 390x844, and 720x900 reflow
  representing 200% zoom; no horizontal document scroll.
- WCAG target and keyboard behavior: WCAG 2.2 AA; logical landmark/tab order,
  visible focus, skip link, keyboard plot-control parity, 44 px targets,
  reduced-motion and screen-reader summaries for plots/status.
- Visual and aesthetic validation: token/contrast checks, pinned Chromium
  screenshots, pixel diff after stabilization, manual hierarchy/rhythm/density/
  legibility audit and detached review using the UI attack pack.

## Capabilities considered

| Skill/plugin/tool | Decision | Reason | Version/source if installed |
|---|---|---|---|
| `openfusionlab-delivery` | used | Required specification/review/acceptance loop | repository skill |
| `figma-use` | unavailable in active session | Official skill installed, but no `use_figma`/Figma MCP tool is callable; cannot claim use | `openai/skills` main `49f948faa9258a0c61caceaf225e179651397431`, Apache-2.0 files |
| `figma-create-new-file` | unavailable in active session | Installed for a later callable Figma session; no account/file write is attempted now | same official source |
| `figma-generate-design` | unavailable in active session | Preferred full-screen workflow once its MCP is exposed | same official source |
| `figma-create-design-system-rules` | unavailable in active session | Preferred token/rule synchronization once callable | same official source |
| `figma-implement-design` | skipped | M10 freezes design evidence; production implementation is M11 | same official source |
| Opendesign | unavailable | No exact trustworthy package/tool appeared in official catalogue or active tools; similarly named software is not substituted | not installed |
| Code-native HTML/CSS/SVG composition | used fallback | Auditable, deterministic design source when Figma MCP is unavailable; strictly outside product app | repository-only |
| Playwright Chromium | planned development-only | Deterministic viewport and screenshot evidence; install only after spec gate | pinned in design package |
| axe-core | planned development-only | Automated accessibility smoke paired with manual review | pinned in design package |
| `imagegen` | skipped | No bespoke raster illustration is necessary; charts/UI primitives must remain code-native | installed system skill |

## Risks and mitigations

| Risk | Impact | Mitigation/evidence |
|---|---|---|
| Polished preview looks like equilibrium | scientifically false user conclusion/export | immutable truth labels, mutation tests and adversarial hierarchy review |
| Generic dashboard density | weak identity and hard scanning | editorial grid, plot-first hierarchy, limited elevation/accent and human aesthetic rubric |
| Color-only plot/status semantics | inaccessible/wrong curve reading | line style, marker, label and text summaries plus contrast checks |
| Long values/negative currents overflow | lost sign/unit/result identity | real extreme fixtures, tabular mono, responsive wrapping and overflow tests |
| Mobile hides failure/provenance | false success or untraceable output | invariant mobile truth/status/unit/result requirements and screenshots |
| Static mockup drifts from implementable layout | M11 guesswork/rework | tokenized responsive HTML/CSS source and pinned rendered evidence |
| Tool claim without callable Figma | unverifiable design provenance | record unavailable status; never claim Figma artifact until MCP evidence exists |
| Design prototype becomes second app | scope/maintenance duplication | no API, build runtime, scientific logic, persistence or production routing; M11 starts separately |

## Done when

- [ ] Information architecture, user journeys, scientific content rules and
  component/state matrix are versioned and internally consistent.
- [ ] Repository tokens cover color/type/space/grid/radius/border/elevation/
  focus/motion/chart roles and pass schema/reference/contrast checks.
- [ ] Deterministic representative fixtures cover every required data, solve,
  failure, long-number, negative-current, multiple-X and non-square-grid state.
- [ ] High-fidelity home and Explorer compositions render at all four target
  viewports without document overflow, clipped truth/status/units or missing
  accessible names/landmarks.
- [ ] Preview, exact success, warning, non-converged, topology, offline, stale,
  version and artifact-integrity screenshots are human-inspected and hashed.
- [ ] Automated contrast/accessibility/structure/screenshot tests pass and
  manual keyboard/focus/200%-reflow/reduced-motion notes are recorded.
- [ ] Detached review attacks scientific truth hierarchy, aesthetics, density,
  contrast, focus, localization, extreme values and mobile disclosure; all
  Critical/Major findings are repaired and re-reviewed.
- [ ] Original checksums and canonical gfile remain unchanged; no M11 product
  app, API integration, browser Kernel or external deployment state is started.

## Decisions needed

None.  Lack of a callable Figma MCP affects only the design-source tool, not the
frozen product contract; code-native deterministic evidence is the approved
fallback.  If Figma becomes callable later, it must consume these tokens rather
than silently redefining the design.
