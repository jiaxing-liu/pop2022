# OFL-SVC-002 — implementation report

## Implemented outcome

The accepted single Python Kernel now has a local production-shaped boundary:
strict FastAPI authentication/CSRF/CORS, synchronous serialized preview,
durable SQLite WAL exact jobs, one deadline-supervised disposable child,
content-addressed verified artifacts, full-store integrity audit, online backup
and fresh-root restore, plus a least-privilege one-image Compose deployment.
No scientific equation, convention, tolerance, qualified current domain,
reference result or canonical gfile was edited.

The original implementation was subsequently hardened by detached review.  The
accepted repair and final evidence are in `fix-report.md` and `acceptance.md`;
the historical implementation measurements below are retained where useful.

## Traceability

| Requirement/done condition | Code/artifact | Test/evidence |
|---|---|---|
| Exact origin, Argon2id login, one-use login CSRF, session/CSRF rotation | `service/api.py`, `security.py` | lookalike/missing origin, preflight, replay, stale CSRF, expiry/logout and rate-limit tests |
| Strict request and idempotent admission | `api.py`, `database.py` | duplicate JSON, body/type bounds, concurrent same-key insert, conflict/owner/global queue tests |
| WAL queue and one active worker | `database.py` | migration rollback, PRAGMA/integrity, concurrent claim and lease recovery tests |
| Disposable exact child and orphan safety | `worker.py`, `child.py` | success, crash/retry, timeout, cancel, graceful stop, PID/start-ticks orphan reap tests |
| No partial publication | `artifacts.py`, `database.py` | schema/identity/tamper/scientific failure/finalize-failure and authorized-download tests |
| Full artifact integrity | `audit_artifact_store` | referenced descriptor/hash audit plus explicit unreferenced-directory failure |
| Online backup and safe restore | `backup.py` | real container WAL snapshot plus corruption/traversal/symlink/incomplete unit attacks and fresh-root restore |
| One Kernel and least privilege | `.dockerignore`, `deployment/`, architecture checker | no raw source/secret build context; no production port; no worker/backup network; non-root/read-only/cap-drop/resource checks |
| Operator/recovery contract | `docs/LOCAL_SERVICE_API.md` | commands, readiness, state, mounts, runtime qualification, backup and limitations documented |

## Commits

- Base ref: `707e55d9425098cd4c8c81d8fcc234d846f92521`
- Specification: `89187aa76f7045694a6f6bb7ed380d188ea8f517`
- Implementation: `eb3e2cb83498b2bac4096f7165a4984443e05f00`
- Initial adversarial review: `8c82db9f4ba3953087a35b235b2d1258623df547`.
- Final product repair: `521de478e4e5f6bbf1eca91a109a55d042571c65`.
- Repair/container evidence: `86f9f3e235b944123de43b0a4149be3b6e4deee3`.

## Runtime and dependency identity

- Python service image: official `python:3.14.4-slim-bookworm`, index digest
  `sha256:fc74d22ffd0d5ac395a4b7bdda75a4539758862c49ebf3005647084631e63789`.
- NumPy 2.5.1, SciPy 1.18.0, SymPy 1.14.0, Matplotlib 3.11.0.
- FastAPI 0.139.0, Starlette 0.52.1, Uvicorn 0.51.0,
  argon2-cffi 25.1.0 and jsonschema 4.26.0.
- Initial implementation image:
  `sha256:fa664382d41a0a16d905f6a910f8f1cb7fe469384d304fd00ee56a08f3d03f8b`.
- Final hardened image:
  `sha256:884db8abdf8bc2ef141d101b21a4b8a61081dcabaabce7e6a6619d01d0037774`.
- Qualified numerical runtime fixes `OPENBLAS_NUM_THREADS=12`, matching the
  accepted 12-logical-CPU host; OMP/MKL/NumExpr stay at one.

## Focused tests and checks

| Command | Result |
|---|---|
| `python -m pytest tests/service -q` | 45 passed in 7.51 s; detached final replay 45 passed in 7.65 s |
| `python -m pytest tests/kernel tests/workflow/test_single_kernel_architecture.py tests/workflow/test_workflow_gate.py -q` | 49 passed in 88.02 s |
| `python -m pytest -q` | 437 passed, 1 documented skip in 615.01 s |
| `python -m compileall -q service` | passed |
| `python scripts/check_single_kernel_architecture.py` | passed; one Python Kernel, concurrency 1 |
| `python scripts/workflow_gate.py validate ... --gate spec` | passed |
| `sha256sum -c --quiet reference/original_checksums.sha256` | passed |
| `sha256sum output/symmetric_baseline/gfile` | unchanged `878f3331...76c78b5` |
| `git diff --cached --check` | passed before implementation commit |

## Real container drill

The drill used only newly created `/tmp` data/secrets/backup roots and a random,
unknown test password generated inside an offline container.  No `.env`, formal
credential or existing service data was read.

- API and worker used fixed UID/GID `10001:10001`, read-only root,
  `cap_drop: ALL`, no-new-privileges and PID limit 256.
- Worker actual Docker network mode was `none`; API was reachable only through
  the localhost maintenance override.
- Final liveness returned service 1.0.0.  Readiness returned all six components
  true: schema v2, database, Kernel, prepared preview, exact-version worker and
  actual-artifact-mount storage.
- A real zero-delta `exact` job succeeded on attempt 1 through the disposable
  child.  Result SHA was
  `a9ba54e7ccdaa57649cfbc03c60ddff6e76cee02f70e799bb8c286fa7ecfb72b`;
  artifact manifest SHA was
  `5a11b530c46b14dcb2df492ac38bbee80af5ce0442597cd39c5f59c40ce2291a`.
- Full DB/artifact integrity passed.  The offline backup role snapshotted the
  live WAL database and real completed bundle; independent verification checked
  7 files.
- Restore into a new root passed migrations, SQLite integrity, artifact hashes,
  job state and the same manifest identity.  It also revoked the live test
  session and marked every restored worker offline with no current job.
  Temporary containers/networks were removed after the drill; `/tmp` evidence
  roots were retained.

## Implementation-time falsification and repair

Two failures were found by the real container drill before detached review:

1. Python 3.12 and forced single-thread OpenBLAS produced a numerically valid but
   byte-distinct exact anchor.  The Kernel rejected it as
   `anchor_identity_mismatch`.  Official Python 3.14.4 plus explicit 12-thread
   OpenBLAS reproduces the exact frozen anchor ID
   `e3eb11a4ca79d798349194cb33ee8b8cbdc3ea1aea12d9c417f38bcbd5a91d83`.
   No certificate or acceptance tolerance was changed.
2. Separate worker `work/` and `artifacts/` bind mounts made atomic rename fail
   with cross-device `OSError`; the job correctly failed without publication.
   The worker now receives one dedicated data-root mount, still without network
   or secrets, and the real retry published successfully.

The backup drill additionally proved the architecture's predeclared narrow
exception: SQLite WAL `Connection.backup` cannot operate with a read-only DB
directory bind because it requires adjacent `-shm` locking.  The source URI
remains `mode=ro`; only the DB bind is writable, while artifacts stay read-only
and the role remains offline/secret-free/work-root-free.

## Warnings and limitations

- Runtime anchor identity is qualification-sensitive.  Python/wheel/OpenBLAS
  version or `OPENBLAS_NUM_THREADS` changes require requalification; startup
  fails closed otherwise.
- API startup eagerly prepares the trusted preview and can take roughly one to
  two minutes on this host.  Liveness is unavailable until that fail-closed
  preparation completes; Compose allows 240 seconds.
- Process-local rate limits assume exactly one API process.  Horizontal scaling
  and distributed rate limiting are out of M9 scope.
- SQLite WAL and atomic rename require one local filesystem.  Network
  filesystems are rejected.
- Same-host backup is not disaster recovery.  A physically separate/off-host
  target and secret-rotation drill remain release gates.

## Review handoff

Review base `707e55d` against implementation
`eb3e2cb83498b2bac4096f7165a4984443e05f00` in a detached read-only worktree.
Attack origin/CORS/CSRF/session and owner boundaries, queue/idempotency races,
worker crash/orphan/cancel/deadline semantics, DB-finalize and disk failures,
artifact path/hash/publication rules, WAL/backup/restore, Compose mounts/networks/
ports/secrets, false readiness and any service-to-science dependency.  Do not
edit implementation during the review pass.
