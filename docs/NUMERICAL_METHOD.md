# Numerical method specification

## Principles

The reference implementation favors traceability and independent checks over
performance. Every important numerical stage returns its inputs, method,
tolerances, rank/condition or convergence diagnostics, warnings, and success
state. A later stage may optimize only after matching these frozen results.

All primary arrays use IEEE float64. The symbolic coefficient route additionally
uses SymPy exact expressions and at least 80 decimal digits when evaluating a
case. No routine may silently return a previous result after failure.

## Array and grid convention

For coordinate vectors

```text
R_hat.shape == (NR,)
Z_hat.shape == (NZ,)
```

every internal two-dimensional scalar field has

```text
field.shape == (NZ, NR)
field[j, i] == field(Z_hat[j], R_hat[i])
```

R is axis 1 and varies fastest in a C-order flattened row. `meshgrid` uses
`indexing="xy"`. This matches GEQDSK's inner-R/outer-Z serialization when a field
is flattened in C order, but the writer still performs and tests the mapping
explicitly. Every core test suite includes `NR != NZ`.

Grids are node-centered `linspace` vectors including declared endpoints. The same
vectors are used for analytic, plasma, coil, and total flux; legacy cell-center
and endpoint grids are never mixed.

## Analytic basis: independent implementations

### SymPy route

`symbolic_model` constructs the particular solution and paper-numbered basis as
symbolic expressions. It obtains first/second derivatives with `diff`, constructs
constraint functionals, solves/evaluates with high precision, and applies
(Delta^*) symbolically.

### NumPy route

`solovev_basis` hand-codes values and every derivative from the frozen tables in
`MATHEMATICA_ANALYSIS.md`. `coefficient_solver` independently assembles constraint
rows without calling SymPy or generated symbolic code.

At random (R>0,Z) points, the two routes compare values, first derivatives,
second derivatives, and operator residuals. Complex-step/central finite
differences provide a third local derivative check where the logarithm domain
permits it.

## Coefficient linear system

For constraint functionals ({\cal L}_k) and basis (h_j):

\[
A_{kj}={\cal L}_k[h_j],
\qquad d_k=t_k-{\cal L}_k[\psi_0].
\]

The NumPy route computes singular values first. Numerical rank uses

\[
\tau_{rank}=\max(M,N)\,\epsilon_{mach}\,s_{max}
\]

unless the case explicitly supplies a stricter tolerance. A square full-rank
system is solved with `numpy.linalg.solve`; `numpy.linalg.lstsq` supplies an SVD
cross-check. The SymPy high-precision solution is compared independently.

Diagnostics include the complete matrix/RHS, ordered unknowns and constraints,
singular values, rank, 2-norm condition number, absolute/relative residual,
coefficient differences, and every physical constraint residual.

Default fatal conditions are rank below the number of required coefficients,
nonfinite data, condition number at or above (10^{13}), or normalized constraint
residual above (10^{-8}). Condition number at or above (10^9) is a warning.
Reference-case regression uses tighter absolute constraint thresholds, normally
(10^{-11}) in normalized flux/derivative units.

## Critical-point classification

Target axis/X coordinates are never accepted from labels alone. The solver
evaluates gradient and Hessian:

- axis: gradient within tolerance, determinant positive, eigenvalues of the same
  sign, and containment inside nested contours;
- X point: gradient within tolerance and Hessian determinant negative;
- limiting X: its flux level produces the selected LCFS around the axis.

Reported fields include gradient norm, Hessian, eigenvalues/determinant, flux, and
classification. The default normalized gradient tolerance is (10^{-9}); paper
regression solutions are expected near (10^{-12}) or better.

## Flux-grid evaluation

Analytic evaluation is vectorized on `(NZ,NR)` arrays. The output stores R/Z
vectors rather than duplicating full coordinate matrices. All fields are checked
for shape and finiteness. The grid bounds must remain at (R>0) because of
(ln R), (1/R), and the axisymmetric Green function.

## Marching-contour extraction

Matplotlib's noninteractive Agg contour engine is the primary marching method.
All returned segments at one requested level are parsed; none is selected by
array position or vertex count. Candidate processing is:

1. drop nonfinite and consecutive duplicate vertices;
2. determine grid-scaled closure and explicitly close only for polygon tests;
3. compute signed area, perimeter, bounding box, self-intersection diagnostics,
   and axis winding/containment;
4. find midplane crossings and compare prescribed inner/outer locations;
5. directly re-evaluate analytic flux on every vertex;
6. compare distance to the limiting X point or declared interior offset;
7. test expected symmetry/asymmetry and topology;
8. apply documented rejection reasons, then a multi-feature score.

An ambiguity is fatal when two candidates pass physical gates without a material
score separation. “First”, “longest”, and “most points” are never sufficient.

Raw contours preserve engine order for diagnostics. Canonical exported curves are
counter-clockwise, start at the outboard-midplane maximum-R point, omit a duplicate
terminal point, and store closure metadata separately.

## Ray-root contour validation

For angles (	heta_l) around the magnetic axis, define

\[
f_l(\rho)=\psi(R_a+\rho\cos\theta_l,
Z_a+\rho\sin\theta_l)-\psi_{level}.
\]

The domain intersection supplies a finite maximum radius. The algorithm samples
outward adaptively to find the first physical root and refines it with Brent's
method. It rejects roots that leave the domain, cross an earlier surface, or
produce a discontinuous radial sequence.

For a strictly interior matching surface the root is simple. A separatrix ray
through an X point can have a double/tangential root; exact LCFS validation uses a
bounded minimum/root check and the supplied saddle coordinate rather than a sign
change alone.

Marching and ray curves are compared by area, perimeter, bidirectional nearest
distance/Hausdorff-like maximum, midplane crossings, and direct flux residual.

Near a separatrix, the contour level displacement can be smaller than the
bilinear interpolation error of a grid cell. In the high-order triangularity
case, a grid that misses the target X coordinates can therefore merge the closed
plasma branch with open separatrix legs even though the analytic topology is
unchanged. Reference grids are chosen so the prescribed X coordinates are grid
nodes and are refined until direct contour-flux error passes independently. The
ray-root curve remains the exported LCFS; grid alignment is not used as a
substitute for its analytic flux check.

## Arc-length resampling

After canonical orientation/start normalization, append the first point
temporarily, compute segment lengths and cumulative length, and linearly
interpolate R/Z at equally spaced periodic arc positions. The exported curve
omits the repeated endpoint. Degenerate zero-length segments are removed first.

Matching-point metadata includes cumulative arc length, normalized arc length,
normalized poloidal coordinate, direction, source method, and flux residual.
Symmetric pair-current cases can use a deterministic nonredundant half surface;
full-surface overdetermined fitting remains available and reports symmetry-related
row dependence.

## Matching level and eta

The implementation always uses

\[
\psi_m=\psi_a+(1-\eta)(\psi_X-\psi_a),
\quad 0<\eta<1.
\]

The surface must be closed, contain the axis, be nested inside the LCFS, and have
smaller area. `eta` is never changed automatically. The reference value is
(10^{-6}), with convergence scans over at least (10^{-2},10^{-3},10^{-4},
10^{-5},10^{-6}) where numerically feasible.

## Green function evaluation

The scalar/vector kernel computes (m=k^2), then calls
`scipy.special.ellipk(m)` and `ellipe(m)`. Input validation requires positive
field/source R, finite coordinates, nonnegative epsilon, and (0\le m<1) after
an explicitly bounded roundoff correction. A true unregularized coincident
filament is an error.

Evaluation is broadcast/vectorized in bounded chunks to control memory. It has
dedicated tests for:

- exchange reciprocity;
- (Z-Z') evenness;
- direct comparison with the Fortran algebra/Carlson result;
- (m) versus (k) argument semantics;
- current linearity and superposition;
- far-field decay/cancellation;
- epsilon sensitivity and finite output.

`green_epsilon_hat2` is recorded in every result. The reference starts from
(10^{-12}), matching Fortran, and scans surrounding decades.

## Plasma-domain mask and current

The source current is evaluated only inside the canonical LCFS polygon:

\[
J_\phi=-aR-b/R.
\]

The primary reference quadrature uses a rectangular R-Z node grid, point-in-
polygon mask, and tensor trapezoidal endpoint weights. The initial boundary policy
is center/node inclusion with boundary counted consistently; it is recorded in
metadata and tested by grid refinement. An optional fractional-cell-area method
may be added only as a validated improvement.

Signed normalized plasma current is

\[
\hat I_p=\iint_{\Omega_p}\hat J_\phi\,d\hat R,d\hat Z.
\]

The same weights/mask generate plasma flux at arbitrary field points. A separate
nested midpoint integration using ray/polygon vertical limits reproduces the
legacy Fortran strategy and serves as an independent reference for paper cases.

Convergence compares current, plasma flux at matching/diagnostic points, PF
currents, and timing across at least 50, 100, and 200 source-grid resolution.

## Coil response matrix

The scalar ring kernel always represents one physical filament. A coil-current
unknown owns one or more filament members with signed current multipliers.
Response column (i) is the sum over its group. This makes symmetric pairing
explicit and testable instead of hidden inside `Greenfunc`.

Matrix validation checks shape, finiteness, nonzero column norms, duplicate/nearly
dependent columns, SVD rank, and condition number.

## PF current solve

At M matching points and N unknown groups:

\[
A I=b,
\qquad b=\psi_m-\psi_{plasma}.
\]

- (M=N): SVD diagnostics followed by direct solve and least-squares cross-check.
- (M>N): SVD least squares via `numpy.linalg.lstsq`.
- (M<N): underdetermined and fatal for this milestone.

Default rank tolerance is the SVD rule above. Condition number at or above
(10^{13}) is fatal; (10^9) is a warning. The four original matrices fall in
the warning range but below the fatal threshold.

Fit diagnostics are

\[
r=AI-b,
\quad \|r\|_2,
\quad \frac{\|r\|_2}{\max(\|b\|_2,
\sqrt M|\psi_X-\psi_a|,\epsilon)},
\quad \max|r|,
\quad \operatorname{RMS}(r).
\]

Square paper-regression systems require normalized residual below (10^{-8}) and
normally reach (10^{-10}) or better. Overdetermined cases use an explicitly
configured fit tolerance and additionally must pass denser hold-out surface
validation; a small fit residual alone is not success.

## Dense matching/LCFS validation

Currents are reevaluated on a canonical surface with substantially more points
than used in fitting. The solver reports absolute, RMS, and flux-span-relative
errors on both matching surface and LCFS. It also evaluates analytic-versus-Green
total flux throughout an interior diagnostic grid. No PNG comparison participates
in success status.

## Total flux

On one explicit output grid:

\[
\psi_{total}=\psi_{plasma}+\psi_{coils}
\]

is computed elementwise and asserted exactly within floating-point arithmetic.
The analytic Solov'ev field is stored separately for interior validation. PDE
residuals use analytic derivatives where available and second-order finite
differences away from current jumps, LCFS, and filament singularities.

## Convergence studies

The standard report scans:

- source grids (50\times50), (100\times100), (200\times200) and optional
  higher resolution;
- `matching_eta`;
- matching-point count;
- raw contour grid/resampling count;
- Green epsilon.

For each scan it records coefficient invariance, LCFS/matching geometry, signed
plasma current, PF currents, fit/hold-out residuals, flux summaries, and elapsed
time. A scan can complete with a non-convergence status; it cannot be relabeled
successful by selecting an earlier row.

## Default tolerance registry

All values are serialized with the result and can be overridden explicitly by a
case. Defaults are starting acceptance limits, not hidden constants:

| Diagnostic | Warning | Fatal/default failure |
|---|---:|---:|
| coefficient/matching matrix condition | (10^9) | (10^{13}) |
| required rank | N/A | below number of unknowns |
| normalized coefficient constraint residual | (10^{-10}) | (10^{-8}) |
| target critical-point gradient norm | (10^{-11}) | (10^{-9}) |
| square matching normalized residual | (10^{-10}) | (10^{-8}) |
| direct ray-root flux residual / flux span | (10^{-11}) | (10^{-9}) |
| any NaN/Inf | N/A | immediate failure |
| nonpositive R, invalid epsilon/eta, invalid shapes | N/A | immediate failure |

Contour interpolation, dense LCFS error, integration convergence, and
overdetermined-fit limits depend on grid spacing/case scale and are supplied by
the case/validation suite. Their actual values and achieved errors are reported,
never silently relaxed.

## Success and failure state

Overall `success=true` requires successful coefficient, critical-point, geometry,
integration, matrix, current-solve, dense matching, and total-flux stages. Every
result also includes a machine-readable `status`, stage statuses, warnings, and
fatal reasons.

Fatal examples include rank deficiency, extreme condition, nonfinite values,
ambiguous LCFS, nonclosed/outer matching surface, missing coil positions, failed
source-mask construction, excessive residual, or convergence failure. Missing
Mathematica/MATLAB and unavailable unchanged legacy linking are not solver
failures because the Python reference is intentionally independent of them.

## M3 response/free-boundary numerical contract (not yet implemented)

`INVERSE_EQUILIBRIUM_NUMERICAL_SPEC.md` freezes the later implementation:

- M4: analytic/implicit plus central-finite-difference local response of the
  `frozen_source_preview`, with validity and topology margins;
- M5a–M5d: non-square structured grid, sparse inner GS solve, Green-integral
  free-space boundary, analytic PF flux, fixed-`I_p`/fixed-`p_axis` nonlinear
  closure, adaptive continuation, branch topology, and atomic failure results;
- M6: manufactured, grid/box/path convergence, mutation, zero-perturbation,
  and convention-mapped FreeGS/external qualification.

The initial exact nonlinear method is damped Picard with rejectable acceleration.
A Newton/shape-derivative fallback is allowed only as a separately tested method;
it cannot relax the PDE, boundary, current, pressure, source-support, LCFS, or
topology gates. A finite analytic basis is not the exact free-boundary model.
