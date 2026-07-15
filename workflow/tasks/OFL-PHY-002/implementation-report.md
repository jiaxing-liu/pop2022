# OFL-PHY-002 — implementation report

## Implemented outcome

M3 now freezes two non-overlapping changed-PF-current models and selects a
discretized, free-space free-boundary Grad–Shafranov architecture for the exact
model. The exact closure preserves signed plasma current and axis pressure;
frozen-source superposition is permanently labelled a non-equilibrium preview.
No response solver or qualified forward-oracle code was changed.

## Traceability

| Requirement/done condition | Code/artifact | Test/evidence |
|---|---|---|
| Separate preview/exact truth and export semantics | `docs/PF_CURRENT_RESPONSE_MODEL.md` | `test_preview_cannot_be_mislabeled_or_exported` |
| Freeze fixed-`Ip`/fixed-`paxis` source closure | model doc and `reference/inputs/pf_response_model_v1.json` | baseline p-axis/current fixture test |
| Select discretized free-boundary architecture | ADR-001 and numerical spec | architecture/non-square-grid test |
| Freeze conventions and array order | model/fixture/foundation docs | convention/order test |
| Freeze topology and no-stale failure semantics | physics/numerical specs | failure-state and atomic-output tests |
| Define M4–M6 independent validation | benchmark/validation plans | milestone and benchmark test |

## Commits

- Base ref: `7e27ad88e799da11c468d26d6c173aeacec97ca8`
- Implementation commit: `8782474e6fa9e5231371a319333348bda6bc2e6b`

## Files changed

- `docs/PF_CURRENT_RESPONSE_MODEL.md`: governing models and physical closure.
- `docs/INVERSE_EQUILIBRIUM_NUMERICAL_SPEC.md`: M4–M6 algorithms/gates.
- `docs/ADR-001-PF-RESPONSE-MODEL.md`: architecture decision and alternatives.
- `docs/M3_BENCHMARK_PLAN.md`: manufactured/external qualification matrix.
- `reference/inputs/pf_response_model_v1.json`: non-executable reviewed fixture.
- foundation physics/numerical/I/O/validation/decision/discrepancy documents:
  linked extension without claiming implementation.
- `tests/workflow/test_m3_physics_spec.py`: executable specification regressions.

## Tests and reproducibility

| Command | Environment | Result | Duration/artifact hash |
|---|---|---|---|
| `python -m pytest tests/workflow/test_m3_physics_spec.py -q` | project Python venv | passed | `8 passed in 0.02s` |
| `MPLCONFIGDIR=/tmp/openfusionlab-matplotlib python -m pytest -q` | project Python venv | passed | `262 passed in 59.21s` |
| `python scripts/workflow_gate.py validate ... --gate spec` | project Python venv | passed | `spec: PASS` |
| `sha256sum -c --quiet reference/original_checksums.sha256` | host coreutils | passed | exit 0 |
| `sha256sum output/symmetric_baseline/gfile` | host coreutils | passed | `878f3331...76c78b5` |

## Baseline/integrity checks

- Original sources: complete checksum manifest passed.
- Frozen outputs: canonical g-file hash unchanged.
- Scientific conventions: COCOS 3, signs, Wb/rad, SI scaling, and `2*pi`
  inherited unchanged.
- Dependency changes: none. External packages were consulted through official
  documentation; no runtime dependency was added in M3.

## Warnings and limitations

- This is a specification milestone. The fixture says
  `specification_fixture_not_yet_executable` and exact GEQDSK export stays off.
- The default closure models static branch-local equilibria, not discharge/circuit
  time evolution or conducting walls.
- TokaMaker execution is optional in M6 if heavy system dependencies prevent a
  clean project-local install; actual FreeGS execution and manufactured paths are
  mandatory.

## Review handoff

Review immutable commit `8782474e6fa9e5231371a319333348bda6bc2e6b`
in a detached worktree against `task-spec.md`. Attack closure sufficiency,
profile/sign algebra, free-space boundary physics, topology uniqueness,
truth/export semantics, numerical gates, benchmark independence, and any claim
that exceeds a specification.
