# OFL-FB-004 — implementation report

## Implemented outcome

M5 now constructs a self-consistent, fixed-`Ip`/fixed-`p_axis` free-boundary
anchor at the frozen PF currents, bridge-checks it against the accepted forward
oracle, and continues prescribed experimental PF-current paths with adaptive
predictor/corrector steps, topology tracking, rollback and atomic failure
semantics. Successful M5 states are equilibria within the stated model, but are
deliberately `experimental_unqualified`; exact GEQDSK export and any public
current domain remain disabled until M6.

The frozen anchor has state ID
`c8acce8edd438599351d57733cfdd5f0f64bfef50d56fceaff505b1fd6d3ae57`.
It converged in 13 nonlinear maps with relative update
`5.8216874728197835e-09`, production PDE residual
`9.524826348702267e-09`, independent Green-boundary residual
`1.1795853325948078e-09`, signed-current relative error
`1.5568231371168796e-16`, and LCFS relative flux error
`2.733e-11`.

## Traceability

| Requirement/done condition | Code/artifact | Test/evidence |
|---|---|---|
| Non-square second-order `Delta*` solve and manufactured order | `solver/free_boundary/elliptic.py` | `tests/free_boundary/test_elliptic.py`; manufactured L2/Linf order gates pass |
| Two independent continuum-current paths | `solver/free_boundary/invariants.py` | `tests/free_boundary/test_invariants.py`; frozen signed target `-0.0013928392334833437` |
| Cut-cell source and boundary-only Green response | `solver/free_boundary/source_quadrature.py`, `green_boundary.py` | `tests/free_boundary/test_green_boundary.py`, `test_source_quadrature.py`; cache error `4.7755277979539e-16` |
| Fixed-`Ip`/fixed-`p_axis` nonlinear closure and named failures | `solver/free_boundary/nonlinear.py`, `model.py`, `topology.py` | `tests/free_boundary/test_exact_anchor.py`, `test_failures.py`; all final numerical and topology gates pass |
| Exact-anchor bridge | `solver/free_boundary/nonlinear.py`, `output/free_boundary_anchor/result.json` | axis `9.6439e-05`, X `2.4207e-04`, LCFS `2.8833e-04`, area `2.3152e-03`, core field/span `8.8185e-03`; all below frozen limits |
| Zero identity and experimental continuation | `solver/free_boundary/continuation.py` | `tests/free_boundary/test_continuation.py`; positive, negative, combined, refined and return paths in `free_boundary_m5_qualification.json` |
| Atomic output, CLI and no stale payload | `solver/free_boundary/output.py`, `cli.py` | `tests/free_boundary/test_output_cli.py`; owned-directory marker and failure-schema attacks pass |
| Exact GEQDSK remains forbidden | `solver/geqdsk/cli.py`, M5 result metadata | output carries `exact_geqdsk_qualified=false`, `geqdsk_export_allowed=false`; rejection test passes |
| Reproducible implementation evidence | `docs/FREE_BOUNDARY_METHOD.md`, `docs/FREE_BOUNDARY_VALIDATION.md`, qualification/output bundles | 20 non-slow tests pass and predeclared qualification runner reports five successful paths |

## Commits

- Base ref: `d2a486b97fcb62aa3bffed53f6334f01d6c506bb`.
- Specification: `a06891c`.
- Elliptic/invariant foundations: `a860270`.
- Exact solver and continuation: `fa8c8cb`.
- Atomic outputs and CLI: `eaa2927`.
- Qualification runner and frozen evidence: `777e2ae`, `0ba6304`.
- Implementation/documentation ref for review:
  `8733000908752ee916245efc4901822f282ce472`.

## Files changed

- `solver/free_boundary/`: immutable models, elliptic operator, independent
  invariants, cut-cell source quadrature, Green boundary, topology, nonlinear
  closure, continuation, output and CLI.
- `tests/free_boundary/`: unit, manufactured, mutation, anchor, path, failure,
  output and report regressions.
- `reference/inputs/free_boundary_anchor.json`: explicit canonical M5 input.
- `reference/expected_outputs/free_boundary_m5_qualification.json`: actual
  predeclared path-qualification evidence.
- `output/free_boundary_anchor/`: frozen reference anchor bundle.
- `docs/FREE_BOUNDARY_METHOD.md` and `docs/FREE_BOUNDARY_VALIDATION.md`: method,
  tolerances, numerical evidence and limitations.

## Tests and reproducibility

| Command | Environment | Result | Duration/artifact hash |
|---|---|---|---|
| `python -m pytest tests/free_boundary -m 'not slow' -q` | project Python 3.11 environment | `20 passed, 1 deselected` | `46.35 s` on 2026-07-15 |
| `python scripts/run_free_boundary_qualification.py` | same environment | success; positive 8/0, negative 8/0, combined 8/0, initially refined combined 9/0, return 9/0 accepted/rejected attempts | `410.625 s`; report SHA-256 `f6e2861e6d88a387017b10cea7bc3d4a78890aa5fc88bdd81581e25d58503494` |
| Canonical exact-anchor CLI/output generation | same environment | success; state ID and bridge reproduced | result SHA-256 `e92e0ce3e6b4631ef4c13c673e8f6a606a855a80fd60029c11e76ddc99a0d190`; grid SHA-256 `19a9128f8c0d1e7e5847800a473c6e9798f37b05f9e3007b24eeea1e8cedc704` |

The qualification report records coarse/refined combined-path field/span
difference `9.770431790401776e-09`, axis difference
`1.701110551664226e-11`, and LCFS distance
`3.063196713371004e-11`. The positive-then-return path recovers the anchor to
field/span `7.6380649797e-09` with no stale or silently clipped state.

## Baseline/integrity checks

- Original POP directories were not added or modified; they remain untracked,
  read-only source evidence.
- The accepted forward solver, COCOS 3 convention, signed current, flux
  normalization, no-extra-`2*pi` rule and canonical Stage 2.5 g-file are
  unchanged.
- M5 adds no runtime dependency; it uses the existing project-local
  NumPy/SciPy/SymPy/Matplotlib stack.
- No M6 supported-domain, exact-GEQDSK, browser, UI or deployment claim exists.

## Warnings and limitations

- Nonzero exact paths are numerical evidence only, not a frozen supported
  current domain.
- Exact changed-current GEQDSK remains disabled until the separate M6
  SI/profile/Q/COCOS/two-reader qualification.
- The current implementation is the canonical positive-span symmetric branch;
  limiter/wall/circuit physics and arbitrary profiles are out of scope.
- M6 must independently exercise mesh, box, path, topology, mutation and
  external-solver comparisons before product use.

## Review handoff

Review the immutable ref `8733000908752ee916245efc4901822f282ce472`
against `task-spec.md` and base
`d2a486b97fcb62aa3bffed53f6334f01d6c506bb` in a detached worktree. Re-run the
non-slow suite and attack state identity, path-refinement truth, independent
boundary/current checks, successful-result invariants, stale output, topology,
sign/normalization and GEQDSK rejection. The raw anchor bundle and qualification
JSON above are evidence, not conclusions the reviewer must trust.
