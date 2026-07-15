# Reimplementation plan

Status values in this file are updated as work proceeds. The detailed evidence and
commands are recorded in `docs/WORK_LOG.md`.

## Milestone 0 - repository safety and source capture

- [x] Inspect Git state.
- [x] Create branch `codex/solovev-stage-1-2-2.5` in the actual repository root.
- [x] Render and visually inspect all 8 paper pages and both GEQDSK pages.
- [x] Generate a path-complete source manifest and duplicate-content map.
- [x] Freeze original-source checksums.

## Milestone 1 - analysis and specifications

- [x] Read and map all unique Mathematica content.
- [x] Read and map all unique MATLAB content.
- [x] Read, compile where possible, and map all unique Fortran content.
- [x] Inspect all unique input, output, figure, and log formats.
- [x] Complete every stage-1 document required by the task specification.
- [x] Resolve or explicitly register all sign issues; isolate `2*pi` for the
      formal Stage 2.5 SI derivation.

## Milestone 2 - forward reference solver

- [x] Implement independent SymPy and NumPy Solov'ev basis/constraint paths.
- [x] Reproduce coefficients and constraint diagnostics.
- [x] Extract and validate LCFS and matching surfaces using contour and ray roots.
- [x] Implement Green function with explicit SciPy `m = k^2` handling.
- [x] Integrate plasma current and cross-check total current.
- [x] Build PF responses, solve currents, and reject invalid systems.
- [x] Compute and export plasma, coil, and total two-dimensional flux.
- [x] Provide the reference CLI and complete standard output set.
- [x] Add unit, regression, and convergence tests and reproduce paper cases.

## Milestone 2.5 - GEQDSK

- [x] Derive and test SI conversion and the poloidal-flux convention.
- [x] Implement explicit pressure/F references and consistent profiles.
- [x] Compute CURRENT from the SI toroidal current density.
- [x] Implement and independently validate QPSI; mark output experimental if the
      validation threshold is not met.
- [x] Implement strict writer, tolerant reader, validation, inspect/export CLIs,
      and round-trip tests.
- [x] Validate non-square PSIRZ ordering and an independent external reader or
      record external compatibility as a release blocker.

## Completion

- [x] Run the complete test suite and canonical reproductions.
- [x] Finish `docs/STAGE_1_2_2_5_REPORT.md` and `HANDOFF.md`.
- [x] Stop; request independent read-only review.

Stage 1/2/2.5 and third-party GEQDSK review are complete. Continued work is
controlled by `docs/PROGRAM_EXECUTION_PLAN.md`; do not add new milestones here.
