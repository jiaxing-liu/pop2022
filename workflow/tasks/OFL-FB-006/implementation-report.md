# OFL-FB-006 — implementation report

## Implemented outcome

The accepted M6 current domain now has one strict transport-neutral exact
response wrapper, a content-bound exact-state frozen-source preview anchor, and
three frozen four-endpoint `h`/`h/2` response artifacts for `PF1_pair`,
`PF2_pair`, and `PF4_pair`.  Preview truth/export flags cannot become exact;
exact requests require the persisted M6 certificate and reject the domain
boundary or exterior without clipping.

The response-consistency diagnostic is dimensionally scaled by the actual
observable effect.  Responses below `1e-10*max(abs(y_anchor),1)` use an
absolute-effect floor, while material responses use relative derivative
disagreement.  A symmetry-enforced `axis_Z` response must remain below that
absolute floor; a reproducible nonzero effect is a validation failure rather
than a relative-error division by numerical noise.

## Traceability

| Requirement/done condition | Code/artifact | Test/evidence |
|---|---|---|
| Certificate-bound exact requests and false-success rejection | `solver/free_boundary/qualified_response.py` | `tests/free_boundary/test_qualified_response.py` |
| Exact-state frozen-source preview remains non-equilibrium | `solver/response/exact_anchor.py` | `tests/response/test_exact_preview_anchor.py` |
| Four-endpoint centered `h`/`h/2` response | `QualifiedResponseEngine.centered_response` | three `reference/expected_outputs/m7_exact_response_*.json` files |
| Dimensional zero/small-effect handling | `classify_response_consistency` | response consistency mutation test and artifact test |
| Strictly interior response radius | `centered_response` | exact-domain-boundary rejection test |
| Frozen workload gate | `docs/COMPUTE_BUDGET.md` and `m7_compute_budget.json` | `tests/workflow/test_m7_compute_budget.py` |

## Commits

- Base ref: `m6-local-domain-geqdsk-accepted` (`fa67def`)
- Initial contract and workload commits: `da88ccd`, `2ec6b01`, `09aa729`, `c39f0a0`
- Dimensional consistency repair: `229ab7e`
- Frozen response artifacts: `f6f6d4a`
- Implementation ref for review: `f6f6d4a`

## Files changed

- `solver/free_boundary/qualified_response.py`: exact request/result and local-response contract.
- `solver/response/exact_anchor.py`: content-bound exact-state preview anchor.
- `scripts/run_m7_exact_response_qualification.py`: reproducible endpoint and diagnostic artifact generator.
- `scripts/benchmark_m7_compute_budget.py`: accepted-path runtime/RSS measurement.
- `reference/expected_outputs/m7_exact_response_*.json`: frozen nonlinear endpoint evidence.
- `reference/expected_outputs/m7_compute_budget.json`: frozen workload evidence.
- `tests/free_boundary/test_qualified_response.py`: request, failure, radius, units and symmetry attacks.
- `tests/free_boundary/test_m7_exact_response_artifacts.py`: semantic artifact consistency.
- `tests/response/test_exact_preview_anchor.py`: content/truth boundary.
- `tests/workflow/test_m7_compute_budget.py`: workload evidence contract.

## Exact response evidence

| Group | Four-endpoint elapsed time | Maximum scaled `h`/`h/2` difference | Artifact SHA-256 |
|---|---:|---:|---|
| `PF1_pair` | 1181.797 s | 0.0443137163 | `8669ce96ddeb0e3ccf83cee761b52ad4406ab9bfa6c50b92a627f0dc448feed5` |
| `PF2_pair` | 1004.962 s | 0.0179382941 | `f9662bab7024216fb39a54b86586b0428bf7442785105a81f167c9ef4b748ee9` |
| `PF4_pair` | 976.670 s | 0.00178831844 | `8ae33a0281a8258a6867b247104d867fab192d3e2036959a7cc3ce9b5101832b` |

The diagnostic-only reclassification records the previous artifact SHA-256 and
`endpoint_states_recomputed=false`; all four nonlinear state IDs per group are
preserved.  The 5% ceiling is a frozen regression ceiling above the observed
worst value, not a claim of formal second-order moving-boundary convergence.

## Tests and reproducibility

| Command | Environment | Result | Duration/evidence |
|---|---|---|---|
| `python -m pytest tests/free_boundary/test_qualified_response.py tests/free_boundary/test_m7_exact_response_artifacts.py tests/response/test_exact_preview_anchor.py tests/workflow/test_m7_compute_budget.py -q` | CPython 3.14.4 project venv | 7 passed | 42.87 s |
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
