# PF-response and free-boundary numerical specification

## Scope and implementation sequence

This is the executable numerical contract following
`PF_CURRENT_RESPONSE_MODEL.md`:

1. M4 implements `frozen_source_preview`, local derivatives, uncertainty, and
   validity/topology margins only.
2. M5a implements a fixed-boundary nonlinear GS solver and manufactured tests.
3. M5b adds the free-space Green boundary and prescribed coil field.
4. M5c adds moving plasma support, fixed-`I_p`/fixed-`p_axis` closure, and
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

Default hard gates at an accepted mesh are:

| Quantity | Definition | Failure threshold |
|---|---|---:|
| nonlinear update | `max(abs(delta psi_p))/abs(psi_b-psi_a)` | `1e-8` |
| discrete PDE residual | scaled interior infinity norm | `1e-8` |
| Green boundary residual | max direct/cached difference divided by flux span | `1e-8` |
| signed current | `abs(Ip-Ip_target)/max(abs(Ip_target),1e-14)` | `1e-8` |
| axis pressure | relative to nonzero target | `1e-8` |
| LCFS direct flux | max vertex error divided by flux span | `1e-6` |
| source support | mismatched area divided by LCFS area | `1e-3` and mesh-convergent |
| continuation completion | accepted path parameter | exactly `s=1` |

The implementation may tighten these tolerances. Loosening any hard gate is a
reviewed specification change with convergence evidence, never a runtime retry.
Both absolute and relative scales are recorded for near-zero cases.

## Continuation and rollback

- Start with a requested current-space step no larger than a configured fraction
  of the supported M6 radius.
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

- zero PF perturbation recovers the qualified baseline after grid-convergence
  extrapolation and recovers `a=1.2`, `b=-1.0` within quadrature tolerance;
- manufactured fixed-boundary and vacuum solutions achieve expected order;
- Green boundary and independent direct integration agree;
- `I_p`, `p_axis`, source support, and profile identities hold independently;
- implicit preview derivatives agree with central finite differences;
- preview and exact responses agree to first order as perturbation tends to zero,
  while their second-order divergence is documented;
- forward/up/down and refined paths reach the same branch within tolerance;
- step, grid, box, mask, contour, and Green-epsilon convergence;
- zero/one/multiple X, double-null, no-core, domain-contact, invalid-profile,
  ill-conditioned, non-finite, and divergence mutations return correct failures;
- symmetric baseline plus high-elongation, asymmetric, and triangularity cases;
- explicitly convention-mapped FreeGS 0.8.2 benchmark with scalar/field/topology
  comparisons; TokaMaker or a published benchmark supplies another route where
  practical.

The external solver is a development/qualification dependency only. Cross-code
comparisons state profile closure, boundary, coil, units, COCOS, and gauge before
comparing values.

## Performance is subordinate to correctness

M5 records time and memory, but does not optimize around failed science. The
initial target is a moderate non-square grid and reusable sparse solve. Browser
architecture is not selected until M8 benchmarks the accepted Python behavior.
