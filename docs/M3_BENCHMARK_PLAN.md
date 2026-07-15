# M3 external and independent benchmark plan

## Principle

No one solver is its own oracle. M4–M6 use manufactured mathematics, the frozen
OpenFusionLab forward result, and convention-mapped external solvers. Plot similarity is never acceptance evidence.

## Benchmark layers

| Layer | Purpose | Independent quantity |
|---|---|---|
| manufactured fixed-boundary GS | stencil/sign/order | pointwise solution, residual, convergence order |
| free-space Green boundary | outer-boundary physics | direct chunked boundary integral at held-out nodes |
| analytic invariant and exact anchor | bridge to qualified oracle | continuum `I_p`, anchor field/coefficients, axis, X point, LCFS |
| finite-difference response | local derivative oracle | axis/saddle/intersection/shape derivatives per PF group |
| FreeGS 0.8.2 | independent free-boundary implementation | field, axis/X, LCFS, `I_p`, pressure, topology after convention mapping |
| TokaMaker/published data | independent discretization | selected field/topology/convergence quantities |

## FreeGS benchmark mapping

Use FreeGS as a development-only dependency and record its exact package version
and source. Configure:

- identical physical `R_ref`, `B_ref`, filament positions, group multipliers,
  and prescribed current signs;
- fixed pressure-axis and signed total-current constraints;
- a profile shape corresponding as closely as possible to constant Solov'ev
  derivatives;
- an enclosing free-boundary domain and explicit non-square output interpolation;
- an explicit COCOS/gauge conversion before comparison.

FreeGS documentation states that an equilibrium needs coils, plasma profiles,
shape information, a domain, and a numerical method; its default free boundary
uses a Green integral over the domain. See
[official FreeGS 0.8.2 documentation](https://freegs.readthedocs.io/en/stable/creating_equilibria.html).

If exact profile parameterization differs, compare governing residuals and
matched macroscopic constraints rather than pretending arrays should be equal.
Every mismatch table names the model difference.

## TokaMaker/published benchmark

TokaMaker is an unstructured finite-element implementation with published
analytic/cross-code verification. Prefer its maintained OpenFUSIONToolkit release
or a provenanced published input; do not copy its reader/solver into this project.
See the [primary TokaMaker paper](https://arxiv.org/abs/2311.07719) and
[OpenFUSIONToolkit v26.6 release](https://zenodo.org/records/20648824).

If installation requires heavy system dependencies, retain it as an optional M6
benchmark and use the published/manufactured route plus actual FreeGS execution.
Unavailability is a named limitation, not a skipped test reported as passed.

## Required comparison fields

- grid coordinates and explicit interpolation method;
- total/plasma/coil flux after one documented gauge shift;
- signed flux span, axis and all stationary-point classifications;
- LCFS midplane crossings, extrema, area, perimeter, and bidirectional distance;
- signed total current and pressure-axis residual;
- source coefficients/profile derivatives where meanings agree;
- nonlinear/PDE residuals, step count, convergence state, and topology state;
- units, COCOS, toroidal angle, `2*pi`, current, field, F, and q signs.

## Perturbation corpus

For each supported starting case, include:

1. exactly zero current change;
2. each independent PF group perturbed positively and negatively at derivative
   scale;
3. combined symmetric and vertical/asymmetric directions;
4. two nonlinearly separated magnitudes inside the supported branch;
5. a topology-margin case that succeeds with warnings;
6. no-axis/no-X/domain-contact/invalid-profile mutations that must fail.

Use step, mesh, box, contour, mask, and Green-epsilon refinement. Up-then-down
and two partitionings of the same current path test numerical hysteresis/path
dependence. M6 freezes only the domain for which all hard gates pass.

The zero-current-change tests are deliberately two-stage. First converge the
analytic starting-domain current so `a=1.2,b=-1.0` are an invariant; do not use
the legacy `100x100` current as continuum truth. Next construct the exact
free-boundary anchor at frozen PF currents and pass the predeclared bridge gates.
All exact zero perturbations reproduce that accepted anchor. Preview-versus-
exact comparison reports generally first-order model-form difference separately
from the preview geometry's second-order Taylor truncation.

## Acceptance

M6 requires actual execution of FreeGS and every internal independent layer,
zero unresolved Critical/Major review findings, and no sign/normalization/`2*pi`
conflict. A missing TokaMaker installation can yield only an explicit benchmark
limitation; it cannot erase the FreeGS/manufactured requirements.

Exact GEQDSK permission additionally requires the new equilibrium's SI CURRENT,
profiles, Q including exact-X endpoint policy, COCOS/sign/`2*pi`, non-square
PSIRZ, boundary, and internal/two-third-party round-trips. Solver convergence
alone is insufficient.
