# OFL-RSP-003 — frozen-source PF-current response preview specification

## Goal

Implement a fast, deterministic Python reference preview that superposes changed
PF vacuum flux on a named frozen plasma source, tracks local field geometry, and
reports independently checked response derivatives without ever claiming or
exporting a new equilibrium.

## Context and baseline

- Base ref: `529bf059d514be117f5ab3821e7f63b4f78aebd2` on `main`.
- M3 model: accepted `frozen_source_preview`; exact free-boundary work belongs to
  M5 and is out of scope.
- Frozen oracle: qualified Stage 2 output and
  `forward-oracle-scientifically-qualified` tag.
- Frozen conventions: COCOS 3, `psi=Phi_p/(2*pi)`, no extra `2*pi`, `(NZ,NR)`
  arrays, signed normalized current `Ihat=mu0*I/(B_ref*R_ref)`.

## Scope

In scope:

- load/validate a successful forward anchor or construct one from an in-memory
  qualified `ForwardEquilibrium`;
- precompute each PF current-group vacuum response on a non-square grid;
- evaluate exact frozen-source field superposition for a complete finite current
  delta vector;
- track/classify the magnetic-axis extremum and all declared X/saddle branches;
- reconstruct the axis-connected separatrix proxy by ray roots and derive inner/
  outer crossings, top/bottom points, elongation, triangularities, area, and
  perimeter;
- compute implicit derivatives for critical points/crossing/extrema/derived shape
  quantities and central/adaptive finite-difference derivatives as an independent
  oracle; area/perimeter are finite-difference-only;
- report interpolation/conditioning/topology/domain/trust metrics and atomic
  machine-readable failure states;
- provide library, CLI, JSON/CSV/NPZ/PNG outputs and explicit GEQDSK rejection.

Out of scope:

- changing plasma current density/support, recomputing `a,b`, exact equilibrium,
  continuation, exact anchor construction, M6 supported-domain claims, GEQDSK,
  browser/UI, TypeScript/WASM, or Cloudflare;
- relabeling an internal preview trust radius as a physically qualified PF-current
  range;
- returning old field/geometry arrays after a failed request.

## Requirements and constraints

- Every success/failure document includes `model="frozen_source_preview"`,
  `is_equilibrium=false`, `geqdsk_export_allowed=false`, anchor kind/ID/hash, and
  complete signed group currents/deltas.
- Field equation is exactly `psi_preview=psi_anchor+sum(delta_I_k*G_k)` on the
  stored grid; plasma/source arrays are immutable.
- Anchor loading checks model/success, input/group order, array axes/shapes,
  decomposition, finiteness, and content hashes.
- Critical roots are refined from tracked seeds and a whole-grid candidate scan;
  Hessian type/condition and assignment ambiguity are gated.
- Contours are not selected by first/longest segment. The ray-root separatrix
  must contain the tracked axis and required limiting saddle and remain inside
  the interpolation domain.
- Preview geometric Taylor error is checked against nonlinear frozen-source
  evaluations at `h` and `h/2`; no comparison is labelled an exact-equilibrium
  derivative.
- The internal trust region uses a documented coil-flux forcing and critical-
  displacement metric. Outside it the nonlinear frozen-source result may return
  with warnings, but its linear prediction is not valid.
- Failures publish diagnostics only; no field/curve payload or stale-success
  marker is written.

## Physics/numerical contract

- Governing definition: plasma source/support are frozen; only analytic filament
  group flux changes. This solves no new Grad–Shafranov plasma problem.
- Units/normalization: normalized R/Z/psi/current exactly inherit M3; no SI scale
  or hidden current conversion is introduced.
- Signs/COCOS: COCOS 3 and signed member multipliers/current deltas are retained.
- `2*pi`: `psi=Phi_p/(2*pi)`; no extra factor in Green response or derivatives.
- Arrays: `(NZ,NR)` internally, explicit R/Z vectors, R-fastest only on long CSV.
- Interpolation: tensor cubic spline on a validated grid; response grid is also
  checked against direct filament Green values at asymmetric held-out points.
- Success: finite superposition, unique tracked critical assignments with
  unchanged classifications, positive oriented span, valid axis-connected ray
  boundary, geometry/direct-flux/domain gates, and complete diagnostics.
- Failure: named state with `success=false`, no arrays/curve, and no old result.
- Independent path A: implicit-function derivatives using Hessian and analytic
  group-response spline derivatives.
- Independent path B: adaptive central differences of complete nonlinear
  frozen-source critical/geometry extraction at `h` and `h/2`, plus direct Green
  held-out values.

## Design contract

Not applicable. M4 creates numerical/reference artifacts only; browser display is
deferred. Output truth/status fields are designed so later UI cannot hide the
non-equilibrium model.

## Capabilities considered

| Skill/plugin/tool | Decision | Reason | Version/source if installed |
|---|---|---|---|
| `openfusionlab-delivery` | used | Enforce high-risk specification/review/fix/acceptance loop | repository skill |
| NumPy/SciPy | used | Green response, cubic interpolation, roots, linear algebra, finite differences | project runtime |
| Matplotlib | used | Deterministic reference preview image and existing contour/ray geometry support | project runtime |
| Jupyter | skipped | Deterministic modules/tests/CLI are better regression artifacts | not required |
| Figma/Opendesign/imagegen | skipped | No UI or raster-design generation is in M4 scope | deferred to M10 |

## Risks and mitigations

| Risk | Impact | Mitigation/evidence |
|---|---|---|
| Preview presented as equilibrium | false scientific claim | immutable flags, schema tests, GEQDSK CLI rejection |
| Spline derivative common-mode error | wrong response Jacobian | direct Green held-outs and full central-difference geometry oracle |
| Root jumps to another critical point | discontinuous shape response | seed plus scan, classification/assignment margins, explicit failure |
| X-point contour branches | wrong/partial LCFS | first physical ray roots, required saddle, containment/flux/domain gates |
| Near-degenerate Hessian | explosive derivatives | singular values/condition, trust radii, warning/failure thresholds |
| Failed output reuses old success | plausible stale plot | fresh immutable result object and atomic marker-protected writer |

## Done when

- [ ] Library and CLI evaluate finite PF delta vectors with plasma arrays unchanged.
- [ ] Zero delta is array-identical to the anchor and reproduces tracked geometry.
- [ ] Every PF group response matches direct filament sums at at least ten
  asymmetric points on an `NR != NZ` grid.
- [ ] Implicit critical/shape derivatives agree with adaptive central differences
  within declared absolute/relative tolerances away from topology events.
- [ ] Symmetry, asymmetric vertical response, sign reversal, superposition,
  conditioning, no-X/domain/topology/nonfinite/stale failures are tested.
- [ ] Output bundle is atomic/reloadable and GEQDSK export rejects it explicitly.
- [ ] Targeted, full, checksum, g-file hash, and detached adversarial review gates
  pass with zero open Critical/Major findings.

## Decisions needed

None. This milestone implements only the M3-approved non-equilibrium preview.
