# OFL-FB-006 — implementation report

## Implemented outcome

The accepted M6 current domain now has one strict transport-neutral exact
response wrapper, a fully content-bound exact-state frozen-source preview
anchor, and three replayed four-endpoint `h`/`h/2` response artifacts for
`PF1_pair`, `PF2_pair`, and `PF4_pair`.  Preview truth/export flags cannot become
exact; exact requests require the persisted M6 certificate and reject the
domain boundary or exterior without clipping.

The response-consistency diagnostic is dimensionally scaled by the actual
observable effect.  Responses below `1e-10*max(abs(y_anchor),1)` use an
absolute-effect floor, while material responses use relative derivative
disagreement.  A symmetry-enforced `axis_Z` response must remain below that
absolute floor; a reproducible nonzero effect is a validation failure rather
than a relative-error division by numerical noise.

Every response artifact stores exact and preview observables at the same four
nonzero current endpoints.  Their explicitly named `model_form_difference` is
preview minus exact and never grants equilibrium or GEQDSK status.  Both
response matrices are reconstructed from stored endpoint observables, and a
strict 5% maximum scaled h/h2 ceiling blocks false success.

## Traceability

| Requirement/done condition | Code/artifact | Test/evidence |
|---|---|---|
| Certificate-bound exact requests and false-success rejection | `solver/free_boundary/qualified_response.py` | `tests/free_boundary/test_qualified_response.py` |
| Exact-state frozen-source preview remains non-equilibrium | `solver/response/exact_anchor.py` | `tests/response/test_exact_preview_anchor.py` |
| Four-endpoint centered `h`/`h/2` response | `QualifiedResponseEngine.centered_response` | three `reference/expected_outputs/m7_exact_response_*.json` files |
| Dimensional zero/small-effect handling | `classify_response_consistency` | response consistency mutation test and artifact test |
| Nonzero same-current model-form evidence | `solver/response/qualified_comparison.py` | endpoint comparison records and semantic reconstruction tests |
| Full replay instead of trusted reclassification | `validate_existing_replay` | tampered-both-derivatives rejection and endpoint-derived matrices |
| Complete exact preview content identity | `solver/response/exact_anchor.py` | current/LCFS/certificate/input mutation regressions |
| Strict h/h2 success ceiling | `MAX_H_H2_SCALED_DIFFERENCE` | synthetic inconsistency and artifact ceiling regressions |
| Strictly interior response radius | `centered_response` | exact-domain-boundary rejection test |
| Frozen workload gate | `docs/COMPUTE_BUDGET.md` and `m7_compute_budget.json` | `tests/workflow/test_m7_compute_budget.py` |

## Commits

- Base ref: `m6-local-domain-geqdsk-accepted` (`fa67def`)
- Initial contract and workload commits: `da88ccd`, `2ec6b01`, `09aa729`, `c39f0a0`
- Dimensional consistency repair: `229ab7e`
- Frozen response artifacts: `f6f6d4a`
- Implementation ref for review: `f6f6d4a`
- Adversarial review record: `3678f55`
- Content/replay/benchmark repair: `67d114d`
- Standalone tampered-replay regression: `50e7aa8`

## Files changed

- `solver/free_boundary/qualified_response.py`: exact request/result and local-response contract.
- `solver/response/exact_anchor.py`: content-bound exact-state preview anchor.
- `solver/response/qualified_comparison.py`: immutable same-current exact/preview comparison.
- `scripts/run_m7_exact_response_qualification.py`: reproducible endpoint and diagnostic artifact generator.
- `scripts/benchmark_m7_compute_budget.py`: accepted-path runtime/RSS measurement.
- `reference/expected_outputs/m7_exact_response_*.json`: frozen nonlinear endpoint evidence.
- `reference/expected_outputs/m7_compute_budget.json`: frozen workload evidence.
- `tests/free_boundary/test_qualified_response.py`: request, failure, radius, units and symmetry attacks.
- `tests/free_boundary/test_m7_exact_response_artifacts.py`: semantic artifact consistency.
- `tests/free_boundary/test_m7_replay_validation.py`: tampered prior-artifact attack.
- `tests/response/test_exact_preview_anchor.py`: content/truth boundary.
- `tests/workflow/test_m7_compute_budget.py`: workload evidence contract.

## Exact response evidence

| Group | Four-endpoint elapsed time | Maximum scaled `h`/`h/2` difference | Artifact SHA-256 |
|---|---:|---:|---|
| `PF1_pair` | 1392.568 s | 0.0443137163 | `b9e2a54f55533aa8c959a28698ac3f009c9f1cdbdab7453c4309d5de72223a17` |
| `PF2_pair` | 1206.546 s | 0.0179382941 | `bd563122fc845251440d7505465286ff364eb49c0ca733e53202190207ac2ad6` |
| `PF4_pair` | 1309.857 s | 0.00178831844 | `2371e31dd114ba56258996e42deee3368b540352d52e73c78442574eb12add24` |

The full replay records the previous artifact SHA-256, recomputes all endpoint
states, and requires exact agreement of the four state IDs and both derivative
matrices.  The 5% ceiling is a frozen qualification ceiling above the observed
worst value, not a claim of formal second-order moving-boundary convergence.
These replay jobs ran concurrently and their wall times include CPU contention;
the earlier single-job 16–20 minute measurements remain the scheduling budget.

Maximum absolute preview-minus-exact model-form differences over the four
endpoints/all named observables are `7.13e-6` (PF1), `1.44e-5` (PF2), and
`2.18e-5` (PF4).  They are evidence of distinct models, not an exact-solver
error metric.

## Tests and reproducibility

| Command | Environment | Result | Duration/evidence |
|---|---|---|---|
| `python -m pytest tests/free_boundary/test_qualified_response.py tests/free_boundary/test_m7_exact_response_artifacts.py tests/response/test_exact_preview_anchor.py tests/workflow/test_m7_compute_budget.py -q` | CPython 3.14.4 project venv | 7 passed | 42.87 s |
| repaired M7 targeted suite, including tampered replay | CPython 3.14.4 project venv | 10 passed | 41.93 s |
| `python -m pytest tests/free_boundary tests/response tests/workflow -q` | same | 109 passed, 1 skipped | 485.55 s |
| `sha256sum -c --quiet reference/original_checksums.sha256` | repository root | passed | exit 0 |
| `sha256sum output/symmetric_baseline/gfile` | repository root | passed | canonical hash unchanged |

The skipped FreeGS test is the already documented Python 3.14/NumPy compatibility
skip; M6's pinned independent FreeGS evidence remains frozen and this task does
not change that solver comparison.

## Baseline/integrity checks

- Original sources: checksum manifest passed without modification.
- Frozen canonical gfile: `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
- Scientific conventions: COCOS 3, signed current, Wb/rad and no extra `2*pi` unchanged.
- Dependency changes: none.

## Warnings and limitations

- Exact response evidence is local to the frozen M6 radius-0.02, 129 by 131 certificate.
- Only selected PF1/PF2/PF4 single-group columns are frozen; this does not expand the supported current domain.
- Preview remains non-equilibrium and cannot produce exact GEQDSK.
- Complete four-endpoint response qualification takes roughly 16–20 minutes per selected group on the reference machine.

## Review handoff

Review `m6-local-domain-geqdsk-accepted..f6f6d4a` from a detached worktree using
the task specification, three response JSON files, M6 domain certificate and
the commands above.  Do not use this implementation report as correctness
evidence in place of reconstructing the response and failure contracts.
