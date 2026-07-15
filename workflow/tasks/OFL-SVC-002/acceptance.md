# OFL-SVC-002 — acceptance

## Decision

**PASS.**  The local API, one-worker queue, immutable artifact store,
backup/restore and least-privilege container boundary meet the frozen M9 scope
with zero open Critical or Major finding.

## Accepted state

- Branch: `codex/local-service-m9` (fast-forwarded to `main` after this record).
- Acceptance-tested ref:
  `86f9f3e235b944123de43b0a4149be3b6e4deee3`.
- Base: `python-kernel-contract-v1-accepted` /
  `707e55d9425098cd4c8c81d8fcc234d846f92521`.
- Specification: `89187aa76f7045694a6f6bb7ed380d188ea8f517`.
- Reviewed implementation: `eb3e2cb83498b2bac4096f7165a4984443e05f00`.
- Initial review evidence: `8c82db9f4ba3953087a35b235b2d1258623df547`.
- Final product repair: `521de478e4e5f6bbf1eca91a109a55d042571c65`.
- Acceptance tag: `local-service-v1-accepted` after the final evidence commit.
- Canonical gfile SHA-256:
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.

## Gate summary

| Gate | Evidence | Result |
|---|---|---|
| Specification | `task-spec.md`, commit `89187aa` | pass |
| Implementation | `implementation-report.md`, implementation `eb3e2cb` | pass |
| Adversarial review | `adversarial-review.md`, eight initial Major/two Minor plus three fix-time Major/one Minor | initially blocked, evidence preserved |
| Repair/re-review | `fix-report.md`, final product ref `521de47`, clean detached replay | pass; all F001–F014 resolved |
| Real container | hardened image, API/worker/exact/integrity/backup/restore drill | pass |
| Repository | service, Kernel/workflow, complete suite, checksums, gfile and architecture | pass |

## Accepted behavior

- One thin FastAPI adapter delegates every scientific operation to the accepted
  `solver.kernel`; there is no second solver or scientific array reshaping.
- Exact-origin credentialed CORS, one-use login CSRF, Argon2id verification,
  digested bounded sessions, synchronizer CSRF and owner-scoped jobs/downloads
  are enforced.
- SQLite schema v2 uses WAL/foreign keys, atomic idempotency/claim/finalize
  transitions, exact-version worker readiness and immutable job-event triggers.
- One offline worker supervises one disposable Linux child.  Deadline,
  cancellation, parent death, PID/start-ticks orphan recovery and both
  cancel/publication races fail closed with no stale success.
- Completed artifacts are content-addressed, schema/hash/manifest verified,
  atomically installed, DB-authorized and re-hashed before download.
- Online WAL backup snapshots only referenced success artifacts.  Fresh restore
  verifies all hashes and removes live session/worker/lease/PID authority.
- The production image is non-root, read-only, capability-free and bounded.
  Worker/backup have no network; the API origin bridge is internal and no
  production host port exists.

## Verification

```text
python -m pytest tests/service -q
45 passed in 7.51 s

detached ref 521de47: python -m pytest tests/service -q
45 passed in 7.65 s

python -m pytest tests/kernel \
  tests/workflow/test_single_kernel_architecture.py \
  tests/workflow/test_workflow_gate.py -q
49 passed in 88.02 s

python -m pytest -q
437 passed, 1 skipped in 615.01 s

python scripts/check_single_kernel_architecture.py
PASS: one Python Kernel; exact worker concurrency 1

sha256sum -c --quiet reference/original_checksums.sha256
exit 0
```

The single skip is the existing FreeGS 0.8.2 critical-point environment pinned
to Python 3.12/NumPy 1.26, not an M9 failure.

## Container evidence

- Hardened image ID:
  `sha256:884db8abdf8bc2ef141d101b21a4b8a61081dcabaabce7e6a6619d01d0037774`.
- Actual roles used UID/GID 10001, read-only root, `cap_drop=ALL`,
  no-new-privileges and PID limit 256; worker network was `none`, and Docker
  reported `origin_net.internal=true`.
- The real artifact bind exposed about 8 GiB.  The 20 GiB production default
  correctly made readiness false; a recorded 1 GiB temporary threshold made all
  six components true without changing the default.
- A real zero-current exact request succeeded once and published frozen manifest
  `5a11b530c46b14dcb2df492ac38bbee80af5ce0442597cd39c5f59c40ce2291a`.
- Live integrity passed; the online backup verified seven files; fresh restore
  preserved schema v2/job/manifest, had zero active sessions and only offline
  workers with no current job.

## Limitations and release blockers

- The first release remains one campus desktop availability domain.  A
  physically separate/off-host backup target, periodic schedule, secret
  rotation and host-loss restore drill remain M14/M15 release gates.
- The API rate limits are process-local and require exactly one API process.
- Runtime anchor identity remains qualified to Python 3.14.4, the pinned wheels
  and `OPENBLAS_NUM_THREADS=12`; migration requires requalification before
  changing them.
- Production should retain the 20 GiB/10% artifact low-water default.  The 1 GiB
  value was only for the explicitly named temporary container drill.
- Exact-X GEQDSK Q uses the already documented last-strictly-interior hold; the
  qualified changed-current domain remains the frozen radius-0.02 ellipsoid.

## Explicitly not completed

- No Cloudflare resource, `.env`, Tunnel, DNS or public host was read or changed.
- No website, product UI, browser history/import/export or deployment was built.
- No TypeScript, WebAssembly, Pyodide or second scientific Kernel was created.
- No physical convention, solver tolerance or qualified domain was changed.

## Successor

M10 begins the design system, information architecture and responsive visual
prototype before product-page implementation.  It must use the accepted API
contract, treat preview as non-equilibrium, keep exact work asynchronous and
display campus-origin offline/failure states honestly.
