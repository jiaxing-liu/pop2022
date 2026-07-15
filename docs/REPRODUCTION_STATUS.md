# Reproduction status

## Scope and status

The normalized Stage 2 forward pipeline now runs without Mathematica or MATLAB:

```text
target constraints -> dual coefficient solve -> analytic flux -> LCFS
-> interior matching surface -> plasma Green integral -> PF least squares
-> plasma/coil/total flux on one non-square grid
```

All four primary POP cases pass the frozen numerical success gates. The PF
currents below are the new 100/140-point full-surface arc-length least-squares
references, not a claim that the old square systems used the same matching
points. Exact reproduction of all four archived square response matrices and
currents is tested separately.

| Case | psi boundary hat | plasma current hat | PF rank / condition | fit relative residual | holdout max / span | LCFS max / span |
|---|---:|---:|---:|---:|---:|---:|
| symmetric baseline, X=(0.95,+/-0.06) | 1.0281793155e-4 | -1.3930602383e-3 | 7 / 1.04806e9 | 8.26498e-5 | 2.75533e-3 | 3.06012e-3 |
| symmetric high elongation, X=(0.95,+/-0.08) | 1.3260096981e-4 | -1.8212640923e-3 | 7 / 4.08350e8 | 6.29308e-5 | 1.99420e-3 | 2.04008e-3 |
| asymmetric, lower limiting X=(0.95,-0.06) | 9.1549135213e-5 | -1.2113219988e-3 | 14 / 1.15999e10 | 4.86134e-5 | 2.03987e-3 | 3.09491e-3 |
| nonunit triangularity, X=(0.98,+/-0.06) | 8.7725212098e-5 | -1.2025663529e-3 | 7 / 2.15700e9 | 2.55662e-4 | 7.42392e-3 | 7.68632e-3 |

The condition-number warnings are retained in successful results. None of the
systems is rank deficient, nonfinite, or above the configured fatal threshold.

## Independent M2 reconstruction

`qualification/independent_physics.py` reconstructs the analytic basis,
constraints, circular-loop response, boundary-moment current, surface roots,
SI/GEQDSK semantics, and q checks without importing the production solver. Its
machine-readable report qualifies all four cases and four supplied closer-coil
variants. The direct angular Green integral agrees with the elliptic expression
to `1.35e-15` relative and with its small-m series to `2.66e-12` in the far
field; archived PF matrices agree within `3.91e-8` relative; the raw-contour
boundary current and source-grid current differ by `3.36e-4`.

The triangularity boundary level has four midplane roots. The constrained
`0.95/1.05` middle pair encloses the magnetic axis; the wider outer pair is not
the target LCFS. This is now a topology regression rather than an implicit
contour-library choice. See `SCIENTIFIC_QUALIFICATION.md` for all tolerances and
the exact-X q conclusion.

The audit also independently recomputes every stored source-grid, eta,
matching-count, curve-count, and Green-epsilon convergence metric. All five
series retain finite full-rank rows and meet their frozen criteria.

## Coefficient and topology reproduction

- NumPy and 80/100-digit SymPy independently reproduce the four active
  coefficient sets. Maximum disagreement is about 2.2e-15 for the first three
  cases and 4.8e-9 for the high-condition triangularity system.
- All target axes are stationary minima and every supplied X point is a
  stationary saddle by direct Hessian classification.
- The asymmetric saddles are deliberately unequal in flux: the lower value is
  9.1549135213e-5 and the upper value is 1.5629511545e-4. Only the lower saddle
  lies on the reproduced LCFS.
- Ray-root LCFS points satisfy the analytic flux level to 1.4e-14 or better in
  the four regression configurations. The contour engine is an independently
  screened guide/validation method, not the exported geometry authority.
- The triangularity contour grid includes the target X coordinates exactly.
  Misaligned grids were shown to create a false branch merge when the requested
  level displacement was smaller than cell interpolation error.

## Legacy matching reproduction

For each archived square `A.dat`, the stored current solves the RHS reconstructed
from `(1-eta) psi_X - B.dat[:,3]` to roundoff. The high-accuracy SciPy response
differs from archived `A.dat` by at most 7.21e-8 relative. A test-only literal
translation of the original Carlson routines, including default-REAL parameter
evaluation before REAL*8 promotion, reproduces the archived matrices within
5e-13 relative. This closes the apparent Green-kernel discrepancy without
degrading the production implementation.

## Commands

Fast analytic, geometry, Green, PF, I/O, and output tests:

```bash
MPLCONFIGDIR=/tmp/openfusionlab-matplotlib python -m pytest -m "not slow" -q
```

Full four-case paper regression:

```bash
MPLCONFIGDIR=/tmp/openfusionlab-matplotlib python -m pytest \
  tests/regression/test_paper_cases.py -q
```

Canonical baseline output:

```bash
python -m solver.reference.cli \
  --case reference/inputs/symmetric_baseline.json \
  --output output/symmetric_baseline
```

## Stage 2 convergence

The required 50/100/200 source grids, eta, 14/28/50/100/200 matching rows,
128/256/512/720 curve resampling, and Green-epsilon scans now pass their declared
gates. Full data are frozen in
`reference/expected_outputs/symmetric_baseline_convergence.json` and interpreted
in `docs/CONVERGENCE_REPORT.md`.

Stage 2 implementation and verification are complete. Stage 2.5 SI/GEQDSK work
is also complete for the canonical symmetric baseline; see
`GEQDSK_VALIDATION.md`.

## M5 constrained free-boundary reproduction

The fixed-`Ip`/fixed-`p_axis` model constructs a self-consistent canonical
anchor at the frozen PF currents. Its continuum current is
`-0.0013928392334833437`; nonlinear/PDE/independent-Carlson-boundary residuals
are `6.86e-9`, `9.31e-10`, and `1.53e-9`. It passes every forward bridge gate,
including an actual nodal-source current check, and has state ID
`e3eb11a4...d83`.

Positive, negative, combined, refined and return paths all reach `s=1`.
Coarse/refined endpoint field disagreement is `6.36e-9` of anchor span and
return error is `8.83e-9`. Both refined paths enforce a true `1/16` maximum
step. Full evidence is in
`reference/expected_outputs/free_boundary_m5_qualification.json` and
`FREE_BOUNDARY_VALIDATION.md`.

These M5 nonzero states remain experimental and GEQDSK-forbidden pending M6
domain, external-solver, SI/profile/Q and file qualification. No web or portable
browser solver has started at M5.
