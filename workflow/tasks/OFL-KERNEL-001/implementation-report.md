# OFL-KERNEL-001 — implementation report

## Implemented outcome

The accepted forward, frozen-source preview, qualified exact equilibrium and
evidence-bound exact GEQDSK paths now have one strict, synchronous and
transport-neutral Python facade under `solver.kernel`.  Requests and responses
are versioned and truth-labelled; trusted scientific evidence stays outside the
request; artifacts are verified and atomically published; generated schemas,
transport-only TypeScript declarations and real scientific goldens are frozen.

## Traceability

| Requirement/done condition | Code/artifact | Test/evidence |
|---|---|---|
| Clean lightweight import and capability negotiation | `solver/kernel/__init__.py`, `facade.py` | clean subprocess verifies no science or service adapter import |
| Five strict operations with no request paths | `contracts.py`, `backend.py` | success, unknown-field, version, duplicate, non-finite and certificate tests |
| Frozen truth, COCOS/signs/normalization/array order | `contracts.py`, `docs/KERNEL_CONTRACT_V1.md` | constructor mutations and golden convention checks |
| Direct/facade scientific identity | `backend.py` | direct values, state IDs and ten asymmetric non-square field coordinates |
| Failure cannot reuse successful truth/data | `facade.py`, `contracts.py` | injected topology failure, missing group, outside-domain and artifact failures |
| Atomic content-addressed artifacts | `artifacts.py` | tamper, extra file, traversal, symlink, overwrite and pre-publication failure tests |
| Deterministic machine contracts | `schema.py`, `reference/contracts/kernel/v1/` | byte-exact regeneration and closed-schema assertions |
| Transport declaration contains no second solver | `kernel-contracts.ts` | banned scientific/import/function scan |
| Scientific golden corpus | `reference/inputs/kernel_v1/`, `reference/expected_outputs/kernel_v1/` | byte-exact regeneration plus live tolerant comparison and five mutations |
| Strict CLI | `cli.py` | capabilities success and duplicate-key exit-code tests |

## Commits

- Base ref: `d3036652e899f5a4c696bdc76090d8b22bc3f9ac`
- Specification: `14c38d1e9cdfa35226beda7c436f787902e418b9`
- Implementation: `50b34e83d44a658a48e76533fbb084b40ecd9dcc`

## Files changed

- `solver/kernel/`: contract, facade, lazy scientific adapter, artifact
  publication, schema/golden generation support, CLI and explicit migration
  registry.
- `reference/contracts/kernel/v1/`: generated JSON Schema and transport-only
  TypeScript declarations.
- `reference/inputs/kernel_v1/` and
  `reference/expected_outputs/kernel_v1/`: canonical success requests and
  semantic success/failure goldens.
- `scripts/generate_kernel_contracts.py` and
  `scripts/generate_kernel_goldens.py`: deterministic generation/check entry
  points.
- `tests/kernel/`: contract, science equivalence, artifact, CLI, clean-import,
  golden and mutation coverage.
- `docs/KERNEL_CONTRACT_V1.md`: normative human-facing interface contract.

## Tests and reproducibility

Environment: project virtual environment; Python 3.14.4, NumPy 2.5.1, SciPy
1.18.0, SymPy 1.14.0, Matplotlib 3.11.0 and pytest 9.1.1.  No project or
runtime dependency was added.

| Command | Result | Duration/evidence |
|---|---|---|
| `python scripts/generate_kernel_contracts.py --check` | passed | generated files byte exact |
| `python scripts/generate_kernel_goldens.py --check` | passed | real forward/preview/exact/GEQDSK corpus byte exact; about 54 s |
| `python -m pytest tests/kernel -q` | passed | 26 passed in 80.82 s |
| `sha256sum -c --quiet reference/original_checksums.sha256` | passed | all frozen original sources unchanged |
| `sha256sum output/symmetric_baseline/gfile` | passed | `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5` |
| `git diff --cached --check` | passed | no whitespace errors before implementation commit |

## Baseline/integrity checks

- Original source checksum manifest passes.
- Canonical Stage-2.5 gfile SHA-256 is unchanged.
- No accepted scientific module, equation, tolerance, COCOS value, sign,
  normalization, `2*pi` rule or qualified current range was edited.
- No dependency was installed or added.

## Warnings and limitations

- The facade is synchronous and not declared thread-safe.  M9 must serialize a
  prepared facade per worker process and supervise exact work in a disposable
  child process.
- `preview` is explicitly not an equilibrium and cannot authorize GEQDSK.
- The forward truth records Stage-2.5 GEQDSK eligibility, but only
  `exact_geqdsk` is the v1 evidence-bound gfile-producing operation.
- Runtime golden comparisons use `rtol=5e-12`, `atol=5e-14`; the accepted
  environment additionally passes byte-exact regeneration.

## Review handoff

Review base `d303665` against implementation
`50b34e83d44a658a48e76533fbb084b40ecd9dcc`.  Use only `task-spec.md`, this
report, the committed contracts/goldens and the commands above.  Reconstruct
the request/truth/artifact invariants, compare the adapter to accepted science,
mutate realistic transposes/signs/stale failures/path inputs and inspect imports
for service or second-Kernel leakage.  Do not edit the implementation during
the review pass.
