# OpenFusionLab Solov'ev equilibrium reference solver

This repository contains the completed Stage 1, Stage 2, and Stage 2.5 scientific
reference implementation:

```text
target Solov'ev shape
-> analytic coefficients
-> LCFS and matching surface
-> plasma Green integral and PF-current match
-> total R-Z flux
-> physical profiles, CURRENT, QPSI, and GEQDSK
```

It runs without Mathematica or MATLAB. It does **not** contain a web application,
TypeScript/WebAssembly, a PF-current-perturbation inverse problem, or a general
free-boundary Grad-Shafranov solver.

The normalized forward solver is validated for four POP cases. The canonical
GEQDSK passes fixed-format, non-square order, round-trip, physical, Q, and an
independently implemented fixed-width parser check. It remains labelled
`experimental_unvalidated` because the supplied repository contains neither a
third-party parser nor an externally known g-file sample.

## Environment

Python 3.11 or newer is required. Use a project-local environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e '.[test]'
```

Core dependencies are NumPy, SciPy, SymPy, and Matplotlib. No system Python,
Mathematica, or MATLAB installation is modified. In a managed environment where
Matplotlib cannot write below the home directory, set:

```bash
export MPLCONFIGDIR=/tmp/openfusionlab-matplotlib
```

## Original sources

The ten pre-existing POP case directories, `JXLIU_POP_2022.pdf`, and the parent
`g_eqdsk_format.pdf` are immutable references. They are intentionally not moved,
rewritten, or deleted. `src-grid400`/`build-grid400` copies are retained even when
they differ only by grid resolution.

The path-complete source audit is in [SOURCE_INVENTORY.md](docs/SOURCE_INVENTORY.md).
The original roles are documented in:

- [MATHEMATICA_ANALYSIS.md](docs/MATHEMATICA_ANALYSIS.md)
- [MATLAB_CONTOUR_ANALYSIS.md](docs/MATLAB_CONTOUR_ANALYSIS.md)
- [FORTRAN_MATCHING_ANALYSIS.md](docs/FORTRAN_MATCHING_ANALYSIS.md)
- [CODE_MAP.md](docs/CODE_MAP.md)
- [DISCREPANCIES.md](docs/DISCREPANCIES.md)

## Run a normalized equilibrium

Canonical symmetric baseline:

```bash
python -m solver.reference.cli \
  --case reference/inputs/symmetric_baseline.json \
  --output output/symmetric_baseline
```

Use `--overwrite` only for a directory carrying this solver's output marker.
Other checked-in normalized cases are:

- `symmetric_high_elongation.json`
- `asymmetric_baseline.json`
- `nonunit_triangularity.json`

Each output bundle contains versioned JSON diagnostics, coefficient and current
CSVs, axis/X/LCFS/matching geometry, total/plasma/coil flux in CSV and NPZ, a
preview PNG, and a convergence-summary pointer. Arrays use `(Z,R)=(NZ,NR)` order.

The four-case values and topology checks are in
[REPRODUCTION_STATUS.md](docs/REPRODUCTION_STATUS.md).

## Run convergence scans

```bash
python scripts/run_convergence.py \
  --case reference/inputs/symmetric_baseline.json \
  --output output/symmetric_baseline/convergence_summary.json
```

The frozen 50/100/200 integration-grid, eta, matching-row, curve-resampling, and
Green-epsilon reference is
`reference/expected_outputs/symmetric_baseline_convergence.json`. Interpretation
and acceptance gates are in [CONVERGENCE_REPORT.md](docs/CONVERGENCE_REPORT.md).

## Export GEQDSK

First generate the Stage-2 baseline output, then run:

```bash
python -m solver.geqdsk.cli export \
  --result output/symmetric_baseline/result.json \
  --config reference/inputs/geqdsk_physical_scale.json \
  --output output/symmetric_baseline/gfile
```

The exporter verifies and reruns the normalized result before conversion. It
writes atomically:

- `gfile`: classic GEQDSK only;
- `gfile.metadata.json`: scales, signs, `2*pi`, diagnostics, Q method, hashes,
  compatibility and experimental status;
- `gfile.components.npz`: physical plasma, coil, total, and analytic flux fields.

The example physical values are explicit demonstration inputs, not values inferred
from the POP paper. It uses `R_ref=1.7 m`, `B_ref=3.2 T`, a `65x67` grid,
boundary pressure zero, boundary `F=RCENTR*BCENTR`, and `LIMITR=0`.

Validate or inspect a file:

```bash
python -m solver.geqdsk.cli validate output/symmetric_baseline/gfile
python -m solver.geqdsk.cli inspect output/symmetric_baseline/gfile
```

The canonical g-file SHA-256 and numerical summary are frozen in
`reference/expected_outputs/symmetric_baseline_geqdsk_summary.json`. See:

- [NORMALIZATION_TO_SI.md](docs/NORMALIZATION_TO_SI.md)
- [GEQDSK_SPEC.md](docs/GEQDSK_SPEC.md)
- [GEQDSK_FIELD_MAPPING.md](docs/GEQDSK_FIELD_MAPPING.md)
- [Q_PROFILE_METHOD.md](docs/Q_PROFILE_METHOD.md)
- [GEQDSK_VALIDATION.md](docs/GEQDSK_VALIDATION.md)
- [GEQDSK_LIMITATIONS.md](docs/GEQDSK_LIMITATIONS.md)

## Tests

Fast suite without convergence/paper-case slow tests:

```bash
MPLCONFIGDIR=/tmp/openfusionlab-matplotlib \
python -m pytest -m 'not slow' -q
```

Core analytic/regression/GEQDSK suite:

```bash
MPLCONFIGDIR=/tmp/openfusionlab-matplotlib \
python -m pytest tests/unit tests/regression tests/geqdsk -q
```

Complete suite, including frozen convergence checks:

```bash
MPLCONFIGDIR=/tmp/openfusionlab-matplotlib python -m pytest -q
```

Original-source integrity:

```bash
sha256sum -c --quiet reference/original_checksums.sha256
```

## Frozen conventions

- right-handed `(R,phi,Z)` coordinates;
- `psi=R A_phi=Phi_p/(2*pi)`, in Wb/rad;
- `B_R=-psi_Z/R`, `B_Z=psi_R/R`, with no additional `2*pi`;
- `-dp_hat/dpsi_hat=a`, `-F_hat dF_hat/dpsi_hat=b`;
- `J_phi_hat=-a R_hat-b/R_hat`;
- SciPy elliptic integrals receive `m=k^2`;
- all physical scales, field/current signs, profile references, and limiter modes
  are explicit inputs.

Do not change these conventions without updating the physics specification,
independent tests, frozen outputs, and discrepancy record.

## Current limitations and next milestone

The complete milestone report is
[STAGE_1_2_2_5_REPORT.md](docs/STAGE_1_2_2_5_REPORT.md), and the live transfer
state is [HANDOFF.md](HANDOFF.md).

The next action is an independent, read-only scientific review. Only after that
review should a separate milestone consider the PF-current-change to new-LCFS
inverse problem; browser development comes later.
