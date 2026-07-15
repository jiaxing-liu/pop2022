# OFL-PHY-002 — adversarial review

## Review identity

- Reviewer/context: detached-worktree physics/numerics review with independent
  algebra and baseline-current moment calculation
- Mode: detached
- Base ref: `7e27ad88e799da11c468d26d6c173aeacec97ca8`
- Reviewed ref: `8782474e6fa9e5231371a319333348bda6bc2e6b`
- Review is read-only: yes; `/tmp/openfusionlab-m3-review` remained detached and
  unmodified during the attack pass
- Known independence limitation: same Codex agent, but immutable detached source,
  no builder report, no edits during review, and independent numerical/algebraic
  checks were used

## Claim reconstructed from specification

M3 must define a well-posed static equilibrium for prescribed PF currents,
separate it from frozen-source preview, and provide executable physical inputs,
residuals, topology/failure rules, ranges, and independent qualification without
changing the frozen conventions or pretending the finite matching solution is a
general free-boundary solution.

## Attacks performed

| Attack | Method/input | Evidence | Outcome |
|---|---|---|---|
| Re-derive `a,b` closure | integrated `R` and `1/R` moments independently by Green-theorem line integrals on the 722-point LCFS | continuum-like polygon current `-1.3928294598e-3` versus stored `-1.3930602383e-3`; implied `b=-0.9999711242` | F001 |
| Linearize preview/exact equations | differentiate the moving-source GS problem | exact variation contains `delta J` and domain-shape terms absent from preview, generally `O(delta I)` | F002 |
| Test forward result as exact fixed point | compare frozen dense LCFS match diagnostic | existing max LCFS error is `3.060115e-3` of flux span | F003 |
| Find declared current bounds | inspect model, numerical spec, and fixture | fixture has `clip_to_bounds=false` but no domain/bounds; docs defer range to M6 | F004 |
| Trace exact export qualification | search M6 validation list for CURRENT/Q/GEQDSK round-trip | model says export after M6, but M6 list omits these gates | F005 |
| Reconstruct residual formula | inspect hard-gate table | PDE scale is undefined; boundary row compares direct/cache rather than solved boundary to physical integral | F006 |
| Audit normalization/orientation | dimensional derivation and input search | total-current scale appears, but PF scale and full signed-span profile equations are not explicit | F007 |
| Run submitted specification tests | `python -m pytest tests/workflow/test_m3_physics_spec.py -q` | `8 passed`; none detects F001–F007 | confirms test gap |

## Findings

### OFL-PHY-002-F001 — major — frozen current target contradicts mesh convergence and baseline-coefficient recovery

- Status: open
- Evidence: `PF_CURRENT_RESPONSE_MODEL.md:172-180` freezes the legacy
  `100x100` quadrature current while `INVERSE_EQUILIBRIUM_NUMERICAL_SPEC.md:175-176`
  requires grid-converged recovery of `a=1.2,b=-1.0`. Independent line moments
  give `Ip=-1.3928294598e-3` on the canonical polygon, versus stored
  `-1.3930602383e-3`; M2's raw-contour path independently reported
  `-1.3925928649e-3` and relative quadrature difference `3.356e-4`.
- Violated requirement and impact: the two hard constraints cannot both converge;
  zero-perturbation coefficients drift as the mask/quadrature improves.
- Required correction: define exact `Ip_target` as the converged continuum
  integral of the analytic anchor source/domain, retain the legacy value only as
  provenance, and freeze the final value after two independent convergent paths.
- Required regression: a test must fail if the legacy discrete value is used as
  exact target and must require independent target-convergence metadata.

### OFL-PHY-002-F002 — major — preview and exact response are falsely required to agree at first order

- Status: open
- Evidence: numerical spec lines 181–182. Linearizing the exact equation gives
  `delta psi = G delta I + G delta J` plus a moving-domain shape term; preview has
  only `G delta I`. There is no reason for the plasma-response terms to vanish.
- Violated requirement and impact: M6 could reject correct physics or tune an
  exact solver toward the wrong frozen-source derivative.
- Required correction: separate preview linearization error (normally quadratic
  versus nonlinear frozen-source superposition) from model-form error versus the
  exact equilibrium (generally linear). Require measurement, not equality.
- Required regression: specification test rejects any first-order-equality or
  second-order-only divergence claim and requires both error categories.

### OFL-PHY-002-F003 — major — the finite PF-matched forward state is not proven to be an exact free-boundary fixed point

- Status: open
- Evidence: the existing forward solver matches at finite points on an inner
  surface; the frozen result reports maximum LCFS total-flux error
  `3.0601150792e-3` of span. Exact zero-current-change recovery is asserted at
  numerical-spec lines 175–176 without first solving the new equations.
- Violated requirement and impact: M5 may be forced to preserve a known residual
  instead of converging, or may silently shift the advertised baseline.
- Required correction: define an exact-anchor construction at the frozen PF
  currents and continuum invariants. Compare it to the forward oracle under
  predeclared gates; only the accepted exact anchor is the zero-delta fixed point.
  If the anchor shift fails, M5 is not qualified.
- Required regression: distinguish `forward_matched_anchor` and
  `free_boundary_anchor`; assert exact zero perturbation returns the latter and
  that bridge discrepancies are fully gated.

### OFL-PHY-002-F004 — major — no executable allowed-current domain is defined

- Status: open
- Evidence: model lines 233–235 promise explicit bounds, while fixture lines
  19–23 contain no bounds and numerical line 140 refers to a future M6 radius.
- Violated requirement and impact: tasks 29/32 require allowed changes and failure
  behavior; M4/M5 cannot decide in-scope versus unsupported requests.
- Required correction: before M6, define the public exact supported set as only
  the accepted anchor; mark M5 nonzero paths experimental. Define preview radius
  as an internal Taylor/topology validity region. Require M6 to emit a
  machine-readable per-group/trust-region domain; no clipping or extrapolation.
- Required regression: fixture/schema contains prequalification and post-M6
  range policy and tests reject absent/implicit bounds.

### OFL-PHY-002-F005 — major — M6 can enable exact GEQDSK without revalidating CURRENT, profiles, Q, or format semantics

- Status: open
- Evidence: model table line 12 says export is allowed after M6, but numerical
  M6 list lines 173–190 omits SI/CURRENT, profiles, QPSI, exact-X policy,
  non-square PSIRZ, and third-party round-trip.
- Violated requirement and impact: a new equilibrium could inherit an invalid Q
  or current/sign profile while claiming export readiness.
- Required correction: make exact export a separate M6 gate covering SI,
  CURRENT, profiles, Q interior/endpoint policy, COCOS/sign/`2*pi`, boundary,
  PSIRZ order, internal and third-party round-trips. Until then export is false.
- Required regression: spec test requires every named export gate.

### OFL-PHY-002-F006 — major — hard residual thresholds are not reproducibly defined

- Status: open
- Evidence: numerical table lines 124–130 uses “scaled interior infinity norm”
  without a scale and defines Green boundary residual as direct/cache difference,
  which can pass even when the solved Dirichlet boundary violates the physical
  integral.
- Violated requirement and impact: independent implementations can report
  different success for the same state; a shared wrong boundary can pass.
- Required correction: define dimensional/scaled PDE denominator and physical
  boundary residual `psi_p(boundary)-integral(GJ)`. Keep cache-versus-independent-
  quadrature as a separate implementation check.
- Required regression: exact formulas and independent-boundary check are required
  strings/fixture fields; a cache-only definition fails.

### OFL-PHY-002-F007 — minor — PF current normalization and general signed-span profiles are implicit

- Status: open
- Evidence: model lines 31–35 state the plasma-current scale, while PF normalized
  current in lines 52/92 is not explicitly mapped to amperes; lines 142–170 give
  canonical-span formulas and only promise an oriented implementation.
- Violated requirement and impact: later browser/external adapters could introduce
  a scale/sign mismatch for PF currents or negative-span cases.
- Required correction: state `Ihat=mu0 I/(B_ref R_ref)` for plasma and every PF
  filament/group and write the pressure/F equations directly for a signed span,
  or explicitly reject decreasing-flux branches in v1.
- Required regression: assert the PF scale, signed span formula, and v1 branch
  support policy are present.

## Scope and baseline audit

- Next milestone was not started: yes; only M3 documentation, fixture, and tests.
- Frozen conventions/artifacts remain unchanged: yes; no solver/output changes,
  and the canonical g-file hash is unchanged in the builder evidence.
- Dependency/provenance review: no dependency was added; official FreeGS,
  TokaMaker paper, adaptive-Newton paper, and OFT release are appropriately
  external and not copied into runtime code.

## Review verdict

FAIL. Six Major findings and one Minor finding are open. M4 must not begin until
F001–F006 are repaired, regressions pass, and a detached focused re-review
confirms that the exact anchor, continuum invariants, response-order claim,
supported-domain policy, residuals, and GEQDSK gate are coherent.
