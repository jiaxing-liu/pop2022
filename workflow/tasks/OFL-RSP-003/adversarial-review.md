# OFL-RSP-003 — detached adversarial review

## Review identity

- Mode: detached, read-only review of immutable implementation commit.
- Worktree: `/tmp/openfusionlab-m4-review-bSwdH4`.
- Reviewed ref: `665b49e8d388a001bc11f40df51e0462c2f945c5`.
- Reviewer/context: role-separated physics/numerics/output attack by Codex; no
  edits were made in the detached worktree.
- Independence limitation: the reviewer is the same model instance, mitigated by
  immutable source, reconstruction from the task specification, independent
  numerical probes, and withholding builder evidence during the attack pass.

## Attacks performed

| Attack | Independent probe | Outcome |
|---|---|---|
| Combined-current trust | set every delta to `r_k/sqrt(7)` | trust norm `1.0` but actual flux forcing `0.05266137` versus limit `0.02` — F001 |
| Linear prediction completeness | compare area/perimeter prediction with FD Jacobian | predictor holds both exactly fixed despite nonzero changes — F002 |
| Content-address tamper | alter one source-LCFS point by `0.02` and reconstruct dataclass | unchanged anchor ID accepted — F003 |
| FD-only convergence | inspect success predicate and Richardson arrays | area/perimeter errors are reported but never gated — F004 |
| Limiting topology | trace selected level and inspect all saddle candidates | fixed limiting index is used without rejecting a lower competing saddle — F005 |
| Convention propagation | search emitted result mapping | COCOS, flux/field/current normalization and `2*pi` absent — F006 |
| Failed Jacobian output | inspect public writer contract | successful preview can be paired with failed Jacobian and emitted as success — F007 |
| Invalid JSON/failure state | Python accepts `NaN`; inspect CLI exception mapping | failure publication can itself fail and conditioning collapses to anchor-invalid — F008 |

## Findings

### OFL-RSP-003-F001 — major — vector trust gate does not enforce its stated forcing/displacement bounds

- Status: open.
- Evidence: each component at `r_k/sqrt(7)` gives the implemented ellipsoidal
  norm `0.9999999999999999`, `within_linear_trust_region=true`, while direct
  combined forcing is `0.052661370247938606`, 2.63 times the documented 2% cap.
- Impact: later preview/UI code can label a combined perturbation trustworthy
  even when the physical metric used to derive the radii is violated.
- Required action: gate on the maximum of ellipsoidal, actual combined-flux, and
  combined predicted-critical-displacement norms; expose all components and add
  the seven-group adversarial regression.

### OFL-RSP-003-F002 — major — finite-difference-only observables are silently assigned zero linear response

- Status: open.
- Evidence: `linear_observable_prediction` replaces NaN implicit rows with zero.
  At a finite trusted vector the predicted area/perimeter remain exactly
  `0.007862509978129512`/`0.35863491553061394`, while the FD Jacobian predicts
  changes `-9.8849924782e-06`/`-2.1302699826e-04`.
- Impact: browser preview would give plausible but false area/perimeter values.
- Required action: use a validated hybrid Jacobian (implicit rows plus converged
  FD-only rows), never `nan_to_num`, and regression-test both quantities.

### OFL-RSP-003-F003 — major — anchor content ID omits the source LCFS artifact

- Status: open.
- Evidence: changing one LCFS R coordinate by `0.02` is accepted with the same
  anchor ID; `_anchor_id` hashes grids/currents but not the curve.
- Impact: provenance output can claim an unchanged immutable anchor after a
  source boundary is altered.
- Required action: hash the full curve and explicit critical/coil/group metadata,
  validate on construction/load, and add curve/config tamper regressions.

### OFL-RSP-003-F004 — major — claimed adaptive independent derivative path does not gate FD-only convergence

- Status: open.
- Evidence: one fixed `h` and `h/2` are evaluated; Richardson errors for area and
  perimeter do not participate in `success`. Only implicit rows are compared.
- Impact: a noisy area/perimeter derivative can pass and then feed the preview.
- Required action: adaptively shrink on topology/convergence failure, gate the
  Richardson-scaled error for every observable, publish the maximum, and test a
  deliberately over-tight convergence threshold.

### OFL-RSP-003-F005 — major — a competing lower saddle is not rejected as a limiting-branch change

- Status: open.
- Evidence: boundary level always uses the declared index. Whole-grid candidate
  diagnostics are not checked for an untracked or declared positive-span saddle
  below that level.
- Impact: the ray proxy may no longer be the first core separatrix while the
  result remains successful.
- Required action: reject any competing saddle with positive axis-relative span
  below the selected level beyond tolerance and add a manufactured/adversarial
  branch-order test.

### OFL-RSP-003-F006 — minor — result bundle omits frozen convention metadata

- Status: open.
- Evidence: result JSON has axis order and truth flags but no COCOS number,
  `psi=Phi_p/(2*pi)`, Bp relation, signed current normalization, or explicit
  no-extra-`2*pi` statement.
- Impact: a portable/browser consumer can reinterpret otherwise correct arrays.
- Required action: emit immutable normalization/sign/COCOS metadata and test
  exact values.

### OFL-RSP-003-F007 — minor — public writer accepts a failed derivative validation beside a successful result

- Status: open.
- Evidence: CLI repairs this case, but `write_preview_outputs` accepts any
  `ResponseJacobian` and keeps the top-level result successful.
- Impact: library callers can create a contradictory bundle.
- Required action: reject a failed/mismatched Jacobian in the writer and add a
  regression with a replaced failed Jacobian.

### OFL-RSP-003-F008 — minor — invalid constants and initialization errors are not robustly published

- Status: open.
- Evidence: Python JSON accepts `NaN`; copying it with `allow_nan=false` makes
  failure writing fail. Engine `conditioning_failure`/`domain_contact` errors are
  collapsed to `anchor_invalid` by the CLI.
- Impact: named machine-readable failure semantics are lost on adversarial input.
- Required action: reject nonstandard JSON constants during parsing and preserve
  stable error prefixes when publishing initialization failures.

## Baseline/scope audit

- Frozen forward solver, physical conventions, original inputs and canonical
  gfile were not changed by the implementation.
- No exact equilibrium, continuation, browser, GEQDSK generation, or supported
  physical current-domain claim was introduced.
- No dependency was added.

## Verdict

FAIL. Five Major and three Minor findings are open. M5 must not start until
F001–F005 are fixed with independent regressions and a detached focused re-review
finds no remaining Critical/Major issue.
