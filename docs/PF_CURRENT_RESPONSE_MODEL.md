# PF-current response model

## Status and purpose

This document freezes M3, the physical meaning of changing prescribed PF coil
currents. It extends the qualified forward oracle without modifying it. Two
outputs are intentionally different products:

| Model ID | What changes | Physical claim | GEQDSK export |
|---|---|---|---|
| `frozen_source_preview` | PF vacuum flux and derived topology diagnostics | field/topology preview only | forbidden |
| `solovev_free_boundary_fixed_ip_paxis` | PF flux, plasma support, source coefficients, axis, saddles, LCFS, and profiles | self-consistent static equilibrium within the stated Solov'ev profile class | allowed only after M6 qualification |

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
I_p=\frac{B_{ref}R_{ref}}{\mu_0}\hat I_p.
\]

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

The zero perturbation must reproduce the frozen total field and topology exactly
within serialization tolerance. Preview failure never falls back to an old plot.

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

The default exact model preserves two signed/macroscopic quantities from the
accepted starting equilibrium:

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

For the canonical increasing-flux branch and zero boundary pressure,

\[
\hat p(\hat\psi)=a(\hat\psi_b-\hat\psi),
\qquad
a=\frac{\hat p_{axis}}{\Delta\hat\psi},
\]

and the signed current constraint gives

\[
\hat I_p=-aM_R-bM_{1/R},
\qquad
b=\frac{-\hat I_p-aM_R}{M_{1/R}}.
\]

The implementation uses an oriented normalized flux for either span sign; it
must reduce exactly to these equations for the qualified branch. It must reject a
zero/non-finite span, non-positive `M_1/R`, or a sign-inconsistent domain.

The associated toroidal-field profile is

\[
\hat F^2(\hat\psi)
=\hat F_b^2+2b(\hat\psi_b-\hat\psi),
\]

using the declared branch sign. Negative `p`, negative `F^2`, or inconsistent
profile derivatives is a failed equilibrium, never clipped data.

For the canonical baseline these frozen quantities are

- `I_p_hat = -0.001393060238262845` using the qualified source quadrature;
- `psi_axis_hat = 0` and `psi_boundary_hat = 0.00010281793155175745`;
- `p_axis_hat = 1.2 * (psi_boundary-psi_axis) =
  0.00012338151786210893`.

Grid refinement may produce a more accurate representation of the same physical
constraints. It must not silently redefine these target values.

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

The supported first release is the branch-connected neighborhood demonstrated by
M6; it is not “all possible PF currents.” Coil current bounds are explicit input
validation and supported-domain evidence, not hidden clipping.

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
`profile_invalid`, and `conditioning_failure`.

Only `converged` has `success=true`. Failed results carry attempted diagnostics
and the immutable ID of the last accepted state, but never copy its field arrays
into the failed result.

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
