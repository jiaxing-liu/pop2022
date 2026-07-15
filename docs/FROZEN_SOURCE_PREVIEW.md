# Frozen-source PF-current preview

## Contract

M4 implements the M3 `frozen_source_preview` model:

\[
\hat\psi_{preview}(R,Z)=\hat\psi_{anchor}(R,Z)
+\sum_{k=1}^{N_g}\Delta\hat I_k G_k(R,Z).
\]

`psi_anchor` already contains frozen plasma and baseline coil components. Neither
the plasma current density nor its support changes. Therefore every result has

```text
model = frozen_source_preview
is_equilibrium = false
geqdsk_export_allowed = false
```

This layer predicts a field/topology response. It is not the M5 exact
free-boundary solution, and its current trust metric is not the future M6
qualified physical domain.

## Anchor

A `forward_matched_anchor` contains:

- successful Stage 2 result identity and input SHA-256;
- explicit non-square R/Z vectors and `(NZ,NR)` plasma, baseline coil, and total
  flux arrays;
- complete filament/group definitions and ordered signed baseline currents;
- reported axis/X seeds, limiting index, and LCFS source curve;
- a SHA-256 over the input identity, explicit filament/group/critical metadata,
  current vector, coordinates, fields, and complete source LCFS point array.

Loading fails on the wrong model, failed source result, group/order mismatch,
nonfinite data, shape/order error, or nonzero decomposition error beyond
`5e-14` absolute. Arrays are copied and marked read-only.

## Field and interpolation

Each current-group unit response is evaluated from the qualified filament Green
kernel on every anchor node. Tensor cubic splines use coordinates `(Z,R)` but the
public derivative order remains `(R,Z)`. Ten or more asymmetric held-out nodes
compare spline response with direct filament sums. A manufactured `NR != NZ`
case detects transposition.

The finite-delta grid superposition is direct and must satisfy bitwise-equivalent
`preview-anchor == response_matrix @ delta` within one floating-point rounding.
Plasma and source-support arrays are references to immutable anchor content.

## Critical points and boundary

For each state:

1. refine the tracked axis and declared saddles from prior seeds with spline
   gradient/Hessian;
2. independently scan grid cells whose two gradient components each bracket
   zero, refine/deduplicate every candidate, and retain its classification;
3. associate tracked points by classification and continuation distance; report
   assignment margins and reject ambiguity/class changes;
4. set boundary flux from the declared limiting tracked saddle;
5. reject the state if any refined saddle has a positive axis-relative flux span
   below the declared limiting level (a limiting-branch/topology change);
6. trace the first physical ray root from the tracked axis at that flux, inserting
   every equal-flux required saddle exactly;
7. check flux residual, closure, orientation, axis containment, domain margin,
   and positive span.

The curve is a frozen-source separatrix proxy, not a self-consistent LCFS.
Shape observables are axis/saddle coordinates, inner/outer crossing at the axis
height, top/bottom boundary extrema, major/minor radius, elongation, upper/lower
triangularity, area, and perimeter.

## Response derivatives

At a stationary point `x*`, group `k` has implicit derivative

\[
\frac{d x^*}{d\hat I_k}
=-[\nabla^2\hat\psi(x^*)]^{-1}\nabla G_k(x^*).
\]

Axis-height midplane roots include the axis vertical motion. Ordinary top/bottom
extrema solve the coupled equations `psi_R=0` and `psi=psi_X`; their derivatives
use the corresponding 2x2 implicit Jacobian. When an extremum coincides with an
X point, that system is singular and the already tracked saddle derivative is
used instead. Major/minor radius, elongation, and triangularity follow by the
chain rule. Area and perimeter are intentionally finite-difference-only.

For each group, central differences evaluate the complete nonlinear preview at a
current step that induces `1e-5` of the anchor flux span, then at half that step.
The half-step derivative is the finite-difference oracle and one third of the
two estimates' difference is the Richardson truncation estimate. A failed
topology or Richardson gate halves the step up to the configured refinement
limit. Every row, including finite-difference-only area and perimeter, must pass
the convergence gate. Analytic versus finite-difference comparison uses both an
absolute scale and relative error and is gated only when topology/classification
remains unchanged. Linear prediction uses analytic rows plus the converged
finite-difference-only rows; missing derivatives are never replaced with zero.

This checks preview geometry's local Taylor expansion. The future exact-model
difference may be first order and is not evaluated or claimed here.

## Internal trust metric

For group `k`, form a conservative radius from the smaller of:

1. a current inducing `0.02` of the anchor flux span in maximum norm;
2. a current whose implicit critical displacement is `0.25` of the minimum
   anchor critical-to-critical or critical-to-domain distance.

The per-group radii define an ellipsoidal component for delta vector `d`,

\[
\tau=\sqrt{\sum_k(d_k/r_k)^2}.
\]

The final normalized trust value is the maximum of this ellipsoidal norm, the
actual combined maximum coil-flux forcing divided by `0.02` of the span, and the
combined implicit critical displacement divided by its allowed margin. Only
when all three components are at most one is linear shape prediction permitted.
Outside it, a successfully recomputed nonlinear frozen-source field may still be returned with
`within_linear_trust_region=false`; the Jacobian prediction is suppressed and a
warning is mandatory. No value is clipped.

## Failure states and atomic output

Stable failures include `invalid_input`, `anchor_invalid`, `nonfinite_response`,
`critical_root_failed`, `critical_class_changed`,
`ambiguous_critical_assignment`, `limiting_branch_changed`, `no_closed_core`, `no_separatrix_proxy`,
`unsupported_flux_orientation`, `domain_contact`, and
`conditioning_failure`.

Only success objects carry field arrays and a boundary. A failure contains the
attempted inputs/diagnostics and anchor ID, never old arrays. Output writes into a
temporary directory and atomically replaces only a directory carrying the M4
marker. GEQDSK export rejects the model before attempting reproduction.
Every result also repeats COCOS 3, `psi=Phi_p/(2*pi)`, Bp relations, signed
current/length/flux normalization, `(Z,R)` axis order, and the no-extra-`2*pi`
rule so a later portable consumer cannot silently reinterpret the arrays.
