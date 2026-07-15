# OFL-SVC-002 — adversarial-finding repair and detached re-review

## Outcome

All eleven Major and three Minor findings are resolved through final product-fix
ref `521de478e4e5f6bbf1eca91a109a55d042571c65`.  The repair changes only the
service, database, recovery and container boundary.  It does not edit a
scientific module, reference output, physical convention, COCOS value,
normalization, sign, `2*pi` rule, qualified current domain or canonical gfile.

## Finding resolution

| Finding | Resolution | Independent regression/evidence |
|---|---|---|
| F001 | Secret paths remain lexical; every parent is canonical; final open uses `O_NOFOLLOW`; owner/mode/type are checked with `fstat`; the same descriptor is read once with a size cap. Provisioning is exclusive and cleans up only files it created. | Final and parent symlinks, broad paths and protected-file validation fail closed. |
| F002 | Readiness and admission measure `artifact_root`, including the configured absolute/fractional low-water threshold. | A mocked separate mount returns `disk_low`; the real 8 GiB bind returned `storage=false` under the 20 GiB default. |
| F003 | Production child installs Linux `PR_SET_PDEATHSIG(SIGKILL)` and verifies its parent before importing `solver.kernel`. | A real intermediate supervisor exits abruptly; the child disappears or becomes a reaped zombie within the bound. |
| F004 | Schema v2 installs aborting UPDATE/DELETE triggers on `job_events`; v1 upgrades atomically. | Direct mutation raises SQLite `IntegrityError`; a manufactured v1 DB reaches v2 with both triggers. |
| F005 | Backup rejects a destination whose lexical parent differs from its canonical parent before creating temporary material. | Symlink-parent create leaves no snapshot and raises `BackupError`. |
| F006 | Readiness requires a fresh worker with the exact service and Kernel versions. | `0.0.0`/`99.0.0` heartbeat remains not ready; accepted versions pass. |
| F007 | Cold restore revokes sessions, deletes challenges, offlines workers, clears pointers/PIDs/leases and explicitly interrupts/cancels active jobs with events. | Parametrized live-session/running/cancel-requested restore attacks pass; the container restore had zero active sessions and only offline workers. |
| F008 | Twelve characters remains the safe default; a named CLI acknowledgement permits an owner-directed shorter value, while empty or over-1024-byte input remains fatal and the value never enters argv/env/log output. | Synthetic short default rejection, explicit opt-in, hard maximum and parser tests pass. |
| F009 | `origin_net` is an internal bridge; future cloudflared must use a separate egress network. | Compose JSON and real Docker network inspection report `internal=true`; worker remains `network_mode=none`. |
| F010 | Known configuration/database/backup/secret/artifact/startup errors expose an allowlisted safe message; unknown exceptions expose type only. | Known explanation is present; a sentinel in an unknown exception is absent. |
| F011 | Child identity may be recorded in either active state, `running` or `cancel_requested`, for the same lease. | Deterministic claim/cancel/spawn/register/finalize regression and complete detached replay pass. |
| F012 | `data_root` remains lexical and initialization checks it before creating DB/artifact/work/lock children. | A data-root symlink is retained, rejected, and its target stays empty. |
| F013 | If authenticated cancellation wins immediately before publication, the response transaction rolls back and the worker finalizes `cancelled` without a downloadable link. | Injected cancel-before-`finish_success` regression passes and publishes no DB result/manifest. |
| F014 | Compose passes `OFL_DISK_MIN_FREE_BYTES`; the default remains 20 GiB. | Compose contract asserts an explicit value; the real drill first failed at 20 GiB on the 8 GiB mount, then passed with an explicit 1 GiB temporary threshold. |

## Commits

- Initial review evidence: `8c82db9f4ba3953087a35b235b2d1258623df547`.
- F001–F010 core repair: `2fc7ff304d984e4ea339007afb11ec391680bd86`.
- F011 cancellation/registration repair: `e1be909cedb5ffe87dd06d89b99992d2b97bc66b`.
- F012/F013 path/publication repair: `6c19c8bb585b86142562498924b74bccd255cd42`.
- F014 explicit Compose threshold: `521de478e4e5f6bbf1eca91a109a55d042571c65`.

## Detached re-review

The implementation was never edited in the review worktree.  Fresh detached
worktrees at the exact repair refs ran the complete service suite.  The first
replay exposed F011; subsequent path and publication attacks exposed F012/F013.
The final detached tree at `521de47` was clean before and after and reported:

```text
45 passed in 7.65 s
```

Every original probe now fails closed or returns the intended bounded result.
No open Critical or Major finding remains.

## Real container revalidation

- Image ID: `sha256:884db8abdf8bc2ef141d101b21a4b8a61081dcabaabce7e6a6619d01d0037774`.
- Actual API/worker identity: UID/GID 10001, read-only root, `cap_drop=ALL`,
  `pids_limit=256`; worker network `none`; origin bridge `internal=true`.
- Readiness: schema/database/Kernel/prepared preview/worker/storage all true
  with schema v2 and the explicitly recorded temporary 1 GiB threshold.
- Exact request: succeeded once on attempt 1; state/anchor remained frozen;
  artifact manifest was
  `5a11b530c46b14dcb2df492ac38bbee80af5ce0442597cd39c5f59c40ce2291a`.
  `result_sha256` is intentionally timing-bearing and is not a frozen science
  identity.
- Integrity: passed against the live DB and artifact tree.
- Backup: online WAL/artifact snapshot verified seven files.
- Restore: fresh-root integrity passed; schema v2 and successful manifest were
  preserved, active sessions became zero, and all restored workers were offline
  with no current job.

The drill used only `/tmp/ofl-m9-container-review.j85BZS`, synthetic test
credentials and no repository `.env` or Cloudflare state.  Containers and the
temporary network were removed; evidence roots remain under `/tmp`.
