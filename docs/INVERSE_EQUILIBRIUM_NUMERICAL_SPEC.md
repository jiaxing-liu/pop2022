# PF-response and free-boundary numerical specification

## Scope and implementation sequence

This is the executable numerical contract following
`PF_CURRENT_RESPONSE_MODEL.md`:

1. M4 implements `frozen_source_preview`, local derivatives, uncertainty, and
   validity/topology margins only.
2. M5a implements a fixed-boundary nonlinear GS solver and manufactured tests.
3. M5b independently converges the analytic-anchor current invariant, then adds
   the free-space Green boundary and prescribed coil field.
4. M5c builds and bridge-qualifies the exact free-boundary anchor, then adds
   moving plasma support, fixed-`I_p`/fixed-`p_axis` closure, and
   continuation.
5. M5d adds stationary-point/LCFS topology and atomic failure handling.
6. M6 independently qualifies the complete exact solver and freezes its
   supported current domain.

No later sub-milestone may relabel an earlier approximation as exact.

## Data representation

- Use an explicit rectangular node grid with `R_hat[NR]`, `Z_hat[NZ]`, and all
  fields shaped `(NZ, NR)`; at least one required case has `NR != NZ`.
- `R_min_hat > 0`. PF filaments are analytic sources and are not rasterized as
  plasma cells.
- Store separately `psi_plasma`, `psi_coils`, and `psi_total`.
- Boolean/current-fraction plasma support, cell weights, current moments, and
  source coefficients are versioned diagnostics.
- Grid-to-file serialization uses R fastest, but the solver never relies on
  flattening to define axes.

## Preview algorithm (M4)

Precompute or lazily evaluate each PF current-group response on requested points.
For a perturbation `delta_I`, superpose it on the qualified total flux. Search
critical points from baseline seeds and a domain scan; classify them by the
interpolated Hessian. Extract only axis-connected contours and calculate shape
summaries/topology margins.

Local derivatives use implicit differentiation where the Hessian is safely
invertible. For a tracked stationary point `x*`,

\[
\frac{d x^*}{d I_k}
=-[\nabla^2\psi(x^*)]^{-1}\nabla G_k(x^*).
\]

Central/adaptive finite differences are the independent oracle. Report singular
values/condition, truncation estimates, nearest topology event, and a validity
radius. If the Hessian or contour branch is ill-conditioned, return a warning or
failure rather than an unbounded derivative.

Two errors have different orders and must never be combined:

- **preview linearization error** compares a first-order geometric prediction
  with the nonlinear frozen-source superposition and is normally `O(||delta I||^2)`;
- **model-form error** compares frozen-source and re-equilibrated states and is
  generally `O(||delta I||)` because exact linearization includes plasma-source
  and moving-boundary terms.

The preview validity radius gates the first error and topology only. M6 measures
the second; it does not require first-order equality with the exact solver.

Preview acceptance targets:

- zero-delta scalar and array equality at `rtol=0`, `atol=5e-14` in normalized
  flux;
- analytic/implicit versus central-difference derivative agreement `<=1e-4`
  relative away from topology events;
- second-order finite-difference trend under step halving;
- exact model/truth/export flags and no-stale failure behavior.

## Inner elliptic solve (M5a)

Discretize

\[
\Delta^*\psi_p=\psi_{p,RR}-R^{-1}\psi_{p,R}+\psi_{p,ZZ}=S(R,Z)
\]

on the rectangular grid with a second-order conservative or algebraically
equivalent finite-difference stencil. Dirichlet rows represent the outer plasma
flux boundary. Assemble a sparse matrix once per grid and reuse a factorization
or preconditioner. A fourth-order residual or independent stencil is used only
as validation, not as the production convergence calculation.

Before free-boundary work, manufactured polynomial/logarithmic solutions must
demonstrate expected second-order mesh convergence on non-square grids. Linear
solver success requires finite output and relative discrete residual `<=1e-10`;
failure/ill-conditioning has a named result.

## Free-space outer boundary (M5b)

Before solving a free boundary, compute the signed continuum current invariant of
the analytic baseline. Path A uses high-order area/ray quadrature of the analytic
LCFS; path B uses Green-theorem boundary moments with independent curve
construction/resampling. Both paths must change by at most `1e-6` relative under
their final refinement and agree within `1e-6`. Freeze the resulting value and
method hashes in an anchor-invariants artifact. The legacy `100x100` current is a
comparison only.

For each outer-box node `x_b`, compute

\[
\psi_p(x_b)=\iint_{\Omega_p}G(x_b;x')J_\phi(x')\,dR'dZ'.
\]

Only the boundary-node-by-source-cell response need be cached; a dense
all-grid-by-all-grid matrix is forbidden by memory design. Tensor/cut-cell
quadrature, Green epsilon, weights, and mask policy are explicit. Boundary
values are compared against a direct chunked Green evaluation at held-out nodes.

Domain refinement must show that axis, X point, LCFS, and flux change converge;
the box is not a conducting wall. Filaments on or inside a numerical boundary
are supported only through their analytic flux and explicit singular-distance
checks.

## Nonlinear free-boundary iteration (M5c)

At a continuation step:

1. start from the last accepted plasma flux/support and the new analytic coil
   flux;
2. find the tracked axis, candidate saddles, oriented boundary flux, and
   axis-connected plasma mask;
3. compute flux span, current moments, and new `a,b` from fixed `p_axis` and
   signed `I_p`;
4. build `J_phi` and Green outer-boundary values;
5. solve the elliptic plasma-flux problem;
6. mix the new/old plasma flux and repeat;
7. validate profiles, residuals, topology, and source support before accepting.

Begin with damped Picard iteration. Permit Aitken/Anderson acceleration only if
the unaccelerated residual is recorded and every accelerated step is rejectable.
If Picard stalls, a Newton-Krylov or shape-derivative method is a separately
tested solver option, motivated by the nonlinear free-boundary literature; it
must not relax physical residual gates.

Let `L=max(R_max-R_min,Z_max-Z_min)`, `S_h` be the discrete source, and
`eps_psi=100*machine_epsilon*max(||psi_p||_inf,|psi_b-psi_a|,1)`. Define

\[
r_{PDE}=\frac{\|L_h\psi_p-S_h\|_{\infty,interior}}
{\max(\|S_h\|_\infty,\|\psi_p\|_\infty/L^2,
\epsilon_\psi/L^2)},
\]

and the physical free-boundary residual

\[
r_B=\frac{\|\psi_p|_{\partial D}-Q_{independent}[J_\phi]\|_\infty}
{\max(|\psi_b-\psi_a|,\|\psi_p|_{\partial D}\|_\infty,\epsilon_\psi)}.
\]

`Q_independent` uses a separately implemented Green evaluation and independently
refined source/cut-cell quadrature. Cache-versus-primary-direct agreement is
reported separately as `boundary_cache_relative_error`; it cannot substitute for
`r_B`. Record all residual numerators, denominators, eligible-node masks, and
absolute norms.

Default hard gates at an accepted mesh are:

| Quantity | Definition | Failure threshold |
|---|---|---:|
| nonlinear update | `max(abs(delta psi_p))/abs(psi_b-psi_a)` | `1e-8` |
| discrete PDE residual | `r_PDE` above | `1e-8` |
| physical Green boundary residual | `r_B` above | `1e-8` |
| boundary cache check | cached versus primary direct, separately normalized | `1e-10` |
| signed current | `abs(Ip-Ip_target)/max(abs(Ip_target),1e-14)` | `1e-8` |
| axis pressure | relative to nonzero target | `1e-8` |
| LCFS direct flux | max vertex error divided by flux span | `1e-6` |
| source support | mismatched area divided by LCFS area | `1e-3` and mesh-convergent |
| continuation completion | accepted path parameter | exactly `s=1` |

The implementation may tighten these tolerances. Loosening any hard gate is a
reviewed specification change with convergence evidence, never a runtime retry.
Both absolute and relative scales are recorded for near-zero cases.

## Continuation and rollback

- Before M6, nonzero M5 paths are `experimental_unqualified` and cannot enter a
  public exact result. After M6, start with a requested current-space step no
  larger than a configured fraction of the machine-readable supported-domain
  radius and require every per-group/coupled/forcing bound.
- Use a local response predictor and exact corrector.
- Increase the next step only after comfortable convergence; halve it on a
  rejected solve or topology-margin warning.
- Use a configured minimum step no larger than `1/1024` of the full path.
- Keep the last accepted state immutable. Failed attempts live in a separate
  diagnostic list and cannot overwrite success artifacts.
- Repeat the path with halved maximum step for path-refinement acceptance.

## Critical points and topology (M5d)

Search stationary points using both continuation seeds and a whole-domain
gradient-cell scan. Refine roots, calculate Hessian eigenvalues/determinant, and
deduplicate by coordinate/flux tolerance. Track branch identity using position,
flux, Hessian signature, enclosing contour, and prior-step association.

Contour choice must prove closure, axis containment, direct flux, non-self-
intersection, and the selected saddle relation. Do not select the first, longest,
or most densely sampled contour. Cross-check interior surfaces by ray roots.

At least four cells of margin are required between LCFS and computational box at
the accepted grid; convergence tests use a stricter physical margin. A topology
candidate conflict first triggers step reduction, then `ambiguous_topology`.

## Success object and stale-data prohibition

Construct result arrays in a new immutable object. Publish/replace a prior result
only after every success gate passes. A failure object contains inputs, attempted
diagnostics, failure state, path progress, and `last_accepted_result_id`, but has
no equilibrium field/LCFS payload and cannot be exported.

## Independent validation matrix (M6)

Required tests include:

- the converged continuum analytic-anchor current makes `a=1.2,b=-1.0`
  self-consistent on the unchanged analytic domain, while the legacy grid target
  demonstrably fails that invariant;
- construct `free_boundary_anchor` at frozen PF currents; gate its field, axis,
  saddle, LCFS, area, and `a,b` bridge differences to `forward_matched_anchor`;
  zero exact perturbation then recovers the accepted free-boundary anchor, not an
  assumed finite-matching fixed point;
- manufactured fixed-boundary and vacuum solutions achieve expected order;
- Green boundary and independent direct integration agree;
- `I_p`, `p_axis`, source support, and profile identities hold independently;
- implicit preview derivatives agree with central finite differences;
- preview geometric linearization shows the expected second-order truncation
  against nonlinear frozen-source geometry; separately measure the generally
  first-order frozen-source versus re-equilibrated model-form difference;
- forward/up/down and refined paths reach the same branch within tolerance;
- step, grid, box, mask, contour, and Green-epsilon convergence;
- zero/one/multiple X, double-null, no-core, domain-contact, invalid-profile,
  ill-conditioned, non-finite, and divergence mutations return correct failures;
- symmetric baseline plus high-elongation, asymmetric, and triangularity cases;
- explicitly convention-mapped FreeGS 0.8.2 benchmark with scalar/field/topology
  comparisons; TokaMaker or a published benchmark supplies another route where
  practical.

Before setting `exact_geqdsk_qualified=true`, additionally regenerate and test:

- SI length/flux/field/current conversions and integrated signed CURRENT;
- PRES/PPRIME and FPOL/FFPRIM identities and positivity;
- interior QPSI convergence, sign, axis limit, and the documented last-interior
  exact-X endpoint policy—never a fabricated finite separatrix integral;
- COCOS 3, `psi=Phi_p/(2*pi)`, no extra `2*pi`, and all current/F/q/B signs;
- LCFS boundary flux/orientation, no fake limiter, `NW != NH`, and R-fastest
  PSIRZ coordinates;
- project round-trip plus actual FreeQDSK and eqdsk semantic read/write
  round-trips. Any failure keeps exact export disabled.

M6 also emits `supported_current_domain.json` with the exact anchor, per-group
absolute bounds, coupled trust-region metric, coil-flux forcing bound, topology
margins, tested paths, and version hashes. Before this artifact is accepted, the
public exact supported domain is empty and no current is clipped.

The external solver is a development/qualification dependency only. Cross-code
comparisons state profile closure, boundary, coil, units, COCOS, and gauge before
comparing values.

## Performance is subordinate to correctness

M5 records time and memory, but does not optimize around failed science. The
initial target is a moderate non-square grid and reusable sparse solve. Browser
architecture is not selected until M8 benchmarks the accepted Python behavior.
