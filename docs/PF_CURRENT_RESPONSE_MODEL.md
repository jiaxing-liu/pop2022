# PF-current response model

## Status and purpose

This document freezes M3, the physical meaning of changing prescribed PF coil
currents. It extends the qualified forward oracle without modifying it. Two
outputs are intentionally different products:

| Model ID | What changes | Physical claim | GEQDSK export |
|---|---|---|---|
| `frozen_source_preview` | PF vacuum flux and derived topology diagnostics | field/topology preview only | forbidden |
| `solovev_free_boundary_fixed_ip_paxis` | PF flux, plasma support, source coefficients, axis, saddles, LCFS, and profiles | self-consistent static equilibrium within the stated Solov'ev profile class | allowed only when M6 sets `exact_geqdsk_qualified=true` |

The distinction is machine-readable. A preview always has
`is_equilibrium=false` and `geqdsk_export_allowed=false`; no UI wording or file
converter may override it.

## Frozen coordinates, flux, signs, and normalization

Both models inherit the qualified COCOS 3 convention:

\[
\psi=R A_\phi=\frac{\Phi_p}{2\pi},\qquad
B_R=-\frac{1}{R}\psi_Z,\qquad
B_Z=\frac{1}{R}\psi_R,\qquad B_\phi=\frac{F}{R}.
\]

`psi` is poloidal flux per radian. No new `2*pi` enters the response, Green,
field, current, or GEQDSK calculations. Normalized quantities obey

\[
R=R_{ref}\hat R,\quad Z=R_{ref}\hat Z,\quad
\psi=R_{ref}^2B_{ref}\hat\psi,\quad
I=\frac{B_{ref}R_{ref}}{\mu_0}\hat I,
\qquad \hat I=\frac{\mu_0 I}{B_{ref}R_{ref}}.
\]

The same signed current scale applies to total plasma current, every PF filament,
and every PF current group. A group current is multiplied by its declared signed
filament multipliers; turns are never inferred.

The Solov'ev signs remain

\[
-\frac{d\hat p}{d\hat\psi}=a,\qquad
-\hat F\frac{d\hat F}{d\hat\psi}=b,\qquad
\hat J_\phi=-a\hat R-\frac{b}{\hat R}.
\]

The canonical branch has `psi_axis < psi_boundary`, negative signed plasma
current, and positive boundary `F`, toroidal field, and q. Algorithms use the
signed span and do not hard-code those signs as a general mathematical shortcut.

## Model A: frozen-source preview

For baseline total flux `psi_0`, qualified baseline plasma current density
`J_phi,0`, and changes in independent PF current groups `Delta I_k`,

\[
\psi_{preview}(R,Z)
=\psi_0(R,Z)+\sum_k \Delta\hat I_k\,G_k(R,Z).
\]

`G_k` is the verified sum of filament responses for current group `k`, including
all declared member multipliers. The baseline plasma source and its support are
not recomputed.

This is useful for a low-latency local preview and for differentiating extrema,
saddles, midplane intersections, and topology margins. It is not generally a new
Grad–Shafranov equilibrium: a contour extracted from `psi_preview` need not
coincide with the frozen source boundary, so current may lie outside a shrunken
contour or be absent inside an expanded contour.

Required preview metadata include:

- `model="frozen_source_preview"`;
- `is_equilibrium=false`;
- `source_support="qualified_baseline_frozen"`;
- `geqdsk_export_allowed=false`;
- perturbation norm, derivative method/error, validity radius, topology margin,
  and warnings;
- a positive warning whenever the predicted axis-connected contour no longer
  agrees with the frozen source support within its declared tolerance.

The zero perturbation must reproduce its named frozen anchor total field and
topology exactly within serialization tolerance. Before M6 that anchor is the
qualified forward-matched state; after M6 the product preview of exact-response
paths uses the accepted free-boundary anchor. Preview failure never falls back to
an old plot.

The local geometric Taylor error of preview relative to the nonlinear
frozen-source model is normally second order in current change. Its model-form
error relative to a re-equilibrated solution is generally first order because
the exact linearization also changes plasma current and source support. A preview
validity radius therefore certifies only its own linearization/topology unless an
additional empirical exact-model discrepancy bound is present.

## Model B: self-consistent constrained free-boundary equilibrium

### Split field equation

PF currents are prescribed. Write

\[
\hat\psi=\hat\psi_p+\hat\psi_c,
\qquad
\hat\psi_c=\sum_k \hat I_k G_k.
\]

Away from filament locations, solve

\[
\Delta^*\hat\psi_p=
\begin{cases}
a\hat R^2+b,&(\hat R,\hat Z)\in\Omega_p(\hat\psi),\\
0,&(\hat R,\hat Z)\notin\Omega_p(\hat\psi),
\end{cases}
\]

where `Omega_p` is the connected plasma core containing the tracked magnetic
axis and bounded by the selected LCFS. Equivalently the current source is
`J_phi=-aR-b/R` inside `Omega_p` and zero outside. The outer numerical boundary
uses the free-space Green integral of the plasma current; coil flux remains the
analytic filament field. A homogeneous zero-box boundary is a manufactured-test
mode, not production free-boundary physics.

### Why PF currents are not enough

PF currents determine an external field but do not determine how the plasma
pressure/current profiles evolve. M3 therefore freezes an explicit static
closure rather than hiding an arbitrary choice.

The default exact model preserves two signed/macroscopic quantities derived from
the accepted analytic starting equilibrium:

1. total toroidal plasma current `I_p_hat`;
2. pressure at the magnetic axis `p_axis_hat`, with boundary pressure fixed to
   zero.

The boundary value and sign of `F` remain the explicit physical input used by
GEQDSK/profile construction. This mirrors the pressure-axis plus total-current
constraint class exposed by FreeGS, while retaining constant Solov'ev profile
derivatives.

### Source coefficients from the two constraints

Let

\[
\Delta\hat\psi=\hat\psi_b-\hat\psi_a,
\qquad
M_R=\iint_{\Omega_p}\hat R\,d\hat R\,d\hat Z,
\qquad
M_{1/R}=\iint_{\Omega_p}\frac{1}{\hat R}\,d\hat R\,d\hat Z.
\]

For a signed nonzero flux span and explicit boundary pressure,

\[
\hat p(\hat\psi)=\hat p_b+a(\hat\psi_b-\hat\psi),
\qquad
a=\frac{\hat p_{axis}-\hat p_b}{\Delta\hat\psi},
\]

and the signed current constraint gives

\[
\hat I_p=-aM_R-bM_{1/R},
\qquad
b=\frac{-\hat I_p-aM_R}{M_{1/R}}.
\]

These equations already retain the signed span. Version 1 is a continuation from
the qualified positive-span COCOS-3 branch and requires
`sign(psi_boundary-psi_axis)=+1`; a sign flip must cross a zero span and returns
`unsupported_flux_orientation`. A later decreasing-span branch requires its own
qualified anchor. The solver also rejects a zero/non-finite span, non-positive
`M_1/R`, or a sign-inconsistent domain.

The associated toroidal-field profile is

\[
\hat F^2(\hat\psi)
=\hat F_b^2+2b(\hat\psi_b-\hat\psi),
\]

using the declared branch sign. Negative `p`, negative `F^2`, or inconsistent
profile derivatives is a failed equilibrium, never clipped data.

For the canonical baseline, pressure is frozen directly from the analytic
solution:

- `psi_axis_hat = 0` and `psi_boundary_hat = 0.00010281793155175745`;
- `p_axis_hat = 1.2 * (psi_boundary-psi_axis) =
  0.00012338151786210893`.

The exact current target is not the legacy `100x100` cell sum. It is the
continuum invariant

\[
\hat I_{p,0}=\iint_{\Omega_{analytic,0}}
\left(-a_0\hat R-\frac{b_0}{\hat R}\right)d\hat R\,d\hat Z,
\qquad a_0=1.2,\ b_0=-1.
\]

M5 freezes its numerical value only after two independently implemented paths
(high-order area/ray quadrature and Green-theorem boundary moments) each converge
under refinement and agree within `1e-6` relative. The legacy value
`-0.001393060238262845` is retained as `legacy_grid_value_hat` for provenance,
not used as the exact target. M2 already showed a `3.356e-4` relative difference
between that grid value and an independent raw-contour current, so conflating
them would prevent mesh-converged recovery of the analytic source.

## Forward-matched state and exact free-boundary anchor

The Stage 2 forward result is a qualified target-shape/PF-match solution, but its
PF currents enforce a constant flux at finite matching points and have a
nonzero dense LCFS error. It is not assumed to be an exact fixed point of the new
free-boundary discretization.

M5 first constructs `free_boundary_anchor` at the same PF currents, continuum
`I_p` target, and axis-pressure target. It must compare this result with the
immutable `forward_matched_anchor` after gauge alignment. Bridge gates are fixed
before the solve:

- axis and limiting-saddle displacement no larger than `2e-3 R_hat` each;
- LCFS bidirectional maximum distance no larger than `3e-3 R_hat`;
- LCFS area relative difference no larger than `1e-2`;
- maximum core-field difference no larger than `1e-2` of the forward flux span;
- relative changes in `a` and nonzero `b` no larger than `2e-2`.

These are model-bridge qualification limits, not nonlinear convergence
tolerances. Failure blocks M5 qualification and requires review; the solver may
not tune away a residual or silently redefine the old baseline. Once accepted,
only `free_boundary_anchor` is the exact model's zero-perturbation state. Both
anchor IDs and their complete difference table remain in every derived result.

### Gauge

All equations and convergence gates are gauge invariant. During output the
accepted result is shifted to `psi_axis=0`; no iteration may use that presentation
choice as an extra physical constraint.

## LCFS and topology policy

Define oriented flux

\[
\rho=\frac{\psi-\psi_a}{\psi_b-\psi_a}.
\]

The plasma core is the axis-connected nested region `0 <= rho <= 1`. The tracked
axis must be a definite Hessian extremum. A diverted LCFS is the first
axis-connected topological loss of nested surfaces along the oriented flux
direction and is set by a Hessian-indefinite stationary point.

For the baseline, no physical limiter is supplied, so success requires such a
limiting saddle. An outermost closed contour invented from the computational box
is forbidden. Limited equilibria require a user-provided limiter and a separate
model/configuration flag.

All stationary candidates are retained with position, flux, gradient, Hessian,
classification, and continuation distance. Selection follows, in order:

1. continuity from the previously accepted axis and limiting branch;
2. actual boundary of the axis-connected nested core;
3. oriented first topological loss, not lowest coordinate or longest contour;
4. declared balanced-double-null equality tolerance when two saddles jointly
   limit the same core.

Unequal upper/lower saddles are not automatically a double null. If two
physically plausible branches remain after step reduction, return
`ambiguous_topology`; never choose silently.

## Continuation and supported question

This is a static path-following model, not a time-dependent discharge model.
Given starting currents `I_0` and requested currents `I_1`, trace

\[
I(s)=I_0+s(I_1-I_0),\qquad 0\le s\le1.
\]

Each accepted step is the initial state for the next. Predictor/corrector and
adaptive step control reduce the step on residual growth, critical-point loss,
or topology-margin collapse. A rejected step leaves the last accepted state
immutable. Exhausting the minimum step returns failure at a reported `s<1`.

Before M6, the public exact supported domain is empty: even the anchor is still a
qualification artifact, and every nonzero M5 path is
`experimental_unqualified`. M4 may report an internal frozen-source Taylor and
topology trust radius, but that radius is not an exact-equilibrium range.

M6 must emit `supported_current_domain.json` before product exposure. It names
the accepted anchor/current vector, per-group absolute bounds, a normalized
coupled trust-region metric, maximum validated coil-flux forcing relative to the
anchor flux span, topology/geometry margins, sampled/refined paths, and solver/
grid versions. A request must satisfy every bound. Outside requests return
`outside_qualified_current_domain`; values are never clipped or extrapolated.
The supported first release is therefore a measured branch-connected
neighborhood, not “all possible PF currents.”

## Result and failure semantics

Exact success is atomic and requires all of:

- finite field/source/profile arrays and declared `(NZ,NR)` order;
- converged nonlinear update and discrete PDE residual;
- free-space boundary residual;
- signed `I_p` and `p_axis` residuals;
- source support matching the axis-connected LCFS interior;
- a definite axis and valid limiting topology;
- closed/continuous LCFS with direct flux and containment checks;
- pressure and `F^2` validity;
- adequate domain and filament margins;
- a complete continuation path to `s=1`.

Terminal states are stable API values:

`converged`, `invalid_input`, `nonfinite_state`, `linear_solve_failed`,
`nonlinear_not_converged`, `continuation_step_underflow`, `no_magnetic_axis`,
`multiple_axis_candidates`, `no_closed_core`, `no_separatrix`,
`multiple_x_candidates`, `ambiguous_topology`, `topology_changed`,
`limiter_contact`, `domain_contact`, `source_support_mismatch`,
`current_constraint_failed`, `pressure_constraint_failed`,
`profile_invalid`, `unsupported_flux_orientation`,
`outside_qualified_current_domain`, and `conditioning_failure`.

Only `converged` has `success=true`. Failed results carry attempted diagnostics
and the immutable ID of the last accepted state, but never copy its field arrays
into the failed result.

## Exact GEQDSK permission

M6 solver convergence alone does not permit export. It must separately set
`exact_geqdsk_qualified=true` after revalidating SI scaling, integrated CURRENT
and sign, pressure/F profiles, QPSI on interior surfaces and the existing
last-interior exact-X policy, COCOS 3 and `2*pi`, boundary flux/orientation,
non-square R-fastest PSIRZ, internal round-trip, and both maintained third-party
read/write paths. Until that gate exists and passes, exact and preview results
both have `geqdsk_export_allowed=false`.

## Explicitly separate future models

The following are legitimate but different physics and therefore are not hidden
options of the default:

- fixed `a,b` derivatives, allowing `I_p` and `p_axis` to change;
- fixed `I_p` and source-term ratio, allowing `p_axis` to change;
- fixed poloidal beta plus `I_p`;
- limited equilibria with a real limiter;
- conducting-wall/free-boundary coupling;
- coil-circuit voltage/inductance and plasma evolution;
- profile reconstruction from measurements.

They require new model IDs, inputs, validation, and migration records.

## External basis for the decision

FreeGS documents a nonlinear Picard construction from coils, plasma profiles,
shape constraints, domain, and numerical methods, plus a free-space Green
boundary integral and pressure-axis/current constrained profiles:
[FreeGS 0.8.2 creating equilibria](https://freegs.readthedocs.io/en/stable/creating_equilibria.html).

TokaMaker provides an independent unstructured finite-element free-boundary
implementation and cross-code verification route:
[TokaMaker primary paper](https://arxiv.org/abs/2311.07719). An adaptive Newton
formulation emphasizes the nonlinear moving boundary and global plasma-current
constraint, and motivates a fallback beyond simple Picard iteration:
[adaptive Newton free-boundary paper](https://arxiv.org/abs/2407.03499).

These sources support the architecture and benchmark strategy; they do not
override this project's frozen signs or normalization.
