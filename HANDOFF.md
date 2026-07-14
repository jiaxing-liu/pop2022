# Current handoff

## Current milestone

Completed Stage 1, Stage 2, and Stage 2.5: forward Solov'ev equilibrium,
PF-coil matching, total flux, SI profiles/CURRENT/QPSI, and GEQDSK export.

The milestone is stopped for independent read-only review. Do not begin the
inverse/free-boundary or browser milestones in this handoff.

## Branch

`codex/solovev-stage-1-2-2.5`

## Last completed commit

Milestone implementation and frozen validation: `9da716b`
(`test: freeze canonical GEQDSK validation`). Final report/README/HANDOFF are the
documentation commit immediately following it.

## Completed

- Inventoried and checksum-froze 3618 original paths / 808 unique contents.
- Read and cross-checked the complete POP paper, GEQDSK note, Mathematica,
  MATLAB, Fortran, inputs, outputs, data, and figures.
- Froze physics, normalization, signs, `m=k^2`, Wb/rad, and single-`2*pi`
  conventions; recorded 19 discrepancies without changing originals.
- Implemented independent SymPy/NumPy Solov'ev bases, derivatives, constraints,
  coefficients, rank/condition/residual diagnostics, axis/X classification.
- Implemented physical contour screening, ray-root LCFS/matching surfaces,
  arclength points, and independent geometry comparisons.
- Implemented Green plasma flux, explicit coil groups, PF least squares, dense
  holdout/LCFS checks, and separate plasma/coil/analytic/total fields.
- Reproduced four paper cases and froze integration-grid, eta, matching-point,
  curve, and epsilon convergence scans.
- Derived centralized SI conversion and independently validated the no-extra-
  `2*pi` magnetic-field/current scaling.
- Implemented explicit pressure/F references, PRES/PPRIME, FPOL/FFPRIM,
  integrated CURRENT, and analytic Ampere-loop current validation.
- Implemented Q using Hessian axis limit, ray/arclength surfaces, field-line
  advance, marching-contour validation, convergence, and explicit X-boundary
  approximation.
- Implemented strict GEQDSK model/writer/reader, E/D parsing, fixed records,
  non-square R-fastest PSIRZ, boundary/limiter, round-trip, physical validation,
  independent fixed-width parsing, atomic outputs, and CLI.
- Generated the canonical `NW=65`, `NH=67` g-file and metadata/components under
  `output/symmetric_baseline/`.
- Added the final report at `docs/STAGE_1_2_2_5_REPORT.md` and stopped.

## Tests

```text
MPLCONFIGDIR=/tmp/openfusionlab-matplotlib \
  /home/cloud/software/openfusionlab/equilibrium/.venv/bin/python -m pytest -q
```

Result: `198 passed in 52.44s`, no skips/failures.

Breakdown: 115 unit, 19 regression, 6 convergence, 58 GEQDSK tests.

```text
sha256sum -c --quiet reference/original_checksums.sha256
```

Result: exit status zero; no frozen original changed.

## Reproduced cases

- Symmetric baseline: `X=(0.95,+/-0.06)`, PF condition `1.04806e9`, LCFS
  error/span `3.06012e-3`.
- Symmetric high elongation: `X=(0.95,+/-0.08)`, condition `4.08350e8`, LCFS
  error/span `2.04008e-3`.
- Asymmetric: limiting lower `X=(0.95,-0.06)`, upper secondary saddle
  `(0.94,0.07)`, condition `1.15999e10`, LCFS error/span `3.09491e-3`.
- Non-unit triangularity: actual `X=(0.98,+/-0.06)`, condition `2.15700e9`, LCFS
  error/span `7.68632e-3`.

Exact coefficients, currents, geometry, residuals, and distinctions from archived
square systems are in `docs/REPRODUCTION_STATUS.md`.

## Numerical differences

- Archived PF matrices used default-REAL evaluation of unsuffixed constants
  inside REAL*8 Carlson routines. Production SciPy differs by at most `7.21e-8`
  relative; a test-only literal translation reproduces them within `5e-13`.
- New PF currents use overdetermined full-surface arclength fits, not the legacy
  seven-row hand-indexed points. Compare residuals/geometry and complete vectors,
  not assumed bit identity.
- Source-grid 100->200 changes plasma current by `1.0654e-4` relative but PF L2
  by `3.1946e-2`, consistent with condition amplification.
- Canonical total LCFS flux differs from analytic target by `3.06012e-3` of span;
  this is below the explicit `1e-2` export gate and remains visible.

## GEQDSK status

- Output: `output/symmetric_baseline/gfile` plus `.metadata.json` and
  `.components.npz`.
- G-file SHA-256:
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
- `NW=65`, `NH=67`, `NBBBS=722`, `LIMITR=0`.
- `SIMAG=0`, `SIBRY=9.508602309906528e-4 Wb/rad`.
- Computed `CURRENT=-6030.577904881337 A`; Ampere difference `1.65663e-4`
  relative and sign assertion `-1` agrees.
- Writer/reader round-trip, post-read physics, independent fixed-width parser,
  non-square/R-fast order, profiles, boundary, and units pass.
- Status is `experimental_unvalidated`, `production_ready=false`, because no
  third-party parser or externally known sample exists in the supplied project.

## QPSI status

- Internally validated, nonzero, positive for the configured positive F branch
  and increasing flux orientation.
- `q_axis=10.129329002311723`.
- Directly integrated through index 63; index 64 explicitly holds the last
  interior value `19.817469818985213` and is not an X-point integral.
- Maximum arclength/field-line difference `6.00781e-4` relative.
- Maximum ray/marching difference `3.63164e-5` relative.
- Q warning and boundary method are present in metadata; no zero/fictitious
  array was written.

## Known issues

- No third-party GEQDSK parser or known external g-file sample is available;
  this is the remaining release-qualification blocker.
- The physical scale, pressure reference, F reference, and vacuum field in the
  checked-in config are explicit demonstrations, not POP-paper device values.
- No real limiter was supplied; canonical export correctly uses `LIMITR=0`.
- PF systems are ill-conditioned at warning level; individual engineering
  currents require the convergence context.
- The parent workspace has an empty `.git/`; the actual repository is `pop2022/`.
- Original POP directories remain untracked immutable external reference material
  and therefore appear in `git status`; do not add/modify/delete them casually.

## Decisions needed

None for the completed milestone. `docs/DECISIONS_NEEDED.md` is intentionally
empty. Adding a real external g-file/parser, physical machine scales, or limiter
requires new external input, not a silent implementation choice.

## Files changed

Key locations:

- `solver/reference/`: normalized forward reference solver and units;
- `solver/geqdsk/`: config, profiles, current, Q, model, writer, reader,
  construction/validation, atomic output, CLI;
- `reference/inputs/`: four normalized cases and explicit GEQDSK config;
- `reference/expected_outputs/`: frozen convergence and GEQDSK summaries;
- `tests/unit`, `tests/regression`, `tests/convergence`, `tests/geqdsk`;
- `docs/`: full analysis, specifications, validation, limitations, and report;
- `README.md`, `AGENTS.md`, `CLAUDE.md`, `HANDOFF.md`.

## Do not change

- Confirmed normalization.
- `psi` sign and Wb/rad convention.
- PF-current direction convention.
- Single `2*pi` convention.
- `m=k^2` elliptic-integral parameter.
- Original reference code/data.
- Frozen expected outputs without a documented revalidation cycle.

## Next recommended milestone

Perform an independent read-only scientific review, including a maintained
third-party GEQDSK parser or external known sample if available.

After review approval, separately design the PF-coil-current change -> new LCFS
inverse calculation. Only after that reviewed milestone should browser and
WebAssembly development begin.
