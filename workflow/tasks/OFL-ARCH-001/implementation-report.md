# OFL-ARCH-001 — implementation report

## Implemented outcome

The product plan now has one independently callable Python scientific Kernel,
one local container/service topology and a thin browser.  The obsolete second
scientific implementation in TypeScript/WASM/Pyodide and its parity burden have
been removed from tasks 34–45.  Capacity, queueing, auth, storage, atomic output,
backup, restore, migration, outage and deployment boundaries are explicit.

## Traceability

| Requirement/done condition | Artifact | Test/evidence |
|---|---|---|
| One transport-independent scientific source | `docs/ADR-002-SINGLE-PYTHON-KERNEL.md` | architecture checker asserts sole Kernel and browser-port removal |
| Pages/Tunnel/local service topology | `docs/LOCAL_CONTAINER_ARCHITECTURE.md` | checker asserts outbound Tunnel, no public API port and one worker |
| Durable portable data and recovery | `docs/OPERATIONS_AND_RECOVERY.md` | checker asserts local-only WAL, online backup, restore drill and separate target |
| Secret/auth/deployment boundary | `docs/DEPLOYMENT_AND_SECRETS.md` | mutation tests reject tracked token/password values and public bind wording |
| Every requested task retained | `docs/PROGRAM_EXECUTION_PLAN.md` | tasks 1–45 parsed exactly once |
| Adversarial workflow across product layers | `docs/DEVELOPMENT_WORKFLOW.md` | attack matrix covers Kernel, API/data, containers, design, browser and release |
| Successor sequence | `docs/ROADMAP.md` | M8 facade, M9 service, M10–M15 design/browser/deployment path |

## Commits

- Base ref: `f99c744` (`m7-qualified-response-accepted`)
- Specification: `65576d787350ebd1541f4d1045298f9db183b9b2`
- Implementation: `6ff197250aec5b62f19bba2ab65e918d8b2340f6`

## Tests and reproducibility

| Command | Result | Evidence |
|---|---|---|
| `python scripts/workflow_gate.py validate workflow/tasks/OFL-ARCH-001/manifest.json --gate spec` | passed | `spec: PASS` |
| `python scripts/check_single_kernel_architecture.py` | passed | 45 crosswalk rows; one Kernel; concurrency 1; no errors |
| `python -m pytest tests/workflow/test_single_kernel_architecture.py tests/workflow/test_workflow_gate.py -q` | passed | 15 passed in 0.74 s, including six architecture mutations |
| `sha256sum -c --quiet reference/original_checksums.sha256` | passed | exit code zero |
| `sha256sum output/symmetric_baseline/gfile` | passed | `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5` |
| `git diff --check` | passed | no whitespace errors before implementation commit |

Environment: project Python virtual environment, Python 3.11+, no new runtime
or project dependency.  Official Cloudflare, Docker and SQLite documentation is
linked from the specification; no Cloudflare account state or secret was read.

## Baseline/integrity checks

- Original sources: checksum manifest passes.
- Frozen g-file: canonical SHA-256 unchanged.
- Scientific conventions: untouched; COCOS 3, signs, normalization and `2*pi`
  remain accepted M6/M7 inputs.
- Dependency changes: none.

## Warnings and limitations

- This milestone specifies, but deliberately does not implement, the Kernel
  facade, API, database, containers, UI or Cloudflare resources.
- Production still requires an owner-supplied physically separate/off-host
  backup target and an executed restore drill; both remain later release gates.

## Review handoff

Review base `f99c744` against implementation
`6ff197250aec5b62f19bba2ab65e918d8b2340f6`.  Reconstruct the claim from
`task-spec.md`, inspect the formal documents and execute the checker plus its
mutation tests.  The review must not edit the implementation worktree.
