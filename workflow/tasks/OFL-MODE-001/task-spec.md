# OFL-MODE-001 — Two-mode Equilibrium Explorer specification

## Goal

Extend the accepted Equilibrium Explorer into one coherent scientific
instrument with two explicitly different workflows:

1. **PF current response** keeps the accepted `symmetric_baseline` current-domain
   contract, frozen-source preview and qualified exact free-boundary solve.
2. **Target shape design** lets a user choose a paper-reproduction preset, edit
   the Solov'ev source/shape constraints and PF filament locations, and submit a
   controlled `forward` job to the same server-side Python Kernel.

The UI must expose magnetic-axis, X-point and PF-coil coordinates numerically
and geometrically. It must never imply that target-design outputs have the
free-boundary or GEQDSK qualification of the accepted current-response mode.

## Baseline and evidence identity

- Branch: `codex/two-mode-equilibrium-explorer`.
- Base ref: `b4fb70d6ef23f50fe4fe66b4035445553817394c`.
- Accepted architecture: one server-side Python scientific Kernel; React is a
  thin transport, validation, visualization and local-data client.
- Figma design evidence:
  `https://www.figma.com/design/lGpKXJV786RujFreVfBMei`
  (`OpenFusionLab Equilibrium Explorer — Two Modes`).
- Frozen conventions remain COCOS 3, `psi=Phi_p/(2*pi)`, no extra `2*pi`,
  signed PF currents and in-memory grid order `(NZ,NR)`.
- Original POP sources, checksum manifest, accepted reference outputs and the
  canonical gfile remain read-only.

## Scope

### In scope

- A mode switch whose labels and status language make the two mathematical
  problems unmistakable.
- Current-response mode parity with the accepted production behavior, plus
  numeric magnetic-axis/X-point tables, PF group/filament geometry, polarity,
  and close-plasma versus machine-overview plot views.
- Target-design presets derived only from tracked cases:
  `symmetric_baseline`, `symmetric_high_elongation`,
  `asymmetric_baseline`, and `nonunit_triangularity`.
- Editable finite fields for `a_hat`, `b_hat`, magnetic-axis coordinates,
  supported X points, midplane constraints where the selected family uses
  them, and PF filament `R_hat`/`Z_hat` positions.
- A strict server-owned allowlist/range/shape validator that reconstructs a
  complete trusted case and rejects unknown keys, changed discretization,
  changed solver controls, changed symmetry/group topology, nonfinite values,
  invalid radii, inconsistent symmetric pairs and unsupported geometry.
- An asynchronous `forward` job through the existing service worker and Kernel
  `forward` operation. No scientific calculation is added to TypeScript.
- Target output: coefficients, axis, X points, LCFS, matching surface and
  points, PF filament positions and solved currents, normalized observables,
  residual/rank/condition diagnostics and the returned `(Z,R)` flux grid.
- Target-design truth labels: numerically validated paper-forward result,
  **not** qualified current response, **not** exact free-boundary continuation,
  and GEQDSK export blocked.
- Responsive desktop/tablet/mobile/reflow UI, keyboard operation, accessible
  plot summaries, non-color markers and visible units/signs.
- Figma variables/components/screens generated from or reconciled with the
  repository design tokens; Figma is evidence, not the implementation source
  of truth.
- Unit, contract, service, job, plot, browser, accessibility and visual
  regressions, followed by detached adversarial review and repair.

### Out of scope

- A browser scientific solver, TypeScript/WASM/Pyodide port or second Kernel.
- Arbitrary uploaded Python cases or arbitrary JSON forwarded to the Kernel.
- General free-boundary solving outside the accepted current domain.
- GEQDSK export for target-design jobs, Q-profile claims for those jobs, or
  promotion of paper reproductions to the accepted exact current-response
  capability.
- Registration, multi-user account management, cloud database, collaboration,
  analytics or server-side case history. Existing single-user authentication
  and browser-local history remain the product boundary.
- Changes to equations, normalization, signs, COCOS, `2*pi`, source checksums,
  accepted current-domain certificate or canonical output.
- DNS or production deployment; those are a successor gated task after this
  implementation is accepted.

## User and scientific contract

### PF current response mode

- Only `symmetric_baseline` is selectable and labelled **qualified**.
- Axis and X coordinates are outputs; PF filament positions are visible but
  read-only. Signed grouped currents remain the inputs.
- Preview remains `Frozen-source preview — not an equilibrium` and export is
  blocked. Only a successful accepted exact job is labelled a qualified
  equilibrium and can open the verified data workspace.
- No current is clipped. Coupled-domain rejection remains fail closed.

### Target shape design mode

- The preset selector enumerates the four tracked paper-reproduction inputs.
- The selected family controls which constraints are editable:
  symmetric/triangular cases retain `Z_axis=0` and a mirrored lower X point;
  the asymmetric case exposes the two independent X points used by the source
  input. Fields fixed by the family are shown read-only with a reason.
- The browser sends a compact design request containing preset identity and
  editable values. The service verifies the preset SHA-256 and reconstructs the
  trusted full forward case; it never accepts filesystem paths.
- PF filament pairs/groups retain the preset's topology and IDs. Coordinates
  may change only within explicit normalized bounds and remain outside a
  protected plasma-design envelope; paired current/group semantics cannot be
  changed.
- The result is an equilibrium for the paper-forward matching model only. It is
  labelled `forward_design_validated`, carries its residual/rank/condition
  evidence, and has `geqdsk_export_allowed=false`.
- A failed coefficient solve, contour/topology check, matching solve, rank/
  condition gate, nonfinite output or schema mismatch publishes no current
  result. A prior result, if retained, is visibly stale.

## API and persistence contract

- `/v1/capabilities` adds a versioned `target_design` capability containing
  preset summaries, editable-field metadata, ranges, family constraints,
  preset content hashes and truth/export policy.
- `POST /v1/jobs` admits `operation="forward"` after authentication, CSRF,
  request-size, idempotency, owner-quota and target-design validation.
- `ServiceJobV1.kind` adds `forward`; database migration preserves all existing
  job rows and tightens no previously accepted meaning.
- The worker child calls only the Kernel CLI/facade. The service does not import
  solver internals for computation.
- Forward artifacts are Kernel-generated and hash-manifested. The initial UI
  exposes result JSON/CSV/NPZ only when their descriptor and bytes pass existing
  integrity checks; GEQDSK stays absent/blocked.
- Existing browser-local history remains local. No server account registration
  or durable user data is introduced.

## Design contract

- Visual character remains a calm precision instrument: editorial neutral
  canvas, high-contrast field plot, restrained blue/cyan action accent, amber
  warning and red failure.
- The mode switch appears before all mode-specific controls and includes a
  one-sentence mathematical consequence.
- Desktop uses a control rail, central plot workspace and diagnostic rail.
  Mobile order is truth, mode/case, primary action, plot, critical coordinates,
  controls, diagnostics and data.
- Plot controls provide **Plasma detail**, **Machine overview** and **Reset**.
  Both preserve equal R/Z physical aspect. The overview includes every returned
  PF filament; detail may clip them only while explicitly stating that fact.
- Magnetic axis uses a labelled cross, X points labelled crosses, LCFS a solid
  heavy line, matching surface a dashed line, and coils labelled circles whose
  plus/minus polarity is encoded by marker and text as well as color.
- Coordinate tables repeat exact numeric values, unit/normalization and whether
  the value is an input or output. Inputs provide number controls with visible
  validation; drag-only editing is not required for this release.
- WCAG 2.2 AA, 44 px targets, visible focus, reduced-motion support, logical
  keyboard order, screen-reader status regions and no horizontal document
  scroll at 1440x1024, 1024x1366, 390x844 and 720x900 reflow.
- Figma pages include Foundations, Components, Current response desktop,
  Target design desktop and Target design mobile. Repository tests and rendered
  browser captures remain the acceptance authority.

## Validation and adversarial attacks

- Server allowlist mutation tests: unknown keys, booleans-as-numbers, NaN/Inf,
  changed grid/solver/family/group topology, bad preset hashes, symmetric-pair
  drift, coils in the protected plasma envelope and extreme coordinates.
- Contract tests compare a server forward job with a direct Kernel request and
  assert identical request SHA/result payload semantics.
- Four preset smoke/regression tests check success, expected family, axis/X
  count, coefficient/matching gates and finite non-square grids.
- Plot tests use an intentionally asymmetric non-square grid and fixed physical
  points to detect `(R,Z)` transposition, wrong aspect and hidden off-window
  coils.
- UI truth mutations must fail if a target-design result gains GEQDSK export,
  if a preview is called an equilibrium, if stale results look current, or if
  input/output coordinate roles are reversed.
- Browser tests cover mode switching, preset switching, valid submission,
  validation failure, queued/running/cancel/failure/success, axis/X/PF tables,
  overview/detail views, keyboard flow, 200% reflow and mobile disclosure.
- Detached review attacks shared Python/browser validation assumptions,
  topology/symmetry loopholes, job-kind confusion, artifact eligibility,
  coordinate mapping, coil signs, long values, offline states, aesthetics and
  accessibility. Review does not repair its own findings.
- Original checksums, accepted gfile SHA-256 and single-Kernel architecture are
  rechecked at implementation, repair and acceptance gates.

## Capabilities considered

| Capability | Decision | Evidence/reason |
|---|---|---|
| `openfusionlab-delivery` | used | required task manifest and spec/implement/review/fix/accept loop |
| Figma plugin connector | used | authenticated as `fusim1`; dedicated Draft file created |
| `figma-create-new-file` | used | created the isolated design evidence file |
| `figma-use` + `figma-generate-design` | planned/used during design | incremental variables/components/screens and visual validation |
| Existing repository design tokens | used | code remains the implementation source of truth |
| Playwright + Vitest + axe | used | responsive behavior, interaction, accessibility and visual evidence |
| Image generation | skipped | field geometry and UI marks must remain deterministic vectors/code |

## Done when

- [ ] Both modes are present and their physical/truth semantics cannot be
  confused in capability, UI, result or artifact state.
- [ ] Current-response mode retains every accepted safety and export behavior.
- [ ] Four target-design presets run through authenticated asynchronous
  server-side Python Kernel jobs with strict server reconstruction/validation.
- [ ] Axis, all returned X points and PF filament positions are visible as
  numeric data and correctly placed in equal-aspect detail/overview plots.
- [ ] Target-design fields and PF coordinates are editable only where declared;
  symmetry/topology/solver/grid invariants cannot be changed by the client.
- [ ] Target results expose coefficients, matching geometry/currents, grid and
  diagnostics while GEQDSK remains blocked.
- [ ] Desktop, tablet, mobile and 200-percent reflow views meet WCAG 2.2 AA and
  pass interaction, truth, overflow and non-color checks.
- [ ] Figma evidence and repository implementation agree on hierarchy, states,
  tokens and geometry roles.
- [ ] Full relevant Python/TypeScript/browser suites pass; original checksums,
  canonical gfile and one-Kernel architecture are unchanged.
- [ ] Detached adversarial review and re-review leave no open Critical or Major
  finding, acceptance is recorded, and deployment has not started in this task.

## Decisions needed

None. Target-design GEQDSK is deliberately blocked, family-specific constraint
roles are derived from tracked source cases, and account registration remains
out of scope because browser-local history plus the existing single-user
compute boundary satisfy this release.
