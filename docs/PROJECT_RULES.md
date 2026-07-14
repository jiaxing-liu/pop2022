# Project rules

## Scope

This repository implements only milestones 1, 2, and 2.5:

- source analysis and frozen mathematical/numerical specifications;
- the forward Solov'ev equilibrium, contour geometry, plasma-current Green-function integral, PF-coil matching, and total flux;
- validated GEQDSK export and import.

Stop after milestone 2.5. Do not implement a web application, TypeScript,
WebAssembly, a post-perturbation LCFS inverse problem, or a general free-boundary
Grad-Shafranov solver.

## Source preservation

- Treat every pre-existing POP 2022 case directory and file as read-only.
- Never delete, rename, overwrite, reformat, or silently patch original code or data.
- If a Fortran patch is required, copy the file under `reference/patched/`, keep the
  patch minimal, and retain a unified diff and rationale.
- Generated artifacts belong under `reference/generated_outputs/`, `output/`, or a
  temporary directory, never in an original case directory.

## Physics and conventions

- Do not change a physical assumption without explicit approval.
- State all units, normalizations, coordinate conventions, flux conventions, field
  directions, current directions, and factors of `2*pi` explicitly.
- Resolve equations by cross-checking the rendered paper, Mathematica, MATLAB,
  Fortran, and numerical outputs. OCR text alone is not authoritative.
- Record every conflict in `docs/DISCREPANCIES.md`; never choose silently.
- Record only genuinely unresolved physical choices in
  `docs/DECISIONS_NEEDED.md`.
- Explicit example defaults are permitted only when stored in the input,
  diagnostics, and output metadata. Hidden physical defaults are forbidden.

## Numerical quality

- A plot is supporting evidence, not numerical validation.
- A failed, non-finite, rank-deficient, materially ill-conditioned, or
  non-converged calculation must not report success.
- Every independent implementation claim requires an implementation that does not
  share generated expressions or matrices with the implementation it validates.
- Test rectangular grids with `NR != NZ` to expose R/Z transposition.
- Preserve plasma, coil, and total flux separately.
- Every key result must be reproducible and carry a solver version.

## Development

- Use a project-local Python environment only; do not modify the system Python.
- Missing Mathematica or MATLAB is an expected environment limitation.
- Keep commits small and run relevant tests before each commit.
- Preserve unrelated user work and never use destructive Git commands.
- Update `docs/WORK_LOG.md` and `HANDOFF.md` at each material checkpoint.

