# Stage 1, Stage 2, and Stage 2.5 final report

## Outcome

The requested milestone is complete:

- Stage 1: source audit, formula/code mapping, frozen physics/numerical/I/O
  specifications, discrepancies, and validation plan;
- Stage 2: independent Python Solov'ev coefficient construction, robust LCFS and
  matching geometry, plasma Green integral, PF-current solution, total flux,
  four paper-case regressions, standard outputs, and convergence studies;
- Stage 2.5: explicit SI normalization, physical profiles, independently checked
  CURRENT, validated QPSI, strict GEQDSK writer/reader, non-square order tests,
  round-trip, independent fixed-width parsing, CLI, metadata, and canonical file.

The implementation stops here. It contains no browser/UI, React/Vue/Next.js,
TypeScript, WebAssembly, PF-current-change inverse LCFS calculation, or general
free-boundary solver.

Branch: `codex/solovev-stage-1-2-2.5`.

Milestone validation commit: `9da716b` (`test: freeze canonical GEQDSK validation`).
The final documentation/handoff commit follows it.

## Stage 1 source analysis

### Inventory and preservation

- Audited all `3618` supplied paths representing `808` unique byte contents.
- Generated a path-complete CSV manifest, SHA-256 list, and content profiles.
- Reviewed all pages of the POP paper and GEQDSK format note, all four unique
  Mathematica notebooks, seven unique MATLAB files, 62 unique Fortran files,
  numeric inputs/outputs, and unique PDF/EPS/PNG evidence.
- All 18 unique `constants.f90`/`mycoil.f90` source pairs passed syntax-only
  compilation in the available compiler environment.
- Final `sha256sum -c --quiet reference/original_checksums.sha256` completed with
  exit status zero. No original source or data file was modified or deleted.

Mathematica and MATLAB were unavailable as expected. Their text was analyzed and
their algorithms were independently reproduced in Python; no unauthorized
software was installed.

### Actual source roles

- Mathematica defines the particular/homogeneous Solov'ev solution, derivatives,
  geometry constraints, and analytic coefficients.
- MATLAB evaluates the analytic grid and extracts/reorders LCFS, matching
  surface, and legacy matching points using `contour`/`contourc` conventions.
- Fortran integrates `J_phi` through the axisymmetric Green kernel, constructs
  plasma and unit-coil flux responses, solves PF currents, and writes component/
  total fields.

The detailed mappings are in `MATHEMATICA_ANALYSIS.md`,
`MATLAB_CONTOUR_ANALYSIS.md`, `FORTRAN_MATCHING_ANALYSIS.md`, and `CODE_MAP.md`.

### Frozen physics

The verified conventions are:

\[
\psi=R A_\phi=\Phi_p/(2\pi),
\quad B_R=-\psi_Z/R,
\quad B_Z=\psi_R/R,
\]

\[
\Delta^*\psi=\psi_{RR}-\psi_R/R+\psi_{ZZ}=aR^2+b,
\]

\[
-dp/d\psi=a,\qquad -F,dF/d\psi=b,
\qquad J_\phi=-aR-b/R.
\]

SciPy complete elliptic integrals receive `m=k^2`. GEQDSK flux is Wb/rad and
does not receive an extra `2*pi`; total poloidal flux in Wb is a separate,
explicit conversion.

## Stage 2 reference implementation

### Independent coefficient and geometry methods

- SymPy expressions/automatic derivatives/high-precision solve and an independent
  hand-written NumPy basis/matrix solve agree.
- All nine homogeneous bases pass exact Grad-Shafranov operator checks; the stale
  `2 Z^2` high-order expression fails and is rejected in favor of `2 Z^4`.
- Coefficient outputs include full matrices/RHS, SVD rank/condition, residuals,
  axis/X gradients, Hessians, and NumPy/SymPy differences.
- LCFS candidates are screened by closure, axis containment, analytic flux,
  midplane geometry, X relation, and topology. No first/longest-contour shortcut
  is used.
- Matching surfaces use gauge-invariant
  `psi_a+(1-eta)(psi_X-psi_a)`, deterministic arclength samples, and independent
  ray roots.

### Green integral and PF match

- The production ring kernel uses high-accuracy SciPy `ellipk(m)`/`ellipe(m)`.
- Reciprocity, vertical symmetry, far-field behavior, current linearity,
  superposition, singular/regularized behavior, and epsilon sensitivity are
  tested.
- Plasma current uses explicit LCFS masking and recorded quadrature weights.
- Symmetric coil pairs are explicit shared-current groups; asymmetric filaments
  remain independent.
- SVD diagnostics reject rank deficiency, nonfinite values, fatal conditioning,
  and excessive residuals.
- Plasma, coil, analytic, and total flux remain distinct on one `(NZ,NR)` grid;
  total equals plasma plus coil exactly.

### Reproduced cases

| Case | `psi_X` hat | `I_p` hat | PF rank / condition | dense match max/span | LCFS max/span |
|---|---:|---:|---:|---:|---:|
| symmetric `Z_X=0.06` | `1.0281793155e-4` | `-1.3930602383e-3` | `7 / 1.04806e9` | `2.75533e-3` | `3.06012e-3` |
| symmetric `Z_X=0.08` | `1.3260096981e-4` | `-1.8212640923e-3` | `7 / 4.08350e8` | `1.99420e-3` | `2.04008e-3` |
| asymmetric, lower limiting X | `9.1549135213e-5` | `-1.2113219988e-3` | `14 / 1.15999e10` | `2.03987e-3` | `3.09491e-3` |
| non-unit triangularity | `8.7725212098e-5` | `-1.2025663529e-3` | `7 / 2.15700e9` | `7.42392e-3` | `7.68632e-3` |

The asymmetric upper saddle has flux `1.5629511545e-4`; it is stationary but not
on the limiting LCFS. The triangularity X point is `(0.98,0.06)`, not the stale
Fortran label `(0.95,0.06)`.

PF condition warnings are retained. These systems are full rank and below fatal
thresholds, but individual coil currents should not be interpreted as high-digit
engineering values.

### Legacy reproduction and discrepancies

The saved currents solve the correctly reconstructed archived RHS to maximum
absolute residual `3e-15 ... 4e-14`; legacy `B.dat` stores plasma flux, not RHS.
High-accuracy Green responses differ from archived matrices by at most `7.21e-8`
relative because unsuffixed constants inside the old REAL*8 Carlson routines were
first evaluated in default REAL. A test-only literal-preserving translation
reproduces those matrices within `5e-13` relative.

All 19 source/spec conflicts are recorded in `DISCREPANCIES.md`. The most
important are source-profile signs, stale triangularity/high-elongation labels,
unequal asymmetric saddles, legacy contour/source roles, REAL-literal precision,
the reply-era extra `2*pi`, and two minor GEQDSK-note declaration/spelling errors.
No item still requires a human physics decision; `DECISIONS_NEEDED.md` remains
explicitly empty.

### Convergence

The frozen standard scan covers 50/100/200 source grids, eta `1e-2...1e-6`,
14/28/50/100/200 matching points, 128/256/512/720 curve samples, and Green
epsilon squared `0...1e-8`.

| Scan | Comparison | Observed relative change | Gate |
|---|---|---:|---:|
| plasma source grid | current, 100 vs 200 | `1.0654e-4` | `5e-4` |
| plasma source grid | PF L2, 100 vs 200 | `3.1946e-2` | `5e-2` |
| eta | PF L2, `1e-5` vs `1e-6` | `1.0168e-3` | `5e-3` |
| matching points | PF L2, 100 vs 200 | `7.5795e-3` | `1e-2` |
| curve samples | 512 vs 720 | `0` | `1e-10` |
| Green epsilon | maximum PF L2 | `4.0240e-4` | `1e-3` |

## Stage 2.5 SI and GEQDSK

### SI conversion

All factors are centralized in `solver/reference/units.py`:

\[
R=R_{ref}\hat R,\quad
\psi=R_{ref}^2B_{ref}\hat\psi,\quad
p=B_{ref}^2\hat p/\mu_0,
\]

\[
F=R_{ref}B_{ref}\hat F,\quad
J_\phi=B_{ref}\hat J_\phi/(\mu_0R_{ref}),\quad
I=B_{ref}R_{ref}\hat I/\mu_0.
\]

The manufactured-field and independent SI circular-loop vector-potential tests
settle the single-`2*pi` convention.

### Profiles and CURRENT

- Pressure and F require explicit reference surfaces and values.
- `PPRIME=-a B_ref/(mu0 R_ref^2)` and `FFPRIM=-b B_ref`.
- Negative `F^2` is fatal. Negative pressure is never clipped; it follows an
  explicit error/experimental policy.
- CURRENT is the computed LCFS `J_phi` integral in SI, not a user replacement.
- The Ampere-loop current provides an independent cross-check and the declared
  current sign is only an assertion.

### QPSI

Signed Q is derived as `d Phi_t/d Phi_p` with `Phi_p=2*pi*psi`:

\[
q=\frac{sign(\psi_b-\psi_a)}{2\pi}
\oint\frac{F}{R|\nabla\psi|}dl.
\]

The magnetic-axis value uses the Hessian limit. Interior values use ray-root
surfaces and analytic gradients; an independently arranged field-line advance
integrand and marching contours validate them. The exact X-point is never
integrated. The final array element explicitly holds or extrapolates from strictly
interior values according to configuration.

The symmetric Q convergence changes are `2.64241e-3` for 96->192 rays and
`6.74914e-4` for 192->384. At high curve resolution, 101x103 -> 301x303 marching
grid refinement reduces the independent difference from `4.92870e-4` to
`1.95098e-5`.

### Canonical GEQDSK result

Explicit demonstration scales are `R_ref=1.7 m`, `B_ref=3.2 T`,
`RCENTR=1.7 m`, and `BCENTR=+3.2 T`. The file uses `NW=65`, `NH=67`,
`NBBBS=722`, `LIMITR=0`.

| Quantity | Result |
|---|---:|
| g-file SHA-256 | `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5` |
| `SIMAG` | `0 Wb/rad` |
| `SIBRY` | `9.508602309906528e-4 Wb/rad` |
| `CURRENT` | `-6030.577904881337 A` |
| current Ampere difference | `1.65663e-4` relative |
| axis total-flux error/span | `5.94357e-6` |
| LCFS max error/span | `3.06012e-3` |
| interior max error/span | `9.91318e-4` |
| Q axis | `10.129329002311723` |
| Q boundary-held value | `19.817469818985213` |
| Q formula difference | `6.00781e-4` relative |
| Q ray/contour difference | `3.63164e-5` relative |

Writer/reader round-trip, `6a8,3i4`, `5e16.9`, `2i5`, E/D exponent reading,
R-fastest PSIRZ order, `NW!=NH`, boundary pairs, and `LIMITR=0` pass. A separate
fixed-width parser that shares no production-reader tokenization accepts the file.

The file status is `experimental_unvalidated`, `production_ready=false`. The
only release qualification blocker is absent third-party/external-sample
compatibility evidence. The project does not misrepresent its own reader/writer
agreement as external ecosystem proof.

## Commands and final verification

Normalized baseline:

```text
python -m solver.reference.cli \
  --case reference/inputs/symmetric_baseline.json \
  --output output/symmetric_baseline
```

GEQDSK export and validation:

```text
python -m solver.geqdsk.cli export \
  --result output/symmetric_baseline/result.json \
  --config reference/inputs/geqdsk_physical_scale.json \
  --output output/symmetric_baseline/gfile
python -m solver.geqdsk.cli validate output/symmetric_baseline/gfile
python -m solver.geqdsk.cli inspect output/symmetric_baseline/gfile
```

Final test command:

```text
MPLCONFIGDIR=/tmp/openfusionlab-matplotlib python -m pytest -q
```

Result: `198 passed in 52.44s`, with no skips or failures:

- 115 unit tests;
- 19 regression tests;
- 6 convergence tests;
- 58 GEQDSK tests.

Original integrity command:

```text
sha256sum -c --quiet reference/original_checksums.sha256
```

Result: exit status zero for all frozen paths.

## Remaining work and recommendation

Required milestone work is complete. Remaining release qualification is to run a
maintained third-party GEQDSK parser and compare with an externally known sample.
That work should not change frozen normalization, signs, `2*pi`, original sources,
or accepted outputs without a discrepancy/revalidation cycle.

The next milestone is an independent read-only scientific review. After review,
the project may separately scope PF-current perturbation -> new LCFS. Browser and
WebAssembly work should begin only after that inverse-physics milestone is
reviewed. This implementation intentionally stops before both.
