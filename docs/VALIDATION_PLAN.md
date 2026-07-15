# Validation plan

## Validation philosophy

No figure is an acceptance test. Every major result has at least one independent
formula, implementation, data source, or numerical method. Tests distinguish:

- **unit correctness**: one formula/function at controlled points;
- **cross-implementation correctness**: independently written routes agree;
- **regression**: selected immutable paper artifacts are reproduced;
- **convergence**: error changes consistently with numerical resolution;
- **external compatibility**: a method not sharing this writer/reader accepts the
  result.

A failed criterion produces an explicit failure status; it is not hidden by a
warning or an old output file.

## Provenance and source audit

1. Regenerate `reference/source_manifest.csv` and
   `reference/original_checksums.sha256`; require 3618 paths and 808 unique hashes
   unless an intentional source addition is documented.
2. Regenerate `reference/source_artifact_profiles.csv`; compare row counts,
   numeric shapes, and absence/presence of nonfinite tokens.
3. Verify no original-source checksum changes after implementation/tests.
4. Keep exact path/hash citations for every imported regression fixture.

This guards against accidentally validating against a modified or stale copy.

## Independent qualification gate

Before activating any changed-PF-current model, run the M2 standalone audit and
its mutation suite. The independent module must not import `solver.*`; the four
constraint systems must be full rank; direct angular and elliptic Green paths,
boundary and area current quadratures, arclength and coarea q paths, ten
asymmetric PSIRZ samples, third-party COCOS identification, and frozen checksums
must pass. Mutations cover sign, high-order power, `k`/`m`, gauge, rank,
topology, nonfinite success, and R/Z serialization. A critical-risk detached
review of the immutable implementation commit is mandatory.

The qualification report must recompute, rather than trust, the stored
source-grid, eta, matching-count, curve-count, and epsilon convergence metrics.
Its overall verdict must depend on artifact hashes, critical-point classes,
derivative errors, four-case geometry, exact PF target, Green far-field and
regularization, COCOS/sign/profile fields, Q-to-gfile agreement, and the
configured/serialized endpoint method. A byte-for-byte report-regeneration test
must also pass when raw sources are reached through relocated worktree symlinks.
Every ignored raw file actually consumed by the report must be resolved through
`reference/original_checksums.sha256` and participate in the final verdict; a
separate shell checksum run remains defense in depth.

## Analytic equation and basis

### Symbolic operator tests

- Apply (Delta^*=\partial_{RR}-R^{-1}\partial_R+\partial_{ZZ}) to the
  particular solution and require exact simplification to (aR^2+b).
- Apply it to paper basis (psi_1ldots\psi_9) and require exact zero.
- Assert the high-order leading term is (2Z^4); demonstrate the stale (2Z^2)
  expression fails the homogeneous equation.

### Value and derivative tests

At deterministic edge points and seeded random points with (R>0):

- independent NumPy values versus SymPy high-precision values;
- all first and second derivatives versus SymPy;
- selected derivatives versus complex-step or high-order centered differences;
- parity: (psi_{1-4,8,9}) even in Z, (psi_{5-7}) odd in Z;
- logarithm/domain error for (R\le0).

Reference tolerances are `rtol=2e-12`, `atol=2e-13` for ordinary-scale values;
near-zero operator tests use explicit absolute bounds.

## Coefficient systems and constraints

For each four-term symmetric, seven-term asymmetric, and six-term triangularity
case:

1. build matrix/RHS independently in SymPy and NumPy;
2. compare every element and ordering;
3. report singular values, rank, condition number;
4. solve with high-precision SymPy, direct NumPy, and SVD least squares;
5. compare coefficients after normalizing the same flux gauge;
6. directly re-evaluate every value/gradient constraint;
7. evaluate axis and X Hessians/classification;
8. compare (psi_X) and midplane fluxes with checked-in source decimals.

Regression values are listed in `MATHEMATICA_ANALYSIS.md`. The triangularity
matrix's (sim3.88\times10^7) condition number requires residual/geometry checks,
not bitwise coefficient equality. Coefficient constraints must be below the
fatal limits in `NUMERICAL_METHOD.md`, with paper cases expected at (10^{-11})
absolute scale or better.

## Magnetic axis and X points

- Verify target gradient norm and Hessian type analytically and numerically.
- Search a local neighborhood independently for stationary points; confirm the
  target is not merely an imposed but inaccurate coordinate.
- For symmetric cases confirm mirrored X coordinates/flux/Hessian parity.
- For asymmetric case explicitly confirm lower and upper saddle fluxes are
  unequal and that the lower is the limiting boundary saddle.
- For triangularity reject stale (R_X=0.95) and accept (R_X=0.98).

## LCFS geometry

### Marching-contour checks

- enumerate all candidates and retain rejection reasons;
- require axis containment, closure, finite area, correct midplane crossings and
  limiting-X relation;
- directly evaluate analytic flux on all vertices;
- compare area, perimeter, R/Z extrema, and intersections with source polygons;
- check deterministic orientation/start normalization.

### Independent ray checks

- generate the same interior level by ray/Brent roots;
- compare area/perimeter and bidirectional nearest-curve maximum;
- verify every ray point's direct flux residual;
- handle X-directed separatrix rays by tangent-root logic/supplied saddle.

### Regression quantities

Compare coordinates only after canonical resampling; also compare scalar geometry
so a shifted start vertex cannot fail a correct curve. Baseline source polygons
provide approximate targets, not exact truths, because the asymmetric and
triangularity scripts deliberately offset the separatrix level.

## Matching surface and points

- Verify gauge-invariant level equals legacy `(1-eta)*psiX` in axis-zero cases.
- Require closedness, axis containment, no self-intersection, and area strictly
  below LCFS area.
- Generate both marching and ray versions and compare them.
- Verify fixed-count arc-length spacing uniformity and no duplicate terminal
  point.
- Check direction/start metadata and direct flux at every point.
- In `legacy_reference` mode, reproduce exact input points and separately report
  their nonuniform arc spacing.

Point-count scans include at least 7/14 legacy-equivalent counts and larger
overdetermined counts (for example 28, 56, 112 where cost permits).

## Green function

### Formula tests

- Compare direct Python algebra with a test-only translation of Fortran lines for
  representative ((R,Z,R',Z')).
- Verify SciPy receives (m=k^2), not modulus (k), by comparison to high-
  precision `mpmath`/SymPy special functions at selected values.
- Check exchange reciprocity (G(x,x')=G(x',x)).
- Check evenness under (Z-Z'\mapsto-(Z-Z')).
- Check linearity in current and exact multi-coil superposition.
- Check finite far-field trend and small-(m) behavior.
- Assert coincident unregularized filament evaluation fails cleanly.
- Assert regularized plasma values contain no NaN/Inf.

### Epsilon tests

Scan surrounding decades about (10^{-12}) and report plasma flux/current
sensitivity. Distinguish `epsilon_hat2` from a physical filament radius. A result
that is dominated by epsilon at the working integration resolution is not
converged.

## Plasma current and flux integration

1. Unit-test (J_\phi=-aR-b/R) and its relation to the GS source.
2. Validate polygon mask at known inside/outside/boundary points.
3. Integrate simple manufactured constant/polynomial functions over rectangles
   and analytic polygons to test trapezoidal weights and axis order.
4. Compare signed (hat I_p) with an independent vertical-boundary/nested
   quadrature.
5. Compare plasma flux at matching points using tensor-grid and nested midpoint
   integrations.
6. Scan 50, 100, 200 and optional higher source grids; report Richardson-like
   differences where behavior is monotone.
7. Vary boundary-cell policy where it materially affects current.

The same LCFS, (J_\phi), and quadrature metadata must feed both plasma flux and
CURRENT. The asymmetric legacy use of the inner matching surface is reproduced
only as a named regression variant, never as the primary physical integral.

## Coil response and PF currents

### Unit response

- compare each response column with explicit sums of physical filaments;
- confirm symmetric group equals upper plus lower response;
- confirm asymmetric group is one filament and does not include the unused mirror;
- test current scaling/sign and column permutation behavior.

### Matrix and solve

- require finite matrix/RHS and expected shapes;
- compare SVD rank/condition with independent NumPy/SciPy computations;
- reconstruct four checked-in systems from `A.dat`, `B.dat`, `eta`, and `psiX`;
- reproduce saved current residuals at (3\times10^{-15}) to
  (4\times10^{-14}), recognizing `B.dat` stores plasma flux;
- compare current vectors with originals at a tolerance informed by condition
  number and integration-grid equality;
- require fit and dense hold-out residual thresholds;
- inject rank-deficient, NaN, Inf, underdetermined, and excessive-condition cases
  and require explicit failure.

## Flux decomposition and grid order

- assert `psi_total == psi_plasma + psi_coils` elementwise;
- retain analytic Solov'ev flux separately and compare it inside the LCFS;
- test vacuum (Delta^*\psi\approx0) away from currents and source relation
  inside plasma;
- run at least one `NR != NZ` case with an asymmetric manufactured field
  `1000*Z_index + R_index` to detect transposition;
- verify CSV, NPZ, plotting, and GEQDSK views refer to the same physical nodes;
- compare legacy fields only after resolving their center/endpoint mismatch.

## Paper-case regression

The regression suite covers:

1. symmetric (R_X=0.95,Z_X=\pm0.06);
2. high-elongation symmetric (Z_X=\pm0.08);
3. asymmetric lower ((0.95,-0.06)), upper ((0.94,0.07));
4. non-unit triangularity (R_X=0.98,Z_X=\pm0.06,
   R_i=0.95,R_o=1.05);
5. saved alternative PF coil-position sets;
6. eta and integration-grid trends.

Compare coefficients, (psi_X), critical points, midplane intersections, LCFS
and matching area/perimeter, PF currents, dense residuals, selected fixed-grid
flux values, current, and field summary hashes/statistics. Figures validate only
topology/visual sanity when the paper gives no exact numbers; claims will say
“qualitative” rather than “numerically identical”.

## Convergence reporting

Every convergence row records:

- configuration and exact changed parameter;
- coefficients and critical flux (expected invariant to integration grid);
- LCFS/matching geometry deltas;
- signed plasma current;
- every PF current and vector norm/difference;
- fitting and hold-out errors;
- selected flux values/statistics;
- elapsed time and peak/chunk configuration;
- success/warnings.

Required scans are source grid 50/100/200, eta, matching-point count, contour grid
and curve-resampling count, and Green epsilon. Nonmonotone or plateauing trends
are reported, not discarded.

## SI normalization and 2π validation

### Dimensional derivation tests

For arbitrary non-unit (R_{ref},B_{ref}), verify forward/inverse conversions for:

- R/Z;
- Wb/rad flux;
- pressure;
- F in m T;
- current density A/m²;
- filament/plasma current A.

Check every formula dimensionally and numerically. Use values chosen so omission
of (R_{ref}), (B_{ref}), (mu_0), or a sign cannot accidentally pass.

### Independent magnetic-field/2π checks

1. Convert an analytic (psi) and compare (B_R=-\psi_Z/R),
   (B_Z=\psi_R/R) before and after SI scaling.
2. Compare a circular-loop (psi=RA_\phi) against an independent standard
   vector-potential formula containing (mu_0/(2\pi)).
3. Integrate/compare a poloidal flux convention test in Wb/rad versus total Wb;
   require exactly one (2\pi) conversion when explicitly requested and none in
   GEQDSK `SIMAG/SIBRY/PSIRZ`.
4. Test q formula/sign with a manufactured analytic equilibrium where the expected
   scaling is known.

Any unresolved (2\pi) conflict blocks production-ready GEQDSK status, even if
text round-trip succeeds.

## Pressure and F profiles

- require explicit reference surface/value and F branch sign;
- compare analytic derivative with finite differences on the GEQDSK psi grid;
- verify `PRES/PPRIME` and `FPOL/FFPRIM` reconstruction consistency;
- reject negative (F^2);
- apply explicit error/warning policy for negative pressure, never clip silently;
- test both increasing and decreasing flux array conventions.

## GEQDSK format and reader/writer

### Fixed-format writer tests

- first line exactly compatible with `6a8,3i4` and correct `NW,NH`;
- floats in `5e16.9`, maximum five per line;
- boundary counts in `2i5`;
- exact field order and repeated scalar fields;
- `PSIRZ` ordered `((psirz(i,j),i=1,nw),j=1,nh)`;
- no rectangle masquerading as limiter;
- boundary duplicate endpoint removed and orientation/closure documented.

### Reader tests

- E and D exponents, signed exponents, varied line breaks/width where values remain
  parseable;
- five-per-line standard files;
- all counts/array lengths and trailing boundary/limiter points;
- malformed/truncated files fail with field-specific diagnostics.

### Round trip

Internal equilibrium -> writer -> reader -> compare every scalar/array/boundary
within format precision. Include `NW != NH` and a manufactured non-symmetric
PSIRZ field. Writer/reader agreement is necessary but not sufficient.

### Independent compatibility

Use a separately implemented test parser that does not call production reader
tokenization/model code. If a maintained external open-source GEQDSK parser is
available project-locally, run it as an additional check. The supplied repository
contains no known external g-file sample, so external-sample compatibility remains
a release blocker unless one is added; this does not block an explicitly
experimental Stage 2.5 file.

## GEQDSK CURRENT

- compute SI CURRENT by integrating SI (J_\phi) inside LCFS;
- compare against normalized-current conversion of (hat I_p);
- scan integration grids and boundary policy;
- cross-check with a boundary/poloidal-field/Ampere method where numerical
  geometry permits;
- verify configured sign convention and reject an unexplained sign mismatch;
- test that an override cannot masquerade as computed current.

## GEQDSK LCFS and limiter

- convert every boundary point to m and reevaluate SI PSIRZ/normalized analytic
  flux;
- require continuity, no duplicate terminal point, axis containment, declared
  counter-clockwise orientation, and boundary flux error;
- test `LIMITR=0`, user limiter, and explicitly marked demonstration limiter;
- ensure output-grid rectangle is never inserted implicitly.

## Q profile

Q is validated separately from basic g-file formatting.

### Primary method

On strictly interior closed surfaces, evaluate the convention-derived line
integral using canonical resampling, analytic/validated gradients, and signed F.
Do not integrate through the X-point singularity.

### Independent checks

- ray-parameterized integration versus marching-contour arc integration;
- field-line ODE/toroidal-advance tracking on selected surfaces;
- near-axis limit from the local Hessian (after convention/sign derivation);
- surface-resampling and contour-grid convergence;
- continuity and sign across the profile;
- last valid interior level followed by a documented boundary extrapolation, not
  direct X-point evaluation.

If formula/sign/(2\pi), axis limit, or independent tracking does not agree,
Q status is `experimental_unvalidated`, the sidecar says `production_ready=false`,
and QPSI is never filled with zeros or invented values.

## Test layout and commands

Expected suites:

```text
tests/unit/          analytic basis, derivatives, Green, responses, decomposition
tests/regression/    four primary cases and selected source artifacts
tests/convergence/   grid, eta, points, contour, epsilon
tests/geqdsk/        units, profiles, format, order, current, q, compatibility
```

One core command and one full command will be documented in README, nominally:

```text
python -m pytest tests/unit tests/regression tests/geqdsk
python -m pytest
```

Slow convergence tests carry a marker but are run before final handoff; skipped
tests and reasons are reported explicitly.

## Acceptance status vocabulary

- `success`: all required stage checks passed.
- `success_with_warnings`: allowed only for nonfatal documented sensitivity such
  as legacy-range condition numbers; all fatal thresholds still pass.
- `failed_validation`: finite computation completed but a required check failed.
- `failed_numerics`: rank, condition, root, integration, or nonfinite failure.
- `blocked_missing_physics`: required scale/reference/sign/convention absent.
- `experimental_unvalidated`: file/result produced for study but cannot claim
  production readiness, especially Q/external compatibility.

The final Stage 1/2/2.5 report lists exact commands, counts, skips, warnings,
numerical errors, and any remaining blocker.

## M4–M6 changed-current validation gate

The exact validation matrix is in `M3_BENCHMARK_PLAN.md` and
`INVERSE_EQUILIBRIUM_NUMERICAL_SPEC.md`. Before any changed-current result is
called an equilibrium:

1. prove manufactured fixed-boundary stencil sign/order and second-order mesh
   convergence on `NR != NZ`;
2. compare cached free-space boundary values with independent direct Green
   quadrature and vary box size/Green epsilon;
3. converge the analytic-anchor current with two independent paths, build an
   exact free-boundary anchor at frozen PF currents, pass the frozen bridge gates,
   and recover that exact anchor at zero perturbation;
4. compare implicit local response with adaptive central finite differences and
   show the expected step-halving trend;
5. verify the preview geometry's second-order Taylor truncation against nonlinear
   frozen-source geometry; separately measure the generally first-order
   preview/exact model-form difference and demonstrate that preview is not
   self-consistent;
6. test nonlinear/PDE/boundary/current/pressure/support/profile/topology residuals,
   atomic result replacement, and every named failure mutation;
7. refine grid, box, continuation step, mask, contour, and path direction; run
   up/down and alternative partitionings of the same current path;
8. execute a convention-mapped FreeGS 0.8.2 comparison, plus TokaMaker or a
   provenanced published benchmark where practical;
9. perform a detached critical-risk adversarial review and freeze only the
   current/topology domain with zero open Critical/Major findings.

The M6 exact-GEQDSK gate separately reruns SI/CURRENT, profile, Q/endpoint,
COCOS/sign/`2*pi`, boundary, non-square PSIRZ, internal round-trip, FreeQDSK, and
eqdsk checks on the new anchor/response corpus. Generic nonlinear convergence
does not enable export.

Preview results remain `is_equilibrium=false` even when all preview tests pass.
Exact GEQDSK export stays disabled until M6 acceptance.
