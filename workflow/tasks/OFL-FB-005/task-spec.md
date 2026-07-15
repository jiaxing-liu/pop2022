# OFL-FB-005 — nonlinear supported-domain and exact-GEQDSK qualification

## Objective

Qualify the accepted M5 model `solovev_free_boundary_fixed_ip_paxis` for a
small, explicit prescribed-PF-current domain; independently compare its static
equilibria with a maintained external Grad–Shafranov implementation; and enable
changed-current GEQDSK only through a state-bound SI/profile/CURRENT/Q/COCOS/
PSIRZ/two-reader certificate. Unsupported states continue to fail and are never
clipped.

## Frozen base and conventions

- Base: accepted M5 `aba6566156937209d0bafdfd23450bfe1b67e6a2`, tag
  `exact-free-boundary-m5-accepted`.
- Exact anchor ID:
  `e3eb11a4ca79d798349194cb33ee8b8cbdc3ea1aea12d9c417f38bcbd5a91d83`.
- COCOS 3, right-handed `(R,phi,Z)`, `psi=R*Aphi=Phi_p/(2*pi)`,
  `BR=-psi_Z/R`, `BZ=psi_R/R`, no additional `2*pi`.
- `-p'=a`, `-F F'=b`, `Jphi=-aR-b/R`, signed
  `Ihat=mu0*I/(B_ref*R_ref)`, positive axis-to-boundary flux span, internal
  arrays `(NZ,NR)`.
- M5 numerical/state/output contracts are frozen. M6 may add qualification and
  exact-export adapters, but may not weaken or silently relabel M5 evidence.

## Supported current domain candidate

Let `r_k` be the accepted M4 internal per-group radius and `I0_k` the exact M5
anchor current. Candidate local domain v1 is

```text
delta_k = (I_k-I0_k)/r_k
sum_k delta_k^2 <= rho^2,  rho = 0.02.
```

The certificate records all `I0_k`, `r_k`, `rho`, group/member signs, the exact
anchor/content ID, grid/box configuration, qualified path policy, numerical
margins, cases, and artifact hashes. Membership is checked before solving and at
every continuation step. Values outside are rejected as
`outside_qualified_current_domain`; no component or norm is clipped.

The final radius may only be reduced in response to recorded failures. Increasing
it requires a new task and qualification matrix. A canonical-only certificate
may be accepted only if other supplied paper cases are explicitly reported as
external validation cases rather than silently treated as supported anchors.

## Qualification matrix

### Current paths

- zero/identity;
- positive and negative endpoint on each of seven group axes;
- at least four coupled unit directions, including alternating signs and a
  deterministic dense direction;
- half-radius interior controls;
- coarse maximum step `1/8` and refined maximum step `1/16` for representative
  worst endpoints;
- out-and-back and partitioned-waypoint hysteresis/path checks;
- deterministic repeated run and reversed direction where a compatible start
  state exists.

Every accepted state must pass M5 residual/topology/profile/current/domain gates.
The report records nonlinear maps, rejected attempts, minimum topology/domain
margin, axis/X/LCFS/a/b changes, path discrepancies, elapsed time and stable
failure status.

### Mesh, box and numerical parameters

- at least three non-square grids, with production at or above `129x131`;
- at least two larger free-space boxes at comparable resolution;
- cut-cell order/refinement, Green epsilon, ray count, and path-step sensitivity;
- compare gauge-aligned total flux over a common core, axis, limiting saddle,
  bidirectional LCFS distance/area, `a`, `b`, signed current and all final
  residuals;
- freeze thresholds before inspecting final comparisons; no tolerance widening
  after failures without a documented finding/review.

### Cases and topology/failure mutations

- symmetric baseline, high elongation, asymmetric, and non-unit triangularity
  supplied cases are attempted with explicit profile closure derived from their
  frozen analytic anchor;
- at least canonical supported-domain endpoints receive full qualification;
- domain contact, no/ambiguous saddle, invalid profile/F², nonfinite input,
  current mismatch, insufficient box, under-resolution and outside-domain
  mutations must return stable failure and no stale fields;
- any genuinely multiple physical solution blocks the affected case rather than
  being selected by contour length/order.

## Independent maintained-solver comparison

FreeGS is a development/validation dependency only. Pin package/version, Python
version, source and invocation. Build the same coil geometry, signs, profiles,
box and resolution without copying its reader/solver into this project.

At minimum compare canonical anchor and one nonzero supported endpoint:

- axis and limiting-saddle coordinates/classification;
- normalized/gauge-aligned PSIRZ on a common non-square grid;
- LCFS bidirectional distance and area;
- signed plasma current and pressure/F derivative conventions;
- topology and solver residual/status.

Differences in representation or constraint support must be stated. A field or
sign/`2*pi` conflict is blocking; image similarity is not evidence. If FreeGS
cannot express the exact closure without changing physics, use the closest
well-defined invariant comparison and retain the mismatch as a named release
limitation rather than altering this model.

## Exact free-boundary GEQDSK

Add a separate exact-state builder and export certificate. It consumes only:

- a successful content-valid M6 state inside the certificate domain;
- the matching exact-anchor/domain certificate;
- explicit physical scale, pressure/F reference, signs, grid and limiter config.

It must not reproduce the old forward analytic solution. It uses the state's
actual total/plasma/coil fields, actual moving LCFS/axis/saddle, signed target and
actual current, and current `a,b`. Interpolation onto the requested non-square
physical grid must preserve `(Z,R)` internally and R-fastest file order.

Q uses the exact state's smooth total-flux interpolant and two independently
arranged curve/increment integrals on strictly interior surfaces, the elliptic
axis Hessian limit, and the documented last-interior boundary policy. CURRENT is
the actual nodal/cut-cell current converted independently to SI and checked by a
boundary Ampere moment. Pressure/F references remain explicit; `F²<0`, negative
pressure under error policy, sign mismatch, nonfinite profile or derivative
inconsistency blocks export.

The output certificate binds state/domain/config/gfile hashes and records:

- COCOS 3 and no-extra-`2*pi`;
- all SI conversions, CURRENT and independent current error;
- profile and q diagnostics;
- axis/boundary/interior/decomposition errors;
- PSIRZ axis order and ten asymmetric point checks;
- internal strict writer/reader round-trip;
- direct FreeQDSK 0.5.2 and eqdsk 0.8.0 reads and semantic comparisons;
- at least one third-party write-back round-trip.

Existing Stage-2.5 gfile and writer semantics remain byte-frozen. Exact changed-
current export uses a new generated output and metadata version. `production_ready`
may be true only when every state/domain/file/third-party gate passes; otherwise
export is rejected rather than written with false success.

## Predeclared numerical thresholds

Unless a stricter M5 gate already applies:

| Comparison | Failure threshold |
|---|---:|
| gauge-aligned mesh/box field over anchor span | `2e-3` |
| mesh/box axis or limiting-saddle displacement | `3e-4` |
| mesh/box LCFS bidirectional distance | `6e-4` |
| mesh/box LCFS relative area | `5e-3` |
| mesh/box relative `a` or `b` | `3e-3` |
| coarse/refined path field over span | `5e-5` |
| coarse/refined path axis/X displacement | `5e-5` |
| coarse/refined path LCFS distance | `1e-4` |
| independent external common-core field over span | `2e-2` |
| independent external axis/X displacement | `3e-3` |
| independent external LCFS distance | `5e-3` |
| exact GEQDSK interpolated boundary/span error | `1e-2` |
| exact GEQDSK CURRENT independent relative error | `5e-3` |
| q ray/contour relative difference | `5e-3` |
| third-party numeric difference | derived from `E16.9`, field-wise |

Thresholds that prove too strict cause an explicit FAIL/finding. They are not
silently widened.

## Evidence amendment 1 — grid-transfer and supported-resolution boundary

Recorded before rerunning the corrected qualification matrix.  The first M6
run compared non-nested grids through a piecewise-linear interpolant, despite
the equilibrium/topology field being represented by a bicubic `(Z,R)` spline.
On the independently reproduced 193 by 196 state this produced a spurious
`3.2556489856426446e-3` maximum common-core difference; the same two fields
compared through the declared bicubic representation give
`9.838318784995044e-4`, below the unchanged `2e-3` threshold.  An asymmetric,
non-square cubic manufactured field verifies orientation and exact transfer.

Accordingly, every non-nested field comparison uses the bicubic `(Z,R)`
representation, no extrapolation, common-core masking, and a separately
reported gauge offset.  This is a correction of the comparison method, not a
tolerance change.  The original linear-transfer report remains frozen as
superseded failure evidence.

The local-domain production-resolution matrix is explicitly limited to the
129 by 131 reference, 161 by 163 and 193 by 196 non-square grids, two nested
larger boxes, and low/high numerical-parameter scans.  The 97 by 99 scan is an
out-of-scope coarse diagnostic; its observed result is reported without assuming
in advance that it must fail.  The 257 by 261 scan is a required stress
diagnostic but is presently an unsupported numerical configuration because its
nonlinear residual does not reach `1e-8`.  Diagnostic failure is reported and
never silently treated as a supported result.  No public/domain/GEQDSK claim
includes the 257 by 261 configuration.

## Artifacts

- `reference/expected_outputs/supported_current_domain.json`;
- `reference/expected_outputs/free_boundary_m6_qualification.json`;
- `output/free_boundary_qualified/` representative exact results;
- `output/free_boundary_qualified/gfile` plus metadata/components;
- `docs/FREE_BOUNDARY_QUALIFICATION.md`;
- `docs/FREEGS_COMPARISON.md`;
- `docs/EXACT_GEQDSK_VALIDATION.md`;
- unit/regression/convergence/external compatibility tests;
- implementation, detached adversarial review, fix and acceptance records.

## Acceptance checklist

- [ ] spec gate passes before implementation;
- [ ] candidate domain is machine-readable, membership-tested and never clipped;
- [ ] all axis/coupled/interior/return/refined canonical paths pass or the radius
      is conservatively reduced with evidence;
- [ ] mesh/box/numerical scans pass frozen thresholds;
- [ ] supplied cases and topology/failure mutations have truthful outcomes;
- [ ] independent maintained-solver comparison has no unexplained sign, field,
      topology or `2*pi` conflict;
- [ ] exact-state GEQDSK uses no forward analytic substitution;
- [ ] SI/profile/CURRENT/Q/COCOS/PSIRZ/internal/two-reader/write-back gates pass;
- [ ] non-square order and ten asymmetric PSIRZ points pass;
- [ ] full repository, original checksums and frozen Stage-2.5 gfile pass;
- [ ] detached adversarial review has no open Critical/Major finding;
- [ ] accepted certificate/tag freezes M6 before M7 starts.

## Explicit exclusions

No browser contract, TypeScript/WASM/portable port, UI/design, Cloudflare,
deployment, arbitrary-profile equilibrium, wall/limiter-contact physics, circuit
dynamics, time evolution or public range larger than the certified local domain.
