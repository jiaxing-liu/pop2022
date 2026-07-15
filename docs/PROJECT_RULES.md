# Project rules

## Scope

The completed and externally reviewed foundation contains milestones 1, 2, and
2.5:

- source analysis and frozen mathematical/numerical specifications;
- the forward Solov'ev equilibrium, contour geometry, plasma-current Green-function integral, PF-coil matching, and total flux;
- validated GEQDSK export and import.

The owner authorized continuous execution of the remaining scientific response,
portable-core, design, browser, deployment, and release program on 2026-07-15.
`docs/PROGRAM_EXECUTION_PLAN.md` is the controlling sequence. Work on one
milestone at a time; acceptance activates its successor without another routine
approval. Pause only for the unresolved physical/input/external-account blockers
defined there. Do not hide a general free-boundary problem behind a fixed-plasma-
current contour update.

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
- Use `$openfusionlab-delivery` and the task manifest for every material change.
- Follow specification -> implementation -> adversarial review -> fix/re-review
  -> acceptance; do not combine the builder and reviewer pass for high/critical
  risk.
- An unresolved critical or major finding prevents merge and acceptance.
- Record every relevant skill/plugin considered and verify availability before
  claiming use. New dependencies require provenance, license, permissions,
  version, and runtime-scope review.
- Never read or expose a secret unless the active task requires it. Follow
  `docs/DEPLOYMENT_AND_SECRETS.md`; `.env` values never enter Git or logs.

## Browser and design quality

- Keep the Python scientific implementation as the reference oracle for a future
  browser core until an accepted migration specification says otherwise.
- Define a design system before composing product screens. Use available Figma
  design/library skills when that milestone is active and validate the coded
  result rather than treating the design file as acceptance.
- UI acceptance requires functional, responsive, visual-regression,
  accessibility, scientific-parity, and human aesthetic evidence.
- A failed or non-converged calculation must remain visibly failed and must not
  be exportable or presented as a successful equilibrium.
- Target WCAG 2.2 AA unless a later explicit requirement is stricter.
